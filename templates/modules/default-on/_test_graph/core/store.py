# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The test graph's shared store: one folder per repository, read with suspicion.

The store is ``test-graph/`` in the git common directory, so every worktree
of a repository shares it. Each host has a compact JSON file,
graph-<platform>.json. Its input names and digests are shared on disk and
read back as complete keys. Nothing from the store is executed or imported.

This module holds the store only: find it, read it, write it with a merge under the writer lock, keep each
result's own key, the saved facts, and the conversion of older store formats. The ``status`` report is in
``status.py``, the ``run`` command in ``run.py`` and the release check in ``release.py``.

Promises:
- A result stays green while its stored key matches today's, however many runs
  pass between. A failure at a different key does not block a later pass, and a
  record converted from an older store carries no commit.
"""

import contextlib
import json
import math
import os
import re
import stat
import sys
import time
from copy import deepcopy
from pathlib import Path

from . import formats, paths, trees
from .. import languages

# Bump when an older runner would misread a graph this code writes.
FORMAT = 14
_STORE_NAME = 'test-graph'
_FACTS_NAME = 'facts.json'
_LEGACY_STORES = ('promise-board-4', 'promise-board')
GRAPH_NAME = f'graph-{sys.platform}.json'
_STUB_FORMAT = 99
_WRITER_LOCK = 'writer.lock'  # shared by graph versions that write this store
_LOCK_TIMEOUT = 10.0  # seconds a writer waits for the store lock before it records nothing
# The older formats a writer translates itself (format 11 keeps full keys; format 12 indexes them and may hold
# release receipts; format 13 saves the skipped cases of a result and a settings-file hash beside the fingerprints;
# format 14 leaves that hash to the runner's identity; ``languages.FORMAT_13_NAMES`` holds the names format 13 used).
# Remove this conversion once every supported source release already writes format 14
# (the rule above _OWNER_MOVES in install/_scaffold/upgrade.py).
_CONVERTED_FROM = (11, 12, 13)
_OLD_RECEIPTS = 'certification'  # the release receipts a format-12 graph may hold; conversion drops them
BOARD_LIMIT = 16 * 1024 * 1024
_STUB_LIMIT = 4096
MAX_PATHS = 20000
MAX_FINGERPRINTS = 4
_REPLACE_PAUSE = 0.2
BLOB_ID = re.compile(r'[0-9a-f]{40}')
SNAPSHOT_NAME = re.compile(r'[0-9a-f]{64}')
_GENERATION = re.compile(r'[0-9a-f]{32}')
# A file's records: a pass, a failure, or "skip" (every collected test skipped: not a pass, not a failure).
_OUTCOMES = ('pass', 'fail', 'skip')
_RECORD_KEYS = {'key', 'commit', 'seq', 'skipped', 'seconds', 'worktree'}
_SKIP_KEYS = {'outcome', 'phase', 'reason', 'source'}
_SKIP_OUTCOMES = ('skipped', 'xfailed', 'xpassed')
_BOARD_KEYS = {'format', 'seq', 'fingerprints', 'files', 'generation'}
_KEY_TABLE = 'keyTable'
_KEY_ENTRY_LIMIT = 500
_MAX_KEY_REFERENCES = 1_000_000  # bounds both the table and all expanded key entries
# The miss log: an optional top-level key (a graph without it is valid); display data only, never a path or argument.
MISS_KEY = 'misses'
_MISS_KEYS = {'path', 'seq', 'commit', 'worktree', 'changed', 'more'}
_MAX_MISSES = 50
MAX_MISS_DEFS = 50
# The environment fingerprint. A fingerprint stored before ``config`` existed has only the first three parts, is still
# valid, and never matches the current one, so the first run after the change makes one canary (accepted and expected),
# then stores the new kind.
# ``config`` (format 5) is the hash of the validated ``[tool.test_graph]`` table without its clerical keys
# (``config.settings_hash``): an edit of any other key runs the canary. ``python`` is the tools' Python major.minor.
# Each runner's own identity (its program, its settings, a project Python) sits in ``programs`` as ``@runner:<name>``.
# The ``deps`` part ignores blank and comment-only lines of environment.yml, so a comment edit runs no canary.
_OLD_ENVIRONMENT_KEYS = ('deps', 'python', 'programs')
ENVIRONMENT_KEYS = (*_OLD_ENVIRONMENT_KEYS, 'config')
MAX_SPOT = 50
MAX_SEED = 2 ** 32


def is_plain(pathItem, pathParent):
    """Return True unless ``pathItem`` is a symlink or junction, or resolves outside ``pathParent``.

    A path that does not exist is plain. The check is the session kernel's ``assert_not_linked``.

    Promises:
    - Return True when ``pathItem`` is not a link or junction and stays inside ``pathParent``, as the session
      kernel's ``assert_not_linked`` checks; a path that does not exist is plain.
    - Return False otherwise.
    """
    kernel = paths.session_kernel()
    try:
        kernel.assert_not_linked(pathItem, pathParent)
    except kernel.LifecycleError:
        return False
    return True


def store_is_plain(pathStore):
    """Return True if the store folder is plain and inside the common directory.

    Check again before publishing because a run can take time and the
    store can be swapped meanwhile.

    Promises:
    - Return True when the store folder is plain (``is_plain``) inside the Git common directory that holds it; False
      otherwise.
    """
    pathCommon = Path(pathStore).parent
    return is_plain(Path(pathStore), pathCommon)


def find_store(root, create=False):
    """Return the store folder for the repository at ``root``, or None if it is refused.

    Git runs twice, through ``git_read``. The store is refused unless
    the repository's top folder is ``root`` and the common directory holds
    ``HEAD`` and ``objects``.

    Promises:
    - Resolve ``test-graph/`` in the verified common Git directory shared by
      this repository's worktrees. Refuse a linked folder.
    - Create the folder only when requested. Leave earlier folders in place.

    Parameters
    ----------
    root : pathlib.Path
        The worktree root.
    create : bool, optional
        Create ``test-graph/`` when absent.

    Returns
    -------
    pathlib.Path or None
        The store folder.
    """
    root = Path(root)
    git = trees.git_reader()
    common = git.run_git(str(root), ('rev-parse', '--path-format=absolute', '--git-common-dir'))
    top = git.run_git(str(root), ('rev-parse', '--show-toplevel'))
    if not (common.ok and top.ok):
        return None
    try:
        lines = common.stdout.decode('utf-8').splitlines(), top.stdout.decode('utf-8').splitlines()
    except UnicodeDecodeError:
        return None
    if len(lines[0]) != 1 or len(lines[1]) != 1:
        return None
    pathCommon, pathTop = Path(lines[0][0]), Path(lines[1][0])
    if pathTop.resolve() != root.resolve():
        return None
    if not ((pathCommon / 'HEAD').is_file() and (pathCommon / 'objects').is_dir()):
        return None
    pathStore = pathCommon / _STORE_NAME
    if not is_plain(pathStore, pathCommon):
        return None
    if create:
        pathStore.mkdir(exist_ok=True)
        if not (is_plain(pathStore, pathCommon) and pathStore.is_dir()):
            return None
    return pathStore


def valid_path(path, roots=None, *, config):
    """Return True for a path the store may hold.

    It must start with one of ``roots`` (default: every prefix of ``config['kinds']``, each ending
    in ``/``) or, with the default roots, exactly match a configured root file. It must hold
    no backslash, no ``::``, no empty, ``.`` or ``..`` part, be printable (so it
    encodes to UTF-8) and be at most 400 characters. Whether it is also a test file is a separate
    rule (``paths.is_test_file``, fixed to the tests root of ``config``) that every ``files`` and ``misses``
    path must meet too.

    Promises:
    - Return True only for text of at most 400 printable characters under one of ``roots`` (default: the configured
      roots, or exactly a configured root file) with no backslash, ``::``, or empty, ``.`` or ``..`` part.
    """
    return (
        isinstance(path, str) and len(path) <= 400 and path.isprintable()
        and (path.startswith(tuple(config['kinds']) if roots is None else roots)
             or (roots is None and path in config['rootFiles']))
        and '\\' not in path and '::' not in path
        and all(part not in ('', '.', '..') for part in path.split('/'))
    )


def is_count(value):
    """Return True for a non-negative integer that is not a bool."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


_MAX_RECORDS = 3  # records of one outcome a file keeps, each for a different key


def _valid_commit(value):
    """Return True for the commit a record ran at: 40 lowercase hex characters, or '' when it is unknown."""
    return isinstance(value, str) and (value == '' or BLOB_ID.fullmatch(value) is not None)


def _valid_key(key):
    """Return True for a result key: entry name to text, as ``keys.result_keys`` makes one."""
    return (isinstance(key, dict) and 0 < len(key) <= MAX_PATHS
            and all(isinstance(name, str) and len(name) <= _KEY_ENTRY_LIMIT and isinstance(value, str)
                    and len(value) <= 200 for name, value in key.items()))


def _valid_board(board, *, config):
    """Return True only if the shape of the expanded graph is valid."""
    return not board_refusal(board, config=config)


def board_refusal(board, *, config):
    """Return a fixed reason if an expanded graph is unusable, else an empty string.

    Well-formed ordinary records and misses from another worktree's test
    roots are dropped here. They do not invalidate the rest of the graph.

    Promises:
    - Return a fixed reason when an expanded graph is unusable (malformed fields, text that is not UTF-8, paths or
      records outside the rules), else ``''``.
    - Drop well-formed ordinary records and misses from another worktree's test roots, which do not make the rest
      unusable.
    """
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
    allowed = _BOARD_KEYS | {MISS_KEY}
    if not (isinstance(board, dict) and _BOARD_KEYS <= set(board) <= allowed):
        return 'the top-level keys are not the keys of a graph'
    if type(board['format']) is not int or board['format'] != FORMAT:
        return 'the format number is not one this tool reads'
    if not (is_count(board['seq'])
            and isinstance(board['generation'], str) and _GENERATION.fullmatch(board['generation'])):
        return 'the sequence number or the generation token is malformed'
    fingerprints = board['fingerprints']
    if not isinstance(fingerprints, list) or len(fingerprints) > MAX_FINGERPRINTS:
        return 'the environment records are malformed or too many'
    for fingerprint in fingerprints:
        if not (isinstance(fingerprint, dict)
                and set(fingerprint) in ({*_OLD_ENVIRONMENT_KEYS, 'seq'}, {*ENVIRONMENT_KEYS, 'seq'})
                and is_count(fingerprint['seq']) and fingerprint['seq'] <= board['seq']
                and all(isinstance(fingerprint[key], str) and len(fingerprint[key]) <= 4096
                        for key in _OLD_ENVIRONMENT_KEYS)
                and all(isinstance(fingerprint[key], str) and SNAPSHOT_NAME.fullmatch(fingerprint[key])
                        for key in ('config',) if key in fingerprint)):
            return 'an environment record is malformed'
    files = board['files']
    if not isinstance(files, dict) or len(files) > MAX_PATHS:
        return 'the file records are malformed or too many'
    for path in list(files):
        if valid_path(path, ('',), config=config) and not paths.is_test_file(path, config):
            del files[path]
    for path, entry in files.items():
        if not (valid_path(path, config=config) and paths.is_test_file(path, config)
                and isinstance(entry, dict) and set(entry) <= set(_OUTCOMES)):
            return 'a file record has a bad path or outcome'
        for records in entry.values():
            if not (isinstance(records, list) and 1 <= len(records) <= _MAX_RECORDS
                    and all(isinstance(record, dict) for record in records)):
                return "a file's result records are malformed"
            for record in records:
                if not ((set(record) == _RECORD_KEYS or set(record) == _RECORD_KEYS | {'skips'}
                         and valid_skips(path, record['skips'], record['skipped']))
                        and _valid_key(record['key']) and _valid_commit(record['commit'])
                        and is_count(record['seq'])
                        and record['seq'] <= board['seq'] and is_count(record['skipped'])
                        and isinstance(record['seconds'], (int, float))
                        and not isinstance(record['seconds'], bool)
                        and math.isfinite(record['seconds']) and record['seconds'] >= 0
                        and isinstance(record['worktree'], str) and len(record['worktree']) <= 200):
                    return 'a result record is malformed'
    misses = board.get(MISS_KEY, [])
    if not (isinstance(misses, list) and len(misses) <= _MAX_MISSES):
        return 'the miss log is malformed or too long'
    misses[:] = [miss for miss in misses
                 if not (isinstance(miss, dict) and isinstance(miss.get('path'), str)
                         and valid_path(miss['path'], ('',), config=config)
                         and not paths.is_test_file(miss['path'], config))]
    for miss in misses:
        if not (isinstance(miss, dict) and set(miss) == _MISS_KEYS
                and valid_path(miss['path'], config=config) and paths.is_test_file(miss['path'], config)
                and is_count(miss['seq']) and miss['seq'] <= board['seq'] and is_count(miss['more'])
                and _valid_commit(miss['commit'])
                and isinstance(miss['worktree'], str) and len(miss['worktree']) <= 200
                and isinstance(miss['changed'], list) and len(miss['changed']) <= MAX_MISS_DEFS
                and all(isinstance(item, list) and len(item) == 3
                        and isinstance(item[0], str) and len(item[0]) <= 400
                        and isinstance(item[1], str) and len(item[1]) <= 200
                        and isinstance(item[2], bool) for item in miss['changed'])):
            return 'a miss entry is malformed'
    return ''


def valid_skips(path, skips, skipped):
    """Return True if a record's saved skips name exactly ``skipped`` cases of ``path`` in the saved shape."""
    return (isinstance(skips, dict) and 0 < len(skips) == skipped
            and all(isinstance(node, str) and node.startswith(path + '::') and len(node) <= 2048
                    and isinstance(detail, dict) and set(detail) == _SKIP_KEYS
                    and detail['outcome'] in _SKIP_OUTCOMES and detail['phase'] in ('setup', 'call', None)
                    and (detail['reason'] is None or isinstance(detail['reason'], str) and len(detail['reason']) <= 4096)
                    and (detail['source'] is None or isinstance(detail['source'], dict) and len(detail['source']) <= 3)
                    for node, detail in skips.items()))


def empty_board():
    """Return a graph with no records.

    Promises:
    - Return a graph of the current format with sequence 0, no fingerprints, no files and a fresh random generation.
    """
    return {
        'format': FORMAT, 'seq': 0,
        'fingerprints': [], 'files': {}, 'generation': os.urandom(16).hex(),
    }


class StoredBoardError(ValueError):
    """A saved graph that must be left intact.

    Promises:
    - Mark a saved graph that must be left intact; it is a ``ValueError``, so callers that refuse bad values also
      refuse it.
    """


class _PublishRefused(Exception):
    """A check just before the graph file is replaced refused; the old file stays."""


def read_json(pathFile, limit, *, refuse_large=False):
    """Return the parsed JSON of a plain regular file, or None if it is missing or not acceptable.

    The file must be neither a link nor outside its folder, at most ``limit`` bytes (checked by
    the open file's size and again on the bounded read). Refuse invalid UTF-8,
    repeated keys and non-finite constants. With ``refuse_large``, report an
    oversized result separately from JSON that cannot be read.

    Promises:
    - Return the parsed JSON of a plain regular file inside its folder no longer
      than ``limit`` bytes.
    - Return None for a missing, linked, oversized, non-UTF-8 or invalid file,
      duplicate keys or a non-finite constant.
    - With ``refuse_large``, raise instead of returning None when the file is over
      the limit.
    """
    kernel = paths.session_kernel()
    try:
        try:
            raw = kernel.read_regular_bytes(pathFile, limit, root=pathFile.parent)
        except kernel.RegularFileTooLarge:
            if refuse_large:
                raise StoredBoardError(f'the graph file exceeds the {limit}-byte read limit; '
                                        'set it aside before rebuilding') from None
            return None
        return formats.load_json(raw, limit)
    except StoredBoardError:
        raise
    except (OSError, ValueError, RecursionError, MemoryError, UnicodeError, TypeError, kernel.LifecycleError):
        return None


def _legacy_result(pathBoard):
    """Name earlier evidence when the canonical file is absent."""
    pathStore = pathBoard.parent
    oldName = pathBoard.name.replace('graph-', 'board-', 1)
    for folder in (pathStore.name, *_LEGACY_STORES):
        earlierStore = pathStore.parent / folder
        if not (is_plain(earlierStore, pathStore.parent) and earlierStore.is_dir()):
            continue
        if folder != pathStore.name and os.path.lexists(earlierStore / pathBoard.name):
            return f'{folder}/{pathBoard.name}'
        earlier = earlierStore / oldName
        if os.path.lexists(earlier):
            stub = read_json(earlier, _STUB_LIMIT)
            if stub != {'format': _STUB_FORMAT, 'movedTo': pathBoard.name} or type(stub['format']) is not int:
                return f'{folder}/{oldName}'
    return ''


def _legacy_reason(name, version=None):
    detail = f' (format {version})' if version is not None else ''
    return f'earlier graph at {name}{detail}; set it aside and rebuild'


def read_store_file(pathBoard, *, for_write=False):
    """Read the canonical file and report an unavailable or incompatible graph.

    Promises:
    - Return ``(graph, reason)``: the parsed graph, with ``''`` when it is usable, or a fixed reason when it is
      missing, unreadable, older, newer or due for conversion.
    - With ``for_write``, raise ``StoredBoardError`` instead of returning a reason for a graph a writer must not
      touch.
    """
    if not os.path.lexists(pathBoard):
        name = _legacy_result(pathBoard)
        if name and for_write:
            raise StoredBoardError(_legacy_reason(name))
        return None, _legacy_reason(name) if name else 'no graph file is stored for this host'
    try:
        board = read_json(pathBoard, BOARD_LIMIT, refuse_large=True)
    except StoredBoardError as error:
        if for_write:
            raise
        return None, str(error)
    version = board.get('format') if isinstance(board, dict) else None
    reason = ''
    if type(version) is int and version > FORMAT:
        reason = f'the graph file was written by newer tool code (format {version}); use that code'
    elif type(version) is int and version in _CONVERTED_FROM:
        reason = f'the graph file is format {version}; the next run converts it (backup kept)'
    elif type(version) is int and 3 <= version < FORMAT:
        reason = _legacy_reason(f'{pathBoard.parent.name}/{pathBoard.name}', version)
    if reason and for_write:
        raise StoredBoardError(reason)
    if board is None:
        reason = 'the graph file cannot be read (a link, too large, not strict UTF-8 JSON, or a repeated key)'
    return board, reason


def _is_converted_format(board):
    return isinstance(board, dict) and type(board.get('format')) is int and board['format'] in _CONVERTED_FROM


def _without_unnamed_skips(board, config):
    """Drop each Python record that counts skipped cases without naming them; its file then shows stale."""
    files = {}
    for path, entry in board['files'].items():
        backend = paths.test_plugin(path, config)
        files[path] = entry if backend != 'python' else {
            outcome: kept for outcome, records in entry.items()
            if (kept := [record for record in records
                         if not (isinstance(record, dict) and record.get('skipped') and not record.get('skips'))])}
    return {**board, 'files': {path: entry for path, entry in files.items() if entry}}


def _runner_names_of_old_graph(board):
    """Translate a format-13 graph's environment records by ``languages.FORMAT_13_NAMES``.

    The old settings-file hash and the record of a project without the old runner go; the old runner record is renamed.
    """
    names = languages.FORMAT_13_NAMES
    board.pop(names['settings_hash'], None)
    for fingerprint in board.get('fingerprints', ()):
        if not isinstance(fingerprint, dict):
            continue
        fingerprint.pop(names['settings_hash'], None)
        try:
            programs = json.loads(fingerprint['programs'])
        except (KeyError, TypeError, ValueError):
            continue
        if not isinstance(programs, dict):
            continue
        programs.pop(names['dropped_runner'], None)
        old, new = names['renamed_runner']
        if old in programs:
            programs[new] = programs.pop(old)
        fingerprint['programs'] = json.dumps(programs, sort_keys=True, separators=(',', ':'))
    return board


def _convert_format(pathStore, *, config, err):
    """Translate a format-11, -12 or -13 graph to the current format in place. The caller holds the writer lock.

    Promises:
    - Keep the original bytes as ``graph-<platform>.format-<N>.json`` beside the graph, created only
      when that name is free, before the graph is replaced.
    - Drop format 12's release receipts, and each Python result that counts skipped cases without naming
      them, so that file shows stale until it runs again; keep every other result.
    - Check the translation with the reader ``status`` uses before it replaces the file. A translation
      that fails a check, or a backup name already taken, leaves the saved file as it was.
    """
    pathBoard = Path(pathStore) / GRAPH_NAME
    board, _ = read_store_file(pathBoard)
    if not _is_converted_format(board):
        return False
    version = board['format']
    backup = pathBoard.with_name(f'{pathBoard.stem}.format-{version}.json')
    try:
        original = paths.session_kernel().read_regular_bytes(pathBoard, BOARD_LIMIT, root=pathBoard.parent)
        translated = {key: value for key, value in board.items() if key != _OLD_RECEIPTS}
        translated['format'] = FORMAT
        if version in (12, 13):  # both index their keys in one table
            translated = expand_board(translated)
        translated = _runner_names_of_old_graph(deepcopy(translated))
        translated = _without_unnamed_skips(translated, config)
        if not _valid_board(translated, config=config):
            raise ValueError(f'the format {version} graph did not pass its own checks')
        raw = json.dumps(_compact_board(translated), sort_keys=True, allow_nan=False,
                         separators=(',', ':')).encode('utf-8')
        if len(raw) > BOARD_LIMIT:
            raise ValueError(f'the translated graph would exceed the {BOARD_LIMIT}-byte read limit')
        checked = expand_board(formats.load_json(raw, BOARD_LIMIT))
        if checked != translated or not _valid_board(checked, config=config):
            raise ValueError('the translated graph did not read back unchanged')
    except (AttributeError, KeyError, TypeError, ValueError, RuntimeError, MemoryError, OSError,
            UnicodeError) as error:  # RuntimeError: also the kernel's LifecycleError for a link or a changed file
        raise StoredBoardError(f'the format {version} graph was not converted ({error}); the saved file is unchanged') from error
    try:
        with open(backup, 'xb') as handle:
            handle.write(original)
    except FileExistsError as error:
        raise StoredBoardError(f'the backup name {backup.name} is taken; move that file aside and run again') from error
    except OSError as error:
        backup.unlink(missing_ok=True)
        raise StoredBoardError(f'the backup could not be written ({type(error).__name__}); nothing changed') from error
    try:
        paths.session_kernel().write_replacing(pathBoard, raw, mode=0o600)
    except OSError as error:
        raise StoredBoardError(f'the converted graph could not replace the saved file ({type(error).__name__}); '
                                f'the original is kept as {backup.name}') from error
    print(f'converted the graph from format {version} to format {FORMAT}; the original is kept as {backup.name}',
          file=err)
    return True


def convert_saved_graph(root, *, config, err):
    """Convert the repository's saved graph from an older format now, the way the next run would.

    Promises:
    - Use the run's own conversion: the original is kept as a backup and no test starts. A current or absent graph,
      or a repository with no usable store, is left alone.
    - Raise ``ValueError`` with the reason when the conversion is refused; the saved file is then unchanged.
    """
    pathStore = find_store(root)
    if pathStore is not None:
        translate_stored_graph(pathStore, config=config, err=err)


def translate_stored_graph(pathStore, *, config, err):
    """Translate a format-11, -12 or -13 graph before a writing command reads it. Other formats are left alone.

    The writer lock is taken only when the saved graph has a format this converts.

    Promises:
    - Convert a saved format 11, 12 or 13 graph to the current format under the writer lock; leave any other graph
      untouched without taking the lock.
    - Raise ``StoredBoardError`` when the lock is refused or the conversion fails, leaving the saved file as it was.
    """
    board, _ = read_store_file(Path(pathStore) / GRAPH_NAME)
    if not _is_converted_format(board):
        return
    try:
        with _writer_lock(pathStore):
            _convert_format(pathStore, config=config, err=err)
    except _LockRefused as error:
        raise StoredBoardError(str(error)) from error


def _map_result_keys(board, transform):
    """Transform only saved input keys, leaving other evidence fields alone."""
    files = {}
    for path, entry in board['files'].items():
        files[path] = {}
        for outcome, records in entry.items():
            if not isinstance(records, list):
                raise ValueError('a file has malformed result records')
            files[path][outcome] = [{**record, 'key': transform(record['key'])} for record in records]
    return {**board, 'files': files}


def _compact_board(board):
    """Encode complete keys from the validated graph using one shared table."""
    entries = {}
    references = 0

    def encode(key):
        nonlocal references
        references += len(key)
        if references > _MAX_KEY_REFERENCES:
            raise ValueError('too many result key references')
        return [entries.setdefault(pair, len(entries)) for pair in key.items()]

    compact = _map_result_keys(board, encode)
    compact[_KEY_TABLE] = list(entries)
    return compact


def expand_board(board):
    """Validate key references and expand them to complete input keys.

    Promises:
    - Return the graph with every result key reference expanded to its complete input key.
    - Raise ``ValueError`` for another format, a malformed or overlong key table, or a reference the table does not
      hold.
    """
    if not (isinstance(board, dict) and type(board.get('format')) is int and board['format'] == FORMAT):
        raise ValueError('the format number is not one this tool reads')
    table = board.get(_KEY_TABLE)
    if not isinstance(table, list) or len(table) > _MAX_KEY_REFERENCES:
        raise ValueError('the result key table is malformed or too long')
    pairs = set()
    for pair in table:
        if not (isinstance(pair, list) and len(pair) == 2
                and isinstance(pair[0], str) and len(pair[0]) <= _KEY_ENTRY_LIMIT
                and isinstance(pair[1], str) and len(pair[1]) <= 200
                and all(value.isprintable() for value in pair)):
            raise ValueError('a result key table entry is malformed')
        item = tuple(pair)
        if item in pairs:
            raise ValueError('the result key table repeats an entry')
        pairs.add(item)
    references = 0

    def decode(indices):
        nonlocal references
        if not isinstance(indices, list) or not 0 < len(indices) <= MAX_PATHS:
            raise ValueError('a result key has malformed references')
        references += len(indices)
        if references > _MAX_KEY_REFERENCES:
            raise ValueError('too many result key references')
        key = {}
        for index in indices:
            if type(index) is not int or not 0 <= index < len(table):
                raise ValueError('a result key references a missing entry')
            name, digest = table[index]
            if name in key:
                raise ValueError('a result key repeats an input name')
            key[name] = digest
        return key

    expanded = _map_result_keys(board, decode)
    del expanded[_KEY_TABLE]
    return expanded


def read_board(pathStore, *, config, refuse_newer=False):
    """Read a compact graph as complete keys, or return an empty graph.

    Promises:
    - Expand valid references into the complete keys of ordinary results.
    - Invalid or out-of-bounds references leave the graph empty. Preserve
      valid evidence when this checkout uses different test roots.
    - With ``refuse_newer``, report an incompatible format or oversized file
      instead of returning an empty graph for a caller about to write.
    """
    board, reason = read_store_file(Path(pathStore) / GRAPH_NAME, for_write=refuse_newer)
    if not reason:
        try:
            expanded = expand_board(board)
            if _valid_board(expanded, config=config):
                return expanded
        except (AttributeError, KeyError, TypeError, ValueError, RecursionError, MemoryError, OSError):
            pass
    return empty_board()


_KEPT_RECORDS = 3  # records of one outcome a file keeps, each for a different key


def save_run_results(board, keys, commit, seq, results, worktree):
    """Write each result as a record that carries its own key and the commit it ran at.

    ``keys`` maps a test file to its result key. A new record replaces any record
    of the same outcome with an equal key; a file keeps the newest few records of
    an outcome, each for a different key. A result with no key is not recorded,
    so its file stays stale and reruns. A result's ``skips`` (each skipped case's
    outcome, phase, reason and source) is saved with its record when the runner gave one.
    Call it only inside the graph's existing writer lock.
    """
    for path, result in results.items():
        if path not in keys:
            continue
        records = board['files'].setdefault(path, {}).setdefault(result['outcome'], [])
        records[:] = [record for record in records if record['key'] != keys[path]]
        record = {
            'key': dict(keys[path]), 'commit': commit, 'seq': seq, 'skipped': result['skipped'],
            'seconds': result['seconds'], 'worktree': worktree,
        }
        if result.get('skips'):
            record['skips'] = deepcopy(result['skips'])
        records.append(record)
        records.sort(key=lambda record: record['seq'])
        del records[:-_KEPT_RECORDS]


def merge_run(board, keys, commit, results, worktreeName, misses=()):
    """Apply one run's changes to ``board`` in place; return the run's ``seq``.

    Parameters
    ----------
    board : dict
        A graph from ``read_board``.
    keys : dict
        ``{test file: result key}`` computed from the tree as read before the run
        (``keys.result_keys``). Each result is stored with its file's key.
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
    save_run_results(board, keys, commit, seq, results, worktreeName)
    if misses:
        kept = board.get(MISS_KEY, [])
        for miss in misses:
            miss = dict(miss, seq=seq)
            if not any((old['path'], old['seq'], old['worktree']) == (miss['path'], seq, miss['worktree'])
                       for old in kept):
                kept.append(miss)
        board[MISS_KEY] = kept[-_MAX_MISSES:]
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
    kernel = paths.session_kernel()
    try:   # the lock is absent or a regular file, never a FIFO or a folder
        kernel.ordinary_path_components(pathLock, pathStore, leaf='regular', allow_missing=True)
        plain = store_is_plain(pathStore) and is_plain(pathLock, pathStore)
    except (OSError, kernel.LifecycleError):
        plain = False
    if not plain:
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
        if not (store_is_plain(pathStore) and is_plain(pathLock, pathStore)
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


def write_board(pathStore, change, err=None, *, config, prepare=None, published=None):
    """Re-read the graph, apply ``change`` to what was read, and replace the file.

    Promises:
    - Hold the store-wide lock across the fresh read, change and replacement.
      Save full per-file keys and tested commits through the shared key table.
    - Refuse a replacement that exceeds the reader's byte or expansion limits
      before preparing it. Leave incompatible or oversized saved files and
      earlier snapshot data in place.
    - A busy lock or failed replacement leaves the saved graph intact.

    Parameters
    ----------
    pathStore : pathlib.Path
        The store folder from ``find_store(root, create=True)``.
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
    pathBoard = pathStore / GRAPH_NAME
    if not store_is_plain(pathStore):
        print('nothing recorded: the store folder is not plain any more', file=err)
        return False

    checked = []

    def before_replace():
        if not store_is_plain(pathStore):
            raise _PublishRefused('the store folder is not plain any more')
        if os.path.isdir(pathBoard):
            raise _PublishRefused(f'a folder is at the graph file name {paths.display(str(pathBoard))}')
        read_store_file(pathBoard, for_write=True)
        if prepare is not None:
            prepare()
        read_store_file(pathBoard, for_write=True)
        checked.append(True)

    try:
        with _writer_lock(pathStore):
            _convert_format(pathStore, config=config, err=err)
            board = read_board(pathStore, config=config, refuse_newer=True)
            if change(board) is False:
                return False
            board['format'] = FORMAT
            refusal = board_refusal(board, config=config)
            if refusal:
                files = board.get('files') if isinstance(board, dict) else None
                named = sorted(path for path, entry in files.items() if isinstance(path, str)
                               and board_refusal({**board, 'files': {path: entry}}, config=config)
                               ) if isinstance(files, dict) else []
                where = f" in {', '.join(paths.display(path) for path in named[:5])}" if named else ''
                print(f'nothing recorded: the new graph did not pass its own checks: {refusal}{where}', file=err)
                return False
            try:
                compact = _compact_board(board)
            except ValueError as error:
                print(f'nothing recorded: {error}', file=err)
                return False
            raw = json.dumps(compact, sort_keys=True, allow_nan=False, separators=(',', ':')).encode('utf-8')
            if len(raw) > BOARD_LIMIT:
                print(f'nothing recorded: the new graph would exceed the {BOARD_LIMIT}-byte read limit', file=err)
                return False
            try:
                paths.session_kernel().write_replacing(pathBoard, raw, mode=0o600, before_replace=before_replace)
            except PermissionError:
                if not checked:  # refused before the replace was tried: the generic refusal below
                    raise
                print('nothing recorded: the graph file is in use', file=err)
                return False
            if published is not None:
                published()
            return True
    except _PublishRefused as error:
        print(f'nothing recorded: {error}', file=err)
        return False
    except StoredBoardError as error:
        print(f'nothing recorded: {error}', file=err)
        return False
    except _LockRefused as error:
        print(f'nothing recorded: {paths.display(str(error))}', file=err)
        return False
    except OSError as error:
        print(f'nothing recorded: {type(error).__name__}', file=err)
        return False


@contextlib.contextmanager
def persisted_facts(root, *, writable=True):
    """Attach ``facts.json`` persistence to the active ``reuse_source_analysis`` scope.

    Promises:
    - Reuse ``find_store(..., create=False)``, ``read_json``, ``_store_is_plain``, and ``write_replacing`` without creating ``.git/test-graph/``.
    - Ignore missing, corrupt, oversized, mismatched, or linked ``facts.json`` files and never fail a command on cache read or write errors.
    """
    cache = None
    try:
        data = None
        pathStore = find_store(root, create=False)
        if pathStore is not None and pathStore.is_dir() and store_is_plain(pathStore):
            data = read_json(pathStore / _FACTS_NAME, languages.FACTS_LIMIT)
        cache = languages.FactCache.from_data(
            data,
            python_version=languages.interpreter_version(),
        )
    except (OSError, ValueError, RuntimeError, TypeError, MemoryError):
        pass  # the command still has its in-memory analysis
    languages.attach_fact_cache(cache)
    try:
        yield cache
    finally:
        if writable and cache is not None and cache.dirty:
            try:
                _save_facts(root, cache)
            except (OSError, ValueError, RuntimeError, TypeError, _PublishRefused, MemoryError):
                pass  # a cache write cannot replace a command's result or error


def _save_facts(root, cache):
    """Write the cache only inside the existing plain store."""
    pathStore = find_store(root, create=False)
    if pathStore is None or not pathStore.is_dir() or not store_is_plain(pathStore):
        return
    raw = cache.to_bytes()
    if raw is None:
        return
    pathFacts = pathStore / _FACTS_NAME

    def before_replace():
        if not store_is_plain(pathStore):
            raise _PublishRefused('the store folder is not plain any more')
        if not is_plain(pathFacts, pathStore) or pathFacts.is_dir():
            raise _PublishRefused('facts file is linked or a folder')

    before_replace()
    paths.session_kernel().write_replacing(pathFacts, raw, mode=0o600, before_replace=before_replace)
