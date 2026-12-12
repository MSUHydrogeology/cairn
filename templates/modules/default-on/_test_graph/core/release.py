# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Check a release candidate's exact checkout and the skips saved with its ordinary graph results.

Promises:
- Derive required files and skip policy from the committed project and host.
- Refuse a changed checkout, a graph module from outside it and an interpreter the policy does not name.
- Accept a saved skip of a protected file only as the committed release policy allows it.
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
    - Name this host, interpreter and environment for the release run's before-and-after comparison.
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
    project_python_stamp: dict | None = None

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
        - Bind the commit, tree, host, selected Python and environment so a release run can refuse a change
          between its checks. The environment holds the project Python observation when configured.
        - Include the tools' installed pytest version in the comparison.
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
    - Check ``release_python`` against the selected interpreter's major and minor version.
      Reuse the saved project Python probe when the roster uses it, without running the interpreter.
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
    version, stamp = platform.python_version(), None
    if config.get('python_interpreter') and files.intersection(python):
        from . import store

        stamp = store.release_project_python_stamp(root, config)
        version = stamp['version']
    wanted = policy.get('release_python')
    if wanted is not None and version.split('.')[:2] != wanted.split('.'):
        raise ValueError(f'the release policy requires Python {wanted}. The selected Python is {version}.')
    must = frozenset(policy['must_pass'][host])
    if not must <= files:
        raise ValueError('the host must-pass list is missing from the roster')
    return Candidate(root, exact.head, exact.tree, host, version, files, must, marks, protected,
                     python_reader.test_file_limit(root, 'BROAD_RUN_FILE_THRESHOLD', default=10), exact, policy,
                     lock_report(root, exact.entries), stamp)


def skip_gap(candidate: Candidate, path: str, result: Mapping) -> str:
    """Explain why a file's saved skips break the release skip rule, or return an empty string.

    ``result`` is the file's state in the graph (``certify.green``): ``state`` and its newest applicable
    record. Only a file in a no-skip tier or on the host's must-pass list is checked.

    Promises:
    - Return an empty string when every saved skipped case of a no-skip-tier file is one ``accepts_skip``
      accepts and a must-pass file kept a passing case; otherwise name the gap.
    - Name a gap for a record that counts skipped cases without naming each one, including a file that
      skipped itself at import, and for an expected failure.
    """
    if path not in candidate.protected and path not in candidate.mac_required:
        return ''
    state, record = result.get('state'), result.get('record')
    if state not in ('green', 'skipped') or not isinstance(record, dict):
        return 'the file is not green in the graph on this tree'
    if path in candidate.mac_required and state != 'green':
        return 'the required file has no passing case'
    skipped, details = record.get('skipped'), record.get('skips', {})
    if state == 'skipped' and not skipped:
        return 'the file skipped itself at import, so no case is named'
    if not isinstance(details, dict) or len(details) != skipped:
        return 'the saved result does not name its skipped cases; run the file again'
    for node, detail in sorted(details.items()):
        if detail.get('outcome') != 'skipped':
            return f'an expected failure is not a permitted skip: {node}'
        if not candidate.accepts_skip(node, detail.get('reason'), detail.get('phase'), detail.get('source')):
            return f'a skip is outside the release policy: {node}'
    return ''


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
    check.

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
