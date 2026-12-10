# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Certify a release candidate from its exact checkout and saved test results.

Promises:
- Derive required files and skip policy from the committed project and host.
- Keep the candidate's exact checkout, acquisition provenance and result-key checks.
- Report a gap for missing or inapplicable evidence.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import platform
import re
import stat
import sys
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from importlib import metadata
from pathlib import Path, PurePosixPath
from typing import Iterable, Mapping, NamedTuple

from . import select


def execution_environment(root: Path, *, config) -> dict[str, str]:
    """Assemble the pytest environment for a release candidate.

    Promises:
    - Drop fixed launch controls and the additional inherited names the project lists.
    - Apply only settled environment settings that survive those drops. Keep invocation overrides.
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
    settings = select.session_kernel().read_environment(root).get('settings', {})
    overrides = {key.upper() for key in env}
    for key, entry in settings.items():
        if allowed(key) and key.upper() not in overrides and entry['state'] == 'settled' and isinstance(entry['value'], str):
            env[key] = entry['value']
    sources = [str(root / path) for path in config.get('pythonpath', ())]
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=os.pathsep.join([*sources, str(root)]), PYTHONNOUSERSITE='1')
    return env


def _identity(root):
    head = select.verify_revision(root, 'HEAD')
    if head is None:
        raise ValueError('the checkout does not identify a supported SHA-1 commit')
    git = select.git_reader()
    result = git.run_git(str(root), ('rev-parse', '--verify', f'{head}^{{tree}}'),
                         executable=select.git_snapshot(root))
    tree = result.stdout.decode('ascii', 'replace').strip()
    if not result.ok or not re.fullmatch(select._HEX40, tree):
        raise ValueError('the candidate tree could not be verified')
    return head, tree


def verify_candidate_checkout(root: Path):
    """Verify HEAD and its exact checkout before importing candidate helpers.

    Promises:
    - Refuse an unsupported or unverifiable commit and any checkout drift.
    - Return the verified tree for subsequent checks.
    """
    root = root.resolve(strict=True)
    head, tree_id = _identity(root)
    tree = ExactTree(root, head)
    if _identity(root) != (head, tree_id):
        raise ValueError('the candidate HEAD or tree changed')
    tree.tree = tree_id
    return tree


def lock_report(root, entries):
    """Compare loaded graph modules and Git reader with committed lock rows.

    Promises:
    - Refuse foreign module origins, malformed rows and mismatching hashes.
    - Name missing rows and distinguish an absent install lock.
    """
    prefix = __package__.rsplit('.', 1)[0]
    known = {}
    for path in entries:
        if path.startswith('dev/tools/_test_graph/') and path.endswith('.py'):
            parts = path.removeprefix('dev/tools/_test_graph/').removesuffix('.py').split('/')
            if parts[-1] == '__init__':
                parts.pop()
            known['.'.join([prefix, *parts])] = path
    loaded = {'dev/tools/git_read.py'}
    for name, module in list(sys.modules.items()):
        if name != prefix and not name.startswith(prefix + '.'):
            continue
        if name not in known or not getattr(module, '__file__', None):
            raise ValueError(f'the graph loaded an uncommitted module: {name}')
        path = known[name]
        if Path(module.__file__).absolute() != root / path or Path(module.__file__).resolve() != root / path:
            raise ValueError(f'the graph loaded a foreign module: {name}')
        loaded.add(path)
    lock = 'dev/.cairn/cairn-lock.yml'
    if lock not in entries:
        return {'present': False, 'missing': []}
    raw = select.session_kernel().read_regular_bytes(root / lock, 16 * 1024 * 1024, root=root)
    try:
        data = json.loads('\n'.join(line for line in raw.decode('utf-8').splitlines() if not line.startswith('#')))
        rows = data['files']
        if not isinstance(rows, list):
            raise ValueError
        mapping = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get('dst'), str) or not re.fullmatch(r'sha256:[0-9a-f]{64}', row.get('hash', '')) or row['dst'] in mapping:
                raise ValueError
            mapping[row['dst']] = row['hash']
    except (UnicodeDecodeError, ValueError, TypeError, KeyError):
        raise ValueError('the install lock is malformed') from None
    for path in loaded & mapping.keys():
        content = select.session_kernel().read_regular_bytes(root / path, 256 * 1024 * 1024, root=root)
        if 'sha256:' + hashlib.sha256(content).hexdigest() != mapping[path]:
            raise ValueError(f'the install lock does not match: {path}')
    return {'present': True, 'missing': sorted(loaded - mapping.keys())}


@dataclass(frozen=True)
class Candidate:
    """A verified checkout and its release policy.

    Promises:
    - Recheck the same HEAD, tree and exact local checkout on demand.
    - Bind receipt origins to this host, interpreter and environment.
    """
    root: Path
    head: str
    tree: str
    host: str
    python: str
    files: frozenset
    mac_required: frozenset
    marks: dict
    protected: frozenset
    batch_limit: int
    exact_tree: object
    policy: dict
    lock: dict
    matlab_files: frozenset = frozenset()
    matlab_setup: str = ''

    def verify(self):
        """Recheck the committed candidate and every local leaf.

        Promises:
        - Refuse changes to the candidate checkout or a stale lock row for a loaded reader.
        """
        self.exact_tree.verify()
        lock_report(self.root, self.exact_tree.entries)

    def origin(self, fingerprint):
        """Return the candidate identity and effective environment digest.

        Promises:
        - Bind the receipt to the commit, tree, host, Python and pytest versions, and environment.
        """
        environment = hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode('utf-8')).hexdigest()
        return {'head': self.head, 'tree': self.tree, 'host': self.host,
                'python': self.python, 'pytest': metadata.version('pytest'), 'environment': environment}

    def accepts_skip(self, node: str, reason: str, phase: str, observed: object) -> bool:
        """Check whether a skip of one collected case is within the committed policy.

        Promises:
        - Bind native skip reasons to the exact case, its committed marker and the opposite host.
        - Require the observed phase and committed source to establish every other accepted skip.
        """
        path, _, test = node.partition('::')
        if path not in self.files or not isinstance(observed, dict):
            return False
        marker = phase == 'setup' and observed == {'kind': 'mark'}
        marked = native_host(self.marks, node)
        if marked is not None:
            this = 'nt' if self.host == 'windows' else 'posix'
            if marked == this:
                return False
            return marker and reason == f'requires native {marked} test host'
        if reason in _NATIVE_SKIP_REASONS or path in self.mac_required:
            return False
        approved = {tuple(row['predicates']) for row in self.policy['approved_skips']
                    if (row['host'], row['node'], row['reason']) == (self.host, node, reason)}
        if path in self.protected and not approved:
            return False
        oid = self.exact_tree.entries[path][1]
        raw = select.read_local_blobs(self.root, [oid]).get(oid)
        if raw is None:
            return False
        source = ast.parse(raw, filename=path)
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
    """Verify a checkout and derive its committed release roster.

    Promises:
    - Refuse unsupported hosts, changed bytes and malformed roster policy.
    - Derive test membership from the verified committed tree.
    """
    from . import roster
    from ..languages.python import reader as python_reader

    root = root.resolve(strict=True)
    host = {'darwin': 'mac', 'linux': 'linux', 'win32': 'windows'}.get(sys.platform)
    if host is None:
        raise ValueError('release certification requires Mac, Linux or Windows')
    if not sys.dont_write_bytecode:
        raise ValueError('start certification with python -B to keep the checkout exact')
    exact = verify_candidate_checkout(root)
    config = select.load_config(root / 'dev/tools')
    tracked = {path for path, (mode, _) in exact.entries.items()
               if mode in ('100644', '100755') and select.is_test_file(path, config)}
    python = {path for path in tracked if select.test_plugin(path, config) == 'pytest'}
    marks = _candidate_marks(exact, python, config.get('host_marker', ''))
    parsed = select.read_pyproject(root) or {}
    tool = parsed.get('tool', {})
    table = tool.get('test_graph_roster') if isinstance(tool, dict) else None
    if table is None:
        files = frozenset(tracked)
        policy = {'no_skip_tiers': [], 'must_pass': {h: [] for h in ('mac', 'linux', 'windows')},
                  'approved_skips': []}
        policy['digest'] = hashlib.sha256(json.dumps(policy, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        protected = frozenset()
    else:
        policy = roster.release_policy(root / 'pyproject.toml')
        found = [root / path for path in sorted(tracked)]
        def release_files(platform_name):
            return frozenset(roster.certification_files(found, host=platform_name, config=root / 'pyproject.toml',
                              test_dir=root / 'tests', root=root, tracked_paths=tracked, require_tracked=True))

        files = release_files(host)
        if marks:
            runs = {name: files if name == host else release_files(name) for name in policy['must_pass']}
            problems = native_roster_problems(marks, runs)
            if problems:
                raise ValueError(problems[0])
        owner, unplaced, _ = roster.classify(found, roster.load_tiers(root / 'pyproject.toml'))
        if unplaced:
            raise ValueError('certification roster has invalid tier placement')
        protected = frozenset(path for path in tracked if owner.get(Path(path).stem) in policy['no_skip_tiers'])
    must = frozenset(policy['must_pass'][host])
    if not must <= files:
        raise ValueError('the host must-pass list is missing from the roster')
    native = frozenset(path for path in tracked if select.test_plugin(path, config) != 'pytest')
    matlab = frozenset(path for path in native if select.test_plugin(path, config) == 'matlab') if host == 'mac' else frozenset()
    setup = config['plugins']['matlab']['setup'] if matlab else ''
    return Candidate(root, exact.head, exact.tree, host, platform.python_version(), files, must, marks, protected,
                     python_reader.test_file_limit(root, 'BROAD_RUN_FILE_THRESHOLD', default=10), exact, policy,
                     lock_report(root, exact.entries), matlab, setup)


class ExactTree:
    """Authenticate the committed tree once and recheck every checkout leaf.

    Promises:
    - Refuse missing, extra, redirected, modified or unsupported leaves.
    - Rehash every local leaf on each check against authenticated blob bytes.
    """

    def __init__(self, root: Path, head: str):
        self.root = root.resolve(strict=True)
        self.head = head
        self.entries = select.list_revision_strict(self.root, head)
        self.expected = {}
        self.verify()

    def verify(self):
        """Recheck membership, modes, bytes and symlink containment.

        Promises:
        - Check all leaves including ignored leaves, excluding only root .git.
        - On Windows require the complete stage-zero index to match the tree.
        """
        root = self.root
        if hasattr(self, 'tree') and _identity(root) != (self.head, self.tree):
            raise ValueError('the candidate HEAD or tree changed')
        if os.name == 'nt':
            self._index()
        leaves = set()
        def fail(error):
            raise error
        for folder, dirs, files in os.walk(root, followlinks=False, onerror=fail):
            base = Path(folder)
            if base == root:
                dirs[:] = [name for name in dirs if name != '.git']
                files = [name for name in files if name != '.git']
            for name in dirs[:]:
                path = base / name
                if path.is_symlink() or path.is_junction():
                    leaves.add(path.relative_to(root).as_posix())
                    dirs.remove(name)
            leaves.update((base / name).relative_to(root).as_posix() for name in files)
        if leaves != set(self.entries):
            raise ValueError('the checkout has missing or extra paths')
        observed = {}
        for path, (mode, oid) in self.entries.items():
            target = root / path
            info = target.lstat()
            if mode == '120000':
                if not stat.S_ISLNK(info.st_mode):
                    raise ValueError(f'committed symlink is not a symlink: {path}')
                data = os.fsencode(os.readlink(target))
            else:
                if not stat.S_ISREG(info.st_mode) or (os.name != 'nt' and bool(info.st_mode & stat.S_IXUSR) != (mode == '100755')):
                    raise ValueError(f'committed file has the wrong type or mode: {path}')
                data = select.session_kernel().read_regular_bytes(target, select.git_reader().BLOB_LIMIT_MAX_BYTES, root=root)
            observed[path] = (len(data), hashlib.sha256(data).digest(), data if mode == '120000' else None)
        if not self.expected:
            self._authenticate(observed)
        for path, (size, digest, _) in observed.items():
            if (size, digest) != self.expected[self.entries[path][1]]:
                raise ValueError(f'committed checkout bytes changed: {path}')
        for path, (mode, _) in self.entries.items():
            if mode == '120000':
                self._link(path, observed)

    def _authenticate(self, observed):
        git = select.git_reader()
        sizes = {}
        for path, (size, _, _) in observed.items():
            oid = self.entries[path][1]
            if oid in sizes and sizes[oid] != size:
                raise ValueError('the same committed blob has inconsistent local sizes')
            sizes[oid] = size
        groups = {}
        for oid, size in sizes.items():
            groups.setdefault(size.bit_length(), []).append(oid)
        expected = {}
        window = 16 * 1024 * 1024
        for bits, ids in groups.items():
            size = min(git.BLOB_LIMIT_MAX_BYTES, 1 << bits)
            count = max(1, min(git.BLOB_BATCH_MAX_IDS, window // max(size, 1)))
            for start in range(0, len(ids), count):
                try:
                    blobs = git.read_blobs(root := self.root, ids[start:start + count], limit=size,
                                           executable=select.git_snapshot(root))
                except git.GitReadError as error:
                    raise ValueError(f'committed blobs could not be read: {error}') from None
                for oid, data in blobs.items():
                    if data is None or len(data) != sizes[oid]:
                        raise ValueError('a committed blob is missing or does not match its local size')
                    expected[oid] = (len(data), hashlib.sha256(data).digest())
        self.expected = expected

    def _link(self, path, observed):
        pending = list(PurePosixPath(path).parent.parts)
        target = os.fsdecode(observed[path][2])
        if not target or target.startswith('/') or '\\' in target:
            raise ValueError(f'committed symlink has an unsafe target: {path}')
        queue = target.split('/')
        seen = {path}
        while queue:
            part = queue.pop(0)
            if part in ('', '.'):
                continue
            if part == '..':
                if not pending:
                    raise ValueError(f'committed symlink leaves the checkout: {path}')
                pending.pop()
                continue
            pending.append(part)
            current = '/'.join(pending)
            if current in self.entries and self.entries[current][0] == '120000':
                if current in seen:
                    raise ValueError(f'committed symlink has a cycle: {path}')
                seen.add(current)
                nested = os.fsdecode(observed[current][2])
                if not nested or nested.startswith('/') or '\\' in nested:
                    raise ValueError(f'committed symlink has an unsafe target: {current}')
                pending.pop()
                queue = nested.split('/') + queue
        if not (root_target := self.root.joinpath(*pending)).exists():
            raise ValueError(f'committed symlink target is absent: {path}')
        if not root_target.resolve(strict=True).is_relative_to(self.root):
            raise ValueError(f'committed symlink leaves the checkout: {path}')

    def _index(self):
        git = select.git_reader()
        result = git.run_git(str(self.root), ('ls-files', '-z', '--cached', '--stage'),
                             executable=select.git_snapshot(self.root), timeout=60.0,
                             output_limit=git.HISTORY_MAX_BYTES)
        if not result.ok or not result.stdout.endswith(b'\0'):
            raise ValueError('the checkout index could not be read')
        entries = {}
        for record in result.stdout[:-1].split(b'\0'):
            meta, sep, raw_path = record.partition(b'\t')
            fields = meta.split(b' ')
            if not sep or len(fields) != 3 or fields[2] != b'0':
                raise ValueError('the checkout index has an invalid stage')
            try:
                path = raw_path.decode('utf-8')
                pair = (fields[0].decode('ascii'), fields[1].decode('ascii'))
            except UnicodeDecodeError:
                raise ValueError('the checkout index has an invalid entry') from None
            if path in entries:
                raise ValueError('the checkout index repeats a path')
            entries[path] = pair
        if entries != self.entries:
            raise ValueError('the checkout index does not match the committed tree')


NATIVE_HOSTS = ("nt", "posix")
_NATIVE_SKIP_REASONS = {f'requires native {host} test host' for host in NATIVE_HOSTS}


class NativeMark(NamedTuple):
    """A source ``native`` mark: its host, and the named variants (bracket
    contents, without the brackets) or ``None`` when it covers every variant."""

    host: str
    variants: frozenset[str] | None


class NativeMarkError(ValueError):
    """A committed test source does not establish a native mark.

    Promises:
    - Expose a stable code identifying which mark check refused the source.
    """

    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.code = code


def _refuse_mark(code: str, relative: str, what: str) -> NativeMarkError:
    return NativeMarkError(f"native mark in {relative} is refused: {what}", code)


def _accepted_mark(call: ast.Call, relative: str, marker: str) -> NativeMark:
    """Read one configured pytest marker decorator."""
    func = call.func
    if not (isinstance(func, ast.Attribute) and func.attr == marker
            and isinstance(func.value, ast.Attribute) and func.value.attr == "mark"
            and isinstance(func.value.value, ast.Name) and func.value.value.id == "pytest"):
        raise _refuse_mark("native-mark-spelling", relative, f"not pytest.mark.{marker}")
    if (len(call.args) != 1 or not isinstance(call.args[0], ast.Constant)
            or type(call.args[0].value) is not str):
        raise _refuse_mark("native-mark-argument", relative, "host must be one string literal")
    host = call.args[0].value
    if host not in NATIVE_HOSTS:
        raise _refuse_mark("native-mark-host", relative, "unknown host " + repr(host))
    variants: frozenset[str] | None = None
    for keyword in call.keywords:
        if keyword.arg != "variants" or variants is not None:
            raise _refuse_mark("native-mark-argument", relative, "only variants= is accepted")
        value = keyword.value
        if not isinstance(value, ast.Tuple) or not value.elts:
            raise _refuse_mark("native-mark-variants", relative, "variants must be a nonempty tuple")
        names: list[str] = []
        for element in value.elts:
            if (not isinstance(element, ast.Constant) or type(element.value) is not str
                    or not element.value):
                raise _refuse_mark("native-mark-variants", relative,
                                   "each variant must be a nonempty string literal")
            names.append(element.value)
        if len(set(names)) != len(names):
            raise _refuse_mark("native-mark-variants", relative, "duplicate variant")
        variants = frozenset(names)
    return NativeMark(host, variants)


def _mark_of(node: ast.AST, relative: str, accepted: set[int], marker: str) -> NativeMark | None:
    """The native mark on a def's decorator list, if any; at most one."""
    found: list[NativeMark] = []
    for decorator in getattr(node, "decorator_list", []):
        if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute) \
                and decorator.func.attr == marker:
            accepted.add(id(decorator.func))
            found.append(_accepted_mark(decorator, relative, marker))
    if len(found) > 1:
        raise _refuse_mark("native-mark-duplicate", relative,
                           getattr(node, "name", "?") + " carries two native marks")
    return found[0] if found else None


def _file_marks(relative: str, tree: ast.Module, marker: str) -> dict[str, NativeMark]:
    """Marks on the top-level ``test_*`` functions and on the methods of
    top-level classes of one file, keyed ``file::name`` or ``file::Class::name``."""
    accepted: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and any(
                alias.name == marker or alias.asname == marker for alias in node.names):
            raise _refuse_mark("native-mark-spelling", relative, f"{marker} imported by name")
    marks: dict[str, NativeMark] = {}
    top_names: dict[str, int] = defaultdict(int)
    subclassed: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                if isinstance(base, ast.Name):
                    subclassed.add(base.id)
    for node in tree.body:
        name = getattr(node, "name", None)
        if name is not None:
            top_names[name] += 1
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            mark = _mark_of(node, relative, accepted, marker)
            if mark is not None:
                if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                    raise _refuse_mark("native-mark-target", relative,
                                       "only a def test_* takes the mark")
                marks[f"{relative}::{node.name}"] = mark
        elif isinstance(node, ast.ClassDef):
            methods = [item for item in node.body if isinstance(item, ast.FunctionDef)]
            class_marks: dict[str, NativeMark] = {}
            for item in methods:
                mark = _mark_of(item, relative, accepted, marker)
                if mark is None:
                    continue
                if not item.name.startswith("test_"):
                    raise _refuse_mark("native-mark-target", relative,
                                       "only a method test_* takes the mark")
                class_marks[item.name] = mark
            if class_marks:
                if node.name in subclassed or node.keywords or any(
                        not (isinstance(base, ast.Name) and base.id == "object")
                        for base in node.bases):
                    raise _refuse_mark("native-class-base", relative,
                                       node.name + " holds a native mark but is subclassed or has a base")
                for item_name, mark in class_marks.items():
                    marks[f"{relative}::{node.name}::{item_name}"] = mark
            method_names: dict[str, int] = defaultdict(int)
            for item in methods:
                method_names[item.name] += 1
            for item_name, count in method_names.items():
                if count > 1 and f"{relative}::{node.name}::{item_name}" in marks:
                    raise _refuse_mark("native-shadowed", relative,
                                       item_name + " is defined twice in " + node.name)
    for name, count in top_names.items():
        if count > 1 and any(key == f"{relative}::{name}" or key.startswith(f"{relative}::{name}::")
                             for key in marks):
            raise _refuse_mark("native-shadowed", relative, name + " is defined twice")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == marker and id(node) not in accepted:
            raise _refuse_mark("native-mark-spelling", relative,
                               "a native mark outside a top-level test decorator")
    return marks


def read_native_marks(sources: Mapping[str, bytes], marker: str) -> dict[str, NativeMark]:
    """Read host marks from committed test bytes named by their repository paths.

    Promises:
    - Read the configured pytest marker via the AST without importing or running tests.
    - Refuse unreadable source, unsupported marker forms and repeated marked test identities.
    - Keep exact variant names and return no marks when the marker setting is empty.
    """
    if not marker:
        return {}
    marks: dict[str, NativeMark] = {}
    for relative, content in sorted(sources.items()):
        try:
            tree = ast.parse(content.decode("utf-8"), filename=relative)
        except (AttributeError, UnicodeError, SyntaxError, ValueError) as exc:
            raise NativeMarkError("native marks: test file cannot be read: " + relative,
                                  "marks-malformed") from exc
        for key, mark in _file_marks(relative, tree, marker).items():
            if key in marks:
                raise NativeMarkError("native mark key repeated: " + key, "native-shadowed")
            marks[key] = mark
    return marks


def _candidate_marks(exact, paths, marker):
    if not marker:
        return {}
    rows = [(path, exact.entries[path][1]) for path in sorted(paths)]
    marks = {}
    for start in range(0, len(rows), 8):
        group = rows[start:start + 8]
        blobs = select.read_local_blobs(exact.root, [oid for _, oid in group])
        for path, oid in group:
            if blobs.get(oid) is None:
                raise NativeMarkError(f'native marks: test file cannot be read: {path}', 'marks-malformed')
        marks.update(read_native_marks({path: blobs[oid] for path, oid in group}, marker))
    return marks


def native_roster_problems(marks, runs: dict) -> list[str]:
    """Check whether every source mark names a host that will run its file.

    Promises:
    - Require Windows membership for an nt mark, or Mac or Linux membership for a posix mark.
    """
    problems = []
    for key, mark in sorted(marks.items()):
        path = key.partition('::')[0]
        eligible = ('windows',) if mark.host == 'nt' else ('mac', 'linux')
        if not any(path in runs[name] for name in eligible):
            problems.append(f'the {mark.host} native mark on {key} names a host whose roster does not run its file')
    return problems


def native_host(marks: Mapping[str, NativeMark], node_id: str) -> str | None:
    """The host a collected node is platform-only for, or ``None``.

    The bracket ID starts at the first ``[`` of the whole node ID, before any
    ``::`` split, so a parameter ID that contains ``::`` stays whole. A variant
    mark covers only the bracket IDs it names, as whole strings.

    Promises:
    - Return the platform for an exact marked function, method or variant, otherwise None.
    """
    head, bracket, rest = node_id.partition("[")
    mark = marks.get(head)
    if mark is None:
        return None
    if mark.variants is None:
        return mark.host
    if bracket and rest.endswith("]") and rest[:-1] in mark.variants:
        return mark.host
    return None


def unmatched(marks: Mapping[str, NativeMark], node_ids: Iterable[str],
              paths: Iterable[str]) -> list[str]:
    """Marked functions and named variants in *paths* that no collected node matches.

    ``native_host`` classifies only nodes that exist, so an absence needs this
    check. It serves both certification collection and the receipt check.

    Promises:
    - List every marked function, method or exact variant that was not collected within paths.
    """
    present = set(node_ids)
    heads = {node.partition("[")[0] for node in present}
    scope = set(paths)
    missing: list[str] = []
    for key in sorted(marks):
        mark = marks[key]
        if key.split("::", 1)[0] not in scope:
            continue
        if mark.variants is None:
            if key not in heads:
                missing.append(key)
            continue
        for variant in sorted(mark.variants):
            node = key + "[" + variant + "]"
            if node not in present:
                missing.append(node)
    return missing


def _pytest_sources() -> dict:
    """Find each installed pytest runtime source and its distribution version."""
    packages = {}
    for name in ('pytest', 'pluggy', 'packaging', 'iniconfig', 'pygments', 'colorama'):
        try:
            distribution = metadata.distribution(name)
        except metadata.PackageNotFoundError:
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


def _validate_collection(candidate: Candidate, requested: set[str], facts: dict):
    root = candidate.root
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
            and Path(path).resolve().is_relative_to(root) for path in conftests)):
        raise ValueError('the required conftest origin was absent or foreign')
    observed = {Path(path).resolve().relative_to(root).as_posix() for path in conftests}
    parents = {parent for path in grouped for parent in PurePosixPath(path).parents}
    required = {(parent / 'conftest.py').as_posix() for parent in parents}
    if (required & candidate.exact_tree.entries.keys()) - observed:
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
    """Read exact collected IDs and required native members from pytest's report.

    Promises:
    - Return case IDs and their origins for a complete unfiltered collection of the named test files.
    - Refuse incomplete collection, a foreign origin or a native mark that names a missing case or variant.
    """
    if not raw or raw['collectErrors'] or raw['collectSkips']:
        raise ValueError('pytest did not completely collect the named files')
    facts = raw.get('certificate')
    if not isinstance(facts, dict):
        raise ValueError('pytest did not return certification collection facts')
    nodes, origins = _validate_collection(candidate, files, facts)
    collected = [node for members in nodes.values() for node in members]
    if candidate.marks and unmatched(candidate.marks, collected, nodes):
        raise ValueError('a native mark names a case or variant that pytest did not collect')
    return nodes, origins


def receipts(candidate: Candidate, raw: dict, paths: set[str],
             expected: dict[str, list[str]], origin: dict) -> dict:
    """Create release receipts for a named pytest run.

    Promises:
    - Require the runtime and independent collection to name the same cases.
    - Keep evidence only for files whose cases have eligible outcomes and complete phases.
    - Keep the recorded origin, runtime evidence and the committed test blob with each accepted receipt.
    """
    found, origins = collect_nodes(candidate, raw, paths)
    if any(set(found.get(path, ())) != set(nodes) for path, nodes in expected.items()):
        raise ValueError('runtime collection differs from the independent collection')
    facts = raw['certificate']
    entries = facts.get('phases')
    if not isinstance(entries, dict) or set(entries) != {node for nodes in found.values() for node in nodes}:
        raise ValueError('per-case evidence is incomplete or includes foreign cases')
    accepted = {}
    test_blobs = origin_tests(candidate.root, candidate.head)
    for path, nodes in expected.items():
        bounded = {**facts, 'phases': {node: entries[node] for node in nodes}}
        try:
            result = _validate_phases(bounded, {path: nodes}, candidate.accepts_skip)[path]
        except ValueError:
            continue
        if path in candidate.mac_required and len(result['skips']) == len(nodes):
            continue
        accepted[path] = {**result, 'origin': origin, 'runtime': origins[path],
                          'test': test_blobs.get(path)}
    return accepted


def _origin_tree(root: Path, head: str) -> str | None:
    """Read the immutable tree at the acquisition commit."""
    result = select.git_reader().run_git(str(root), ('rev-parse', '--verify', f'{head}^{{tree}}'),
                                         executable=select.git_snapshot(root))
    return result.stdout.decode('ascii', 'replace').strip() if result.ok else None


@lru_cache(maxsize=8)
def _origin_entries(root: Path, head: str):
    return select.list_revision_strict(root, head)


def origin_tests(root: Path, head: str) -> dict[str, str]:
    """Read committed regular file identities for matching acquisition receipts.

    Promises:
    - Return repository-relative paths and their exact blob IDs from the specified commit.
    - Leave out symlinks and refuse a tree listing that cannot be verified.
    """
    return {path: oid for path, (mode, oid) in _origin_entries(root, head).items()
            if mode in ('100644', '100755')}


@lru_cache(maxsize=64)
def committed_source_digest(root: Path, head: str, path: str) -> str:
    """Hash a committed regular input for the acquisition record.

    Promises:
    - Return the SHA-256 of the exact committed blob, independent of worktree bytes.
    - Refuse a missing, linked, unreadable or over-limit input.
    """
    entry = _origin_entries(root, head).get(path)
    if entry is None or entry[0] not in ('100644', '100755'):
        raise ValueError('an acquisition input is absent from the committed candidate')
    oid = entry[1]
    source = select.read_local_blobs(root, [oid]).get(oid)
    if source is None:
        raise ValueError('an acquisition input could not be verified')
    return hashlib.sha256(source).hexdigest()


def verified_acquisition_tests(candidate: Candidate, receipts: dict, paths) -> dict:
    """Return verified test blob IDs keyed by acquisition commit and test file.

    Promises:
    - Require a matching acquisition tree and content from the regular committed test file.
    - Leave failed Git reads and over-limit blobs out of the verified set.
    """
    grouped = {}
    for path in paths:
        receipt = receipts.get(path)
        origin = receipt.get('origin') if isinstance(receipt, dict) else None
        head = origin.get('head') if isinstance(origin, dict) else None
        tree = origin.get('tree') if isinstance(origin, dict) else None
        if (isinstance(head, str) and re.fullmatch(select._HEX40, head)
                and isinstance(tree, str) and re.fullmatch(select._HEX40, tree)):
            grouped.setdefault((head, tree), set()).add(path)
    verified = {}
    if len(grouped) > min(20000, len(paths)):
        return {}
    for (head, tree), names in sorted(grouped.items()):
        try:
            if _origin_tree(candidate.root, head) != tree:
                continue
            committed = origin_tests(candidate.root, head)
            rows = [(path, committed[path]) for path in sorted(names) if path in committed]
            size = 0
            for start in range(0, len(rows), 8):
                group = rows[start:start + 8]
                payloads = select.read_local_blobs(candidate.root, [oid for _, oid in group])
                for path, oid in group:
                    payload = payloads.get(oid)
                    if payload is None:
                        continue
                    size += len(payload)
                    if size <= 16 * 1024 * 1024:
                        verified[(head, path)] = oid
                if size > 16 * 1024 * 1024:
                    break
        except (OSError, RuntimeError, ValueError, UnicodeError, KeyError, TypeError):
            continue
    return verified


def gap_reason(candidate: Candidate, path: str, record: object, state: object, key: object, *,
               verified_tests=None) -> str:
    """Explain why a certification receipt needs work, or return an empty string if it still applies.

    ``state`` is the file's entry in the graph report (the status the green rule gives it on this tree)
    and ``key`` its result key for this tree. The receipt applies only while the file is green, or
    skipped with every case skipped by an accepted policy, and the receipt's own key equals ``key``.

    Promises:
    - Return an empty string only for a complete matching receipt whose saved result is current.
    - Name the missing or inapplicable part of the evidence when the receipt cannot certify.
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
    acquisition_tests = origin_tests(candidate.root, head)
    tested = record.get('test')
    verified_test = (verified_tests or {}).get((head, path))
    if verified_tests is not None and verified_test is None:
        return 'the acquisition test blob could not be verified from its commit'
    if tested is not None and verified_test is not None and tested != verified_test:
        return 'the acquisition test blob differs from its verified commit'
    if tested is None and verified_test is not None:
        tested = verified_test
    if not isinstance(tested, str) or acquisition_tests.get(path) != tested:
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
        from ..languages.matlab import runner as matlab_runner

        if (state.get('state') != 'green' or not isinstance(runtime, dict)
                or set(runtime) != {'backend', 'callable', 'identity', 'driver', 'setup'}
                or runtime['backend'] != 'matlab' or runtime['callable'] != path):
            return 'the native file has no verified runtime origins'
        try:
            matlab_runner.provenance(candidate, head, runtime['identity'], runtime['driver'], runtime['setup'])
        except (OSError, RuntimeError, UnicodeError, ValueError, KeyError) as error:
            return f'the native provenance is unverified ({error})'
        phases = record.get('phases')
        if (record.get('skips') != {} or not isinstance(phases, dict) or set(phases) != set(nodes)
                or not all(matlab_runner.native_passed(phases[node]) for node in nodes)):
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
    if candidate.marks and unmatched(candidate.marks, nodes, [path]):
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
