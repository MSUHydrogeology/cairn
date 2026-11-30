"""Committed-candidate and membership checks for the Cairn graph's release view.

Promises:
- Derive the required file roster from the committed project and its native host.
- A verdict sees the same exact candidate before and after reading evidence.
- Bind saved evidence to its original source, host, interpreter and relevant
  environment data. A missing or inapplicable receipt remains a gap.
- Verify a saved root file list against its own committed configuration.
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.metadata
import json
import os
import platform
import re
import sys
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

if __package__:
    from . import test_graph
else:
    import test_graph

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
    head = test_graph._verify_revision(root, 'HEAD')
    if head is None:
        raise ValueError('the checkout does not identify a committed candidate')
    tree = test_graph._run_git(root, ['--no-replace-objects', 'rev-parse', '--verify', f'{head}^{{tree}}'])
    if tree.returncode or not re.fullmatch(test_graph._HEX40, tree.stdout.decode('ascii').strip()):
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


def _verify_readers(root: Path, head: str) -> None:
    """Check the release readers against the candidate before importing them."""
    listed = test_graph._run_git(root, ['--no-replace-objects', 'ls-tree', '-rz', head])
    if listed.returncode:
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
    required = {'release/security_check.py', 'release/check_release_test_members.py',
                'install/_scaffold/install.py', 'dev/tools/test_graph_roster.py', 'tests/security_manifest.py',
                'dev/tools/test_graph_certify.py'}
    if not required <= entries.keys():
        raise ValueError('the committed release readers are incomplete')
    for name, (mode, kind, oid) in entries.items():
        if not name.endswith('.py') or not name.startswith(('release/', 'install/', 'tests/', 'dev/tools/')):
            continue
        path = root / name
        if (mode not in (b'100644', b'100755') or kind != b'blob' or not path.is_file()
                or path.is_symlink() or not path.resolve().is_relative_to(root)):
            raise ValueError('the committed release readers include an unusable source path')
        raw = path.read_bytes()
        digest = test_graph._blob_digest(len(raw))
        digest.update(raw)
        if digest.hexdigest().encode('ascii') != oid:
            raise ValueError(f'release reader source changed: {path.relative_to(root).as_posix()}')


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
    other_native: frozenset[str]
    local_native: frozenset[str]
    protected: frozenset[str]
    batch_limit: int
    verify_bytes: object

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
        if path not in self.files or node in self.local_native or not isinstance(observed, dict):
            return False
        marker = phase == 'setup' and observed == {'kind': 'mark'}
        if node in self.other_native:
            other = 'posix' if self.host == 'windows' else 'nt'
            return marker and reason == f'requires native {other} test host'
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
    """Import the candidate's roster module the way ``test_graph_certify`` is imported, and check its origin.

    The module is removed from ``sys.modules`` and the package first, so a copy imported earlier cannot stand
    in for the candidate's. The module must read the candidate's ``pyproject.toml`` through the one
    ``test_graph`` this module uses, and that object must come from the candidate."""
    old_path = sys.path[:]
    sys.path.insert(0, str(root))
    name = f'{__package__}.test_graph_roster' if __package__ else 'test_graph_roster'
    sys.modules.pop(name, None)
    if __package__:
        package = sys.modules.get(__package__)
        if package is not None and hasattr(package, 'test_graph_roster'):
            delattr(package, 'test_graph_roster')
    try:
        roster = importlib.import_module(name)
    except ImportError as error:
        raise ValueError('the independent Cairn release readers are unavailable') from error
    finally:
        sys.path[:] = old_path
    _module_at(root, roster, 'dev/tools/test_graph_roster.py')
    if getattr(roster, 'test_graph', None) is not test_graph:
        raise ValueError('the roster module reads through a different test_graph')
    _module_at(root, roster.test_graph, 'dev/tools/test_graph.py')
    return roster


def open_candidate(root: Path) -> Candidate:
    """Verify the project and derive the release roster from independent rules."""
    root = root.resolve(strict=True)
    host = {'darwin': 'mac', 'linux': 'linux', 'win32': 'windows'}.get(sys.platform)
    if host is None or sys.version_info[:2] != (3, 13):
        raise ValueError('Cairn certification requires Mac, Linux or Windows under Python 3.13')
    if not sys.dont_write_bytecode:
        raise ValueError('start certification with python -B to keep the checkout exact')
    head, tree = _identity(root)
    _verify_readers(root, head)
    old_path = sys.path[:]
    sys.path.insert(0, str(root))
    core_name = f'{__package__}.test_graph_certify' if __package__ else 'test_graph_certify'
    sys.modules.pop(core_name, None)
    if __package__:
        package = sys.modules.get(__package__)
        if package is not None and hasattr(package, 'test_graph_certify'):
            delattr(package, 'test_graph_certify')
    try:
        from release import check_release_test_members, security_check
        test_graph_certify = importlib.import_module(core_name)
    except ImportError as error:
        raise ValueError('the independent Cairn release readers are unavailable') from error
    finally:
        sys.path[:] = old_path
    for module, relative in (
        (security_check, 'release/security_check.py'),
        (check_release_test_members, 'release/check_release_test_members.py'),
        (test_graph_certify, 'dev/tools/test_graph_certify.py'),
    ):
        _module_at(root, module, relative)
    roster = _import_roster(root)
    security_check._verify_committed_checkout(root, head)
    tracked = {path for path in security_check._committed_blobs(root, head) if _test_path(path)}
    found = roster.find_test_files(root / 'tests')
    files = frozenset(roster.certification_files(
        found, host=host, config=root / 'pyproject.toml', test_dir=root / 'tests', root=root,
        tracked_paths=tracked, require_tracked=True))
    membership = check_release_test_members
    mac_required = frozenset(membership.required_files(root, None)) if host == 'mac' else frozenset()
    if mac_required - files:
        raise ValueError('the independent Mac membership is missing from its roster')
    native = membership.other_platform_skips(root, os.name)
    owner, _, _ = roster.classify(found, roster.load_tiers(root / 'pyproject.toml'))
    gate = json.loads((root / 'tests/fixtures/gate_manifest.json').read_bytes())
    frozen = gate.get('frozen_files') if isinstance(gate, dict) else None
    protected_roster = gate.get('protected_roster') if isinstance(gate, dict) else None
    protected_paths = protected_roster.get('protected_python_paths') if isinstance(protected_roster, dict) else None
    if (not isinstance(frozen, dict) or not frozen or not isinstance(protected_paths, list)
            or not protected_paths or not all(isinstance(path, str) for path in protected_paths)):
        raise ValueError('the release gate protected paths could not be verified')
    protected = ((set(frozen) | set(protected_paths)) & tracked
                 | {path for path in tracked if owner.get(Path(path).stem) == 'security'})
    limit = test_graph._test_file_limit(root, 'BROAD_RUN_FILE_THRESHOLD')
    return Candidate(root, head, tree, host, platform.python_version(), files, mac_required,
                     native.other_platform, native.this_platform, frozenset(protected), limit,
                     security_check._verify_committed_checkout)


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
    local_paths = {Path(path).resolve() for path in conftests} | {root / 'dev/tools/test_graph_plugin.py'}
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
    required = candidate.other_native | candidate.local_native
    nodes, origins = _validate_collection(candidate.root, files, facts)
    for path, members in nodes.items():
        prefix = path + '::'
        if any(node.startswith(prefix) and node not in members for node in required):
            raise ValueError(f'{path} omits a required native identity')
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


@lru_cache(maxsize=8)
def _origin_tree(root: Path, head: str) -> str | None:
    """Read the immutable tree at the acquisition commit."""
    result = test_graph._run_git(root, ['--no-replace-objects', 'rev-parse', '--verify', f'{head}^{{tree}}'])
    return result.stdout.decode('ascii').strip() if result.returncode == 0 else None


@lru_cache(maxsize=8)
def _origin_tests(root: Path, head: str) -> dict[str, str]:
    """Read the immutable test blob identities available at acquisition."""
    result = test_graph._run_git(root, ['--no-replace-objects', 'ls-tree', '-rz', head, '--', 'tests'])
    if result.returncode:
        return {}
    entries = {}
    for row in result.stdout.split(b'\0'):
        if row:
            fields, path = row.split(b'\t', 1)
            mode, kind, oid = fields.split()
            if mode in (b'100644', b'100755') and kind == b'blob':
                entries[path.decode('utf-8')] = oid.decode('ascii')
    return entries


def _origin_path_config(candidate: Candidate, head: str, entries: dict, config: dict) -> dict:
    """Use a past root-file list only after checking its exact committed bytes."""
    if head == candidate.head:
        return config
    from release import security_check

    path = 'pyproject.toml'
    mode, oid = entries[path]
    if mode not in ('100644', '100755'):
        raise ValueError('historical graph configuration is not a regular blob')
    sized = security_check._git_bytes_at(
        candidate.root, '--no-replace-objects', 'cat-file', '-s', oid)
    if sized.returncode or not sized.stdout.strip().isdigit():
        raise ValueError('historical graph configuration size could not be checked')
    size = int(sized.stdout.strip())
    if size > test_graph._CONFIG_LIMIT:
        raise ValueError('historical graph configuration exceeds the size limit')
    raw = security_check._read_committed_payloads(candidate.root, {path: (mode, oid)})[path]
    digest = test_graph._blob_digest(len(raw))
    digest.update(raw)
    if len(raw) != size or digest.hexdigest() != oid:
        raise ValueError('historical graph configuration does not match its Git blob')
    tool = tomllib.loads(raw.decode('utf-8'))['tool']
    if 'test_board' in tool:
        raise ValueError('historical graph configuration has an unsupported table')
    table = tool['test_graph']
    test_graph._validate_table(table)
    earlier, current = table['roots'], config['roots']
    # Listed and declared roots track the same paths and Git blob IDs. The
    # current classifier loads exact historical source bytes for selection.
    if len(earlier) != len(current) or any(
            old != new and not (new['kind'] == 'declared' and old == dict(new, kind='listed'))
            for old, new in zip(earlier, current)):
        raise ValueError('historical graph root directories differ from the candidate')
    return dict(config, rootFiles=frozenset(table['root_files']))


def recover_legacy_snapshots(candidate: Candidate, board: dict, config: dict, paths=None) -> dict:
    """Rebuild a bounded set of evicted legacy inputs from their exact Git objects.

    The returned rows are ephemeral selector inputs; this function never
    changes the board or writes recovered objects. Each distinct acquisition
    is read at most once. Invalid, oversized, or nonmatching history is simply
    left unrecovered so its receipt remains a named gap.
    """
    try:
        from release import security_check
    except ImportError:
        return {}
    recovered, seen = {}, set()
    receipts = board.get('certification', {})
    needed = set(paths) if paths is not None else set(candidate.files)
    if len(needed) > 20000:
        return {}
    tasks = []
    base = board.get('certification_base')
    if isinstance(base, dict):
        tasks.append({'snapshot': base.get('snapshot'),
                      'origin': {'head': base.get('head'), 'tree': base.get('tree')},
                      '_base': True})
    legacy = base is None
    tasks.extend(receipt for path, receipt in receipts.items()
                 if path in needed and isinstance(receipt, dict)
                 and receipt.get('test') is None and legacy)
    for receipt in tasks:
        if not isinstance(receipt, dict):
            continue
        snapshot = receipt.get('snapshot')
        origin = receipt.get('origin')
        head = origin.get('head') if isinstance(origin, dict) else None
        if (not isinstance(snapshot, str) or not re.fullmatch(r'[0-9a-f]{64}', snapshot)):
            continue
        stored = board.get('snapshots', {}).get(snapshot)
        if not isinstance(head, str) or not re.fullmatch(test_graph._HEX40, head):
            continue
        key = (head, snapshot)
        if key in seen or len(seen) >= len(needed) + (1 if isinstance(base, dict) else 0):
            continue
        seen.add(key)
        try:
            tree_result = security_check._git_bytes_at(
                candidate.root, '--no-replace-objects', 'rev-parse', '--verify', f'{head}^{{tree}}')
            tree_id = tree_result.stdout.decode('ascii').strip() if tree_result.returncode == 0 else ''
            if tree_id != origin.get('tree') or not re.fullmatch(test_graph._HEX40, tree_id):
                continue
            entries = security_check._committed_blobs(candidate.root, head)
            origin_config = _origin_path_config(candidate, head, entries, config)
            paths_typed, paths_plain, tree, code_entries = {}, {}, {}, {}
            for path, (mode, oid) in entries.items():
                kind = test_graph._kind(path, origin_config)
                if kind is None:
                    continue
                if mode not in ('100644', '100755', '120000'):
                    raise ValueError('unsupported committed input mode')
                symlink = mode == '120000'
                content = b'\0symlink ' + oid.encode('ascii') if symlink else None
                paths_typed[path] = paths_plain[path] = oid
                if not test_graph._is_code_path(path, origin_config):
                    value = test_graph._data_value(path, oid, content)
                    paths_typed[path] = value.decode('ascii')
                    tree[path] = value
                if test_graph._has_source_bytes(path, origin_config):
                    if symlink:
                        tree[path] = content
                    else:
                        code_entries[path] = (mode, oid)
            if len(code_entries) > 20000:
                continue
            payloads = security_check._read_committed_payloads(candidate.root, code_entries)
            size = 0
            for path, (_mode, oid) in code_entries.items():
                payload = payloads[path]
                size += len(payload)
                if size > 16 * 1024 * 1024 or len(payload) > 2 * 1024 * 1024:
                    raise ValueError('recovered code exceeds the bounded input size')
                digest = test_graph._blob_digest(len(payload))
                digest.update(payload)
                if digest.hexdigest() != oid:
                    raise ValueError('a recovered code blob does not match its Git identity')
                tree[path] = payload
            typed_digest = hashlib.sha256(json.dumps(sorted(paths_typed.items())).encode('utf-8')).hexdigest()
            plain_digest = hashlib.sha256(json.dumps(sorted(paths_plain.items())).encode('utf-8')).hexdigest()
            if typed_digest == snapshot:
                paths = paths_typed
            elif plain_digest == snapshot:
                paths = paths_plain
            else:
                continue
            if isinstance(stored, dict) and stored.get('paths') != paths:
                continue
            recovered[snapshot] = {'paths': paths, 'tree': tree, 'head': head}
        except (OSError, RuntimeError, ValueError, UnicodeError, KeyError, TypeError):
            continue
    return recovered


def verify_snapshot_code(candidate: Candidate, board: dict, snapshot: str, config: dict) -> str:
    """Verify every code blob named by a later failure snapshot before comparison."""
    entry = board.get('snapshots', {}).get(snapshot)
    if not isinstance(entry, dict) or not isinstance(entry.get('paths'), dict):
        return 'a newer failure input record is missing or expired'
    digest = hashlib.sha256(json.dumps(sorted(entry['paths'].items())).encode('utf-8')).hexdigest()
    if digest != snapshot:
        return 'a newer failure input record does not match its stored digest'
    try:
        from release import security_check

        code_entries = {}
        for path, identity in entry['paths'].items():
            oid = test_graph._source_blob_id(path, identity, config)
            if oid is not None:
                code_entries[path] = ('100644', oid)
        if len(code_entries) > 20000:
            return 'a newer failure input record exceeds the verification limit'
        payloads = security_check._read_committed_payloads(candidate.root, code_entries)
        size = 0
        for path, (_mode, oid) in code_entries.items():
            payload = payloads[path]
            size += len(payload)
            if size > 16 * 1024 * 1024 or len(payload) > 2 * 1024 * 1024:
                return 'a newer failure input record exceeds the verification limit'
            digest = test_graph._blob_digest(len(payload))
            digest.update(payload)
            if digest.hexdigest() != oid:
                return 'a newer failure code blob does not match its Git identity'
    except (OSError, RuntimeError, ValueError, UnicodeError, KeyError, TypeError):
        return 'a newer failure code blob could not be verified'
    return ''


def verified_acquisition_tests(candidate: Candidate, receipts: dict, paths) -> dict:
    """Return test blob IDs only for exact, raw-Git verified acquisition commits."""
    try:
        from release import security_check
    except ImportError:
        return {}
    grouped = {}
    for path in paths:
        receipt = receipts.get(path)
        origin = receipt.get('origin') if isinstance(receipt, dict) else None
        head = origin.get('head') if isinstance(origin, dict) else None
        tree = origin.get('tree') if isinstance(origin, dict) else None
        if (isinstance(head, str) and re.fullmatch(test_graph._HEX40, head)
                and isinstance(tree, str) and re.fullmatch(test_graph._HEX40, tree)):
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
                digest = test_graph._blob_digest(len(payload))
                digest.update(payload)
                if digest.hexdigest() == oid:
                    verified[(head, path)] = oid
        except (OSError, RuntimeError, ValueError, UnicodeError, KeyError, TypeError):
            continue
    return verified


def validate_current_base(candidate: Candidate, board: dict, config: dict, verified_inputs=None) -> str:
    """Prove the saved rolling input map names its committed candidate exactly."""
    base = board.get('certification_base')
    if base is None:
        return ''  # format 7/8 receipts use their original acquisition input
    if (not isinstance(base, dict) or base.get('version') != 1
            or base.get('host') != candidate.host or not isinstance(base.get('head'), str)
            or not re.fullmatch(test_graph._HEX40, base['head'])
            or not isinstance(base.get('tree'), str) or not re.fullmatch(test_graph._HEX40, base['tree'])):
        return 'the current release input record is malformed or belongs to another host'
    if _origin_tree(candidate.root, base['head']) != base['tree']:
        return 'the current release input record does not match its committed tree'
    snapshot = base.get('snapshot')
    stored = board.get('snapshots', {}).get(snapshot)
    if not isinstance(stored, dict) or not isinstance(stored.get('paths'), dict):
        return 'the current release input record is missing or expired'
    recovered = (verified_inputs or {}).get(snapshot)
    if (isinstance(recovered, dict) and recovered.get('head') == base['head']
            and recovered.get('paths') == stored['paths']):
        return ''
    try:
        from release import security_check

        entries = security_check._committed_blobs(candidate.root, base['head'])
        origin_config = _origin_path_config(candidate, base['head'], entries, config)
        expected = {}
        for path, (mode, oid) in entries.items():
            if test_graph._kind(path, origin_config) is None:
                continue
            if mode not in ('100644', '100755', '120000'):
                return 'the current release input record contains an unsupported Git mode'
            content = b'\0symlink ' + oid.encode('ascii') if mode == '120000' else None
            expected[path] = (oid if test_graph._is_code_path(path, origin_config)
                              else test_graph._data_value(path, oid, content).decode('ascii'))
        digest = hashlib.sha256(json.dumps(sorted(expected.items())).encode('utf-8')).hexdigest()
        if (digest != snapshot or expected != stored['paths']):
            return 'the current release input record differs from its committed candidate'
        code_problem = ('' if snapshot in (verified_inputs or {}) else
                        verify_snapshot_code(candidate, board, snapshot, config))
        if code_problem:
            return 'the current release input code could not be verified'
    except (OSError, RuntimeError, ValueError, UnicodeError, KeyError, TypeError):
        return 'the current release input record could not be verified'
    return ''


def gap_reason(candidate: Candidate, path: str, record: object, board: dict, selected, base=None, *,
               config=None, verified_tests=None, verified_inputs=None, verify_snapshot=None) -> str:
    """Explain why a certification receipt needs work, or return an empty string if it still applies."""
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
    if (previous.get('host') != candidate.host or not isinstance(head, str)
            or not re.fullmatch(test_graph._HEX40, head) or not isinstance(tree, str)
            or not re.fullmatch(test_graph._HEX40, tree) or _origin_tree(candidate.root, head) != tree
            or not isinstance(version, str) or version.split('.')[:2] != candidate.python.split('.')[:2]
            or not isinstance(pytest_version, str) or not pytest_version
            or not isinstance(environment, str) or not re.fullmatch(r'[0-9a-f]{64}', environment)):
        return 'the acquisition source or host does not match the recorded evidence'
    nodes = record.get('nodes')
    if (not isinstance(nodes, list) or not nodes or any(not isinstance(node, str)
            or not node.startswith(path + '::') for node in nodes) or len(nodes) != len(set(nodes))):
        return 'the receipt is missing an exact collection'
    collection = hashlib.sha256(json.dumps(sorted(nodes)).encode('utf-8')).hexdigest()
    if record.get('collection') != collection:
        return 'the receipt does not match the independent collection'
    snapshots = board['snapshots']
    snapshot, seq = record.get('snapshot'), record.get('seq')
    if not isinstance(snapshot, str) or not re.fullmatch(r'[0-9a-f]{64}', snapshot):
        return 'the acquisition snapshot identity is malformed'
    if type(seq) is not int or not 0 < seq <= board['seq']:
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
    if tested is None:
        if snapshot not in snapshots:
            recovered = (verified_inputs or {}).get(snapshot, {})
            tested = recovered.get('paths', {}).get(path)
        else:
            tested = snapshots[snapshot]['paths'].get(path)
    if not isinstance(tested, str) or origin_tests.get(path) != tested:
        return 'the acquisition snapshot has a different test file'
    baseline = base if isinstance(base, dict) else board.get('certification_base')
    baseline_snapshot = baseline.get('snapshot') if isinstance(baseline, dict) else snapshot
    if not isinstance(baseline_snapshot, str) or not re.fullmatch(r'[0-9a-f]{64}', baseline_snapshot):
        return 'the current release input record has no candidate identity'
    if baseline_snapshot not in snapshots:
        if baseline_snapshot not in (verified_inputs or {}):
            if baseline is None:
                return 'the acquisition snapshot is missing or expired'
            return 'the current release input record is missing or expired'
    baseline_head = baseline.get('head') if isinstance(baseline, dict) else head
    if not isinstance(baseline_head, str):
        return 'the current release input record has no candidate identity'
    if verify_snapshot is not None:
        snapshot_problem = verify_snapshot(baseline_snapshot)
        if snapshot_problem:
            return snapshot_problem
    if baseline is None and baseline_snapshot not in (verified_inputs or {}):
        return 'the acquisition input record could not be recovered from its commit'
    if path in selected(baseline_snapshot, baseline_head):
        return 'the test or a guarded input changed since this receipt'
    if record.get('failure_evicted'):
        return 'a newer failure could no longer be checked against this receipt'
    for failure in board['files'].get(path, {}).get('fail', ()):
        if failure['seq'] > seq:
            if verify_snapshot is not None:
                snapshot_problem = verify_snapshot(failure['snapshot'])
                if snapshot_problem:
                    return snapshot_problem
            if path not in selected(failure['snapshot'], failure=True):
                return 'a newer matching run failed after this receipt'
    runtime = record.get('runtime')
    if (not isinstance(runtime, dict) or runtime.get('callable') != path
            or runtime.get('pytest') != 'pytest/__init__.py'
            or not all(isinstance(runtime.get(group), list) and runtime[group]
                       and all(isinstance(source, str) and source.endswith('.py')
                               and not source.startswith('/') and '\\' not in source
                               and '..' not in source.split('/') for source in runtime[group])
                       for group in ('collectors', 'plugins'))):
        return 'the receipt has no verified runtime origins'
    if any(node.startswith(path + '::') and node not in nodes
           for node in candidate.other_native | candidate.local_native):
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
