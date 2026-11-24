"""Committed-candidate and membership checks for the Cairn graph's release view.

Promises:
- Derive the required file roster from the committed project and its native host.
- A verdict sees the same exact candidate before and after reading evidence.
- Bind saved evidence to its original source, host, interpreter and relevant
  environment data. A missing or inapplicable receipt remains a gap.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import shutil
import sys
from dataclasses import dataclass
from functools import lru_cache, partial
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
                'install/_scaffold/install.py', 'tests/tier_inventory.py', 'tests/security_manifest.py'}
    if not required <= entries.keys():
        raise ValueError('the committed release readers are incomplete')
    for name, (mode, kind, oid) in entries.items():
        if not name.endswith('.py') or not name.startswith(('release/', 'install/', 'tests/')):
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


def _file_digest(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def _pytest_runtime() -> list:
    """Hash installed sources of the pytest runtime and its built-in dependencies."""
    packages = []
    for name in ('pytest', 'pluggy', 'packaging', 'iniconfig', 'pygments', 'colorama'):
        try:
            distribution = importlib.metadata.distribution(name)
        except importlib.metadata.PackageNotFoundError:
            if name == 'pytest':
                raise ValueError('pytest is unavailable in the certification environment') from None
            packages.append((name, None))
            continue
        paths = sorted(path for path in distribution.files or ()
                       if path.suffix == '.py' and '..' not in path.parts)
        if not paths:
            raise ValueError(f'the installed sources for {name} could not be verified')
        entries = [(path.as_posix(), _file_digest(distribution.locate_file(path))) for path in paths]
        packages.append((name, distribution.version, entries))
    return packages


def _environment(fingerprint: dict) -> str:
    """Identify the approved pytest runtime, interpreter and known toolchain inputs."""
    packages = sorted((dist.metadata.get('Name', ''), dist.version or '',
                       hashlib.sha256((dist.read_text('RECORD') or '').encode()).hexdigest())
                      for dist in importlib.metadata.distributions())
    tools = {name: _file_digest(Path(path)) if (path := shutil.which(name)) else None
             for name in ('git', 'bash', 'sh', 'ssh-keygen', 'ssh-agent', 'openssl',
                          'gitleaks', 'bandit', 'pwsh', 'powershell')}
    raw = json.dumps([platform.release(), platform.machine(), _file_digest(Path(sys.executable)),
                      packages, _pytest_runtime(), tools, fingerprint],
                     sort_keys=True, allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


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
    select_inventory: object = None

    def verify(self) -> None:
        """Recheck the candidate's identity and exact checkout bytes."""
        if _identity(self.root) != (self.head, self.tree):
            raise ValueError('the candidate HEAD or tree changed')
        self.verify_bytes(self.root, self.head)

    def origin(self, fingerprint: dict) -> dict:
        """Return the initial identity recorded with a validated receipt."""
        return {'head': self.head, 'tree': self.tree, 'host': self.host,
                'python': self.python, 'environment': _environment(fingerprint)}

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
    try:
        from release import check_release_test_members, security_check
        from tests import tier_inventory
    except ImportError as error:
        raise ValueError('the independent Cairn release readers are unavailable') from error
    finally:
        sys.path[:] = old_path
    for module, relative in (
        (security_check, 'release/security_check.py'),
        (check_release_test_members, 'release/check_release_test_members.py'),
        (tier_inventory, 'tests/tier_inventory.py'),
    ):
        _module_at(root, module, relative)
    security_check._verify_committed_checkout(root, head)
    tracked = {path for path in security_check._committed_blobs(root, head) if _test_path(path)}
    found = tier_inventory.find_test_files(root / 'tests')
    files = frozenset(tier_inventory.certification_files(
        found, host=host, config=root / 'tests/test_tiers.json', test_dir=root / 'tests', root=root,
        tracked_paths=tracked, require_tracked=True))
    membership = check_release_test_members
    mac_required = frozenset(membership.required_files(root, None)) if host == 'mac' else frozenset()
    if mac_required - files:
        raise ValueError('the independent Mac membership is missing from its roster')
    native = membership.other_platform_skips(root, os.name)
    owner, _, _ = tier_inventory.classify(found, tier_inventory.load_tiers(root / 'tests/test_tiers.json'))
    gate = json.loads((root / 'tests/fixtures/gate_manifest.json').read_bytes())
    frozen = gate.get('frozen_files') if isinstance(gate, dict) else None
    protected_roster = gate.get('protected_roster') if isinstance(gate, dict) else None
    protected_paths = protected_roster.get('protected_python_paths') if isinstance(protected_roster, dict) else None
    if (not isinstance(frozen, dict) or not frozen or not isinstance(protected_paths, list)
            or not protected_paths or not all(isinstance(path, str) for path in protected_paths)):
        raise ValueError('the release gate protected paths could not be verified')
    protected = ((set(frozen) | set(protected_paths)) & tracked
                 | {path for path in tracked if owner.get(Path(path).stem) == 'security'})
    conftest = ast.parse((root / 'tests/conftest.py').read_bytes())
    limits = [ast.literal_eval(node.value) for node in conftest.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == 'BROAD_RUN_FILE_THRESHOLD'
                      for target in node.targets)]
    if len(limits) != 1 or type(limits[0]) is not int or limits[0] < 1:
        raise ValueError('the configured broad-run guard limit could not be read')
    return Candidate(root, head, tree, host, platform.python_version(), files, mac_required,
                     native.other_platform, native.this_platform, frozenset(protected), limits[0],
                     security_check._verify_committed_checkout,
                     partial(tier_inventory.tests_for_paths, files=found, root=root))


def _validate_collection(root: Path, requested: set[str], facts: dict) -> dict[str, list[str]]:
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
    return grouped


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


def collect_nodes(candidate: Candidate, raw: dict, files: set[str]) -> dict[str, list[str]]:
    """Read exact collected IDs and required native members from the real plug-in report."""
    if not raw or raw['collectErrors'] or raw['collectSkips']:
        raise ValueError('pytest did not completely collect the named files')
    facts = raw.get('certificate')
    if not isinstance(facts, dict):
        raise ValueError('pytest did not return certification collection facts')
    required = candidate.other_native | candidate.local_native
    nodes = _validate_collection(candidate.root, files, facts)
    for path, members in nodes.items():
        prefix = path + '::'
        if any(node.startswith(prefix) and node not in members for node in required):
            raise ValueError(f'{path} omits a required native identity')
    return nodes


def receipts(candidate: Candidate, raw: dict, expected: dict[str, list[str]], origin: dict) -> dict:
    """Create receipts only for files whose exact cases produced eligible outcomes."""
    found = collect_nodes(candidate, raw, set(expected))
    if any(set(found[path]) != set(nodes) for path, nodes in expected.items()):
        raise ValueError('runtime collection differs from the independent collection')
    facts = raw['certificate']
    entries = facts.get('phases')
    if not isinstance(entries, dict) or set(entries) != {node for nodes in found.values() for node in nodes}:
        raise ValueError('per-case evidence is incomplete or includes foreign cases')
    accepted = {}
    for path, nodes in found.items():
        bounded = {**facts, 'phases': {node: entries[node] for node in nodes}}
        try:
            result = _validate_phases(bounded, {path: nodes}, candidate.accepts_skip)[path]
        except ValueError:
            continue
        if path in candidate.mac_required and len(result['skips']) == len(nodes):
            continue
        accepted[path] = {**result, 'origin': origin}
    return accepted


@lru_cache(maxsize=8)
def _changed_paths(root: Path, first: str, last: str) -> tuple[str, ...] | None:
    """Return the full committed delta, including removed paths."""
    diff = test_graph._run_git(root, ['--no-replace-objects', 'diff', '--name-only',
                                     '--no-renames', '-z', first, last, '--'])
    if diff.returncode:
        return None
    return tuple(path.decode('utf-8') for path in diff.stdout.split(b'\0') if path)


@lru_cache(maxsize=8)
def _known_affected(candidate: Candidate, earlier: str, changes: tuple[str, ...]) -> frozenset[str]:
    """Take the union of the graph's guards and the independent path mapping."""
    root = candidate.root
    config = test_graph.load_config(Path(__file__).resolve().parent)
    old, new = test_graph._build_trees(root, test_graph._list_revision(root, earlier),
                                       test_graph._list_revision(root, candidate.head), False, config)
    selected = set(test_graph.select_tests(old, new, config)['selected'])
    if candidate.select_inventory is not None:
        # The independent path reader takes existing files. The graph reads
        # both committed sides, so a deletion still reaches its named guards.
        present = [path for path in changes if path in new and (root / path).is_file()]
        selected.update(path.relative_to(root).as_posix() for path in candidate.select_inventory(present))
    return frozenset(selected)


def _literal_test(root: Path, path: str) -> bool:
    """Prove a test file only compares literals and has no fixtures or file readers."""
    for directory in (Path(path).parent, *Path(path).parent.parents):
        hook = root / directory / 'conftest.py'
        if hook.exists():
            tree = ast.parse(hook.read_bytes())
            statements = tree.body[1:] if ast.get_docstring(tree) is not None else tree.body
            if any(not isinstance(node, ast.Pass) for node in statements):
                return False
    tree = ast.parse((root / path).read_bytes())
    body = list(tree.body)
    if body and ast.get_docstring(tree) is not None:
        body.pop(0)
    if not body:
        return False
    for function in body:
        if (not isinstance(function, ast.FunctionDef) or not function.name.startswith('test_')
                or function.decorator_list or function.returns is not None
                or any(ast.iter_child_nodes(function.args))):
            return False
        for assertion in function.body:
            if not (isinstance(assertion, ast.Assert) and all(
                isinstance(node, (ast.Assert, ast.Constant, ast.Compare, ast.cmpop,
                                  ast.BoolOp, ast.boolop, ast.UnaryOp, ast.unaryop))
                for node in ast.walk(assertion)
            )):
                return False
    return True


def _same_inputs(candidate: Candidate, path: str, previous: dict) -> bool:
    earlier = previous.get('head')
    if not isinstance(earlier, str) or not re.fullmatch(test_graph._HEX40, earlier):
        return False
    if earlier == candidate.head:
        return previous.get('tree') == candidate.tree
    tree = test_graph._run_git(candidate.root, ['--no-replace-objects', 'rev-parse', '--verify',
                                                f'{earlier}^{{tree}}'])
    if tree.returncode or tree.stdout.decode('ascii').strip() != previous.get('tree'):
        return False
    if previous.get('tree') == candidate.tree:
        return True
    changes = _changed_paths(candidate.root, earlier, candidate.head)
    if not changes or not all(change.startswith('docs/') and change.endswith('.md') for change in changes):
        return False
    # A literal-only test has no data or fixture input from docs. Any file
    # with a wider relationship needs affirmative evidence or remains a gap.
    return (_literal_test(candidate.root, path)
            and path not in _known_affected(candidate, earlier, changes))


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


def gap_reason(candidate: Candidate, path: str, record: object, origin: dict, board: dict,
               current_ids: dict, state: str) -> str:
    """Explain why a certification receipt needs work, or return an empty string if it still applies."""
    if state == 'failed':
        return 'a matching run failed'
    if not isinstance(record, dict):
        return 'no certification receipt'
    previous = record.get('origin')
    if not isinstance(previous, dict):
        return 'the receipt has no acquisition identity'
    if any(previous.get(key) != origin[key] for key in ('host', 'python', 'environment')):
        return 'the host, interpreter or toolchain evidence changed'
    if not _same_inputs(candidate, path, previous):
        return 'the source changed or its unchanged inputs could not be proved'
    nodes = record.get('nodes')
    if (not isinstance(nodes, list) or not nodes or any(not isinstance(node, str)
            or not node.startswith(path + '::') for node in nodes) or len(nodes) != len(set(nodes))):
        return 'the receipt is missing an exact collection'
    collection = hashlib.sha256(json.dumps(sorted(nodes)).encode('utf-8')).hexdigest()
    if record.get('collection') != collection:
        return 'the receipt does not match the independent collection'
    snapshots = board['snapshots']
    snapshot, seq = record.get('snapshot'), record.get('seq')
    if not isinstance(snapshot, str) or snapshot not in snapshots or type(seq) is not int or not 0 < seq <= board['seq']:
        return 'the acquisition snapshot is missing or expired'
    tested = snapshots[snapshot]['paths'].get(path)
    if not tested or _origin_tests(candidate.root, previous['head']).get(path) != tested:
        return 'the acquisition snapshot has a different test file'
    for failure in board['files'].get(path, {}).get('fail', ()):
        failed_snapshot = snapshots[failure['snapshot']]['paths']
        if failure['seq'] > seq and (failure['snapshot'] == snapshot or failed_snapshot == current_ids):
            return 'a newer matching run failed after this receipt'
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
