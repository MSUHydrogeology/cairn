"""Committed-candidate and membership checks for the Cairn graph's release view.

Promises:
- Derive the required file roster from the committed project and its native host.
- A verdict sees the same exact candidate before and after reading evidence.
- Bind saved evidence to its original source, host, interpreter and relevant
  environment data. A missing or inapplicable receipt remains a gap.
- Certify from status: a receipt applies only while its file is green on the tree and the receipt's own
  result key still matches.
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import math
import os
import platform
import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

if __package__:
    from ._test_graph.core import select
    from ._test_graph.languages.python import reader as python_reader
else:
    from _test_graph.core import select
    from _test_graph.languages.python import reader as python_reader

_GRAPH_FOLDER = 'dev/tools/_test_graph'
_GRAPH_CORE = f'{_GRAPH_FOLDER}/core'

# Each row is (host, exact node, reason, active source predicates). The
# plan's Security Review must approve the row before it is added here.
_REVIEWED_ROUTINE_SKIPS = frozenset({
    ('windows', 'tests/security/test_git_read.py::test_hook_index_uses_private_snapshot_and_closed_child_environment',
     'the test replaces the POSIX capture function; Windows runs the hook-index read in its worker',
     ("os.name == 'nt'",)),
    ('windows', 'tests/test_portable_security_sweeps.py::test_generated_git_shim_uses_bound_log_and_no_contact_url_forms',
     'the POSIX Git shim; Windows reaches Git through a compiled relay', ("os.name != 'posix'",)),
})


def _identity(root: Path) -> tuple[str, str]:
    head = select.verify_revision(root, 'HEAD')
    if head is None:
        raise ValueError('the checkout does not identify a committed candidate')
    tree = select.git_reader().run_git(str(root), ('rev-parse', '--verify', f'{head}^{{tree}}'))
    if not tree.ok or not re.fullmatch(select._HEX40, tree.stdout.decode('ascii', 'replace').strip()):
        raise ValueError('the candidate tree could not be verified')
    return head, tree.stdout.decode('ascii').strip()


def _test_path(path: str) -> bool:
    name = path.rsplit('/', 1)[-1]
    return (path.startswith('tests/') and '__pycache__' not in path.split('/')
            and name.endswith('.py') and (name.startswith('test_') or name.endswith('_test.py')))


def _module_at(root: Path, module, relative: str) -> None:
    """Refuse an independently loaded support module from another checkout."""
    if Path(module.__file__).resolve() != (root / relative).resolve():
        raise ValueError(f'the required release reader has a foreign origin: {relative}')


def _verify_readers(root: Path, head: str) -> list[str]:
    """Check the release readers against the candidate before importing them.

    Returns the committed ``dev/tools/_test_graph`` source paths, for the origin check after the imports."""
    git = select.git_reader()
    listed = git.run_git(str(root), ('ls-tree', '-rz', head), timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)
    if not listed.ok:
        raise ValueError('the committed release readers could not be listed')
    entries = {}
    for row in listed.stdout.split(b'\0'):
        if row:
            fields, name = row.split(b'\t', 1)
            entries[name.decode('utf-8')] = fields.split()

    def unreadable(error):
        raise error

    actual = set()
    for folder, subfolders, names in root.walk(on_error=unreadable):
        if folder == root:
            subfolders[:] = [name for name in subfolders if name != '.git']
            names = [name for name in names if name != '.git']
        junctions = [name for name in subfolders if (folder / name).is_junction()]
        subfolders[:] = [name for name in subfolders if name not in junctions]
        actual.update((folder / name).relative_to(root).as_posix() for name in [*names, *junctions])
    if actual != set(entries):
        raise ValueError('the checkout has missing or extra paths before release imports')
    required = {'dev/release/security_check.py', 'dev/release/check_release_test_members.py',
                'install/_scaffold/install.py', f'{_GRAPH_CORE}/roster.py', 'tests/security_manifest.py',
                f'{_GRAPH_CORE}/certify.py', f'{_GRAPH_CORE}/select.py'}
    if not required <= entries.keys():
        raise ValueError('the committed release readers are incomplete')
    for name, (mode, kind, oid) in entries.items():
        release_source = name == 'dev/__init__.py' or name.rpartition('/')[0] == 'dev/release'
        if not name.endswith('.py') or not (release_source or name.startswith(('install/', 'tests/', 'dev/tools/'))):
            continue
        path = root / name
        if (mode not in (b'100644', b'100755') or kind != b'blob' or not path.is_file()
                or path.is_symlink() or not path.resolve().is_relative_to(root)):
            raise ValueError('the committed release readers include an unusable source path')
        raw = path.read_bytes()
        digest = select._blob_digest(len(raw))
        digest.update(raw)
        if digest.hexdigest().encode('ascii') != oid:
            raise ValueError(f'release reader source changed: {path.relative_to(root).as_posix()}')
    return sorted(name for name in entries if name.startswith(f'{_GRAPH_FOLDER}/') and name.endswith('.py'))


def _graph_module_name(relative: str) -> str:
    """The dotted name a committed ``dev/tools/_test_graph`` file has when imported (the tool package's own prefix first)."""
    parts = relative.removeprefix('dev/tools/').removesuffix('.py').split('/')
    if parts[-1] == '__init__':
        parts.pop()
    return '.'.join(([__package__] if __package__ else []) + parts)


def _graph_origins(root: Path, committed: list[str]) -> None:
    """Refuse a loaded test-graph module that is not a committed file of the candidate.

    The list comes from the candidate's committed tree, not a fixed set of names, so a file added to the package
    is covered without an edit here. A module loaded under the package name that no committed file backs is
    refused too."""
    known = {_graph_module_name(relative): relative for relative in committed}
    package = _graph_module_name(f'{_GRAPH_FOLDER}/__init__.py')
    for name, module in list(sys.modules.items()):
        if name != package and not name.startswith(package + '.'):
            continue
        if name not in known:
            raise ValueError(f'the release readers loaded a module the candidate does not commit: {name}')
        if getattr(module, '__file__', None) is None:
            continue
        _module_at(root, module, known[name])


def _pytest_sources() -> dict:
    """Find each installed pytest runtime source and its distribution version."""
    packages = {}
    for name in ('pytest', 'pluggy', 'packaging', 'iniconfig', 'pygments', 'colorama'):
        try:
            distribution = importlib.metadata.distribution(name)
        except importlib.metadata.PackageNotFoundError:
            if name == 'pytest':
                raise ValueError('pytest is unavailable in the certification environment') from None
            packages[name] = (None, {})
            continue
        paths = sorted(path for path in distribution.files or ()
                       if path.suffix == '.py' and '..' not in path.parts)
        if not paths:
            raise ValueError(f'the installed sources for {name} could not be verified')
        packages[name] = (distribution.version, {path.as_posix(): Path(distribution.locate_file(path)).resolve()
                                                for path in paths})
    return packages


def execution_environment(root: Path) -> dict[str, str]:
    """Return the effective release child environment shared by launch and evidence."""
    excluded = {'PWD', 'OLDPWD', 'SHLVL', '_', 'CAIRN_RELEASE_GATE_ACTIVE', 'CAIRN_FULL_SUITE',
                'CAIRN_APPROVED_TEST_FILES'}
    env = {key: value for key, value in os.environ.items() if key.upper() not in excluded
           and not key.upper().startswith(('PYTEST_', 'PYTHON', 'CAIRN_NATIVE_RUN_'))}
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=str(root), PYTHONNOUSERSITE='1')
    return env


def _platform_value(node: ast.AST) -> object:
    """Read only literal and known native predicates from a committed skip."""
    name = ast.unparse(node)
    values = {'os.name': os.name, 'sys.platform': sys.platform,
              'sys.version_info[:2]': sys.version_info[:2]}
    if name in values:
        return values[name]
    return ast.literal_eval(node)


def _platform_condition(node: ast.AST) -> bool | None:
    """Return an independently verified condition, or unknown."""
    if isinstance(node, ast.Constant) and type(node.value) is bool:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        value = _platform_condition(node.operand)
        return None if value is None else not value
    if isinstance(node, ast.BoolOp):
        results = [_platform_condition(value) for value in node.values]
        if None not in results:
            return (all if isinstance(node.op, ast.And) else any)(results)
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        try:
            left, right = _platform_value(node.left), _platform_value(node.comparators[0])
            op = node.ops[0]
            if isinstance(op, ast.Eq):
                return left == right
            if isinstance(op, ast.NotEq):
                return left != right
            if isinstance(op, ast.In):
                return left in right
            if isinstance(op, ast.NotIn):
                return left not in right
        except (TypeError, ValueError):
            pass
    return None


def _declared_skip(call: ast.AST, reason: str, *, marker: bool) -> bool:
    if not isinstance(call, ast.Call):
        return False
    name = ast.unparse(call.func)
    if name not in ({'pytest.mark.skip', 'pytest.mark.skipif'} if marker else {'pytest.skip'}):
        return False
    reasons = [item.value for item in call.keywords if item.arg == 'reason']
    if name.endswith('.skipif'):
        if not call.args or not all(_platform_condition(test) is True for test in call.args):
            return False
    elif call.args:
        reasons.append(call.args[0])
    return len(reasons) == 1 and isinstance(reasons[0], ast.Constant) and reasons[0].value == reason


def _runtime_skips(statements: list[ast.stmt], reason: str, line: int, predicates=()):
    """Yield the verified branch predicates for explicit runtime skips."""
    for item in statements:
        if isinstance(item, ast.Expr) and item.lineno == line and _declared_skip(item.value, reason, marker=False):
            yield predicates
        if isinstance(item, ast.If):
            active = _platform_condition(item.test)
            if active is not None:
                predicate = ast.unparse(item.test)
                branch = item.body if active else item.orelse
                yield from _runtime_skips(branch, reason, line,
                                          (*predicates, predicate if active else f'not ({predicate})'))


@dataclass(frozen=True)
class Candidate:
    root: Path
    head: str
    tree: str
    host: str
    python: str
    files: frozenset[str]
    mac_required: frozenset[str]
    marks: dict
    protected: frozenset[str]
    batch_limit: int
    verify_bytes: object
    matlab_files: frozenset[str] = frozenset()
    matlab_setup: str = ''

    def verify(self) -> None:
        """Recheck the candidate's identity and exact checkout bytes."""
        if _identity(self.root) != (self.head, self.tree):
            raise ValueError('the candidate HEAD or tree changed')
        self.verify_bytes(self.root, self.head)

    def origin(self, fingerprint: dict) -> dict:
        """Return the initial identity recorded with a validated receipt."""
        environment = hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode('utf-8')).hexdigest()
        return {'head': self.head, 'tree': self.tree, 'host': self.host,
                'python': self.python, 'pytest': importlib.metadata.version('pytest'),
                'environment': environment}

    def accepts_skip(self, node: str, reason: str, phase: str, observed: object) -> bool:
        """Recognize the independent native policy and exact source-authored skips."""
        path, _, test = node.partition('::')
        if path not in self.files or not isinstance(observed, dict):
            return False
        marker = phase == 'setup' and observed == {'kind': 'mark'}
        marked = _native_reader(self.root).native_host(self.marks, node) if self.marks else None
        if marked is not None:
            this = 'nt' if self.host == 'windows' else 'posix'
            if marked == this:
                return False
            return marker and reason == f'requires native {marked} test host'
        if path in self.mac_required:
            return False
        approved = {row[3] for row in _REVIEWED_ROUTINE_SKIPS if row[:3] == (self.host, node, reason)}
        if path in self.protected and not approved:
            return False
        source = ast.parse((self.root / path).read_bytes())
        names = [part.split('[', 1)[0] for part in test.split('::')]
        marks = []
        scopes = [source]
        for name in names:
            matches = [item for item in scopes[-1].body
                       if isinstance(item, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                       and item.name == name]
            if len(matches) != 1:
                return False
            scopes.append(matches[0])
            marks.extend(matches[0].decorator_list)
        for scope in scopes[:-1]:
            for item in scope.body:
                if isinstance(item, ast.Assign) and any(isinstance(target, ast.Name)
                        and target.id == 'pytestmark' for target in item.targets):
                    marks.extend(item.value.elts if isinstance(item.value, (ast.List, ast.Tuple))
                                 else [item.value])
        if marker:
            predicates = (tuple(ast.unparse(test) for test in mark.args)
                          for mark in marks if _declared_skip(mark, reason, marker=True))
        elif (phase == 'call' and set(observed) == {'kind', 'path', 'line'}
              and observed['kind'] == 'call' and observed['path'] == path
              and type(observed['line']) is int and observed['line'] > 0):
            predicates = _runtime_skips(scopes[-1].body, reason, observed['line'])
        else:
            return False
        return any(path not in self.protected or condition in approved for condition in predicates)


def _import_roster(root: Path):
    """Import the candidate's roster module the way the certify module is imported, and check its origin.

    The module is removed from ``sys.modules`` and the package first, so a copy imported earlier cannot stand
    in for the candidate's. The module must read the candidate's ``pyproject.toml`` through the one
    ``test_graph`` this module uses, and that object must come from the candidate."""
    old_path = sys.path[:]
    sys.path.insert(0, str(root))
    name = _graph_module_name(f'{_GRAPH_CORE}/roster.py')
    sys.modules.pop(name, None)
    package = sys.modules.get(name.rpartition('.')[0])
    if package is not None and hasattr(package, 'roster'):
        delattr(package, 'roster')
    try:
        roster = importlib.import_module(name)
    except ImportError as error:
        raise ValueError('the independent Cairn release readers are unavailable') from error
    finally:
        sys.path[:] = old_path
    _module_at(root, roster, f'{_GRAPH_CORE}/roster.py')
    if getattr(roster, 'select', None) is not select:
        raise ValueError('the roster module reads through a different test_graph')
    _module_at(root, roster.select, f'{_GRAPH_CORE}/select.py')
    return roster


def native_roster_problems(marks, runs: dict) -> list[str]:
    """Native marks whose host has no roster that runs the marked file.

    ``runs`` maps ``mac``, ``linux`` and ``windows`` to the files each roster runs.
    An ``nt`` mark needs Windows; a ``posix`` mark needs the Mac or Linux roster.
    Without this, a mark for a host that never runs the file would retire the test.
    """
    problems = []
    for key, mark in sorted(marks.items()):
        path = key.partition('::')[0]
        on_host = (path in runs['windows'] if mark.host == 'nt'
                   else path in runs['mac'] or path in runs['linux'])
        if not on_host:
            problems.append(f'the {mark.host} native mark on {key} names a host whose roster does not run its file')
    return problems


@lru_cache(maxsize=None)
def _native_reader(root: Path):
    """The candidate's own native-mark reader, loaded by path from its verified bytes."""
    spec = importlib.util.spec_from_file_location(
        '_cairn_candidate_native_marks', root / 'dev/release/check_release_test_members.py')
    if spec is None or spec.loader is None:
        raise ValueError('the candidate has no native-mark reader')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def open_candidate(root: Path) -> Candidate:
    """Verify the project and derive the release roster from independent rules."""
    root = root.resolve(strict=True)
    host = {'darwin': 'mac', 'linux': 'linux', 'win32': 'windows'}.get(sys.platform)
    if host is None or sys.version_info[:2] != (3, 13):
        raise ValueError('Cairn certification requires Mac, Linux or Windows under Python 3.13')
    if not sys.dont_write_bytecode:
        raise ValueError('start certification with python -B to keep the checkout exact')
    head, tree = _identity(root)
    committed_graph = _verify_readers(root, head)
    old_path = sys.path[:]
    sys.path.insert(0, str(root))
    core_name = _graph_module_name(f'{_GRAPH_CORE}/certify.py')
    sys.modules.pop(core_name, None)
    package = sys.modules.get(core_name.rpartition('.')[0])
    if package is not None and hasattr(package, 'certify'):
        delattr(package, 'certify')
    try:
        from dev.release import check_release_test_members, security_check
        test_graph_certify = importlib.import_module(core_name)
    except ImportError as error:
        raise ValueError('the independent Cairn release readers are unavailable') from error
    finally:
        sys.path[:] = old_path
    for module, relative in (
        (security_check, 'dev/release/security_check.py'),
        (check_release_test_members, 'dev/release/check_release_test_members.py'),
        (test_graph_certify, f'{_GRAPH_CORE}/certify.py'),
    ):
        _module_at(root, module, relative)
    roster = _import_roster(root)
    _graph_origins(root, committed_graph)
    security_check._verify_committed_checkout(root, head)
    committed = security_check._committed_blobs(root, head)
    matlab = roster.native_test_paths(root, tracked_paths={
        path for path, (mode, _) in committed.items() if mode in ('100644', '100755')
    })
    tracked = {path for path in committed if _test_path(path)} | matlab
    found = roster.find_test_files(root / 'tests')
    files = frozenset(roster.certification_files(
        found, host=host, config=root / 'pyproject.toml', test_dir=root / 'tests', root=root,
        tracked_paths=tracked, require_tracked=True))
    membership = check_release_test_members
    mac_required = frozenset(membership.required_files(root, None)) if host == 'mac' else frozenset()
    if mac_required - files:
        raise ValueError('the independent Mac membership is missing from its roster')
    marks = membership.native_marks(root, sorted(path for path in tracked if path.endswith('.py')))
    if marks:
        runs = {name: set(roster.certification_files(
            found, host=name, config=root / 'pyproject.toml', test_dir=root / 'tests', root=root,
            tracked_paths=tracked, require_tracked=True)) for name in ('mac', 'linux', 'windows')}
        problems = native_roster_problems(marks, runs)
        if problems:
            raise ValueError(problems[0])
    owner, _, _ = roster.classify(found, roster.load_tiers(root / 'pyproject.toml'))
    protected = {path for path in tracked if owner.get(Path(path).stem) == 'security'}
    limit = python_reader.test_file_limit(root, 'BROAD_RUN_FILE_THRESHOLD')
    matlab_files = frozenset(matlab) if host == 'mac' else frozenset()
    setup = select.load_config(root / 'dev/tools')['plugins']['matlab']['setup'] if matlab_files else ''
    return Candidate(root, head, tree, host, platform.python_version(), files, mac_required,
                     marks, frozenset(protected), limit,
                     security_check._verify_committed_checkout, matlab_files, setup)


def _validate_collection(root: Path, requested: set[str], facts: dict):
    initial, final = facts.get('initial'), facts.get('collected')
    if (not all(isinstance(ids, list) and ids and all(isinstance(node, str) for node in ids)
                and len(ids) == len(set(ids)) for ids in (initial, final))
            or set(initial) != set(final) or facts.get('deselected') != []):
        raise ValueError('collection is incomplete, ambiguous or filtered')
    files = facts.get('files')
    if not isinstance(files, dict) or set(files) != set(final):
        raise ValueError('test file provenance does not match collection')
    grouped = {path: [] for path in sorted(requested)}
    for node in final:
        path, separator, name = node.partition('::')
        physical = files[node]
        if (path not in grouped or not separator or not name or not isinstance(physical, str)
                or not Path(physical).is_absolute()
                or Path(physical).resolve() != (root / path).resolve()
                or not (root / path).is_file()):
            raise ValueError('a collected case has a foreign or missing file')
        grouped[path].append(node)
    if any(not nodes for nodes in grouped.values()):
        raise ValueError('a required test file did not collect any cases')
    conftests = facts.get('conftests')
    if (not isinstance(conftests, list) or not all(isinstance(path, str) and Path(path).is_absolute()
            and Path(path).resolve().is_relative_to(root) for path in conftests)
            or (root / 'tests/conftest.py').resolve() not in {Path(path).resolve() for path in conftests}):
        raise ValueError('the required conftest origin was absent or foreign')
    return grouped, _validate_runtime(root, facts.get('runtime'), files, conftests, grouped)


def _validate_runtime(root: Path, observed: object, files: dict, conftests: list[str], grouped: dict) -> dict:
    """Check the runtime sources and record them without absolute machine paths."""
    if not isinstance(observed, dict) or set(observed) != {'pytest', 'collectors', 'callables', 'plugins'}:
        raise ValueError('pytest did not report the release runtime origins')

    def origin(value):
        return Path(value).resolve() if isinstance(value, str) and Path(value).is_absolute() else None

    packages = _pytest_sources()
    _, pytest_files = packages['pytest']
    installed = {path: relative for _, sources in packages.values() for relative, path in sources.items()}
    local_paths = {Path(path).resolve() for path in conftests} | {root / 'dev/tools/_test_graph/languages/python/plugin.py'}
    local = {path: path.relative_to(root).as_posix() for path in local_paths}
    if origin(observed['pytest']) != pytest_files.get('pytest/__init__.py'):
        raise ValueError('pytest was loaded from an unexpected installation')
    collectors, callables, plugins = observed['collectors'], observed['callables'], observed['plugins']
    if (not isinstance(collectors, dict) or set(collectors) != set(files)
            or any(origin(path) not in installed for path in collectors.values())):
        raise ValueError('a collected case has a missing or unapproved collector')
    if (not isinstance(callables, dict) or set(callables) != set(files)
            or any(origin(path) != Path(files[node]).resolve() for node, path in callables.items())):
        raise ValueError('a collected case has a missing or foreign callable')
    if (not isinstance(plugins, list) or not plugins
            or any(origin(path) not in installed | local for path in plugins)):
        raise ValueError('pytest loaded an unapproved plug-in')
    plugin_paths = installed | local
    verified_plugins = sorted({plugin_paths[origin(path)] for path in plugins})
    return {path: {'callable': path, 'collectors': sorted({installed[origin(collectors[node])] for node in nodes}),
                   'plugins': verified_plugins, 'pytest': 'pytest/__init__.py'}
            for path, nodes in grouped.items()}


def _validate_phases(facts: dict, collected: dict[str, list[str]], accepts_skip) -> dict[str, dict]:
    phases = facts.get('phases')
    if not isinstance(phases, dict) or set(phases) != {node for nodes in collected.values() for node in nodes}:
        raise ValueError('phase reports do not match the collected cases')
    result = {}
    passed = [('setup', 'passed'), ('call', 'passed'), ('teardown', 'passed')]
    setup_skip = [('setup', 'skipped'), ('teardown', 'passed')]
    call_skip = [('setup', 'passed'), ('call', 'skipped'), ('teardown', 'passed')]
    for path, nodes in collected.items():
        skips = {}
        for node in nodes:
            reports = phases[node]
            if (not isinstance(reports, list) or not all(isinstance(entry, dict)
                    and set(entry) == {'phase', 'outcome', 'xfail', 'reason', 'skipSource'}
                    and entry['xfail'] is False for entry in reports)):
                raise ValueError('invalid or expected-failure phase report')
            order = [(entry['phase'], entry['outcome']) for entry in reports]
            if order == passed and all(entry['reason'] is None and entry['skipSource'] is None for entry in reports):
                continue
            if order not in (setup_skip, call_skip):
                raise ValueError('a required case failed or has incomplete phases')
            report = reports[0] if order == setup_skip else reports[1]
            reason = report['reason']
            if not isinstance(reason, str) or not accepts_skip(
                    node, reason.removeprefix('Skipped: '), report['phase'], report['skipSource']):
                raise ValueError('an observed skip is absent from the exact release policy')
            skips[node] = reason.removeprefix('Skipped: ')
        result[path] = {'nodes': nodes, 'phases': {node: phases[node] for node in nodes}, 'skips': skips}
    return result


def collect_nodes(candidate: Candidate, raw: dict, files: set[str]):
    """Read exact collected IDs and required native members from the real plug-in report."""
    if not raw or raw['collectErrors'] or raw['collectSkips']:
        raise ValueError('pytest did not completely collect the named files')
    facts = raw.get('certificate')
    if not isinstance(facts, dict):
        raise ValueError('pytest did not return certification collection facts')
    nodes, origins = _validate_collection(candidate.root, files, facts)
    collected = [node for members in nodes.values() for node in members]
    if candidate.marks and _native_reader(candidate.root).unmatched(candidate.marks, collected, nodes):
        raise ValueError('a native mark names a case or variant that pytest did not collect')
    return nodes, origins


def receipts(candidate: Candidate, raw: dict, paths: set[str],
             expected: dict[str, list[str]], origin: dict) -> dict:
    """Create receipts only for files whose exact cases produced eligible outcomes."""
    found, origins = collect_nodes(candidate, raw, paths)
    if any(set(found.get(path, ())) != set(nodes) for path, nodes in expected.items()):
        raise ValueError('runtime collection differs from the independent collection')
    facts = raw['certificate']
    entries = facts.get('phases')
    if not isinstance(entries, dict) or set(entries) != {node for nodes in found.values() for node in nodes}:
        raise ValueError('per-case evidence is incomplete or includes foreign cases')
    accepted = {}
    for path, nodes in expected.items():
        bounded = {**facts, 'phases': {node: entries[node] for node in nodes}}
        try:
            result = _validate_phases(bounded, {path: nodes}, candidate.accepts_skip)[path]
        except ValueError:
            continue
        if path in candidate.mac_required and len(result['skips']) == len(nodes):
            continue
        accepted[path] = {**result, 'origin': origin, 'runtime': origins[path],
                          'test': _origin_tests(candidate.root, candidate.head).get(path)}
    return accepted


_MATLAB_BRIDGE = f'{_GRAPH_FOLDER}/languages/matlab/runner.py'
_MATLAB_DRIVER = f'{_GRAPH_FOLDER}/languages/matlab/test_graph_matlab_runner.m'
_NATIVE_LAYER = f'{_GRAPH_FOLDER}/languages/native.py'
_INTERPRETED_LAYER = f'{_GRAPH_FOLDER}/languages/interpreted.py'
_MATLAB_HASHES = ('launcher_sha256', 'version_sha256', 'bridge_sha256', 'driver_sha256', 'native_sha256',
                  'interpreted_sha256')


@lru_cache(maxsize=64)
def _source_digest(root: Path, head: str, path: str) -> str:
    """Read a regular tracked input in the exact acquisition commit."""
    from dev.release import security_check

    result = security_check._git_bytes_at(
        root, '--no-replace-objects', '--literal-pathspecs', 'ls-tree', '-z', head, '--', path)
    metadata, tab, name = result.stdout.rstrip(b'\0').partition(b'\t')
    fields = metadata.split()
    if (result.returncode or not tab or name != path.encode('utf-8') or len(fields) != 3
            or fields[0] not in (b'100644', b'100755') or fields[1] != b'blob'):
        raise ValueError('a MATLAB acquisition input is absent from the committed candidate')
    payload = security_check._read_committed_payloads(
        root, {path: (fields[0].decode('ascii'), fields[2].decode('ascii'))})[path]
    return hashlib.sha256(payload).hexdigest()


def _matlab_provenance(candidate, head, runtime, driver, setup):
    """Require bounded runtime fields and bind the adapter, driver and setup to Git."""
    if (not isinstance(runtime, dict)
            or set(runtime) != {'version', 'release', 'architecture', *_MATLAB_HASHES}
            or not isinstance(runtime['version'], str)
            or not re.fullmatch(r'[0-9]{1,8}(?:\.[0-9]{1,8}){2,5}', runtime['version'])
            or not isinstance(runtime['release'], str)
            or not re.fullmatch(r'R[0-9]{4}[ab]', runtime['release'])
            or runtime['architecture'] not in ('maca64', 'maci64')
            or not all(isinstance(runtime[k], str) and re.fullmatch(r'[0-9a-f]{64}', runtime[k])
                       for k in _MATLAB_HASHES)):
        raise ValueError('the native runtime identity is unverified')
    if (not candidate.matlab_setup or
            runtime['bridge_sha256'] != _source_digest(candidate.root, head, _MATLAB_BRIDGE)
            or runtime['driver_sha256'] != _source_digest(candidate.root, head, _MATLAB_DRIVER)
            or runtime['native_sha256'] != _source_digest(candidate.root, head, _NATIVE_LAYER)
            or runtime['interpreted_sha256'] != _source_digest(candidate.root, head, _INTERPRETED_LAYER)
            or driver != {'path': _MATLAB_DRIVER, 'sha256': runtime['driver_sha256']}
            or setup != {'path': candidate.matlab_setup,
                         'sha256': _source_digest(candidate.root, head, candidate.matlab_setup)}):
        raise ValueError('the native evidence does not match the committed driver and setup')


def _matlab_collection(candidate, raw, paths, config):
    if (not paths or not paths <= candidate.matlab_files
            or not isinstance(raw, dict)
            or set(raw) != {'backend', 'runtime', 'driver', 'setup', 'files'}
            or raw['backend'] != 'matlab' or not isinstance(raw['files'], dict)
            or set(raw['files']) != paths):
        raise ValueError('the MATLAB report does not match the requested roster files')
    module_name = f'{__package__}._test_graph.languages.matlab.runner' if __package__ else '_test_graph.languages.matlab.runner'
    matlab = importlib.import_module(module_name)
    _module_at(candidate.root, matlab, _MATLAB_BRIDGE)
    _module_at(candidate.root, matlab.shared, _NATIVE_LAYER)
    _module_at(candidate.root, matlab.interpreted, _INTERPRETED_LAYER)
    runtime = matlab.identity(candidate.root, config=config)
    if not isinstance(raw['runtime'], dict) or raw['runtime'] != runtime:
        raise ValueError('the MATLAB report has a foreign runtime identity')
    capped_runtime = {key: value for key, value in runtime.items() if key not in ('launcher', 'matlabroot')}
    _matlab_provenance(candidate, candidate.head, capped_runtime, raw['driver'], raw['setup'])
    grouped = {}
    for path in sorted(paths):
        details = raw['files'][path]
        cases = details.get('collected') if isinstance(details, dict) else None
        if (not isinstance(details, dict) or set(details) != {'collected', 'outcomes'}
                or not isinstance(cases, list) or not cases or len(cases) > 10000
                or not all(isinstance(case, str) and case and len(case) <= 2048
                           and case.isprintable() and not case.isspace() and '::' not in case for case in cases)
                or len(set(cases)) != len(cases)):
            raise ValueError('the MATLAB report has empty or ambiguous collection')
        grouped[path] = [f'{path}::{case}' for case in cases]
    return grouped, capped_runtime


def collect_native(candidate, raw, paths, *, config):
    """Independently check where a native collection came from and which files it covers."""
    grouped, _runtime = _matlab_collection(candidate, raw, paths, config)
    if any(raw['files'][path].get('outcomes') != {} for path in paths):
        raise ValueError('independent MATLAB collection returned execution outcomes')
    return grouped


def _native_passed(outcome):
    if not isinstance(outcome, dict) or set(outcome) != {'passed', 'failed', 'incomplete', 'duration'}:
        return False
    duration = outcome['duration']
    return (outcome['passed'] is True and outcome['failed'] is False
            and outcome['incomplete'] is False and type(duration) in (int, float)
            and 0 <= duration < math.inf)


def native_receipts(candidate, raw, paths, expected, origin, *, config):
    """Admit native receipts only when independent case IDs match complete passed outcomes."""
    grouped, runtime = _matlab_collection(candidate, raw, paths, config)
    if any(set(grouped.get(path, ())) != set(nodes) for path, nodes in expected.items()):
        raise ValueError('MATLAB runtime collection differs from the independent collection')
    native_origin = {key: value for key, value in origin.items() if key != 'pytest'}
    native_origin['backend'] = 'matlab'
    tested = _origin_tests(candidate.root, candidate.head)
    accepted = {}
    for path, nodes in expected.items():
        outcomes = raw['files'][path].get('outcomes')
        cases = raw['files'][path]['collected']
        if (not isinstance(outcomes, dict) or set(outcomes) != set(cases)
                or not all(_native_passed(outcomes[case]) for case in cases)):
            continue
        accepted[path] = {
            'nodes': nodes, 'phases': {f'{path}::{case}': outcomes[case] for case in cases},
            'skips': {}, 'origin': native_origin, 'test': tested.get(path),
            'runtime': {'backend': 'matlab', 'callable': path, 'identity': runtime,
                        'driver': raw['driver'], 'setup': raw['setup']},
        }
    return accepted


@lru_cache(maxsize=8)
def _origin_tree(root: Path, head: str) -> str | None:
    """Read the immutable tree at the acquisition commit."""
    result = select.git_reader().run_git(str(root), ('rev-parse', '--verify', f'{head}^{{tree}}'))
    return result.stdout.decode('ascii', 'replace').strip() if result.ok else None


@lru_cache(maxsize=8)
def _origin_tests(root: Path, head: str) -> dict[str, str]:
    """Read the immutable test blob identities available at acquisition."""
    git = select.git_reader()
    result = git.run_git(str(root), ('ls-tree', '-rz', head, '--', 'tests'),
                         timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)
    if not result.ok:
        raise RuntimeError('the acquisition commit\'s tests could not be listed')
    entries = {}
    for row in result.stdout.split(b'\0'):
        if row:
            fields, path = row.split(b'\t', 1)
            mode, kind, oid = fields.split()
            if mode in (b'100644', b'100755') and kind == b'blob':
                entries[path.decode('utf-8')] = oid.decode('ascii')
    return entries


def verified_acquisition_tests(candidate: Candidate, receipts: dict, paths) -> dict:
    """Return test blob IDs only for exact, raw-Git verified acquisition commits."""
    try:
        from dev.release import security_check
    except ImportError:
        return {}
    grouped = {}
    for path in paths:
        receipt = receipts.get(path)
        origin = receipt.get('origin') if isinstance(receipt, dict) else None
        head = origin.get('head') if isinstance(origin, dict) else None
        tree = origin.get('tree') if isinstance(origin, dict) else None
        if (isinstance(head, str) and re.fullmatch(select._HEX40, head)
                and isinstance(tree, str) and re.fullmatch(select._HEX40, tree)):
            grouped.setdefault(head, {'tree': tree, 'paths': set()})['paths'].add(path)
    verified = {}
    if len(grouped) > min(20000, len(paths)):
        return {}
    for head, entry in sorted(grouped.items()):
        try:
            result = security_check._git_bytes_at(
                candidate.root, '--no-replace-objects', 'rev-parse', '--verify', f'{head}^{{tree}}')
            tree_id = result.stdout.decode('ascii').strip() if result.returncode == 0 else ''
            if tree_id != entry['tree']:
                continue
            committed = security_check._committed_blobs(candidate.root, head)
            rows = {path: committed[path] for path in entry['paths']
                    if path in committed and committed[path][0] in ('100644', '100755')}
            if len(rows) != len(entry['paths']):
                continue
            payloads = security_check._read_committed_payloads(candidate.root, rows)
            size = 0
            for path, (mode, oid) in rows.items():
                payload = payloads[path]
                size += len(payload)
                if size > 16 * 1024 * 1024 or len(payload) > 2 * 1024 * 1024:
                    break
                digest = select._blob_digest(len(payload))
                digest.update(payload)
                if digest.hexdigest() == oid:
                    verified[(head, path)] = oid
        except (OSError, RuntimeError, ValueError, UnicodeError, KeyError, TypeError):
            continue
    return verified


def gap_reason(candidate: Candidate, path: str, record: object, state: object, key: object, *,
               verified_tests=None) -> str:
    """Explain why a certification receipt needs work, or return an empty string if it still applies.

    ``state`` is the file's entry in the graph report (the status the green rule gives it on this tree)
    and ``key`` its result key for this tree. The receipt applies only while the file is green, or
    skipped with every case skipped by an accepted policy, and the receipt's own key equals ``key``.
    """
    if not isinstance(record, dict):
        return 'no certification receipt'
    previous = record.get('origin')
    if not isinstance(previous, dict):
        return 'the receipt has no acquisition identity'
    head = previous.get('head')
    tree = previous.get('tree')
    version = previous.get('python')
    pytest_version = previous.get('pytest')
    environment = previous.get('environment')
    matlab_file = path in getattr(candidate, 'matlab_files', ())
    backend = previous.get('backend')
    if backend != ('matlab' if matlab_file else None):
        return 'the receipt belongs to a different test runner'
    if (previous.get('host') != candidate.host or not isinstance(head, str)
            or not re.fullmatch(select._HEX40, head) or not isinstance(tree, str)
            or not re.fullmatch(select._HEX40, tree) or _origin_tree(candidate.root, head) != tree
            or not isinstance(version, str) or version.split('.')[:2] != candidate.python.split('.')[:2]
            or not matlab_file and (not isinstance(pytest_version, str) or not pytest_version)
            or not isinstance(environment, str) or not re.fullmatch(r'[0-9a-f]{64}', environment)):
        return 'the acquisition source or host does not match the recorded evidence'
    nodes = record.get('nodes')
    if (not isinstance(nodes, list) or not nodes or any(not isinstance(node, str)
            or not node.startswith(path + '::') for node in nodes) or len(nodes) != len(set(nodes))):
        return 'the receipt is missing an exact collection'
    collection = hashlib.sha256(json.dumps(sorted(nodes)).encode('utf-8')).hexdigest()
    if record.get('collection') != collection:
        return 'the receipt does not match the independent collection'
    seq = record.get('seq')
    if type(seq) is not int or seq <= 0:
        return 'the acquisition sequence is missing or invalid'
    origin_tests = _origin_tests(candidate.root, head)
    tested = record.get('test')
    verified_test = (verified_tests or {}).get((head, path))
    if verified_tests is not None and verified_test is None:
        return 'the acquisition test blob could not be verified from its commit'
    if tested is not None and verified_test is not None and tested != verified_test:
        return 'the acquisition test blob differs from its verified commit'
    if tested is None and verified_test is not None:
        tested = verified_test
    if not isinstance(tested, str) or origin_tests.get(path) != tested:
        return 'the acquisition record names a different test file'
    saved = record.get('key')
    if not isinstance(saved, dict) or not isinstance(key, dict):
        return 'the receipt has no result key'
    if select.key_mismatch(saved, key):
        return 'the test or a guarded input changed since this receipt'
    if isinstance(state, dict) and state.get('state') == 'failed':
        return 'a newer matching run failed after this receipt'
    if not isinstance(state, dict) or state.get('state') not in ('green', 'skipped'):
        return 'the file is not green in the graph on this tree'
    runtime = record.get('runtime')
    if matlab_file:
        if (state.get('state') != 'green' or not isinstance(runtime, dict)
                or set(runtime) != {'backend', 'callable', 'identity', 'driver', 'setup'}
                or runtime['backend'] != 'matlab' or runtime['callable'] != path):
            return 'the native file has no verified runtime origins'
        try:
            _matlab_provenance(candidate, head, runtime['identity'], runtime['driver'], runtime['setup'])
        except (OSError, RuntimeError, UnicodeError, ValueError, KeyError) as error:
            return f'the native provenance is unverified ({error})'
        phases = record.get('phases')
        if (record.get('skips') != {} or not isinstance(phases, dict) or set(phases) != set(nodes)
                or not all(_native_passed(phases[node]) for node in nodes)):
            return 'the native receipt has incomplete or ineligible case evidence'
        return ''
    if (not isinstance(runtime, dict) or runtime.get('callable') != path
            or runtime.get('pytest') != 'pytest/__init__.py'
            or not all(isinstance(runtime.get(group), list) and runtime[group]
                       and all(isinstance(source, str) and source.endswith('.py')
                               and not source.startswith('/') and '\\' not in source
                               and '..' not in source.split('/') for source in runtime[group])
                       for group in ('collectors', 'plugins'))):
        return 'the receipt has no verified runtime origins'
    if candidate.marks and _native_reader(candidate.root).unmatched(candidate.marks, nodes, [path]):
        return 'the receipt omits a required native case'
    try:
        result = _validate_phases({'phases': record.get('phases')}, {path: nodes}, candidate.accepts_skip)[path]
    except (TypeError, ValueError) as error:
        return f'the receipt has incomplete or ineligible phase evidence ({error})'
    skips = result['skips']
    if skips != record.get('skips'):
        return 'the receipt has inconsistent skip evidence'
    if path in candidate.mac_required and len(skips) == len(nodes):
        return 'the required file has no passing case'
    return ''
