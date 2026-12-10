# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run, read and release-collect the Python tests through pytest (the ``pytest`` backend).

This is the Python side of the interface ``core/runner.py`` describes. ``identity`` hashes this file and the
shared layer. The pytest child loads ``plugin.py`` beside this module as
``<tool folder>._test_graph.languages.python.plugin``, and a result is admitted only when that file is this root's own.

Promises:
- ``start_pytest`` is the only place that starts pytest, with a fixed argument list, the configured settings and
  a scrubbed environment, launched through the shared bounded child (six hours, 256 MiB of output, process-group kill).
- ``fold`` records a file only when the plug-in's results show the run was whole, unfiltered and from this root.
- ``collect`` and ``receipts`` admit release evidence only from the candidate's own plug-in and code roots.
"""

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from ...core import release, select, store
from ...core.store import (
    _MAX_SEED, _RUN_TOTALS, _binding, _is_count, _mark_expr, read_json, _refuse_constant,
    _refuse_duplicates, classify_file)
from .. import interpreted
from .. import native as shared
from . import environment as test_graph_environment

_BRIDGE_PATH = '_test_graph/languages/python/runner.py'  # this file, below the tool folder
native = False  # the files carry no backend tag
live_progress = True  # the plug-in reports each file as it finishes

# Nothing read from the store or the tree is ever put into the pytest start: its values come from the
# validated table of this worktree (``config``) and from constants.
_PLUGIN_PARTS = ('_test_graph', 'languages', 'python', 'plugin')  # the plug-in's module path below the tool folder
_RESULTS_LIMIT = 64 * 1024 * 1024
_PROGRESS_NAME = 'progress.jsonl'  # the plug-in's per-file lines, in the run's temporary folder
_SECONDS = 6 * 3600  # the time limit of one pytest run: no real suite takes six hours
_OUTPUT = 256 << 20  # the cap on pytest's own terminal output, in bytes
_WORKER_REPORT = re.compile(r'worker-gw[0-9]{1,2}\.json')
_RESULT_KEYS = {
    'plugin', 'packageFile', 'workerFiles', 'workersMissing', 'workerCollections', 'workerPlugins',
    'distribution', 'options', 'collected', 'collectErrors', 'collectSkips', 'outcomes', 'seconds'}
_CODE_RESULT_KEYS = {'codeFiles', 'workerCodeFiles'}
_ENVIRONMENT_RESULT_KEYS = {'environment', 'workerEnvironment'}
_LAUNCH_REQUEST = 'CAIRN_GRAPH_LAUNCH_REQUEST'
_PACKAGE_ALIAS = 'CAIRN_GRAPH_PACKAGE_ALIAS'  # read by the plugin: [import name, package folder]
_APPROVED_TEST_FILES = 'CAIRN_APPROVED_TEST_FILES'
_RESULT_OPTIONS = ('keyword', 'markexpr', 'deselect', 'maxfail', 'lf', 'stepwise', 'ignore', 'ignore_glob')
_DROPPED_VARIABLES = ('PYTEST_ADDOPTS', 'PYTEST_PLUGINS')


def _load_results(pathResults):
    """Return the parsed results file of the plugin, or None if it is missing or not well formed.

    Read by ``read_json`` (at most 64 MiB), then every string must encode to UTF-8 and the shape is
    checked. A missing or empty file is never a result.
    """
    return _valid_results(read_json(pathResults, _RESULTS_LIMIT))


def _valid_results(data):
    """Return ``data`` if it has the plugin's results shape, else None."""
    try:
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, str):
                item.encode('utf-8')
            elif isinstance(item, dict):
                stack.extend(item.keys())
                stack.extend(item.values())
            elif isinstance(item, list):
                stack.extend(item)
        if not (isinstance(data, dict)
                and set(data) - {'certificate'} - _CODE_RESULT_KEYS - _ENVIRONMENT_RESULT_KEYS == _RESULT_KEYS
                and all(not set(data) & keys or keys <= set(data)
                        for keys in (_CODE_RESULT_KEYS, _ENVIRONMENT_RESULT_KEYS))
                and ('certificate' not in data or isinstance(data['certificate'], dict))
                and isinstance(data['plugin'], str)
                and (data['packageFile'] is None or isinstance(data['packageFile'], str))
                and isinstance(data['workerFiles'], list)
                and all(item is None or isinstance(item, str) for item in data['workerFiles'])
                and _is_count(data['workersMissing'])
                and isinstance(data['workerCollections'], dict)
                and all(isinstance(items, list) and all(isinstance(i, str) for i in items)
                        for items in data['workerCollections'].values())
                and isinstance(data['workerPlugins'], dict)
                and all(isinstance(origin, str) for origin in data['workerPlugins'].values())
                and (data['distribution'] is None or isinstance(data['distribution'], str))
                and isinstance(data['options'], dict) and set(data['options']) == set(_RESULT_OPTIONS)
                and all(isinstance(data[key], list) and all(isinstance(i, str) for i in data[key])
                        for key in ('collected', 'collectErrors', 'collectSkips'))
                and isinstance(data['outcomes'], dict)
                and all(isinstance(k, str) and isinstance(v, str) for k, v in data['outcomes'].items())
                and isinstance(data['seconds'], dict)
                and all(isinstance(k, str) and isinstance(v, (int, float)) and not isinstance(v, bool)
                        and math.isfinite(v) and v >= 0 for k, v in data['seconds'].items())):
            return None
        return data
    except (ValueError, RecursionError, MemoryError, UnicodeError, TypeError):
        return None


def plugin_module(config):
    """Return the dotted module name of the plugin: the tool's folder from the root, then ``_test_graph.languages.python.plugin``.

    Every part must be a plain module name (the table's own name pattern); a tool folder with a hyphen, a space
    or a leading digit is a ``ValueError``, so no odd folder name reaches the ``-p`` argument.
    """
    parts = [*(config['toolFolder'].split('/') if config['toolFolder'] else []), *_PLUGIN_PARTS]
    if not all(re.fullmatch(select._NAME, part) for part in parts):
        raise ValueError(f"the tool folder {select._safe(config['toolFolder'])[:60]} is not a dotted module path")
    return '.'.join(parts)


def _plugin_file(root, config):
    """Return the plug-in's file under ``root``: the tool folder, then the plug-in's own place in the package."""
    return Path(root).joinpath(*filter(None, config['toolFolder'].split('/')), *_PLUGIN_PARTS[:-1], _PLUGIN_PARTS[-1] + '.py')


_PROJECT_BOOTSTRAP = (
    'import importlib.util,json,os,sys,pytest\n'
    'sys.path[:0]=json.loads(sys.argv[1])\n'
    'spec=importlib.util.find_spec(sys.argv[2])\n'
    'if spec is None or not os.path.samefile(spec.origin,sys.argv[3]):\n'
    '    raise SystemExit("pytest graph plug-in is outside the acquisition")\n'
    'raise SystemExit(pytest.main(sys.argv[4:]))\n')
_PROJECT_PROBE = (
    'import json,runpy,sys\n'
    'if sys.version_info[:2] < (3,10):\n'
    '    print(json.dumps({"refusal":"project Python must be at least 3.10"}))\n'
    '    raise SystemExit(0)\n'
    'try:\n'
    '    import pytest\n'
    'except ImportError:\n'
    '    print(json.dumps({"refusal":"project Python must have pytest installed"}))\n'
    '    raise SystemExit(0)\n'
    'measurement=runpy.run_path(sys.argv[1])["measure"](sys.argv[2:])\n'
    'version=".".join(map(str,sys.version_info[:3]))\n'
    'print(json.dumps({"version":version,"measurement":measurement}))\n')


def _project_measurement(measured, watched):
    if not (isinstance(measured, dict) and set(measured) == {'roots', 'versions'}
            and isinstance(measured['roots'], list) and len(measured['roots']) <= 4
            and all(isinstance(path, str) and 0 < len(path) <= 1024 and path.isprintable()
                    and Path(path).is_absolute() and not path[:2] in ('//', '\\\\', '/\\', '\\/')
                    for path in measured['roots'])
            and isinstance(measured['versions'], dict) and set(measured['versions']) == set(watched)):
        return False
    return all(value is None or (isinstance(value, list) and len(value) == 2
                                and isinstance(value[0], str) and 0 < len(value[0]) <= 128
                                and value[0].isprintable() and value[1] in measured['roots'])
               for value in measured['versions'].values())


def observe_project_python(root, config, project):
    """Measure the selected Python and watched packages for an execution.

    Promises:
    - In a bounded isolated child, check the Python floor and pytest before running any tests.
    - Return the selected interpreter's watched measurement, after rechecking its binding.
    """
    watched = config.get('watched_distributions', ())
    with tempfile.TemporaryDirectory(prefix='cairn-python-probe-') as folder:
        code, raw, _ = shared.run_child(
            [str(project['path']), '-I', '-B', '-c', _PROJECT_PROBE,
             str(Path(test_graph_environment.__file__).resolve()), *watched],
            shared.child_env(), Path(folder), {'seconds': 30, 'output': 64 * 1024})
    if code:
        raise ValueError('project Python could not report its version, pytest and watched distributions')
    try:
        observed = json.loads(raw)
    except (ValueError, UnicodeError) as error:
        raise ValueError('project Python did not report a usable measurement') from error
    if isinstance(observed, dict) and observed.get('refusal') in (
            'project Python must be at least 3.10', 'project Python must have pytest installed'):
        raise ValueError(observed['refusal'])
    if not (isinstance(observed, dict) and set(observed) == {'version', 'measurement'}
            and isinstance(observed['version'], str) and re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,3}){2}', observed['version'])
            and _project_measurement(observed['measurement'], watched)):
        raise ValueError('project Python did not report a usable measurement')
    if tuple(map(int, observed['version'].split('.')[:2])) < (3, 10):
        raise ValueError('project Python must be at least 3.10')
    if interpreted.python_program(config, root) != project:
        raise ValueError('project Python changed during its version and package check')
    return observed


def launch_pytest(argv, *, cwd, env, watch=None, project=None, **options):
    """Launch the fixed Python/pytest entry point with the caller's bound inputs.

    The shared bounded child runs it: a time limit (``_SECONDS``), an output cap (``_OUTPUT``) and a kill of the whole
    process group. Pytest's output (both streams, merged) still reaches the terminal's error stream as it is written. With ``watch``, call it about every
    two seconds while pytest runs and once after it exits. An exception (an interrupt included) stops pytest before it
    propagates.

    Promises:
    - Accept the tools' ``-m pytest`` launch or the fixed isolated bootstrap for a supplied project interpreter.
    - Refuse other launch prefixes and shell options before starting a child.
    - Run the bounded child with the supplied working directory and environment and return a ``CompletedProcess``
      containing its exit status.
    """
    prefixes = ([sys.executable, '-m', 'pytest'], [sys.executable, '-B', '-m', 'pytest'])
    if project is not None:
        prefixes = ([str(project), '-I', '-B', '-c', _PROJECT_BOOTSTRAP],)
    if not any(argv[:len(prefix)] == prefix for prefix in prefixes) or 'shell' in options:
        raise ValueError('the launch needs the active interpreter and pytest module')
    _RUN_TOTALS['launched'] = True
    code, _, _ = shared.run_child(argv, env, cwd, {'seconds': _SECONDS, 'output': _OUTPUT}, watch=watch,
                                  echo=sys.stderr.buffer if hasattr(sys.stderr, 'buffer') else None)
    return subprocess.CompletedProcess(argv, code)


def start_pytest(root, paths, workers=None, markExpr=None, *, config, certificate=False, collect_only=False,
                 initial=False, shuffle_seed=None, approved_scope=False, progress=None, bound=None):
    """Start pytest once on ``paths`` and return ``(exit status, parsed results or None)``.

    The only place that starts pytest. It runs ``sys.executable -m pytest`` unless the project selected its own
    Python, which starts an isolated bootstrap. The fixed pytest arguments start
    with ``-c <root>/<pytest_config>`` when configured, ``--rootdir``, ``--confcutdir <root>/<tests root>``,
    ``-p no:<skip_plugin>`` (when the table names one), the plugin (the tool's folder as a dotted module
    name), a results file in a new temporary folder, the package or code roots' import names,
    the ``-m`` text (always passed, ``''`` included, so it
    overrides any ``-m`` in the pytest settings), ``-n N`` if asked, then
    ``--`` and the paths. No shell; ``cwd`` is the root. The child environment is this one
    minus ``PYTEST_ADDOPTS`` and ``PYTEST_PLUGINS``, with ``PYTHONPATH`` the root followed by
    any inherited value. A package root whose import name differs from its folder is named to the
    plug-in, which resolves that name to the folder under ``root``. Callers must build ``paths``
    with ``test_paths``.
    Ordinary approval is derived from the checked batch and bound to the
    child's file arguments. With ``progress`` (ordinary runs only), the plug-in also writes
    per-file progress to a folder beside the results file and ``progress(folder)`` is called
    while pytest runs (``launch_pytest``).

    Parameters
    ----------
    root : pathlib.Path
        The worktree root.
    paths : list of str
        Test files, relative to ``root`` with ``/``.
    workers : int, optional
        ``-n`` value, an integer from 1 to 64.

    Returns
    -------
    tuple
        pytest's exit status and the results file (see ``_load_results``).

    Promises:
    - Start pytest once, with a fixed argument list and no shell, and return its
      exit status with the parsed results file (None if there is none).
    - Refuse, with ``ValueError`` and before starting anything, a worker count
      outside 1 to 64, a shuffle seed that is not a bounded integer on a serial
      release execution, and a ``-m`` text the table does not allow.
    - Run the child without ``PYTEST_ADDOPTS`` or ``PYTEST_PLUGINS``.
    - Run a configured project interpreter in isolated mode with the acquired graph plug-in.
    """
    root = Path(root)
    if workers is not None and not (isinstance(workers, int) and not isinstance(workers, bool)
                                    and 1 <= workers <= 64):
        raise ValueError('-n must be an integer from 1 to 64')
    if shuffle_seed is not None and (
            not certificate or collect_only or type(shuffle_seed) is not int or not 0 <= shuffle_seed < _MAX_SEED):
        raise ValueError('shuffling requires a bounded seed and a serial release execution')
    allowed = {_mark_expr(config), *(_mark_expr(config, program['marker']) for program in config['programs']
                                      if 'marker' in program)}
    markExpr = _mark_expr(config) if markExpr is None else markExpr
    if markExpr not in allowed:
        raise ValueError('-m text is not one the table allows')
    project = interpreted.python_program(config, root)
    if project and certificate:
        raise ValueError('release receipt acquisition requires the tools’ installed pytest')
    prefix = [sys.executable, '-m', 'pytest']
    if project:
        if bound is not None and bound.get('project_python') != project['binding']:
            raise ValueError('project Python changed after acquisition')
        if (config.get('project_python_stamp') or {}).get('binding') != project['binding']:
            observe_project_python(root, config, project)
        plugin = _plugin_file(root, config)
        shared.committed_file(root, shared.head_tracked(root), plugin.relative_to(root).as_posix())
        import_roots = [str(root / entry) for entry in config.get('pythonpath', ())] + [str(root)]
        prefix = [str(project['path']), '-I', '-B', '-c', _PROJECT_BOOTSTRAP, json.dumps(import_roots),
                  plugin_module(config), str(plugin)]
    pathTemp = Path(tempfile.mkdtemp(prefix='test-graph-'))  # under the process's TMPDIR
    pathResults = pathTemp / 'results.json'
    originArgs = (['--graph-package', config['packageName']] if config['packagePrefix'] else [
        arg for name in config['codeRootNames'] for arg in ('--graph-code-root', name)])
    settings = ['-c', str(root / config['pytest_config'])] if 'pytest_config' in config else []
    args = [
        *prefix, *settings, '--rootdir', str(root),
        '--confcutdir', str(root.joinpath(*config['testsPrefix'].split('/')[:-1])),
        *(['-p', 'no:' + config['skip_plugin']] if config['skip_plugin'] else []), '-p', plugin_module(config),
        '--graph-results', str(pathResults), '--graph-workers', str(workers or 0), *originArgs, '-m', markExpr,
    ]
    if workers is not None:
        args += ['-n', str(workers), '--dist=load']
    if certificate:
        if workers is not None:
            raise ValueError('release receipt collection requires serial execution')
        args.insert(1, '-B')
        # Set this only for the top-level pytest; nested release checks own their settings.
        args += ['--graph-certification', '--disable-plugin-autoload', '-p', 'no:cacheprovider']
        if collect_only:
            args.append('--collect-only')
    if not certificate:
        args += [arg for name in config.get('watched_distributions', ())
                 for arg in ('--graph-watched-distribution', name)]
    watch = None
    if progress is not None:
        if certificate:
            raise ValueError('per-file progress is for ordinary runs')
        pathProgress = pathTemp / 'progress'
        pathProgress.mkdir()
        args += ['--graph-progress', str(pathProgress), '--graph-tool-folder', str(select.tool_folder())]

        def watch():
            progress(pathProgress)
    if shuffle_seed is not None:
        args.append(f'--graph-shuffle-seed={shuffle_seed}')
    args += ['--', *paths]
    if certificate:
        env = release.execution_environment(root, config=config)
        if initial and not collect_only and os.environ.get('CAIRN_FULL_SUITE') == '1':
            env['CAIRN_FULL_SUITE'] = '1'
    else:
        dropped = (*_DROPPED_VARIABLES, _APPROVED_TEST_FILES, 'CAIRN_FULL_SUITE',
                   'CAIRN_RELEASE_GATE_ACTIVE')
        env = {key: value for key, value in os.environ.items() if key not in dropped}
        inherited = env.get('PYTHONPATH')
        env['PYTHONPATH'] = os.pathsep.join(
            [*(str(root.joinpath(*entry.split('/'))) for entry in config.get('pythonpath', ())), str(root),
             *([inherited] if inherited else [])])
        if approved_scope:
            env[_APPROVED_TEST_FILES] = json.dumps([sys.platform, sorted(paths)])
    env[_LAUNCH_REQUEST] = json.dumps((_binding(paths), workers, str(_plugin_file(root, config).resolve())))
    env.pop(_PACKAGE_ALIAS, None)
    folderPackage = config['packagePrefix'][:-1]
    if folderPackage and config['packageName'] != folderPackage:
        env[_PACKAGE_ALIAS] = json.dumps([config['packageName'], str(root.joinpath(folderPackage).resolve())])
    try:
        launch_options = {} if project is None else {'project': project['path']}
        done = launch_pytest(args, cwd=str(root), env=env, check=False, stdin=subprocess.DEVNULL, watch=watch,
                             **launch_options)
        if project and interpreted.python_program(config, root) != project:
            raise ValueError('project Python changed during pytest execution')
        return done.returncode, _load_results(pathResults)
    finally:
        shutil.rmtree(pathTemp, ignore_errors=True)


def _finished_workers(results):
    """Return how many workers finished with plugin output; a lost (crashed or replaced) one is not among them.

    The count is made here once. Every refusal site that compared a count with ``workers`` or refused on
    ``workersMissing`` (``admit_evidence``, its package branch, ``_check_code_reports`` and
    ``_check_environment_reports``) uses it: a lost worker is allowed only under ``-n``, with exactly ``workers``
    others finished (``_lost_workers_allowed``).
    """
    return len(results['workerPlugins'])


def _lost_workers_allowed(results, workers):
    """Return True when ``workersMissing`` is no reason to refuse: with ``-n`` and exactly ``workers`` finished."""
    return not results['workersMissing'] or (workers is not None and _finished_workers(results) == workers)


def _check_code_reports(root, results, workers, config):
    """Return a refusal reason for missing evidence or a module loaded outside its own folder."""
    workerReports = results.get('workerCodeFiles')
    if not (isinstance(results.get('codeFiles'), dict) and isinstance(workerReports, list)
            and len(workerReports) == len(results['workerFiles'])):
        return 'the plugin did not report code-root origins for the controller and each worker'
    if results['packageFile'] is not None or any(origin is not None for origin in results['workerFiles']):
        return 'the plugin reported a package origin without a configured package root'
    if not _lost_workers_allowed(results, workers) or (workers is not None and len(workerReports) != workers):
        return 'an xdist worker did not report code-root origins'

    root = root.resolve()
    for report, role in [(results['codeFiles'], 'controller'), *((report, 'worker') for report in workerReports)]:
        if not isinstance(report, dict):
            return f'the {role} did not report code-root origins'
        for module, entry in report.items():
            name = module.partition('.')[0] if isinstance(module, str) else None
            if name not in config['codeRootNames']:
                return f'the {role} reported an unconfigured code root'
            if not (isinstance(entry, dict) and set(entry) == {'file', 'paths'}
                    and isinstance(entry['paths'], list)):
                return f'the {role} did not report usable origins for {name}'
            origins = entry['paths'] if entry['file'] is None else [entry['file'], *entry['paths']]
            if not origins or not all(isinstance(origin, str) and origin for origin in origins):
                return f'the {role} did not report usable origins for {name}'
            pathFolder = root / config['codeRootNames'][name]
            if any(not Path(origin).is_absolute() or not Path(origin).resolve().is_relative_to(pathFolder)
                   for origin in origins):
                return f'{name} was imported from outside its code root in the {role}'
    return ''


def fold_results(root, paths, status, results, workers=None, markExpr=None, *, config, measured=None, unrecorded=None):
    """Return ``({path: {'outcome', 'skipped', 'seconds'}}, '')``, or ``(None, why)`` to record nothing.

    Nothing is recorded unless the exit status is 0 or 1; the results file exists; the plugin
    file is ``<root>/<tool folder>/_test_graph/languages/python/plugin.py`` (the tool's own place); the package of the table,
    if imported, came from its folder under the root; and no option hid tests (``keyword`` empty, ``markexpr`` the
    text it started with, ``deselect``, ``ignore`` and ``ignore_glob`` empty, ``maxfail`` 0 or unset (pytest's
    default, which also means no limit), ``lf`` and
    ``stepwise`` off). With ``workers`` (``-n``), every xdist worker must have reported where it
    imported the package from (at least ``workers`` reports, none missing) and any origin
    that is not None must be under the package's folder. Without a package root, every process
    reports the loaded modules under configured top-level code roots and each origin must be
    within its own folder. A node id counts only if the text before its first ``::`` is a path in
    ``paths``; a path with no collected id, or that failed to collect, is a failure.

    A file's outcome ids must be exactly its collected ids (none extra, none missing), or the file is
    a failure. The exit status is checked against the results: status 1 with no file that really
    failed (a collected test that failed or went unreported, a collection error, mismatched ids), or
    status 0 with one, records nothing. A file with no collected test and no outcome is a failure
    that pytest itself does not report, so it does not count here (a file whose module
    skipped itself at import, found in ``collectSkips``, is ``skip`` instead, and status 5 is allowed
    only when every asked file did), and a part run with a program
    marker (``markExpr`` not the general text) leaves such a file out.

    When ``-n`` lost a worker (``workersMissing``; the run still has exactly ``workers`` finished workers and
    every collection equals the expected set), a file is recorded only if every test has a reported pass and no
    collect error. Any other file is left out, not recorded as a failure, and a ``(path, reason)`` pair is added to
    the ``unrecorded`` list when one is given. The status checks against the results are not made then: the crash
    is itself the failure that pytest reports.
    """
    root = Path(root)
    markExpr = _mark_expr(config) if markExpr is None else markExpr
    if isinstance(status, bool) or status not in (0, 1, 5):
        return None, f'pytest exited with status {status}'
    marked_empty = measured is not None and markExpr != _mark_expr(config)
    if status == 5 and not (results is not None and not results['collected'] and paths and (
            marked_empty or all(path in results['collectSkips'] for path in paths))):
        return None, f'pytest exited with status {status}'  # status 5 only when every file skipped itself
    if results is None:
        return None, 'the plugin wrote no usable results'
    why = admit_evidence(root, results, workers, markExpr, config=config, measured=measured)
    if why:
        return None, why
    folded, anyFailed = {}, False
    lost = bool(workers is not None and results['workersMissing'])
    for path in paths:
        collected = [i for i in results['collected'] if i.split('::', 1)[0] == path]
        outcomes = {i: o for i, o in results['outcomes'].items() if i.split('::', 1)[0] == path}
        errored = any(i.split('::', 1)[0] == path for i in results['collectErrors'])
        result = classify_file(collected, outcomes)
        if lost:
            reason = ('it has a collect error' if errored else 'a test has no reported result' if set(outcomes) != set(collected)
                      else 'it has no collected test' if not collected
                      else 'not every test reported a pass' if any(outcomes[i] != 'passed' for i in collected) else '')
            if reason:
                if unrecorded is not None:
                    unrecorded.append((path, f'a worker was lost and {reason}'))
                continue
            result['seconds'] = float(sum(results['seconds'].get(i, 0.0) for i in collected))
            folded[path] = result
            continue
        if errored or set(outcomes) != set(collected):
            result['outcome'] = 'fail'
        elif not (collected or outcomes) and path in results['collectSkips']:
            result = {'outcome': 'skip', 'skipped': 0}  # the module skipped itself while pytest collected it
        if result['outcome'] == 'fail' and not (collected or outcomes or errored):
            if markExpr != _mark_expr(config):
                continue  # the marker hid every test of this file: nothing to say about it
        else:
            anyFailed = anyFailed or result['outcome'] == 'fail'
        result['seconds'] = float(sum(results['seconds'].get(i, 0.0) for i in collected))
        folded[path] = result
    if lost:
        return folded, ''
    if status == 1 and not anyFailed:
        return None, 'pytest reported a failure that no file in the results shows'
    if status == 0 and anyFailed:
        return None, 'pytest exited with status 0 but a file failed in the results'
    return folded, ''


def admit_evidence(root, results, workers, markExpr, *, config, measured):
    """Return why the plugin's origin, worker, environment and option evidence is refused, or ''.

    Shared by ``fold_results`` (the end of a run) and the per-file saves made while pytest runs.
    """
    root = Path(root)
    workerCollections = results['workerCollections']
    workerPlugins = results['workerPlugins']
    distribution = results['distribution']
    if workers is None:
        if (workerCollections or workerPlugins or results['workerFiles'] or results['workersMissing']
                or distribution not in (None, 'no')):
            return 'pytest started unrequested xdist work'
    else:
        expected = set(results['collected'])
        if distribution != 'load':
            return 'the xdist distribution mode did not match the requested load mode'
        # Under load distribution a crashed worker is replaced: its collection may stay, up to ``workersMissing``
        # of them, and exactly ``workers`` others finish with plugin output.
        if (_finished_workers(results) != workers or not set(workerPlugins) <= set(workerCollections)
                or len(workerCollections) - workers > results['workersMissing']
                or any(len(items) != len(set(items)) or set(items) != expected
                       for items in workerCollections.values())):
            return 'an xdist worker did not report the complete, consistent collection and origin'
    options = results['options']
    name = config['packageName']
    try:
        pathPlugin = _plugin_file(root, config).resolve()
        if Path(results['plugin']).resolve() != pathPlugin:
            return "the plugin file is not this root's"
        if any(not Path(origin).is_absolute() or Path(origin).resolve() != pathPlugin
               for origin in workerPlugins.values()):
            return 'an xdist worker did not load the plugin from this root'
        if measured is not None:
            why = _check_environment_reports(results, workers, pathPlugin, measured)
            if why:
                return why
        if config['packagePrefix']:
            pathPackage = root.joinpath(*config['packagePrefix'].split('/')[:-1]).resolve()
            if results['packageFile'] is not None and not (
                    results['packageFile'] and Path(results['packageFile']).resolve().is_relative_to(pathPackage)):
                return f'{name} was imported from outside this root'
            for origin in results['workerFiles']:
                if origin is not None and not (origin and Path(origin).resolve().is_relative_to(pathPackage)):
                    return f'{name} was imported from outside this root in a worker'
            if workers is not None and (not _lost_workers_allowed(results, workers)
                                        or len(results['workerFiles']) != workers):
                return f'an xdist worker did not report where {name} came from'
        else:
            why = _check_code_reports(root, results, workers, config)
            if why:
                return why
    except (OSError, ValueError, RuntimeError):
        return 'a file named in the results could not be resolved'
    maxfail = options['maxfail']
    if not (options['keyword'] in (None, '') and options['markexpr'] == markExpr
            and all(options[name] in (None, []) for name in ('deselect', 'ignore', 'ignore_glob'))
            and (maxfail is None or (isinstance(maxfail, int) and not isinstance(maxfail, bool) and maxfail == 0))
            and all(options[name] is False or options[name] is None for name in ('lf', 'stepwise'))):
        return 'a pytest option hid tests or changed the selection'
    return ''


def _check_environment_reports(results, workers, pathPlugin, measured):
    reports = results.get('workerEnvironment')
    if (not isinstance(reports, list) or len(reports) != len(results['workerFiles'])
            or not _lost_workers_allowed(results, workers) or workers is not None and len(reports) < workers):
        return 'an xdist worker did not report its plugin and environment'
    reason = test_graph_environment.check_observation(results.get('environment'), measured)
    if reason:
        return f'controller: {reason}'
    for report in reports:
        if not (isinstance(report, dict) and set(report) == {'plugin', 'environment'}
                and isinstance(report['plugin'], str) and Path(report['plugin']).is_absolute()
                and Path(report['plugin']).resolve() == pathPlugin):
            return "a worker's plugin file is not this root's"
        reason = test_graph_environment.check_observation(report['environment'], measured)
        if reason:
            return f'worker: {reason}'
    return ''


class ProgressReader:
    """Read the plug-in's progress folder while pytest runs. Every value is data, checked before use.

    ``broken`` names the first problem; after it nothing more is read. ``evidence`` assembles a
    results-shaped record (``_valid_results``) from the header line and each worker's report once all
    are present, for ``admit_evidence``; ``take`` hands over the file lines read since the last call.
    """

    def __init__(self, workers):
        self.workers, self.offset, self.rest, self.header, self.lines, self.broken = workers, 0, b'', None, [], ''

    def read(self, folder):
        if self.broken:
            return
        try:
            with open(folder / _PROGRESS_NAME, 'rb') as handle:
                handle.seek(self.offset)
                data = handle.read(_RESULTS_LIMIT + 1 - self.offset)
        except FileNotFoundError:
            return
        except OSError:
            self.broken = 'the progress file could not be read'
            return
        self.offset += len(data)
        if self.offset > _RESULTS_LIMIT:
            self.broken = 'the progress file is too large'
            return
        *complete, self.rest = (self.rest + data).split(b'\n')
        for raw in complete:
            try:
                line = json.loads(raw.decode('utf-8'), object_pairs_hook=_refuse_duplicates,
                                  parse_constant=_refuse_constant)
            except (ValueError, UnicodeError, RecursionError, TypeError):
                self.broken = 'a progress line is not usable JSON'
                return
            kind = line.get('kind') if isinstance(line, dict) else None
            if kind == 'header' and self.header is None and not self.lines:
                self.header = line
            elif kind == 'file' and self.header is not None:
                self.lines.append(line)
            else:
                self.broken = 'the progress lines are out of order'
                return

    def evidence(self, folder, packageMode):
        if self.broken or self.header is None:
            return None
        try:
            names = sorted(path.name for path in folder.iterdir() if _WORKER_REPORT.fullmatch(path.name))
            if self.workers is not None and len(names) < self.workers:
                return None
            reports = {name[len('worker-'):-len('.json')]: read_json(folder / name, _RESULTS_LIMIT)
                       for name in names}
            header = self.header
            results = {
                'plugin': header['plugin'], 'packageFile': header['packageFile'],
                'workerFiles': [report['packageFile'] for report in reports.values()], 'workersMissing': 0,
                'workerCollections': {worker: report['collected'] for worker, report in reports.items()},
                'workerPlugins': {worker: report['plugin'] for worker, report in reports.items()},
                'distribution': header['distribution'], 'options': header['options'],
                'collected': sorted({i for report in reports.values() for i in report['collected']}),
                'collectErrors': [], 'collectSkips': [], 'outcomes': {}, 'seconds': {},
                'environment': header['environment']['environment'],
                'workerEnvironment': [report['environment'] for report in reports.values()],
            }
            if not packageMode:
                results['codeFiles'] = header['codeFiles']
                results['workerCodeFiles'] = [report['codeFiles'] for report in reports.values()]
        except (OSError, KeyError, TypeError, AttributeError):
            results = None
        results = _valid_results(results)
        if results is None:
            self.broken = 'the progress header or a worker report is not usable'
        return results

    def take(self):
        lines, self.lines = self.lines, []
        return lines


def progress_pass(line, paths, evidence, workers):
    """Return a progress line's file and its pass result, or None when it is no usable pass."""
    path = line.get('path')
    collected, outcomes, seconds = line.get('collected'), line.get('outcomes'), line.get('seconds')
    if not (isinstance(path, str) and path in paths and line.get('errors') is False
            and isinstance(collected, list) and collected and len(set(collected)) == len(collected)
            and all(isinstance(i, str) and i.split('::', 1)[0] == path for i in collected)
            and isinstance(outcomes, dict) and set(outcomes) == set(collected)
            and isinstance(seconds, dict) and set(seconds) == set(collected)
            and all(type(value) in (int, float) and math.isfinite(value) and value >= 0 for value in seconds.values())
            and (workers is None or sorted(collected) == [i for i in evidence['collected']
                                                          if i.split('::', 1)[0] == path])):
        return None
    result = classify_file(collected, outcomes)
    if result['outcome'] != 'pass':
        return None
    result['seconds'] = float(sum(seconds.values()))
    return path, result


def _execute(unit):
    """Start pytest once on the unit's files (the row's own run: pytest selects and reports for itself)."""
    options, launch = dict(unit.options), unit.launch
    names = [name for name, _ in unit.files]
    if 'project_python' in launch.runtime:
        launch.verified.add(_plugin_file(launch.root, launch.config).relative_to(launch.root).as_posix())
    return start_pytest(launch.root, names, options.pop('workers'), options.pop('mark', None), config=launch.config,
                        collect_only=launch.collect_only, bound=launch.runtime, **options)


ROW = interpreted.Row('python', 'pytest', None, None, None, _BRIDGE_PATH, None, None, refuse_host=False,
                      refuse_collect=False, execute=_execute)


def identity(root, *, config):
    """Return the hashes of this runner and the shared layers, so a changed launch rereads the canaries."""
    return interpreted.identity(ROW, root, config=config)


def run(root, paths, *, config, collect_only=False, workers=None, mark=None, **options):
    """Start pytest once on ``paths``; return ``(exit status, parsed results or None)``."""
    return interpreted.run(ROW, root, paths, config=config, collect_only=collect_only, workers=workers, mark=mark,
                           **options)


def fold(root, paths, status, raw, *, config, workers=None, mark=None, **options):
    """Return the per-file rows of a pytest run, or ``(None, why)`` to record nothing (see ``fold_results``)."""
    return fold_results(root, paths, status, raw, workers, mark, config=config, **options)


def collect(candidate, raw, paths, *, config):
    """Return the release acquisition's exact case ids, once the serial collection came from this candidate's plug-in.

    Promises:
    - Refuse foreign, parallel or otherwise invalid collection provenance.
    - Return independently validated case IDs for the requested files.
    """
    if (Path(raw['plugin']).resolve() != _plugin_file(candidate.root, config).resolve()
            or raw['workerCollections'] or raw['workerPlugins'] or raw['workerFiles']
            or raw['workersMissing'] or raw['distribution'] not in (None, 'no')):
        raise ValueError('the independent serial collection failed or used a foreign plug-in')
    why = _check_code_reports(candidate.root, raw, None, config)
    if why:
        raise ValueError(why)
    nodes, _origins = release.collect_nodes(candidate, raw, set(paths))
    return nodes


def receipts(candidate, raw, paths, expected, origin, *, config):
    """Admit the release receipts of a pytest run.

    Promises:
    - Delegate receipt validation against the independent collection and candidate.
    """
    return release.receipts(candidate, raw, set(paths), expected, origin)
