# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Check a release candidate's exact checkout and the skips saved with its ordinary graph results.

  python test_graph.py run --release
  python test_graph.py run --release-spot-check [--seed N]

Promises:
- ``run --release`` reads this host's ordinary results on the exact committed checkout,
  after running only its stale release-only files; each saved skip of a no-skip-tier file must
  match the release policy.
- Run one seeded, shuffled 10 percent sample of this host's green
  release files, rounded up, with complete outcomes and no store writes.
- Derive required files and skip policy from the committed project and host.
- Refuse a changed checkout, a graph module from outside it and an interpreter the policy does not name.
- Accept a saved skip of a protected file only as the committed release policy allows it.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import stat
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Iterable, Mapping, NamedTuple

import io
import random
from . import config as test_graph_config, environment, paths as test_graph_paths, run, status, store, trees
from .. import languages


def _identity(root):
    head = trees.verify_revision(root, 'HEAD')
    if head is None:
        raise ValueError('the checkout does not identify a supported SHA-1 commit')
    git = trees.git_reader()
    result = git.run_git(str(root), ('rev-parse', '--verify', f'{head}^{{tree}}'),
                         executable=trees.git_snapshot(root))
    tree = result.stdout.decode('ascii', 'replace').strip()
    if not result.ok or not re.fullmatch(test_graph_paths.HEX40, tree):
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
    """Compare graph modules, source plugins and Git reader with committed lock rows.

    Promises:
    - Refuse foreign module origins, malformed rows and mismatching hashes.
    - Verify the loaded source package and each child against the committed installation.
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
    loaded = {'dev/tools/_git_read/' + name for name in trees.git_reader().PACKAGE_FILES}
    for name, module in list(sys.modules.items()):
        if name != prefix and not name.startswith(prefix + '.'):
            continue
        if name not in known or not getattr(module, '__file__', None):
            raise ValueError(f'the graph loaded an uncommitted module: {name}')
        path = known[name]
        if Path(module.__file__).absolute() != root / path or Path(module.__file__).resolve() != root / path:
            raise ValueError(f'the graph loaded a foreign module: {name}')
        loaded.add(path)
    # Checked packages use a fresh namespace for each load. A guessed prefix
    # would miss substitutions and could select a different installation.
    try:
        package = test_graph_paths.session_kernel().source_package(test_graph_paths.repo_root_api())
    except RuntimeError as exc:
        raise ValueError('the graph loaded a foreign source module') from exc
    if package is not languages.source_package():
        raise ValueError('the graph loaded a foreign source package')
    namespace = package.__name__
    members = {}
    for filename, source in package.__cairn_sources__.items():
        name = namespace if filename == '__init__.py' else namespace + '.' + filename[:-3]
        module = package if name == namespace else getattr(package, filename[:-3], None)
        path = 'dev/tools/_source_analysis/' + filename
        if path not in entries:
            raise ValueError(f'the graph loaded an uncommitted module: {name}')
        origin = getattr(module, '__file__', None)
        if (not origin or sys.modules.get(name) is not module or Path(origin).absolute() != root / path
                or Path(origin).resolve() != root / path):
            raise ValueError(f'the graph loaded a foreign module: {name}')
        if test_graph_paths.session_kernel().read_regular_bytes(root / path, 1024 * 1024, root=root) != source:
            raise ValueError(f'the loaded source differs from the candidate: {path}')
        members[name] = path
    for name in list(sys.modules):
        if name.startswith(namespace + '.') and name not in members:
            raise ValueError(f'the graph loaded an uncommitted module: {name}')
    loaded.update(members.values())
    lock = 'dev/.cairn/cairn-lock.yml'
    if lock not in entries:
        return {'present': False, 'missing': []}
    raw = test_graph_paths.session_kernel().read_regular_bytes(root / lock, 16 * 1024 * 1024, root=root)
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
        content = test_graph_paths.session_kernel().read_regular_bytes(root / path, 256 * 1024 * 1024, root=root)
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
    identities: dict | None = None
    config: dict | None = None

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
          between its checks. The environment holds each runner's identity, so a changed installed test-framework
          version (Python's identity records the tools' one) or project Python observation changes the result.
        """
        environment = hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode('utf-8')).hexdigest()
        return {'head': self.head, 'tree': self.tree, 'host': self.host,
                'python': self.python, 'environment': environment}

    def accepts_skip(self, node: str, reason: str, phase: str, observed: object) -> bool:
        """Check whether a skip of one collected case is within the committed policy.

        Promises:
        - Bind native skip reasons to the exact case, its committed marker and the opposite host: a marked case's
          skip with the fixed reason is accepted there from its mark at phase ``setup``, or at phase ``call`` when
          the reader's ``declared_skip`` finds that skip in the case's source.
        - Require the observed phase and committed source to establish every other accepted skip.
        """
        path, _, test = node.partition('::')
        if path not in self.files or not isinstance(observed, dict):
            return False
        marker = phase == 'setup' and observed == {'kind': 'mark'}
        marked = native_host(self.marks, node)
        if marked is not None:
            if marked == platform_of(self.host) or reason != f'requires native {marked} test host':
                return False
            return marker or phase == 'call' and bool(self._declared(path, node, reason, phase, observed))
        if reason in _NATIVE_SKIP_REASONS or path in self.mac_required:
            return False
        approved = {tuple(row['predicates']) for row in self.policy['approved_skips']
                    if (row['host'], row['node'], row['reason']) == (self.host, node, reason)}
        if path in self.protected and not approved:
            return False
        predicates = self._declared(path, node, reason, phase, observed)
        if predicates is None:
            return False
        return any(path not in self.protected or condition in approved for condition in predicates)

    def _declared(self, path, node, reason, phase, observed):
        """Return what the committed source's reader says declares this skip (``declared_skip``), or None."""
        oid = self.exact_tree.entries[path][1]
        raw = trees.read_local_blobs(self.root, [oid]).get(oid)
        declared = getattr(languages.reader_for(path), 'declared_skip', None)
        if raw is None or declared is None:
            return None
        return declared(raw, node, reason, phase, observed, config=self.config)


def open_candidate(root: Path) -> Candidate:
    """Verify a checkout and derive its committed release roster.

    Promises:
    - Refuse unsupported hosts, changed bytes and malformed roster policy.
    - Check ``release_python`` against the selected interpreter's major and minor version.
      Reuse the saved project Python probe when the roster uses it, without running the interpreter.
    - Derive test membership from the verified committed tree; a file whose own ``Test host:`` mark names the
      other platform is no release file of a host, and a host of its platform must run it.
    """
    from . import roster as test_graph_roster  # loaded here so a command that opens no release candidate never loads it

    root = root.resolve(strict=True)
    host = {'darwin': 'mac', 'linux': 'linux', 'win32': 'windows'}.get(sys.platform)
    if host is None:
        raise ValueError('the release check requires Mac, Linux or Windows')
    if not sys.dont_write_bytecode:
        raise ValueError('start the release check with python -B to keep the checkout exact')
    exact = verify_candidate_checkout(root)
    config = test_graph_config.load_config(root / 'dev/tools')
    tracked = {path for path, (mode, _) in exact.entries.items()
               if mode in ('100644', '100755') and test_graph_paths.is_test_file(path, config)}
    marks = _candidate_marks(exact, tracked, config)
    parsed = test_graph_config.read_pyproject(root) or {}
    tool = parsed.get('tool', {})
    table = tool.get('test_graph_roster') if isinstance(tool, dict) else None
    if table is None:
        files = platform_files(frozenset(tracked), marks, host)
        policy = {'no_skip_tiers': [], 'must_pass': {h: [] for h in ('mac', 'linux', 'windows')},
                  'approved_skips': []}
        policy['digest'] = hashlib.sha256(json.dumps(policy, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        protected = frozenset()
    else:
        policy = test_graph_roster.release_policy(root / 'pyproject.toml')
        found = [root / path for path in sorted(tracked)]
        def release_files(platform_name):
            return platform_files(frozenset(test_graph_roster.release_files(
                found, host=platform_name, config=root / 'pyproject.toml', test_dir=root / 'tests', root=root,
                tracked_paths=tracked, require_tracked=True)), marks, platform_name)

        files = release_files(host)
        if marks:
            runs = {name: files if name == host else release_files(name) for name in policy['must_pass']}
            problems = native_roster_problems(marks, runs)
            if problems:
                raise ValueError(problems[0])
        owner, unplaced, _ = test_graph_roster.classify(found, test_graph_roster.load_tiers(root / 'pyproject.toml'))
        if unplaced:
            raise ValueError('release roster has invalid tier placement')
        protected = frozenset(path for path in tracked if owner.get(Path(path).stem) in policy['no_skip_tiers'])
    version = platform.python_version()
    identities = environment.release_identities(root, config, files)
    stamp = (identities.get('python') or {}).get('stamp')
    if isinstance(stamp, dict):
        version = stamp['version']
    wanted = policy.get('release_python')
    if wanted is not None and version.split('.')[:2] != wanted.split('.'):
        raise ValueError(f'the release policy requires Python {wanted}. The selected Python is {version}.')
    must = frozenset(policy['must_pass'][host])
    if not must <= files:
        raise ValueError('the host must-pass list is missing from the roster')
    return Candidate(root, exact.head, exact.tree, host, version, files, must, marks, protected,
                     config.get('broad_run_file_threshold', 10), exact, policy,
                     lock_report(root, exact.entries), identities, config)


def skip_gap(candidate: Candidate, path: str, result: Mapping) -> str:
    """Explain why a file's saved skips break the release skip rule, or return an empty string.

    ``result`` is the file's state in the graph (``status.green``): ``state`` and its newest applicable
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
        self.entries = trees.list_revision_strict(self.root, head)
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
                data = test_graph_paths.session_kernel().read_regular_bytes(target, trees.git_reader().BLOB_LIMIT_MAX_BYTES, root=root)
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
        git = trees.git_reader()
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
                                           executable=trees.git_snapshot(root))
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
        git = trees.git_reader()
        result = git.run_git(str(self.root), ('ls-files', '-z', '--cached', '--stage'),
                             executable=trees.git_snapshot(self.root), timeout=60.0,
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


def platform_of(host):
    """Return the native platform (``nt`` or ``posix``) of a release host name (``windows``, ``mac``, ``linux``)."""
    return 'nt' if host == 'windows' else 'posix'


def platform_files(files, marks, host):
    """Return ``files`` without those whose own mark (a key with no ``::``) names the other platform than ``host``'s.

    Promises:
    - Leave out exactly the files a whole-file mark keeps to the other platform; keep every other file.
    """
    other = {key for key, mark in marks.items() if '::' not in key and mark.host != platform_of(host)}
    return frozenset(files) - other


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


def _candidate_marks(exact, paths, config):
    """Read each candidate test file's marks through its language reader's ``file_marks`` hook."""
    rows = [(path, exact.entries[path][1]) for path in sorted(paths)
            if getattr(languages.reader_for(path), 'file_marks', None) is not None]
    marks = {}
    for start in range(0, len(rows), 8):
        group = rows[start:start + 8]
        blobs = trees.read_local_blobs(exact.root, [oid for _, oid in group])
        for path, oid in group:
            if blobs.get(oid) is None:
                raise NativeMarkError(f'native marks: test file cannot be read: {path}', 'marks-malformed')
            for key, mark in languages.reader_for(path).file_marks(path, blobs[oid], config=config)['marks'].items():
                if key in marks:
                    raise NativeMarkError('native mark key repeated: ' + key, 'native-shadowed')
                marks[key] = mark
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
    mark covers only the bracket IDs it names, as whole strings. A mark keyed
    by a path alone covers every case of that file.

    Promises:
    - Return the platform for an exact marked function, method or variant, or for any case of a marked file,
      otherwise None.
    """
    head, bracket, rest = node_id.partition("[")
    mark = marks.get(head)
    if mark is None:
        whole = marks.get(node_id.partition("::")[0])
        return None if whole is None else whole.host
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
    - List every marked function, method or exact variant that was not collected within paths; a mark keyed by a
      path alone names no case and is never listed.
    """
    present = set(node_ids)
    heads = {node.partition("[")[0] for node in present}
    scope = set(paths)
    missing: list[str] = []
    for key in sorted(marks):
        mark = marks[key]
        if "::" not in key or key.split("::", 1)[0] not in scope:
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


def _release_gap(candidate, path, info, accepted):
    """Explain why one release file fails the release rule, or return an empty string."""
    if info is None:
        return 'not in the graph report for this tree'
    protected = path in candidate.protected or path in candidate.mac_required
    state = info['state']
    if protected and state in ('green', 'skipped'):
        return skip_gap(candidate, path, info)
    if state == 'green' or state in ('skipped', 'failed') and not protected and accepted.get(path) is not None:
        return ''
    if state == 'stale':
        return f"stale ({info['reason']})" if info.get('reason') else 'stale'
    return f'{state}; a protected file is never accepted' if protected else f'{state} and not accepted'


def _release_verdict(candidate, board, out, err, config, *, fingerprint=None):
    """Report from the ordinary results whether every release file of this host passes; return 0, 1 or 2.

    Runs and writes nothing. A file passes when it is green. A file outside the no-skip tiers may also be
    skipped or failed and named for this platform in ``graph_accepted.txt``. A no-skip-tier file must be green
    or skipped with every saved skip accepted by the release policy (``release.skip_gap``), and a must-pass
    file must be green. Status 1: a gap, or an environment the graph has not accepted; 2: refused.
    """
    try:
        candidate.verify()
        accepted = status.read_accepted(candidate.root, config=config, err=err)
        tree, ids = trees.read_worktree(candidate.root, config, err)
        files = status.board_report(board, tree, ids, config=config)['files']
        if fingerprint is None:
            config = run.release_config(candidate, config, candidate.files)
            fingerprint = run.release_fingerprint(candidate.root, config)
        environment = status.is_admitted(board, fingerprint)
        projection = status.project(
            board, candidate.files, lambda path, _board: _release_gap(candidate, path, files.get(path), accepted),
            admitted=True)
        gaps = projection['gaps']
        if not gaps:
            candidate.verify()
        lock = lock_report(candidate.root, candidate.exact_tree.entries)
    except (OSError, RuntimeError, ValueError, MemoryError, ImportError) as error:
        print(f'release check refused: {test_graph_paths.display(str(error))}', file=err)
        return 2
    policy = candidate.policy
    python = f"; Python {policy['release_python']} required" if 'release_python' in policy else ''
    print(f'release candidate: {candidate.head} host {candidate.host} Python {candidate.python}', file=out)
    print(f"release policy: {len(policy['approved_skips'])} approved skip row(s); digest {policy['digest']}{python}",
          file=out)
    if lock['present']:
        print("the release check's files match the lock committed with them; "
              "this detects an unrefreshed edit, not a deliberate one", file=out)
        for path in lock['missing']:
            print(f'  no lock row: {test_graph_paths.session_kernel().encode_display(path)}', file=out)
    else:
        print("no install lock; the release check's files were not compared", file=out)
    green = sum(files.get(path, {}).get('state') == 'green' for path in candidate.files)
    print(f'release files: {len(candidate.files)} required; {green} green; {len(gaps)} gaps', file=out)
    print(f"partial tests: {sum(files[path]['reader_partial'] for path in candidate.files & files.keys())}", file=out)
    for path in projection['rows']:
        info = files[path]
        if path in candidate.protected or path in candidate.mac_required:  # never admitted by graph_accepted.txt
            for node, detail in sorted(info['record'].get('skips', {}).items()):
                print(f"  skip {test_graph_paths.display(node)}: {test_graph_paths.display(str(detail.get('reason')))}", file=out)
        elif info['state'] != 'green':
            print(f"  accepted {info['state']}: {test_graph_paths.display(path)} ({test_graph_paths.display(accepted[path])})", file=out)
    if gaps:
        print('gaps:', file=out)
        for path in sorted(gaps):
            print(f'  {test_graph_paths.display(path)} — {test_graph_paths.display(gaps[path])}', file=out)
    if not environment:
        print('environment: NOT accepted by the graph (run `run` to accept it before the release check)', file=out)
    print('release verdict: ' + ('pass' if not gaps and environment else 'not passed'), file=out)
    return 1 if gaps or not environment else 0


def run_release(candidate, out, err, *, config):
    """Run this host's stale release-only files, then report the release verdict; return 0 to 4.

    Promises:
    - Run only the release-only files of this host whose saved result no longer applies, through the
      release launch, and record them through the ordinary graph writer.
    - Run no ordinary file and rerun no failed or skipped file; the verdict reports them.
    - Refuse, running nothing, when the stale release-only files exceed the named release batch limit.
    - Report the verdict from the ordinary results (``_release_verdict``).
    """
    root = candidate.root
    pathStore = store.find_store(root)
    if pathStore is None:
        print('refused: no usable store for this repository', file=err)
        return 3
    board = store.read_board(pathStore, config=config)
    tree, ids = trees.read_worktree(root, config, err)
    files = status.board_report(board, tree, ids, config=config)['files']
    stale = sorted(path for path in candidate.files & run.release_only_files(root)
                   if files.get(path, {}).get('state') == 'stale')
    if len(stale) > candidate.batch_limit:
        print(f'refused: {len(stale)} stale release-only files exceed the release batch limit of '
              f'{candidate.batch_limit}; run them with `run --files ... --maintainer-approved N`:', file=err)
        for path in stale:
            print(f'  {test_graph_paths.display(path)}', file=err)
        return 1
    if stale:
        print(f'running {len(stale)} stale release-only file(s):', file=out)
        for path in stale:
            print(f'  {test_graph_paths.display(path)}', file=out)
        if run.run_command(root, out, err, config=config, named=stale, candidate=candidate) == 4:
            return 4
        board = store.read_board(pathStore, config=config)
    return _release_verdict(candidate, board, out, err, config)


def run_release_spot_check(candidate, board, path_store, seed, out, err, *, config):
    """Rerun a seeded tenth of this host's green release files in shuffled case order; return 0 or 1.

    Requires a passing release verdict. The sample is drawn from every release file the graph shows green,
    release-only files included. It passes only when every launch exits 0, every sampled file passes, and
    each no-skip-tier file's fresh skips pass ``release.skip_gap``. It writes nothing.

    Promises:
    - Return 0 only when the release verdict passes and every sampled file passes, each no-skip-tier file's fresh
      skips are covered, and every launch exits 0; otherwise return 1.
    - Sample a tenth (rounded up) of this host's green release files with ``seed`` (a fresh one when None), print
      the seed and the sample, and run them in shuffled case order.
    - Refuse with 1, running nothing further, when the verdict fails, the sample does not fit the named test limit,
      or the checkout or environment changes before or during execution.
    - Write nothing to the graph.
    """
    verdict = io.StringIO()
    try:
        config = run.release_config(candidate, config, candidate.files)
        fingerprint = run.release_fingerprint(candidate.root, config)
        origin = candidate.origin(fingerprint)
        if _release_verdict(candidate, board, verdict, err, config, fingerprint=fingerprint):
            out.write(verdict.getvalue())
            raise ValueError('resolve the release gaps first')
        tree, ids = trees.read_worktree(candidate.root, config, err)
        files = status.board_report(board, tree, ids, config=config)['files']
        pool = sorted(path for path in candidate.files if files.get(path, {}).get('state') == 'green')
        size = (len(pool) + 9) // 10
        if not 0 < size <= candidate.batch_limit:
            raise ValueError('the sample must fit the existing named test limit')
        seed = random.randrange(store.MAX_SEED) if seed is None else seed
        paths = sorted(random.Random(seed).sample(pool, size))
        print(f'release spot check: {candidate.head} host {candidate.host} '
              f'Python {candidate.python} seed {seed}', file=out, flush=True)
        for path in paths:
            print(f'  sampled {test_graph_paths.display(path)}', file=out)
        candidate.verify()
        if candidate.origin(run.release_fingerprint(candidate.root, config)) != origin:
            raise ValueError('the release environment changed before execution')
        results, codes = {}, []
        for backend, batch in environment.plugin_batches(paths, config).items():
            code, raw = run.launch_plugin(backend, candidate.root, batch, config=config, release=True,
                                       fingerprint=fingerprint, shuffle_seed=seed)
            candidate.verify()
            if candidate.origin(run.release_fingerprint(candidate.root, config)) != origin:
                raise ValueError('the release environment changed during execution')
            folded, why = run.fold_plugin(backend, candidate.root, batch, code, raw, config=config)
            if folded is None:
                raise ValueError(why or f'{backend} exited with status {code}')
            codes.append(code)
            results.update(folded)
        if set(results) != set(paths):
            raise ValueError('the run gave no result for every sampled file')
    except (OSError, RuntimeError, ValueError, MemoryError, ImportError, KeyError) as error:
        print(f'release spot check refused: {test_graph_paths.display(str(error))}', file=err)
        return 1
    problems = {}
    for path in paths:
        row = results[path]
        if row['outcome'] != 'pass':
            problems[path] = 'failed' if row['outcome'] == 'fail' else 'every case skipped'
        elif gap := skip_gap(candidate, path, {'state': 'green', 'record': row}):
            problems[path] = gap
        print(f"  {test_graph_paths.display(path)}: {row['outcome']}, {row['skipped']} skipped", file=out)
    if any(codes) and not problems:
        problems['(run)'] = 'a launch exited with a nonzero status'
    for path, reason in problems.items():
        print(f'  FAIL {test_graph_paths.display(path)} — {test_graph_paths.display(reason)}', file=out)
    print(f"release spot check: {'FAIL' if problems else 'PASS'} ({size} files)", file=out)
    return 1 if problems else 0
