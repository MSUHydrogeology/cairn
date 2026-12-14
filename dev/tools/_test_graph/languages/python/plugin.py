# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Pytest hooks for the promise graph: write what happened to a results file.

``test_graph.py run`` starts pytest with ``-p <this module> --graph-results <file>``
and either ``--graph-package <name>`` or one ``--graph-code-root <name>`` per top-level code root.
This plugin observes pytest without importing code under test. It runs in the controller
and workers, which send their import reports through ``workeroutput``. At the end of
the session it writes one JSON file with:

* its own ``__file__`` and any package origin, or the module files and search paths
  Python used under each named code root;
* the option values that could hide tests (``keyword``, ``markexpr``, ``deselect``,
  ``maxfail``, ``lf``, ``stepwise``, ``ignore``, ``ignore_glob``);
* every collected node id, the nodes that failed to collect, the nodes that skipped themselves
  while being collected (a module-level skip), and each test's final
  outcome, folded from its setup, call and teardown reports: ``passed``, ``failed``,
  ``error``, ``skipped``, ``xfailed`` or ``xpassed``. A failure in any phase wins; a test
  whose teardown was never reported has no outcome at all;
* for each test whose outcome is ``skipped``, ``xfailed`` or ``xpassed``, that outcome, the phase
  that skipped, the reason and the observed skip source (``skipDetails``).

With ``--graph-progress <file>``, results also arrive while pytest runs: each worker writes
``worker-<id>.json`` (its origins and environment) beside that file when its collection finishes, and the controller
appends one JSON line to the file as soon as every collected test of a file has its final
outcome, after one header line (its own origins, environment and options).

The runner decides what any of it means; nothing here is trusted by itself.

Promises:
- The plug-in observes collection and outcomes without selecting tests or
  importing code under test. A failure in setup, call or teardown wins.
- The results identify the plug-in source and import origins for the chosen
  package or named code roots. In parallel, each worker sends its origins and
  the controller writes the combined report. Search locations for namespace
  modules are included alongside ordinary module paths.
- Each skipped, ``xfailed`` or ``xpassed`` test's outcome, skip phase, reason and observed source
  are reported with the results and with its file's progress line.
- Release spot checks shuffle the collected cases with the supplied seed and keep the same case set.
- With a progress file, a test file's line is written once, only after every
  collected test of that file has a final outcome; a write that fails stops
  the progress lines and never fails the run.
- When the runner names a package whose import name differs from its folder,
  that one name resolves to the folder in the checkout under test, ahead of any
  installed copy; nothing is imported by the plug-in itself.
"""
import hashlib
import importlib.util
import json
import os
import random
import runpy
import stat
import sys
from pathlib import Path

import pytest
from _pytest import skipping as _pytest_skipping

from . import environment as test_graph_environment

_ACTIVE = {}  # the one session's state; empty in an xdist worker or when no results file was asked for
_OPTIONS = ('keyword', 'markexpr', 'deselect', 'maxfail', 'lf', 'stepwise', 'ignore', 'ignore_glob')
_LAUNCH_REQUEST = 'CAIRN_GRAPH_LAUNCH_REQUEST'
_PACKAGE_ALIAS = 'CAIRN_GRAPH_PACKAGE_ALIAS'  # JSON [import name, package folder], set by the runner


class _PackageAlias:
    """Find one package under its import name in a folder of another name (setuptools ``package-dir``)."""

    def __init__(self, name, folder):
        self.name, self.folder = name, folder

    def find_spec(self, fullname, path=None, target=None):
        """Return the package's spec for its import name only; its modules then load from its folder."""
        if fullname != self.name:
            return None
        return importlib.util.spec_from_file_location(
            fullname, os.path.join(self.folder, '__init__.py'), submodule_search_locations=[self.folder])


def _install_package_alias():
    """Put the runner's package alias first on ``sys.meta_path``, before conftest files can import it."""
    raw = os.environ.get(_PACKAGE_ALIAS)
    if not raw or any(isinstance(finder, _PackageAlias) for finder in sys.meta_path):
        return
    name, folder = json.loads(raw)
    sys.meta_path.insert(0, _PackageAlias(name, folder))


_install_package_alias()


def pytest_addoption(parser):
    """Add the option that names the results file.

    Promises:
    - Register the ``--graph-*`` options the runner passes; add no other option.
    """
    parser.getgroup('graph').addoption(
        '--graph-results', action='store', default=None, dest='graph_results',
        help='file the promise graph plugin writes its results to')
    parser.getgroup('graph').addoption(
        '--graph-package', action='store', default=None, dest='graph_package',
        help='import name of the package whose origin the promise graph plugin reports')
    parser.getgroup('graph').addoption(
        '--graph-code-root', action='append', default=[], dest='graph_code_roots',
        help='top-level import name of a code root whose loaded modules the promise graph plugin reports')
    parser.getgroup('graph').addoption(
        '--graph-release-launch', action='store_true', default=False,
        dest='graph_release_launch',
        help='mark a serial release launch, in which the shuffle seed applies')
    parser.getgroup('graph').addoption(
        '--graph-shuffle-seed', type=int, default=None, dest='graph_shuffle_seed',
        help='shuffle the collected cases for a release spot check')
    parser.getgroup('graph').addoption(
        '--graph-workers', type=int, default=0,
        help='worker count requested by the graph runner')
    parser.getgroup('graph').addoption(
        '--graph-watched-distribution', action='append', default=[], dest='graph_watched_distributions',
        help='installed distribution whose identity the graph reports')
    parser.getgroup('graph').addoption(
        '--graph-progress', action='store', default=None, dest='graph_progress',
        help='file the promise graph plugin appends per-file progress to while pytest runs')
    parser.getgroup('graph').addoption(
        '--graph-tool-folder', action='store', default=None, dest='graph_tool_folder',
        help='the folder that holds the Cairn tools; a worker loads the session kernel from it to write its report')


def session_kernel(folder):
    """The session kernel from the tool folder the runner named: refused when the folder is missing or a link.

    Promises:
    - Return the session kernel loaded from the tool folder the runner named.
    - Raise ``OSError`` for a missing folder and ``RuntimeError`` for a folder
      that is a link or not a plain folder.
    """
    info = os.lstat(folder)  # raises for a missing folder; the worker then writes no report
    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode) or getattr(
            info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0):
        raise RuntimeError('the tool folder is not a plain folder')
    api = runpy.run_path(str(Path(folder) / 'tool_startup.py'))
    return api['load_package'](Path(folder), '_session', '_cairn_graph_plugin_session')


def _check_launch_targets(args, options):
    """Check pytest's parsed file arguments against the attached launch request."""
    raw = os.environ.get(_LAUNCH_REQUEST)
    if raw is None:
        return None
    expected, workers, plugin = json.loads(raw)
    if workers and not hasattr(options, 'numprocesses'):
        raise pytest.UsageError(
            '-n needs pytest-xdist, but pytest did not load it. Check that pytest-xdist is installed, '
            'plug-in autoloading is on, and pytest settings allow it. Or run without -n.')
    actual = hashlib.sha256(json.dumps(list(args), sort_keys=True).encode('utf-8')).hexdigest()
    if actual != expected:
        raise pytest.UsageError('pytest file arguments did not match the files the graph asked for')
    if options.pyargs:
        raise pytest.UsageError('pytest has --pyargs set. Remove it so the graph can run files.')
    if not options.graph_results:
        raise pytest.UsageError("the graph's results option did not reach pytest")
    loaded = str(Path(__file__).resolve())
    if loaded != plugin:
        raise pytest.UsageError(f'pytest loaded the graph plug-in from {loaded!a}. Expected {plugin!a}.')
    return workers or 0


def _check_controller_topology(options, requested, *, bound):
    """Check the controller before setup and again before worker launch."""
    count = getattr(options, 'numprocesses', None)
    old_load = getattr(options, 'distload', False)
    dist = 'load' if old_load else getattr(options, 'dist', 'no')
    transports = getattr(options, 'tx', None)
    distributed = count not in (None, 0) or (count is None and dist != 'no' and bool(transports))
    if bound:
        cap = getattr(options, 'maxprocesses', None)
        if (transports or getattr(options, 'px', None) or old_load
                or cap not in (None, 0) and cap < requested
                or (not requested and (count not in (None, 0) or dist != 'no'))):
            raise pytest.UsageError('pytest worker mode did not match the graph request')
    if (getattr(options, 'looponfail', False)
            or (requested == 0 and distributed)
            or (requested != 0 and (count != requested or dist != 'load'))):
        raise pytest.UsageError('pytest worker mode did not match the graph request')


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_load_initial_conftests(early_config, args):
    """Check file arguments and requested topology before importing setup."""
    options = early_config.known_args_namespace
    workers = _check_launch_targets(options.file_or_dir, options)
    if workers is not None and not hasattr(early_config, 'workerinput'):
        _check_controller_topology(options, workers, bound=True)
    return (yield)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_cmdline_main(config):
    """Refuse unrequested worker modes before xdist can launch them."""
    options = config.option
    bound_workers = _check_launch_targets(config.args, options)
    if config.getoption('graph_results') and not hasattr(config, 'workerinput'):
        requested = config.getoption('graph_workers')
        if bound_workers is not None and bound_workers != requested:
            raise pytest.UsageError('pytest worker mode did not match the graph request')
        _check_controller_topology(options, requested, bound=bound_workers is not None)
    return (yield)


def pytest_configure(config):
    """Start collecting, in the controller only."""
    if hasattr(config, 'workerinput') or not config.getoption('graph_results'):
        return
    _ACTIVE['state'] = {
        'collected': set(), 'errors': set(), 'skips': set(), 'tests': {},
        'workerFiles': [], 'workerCodeFiles': [], 'workersMissing': 0,
        'workerCollections': {}, 'workerPlugins': {}, 'workerEnvironment': [],
        'config': config, 'progress': config.getoption('graph_progress'), 'header': False,
        'byFile': {}, 'indexed': -1, 'done': set(), 'shuffled': False}


def pytest_collection_finish(session):
    """Note the collected node ids (without xdist); a worker writes its origin report to the progress folder.

    Promises:
    - Record the collected node ids for the active run.
    - In a worker, write its origin report to the progress folder. On any write
      failure write nothing and do not raise, so the runner saves no results.
    """
    state = _ACTIVE.get('state')
    if state is not None:
        state['collected'].update(item.nodeid for item in session.items)
    config = session.config
    progress = config.getoption('graph_progress', None)
    folder = Path(progress).parent if progress else None
    workerinput = getattr(config, 'workerinput', None)
    if folder and workerinput is not None:
        report = dict(_origin_report(config), collected=sorted(item.nodeid for item in session.items))
        try:
            session_kernel(config.getoption('graph_tool_folder')).write_replacing(
                Path(folder) / f"worker-{workerinput['workerid']}.json",
                json.dumps(report, allow_nan=False).encode('utf-8'))
        except (OSError, KeyError, TypeError, ValueError, RuntimeError):
            pass  # the runner then has no complete set of reports and saves nothing before the end


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_collection_modifyitems(session, config, items):
    """Apply the release spot-check seed once, in a release launch.

    Promises:
    - Preserve the case set while ordering a release spot check by its seed.
    """
    state = _ACTIVE.get('state')
    seed = config.getoption('graph_shuffle_seed')
    if (state is not None and not state['shuffled'] and seed is not None
            and config.getoption('graph_release_launch')):
        state['shuffled'] = True
        random.Random(seed).shuffle(items)
    yield


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_node_collection_finished(node, ids):
    """Note the node ids a worker collected (with xdist, the controller does not collect)."""
    state = _ACTIVE.get('state')
    if state is not None:
        worker = str(node.gateway.id)
        state['workerCollections'][worker] = sorted(ids)
        state['collected'].update(ids)


@pytest.hookimpl(optionalhook=True)
def pytest_testnodedown(node, error):
    """Note where a finished worker imported the package from; a worker that said nothing is counted."""
    state = _ACTIVE.get('state')
    if state is None:
        return
    output = getattr(node, 'workeroutput', None) or {}
    if error is None and 'boardPackageFile' in output and 'boardPlugin' in output:
        state['workerPlugins'][str(node.gateway.id)] = output['boardPlugin']
        state['workerFiles'].append(output['boardPackageFile'])
        state['workerEnvironment'].append(output.get('boardEnvironment'))
        if 'boardCodeFiles' in output:
            state['workerCodeFiles'].append(output['boardCodeFiles'])
    else:
        state['workersMissing'] += 1


def pytest_collectreport(report):
    """Note a node that failed to collect, and a node that skipped itself while being collected."""
    state = _ACTIVE.get('state')
    if state is not None and report.failed:
        state['errors'].add(report.nodeid)
    elif state is not None and report.skipped:
        state['skips'].add(report.nodeid)


def _skip_source(item, call):
    """Return observed provenance for an actual pytest skip, if known."""
    excinfo = getattr(call, 'excinfo', None)
    if excinfo is None or type(excinfo.value) is not pytest.skip.Exception:
        return None

    frames = []
    current = excinfo.value.__traceback__
    while current is not None:
        frames.append(current)
        current = current.tb_next

    if (call.when == 'setup'
            and any(frame.tb_frame.f_code is
                    _pytest_skipping.pytest_runtest_setup.__code__
                    for frame in frames)):
        return {'kind': 'mark'}

    skip_call = pytest.skip.__call__.__code__
    skip_index = next((index for index, frame in enumerate(frames)
                       if frame.tb_frame.f_code is skip_call), None)
    if skip_index is None or skip_index == 0:
        return None

    caller = frames[skip_index - 1]
    try:
        root = Path(item.config.rootpath).resolve()
        source = Path(caller.tb_frame.f_code.co_filename).resolve()
        relative = source.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return None
    if not source.is_file() or caller.tb_lineno < 1:
        return None
    return {'kind': 'call', 'path': relative.as_posix(),
            'line': caller.tb_lineno}


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """Attach skip provenance from pytest's already captured exception."""
    report = yield
    report._graph_skip_source = _skip_source(item, call)
    return report


def pytest_runtest_logreport(report):
    """Fold each phase's report into the test's record."""
    state = _ACTIVE.get('state')
    if state is None:
        return
    test = state['tests'].setdefault(
        report.nodeid, {'failed': None, 'seen': set(), 'call': None, 'setupSkip': None, 'seconds': 0.0,
                        'skip': None})
    if report.when in ('setup', 'call') and (report.skipped or hasattr(report, 'wasxfail')):
        test['skip'] = _skip_report(report)
    test['seen'].add(report.when)
    test['seconds'] += max(float(getattr(report, 'duration', 0.0) or 0.0), 0.0)
    wasXfail = hasattr(report, 'wasxfail')
    if report.failed and test['failed'] is None:
        test['failed'] = 'failed' if report.when == 'call' else 'error'
    if report.when == 'call':
        if report.skipped:
            test['call'] = 'xfailed' if wasXfail else 'skipped'
        elif report.passed:
            test['call'] = 'xpassed' if wasXfail else 'passed'
    elif report.when == 'setup' and report.skipped:
        test['setupSkip'] = 'xfailed' if wasXfail else 'skipped'
    if state['progress']:
        _write_progress(state, report.nodeid)


def _write_progress(state, nodeId):
    """Append a file's line once every collected test of it has a final outcome (header line first)."""
    progress = state['progress']
    path = nodeId.split('::', 1)[0]
    if not progress or path in state['done']:
        return
    if state['indexed'] != len(state['collected']):
        byFile = {}
        for collected in state['collected']:
            byFile.setdefault(collected.split('::', 1)[0], []).append(collected)
        state['byFile'], state['indexed'] = byFile, len(state['collected'])
    ids = state['byFile'].get(path)
    tests = state['tests']
    if not ids or any(i not in tests or _final(tests[i]) is None for i in ids):
        return
    state['done'].add(path)
    lines = []
    if not state['header']:
        config = state['config']
        lines.append(dict(_origin_report(config), kind='header', options=_options(config),
                          distribution=getattr(config.option, 'dist', None)))
        state['header'] = True
    lines.append({'kind': 'file', 'path': path, 'collected': sorted(ids),
                  'outcomes': {i: _final(tests[i]) for i in ids}, 'seconds': {i: tests[i]['seconds'] for i in ids},
                  'skips': {i: detail for i in ids if (detail := _skip_details(tests[i])) is not None},
                  'errors': any(error.split('::', 1)[0] == path for error in state['errors'])})
    try:
        with open(progress, 'a', encoding='utf-8') as handle:
            handle.write(''.join(json.dumps(line, allow_nan=False) + '\n' for line in lines))
            handle.flush()
    except (OSError, TypeError, ValueError):
        state['progress'] = None  # no more lines: the runner keeps what it has and the end of the run decides


def _skip_report(report):
    """Return the phase, reason and observed source of one skipping (or expected-failure) report."""
    longrepr = report.longrepr
    if hasattr(report, 'wasxfail'):  # an expected failure's longrepr is its traceback, never its reason
        reason = str(report.wasxfail or '') or None
    elif isinstance(longrepr, (tuple, list)) and len(longrepr) >= 3:  # a list after xdist serialization
        reason = str(longrepr[2])
    elif report.skipped and longrepr is not None:
        reason = str(longrepr)
    else:
        reason = None
    source = getattr(report, '_graph_skip_source', None)
    return {'phase': report.when, 'reason': reason.removeprefix('Skipped: ')[:4096] if reason else None,
            'source': source if isinstance(source, dict) else None}


def _skip_details(test):
    """Return a skipped, ``xfailed`` or ``xpassed`` test's outcome and skip report, or None for any other test."""
    final = _final(test)
    if final not in ('skipped', 'xfailed', 'xpassed'):
        return None
    report = test.get('skip') or {'phase': None, 'reason': None, 'source': None}
    return {'outcome': final, **report}


def _final(test):
    """Return a test's final outcome, or None if it has none (teardown never reported)."""
    if test['failed'] is not None:
        return test['failed']
    if 'teardown' not in test['seen']:
        return None
    return test['call'] or test['setupSkip']


def _origin(name):
    """Return where the package ``name`` was imported from: None if it was not (or no name was given), '' if it has no file."""
    package = sys.modules.get(name) if name else None
    return None if package is None else str(getattr(package, '__file__', None) or '')


def _code_origins(names):
    """Report file and package search paths for each loaded module of a named code root."""
    names = set(names)
    report = {}
    for name, module in sys.modules.copy().items():
        if module is not None and name.partition('.')[0] in names:
            pathFile = getattr(module, '__file__', None)
            report[name] = {
                'file': None if pathFile is None else str(pathFile),
                'paths': [str(location) for location in getattr(module, '__path__', ())],
            }
    return report


def _origin_report(config):
    """Return this process's plug-in file, package or code-root origins and environment observation."""
    namePackage = config.getoption('graph_package')
    ordinary = _LAUNCH_REQUEST in os.environ
    observation = test_graph_environment.observe(config.getoption('graph_watched_distributions')) if ordinary else None
    return {'plugin': str(__file__), 'packageFile': _origin(namePackage),
            'environment': {'plugin': str(__file__), 'environment': observation} if ordinary else None,
            'codeFiles': None if namePackage else _code_origins(config.getoption('graph_code_roots'))}


def _options(config):
    """Return the option values that could hide tests."""
    options = {}
    for name in _OPTIONS:
        value = getattr(config.option, name, None)
        options[name] = list(value) if isinstance(value, (list, tuple)) else value
    return options


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session):
    """Write the results file, or send the import report to the controller from a worker."""
    config = session.config
    namePackage = config.getoption('graph_package')
    ordinary = _LAUNCH_REQUEST in os.environ
    observation = test_graph_environment.observe(config.getoption('graph_watched_distributions')) if ordinary else None
    if hasattr(config, 'workerinput'):
        output = getattr(config, 'workeroutput', None)
        if output is not None:
            output['boardPlugin'] = str(__file__)
            output['boardPackageFile'] = _origin(namePackage)
            if ordinary:
                output['boardEnvironment'] = {'plugin': str(__file__), 'environment': observation}
            if not namePackage:
                output['boardCodeFiles'] = _code_origins(config.getoption('graph_code_roots'))
        return
    state = _ACTIVE.get('state')
    if state is None:
        return
    outcomes, seconds, skipDetails = {}, {}, {}
    for nodeId, test in state['tests'].items():
        final = _final(test)
        if final is not None:
            outcomes[nodeId] = final
        seconds[nodeId] = test['seconds']
        detail = _skip_details(test)
        if detail is not None:
            skipDetails[nodeId] = detail
    options = _options(config)
    results = {
        'plugin': str(__file__),
        'packageFile': _origin(namePackage),
        'workerFiles': state['workerFiles'],
        'workersMissing': state['workersMissing'],
        'workerCollections': state['workerCollections'],
        'workerPlugins': state['workerPlugins'],
        'distribution': getattr(config.option, 'dist', None),
        'options': options,
        'collected': sorted(state['collected']),
        'collectErrors': sorted(state['errors']),
        'collectSkips': sorted(state['skips']),
        'outcomes': outcomes,
        'seconds': seconds,
        'skipDetails': skipDetails,
    }
    if ordinary:
        results['environment'] = observation
        results['workerEnvironment'] = state['workerEnvironment']
    if not namePackage:
        results['codeFiles'] = _code_origins(config.getoption('graph_code_roots'))
        results['workerCodeFiles'] = state['workerCodeFiles']
    with open(config.getoption('graph_results'), 'w', encoding='utf-8') as handle:
        json.dump(results, handle, allow_nan=False)
