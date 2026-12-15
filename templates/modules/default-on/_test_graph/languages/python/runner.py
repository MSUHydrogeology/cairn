# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run and read the Python tests through pytest (the ``python`` backend).

This is the Python side of the interface ``languages/__init__.py`` describes. ``identity`` hashes this file and the
shared layer. The pytest child loads ``plugin.py`` beside this module as
``<tool folder>._test_graph.languages.python.plugin``, and a result is admitted only when that file is this root's own.

Promises:
- ``start_pytest`` is the only place that starts pytest, with a fixed argument list, the configured settings and
  a scrubbed environment, launched through the shared bounded child (six hours, 256 MiB of output, process-group kill).
- ``fold`` records a file only when the plug-in's results show the run was whole, unfiltered and from this root.
- ``fold`` returns each skipped case's outcome, phase, reason and source with its file's row.
"""

import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from importlib import metadata
from pathlib import Path

from ...core import config as test_graph_config, formats, paths as test_graph_paths, process, run as test_graph_run
from ...core.environment import binding, mark_expr
from ...core.status import classify_file
from ...core.store import MAX_SEED, is_count, read_json
from .. import interpreted
from .. import launch as shared
from ..launch import with_skips
from . import environment as test_graph_environment
from . import initialize as test_graph_initialize
from . import marks

_BRIDGE_PATH = '_test_graph/languages/python/runner.py'  # this file, below the tool folder
reports_runtime = False  # the files carry no backend tag
live_progress = True  # the plug-in reports each file as it finishes

# Nothing read from the store or the tree is ever put into the pytest start: its values come from the
# validated table of this worktree (``config``) and from constants.
_PLUGIN_PARTS = ('_test_graph', 'languages', 'python', 'plugin')  # the plug-in's module path below the tool folder
_RESULTS_LIMIT = 64 * 1024 * 1024
_SECONDS = 6 * 3600  # the time limit of one pytest run: no real suite takes six hours
_OUTPUT = 256 << 20  # the cap on pytest's own terminal output, in bytes
_WORKER_REPORT = re.compile(r'worker-gw[0-9]{1,2}\.json')
_RESULT_KEYS = {
    'plugin', 'packageFile', 'workerFiles', 'workersMissing', 'workerCollections', 'workerPlugins',
    'distribution', 'options', 'collected', 'collectErrors', 'collectSkips', 'outcomes', 'seconds', 'skipDetails'}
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
                and set(data) - _CODE_RESULT_KEYS - _ENVIRONMENT_RESULT_KEYS == _RESULT_KEYS
                and all(not set(data) & keys or keys <= set(data)
                        for keys in (_CODE_RESULT_KEYS, _ENVIRONMENT_RESULT_KEYS))
                and isinstance(data['skipDetails'], dict)
                and all(isinstance(k, str) and isinstance(v, dict) for k, v in data['skipDetails'].items())
                and isinstance(data['plugin'], str)
                and (data['packageFile'] is None or isinstance(data['packageFile'], str))
                and isinstance(data['workerFiles'], list)
                and all(item is None or isinstance(item, str) for item in data['workerFiles'])
                and is_count(data['workersMissing'])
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
    if not all(re.fullmatch(test_graph_config.IDENTIFIER, part) for part in parts):
        raise ValueError(f"the tool folder {test_graph_paths.display(config['toolFolder'])[:60]} is not a dotted module path")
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
    'import importlib.util,json,runpy,sys\n'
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
    'xdist=importlib.util.find_spec("xdist") is not None\n'
    'print(json.dumps({"version":version,"measurement":measurement,"xdist":xdist}))\n')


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
    - Report whether the selected Python can find pytest-xdist without importing it.
    """
    watched = _watched(config)
    with tempfile.TemporaryDirectory(prefix='cairn-python-probe-') as folder:
        code, raw, _ = process.run_child(
            [str(project['path']), '-I', '-B', '-c', _PROJECT_PROBE,
             str(Path(test_graph_environment.__file__).resolve()), *watched],
            process.child_env(), Path(folder), {'seconds': 30, 'output': 64 * 1024})
    if code:
        raise ValueError('project Python could not report its version, pytest and watched distributions')
    try:
        observed = json.loads(raw)
    except (ValueError, UnicodeError) as error:
        raise ValueError('project Python did not report a usable measurement') from error
    if isinstance(observed, dict) and observed.get('refusal') in (
            'project Python must be at least 3.10', 'project Python must have pytest installed'):
        raise ValueError(observed['refusal'])
    if not (isinstance(observed, dict) and set(observed) == {'version', 'measurement', 'xdist'}
            and isinstance(observed['xdist'], bool)
            and isinstance(observed['version'], str) and re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,3}){2}', observed['version'])
            and _project_measurement(observed['measurement'], watched)):
        raise ValueError('project Python did not report a usable measurement')
    if tuple(map(int, observed['version'].split('.')[:2])) < (3, 10):
        raise ValueError('project Python must be at least 3.10')
    if interpreted.selected_python(config, root) != project:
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
    test_graph_run.note_launch()
    code, _, _ = process.run_child(argv, env, cwd, {'seconds': _SECONDS, 'output': _OUTPUT}, watch=watch,
                                  echo=sys.stderr.buffer if hasattr(sys.stderr, 'buffer') else None)
    return subprocess.CompletedProcess(argv, code)


def start_pytest(root, paths, workers=None, markExpr=None, *, config, release=False,
                 shuffle_seed=None, approved_scope=False, progress=None, bound=None):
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
    - Run release pytest serially with plug-in autoload and the cache provider disabled.
    """
    root = Path(root)
    if workers is not None and not (isinstance(workers, int) and not isinstance(workers, bool)
                                    and 1 <= workers <= 64):
        raise ValueError('-n must be an integer from 1 to 64')
    if release and workers is not None:
        raise ValueError('the release launch requires serial execution')
    if shuffle_seed is not None and (
            not release or type(shuffle_seed) is not int or not 0 <= shuffle_seed < MAX_SEED):
        raise ValueError('shuffling requires a bounded seed and a serial release execution')
    allowed = {mark_expr(config), *(mark_expr(config, program['marker']) for program in config['programs']
                                      if 'marker' in program)}
    markExpr = mark_expr(config) if markExpr is None else markExpr
    if markExpr not in allowed:
        raise ValueError('-m text is not one the table allows')
    project = interpreted.selected_python(config, root)
    prefix = [sys.executable, '-m', 'pytest']
    if project:
        if bound is not None and bound.get('project_python') != project['binding']:
            raise ValueError('project Python changed after acquisition')
        stamp = config.get('project_python_stamp')
        if not stamp or stamp.get('binding') != project['binding']:
            if release and stamp:
                raise ValueError('project Python changed after release verification. Run its Python tests again.')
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
    entry = _entry(config)
    settings = ['-c', str(root / entry['pytest_config'])] if 'pytest_config' in entry else []
    args = [
        *prefix, *settings, '--rootdir', str(root),
        '--confcutdir', str(root.joinpath(*config['testsPrefix'].split('/')[:-1])),
        *(['-p', 'no:' + entry['skip_plugin']] if entry.get('skip_plugin') else []), '-p', plugin_module(config),
        '--graph-results', str(pathResults), '--graph-workers', str(workers or 0), *originArgs, '-m', markExpr,
    ]
    if workers is not None:
        args += ['-n', str(workers), '--dist=load']
    if release:
        if project is None:
            args.insert(1, '-B')
            args.append('--disable-plugin-autoload')
        args += ['--graph-release-launch', '-p', 'no:cacheprovider']
    if not release:
        args += [arg for name in _watched(config) for arg in ('--graph-watched-distribution', name)]
    watch = None
    if progress is not None:
        if release:
            raise ValueError('per-file progress is for ordinary runs')
        pathProgress = pathTemp / 'progress'
        pathProgress.mkdir()
        args += ['--graph-progress', str(pathProgress / formats.PROGRESS_NAME), '--graph-tool-folder', str(test_graph_paths.tool_folder())]

        def watch():
            progress(pathProgress)
    if shuffle_seed is not None:
        args.append(f'--graph-shuffle-seed={shuffle_seed}')
    args += ['--', *paths]
    if release:
        env = execution_environment(root, config=config)
        if project is not None:
            # The project may use pytest from before the command-line option was added.
            env['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
    else:
        dropped = (*_DROPPED_VARIABLES, _APPROVED_TEST_FILES, 'CAIRN_FULL_SUITE',
                   'CAIRN_RELEASE_GATE_ACTIVE')
        env = {key: value for key, value in os.environ.items() if key not in dropped}
        listed = {key.upper() for key in config.get('release_env_drop', ())}
        held = {key.upper() for key in env}
        env.update({key: value for key, value in _project_settings(root, config).items()
                    if key.upper() not in held and key.upper() not in listed})
        inherited = env.get('PYTHONPATH')
        env['PYTHONPATH'] = os.pathsep.join(
            [*(str(root.joinpath(*entry.split('/'))) for entry in config.get('pythonpath', ())), str(root),
             *([inherited] if inherited else [])])
        if approved_scope:
            env[_APPROVED_TEST_FILES] = json.dumps([sys.platform, sorted(paths)])
    env[_LAUNCH_REQUEST] = json.dumps((binding(paths), workers, str(_plugin_file(root, config).resolve())))
    env.pop(_PACKAGE_ALIAS, None)
    folderPackage = config['packagePrefix'][:-1]
    if folderPackage and config['packageName'] != folderPackage:
        env[_PACKAGE_ALIAS] = json.dumps([config['packageName'], str(root.joinpath(folderPackage).resolve())])
    try:
        launch_options = {} if project is None else {'project': project['path']}
        done = launch_pytest(args, cwd=str(root), env=env, check=False, stdin=subprocess.DEVNULL, watch=watch,
                             **launch_options)
        if project and interpreted.selected_python(config, root) != project:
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
    """Return ``({path: {'outcome', 'skipped', 'seconds'[, 'skips']}}, '')``, or ``(None, why)`` to record nothing.

    ``skips`` maps each skipped, ``xfailed`` or ``xpassed`` case of a file to its outcome, the phase that
    skipped, the reason and the observed source, when the plug-in described every one of them.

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
    markExpr = mark_expr(config) if markExpr is None else markExpr
    if isinstance(status, bool) or status not in (0, 1, 5):
        return None, f'pytest exited with status {status}'
    marked_empty = measured is not None and markExpr != mark_expr(config)
    if status == 5 and not (results is not None and not results['collected'] and paths and (
            marked_empty or all(path in results['collectSkips'] for path in paths))):
        return None, f'pytest exited with status {status}'  # status 5 only when every file skipped itself
    if results is None:
        return None, 'the plugin wrote no usable results'
    why = _admit(root, results, workers, markExpr, config=config, measured=measured)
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
            if markExpr != mark_expr(config):
                continue  # the marker hid every test of this file: nothing to say about it
        else:
            anyFailed = anyFailed or result['outcome'] == 'fail'
        result['seconds'] = float(sum(results['seconds'].get(i, 0.0) for i in collected))
        folded[path] = with_skips(path, result, results['skipDetails'])
    if lost:
        return folded, ''
    if status == 1 and not anyFailed:
        return None, 'pytest reported a failure that no file in the results shows'
    if status == 0 and anyFailed:
        return None, 'pytest exited with status 0 but a file failed in the results'
    return folded, ''


def _admit(root, results, workers, markExpr, *, config, measured):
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


def progress_evidence(folder, header, *, workers, package_mode):
    """Assemble a results-shaped record (``_valid_results``) from the progress header and every worker's report.

    Return None while a worker has not yet reported; raise ``ValueError`` when the header or a report is not usable.

    Promises:
    - Return the assembled record only when every expected worker has reported, and None before that.
    - Raise ``ValueError`` for a header or worker report that fails the plug-in's results shape.
    """
    try:
        names = sorted(path.name for path in folder.iterdir() if _WORKER_REPORT.fullmatch(path.name))
        if workers is not None and len(names) < workers:
            return None
        reports = {name[len('worker-'):-len('.json')]: read_json(folder / name, _RESULTS_LIMIT) for name in names}
        results = {
            'plugin': header['plugin'], 'packageFile': header['packageFile'],
            'workerFiles': [report['packageFile'] for report in reports.values()], 'workersMissing': 0,
            'workerCollections': {worker: report['collected'] for worker, report in reports.items()},
            'workerPlugins': {worker: report['plugin'] for worker, report in reports.items()},
            'distribution': header['distribution'], 'options': header['options'],
            'collected': sorted({i for report in reports.values() for i in report['collected']}),
            'collectErrors': [], 'collectSkips': [], 'outcomes': {}, 'seconds': {}, 'skipDetails': {},
            'environment': header['environment']['environment'],
            'workerEnvironment': [report['environment'] for report in reports.values()],
        }
        if not package_mode:
            results['codeFiles'] = header['codeFiles']
            results['workerCodeFiles'] = [report['codeFiles'] for report in reports.values()]
    except (OSError, KeyError, TypeError, AttributeError):
        results = None
    results = _valid_results(results)
    if results is None:
        raise ValueError('the progress header or a worker report is not usable')
    return results


def progress_check(line, result, evidence, workers):
    """Return a passing file's ``result`` with its skips, or None when its node ids or collection do not match.

    Promises:
    - Return None unless every collected node id lies under the line's own file and, with ``-n``, the file's cases
      equal what the workers collected for it.
    """
    path, collected = line['path'], line['collected']
    if not (all(i.split('::', 1)[0] == path for i in collected)
            and (workers is None or sorted(collected) == [i for i in evidence['collected']
                                                          if i.split('::', 1)[0] == path])):
        return None
    skips = line.get('skips', {})
    return with_skips(path, result, skips if isinstance(skips, dict) else {})


def _execute(unit):
    """Start pytest once on the unit's files (the row's own run: pytest selects and reports for itself)."""
    options, launch = dict(unit.options), unit.launch
    names = [name for name, _ in unit.files]
    if 'project_python' in launch.runtime:
        launch.verified.add(_plugin_file(launch.root, launch.config).relative_to(launch.root).as_posix())
    return start_pytest(launch.root, names, options.pop('workers'), options.pop('mark', None), config=launch.config,
                        bound=launch.runtime, **options)


# ---------------------------------------------------------------------------
# What the core asks of the Python runner (``languages/__init__.py`` describes each name)
# ---------------------------------------------------------------------------

keeps_identity = True  # the core stores this identity's stamp whole and asks ``recheck_identity``
applies_marks = True  # the runner honors ``mark``, so its canaries may split by program marker
requires_settings = True  # an entry always carries settings, so ``validate_settings`` always runs
program_keys = frozenset({'pytest_config', 'python_interpreter', 'watched_distributions', 'skip_plugin',
                          'guard_marker', 'host_marker'})
moved_keys = program_keys | {'canary', 'canary_folders'}  # the keys an older table kept at its top level
clerical_keys = frozenset({'canaries', 'canary_folders', 'host_marker', 'python_interpreter', 'watched_distributions'})
root_file_keys = frozenset({'pytest_config'})  # entry keys that name a settings file in the checkout root
marker_keys = frozenset({'guard_marker'})  # entry keys naming a mark the table's other markers must differ from
init_defaults = test_graph_initialize.init_defaults  # what ``init`` writes for Python
_PARSE_LIMIT = 1024 * 1024
_FRESH = {}  # project Python binding -> the watched measurement just observed, for a stamp that cannot be replayed


def _entry(config):
    return config.get('plugins', {}).get('python', {})


def project_inputs(entry):
    """Name the tracked Python interpreter that affects the Python tests' results.

    Promises:
    - Return the entry's ``python_interpreter`` when it is a checkout-relative path with a ``/``, or an empty set.
    """
    value = entry.get('python_interpreter', '')
    return {value} if '/' in value and not os.path.isabs(value) else set()


def validate_settings(entry):
    """Check the Python entry's own keys as data.

    Promises:
    - Refuse an entry with no ``pytest_config`` file name in the root, a ``python_interpreter`` that is not a plain
      program name or checkout-relative path, a ``watched_distributions`` that is not distinct lower-case names, and
      a marker or plugin name that is not an identifier.
    """
    if 'pytest_config' not in entry:
        raise ValueError('plugins.python.pytest_config: name a configuration file for the Python tests')
    if len(test_graph_config.config_path(entry['pytest_config'], 'pytest_config')) != 1:
        raise ValueError('pytest_config: must be a file name in the root')
    if 'python_interpreter' in entry:
        value = entry['python_interpreter']
        if not isinstance(value, str) or not value or len(value) > 100 or not value.isprintable():
            raise ValueError('python_interpreter: use a printable program name or path')
        if len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
            raise ValueError('python_interpreter: network paths are not allowed')
        if not os.path.isabs(value) and ('\\' in value or ':' in value
                                         or any(part in ('', '.', '..') for part in value.split('/'))):
            raise ValueError('python_interpreter: use a plain checkout-relative path')
    key = 'watched_distributions'
    watched = entry.get(key, [])
    if not isinstance(watched, list) or len(watched) > 32:
        raise ValueError(f'{key}: must be a list of at most 32 names')
    for value in watched:
        test_graph_config.config_text(value, key, r'[a-z][a-z0-9_]*')
    if len(set(watched)) != len(watched):
        raise ValueError(f'{key}: names must be unique')
    for key in ('skip_plugin', 'guard_marker', 'host_marker'):
        test_graph_config.config_text(entry.get(key, ''), key, test_graph_config.IDENTIFIER, empty=True)


def _project_settings(root, config):
    """Return the project's settled declared settings as ``CAIRN_SETTING_<NAME>``, or raise ``ValueError``."""
    kernel = test_graph_paths.session_kernel()
    try:
        return kernel.project_setting_variables(config.get('environment_root', root))
    except kernel.LifecycleError as error:
        raise ValueError(str(error)) from None


def execution_environment(root, *, config):
    """Assemble the pytest environment for a release candidate.

    Promises:
    - Drop fixed launch controls and the additional inherited names the project lists.
    - Apply only settled environment settings that survive those drops, and each settled recorded folder as
      ``CAIRN_FOLDER_<NAME>``. Keep invocation overrides.
    - Pass a project's declared settings only as ``CAIRN_SETTING_<NAME>``, never under their own names; a malformed
      declared list raises ``ValueError`` with its one-line refusal.
    - Set controlled bytecode, user-site and import-path values for the candidate.
    """
    excluded = {'PWD', 'OLDPWD', 'SHLVL', '_', 'CAIRN_RELEASE_GATE_ACTIVE', 'CAIRN_FULL_SUITE',
                'CAIRN_APPROVED_TEST_FILES'}
    excluded.update(key.upper() for key in config.get('release_env_drop', ()))
    prefixes = ('PYTEST_', 'PYTHON', 'CAIRN_NATIVE_RUN_')

    def allowed(key):
        name = key.upper()
        return name not in excluded and not name.startswith(prefixes)

    env = {key: value for key, value in os.environ.items() if allowed(key)}
    kernel = test_graph_paths.session_kernel()
    try:
        recorded = kernel.read_environment(root)
    except kernel.LifecycleError as error:
        raise ValueError(str(error)) from None
    built_in = recorded.get('settings', {})
    named = {**{name: entry for name, entry in built_in.items() if name.startswith('CAIRN_')},  # a declared name never does
             **{f'CAIRN_FOLDER_{name.upper()}': entry for name, entry in recorded.get('folders', {}).items()}}
    overrides = {key.upper() for key in env}
    for key, entry in named.items():
        if allowed(key) and key.upper() not in overrides and entry['state'] == 'settled' and isinstance(entry['value'], str):
            env[key] = entry['value']
    for key, value in _project_settings(root, config).items():
        if allowed(key) and key.upper() not in overrides:
            env[key] = value
    sources = [str(root / path) for path in config.get('pythonpath', ())]
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=os.pathsep.join([*sources, str(root)]), PYTHONNOUSERSITE='1')
    return env


def _settings_hash(root, config):
    """Return the SHA-256 of the entry's ``pytest_config`` file in ``root`` (of nothing, if it is absent or unreadable).

    When the file is named exactly ``pyproject.toml`` the hash covers the parsed ``tool.pytest`` table whole
    (it holds ``ini_options`` when present), as sorted JSON; so ``[tool.pytest]`` edits change this hash and other
    sections change nothing. Otherwise it hashes the file bytes.
    """
    settings = _entry(config).get('pytest_config')
    if settings is None:
        return hashlib.sha256(b'').hexdigest()
    try:
        if settings == 'pyproject.toml':
            raw = test_graph_paths.file_service().read_regular_bytes(
                Path(root) / 'pyproject.toml', _PARSE_LIMIT, root=Path(root), follow_links=True)
            tool = tomllib.loads(raw.decode('utf-8')).get('tool')
            table = tool.get('pytest') if isinstance(tool, dict) else None
            return hashlib.sha256(json.dumps(table, sort_keys=True, default=str).encode('utf-8')).hexdigest()
        return hashlib.sha256((Path(root) / settings).read_bytes()).hexdigest()
    except (OSError, ValueError, RecursionError, MemoryError):
        return hashlib.sha256(b'').hexdigest()


def _startup_refusal(root, config):
    """Recognize settings that could redirect or remove the launch guard before pytest calls it."""
    entry = _entry(config)
    if 'pytest_config' not in entry:
        return 'pytest_config is required to run Python tests'
    path = root / entry['pytest_config']
    disabled = 'no:' + plugin_module(config)
    try:
        settings = marks.pytest_settings(path)
        allowed = {root.resolve(), *(root.joinpath(*item.split('/')).resolve()
                                     for item in config.get('pythonpath', ()))}
        if any((path.parent / item).resolve() not in allowed for item in marks.setting_args(settings, 'pythonpath')):
            return 'pytest pythonpath may only name the checkout root or the table\'s pythonpath folders'
        args = marks.setting_args(settings, 'addopts')
        if any(arg.startswith(('-o', '--override-ini')) or arg.removeprefix('-p').strip() == disabled
               for arg in args):
            return 'pytest settings may not override configuration or disable the graph plugin'
    except (AttributeError, TypeError, ValueError, OSError, RecursionError, MemoryError):
        return 'pytest startup settings could not be verified'
    return ''


def launch_refusal(root, *, config, workers):
    """Return why a launch must not start, or ``''``.

    Promises:
    - Refuse a tool folder that is no module path, pytest settings that could redirect or remove the launch guard,
      and ``-n`` when the Python that would run the tests cannot import pytest-xdist.
    - Start no program unless a project Python is selected, ``-n`` is asked for and no recorded identity stands for it
      (a passive command supplies one in ``config['identities']``).
    """
    try:
        plugin_module(config)
        why = _startup_refusal(Path(root), config)
    except ValueError as error:
        return str(error)
    if why or workers is None:
        return why
    try:
        project = _project_python(root, config)
        if project is None:
            found = importlib.util.find_spec('xdist') is not None
        elif 'python' in config.get('identities', {}):
            return ''
        else:
            found = observe_project_python(root, config, project)['xdist']
    except (ValueError, OSError, RuntimeError) as error:
        return test_graph_paths.display(str(error))
    if found:
        return ''
    python = 'the Python running the test graph' if project is None else "the project's Python"
    path = sys.executable if project is None else project['path']
    return (f'-n needs pytest-xdist, and {python} ({test_graph_paths.display(str(path))}) cannot import it. '
            'Run without -n, or install pytest-xdist in that Python.')


def _watched(config):
    return config.get('plugins', {}).get('python', {}).get('watched_distributions', ())


def _measure_environment(config):
    observation = test_graph_environment.observe(_watched(config))
    if observation is None:
        raise ValueError('watched distribution metadata could not be verified')
    measured = observation['measurement']
    reason = test_graph_environment.check_observation(observation, measured)
    if reason:
        raise ValueError(reason)
    return measured


def _project_python(root, config):
    """Return the selected project Python (path and binding), or None for the tools' Python."""
    return interpreted.selected_python(config, root)


def _python_install_prefixes(project):
    """Installation prefixes to which a saved scheme path may refer."""
    launch, target = project['path'].parent.resolve(), project['target'].parent
    return launch, launch.parent, target, target.parent


def _python_root(parts, prefixes):
    """Resolve a relative scheme descriptor without following path aliases or leaving its installation."""
    if not (isinstance(parts, list) and len(parts) == 2 and type(parts[0]) is int and 0 <= parts[0] < len(prefixes)
            and isinstance(parts[1], str) and len(parts[1]) <= 240 and '\\' not in parts[1]):
        raise ValueError('unusable project Python installation root')
    parent = prefixes[parts[0]]
    names = parts[1].split('/')
    if (parent == parent.parent or names[-1].casefold() not in ('site-packages', 'dist-packages')
            or any(name in ('', '.', '..') or not name.isprintable() or ':' in name for name in names)):
        raise ValueError('unusable project Python installation root')
    path = parent.joinpath(*names)
    if test_graph_paths.file_service().path_has_link(path, root=parent) or path.resolve() != path:
        raise ValueError('the project Python installation root changed')
    return path


def _capture_project_python(config, project, observed):
    """Store version and package-scheme descriptors without storing names from the host filesystem."""
    prefixes = _python_install_prefixes(project)
    paths = []
    for entry in observed['measurement']['roots']:
        root = Path(entry)
        for index, prefix in enumerate(prefixes):
            if root != prefix and root.is_relative_to(prefix):
                parts = [index, root.relative_to(prefix).as_posix()]
                try:
                    usable = _python_root(parts, prefixes) == root
                except (OSError, RuntimeError, ValueError):
                    continue
                if usable:
                    paths.append(parts)
                    break
        else:
            paths = None
            break
    return {'binding': project['binding'], 'version': observed['version'], 'roots': paths,
            'tools_python': f'{sys.version_info.major}.{sys.version_info.minor}', 'settings': config['settingsHash']}


def _replay_project_python(project, config, stamp):
    """Recheck a recorded interpreter and its current watched metadata without executing it."""
    if not (isinstance(stamp, dict) and set(stamp) == {'binding', 'version', 'roots', 'tools_python', 'settings'}
            and isinstance(stamp['version'], str) and re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,3}){2}', stamp['version'])
            and isinstance(stamp['roots'], list) and len(stamp['roots']) <= 4
            and stamp['settings'] == config['settingsHash']):
        raise ValueError('there is no matching project Python observation')
    if project is None or project['binding'] != stamp['binding']:
        raise ValueError('project Python changed since its last observation')
    prefixes = _python_install_prefixes(project)
    roots = [_python_root(parts, prefixes) for parts in stamp['roots']]
    watched = _watched(config)
    if bool(watched) != bool(roots) or len(roots) != len(set(roots)):
        raise ValueError('the project Python observation has no usable installation roots')
    return test_graph_environment.measure_roots(watched, roots)


def _identity(root, config, stamp, measured):
    """Build Python's identity: the running runner files, the project observation (``stamp``) and the watched measurement.

    The runner files are hashed where this code runs (the tool folder holding this file), so a project whose own tool
    folder is elsewhere, such as a test fixture, still binds them; in a project the two are the same files.
    """
    found = dict(interpreted.project_facts(interpreted.selected_python(config, root)))
    found.update(shared.source_hashes(test_graph_paths.tool_folder(), {'toolFolder': ''},
                                      interpreted=interpreted.INTERPRETED_PATH, bridge=_BRIDGE_PATH))
    found['settings'] = _settings_hash(root, config)
    try:
        found['pytest'] = metadata.version('pytest')
    except metadata.PackageNotFoundError:
        found['pytest'] = 'absent'
    if _watched(config):
        found['watched'] = test_graph_environment.identity(measured)
    found['stamp'] = stamp
    return found


def identity(root, *, config):
    """Return the hashes of this runner and the shared layers, its settings, the tools' pytest, and what its Python is.

    Promises:
    - Bind the running runner files and shared layers, the settings file, the tools' installed pytest version and
      the watched distributions.
    - With a project Python, keep its observation (``stamp``) whole: observe it now unless ``config['identities']``
      already holds a recorded one, which is only replayed without starting the program. A recorded ``None`` gives
      the stamp ``'unmeasured'``, which no accepted environment matches.
    - Raise ``ValueError`` when the project Python changed since the observation.
    """
    project = _project_python(root, config)
    if project is None:
        return _identity(root, config, None, _measure_environment(config) if _watched(config) else None)
    saved = config.get('identities', {})
    if 'python' in saved:
        record = saved['python']
        stamp = record.get('stamp') if isinstance(record, dict) else None
        if not isinstance(stamp, dict):
            return _identity(root, config, 'unmeasured', None)
        return _identity(root, config, stamp, _replayed(project, config, stamp))
    observed = observe_project_python(root, config, project)
    stamp = _capture_project_python(config, project, observed)
    measured = observed['measurement']
    if stamp['roots'] is not None and measured != _replay_project_python(project, config, stamp):
        raise ValueError('the project Python watched distributions changed during measurement')
    if stamp['roots'] is None:
        _FRESH[project['binding']] = measured
    return _identity(root, config, stamp, measured)


def _replayed(project, config, stamp):
    """Return the watched measurement of a recorded project Python: replayed, or the last fresh one if it cannot be."""
    if stamp['roots'] is None:
        if project['binding'] != stamp['binding'] or project['binding'] not in _FRESH:
            raise ValueError('project Python changed since its last observation')
        return _FRESH[project['binding']]
    return _replay_project_python(project, config, stamp)


def recheck_identity(root, record, *, config):
    """Return the identity a recorded one still stands for, or None, without starting a program.

    Promises:
    - Replay a project Python's recorded observation only when the executable's binding and the settings hash are
      unchanged and its watched package metadata can be read passively; otherwise return None.
    - With the tools' Python, measure the identity again.
    """
    try:
        project = _project_python(root, config)
        if project is None:
            return _identity(root, config, None, _measure_environment(config) if _watched(config) else None)
        stamp = record.get('stamp') if isinstance(record, dict) else None
        if not (isinstance(stamp, dict) and stamp.get('binding') == project['binding']
                and stamp.get('settings') == config['settingsHash']):
            return None
        return _identity(root, config, stamp, _replay_project_python(project, config, stamp))
    except (OSError, RuntimeError, ValueError):
        return None


def _measured(root, config):
    """Return the watched measurement an ordinary run's reports must match."""
    project = _project_python(root, config)
    if project is None:
        return _measure_environment(config)
    record = config.get('identities', {}).get('python')
    stamp = record.get('stamp') if isinstance(record, dict) else None
    if not isinstance(stamp, dict):
        raise ValueError('there is no project Python observation to check the run against')
    return _replayed(project, config, stamp)


def admit_evidence(root, results, workers, markExpr, *, config):
    """Return why the plugin's origin, worker, environment and option evidence is refused, or ''.

    Promises:
    - Check an ordinary run's evidence against the environment this command measured (see ``fold_results``).
    """
    try:
        measured = _measured(root, config)
    except (OSError, RuntimeError, ValueError) as error:
        return test_graph_paths.display(str(error))
    return _admit(root, results, workers, markExpr, config=config, measured=measured)


ROW = interpreted.Row('python', 'pytest', None, None, None, _BRIDGE_PATH, None, None,
                      execute=_execute)


def run(root, paths, *, config, workers=None, mark=None, **options):
    """Start pytest once on ``paths``; return ``(exit status, parsed results or None)``."""
    return interpreted.run(ROW, root, paths, config=config, workers=workers, mark=mark, **options)


def fold(root, paths, status, raw, *, config, workers=None, mark=None, release=False, **options):
    """Return the per-file rows of a pytest run, or ``(None, why)`` to record nothing (see ``fold_results``).

    An ordinary run (not ``release``) is checked against the environment this command measured.
    """
    try:
        measured = None if release else _measured(root, config)
    except (OSError, RuntimeError, ValueError) as error:
        return None, test_graph_paths.display(str(error))
    return fold_results(root, paths, status, raw, workers, mark, config=config, measured=measured, **options)
