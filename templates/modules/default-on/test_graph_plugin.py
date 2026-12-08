# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Pytest hooks for the promise graph: write what happened to a results file.

``test_graph_run.py`` starts pytest with ``-p <this module> --graph-results <file>``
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
  whose teardown was never reported has no outcome at all.

With ``--graph-progress <folder>``, results also arrive while pytest runs: each worker writes
``worker-<id>.json`` (its origins and environment) when its collection finishes, and the controller
appends one JSON line to ``progress.jsonl`` as soon as every collected test of a file has its final
outcome, after one header line (its own origins, environment and options).

The runner decides what any of it means; nothing here is trusted by itself.

Promises:
- The plug-in observes collection and outcomes without selecting tests or
  importing code under test. A failure in setup, call or teardown wins.
- The results identify the plug-in source and import origins for the chosen
  package or named code roots. In parallel, each worker sends its origins and
  the controller writes the combined report. Search locations for namespace
  modules are included alongside ordinary module paths.
- Certification records pytest, collector, callable and loaded plug-in code
  origins where inspect can identify them; unknown test sources remain null.
- With a progress folder, a test file's line is written once, only after every
  collected test of that file has a final outcome; a write that fails stops
  the progress lines and never fails the run.
- A managed VM launch checks the requested temporary base before setup and
  checks that each local worker uses its own child of that base.
- When the runner names a package whose import name differs from its folder,
  that one name resolves to the folder in the checkout under test, ahead of any
  installed copy; nothing is imported by the plug-in itself.
"""
import hashlib
import importlib.util
import json
import inspect
import os
import sys
from pathlib import Path

import pytest
from _pytest import skipping as _pytest_skipping

if __package__:
    from . import test_graph_environment
else:
    import test_graph_environment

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
_VM_BASETEMP = 'CAIRN_VM_PYTEST_BASETEMP'
_PROGRESS_NAME = 'progress.jsonl'


def pytest_addoption(parser):
    """Add the option that names the results file."""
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
        '--graph-certification', action='store_true', default=False,
        dest='graph_certification',
        help='include exact collection and per-phase certification evidence')
    parser.getgroup('graph').addoption(
        '--graph-workers', type=int, default=0,
        help='worker count requested by the graph runner')
    parser.getgroup('graph').addoption(
        '--graph-watched-distribution', action='append', default=[], dest='graph_watched_distributions',
        help='installed distribution whose identity the graph reports')
    parser.getgroup('graph').addoption(
        '--graph-progress', action='store', default=None, dest='graph_progress',
        help='folder the promise graph plugin writes per-file progress to while pytest runs')


def _check_launch_targets(args, options):
    """Check pytest's parsed file arguments against the attached launch request."""
    raw = os.environ.get(_LAUNCH_REQUEST)
    if raw is None:
        return None
    expected, workers, plugin = json.loads(raw)
    actual = hashlib.sha256(json.dumps(list(args), sort_keys=True).encode('utf-8')).hexdigest()
    if (actual != expected or options.pyargs or not options.graph_results
            or str(Path(__file__).resolve()) != plugin):
        raise pytest.UsageError('pytest targets or graph plugin did not match the graph request')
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


def _check_vm_basetemp(options, args):
    expected = os.environ.get(_VM_BASETEMP)
    if expected is None:
        return
    path = Path(expected)
    flags = args[:args.index('--')] if '--' in args else args
    bases = sum(arg == '--basetemp' or arg.startswith('--basetemp=') for arg in flags)
    overrides = getattr(options, 'override_ini', None) or ()
    if (bases != 1 or any(item.partition('=')[0].strip() == 'addopts' for item in overrides)
            or not path.is_absolute() or path.resolve() != path
            or not options.basetemp or Path(options.basetemp) != path
            or getattr(options, 'tx', None) or getattr(options, 'px', None)):
        raise pytest.UsageError('managed VM pytest requires its single private temporary base')


class _DirectTempGuard:
    @pytest.hookimpl(wrapper=True, tryfirst=True)
    def pytest_load_initial_conftests(self, early_config, args):
        _check_vm_basetemp(early_config.known_args_namespace, args)
        if not early_config.pluginmanager.hasplugin(__name__):
            raise pytest.UsageError('managed VM pytest requires the temporary-base plugin')
        return (yield)


def _managed_pytest_main():
    """Start direct managed pytest with a guard that cannot be removed by a plugin-name option."""
    if not os.environ.get(_VM_BASETEMP):
        raise SystemExit('managed VM pytest has no temporary base')
    raise SystemExit(pytest.main(sys.argv[1:], plugins=[_DirectTempGuard(), sys.modules[__name__]]))


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_load_initial_conftests(early_config, args):
    """Check file arguments and requested topology before importing setup."""
    options = early_config.known_args_namespace
    _check_vm_basetemp(options, args)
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
    expected = os.environ.get(_VM_BASETEMP)
    if expected is not None and hasattr(config, 'workerinput'):
        workerBase = Path(expected) / ('popen-' + config.workerinput['workerid'])
        if not config.option.basetemp or Path(config.option.basetemp) != workerBase:
            raise pytest.UsageError('managed VM pytest worker has a different temporary base')
    if hasattr(config, 'workerinput') or not config.getoption('graph_results'):
        return
    _ACTIVE['state'] = {
        'collected': set(), 'errors': set(), 'skips': set(), 'tests': {},
        'workerFiles': [], 'workerCodeFiles': [], 'workersMissing': 0,
        'workerCollections': {}, 'workerPlugins': {}, 'workerEnvironment': [],
        'config': config, 'progress': config.getoption('graph_progress'), 'header': False,
        'byFile': {}, 'indexed': -1, 'done': set()}
    if config.getoption('graph_certification'):
        _ACTIVE['state']['certificate'] = {
            'initial': [], 'deselected': [], 'phases': {}}


def pytest_collection_finish(session):
    """Note the collected node ids (without xdist); a worker writes its origin report to the progress folder."""
    state = _ACTIVE.get('state')
    if state is not None:
        state['collected'].update(item.nodeid for item in session.items)
    config = session.config
    folder = config.getoption('graph_progress', None)
    workerinput = getattr(config, 'workerinput', None)
    if folder and workerinput is not None:
        report = dict(_origin_report(config), collected=sorted(item.nodeid for item in session.items))
        try:
            pathReport = Path(folder) / f"worker-{workerinput['workerid']}.json"
            pathTemp = pathReport.with_suffix('.tmp')
            pathTemp.write_text(json.dumps(report, allow_nan=False), encoding='utf-8')
            os.replace(pathTemp, pathReport)
        except (OSError, KeyError, TypeError, ValueError):
            pass  # the runner then has no complete set of reports and saves nothing before the end


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_collection_modifyitems(session, config, items):
    """Capture the collected order before collection modifiers run."""
    state = _ACTIVE.get('state')
    certificate = state.get('certificate') if state is not None else None
    if certificate is not None and not certificate['initial']:
        certificate['initial'] = [item.nodeid for item in items]
    yield
    if certificate is None:
        return
    # The loaded checkout conftest owns this policy. A marker's reason alone
    # cannot establish membership. The runner checks the roster independently.
    conftest = config.pluginmanager.get_plugin(str(config.rootpath / 'tests' / 'conftest.py'))
    read_roster = getattr(conftest, '_native_only_nodes', None)
    if read_roster is None:
        return
    opposite = 'posix' if os.name == 'nt' else 'nt'
    nodes = read_roster()[opposite]
    reason = f'requires native {opposite} test host'
    for item in items:
        if item.nodeid in nodes and any(
                mark.kwargs.get('reason') == reason for mark in item.iter_markers('skip')):
            # Pytest checks skipif before skip, which may hide the native policy reason.
            item.add_marker(pytest.mark.skipif(True, reason=reason), append=False)


def pytest_deselected(items):
    """Retain deselected node ids in the order pytest reports them."""
    state = _ACTIVE.get('state')
    certificate = state.get('certificate') if state is not None else None
    if certificate is not None:
        certificate['deselected'].extend(item.nodeid for item in items)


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
    certificate = state.get('certificate')
    if certificate is not None:
        reason = None
        if report.skipped:
            longrepr = report.longrepr
            if isinstance(longrepr, tuple) and len(longrepr) >= 3:
                reason = str(longrepr[2])
            elif longrepr is not None:
                reason = str(longrepr)
        certificate['phases'].setdefault(report.nodeid, []).append({
            'phase': report.when,
            'outcome': report.outcome,
            'xfail': hasattr(report, 'wasxfail'),
            'reason': reason,
            'skipSource': getattr(report, '_graph_skip_source', None),
        })
    test = state['tests'].setdefault(
        report.nodeid, {'failed': None, 'seen': set(), 'call': None, 'setupSkip': None, 'seconds': 0.0})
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
    folder = state['progress']
    path = nodeId.split('::', 1)[0]
    if not folder or path in state['done']:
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
                  'errors': any(error.split('::', 1)[0] == path for error in state['errors'])})
    try:
        with open(Path(folder) / _PROGRESS_NAME, 'a', encoding='utf-8') as handle:
            handle.write(''.join(json.dumps(line, allow_nan=False) + '\n' for line in lines))
            handle.flush()
    except (OSError, TypeError, ValueError):
        state['progress'] = None  # no more lines: the runner keeps what it has and the end of the run decides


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


def _source_file(value):
    """Return an object's absolute Python source file, or None if unknown."""
    try:
        if inspect.ismodule(value):
            source = getattr(value, '__file__', None)
        else:
            target = (value if inspect.isclass(value) or inspect.isroutine(value)
                      else type(value))
            source = inspect.getsourcefile(target)
        return str(Path(source).resolve()) if source else None
    except (OSError, RuntimeError, TypeError):
        return None


def _plugin_origins(manager):
    """Return distinct source paths for loaded plug-ins, including conftests."""
    plugins = [plugin for _name, plugin in manager.list_name_plugin()
               if plugin is not None]
    plugins.extend(getattr(manager, '_conftest_plugins', ()))
    return sorted({source for plugin in plugins
                   if (source := _source_file(plugin)) is not None})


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
    outcomes, seconds = {}, {}
    for nodeId, test in state['tests'].items():
        final = _final(test)
        if final is not None:
            outcomes[nodeId] = final
        seconds[nodeId] = test['seconds']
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
    }
    if ordinary:
        results['environment'] = observation
        results['workerEnvironment'] = state['workerEnvironment']
    certificate = state.get('certificate')
    if certificate is not None:
        items = getattr(session, 'items', ())
        certificate['collected'] = [item.nodeid for item in items]
        certificate['files'] = {
            item.nodeid: os.path.realpath(str(item.path)) for item in items
        }
        manager = config.pluginmanager
        certificate['runtime'] = {
            'pytest': _source_file(pytest),
            'collectors': {
                item.nodeid: _source_file(type(item.parent))
                if getattr(item, 'parent', None) is not None else None
                for item in items
            },
            'callables': {
                item.nodeid: _source_file(item.obj)
                if callable(getattr(item, 'obj', None)) else None
                for item in items
            },
            'plugins': _plugin_origins(manager),
        }
        conftestPlugins = getattr(manager, '_conftest_plugins', ())
        certificate['conftests'] = sorted({
            os.path.realpath(str(getattr(plugin, '__file__')))
            for plugin in conftestPlugins if getattr(plugin, '__file__', None)
        })
        results['certificate'] = certificate
    if not namePackage:
        results['codeFiles'] = _code_origins(config.getoption('graph_code_roots'))
        results['workerCodeFiles'] = state['workerCodeFiles']
    with open(config.getoption('graph_results'), 'w', encoding='utf-8') as handle:
        json.dump(results, handle, allow_nan=False)
