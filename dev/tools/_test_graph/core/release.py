"""Exact committed checkout checks for release certification."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import stat
import sys
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path, PurePosixPath

from . import select


def _identity(root):
    head = select._verify_revision(root, 'HEAD')
    if head is None:
        raise ValueError('the checkout does not identify a supported SHA-1 commit')
    git = select._git_read()
    result = git.run_git(str(root), ('rev-parse', '--verify', f'{head}^{{tree}}'),
                         executable=select._git_snapshot(root))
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
        """Recheck the committed candidate and every local leaf."""
        self.exact_tree.verify()
        lock_report(self.root, self.exact_tree.entries)

    def origin(self, fingerprint):
        """Return the candidate identity and effective environment digest."""
        environment = hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode('utf-8')).hexdigest()
        return {'head': self.head, 'tree': self.tree, 'host': self.host,
                'python': self.python, 'pytest': metadata.version('pytest'), 'environment': environment}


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
        files = frozenset(roster.certification_files(found, host=host, config=root / 'pyproject.toml',
                           test_dir=root / 'tests', root=root, tracked_paths=tracked, require_tracked=True))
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
    return Candidate(root, exact.head, exact.tree, host, platform.python_version(), files, must, {}, protected,
                     python_reader.test_file_limit(root, 'BROAD_RUN_FILE_THRESHOLD'), exact, policy,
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
                data = select.session_kernel().read_regular_bytes(target, select._git_read().BLOB_LIMIT_MAX_BYTES, root=root)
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
        git = select._git_read()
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
                                           executable=select._git_snapshot(root))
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
        git = select._git_read()
        result = git.run_git(str(self.root), ('ls-files', '-z', '--cached', '--stage'),
                             executable=select._git_snapshot(self.root), timeout=60.0,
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
