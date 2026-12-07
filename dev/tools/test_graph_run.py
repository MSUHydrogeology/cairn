# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The test graph's shared store: one folder per repository, read with suspicion.

The store is ``test-graph/`` in the git common directory, so every worktree
of a repository shares it. A store left in ``promise-board-4/`` (its earlier name) is moved
to ``test-graph/`` once, by ``find_store``, and never deleted. It holds ``graph-<platform>.json`` (an earlier
``board-<platform>.json`` is still read, and is rewritten as a stub when the graph file is written) and
``blobs/<40-hex>``, copies of source inputs named by Git blob ID. Everything
read from it is data: it is size-capped, parsed as plain JSON, validated in
full, and a blob is used only after its hash matches its name. A store that
fails any check reads as an empty graph. Nothing read from the store is run,
imported or used as a path.

This part holds the store (find it, read it, write it with a merge, keep each result's
own key), how a run becomes a pass or a failure, the green rule, ``status``, which prints
each test file's state and writes nothing, and ``run``, the only code that starts pytest.
It also dispatches approved batches to native runners and uses only the standard library.

  python test_graph_run.py status
  python test_graph_run.py run [--preview] [--full] [--maintainer-approved N] [--retry] [-n N]
  python test_graph_run.py run --resume [--files PATH ...]
  python test_graph_run.py run --release-spot-check [--seed N]
  python test_graph_run.py certify

Promises:
- ``find_store`` uses the repository's verified common Git directory. The store
  is shared by worktrees, and a lookup without creation leaves no directory.
- ``read_board`` validates bounded JSON and uses only blobs matching their ids.
  An unusable graph reads empty. Bad source blobs are treated as opaque.
- ``write_board`` merges concurrent writes. Each record holds the test file's result
  key and the commit it ran at; nothing is evicted. A graph of formats 4 to 10
  is converted when it is read, in memory: a record whose snapshot is still
  stored gets the key computed from that snapshot's files, and any other record
  is dropped. The first write saves the converted graph (format 11) and removes
  blobs no other platform's graph names. A failed replacement retains the old
  file. Newer formats are left untouched.
- A stored root file is matched exactly. A test record or miss must name a test
  under the configured tests folder. Another worktree's unknown roots do not
  invalidate the rest of the graph. Format 3 imports are package-mode only.
- ``status`` and ``certify`` are read-only. Green means a passing record whose key
  equals the key of today's tree and no later failure at that key. The report shows
  skipped, failed, unguarded and stale results and the active table summary.
- ``run`` leaves unchanged files alone, except for deliberate retries, full runs,
  canaries and failure spread. A failure spreads through direct users once.
  A table or environment change can require a canary without losing passes.
  Cross-platform named runs apply the host roster to tests and canaries.
- Preview and execution use the same preparation. Preview writes no evidence.
  Ordinary whole-graph launches, and named launches over the routine limit,
  require approval in the current invocation that states their exact file
  count; a later batch past that count stops for a new approval.
  Resume validates its saved evidence and any original named file list.
- ``start_pytest`` uses an argument list, the configured settings, a scrubbed
  environment and verified paths under the tests folder. A result is recorded
  only after a usable import report, complete collection and outcomes, and an
  unchanged acquisition. Ordinary runs use a private checkout of the committed
  inputs. Edits in the caller leave receipts for still-applicable tests intact.
  A deselected, absent or wholly skipped test is not a pass.
  The table's ``pythonpath`` folders go before the root on the child's
  ``PYTHONPATH``; pytest settings may name only those folders or the root.
- A managed VM run gives each pytest launch its own verified temporary base
  and refuses a conflicting base before collection.
- A result stays green while its stored key matches today's, however many runs
  pass between. A failure at a different key does not block a later pass, and a
  record converted from an older store carries no commit.
- Release and certification paths refuse with one line where Cairn's own
  ``graph_release.py`` is not installed.
- The plug-in and imported code come from the configured checkout. A package-free
  run checks the controller and every worker, with each reported module confined
  to its own code folder. Missing evidence or another folder's path is refused.
- The first package-mode run can import a valid older store without changing its
  files. A bad or incomplete older store imports nothing. An invalid repository
  table exits before Git, store creation or pytest.
- A guard-list edit needs a fresh result. A newer applicable failure still
  blocks an older pass, skip or disposition through concurrent publication
  in ordinary and native runs.
- Run one seeded, shuffled 10 percent sample of this host's certified
  release files, rounded up, with complete outcomes and no store writes.
- While pytest runs, an admitted ordinary run saves each general-batch file
  whose collected tests all passed, once the plug-in's origin, worker,
  environment and option evidence and the unchanged tree are checked, so a
  killed run keeps them. Failures, canaries and the resume recipe wait for
  the end of the run; a later failure of a saved file is recorded over it.
"""

import argparse
import ast
import contextlib
import copy
import dataclasses
import hashlib
import importlib
import io
import json
import math
import os
import random
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

if __package__:  # imported as part of a package: the selector is its sibling
    from . import test_graph, test_graph_environment
else:  # run as a script: the tool's own folder is the first sys.path entry
    import test_graph
    import test_graph_environment

# Bump only when a change alters what a recorded pass means, or when code of the current format would misread
# a graph this code writes. Formats 4 through 11 share ``test-graph/`` (a ``promise-board-4/`` store is moved there once). Each runner refuses to replace
# a graph above its own format. Format 3 lives in its own folder and can be imported by a package-root project.
FORMAT = 11
_READ_FORMATS = (4, 5, 6, 7, 8, 9, 10, 11)
_STORE_NAME = 'test-graph'
_MOVED_STORE_NAME = 'promise-board-4'  # the store's earlier name: moved to _STORE_NAME once, never deleted
_OLD_STORE_NAME = 'promise-board'
_OLD_FORMAT = 3
_GRAPH_NAME = f'graph-{sys.platform}.json'  # the results file; ``_BOARD_NAME`` is its earlier name
_BOARD_NAME = f'board-{sys.platform}.json'
_STUB_FORMAT = 99  # the format number of an earlier-name file rewritten as a stub: above any older tool code reads, and far above ``FORMAT``
_WRITER_LOCK = 'writer.lock'  # shared by graph versions that write this store
_LOCK_TIMEOUT = 10.0  # seconds a writer waits for the store lock before it records nothing
_BOARD_LIMIT = 16 * 1024 * 1024
_STUB_LIMIT = 4096
_BLOB_LIMIT = 2 * 1024 * 1024
_MAX_SNAPSHOTS = 8  # the most snapshots a graph of formats 4 to 9 holds; read only, to convert it
_MAX_PATHS = 20000
_MAX_FINGERPRINTS = 4
_MAX_PLATFORM_BOARDS = 16  # graph files one store may hold before pruning is declined
_REPLACE_RETRIES = 5
_REPLACE_PAUSE = 0.2
_BLOB_ID = re.compile(r'[0-9a-f]{40}')
_MARKDOWN_ID = re.compile(r'md-(?:file|other):[0-9a-f]{40}')
_SNAPSHOT_NAME = re.compile(r'[0-9a-f]{64}')
_GENERATION = re.compile(r'[0-9a-f]{32}')
# Nothing read from the store or the tree is ever put into the pytest start: its values come from the
# validated table of this worktree (``config``) and from constants.
_PLUGIN_NAME = 'test_graph_plugin'  # the plugin's module name: its file lies beside this one
_RESULTS_LIMIT = 64 * 1024 * 1024
_PROGRESS_NAME = 'progress.jsonl'  # the plug-in's per-file lines, in the run's temporary folder
_PROGRESS_PAUSE = 2.0  # seconds between reads of the progress folder while pytest runs
_WORKER_REPORT = re.compile(r'worker-gw[0-9]{1,2}\.json')
_RESULT_KEYS = {
    'plugin', 'packageFile', 'workerFiles', 'workersMissing', 'workerCollections', 'workerPlugins',
    'distribution', 'options', 'collected', 'collectErrors', 'collectSkips', 'outcomes', 'seconds'}
_CODE_RESULT_KEYS = {'codeFiles', 'workerCodeFiles'}
_ENVIRONMENT_RESULT_KEYS = {'environment', 'workerEnvironment'}
_LAUNCH_REQUEST = 'CAIRN_GRAPH_LAUNCH_REQUEST'
_APPROVED_TEST_FILES = 'CAIRN_APPROVED_TEST_FILES'
_PENDING_NAME = f'pending-{sys.platform}.json'
_PENDING_KEYS = {'id', 'tree', 'environment', 'phase', 'options', 'launched', 'whole', 'triggers', 'spot', 'wanted', 'seq',
                 'generation'}
_PENDING_OPTIONS = {'retry', 'spot', 'seed', 'workers'}
_CERTIFICATION_KEY = 'certification'
_RESULT_OPTIONS = ('keyword', 'markexpr', 'deselect', 'maxfail', 'lf', 'stepwise', 'ignore', 'ignore_glob')
_DROPPED_VARIABLES = ('PYTEST_ADDOPTS', 'PYTEST_PLUGINS')
# A file's records: a pass, a failure, or "skip" (every collected test skipped: not a pass, not a failure).
_OUTCOMES = ('pass', 'fail', 'skip')
_LEGACY_RECORD_KEYS = {'snapshot', 'seq', 'skipped', 'seconds', 'worktree'}  # formats 4 to 9
_RECORD_KEYS = {'key', 'commit', 'seq', 'skipped', 'seconds', 'worktree'}
_OLD_BOARD_KEYS = {'format', 'pytestIni', 'seq', 'fingerprints', 'files'}  # formats 4 to 10: no generation token
_BOARD_KEYS = _OLD_BOARD_KEYS | {'generation'}  # format 11: a random token made when the graph is created
_CERTIFICATION_BASE_KEY = 'certification_base'  # formats 9 only; dropped when a graph is converted
_CERTIFICATION_BASE_KEYS = {'version', 'head', 'tree', 'host', 'python', 'environment', 'snapshot', 'seq'}
_KEY_ENTRY_LIMIT = 500
# The miss log: an optional top-level key (a graph without it is valid); display data only, never a path or argument.
_MISS_KEY = 'misses'
_LEGACY_MISS_KEYS = {'path', 'seq', 'snapshot', 'worktree', 'changed', 'more'}
_MISS_KEYS = {'path', 'seq', 'commit', 'worktree', 'changed', 'more'}
_MAX_MISSES = 50
_MAX_MISS_DEFS = 50
_SHOWN_MISSES = 5
_SHOWN_STANDING = 10
_SHOWN_CHANGED = 5
# The environment fingerprint. ``pytestIni`` (the hash of the pytest settings file) is the newest part: a fingerprint
# stored before it existed has only the first three, is still valid, and never matches the current one,
# so the first run after the change makes one canary (accepted and expected), then stores the new kind.
# ``config`` (format 5) is the hash of the validated ``[tool.test_graph]`` table without its clerical keys
# (``test_graph.settings_hash``): an edit of any other key runs the canary.
_OLD_ENVIRONMENT_KEYS = ('deps', 'python', 'programs')
_PYTEST_ENVIRONMENT_KEYS = (*_OLD_ENVIRONMENT_KEYS, 'pytestIni')
_ENVIRONMENT_KEYS = (*_PYTEST_ENVIRONMENT_KEYS, 'config')
_MAX_SPOT = 50
_MAX_SEED = 2 ** 32
# certify: the one fixed, tracked file (in the tests root) that names the skipped or failed files a release accepts.
_ACCEPTED_NAME = 'graph_accepted.txt'
_OLD_ACCEPTED_NAME = 'board_accepted.txt'  # its earlier name: still read, with a note to rename it
_ACCEPTED_LIMIT = 64 * 1024
_ACCEPTED_PLATFORM = re.compile(r'\*|[a-z][a-z0-9_]*')
_ACCEPTED_REASON = 400


def _is_plain(pathItem, pathParent):
    """Return True unless ``pathItem`` is a symlink or junction, or resolves outside ``pathParent``.

    A path that does not exist is plain.
    """
    if pathItem.is_symlink() or pathItem.is_junction():
        return False
    return not pathItem.exists() or pathItem.resolve().is_relative_to(pathParent.resolve())


def _store_is_plain(pathStore):
    """Return True if the store folder and its ``blobs/`` are neither links nor outside the common directory.

    The check ``find_store`` makes once; it is repeated immediately before every write and before the
    blob deletion, because a run can take a long time and a folder can be swapped meanwhile.
    """
    pathCommon = Path(pathStore).parent
    return _is_plain(Path(pathStore), pathCommon) and _is_plain(Path(pathStore) / 'blobs', pathCommon)


def _holds_no_link(pathFolder):
    """Return True if ``pathFolder`` and everything under it is a plain folder or file (no link, no junction)."""
    for pathHere, names, files in os.walk(pathFolder, followlinks=False):
        if any((Path(pathHere) / name).is_symlink() or (Path(pathHere) / name).is_junction()
               for name in (*names, *files)):
            return False
    return True


def _move_earlier_store(pathCommon, pathStore):
    """Move a ``promise-board-4/`` store to ``test-graph/`` once; never merge, never delete.

    Does nothing unless ``test-graph/`` is absent and ``promise-board-4/`` is present. The old folder is
    moved only if it, its ``blobs/`` and everything under it is plain (no link or junction, inside the
    common directory); otherwise it is left where it is, one line on stderr says so, and this run uses a
    new, empty ``test-graph/``. If both exist, ``test-graph/`` is used and the old folder is not touched.
    A move that fails (another run moved it first, or the system refused) leaves both as they were.
    """
    pathOld = pathCommon / _MOVED_STORE_NAME
    if os.path.lexists(pathStore) or not os.path.lexists(pathOld):
        return
    if not (_is_plain(pathOld, pathCommon) and pathOld.is_dir() and _holds_no_link(pathOld)):
        print(f'graph store not moved: {_MOVED_STORE_NAME}/ is a link, holds a link or is not a folder; '
              f'it was left as it is', file=sys.stderr)
        return
    try:
        os.rename(pathOld, pathStore)
    except OSError as error:
        if not os.path.lexists(pathStore):
            print(f'graph store not moved: {type(error).__name__}; {_MOVED_STORE_NAME}/ was left as it is',
                  file=sys.stderr)
        return
    print(f'moved the graph store {_MOVED_STORE_NAME}/ to {_STORE_NAME}/', file=sys.stderr)


def find_store(root, create=False):
    """Return the store folder for the repository at ``root``, or None if it is refused.

    Git runs once, through ``test_graph._run_git``. The store is refused unless
    the repository's top folder is ``root`` and the common directory holds
    ``HEAD`` and ``objects``; ``test-graph/`` and ``blobs/`` must be neither
    symlinks nor junctions and must resolve inside the common directory, before
    and after they are created. Without ``create`` nothing is created and the
    returned folder may not exist yet.

    Parameters
    ----------
    root : pathlib.Path
        The worktree root.
    create : bool, optional
        Create ``test-graph/`` and ``blobs/`` when absent.

    Returns
    -------
    pathlib.Path or None
        The store folder.
    """
    root = Path(root)
    try:
        result = test_graph._run_git(
            root, ['rev-parse', '--path-format=absolute', '--git-common-dir', '--show-toplevel'])
        lines = result.stdout.decode('utf-8').splitlines()
    except (OSError, ValueError):
        return None
    if result.returncode != 0 or len(lines) != 2:
        return None
    pathCommon, pathTop = Path(lines[0]), Path(lines[1])
    if pathTop.resolve() != root.resolve():
        return None
    if not ((pathCommon / 'HEAD').is_file() and (pathCommon / 'objects').is_dir()):
        return None
    pathStore = pathCommon / _STORE_NAME
    _move_earlier_store(pathCommon, pathStore)
    pathBlobs = pathStore / 'blobs'
    if not (_is_plain(pathStore, pathCommon) and _is_plain(pathBlobs, pathCommon)):
        return None
    if create:
        pathStore.mkdir(exist_ok=True)
        pathBlobs.mkdir(exist_ok=True)
        if not (_is_plain(pathStore, pathCommon) and _is_plain(pathBlobs, pathCommon)
                and pathStore.is_dir() and pathBlobs.is_dir()):
            return None
    return pathStore


def _valid_path(path, roots=None, *, config):
    """Return True for a snapshot path the store may hold.

    It must start with one of ``roots`` (default: every prefix of ``config['kinds']``, each ending
    in ``/``) or, with the default roots, exactly match a configured root file. It must hold
    no backslash, no ``::``, no empty, ``.`` or ``..`` part, be printable (so it
    encodes to UTF-8) and be at most 400 characters. Whether it is also a test file is a separate
    rule (``test_graph._is_test_file``, fixed to the tests root of ``config``) that every ``files`` and ``misses``
    path must meet too.
    """
    return (
        isinstance(path, str) and len(path) <= 400 and path.isprintable()
        and (path.startswith(tuple(config['kinds']) if roots is None else roots)
             or (roots is None and path in config['rootFiles']))
        and '\\' not in path and '::' not in path
        and all(part not in ('', '.', '..') for part in path.split('/'))
    )


def _under_no_root(path, config):
    """Return True for a well-formed path that is under no root of this table (another worktree's root).

    Every shape rule of ``_valid_path`` holds, only the root prefix does not. Such an entry is left out of a
    graph on read (see ``_valid_board``); a malformed path is not "under no root", it refuses the graph.
    """
    return _valid_path(path, ('',), config=config) and not _valid_path(path, config=config)


def _is_count(value):
    """Return True for a non-negative integer that is not a bool."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


_MAX_RECORDS = 3  # records of one outcome a file keeps, each for a different key


def _valid_commit(value):
    """Return True for the commit a record ran at: 40 lowercase hex characters, or '' when it is unknown."""
    return isinstance(value, str) and (value == '' or _BLOB_ID.fullmatch(value) is not None)


def _valid_key(key):
    """Return True for a result key: entry name to text, as ``test_graph.result_keys`` makes one."""
    return (isinstance(key, dict) and 0 < len(key) <= _MAX_PATHS
            and all(isinstance(name, str) and len(name) <= _KEY_ENTRY_LIMIT and isinstance(value, str)
                    and len(value) <= 200 for name, value in key.items()))


def _valid_board(board, oldFormat=False, *, config):
    """Return True only if the whole shape of a parsed graph is valid (see ``_board_refusal``)."""
    return not _board_refusal(board, oldFormat, config=config)


def _board_refusal(board, oldFormat=False, *, config):
    """Return '' if the whole shape of a parsed graph is valid, else fixed text naming the first rule it fails.

    The text never holds any of the graph's content.

    With ``oldFormat`` the rules are those of format 3: ``format`` is 3 and a snapshot path starts
    with the table's package or tests root (the two roots a format 3 graph knew). The import of the old graph uses that, and nothing else does.

    A root that is added, dropped or renamed never invalidates the rest of the graph: the store is shared by
    worktrees whose tables may name different roots. A snapshot path that passes every shape rule of ``_valid_path``
    but is under no root of this table, and a ``files`` key or a ``misses`` path that passes them but is no test file
    of this table, is deleted, in place, and does not invalidate the graph. Certification snapshots retain
    well-formed retired root-level data so the release verifier can prove their original input digest.
    A dropped path is never opened, names no blob and reaches no pytest
    argument; a test file's dropped record reads as no record (never green); a dropped miss loses only log
    history; the next write leaves them out. A path of the wrong shape and everything under ``oldFormat`` stay strict.

    Every string must encode to UTF-8 and be printable, ids must match their
    expressions in full, counts and times must be finite and non-negative, and
    the limits on snapshots, paths and fingerprints must hold. ``format`` is 11, or 10 for a graph without the
    ``generation`` token, or 4 to 9 for a graph that still holds snapshots (3 with ``oldFormat``). The top-level ``pytestIni`` is
    kept for graphs already written: it must be 64 lowercase hex characters and is not compared
    with anything (the hash of the pytest settings file is part of the environment fingerprint now). A
    fingerprint has one of three shapes: the three old keys, plus ``pytestIni``, plus ``config``
    (format 5); each hash must be 64 lowercase hex characters. Format 7 can hold independently
    validated certification receipts. Format 8 records Markdown file type.
    Format 9 can retain one current release input record. Format 10 holds no snapshots and no release input
    record: each record carries its test file's result key and the commit it ran at. Format 11 adds ``generation``,
    32 lowercase hex characters made once when the graph is created (``_empty_board``).
    """
    if oldFormat and not config['packagePrefix']:
        return 'the old-format graph needs a package folder'
    stack = [board]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            try:
                item.encode('utf-8')
            except UnicodeError:
                return 'a stored text is not valid UTF-8'
            if not item.isprintable():
                return 'a stored text holds a character that does not print'
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif not (item is None or isinstance(item, (bool, int, float))):
            return 'a stored value has a type a graph never holds'
    legacy = isinstance(board, dict) and 'snapshots' in board  # formats 4 to 9 (3 with ``oldFormat``)
    tokenless = legacy or isinstance(board, dict) and board.get('format') == 10  # no generation token yet
    required = _OLD_BOARD_KEYS if tokenless else _BOARD_KEYS
    allowed = required | {_MISS_KEY, _CERTIFICATION_KEY} | ({'snapshots', _CERTIFICATION_BASE_KEY} if legacy else set())
    if not (isinstance(board, dict) and required <= set(board) <= allowed):
        return 'the top-level keys are not the keys of a graph'
    if legacy and not required | {'snapshots'} <= set(board):
        return 'the snapshots key is missing from an older graph'
    if oldFormat and not legacy:
        return 'an old-format graph holds no snapshots'
    if isinstance(board['format'], bool) or board['format'] not in (
            (_OLD_FORMAT,) if oldFormat else _READ_FORMATS[:-2] if legacy else _READ_FORMATS[-2:]):
        return 'the format number is not one this tool reads'
    if not (isinstance(board['pytestIni'], str) and _SNAPSHOT_NAME.fullmatch(board['pytestIni'])
            and _is_count(board['seq'])
            and (tokenless or isinstance(board['generation'], str) and _GENERATION.fullmatch(board['generation']))):
        return 'the pytest settings hash, the sequence number or the generation token is malformed'
    if _CERTIFICATION_KEY in board:
        receipts = board[_CERTIFICATION_KEY]
        if (board['format'] < 7 or not isinstance(receipts, dict) or len(receipts) > _MAX_PATHS
                or not all(_valid_path(path, config=config) and isinstance(record, dict)
                           for path, record in receipts.items())):
            return 'the certification receipts are malformed'
    if _CERTIFICATION_BASE_KEY in board:
        base = board[_CERTIFICATION_BASE_KEY]
        if (board['format'] < 9 or not isinstance(base, dict) or set(base) != _CERTIFICATION_BASE_KEYS
                or type(base.get('version')) is not int or base['version'] != 1
                or not all(isinstance(base.get(key), str) and _BLOB_ID.fullmatch(base[key])
                           for key in ('head', 'tree'))
                or base.get('host') not in ('mac', 'linux', 'windows')
                or not isinstance(base.get('python'), str) or len(base['python']) > 64
                or not isinstance(base.get('environment'), str) or not _SNAPSHOT_NAME.fullmatch(base['environment'])
                or not isinstance(base.get('snapshot'), str) or base['snapshot'] not in board['snapshots']
                or type(base.get('seq')) is not int or not 0 < base['seq'] <= board['seq']):
            return 'the release input record is malformed'
    snapshots = board['snapshots'] if legacy else {}
    if not isinstance(snapshots, dict) or len(snapshots) > _MAX_SNAPSHOTS:
        return 'the snapshots are malformed or too many'
    certified_snapshots = {receipt['snapshot'] for receipt in board.get(_CERTIFICATION_KEY, {}).values()
                           if isinstance(receipt.get('snapshot'), str)}
    if _CERTIFICATION_BASE_KEY in board:
        certified_snapshots.add(board[_CERTIFICATION_BASE_KEY]['snapshot'])
    for name, snapshot in snapshots.items():
        if not (_SNAPSHOT_NAME.fullmatch(name) and isinstance(snapshot, dict)
                and set(snapshot) == {'used', 'paths'} and _is_count(snapshot['used'])):
            return 'a snapshot is malformed'
        paths = snapshot['paths']
        if not isinstance(paths, dict) or len(paths) > _MAX_PATHS:
            return 'a snapshot has malformed or too many paths'
        retired = set()
        if not oldFormat:
            outside = {path for path in paths if _under_no_root(path, config)
                       or path in config.get('unreadFiles', ())}  # a file later made unread is dropped, not fatal
            if name in certified_snapshots:
                retired = {path for path in outside if '/' not in path}
            for path in outside - retired:
                del paths[path]
        if not all((_valid_path(path, (config['packagePrefix'], config['testsPrefix']) if oldFormat else None, config=config)
                    or path in retired)
                   and isinstance(blobId, str) and (
                       _BLOB_ID.fullmatch(blobId) or board['format'] >= 8 and path.lower().endswith('.md')
                       and (path in retired or test_graph._is_data(path, config)) and _MARKDOWN_ID.fullmatch(blobId))
                   for path, blobId in paths.items()):
            return 'a snapshot path or blob id is malformed'
    fingerprints = board['fingerprints']
    if not isinstance(fingerprints, list) or len(fingerprints) > _MAX_FINGERPRINTS:
        return 'the environment records are malformed or too many'
    for fingerprint in fingerprints:
        if not (isinstance(fingerprint, dict)
                and set(fingerprint) in ({*_OLD_ENVIRONMENT_KEYS, 'seq'}, {*_PYTEST_ENVIRONMENT_KEYS, 'seq'},
                                         {*_ENVIRONMENT_KEYS, 'seq'})
                and _is_count(fingerprint['seq']) and fingerprint['seq'] <= board['seq']
                and all(isinstance(fingerprint[key], str) and len(fingerprint[key]) <= 4096
                        for key in _OLD_ENVIRONMENT_KEYS)
                and all(isinstance(fingerprint[key], str) and _SNAPSHOT_NAME.fullmatch(fingerprint[key])
                        for key in ('pytestIni', 'config') if key in fingerprint)):
            return 'an environment record is malformed'
    files = board['files']
    if not isinstance(files, dict) or len(files) > _MAX_PATHS:
        return 'the file records are malformed or too many'
    if not oldFormat:  # a record of a path that is no test file of this table is another worktree's: left out, so it never reads green here
        for path in [path for path in files if _valid_path(path, ('',), config=config)
                     and not test_graph._is_test_file(path, config)]:
            del files[path]
    for path, entry in files.items():
        if not (_valid_path(path, config=config) and test_graph._is_test_file(path, config)
                and isinstance(entry, dict) and set(entry) <= set(_OUTCOMES)):
            return 'a file record has a bad path or outcome'
        for records in entry.values():
            if not (isinstance(records, list) and 1 <= len(records) <= (_MAX_SNAPSHOTS if legacy else _MAX_RECORDS)
                    and all(isinstance(record, dict) for record in records)):
                return "a file's result records are malformed"
            for record in records:
                if not (set(record) == (_LEGACY_RECORD_KEYS if legacy else _RECORD_KEYS)
                        and (isinstance(record['snapshot'], str) and record['snapshot'] in snapshots if legacy
                             else _valid_key(record['key']) and _valid_commit(record['commit']))
                        and _is_count(record['seq'])
                        and record['seq'] <= board['seq'] and _is_count(record['skipped'])
                        and isinstance(record['seconds'], (int, float))
                        and not isinstance(record['seconds'], bool)
                        and math.isfinite(record['seconds']) and record['seconds'] >= 0
                        and isinstance(record['worktree'], str) and len(record['worktree']) <= 200):
                    return 'a result record is malformed'
            if legacy and len({record['snapshot'] for record in records}) != len(records):
                return 'a file holds two records for one snapshot'
    misses = board.get(_MISS_KEY, [])
    if not (isinstance(misses, list) and len(misses) <= _MAX_MISSES):
        return 'the miss log is malformed or too long'
    if not oldFormat:  # a log line about a path that is no test file of this table: only log history is lost
        misses[:] = [miss for miss in misses
                     if not (isinstance(miss, dict) and isinstance(miss.get('path'), str) and _valid_path(miss['path'], ('',), config=config)
                          and not test_graph._is_test_file(miss['path'], config))]
    for miss in misses:  # a snapshot named here need not exist any more: it is text, never opened
        if not (isinstance(miss, dict) and set(miss) == (_LEGACY_MISS_KEYS if legacy else _MISS_KEYS)
                and _valid_path(miss['path'], config=config) and test_graph._is_test_file(miss['path'], config)
                and _is_count(miss['seq']) and miss['seq'] <= board['seq'] and _is_count(miss['more'])
                and (isinstance(miss['snapshot'], str) and _SNAPSHOT_NAME.fullmatch(miss['snapshot']) if legacy
                     else _valid_commit(miss['commit']))
                and isinstance(miss['worktree'], str) and len(miss['worktree']) <= 200
                and isinstance(miss['changed'], list) and len(miss['changed']) <= _MAX_MISS_DEFS
                and all(isinstance(item, list) and len(item) == 3
                        and isinstance(item[0], str) and len(item[0]) <= 400
                        and isinstance(item[1], str) and len(item[1]) <= 200
                        and isinstance(item[2], bool) for item in miss['changed'])):
            return 'a miss entry is malformed'
    return ''


def _refuse_duplicates(pairs):
    """Build a dict from JSON pairs, refusing a repeated key."""
    found = {}
    for key, value in pairs:
        if key in found:
            raise ValueError('repeated key')
        found[key] = value
    return found


def _refuse_constant(name):
    """Refuse ``NaN`` and ``Infinity`` when parsing JSON."""
    raise ValueError(name)


def _empty_board(pytestHash):
    """Return a graph with no records."""
    return {
        'format': FORMAT, 'pytestIni': pytestHash, 'seq': 0,
        'fingerprints': [], 'files': {}, 'generation': os.urandom(16).hex(),
    }


def _read_json(pathFile, limit):
    """Return the parsed JSON of a plain regular file, or None if it is missing or not acceptable.

    The file must be neither a link nor outside its folder, at most ``limit`` bytes (checked by
    ``stat`` and again on the one read of ``limit`` plus one byte), strict UTF-8, with repeated keys,
    ``NaN`` and ``Infinity`` refused. Any exception while reading or parsing gives None.
    """
    try:
        if not (_is_plain(pathFile, pathFile.parent) and pathFile.is_file()):
            return None
        if pathFile.stat().st_size > limit:
            return None
        with pathFile.open('rb') as handle:
            raw = handle.read(limit + 1)
        if len(raw) > limit:
            return None
        return json.loads(
            raw.decode('utf-8'), object_pairs_hook=_refuse_duplicates, parse_constant=_refuse_constant)
    except (OSError, ValueError, RecursionError, MemoryError, UnicodeError, TypeError):
        return None


class _NewerBoardError(ValueError):
    """A store written by a newer runner must be left intact."""


def _reject_newer_board(board):
    """Refuse an explicitly newer format before a run or store write."""
    version = board.get('format') if isinstance(board, dict) else None
    if type(version) is int and version > FORMAT:
        raise _NewerBoardError(f'the graph was written by newer tool code (format {version}); use that code')


def _results_names(platform=None):
    """Return ``(graph file name, earlier file name)`` for ``platform`` (default: this host)."""
    if platform is None:
        return _GRAPH_NAME, _BOARD_NAME
    return f'graph-{platform}.json', f'board-{platform}.json'


def _is_stub(pathOld, nameGraph):
    """Return True if ``pathOld`` holds exactly the stub that points at ``nameGraph``.

    The stub is ``{"format": 99, "movedTo": nameGraph}``: older tool code stops at its ``format`` check
    with "newer tool code". A real graph file never holds ``movedTo``.
    """
    body = _read_json(pathOld, _STUB_LIMIT)
    return (isinstance(body, dict) and set(body) == {'format', 'movedTo'} and body['movedTo'] == nameGraph
            and type(body['format']) is int and body['format'] == _STUB_FORMAT)


def _results_path(pathStore, platform=None, names=None):
    """Return the results file to read for ``platform``: the graph file if present, else the earlier file.

    An earlier file that is a stub is never returned: a damaged graph file then reads as an empty graph
    (as it always did) and never as "newer tool code". When neither is usable the graph file's path comes back.
    ``names`` is a ``_results_names`` pair a long operation fixed at its start.
    """
    nameGraph, nameOld = names or _results_names(platform)
    pathGraph = Path(pathStore) / nameGraph
    pathOld = Path(pathStore) / nameOld
    if os.path.lexists(pathGraph) or not os.path.lexists(pathOld) or _is_stub(pathOld, nameGraph):
        return pathGraph
    return pathOld


def _results_exist(pathStore):
    """Return True if this host's store holds a results file under either name; a stub alone is not one."""
    nameGraph, nameOld = _results_names()
    return (os.path.lexists(Path(pathStore) / nameGraph)
            or os.path.lexists(Path(pathStore) / nameOld) and not _is_stub(Path(pathStore) / nameOld, nameGraph))


def _write_stub(pathStore):
    """Rewrite this host's earlier-name file as the stub; leave it alone on any failure (it stays valid).

    Called only after the graph file was replaced, and only where an earlier-name file exists (a fresh store gets
    none). Nothing is deleted.
    """
    pathOld = Path(pathStore) / _BOARD_NAME
    try:
        if (not os.path.lexists(pathOld) or os.path.isdir(pathOld) or _is_stub(pathOld, _GRAPH_NAME)
                or not _store_is_plain(pathStore)):
            return
        handleId, nameTemp = tempfile.mkstemp(dir=pathStore, suffix='.tmp')
        pathTemp = Path(nameTemp)
        try:
            with os.fdopen(handleId, 'wb') as handle:
                handle.write(json.dumps({'format': _STUB_FORMAT, 'movedTo': _GRAPH_NAME}, sort_keys=True).encode('utf-8'))
            os.replace(pathTemp, pathOld)
        finally:
            pathTemp.unlink(missing_ok=True)
    except OSError:
        pass


def _tokenless_generation(board):
    """Return the token of a graph that has none: a hash of its stored text, so every read of it agrees until it is written."""
    text = json.dumps(board, sort_keys=True, allow_nan=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:32]


def _launch_generation(board):
    """Return the generation token a run launched on ``board`` keeps, or '' when there was no stored graph to replace.

    An empty graph, and an older graph still to be imported (format 3), have none: the token a read of an
    empty graph makes is not stored, so another read would not match it.
    """
    return board['generation'] if board['seq'] and board['format'] != _OLD_FORMAT else ''


def _generation_refusal(launched, board):
    """Return why a run that launched on a graph with token ``launched`` may not publish to ``board``, or ''.

    The sequence check cannot see a graph that was deleted and rebuilt: its sequence may have climbed past the
    launch value. A different token is a different graph. A run launched on no stored graph (``launched`` is '')
    has nothing to compare.
    """
    if launched and board['generation'] != launched:
        return 'nothing recorded: the graph was replaced after launch; rerun'
    return ''


def read_board(pathStore, pytestHash, *, config, refuse_newer=False):
    """Return the stored graph, or an empty one when anything about it is wrong.

    The file is read by ``_read_json`` (checked, sized, read from one handle of at most 16 MiB
    plus one byte, strict UTF-8, repeated keys, ``NaN`` and ``Infinity`` refused). Any exception,
    a wrong ``format`` or any failed shape rule (a value of the wrong type included) gives an empty
    graph with no part of the stored one kept. A different settings file does not: it is part of the
    environment fingerprint, so it runs the canary. Callers about to run pytest
    or write the store can opt into explicit refusal of a newer format.

    Parameters
    ----------
    pathStore : pathlib.Path
        The store folder from ``find_store``.
    pytestHash : str
        SHA-256 of the pytest settings file as 64 lowercase hex characters; only an empty graph holds it.

    Returns
    -------
    dict
        The graph; an empty one has no records. A graph of formats 4 to 10 comes back converted to format 11
        (``convert_board``; format 10 only gains its token); the file is replaced by the next write.
    """
    board = _read_json(_results_path(pathStore), _BOARD_LIMIT)
    if refuse_newer:
        _reject_newer_board(board)
    try:
        if board is not None and _valid_board(board, config=config):
            if 'snapshots' in board:
                return convert_board(board, Path(pathStore) / 'blobs', config=config)
            if board['format'] != FORMAT:  # format 10: every record kept, a token added
                board['generation'] = _tokenless_generation(board)
                board['format'] = FORMAT
            return board
    except (TypeError, ValueError, RecursionError, MemoryError, OSError):
        pass
    return _empty_board(pytestHash)


def read_blob(pathBlobs, blobId):
    """Return a stored blob's bytes, or the opaque stand-in for that path.

    The blob is opened only after the id matches ``[0-9a-f]{40}``, only if it
    is a regular file that is neither a symlink nor a junction, and read once
    (at most 2 MiB plus one byte). The bytes returned are the bytes hashed.
    A blob that is missing, too big, unreadable or whose git hash differs from
    its name becomes ``b'\\0missing <id>'``, which the selector treats as
    opaque: it selects more, never less.
    """
    standIn = b'\0missing ' + str(blobId).encode('ascii', 'replace')
    if not (isinstance(blobId, str) and _BLOB_ID.fullmatch(blobId)):
        return standIn
    pathBlob = Path(pathBlobs) / blobId
    try:
        if not (_is_plain(pathBlob, pathBlob.parent) and pathBlob.is_file()):
            return standIn
        with pathBlob.open('rb') as handle:
            data = handle.read(_BLOB_LIMIT + 1)
    except (OSError, MemoryError):
        return standIn
    if len(data) > _BLOB_LIMIT:
        return standIn
    digest = test_graph._blob_digest(len(data))
    digest.update(data)
    return data if digest.hexdigest() == blobId else standIn


def snapshot_tree(pathBlobs, snapshotPaths, *, config, current=None, currentIds=None):
    """Return ``{path: bytes}`` for a stored snapshot, the shape ``select_tests`` takes.

    Use current bytes for identical inputs. Older plain or declared-root
    snapshots may carry only an ID. Recover exact bytes locally when possible.
    """
    tree = {}
    current = {} if current is None else current
    currentIds = {} if currentIds is None else currentIds
    for path, identity in snapshotPaths.items():
        if not test_graph._has_source_bytes(path, config):
            tree[path] = identity.encode('ascii')
        elif currentIds.get(path) == identity and path in current:
            tree[path] = current[path]
        else:
            blobId = test_graph._source_blob_id(path, identity, config)
            if blobId is None:
                tree[path] = b'\0unreadable ' + identity.encode('ascii')
                continue
            data = read_blob(pathBlobs, blobId)
            if (data.startswith(b'\0missing ')
                    and test_graph._kind(path, config) in ('plain', 'declared')):
                local = test_graph._read_local_blob(config['root'], blobId)
                if local is not None:
                    data = local
            tree[path] = data
    return tree


_CONVERTED_KEYS = {}  # (blobs folder, snapshot name, paths hash) -> {test path: key}; one conversion per process


def _snapshot_keys(pathBlobs, name, paths, *, config):
    """Return ``{test path: result key}`` for one stored snapshot, or None if a source blob is gone.

    The keys are made once from the snapshot's own files, as ``test_graph.result_keys`` makes them for
    today's tree. A source file whose blob is missing or does not match its name makes the snapshot
    unusable: its records are left out and read as no record.
    """
    token = (str(pathBlobs), name, hashlib.sha256(json.dumps(sorted(paths.items())).encode('utf-8')).hexdigest())
    if token not in _CONVERTED_KEYS:
        tree = snapshot_tree(pathBlobs, paths, config=config)
        gone = any(raw.startswith((b'\0missing ', b'\0unreadable ')) and test_graph._has_source_bytes(path, config)
                   for path, raw in tree.items())
        _CONVERTED_KEYS[token] = None if gone else test_graph.result_keys(tree, dict(paths), config)
    return _CONVERTED_KEYS[token]


def convert_board(board, pathBlobs, *, config):
    """Return a format 11 graph made from a valid graph of formats 3 to 9, which holds snapshots.

    Each record of a test file whose snapshot is still stored gets the key of that file computed from the
    snapshot's files, and no commit (''); a record whose snapshot or source blobs are gone is dropped, so the
    file reads as no record there. A file keeps at most the newest records of an outcome the format allows. The
    certification receipts keep their fields, gain the same key, and lose their snapshot name; the release input
    record is dropped. A miss keeps its text and loses its snapshot name. The result is a new graph; the
    argument is not changed.
    """
    converted = {key: copy.deepcopy(value) for key, value in board.items()
                 if key not in ('snapshots', _CERTIFICATION_BASE_KEY)}
    converted['format'] = FORMAT
    converted['generation'] = _tokenless_generation(board)
    files = {}
    for path, entry in board['files'].items():
        kept = {}
        for outcome, records in entry.items():
            rows = []
            for record in records:
                stored = board['snapshots'].get(record['snapshot'])
                keys = None if stored is None else _snapshot_keys(
                    pathBlobs, record['snapshot'], stored['paths'], config=config)
                if keys is not None and path in keys:
                    rows.append({'key': keys[path], 'commit': '', 'seq': record['seq'], 'skipped': record['skipped'],
                                 'seconds': record['seconds'], 'worktree': record['worktree']})
            rows.sort(key=lambda row: row['seq'])
            if rows:
                kept[outcome] = rows[-_MAX_RECORDS:]
        if kept:
            files[path] = kept
    converted['files'] = files
    for path, receipt in converted.get(_CERTIFICATION_KEY, {}).items():
        name = receipt.pop('snapshot', None)
        stored = board['snapshots'].get(name) if isinstance(name, str) else None
        keys = None if stored is None else _snapshot_keys(pathBlobs, name, stored['paths'], config=config)
        if keys is not None and path in keys:
            receipt['key'] = keys[path]
    for miss in converted.get(_MISS_KEY, []):
        miss.pop('snapshot', None)
        miss['commit'] = ''
    return converted


def merge_run(board, keys, commit, results, worktreeName, misses=()):
    """Apply one run's changes to ``board`` in place; return the run's ``seq``.

    Parameters
    ----------
    board : dict
        A graph from ``read_board``.
    keys : dict
        ``{test file: result key}`` computed from the tree as read before the run
        (``test_graph.result_keys``). Each result is stored with its file's key.
    commit : str
        The commit the run started at (40 hex characters), or '' when unknown.
    results : dict
        ``{test file: {'outcome': 'pass', 'fail' or 'skip', 'skipped': int, 'seconds': float}}``.
    worktreeName : str
        Name recorded with each result.
    misses : list of dict, optional
        Records from ``find_misses``; each is stored with this run's ``seq`` and kept with the misses
        already there (a repeat of the same path, ``seq`` and worktree is stored once), at most 50, the
        oldest dropped first.

    Notes
    -----
    ``seq`` goes up by one. A file keeps at most three records of an outcome, each for a different key;
    a new result replaces the record with its own key and touches no other. A record leaves the store
    only when newer records replace it there; nothing else is evicted.
    """
    board['seq'] += 1
    seq = board['seq']
    _certify_core().merge_outcomes(board, keys, commit, seq, results, worktreeName)
    if misses:
        kept = board.get(_MISS_KEY, [])
        for miss in misses:
            miss = dict(miss, seq=seq)
            if not any((old['path'], old['seq'], old['worktree']) == (miss['path'], seq, miss['worktree'])
                       for old in kept):
                kept.append(miss)
        board[_MISS_KEY] = kept[-_MAX_MISSES:]
    return seq


class _LockRefused(OSError):
    """The writer lock could not be taken: its path is not plain, or it stayed busy for ``_LOCK_TIMEOUT``."""


@contextlib.contextmanager
def _writer_lock(pathStore):
    """Hold the store's writer lock for the ``with`` block, waiting up to ``_LOCK_TIMEOUT`` seconds.

    Promises:
    - The lock is an operating-system lock (``fcntl.flock``; ``msvcrt.locking`` on Windows) on the
      0-byte file ``writer.lock``. The file is never written, truncated or deleted: a leftover one
      is reused and stays.
    - A lock path that is neither absent nor a regular file (a link, a dangling link, a folder, a FIFO),
      a file with more than one hard link, or a store that is not plain is refused before anything is
      written. The path is judged before it is opened, and again after any wait: the held handle must
      still be the file at the path (``os.path.samestat`` against ``os.lstat``).
    - A busy lock is retried every ``_REPLACE_PAUSE`` seconds; after ``_LOCK_TIMEOUT`` seconds the lock
      is given up and nothing is written.
    - It raises only ``OSError`` (``_LockRefused`` for these refusals).
    """
    pathStore = Path(pathStore)
    pathLock = pathStore / _WRITER_LOCK
    if not (_store_is_plain(pathStore) and _is_plain(pathLock, pathStore)
            and _stat_regular(pathLock) in ('absent', 'regular')):
        raise _LockRefused('the writer lock path is not a plain file')
    fd = os.open(pathLock, os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        held = os.fstat(fd)
        if not (stat.S_ISREG(held.st_mode) and held.st_nlink == 1
                and os.path.samestat(held, os.lstat(pathLock))):
            raise _LockRefused('the writer lock is not a plain regular file')
        if os.name == 'nt':
            import msvcrt

            def acquire():
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        deadline = time.monotonic() + _LOCK_TIMEOUT
        while True:
            try:
                acquire()
                break
            except OSError as error:
                if time.monotonic() >= deadline:
                    raise _LockRefused('the test graph store has a writer lock') from error
                time.sleep(_REPLACE_PAUSE)
        if not (_store_is_plain(pathStore) and _is_plain(pathLock, pathStore)
                and os.path.samestat(held, os.lstat(pathLock))):
            raise _LockRefused('the writer lock path changed while waiting')
        yield
    finally:
        if os.name == 'nt':
            import msvcrt

            try:
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            except OSError:  # the lock was never taken (a refusal before it)
                pass
        os.close(fd)


def _store_blob_references(pathStore, pathBoard, board):
    """Return the blob ids that this graph or any other platform's graph names, or None to decline pruning.

    Promises:
    - Called under the writer lock. ``board`` (this platform's, just written) counts first; then every
      other platform's results file in the store (``graph-*.json``, or ``board-*.json`` where it has no graph file; a stub is skipped) is read by ``_read_json`` and every id in its snapshots counts
      (a format 10 graph has none, so a store whose graphs are all format 10 keeps no blob).
    - ``md-file:`` and ``md-other:`` are stripped: the hex of both counts, though the second names no blob.
    - Other graphs are not passed to ``_valid_board`` (it would drop paths outside this configuration's
      roots, and so ids another platform still needs).
    - None (no pruning) when any other graph is unreadable (``_read_json`` gives None, ``format`` outside
      ``_READ_FORMATS``, over ``_MAX_SNAPSHOTS`` snapshots or ``_MAX_PATHS`` paths, or not a link-free
      file), when there are more than ``_MAX_PLATFORM_BOARDS`` graph files, or when an id is not 40-hex.
    """
    def raw_id(blobId):
        return blobId.partition(':')[2] if blobId.startswith(('md-file:', 'md-other:')) else blobId

    named = {raw_id(blobId) for snapshot in board.get('snapshots', {}).values()
             for blobId in snapshot['paths'].values()}
    platforms = sorted({found.name.partition('-')[2][:-len('.json')]
                        for pattern in ('graph-*.json', 'board-*.json') for found in pathStore.glob(pattern)})
    for index, platform in enumerate(platforms):
        if index >= _MAX_PLATFORM_BOARDS:
            return None
        nameGraph = _results_names(platform)[0]
        if nameGraph == pathBoard.name:
            continue
        pathOther = _results_path(pathStore, platform)
        if pathOther.name == nameGraph and not os.path.lexists(pathOther):
            continue  # only a stub is left for this platform: it names no blob
        other = _read_json(pathOther, _BOARD_LIMIT)
        if not (isinstance(other, dict) and type(other.get('format')) is int and other['format'] in _READ_FORMATS
                and isinstance(other.get('snapshots', {}), dict) and len(other.get('snapshots', {})) <= _MAX_SNAPSHOTS):
            return None
        for snapshot in other.get('snapshots', {}).values():
            if not (isinstance(snapshot, dict) and isinstance(snapshot.get('paths'), dict)
                    and len(snapshot['paths']) <= _MAX_PATHS):
                return None
            for blobId in snapshot['paths'].values():
                if not isinstance(blobId, str) or not _BLOB_ID.fullmatch(raw_id(blobId)):
                    return None
                named.add(raw_id(blobId))
    return named


def write_board(pathStore, pytestHash, change, err=None, *, config, prepare=None, published=None):
    """Re-read the graph, apply ``change`` to what was read, and replace the file.

    A store-wide lock (``_writer_lock``) serializes the fresh graph read, blob writes, graph
    replacement and deletion of old blobs with cooperating graph writers. A busy writer waits up
    to ``_LOCK_TIMEOUT`` seconds, then records nothing and prints why. The lock file is never
    written or deleted. If the graph is not replaced (a refusal, or any exception, ``ValueError`` from
    ``change`` or ``prepare`` included, which reaches the caller after the cleanup) no blob is deleted.
    The new text goes to a temporary file and is
    checked again at replacement. On ``PermissionError`` the replace is retried 5 times,
    0.2 s apart; then the temporary file is deleted and nothing is recorded.
    The result must pass the same shape rules as a read, or it is not written, and it is written as
    ``FORMAT`` (a format-4 or format-5 graph is upgraded, its records kept). A graph file whose
    ``format`` is an integer above ``FORMAT`` is never replaced (it was written by newer tool code).
    After the replace, blobs that no snapshot of this graph or of any other platform's graph names are
    deleted (``_store_blob_references``; only names that match ``[0-9a-f]{40}``, regular files, not
    links). If another graph cannot be read in full, nothing is deleted and one line says so on ``err``. The store folder and
    ``blobs/`` are checked again (``_store_is_plain``) before the temporary file is made,
    before the replace and before the deletion; a failed check means nothing is
    written (or, after the replace, nothing is deleted).

    Parameters
    ----------
    pathStore : pathlib.Path
        The store folder from ``find_store(root, create=True)``.
    pytestHash : str
        SHA-256 of the pytest settings file; stored at the top level as information only.
    change : callable
        Takes the graph and changes it in place, for example through ``merge_run``.
    err : file object, optional
        Receives the message when nothing was recorded; default ``sys.stderr``.

    Returns
    -------
    bool
        True if the graph file was replaced.
    """
    err = sys.stderr if err is None else err
    pathStore = Path(pathStore)
    names = _results_names()
    pathBoard = pathStore / names[0]
    pathTemp = None
    if not _store_is_plain(pathStore):
        print('nothing recorded: the store folder is not plain any more', file=err)
        return False
    try:
        with _writer_lock(pathStore):
            try:
                handleId, nameTemp = tempfile.mkstemp(dir=pathStore, suffix='.tmp')
                pathTemp = Path(nameTemp)
                with os.fdopen(handleId, 'wb') as handle:
                    board = read_board(pathStore, pytestHash, config=config, refuse_newer=True)
                    if change(board) is False:
                        return False
                    board['format'] = FORMAT
                    board['pytestIni'] = pytestHash  # display only: the last settings-file hash a write saw; never compared
                    if not _valid_board(board, config=config):
                        print('nothing recorded: the new graph did not pass its own checks', file=err)
                        return False
                    handle.write(json.dumps(board, sort_keys=True, allow_nan=False).encode('utf-8'))
                if not _store_is_plain(pathStore):
                    print('nothing recorded: the store folder is not plain any more', file=err)
                    return False
                if os.path.isdir(pathBoard):
                    print(f'nothing recorded: a folder is at the graph file name {test_graph._safe(str(pathBoard))}', file=err)
                    return False
                _reject_newer_board(_read_json(_results_path(pathStore, names=names), _BOARD_LIMIT))
                if prepare is not None:
                    prepare()
                for attempt in range(_REPLACE_RETRIES + 1):
                    _reject_newer_board(_read_json(_results_path(pathStore, names=names), _BOARD_LIMIT))
                    try:
                        os.replace(pathTemp, pathBoard)
                        break
                    except PermissionError:
                        if attempt == _REPLACE_RETRIES:
                            print('nothing recorded: the graph file is in use', file=err)
                            return False
                        time.sleep(_REPLACE_PAUSE)
                _write_stub(pathStore)
                if published is not None:
                    published()
                if _store_is_plain(pathStore):
                    try:
                        named = _store_blob_references(pathStore, pathBoard, board)
                        if named is None:
                            print('test graph blobs not pruned: another platform graph could not be read in full',
                                  file=err)
                        else:
                            for pathBlob in (pathStore / 'blobs').iterdir():
                                if (_BLOB_ID.fullmatch(pathBlob.name) and pathBlob.name not in named
                                        and not pathBlob.is_symlink() and not pathBlob.is_junction()
                                        and pathBlob.is_file()):
                                    pathBlob.unlink(missing_ok=True)
                    except OSError:
                        pass
                return True
            finally:
                if _store_is_plain(pathStore) and pathTemp is not None:
                    try:
                        pathTemp.unlink(missing_ok=True)
                    except OSError as error:
                        print(f'test graph store cleanup failed: {type(error).__name__}', file=err)
    except _NewerBoardError as error:
        print(f'nothing recorded: {error}', file=err)
        return False
    except _LockRefused as error:
        print(f'nothing recorded: {test_graph._safe(str(error))}', file=err)
        return False
    except OSError as error:
        print(f'nothing recorded: {type(error).__name__}', file=err)
        return False


def _older_board_note(pathStore, config):
    """Return a hint for an empty graph when the old store folder holds a graph file, else ''. Reads nothing."""
    if config['packagePrefix'] and os.path.lexists(Path(pathStore).parent / _OLD_STORE_NAME / _BOARD_NAME):
        return f' (an older graph is in {_OLD_STORE_NAME}/: the next `run` tries to import it)'
    return ''


def _board_file_reason(pathStore, *, config):
    """Return fixed text saying why the stored graph file reads as an empty graph, or '' if the file is a valid graph.

    The file is read again: it is missing, unreadable, written by newer tool code, or fails a shape rule
    (``_board_refusal``). The text never holds any of the file's content.
    """
    pathBoard = _results_path(pathStore)
    if not os.path.lexists(pathBoard):
        return 'no graph file is stored for this host'
    board = _read_json(pathBoard, _BOARD_LIMIT)
    if board is None:
        return 'the graph file cannot be read (a link, too large, not strict UTF-8 JSON, or a repeated key)'
    version = board.get('format') if isinstance(board, dict) else None
    if type(version) is int and version > FORMAT:
        return f'the graph file was written by newer tool code (format {version}); use that code'
    try:
        reason = _board_refusal(board, config=config)
    except (TypeError, ValueError, RecursionError, MemoryError, OSError):
        return 'the graph file could not be checked'
    return f'the graph file fails a shape rule: {reason}' if reason else ''


def _read_old_board(pathStore, err, *, config):
    """Validate an older package-mode graph without creating a store.

    Called only by ``run`` when the new store holds no graph file. The old folder
    (``promise-board/``, beside this one in the git common directory) is only read, never
    written to, deleted from or replaced: the folder and its ``blobs/`` must be plain (no link, inside
    the common directory); ``board-<platform>.json`` is read by ``_read_json`` and must pass
    ``_valid_board`` with the format 3 rules; each blob a snapshot names for a code path is read by
    ``read_blob`` (name check, 2 MiB cap, the hash of the bytes read). Any failure, a single bad or missing blob included, imports nothing, says so
    on ``err`` and leaves the new store without a graph. The records, fingerprints and misses carry
    over unchanged (every old path is also valid under format 4); the new graph is written by
    ``write_board``, and only if it is still empty when written. The graph is converted to records that carry
    their own keys (``convert_board``), with the old folder's blobs, so nothing is copied into the new store.
    """
    pathOld = Path(pathStore).parent / _OLD_STORE_NAME
    if not config['packagePrefix']:
        if os.path.lexists(pathOld / _BOARD_NAME):
            print('old graph not imported: format 3 requires a package root', file=err)
        return None
    pathCommon = Path(pathStore).parent
    if not (_is_plain(pathOld, pathCommon) and _is_plain(pathOld / 'blobs', pathCommon)):
        print('old graph not imported: the old store folder is not plain', file=err)
        return None
    if not os.path.lexists(pathOld / _BOARD_NAME):
        return None
    old = _read_json(pathOld / _BOARD_NAME, _BOARD_LIMIT)
    try:
        valid = old is not None and _valid_board(old, oldFormat=True, config=config)
    except (TypeError, ValueError, RecursionError, MemoryError):
        valid = False
    if not valid:
        print('old graph not imported: it did not pass the format 3 checks', file=err)
        return None
    if any(read_blob(pathOld / 'blobs', blobId).startswith(b'\0missing ')
           for snapshot in old['snapshots'].values() for path, blobId in snapshot['paths'].items()
           if test_graph._is_code_path(path, config)):
        print('old graph not imported: a blob is missing or does not match its name', file=err)
        return None
    converted = convert_board(old, pathOld / 'blobs', config=config)
    converted['format'] = _OLD_FORMAT  # marks the graph as imported; ``write_board`` writes it as ``FORMAT``
    return converted


def _import_old_board(root, pathStore, pytestHash, out, err, *, config):
    """Import a validated format-3 graph under the shared writer lock."""
    old = _read_old_board(pathStore, err, config=config)
    if old is None:
        return None
    pathMade = find_store(root, create=True)
    if pathMade is None:
        print('old graph not imported: no usable store for this repository', file=err)
        return None
    applied = []

    def change(board):
        if not board['seq']:  # another run may have written a graph meanwhile: never replace it
            board.update(old, format=FORMAT)
            applied.append(True)
    if not write_board(pathMade, pytestHash, change, err, config=config):
        return None
    if applied:
        print(f"imported the format {_OLD_FORMAT} graph of {_OLD_STORE_NAME}/: "
              f"{len(old['files'])} test file(s); that folder was not changed", file=out)
    return read_board(pathMade, pytestHash, config=config)


def classify_file(collected, outcomes):
    """Return the result of one test file's run, as ``merge_run`` takes it (without seconds).

    A run is a pass only if every collected node id has a final outcome, none
    failed or errored, and at least one is a plain pass. ``xfailed`` and
    ``xpassed`` count as skips, like ``skipped``; a node id with no outcome, or
    any other outcome, is a failure. A file whose collected tests all skipped is ``skip``
    (not a pass, not a failure). A file with no collected test is a failure.

    Parameters
    ----------
    collected : list of str
        The node ids collected for the file.
    outcomes : dict
        ``{node id: final outcome}``, one of ``passed``, ``failed``, ``error``,
        ``skipped``, ``xfailed`` or ``xpassed`` (a failure in any phase is
        ``failed`` or ``error``).

    Returns
    -------
    dict
        ``{'outcome': 'pass', 'fail' or 'skip', 'skipped': count}``.
    """
    if not collected:
        return {'outcome': 'fail', 'skipped': 0}
    skipped = 0
    for nodeId in collected:
        final = outcomes.get(nodeId)
        if final in ('skipped', 'xfailed', 'xpassed'):
            skipped += 1
        elif final != 'passed':
            return {'outcome': 'fail', 'skipped': skipped}
    return {'outcome': 'pass' if len(collected) > skipped else 'skip', 'skipped': skipped}


def _is_guarded(raw, config):
    """Return True if a test file's source uses ``pytest.mark.<guard_marker>`` (found by parsing only).

    Always False when the table's ``guard_marker`` is ``""``.
    """
    if not config['guard_marker'] or len(raw) > test_graph._SIZE_LIMIT_BYTES:
        return False
    try:
        tree = ast.parse(test_graph._normalize_newlines(raw))
    except test_graph._OPAQUE_ERRORS:
        return False
    return any(
        isinstance(node, ast.Attribute) and node.attr == config['guard_marker']
        and isinstance(node.value, ast.Attribute) and node.value.attr == 'mark'
        for node in ast.walk(tree)
    )


# Names no skip-mark file may mention anywhere: each can rebind a name the recognizer reads, or change how
# pytest decides skipping. A list cannot close every route (a string patch target, a plugin, a conftest hook);
# the recognizer reads only the file's syntax, and ``certify`` lists every path it leaves out.
_SKIP_MARK_BANNED = frozenset({'globals', 'vars', 'setattr', 'delattr', 'exec', 'eval', 'compile', '__import__',
                               'importlib', '__dict__', '__builtins__', 'builtins'})


def _platform_comparison(condition):
    """Return (module, skip decision) for one literal ``os.name`` or ``sys.platform`` comparison, or None."""
    if not isinstance(condition, ast.Compare) or len(condition.ops) != 1:
        return None
    field, value, op = condition.left, condition.comparators[0], condition.ops[0]
    if (not isinstance(field, ast.Attribute) or not isinstance(field.value, ast.Name)
            or not isinstance(value, ast.Constant) or not isinstance(op, (ast.Eq, ast.NotEq))):
        return None
    module = field.value.id
    if (module, field.attr) == ('os', 'name') and value.value in ('nt', 'posix'):
        same = os.name == value.value
    elif (module, field.attr) == ('sys', 'platform') and value.value in ('win32', 'linux', 'darwin'):
        same = sys.platform == value.value
    else:
        return None
    return module, same == isinstance(op, ast.Eq)


def _plain_platform_imports(source, assignment, modules):
    """Return True when the statements before the mark are a docstring, ``__future__`` and plain imports only,
    each module the comparisons read is imported plainly before the mark, and nothing rebinds those names
    or ``pytestmark``."""
    before = source.body[:source.body.index(assignment)]
    for position, node in enumerate(before):
        if isinstance(node, ast.Import) or (isinstance(node, ast.ImportFrom) and node.module == '__future__'):
            continue
        if position == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            continue
        return False
    plain = {id(node) for node in before if isinstance(node, ast.Import)}
    reserved = modules | {'pytestmark'}
    imported = set()
    for node in ast.walk(source):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                binding = alias.asname or alias.name.split('.')[0]
                if binding == '*':
                    return False
                if binding not in reserved:
                    continue
                if id(node) not in plain or alias.asname is not None or alias.name != binding:
                    return False
                imported.add(binding)
        elif isinstance(node, ast.Name) and node is not assignment.targets[0]:
            if node.id in reserved and not isinstance(node.ctx, ast.Load):
                return False
        elif isinstance(node, (ast.Attribute, ast.Subscript)) and not isinstance(node.ctx, ast.Load):
            base = node.value
            while isinstance(base, (ast.Attribute, ast.Subscript)):
                base = base.value
            if isinstance(base, ast.Name) and base.id in reserved:
                return False
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                               ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name in reserved:
            return False
        elif isinstance(node, ast.MatchMapping) and node.rest in reserved:
            return False
    return imported == modules


def _names_a_banned_routine(source):
    """Return True if the module mentions a name in ``_SKIP_MARK_BANNED``, or any attribute named ``modules``
    or ``__dict__``, anywhere."""
    for node in ast.walk(source):
        if isinstance(node, ast.Name) and node.id in _SKIP_MARK_BANNED:
            return True
        if isinstance(node, ast.Attribute):
            if node.attr in _SKIP_MARK_BANNED:
                return True
            if node.attr == 'modules':  # sys.modules under any alias or base: a module table can rebind pytestmark
                return True
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or '']
            if any(part in _SKIP_MARK_BANNED for name in names for part in name.split('.')):
                return True
    return False


def _excluded_on_platform(raw, companions):
    """Return True only for a whole-module pytest skip that this host's platform decides.

    Promises: bytes whose one module-level ``pytestmark`` is a ``pytest.mark.skipif`` on a literal ``os.name``
    or ``sys.platform`` comparison that is true here, optionally with bare marks in ``companions``, and nothing
    else before it but a docstring, ``__future__`` and plain imports; any other shape, or a name in
    ``_SKIP_MARK_BANNED``, returns False (the file stays listed). Non-bytes input returns False.
    """
    if not isinstance(raw, bytes) or len(raw) > test_graph._SIZE_LIMIT_BYTES \
            or b'pytestmark' not in raw or b'skipif' not in raw:
        return False
    try:
        source = ast.parse(test_graph._normalize_newlines(raw))
    except test_graph._OPAQUE_ERRORS:
        return False
    assignments = [node for node in source.body if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == 'pytestmark']
    if len(assignments) != 1 or _names_a_banned_routine(source):
        return False
    assignment = assignments[0]
    value = assignment.value
    marks = value.elts if isinstance(value, ast.List) else [value]
    modules = {'pytest'}
    excluded = False
    for mark in marks:
        attr = mark.func if isinstance(mark, ast.Call) else mark
        if (not isinstance(attr, ast.Attribute) or not isinstance(attr.value, ast.Attribute)
                or attr.value.attr != 'mark' or not isinstance(attr.value.value, ast.Name)
                or attr.value.value.id != 'pytest'):
            return False
        if attr.attr != 'skipif':
            if isinstance(mark, ast.Call) or attr.attr not in companions:
                return False
            continue
        if (not isinstance(mark, ast.Call) or len(mark.args) != 1 or len(mark.keywords) != 1
                or mark.keywords[0].arg != 'reason' or not isinstance(mark.keywords[0].value, ast.Constant)
                or not isinstance(mark.keywords[0].value.value, str)):
            return False
        check = _platform_comparison(mark.args[0])
        if check is None:
            return False
        module, skip = check
        modules.add(module)
        excluded |= skip
    return excluded and _plain_platform_imports(source, assignment, modules)


def _platform_companions(config):
    """Return verified bare executable marks, or None if the pytest settings leave skipping uncertain."""
    if config['skip_plugin'] in ('skipping', 'pytest_skipping'):
        return None
    if config['root'] is None:  # a source-only caller has no registered companion marks
        return frozenset()
    try:
        settings = _pytest_settings(Path(config['root']) / config['pytest_config'])
        args = _setting_args(settings, 'addopts')
        if any('no:skipping' in arg or 'no:pytest_skipping' in arg
               or arg.startswith(('-o', '--override-ini')) for arg in args):
            return None
        markers = settings.get('markers', '')
        lines = markers.splitlines() if isinstance(markers, str) else markers
        if not isinstance(lines, list) or any(not isinstance(line, str) for line in lines):
            return None
    except (AttributeError, TypeError, ValueError, RecursionError, MemoryError):
        return None
    registered = {line.split(':', 1)[0].split('(', 1)[0].strip() for line in lines}
    builtins = {'parametrize', 'usefixtures', 'filterwarnings', 'skip', 'skipif', 'xfail', 'tryfirst', 'trylast'}
    return {mark for program in config['programs'] if (mark := program.get('marker', '')) in registered
            and mark not in builtins and not mark.startswith('_')}


def _applicable_paths(tree, *, config):
    """Return the listed test paths this host's skip marks do not leave out, from the tree's bytes only.

    ``tree`` is ``{path: bytes}``. When skipping cannot be verified (None companions), nothing is left out.
    """
    companions = _platform_companions(config)
    return {path for path, raw in tree.items()
            if _is_listed(path, config=config)
            and (companions is None or config.get('plugins') and test_graph.test_plugin(path, config) != 'pytest'
                 or not _excluded_on_platform(raw, companions))}


def _with_skip_mark_leftout(tree, config):
    """Return ``config`` with ``ordinaryLeftOut``: the listed test files this host's skip marks leave out.

    Set only when no roster decides (``ordinaryPlatform`` is None); a roster run returns ``config`` unchanged.
    Computed from the ``tree`` bytes the caller has just read. Release paths never call it.
    """
    if config.get('ordinaryPlatform') is not None:
        return config
    applicable = _applicable_paths(tree, config=config)
    leftOut = frozenset(path for path in tree if _is_listed(path, config=config) and path not in applicable)
    return dict(config, ordinaryLeftOut=leftOut)


def _is_listed(path, *, config):
    """Return True for a path of the worktree listing that a graph command may name.

    A test file, printable, with no ``::`` and not under the table's skip folder (those tests are
    outside the graph: never listed, run or shown). The one predicate for ``status``, the canary parts and the paths handed to pytest.
    """
    skipped = config['skip_folder'] and config['testsPrefix'] + config['skip_folder'] + '/'
    return (test_graph._is_test_file(path, config) and '::' not in path and path.isprintable()
            and not (skipped and path.startswith(skipped)))


def _newest_commit(board):
    """Return the commit of the record with the highest ``seq`` that knows its commit, or '' if none does."""
    records = [record for entry in board['files'].values() for rows in entry.values() for record in rows
               if record['commit']]
    return max(records, key=lambda record: record['seq'])['commit'] if records else ''


def board_report(board, tree, ids, *, config, cache=None):
    """Return each test file's state in the working tree, and the unguarded list.

    The files are the ones in ``tree`` (never keys of the store). A record is "live" when its result key
    equals the key ``test_graph.result_keys`` makes for the test file from today's tree. A file is green
    when its best live record, the live pass or skip with the highest ``seq``, is a pass and
    no live fail record has a higher ``seq``; a pass for other content stays valid when a pass
    or failure for different content is recorded. It is ``skipped`` when that best record is a
    skip (every collected test skipped: not green, not failed, and not rerun at this content). It
    is failed when a live fail record has a higher ``seq`` than every live pass or skip.
    Otherwise it is stale (no pass yet, or every pass is for a key that differs). A green
    file with skips keeps its count. A green or skipped file with the guard marker shows a flag if unguarded
    package changes lie between the commit its record ran at and the tree (display only).

    The keys of today's tree are made once. The selector runs once per commit a flag or the unguarded list needs.

    Parameters
    ----------
    board : dict
        A graph from ``read_board``.
    tree, ids : dict
        From ``test_graph.read_worktree``.

    Returns
    -------
    dict
        ``files``: ``{path: {'state', 'reason', 'skipped', 'seconds', 'worktree', 'flag',
        'record'}}`` with ``state`` one of ``green``, ``skipped``, ``stale``, ``failed``, and
        ``record`` the live record that makes the file so (a pass, a skip or a failure; else None);
        ``unguarded``: the ``(path, name)`` pairs the changes since the newest recorded commit leave unguarded;
        ``keys``: ``{test path: key}`` of today's tree; ``since``: callable giving the selector's answer for
        the changes since a commit, or None when that commit cannot be read.

    ``cache`` (a dict, optional) keeps these answers across calls with the same ``tree`` and ``ids``.
    """
    cache = {} if cache is None else cache

    def today():
        if 'keys' not in cache:
            cache['keys'] = test_graph.result_keys(tree, ids, config)
        return cache['keys']

    def since(commit):
        if ('since', commit) not in cache:
            old = test_graph.read_revision(config['root'], commit, config) if commit else None
            cache['since', commit] = None if old is None else test_graph.select_tests(old[0], tree, config)
        return cache['since', commit]

    keys = today()
    files = {}
    for path in sorted(path for path in tree if _is_listed(path, config=config)):
        entry = board['files'].get(path, {})
        current = keys.get(path)
        goods = [(record, kind) for kind in ('pass', 'skip') for record in entry.get(kind, [])]
        state = _certify_core().green(
            board, path,
            lambda record, kind: current is not None and not test_graph.key_mismatch(record['key'], current))
        best = ((state['record'], state['state'] == 'green' and 'pass' or 'skip')
                if state['record'] is not None and state['state'] in ('green', 'skipped') else None)
        failed = state['record'] if state['state'] == 'failed' else None
        info = {
            'state': 'green', 'reason': '', 'skipped': 0, 'seconds': 0.0, 'worktree': '', 'flag': False,
            'record': None}
        if failed is not None:
            info.update(
                state='failed', reason='failed', seconds=failed['seconds'], worktree=failed['worktree'],
                record=failed)
        elif not goods:
            info.update(state='stale', reason='no pass yet')
        elif best is None:
            newest = max(goods, key=lambda item: item[0]['seq'])[0]
            differs = test_graph.key_mismatch(newest['key'], current) if current is not None else [f'test:{path}']
            own = f'test:{path}' in differs or f'guards:{path}' in differs
            unresolved = [name[len('guard:'):] for name in differs
                          if name.startswith('guard:') and current is not None and current.get(name) == 'unresolved']
            info.update(state='stale', reason='own file edited' if own else (
                'guard names no single definition: ' + ', '.join(unresolved) + ' (see `test_graph.py lookup`)'
                if unresolved else 'guarded definition changed'))
        else:
            record, kind = best
            moved = since(record['commit']) if _is_guarded(tree[path], config) else None
            info.update(
                state='green' if kind == 'pass' else 'skipped',
                skipped=record['skipped'], seconds=record['seconds'], worktree=record['worktree'],
                record=record,
                flag=moved is not None and any(
                    (unguarded[0].startswith(config['packagePrefix']) if config['packagePrefix']
                     else test_graph._kind(unguarded[0], config) == 'code')
                    for unguarded in moved['unguarded']))
        files[path] = info
    newest = since(_newest_commit(board))
    return {'files': files, 'unguarded': newest['unguarded'] if newest is not None else [],
            'keys': keys, 'since': since}


def _print_unguarded(unguarded, out):
    """Print the unguarded list (changed definitions no test guards); every string goes through ``_safe``."""
    if unguarded:
        print('unguarded changes (no test guards them):', file=out)
        for path, name in unguarded:
            print(f'  {test_graph._safe(path)} {test_graph._safe(name)}'.rstrip(), file=out)


def find_misses(report, tree, ids, results, worktreeName, *, config):
    """Return a record for each file that ``report`` showed green and ``results`` now shows failed.

    ``report`` is the ``board_report`` made before the run started anything, so the files are the ones
    the graph really called green. For each, ``select_tests(the commit its live pass ran at, tree)`` gives
    the changed definitions since that pass (the file was not selected, so one of them is the missing
    link); a definition no test guards is flagged. A pass whose commit is unknown or unreadable lists none.
    Every string is made printable and capped here, so the record passes ``_valid_board``; a list over 50
    keeps the first 50 and counts the rest in ``more``. The result is display data: nothing in it is ever
    opened or handed to pytest.

    Returns
    -------
    list of dict
        ``path``, ``commit``, ``worktree``, ``changed`` (``[path, name, unguarded]``
        items) and ``more``; ``merge_run`` adds ``seq``.
    """
    found = []
    for path in sorted(results):
        info = report['files'].get(path)
        if results[path]['outcome'] != 'fail' or info is None or info['state'] != 'green':
            continue
        commit = info['record']['commit']
        moved = report['since'](commit) or {'changed': [], 'unguarded': []}
        rows = {(path, qualName.removesuffix(test_graph._PROMISE_SUFFIX)): False
                for path, qualName, _status in moved['changed']}
        for pair in moved['unguarded']:
            rows[tuple(pair)] = True
        shown = [[test_graph._safe(item[0])[:400], test_graph._safe(item[1])[:200], flag]
                 for item, flag in rows.items()]
        found.append({
            'path': path, 'commit': commit, 'worktree': worktreeName,
            'changed': shown[:_MAX_MISS_DEFS], 'more': max(0, len(shown) - _MAX_MISS_DEFS)})
    return found


def _print_misses(misses, out):
    """Print one block per miss; every string goes through ``_safe``. A miss from ``run`` has no ``seq`` yet."""
    for miss in misses:
        where = (f"run {miss['seq']}, " if 'seq' in miss else '') + f"worktree {test_graph._safe(miss['worktree'])}"
        print(f"miss: {test_graph._safe(miss['path'])} was green, failed ({where})", file=out)
        count = len(miss['changed']) + miss['more']
        print(f"  changed since its pass ({count}); * marks a change no test guards:", file=out)
        for path, name, unguarded in miss['changed']:
            print(f"    {'*' if unguarded else ' '} {test_graph._safe(path)} {test_graph._safe(name)}".rstrip(),
                  file=out)
        if miss['more']:
            print(f"    ... and {miss['more']} more", file=out)


def render_board(report, out, codeLabel='package'):
    """Print the report as plain text by folder; every stored or read string goes through ``_safe``.

    Per folder: the counts of green, stale, failed and skipped files, then each file
    that is not plainly green (with its reason, the recording worktree and
    seconds for a failure, the skip count, or the unguarded flag); then the
    unguarded list.
    """
    folders = {}
    for path in report['files']:
        folders.setdefault(path.rsplit('/', 1)[0], []).append(path)
    for folder in sorted(folders):
        states = [report['files'][path]['state'] for path in folders[folder]]
        print(
            f"{test_graph._safe(folder)}/  green {states.count('green')}  "
            f"stale {states.count('stale')}  failed {states.count('failed')}  "
            f"skipped {states.count('skipped')}", file=out)
        for path in folders[folder]:
            info = report['files'][path]
            name = test_graph._safe(path.rsplit('/', 1)[-1])
            if info['state'] == 'failed':
                print(
                    f"  {name}: failed (recorded by {test_graph._safe(info['worktree'])}, "
                    f"{test_graph._safe(format(info['seconds'], '.1f'))} s)", file=out)
            elif info['state'] == 'stale':
                print(f"  {name}: stale ({info['reason']})", file=out)
            elif info['state'] == 'skipped':
                print(f"  {name}: " + (f"skipped (all {info['skipped']} tests skipped)" if info['skipped']
                                    else 'skipped (the file skipped itself at import)')
                      + (f', with unguarded {codeLabel} changes since then' if info['flag'] else ''), file=out)
            elif info['flag']:
                print(f'  {name}: green, but unguarded {codeLabel} changes since its pass', file=out)
            elif info['skipped']:
                print(f"  {name}: green, {info['skipped']} skipped", file=out)
    _print_unguarded(report['unguarded'], out)


def pytest_hash(root, *, config):
    """Return the SHA-256 of the table's ``pytest_config`` file in ``root`` (of nothing, if it is absent or unreadable).

    When the file is named exactly ``pyproject.toml`` the hash covers the parsed ``tool.pytest`` table whole
    (it holds ``ini_options`` when present), as sorted JSON; so ``[project]`` edits change ``deps``,
    ``[tool.pytest]`` edits change this hash, and other sections change nothing. Otherwise it hashes the file bytes.
    """
    try:
        if config['pytest_config'] == 'pyproject.toml':
            raw = _read_capped(Path(root) / 'pyproject.toml')
            if not isinstance(raw, bytes):
                return hashlib.sha256(b'').hexdigest()
            tool = tomllib.loads(raw.decode('utf-8')).get('tool')
            table = tool.get('pytest') if isinstance(tool, dict) else None
            return hashlib.sha256(json.dumps(table, sort_keys=True, default=str).encode('utf-8')).hexdigest()
        return hashlib.sha256((Path(root) / config['pytest_config']).read_bytes()).hexdigest()
    except (OSError, ValueError, RecursionError, MemoryError):
        return hashlib.sha256(b'').hexdigest()


_ENV_LINE = re.compile(r'\s*-\s*([A-Za-z0-9_.\-]+)')
_CHUNK = 1024 * 1024
_PARSE_LIMIT = 1024 * 1024


def _stat_regular(pathFile):
    """Return ``'absent'`` if nothing is there, ``'regular'`` for a regular file, else ``'bad'``.

    ``os.stat`` follows links, so the file that would be read is the one judged. A file that is not
    regular (a FIFO, a folder) is never opened.
    """
    try:
        info = os.stat(pathFile)
    except (FileNotFoundError, NotADirectoryError):
        return 'absent'
    except OSError:
        return 'bad'
    return 'regular' if stat.S_ISREG(info.st_mode) else 'bad'


def _hash_file(pathFile):
    """Return the SHA-256 of a regular file, ``'absent'`` if nothing is there, else ``'unreadable'``.

    A file that is not regular (a FIFO, a folder) is never opened and gives ``'unreadable'``.
    Nothing is executed.
    """
    kind = _stat_regular(pathFile)
    if kind != 'regular':
        return 'absent' if kind == 'absent' else 'unreadable'
    digest = hashlib.sha256()
    try:
        with open(pathFile, 'rb') as handle:
            for chunk in iter(lambda: handle.read(_CHUNK), b''):
                digest.update(chunk)
    except OSError:
        return 'unreadable'
    return digest.hexdigest()


def _read_capped(pathFile):
    """Return a regular file's bytes (at most 1 MiB), ``'absent'``, or None if it is not plain data."""
    kind = _stat_regular(pathFile)
    if kind != 'regular':
        return 'absent' if kind == 'absent' else None
    try:
        with open(pathFile, 'rb') as handle:
            data = handle.read(_PARSE_LIMIT + 1)
    except OSError:
        return None
    return None if len(data) > _PARSE_LIMIT else data


def _tooling_line(line, config):
    """Return True for an environment.yml line that names a package of ``deps_skip_packages``.

    An entry ending in ``*`` is a prefix; names compare in lower case with ``_`` read as ``-``.
    """
    match = _ENV_LINE.match(line)
    if not match:
        return False
    name = match.group(1).lower().replace('_', '-')
    for entry in config['deps_skip_packages']:
        entry = entry.lower().replace('_', '-')
        if name.startswith(entry[:-1]) if entry.endswith('*') else name == entry:
            return True
    return False


def _deps_part(root, config):
    """Return the dependency part of the fingerprint: pyproject and environment.yml, or a fixed value."""
    raw = _read_capped(Path(root) / 'pyproject.toml')
    if raw == 'absent':
        pyproject = 'absent'
    elif raw is None:
        pyproject = 'unparseable'
    else:
        try:
            section = tomllib.loads(raw.decode('utf-8')).get('project')
            if not isinstance(section, dict):
                section = {}
            extras = section.get('optional-dependencies', {})
            pyproject = {
                'dependencies': section.get('dependencies', []),
                'extras': {k: v for k, v in extras.items() if k not in config['deps_skip_extras']}
                if isinstance(extras, dict) else 'unparseable',
            }
        except (UnicodeError, ValueError, RecursionError, AttributeError):
            pyproject = 'unparseable'
    raw = _read_capped(Path(root) / 'environment.yml')
    if raw == 'absent':
        conda = 'absent'
    elif raw is None:
        conda = 'unparseable'
    else:
        try:
            conda = [line for line in raw.decode('utf-8').splitlines() if not _tooling_line(line, config)]
        except UnicodeError:
            conda = 'unparseable'
    text = json.dumps([pyproject, conda], sort_keys=True, default=str)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def environment_fingerprint(root, *, config):
    """Return the environment fingerprint of the worktree at ``root``: ``deps``, ``python``, ``programs``.

    ``deps`` hashes the ``[project]`` dependencies and every extra but those of ``deps_skip_extras`` from
    pyproject.toml (``tomllib``, 1 MiB cap), and the environment.yml lines that do not name a package of
    ``deps_skip_packages``; a file that cannot be parsed gives a fixed value.
    ``python`` is major.minor. ``programs`` (JSON text) holds one digest per table program over
    every existing candidate in the root (Windows only), each absolute PATH entry and each of the table's
    ``program_folders`` under the home folder, each with its PATHEXT extensions on Windows, plus one per
    ``home_files`` entry (keyed by its file name).
    ``config`` is ``test_graph.settings_hash`` of the validated table: an edit of a key that can change a
    test's result runs the canary; the clerical keys (what the selector reads, which files a canary runs) do not.
    ``pytestIni`` is the hash of the table's ``pytest_config`` file (``pytest_hash``: the hash of nothing when it is
    absent or unreadable): an edit to it changes the fingerprint and so runs the canary, instead of
    emptying the graph. Nothing is executed, asked for a version or cached.
    """
    pathext = os.environ.get('PATHEXT', '') if os.name == 'nt' else ''
    extensions = [''] + [ext for ext in pathext.split(';') if ext]
    folders = [('root', Path(root))] if os.name == 'nt' else []
    folders += [(entry, Path(entry)) for entry in os.environ.get('PATH', '').split(os.pathsep)
                if entry and os.path.isabs(entry)]
    folders += [('~/' + folder, Path.home().joinpath(*folder.split('/'))) for folder in config['program_folders']]
    programs = {}
    for name in (program['name'] for program in config['programs']):
        digest = hashlib.sha256()
        for label, folder in folders:
            for ext in extensions:
                value = _hash_file(folder / (name + ext))
                if value != 'absent':
                    digest.update(json.dumps([label, name + ext, value]).encode('utf-8'))
        programs[name] = digest.hexdigest()
    for entry in config['home_files']:
        programs[entry.rsplit('/', 1)[-1]] = _hash_file(Path.home().joinpath(*entry.split('/')))
    for backend in config.get('runPlugins', ()):
        if backend != 'pytest':
            runner = _native_plugin(backend)
            programs[_runner_identity_key(backend)] = _binding(runner.runtime_identity(root, config=config))
    if config.get('runPlugins') and not _uses_pytest(config):
        programs[_NATIVE_ONLY_FINGERPRINT] = '1'
    return {
        'deps': _deps_part(root, config),
        'python': f'{sys.version_info.major}.{sys.version_info.minor}',
        'programs': json.dumps(programs, sort_keys=True),
        'pytestIni': pytest_hash(root, config=config),
        'config': config['settingsHash'],
    }


def _mark_expr(config, marker=None):
    """Return the ``-m`` text of a graph start: the general one, or the one for a program ``marker``.

    The general text is ``not <skip_marker>``, or ``''`` when the skip marker is off; a program part is
    ``<marker> and not <skip_marker>``, or ``<marker>`` when it is off. Built only from the validated table.
    """
    skip = config['skip_marker']
    if marker is None:
        return f'not {skip}' if skip else ''
    return f'{marker} and not {skip}' if skip else marker


def canary_parts(accepted, current, tree, *, config):
    """Return the canary parts for ``current`` against the newest accepted fingerprint.

    Each part is ``(markExpr, wanted)``: the ``-m`` text and the set of test paths in ``tree``.
    Part G (the general ``-m`` text over the files of ``canary_folders``) when ``deps``, ``python`` or ``pytestIni`` changed,
    when a changed program has no marker or no test file names its marker, when a home file
    changed, and when the stored ``programs`` cannot be read. A changed program with a marker gets
    ``'<marker> and not <skip_marker>'`` over the test files whose source names the marker. A marked
    part that collects nothing at run time (status 5) is replaced by part G in ``run_command``.
    """
    partG = [(_mark_expr(config), _general_files(tree, config=config))]
    if (accepted['deps'] != current['deps'] or accepted['python'] != current['python']
            or accepted.get('pytestIni') != current.get('pytestIni')
            or accepted.get('config') != current.get('config')):  # a missing field never matches
        return partG
    try:
        old, new = json.loads(accepted['programs']), json.loads(current['programs'])
    except ValueError:
        return partG
    if not (isinstance(old, dict) and isinstance(new, dict)):
        return partG
    parts = []
    general = any(old.get(key) != new.get(key) for key in (entry.rsplit('/', 1)[-1] for entry in config['home_files']))
    testFiles = {path for path in tree
                 if _is_listed(path, config=config) and _is_pytest_canary((path,), config)}
    for name, marker in ((program['name'], program.get('marker')) for program in config['programs']):
        if old.get(name) == new.get(name):
            continue
        named = {
            path for path in testFiles if marker is not None and marker.encode('ascii') in tree[path]}
        if named:
            parts.append((_mark_expr(config, marker), named))
        else:
            general = True
    return parts + partG if general else parts


def _general_files(tree, *, config):
    """Return the part G files: the test files of the listing under the table's ``canary_folders``."""
    folders = tuple(config['testsPrefix'] + folder + '/' for folder in config['canary_folders'])
    return {path for path in tree if _is_listed(path, config=config) and path.startswith(folders)
            and _is_pytest_canary((path,), config)}


def _is_pytest_canary(paths, config):
    """Identify the pytest fallback by its owner, even when native canaries share its mark."""
    return not config.get('plugins') or all(test_graph.test_plugin(path, config) == 'pytest' for path in paths)


def _python_canaries(board, fingerprint, tree, *, config):
    """Return the canary parts a plain run passes before its normal selection.

    With no accepted environment on the graph, the plan is part G (a changed dependency entry).
    Otherwise it is ``canary_parts`` against the newest accepted environment (highest stamp).
    """
    if not board['fingerprints']:
        return [(_mark_expr(config), _general_files(tree, config=config))]
    newest = max(board['fingerprints'], key=lambda entry: entry['seq'])
    return canary_parts(newest, fingerprint, tree, config=config) or [(_mark_expr(config), _general_files(tree, config=config))]


def _runner_identity_key(backend):
    return '@runner:' + backend  # outside the configured program and home-file namespaces


_NATIVE_ONLY_FINGERPRINT = '@runner:no-pytest'


def _fingerprint_programs(fingerprint):
    try:
        programs = json.loads(fingerprint.get('programs', ''))
    except (TypeError, ValueError):
        return {}
    return programs if isinstance(programs, dict) else {}


def _environment_scope(fingerprint, backends):
    """Leave out runtime identities for plugins outside this invocation's scope."""
    value = fingerprint.get('programs', '')
    if '@runner:' not in value:
        return fingerprint
    programs = _fingerprint_programs(fingerprint)
    kept = {key: identity for key, identity in programs.items()
            if not key.startswith('@runner:') or key.removeprefix('@runner:') in backends}
    if kept == programs:
        return fingerprint
    return {**fingerprint, 'programs': json.dumps(kept, sort_keys=True)}


def _canary_plan(board, fingerprint, tree, *, config):
    active = config.get('runPlugins')
    if active is None:
        return _python_canaries(board, fingerprint, tree, config=config)
    parts = []
    if 'pytest' in active:
        python = _environment_scope(fingerprint, ())
        if not _is_admitted(board, python):
            accepted = [_environment_scope(entry, ()) for entry in board['fingerprints']
                        if _NATIVE_ONLY_FINGERPRINT not in _fingerprint_programs(entry)]
            parts += _python_canaries({'fingerprints': accepted}, python, tree, config=config)
    for backend in active:
        if backend != 'pytest' and not _is_admitted(board, _environment_scope(fingerprint, (backend,)),
                                                    pytest=False):
            parts.append((_mark_expr(config), set(config['plugins'][backend]['canaries'])))
    return parts


def _stamp_environment(board, fingerprint):
    """Accept this environment, or refresh its stamp, at the graph's current ``seq``.

    An accepted environment that is matched again keeps its place and takes the new stamp. Past
    ``_MAX_FINGERPRINTS`` the entry with the lowest stamp (the least recently used) is evicted.
    """
    entries = board['fingerprints']
    for entry in entries:
        if {key: entry.get(key) for key in _ENVIRONMENT_KEYS} == fingerprint:
            entry['seq'] = board['seq']
            break
    else:
        entries.append({**fingerprint, 'seq': board['seq']})
    while len(entries) > _MAX_FINGERPRINTS:
        victim = min(range(len(entries)), key=lambda index: (entries[index]['seq'], index))
        del entries[victim]


def environment_gate(board, full, err, *, explicit=False):
    """Return 3 for a plain run on an empty graph (refused, nothing started), else None.

    ``--full`` and an explicit file selection can start an empty graph. The environment itself is
    handled in ``run_command``: an unaccepted environment gets its canary before a plain run, and
    ``--full`` accepts it when its results are recorded.
    """
    if not (full or explicit or board['seq']):
        print('refused: the graph is empty; start it with `run --files PATH ...`', file=err)
        return 3
    return None


def _test_paths(root, tree, wanted=None, *, config):
    """Return the test files that may reach pytest: the listing in ``tree``, filtered.

    The list is built by going through ``tree`` (the current worktree listing)
    and never through the store. A path is kept only if it is a test file, has no
    ``::``, is printable, has no empty, ``.`` or ``..`` part, is in ``wanted``
    (when given), and, checked now, is a regular file under ``root`` whose own
    path and parent folders are neither a symlink nor a junction.
    """
    paths = []
    for path in sorted(tree):
        if not _is_listed(path, config=config):
            continue
        parts = path.split('/')
        if any(part in ('', '.', '..') for part in parts) or (wanted is not None and path not in wanted):
            continue
        pathCurrent = Path(root)
        plain = True
        for part in parts:
            pathCurrent = pathCurrent / part
            if pathCurrent.is_symlink() or pathCurrent.is_junction():
                plain = False
                break
        if plain and pathCurrent.is_file():
            paths.append(path)
    return paths


def _tracked_tests(root, config):
    """Read regular, unconflicted test paths from the index without opening them."""
    listed = test_graph._run_git(root, ['ls-files', '--stage', '-z', '--', config['testsPrefix']])
    if listed.returncode:
        raise ValueError('the tracked test listing is unavailable')
    paths = set()
    for entry in listed.stdout.split(b'\0'):
        header, separator, path = entry.partition(b'\t')
        mode = header.partition(b' ')[0]
        stage = header.rpartition(b' ')[2]
        if separator and mode in (b'100644', b'100755') and stage == b'0':
            paths.add(os.fsdecode(path))
    return paths


def _load_results(pathResults):
    """Return the parsed results file of the plugin, or None if it is missing or not well formed.

    Read by ``_read_json`` (at most 64 MiB), then every string must encode to UTF-8 and the shape is
    checked. A missing or empty file is never a result.
    """
    return _valid_results(_read_json(pathResults, _RESULTS_LIMIT))


def _valid_results(data):
    """Return ``data`` if it has the plugin's results shape, else None."""
    try:
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, str):
                item.encode('utf-8')
            elif isinstance(item, dict):
                stack.extend(item.keys())
                stack.extend(item.values())
            elif isinstance(item, list):
                stack.extend(item)
        if not (isinstance(data, dict)
                and set(data) - {'certificate'} - _CODE_RESULT_KEYS - _ENVIRONMENT_RESULT_KEYS == _RESULT_KEYS
                and all(not set(data) & keys or keys <= set(data)
                        for keys in (_CODE_RESULT_KEYS, _ENVIRONMENT_RESULT_KEYS))
                and ('certificate' not in data or isinstance(data['certificate'], dict))
                and isinstance(data['plugin'], str)
                and (data['packageFile'] is None or isinstance(data['packageFile'], str))
                and isinstance(data['workerFiles'], list)
                and all(item is None or isinstance(item, str) for item in data['workerFiles'])
                and _is_count(data['workersMissing'])
                and isinstance(data['workerCollections'], dict)
                and all(isinstance(items, list) and all(isinstance(i, str) for i in items)
                        for items in data['workerCollections'].values())
                and isinstance(data['workerPlugins'], dict)
                and all(isinstance(origin, str) for origin in data['workerPlugins'].values())
                and (data['distribution'] is None or isinstance(data['distribution'], str))
                and isinstance(data['options'], dict) and set(data['options']) == set(_RESULT_OPTIONS)
                and all(isinstance(data[key], list) and all(isinstance(i, str) for i in data[key])
                        for key in ('collected', 'collectErrors', 'collectSkips'))
                and isinstance(data['outcomes'], dict)
                and all(isinstance(k, str) and isinstance(v, str) for k, v in data['outcomes'].items())
                and isinstance(data['seconds'], dict)
                and all(isinstance(k, str) and isinstance(v, (int, float)) and not isinstance(v, bool)
                        and math.isfinite(v) and v >= 0 for k, v in data['seconds'].items())):
            return None
        return data
    except (ValueError, RecursionError, MemoryError, UnicodeError, TypeError):
        return None


def _plugin_module(config):
    """Return the dotted module name of the plugin: the tool's folder from the root, then the plugin's own name.

    Every part must be a plain module name (the table's own name pattern); a tool folder with a hyphen, a space
    or a leading digit is a ``ValueError``, so no odd folder name reaches the ``-p`` argument.
    """
    parts = [*(config['toolFolder'].split('/') if config['toolFolder'] else []), _PLUGIN_NAME]
    if not all(re.fullmatch(test_graph._NAME, part) for part in parts):
        raise ValueError(f"the tool folder {test_graph._safe(config['toolFolder'])[:60]!r} is not a dotted module path")
    return '.'.join(parts)


def launch_pytest(argv, *, cwd, env, watch=None, **options):
    """Launch the fixed Python/pytest entry point with the caller's bound inputs.

    With ``watch``, call it every ``_PROGRESS_PAUSE`` seconds while pytest runs and once after it exits.
    An exception (an interrupt included) stops pytest before it propagates.
    """
    prefixes = ([sys.executable, '-m', 'pytest'], [sys.executable, '-B', '-m', 'pytest'])
    if not any(argv[:len(prefix)] == prefix for prefix in prefixes) or 'shell' in options:
        raise ValueError('the launch needs the active interpreter and pytest module')
    _RUN_TOTALS['launched'] = True
    if watch is None:
        return subprocess.run(argv, cwd=cwd, env=env, **options)
    options.pop('check', None)
    with subprocess.Popen(argv, cwd=cwd, env=env, **options) as process:
        try:
            while True:
                try:
                    process.wait(timeout=_PROGRESS_PAUSE)
                    break
                except subprocess.TimeoutExpired:
                    watch()
        except BaseException:
            process.kill()
            raise
    watch()
    return subprocess.CompletedProcess(argv, process.returncode)


def start_pytest(root, paths, workers=None, markExpr=None, *, config, certificate=False, collect_only=False,
                 initial=False, shuffle_seed=None, approved_scope=False, progress=None):
    """Start pytest once on ``paths`` and return ``(exit status, parsed results or None)``.

    The only place that starts pytest. The argument list is fixed: ``sys.executable -m pytest``
    with ``-c <root>/<pytest_config>``, ``--rootdir``, ``--confcutdir <root>/<tests root>``,
    ``-p no:<skip_plugin>`` (when the table names one), the plugin (the tool's folder as a dotted module
    name), a results file in a new temporary folder, the package or code roots' import names,
    the ``-m`` text (always passed, ``''`` included, so it
    overrides any ``-m`` in the pytest settings), ``-n N`` if asked, then
    ``--`` and the paths. No shell; ``cwd`` is the root. The child environment is this one
    minus ``PYTEST_ADDOPTS`` and ``PYTEST_PLUGINS``, with ``PYTHONPATH`` the root followed by
    any inherited value. Callers must build ``paths`` with ``_test_paths``.
    Ordinary approval is derived from the checked batch and bound to the
    child's file arguments. With ``progress`` (ordinary runs only), the plug-in also writes
    per-file progress to a folder beside the results file and ``progress(folder)`` is called
    while pytest runs (``launch_pytest``).

    Parameters
    ----------
    root : pathlib.Path
        The worktree root.
    paths : list of str
        Test files, relative to ``root`` with ``/``.
    workers : int, optional
        ``-n`` value, an integer from 1 to 64.

    Returns
    -------
    tuple
        pytest's exit status and the results file (see ``_load_results``).
    """
    root = Path(root)
    if workers is not None and not (isinstance(workers, int) and not isinstance(workers, bool)
                                    and 1 <= workers <= 64):
        raise ValueError('-n must be an integer from 1 to 64')
    if shuffle_seed is not None and (
            not certificate or collect_only or type(shuffle_seed) is not int or not 0 <= shuffle_seed < _MAX_SEED):
        raise ValueError('shuffling requires a bounded seed and a serial release execution')
    allowed = {_mark_expr(config), *(_mark_expr(config, program['marker']) for program in config['programs']
                                      if 'marker' in program)}
    markExpr = _mark_expr(config) if markExpr is None else markExpr
    if markExpr not in allowed:
        raise ValueError('-m text is not one the table allows')
    managed = os.environ.get('CAIRN_VM_GRAPH_TEMP') if not certificate else None
    if managed is not None:
        folder = Path(managed)
        if (not folder.is_absolute() or not folder.is_dir() or folder.resolve() != folder
                or folder.is_symlink() or folder.is_junction()):
            raise ValueError('managed VM pytest requires a regular invocation folder')
        inherited = shlex.split(os.environ.get('PYTEST_ADDOPTS', ''))
        configured = _setting_args(_pytest_settings(root / config['pytest_config']), 'addopts')
        if any(arg == '--basetemp' or arg.startswith('--basetemp=') for arg in inherited + configured):
            raise ValueError('managed VM pytest requires its single private temporary base')
    pathTemp = Path(tempfile.mkdtemp(prefix='test-graph-', dir=managed))
    pathResults = pathTemp / 'results.json'
    originArgs = (['--graph-package', config['packageName']] if config['packagePrefix'] else [
        arg for name in config['codeRootNames'] for arg in ('--graph-code-root', name)])
    args = [
        sys.executable, '-m', 'pytest', '-c', str(root / config['pytest_config']), '--rootdir', str(root),
        '--confcutdir', str(root.joinpath(*config['testsPrefix'].split('/')[:-1])),
        *(['-p', 'no:' + config['skip_plugin']] if config['skip_plugin'] else []), '-p', _plugin_module(config),
        '--graph-results', str(pathResults), '--graph-workers', str(workers or 0), *originArgs, '-m', markExpr,
    ]
    if workers is not None:
        args += ['-n', str(workers), '--dist=load']
    if certificate:
        if workers is not None:
            raise ValueError('release receipt collection requires serial execution')
        args.insert(1, '-B')
        # Set this only for the top-level pytest; nested release checks own their settings.
        args += ['--graph-certification', '--disable-plugin-autoload', '-p', 'no:cacheprovider']
        if collect_only:
            args.append('--collect-only')
    if not certificate:
        args += [arg for name in config.get('watched_distributions', ())
                 for arg in ('--graph-watched-distribution', name)]
    if managed is not None:
        args += ['--basetemp', str(pathTemp / 'pytest')]
    watch = None
    if progress is not None:
        if certificate:
            raise ValueError('per-file progress is for ordinary runs')
        pathProgress = pathTemp / 'progress'
        pathProgress.mkdir()
        args += ['--graph-progress', str(pathProgress)]

        def watch():
            progress(pathProgress)
    if shuffle_seed is not None:
        args.append(f'--quality-gate-shuffle-seed={shuffle_seed}')
    args += ['--', *paths]
    if certificate:
        env = _release_support().execution_environment(root)
        if initial and not collect_only and os.environ.get('CAIRN_FULL_SUITE') == '1':
            env['CAIRN_FULL_SUITE'] = '1'
    else:
        dropped = (*_DROPPED_VARIABLES, _APPROVED_TEST_FILES, 'CAIRN_FULL_SUITE',
                   'CAIRN_RELEASE_GATE_ACTIVE', 'CAIRN_VM_GRAPH_TEMP', 'CAIRN_VM_PYTEST_BASETEMP')
        env = {key: value for key, value in os.environ.items() if key not in dropped}
        inherited = env.get('PYTHONPATH')
        env['PYTHONPATH'] = os.pathsep.join(
            [*(str(root.joinpath(*entry.split('/'))) for entry in config.get('pythonpath', ())), str(root),
             *([inherited] if inherited else [])])
        if approved_scope:
            env[_APPROVED_TEST_FILES] = json.dumps([sys.platform, sorted(paths)])
        if managed is not None:
            env['CAIRN_VM_PYTEST_BASETEMP'] = str(pathTemp / 'pytest')
    plugin = root / config['toolFolder'] / (_PLUGIN_NAME + '.py')
    env[_LAUNCH_REQUEST] = json.dumps((_binding(paths), workers, str(plugin.resolve())))
    try:
        done = launch_pytest(args, cwd=str(root), env=env, check=False, stdin=subprocess.DEVNULL, watch=watch)
        return done.returncode, _load_results(pathResults)
    finally:
        if managed is None:
            shutil.rmtree(pathTemp, ignore_errors=True)


def _finished_workers(results):
    """Return how many workers finished with plugin output; a lost (crashed or replaced) one is not among them.

    The count is made here once. Every refusal site that compared a count with ``workers`` or refused on
    ``workersMissing`` (``_admit_evidence``, its package branch, ``_check_code_reports`` and
    ``_check_environment_reports``) uses it: a lost worker is allowed only under ``-n``, with exactly ``workers``
    others finished (``_lost_workers_allowed``).
    """
    return len(results['workerPlugins'])


def _lost_workers_allowed(results, workers):
    """Return True when ``workersMissing`` is no reason to refuse: with ``-n`` and exactly ``workers`` finished."""
    return not results['workersMissing'] or (workers is not None and _finished_workers(results) == workers)


def _check_code_reports(root, results, workers, config):
    """Return a refusal reason for missing evidence or a module loaded outside its own folder."""
    workerReports = results.get('workerCodeFiles')
    if not (isinstance(results.get('codeFiles'), dict) and isinstance(workerReports, list)
            and len(workerReports) == len(results['workerFiles'])):
        return 'the plugin did not report code-root origins for the controller and each worker'
    if results['packageFile'] is not None or any(origin is not None for origin in results['workerFiles']):
        return 'the plugin reported a package origin without a configured package root'
    if not _lost_workers_allowed(results, workers) or (workers is not None and len(workerReports) != workers):
        return 'an xdist worker did not report code-root origins'

    root = root.resolve()
    for report, role in [(results['codeFiles'], 'controller'), *((report, 'worker') for report in workerReports)]:
        if not isinstance(report, dict):
            return f'the {role} did not report code-root origins'
        for module, entry in report.items():
            name = module.partition('.')[0] if isinstance(module, str) else None
            if name not in config['codeRootNames']:
                return f'the {role} reported an unconfigured code root'
            if not (isinstance(entry, dict) and set(entry) == {'file', 'paths'}
                    and isinstance(entry['paths'], list)):
                return f'the {role} did not report usable origins for {name}'
            origins = entry['paths'] if entry['file'] is None else [entry['file'], *entry['paths']]
            if not origins or not all(isinstance(origin, str) and origin for origin in origins):
                return f'the {role} did not report usable origins for {name}'
            pathFolder = root / config['codeRootNames'][name]
            if any(not Path(origin).is_absolute() or not Path(origin).resolve().is_relative_to(pathFolder)
                   for origin in origins):
                return f'{name} was imported from outside its code root in the {role}'
    return ''


def fold_results(root, paths, status, results, workers=None, markExpr=None, *, config, measured=None, unrecorded=None):
    """Return ``({path: {'outcome', 'skipped', 'seconds'}}, '')``, or ``(None, why)`` to record nothing.

    Nothing is recorded unless the exit status is 0 or 1; the results file exists; the plugin
    file is ``<root>/<tool folder>/test_graph_plugin.py`` (the tool's own place); the package of the table,
    if imported, came from its folder under the root; and no option hid tests (``keyword`` empty, ``markexpr`` the
    text it started with, ``deselect``, ``ignore`` and ``ignore_glob`` empty, ``maxfail`` 0 or unset (pytest's
    default, which also means no limit), ``lf`` and
    ``stepwise`` off). With ``workers`` (``-n``), every xdist worker must have reported where it
    imported the package from (at least ``workers`` reports, none missing) and any origin
    that is not None must be under the package's folder. Without a package root, every process
    reports the loaded modules under configured top-level code roots and each origin must be
    within its own folder. A node id counts only if the text before its first ``::`` is a path in
    ``paths``; a path with no collected id, or that failed to collect, is a failure.

    A file's outcome ids must be exactly its collected ids (none extra, none missing), or the file is
    a failure. The exit status is checked against the results: status 1 with no file that really
    failed (a collected test that failed or went unreported, a collection error, mismatched ids), or
    status 0 with one, records nothing. A file with no collected test and no outcome is a failure
    that pytest itself does not report, so it does not count here (a file whose module
    skipped itself at import, found in ``collectSkips``, is ``skip`` instead, and status 5 is allowed
    only when every asked file did), and a part run with a program
    marker (``markExpr`` not the general text) leaves such a file out.

    When ``-n`` lost a worker (``workersMissing``; the run still has exactly ``workers`` finished workers and
    every collection equals the expected set), a file is recorded only if every test has a reported pass and no
    collect error. Any other file is left out, not recorded as a failure, and a ``(path, reason)`` pair is added to
    the ``unrecorded`` list when one is given. The status checks against the results are not made then: the crash
    is itself the failure that pytest reports.
    """
    root = Path(root)
    markExpr = _mark_expr(config) if markExpr is None else markExpr
    if isinstance(status, bool) or status not in (0, 1, 5):
        return None, f'pytest exited with status {status}'
    marked_empty = measured is not None and markExpr != _mark_expr(config)
    if status == 5 and not (results is not None and not results['collected'] and paths and (
            marked_empty or all(path in results['collectSkips'] for path in paths))):
        return None, f'pytest exited with status {status}'  # status 5 only when every file skipped itself
    if results is None:
        return None, 'the plugin wrote no usable results'
    why = _admit_evidence(root, results, workers, markExpr, config=config, measured=measured)
    if why:
        return None, why
    folded, anyFailed = {}, False
    lost = bool(workers is not None and results['workersMissing'])
    for path in paths:
        collected = [i for i in results['collected'] if i.split('::', 1)[0] == path]
        outcomes = {i: o for i, o in results['outcomes'].items() if i.split('::', 1)[0] == path}
        errored = any(i.split('::', 1)[0] == path for i in results['collectErrors'])
        result = classify_file(collected, outcomes)
        if lost:
            reason = ('it has a collect error' if errored else 'a test has no reported result' if set(outcomes) != set(collected)
                      else 'it has no collected test' if not collected
                      else 'not every test reported a pass' if any(outcomes[i] != 'passed' for i in collected) else '')
            if reason:
                if unrecorded is not None:
                    unrecorded.append((path, f'a worker was lost and {reason}'))
                continue
            result['seconds'] = float(sum(results['seconds'].get(i, 0.0) for i in collected))
            folded[path] = result
            continue
        if errored or set(outcomes) != set(collected):
            result['outcome'] = 'fail'
        elif not (collected or outcomes) and path in results['collectSkips']:
            result = {'outcome': 'skip', 'skipped': 0}  # the module skipped itself while pytest collected it
        if result['outcome'] == 'fail' and not (collected or outcomes or errored):
            if markExpr != _mark_expr(config):
                continue  # the marker hid every test of this file: nothing to say about it
        else:
            anyFailed = anyFailed or result['outcome'] == 'fail'
        result['seconds'] = float(sum(results['seconds'].get(i, 0.0) for i in collected))
        folded[path] = result
    if lost:
        return folded, ''
    if status == 1 and not anyFailed:
        return None, 'pytest reported a failure that no file in the results shows'
    if status == 0 and anyFailed:
        return None, 'pytest exited with status 0 but a file failed in the results'
    return folded, ''


def _admit_evidence(root, results, workers, markExpr, *, config, measured):
    """Return why the plugin's origin, worker, environment and option evidence is refused, or ''.

    Shared by ``fold_results`` (the end of a run) and the per-file saves made while pytest runs.
    """
    root = Path(root)
    workerCollections = results['workerCollections']
    workerPlugins = results['workerPlugins']
    distribution = results['distribution']
    if workers is None:
        if (workerCollections or workerPlugins or results['workerFiles'] or results['workersMissing']
                or distribution not in (None, 'no')):
            return 'pytest started unrequested xdist work'
    else:
        expected = set(results['collected'])
        if distribution != 'load':
            return 'the xdist distribution mode did not match the requested load mode'
        # Under load distribution a crashed worker is replaced: its collection may stay, up to ``workersMissing``
        # of them, and exactly ``workers`` others finish with plugin output.
        if (_finished_workers(results) != workers or not set(workerPlugins) <= set(workerCollections)
                or len(workerCollections) - workers > results['workersMissing']
                or any(len(items) != len(set(items)) or set(items) != expected
                       for items in workerCollections.values())):
            return 'an xdist worker did not report the complete, consistent collection and origin'
    options = results['options']
    name = config['packageName']
    try:
        pathPlugin = root.joinpath(*filter(None, config['toolFolder'].split('/')), _PLUGIN_NAME + '.py').resolve()
        if Path(results['plugin']).resolve() != pathPlugin:
            return "the plugin file is not this root's"
        if any(not Path(origin).is_absolute() or Path(origin).resolve() != pathPlugin
               for origin in workerPlugins.values()):
            return 'an xdist worker did not load the plugin from this root'
        if measured is not None:
            why = _check_environment_reports(results, workers, pathPlugin, measured)
            if why:
                return why
        if config['packagePrefix']:
            pathPackage = root.joinpath(*config['packagePrefix'].split('/')[:-1]).resolve()
            if results['packageFile'] is not None and not (
                    results['packageFile'] and Path(results['packageFile']).resolve().is_relative_to(pathPackage)):
                return f'{name} was imported from outside this root'
            for origin in results['workerFiles']:
                if origin is not None and not (origin and Path(origin).resolve().is_relative_to(pathPackage)):
                    return f'{name} was imported from outside this root in a worker'
            if workers is not None and (not _lost_workers_allowed(results, workers)
                                        or len(results['workerFiles']) != workers):
                return f'an xdist worker did not report where {name} came from'
        else:
            why = _check_code_reports(root, results, workers, config)
            if why:
                return why
    except (OSError, ValueError, RuntimeError):
        return 'a file named in the results could not be resolved'
    maxfail = options['maxfail']
    if not (options['keyword'] in (None, '') and options['markexpr'] == markExpr
            and all(options[name] in (None, []) for name in ('deselect', 'ignore', 'ignore_glob'))
            and (maxfail is None or (isinstance(maxfail, int) and not isinstance(maxfail, bool) and maxfail == 0))
            and all(options[name] is False or options[name] is None for name in ('lf', 'stepwise'))):
        return 'a pytest option hid tests or changed the selection'
    return ''


def _release_support():
    if not Path(__file__).with_name('graph_release.py').is_file():
        print('refused: release certification is part of Cairn\'s own tooling and is not installed here',
              file=sys.stderr)
        raise SystemExit(2)
    if __package__:
        from . import graph_release
    else:
        import graph_release
    return graph_release


def _certify_core():
    """Load the shared verdict core lazily, after release admission when applicable."""
    if __package__:
        from . import test_graph_certify
    else:
        import test_graph_certify
    return test_graph_certify


def _release_gap(release, candidate, path, receipt, report, verified_tests):
    """Apply release admission to one receipt, by the file's status in the graph report."""
    return release.gap_reason(
        candidate, path, receipt, report['files'].get(path), report['keys'].get(path),
        verified_tests=verified_tests)


def _roster(root):
    """Return Cairn's roster module, or None when ``pyproject.toml`` has no ``test_graph_roster`` key.

    Any other value of the key that is not a table is refused. The module is imported only when the table is
    there, so a project without a roster never loads it."""
    parsed = test_graph.read_pyproject(root)
    tool = parsed.get('tool') if parsed is not None else None
    if not isinstance(tool, dict) or 'test_graph_roster' not in tool:
        return None
    if not isinstance(tool['test_graph_roster'], dict):
        raise ValueError('the test roster in pyproject.toml is not a table')
    if __package__:
        from . import test_graph_roster
    else:
        import test_graph_roster
    return test_graph_roster


def _platform_files(root):
    """Read Cairn's existing test-file roster for this host."""
    host = {'darwin': 'mac', 'linux': 'linux', 'win32': 'windows'}.get(sys.platform)
    if host is None:
        raise ValueError('cross-platform graph checks require macOS, Linux or Windows')
    roster = _roster(root)
    if roster is None:
        raise ValueError('this check requires Cairn’s test roster')
    files = roster.files_for_host(root, host)
    if not files:
        raise ValueError('the cross-platform test roster could not be read')
    return files


def _host_roster(root):
    """This host's roster files, or None when there is no roster or the host is not mac, linux or windows.

    Plain ``run``, ``status`` and ``certify`` leave out every test file not flagged for this host."""
    if _roster(root) is None or sys.platform not in ('darwin', 'linux', 'win32'):
        return None
    return _platform_files(root)


def _on_host(report, config):
    """Drop the files the host roster does not flag for this host, and any file its skip mark leaves out, from a
    graph report (no roster and no left-out file: unchanged)."""
    hostFiles = config.get('ordinaryPlatform')
    leftOut = config.get('ordinaryLeftOut', frozenset())
    if hostFiles is None and not leftOut:
        return report
    return dict(report, files={path: info for path, info in report['files'].items()
                               if (hostFiles is None or path in hostFiles) and path not in leftOut})


def _release_only_files(root):
    roster = _roster(root)
    return frozenset() if roster is None else roster.release_only_paths(root)


def _native_plugin(backend):
    """Load a bundled runner only when its selected files need it."""
    plugin = test_graph.test_graph_plugins.PLUGINS.get(backend)
    if plugin is None or not plugin.runner_module:
        raise ValueError('the selected runner plugin has no launcher')
    module = f'{__package__}.{plugin.runner_module}' if __package__ else plugin.runner_module
    return importlib.import_module(module)


def _plugin_batches(paths, config):
    """Group an already checked selection by its registered test owner."""
    batches = {}
    for path in paths:
        backend = test_graph.test_plugin(path, config) if config.get('plugins') else 'pytest'
        if backend is None:
            raise ValueError('a selected file has no runner plugin')
        batches.setdefault(backend, []).append(path)
    return batches


def _scope_plugins(config, paths):
    if not config.get('plugins'):
        return config
    return {**config, 'runPlugins': tuple(sorted(_plugin_batches(paths, config)))}


def _launch_plugin(backend, root, paths, workers=None, mark=None, *, config, fingerprint=None, **options):
    """Launch a registered framework with its own execution and evidence transport."""
    if backend == 'pytest':
        return start_pytest(root, paths, workers, mark, config=config, **options)
    runner = _native_plugin(backend)
    raw = runner.run(root, paths, config=config, collect_only=options.get('collect_only', False))
    _RUN_TOTALS['launched'] = True
    if (fingerprint is not None and _fingerprint_programs(fingerprint).get(_runner_identity_key(backend))
            != _binding(raw['runtime'])):
        raise ValueError('the runner runtime did not match the approved launch environment')
    failed = any(not result['passed']
                 for file in raw['files'].values() for result in file['outcomes'].values())
    return int(failed), raw


def _fold_plugin(backend, root, paths, status, raw, workers=None, mark=None, *, config, **options):
    """Build the same per-file merge rows from each plugin's verified report."""
    if backend == 'pytest':
        return fold_results(root, paths, status, raw, workers, mark, config=config, **options)
    rows = {}
    for path, file in raw['files'].items():
        outcomes = {name: 'passed' if outcome['passed'] else 'failed'
                    for name, outcome in file['outcomes'].items()}
        row = classify_file(file['collected'], outcomes)
        row['seconds'] = sum(outcome['duration'] for outcome in file['outcomes'].values())
        rows[path] = row
    return rows, ''


def _collect_release(candidate, paths, *, config, fingerprint=None):
    """Collect exact IDs without executing any case, using the regular launch path."""
    candidate.verify()
    release = _release_support()
    collected = {}
    for backend, files in _plugin_batches(paths, config).items():
        status, raw = _launch_plugin(backend, candidate.root, files, config=config,
                                     fingerprint=fingerprint, certificate=True, collect_only=True)
        if backend == 'pytest':
            plugin = candidate.root.joinpath(*config['toolFolder'].split('/'), _PLUGIN_NAME + '.py')
            if (status != 0 or raw is None or Path(raw['plugin']).resolve() != plugin.resolve()
                    or raw['workerCollections'] or raw['workerPlugins'] or raw['workerFiles']
                    or raw['workersMissing'] or raw['distribution'] not in (None, 'no')):
                raise ValueError('the independent serial collection failed or used a foreign plug-in')
            why = _check_code_reports(candidate.root, raw, None, config)
            if why:
                raise ValueError(why)
            nodes, _origins = release.collect_nodes(candidate, raw, set(files))
        else:
            nodes = release.collect_native(candidate, raw, set(files), config=config)
        collected.update(nodes)
    candidate.verify()
    return collected


def _plugin_receipts(release, backend, candidate, raw, paths, expected, origin, *, config):
    """Use the acquisition reader for the selected file's framework."""
    if backend == 'pytest':
        return release.receipts(candidate, raw, set(paths), expected, origin)
    return release.native_receipts(candidate, raw, set(paths), expected, origin, config=config)


def _receipt_origin(path, origin, config):
    """Match the independently collected roster to its backend on a later launch."""
    if config.get('plugins') and (backend := test_graph.test_plugin(path, config)) != 'pytest':
        return {**origin, 'backend': backend}
    return origin


def _unverified_native_inputs(paths, keys, config):
    """Find native files whose result keys cannot match even at these inputs."""
    if not config.get('plugins'):
        return set()
    return {path for path in paths if test_graph.test_plugin(path, config) not in (None, 'pytest')
            and (not (key := keys.get(path)) or test_graph.key_mismatch(key, key))}


def run_command(root, full, workers, out, err, retry=False, spot=None, seed=None, *, config, named=None,
                candidate=None, collect_roster=False, platform_files=None, release_only=frozenset()):
    """Select, run and record; return the exit status (0 green, 1 a file failed, 4 not accepted or nothing recorded).

    The worktree is read once before pytest starts, every root in one call; that reading is the
    tree recorded, and a read after each start must give the same ids or nothing is recorded (the
    message names up to five paths that changed). A project with a package root and no new graph file
    can import the format 3 graph of ``promise-board/`` first (``_import_old_board``).
    ``--full`` runs every file in scope, uses no pass record to skip one, never runs a canary, and
    accepts the current environment when its results are recorded, failures included. A plain run
    in an accepted environment starts the files that are stale (a ``skipped`` file is not
    started: rerunning cannot change it unless the cause was fixed outside the code; neither is a
    ``failed`` one: nothing changed, so a rerun would say the same, and the run prints the names of
    the files left standing). ``retry`` starts the failed and the skipped files as well (never a
    green one); a skip never counts as a pass. A standing failure or skip stays as it is: its record carries its own key. The exit
    status is 1 only when a file this command started failed. A plain run in any other
    environment first runs its canary parts (``_canary_plan``): a part passes only at pytest status 0
    with no failed file and at least one file that passed. A part run with a program marker runs only
    the tests carrying it, so only its failures are recorded and its files are not counted as run: the
    normal selection runs them whole (a skipped file in such a part is added to it). A part that does
    not pass records its results, spreads once when a
    file failed, accepts nothing and exits 4 without the normal selection. A marked part that
    collects nothing (status 5) is replaced by part G. When every part passes, the environment is
    accepted and the normal selection continues in this invocation. Any start that ``fold_results``
    refuses records nothing and exits 4. A plain run prints the unguarded list as ``status`` does.
    The store folder is made only when a run is about to record.

    ``spot`` (a spot check, with ``full`` off) adds that many files chosen at random from the files the
    graph report calls green for this tree, all of them if fewer are green, by ``random.Random(seed)``
    (a seed made here when none is given; it is printed so the choice can be repeated). The files come
    from the report over the worktree listing and go through the same path filter as every list; each
    is run whole and recorded as usual, so a failure of one is a miss, spreads once and gives exit 1.

    ``named`` bounds selection to unique tracked live tests, even on an empty graph. Any required
    canary must also be tracked and live. Failures never start neighboring files in this mode.
    ``platform_files`` optionally filters named checks and canaries to the current host's roster.
    ``release_only`` leaves those files out of ordinary selection, canaries and failure spread.
    An explicit single-host request can still name one of those files.
    """
    pathStore = find_store(root)
    if pathStore is None:
        print('nothing recorded: no usable store for this repository', file=err)
        return 4
    pytestHash = pytest_hash(root, config=config)
    try:
        board = read_board(pathStore, pytestHash, config=config, refuse_newer=True)
    except _NewerBoardError as error:
        print(f'nothing recorded: {error}', file=err)
        return 4
    initial = candidate is not None and full
    if initial:
        if os.environ.get('CAIRN_FULL_SUITE') != '1':
            print('the first certification build requires CAIRN_FULL_SUITE=1', file=err)
            return 4
        if _CERTIFICATION_KEY in board:
            print('certification was already started in this store; use --files for named gaps', file=err)
            return 4
        named, full = sorted(candidate.files), False
    tree, ids = test_graph.read_worktree(root, config, err)  # every root, once: this is the tree recorded
    chosenFiles = None
    if named is not None:
        if not named or full or spot is not None:
            raise ValueError('--files needs at least one path and excludes --full and --spot')
        try:
            tracked = _tracked_tests(root, config)
        except (OSError, ValueError):
            print('nothing recorded: the tracked test listing is unavailable', file=err)
            return 4
        chosenFiles = set(_test_paths(root, tree, tracked & set(named), config=config))
        if len(chosenFiles) != len(named):
            print('nothing recorded: --files requires unique tracked, regular test files under the tests root',
                  file=err)
            return 4
        if platform_files is not None:
            platform_files = platform_files - release_only
            deselected = chosenFiles - platform_files
            chosenFiles &= platform_files
            if deselected:
                print(f'{len(deselected)} test file(s) deselected by the host roster', file=out)
            if not chosenFiles:
                return 0
    if candidate is not None and (not chosenFiles or not chosenFiles <= candidate.files
                                  or (not initial and len(chosenFiles) > candidate.batch_limit)):
        print('nothing recorded: choose a bounded batch of required certification files', file=err)
        return 4
    if not _results_exist(pathStore):  # a new store: the old graph is imported once
        board = _import_old_board(root, pathStore, pytestHash, out, err, config=config) or board
    status = environment_gate(board, full, err, explicit=named is not None)
    if status is not None:
        return status
    config = _scope_plugins(config, chosenFiles if chosenFiles is not None
                            else _test_paths(root, tree, config=config))
    fingerprint = environment_fingerprint(root, config=config)
    if candidate is not None:
        origin = candidate.origin(fingerprint)
    accepted = _is_admitted(board, fingerprint)
    name = test_graph._safe(Path(root).name)[:200]
    if candidate is not None:
        candidate.verify()
        release = _release_support()
    selections = {}
    report = board_report(board, tree, ids, config=config, cache=selections)  # one report drives the run and its misses
    keys = report['keys']
    if candidate is not None and (unverified := _unverified_native_inputs(chosenFiles, keys, config)):
        print(f'nothing recorded: unverified inputs for {test_graph._safe(min(unverified))}', file=err)
        return 4
    commit = test_graph._verify_revision(root, 'HEAD', local=True) or ''
    wanted = report['files'].keys() - release_only if full and release_only else None
    rested, files, unguarded = set(), {}, []
    if not full:
        files, unguarded = report['files'], report['unguarded']
        considered = files.keys() - release_only if chosenFiles is None else chosenFiles
        started = ('stale', 'failed', 'skipped') if retry else ('stale',)
        wanted = {path for path in considered if files[path]['state'] in started}
        rested = considered - wanted
        if spot is not None:  # green files only, chosen from the report over the listing, never from the store
            seed = random.SystemRandom().randrange(_MAX_SEED) if seed is None else seed
            greens = sorted(path for path in considered if files[path]['state'] == 'green')
            chosen = random.Random(seed).sample(greens, min(spot, len(greens)))
            print(f'spot check: {len(chosen)} green file(s), seed {seed}', file=out)
            wanted |= set(chosen)
    evidence = {}
    expected = {}
    if candidate is not None:
        release = _release_support()
        saved = board.get(_CERTIFICATION_KEY, {})
        verified_tests = release.verified_acquisition_tests(candidate, saved, chosenFiles)
        projection = _certify_core().project(
            board, chosenFiles,
            lambda path, receipt, source: _release_gap(release, candidate, path, receipt, report, verified_tests),
            admitted=True)
        wanted = set(projection['gaps'])
        rested = set()
        collect = set(chosenFiles) if collect_roster else {
            path for path in wanted if not (isinstance(saved.get(path), dict)
            and saved[path].get('origin') == _receipt_origin(path, origin, config)
            and isinstance(saved[path].get('nodes'), list)
            and saved[path]['nodes'])}
        if collect:
            paths = _test_paths(root, tree, _tracked_tests(root, config) & collect, config=config)
            if set(paths) != collect:
                print('nothing recorded: a required test changed before collection', file=err)
                return 4
            expected.update(_collect_release(candidate, paths, config=config, fingerprint=fingerprint))
        if collect_roster:
            store = find_store(root, create=True)
            if store is None:
                return 4

            def register(fresh):
                candidate.verify()
                if candidate.origin(environment_fingerprint(root, config=config)) != origin:
                    raise ValueError('the release environment changed during collection')
                seq = merge_run(fresh, keys, commit, {}, name)
                fresh_report = board_report(fresh, tree, ids, config=config, cache=selections)
                fresh_tests = release.verified_acquisition_tests(
                    candidate, fresh.get(_CERTIFICATION_KEY, {}), chosenFiles)
                current = fresh.setdefault(_CERTIFICATION_KEY, {})
                for path, nodes in expected.items():
                    if _release_gap(release, candidate, path, current.get(path), fresh_report, fresh_tests):
                        collection = hashlib.sha256(
                            json.dumps(sorted(nodes)).encode('utf-8')).hexdigest()
                        current[path] = {'origin': _receipt_origin(path, origin, config),
                                         'nodes': nodes, 'phases': {}, 'skips': {},
                                         'key': keys.get(path), 'seq': seq, 'collection': collection,
                                         'test': ids.get(path)}

            try:
                candidate.verify()
                if candidate.origin(environment_fingerprint(root, config=config)) != origin:
                    raise ValueError('the release environment changed during collection')
                recorded = write_board(store, pytestHash, register, err, config=config)
            except (OSError, RuntimeError, ValueError, MemoryError) as error:
                print(f'nothing recorded: {test_graph._safe(str(error))}', file=err)
                return 4
            if not recorded:
                return 4
            candidate.verify()
            if candidate.origin(environment_fingerprint(root, config=config)) != origin:
                print('nothing recorded: the release environment changed during collection', file=err)
                return 4
            print(f'collected {sum(map(len, expected.values()))} cases in {len(expected)} files; no cases run', file=out)
            return 0
        expected.update({path: saved[path]['nodes'] for path in wanted - set(expected)})
        if initial:
            store = find_store(root, create=True)
            if store is None:
                return 4

            def reserve(fresh):
                if _CERTIFICATION_KEY in fresh:
                    raise ValueError('certification was already started in this store; use --files for named gaps')
                candidate.verify()
                fresh[_CERTIFICATION_KEY] = {}

            try:
                if not write_board(store, pytestHash, reserve, err, config=config):
                    return 4
            except ValueError as error:
                print(f'nothing recorded: {test_graph._safe(str(error))}', file=err)
                return 4
    results, ran = {}, set()
    cutoffs = {}
    general = _mark_expr(config)

    def start(paths, markExpr):
        """One start and its fold: ``(status, folded results or None, why)``. Nothing is recorded here."""
        if chosenFiles is not None:
            try:
                eligible = _test_paths(root, tree, _tracked_tests(root, config) & set(paths), config=config)
            except (OSError, ValueError):
                return 4, None, 'the tracked test listing is unavailable at launch'
            if eligible != paths:
                return 4, None, 'test tracking or path eligibility changed before launch'
        if candidate is not None:
            if unverified := _unverified_native_inputs(paths, keys, config):
                return 4, None, f'unverified inputs for {test_graph._safe(min(unverified))}'
            candidate.verify()
            latest = read_board(pathStore, pytestHash, config=config, refuse_newer=True)
            cutoffs.update(dict.fromkeys(paths, latest['seq']))
        code, folded = 0, {}
        for backend, files in _plugin_batches(paths, config).items():
            try:
                status, found = _launch_plugin(backend, root, files, workers, markExpr, config=config,
                                               fingerprint=fingerprint, certificate=candidate is not None,
                                               initial=initial)
            except (OSError, ValueError, RuntimeError) as error:
                return 4, None, str(error)
            results, why = _fold_plugin(backend, root, files, status, found, workers, markExpr, config=config)
            if results is None:
                return status, None, why
            code = max(status, code)
            folded.update(results)
            after = test_graph.read_worktree(root, config, io.StringIO())[1]
            changed = sorted(path for path in {*ids, *after} if ids.get(path) != after.get(path))
            if changed:
                shown = ', '.join(test_graph._safe(path) for path in changed[:_SHOWN_CHANGED])
                more = f' and {len(changed) - _SHOWN_CHANGED} more' if len(changed) > _SHOWN_CHANGED else ''
                return code, None, f'the worktree changed during the run: {shown}{more}'
            if candidate is not None:
                candidate.verify()
                selected = set(files) & expected.keys()
                if selected:
                    try:
                        receipts = _plugin_receipts(release, backend, candidate, found, files,
                                                    {path: expected[path] for path in selected}, origin, config=config)
                        evidence.update(receipts)
                    except ValueError as error:
                        print(f'release evidence refused: {test_graph._safe(str(error))}', file=err)
        return code, folded, ''

    def spread(failedPaths):
        """The files one level of spread adds to a failure, still to run."""
        if chosenFiles is not None:
            return []
        wanted_spread = set(test_graph.failure_spread(tree, failedPaths, config)) - ran - release_only
        return _test_paths(root, tree, wanted_spread, config=config)

    def record(stamp):
        """Write the code blobs, then the graph with this run's results; True if the graph was written."""
        if candidate is not None:
            candidate.verify()
            if candidate.origin(environment_fingerprint(root, config=config)) != origin:
                print('nothing recorded: the release environment changed during execution', file=err)
                return False
        pathMade = find_store(root, create=True)
        if pathMade is None:
            print('nothing recorded: no usable store for this repository', file=err)
            return False
        stored = {path: blobId for path, blobId in ids.items() if _valid_path(path, config=config)}
        left = sorted(set(ids) - set(stored))
        if left:  # a path the store refuses reads as added next time, so the tests that name it are always selected
            shown = ', '.join(test_graph._safe(path)[:100] for path in left[:_SHOWN_CHANGED])
            more = f' and {len(left) - _SHOWN_CHANGED} more' if len(left) > _SHOWN_CHANGED else ''
            print(f'not stored (the store refuses the name): {shown}{more}', file=err)
        misses = find_misses(report, tree, ids, results, name, config=config)

        def change(fresh):
            why = _generation_refusal(_launch_generation(board), fresh)
            if why:
                print(why, file=err)
                return False
            if candidate is not None:
                candidate.verify()
                if candidate.origin(environment_fingerprint(root, config=config)) != origin:
                    raise ValueError('the release environment changed before storing evidence')
                current = board_report(fresh, tree, ids, config=config, cache=selections)['files']
                for path, result in list(results.items()):
                    if result['outcome'] not in ('pass', 'skip'):
                        continue
                    reason = _positive_block_reason(current[path], cutoffs[path], fresh['seq'])
                    if reason:
                        del results[path]
                        evidence.pop(path, None)
                        print(f'{reason}: {test_graph._safe(path)}', file=err)
                misses[:] = [miss for miss in misses if miss['path'] in results]
            _print_misses(misses, out)
            merge_run(fresh, keys, commit, results, name, misses)
            if candidate is not None:
                fresh_report = board_report(fresh, tree, ids, config=config, cache=selections)
                fresh_tests = release.verified_acquisition_tests(candidate, fresh.get(_CERTIFICATION_KEY, {}),
                                                                 candidate.files)
                carried = _certify_core().project(
                    fresh, candidate.files,
                    lambda path, receipt, source: _release_gap(
                        release, candidate, path, receipt, fresh_report, fresh_tests),
                    admitted=True)['rows']
                for path, receipt in list(carried.items()):
                    head = receipt.get('origin', {}).get('head')
                    tested = fresh_tests.get((head, path))
                    if tested is None:
                        carried.pop(path, None)
                    elif receipt.get('test') is None:
                        receipt['test'] = tested
                for path, result in results.items():
                    if path in expected or result.get('outcome') != 'pass':
                        carried.pop(path, None)
                for path, receipt in evidence.items():
                    receipt = dict(receipt)
                    receipt.update(key=keys.get(path), seq=fresh['seq'], collection=hashlib.sha256(
                        json.dumps(sorted(expected[path])).encode('utf-8')).hexdigest())
                    receipt['test'] = stored.get(path)
                    carried.pop(path, None)
                    evidence[path] = receipt
                _certify_core().merge(fresh, carried=carried, new=evidence, required=candidate.files)
            if stamp:
                _stamp_environment(fresh, fingerprint)
        return write_board(pathMade, pytestHash, change, err, config=config)

    canaryPassed = False
    if not (full or initial or accepted):
        canary_files = platform_files
        if candidate is not None and candidate.host in ('linux', 'windows'):
            canary_files = candidate.files
        queue = _canary_plan(board, fingerprint, tree, config=config)
        index = 0
        while index < len(queue):
            markExpr, wantedPart = queue[index]
            index += 1
            marked = markExpr != general
            pytestPart = _is_pytest_canary(wantedPart, config)
            if chosenFiles is not None:
                wantedPart = wantedPart & tracked
            if canary_files is not None:
                wantedPart = wantedPart & canary_files
            wantedPart = wantedPart - release_only
            paths = _test_paths(root, tree, wantedPart, config=config)
            if not paths and canary_files is not None and not marked and pytestPart:
                # A Mac-only canary cannot run here. Check one requested file from this host.
                candidates = {path for path in wanted or chosenFiles if _is_pytest_canary((path,), config)}
                if candidates:
                    paths = _test_paths(root, tree, {min(candidates)}, config=config)
            if not paths and chosenFiles is not None and not (marked and canary_files is not None):
                print('environment not accepted: no tracked, regular test file for a required canary', file=err)
                return 4
            if paths:
                code, folded, why = start(paths, markExpr)
            else:
                code, folded, why = 5, None, 'no test file for this canary part'
            if code == 5 and marked:
                if not any(expr == general and _is_pytest_canary(part, config) for expr, part in queue):
                    queue.append((general, _general_files(tree, config=config)))
                continue
            if folded is None:
                print(f'nothing recorded: {why}', file=err)
                return 4
            # A marked part ran only the tests carrying its marker: only a failure of it is a result,
            # and its files stay in the normal selection, which runs them whole.
            kept = {path: result for path, result in folded.items() if result['outcome'] == 'fail'} if marked else folded
            results.update(kept)
            if not marked:
                ran.update(paths)
            failedPaths = sorted(path for path, result in kept.items() if result['outcome'] == 'fail')
            if code == 0 and not failedPaths and any(result['outcome'] == 'pass' for result in folded.values()):
                if marked:
                    wanted |= {path for path in paths if path in considered and files[path]['state'] == 'skipped'}
                continue
            spreadBatch = spread(failedPaths)
            if spreadBatch:
                spreadCode, spreadFolded, spreadWhy = start(spreadBatch, general)
                if spreadFolded is None:
                    print(f'nothing recorded: {spreadWhy}', file=err)
                    return 4
                results.update(spreadFolded)
                ran.update(spreadBatch)
            part = 'G' if markExpr == general else markExpr
            if not record(False):
                return 4
            print(f'environment not accepted: canary part {part} did not pass; its results are recorded',
                  file=err)
            return 4
        canaryPassed = True
    need = None if wanted is None else wanted - ran
    batch = _test_paths(root, tree, need, config=config)
    if need is not None and len(batch) < len(need):
        print(f'not started: {len(need) - len(batch)} file(s) failed the path checks', file=err)
        if chosenFiles is not None:
            return 4
    for step in range(2):
        if not batch:
            break
        code, folded, why = start(batch, general)
        if folded is None:
            print(f'nothing recorded: {why}', file=err)
            return 4
        results.update(folded)
        ran.update(batch)
        failed = [path for path, result in folded.items() if result['outcome'] == 'fail']
        batch = spread(failed) if step == 0 and failed and not full else []
    accept = canaryPassed or ((full or initial) and bool(results))
    if (results or canaryPassed or candidate is not None) and not record(accepted or accept):
        return 4
    if candidate is not None:
        candidate.verify()
        if candidate.origin(environment_fingerprint(root, config=config)) != origin:
            print('nothing recorded: the release environment changed before completion', file=err)
            return 4
    outcomes = [result['outcome'] for result in results.values()]
    failedFiles = sorted(path for path, result in results.items() if result['outcome'] == 'fail')
    print(f"ran {len(results)} test file(s): {outcomes.count('pass')} passed, "
          f"{outcomes.count('skip')} skipped, {len(failedFiles)} failed", file=out)
    for path in failedFiles:
        print(f'  failed: {test_graph._safe(path)}', file=out)
    standing = sorted(path for path in rested - set(results) if files[path]['state'] == 'failed')
    if standing:
        shown = ', '.join(test_graph._safe(path) for path in standing[:_SHOWN_STANDING])
        more = f' and {len(standing) - _SHOWN_STANDING} more' if len(standing) > _SHOWN_STANDING else ''
        print(f'{len(standing)} file(s) still failed at this content, not rerun (use --retry): {shown}{more}',
              file=out)
    standingSkips = sorted(path for path in rested - set(results) if files[path]['state'] == 'skipped')
    if standingSkips:
        shown = ', '.join(test_graph._safe(path) for path in standingSkips[:_SHOWN_STANDING])
        more = f' and {len(standingSkips) - _SHOWN_STANDING} more' if len(standingSkips) > _SHOWN_STANDING else ''
        print(f'{len(standingSkips)} skipped file(s) at this content, not rerun (use --retry): {shown}{more}',
              file=out)
    if accept:
        print('environment accepted', file=out)
    _print_unguarded(unguarded, out)
    if candidate is not None and (missing := sorted(expected.keys() - evidence.keys())):
        for path in missing:
            print(f'release evidence gap: {test_graph._safe(path)}', file=err)
        return 1
    return 1 if failedFiles else 0


def _binding(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode('utf-8')).hexdigest()


def _ordinary_fingerprint(root, *, config, measured=None):
    """Add installed-package evidence without changing the graph's digest fields."""
    fingerprint = environment_fingerprint(root, config=config)
    if _uses_pytest(config) and config.get('watched_distributions'):
        measured = _measure_environment(config) if measured is None else measured
        fingerprint['config'] = _binding([config['settingsHash'], test_graph_environment.identity(measured)])
    return fingerprint


def _ordinary_roster(tree, config, named):
    roster = {path for path in tree if _is_listed(path, config=config)}
    release_only = config.get('ordinaryReleaseOnly', frozenset())
    platform = config.get('ordinaryPlatform')
    if platform is not None:
        roster = roster & platform
    allowed = set() if config.get('ordinaryStrict') else set(named or ())
    return roster - (release_only - allowed) - config.get('ordinaryLeftOut', frozenset())


def _ordinary_paths(root, tree, config, named):
    roster = _ordinary_roster(tree, config, named)
    wanted = {path for path in roster & _tracked_tests(root, config) if _valid_path(path, config=config)}
    return set(_test_paths(root, tree, wanted, config=config))


def _named_paths(root, tree, names, *, config):
    """Check the original tracked file list before applying host exclusions."""
    if (not names or len(names) != len(set(names)) or len(names) > _MAX_PATHS
            or any(not _valid_path(path, config=config) for path in names)):
        raise ValueError('--files requires unique repository-relative test files')
    if set(names) != set(_test_paths(root, tree, _tracked_tests(root, config) & set(names), config=config)):
        raise ValueError('--files requires tracked, regular test files under the tests root')
    return tuple(sorted(names))


def _valid_pending(pending, seq, *, config, generation, namedAllowed=True):
    """Return True for a resume recipe made on the graph with this ``generation`` token (a recipe without one, or with another, is not)."""
    keys = (_PENDING_KEYS, _PENDING_KEYS | {'named'}) if namedAllowed else (_PENDING_KEYS,)
    if not (isinstance(pending, dict) and set(pending) in keys
            and all(isinstance(pending[key], str) and _SNAPSHOT_NAME.fullmatch(pending[key])
                    for key in ('id', 'tree', 'environment'))
            and pending['phase'] in ('selection', 'spread') and pending.get('generation') == generation
            and _is_count(pending['seq']) and 0 < pending['seq'] <= seq):
        return False
    options = pending['options']
    if not (isinstance(options, dict) and set(options) == _PENDING_OPTIONS and isinstance(options['retry'], bool)
            and (options['workers'] is None or _is_count(options['workers']) and 1 <= options['workers'] <= 64)
            and (options['spot'] is None and options['seed'] is None or
                 _is_count(options['spot']) and 1 <= options['spot'] <= _MAX_SPOT
                 and _is_count(options['seed']) and options['seed'] < _MAX_SEED)):
        return False
    for key in ('launched', 'whole', 'spot', 'wanted'):
        paths = pending[key]
        if not (isinstance(paths, dict) and len(paths) <= _MAX_PATHS
                and all(_valid_path(path, ('',), config=config) and isinstance(blobId, str)
                        and _BLOB_ID.fullmatch(blobId) for path, blobId in paths.items())):
            return False
    if 'named' in pending:
        named = pending['named']
        if (not isinstance(named, list) or not 0 < len(named) <= _MAX_PATHS
                or not all(_valid_path(path, ('',), config=config) and ':' not in path for path in named)
                or named != sorted(set(named)) or options['spot'] is not None
                or any(not pending[key].keys() <= set(named) for key in ('launched', 'whole', 'wanted'))):
            return False
    if (not pending['whole'].items() <= pending['launched'].items()
            or len(pending['spot']) > (options['spot'] or 0)):
        return False
    triggers = pending['triggers']
    outcomes = ('fail',) if pending['phase'] == 'spread' else ('pass', 'skip')
    if not isinstance(triggers, dict) or not triggers or len(triggers) > _MAX_PATHS:
        return False
    for path, trigger in triggers.items():
        if not (isinstance(trigger, dict) and set(trigger) == {'blob', 'outcome', 'seq'}
                and isinstance(trigger['blob'], str) and pending['launched'].get(path) == trigger['blob']
                and trigger['outcome'] in outcomes and _is_count(trigger['seq'])
                and 0 < trigger['seq'] <= pending['seq']):
            return False
    return pending['id'] == _binding({key: value for key, value in pending.items() if key != 'id'})


def _read_recipe(store, board, config):
    """Admit a compatible recipe as data, tied to a validated graph sequence."""
    recipe = _read_json(store / _PENDING_NAME, _BOARD_LIMIT) if _store_is_plain(store) else None
    try:
        if _valid_pending(recipe, board['seq'], config=config, generation=board['generation']):
            return recipe
    except (KeyError, TypeError, ValueError):
        pass
    return None


def _write_recipe(store, recipe):
    """Replace a recipe while the graph writer lock is held."""
    target = store / _PENDING_NAME
    if not _store_is_plain(store) or not _is_plain(target, store):
        raise OSError('the resume recipe path is not plain')
    if recipe is None:
        target.unlink(missing_ok=True)
        return
    data = json.dumps(recipe, sort_keys=True, allow_nan=False).encode('utf-8')
    if len(data) > _BOARD_LIMIT:
        raise OSError('the resume recipe exceeds the store limit')
    handle, temporary = tempfile.mkstemp(dir=store, suffix='.tmp')
    try:
        with os.fdopen(handle, 'wb') as output:
            output.write(data)
        if not _store_is_plain(store) or not _is_plain(target, store):
            raise OSError('the resume recipe path changed')
        os.replace(temporary, target)
    finally:
        Path(temporary).unlink(missing_ok=True)


def _pytest_settings(path):
    """Read the supported pytest settings without importing checkout code."""
    raw = _read_capped(path)
    if raw == 'absent':
        return {}
    if not isinstance(raw, bytes):
        raise ValueError('pytest settings could not be read')
    source = raw.decode('utf-8')
    if path.suffix == '.toml':
        data = tomllib.loads(source)
        if path.name in ('pytest.toml', '.pytest.toml'):
            return data.get('pytest', {})
        settings = data.get('tool', {}).get('pytest', {})
        if path.name != 'pyproject.toml' and 'pytest' in data:
            if settings:
                raise ValueError('ambiguous pytest settings')
            return data['pytest']
        if 'ini_options' in settings:
            if len(settings) != 1:
                raise ValueError('ambiguous pytest settings')
            settings = settings['ini_options']
        return settings
    if path.suffix in ('.ini', '.cfg'):
        try:
            import iniconfig
        except ImportError as error:
            raise ValueError('the pytest INI parser is unavailable') from error
        section = 'tool:pytest' if path.suffix == '.cfg' else 'pytest'
        try:
            return iniconfig.IniConfig(path, data=source).sections.get(section, {})
        except iniconfig.ParseError as error:
            raise ValueError('invalid pytest INI settings') from error
    raise ValueError('unsupported pytest settings')


def _setting_args(settings, name):
    value = settings.get(name, '')
    args = shlex.split(value) if isinstance(value, str) else value
    if not isinstance(args, list) or any(not isinstance(arg, str) for arg in args):
        raise ValueError(f'invalid pytest {name} setting')
    return args


def _measure_environment(config):
    observation = test_graph_environment.observe(config.get('watched_distributions', ()))
    if observation is None:
        raise ValueError('watched distribution metadata could not be verified')
    measured = observation['measurement']
    reason = test_graph_environment.check_observation(observation, measured)
    if reason:
        raise ValueError(reason)
    return measured


def _is_admitted(board, fingerprint, *, pytest=None):
    """Use the existing acceptance stamps for only the runners used by this selection."""
    if board.get('format', FORMAT) < 8:
        return False
    programs = _fingerprint_programs(fingerprint)
    if pytest is None:
        pytest = _NATIVE_ONLY_FINGERPRINT not in programs
    entries = [{key: value for key, value in entry.items() if key != 'seq'} for entry in board['fingerprints']]
    if pytest and not any(_NATIVE_ONLY_FINGERPRINT not in _fingerprint_programs(entry)
                          and _environment_scope(entry, ()) == _environment_scope(fingerprint, ())
                          for entry in entries):
        return False
    native = {key.removeprefix('@runner:') for key in programs
              if key.startswith('@runner:') and key != _NATIVE_ONLY_FINGERPRINT}
    return all(any(_environment_scope(entry, (backend,)) == _environment_scope(fingerprint, (backend,))
                   for entry in entries) for backend in native)


def _uses_pytest(config):
    return 'pytest' in config.get('runPlugins', ('pytest',))


def _startup_refusal(root, config):
    """Recognize settings that could redirect or remove the launch guard before pytest calls it."""
    path = root / config['pytest_config']
    disabled = 'no:' + _plugin_module(config)
    try:
        settings = _pytest_settings(path)
        allowed = {root.resolve(), *(root.joinpath(*entry.split('/')).resolve()
                                     for entry in config.get('pythonpath', ()))}
        if any((path.parent / entry).resolve() not in allowed for entry in _setting_args(settings, 'pythonpath')):
            return 'pytest pythonpath may only name the checkout root or the table\'s pythonpath folders'
        args = _setting_args(settings, 'addopts')
        if any(arg.startswith(('-o', '--override-ini')) or arg.removeprefix('-p').strip() == disabled
               for arg in args):
            return 'pytest settings may not override configuration or disable the graph plugin'
    except (AttributeError, TypeError, ValueError, OSError, RecursionError, MemoryError):
        return 'pytest startup settings could not be verified'
    return ''


def _check_environment_reports(results, workers, pathPlugin, measured):
    reports = results.get('workerEnvironment')
    if (not isinstance(reports, list) or len(reports) != len(results['workerFiles'])
            or not _lost_workers_allowed(results, workers) or workers is not None and len(reports) < workers):
        return 'an xdist worker did not report its plugin and environment'
    reason = test_graph_environment.check_observation(results.get('environment'), measured)
    if reason:
        return f'controller: {reason}'
    for report in reports:
        if not (isinstance(report, dict) and set(report) == {'plugin', 'environment'}
                and isinstance(report['plugin'], str) and Path(report['plugin']).is_absolute()
                and Path(report['plugin']).resolve() == pathPlugin):
            return "a worker's plugin file is not this root's"
        reason = test_graph_environment.check_observation(report['environment'], measured)
        if reason:
            return f'worker: {reason}'
    return ''


@dataclasses.dataclass
class RunBatch:
    label: str
    mark: str
    paths: list
    wanted: dict


@dataclasses.dataclass
class RunPreparation:
    store: Path
    board: dict
    tree: dict
    ids: dict
    measured: dict
    fingerprint: dict
    report: dict
    applicable: set
    admitted: bool
    options: dict
    spotPaths: set
    wanted: dict
    canaries: list
    initial: list
    pending: dict | None
    named: tuple | None = None
    saved: dict | None = None
    selections: dict = dataclasses.field(default_factory=dict)  # board_report's selector answers for this tree
    config: dict = dataclasses.field(default_factory=dict)  # with ordinaryLeftOut; every later call uses it


def _refresh_selection(files, options, spotPaths=None):
    """Pick regular refresh paths and give each path its reason."""
    wanted = {
        path: (info['reason'] if info['state'] == 'stale' else f"retry: {info['state']}")
        for path, info in files.items()
        if info['state'] == 'stale' or options['retry'] and info['state'] in ('failed', 'skipped')
    }
    if spotPaths is None:
        spotPaths = set()
        if options['spot'] is not None:
            greens = sorted(path for path, info in files.items() if info['state'] == 'green')
            spotPaths.update(random.Random(options['seed']).sample(greens, min(options['spot'], len(greens))))
    wanted.update(dict.fromkeys(spotPaths, 'spot check'))
    return wanted, spotPaths


def _recipe_matches(pending, ids, applicable, files, fingerprint):
    if pending['tree'] != _binding(ids) or pending['environment'] != _binding(fingerprint):
        return False
    if 'named' in pending:
        applicable = applicable.intersection(pending['named'])
    if any(path not in applicable or ids.get(path) != blobId
           for key in ('launched', 'whole', 'spot', 'wanted') for path, blobId in pending[key].items()):
        return False
    for path, evidence in pending['triggers'].items():
        info = files[path]
        state = {'pass': 'green', 'fail': 'failed', 'skip': 'skipped'}[evidence['outcome']]
        if info['state'] != state or info['record']['seq'] != evidence['seq']:
            return False
    return True


def _spread_batch(tree, failed, whole, applicable, general, config):
    wanted = dict.fromkeys(test_graph.failure_spread(tree, failed, config), 'failure spread')
    paths = sorted((set(wanted) - whole) & applicable)
    return RunBatch('failure spread', general, paths, wanted)


def _selection_batch(wanted, whole, applicable, general, label='refresh'):
    wanted = {path: reason for path, reason in wanted.items() if path not in whole}
    return RunBatch(label, general, sorted(set(wanted) & applicable), wanted)


def _canary_batch(label, mark, paths, applicable, roster, named, config):
    if config.get('plugins') and paths and all(test_graph.test_plugin(path, config) != 'pytest' for path in paths):
        scoped = applicable if named is None else applicable.intersection(named)
        return RunBatch(label, mark, sorted(paths & roster & scoped), dict.fromkeys(paths, label))
    paths = paths & roster
    if not paths and mark == _mark_expr(config) and (
            config.get('ordinaryPlatform') is not None or config.get('ordinaryLeftOut')):
        scoped = applicable if named is None else applicable.intersection(named)
        scoped = {path for path in scoped if _is_pytest_canary((path,), config)}
        if scoped:
            paths = {min(scoped)}
    if named is not None:
        applicable = applicable.intersection(named)
    return RunBatch(label, mark, sorted(paths & applicable), dict.fromkeys(paths, label))


_ENVIRONMENT_LABELS = {'deps': 'declared dependencies', 'python': 'Python version',
                       'programs': 'programs on PATH', 'pytestIni': 'pytest settings',
                       'config': 'graph settings or installed packages'}


def _environment_change_notice(board, fingerprint):
    """Say what differs from the newest accepted environment and how to go on."""
    newest = max(board['fingerprints'], key=lambda entry: entry['seq'])
    changed = []
    for key in _ENVIRONMENT_KEYS:
        if newest.get(key) != fingerprint.get(key):
            label = _ENVIRONMENT_LABELS[key]
            if key == 'python':
                label += f" ({fingerprint.get('python')} here, {newest.get('python')} accepted)"
            changed.append(label)
    running = f'{sys.executable} ({sys.version.split()[0]})'
    return ('stopped: this environment differs from the one the graph last accepted: '
            + '; '.join(changed or ['an older record'])
            + f'.\n  running: {test_graph._safe(running)}'
            + '\n  Nothing was run. If the change is intended, run again with --new-environment; '
              'the canary files run first.')


def _prepare_run(root, full, options, resume, out, err, config, *, named=None):
    """Use one read-only plan for previews and launches, including older receipts."""
    why = '' if config.get('plugins') else _startup_refusal(Path(root), config)
    if why:
        print(f'nothing recorded: {why}', file=err)
        return None, 4
    pathStore = find_store(root)
    if pathStore is None:
        print('nothing recorded: no usable store for this repository', file=err)
        return None, 4
    pytestHash = pytest_hash(root, config=config)
    try:
        board = read_board(pathStore, pytestHash, config=config, refuse_newer=True)
    except _NewerBoardError as error:
        print(f'nothing recorded: {error}', file=err)
        return None, 4
    if not _results_exist(pathStore) and config['packagePrefix']:
        old = _read_old_board(pathStore, err, config=config)
        if old is not None:
            board = old
    if named is None:
        status = environment_gate(board, full, err)
        if status is not None:
            return None, status
    pluginInputs = None
    if config.get('plugins'):
        pluginInputs = test_graph.read_worktree(root, config, err)
        config = _with_skip_mark_leftout(pluginInputs[0], config)
        eligible = _ordinary_paths(root, pluginInputs[0], config, named)
        config = _scope_plugins(config, eligible if named is None else eligible.intersection(named))
        why = _startup_refusal(Path(root), config) if _uses_pytest(config) else ''
        if why:
            print(f'nothing recorded: {why}', file=err)
            return None, 4
    try:
        measured = _measure_environment(config) if _uses_pytest(config) else None
        fingerprint = _ordinary_fingerprint(root, config=config, measured=measured)
    except (ValueError, OSError, RuntimeError) as error:
        print(f'environment not accepted: {test_graph._safe(str(error))}', file=err)
        return None, 4
    admitted = _is_admitted(board, fingerprint)
    if not admitted and not full and board['fingerprints'] and not config.get('ordinaryNewEnvironment'):
        print(_environment_change_notice(board, fingerprint), file=err)
        return None, 3
    tree, ids = pluginInputs if pluginInputs is not None else test_graph.read_worktree(root, config, err)
    config = _with_skip_mark_leftout(tree, config)
    eligible = _ordinary_paths(root, tree, config, named)
    applicable = eligible
    selections = {}
    report = board_report(board, tree, ids, config=config, cache=selections)
    files = report['files']
    roster = _ordinary_roster(tree, config, named)
    if named is not None:
        try:
            named = _named_paths(root, tree, named, config=config)
        except (ValueError, OSError) as error:
            print(f'nothing recorded: {test_graph._safe(str(error))}', file=err)
            return None, 4
        applicable = applicable.intersection(named)
        deselected = set(named) - applicable
        masked = deselected & config.get('ordinaryLeftOut', frozenset())
        if deselected - masked:
            print(f'{len(deselected - masked)} test file(s) deselected by the host roster', file=out)
        if masked:
            print(f"{len(masked)} test file(s) deselected by this platform's skip mark", file=out)
    saved = _read_recipe(pathStore, board, config)
    pending = saved if resume else None
    if resume:
        savedNames = (pending or {}).get('named')
        if ((savedNames is not None and named is None)
                or named is not None and savedNames != list(named)):
            print('named resume requires the original list and its saved recipe; start a fresh run --files', file=err)
            return None, 4
        if pending is not None:
            options = dict(pending['options'])
        if not (pending and admitted and _recipe_matches(pending, ids, applicable, files, fingerprint)):
            if named is not None:
                print('named resume inputs changed; start a fresh run --files', file=err)
                return None, 4
            print('pending run has changed; planning a fresh refresh' if pending else
                  'no pending run; planning a fresh refresh', file=out)
            pending = None
    if options['spot'] is not None and options['seed'] is None:
        options = dict(options, seed=random.SystemRandom().randrange(_MAX_SEED))

    general = _mark_expr(config)
    canaries = []
    if full:
        wanted, spotPaths = dict.fromkeys(applicable, 'full run'), set()
        initial = [_selection_batch(wanted, set(), applicable, general, 'full')]
    elif pending:
        whole = set(pending['whole'])
        # A later comparable receipt may already cover a path owed by this recipe.
        whole.update(path for path in applicable if files[path]['record'] is not None
                     and files[path]['record']['seq'] > pending['seq'])
        if pending['phase'] == 'spread':
            wanted, spotPaths = {}, set()
            initial = [_spread_batch(tree, pending['triggers'], whole, applicable, general, config)]
        else:
            wanted, spotPaths = _refresh_selection({path: files[path] for path in applicable}, options, set(pending['spot']))
            wanted.update({path: 'standing skip after marked canary' for path, evidence in pending['triggers'].items()
                           if evidence['outcome'] == 'skip'})
            wanted = {path: reason for path, reason in wanted.items() if path in pending['wanted']}
            initial = [_selection_batch(wanted, whole, applicable, general, 'resumed refresh')]
    else:
        considered = {path: files[path] for path in applicable}
        wanted, spotPaths = _refresh_selection(considered, options)
        if not admitted and (named is None or applicable):
            for mark, paths in _canary_plan(board, fingerprint, tree, config=config):
                label = 'general canary' if mark == general else f'marked canary ({mark})'
                canaries.append(_canary_batch(label, mark, paths, eligible, roster, named, config))
        whole = {path for batch in canaries if batch.mark == general for path in batch.paths}
        initial = [*canaries, _selection_batch(wanted, whole, applicable, general)]
    return RunPreparation(pathStore, board, tree, ids, measured, fingerprint, report, eligible,
                          admitted, options, spotPaths, wanted, canaries, initial, pending, named, saved,
                          selections, config), 0


def _prior_launches(plan):
    return set(plan.pending['launched']) if plan.pending else set()


def _whole_graph(plan, launches):
    return bool(plan.applicable) and plan.applicable <= launches


def _needs_approval(plan, launches, limit):
    return len(launches) > limit or _whole_graph(plan, launches)


def _scope_refusal(plan, launches, limit, approved, *, exact=True):
    """Return why ``launches`` may not start, or ''.

    ``approved`` is the ``--maintainer-approved`` count, or None. At the start (``exact``) a stated count
    must equal the run's count; a later batch (spread, fallback) may not take a run that needs approval
    past it.
    """
    count = len(launches)
    whole_graph = _whole_graph(plan, launches)
    ask = (f'Ask the Maintainer to approve this host and these {count} files, '
           f'then use --maintainer-approved {count}')
    if approved is not None and exact and approved != count:
        return f'--maintainer-approved {approved} does not match this run of {count} test files. {ask}'
    if approved is not None and not exact and count > approved and _needs_approval(plan, launches, limit):
        return f'this run would grow to {count} test files, past the approved {approved}. {ask}'
    if whole_graph and approved is None:
        return f'the whole graph ({count} test files) requires --maintainer-approved {count}'
    if count > limit and not (approved is not None and (plan.named or whole_graph)):
        return (f'{count} test files exceed the routine limit of {limit}. '
                f'{ask} with the named --files')
    return ''


def _print_scope_refusal(plan, launches, limit, approved, out, *, exact=True):
    reason = _scope_refusal(plan, launches, limit, approved, exact=exact)
    if reason:
        print(f'refused before launch: {reason}', file=out)
        print(f'  host: {sys.platform}', file=out)
        for path in sorted(launches):
            print(f'  {test_graph._safe(path)}', file=out)
    return bool(reason)


def _print_preview(plan, approved, out, config, limit):
    files = plan.report['files']
    initial = {path for batch in plan.initial for path in batch.paths}
    counted = initial | _prior_launches(plan)
    print(f'preview: {len(initial)} initial test file(s) of {len(plan.applicable)} applicable', file=out)
    if plan.board['format'] == _OLD_FORMAT:
        print(f'older graph: validated receipts in {_OLD_STORE_NAME}/ will carry forward after admission', file=out)
    if plan.pending:
        print(f"resume: {plan.pending['phase']}; {len(counted)} file(s) including earlier launches", file=out)
    if _needs_approval(plan, counted, limit):
        print(f'initial launches require --maintainer-approved {len(counted)}: '
              f'{len(counted)} test files on {sys.platform}', file=out)
    _print_scope_refusal(plan, counted, limit, approved, out)
    for batch in plan.initial:
        print(f'  {batch.label}: {len(batch.paths)} file(s)', file=out)
        for path in batch.paths:
            entry = plan.board['files'].get(path, {})
            latest = max((record for records in entry.values() for record in records),
                         key=lambda record: record['seq'], default=None)
            duration = f"; prior {latest['seconds']:.3g}s" if latest is not None else ''
            print(f'    {test_graph._safe(path)}  {batch.wanted[path]}{duration}', file=out)
        refused = len(set(batch.wanted) - set(batch.paths))
        if refused:
            if plan.named is not None and batch in plan.canaries:
                _print_missing_canary(batch, out)
            else:
                print(f'    {refused} file(s) failed the path checks', file=out)
    if any(batch.label.startswith('marked canary') for batch in plan.canaries):
        print('conditional: general canary fallback after verified empty marked collection; '
              'standing skips may join the refresh after admission', file=out)
        if plan.named is not None and not any(
                batch.mark == _mark_expr(config) and _is_pytest_canary(batch.wanted, config)
                for batch in plan.canaries):
            fallback = _canary_batch('conditional general canary', _mark_expr(plan.config),
                                     _general_files(plan.tree, config=plan.config), plan.applicable,
                                     _ordinary_roster(plan.tree, plan.config, plan.named), plan.named, plan.config)
            _print_missing_canary(fallback, out)
    if not (plan.initial[0].label == 'full' or plan.pending and plan.pending['phase'] == 'spread'):
        detail = ' within the named list; other direct users are suggestions' if plan.named is not None else ''
        print(f'conditional: a failure may spread to direct users once{detail}', file=out)
    for path, info in files.items():
        if info['state'] in ('failed', 'skipped'):
            print(f"  standing {info['state']}: {test_graph._safe(path)}", file=out)


def _print_missing_canary(batch, out):
    for path in sorted(batch.wanted.keys() - set(batch.paths)):
        print(f'  {batch.label} requires {test_graph._safe(path)}', file=out)


def _run_binding_refusal(root, ids, fingerprint, config, *, named=None, launched=()):
    """Check the same selection tree and environment before folding or publishing."""
    tree, after = test_graph.read_worktree(root, config, io.StringIO())
    changed = sorted(path for path in ids.keys() | after.keys() if ids.get(path) != after.get(path))
    if changed:
        shown = ', '.join(test_graph._safe(path) for path in changed[:_SHOWN_CHANGED])
        more = f' and {len(changed) - _SHOWN_CHANGED} more' if len(changed) > _SHOWN_CHANGED else ''
        return f'the worktree changed during the run: {shown}{more}'
    if named is not None:
        try:
            _named_paths(root, tree, named, config=config)
        except (ValueError, OSError):
            return 'the tracked test list changed during the named run'
    if not set(launched) <= _tracked_tests(root, config):
        return 'a launched test is no longer tracked'
    try:
        if test_graph.load_config(root / config['toolFolder'])['hash'] != config['hash']:
            return 'the graph table changed during the run'
        current = _ordinary_fingerprint(root, config=config)
    except (ValueError, OSError, RuntimeError):
        return 'the test environment could not be verified after launch'
    if current != fingerprint:
        return 'the test environment changed during the run'
    return ''


@contextlib.contextmanager
def _ordinary_checkout(root, head, plan, config, err):
    """Keep one private worktree for the invocation and remove only that worktree."""
    managed = os.environ.get('CAIRN_VM_GRAPH_TEMP')
    if managed is None:
        temporary = tempfile.TemporaryDirectory(prefix='test-graph-checkout-')
    else:
        # The VM wrapper owns physical cleanup of the invocation folder.
        temporary = contextlib.nullcontext(tempfile.mkdtemp(prefix='test-graph-checkout-', dir=managed))
    with temporary as folder:
        folder = Path(folder).resolve()
        folderStat = folder.lstat()
        checkout = folder / 'checkout'
        git = ['-c', f'core.hooksPath={os.devnull}', '-c', 'core.fsmonitor=false',
               '-c', 'submodule.recurse=false']
        added = test_graph._run_git(root, [*git, 'worktree', 'add', '--detach', '--quiet',
                                          str(checkout), head], local=True)
        if added.returncode:
            raise ValueError('could not create a private checkout of the starting commit')
        checkoutStat = checkout.lstat()
        try:
            if (test_graph._verify_revision(checkout, 'HEAD', local=True) != head
                    or find_store(checkout) != plan.store):
                raise ValueError('the private checkout could not be bound to the starting commit and graph')
            why = _run_binding_refusal(checkout, plan.ids, plan.fingerprint, config, named=plan.named)
            if why:
                raise ValueError(f'commit the test inputs before running the graph ({why})')
            yield checkout
        finally:
            try:
                owned = (_is_plain(folder, folder.parent) and _is_plain(checkout, folder)
                         and os.path.samestat(folderStat, folder.lstat())
                         and os.path.samestat(checkoutStat, checkout.lstat()))
            except OSError:
                owned = False
            if not owned or test_graph._run_git(root, [*git, 'worktree', 'remove', '--force',
                                                      str(checkout)], local=True).returncode:
                print('could not remove this run’s private worktree registration', file=err)


def _trigger_evidence(triggers, ids, seq):
    return {path: {'blob': ids[path], 'outcome': outcome, 'seq': seq if record is None else record['seq']}
            for path, (outcome, record) in triggers.items()}


def _recipe_still_applies(board, recipe, plan, resultPaths, config):
    """Check another recipe after saving actual results, using its binding where available."""
    fingerprints = ({key: value for key, value in entry.items() if key != 'seq'} for entry in board['fingerprints'])
    fingerprint = next((entry for entry in fingerprints if _binding(entry) == recipe['environment']), None)
    if fingerprint is None:
        return False
    if recipe['tree'] == _binding(plan.ids) and fingerprint.get('config') == plan.fingerprint['config']:
        files = board_report(board, plan.tree, plan.ids, config=config, cache=plan.selections)['files']
        return _recipe_matches(recipe, plan.ids, plan.applicable, files, fingerprint)
    # An overlapping result may supersede a trigger in a different worktree. A new
    # preparation can assess that result against the other tree before any launch.
    return not resultPaths & recipe['triggers'].keys() and all(
        any(record['seq'] == evidence['seq']
            for record in board['files'].get(path, {}).get(evidence['outcome'], ()))
        for path, evidence in recipe['triggers'].items())


def _verdict_identity(info):
    record = info['record']
    return info['state'], record['seq'] if record is not None else None, info['skipped']


def _positive_block_reason(info, cutoff, seq):
    """Reject a late pass or skip when newer failure evidence applies.

    ``seq`` is the sequence of the graph being published to. A launch cutoff above it means the
    graph started over after launch, so its failures carry smaller numbers than the cutoff.
    """
    if cutoff > seq:
        return 'nothing recorded: the graph sequence went back after launch'
    failure = info['record']['seq'] if info['state'] == 'failed' else 0
    if failure > cutoff:
        return 'kept newer applicable failure'
    return ''


def _save_run(root, plan, results, pending, launched, whole, out, err, config, *, cutoffs,
              acquisition, commit, partial=False):
    """Commit ordinary outcomes without changing a concurrent verdict or release receipt.

    ``partial`` is a per-file save made while pytest runs: ``results`` holds passes only, no miss is
    logged, a pass blocked by newer evidence or an unverified promise is left out silently (the end of
    the run reports it), and the resume recipe is neither checked against the plan nor changed.
    """
    if find_store(root) != plan.store:
        print('nothing recorded: the caller’s graph store changed', file=err)
        return False, False
    store = find_store(root, create=True)
    if store != plan.store:
        return False, False
    name = test_graph._safe(Path(root).name)[:200]
    cache = None if plan.board['format'] == _OLD_FORMAT else plan.selections
    keys = plan.report['keys']
    misses = [] if partial else find_misses(plan.report, plan.tree, plan.ids, results, name, config=config)
    next_recipe = None
    update_recipe = False
    installed = False
    imported = False

    unverified = _unverified_native_inputs(results, keys, config)
    if any(test_graph._is_declared_source(path, config) and test_graph._refused_source(raw)
           for path, raw in plan.tree.items()):
        unverified.update(test_graph.select_tests(plan.tree, plan.tree, config)['unverified'])

    def change(board):
        nonlocal next_recipe, update_recipe, imported
        why = _generation_refusal(_launch_generation(plan.board), board)
        if why:
            print(why, file=err)
            return False
        why = _run_binding_refusal(acquisition, plan.ids, plan.fingerprint, config,
                                   named=plan.named, launched=launched)
        if why:
            print(f'nothing recorded: {why}', file=err)
            return False
        if (test_graph._verify_revision(acquisition, 'HEAD', local=True) != commit
                or find_store(acquisition) != plan.store):
            print('nothing recorded: the starting checkout was replaced', file=err)
            return False
        callerTree, callerIds = test_graph.read_worktree(root, config, io.StringIO())
        if (test_graph.load_config(root / config['toolFolder'])['hash'] != config['hash']
                or _ordinary_fingerprint(root, config=config) != plan.fingerprint):
            print('nothing recorded: the caller’s graph settings or environment changed', file=err)
            return False
        callerChanged = callerIds != plan.ids
        rejected = launched - _tracked_tests(root, config)
        if callerChanged:
            comparison = test_graph.select_tests(plan.tree, callerTree, config)
            rejected.update(comparison['selected'])
            rejected.update(comparison['unverified'])
            callerPaths = _ordinary_paths(root, callerTree, _with_skip_mark_leftout(callerTree, config), plan.named)
            rejected.update(launched - callerPaths)
            callerKeys = test_graph.result_keys(callerTree, callerIds, config)
            rejected.update(path for path in launched if keys.get(path) != callerKeys.get(path))
        if any(rejected.intersection(batch.paths) for batch in plan.canaries):
            print('nothing recorded: the caller changed an environment admission input', file=err)
            return False
        incumbent = _read_recipe(store, board, config)
        imported = not board['seq'] and plan.board['format'] == _OLD_FORMAT
        if imported:
            board.update(copy.deepcopy(plan.board), format=FORMAT)
        current = board_report(board, plan.tree, plan.ids, config=config, cache=cache)['files']
        unchanged_recipe = incumbent == plan.saved
        if not partial and plan.pending and not (unchanged_recipe and incumbent
                                and _recipe_matches(incumbent, plan.ids, plan.applicable,
                                                    current, plan.fingerprint)):
            print('nothing recorded: resume inputs changed before publication', file=err)
            return False
        for path, result in list(results.items()):
            if path in rejected:
                del results[path]
                if not partial:
                    print(f'result withheld for changed or unreadable inputs: {test_graph._safe(path)}', file=err)
                continue
            info = current[path]
            if result['outcome'] not in ('pass', 'skip'):
                continue
            reason = _positive_block_reason(info, cutoffs.get(path, -1), board['seq'])
            if reason or partial and path in unverified:
                del results[path]
                if not partial:
                    print(f'{reason}: {test_graph._safe(path)}', file=err)
            elif result['outcome'] == 'pass' and path in unverified:
                if not plan.admitted:
                    print('nothing recorded: unverified declarations affect environment admission', file=err)
                    return False
                del results[path]
                print(f'pass withheld for an unverified promise: {test_graph._safe(path)}', file=err)
        misses[:] = [miss for miss in misses if miss['path'] in results]
        target = board_report(board, callerTree, callerIds, config=config)['files'] if callerChanged else current
        protected = {path: _verdict_identity(info) for path, info in target.items() if path not in results}
        receipts = json.dumps(board.get(_CERTIFICATION_KEY), sort_keys=True)
        merge_run(board, keys, commit, results, name, misses)
        if partial and not results:
            return False
        after = board_report(board, plan.tree, plan.ids, config=config, cache=cache)['files']
        targetAfter = board_report(board, callerTree, callerIds, config=config)['files'] if callerChanged else after
        if (any(_verdict_identity(targetAfter[path]) != old for path, old in protected.items())
                or json.dumps(board.get(_CERTIFICATION_KEY), sort_keys=True) != receipts):
            print('nothing recorded: this run would change evidence it must preserve', file=err)
            return False
        _stamp_environment(board, plan.fingerprint)
        if partial:
            return True
        if pending and unchanged_recipe and not callerChanged:
            phase, triggers = pending
            if triggers:
                bound = {
                    'phase': phase, 'tree': _binding(plan.ids), 'environment': _binding(plan.fingerprint),
                    'options': plan.options, 'seq': board['seq'], 'generation': board['generation'],
                    'launched': {path: plan.ids[path] for path in launched},
                    'whole': {path: plan.ids[path] for path in whole},
                    'spot': {path: plan.ids[path] for path in plan.spotPaths & plan.applicable},
                    'wanted': {path: plan.ids[path] for path in (plan.wanted.keys() | triggers.keys())
                               & plan.applicable if plan.named is None or path in plan.named},
                    'triggers': _trigger_evidence(triggers, plan.ids, board['seq']),
                }
                if plan.named is not None:
                    bound['named'] = list(plan.named)
                recipe = dict(bound, id=_binding(bound))
                if (_valid_pending(recipe, board['seq'], config=config, generation=board['generation'])
                        and _recipe_matches(recipe, plan.ids, plan.applicable, after, plan.fingerprint)):
                    next_recipe, update_recipe = recipe, True
        if incumbent and not update_recipe and (plan.pending or not _recipe_still_applies(
                board, incumbent, plan, results.keys(), config)):
            update_recipe = True
        return True

    def prepare():
        if update_recipe:
            # Interruption after the graph write must not leave the old recipe usable.
            _write_recipe(store, None)

    def published():
        nonlocal installed
        if next_recipe is not None:
            try:
                _write_recipe(store, next_recipe)
            except OSError:
                print('results saved; the continuation could not be updated', file=err)
            else:
                installed = True

    if not write_board(store, plan.fingerprint['pytestIni'], change, err, config=config,
                       prepare=prepare, published=published):
        return False, False
    _print_misses(misses, out)
    return True, installed


_RUN_GROUPS = ('selected as stale', 'full run', 'canary', 'failure spread', 'retry', 'spot check')


def _run_group(batch, path):
    """Return why ``path`` ran in ``batch``: one of ``_RUN_GROUPS``."""
    if 'canary' in batch.label:
        return 'canary'
    if batch.label in ('failure spread', 'full'):
        return 'failure spread' if batch.label == 'failure spread' else 'full run'
    reason = batch.wanted.get(path, '')
    if reason.startswith('retry:') or reason == 'standing skip after marked canary':
        return 'retry'
    return 'spot check' if reason == 'spot check' else 'selected as stale'


class _ProgressReader:
    """Read the plug-in's progress folder while pytest runs. Every value is data, checked before use.

    ``broken`` names the first problem; after it nothing more is read. ``evidence`` assembles a
    results-shaped record (``_valid_results``) from the header line and each worker's report once all
    are present, for ``_admit_evidence``; ``take`` hands over the file lines read since the last call.
    """

    def __init__(self, workers):
        self.workers, self.offset, self.rest, self.header, self.lines, self.broken = workers, 0, b'', None, [], ''

    def read(self, folder):
        if self.broken:
            return
        try:
            with open(folder / _PROGRESS_NAME, 'rb') as handle:
                handle.seek(self.offset)
                data = handle.read(_RESULTS_LIMIT + 1 - self.offset)
        except FileNotFoundError:
            return
        except OSError:
            self.broken = 'the progress file could not be read'
            return
        self.offset += len(data)
        if self.offset > _RESULTS_LIMIT:
            self.broken = 'the progress file is too large'
            return
        *complete, self.rest = (self.rest + data).split(b'\n')
        for raw in complete:
            try:
                line = json.loads(raw.decode('utf-8'), object_pairs_hook=_refuse_duplicates,
                                  parse_constant=_refuse_constant)
            except (ValueError, UnicodeError, RecursionError, TypeError):
                self.broken = 'a progress line is not usable JSON'
                return
            kind = line.get('kind') if isinstance(line, dict) else None
            if kind == 'header' and self.header is None and not self.lines:
                self.header = line
            elif kind == 'file' and self.header is not None:
                self.lines.append(line)
            else:
                self.broken = 'the progress lines are out of order'
                return

    def evidence(self, folder, packageMode):
        if self.broken or self.header is None:
            return None
        try:
            names = sorted(path.name for path in folder.iterdir() if _WORKER_REPORT.fullmatch(path.name))
            if self.workers is not None and len(names) < self.workers:
                return None
            reports = {name[len('worker-'):-len('.json')]: _read_json(folder / name, _RESULTS_LIMIT)
                       for name in names}
            header = self.header
            results = {
                'plugin': header['plugin'], 'packageFile': header['packageFile'],
                'workerFiles': [report['packageFile'] for report in reports.values()], 'workersMissing': 0,
                'workerCollections': {worker: report['collected'] for worker, report in reports.items()},
                'workerPlugins': {worker: report['plugin'] for worker, report in reports.items()},
                'distribution': header['distribution'], 'options': header['options'],
                'collected': sorted({i for report in reports.values() for i in report['collected']}),
                'collectErrors': [], 'collectSkips': [], 'outcomes': {}, 'seconds': {},
                'environment': header['environment']['environment'],
                'workerEnvironment': [report['environment'] for report in reports.values()],
            }
            if not packageMode:
                results['codeFiles'] = header['codeFiles']
                results['workerCodeFiles'] = [report['codeFiles'] for report in reports.values()]
        except (OSError, KeyError, TypeError, AttributeError):
            results = None
        results = _valid_results(results)
        if results is None:
            self.broken = 'the progress header or a worker report is not usable'
        return results

    def take(self):
        lines, self.lines = self.lines, []
        return lines


def _progress_pass(line, paths, evidence, workers):
    """Return a progress line's file and its pass result, or None when it is no usable pass."""
    path = line.get('path')
    collected, outcomes, seconds = line.get('collected'), line.get('outcomes'), line.get('seconds')
    if not (isinstance(path, str) and path in paths and line.get('errors') is False
            and isinstance(collected, list) and collected and len(set(collected)) == len(collected)
            and all(isinstance(i, str) and i.split('::', 1)[0] == path for i in collected)
            and isinstance(outcomes, dict) and set(outcomes) == set(collected)
            and isinstance(seconds, dict) and set(seconds) == set(collected)
            and all(type(value) in (int, float) and math.isfinite(value) and value >= 0 for value in seconds.values())
            and (workers is None or sorted(collected) == [i for i in evidence['collected']
                                                          if i.split('::', 1)[0] == path])):
        return None
    result = classify_file(collected, outcomes)
    if result['outcome'] != 'pass':
        return None
    result['seconds'] = float(sum(seconds.values()))
    return path, result


def _print_run_results(plan, results, accepted, out, groups=None):
    _RUN_TOTALS.pop('files', None)  # keep 'launched': clearing it here dropped every real run's log line
    _RUN_TOTALS.pop('seconds', None)
    summed = sum(result.get('seconds') or 0.0 for result in results.values())
    _RUN_TOTALS.update(files=len(results), seconds=float(summed))
    outcomes = [result['outcome'] for result in results.values()]
    failed = sorted(path for path, result in results.items() if result['outcome'] == 'fail')
    print(f"ran {len(results)} test file(s): {outcomes.count('pass')} passed, "
          f"{outcomes.count('skip')} skipped, {len(failed)} failed", file=out)
    for group in _RUN_GROUPS if groups is not None else ():
        paths = [path for path in results if groups.get(path) == group]
        if paths:
            other = sum(results[path]['outcome'] != 'pass' for path in paths)
            print(f"  {group}: {len(paths)} file(s), {f'{other} not green' if other else 'all green'}", file=out)
    if groups is not None:
        states = {path: plan.report['files'].get(path, {}).get('state') for path in plan.applicable - results.keys()}
        outside = sorted(path for path, state in states.items() if state == 'stale')
        print(f"reused: {sum(state == 'green' for state in states.values())} green file(s) not rerun", file=out)
        if outside:
            shown = ', '.join(test_graph._safe(path) for path in outside[:_SHOWN_STANDING])
            more = f' and {len(outside) - _SHOWN_STANDING} more' if len(outside) > _SHOWN_STANDING else ''
            print(f'{len(outside)} stale file(s) outside this run (release certification covers them): '
                  f'{shown}{more}', file=out)
    for path in failed:
        print(f'  failed: {test_graph._safe(path)}', file=out)
    for state in ('failed', 'skipped'):
        standing = sorted(path for path, info in plan.report['files'].items()
                          if info['state'] == state and path not in results)
        if standing:
            shown = ', '.join(test_graph._safe(path) for path in standing[:_SHOWN_STANDING])
            more = f' and {len(standing) - _SHOWN_STANDING} more' if len(standing) > _SHOWN_STANDING else ''
            desc = 'file(s) still failed' if state == 'failed' else 'skipped file(s)'
            print(f'{len(standing)} {desc} at this content, not rerun (use --retry): {shown}{more}', file=out)
    if accepted:
        print('environment accepted', file=out)
    _print_unguarded(plan.report['unguarded'], out)
    return 1 if failed else 0


def _run_ordinary(root, full, workers, out, err, retry=False, spot=None, seed=None, *,
                config, preview=False, approved=None, resume=False, named=None):
    """Preview the initial launches, or run them and publish admitted evidence."""
    if named is not None and (full or spot is not None):
        print('usage: --files excludes --full and --spot', file=err)
        return 2
    head = None if preview else test_graph._verify_revision(root, 'HEAD', local=True)
    options = {'retry': retry, 'spot': spot, 'seed': seed, 'workers': workers}
    plan, refusal = _prepare_run(root, full, options, resume, out, err, config, named=named)
    if plan is None:
        return refusal
    limit = test_graph._test_file_limit(Path(root), 'ROUTINE_RUN_FILE_THRESHOLD', default=10)
    initial = _prior_launches(plan) | {path for batch in plan.initial for path in batch.paths}
    if plan.options['spot'] is not None:
        print(f"spot check: {len(plan.spotPaths)} green file(s), seed {plan.options['seed']}", file=out)
    if preview:
        _print_preview(plan, approved, out, config, limit)
        return 0
    incompleteCanaries = [batch for batch in plan.canaries if set(batch.paths) != batch.wanted.keys()]
    if incompleteCanaries:
        for batch in incompleteCanaries:
            _print_missing_canary(batch, err)
        print('environment not accepted; include all required canary files or run the usual admission check',
              file=err)
        return 4
    if _print_scope_refusal(plan, initial, limit, approved, err):
        return 4
    if not initial:
        return _print_run_results(plan, {}, False, out, {})
    try:
        if head is None:
            raise ValueError('commit the test inputs before running the graph')
        with _ordinary_checkout(root, head, plan, plan.config, err) as acquisition:
            return _execute_ordinary(root, acquisition, head, plan, full, limit, approved, out, err)
    except (ValueError, OSError) as error:
        print(f'nothing recorded: {test_graph._safe(str(error))}', file=err)
        return 4


def _execute_ordinary(caller, root, head, plan, full, limit, approved, out, err):
    config = dict(plan.config, root=root)
    launched = _prior_launches(plan)
    whole = set(plan.pending['whole']) if plan.pending else set()
    results, skipAdditions, fallbackPasses = {}, {}, {}
    general = _mark_expr(config)
    workers = plan.options['workers']
    scope = plan.applicable if plan.named is None else plan.applicable.intersection(plan.named)
    cutoffs = {}
    groups = {}  # each run file's reason group, for the summary
    liveSaved, liveStopped = set(), []  # files saved green as they finished; why per-file saving stopped
    triggers = set(plan.pending['triggers']) if plan.pending else set()
    refusedBatches = []

    def live_saver(batch, pytest_paths):
        """Save green progress for files in the pytest launch."""
        paths = frozenset(pytest_paths)
        reader, admitted = _ProgressReader(workers), []

        def stop(why):
            liveStopped.append(why)
            print(f'per-file saving stopped: {why}; the end of the run still records its results', file=err)

        def save_finished(folder):
            if liveStopped:
                return
            try:
                reader.read(folder)
                if not admitted:
                    evidence = reader.evidence(folder, bool(config['packagePrefix']))
                    if evidence is None:
                        if reader.broken:
                            stop(reader.broken)
                        return
                    why = _admit_evidence(root, evidence, workers, batch.mark, config=config, measured=plan.measured)
                    if why:
                        stop(why)
                        return
                    admitted.append(evidence)
                if reader.broken:
                    stop(reader.broken)
                    return
                greens = {}
                for line in reader.take():
                    found = _progress_pass(line, paths, admitted[0], workers)
                    if found is not None and found[0] not in liveSaved | triggers:
                        greens[found[0]] = found[1]
                if not greens:
                    return
                refusals = io.StringIO()
                saved, _installed = _save_run(caller, plan, greens, None, launched, whole, io.StringIO(), refusals,
                                              plan.config, cutoffs=cutoffs, acquisition=root, commit=head, partial=True)
                if saved:
                    liveSaved.update(greens)
                elif refusals.getvalue().strip():
                    stop(refusals.getvalue().strip().splitlines()[0].removeprefix('nothing recorded: '))
            except Exception as error:  # a per-file save never stops the tests; the end of the run decides
                stop(f'unexpected {type(error).__name__}')

        return save_finished

    def blocked(batch):
        return _print_scope_refusal(plan, launched | set(batch.paths), limit, approved, err, exact=False)

    def start(batch):
        if not batch.paths:
            print(f'nothing recorded: no eligible file for {batch.label}', file=err)
            return None, None
        if (not set(batch.paths) <= scope
                or not set(batch.paths) <= _tracked_tests(root, config)
                or batch.paths != _test_paths(root, plan.tree, set(batch.paths), config=config)):
            print(f'nothing recorded: path checks changed before {batch.label}', file=err)
            return None, None
        if plan.named is not None:
            try:
                _named_paths(root, plan.tree, plan.named, config=config)
            except (ValueError, OSError):
                print(f'nothing recorded: the tracked test list changed before {batch.label}', file=err)
                return None, None
        latest = read_board(plan.store, plan.fingerprint['pytestIni'], config=config, refuse_newer=True)
        cutoffs.update(dict.fromkeys(batch.paths, latest['seq']))
        launched.update(batch.paths)
        live = plan.admitted and batch.mark == general and not plan.canaries and not liveStopped
        code, folded, refusals = 0, {}, []
        for backend, files in _plugin_batches(batch.paths, config).items():
            notRecorded = []
            try:
                status, found = _launch_plugin(backend, root, files, workers, batch.mark, config=config,
                                               fingerprint=plan.fingerprint, approved_scope=len(files) > limit,
                                               progress=live_saver(batch, files) if live and backend == 'pytest' else None)
                results, why = _fold_plugin(backend, root, files, status, found, workers, batch.mark,
                                            config=config, measured=plan.measured, unrecorded=notRecorded)
            except (OSError, RuntimeError, ValueError) as error:
                status, results, why = 4, None, str(error)
            for path, reason in notRecorded:
                print(f'not recorded: {test_graph._safe(path)}: {reason}', file=err)
            code = max(code, status)
            if results is None:
                refusals.append(why)
            else:
                folded.update(results)
        if refusals:
            refusedBatches.extend(refusals)
            for reason in refusals:
                print(f'nothing recorded: {test_graph._safe(reason)}', file=err)
        rejected = bool(refusals and not folded)
        why = '' if rejected else _run_binding_refusal(root, plan.ids, plan.fingerprint, config,
                                                        named=plan.named, launched=batch.paths)
        if why:
            print(f'nothing recorded: {why}', file=err)
        if rejected or why:
            if liveSaved:
                print(f'kept: {len(liveSaved)} test file(s) saved green as they finished, before this', file=err)
            return code, None
        if batch.mark == general:
            whole.update(batch.paths)
        groups.update({path: _run_group(batch, path) for path in folded})
        return code, folded

    def save(pending=None):
        if plan.named is not None and not (results or pending or plan.pending):
            return True, False
        moves = {path: info['record'] for path, info in plan.report['files'].items()
                 if path in scope and info['record'] is not None and not info.get('unverified')
                 and path not in results} if not full else {}
        shouldSave = results or moves or pending or plan.pending or plan.canaries
        if not shouldSave:
            return True, False
        return _save_run(caller, plan, results, pending, launched, whole, out, err, plan.config,
                         cutoffs=cutoffs, acquisition=root, commit=head)

    def spread(failed):
        batch = _spread_batch(plan.tree, failed, whole, scope, general, config)
        if plan.named is not None:
            for path in sorted((batch.wanted.keys() & plan.applicable) - scope):
                print(f'suggested follow-up outside --files: {test_graph._safe(path)}', file=out)
        return batch

    def incomplete(batch, pending=None):
        print(f'incomplete: {batch.label} needs launch approval', file=err)
        if pending is None:
            if results:
                _print_run_results(plan, results, False, out, groups)
            print('environment not accepted; preview and approve the exact named scope', file=err)
        else:
            saved, installed = save(pending)
            if saved:
                _print_run_results(plan, results, bool(plan.canaries), out, groups)
            count = len(launched | set(batch.paths))
            if installed and plan.named is not None:
                print(f'resume with --resume --maintainer-approved {count} and the original --files list, '
                      f'after the Maintainer approves {count} test files', file=err)
            elif installed and _whole_graph(plan, launched | set(batch.paths)):
                print(f'resume with --resume --maintainer-approved {count} after whole-graph approval', file=err)
            elif installed:
                print('start a named run for the outstanding files after approval', file=err)
        return 4

    queue = list(plan.canaries)
    for batch in queue:
        if blocked(batch):
            return incomplete(batch)
        code, folded = start(batch)
        if folded is None:
            return 4
        marked = batch.mark != general
        if code == 5 and marked:
            if set(batch.paths) != set(batch.wanted):
                print('environment not accepted: marked canary paths were refused', file=err)
                return 4
            if not any(part.mark == general and _is_pytest_canary(part.wanted, config) for part in queue):
                label = 'general canary fallback'
                paths = _general_files(plan.tree, config=config)
                batch = _canary_batch(label, general, paths, plan.applicable,
                                      _ordinary_roster(plan.tree, plan.config, plan.named), plan.named, plan.config)
                if set(batch.paths) != batch.wanted.keys():
                    _print_missing_canary(batch, err)
                    print('environment not accepted: fallback exceeds the safe named scope', file=err)
                    return 4
                queue.append(batch)
            continue
        kept = {path: outcome for path, outcome in folded.items() if not marked or outcome['outcome'] == 'fail'}
        results.update(kept)
        failed = [path for path, outcome in kept.items() if outcome['outcome'] == 'fail']
        if code == 0 and not failed and any(outcome['outcome'] == 'pass' for outcome in folded.values()):
            if marked:
                skipAdditions.update({path: plan.report['files'][path]['record'] for path in batch.paths
                                      if plan.report['files'][path]['state'] == 'skipped'})
            if batch.label == 'general canary fallback':
                fallbackPasses.update({path: ('pass', None) for path, outcome in kept.items()
                                       if outcome['outcome'] == 'pass'})
            continue
        batchSpread = spread(failed)
        if batchSpread.paths:
            if blocked(batchSpread):
                return incomplete(batchSpread)
            _code, foldedSpread = start(batchSpread)
            if foldedSpread is None:
                return 4
            results.update(foldedSpread)
        _print_misses(find_misses(plan.report, plan.tree, plan.ids, results,
                                test_graph._safe(Path(root).name)[:200], config=config), out)
        _print_run_results(plan, results, False, out, groups)
        print(f'environment not accepted: {batch.label} did not pass; nothing recorded', file=err)
        return 4

    if plan.pending:
        batch = plan.initial[0]
    else:
        wanted = {**plan.wanted, **dict.fromkeys(skipAdditions, 'standing skip after marked canary')}
        batch = _selection_batch(wanted, whole, scope, general, 'full' if full else 'refresh')
    if batch.label != 'failure spread':
        refused = len(set(batch.wanted) - set(batch.paths))
        if refused:
            print(f'not started: {refused} file(s) failed the path checks', file=err)
    if batch.paths:
        if blocked(batch):
            triggers = {**fallbackPasses, **{path: ('skip', record) for path, record in skipAdditions.items()
                                             if path not in whole}}
            return incomplete(batch, ('selection', triggers))
        _code, folded = start(batch)
        if folded is None:
            return 4
        results.update(folded)
        failed = [path for path, outcome in folded.items() if outcome['outcome'] == 'fail']
        if failed and not (full or plan.pending and plan.pending['phase'] == 'spread'):
            follow = spread(failed)
            if blocked(follow):
                return incomplete(follow, ('spread', dict.fromkeys(failed, ('fail', None))))
            if follow.paths:
                _code, spreadResults = start(follow)
                if spreadResults is None:
                    return 4
                results.update(spreadResults)
    saved, _installed = save()
    if not saved:
        if liveSaved:
            print(f'kept: {len(liveSaved)} test file(s) saved green as they finished', file=err)
        return 4
    for path in sorted(path for path in liveSaved if results.get(path, {}).get('outcome') not in (None, 'pass')):
        print(f'failed after it was saved green (teardown): {test_graph._safe(path)}; the failure is recorded',
              file=err)
    status = _print_run_results(plan, results, bool(plan.canaries) or full and bool(results), out, groups)
    return 4 if refusedBatches else status


def _read_accepted(root, *, config, err=None):
    """Return ``{test path: reason}`` for this platform from ``graph_accepted.txt`` in the tests root.

    The one fixed file; a missing file is no entries. A file under the earlier name ``board_accepted.txt`` is read
    the same way, with a line on ``err`` saying to rename it; both names present is refused. It must be a plain regular file of at most 64 KiB
    and strict UTF-8, parsed by hand. A line is blank, a ``#`` comment, or ``<platform> <test path>
    <reason>`` with the platform ``sys.platform``'s kind of name (lowercase letters, digits, ``_``) or
    ``*``, a path that is a test file of the listing under the tests root with no empty, ``.`` or
    ``..`` part, and a reason of at most 400 characters. Every line is checked, whatever its platform;
    only this platform's (and ``*``) are returned. The text is data: it is never a path to open, an
    argument or a command. A malformed file raises ``ValueError`` naming the line (no file content).
    """
    shown = config['testsPrefix'] + _ACCEPTED_NAME
    shownOld = config['testsPrefix'] + _OLD_ACCEPTED_NAME
    pathFile = Path(root).joinpath(*shown.split('/'))
    pathOld = Path(root).joinpath(*shownOld.split('/'))
    kind = _stat_regular(pathFile)
    if _stat_regular(pathOld) != 'absent':
        if kind != 'absent':
            raise ValueError(f'both {shownOld} and {shown} exist; keep only {shown}')
        print(f'rename {shownOld} to {shown}', file=sys.stderr if err is None else err)
        shown, pathFile, kind = shownOld, pathOld, _stat_regular(pathOld)
    if kind == 'absent':
        return {}
    if kind != 'regular' or not _is_plain(pathFile, pathFile.parent):
        raise ValueError(f'{shown} is not a plain regular file')
    with open(pathFile, 'rb') as handle:
        raw = handle.read(_ACCEPTED_LIMIT + 1)
    if len(raw) > _ACCEPTED_LIMIT:
        raise ValueError(f'{shown} is over {_ACCEPTED_LIMIT // 1024} KiB')
    try:
        text = raw.decode('utf-8')
    except UnicodeError:
        raise ValueError(f'{shown} is not valid UTF-8') from None
    accepted = {}
    for number, line in enumerate(text.split('\n'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split(None, 2)
        if len(parts) != 3:
            raise ValueError(f'line {number}: expected "<platform> <test path> <reason>"')
        platform, path, reason = parts
        if not _ACCEPTED_PLATFORM.fullmatch(platform):
            raise ValueError(f'line {number}: the platform must be a name such as win32 or linux, or *')
        if not (_valid_path(path, config=config) and _is_listed(path, config=config)):
            raise ValueError(f'line {number}: the path is not a test file the graph lists under the tests root')
        if len(reason) > _ACCEPTED_REASON:
            raise ValueError(f'line {number}: the reason is over {_ACCEPTED_REASON} characters')
        if platform in ('*', sys.platform):
            accepted.setdefault(path, reason)
    return accepted


def certify_command(root, board, pathStore, out, err, *, config):
    """Print whether the tree is releasable from the records; return 0, 1, 2 or 3. Runs and writes nothing.

    Prints the counts of green, skipped, failed, stale and no-record files, the environment line, then
    every file that is not green with its state and, if accepted, the reason. Status 0 only if every listed
    test file is green, or skipped or failed and named for this platform in ``graph_accepted.txt``, and
    this environment is one the graph accepted. Status 1: any stale or no-record file, any skipped or
    failed file not accepted, or an unaccepted environment. Status 2: a malformed accepted file. Status 3:
    an empty graph. An accepted entry for a file that is green or not in the tree is a warning only. The
    accepted file never makes a file green, and ``run`` and ``status`` never read it. Every string from the
    tree or the accepted file is printed through ``_safe``.
    """
    try:
        accepted = _read_accepted(root, config=config, err=err)
    except ValueError as error:
        print(f'certify: {test_graph._safe(str(error))}', file=err)
        return 2
    if not board['seq']:
        print(f'the graph is empty: nothing has been recorded for this repository{_older_board_note(pathStore, config)}',
              file=err)
        return 3
    tree, ids = test_graph.read_worktree(root, config)
    config = _with_skip_mark_leftout(tree, config)
    markOut = sorted(config.get('ordinaryLeftOut', frozenset()))
    files = _on_host(board_report(board, tree, ids, config=config), config)['files']
    try:
        config = _scope_plugins(config, files)
        environment = _is_admitted(board, _ordinary_fingerprint(root, config=config))
    except (OSError, RuntimeError, ValueError):
        environment = False
    rows, counts = [], dict.fromkeys(('green', 'skipped', 'failed', 'stale', 'no record'), 0)
    projection = _certify_core().project(
        board, files,
        lambda path, _receipt, _source: '' if (
            files[path]['state'] == 'green' or
            files[path]['state'] in ('skipped', 'failed') and accepted.get(path) is not None)
        else files[path]['reason'] or files[path]['state'],
        admitted=True)
    for path, info in sorted(files.items()):
        state = 'no record' if info['state'] == 'stale' and path not in board['files'] else info['state']
        counts[state] += 1
        if state == 'green':
            continue
        reason = accepted.get(path) if state in ('skipped', 'failed') else None
        detail = f' ({info["reason"]})' if state == 'stale' else ''
        shown = f'accepted: {test_graph._safe(reason)}' if reason is not None else 'NOT accepted'
        rows.append(f'  {test_graph._safe(path)}  {state}{detail}  {shown}')
    print(f'certify: {len(files)} test file(s): ' + ', '.join(f'{name} {count}' for name, count in counts.items()),
          file=out)
    skipped = config['skip_folder'] and config['testsPrefix'] + config['skip_folder'] + '/'
    listed = sum(_is_listed(path, config=config) for path in tree)
    left = sum(bool(skipped) and test_graph._is_test_file(path, config) and path.startswith(skipped) for path in tree)
    print(f"graph table {config['hash'][:12]}: {len(config['roots'])} roots; {listed} test files listed; "
          f"{left} left out by skip_folder; {len(_general_files(tree, config=config))} canary files", file=out)
    print('environment: ' + ('accepted by the graph' if environment else
                             'NOT accepted by the graph (run `run` to accept it before certifying)'), file=out)
    for path in markOut:
        print(f"left out by this platform's skip mark: {test_graph._safe(path)}", file=out)
    if rows:
        print('not green:', file=out)
        print('\n'.join(rows), file=out)
    leftOut = config.get('ordinaryPlatform')
    for path in sorted(accepted):
        if leftOut is not None and path in tree and path not in leftOut:
            continue
        if path not in files or files[path]['state'] == 'green':
            reason = ('not in the tree or left out by its platform skip mark' if path not in files
                      else 'it is green')
            print(f'warning: stale acceptance: {test_graph._safe(path)} ({reason})', file=out)
    blocking = len(projection['gaps'])
    problems = blocking + (not environment)
    verdict = 'releasable: every test file is green or accepted for this platform'
    if problems:
        verdict = f'not releasable: {blocking} file(s) not green or accepted' + (
            '' if environment else ', environment not accepted')
    if markOut:
        verdict += f"; {len(markOut)} test file(s) left out by this platform's skip mark"
    print(verdict, file=out)
    return 1 if problems else 0


def _release_verdict(candidate, board, pathStore, out, err, config, *, fingerprint=None):
    """Report whether every required release file has a retained eligible receipt."""
    graph_release = _release_support()

    try:
        candidate.verify()
        tree, ids = test_graph.read_worktree(candidate.root, config, err)
        report = board_report(board, tree, ids, config=config)
        if fingerprint is None:
            config = _scope_plugins(config, candidate.files)
            fingerprint = environment_fingerprint(candidate.root, config=config)
        accepted = _is_admitted(board, fingerprint)
        verified_tests = graph_release.verified_acquisition_tests(
            candidate, board.get(_CERTIFICATION_KEY, {}), candidate.files)
        projection = _certify_core().project(
            board, candidate.files,
            lambda path, receipt, source: _release_gap(
                graph_release, candidate, path, receipt, report, verified_tests),
            admitted=True)
        receipts = board.get(_CERTIFICATION_KEY, {})
        retained = sorted(projection['rows'])
        gapReasons = projection['gaps']
        gaps = sorted(gapReasons)
        if not gaps:
            candidate.verify()
    except (OSError, RuntimeError, ValueError, MemoryError, ImportError) as error:
        print(f'release certification refused: {test_graph._safe(str(error))}', file=err)
        return 2
    print(f'release candidate: {candidate.head} host {candidate.host} Python {candidate.python}', file=out)
    print(f'release receipts: {len(retained)} retained; {len(candidate.files)} required; {len(gaps)} gaps', file=out)
    skipped = sum(len(receipts[path]['skips']) for path in retained)
    passed = sum(len(receipts[path]['nodes']) for path in retained) - skipped
    print(f'release cases retained: {passed} passed, {skipped} skipped', file=out)
    for path in retained:
        previous = receipts[path]['origin']['head']
        if previous != candidate.head:
            print(f'  reused {test_graph._safe(path)} from {previous}', file=out)
        for node, reason in receipts[path]['skips'].items():
            print(f'  skip {test_graph._safe(node)}: {test_graph._safe(reason)}', file=out)
    if gaps:
        print('gaps:', file=out)
        for path in gaps:
            record = receipts.get(path)
            prior = record.get('origin', {}).get('head') if isinstance(record, dict) else None
            source = f' (evidence from {prior})' if isinstance(prior, str) else ''
            print(f'  {test_graph._safe(path)} — {test_graph._safe(gapReasons[path])}{source}', file=out)
    if not accepted:
        print('the current environment needs the graph canary; eligible receipts are retained', file=out)
    return 1 if gaps or not accepted else 0


def _run_release_spot_check(candidate, board, path_store, seed, out, err, *, config):
    verdict = io.StringIO()
    try:
        config = _scope_plugins(config, candidate.files)
        fingerprint = environment_fingerprint(candidate.root, config=config)
        origin = candidate.origin(fingerprint)
        if _release_verdict(candidate, board, path_store, verdict, err, config, fingerprint=fingerprint):
            out.write(verdict.getvalue())
            raise ValueError('resolve the release certification gaps first')
        size = (len(candidate.files) + 9) // 10
        if not 0 < size <= candidate.batch_limit:
            raise ValueError('the sample must fit the existing named test limit')
        seed = random.randrange(_MAX_SEED) if seed is None else seed
        paths = sorted(random.Random(seed).sample(sorted(candidate.files), size))
        selected = set(paths)
        expected = {path: board[_CERTIFICATION_KEY][path]['nodes'] for path in paths}
        print(f'release spot check: {candidate.head} host {candidate.host} '
              f'Python {candidate.python} seed {seed}', file=out, flush=True)
        for path in paths:
            print(f'  sampled {test_graph._safe(path)}', file=out)
        candidate.verify()
        if candidate.origin(environment_fingerprint(candidate.root, config=config)) != origin:
            raise ValueError('the release environment changed before execution')
        receipts = {}
        release = _release_support()
        for backend, files in _plugin_batches(paths, config).items():
            code, raw = _launch_plugin(backend, candidate.root, files, config=config, certificate=True,
                                       fingerprint=fingerprint, shuffle_seed=seed)
            candidate.verify()
            if candidate.origin(environment_fingerprint(candidate.root, config=config)) != origin:
                raise ValueError('the release environment changed during execution')
            folded, why = _fold_plugin(backend, candidate.root, files, code, raw, config=config)
            if code != 0 or folded is None:
                raise ValueError(why or f'{backend} exited with status {code}')
            receipts.update(_plugin_receipts(release, backend, candidate, raw, files,
                                             {path: expected[path] for path in files}, origin, config=config))
        if set(receipts) != selected:
            raise ValueError('accepted outcomes are incomplete for the sampled files')
        if not any(len(row['nodes']) > len(row['skips']) for row in receipts.values()):
            raise ValueError('no sampled test call passed')
        candidate.verify()
    except (OSError, RuntimeError, ValueError, MemoryError, ImportError, KeyError) as error:
        print(f'release spot check refused: {test_graph._safe(str(error))}', file=err)
        return 1
    for path in paths:
        row = receipts[path]
        count, skipped = len(row['nodes']), len(row['skips'])
        print(f'  {test_graph._safe(path)}: {count} collected, '
              f'{count - skipped} passed, {skipped} skipped', file=out)
        for node, reason in sorted(row['skips'].items()):
            print(f'    skip {test_graph._safe(node)}: {test_graph._safe(reason)}', file=out)
    print(f'release spot check: PASS ({size} files)', file=out)
    return 0


_RUN_TOTALS = {}  # the last printed run's counts, summed file time, and launch state; read by _log_run


def _run_identity():
    """The run identity that ``intent.py stage`` records here, or None when none resolves or the intent engine is absent."""
    try:
        from _intent import identity
        return identity.stage_fingerprint()
    except (ImportError, ValueError, OSError, RuntimeError):
        return None


def _log_run(root, started, ended, exit_status):
    """Append one JSON line for a graph run to the store's local runs log, never committed.

    The line holds the start and end (seconds since the epoch), the exit status, the run identity or
    null, and the test-file count and summed file seconds, or null when the run reported none. The archive
    reads it for the plan's Test time. Only a run that started pytest is logged, and logging never creates
    the store folder. A store that cannot be written records nothing, and the run's result is never changed.
    """
    try:
        if not _RUN_TOTALS.get('launched'):
            return
        pathStore = find_store(root)
        if pathStore is None or not pathStore.is_dir():
            return
        record = {'start': started, 'end': ended, 'status': exit_status, 'run': _run_identity(),
                  'files': _RUN_TOTALS.get('files'), 'seconds': _RUN_TOTALS.get('seconds')}
        with open(pathStore / 'runs.jsonl', 'a', encoding='utf-8') as handle:
            handle.write(json.dumps(record, sort_keys=True) + '\n')
    except (OSError, ValueError, RuntimeError):
        return


def main(argv=None, out=None, err=None, start=None):
    """Run the command line; return the exit status.

    Every command first reads the ``[tool.test_graph]`` table (``test_graph.load_config``, from ``start``,
    default this file's folder); a missing or bad table is status 2, before the store is looked at.

    ``status`` prints each test file's state and writes nothing, not even the
    store folder. Status 0: printed (an empty graph says so); 2: usage or an
    unexpected failure; 3: the store was refused (not a repository, not its top folder, a link).

    ``roster ...`` passes its arguments to the test roster module (``check``, ``list``, ``cert-files``,
    ``release-only``) and refuses when ``pyproject.toml`` has no ``[tool.test_graph_roster]`` table.

    ``certify`` says whether the tree is releasable from the records, without running a test (see
    ``certify_command``). ``run [--full] [--retry] [--spot N [--seed S]] [-n N]`` selects, runs and
    records (see ``run_command``). ``--files PATH ...`` bounds the run to named files and eligible canaries.
    Status 0: every
    file this command started passed or skipped, or it started none; 1: a file it started failed; 2: usage or an unexpected failure; 4: nothing was
    recorded (store refused, write failed, the run was discarded, an environment not accepted).
    Status 3: a plain run on an empty graph, refused (the store folder is not made for it).
    """
    out = sys.stdout if out is None else out
    err = sys.stderr if err is None else err
    parser = argparse.ArgumentParser(prog='test_graph_run', description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='verb', required=True)
    sub.add_parser('status', help='show which test files are green, stale or failed')
    parserCertify = sub.add_parser('certify', help='say from the records whether this tree is releasable; runs no test')
    parserCertify.add_argument('--release', action='store_true', help='check exact release certification receipts')
    parserRoster = sub.add_parser('roster', help='list or check Cairn’s test roster: '
                                  'check, list [TIER] [--json], cert-files [--host H], release-only [--host H]')
    parserRoster.add_argument('rest', nargs=argparse.REMAINDER, help='the roster module’s own arguments')
    parserRun = sub.add_parser('run', help='run the test files that are not green and record the results')
    selection = parserRun.add_mutually_exclusive_group()
    selection.add_argument('--full', action='store_true', help='run every ordinary test file or build the first release roster')
    selection.add_argument('--files', nargs='+', metavar='PATH',
                           help='run only these tracked tests (root-relative paths with /) and required canaries')
    selection.add_argument('--release-spot-check', action='store_true',
                           help='shuffle one 10 percent sample of this host’s green release files')
    parserRun.add_argument('--retry', action='store_true', help='also rerun the files that failed or skipped at this content')
    parserRun.add_argument('--preview', action='store_true', help='show the launch preparation without running or writing')
    parserRun.add_argument('--resume', action='store_true', help='validate and resume previously saved ordinary work')
    parserRun.add_argument('--maintainer-approved', type=int, default=None, metavar='N',
                           help='the number of test files in the Maintainer\'s approval of this host and exact list '
                                '(over the routine limit, the whole graph, or --full)')
    parserRun.add_argument('-n', dest='workers', type=int, default=None, help='xdist workers, 1 to 64')
    parserRun.add_argument('--spot', type=int, default=None, help='also rerun N green files chosen at random, 1 to 50')
    parserRun.add_argument('--seed', type=int, default=None, help='repeat a spot check using its recorded seed')
    parserRun.add_argument('--certification', action='store_true', help='record release certification evidence')
    parserRun.add_argument('--collect-roster', action='store_true', help='collect the exact release roster')
    parserRun.add_argument('--cross-platform', action='store_true',
                           help='filter the requested files and canaries to this host’s test roster')
    parserRun.add_argument('--new-environment', action='store_true',
                           help='run although the environment differs from the accepted one; the canary runs first')
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else 2
    release_spot = getattr(args, 'release_spot_check', False)
    if release_spot and (args.retry or args.preview or args.resume or args.maintainer_approved is not None
                         or args.workers is not None or args.spot is not None
                         or args.certification or args.collect_roster or args.cross_platform):
        print('usage: --release-spot-check may only be combined with --seed', file=err)
        return 2
    candidate = None
    pathStart = Path(__file__).resolve().parent if start is None else Path(start).resolve()
    try:
        if release_spot or getattr(args, 'release', False) or getattr(args, 'certification', False):
            directory = pathStart.parent if pathStart.is_file() else pathStart
            top = test_graph._run_git(directory, ['rev-parse', '--show-toplevel'])
            if top.returncode or not top.stdout:
                raise ValueError('the certification checkout does not identify a Git root')
            candidate = _release_support().open_candidate(Path(os.fsdecode(top.stdout.rstrip(b'\r\n'))))
        config = test_graph.load_config(pathStart)
        if candidate is not None and config['root'].resolve() != candidate.root:
            raise ValueError('the graph settings belong to a different checkout')
        if args.verb == 'run':
            _plugin_module(config)  # a tool folder that is no module path is refused before the store is touched
    except (ValueError, OSError, RuntimeError) as error:
        print(f'refused: {test_graph._safe(str(error))}', file=err)
        return 2
    root = config['root']
    if args.verb == 'roster':
        try:
            roster = _roster(root)
            if roster is None:
                raise ValueError('this check requires Cairn’s test roster')
            return roster.main(args.rest, config=root / 'pyproject.toml', test_dir=root / 'tests', root=root,
                               out=out, err=err)
        except SystemExit as stop:
            return stop.code if isinstance(stop.code, int) else 2
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'refused: {test_graph._safe(str(error))}', file=err)
            return 2
    if args.verb == 'run' and not release_spot:
        if args.certification and (args.preview or args.resume or args.maintainer_approved is not None):
            print('usage: ordinary preview, resume and approval options cannot be used for certification', file=err)
            return 2
        if args.resume and (args.full or args.retry or args.spot is not None or args.workers is not None):
            print('usage: --resume uses the saved run options', file=err)
            return 2
        if args.workers is not None and not 1 <= args.workers <= 64:
            print('usage: -n must be from 1 to 64', file=err)
            return 2
        if args.maintainer_approved is not None and not 1 <= args.maintainer_approved <= _MAX_PATHS:
            print(f'usage: --maintainer-approved takes the approved number of test files, 1 to {_MAX_PATHS}',
                  file=err)
            return 2
        if args.spot is not None and not (1 <= args.spot <= _MAX_SPOT and not args.full):
            print(f'usage: --spot must be from 1 to {_MAX_SPOT}, and not with --full',
                  file=err)
            return 2
        if args.files is not None and args.spot is not None:
            print('usage: --files excludes --spot', file=err)
            return 2
        if args.collect_roster and not args.certification:
            print('usage: --collect-roster requires --certification', file=err)
            return 2
        if args.cross_platform and (args.files is None or args.certification):
            print('usage: --cross-platform requires --files; certification uses the host roster automatically', file=err)
            return 2
        if args.certification and ((args.files is None and not args.full) or args.spot is not None
                                   or args.workers is not None or (args.full and args.collect_roster)):
            print('usage: --certification requires --files or --full and excludes --spot and -n; '
                  '--collect-roster requires --files', file=err)
            return 2
        if args.seed is not None and not (args.spot is not None and 0 <= args.seed < _MAX_SEED):
            print(f'usage: --seed goes with --spot and is from 0 to {_MAX_SEED - 1}', file=err)
            return 2
        _RUN_TOTALS.clear()
        started, exit_status = time.time(), 2
        try:
            if candidate is not None:
                exit_status = run_command(root, args.full, args.workers, out, err, args.retry, args.spot, args.seed,
                                          config=config, named=args.files, candidate=candidate,
                                          collect_roster=args.collect_roster)
            else:
                ordinary = dict(config, ordinaryNewEnvironment=args.new_environment,
                                ordinaryPlatform=_platform_files(root) if args.cross_platform else _host_roster(root),
                                ordinaryReleaseOnly=_release_only_files(root), ordinaryStrict=args.cross_platform)
                exit_status = _run_ordinary(root, args.full, args.workers, out, err, args.retry, args.spot, args.seed,
                                            config=ordinary, named=args.files, preview=args.preview,
                                            approved=args.maintainer_approved, resume=args.resume)
            return exit_status
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            reason = test_graph._safe(str(error)) if isinstance(error, ValueError) else type(error).__name__
            print(f'run failed: {reason}', file=err)
            return 2
        finally:
            if not args.preview:
                _log_run(root, started, time.time(), exit_status)
    try:
        pathStore = find_store(root)
        if pathStore is None:
            print('refused: no usable store for this repository', file=err)
            return 3
        board = read_board(pathStore, pytest_hash(root, config=config), config=config)
        if not release_spot and candidate is None:
            config = dict(config, ordinaryPlatform=_host_roster(root))
        if release_spot:
            if args.seed is not None and not 0 <= args.seed < _MAX_SEED:
                print(f'usage: --seed is from 0 to {_MAX_SEED - 1}', file=err)
                return 2
            return _run_release_spot_check(candidate, board, pathStore, args.seed, out, err, config=config)
        if args.verb == 'certify':
            if candidate is not None:
                return _release_verdict(candidate, board, pathStore, out, err, config)
            return certify_command(root, board, pathStore, out, err, config=config)
        if not board['seq']:
            reason = _board_file_reason(pathStore, config=config)
            reason = f'; {reason}' if reason else ''
            print('the graph is empty: nothing has been recorded for this repository and its pytest settings'
                  f'{_older_board_note(pathStore, config)}{reason}', file=out)
            return 0
        with test_graph._reuse_source_analysis():
            tree, ids = test_graph.read_worktree(root, config)
            config = _with_skip_mark_leftout(tree, config)
            render_board(_on_host(board_report(board, tree, ids, config=config), config), out,
                         codeLabel='package' if config['packagePrefix'] else 'code-root')
        if config.get('ordinaryLeftOut'):
            print(f"{len(config['ordinaryLeftOut'])} test file(s) left out by this platform's skip mark", file=out)
        misses = board.get(_MISS_KEY, [])
        if misses:
            print(f'misses: {len(misses)} stored, newest first (files that were green and failed):', file=out)
            _print_misses(misses[::-1][:_SHOWN_MISSES], out)
            if len(misses) > _SHOWN_MISSES:
                print(f'  ({len(misses) - _SHOWN_MISSES} older not shown)', file=out)
    except (OSError, RuntimeError, ValueError, MemoryError) as error:
        print(f'status failed: {type(error).__name__}', file=err)
        return 2
    return 0


def _bound_interpreter():
    """The interpreter this worktree is bound to (``dev/tools/session.py``), or None."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import session
        with contextlib.redirect_stderr(io.StringIO()):
            path, source = session._resolve_interpreter(Path.cwd().resolve())
    except Exception:  # no session tool or no worktree root: run as started
        return None
    finally:
        del sys.path[0]
    return path if source == 'local-env.json' else None


def _relaunch_under_binding():
    """Run under the bound interpreter when another one started this tool; None otherwise."""
    bound = None if os.environ.get('CAIRN_GRAPH_RELAUNCHED') else _bound_interpreter()
    if bound is None or Path(bound).resolve() == Path(sys.executable).resolve():
        return None
    print(f'test graph: running under the bound interpreter {bound} (started with {sys.executable})',
          file=sys.stderr)
    env = dict(os.environ, CAIRN_GRAPH_RELAUNCHED='1')
    return subprocess.run([bound, str(Path(__file__).resolve()), *sys.argv[1:]], env=env, check=False).returncode


if __name__ == '__main__':
    relaunched = _relaunch_under_binding()
    sys.exit(main() if relaunched is None else relaunched)
