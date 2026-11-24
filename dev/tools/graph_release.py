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
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

if __package__:
    from . import test_graph
else:
    import test_graph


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
    roots = ('release', 'install/_scaffold', 'tests')
    listed = test_graph._run_git(root, ['--no-replace-objects', 'ls-tree', '-rz', head, '--', *roots])
    if listed.returncode:
        raise ValueError('the committed release readers could not be listed')
    for row in listed.stdout.split(b'\0'):
        if not row:
            continue
        fields, name = row.split(b'\t', 1)
        if not name.endswith(b'.py'):
            continue
        mode, kind, oid = fields.split()
        path = root / name.decode('utf-8')
        if (mode not in (b'100644', b'100755') or kind != b'blob' or not path.is_file()
                or path.is_symlink() or not path.resolve().is_relative_to(root)):
            raise ValueError('the committed release readers include an unusable source path')
        raw = path.read_bytes()
        digest = test_graph._blob_digest(len(raw))
        digest.update(raw)
        if digest.hexdigest().encode('ascii') != oid:
            raise ValueError(f'release reader source changed: {path.relative_to(root).as_posix()}')


def _environment(fingerprint: dict) -> str:
    """Identify the interpreter and available package metadata without exporting paths."""
    packages = sorted((dist.metadata.get('Name', ''), dist.version or '',
                       hashlib.sha256((dist.read_text('RECORD') or '').encode()).hexdigest())
                      for dist in importlib.metadata.distributions())
    with Path(sys.executable).open('rb') as handle:
        interpreter = hashlib.file_digest(handle, 'sha256').hexdigest()
    raw = json.dumps([platform.release(), platform.machine(), interpreter,
                      packages, fingerprint], sort_keys=True, allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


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
        return {'head': self.head, 'tree': self.tree, 'host': self.host,
                'python': self.python, 'environment': _environment(fingerprint)}

    def accepts_skip(self, node: str, reason: str) -> bool:
        """Recognize the independent native policy and exact source-authored skips."""
        path, _, test = node.partition('::')
        if path not in self.files or node in self.local_native:
            return False
        if node in self.other_native:
            other = 'posix' if self.host == 'windows' else 'nt'
            return reason == f'requires native {other} test host'
        if path in self.mac_required or path in self.protected:
            return False
        source = ast.parse((self.root / path).read_bytes())
        names = [part.split('[', 1)[0] for part in test.split('::')]
        candidates = []
        scopes = [source]
        for name in names:
            match = next((item for item in scopes[-1].body
                          if isinstance(item, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                          and item.name == name), None)
            if match is None:
                return False
            scopes.append(match)
            candidates.extend(match.decorator_list)
        candidates.extend(scopes[-1].body)
        candidates.extend(item for item in source.body if isinstance(item, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == 'pytestmark'
                                  for target in item.targets))
        for part in candidates:
            for call in ast.walk(part):
                if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute)
                        or call.func.attr not in {'skip', 'skipif'}):
                    continue
                values = [keyword.value for keyword in call.keywords if keyword.arg == 'reason']
                if call.func.attr == 'skip' and call.args:
                    values.append(call.args[0])
                if any(isinstance(value, ast.Constant) and value.value == reason for value in values):
                    return True
        return False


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
    protected = frozenset(path for path in tracked if owner.get(Path(path).stem) == 'security')
    conftest = ast.parse((root / 'tests/conftest.py').read_bytes())
    limits = [ast.literal_eval(node.value) for node in conftest.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == 'BROAD_RUN_FILE_THRESHOLD'
                      for target in node.targets)]
    if len(limits) != 1 or type(limits[0]) is not int or limits[0] < 1:
        raise ValueError('the configured broad-run guard limit could not be read')
    return Candidate(root, head, tree, host, platform.python_version(), files, mac_required,
                     native.other_platform, native.this_platform, protected, limits[0],
                     security_check._verify_committed_checkout)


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
                    and set(entry) == {'phase', 'outcome', 'xfail', 'reason'}
                    and entry['xfail'] is False for entry in reports)):
                raise ValueError('invalid or expected-failure phase report')
            order = [(entry['phase'], entry['outcome']) for entry in reports]
            if order == passed and all(entry['reason'] is None for entry in reports):
                continue
            if order not in (setup_skip, call_skip):
                raise ValueError('a required case failed or has incomplete phases')
            report = reports[0] if order == setup_skip else reports[1]
            reason = report['reason']
            if not isinstance(reason, str) or not accepts_skip(node, reason.removeprefix('Skipped: ')):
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


def _literal_test(root: Path, path: str) -> bool:
    """Prove a test file only compares literals and has no fixtures or file readers."""
    for directory in (Path(path).parent, *Path(path).parent.parents):
        hook = root / directory / 'conftest.py'
        if hook.exists() and any(isinstance(node, (ast.Call, ast.Import, ast.ImportFrom))
                                 for node in ast.walk(ast.parse(hook.read_bytes()))):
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
    return _literal_test(candidate.root, path)


def eligible(candidate: Candidate, path: str, record: object, origin: dict, state: str) -> bool:
    """Accept only complete outcomes bound to the same tested source and environment."""
    if state == 'failed' or not isinstance(record, dict):
        return False
    previous = record.get('origin')
    if (not isinstance(previous, dict) or not all(previous.get(key) == origin[key]
                                                  for key in ('host', 'python', 'environment'))
            or not _same_inputs(candidate, path, previous)):
        return False
    nodes = record.get('nodes')
    if (not isinstance(nodes, list) or not nodes or any(not isinstance(node, str)
            or not node.startswith(path + '::') for node in nodes) or len(nodes) != len(set(nodes))):
        return False
    if any(node.startswith(path + '::') and node not in nodes
           for node in candidate.other_native | candidate.local_native):
        return False
    try:
        result = _validate_phases({'phases': record.get('phases')}, {path: nodes}, candidate.accepts_skip)[path]
    except (TypeError, ValueError):
        return False
    skips = result['skips']
    return skips == record.get('skips') and (path not in candidate.mac_required or len(skips) < len(nodes))
