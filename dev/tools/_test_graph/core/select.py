# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Name tests whose declared promises or test inputs changed.

  python test_graph.py init
  python test_graph.py select [BASE [HEAD]]
  python test_graph.py replay --commits FILE [--junit FILE]

BASE and HEAD are git revisions or ``WORKTREE``; the defaults are ``HEAD`` and
``WORKTREE``. ``select`` prints one test path per line; what no test guards,
the broad cases and the paths it did not analyze go to stderr. ``replay``
runs ``select`` on each commit in FILE (one revision per line) against its
parent, and prints the test files each commit added or edited: selected when
the commit's package change selects them (their own edit does not count), else
missed, marked new or edited. ``--junit`` adds the seconds the selected files took.

This module reads source only through the language readers (``languages/``), which parse it and never import or
run it. It selects from the facts they return (``core/facts.py``). It reads Git only through the session kernel's
``git_read`` (offline, ignoring replace refs and the user's Git configuration, ``rev-parse``, ``ls-tree``,
``cat-file --batch``, ``ls-files``, ``diff-tree``), writes no file, and uses only the standard library. Every project name it uses
(folders, markers, the re-export and dispatch modules) comes from the ``[tool.test_graph]`` table that
``load_config`` reads once per command: it opens only the ``pyproject.toml`` files from the tool's folder up to
the folder that holds ``.git``, each only if a regular non-link file of at most 64 KiB, and parses them with
``tomllib`` as data, never running them.

Promises:
- ``select`` reports the guarded test paths for a revision or working-tree change,
  with unguarded, fallback and unanalyzed paths separately. An invalid revision,
  missing or invalid table, or unexpected error exits 2 with no selected paths.
- Declared roots select tests only when Python or Markdown promises change
  or their declarations cannot be verified. Guards identify the promise owner.
- ``replay`` compares each revision with its first parent, counting only changes
  to source roots. It reports which added or edited tests that change reaches.
- The selector never runs the source, Git helpers configured by the repository,
  or a shell. Environment variables cannot redirect it to another repository.
- A revision supplies its own tracked files. In the working tree, tracked roots
  and root files use the committed list and compare complete file content. Linked
  roots or parents are not followed, a missing tracked file reads as deleted, and
  unsafe or unreadable paths are omitted or represented without opening them.
- ``select_tests`` selects a test with a ``Guards:`` list for product code only
  through that list and promise callers; a test with no list through its
  reader's default links (imports, calls, includes); for support code under the
  tests root it follows exact imports, re-exports and fixtures for every test.
  A changed test body selects its own file.
- A parsed test guard-list edit selects that test alone; formatting that leaves
  the parsed declaration unchanged does not select it. A new test selects itself.
- A changed or lost function promise reaches its guards and the guards of its
  direct callers, a caller that loads the file by a literal path included. A
  top-of-file promise reaches the tests whose list names the file, and the
  tests with no list that reach it by their reader's links. An
  unreadable declaration withholds credit from tests whose promises cannot be compared.
- Data changes select exact file guards and explicit listed-folder guards as well
  as the existing name and import routes. Root files match complete names and are
  always data. Broad notebook selection follows declared promises and folder data.
- A folder guard (a Guards entry ending in ``/``) selects its test for an edit to
  any file under the folder, in code roots and data alike; ``coverage`` gives the
  same token the same edges.
- Edits to existing regular Markdown select only declared file or ancestor-directory
  guards. Added, deleted, unreadable and nonregular paths retain the data rules.
- ``load_config`` returns the validated repository table, its hash and resolved
  names. Values use portable paths and consistent spelling. Package-free tables
  require a code root and empty package settings. The table stays within its
  checkout and the tool refuses a link for a configured root file.
- ``result_keys`` gives each test file the hashes of what it guards and uses, built from the
  selector's own guard rules; no hash depends on ``ast.dump``.
- ``read_revision`` reads one commit's tree as ``select`` does, or returns None.
- ``init`` appends a complete default table to the repository's ``pyproject.toml``
  with one atomic write, keeping the rest of the file's text. It refuses a link or
  non-file, an existing table, or a repository without a ``tests/`` folder or a
  Python package folder, and writes nothing then.
- An optional ``pythonpath`` table key names folders (relative, inside the root,
  no links) that tests import from; a ``src/`` layout uses ``["src"]``.
"""

import configparser
import hashlib
import json
import os
import posixpath
import re
import runpy
import statistics
import stat
import subprocess
import sys
import tomllib
import xml.etree.ElementTree
from pathlib import Path

from . import facts, plugins as test_graph_plugins
from .. import languages


def repo_root_api():
    """Load ``tool_startup.py`` (its ``repo_root`` and ``tool_dir``) from the folder that holds the tools, or from the
    shared copy in ``templates/skills/_lib`` when this package sits in a source checkout's templates."""
    for folder in Path(__file__).resolve().parents:
        for helper in (folder / 'tool_startup.py', folder / 'skills' / '_lib' / 'tool_startup.py'):
            if helper.is_file():
                return runpy.run_path(str(helper))
    raise FileNotFoundError('tool_startup.py was not found above the test graph package')


def tool_folder():
    """The folder that holds the installed Cairn tools, as ``repo_root.tool_dir()`` names it."""
    return Path(repo_root_api()['tool_dir']())


_KERNEL = None


def session_kernel():
    """Return the session kernel beside the installed graph tools.

    Promises:
    - Load and cache the adjacent ``_session`` package through ``repo_root.load_package``.
    - Raise ``RuntimeError`` if the package is missing or linked, or the tools are outside a known location.
    """
    global _KERNEL
    if _KERNEL is None:
        try:
            api = repo_root_api()
            folder = Path(api['tool_dir']())
            name = '_cairn_graph_session_' + hashlib.sha256(str(folder).encode('utf-8', 'surrogateescape')).hexdigest()[:12]
            _KERNEL = api['load_package'](folder, '_session', name)
        except (RuntimeError, OSError) as error:
            raise RuntimeError('the session kernel (_session/ beside the tools) is missing or linked; refusing to run'
                               f' ({ascii(str(error))})') from None
    return _KERNEL


def _stable_hash(path, raw, blob, config):
    """Return the key value for a whole file: its reader's comment-free digest, else its Git blob id ``blob``.

    A path no code reader handles keeps its blob id.
    """
    reader = code_reader(path, config)
    return blob if reader is None else languages.file_digest(reader, path, raw, blob, config)


def _changed_definitions(oldTree, newTree, config):
    """Report which definitions differ between two trees.

    Parameters
    ----------
    oldTree : dict
        ``{module path: bytes}`` for the older version.
    newTree : dict
        ``{module path: bytes}`` for the newer version.

    Returns
    -------
    dict
        ``{'definitions': [(path, qualified name, status)], 'opaque': [path]}``.
        Status is ``'added'``, ``'deleted'`` or ``'changed'``; a rename shows as
        a deletion and an addition. ``'opaque'`` lists each changed module that
        is opaque on either side.
    """
    definitions = []
    opaque = []
    for path in sorted(set(oldTree) | set(newTree)):
        oldBytes = oldTree.get(path)
        newBytes = newTree.get(path)
        if oldBytes == newBytes:
            continue
        promises = not is_test_file(path, config)
        reader = code_reader(path, config)
        oldOpaque, oldDigests = languages.definition_digests(reader, path, oldBytes, config, promises=promises)
        newOpaque, newDigests = languages.definition_digests(reader, path, newBytes, config, promises=promises)
        if oldOpaque or newOpaque:
            opaque.append(path)
        for qualName in sorted(set(oldDigests) | set(newDigests)):
            if qualName not in newDigests:
                definitions.append((path, qualName, 'deleted'))
            elif qualName not in oldDigests:
                definitions.append((path, qualName, 'added'))
            elif oldDigests[qualName] != newDigests[qualName]:
                definitions.append((path, qualName, 'changed'))
    return {'definitions': definitions, 'opaque': opaque}


# ---------------------------------------------------------------------------
# Reading the two sides
# ---------------------------------------------------------------------------

# The folders the selector reads come from the configuration table (``load_config``): ``config['kinds']``
# maps each root prefix (ending in ``/``, compared with ``startswith``) to a kind that says how a ``.py``
# file is read and which data rules apply: ``walked`` (code; files come from a walk), ``code`` (code; files
# come from git's list of tracked files), ``plain`` (tracked Python source and file data) and
# ``listed`` (an id only; rules 1 and 2).
_HEX40 = r'[0-9a-f]{40}'
_PROMISE_NAME = r'`{1,2}([A-Za-z_][\w.]*)(?:\([^`]*\))?`{1,2}'
_WORKTREE = 'WORKTREE'
_RESERVED_NAMES = frozenset(
    ['CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$']
    + [f'{name}{digit}' for name in ('COM', 'LPT') for digit in '0123456789¹²³']
)


def _kind(path, config):
    """Return the kind of the root a path is under (see ``config['kinds']``), or None.

    A path under one of the table's ``unread_folders``, or named in its ``unread_files``, has no kind: the
    graph does not read it.
    """
    if path in config['rootFiles']:
        return 'root_file'
    if path.startswith(config.get('unread', ())) or path in config.get('unreadFiles', ()):
        return None
    for prefix, kind in config['kinds'].items():
        if path.startswith(prefix):
            return kind
    return None


def _prebuilt_suffixes(config):
    """Map configured compiled runners to the prebuilt suffixes their results depend on."""
    return {name: suffixes for name in config.get('plugins', {})
            if (suffixes := getattr(languages.runner_for(name), 'prebuilt_suffixes', ()))}


def _is_prebuilt(path, suffixes, config):
    return (os.path.splitext(path)[1].casefold() in suffixes and not path.startswith(config.get('unread', ()))
            and path not in config.get('unreadFiles', ()))


def code_reader(path, config):
    """Return the reader of a code path, or None.

    A reader that names a plugin (``PLUGIN``) reads a path only when ``config['plugins']`` holds that plugin, so a
    source file of a language the project has not enabled stays data.

    Promises:
    - Return None for a path no code reader handles, and for a reader whose plugin the configuration does not hold.
    - Read no file; the path's name alone decides.
    """
    reader = languages.reader_for(path)
    if reader is None or reader.ROLE != 'code':
        return None
    plugin = getattr(reader, 'PLUGIN', None)
    return reader if plugin is None or plugin in config.get('plugins', {}) else None


def _document_reader(path):
    """Return the reader of a path that is a document, or None."""
    reader = languages.reader_for(path)
    return reader if reader is not None and reader.ROLE == 'document' else None


def _is_prose(path):
    """Return True for a prose file (regular Markdown)."""
    reader = _document_reader(path)
    return reader is not None and reader.is_markdown(path)


def _is_code_path(path, config):
    """Return True for source in a walked or tracked code tree."""
    return code_reader(path, config) is not None and _kind(path, config) in ('walked', 'code', 'plain', 'declared')


def _is_declared_source(path, config):
    """Identify tracked source whose declaration is compared by the selector."""
    return _is_declared_markdown(path, config) or (_is_code_path(path, config) and _kind(path, config) == 'declared')


def _is_declaration_document(path, config):
    """Identify readable document promise owners for coverage inspection."""
    return _document_reader(path) is not None and _is_data(path, config)


def _declared_input(path, raw, blobId):
    """Turn unverifiable input into a marker while retaining its recorded digest."""
    if len(raw) <= facts.SIZE_LIMIT_BYTES and b'\0' not in raw:
        try:
            languages.reader_for(path).declared_input(path, raw)
            return raw
        except facts.OPAQUE_ERRORS:
            pass
    return b'\0unverified ' + blobId.encode('ascii')


def _refused_source(content):
    """Separate read refusals from regular source when both listings have its blob ID."""
    return content is not None and content.startswith(b'\0')


def _is_declared_markdown(path, config):
    """Return whether this tracked Markdown file owns selector declarations."""
    return _is_prose(path) and _kind(path, config) == 'declared'


def _source_plugin(path, config):
    settings = config.get('plugins')
    if settings and _kind(path, config) is not None:
        return test_graph_plugins.source_plugin(path, settings)
    return None


def _has_source_bytes(path, config):
    """Return whether comparison needs bytes alongside the unchanged snapshot ID."""
    return _is_code_path(path, config) or _is_declared_markdown(path, config) or _source_plugin(path, config) is not None


def test_plugin(path, config):
    """Name the plugin that owns a test path under the validated test scope."""
    return test_graph_plugins.test_plugin(path, config['testsPrefix'], config.get('plugins', {}))


def is_test_file(path, config):
    """Return True when the path is a test file of the tests root or of a configured plugin's scope.

    Promises:
    - Read no file; the path's name and the configuration decide.
    """
    return test_plugin(path, config) is not None


def _is_conftest(path, config):
    """Return True for a shared test-support file (a ``conftest.py``) under the tests root."""
    reader = code_reader(path, config)
    return reader is not None and reader.is_support(path, config)


def _is_data(path, config):
    """Return True for a file a root holds that is never parsed.

    A non-``.py`` file under a code root, and every file under any other root.
    """
    return _kind(path, config) is not None and not _is_code_path(path, config)


_GIT_LOCATION_VARIABLES = (
    'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY',
    'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_NAMESPACE', 'GIT_COMMON_DIR',
)
_GIT_SNAPSHOTS = {}
_INPUT_DIGESTS = {}


def git_reader():
    """Get the Git reader beside the graph tools.

    Promises:
    - Load the verified Git reader through the session kernel.
    """
    return session_kernel()._load_git_read_helper()


def git_snapshot(root):
    """Find the Git program the graph can use for a project.

    Promises:
    - Return the reader's executable snapshot for this project and PATH, or None when it cannot select Git.
    """
    key = (os.fspath(root), os.environ.get('PATH'))
    snapshot = _GIT_SNAPSHOTS.get(key)
    if snapshot is None:
        try:
            snapshot = git_reader().select_git(str(root))
        except (git_reader().GitReadError, OSError, ValueError):
            return None
        if snapshot is not None:
            if len(_GIT_SNAPSHOTS) >= 32:
                _GIT_SNAPSHOTS.clear()
            _GIT_SNAPSHOTS[key] = snapshot
    return snapshot


def _refused_git(args):
    return subprocess.CompletedProcess(list(args), 1, b'', b'')


def _write_git(root, args):
    """Run one Git command that writes (``worktree add`` and ``remove``) with the Git ``git_read`` selects for ``root``.

    The program is the reader's (no ``git`` from a ``PATH`` entry inside the repository); none found gives a nonzero
    code. Git still reads the user's configuration (so LFS filters apply) and may not fetch, use a transport or honor
    replace refs.
    """
    snapshot = git_snapshot(root)
    if snapshot is None:
        return _refused_git(args)
    env = {k: v for k, v in os.environ.items() if k not in _GIT_LOCATION_VARIABLES}
    env.update(GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='', GIT_NO_REPLACE_OBJECTS='1')
    return subprocess.run([snapshot.resolved, '-C', str(root), *args], capture_output=True, check=False, shell=False, env=env)


def verify_revision(root, rev):
    """Return the full commit id of a revision, or None if it is refused.

    Promises:
    - Return the full supported commit ID, or None for an empty, option-like or unverifiable revision.
    """
    if not rev or rev.startswith('-'):
        return None
    result = git_reader().run_git(str(root), ('rev-parse', '--verify', '--quiet', '--end-of-options', rev + '^{commit}'),
                                    executable=git_snapshot(root))
    sha = result.stdout.decode('ascii', 'replace').strip()
    if not result.ok or not re.fullmatch(_HEX40, sha):
        return None
    return sha


_SIZE_READS_MAX = 64


def _read_blobs(root, listIds, names=None):
    """Return ``{blob id: bytes}`` from ``git_read.read_blobs``.

    Only 40-hex ids taken from ``ls-tree`` are read, each checked against its id. A blob git cannot return reads as
    a null-byte stand-in, which is opaque. A failed read raises ``RuntimeError``, and so does a blob over the
    256 MiB cap (naming its file from ``names``, ``{blob id: path}``, when known). A blob that comes back
    ``None`` is sized with ``cat-file -s`` to tell an over-cap blob from a missing one; after 64 such reads in one
    call the rest read as the stand-in.
    """
    ids = sorted(set(listIds))
    if not ids:
        return {}
    git = git_reader()
    try:
        found = git.read_blobs(root, ids, limit=git.BLOB_LIMIT_MAX_BYTES, executable=git_snapshot(root))
    except git.GitReadError as error:
        raise RuntimeError(f'git cat-file failed ({error.args[0]})') from None
    asked = 0
    for blobId in ids:
        if found[blobId] is not None:
            continue
        if asked < _SIZE_READS_MAX:
            asked += 1
            size = git.run_git(str(root), ('cat-file', '-s', blobId), executable=git_snapshot(root))
            if size.state != 'completed':
                raise RuntimeError(f'git cat-file failed ({size.reason})')
            if size.returncode == 0:
                text = size.stdout.strip()
                if not text.isdigit():
                    raise RuntimeError('git cat-file failed (unreadable size)')
                if int(text) > git.BLOB_LIMIT_MAX_BYTES:
                    name = (names or {}).get(blobId, blobId)
                    raise RuntimeError(f'{display(name)} is over the {git.BLOB_LIMIT_MAX_BYTES >> 20} MiB read cap')
        found[blobId] = b'\0missing ' + blobId.encode('ascii')
    return found


def read_local_blobs(root, blobIds):
    """Read bounded, exact local Git blobs (each at most ``facts.SIZE_LIMIT_BYTES``) in one batch: ``{blob id: bytes or None}``.

    Promises:
    - Verify the object IDs of the requested blobs and enforce the source size bound.
    - Return None for a missing, non-blob or oversized object and raise RuntimeError on a failed Git read.
    """
    wanted = sorted({blobId for blobId in blobIds if re.fullmatch(_HEX40, blobId)})
    if root is None or not wanted:
        return {}
    git = git_reader()
    try:
        return git.read_blobs(root, wanted, limit=facts.SIZE_LIMIT_BYTES, executable=git_snapshot(root))
    except git.GitReadError as error:
        raise RuntimeError(f'git cat-file failed ({error.args[0]})') from None


def _read_local_blob(root, blobId):
    """Read at most one bounded, exact local Git blob (at most ``facts.SIZE_LIMIT_BYTES``), or None."""
    return read_local_blobs(root, [blobId]).get(blobId)


def _revision_listing(root, sha):
    """Read one bounded tree listing through the verified Git snapshot."""
    git = git_reader()
    result = git.run_git(str(root), ('ls-tree', '-r', '-z', '--full-tree', sha),
                         executable=git_snapshot(root), timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)
    if not result.ok:
        raise RuntimeError('git ls-tree failed')
    return result.stdout


def list_revision_strict(root, sha):
    """Return committed paths and their modes and blob IDs, or refuse the tree.

    Promises:
    - Reject malformed, unsafe, duplicate, non-blob and unsupported entries.
    - Read through the selector's verified Git snapshot without opening paths.
    """
    listing = _revision_listing(root, sha)
    if not listing or not listing.endswith(b'\0'):
        raise ValueError('the committed tree could not be listed completely')
    entries = {}
    for record in listing[:-1].split(b'\0'):
        meta, sep, raw_path = record.partition(b'\t')
        fields = meta.split(b' ')
        if not sep or len(fields) != 3 or fields[0] not in (b'100644', b'100755', b'120000') or fields[1] != b'blob':
            raise ValueError('the committed tree has a malformed or unsupported entry')
        try:
            path = raw_path.decode('utf-8')
            oid = fields[2].decode('ascii')
        except UnicodeDecodeError:
            raise ValueError('the committed tree has an unsafe path or object ID') from None
        valid = path.isprintable() and all(
            part not in ('', '.', '..') and not set(part) & set('\\:*?"<>|')
            and not part.endswith(('.', ' ')) and part.split('.', 1)[0].rstrip(' ').upper() not in _RESERVED_NAMES
            and part.casefold() != '.git' for part in path.split('/'))
        if not valid or path in entries or not re.fullmatch(_HEX40, oid):
            raise ValueError('the committed tree has an unsafe or repeated path or invalid object ID')
        entries[path] = (fields[0].decode('ascii'), oid)
    return entries


def list_revision(root, sha):
    """Return ``{path: (blob id, content or None)}`` for the blobs of a commit.

    Content is None until it is read. A git symlink, or an entry whose mode is
    not 100644 or 100755, is never read: its content is a null-byte stand-in,
    which is opaque.
    """
    listing = _revision_listing(root, sha)
    entries = {}
    for record in listing.split(b'\0'):
        if not record:
            continue
        meta, _, rawPath = record.partition(b'\t')
        fields = meta.split()
        if len(fields) != 3 or fields[1] != b'blob':
            continue
        blobId = fields[2].decode('ascii', 'replace')
        if not re.fullmatch(_HEX40, blobId):
            continue
        path = rawPath.decode('utf-8', 'surrogateescape')
        content = None
        if fields[0] == b'120000':
            content = b'\0symlink ' + fields[2]
        elif fields[0] not in (b'100644', b'100755'):
            content = b'\0mode ' + fields[0]  # not a mode git gives a file: opaque, never opened
        entries[path] = (blobId, content)
    return entries


def blob_digest(size):
    """Return a SHA-1 started with the header git puts before a blob of ``size`` bytes."""
    return hashlib.sha1(b'blob %d\0' % size, usedforsecurity=False)


def _data_blob_id(pathFile):
    """Return the id git would give a data file's content, read in chunks.

    A file that cannot be read gets a fixed stand-in id: it then differs from
    any committed blob and over-selects, never under-selects.
    """
    try:
        size = pathFile.stat().st_size
        digest = blob_digest(size)
        with pathFile.open('rb') as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b''):
                digest.update(chunk)
        return digest.hexdigest()
    except (OSError, MemoryError):
        return facts.UNREADABLE_ID


def read_tracked(root, path, readSource, *, reportRefusal=False):
    """Return ``(blob id, content or None)`` for a tracked file, or None if it is not a regular file here.

    ``path`` has passed the name checks of ``_list_tracked``. It is opened with
    ``open_regular`` (below ``root``, not ``root`` itself): no part of the path
    from ``root`` is a symlink or junction, the leaf is a regular file, the
    handle is the file that was checked, and a change during the read is
    refused. The answers: a missing file, or a path through a plain file, is
    None; a link, a name over the file system's limit, or a leaf that is not a regular file
    (a folder, a device, a FIFO), is None (the unreadable stand-in when
    ``reportRefusal``); any other read error, a change during the read or too
    little memory is the unreadable stand-in. Its id is the id git gives the
    bytes it read, hashed in full in 1 MiB chunks from that handle, with no
    size cap (``list_worktree`` substitutes the committed blob id when isolated
    Git reports no change). For watched source (``readSource``) the first ``facts.SIZE_LIMIT_BYTES`` + 1
    bytes are also kept: more than that is opaque. The stand-in is the fixed
    unreadable id and, for a code ``.py``, a null-byte stand-in (opaque, as in
    the walk).

    Promises:
    - Return the git blob id of the bytes read from disk for a tracked regular
      file, with its content when the caller asks for watched source
      (``readSource``) and None otherwise; ``list_worktree`` substitutes the
      committed blob id when isolated Git reports the file unchanged.
    - Return None for a missing file or a path through a plain file. Return
      None for a link or a leaf that is not a regular file, or the unreadable
      stand-in when ``reportRefusal`` is set.
    - Return the unreadable stand-in, not an exception, for any other read
      error, a change during the read or too little memory.
    """
    unreadable = (facts.UNREADABLE_ID, b'\0unreadable' if readSource else None)
    pathFile = Path(root) / path
    kernel = session_kernel()
    try:
        with kernel.open_regular(pathFile, root=root) as handle:
            digest = blob_digest(os.fstat(handle.fileno()).st_size)
            content = handle.read(facts.SIZE_LIMIT_BYTES + 1) if readSource else b''
            digest.update(content)
            for chunk in iter(lambda: handle.read(1 << 20), b''):
                digest.update(chunk)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except kernel.LifecycleError:
        return unreadable if reportRefusal else None
    except (OSError, MemoryError):
        return unreadable
    return digest.hexdigest(), content if readSource else None


def _list_tracked(root, config, err, *, declarations=False, commit=None, committed=None, refusedOut=None):
    """Return ``{path: (blob id, content or None)}`` for the tracked files of the roots that are not walked.

    ``HEAD`` is resolved once and only that id is listed, so untracked and
    ignored files are never seen, and a new file is unseen until committed. If
    ``HEAD`` does not verify nothing is listed and ``err`` says so. The working tree
    determines whether a tracked file is present and regular, even if the commit lists a link.
    A listed path is read only if it is printable and encodes to UTF-8, and no ``/``-part is empty, ``.`` or
    ``..``, holds a backslash or one of ``: * ? " < > |``, ends in a dot or a
    space, or is a reserved device name (the list is fixed on every platform). A link is never followed.
    An unsafe listed name or unsupported Git mode gets an id made from its ``HEAD`` blob id, is never opened and is
    named on ``err``. A missing file is left out, and a present but unreadable file gets a refusal marker.
    """
    sha = verify_revision(root, 'HEAD') if commit is None else commit
    if sha is None:
        print('tracked roots not listed: HEAD is not a commit here', file=err)
        return {}
    entries = {}
    refused = []
    suffixes = {suffix for group in _prebuilt_suffixes(config).values() for suffix in group}
    listing = list_revision(root, sha) if committed is None else committed
    for path, (blobId, content) in listing.items():
        kind = _kind(path, config)
        prebuilt = _is_prebuilt(path, suffixes, config)
        if not prebuilt and (kind is None or kind == 'walked' and _source_plugin(path, config) is None):
            continue
        readDocument = declarations and _is_declaration_document(path, config)
        readSource = _has_source_bytes(path, config) or readDocument
        symlink = content is not None and content.startswith(b'\0symlink ')
        try:
            path.encode('utf-8')
            valid = (content is None or symlink) and path.isprintable() and all(
                part not in ('', '.', '..') and not set(part) & set('\\:*?"<>|')
                and not part.endswith(('.', ' ')) and part.split('.', 1)[0].rstrip(' ').upper() not in _RESERVED_NAMES
                for part in path.split('/')
            )
        except UnicodeEncodeError:
            valid = False
        if not valid:
            refused.append(path)
            refusedId = hashlib.sha1(b'refused path ' + blobId.encode('ascii'), usedforsecurity=False).hexdigest()
            entries[path] = (refusedId, b'\0refused path')
            continue
        found = read_tracked(root, path, readSource, reportRefusal=True)
        if found is not None:
            entries[path] = _tag_tracked(path, found)
    for path in sorted(refused):
        print(f'refused tracked path, not opened: {display(path)}', file=err)
    if refusedOut is not None:
        refusedOut.update(refused)
    return entries


class _WorktreeListing(dict):
    """Mark the side whose entries came from the working tree."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.raw_ids = {}


def _use_git_unchanged_ids(root, entries, commit, committed, *, refused=()):
    """Substitute the committed blob id when isolated ``git diff`` reports a tracked file unchanged."""
    candidates = []
    for path, (blobId, content) in entries.items():
        committedEntry = committed.get(path)
        if committedEntry is None or path in refused or committedEntry[1] is not None:
            continue
        if blobId == committedEntry[0] or blobId == facts.UNREADABLE_ID:
            continue
        if _refused_source(content) and not _is_tracked(path, content):
            continue
        candidates.append((path, blobId, content, committedEntry[0]))
    if not candidates:
        return
    git = git_reader()
    try:
        diffed = git.run_git(
            str(root), ('diff', '--no-renames', '--name-only', '-z', commit),
            executable=git_snapshot(root), timeout=60.0, output_limit=git.HISTORY_MAX_BYTES,
        )
    except (OSError, RuntimeError, ValueError):
        return
    if not diffed.ok:
        return
    changed = {os.fsdecode(part) for part in diffed.stdout.split(b'\0') if part}
    for path, blobId, content, committedBlob in candidates:
        if path in changed:
            continue
        second = read_tracked(root, path, False)
        if second is not None and second[0] == blobId:
            entries.raw_ids[path] = blobId
            entries[path] = (committedBlob, content)


def list_worktree(root, config, err=None, *, declarations=False, commit=None):
    """Return ``{path: (blob id, content)}`` for the files of every root.

    Under the walked roots a ``.py`` file is read; any other file (a data file)
    gets the blob id of its content and no content. The walk does not descend
    into or read any symlink or junction, the root folders themselves
    included, skips ``__pycache__`` folders and untracked paths ignored by Git,
    and keeps a refused marker for linked entries. The other roots are listed from ``commit``'s
    (default ``HEAD``'s) tracked files (``_list_tracked``), never mixed with the walk.

    Promises:
    - Read files and run read-only Git commands only; write nothing.
    - Never follow a symlink or junction, and omit untracked paths Git ignores under the walked roots.
    - Raise ``ValueError`` when no root is walked or Git cannot list the ignored paths.
    - Include tracked prebuilt inputs for the configured compilers.
    - Substitute a tracked file's committed blob id against ``commit`` (default ``HEAD``) when
      isolated Git reports the file unchanged and a second read confirms its bytes did not change.
    """
    walked = [prefix.rstrip('/') for prefix, kind in config['kinds'].items() if kind == 'walked']
    if not walked:
        raise ValueError('could not list Git-ignored paths under the walked roots')
    git = git_reader()
    listed = git.run_git(str(root), ('ls-files', '--others', '--ignored', '--exclude-standard', '--directory', '-z',
                                     '--', *(':(literal)' + name for name in walked)),
                         executable=git_snapshot(root), timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)
    if not listed.ok:
        raise ValueError('could not list Git-ignored paths under the walked roots')
    ignored = set(os.fsdecode(listed.stdout).split('\0'))
    entries = _WorktreeListing()
    suffixes = {suffix for group in _prebuilt_suffixes(config).values() for suffix in group}
    for rootName in walked:
        if rootName + '/' in ignored:
            continue
        pathTop = root.joinpath(*rootName.split('/'))
        usable = pathTop.is_dir() and not session_kernel().path_has_link(pathTop, root=root)
        stack = [pathTop] if usable else []
        while stack:
            pathFolder = stack.pop()
            try:
                children = sorted(pathFolder.iterdir())
            except OSError:
                continue
            for pathChild in children:
                relative = pathChild.relative_to(root).as_posix()
                if relative in ignored or relative + '/' in ignored:
                    continue
                if pathChild.is_symlink() or pathChild.is_junction():
                    entries[relative] = (facts.UNREADABLE_ID, b'\0unreadable')
                    continue
                if pathChild.is_dir():
                    if pathChild.name != '__pycache__':
                        stack.append(pathChild)
                elif _source_plugin(relative, config) is not None or _is_prebuilt(relative, suffixes, config):
                    # Read plugin source and prebuilt inputs through the tracked listing, even under walked roots.
                    continue
                elif pathChild.is_file() and code_reader(relative, config) is None:
                    document = _document_reader(relative)
                    if document is not None and (document.is_markdown(relative)
                                                 or declarations and document.is_notebook(relative)):
                        found = read_tracked(root, relative, declarations,
                                              reportRefusal=declarations)
                        if found is not None:
                            entries[relative] = _tag_tracked(relative, found)
                    else:
                        entries[relative] = (_data_blob_id(pathChild), None)
                elif pathChild.is_file():
                    try:
                        data = pathChild.read_bytes()
                    except (OSError, MemoryError):
                        data = b'\0unreadable'
                    # The id git would give a blob with this content.
                    digest = blob_digest(len(data))
                    digest.update(data)
                    entries[relative] = (digest.hexdigest(), data)
    sha = verify_revision(root, 'HEAD') if commit is None else commit
    committed = None if sha is None else list_revision(root, sha)
    refused = set()
    entries.update(_list_tracked(root, config, sys.stderr if err is None else err,
                                 declarations=declarations, commit=sha, committed=committed, refusedOut=refused))
    if sha is not None and committed is not None:
        _use_git_unchanged_ids(root, entries, sha, committed, refused=refused)
    return entries


def _data_value(path, blobId, content):
    """Keep data file type or refusal beside its blob id for later comparisons."""
    reader = _document_reader(path)
    if reader is not None and reader.is_markdown(path):
        return reader.data_value(path, blobId, content)
    encoded = blobId.encode('ascii')
    return b'refused:' + encoded if blobId == facts.UNREADABLE_ID or _refused_source(content) else encoded


def _tag_tracked(path, found):
    """Mark a tracked document's content so its file type is kept, as its reader does."""
    reader = _document_reader(path)
    return found if reader is None else reader.tag_tracked(path, found)


def _untag_tracked(path, content):
    """Return a tracked document's content without its type mark."""
    reader = _document_reader(path)
    return content if reader is None else reader.untag_tracked(content)


def _is_tracked(path, content):
    """Return True for a tracked document's content that carries its type mark."""
    reader = _document_reader(path)
    return reader is not None and reader.is_tracked(content)


def _regular_prose(path, value):
    """Return True for the value of a regular Markdown file (not a link or an unreadable one)."""
    reader = _document_reader(path)
    return reader is not None and reader.is_regular_value(value)


class _Snapshot(dict):
    """A tree with side-specific reader and compiler inputs separate from its normal values."""

    def __init__(self):
        super().__init__()
        self.reader_inputs = {}
        self.prebuilt_inputs = {}


def _prebuilt_inputs(entries, config):
    suffixes = {suffix for group in _prebuilt_suffixes(config).values() for suffix in group}
    return {path: blob for path, (blob, _raw) in entries.items() if _is_prebuilt(path, suffixes, config)}


def _snapshot_inputs(root, entries, config, *, worktree):
    """Read enabled readers' requested paths from this listing, retaining IDs beside bounded bytes."""
    paths = tuple(entries)
    readers = {reader for path in paths if (reader := code_reader(path, config)) is not None}
    requests = set()
    for reader in readers:
        request = getattr(reader, 'snapshot_inputs', None)
        if request is not None:
            requests.update(request(paths, config))
    available = dict(entries)
    if worktree and requests - available.keys():
        head = verify_revision(root, 'HEAD')
        if head is not None:
            tracked = list_revision(root, head)
            available.update((path, tracked[path]) for path in requests - available.keys() if path in tracked)
    wanted = {path: available[path] for path in requests if path in available}
    rawIds = getattr(entries, 'raw_ids', {}) if worktree else {}
    blobs = {} if worktree else read_local_blobs(root, (item[0] for item in wanted.values() if item[1] is None))
    result = {}
    for path in requests:
        if path not in wanted:
            result[path] = (None, None)
            continue
        blob, raw = wanted[path]
        if raw is None:
            if worktree:
                found = read_tracked(root, path, True, reportRefusal=True)
                if found is None:
                    result[path] = (None, None)
                    continue
                if path in entries and found[0] not in (blob, rawIds.get(path)):
                    raw = None  # the file changed after the listing; do not mix its two versions
                elif path in entries and found[0] == rawIds.get(path):
                    raw = found[1]
                else:
                    blob, raw = found
            else:
                raw = blobs.get(blob)
        if raw is not None and (len(raw) > facts.SIZE_LIMIT_BYTES or raw.startswith(b'\0')):
            raw = None
        result[path] = (blob, raw)
    return result


def read_worktree(root, config, err=None, *, commit=None):
    """Return ``(tree, ids)`` for the working tree under every root of ``config``.

    ``tree`` is ``{path: bytes}`` as ``select_tests`` takes it: the content of
    each watched source file, and the blob ID of other files. The ID mapping
    preserves file type and refusals alongside Git blob IDs.
    It reads only. The walked roots come from ``list_worktree``'s walk, which
    never follows a symlink or junction; the others from ``commit``'s (default
    ``HEAD``'s) tracked files, opened only after the checks in ``_list_tracked``.
    ``err`` (default stderr) gets the names of refused paths.

    Promises:
    - Under walked roots, omit untracked Git-ignored paths from the returned
      tree and IDs. Include tracked files even when an ignore pattern matches.
    - Give enabled readers bounded requested metadata separately from the tree and its IDs.
    - Keep refused paths visible without opening links, even when a file type changes at the same blob ID.
    - Watch tracked compiler modules and precompiled headers even outside declared roots.
    - Accept an optional verified ``commit`` so selection and checkout verification read one commit
      and substitute committed blob IDs where isolated Git reports a tracked file unchanged.
    """
    entries = list_worktree(root, config, err, commit=commit)
    tree, ids = _Snapshot(), {}
    for path, (blobId, content) in entries.items():
        if _is_code_path(path, config):
            tree[path] = _declared_input(path, content, blobId) if _is_declared_source(path, config) else content
            ids[path] = blobId
            continue
        value = _data_value(path, blobId, content)
        ids[path] = value.decode('ascii')
        if _is_declared_markdown(path, config):
            tree[path] = _declared_input(path, _untag_tracked(path, content), blobId)
        elif _source_plugin(path, config) is not None:
            tree[path] = content if content is not None else b'\0unverified ' + value
        else:
            tree[path] = value
    tree.reader_inputs = _snapshot_inputs(root, entries, config, worktree=True)
    tree.prebuilt_inputs = _prebuilt_inputs(entries, config)
    return tree, ids


def build_trees(root, baseEntries, headEntries, worktreeUsed, config):
    """Return ``(oldTree, newTree)`` as ``{path: bytes}`` from two listings.

    Every ``.py`` file of a code root (see ``config['kinds']``) is read on the HEAD side;
    on the BASE side only a file that differs from HEAD is read, and an equal
    file reuses the HEAD bytes. Any other path (a data file or a path outside
    every root) is never read from git: its blob
    id stands in for its content, and a path outside every root is left out
    when a side is ``WORKTREE``, which is not read there.

    Promises:
    - Give the same bytes for a file that is equal on both sides.
    - Read only blobs Git holds or tracked files of the working tree; write nothing.
    - Keep requested metadata, refused paths and prebuilt input IDs with the side they came from.
    """
    def bounded(entries):
        return {entry[0] for path, entry in entries.items()
                if _has_source_bytes(path, config) and entry[1] is None
                and (_kind(path, config) in ('plain', 'declared') or _source_plugin(path, config) is not None)}

    local = read_local_blobs(root, bounded(headEntries) | bounded(baseEntries))

    def load_source(path, blobId, content, blobs):
        if content is None:
            if _kind(path, config) in ('plain', 'declared') or _source_plugin(path, config) is not None:
                recovered = local[blobId] if blobId in local else _read_local_blob(root, blobId)
                content = recovered if recovered is not None else b'\0missing ' + blobId.encode('ascii')
            else:
                content = blobs[blobId]
        if _is_declared_source(path, config):
            return _declared_input(path, _untag_tracked(path, content), blobId)
        return content

    needHead = [
        entry[0] for path, entry in headEntries.items()
        if _has_source_bytes(path, config) and _kind(path, config) not in ('plain', 'declared') and entry[1] is None
        and _source_plugin(path, config) is None
    ]
    blobs = _read_blobs(root, needHead, {entry[0]: path for path, entry in headEntries.items()})
    newTree = _Snapshot()
    for path, (blobId, content) in headEntries.items():
        if _has_source_bytes(path, config):
            newTree[path] = load_source(path, blobId, content, blobs)
        elif not worktreeUsed or _is_data(path, config):
            newTree[path] = _data_value(path, blobId, content)
    needBase = [
        entry[0] for path, entry in baseEntries.items()
        if _has_source_bytes(path, config) and _kind(path, config) not in ('plain', 'declared') and entry[1] is None
        and _source_plugin(path, config) is None
        and (path not in headEntries or headEntries[path][0] != entry[0] or _refused_source(headEntries[path][1]))
    ]
    blobs = _read_blobs(root, needBase, {entry[0]: path for path, entry in baseEntries.items()})
    oldTree = _Snapshot()
    for path, (blobId, content) in baseEntries.items():
        if _has_source_bytes(path, config):
            same_blob = path in headEntries and headEntries[path][0] == blobId
            same_type = same_blob and _refused_source(content) == _refused_source(headEntries[path][1])
            if same_type and _is_declared_markdown(path, config):
                same_type = _data_value(path, blobId, content) == _data_value(path, *headEntries[path])
            if same_blob and same_type:
                oldTree[path] = newTree[path]
            else:
                oldTree[path] = load_source(path, blobId, content, blobs)
        elif not worktreeUsed or _is_data(path, config):
            oldTree[path] = _data_value(path, blobId, content)
    newTree.reader_inputs = _snapshot_inputs(root, headEntries, config, worktree=isinstance(headEntries, _WorktreeListing))
    oldTree.reader_inputs = _snapshot_inputs(root, baseEntries, config, worktree=isinstance(baseEntries, _WorktreeListing))
    newTree.prebuilt_inputs = _prebuilt_inputs(headEntries, config)
    oldTree.prebuilt_inputs = _prebuilt_inputs(baseEntries, config)
    return oldTree, newTree


# ---------------------------------------------------------------------------
# The guard map
# ---------------------------------------------------------------------------


def _dotted_name(path, config):
    """Return the module name of a code path, as its reader names it (a path no code reader handles names itself)."""
    reader = code_reader(path, config)
    return path if reader is None else reader.module_name(path, config)


def _summarize(path, rawBytes, config, needles=(), *, declarations=False):
    """Return the facts (``core/facts.py``) of one code file, or None if its reader refuses it as opaque."""
    return languages.summarize(
        code_reader(path, config), path, rawBytes, config, needles,
        declarations=declarations, isTest=is_test_file(path, config),
    )


def _needle(path, config):
    """Return the names a module must hold, each in some string, to name a changed file.

    Root files and Markdown under the tests root need the complete path.
    Other walked data uses its basename. Tracked data uses its basename and
    parent folder name, even when they occur in separate strings.
    """
    parts = path.rsplit('/', 2)
    document = _document_reader(path)
    if len(parts) == 1 or (document is not None and document.named_by_path(path, config)):
        return (path,)
    return (parts[-1], '' if _kind(path, config) == 'walked' else parts[-2])


def _bindings(summary, name):
    """Return the declared alternatives for a binding, or its ordinary single binding."""
    alternatives = summary.get('importAlternatives', {}).get(name)
    if alternatives is not None:
        return alternatives
    bound = summary.get('imports', {}).get(name)
    return () if bound is None else (bound,)


def resolve_member(index, module, name, seen):
    """Resolve ``module.name`` through re-exports.

    Returns a set of ``('def', path, top name)``, ``('module', dotted)`` or
    ``('opaque', path)`` (the name comes from a module that cannot be read).
    ``<package>.<name>`` that the package does not define itself
    resolves through the package's re-export module (``reexport_module``), if the table names one.

    Promises:
    - Follow every possible re-export without looping, and return an empty set for an unknown name.
    - Read only the index; no file is opened.
    """
    key = (module, name)
    if key in seen:
        return set()
    seen = seen | {key}
    if module in index['opaque']:
        return {('opaque', index['opaque'][module])}
    summary = index['modules'].get(module)
    if summary is None and module in index['removedImports']:
        removedPath, names = index['removedImports'][module]
        if name in names:
            return {('opaque', removedPath)}
    if summary is not None:
        if name in summary['topDefs']:
            return {('def', summary['path'], name)}
        found = set()
        for target, member in _bindings(summary, name):
            if member is None and target in index['packages']:
                found.add(('module', target))
            elif member is not None:
                found.update(resolve_member(index, target, member, seen))
        if found:
            return found
        if name in summary['topNames']:
            return {('def', summary['path'], name)}
    if module == index['config']['packageName'] and index['config']['reexport_module']:
        found = resolve_member(index, module + '.' + index['config']['reexport_module'], name, seen)
        if found:
            return found
    child = module + '.' + name
    if child in index['packages']:
        return {('module', child)}
    return set()


def _record_importer(index, entity, pathTest):
    """Note that a test reaches a definition (or an opaque module)."""
    if entity[0] == 'def':
        index['importers'].setdefault((entity[1], entity[2]), set()).add(pathTest)
    elif entity[0] == 'opaque':
        index['importers'].setdefault((entity[1], ''), set()).add(pathTest)


def test_import_entities(index, summary):
    """Resolve the modules and definitions named by a test's import expressions.

    Promises:
    - Yield every known eligible target of the test's bindings and attribute chains, using only the index.
    """
    aliases = {}
    for bound, target, member in summary['allImports']:
        if target not in index['packages']:
            continue
        entities = {('module', target)} if member is None else resolve_member(index, target, member, set())
        yield from entities
        if bound:
            aliases.setdefault(bound, set()).update(entity[1] for entity in entities if entity[0] == 'module')
        by_names = summary.get('readerNamedImports', {}).get((bound, target, member))
        if member is None and by_names is not None and target in index['modules']:
            owner = index['modules'][target]
            names = owner['kinds'].keys() if by_names else owner['public']
            for name in names & summary['names']:
                yield ('def', owner['path'], name)
    for chain in summary['chains']:
        modules = aliases.get(chain[0], ())
        for part in chain[1:]:
            if not modules:
                break
            entities = {entity for module in modules for entity in resolve_member(index, module, part, set())}
            yield from entities
            modules = {entity[1] for entity in entities if entity[0] == 'module'}


def _refused_input(path, snapshot, opaque):
    """Say whether an indexed file is present but could not be read."""
    if path in opaque:
        return True
    raw = snapshot.get(path)
    return path in snapshot and (raw is None or _refused_source(raw) or raw.startswith((b'refused:', b'md-other:')))


def _refused_guard(token, snapshot, opaque, config):
    """A whole-file guard in a plain root can use the full blob ID above the parser's size limit."""
    if token.endswith('/'):
        return False
    path, exact_member, _ = token.partition('::')
    if not exact_member and _kind(path, config) == 'plain':
        raw = snapshot.get(path)
        if raw is not None and len(raw) > facts.SIZE_LIMIT_BYTES and not _refused_source(raw):
            return False
    return _refused_input(path, snapshot, opaque)


def _path_choices(candidates, ordered, snapshot, opaque):
    """Keep present candidates, then stop an ordered lookup at a concrete match or refusal."""
    found = []
    for candidate in candidates:
        path, target, _ = candidate
        if path not in snapshot:
            continue
        refused = _refused_input(path, snapshot, opaque)
        found.append((candidate, refused))
        if ordered and (refused or target != ''):
            break
    return found


def _per_file_reach(index, summary, snapshot, opaque):
    """Resolve a file's supplied candidate groups using the indexed snapshot."""
    links, whole, named = set(), set(), {}
    unavailable, partial = False, summary.get('readerPartial', False)
    config = index['config']
    for bound, candidates, member, ordered, local in summary.get('moduleReferences', ()):
        matches = [target for target in candidates if target in index['packages']]
        if not matches:
            partial |= local or any(target.rpartition('.')[0] in index['packages'] for target in candidates)
        for target in matches[:1] if ordered else matches:
            if not bound and member is None and target in index['modules']:
                whole.add(index['modules'][target]['path'])
            if member is not None and not resolve_member(index, target, member, set()):
                partial = True
            links.add((bound, target, member))
    for bound, candidates, member, ordered, missing in summary.get('pathReferences', ()):
        choices = _path_choices(candidates, ordered, snapshot, opaque)
        if not choices:
            partial |= missing == 'partial'
            unavailable |= missing == 'unavailable'
            if missing == 'unavailable':
                whole.update(path for path, _, _ in candidates)
            continue
        partial |= len(choices) > 1
        for (path, target, by_names), refused in choices:
            if refused:
                unavailable |= len(choices) == 1
                partial = True
                if len(choices) == 1:
                    whole.add(path)
                continue
            if target != path or not bound and member is None and not by_names:
                whole.add(path)
            if target == '':
                partial = True
            if not target or target not in snapshot:
                continue
            dotted = _dotted_name(target, config)
            if dotted not in index['packages']:
                if path == target:
                    whole.add(path)
                continue
            if member is not None and not resolve_member(index, dotted, member, set()):
                partial = True
            link = (bound, dotted, member)
            links.add(link)
            named[link] = named.get(link, False) or by_names
    additions = links.difference(summary['allImports'])
    if additions or named:
        summary = dict(summary)
        summary['allImports'] = [*summary['allImports'], *sorted(additions, key=lambda item: (item[0], item[1], item[2] or ''))]
        if named:
            summary['readerNamedImports'] = named
        if 'rawModules' in summary:
            targets = {target for _, target, _ in links}
            summary['rawModules'] = summary['rawModules'] | targets
            summary['imported'] = summary['imported'] | targets
    return summary, whole, unavailable, partial


def build_index(codeTree, config, needles=(), *, removedImports=None, summaries=None, infer=True, snapshot=None):
    """Parse every module of the HEAD tree and map what each test reaches.

    ``needles`` are data file names; each module records which of them appear
    in its strings. ``removedImports`` supplies original module identities
    for import-only names that disappeared with their module.

    Promises:
    - Return the index of modules, opaque modules, packages and tests the selector and the reports read.
    - Parse source only; no project code is imported or run. A module that cannot be read is listed as opaque.
    - With ``infer`` false, skip the map of what each test reaches.
    - Let enabled readers complete links from the supplied snapshot without changing cached per-file summaries.
    - Record unavailable and partial reader answers separately, and index inheritance links by their class.
    - Record a reader's whole-file links (``readerFiles``) for tests with no ``Guards:`` list, and for every test when the file is under the tests root.
    - Add reader-completed owner facts to copies before resolving links, preserving cached per-file summaries.
    - Index only reader-requested root-file sources, without changing their tree values or Git IDs.
    """
    index = {
        'modules': {}, 'opaque': {}, 'packages': set(),
        'tests': {}, 'importers': {}, 'promised': {}, 'conftests': {}, 'plugins': {}, 'added': set(),
        'config': config, 'removedImports': removedImports or {}, 'setupRoots': {}, 'guardImports': {},
        'readerDependencies': {}, 'readerUnavailable': set(), 'readerPartial': set(), 'readerFiles': {},
        'readerOpaqueImports': {},
        'classInheritors': {}, 'guardMemo': {},
    }
    for dotted in index['removedImports']:
        parts = dotted.split('.')
        index['packages'].update('.'.join(parts[:end]) for end in range(1, len(parts) + 1))
    for path in sorted(codeTree):
        if not _is_code_path(path, config):
            continue
        if _is_conftest(path, config):
            index['setupRoots'][path] = {path}
        dotted = _dotted_name(path, config)
        parts = dotted.split('.')
        for end in range(1, len(parts) + 1):
            index['packages'].add('.'.join(parts[:end]))
        summary = summaries[path] if summaries is not None else _summarize(path, codeTree[path], config, needles)
        if summary is None:
            index['opaque'][dotted] = path
            if is_test_file(path, config):
                index['readerUnavailable'].add(path)
            continue
        index['modules'][dotted] = summary
        if _is_conftest(path, config):
            index['conftests'][path] = summary
        if is_test_file(path, config):
            index['tests'][path] = summary
    # Add source facts only for requested bounded inputs; their normal tree entries remain data.
    readers = {reader for path in codeTree if (reader := code_reader(path, config)) is not None}
    inputs = getattr(snapshot, 'reader_inputs', {})
    sourceTree = {path: raw for path, raw in codeTree.items() if _is_code_path(path, config)}
    for reader in readers:
        request = getattr(reader, 'snapshot_sources', None)
        if request is None:
            continue
        for path in request(codeTree, snapshot or {}, config):
            raw = (snapshot or {}).get(path)
            if raw is None or _refused_source(raw) or code_reader(path, config) is not reader or _kind(path, config) != 'root_file':
                continue
            summary = _summarize(path, raw, config, needles, declarations=summaries is not None)
            dotted = _dotted_name(path, config)
            parts = dotted.split('.')
            index['packages'].update('.'.join(parts[:end]) for end in range(1, len(parts) + 1))
            if summary is None:
                index['opaque'][dotted] = path
            else:
                sourceTree[path] = raw
                index['modules'][dotted] = summary
    # Complete optional owner facts on copies: coverage may cache the original per-file summaries.
    for reader in readers:
        complete_owners = getattr(reader, 'complete_owners', None)
        if complete_owners is None:
            continue
        for path, (kinds, public, incomplete) in complete_owners(sourceTree, index['modules'], inputs, config).items():
            dotted = _dotted_name(path, config)
            summary = index['modules'].get(dotted)
            if summary is None or code_reader(path, config) is not reader:
                continue
            updated = dict(summary)
            updated['kinds'] = {**summary['kinds'], **kinds}
            updated['public'] = summary['public'] | public
            updated['readerIncomplete'] = incomplete
            index['modules'][dotted] = updated
            if path in index['tests']:
                index['tests'][path] = updated
    # Complete optional cross-file links on copies: coverage may cache the original per-file summaries.
    for reader in readers:
        complete = getattr(reader, 'complete_snapshot', None)
        if complete is None:
            continue
        for path, (links, dependencies, unavailable, partial) in complete(
                sourceTree, index['modules'], inputs, config).items():
            if path not in codeTree or code_reader(path, config) is not reader or not is_test_file(path, config):
                continue
            index['readerDependencies'][path] = set(dependencies)
            if unavailable:
                index['readerUnavailable'].add(path)
            summary = index['tests'].get(path)
            if summary is None:
                continue
            if partial and not unavailable:
                index['readerPartial'].add(path)
            updated = dict(summary)
            updated['allImports'] = [*summary['allImports'], *links]
            updated['imports'] = {**summary['imports'], **{bound: (target, member)
                                                          for bound, target, member in links if bound}}
            for bound, target, member in links:
                if not bound and member is not None:
                    index['classInheritors'].setdefault((target, member), set()).add(path)
            targets = {target for _, target, _ in links}
            updated['rawModules'] = summary['rawModules'] | targets
            updated['imported'] = summary['imported'] | targets
            index['tests'][path] = updated
            index['modules'][_dotted_name(path, config)] = updated
    # Plugin modules: files a conftest registers in ``pytest_plugins`` (read by
    # parsing, never by importing), each with the conftest that registered it.
    # A conftest that cannot be parsed may register any module beside it.
    for pathConftest in sorted(path for path in codeTree if _is_conftest(path, config)):
        folder = pathConftest.rsplit('/', 1)[0]
        summary = index['conftests'].get(pathConftest)
        if summary is None:
            for path in codeTree:
                if path.startswith(folder + '/') and not is_test_file(path, config) and not _is_conftest(path, config):
                    index['plugins'].setdefault(path, pathConftest)
            continue
        for name in summary['plugins']:
            for candidate in code_reader(pathConftest, config).plugin_candidates(folder, name):
                if candidate in codeTree and candidate.startswith(config['testsPrefix']):
                    index['plugins'].setdefault(candidate, pathConftest)
                    index['setupRoots'].setdefault(candidate, set()).add(pathConftest)
    index['fixtureModules'] = [
        *index['conftests'].values(),
        *(index['modules'][_dotted_name(path, config)] for path in index['plugins'] if _dotted_name(path, config) in index['modules']),
    ]
    snapshot = codeTree if snapshot is None else snapshot
    opaque = set(index['opaque'].values())
    for pathTest, summary in index['tests'].items():
        updated, whole, unavailable, partial = _per_file_reach(index, summary, snapshot, opaque)
        index['tests'][pathTest] = index['modules'][_dotted_name(pathTest, config)] = updated
        for path in whole:
            # A whole-file reader link selects and keys a test only as ``_default_reach`` allows.
            if _under_tests(index, path) or _unlinked(index, pathTest):
                index['readerFiles'].setdefault(path, set()).add(pathTest)
        entities = set(test_import_entities(index, updated))
        refused = {entity[1] for entity in entities if entity[0] == 'opaque'}
        refused.update(index['opaque'][entity[1]] for entity in entities
                       if entity[0] == 'module' and entity[1] in index['opaque'])
        if refused:
            index['readerOpaqueImports'][pathTest] = refused
        unavailable |= any(_refused_guard(guard, snapshot, opaque, config) for guard in updated['fileGuards'])
        if unavailable:
            index['readerUnavailable'].add(pathTest)
        if pathTest in index['readerUnavailable']:
            index['readerPartial'].discard(pathTest)
        elif partial or refused:
            index['readerPartial'].add(pathTest)
        if not infer:
            continue
        for entity in entities:
            _record_importer(index, entity, pathTest)
        for name in summary['promises'] | {token for token in summary['fileGuards'] if _guard_name(index, token)}:
            index['promised'].setdefault(name.rsplit('.', 1)[-1], []).append((name, pathTest))
        for bound, module, member in updated['allImports']:
            if bound in summary['promises'] and member is not None:
                owners = resolve_member(index, module, member, set())
                index['guardImports'].setdefault((pathTest, bound), set()).update(
                    owner[1:] for owner in owners if owner[0] == 'def')
    return index


def _guard_name(index, token):
    """Return whether a header-list entry with no folder is a definition name, as ``coverage`` resolves it.

    The comment-header readers put every entry in ``fileGuards``; one that is no
    code file, root file or folder (``Box.value``) names a definition.
    """
    config = index['config']
    if '/' in token or '::' in token or token in config['rootFiles'] or not facts.MEMBER_NAME.fullmatch(token):
        return False
    if 'codePathSet' not in index:
        index['codePathSet'] = {summary['path'] for summary in index['modules'].values()} | set(index['opaque'].values())
    return token not in index['codePathSet']


def _name_matches(path, qualName, promised, config):
    """Return True if a ``Guards:`` name stands for a qualified definition name.

    A name matches the definition's qualified name, or ends it (``method`` for
    ``Class.method``). A top-level function also matches a dotted module path
    plus its name, when that path is the tail of the module's dotted name
    (compared by whole components): ``temporal.f`` for ``preparation/temporal.py: f``.
    """
    if qualName == promised or qualName.endswith('.' + promised):
        return True
    prefix, _dot, last = promised.rpartition('.')
    if not prefix or '.' in qualName or last != qualName:
        return False
    parts, tail = _dotted_name(path, config).split('.'), prefix.split('.')
    return parts[-len(tail):] == tail


def _command_guards(index, path, qualName):
    """Return the tests that reach the app of a command function and name the command."""
    summary = index['modules'].get(_dotted_name(path, index['config']))
    found = summary['commands'].get(qualName) if summary else None
    if not found:
        return set()
    apps, names = found
    reach = set()
    for app in apps:
        reach |= index['importers'].get((path, app), set())
    return {
        test for test in reach
        if names & (index['tests'][test]['fixtureNames'] | index['tests'][test]['names'])
    }


def _guard_member(index, token):
    """Resolve a ``path::name`` guard to the one definition of a code file it names.

    ``name`` is a qualified definition name, or the last part of exactly one. Returns ``(owners, problem)``:
    ``owners`` is ``{(path, qualified name)}`` (empty when the path is no code file here or holds no such
    definition), and ``problem`` is ``'unreadable-guard'`` for a file the reader refused or ``'ambiguous-guard'``
    for a name that ends two definitions.
    """
    path, separator, name = token.partition('::')
    config = index['config']
    if not (separator and name and _is_code_path(path, config)):
        return set(), None
    dotted = _dotted_name(path, config)
    if dotted in index['opaque']:
        return set(), 'unreadable-guard'
    summary = index['modules'].get(dotted)
    if summary is None:
        return set(), None
    found = {qualName for qualName in summary['kinds'] if qualName == name}
    found = found or {qualName for qualName in summary['kinds'] if qualName.endswith('.' + name)}
    return {(path, qualName) for qualName in found}, 'ambiguous-guard' if len(found) > 1 else None


def _member_guards(index):
    """Return ``{(path, qualified name): the tests whose guards name that definition as path::name}``, built once."""
    if 'memberGuards' not in index:
        found = {}
        for test, summary in index['tests'].items():
            for token in summary['fileGuards']:
                if '::' in token:
                    owners, problem = _guard_member(index, token)
                    if not problem:
                        for owner in owners:
                            found.setdefault(owner, set()).add(test)
        index['memberGuards'] = found
    return index['memberGuards']


def _import_reach(index, path, qualName):
    """Return the tests that reach one definition by import, inheritance or a named command.

    A function or class is reached by the tests that import it exactly; a
    method by the tests that reach its class and name the method (a special
    method such as ``__init__`` by every test that reaches the class); a class
    and its methods by the tests that inherit it; a command function by the
    tests that reach its app and name the command. Selection uses this for
    support code under the tests root and, elsewhere, only for tests with no
    ``Guards:`` list (``_default_reach``); ``coverage`` shows it as ``import``.
    """
    top = qualName.split('.')[0]
    tests = set(index['importers'].get((path, top), ()))
    owner, dot, last = qualName.rpartition('.')
    if dot and not code_reader(path, index['config']).is_special(last):
        tests = {name for name in tests if last in index['tests'][name]['names']}
    tests.update(index['classInheritors'].get((path, qualName), ()))
    if dot:
        tests.update(index['classInheritors'].get((path, owner), ()))
    return tests | _command_guards(index, path, qualName)


def _under_tests(index, path):
    """Return whether a path is under the tests root, where support code keeps import reach."""
    return path.startswith(index['config']['testsPrefix'])


def _unlinked(index, test):
    """Return whether a test's ``Guards:`` list names nothing, so its reader's default links select it."""
    summary = index['tests'].get(test)
    return summary is not None and not (summary['promises'] or summary['fileGuards'])


def _default_reach(index, path, tests):
    """Keep the tests that a reader's default links (import, call, include) may select for ``path``.

    Under the tests root that is every such test; elsewhere only the tests
    with no ``Guards:`` list, because a test with a list is selected only by it.
    """
    if _under_tests(index, path):
        return set(tests)
    return {test for test in tests if _unlinked(index, test)}


def guards(index, path, qualName, promises=True):
    """Return the test files that guard one definition.

    A definition is guarded by the tests whose ``Guards:`` list names it,
    as ``path::name`` or as a dotted name (unless ``promises`` is False: a
    name that is only an import in its file is no definition for a promise
    to name). A bare guard with one directly imported binding uses that
    precise owner. The tests that reach it by import, inheritance or a named
    command also guard it when it is under the tests root, or when they have
    no ``Guards:`` list.

    Promises:
    - Return the tests whose ``Guards:`` list names the indexed definition, and those that reach it by import when it is under the tests root or they have no list.
    - Use only indexed facts and respect the ``promises`` switch.
    """
    memo = index.setdefault('guardMemo', {})
    key = (path, qualName, bool(promises))
    cached = memo.get(key)
    if cached is not None:
        return set(cached)
    tests = _default_reach(index, path, _import_reach(index, path, qualName))
    last = qualName.rpartition('.')[2]
    if promises and path not in index['added']:  # a file new in the newer tree was promised by no test
        tests |= _member_guards(index).get((path, qualName), set())
        for promised, pathTest in index['promised'].get(last, ()):
            imported = index['guardImports'].get((pathTest, promised), ())
            if (len(imported) != 1 or (path, qualName) in imported) and _name_matches(
                path, qualName, promised, index['config'],
            ):
                tests.add(pathTest)
    memo[key] = frozenset(tests)
    return set(tests)


def _module_guards(index, path):
    """Return every test that guards anything in a module, and the importers ``_default_reach`` keeps."""
    tests = set()
    for (pathKey, _top), found in index['importers'].items():
        if pathKey == path:
            tests |= _default_reach(index, path, found)
    summary = index['modules'].get(_dotted_name(path, index['config']))
    if summary is not None:
        for qualName in summary['kinds']:
            tests |= guards(index, path, qualName)
    return tests


def _reaching_publics(summary, qualName):
    """Return the public definitions in a module that reach a private one.

    Reaching follows names used in a definition's own text, through other
    private definitions of the same file.
    """
    reach = {qualName.rsplit('.', 1)[-1]}
    publics = set()
    grown = True
    while grown:
        grown = False
        for other, names in summary['refs'].items():
            if other == qualName or not (names & reach):
                continue
            if other in summary['public']:
                publics.add(other)
            else:
                simple = other.rsplit('.', 1)[-1]
                if simple not in reach:
                    reach.add(simple)
                    grown = True
    return publics


def _deleted_guards(index, path, qualName):
    """Return the HEAD tests that still guard a definition gone from HEAD, and those ``_default_reach`` keeps that name it."""
    tests = set()
    for summary in index['modules'].values():
        if qualName in summary['kinds']:
            tests |= guards(index, summary['path'], qualName)
    tests |= guards(index, path, qualName)
    simple = qualName.rsplit('.', 1)[-1]
    summary = index['modules'].get(_dotted_name(path, index['config']))
    if '.' not in qualName or summary is None or qualName.split('.')[0] not in summary['topDefs']:
        tests |= _default_reach(index, path, {
            name for name, found in index['tests'].items() if simple in found['names']
        })
    return tests


def _definition_guards_of(index, summary, path, qualName):
    """Return the guards of a definition; for a class, those of its methods too."""
    tests = guards(index, path, qualName)
    if summary['kinds'].get(qualName) == 'class':
        for other in summary['kinds']:
            if other.startswith(qualName + '.'):
                tests |= guards(index, path, other)
    return tests


def _definition_guards(index, path, qualName, status, strict=False):
    """Return ``(tests, fallback)`` for one changed definition of a non-test module.

    ``strict`` is for a definition reached by a spread: a private one nothing
    public reaches then contributes nothing, instead of every guard of its module.
    """
    if qualName in ('__getattr__', '__dir__') and code_reader(path, index['config']).is_package_init(path):
        # The lazy-name hook of a package: the tests ``_default_reach`` keeps that import a name from it.
        package = _dotted_name(path, index['config'])
        return _default_reach(index, path, {
            name for name, found in index['tests'].items()
            if any(target == package and member is not None for _b, target, member in found['allImports'])
        }), True
    summary = index['modules'].get(_dotted_name(path, index['config']))
    if status == 'deleted' or summary is None or qualName not in summary['kinds']:
        return _deleted_guards(index, path, qualName), False
    if qualName in summary['public']:
        return _definition_guards_of(index, summary, path, qualName), False
    tests = set()
    for public in _reaching_publics(summary, qualName):
        tests |= _definition_guards_of(index, summary, path, public)
    if tests or strict:
        return tests, False
    return _module_guards(index, path), True


def _names_module(summary, path, dotted):
    """Return whether a test's Guards list names a module: the file, a folder holding it, or its dotted name."""
    for entry in summary['fileGuards']:
        if entry == path or path.startswith(entry.rstrip('/') + '/'):
            return True
    return dotted in summary['promises']


def _opaque_guards(index, path):
    """Return every test that guards an opaque (unparseable) module.

    Those are the module's guards, the tests whose list names the module or a
    member of it (which cannot be resolved), and the tests that import it
    which ``_default_reach`` keeps.
    """
    dotted = _dotted_name(path, index['config'])
    tests = _module_guards(index, path)
    for name, found in index['tests'].items():
        if _names_module(found, path, dotted) or any(entry.startswith(dotted + '.') for entry in found['promises']):
            tests.add(name)
    return tests | _default_reach(index, path, {
        name for name, found in index['tests'].items() if dotted in found['rawModules']})


def _tests_below(index, pathConftest):
    """Return every test in the folder of a conftest, subfolders included."""
    folder = pathConftest.rsplit('/', 1)[0] + '/'
    return {name for name in index['tests'] if name.startswith(folder)}


def _fixture_closure(index, names):
    """Return the fixture names plus every conftest or plugin-module fixture that asks for one of them."""
    closure = set(names)
    grown = True
    while grown:
        grown = False
        for summary in index['fixtureModules']:
            for fixture, args in summary['fixtureArgs'].items():
                if fixture not in closure and args & closure:
                    closure.add(fixture)
                    grown = True
    return closure


def _load_target(folder, literal, codePaths):
    """Return the first code path a load literal names from ``folder`` or an enclosing folder, or None."""
    if literal.startswith('/') or '\\' in literal or ':' in literal:
        return None
    parts = folder.split('/') if folder else []
    for depth in range(len(parts), -1, -1):
        candidate = posixpath.normpath(posixpath.join(*parts[:depth], literal))
        if candidate in codePaths:
            return candidate
    return None


def _load_holders(index):
    """Return ``{(path, holder): the code paths it loads}``, built once per index.

    A holder is a definition whose reader recorded load literals (``loads``):
    file names in its own text, beside a call that loads a file by its path.
    Each literal resolves against the holder file's folder, then each
    enclosing folder up to the root; the first tracked code file is kept.
    """
    if 'loadHolders' not in index:
        codePaths = {summary['path'] for summary in index['modules'].values()} | set(index['opaque'].values())
        found = {}
        for summary in index['modules'].values():
            folder = summary['path'].rpartition('/')[0]
            for qualName, literals in summary.get('loads', {}).items():
                targets = {target for literal in literals
                           if (target := _load_target(folder, literal, codePaths)) is not None}
                if targets:
                    found[summary['path'], qualName] = targets
        index['loadHolders'] = found
    return index['loadHolders']


def users(index, path, name):
    """Return ``{(path, qualified name)}`` of the definitions whose own text uses a top-level name or a member.

    A definition uses a name if it names it in the same file, or names an import
    that resolves to it (a module alias counts when the definition also names
    the attribute). A file loaded by a literal path works like a module alias:
    a definition uses a top-level name of it when its own text names that name
    and names a holder of the file (``_load_holders``): the holder itself, a
    holder in its own file, or a holder it imports by name. A definition uses a
    member ``C.m`` of its own file, a sibling member included, when its own
    text names ``m``. A function of the table's ``dispatch_file`` whose name starts with ``dispatch_prefix``
    uses every top-level name of the family modules that file imports, because
    it reaches them through a helper that returns the module.

    Promises:
    - Return all indexed direct users of the name, following alternative bindings and literal-path loads.
    - Count a same-file definition whose own text names a member's last name part as a user of that member.
    - Read only indexed facts; open no source file.
    """
    config = index['config']
    if 'usedBy' not in index:
        usedBy = {}
        holders = _load_holders(index)
        loaded = {key: {_dotted_name(target, config) for target in targets} for key, targets in holders.items()}
        for summary in index['modules'].values():
            home = summary['path']
            if is_test_file(home, index['config']) or _is_conftest(home, index['config']):
                continue
            top = summary['topDefs'] | summary['topNames']
            members = {}
            for member in summary['kinds']:
                if '.' in member:
                    members.setdefault(member.rsplit('.', 1)[1], set()).add(member)
            direct = {}
            aliases = {}
            for bound, target, member in summary['allImports']:
                if not bound:
                    continue
                if target not in index['packages']:
                    continue
                entities = {('module', target)} if member is None else resolve_member(index, target, member, set())
                for entity in entities:
                    if entity[0] == 'def':
                        direct.setdefault(bound, set()).add(entity[1:])
                    elif entity[0] == 'module':
                        aliases.setdefault(bound, set()).add(entity[1])
            # A holder named in a definition's text stands for the modules it loads.
            holderNames = {}
            for (holderPath, holder), modules in loaded.items():
                if holderPath == home:
                    holderNames.setdefault(holder.rsplit('.', 1)[-1], set()).update(modules)
            for bound, owners in direct.items():
                for owner in owners & loaded.keys():
                    holderNames.setdefault(bound, set()).update(loaded[owner])
            for qualName, refs in summary['refs'].items():
                own = qualName.split('.')[0]
                dispatch = bool(config['dispatch_file']) and home == config['packagePrefix'] + config['dispatch_file'] and qualName.startswith(
                    config['dispatch_prefix'])
                found = {(home, ref) for ref in (refs & top) - {own}}
                found |= {(home, member) for ref in refs & members.keys() for member in members[ref] if member != qualName}
                found |= {binding for ref in refs & direct.keys() for binding in direct[ref]}
                reached = set(loaded.get((home, qualName), ()))
                for alias, modules in aliases.items():
                    if alias in refs or dispatch:
                        reached |= modules
                for holder, modules in holderNames.items():
                    if holder in refs:
                        reached |= modules
                for module in reached & index['modules'].keys():
                    other = index['modules'][module]
                    for ref in refs & (other['topDefs'] | other['topNames'] | other['imports'].keys()):
                        found.update(entity[1:] for entity in resolve_member(index, module, ref, set())
                                     if entity[0] == 'def')
                for key in found:
                    usedBy.setdefault(key, set()).add((home, qualName))
        index['usedBy'] = usedBy
    return index['usedBy'].get((path, name), set())


def _spread_guards(index, path, name):
    """Return ``(tests, fallback, silent)`` for the definitions that directly use a top-level name.

    One level: the tests guarding each user, by name or by a whole-file or
    folder guard on the user's file. A user that is a ``dispatch_prefix`` function of the dispatch file is a
    conduit, so the direct users of that function count as well. A user no
    test guards contributes nothing and is returned in ``silent``.
    """
    config = index['config']
    tests = set()
    silent = []
    fallback = False
    todo = list(users(index, path, name))
    seen = set()
    while todo:
        key = todo.pop()
        if key in seen:
            continue
        seen.add(key)
        found, broad = _definition_guards(index, key[0], key[1], 'changed', strict=True)
        found |= _declared_path_guards(index, key[0])
        tests |= found
        fallback = fallback or broad
        if (config['dispatch_file'] and key[0] == config['packagePrefix'] + config['dispatch_file']
                and key[1].startswith(config['dispatch_prefix'])):
            todo.extend(users(index, key[0], key[1].split('.')[0]))
        elif not found:
            silent.append(key)
    return tests, fallback, sorted(silent)


def _reaches_name(found, packages, exported):
    """Return True if a test imports ``exported`` from one of ``packages`` or reads it as an attribute of one."""
    modules = {}
    for bound, target, member in found['allImports']:
        if member is not None and member == exported and target in packages:
            return True
        if bound:
            modules.setdefault(bound, set()).add(target if member is None else target + '.' + member)
    for chain in found['chains']:
        targets = modules.get(chain[0], ())
        for part in chain[1:]:
            if not targets:
                break
            if part == exported and packages.intersection(targets):
                return True
            targets = {dotted + '.' + part for dotted in targets}
    return False


def _unit_guards(index, path, key, status):
    """Return ``(tests, fallback, silent)`` for one changed module-code unit of a non-test module.

    The tests that import the name, those guarding the public definitions that
    reach it in the same file, and those guarding the definitions of other
    files that directly use it (dispatch callers included). A re-exported name
    or an ``__all__`` entry also selects the tests that import it from the
    module (or read it as an attribute of it). A module-docstring unit selects
    the guards of the definitions that read ``__doc__``. Nothing found: every
    guard of the module, a fallback; except for an *added* name, import or
    table entry, which nothing could use yet, so it selects nothing.
    ``silent`` lists the users of the unit that no test guards.
    """
    name = key[1:]
    base = name.split('[', 1)[0]
    home = _dotted_name(path, index['config'])
    summary = index['modules'].get(home)
    if summary is None:
        removed = index['removedImports'].get(home)
        if removed is not None and removed[0] == path and base in removed[1]:
            tests = _opaque_guards(index, path)
            tests |= _declared_path_guards(index, path)
            tests |= {test for test, found in index['tests'].items() if home in found['imported']}
            return tests, False, []
        return _deleted_guards(index, path, base), False, []
    if key == facts.MODULE_PROMISE_UNIT:
        tests = _module_guards(index, path)
        if path == summary['path'] and path in index['retainedModules']:
            tests |= _declared_path_guards(index, path)
        return tests, False, []
    tests = set()
    broad = False
    silent = []
    if key == '@__doc__':
        for qualName, refs in summary['refs'].items():
            if '__doc__' in refs:
                found, wide = _definition_guards(index, path, qualName, 'changed')
                tests |= found
                broad = broad or wide
    elif not key.startswith('@code:'):
        importOnly = base in summary['imports'] and base not in summary['kinds'] and base not in summary['topNames']
        tests |= guards(index, path, base, promises=not importOnly)
        for public in _reaching_publics(summary, base):
            tests |= _definition_guards_of(index, summary, path, public)
        found, broad, silent = _spread_guards(index, path, base)
        tests |= found
        if base == '__all__' or base in summary['imports']:
            exported = name[len('__all__['):-1].strip('\'"') if base == '__all__' else base
            config = index['config']
            packages = {home, config['packageName']} if (
                config['reexport_module'] and home == config['packageName'] + '.' + config['reexport_module']) else {home}
            tests |= {
                test for test, found in index['tests'].items()
                if exported in found['names'] and _reaches_name(found, packages, exported)
            }
    if tests:
        return tests, broad, silent
    if status == 'added' and key != '@__doc__' and not key.startswith('@code:'):
        return tests, False, silent
    return _module_guards(index, path), True, silent


# ---------------------------------------------------------------------------
# The public entry points
# ---------------------------------------------------------------------------


def _select_for_data(index, paths, proseEdits, selected, unguarded, fallbacks):
    """Add guards for changed data and changed declared-root promises.

    A module names a file if its strings (a docstring aside) hold the names
    ``_needle`` gives. A test that names it selects itself, a conftest the
    tests below it, any other module all its guards (a fallback); an
    unparseable module is taken to name changed folder data. A root file
    needs an exact guard or complete root path literal. Two more
    rules, for the roots that are not walked: a test whose listing call
    (``glob``, ``iterdir`` and the like) takes a receiver or argument built
    from a ``listed`` root's folder name, directly or through one local
    assignment, is selected by any change there; and a changed
    ``.py`` file under a ``plain`` root selects the tests that import its
    dotted name in any absolute form, or hold a string equal to it.
    Declared roots keep only explicit guards and enter here after a promise
    change or an unverifiable declaration.
    """
    for path in paths:
        found, broad = _data_guards(index, path, path in proseEdits)
        selected |= found
        if broad:
            fallbacks.append((path, ''))
        if not found:
            unguarded.append((path, ''))


def _data_guards(index, path, prose):
    """Return ``(tests, broad)`` for one changed data file.

    ``prose`` is True for an edit to regular Markdown, which keeps only the
    explicit file and folder guards. ``broad`` is True when a module named the
    file by its strings (or could not be parsed), which the caller reports as a
    fallback. The rules are those described for ``_select_for_data``.
    """
    kind = _kind(path, index['config'])
    guards = {path}
    if kind != 'listed' or _is_prose(path):
        parts = path.split('/')
        guards.update('/'.join(parts[:depth]) + '/' for depth in range(1, len(parts)))
    elif kind == 'listed':
        guards.update(prefix for prefix, rootKind in index['config']['kinds'].items()
                      if rootKind == 'listed' and path.startswith(prefix))
    found = {name for name, test in index['tests'].items() if guards & test['fileGuards']}
    found.update(index['readerFiles'].get(path, ()))
    if kind == 'declared' or prose:
        return found, False
    needle = _needle(path, index['config'])
    named = [] if not index['config'].get('text_guards', True) else [
        (summary['path'], False) for summary in index['modules'].values()
        if needle in summary['dataNames']
    ]
    if kind != 'root_file' and index['config'].get('text_guards', True):
        named.extend((opaquePath, True) for opaquePath in index['opaque'].values())
    for pathModule, opaque in named:
        if is_test_file(pathModule, index['config']):
            found.add(pathModule)
        elif _is_conftest(pathModule, index['config']):
            found |= _tests_below(index, pathModule)
        else:
            found |= _opaque_guards(index, pathModule) if opaque else _module_guards(index, pathModule)
    if kind == 'listed':
        found |= {name for name, test in index['tests'].items() if path.split('/')[0] in test['lists']}
    return found, bool(named)


def _declared_guards(index, path, name, status='changed'):
    """Return ``(tests, fallback, silent)`` for one declared source promise.

    A function's block reaches the tests that guard the function and, one
    call deep, those that guard its direct users (``_spread_guards``), the
    same-file users of a member included; a block
    with ``status`` ``'added'`` reaches only the function's guards. A
    top-of-file block reaches the tests whose list names the file, an
    enclosing folder or the module's dotted name, and the tests with no list
    that reach the module or its direct users by their reader's links.
    """
    tests = _declared_path_guards(index, path)
    wholeFile = bool(tests)  # a test that guards the file or its folder whole leaves no owner in it unguarded
    if name == facts.MODULE_PROMISE_UNIT:
        dotted = _dotted_name(path, index['config'])
        tests |= {test for test, found in index['tests'].items() if _names_module(found, path, dotted)}
        reached, fallback = _opaque_guards(index, path), False
        summary = index['modules'].get(dotted)
        for top in sorted(summary['topDefs'] | summary['topNames']) if summary is not None else ():
            callers, broad, _silent = _spread_guards(index, path, top)
            reached |= callers
            fallback |= broad
        tests |= {test for test in reached if _unlinked(index, test)}
        return tests, fallback, []
    summary = index['modules'].get(_dotted_name(path, index['config']))
    name = name.removesuffix(facts.PROMISE_SUFFIX)
    if summary is None or name not in summary['kinds']:
        return tests, False, []
    guards, fallback = _definition_guards(index, path, name, 'changed')
    if status == 'added':
        return tests | guards, fallback, []
    callers, broad, silent = _spread_guards(index, path, name.split('.')[0])
    if '.' in name:  # a member's callers name the member, not its container
        found, wide, quiet = _spread_guards(index, path, name)
        callers, broad, silent = callers | found, broad or wide, sorted(set(silent) | set(quiet))
    return tests | guards | callers, fallback or broad, [] if wholeFile else silent


def _is_promise_unit(name):
    return name == facts.MODULE_PROMISE_UNIT or name.endswith(facts.PROMISE_SUFFIX)


def _export_aliases(oldIndex):
    """Return ``{(module, member): {(module, alias)}}`` for the import bindings of one index, read once."""
    if 'exportAliases' not in oldIndex:
        aliases = {}
        for module, summary in oldIndex['modules'].items():
            for alias in summary['imports']:
                for target, member in _bindings(summary, alias):
                    if member is not None:
                        aliases.setdefault((target, member), set()).add((module, alias))
        oldIndex['exportAliases'] = aliases
    return oldIndex['exportAliases']


def _export_guards(oldIndex, index, path, name, declarations):
    """Return the tests a public binding reaches when its promise changed or disappeared, or None.

    ``name`` is a public import binding or ``__all__`` member of the module at
    ``path``. It is judged against ``oldIndex`` (where it is bound) and
    ``index`` (the newer side); None means the selector would not report it:
    it resolves to no definition with a promise, or its promise is the same.
    The tests are those whose Guards list names the binding under one of its
    exposed names, the file guards of the module, and the guards of callers
    that use the binding.
    """
    config = index['config']
    facade = config['packageName'] + '.' + config['reexport_module'] if config['reexport_module'] else None
    aliases = _export_aliases(oldIndex)
    module = _dotted_name(path, config)
    old = oldIndex['modules'].get(module)
    if old is None:
        return None
    new = index['modules'].get(module, {})
    lost = old['exports'] - new.get('exports', set())
    before = {owner: found for owner in resolve_member(oldIndex, module, name, set())
              if (found := declarations(owner, old=True))}
    if not before:
        return None
    if name not in lost:
        current = {owner: found for owner in resolve_member(index, module, name, set())
                   if (found := declarations(owner, old=False))}
        if before == current or (len(before) == len(current) == 1 and
                                 next(iter(before.values())) == next(iter(current.values()))):
            return None
    # Follow old exposed names, including unchanged facades that import the lost name.
    addresses = {}
    seen = set()
    pending = [(module, name)]
    while pending:
        address = pending.pop()
        if address in seen:
            continue
        seen.add(address)
        home, member = address
        addresses.setdefault(member, set()).add(home)
        pending.extend(aliases.get(address, ()))
        if home == facade:
            pending.append((config['packageName'], member))

    def uses_export(summary):
        return any(_reaches_name(summary, modules, member) for member, modules in addresses.items())

    owners = [
        (oldIndex['modules'][home]['path'], alias)
        for alias, modules in addresses.items()
        for home in modules if home in oldIndex['modules']
    ]
    direct = {
        test for test, summary in oldIndex['tests'].items()
        if any(_name_matches(home, alias, guard, config)
               for home, alias in owners for guard in summary['promises'])
    } | _default_reach(oldIndex, path, {test for test, summary in oldIndex['tests'].items() if uses_export(summary)})
    callers = set()
    for _, ownerPath, ownerName in before:
        for callerPath, callerName in users(oldIndex, ownerPath, ownerName):
            caller = oldIndex['modules'].get(_dotted_name(callerPath, config))
            if caller is not None and uses_export(caller):
                callers |= _definition_guards(oldIndex, callerPath, callerName, 'changed', strict=True)[0]
    if name in lost or module == facade or direct or callers:
        direct |= _declared_path_guards(oldIndex, path)
        return direct | callers
    return None


def _changed_exports(oldIndex, index, paths, declarations):
    """Yield public bindings whose previous promise changed or disappeared."""
    config = index['config']
    for path in sorted(paths):
        module = _dotted_name(path, config)
        old = oldIndex['modules'].get(module)
        if old is None:
            continue
        new = index['modules'].get(module, {})
        lost = old['exports'] - new.get('exports', set())
        rebound = {
            name for name in old['imports']
            if name in old['public'] and _bindings(new, name) != _bindings(old, name)
        }
        for name in sorted(lost | rebound):
            affected = _export_guards(oldIndex, index, path, name, declarations)
            if affected is not None:
                yield path, affected


def _coverage_module():
    from . import coverage as test_graph_coverage
    return test_graph_coverage


def _select_setup_promises(index, previous, oldTree, newTree, changes, opaque, selected, unguarded, fallbacks):
    """Apply written setup guards and protect against unreadable declarations."""
    if not (changes or opaque):
        return
    coverage = _coverage_module()
    sides = ((previous, oldTree), (index, newTree))
    edges = [coverage._index_guards(side, tree, coverage._owner_names(side))[0]
             for side, tree in sides] if changes else []
    testPaths = {path for path in newTree if is_test_file(path, index['config'])}
    for path, unit in sorted(changes):
        name = '' if unit == facts.MODULE_PROMISE_UNIT else unit.removesuffix(facts.PROMISE_SUFFIX)
        guards = set()
        for mapping in edges:
            guards |= coverage._explicit(mapping, (path, name))
        selected |= guards & testPaths
        if not guards:
            unguarded.append((path, name))
    for path in sorted(opaque):
        roots = previous['setupRoots'].get(path, set()) | index['setupRoots'].get(path, set())
        folders = tuple(root.rsplit('/', 1)[0] + '/' for root in roots)
        possible = {test for side, _tree in sides for test, summary in side['tests'].items()
                    if summary['promises'] or test in _declared_path_guards(side, path)}
        possible.update(path for side, _tree in sides for path in side['opaque'].values())
        selected |= {test for test in testPaths if not folders or test.startswith(folders) or test in possible}
        fallbacks.append((path, ''))


def _declared_path_guards(index, path):
    """Return guards naming the source or one of its enclosing directories."""
    parts = path.split('/')
    names = {path} | {'/'.join(parts[:depth]) + '/' for depth in range(1, len(parts))}
    return {test for test, summary in index['tests'].items() if names & summary['fileGuards']}


def _declared_changes(paths, oldTree, newTree, config):
    """Find changed path membership, changed document promises and unknown documents."""
    changed, unknown = set(), set()
    for path in paths:
        if _kind(path, config) != 'declared':
            continue
        if (path in oldTree) != (path in newTree):
            changed.add(path)
        if not _is_declared_source(path, config) or code_reader(path, config) is not None:
            continue
        old, new = oldTree.get(path), newTree.get(path)
        document = _document_reader(path)
        try:
            notebook = document.is_notebook(path)
            before = document.read_document(old, notebook=notebook) if old is not None else None
            after = document.read_document(new, notebook=notebook) if new is not None else None
        except facts.OPAQUE_ERRORS:
            unknown.add(path)
        else:
            if before != after:
                changed.add(path)
    return changed, unknown


def _select_guard_edits(oldCode, newCode, edited, selected, dataChanged, config):
    """Select edited test declarations, reporting those independent of changed data."""
    changedInputs = set(dataChanged)
    changedInputs.update(prefix for prefix, kind in config['kinds'].items()
                         if kind == 'listed' and any(path.startswith(prefix) for path in dataChanged))
    guardOnly = set()
    for path in edited:
        if path in selected or path not in oldCode:
            continue
        reader = code_reader(path, config)
        before = languages.guard_declaration(reader, path, oldCode[path], config)
        after = languages.guard_declaration(reader, path, newCode[path], config)
        if before is None or after is None or before == after:
            continue
        selected.add(path)
        if not before[1] & changedInputs:
            guardOnly.add(path)
    return sorted(guardOnly)


class _Ids(dict):
    """Content hashes for a tree's paths; a path the tree lacks reads as empty."""

    def __missing__(self, path):
        return ''


def _plugin_calls(tree, config):
    """Return ``({source path: the call paths it declares}, {source paths its reader refuses})`` for plugin sources.

    The declared calls come from the reader's facts (``calls``), as every other declaration does.
    """
    calls, unreadable = {}, set()
    for path, raw in tree.items():
        if _source_plugin(path, config) is None:
            continue
        summary = languages.summarize(
            code_reader(path, config), path, raw, config, isTest=is_test_file(path, config),
        )
        if summary is None:
            unreadable.add(path)
        elif summary['calls']:
            calls[path] = summary['calls']
    return calls, unreadable


def _plugin_test_guards(tree, config):
    """Return the guard every native test of a plugin carries from configuration: the setup file it loads.

    This is not a reader fact. The guards a test lists in its own header come from its reader; the setup file is
    named in ``[tool.test_graph.plugins.<name>]``, so a setup edit reruns every test of that plugin.
    """
    guards = {}
    for path in tree:
        name = test_plugin(path, config)
        if name in config.get('plugins', {}) and _source_plugin(path, config) is not None:
            entry = config['plugins'][name]
            guards[path] = {entry['setup'], *_plugin_inputs(name, entry)}
    return guards


def _edited_owner_tests(oldTree, newTree, config):
    """Return the tests that name an owner or file whose own content differs between two trees.

    A whole-file or owner guard follows edits to that input. The plugin
    entries also distinguish a caller's promise input from a body change.
    """
    keys = []
    pythonInput = _python_input(config)
    for tree in (oldTree, newTree):
        ids = _Ids((path, hashlib.sha1(raw, usedforsecurity=False).hexdigest()) for path, raw in tree.items())
        if pythonInput in tree and re.fullmatch(rb'[a-f0-9]{40}', tree[pythonInput]):
            ids[pythonInput] = tree[pythonInput].decode('ascii')
        keys.append(result_keys(tree, ids, config))
    picked, unverified, guarded = set(), set(), set()
    for test, current in keys[1].items():
        stored = keys[0].get(test, {})
        wanted = lambda held: {name: value for name, value in held.items()
                               if name.startswith(('body:', 'file:', 'plugin:', 'prebuilt:', 'reader:file:'))
                               or pythonInput and name == 'input:' + pythonInput}
        if key_mismatch(wanted(stored), wanted(current)):
            picked.add(test)
        for name, value in current.items():
            if name.startswith('plugin:'):
                if value == 'unresolved' or value.startswith('unverified:'):
                    unverified.add(test)
                elif name.startswith('plugin:file:'):
                    guarded.add(name.removeprefix('plugin:file:'))
    return picked, unverified, guarded


@languages.reuse_source_analysis()
def select_tests(oldTree, newTree, config, worktreeLimited=False):
    """Name the test files to rerun for the difference between two trees.

    Promises:
    - Shared setup edits surface for a verification decision. A readable
      setup declaration affects saved passes through its explicit guards.
    - Parsed test guard edits select their own test. Outside the tests root a
      test with a ``Guards:`` list is selected only through it: a code edit
      selects the tests whose guards name the changed function or file; a
      changed or removed function promise also selects the guards of its
      direct users, one call deep, a literal-path loader counting; an added
      function block selects only the function's guards; a top-of-file block
      change selects only the tests whose list names the file, a folder
      holding it or its dotted name. A test with no list is selected through
      its reader's default links (imports, calls, includes) by the same rules.
    - A change to a tracked prebuilt input selects tests of the compilers that can read it.

    Parameters
    ----------
    oldTree, newTree : dict
        ``{path: bytes}`` for the older and the newer version.
    config : dict
        What ``load_config`` returned for this command; the same object ends up as ``index['config']``.
    worktreeLimited : bool, optional
        True if a side is the working tree, which is read only under the roots
        of ``config['kinds']``; it is passed through to the result.

    Returns
    -------
    dict
        ``selected``: test paths to rerun (only test files under the tests root, without
        control characters). ``guard_only``: selected tests due only to a parsed
        guard-list edit. ``edited``: test files added or changed.
        ``changed``: changed definitions as ``(path, qualified name, status)``;
        a name starting with ``@`` is a unit of module code (a bound name, a
        table entry, a statement, or the module docstring of a file that reads
        ``__doc__``). ``unguarded``: changed definitions, units, fixtures and
        data files no test guards, as ``(path, name)`` (the name is empty for
        a data file or a whole conftest). ``fallbacks``: broad cases, as
        ``(path, name)``; the name is empty for a whole opaque module, a
        conftest or a data file. ``notAnalyzed``: changed paths outside every
        root, which select nothing here.
        ``notPrinted``: selected paths that are not safe to print.
        ``opaque``: every ``.py`` file of the newer tree that cannot
        be parsed safely, changed or not; listed only when something changed.
        ``worktreeLimited``: the argument, so a caller can see that changes
        outside the roots were not checked.
    """
    paths = sorted(set(oldTree) | set(newTree))
    changedPaths = [
        path for path in paths
        if oldTree.get(path) != newTree.get(path)
        or (_is_declared_source(path, config) and _refused_source(newTree.get(path)))
    ]
    readerInputs = {*getattr(oldTree, 'reader_inputs', {}), *getattr(newTree, 'reader_inputs', {}),
                    *getattr(oldTree, 'prebuilt_inputs', {}), *getattr(newTree, 'prebuilt_inputs', {})}
    notAnalyzed = [path for path in changedPaths if path not in readerInputs
                   and not _is_code_path(path, config) and not _is_data(path, config)]
    dataChanged = [path for path in changedPaths if _is_data(path, config) and _kind(path, config) != 'declared']
    declaredChanges, unknownDocuments = _declared_changes(changedPaths, oldTree, newTree, config)
    proseEdits = {path for path in dataChanged if _regular_prose(path, oldTree.get(path, b''))
                  and _regular_prose(path, newTree.get(path, b''))}
    oldCode = {path: raw for path, raw in oldTree.items() if _is_code_path(path, config)}
    newCode = {path: raw for path, raw in newTree.items() if _is_code_path(path, config)}
    report = _changed_definitions(oldCode, newCode, config)
    edited = sorted(
        path for path in newCode
        if is_test_file(path, config) and oldCode.get(path) != newCode[path]
    )
    selected = set()
    unguarded = []
    fallbacks = []
    # Nothing analyzed differs: nothing to select, so the HEAD tree is not parsed.
    needles = {_needle(path, config) for path in dataChanged if path not in proseEdits}
    testsPrefix = config['testsPrefix']
    definitions = report['definitions']
    changedBindings = {
        path for path, name, status in definitions
        if not path.startswith(testsPrefix) and status != 'added'
        and name.startswith('@') and not name.startswith('@code:')
        and name != facts.MODULE_PROMISE_UNIT
    }
    unknownPython = {path for path in changedPaths if code_reader(path, config) is not None and _is_declared_source(path, config)
                     and (_refused_source(oldTree.get(path)) or _refused_source(newTree.get(path)))}
    # An owner whose body changed but whose Promises did not selects nothing (saved passes stay current),
    # yet one with a Promises block and no guard must still be named unguarded.
    bodyOwners = []
    promisedNames = {}
    for path, qualName, status in definitions:
        if (path.startswith(testsPrefix) or status == 'deleted' or qualName.startswith('@')
                or _is_promise_unit(qualName) or path not in newCode):
            continue
        if path not in promisedNames:
            promisedNames[path] = languages.definition_digests(code_reader(path, config), path, newCode[path], config, promises=True)[1]
        if qualName + facts.PROMISE_SUFFIX in promisedNames[path]:
            bodyOwners.append((path, qualName))
    needsIndex = bool(bodyOwners or dataChanged or declaredChanges or unknownDocuments or unknownPython
                      or edited or report['opaque'] or changedBindings) or any(
        path.startswith(testsPrefix) or _is_promise_unit(name) for path, name, _status in definitions
    )
    productPaths = set()
    removedImports = {}
    for path in sorted(oldCode.keys() - newCode.keys()):
        if not path.startswith(testsPrefix):
            continue
        summary = _summarize(path, oldCode[path], config)
        if summary is not None:
            imported = summary['imports'].keys() - summary['topDefs'] - summary['topNames']
            if imported:
                removedImports[_dotted_name(path, config)] = (path, imported)
    index = (build_index(newCode, config, needles, removedImports=removedImports, snapshot=newTree)
             if needsIndex else None)
    if index is not None:
        index['added'] = set(newCode) - set(oldCode)
        index['guardMemo'] = {}
        index['retainedModules'] = (oldCode.keys() & newCode.keys()) - set(report['opaque'])
    priorIndex = None

    def previous_index():
        nonlocal priorIndex
        if priorIndex is None:
            priorIndex = build_index(oldCode, config, removedImports=removedImports, snapshot=oldTree)
        return priorIndex

    promiseDigests = {}

    def declarations(owner, *, old):
        if owner is None or owner[0] != 'def':
            return {}
        _tag, path, qualName = owner
        key = (path, old)
        if key not in promiseDigests:
            code = oldCode if old else newCode
            promiseDigests[key] = languages.definition_digests(code_reader(path, config), path, code.get(path), config, promises=True)[1]
        return {
            name[len(qualName):]: digest for name, digest in promiseDigests[key].items()
            if name.endswith(facts.PROMISE_SUFFIX) and (name == qualName + facts.PROMISE_SUFFIX or name.startswith(qualName + '.'))
        }

    setupPaths = set(index['setupRoots']) if index is not None else set()
    registrationChanged = any(
        _is_conftest(path, config) and name.split('[', 1)[0] == '@pytest_plugins'
        for path, name, _status in definitions
    ) or any(_is_conftest(path, config) for path in report['opaque'])
    lostHelper = any(path.startswith(testsPrefix) and not is_test_file(path, config)
                     for path in oldCode.keys() - newCode.keys())
    if index is not None and (registrationChanged or lostHelper):
        setupPaths.update(previous_index()['setupRoots'])
    setupPromises, setupReview = set(), set()
    if index is not None:
        for path, qualName in bodyOwners:
            if not _declared_guards(index, path, qualName + facts.PROMISE_SUFFIX)[0]:
                unguarded.append((path, qualName))
    for path, qualName, status in definitions:
        if not path.startswith(testsPrefix):
            if not _is_promise_unit(qualName):
                continue
            productPaths.add(path)
            tests, fallback, silent = set(), False, []
            for side in ([index] if status == 'added' else [previous_index(), index]):
                found, broad, missed = _declared_guards(side, path, qualName, status)
                tests |= found
                fallback |= broad
                silent.extend(missed)
            selected |= tests
            unguarded.extend(silent)
            if fallback:
                fallbacks.append((path, qualName.removesuffix(facts.PROMISE_SUFFIX)))
            if not tests:
                unguarded.append((path, qualName.removesuffix(facts.PROMISE_SUFFIX)))
            continue
        if is_test_file(path, config):
            if path in newCode:
                selected.add(path)
            continue
        if path in setupPaths:
            if _is_promise_unit(qualName):
                setupPromises.add((path, qualName))
            else:
                setupReview.add((path, qualName))
            continue
        summary = index['modules'].get(_dotted_name(path, config))
        parts = qualName.split('.')
        silent = []
        if qualName.startswith('@'):
            tests, fallback, silent = _unit_guards(index, path, qualName, status)
        elif summary is not None and any(
            summary['kinds'].get('.'.join(parts[:end])) == 'function' for end in range(1, len(parts))
        ):
            continue  # inside a function, whose own hash already covers it
        else:
            tests, fallback = _definition_guards(index, path, qualName, status)
        selected |= tests
        unguarded.extend(silent)
        if fallback:
            fallbacks.append((path, qualName))
        if not tests:
            unguarded.append((path, qualName))
    if changedBindings:
        for path, affected in _changed_exports(previous_index(), index, changedBindings, declarations):
            productPaths.add(path)
            selected |= affected
    opaquePaths = set(report['opaque']) | unknownPython
    opaqueSetup = opaquePaths & setupPaths
    unverified = set()
    for path in sorted(opaquePaths):
        if path in opaqueSetup:
            setupReview.add((path, ''))
        elif is_test_file(path, config):
            if path in newCode:
                selected.add(path)
        else:
            fallbacks.append((path, ''))
            affected = _opaque_guards(index, path) | _opaque_guards(previous_index(), path)
            affected |= _declared_path_guards(index, path)
            if not path.startswith(testsPrefix):
                productPaths.add(path)
                declared = _is_declared_source(path, config)
                for side in (previous_index(), index):
                    if declared:
                        affected.update(_declared_path_guards(side, path))
                    summary = side['modules'].get(_dotted_name(path, config))
                    if summary is not None:
                        for name in summary['kinds']:
                            affected |= _declared_guards(side, path, name + facts.PROMISE_SUFFIX)[0]
                oldUnreadable = path in oldCode and languages.definition_digests(
                    code_reader(path, config), path, oldCode[path], config, promises=True)[0]
                if oldUnreadable:
                    # A prior declaration may have disappeared. Known imports and guards
                    # cannot resolve name-only guards against that lost source.
                    for side in (previous_index(), index):
                        affected |= {test for test, summary in side['tests'].items() if summary['promises']}
                        affected |= {test for test in side['opaque'].values() if is_test_file(test, config)}
                    affected |= {test for test in newCode if is_test_file(test, config)}
                if not affected:
                    affected |= {test for test in newCode if is_test_file(test, config)}
            selected |= affected
            if _is_declared_source(path, config):
                unverified.update(affected)
    if setupPromises or opaqueSetup:
        _select_setup_promises(index, previous_index(), oldTree, newTree, setupPromises, opaqueSetup,
                               selected, unguarded, fallbacks)
    _select_for_data(index, dataChanged, proseEdits, selected, unguarded, fallbacks)
    if dataChanged and config.get('plugins'):
        earlier = previous_index()['readerFiles']
        selected.update(test for path in dataChanged for test in earlier.get(path, ()))
    declaredChanges.update(path for path in productPaths if _kind(path, config) == 'declared')
    for path in sorted(declaredChanges | unknownDocuments):
        guards = _declared_path_guards(index, path) | _declared_path_guards(previous_index(), path)
        if path in unknownDocuments:
            unverified.update(guards or {test for test in newCode if is_test_file(test, config)})
            fallbacks.append((path, ''))
        elif not guards:
            unguarded.append((path, ''))
        selected.update(guards)
    selected.update(unverified)
    # Broad tests reach declared package behavior and watched data the import map cannot see.
    broad = tuple(config['testsPrefix'] + folder + '/' for folder in config['broad_folders'])
    packagePrefix = config['packagePrefix']
    triggers = [
        path for path in changedPaths
        if path not in proseEdits and (
            _kind(path, config) in ('plain', 'listed') and (path in dataChanged or path in productPaths)
            or packagePrefix and path.startswith(packagePrefix) and (path in productPaths or path in dataChanged))
    ]
    if index is not None and broad and triggers:
        found = {path for path in index['tests'] if path.startswith(broad)}
        selected |= found
        if found:
            fallbacks.append((triggers[0], ''))
    selected.update(path for path in edited if path not in oldCode)  # a new test file runs itself
    guardOnly = _select_guard_edits(oldCode, newCode, edited, selected, dataChanged, config)
    selected.intersection_update(newCode)
    if changedPaths or config.get('plugins'):
        affected, pluginUnverified, pluginGuarded = _edited_owner_tests(oldTree, newTree, config)
        selected.update(affected)
        unverified.update(pluginUnverified)
        unguarded = [unit for unit in unguarded if unit[1] or unit[0] not in pluginGuarded]
    printable = sorted(path for path in selected if is_test_file(path, config) and path.isprintable())
    return {
        'selected': printable,
        'guard_only': guardOnly,
        'unverified': sorted(unverified & set(printable)),
        'edited': edited,
        'changed': report['definitions'],
        'unguarded': sorted(set(unguarded)),
        'fallbacks': sorted(set(fallbacks)),
        'setupReview': sorted(setupReview),
        'notAnalyzed': notAnalyzed,
        'notPrinted': sorted(selected - set(printable)),
        'opaque': sorted(index['opaque'].values()) if index else [],
        'worktreeLimited': bool(worktreeLimited),
    }


def _sha256(text):
    """Return the SHA-256 of text as hex."""
    return hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()


def _blob_of(path, ids):
    """Return the 40-hex blob id inside a path's id value."""
    return ids.get(path, '').rpartition(':')[2]


def _nests_outside_functions(summary, name, qualName):
    """Return True if ``qualName`` is nested in the top-level ``name`` with no function between them."""
    if not qualName.startswith(name + '.'):
        return False
    parts = qualName.split('.')
    return all(summary['kinds'].get('.'.join(parts[:end])) == 'class' for end in range(1, len(parts)))


def _support_entries(index, path, raw, ids, closures, edges, testPaths, opaque):
    """Yield ``(entry name, value, holders)`` for one non-test Python file under the tests root.

    There is one entry for each name the file binds at its top level (names
    bound together, or on one line, share an entry), plus ``@rest`` for the
    lines no name covers. A file that cannot be parsed has ``@rest`` alone.
    """
    from_coverage = _coverage_module()._explicit
    setup = path in index['setupRoots']
    below = set()
    for conftest in index['setupRoots'].get(path, ()):
        below |= _tests_below(index, conftest)
    fileGuards = _declared_path_guards(index, path)
    dotted = _dotted_name(path, index['config'])
    reader = code_reader(path, index['config'])
    summary = index['modules'].get(dotted)
    layout = reader.source_layout(raw) if summary is not None and path not in opaque else None
    prefix = f'support:{path}::'
    if summary is None or layout is None:
        holders = _opaque_guards(index, path) | fileGuards | from_coverage(edges, (path, ''))
        if setup:
            folders = tuple(root.rsplit('/', 1)[0] + '/' for root in index['setupRoots'].get(path, ()))
            possible = {test for test, found in index['tests'].items() if found['promises'] or test in _declared_path_guards(index, path)}
            possible.update(opaque for opaque in index['opaque'].values())
            holders |= below | {test for test in testPaths if not folders or test.startswith(folders) or test in possible}
        yield prefix + '@rest', 'opaque:' + _blob_of(path, ids), holders
        return
    kinds = reader.fixture_kinds(layout) if setup else {}
    groups, rest = reader.line_groups(layout)

    def direct(name):
        if kinds.get(name) == 'fixture':
            return {test for test, closure in closures().items() if name in closure}
        return below

    def holders_of(name):
        tests = set(from_coverage(edges, (path, name)))
        for qualName in summary['kinds']:
            if qualName.startswith(name + '.'):
                tests |= from_coverage(edges, (path, qualName))
        if setup:
            if name in kinds or name not in summary['topDefs']:
                return tests | direct(name)
            reached = {name}
            grown = True
            while grown:
                grown = False
                for qualName, refs in summary['refs'].items():
                    top = qualName.split('.')[0]
                    if top not in reached and refs & reached:
                        reached.add(top)
                        grown = True
            for other in reached - {name}:
                if other in kinds:
                    tests |= direct(other)
            return tests
        nested = [name, *(qualName for qualName in summary['kinds'] if _nests_outside_functions(summary, name, qualName))]
        if name in summary['kinds']:
            for qualName in nested:
                tests |= _definition_guards(index, path, qualName, 'changed')[0]
        if name in summary['topNames'] or name in summary['imports']:
            tests |= _unit_guards(index, path, '@' + name, 'changed')[0]
            if name == '__all__':
                for exported in sorted(summary['exports']):
                    tests |= _unit_guards(index, path, f'@__all__[{exported!r}]', 'changed')[0]
        for qualName in [name, *(q for q in summary['kinds'] if q.startswith(name + '.'))]:
            tests |= _deleted_guards(index, path, qualName)
        return tests

    for names, numbers in sorted(groups.items(), key=lambda item: sorted(item[0])):
        holders = set()
        for name in names:
            holders |= holders_of(name)
        yield prefix + ','.join(sorted(names)), reader.lines_hash(layout, numbers), holders
    holders = _module_guards(index, path) | fileGuards | from_coverage(edges, (path, ''))
    if b'__doc__' in raw:
        holders |= _unit_guards(index, path, '@__doc__', 'changed')[0]
    if setup:
        holders |= below
    yield prefix + '@rest', reader.lines_hash(layout, rest), holders


def _guarded_content(token, ids, config, tracked, tree=None):
    """Return a hash of the tracked file or folder a guard names, or None if there is none.

    This is for a guard that has no promise block to resolve to. A file's value is
    its Git blob id; a folder (a token ending in ``/``) gets a hash of the sorted
    ``(path, blob id)`` pairs of the tracked files under it. The blob id comes from
    ``ids`` when the path is listed there, else from the working file. ``tracked``
    caches the ``HEAD`` listing across calls. A name that is not tracked, or has no
    readable file, gives None, so the entry stays ``unresolved``. A ``.py`` file's value is the hash of its
    source without comments and blank lines (``_stable_hash``; its source is read from ``tree`` or from the
    working file, one read more per guarded Python file); any other file keeps its blob id.
    """
    root = config.get('root')
    if root is None:
        return None
    if 'paths' not in tracked:
        try:
            sha = verify_revision(root, 'HEAD')
            tracked['paths'] = set() if sha is None else set(list_revision(root, sha))
        except (OSError, RuntimeError):
            tracked['paths'] = set()
    folder = token.endswith('/')
    names = sorted(path for path in tracked['paths'] if path.startswith(token)) if folder else (
        [token] if token in tracked['paths'] else [])
    pairs = []
    for path in names:
        python = code_reader(path, config) is not None
        if path in ids:
            raw = (tree or {}).get(path)
            if python and raw is None:
                found = read_tracked(root, path, True)
                raw = None if found is None else found[1]
            pairs.append([path, _stable_hash(path, raw, _blob_of(path, ids), config)])
            continue
        found = read_tracked(root, path, python)
        if found is not None:
            pairs.append([path, _stable_hash(path, found[1], found[0], config)])
    if not pairs:
        return None
    return pairs[0][1] if not folder else _sha256(json.dumps(pairs))


def _add_plugin_keys(keys, tree, ids, config, calls, unreadable, guards, edges):
    """Add the entries that only a plugin has: the setup file's content, and each declared call's promise."""
    def file_value(path):
        if path not in tree or _kind(path, config) is None:
            return 'unresolved'
        if path in unreadable:
            return 'unverified:' + _blob_of(path, ids)
        return _stable_hash(path, tree[path], ids[path], config)

    for test, files in guards.items():
        if test in keys:
            keys[test].update(('plugin:file:' + path, file_value(path)) for path in files)
    for caller, targets in calls.items():
        # The caller declares its calls for the whole file, so every guard on the file or one of its definitions counts.
        tests = set().union(*(found for (path, _name), found in edges.items() if path == caller))
        if not tests:
            continue
        for callee in targets:
            value = file_value(callee)
            if value != 'unresolved' and not value.startswith('unverified:'):
                if _is_code_path(callee, config):
                    reader = code_reader(callee, config)
                    refused, _ = languages.definition_digests(reader, callee, tree[callee], config, promises=True)
                    value = ('unverified:' + _blob_of(callee, ids) if refused else
                             _sha256(json.dumps(languages.block_digests(reader, callee, tree[callee], config), sort_keys=True)))
                else:
                    value = 'unresolved'
            for test in tests:
                if test in keys:
                    keys[test]['plugin:promise:' + callee] = value


@languages.reuse_source_analysis()
def result_keys(tree, ids, config, *, partial_tests=None):
    """Return ``{test path: {entry: value}}``: what each test file's saved result rests on.

    ``tree`` and ``ids`` are as ``read_worktree`` and ``read_revision`` return them.

    Promises:
    - Each test file's key describes the inputs it guards and uses in the supplied tree, by the rules ``select_tests`` selects with,
      except that a new function block, which selects only the function's guards, also makes its callers' guards stale.
    - Comparable input hashes come from the source or Git blob IDs. They do
      not depend on Python's syntax tree dump format.
    - Include reader-requested metadata dependencies; absent or unreadable inputs cannot reuse saved results.
    - Keep partial reader answers eligible for saved results. If supplied, add their test paths to ``partial_tests``.
    - Bind tracked prebuilt compiler inputs to the languages that can read them.
    - Use snapshot IDs for inferred whole-file inputs and reject saved passes for explicit reader refusals.
    - Require fresh compiler results when a project enables strict input checks.
    - Bind a checkout-relative Python interpreter to Python tests by its committed bytes.
    """
    codeTree = {path: raw for path, raw in tree.items() if _is_code_path(path, config)}
    allPaths = {path for path in tree if _kind(path, config) is not None}
    dataPaths = sorted(path for path in allPaths if _is_data(path, config) and _kind(path, config) != 'declared')
    needles = {_needle(path, config) for path in dataPaths}
    index = build_index(codeTree, config, needles, snapshot=tree)
    index['added'] = set()
    index['guardMemo'] = {}
    opaque = set(index['opaque'].values()) | {
        path for path, raw in codeTree.items()
        if languages.definition_digests(code_reader(path, config), path, raw, config, promises=False)[0]}
    index['retainedModules'] = set(codeTree) - opaque
    testPaths = sorted(path for path in codeTree if is_test_file(path, config))
    testSet = set(testPaths)
    keys = {path: {'graph:key': '1'} for path in testPaths}
    broad = [path for path in testPaths if path.startswith(
        tuple(config['testsPrefix'] + folder + '/' for folder in config['broad_folders']))]
    broadEntries = []
    packagePrefix = config['packagePrefix']

    def put(entry, value, holders, path=None):
        for test in sorted(holders & testSet):
            keys[test][entry] = value
        kind = _kind(path, config) if path is not None else None
        if path is not None and (kind in ('plain', 'listed') or packagePrefix and path.startswith(packagePrefix)):
            broadEntries.append((entry, value))

    # The test files' own entries.
    for path in testPaths:
        raw = codeTree[path]
        reader = code_reader(path, config)
        testDigest = languages.test_hash(reader, path, raw, config, opaque=path in opaque)
        declaration = None if testDigest is None else languages.guard_declaration(reader, path, raw, config)
        blob = _blob_of(path, ids)
        keys[path]['test:' + path] = 'opaque:' + blob if testDigest is None else testDigest
        keys[path]['guards:' + path] = 'opaque:' + blob if declaration is None else _sha256(json.dumps(
            [sorted(declaration[0]), sorted(declaration[1]), sorted(declaration[2])]))

    # Promise blocks and the public names that carry them.
    def declarations(owner, *, old):
        if owner is None or owner[0] != 'def' or owner[1] in opaque:
            return {}
        _tag, ownerPath, qualName = owner
        return {
            name[len(qualName):]: digest
            for name, digest in languages.block_digests(
                code_reader(ownerPath, config), ownerPath, codeTree.get(ownerPath), config).items()
            if name.endswith(facts.PROMISE_SUFFIX) and (name == qualName + facts.PROMISE_SUFFIX or name.startswith(qualName + '.'))
        }

    emptyIndex = build_index({}, config)
    for path in sorted(codeTree):
        if path.startswith(config['testsPrefix']):
            continue
        declared = _kind(path, config) == 'declared'
        if path in opaque:
            value = ('unverified:' + _blob_of(path, ids) if declared and _refused_source(codeTree[path])
                     else _stable_hash(path, codeTree[path], ids[path], config))
            put('opaque:' + path, value, testSet, path)
            continue
        for unit, digest in languages.block_digests(code_reader(path, config), path, codeTree[path], config).items():
            tests = _declared_guards(index, path, unit)[0]
            if declared:
                tests = tests | _declared_path_guards(index, path)
            put(f'promise:{path}::{unit.removesuffix(facts.PROMISE_SUFFIX)}', digest, tests, path)
        summary = index['modules'].get(_dotted_name(path, config))
        if summary is None:
            continue
        for name in sorted(summary['exports'] | {name for name in summary['imports'] if name in summary['public']}):
            tests = _export_guards(index, emptyIndex, path, name, declarations)
            if tests is None:
                continue
            bindings = _bindings(summary, name)
            owners = [owner for owner in sorted(resolve_member(index, _dotted_name(path, config), name, set()))
                      if owner[0] == 'def']
            if len(owners) == 1 and len(bindings) <= 1:
                owner = owners[0]
                value = [[list(bindings[0]) if bindings else None, name in summary['exports']], owner[1], owner[2],
                         sorted(declarations(owner, old=True).items())]
            else:
                value = [[bindings, name in summary['exports']],
                         [(owner[1:], sorted(declarations(owner, old=True).items())) for owner in owners]]
            put(f'export:{path}::{name}', _sha256(json.dumps(value)), tests, path)

    # Markdown in a declared root.
    for path in sorted(allPaths):
        if _kind(path, config) != 'declared' or code_reader(path, config) is not None:
            continue
        raw = tree[path]
        guards = _declared_path_guards(index, path)
        if not _is_prose(path):
            put('declared:' + path, ids[path], guards)
            continue
        try:
            document = None if _refused_source(raw) else _document_reader(path).read_document(raw, notebook=False)
            value = 'unverified:' + _blob_of(path, ids) if _refused_source(raw) else (
                'none' if document is None else _sha256(document[0]))
        except facts.OPAQUE_ERRORS:
            value = 'unverified:' + _blob_of(path, ids)
        put('declared:' + path, value, guards or (testSet if value.startswith('unverified:') else set()))

    # Whole files, owners and tokens a test names.
    coverage = _coverage_module()
    calls, unreadable = _plugin_calls(tree, config) if config.get('plugins') else ({}, set())
    pluginGuards = _plugin_test_guards(tree, config) if config.get('plugins') else {}
    inputPaths = {path for name, entry in config.get('plugins', {}).items() for path in _plugin_inputs(name, entry)}
    pythonInput = _python_input(config)
    if pythonInput:
        inputPaths.add(pythonInput)
    inputIds = {ids[path] for path in inputPaths if path in ids and re.fullmatch(_HEX40, ids[path])}
    root = config.get('root')
    missing = {blob for blob in inputIds if (str(root), blob) not in _INPUT_DIGESTS}
    if missing and root is not None:
        blobs = read_local_blobs(root, missing)
        if len(_INPUT_DIGESTS) + len(blobs) > 512:
            _INPUT_DIGESTS.clear()
        for blob, raw in blobs.items():
            if raw is not None:
                _INPUT_DIGESTS[(str(root), blob)] = hashlib.sha256(raw).hexdigest()
    prebuilt = getattr(tree, 'prebuilt_inputs', {})
    prebuiltDigests = {}
    for name, suffixes in _prebuilt_suffixes(config).items():
        inputs = sorted((path, blob) for path, blob in prebuilt.items() if _is_prebuilt(path, suffixes, config))
        if inputs:
            prebuiltDigests[name] = _sha256(json.dumps(inputs))
    for test in testPaths:
        name = test_plugin(test, config)
        if name in config.get('plugins', {}):
            if name in prebuiltDigests:
                keys[test]['prebuilt:' + name] = prebuiltDigests[name]
            if config['plugins'][name].get('strict_inputs', False):
                keys[test]['strict_inputs'] = 'true'
        paths = _plugin_inputs(name, config['plugins'][name]) if name in config.get('plugins', {}) else ()
        if name == 'python' and pythonInput:
            paths = (pythonInput,)
        for path in paths:
            blob = ids.get(path, '')
            digest = _INPUT_DIGESTS.get((str(root), blob))
            keys[test]['input:' + path] = digest if digest else 'unverified:' + blob
    edges, _resolutions, _tokens, issues = coverage._index_guards(
        index, allPaths, coverage._owner_names(index), plugin_guards=pluginGuards)
    layouts = {}
    for (ownerPath, ownerName), tests in sorted(edges.items()):
        if ownerName == '':
            put(f'file:{ownerPath}', _stable_hash(ownerPath, codeTree.get(ownerPath), ids[ownerPath], config), tests)
            if ownerPath in unreadable:
                put(f'plugin:file:{ownerPath}', 'unverified:' + _blob_of(ownerPath, ids), tests)
            continue
        digest = None if ownerPath in opaque else languages.owner_hash(
            code_reader(ownerPath, config), ownerPath, codeTree.get(ownerPath), ownerName, config, layouts=layouts)
        put(f'body:{ownerPath}::{ownerName}', digest or _sha256(ids.get(ownerPath, '')), tests)
    tracked = {}
    for kind, test, token in sorted(issues):
        if kind in ('unresolved-guard', 'ambiguous-guard', 'unreadable-guard') and test in keys:
            value = _guarded_content(token, ids, config, tracked, tree) if kind == 'unresolved-guard' else None
            keys[test]['guard:' + token] = value or 'unresolved'

    # Data files.
    for path in dataPaths:
        found, _broad = _data_guards(index, path, _regular_prose(path, tree[path]))
        put('data:' + path, ids[path], found, path if not _regular_prose(path, tree[path]) else None)
    for path in index['readerFiles'].keys() - set(dataPaths):
        value = ids.get(path, 'unresolved')
        put('reader:file:' + path, value, index['readerFiles'][path])

    # Helpers, fixtures and plugins under the tests root.
    closures = {}

    def fixture_closures():
        if not closures:
            closures.update({test: _fixture_closure(index, summary['fixtureNames'])
                             for test, summary in index['tests'].items()})
        return closures

    for path in sorted(codeTree):
        if path.startswith(config['testsPrefix']) and not is_test_file(path, config):
            for entry, value, holders in _support_entries(
                    index, path, codeTree[path], ids, fixture_closures, edges, testPaths, opaque):
                put(entry, value, holders)

    for test in broad:
        keys[test].update(broadEntries)
    _add_plugin_keys(keys, tree, ids, config, calls, unreadable, pluginGuards, edges)
    for test, paths in index['readerDependencies'].items():
        for path in paths:
            blob, raw = getattr(tree, 'reader_inputs', {}).get(path, (ids.get(path), tree.get(path)))
            value = ('unresolved' if blob is None else
                     'unverified:' + blob if raw is None or test in index['readerUnavailable'] else blob)
            keys[test]['plugin:file:' + path] = value
    for test in index['readerUnavailable']:
        keys[test]['plugin:reader:' + test] = 'unverified:' + _blob_of(test, ids)
    if partial_tests is not None:
        partial_tests.update(index['readerPartial'])
    return keys


def key_mismatch(stored, current):
    """Return the sorted names of the entries in which two keys differ.

    An entry that is in only one key differs. An entry of ``current`` whose value
    is ``unresolved`` or starts with ``unverified:`` always differs, since it
    cannot be compared.
    """
    names = {name for name in stored.keys() | current.keys() if stored.get(name) != current.get(name)}
    names.update(
        name for name, value in current.items() if value == 'unresolved' or value.startswith('unverified:'))
    return sorted(names)


def read_revision(root, sha, config):
    """Return ``(tree, ids)`` for one commit, as ``select`` builds its newer side, or None.

    Every Git call is local: it fetches nothing and honors no replace ref. None
    unless ``sha`` is a 40-hex commit id that Git returns unchanged, or if Git
    fails. A blob over the size limit reads as an unparseable stand-in.

    Promises:
    - Read only a verified 40-hex commit through local Git and return its tree and IDs.
    - Return None on revision or Git read failure; mark oversized source as unparseable.
    """
    if not isinstance(sha, str) or not re.fullmatch(_HEX40, sha):
        return None
    try:
        if verify_revision(root, sha) != sha:
            return None
        listing = list_revision(root, sha)
        _old, tree = build_trees(root, {}, listing, False, config)
    except (OSError, RuntimeError):
        return None
    ids = {}
    for path, (blobId, content) in listing.items():
        ids[path] = blobId if _is_code_path(path, config) else _data_value(path, blobId, content).decode('ascii')
    for path, raw in tree.items():
        if len(raw) > facts.SIZE_LIMIT_BYTES:
            tree[path] = b'\0oversized ' + ids[path].rpartition(':')[2].encode('ascii')
    return tree, ids


def failure_spread(tree, failedFiles, config):
    """Return the test files that guard the direct users of what a failed file guards.

    Every definition of the package and the test helpers is asked which test
    files guard it (``guards``: a product definition through ``Guards:`` lists
    and the import reach of tests with no list, a test helper by import too); those that a failed file guards are
    kept, and the union of ``_spread_guards`` over their top-level names is
    returned, one level, minus the failed files themselves.

    Parameters
    ----------
    tree : dict
        ``{path: bytes}`` as ``read_worktree`` returns it.
    failedFiles : iterable of str
        Test paths that failed.
    config : dict
        What ``load_config`` returned for this command.

    Returns
    -------
    list of str
        Sorted, printable test paths.
    """
    failed = set(failedFiles)
    index = build_index({path: raw for path, raw in tree.items() if _is_code_path(path, config)}, config, snapshot=tree)
    spread = set()
    for summary in index['modules'].values():
        path = summary['path']
        if is_test_file(path, config) or _is_conftest(path, config):
            continue
        tops = {
            qualName.split('.')[0] for qualName in summary['refs']
            if guards(index, path, qualName) & failed
        }
        for top in tops:
            spread |= _spread_guards(index, path, top)[0]
    if config.get('plugins'):
        calls, _ = _plugin_calls(tree, config)
        pluginGuards = _plugin_test_guards(tree, config)
        paths = {path for path in tree if _kind(path, config) is not None}
        coverage = _coverage_module()
        edges, _, _, _ = coverage._index_guards(
            index, paths, coverage._owner_names(index), plugin_guards=pluginGuards)
        failedInputs = {path for (path, _), tests in edges.items() if tests & failed}
        for caller, targets in calls.items():
            if failedInputs.intersection(targets):
                spread.update(*(found for (path, _name), found in edges.items() if path == caller))
    return sorted(
        path for path in spread - failed
        if is_test_file(path, config) and path.isprintable()
    )


def display(text):
    """Return a path that is safe to show in a terminal: the session kernel's one display encoder."""
    return session_kernel().encode_display(text)


_CONFIG_LIMIT = 64 * 1024
_CONFIG_STRING = 100
_CONFIG_LIST = 32
_CONFIG_KINDS = {'package': 'walked', 'tests': 'walked', 'code': 'code', 'plain': 'plain',
                 'listed': 'listed', 'declared': 'declared'}
_OPTIONAL_CONFIG_KEYS = {'unread_folders', 'unread_files', 'text_guards', 'pythonpath', 'release_env_drop', 'plugins',
                         'launchers', 'routine_run_file_threshold', 'broad_run_file_threshold'}
_CONFIG_KEYS = {
    'roots': list, 'root_files': list, 'reexport_module': str, 'dispatch_file': str, 'dispatch_prefix': str,
    'skip_marker': str, 'skip_folder': str,
    'broad_folders': list, 'program_folders': list, 'home_files': list,
    'deps_skip_extras': list, 'deps_skip_packages': list, 'programs': list,
}
# Table keys that only steer what the selector reads or which files a canary runs. They cannot change a
# test's result, so the environment fingerprint's settings hash leaves them out.
_CLERICAL_KEYS = frozenset({'unread_folders', 'unread_files', 'broad_folders', 'text_guards', 'root_files', 'home_files',
                            'launchers', 'routine_run_file_threshold', 'broad_run_file_threshold'})
_ENTRY_KEYS = frozenset({'tests', 'setup', 'canaries', 'canary_folders'})  # every language's own entry keys
IDENTIFIER = r'[A-Za-z_][A-Za-z0-9_]{0,99}'
_PROGRAM_NAME = r'[A-Za-z0-9][A-Za-z0-9._-]{0,39}'
_FOLDER_PART = r'[A-Za-z0-9_][A-Za-z0-9._-]*'
_HOME_PART = r'\.?[A-Za-z0-9_][A-Za-z0-9._-]*'
_DEPS_NAME = r'[A-Za-z0-9][A-Za-z0-9._-]*'
_OPERATORS = ('and', 'or', 'not')


def _plugin_inputs(name, entry):
    """Ask a runner which configured files belong in its result keys."""
    if not set(entry) - {'tests', 'setup', 'canaries'}:
        return set()
    method = getattr(languages.runner_for(name), 'project_inputs', None)
    return method(entry) if method else set()


def entry_setting(config, name, key, default=None):
    """Return one setting of an enabled language's entry in ``config['plugins']`` (or ``default``)."""
    return config.get('plugins', {}).get(name, {}).get(key, default)


def _root_settings_files(plugins):
    """Return ``{(language, key): file name}``: the settings files the registered languages' entries name in the root."""
    return {(name, key): entry[key] for name, entry in plugins.items()
            if name in languages.BACKENDS and isinstance(entry, dict)
            for key in getattr(languages.runner_for(name), 'root_file_keys', ()) if key in entry}


def _python_input(config):
    path = entry_setting(config, 'python', 'python_interpreter', '')
    return path if '/' in path and not os.path.isabs(path) else None


def _config_text(value, key, pattern, empty=False):
    """Return ``value`` if it is text of at most 100 characters that fully matches ``pattern``.

    ``empty`` also accepts ``''`` (the feature is off). Anything else raises ``ValueError`` naming ``key``.
    """
    if not isinstance(value, str) or len(value) > _CONFIG_STRING:
        raise ValueError(f'{key}: must be text of at most {_CONFIG_STRING} characters')
    if not value:
        if empty:
            return value
        raise ValueError(f'{key}: must not be empty')
    if not re.fullmatch(pattern, value) or value in _OPERATORS and pattern == IDENTIFIER:
        raise ValueError(f'{key}: {display(value)[:60]} does not follow the rule for its kind')
    return value


def _config_path(value, key, home=False, empty=False):
    """Return the ``/``-separated parts of a folder or file path the table names.

    Each part is a plain name (a repository part may not start with ``.``; a home part may, but not
    ``.git``), not ending in ``.``, not a reserved device name; the path has no leading or trailing ``/``.
    """
    if empty and value == '':
        return []
    if not isinstance(value, str):
        raise ValueError(f'{key}: must be text')
    parts = value.split('/')
    for part in parts:
        _config_text(part, key, _HOME_PART if home else _FOLDER_PART)
        if (part.endswith('.') or part.split('.', 1)[0].rstrip(' ').upper() in _RESERVED_NAMES
                or home and part.casefold() == '.git'):
            raise ValueError(f'{key}: {display(part)[:60]} is not allowed in a path')
    if len(value) > _CONFIG_STRING:
        raise ValueError(f'{key}: a path may hold at most {_CONFIG_STRING} characters')
    return parts


def _config_entries(value, key, keys, limit=_CONFIG_LIST):
    """Return the entries of a list of tables, each holding only ``keys`` (a dict of name to required)."""
    if not isinstance(value, list) or len(value) > limit or not all(isinstance(entry, dict) for entry in value):
        raise ValueError(f'{key}: must be a list of at most {limit} tables')
    for entry in value:
        extra = set(entry) - set(keys)
        if extra:
            raise ValueError(f'{key}: unknown key {display(str(sorted(extra)[0]))[:60]}')
        missing = [name for name, required in keys.items() if required and name not in entry]
        if missing:
            raise ValueError(f'{key}: an entry has no {missing[0]}')
    return value


def _moved_key(key):
    """Return the language that accepts a table key which used to sit at the top level, or None."""
    for name in languages.BACKENDS:
        if key in getattr(languages.runner_for(name), 'moved_keys', ()):
            return name
    return None


def _validate_plugins(table, testsPath):
    """Check plugin names, scopes and tracked input names as data.

    Promises:
    - Refuse a table that enables no language, an unregistered name, and an entry without ``tests`` and at least one
      canary file or canary folder (a language with declarations also needs ``setup``).
    - Refuse two scopes that overlap on the same suffix; scopes of different suffixes may share a folder.
    """
    plugins = table.get('plugins')
    if not isinstance(plugins, dict) or not plugins:
        raise ValueError('plugins: the table enables no language; add [tool.test_graph.plugins.<name>] '
                         '(`python dev/tools/test_graph.py init --convert` moves an older table)')
    if len(plugins) > len(languages.BACKENDS):
        raise ValueError('plugins: must be a table of registered plugin settings')
    skip = table['skip_folder']
    scopes = []
    for name, entry in plugins.items():
        plugin = languages.test_files(name)
        if plugin is None:
            raise ValueError('plugins: an unregistered plugin was named')
        label = 'plugins.' + name
        needed = {'tests', 'setup'} if plugin.declaration_extension else {'tests'}
        if not isinstance(entry, dict) or not needed <= set(entry) or not ({'canaries', 'canary_folders'} & set(entry)):
            raise ValueError(f'{label}: supply {", ".join(sorted(needed))}, canaries or canary_folders, '
                             'and optional program names')
        extra = set(entry) - _ENTRY_KEYS
        keys = getattr(languages.runner_for(name), 'program_keys', frozenset()) if extra else frozenset()
        if extra - keys:
            raise ValueError(f'{label}: unknown runner setting')
        runner = languages.runner_for(name)
        validator = getattr(runner, 'validate_settings', None) if extra or getattr(runner, 'requires_settings', False) else None
        if validator:
            validator(entry)
        for key in (() if validator else extra):
            value = entry[key]
            if not isinstance(value, str) or not value or len(value) > _CONFIG_STRING or not value.isprintable():
                raise ValueError(f'{label}.{key}: use a printable program name or path')
            if len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
                raise ValueError(f'{label}.{key}: network paths are not allowed')
            if not os.path.isabs(value) and '/' in value:
                if '\\' in value or ':' in value or any(part in ('', '.', '..') for part in value.split('/')):
                    raise ValueError(f'{label}.{key}: use a plain checkout-relative path')
        prefix = '/'.join(_config_path(entry['tests'], label + '.tests')) + '/'
        suffix = plugin.suffix.casefold()
        if not prefix.startswith(testsPath + '/') or any(
                suffix == other and (prefix.casefold().startswith(base) or base.startswith(prefix.casefold()))
                for base, other in scopes):
            raise ValueError(f'{label}.tests: use a distinct scope inside the tests root')
        scopes.append((prefix.casefold(), suffix))
        if plugin.declaration_extension:
            setup = '/'.join(_config_path(entry['setup'], label + '.setup'))
            reserved = set(table.get('unread_files', ())) | set(_root_settings_files(plugins).values())
            if (not setup.endswith(plugin.declaration_extension) or plugin.test_name(setup.rsplit('/', 1)[-1])
                    or setup in reserved or any(setup.startswith(folder + '/') for folder in table.get('unread_folders', ()))):
                raise ValueError(f'{label}.setup: use a readable plugin source file outside test discovery')
        canaries = entry.get('canaries', [])
        folders = entry.get('canary_folders', [])
        if (not isinstance(canaries, list) or not isinstance(folders, list) or len(canaries) > _CONFIG_LIST
                or len(folders) > _CONFIG_LIST or not canaries and not folders):
            raise ValueError(f'{label}.canaries: name one or more test files or canary folders '
                             f'(at most {_CONFIG_LIST} each)')
        for path in canaries:
            support = (isinstance(path, str) and path.startswith(prefix)
                       and test_graph_plugins.in_support_folder(plugin, path[len(prefix):]))
            if not support:
                _config_path(path, label + '.canaries')
            if (support or not path.startswith(prefix) or not plugin.test_name(path.rsplit('/', 1)[-1])
                    or path in table.get('unread_files', ())
                    or any(path.startswith(folder + '/') for folder in table.get('unread_folders', ()))
                    or skip and path.casefold().startswith(f'{testsPath}/{skip}/'.casefold())):
                raise ValueError(f'{label}.canaries: use test files within the plugin scope')
        if len({path.casefold() for path in canaries}) != len(canaries):
            raise ValueError(f'{label}.canaries: test files must be distinct')
        for folder in folders:
            full = (prefix + '/'.join(_config_path(folder, label + '.canary_folders'))).casefold()
            if skip and (full == f'{testsPath}/{skip}'.casefold() or full.startswith(f'{testsPath}/{skip}/'.casefold())):
                raise ValueError(f'{label}.canary_folders: a canary folder may not be inside the skip folder')


def _validate_table(table):
    """Raise ``ValueError`` naming the key unless ``table`` follows every rule of the configuration table.

    The rules are the plan's Validation paragraph; this checks values only (no file is looked at).
    """
    if not isinstance(table, dict):
        raise ValueError('[tool.test_graph] must be a table')
    for key in table:
        if key not in _CONFIG_KEYS and key not in _OPTIONAL_CONFIG_KEYS:
            if (home := _moved_key(key)) is not None:
                raise ValueError(f'{display(str(key))[:60]}: this key now belongs in [tool.test_graph.plugins.{home}]; '
                                 'run `python dev/tools/test_graph.py init --convert`')
            raise ValueError(f'unknown key {display(str(key))[:60]}')
    for key, kind in _CONFIG_KEYS.items():
        if key not in table:
            raise ValueError(f'{key}: the key is absent')
        if not isinstance(table[key], kind) or isinstance(table[key], bool):
            raise ValueError(f'{key}: must be {"text" if kind is str else "a list"}')
    key = 'launchers'
    launchers = table.get(key, [])
    if not isinstance(launchers, list) or len(launchers) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} names')
    for value in launchers:
        _config_text(value, key, r'[A-Za-z0-9][A-Za-z0-9-]*')
    if len(set(launchers)) != len(launchers):
        raise ValueError(f'{key}: names must be unique')
    key = 'unread_folders'
    unread = table.get(key, [])
    if not isinstance(unread, list) or len(unread) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} folders')
    for value in unread:
        _config_path(value, key)
    if len(set(unread)) != len(unread):
        raise ValueError(f'{key}: folders must be unique')
    key = 'unread_files'
    unread = table.get(key, [])
    if not isinstance(unread, list) or len(unread) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} files')
    for value in unread:
        _config_path(value, key)
    if len(set(unread)) != len(unread):
        raise ValueError(f'{key}: files must be unique')
    key = 'pythonpath'
    extra = table.get(key, [])
    if not isinstance(extra, list) or len(extra) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} folders')
    for value in extra:
        _config_path(value, key)
    if len(set(extra)) != len(extra):
        raise ValueError(f'{key}: folders must be unique')
    if not isinstance(table.get('text_guards', True), bool):
        raise ValueError('text_guards: must be true or false')
    for key in ('root_files', 'broad_folders', 'program_folders', 'home_files', 'deps_skip_extras',
                'deps_skip_packages'):
        if len(table[key]) > _CONFIG_LIST:
            raise ValueError(f'{key}: at most {_CONFIG_LIST} entries')
    roots = _config_entries(table['roots'], 'roots', {'path': True, 'kind': True, 'name': False}, 16)
    if not roots:
        raise ValueError('roots: at least one root is needed')
    seen = []
    for entry in roots:
        parts = _config_path(entry['path'], 'roots')
        if not isinstance(entry['kind'], str) or entry['kind'] not in _CONFIG_KINDS:
            raise ValueError(f'roots: the kind must be one of {", ".join(_CONFIG_KINDS)}')
        if (entry['kind'] == 'package') != ('name' in entry):
            raise ValueError('roots: only the package root has a name, and it must')
        if 'name' in entry:
            _config_text(entry['name'], 'roots', IDENTIFIER)
            if len(parts) != 1:
                raise ValueError('roots: the package path must be one folder name')
        seen.append('/'.join(parts).casefold() + '/')
    kinds = [entry['kind'] for entry in roots]
    if kinds.count('package') > 1 or kinds.count('tests') != 1 or not ({'package', 'code'} & set(kinds)):
        raise ValueError('roots: one tests root, at most one package root, and at least one package or code root')
    for index, prefix in enumerate(seen):
        if any(prefix.startswith(other) or other.startswith(prefix) for other in seen[:index]):
            raise ValueError('roots: no root may be inside, or equal to, another')
    _config_text(table['reexport_module'], 'reexport_module', IDENTIFIER, empty=True)
    if 'package' not in kinds:
        for key in ('reexport_module', 'dispatch_file'):
            if table[key]:
                raise ValueError(f'{key}: must be empty without a package root')
    if table['dispatch_file'] and not _config_path(table['dispatch_file'], 'dispatch_file')[-1].endswith('.py'):
        raise ValueError('dispatch_file: must end in .py')
    _config_text(table['dispatch_prefix'], 'dispatch_prefix', IDENTIFIER, empty=True)
    if bool(table['dispatch_file']) != bool(table['dispatch_prefix']):
        raise ValueError('dispatch_prefix: empty exactly when dispatch_file is empty')
    _config_text(table['skip_marker'], 'skip_marker', IDENTIFIER, empty=True)
    for key in ('routine_run_file_threshold', 'broad_run_file_threshold'):
        if key in table and (type(table[key]) is not int or not 0 < table[key] <= 10000):
            raise ValueError(f'{key}: must be a whole number from 1 to 10000')
    drop = table.get('release_env_drop', [])
    if not isinstance(drop, list) or len(drop) > _CONFIG_LIST:
        raise ValueError(f'release_env_drop: use a list of at most {_CONFIG_LIST} variable names')
    for key in drop:
        _config_text(key, 'release_env_drop', r'[A-Za-z_][A-Za-z0-9_]*')
    if len({key.upper() for key in drop}) != len(drop):
        raise ValueError('release_env_drop: use distinct variable names')
    taken = {entry['path'].split('/')[0].casefold() for entry in roots}
    plugins = table.get('plugins')
    for (_, key), value in _root_settings_files(plugins if isinstance(plugins, dict) else {}).items():
        if len(_config_path(value, key)) != 1:
            raise ValueError(f'{key}: must be a file name in the root')
        taken.add(value.casefold())
    for name in table['root_files']:
        if len(_config_path(name, 'root_files')) != 1 or name.casefold() in taken:
            raise ValueError('root_files: use distinct file names in the root that do not match other roots or a '
                             "language's settings file")
        taken.add(name.casefold())
    testsPath = next(entry['path'] for entry in roots if entry['kind'] == 'tests')
    _validate_plugins(table, testsPath)
    for folder in table['broad_folders']:
        _config_path(folder, 'broad_folders')
    for folder in table['program_folders']:
        _config_path(folder, 'program_folders', home=True)
    fileNames = [_config_path(name, 'home_files', home=True)[-1].casefold() for name in table['home_files']]
    if len(set(fileNames)) != len(fileNames):
        raise ValueError('home_files: the file names must differ')
    for name in table['deps_skip_extras']:
        _config_text(name, 'deps_skip_extras', _DEPS_NAME)
    for name in table['deps_skip_packages']:
        _config_text(name, 'deps_skip_packages', _DEPS_NAME + r'\*?')
    programs = _config_entries(table['programs'], 'programs', {'name': True, 'marker': False})
    names = [_config_text(entry['name'], 'programs', _PROGRAM_NAME).casefold() for entry in programs]
    if len(set(names)) != len(names) or any(
            name.split('.', 1)[0].rstrip(' ').upper() in _RESERVED_NAMES for name in names):
        raise ValueError('programs: names must differ ignoring case and not be a device name')
    markers = [_config_text(entry['marker'], 'programs', IDENTIFIER) for entry in programs if 'marker' in entry]
    guard = entry_setting(table, 'python', 'guard_marker', '')
    if len(set(markers)) != len(markers) or set(markers) & {table['skip_marker'], guard}:
        raise ValueError('programs: markers must differ from each other and from the skip and guard markers')
    if table['skip_marker'] and table['skip_marker'] == guard:
        raise ValueError('guard_marker: must differ from skip_marker')


def _exact_entry(pathBase, parts, key, isFile=False):
    """Check that each part is the exact name (case too) of an entry of its parent; return the path.

    Every part must be a real folder (no link or junction); the last must be a regular, non-link
    file when ``isFile``. Raises ``ValueError`` naming ``key``.
    """
    pathCurrent = Path(pathBase)
    for index, part in enumerate(parts):
        wantFile = isFile and index == len(parts) - 1
        try:
            with os.scandir(pathCurrent) as entries:
                found = next((entry for entry in entries if entry.name == part), None)
        except OSError:
            found = None
        if found is None:
            raise ValueError(f'{key}: {display(part)} is not there (spelling and case count)')
        if found.is_symlink() or found.is_junction() or not (
                found.is_file(follow_symlinks=False) if wantFile else found.is_dir(follow_symlinks=False)):
            raise ValueError(f'{key}: {display(part)} is a link or not a {"file" if wantFile else "folder"}')
        pathCurrent = pathCurrent / part
    return pathCurrent


def read_pyproject(folder):
    """Return the parsed ``pyproject.toml`` of one folder as a dict, or None when the folder has no such file.

    The file must be a regular, non-link file of at most 64 KiB, in strict UTF-8 and TOML, parsed as data with
    ``tomllib``; anything else is a ``ValueError`` with fixed text and no file content.
    """
    folder = Path(folder)
    problem = 'pyproject.toml is not a plain TOML file of at most 64 KiB'
    try:
        info = os.lstat(folder / 'pyproject.toml')
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        raise ValueError(problem) from None
    if not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & getattr(
            stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0):
        raise ValueError(problem)
    try:
        with open(folder / 'pyproject.toml', 'rb') as handle:
            raw = handle.read(_CONFIG_LIMIT + 1)
        if len(raw) > _CONFIG_LIMIT:
            raise ValueError(problem)
        return tomllib.loads(raw.decode('utf-8'))
    except (OSError, ValueError, RecursionError, MemoryError):  # ValueError: bad UTF-8 or TOML, or an integer over Python's digit limit
        raise ValueError(problem) from None


def settings_hash(table):
    """Return the hash of the settings that can change a test's result: the environment fingerprint's part.

    The table minus ``_CLERICAL_KEYS`` and, in each language's entry, the keys its runner calls clerical (what it
    binds into its own identity or only uses to find canary files), as sorted JSON. A key not named there counts.
    """
    kept = {key: value for key, value in table.items() if key not in _CLERICAL_KEYS}
    plugins = kept.get('plugins')
    if isinstance(plugins, dict):
        kept['plugins'] = {
            name: {key: value for key, value in entry.items()
                   if key not in getattr(languages.runner_for(name), 'clerical_keys', ())}
            for name, entry in plugins.items()}
    return hashlib.sha256(json.dumps(kept, sort_keys=True).encode('utf-8')).hexdigest()


def load_config(start):
    """Return the validated ``[tool.test_graph]`` table of the repository the tool is in, as a plain dict.

    The walk goes from ``start`` (the tool's folder) upward and stops at the first folder that holds a
    ``.git`` entry (folder or file); it never looks above it. That folder is the root, and its
    ``pyproject.toml`` must hold the table. A table found in any folder without a ``.git`` entry, or
    none in the one with it, is refused. The old ``tool.test_board`` key is refused as well.
    The result holds the table's own keys with their validated
    values, plus ``root`` (a ``Path``), ``toolFolder`` (the tool's folder, ``/``-separated, relative to the
    root: ``start``), ``packagePrefix``, ``packageName``, ``testsPrefix`` and ``kinds``
    (prefix ending in ``/`` to ``walked``, ``code``, ``plain`` or ``listed``), ``hash`` (SHA-256 of the
    table alone, as sorted JSON, so it is the same in every worktree) and ``settingsHash`` (``settings_hash``).

    Every failure is a ``ValueError`` naming the key and the rule, or one with fixed text for a file that
    cannot be read; no file content is quoted. Nothing is imported or run.
    """
    folder = Path(start).resolve()
    while True:
        # The folder's pyproject.toml, read by ``read_pyproject`` (None when the folder has none).
        table = None
        parsed = read_pyproject(folder)
        if parsed is not None:
            tool = parsed.get('tool')
            if isinstance(tool, dict):
                if 'test_board' in tool:
                    if 'test_graph' in tool:
                        raise ValueError('pyproject.toml contains both tool.test_board and tool.test_graph')
                    raise ValueError('rename [tool.test_board] to [tool.test_graph] in pyproject.toml')
                table = tool.get('test_graph')
        if os.path.lexists(folder / '.git'):
            break
        if table is not None:
            raise ValueError('a [tool.test_graph] table is in a folder that is not the repository top')
        if folder.parent == folder:
            raise ValueError('no repository (.git) holds the tool')
        folder = folder.parent
    if table is None:
        raise ValueError('pyproject.toml in the repository top has no [tool.test_graph] table')
    _validate_table(table)
    toolParts = list(Path(start).resolve().relative_to(folder).parts)  # the walk began at start, so folder holds it
    plugins = table.get('plugins', {})
    rootFiles = frozenset(table['root_files']) | {entry['setup'] for entry in plugins.values() if 'setup' in entry} | {
        path for name, entry in plugins.items() for path in _plugin_inputs(name, entry)}
    if pythonInput := _python_input(table):
        rootFiles |= {pythonInput}
    config = dict(table, packagePrefix='', packageName='', rootFiles=rootFiles)
    config['root'] = folder
    config['toolFolder'] = '/'.join(toolParts)
    config['kinds'] = {}
    config['text_guards'] = table.get('text_guards', True)
    config['unread'] = tuple(path + '/' for path in table.get('unread_folders', []))
    config['unreadFiles'] = frozenset(table.get('unread_files', []))
    toolCase = [part.casefold() for part in toolParts]
    for entry in table['roots']:
        prefix = entry['path'] + '/'
        config['kinds'][prefix] = _CONFIG_KINDS[entry['kind']]
        if entry['kind'] == 'package':
            config['packagePrefix'], config['packageName'] = prefix, entry['name']
        elif entry['kind'] == 'tests':
            config['testsPrefix'] = prefix
        else:
            continue
        if toolCase[:prefix.count('/')] == [part.casefold() for part in prefix.split('/')[:-1]]:
            raise ValueError('roots: the tool folder may not be at or under the tests or package root')
    config['hash'] = hashlib.sha256(json.dumps(table, sort_keys=True).encode('utf-8')).hexdigest()
    config['settingsHash'] = settings_hash(table)
    for entry in table['roots']:
        _exact_entry(folder, entry['path'].split('/'), 'roots')
    for name, entry in plugins.items():
        label = 'plugins.' + name
        _exact_entry(folder, entry['tests'].split('/'), label + '.tests')
        if 'setup' in entry:
            _exact_entry(folder, entry['setup'].split('/'), label + '.setup', isFile=True)
        for path in entry.get('canaries', ()):
            _exact_entry(folder, path.split('/'), label + '.canaries', isFile=True)
        for name in entry.get('canary_folders', ()):
            _exact_entry(folder.joinpath(*entry['tests'].split('/')), name.split('/'), label + '.canary_folders')
    for (name, key), value in _root_settings_files(plugins).items():
        _exact_entry(folder, [value], f'plugins.{name}.{key}', isFile=True)
    if config['packagePrefix']:
        _exact_entry(folder, [*config['packagePrefix'].split('/')[:-1], '__init__.py'], 'roots', isFile=True)
    config['codeRootNames'] = {
        name: name for entry in table['roots'] if entry['kind'] == 'code'
        for name in [entry['path']] if re.fullmatch(IDENTIFIER, name) and name not in _OPERATORS
    } if not config['packagePrefix'] else {}
    config['pythonpath'] = tuple(table.get('pythonpath', []))
    for entry in config['pythonpath']:
        pathEntry = _exact_entry(folder, entry.split('/'), 'pythonpath')
        if entry in config['codeRootNames']:
            # Tests import the packages inside it by their own names, not by the folder's.
            del config['codeRootNames'][entry]
            for child in sorted(os.listdir(pathEntry)):
                if (re.fullmatch(IDENTIFIER, child) and child not in _OPERATORS
                        and (pathEntry / child / '__init__.py').is_file()
                        and not (pathEntry / child).is_symlink()):
                    config['codeRootNames'][child] = f'{entry}/{child}'
    for name in table['root_files']:
        _exact_entry(folder, [name], 'root_files', isFile=True)
    pathPackage = folder.joinpath(*config['packagePrefix'].split('/')[:-1])
    if table['dispatch_file']:
        _exact_entry(pathPackage, table['dispatch_file'].split('/'), 'dispatch_file', isFile=True)
    if table['reexport_module']:
        try:
            _exact_entry(pathPackage, [table['reexport_module'] + '.py'], 'reexport_module', isFile=True)
        except ValueError:
            _exact_entry(pathPackage, [table['reexport_module'], '__init__.py'], 'reexport_module', isFile=True)
    pathTests = folder.joinpath(*config['testsPrefix'].split('/')[:-1])
    if table['skip_folder']:
        _exact_entry(pathTests, table['skip_folder'].split('/'), 'skip_folder')
    for name in table['broad_folders']:
        _exact_entry(pathTests, name.split('/'), 'broad_folders')
    return config


_INIT_SKIP = {'dev', 'docs', 'build', 'dist', 'node_modules'}  # and the tests folder, added by ``init_table``


def _plain_folder(path):
    return os.path.isdir(path) and not session_kernel().is_link(path)


def _init_testpaths(root, parsed):
    """Return the one test folder name ``init`` uses: pytest's ``testpaths``, or ``tests`` when it is unset.

    ``testpaths`` is read from ``pytest.ini`` (a ``[pytest]`` string) when that file exists, and only from it, as pytest
    does; else from ``[tool.pytest.ini_options]`` of the parsed ``pyproject.toml`` (a list, or a string). A string with two names counts as two. The setting must name
    exactly one plain top-level folder of the repository holding a Python test file; anything else is a
    ``ValueError`` with fixed text.
    """
    value = None
    pathIni = root / 'pytest.ini'
    if pathIni.is_file():
        parser = configparser.ConfigParser(interpolation=None, strict=True)
        try:
            if os.lstat(pathIni).st_size > _CONFIG_LIMIT:
                raise ValueError
            parser.read_string(pathIni.read_text(encoding='utf-8'))
        except (OSError, ValueError, configparser.Error):
            raise ValueError('pytest.ini is not a plain settings file of at most 64 KiB') from None
        if parser.has_option('pytest', 'testpaths'):
            value = parser.get('pytest', 'testpaths')
    if value is None and not pathIni.is_file():
        table = ((parsed or {}).get('tool') or {}).get('pytest')
        options = table.get('ini_options') if isinstance(table, dict) else None
        value = options.get('testpaths') if isinstance(options, dict) else None
    if value is None:
        names = ['tests']
    elif isinstance(value, str):
        names = value.split()
    elif isinstance(value, list) and all(isinstance(item, str) for item in value):
        names = [part for item in value for part in item.split()]
    else:
        raise ValueError('testpaths is not a string or a list of strings')
    if len(names) != 1:
        raise ValueError('testpaths must name exactly one folder: init supports one top-level tests folder')
    name = names[0].rstrip('/')
    if not (re.fullmatch(_FOLDER_PART, name) and name not in ('.', '..')) or not _plain_folder(root / name):
        if value is None:
            raise ValueError('no tests/ folder: put the Python tests in tests/ and run init again')
        raise ValueError('testpaths must name one plain top-level folder of the repository '
                         '(not a nested path, a glob, a file or a folder outside it)')
    if name in _INIT_SKIP:
        raise ValueError('testpaths names a folder init never uses as the tests folder')
    found = False
    for _folder, folders, entries in os.walk(root / name):
        folders[:] = [folder for folder in folders if folder != '__pycache__']
        found = found or any(entry.startswith('test') and entry.endswith('.py') for entry in entries)
    if not found:
        raise ValueError(f'no Python test file in {name}/: add a test there and run init again')
    return name


def init_table(start, *, plugin=None, setup=None, native_canaries=(), tests_root=None, source_roots=None):
    """Append a complete default ``[tool.test_graph]`` table to the repository's ``pyproject.toml``.

    The repository is the first folder holding ``.git`` from ``start`` upward. Return the root and the
    names chosen; raise ``ValueError`` with fixed text, writing nothing, on any refusal.
    """
    root = Path(start).resolve()
    while not os.path.lexists(root / '.git'):
        if root.parent == root:
            raise ValueError('no repository (.git) holds the tool')
        root = root.parent
    target = root / 'pyproject.toml'
    parsed = read_pyproject(root)  # refuses a link, a non-file and an unreadable file
    tool = (parsed or {}).get('tool')
    if isinstance(tool, dict) and ('test_graph' in tool or 'test_board' in tool):
        raise ValueError('pyproject.toml already has a [tool.test_graph] table')
    raw = b''
    if parsed is not None:
        with open(target, 'rb') as handle:
            raw = handle.read(_CONFIG_LIMIT + 1)
    if plugin is None:
        folderTests = _init_testpaths(root, parsed)
        activePython = True
    else:
        folderTests = tests_root or 'tests'
        _exact_entry(root, _config_path(folderTests, 'tests'), 'tests')
        _exact_entry(root, _config_path(setup, 'setup'), 'setup', isFile=True)
        for path in native_canaries:
            _exact_entry(root, _config_path(path, 'canary'), 'canary', isFile=True)
        pytestNames = languages.test_files('python').test_name
        activePython = any(pytestNames(name) for _, _, files in os.walk(root / folderTests) for name in files)
    skip = _INIT_SKIP | {folderTests}
    roots = [(folderTests, 'tests')]
    pythonpath = []
    source = root / 'src'

    def packages(folder):
        return sorted(name for name in os.listdir(folder)
                      if name not in skip and re.fullmatch(IDENTIFIER, name) and name not in _OPERATORS
                      and _plain_folder(folder / name) and (folder / name / '__init__.py').is_file())
    imports = []
    if activePython:
        if _plain_folder(source) and packages(source):
            roots.append(('src', 'code'))
            pythonpath.append('src')
            imports = packages(source)
        else:
            imports = packages(root)
            roots += [(name, 'code') for name in imports]
        if len(roots) == 1 and plugin is None:
            raise ValueError('no Python package folder (src/<name>/__init__.py or <name>/__init__.py)')
    if plugin:
        for name in source_roots or ('src',):
            _exact_entry(root, _config_path(name, 'source-root'), 'source-root')
            if (name, 'code') not in roots:
                roots.append((name, 'code'))
    # The canary runs when the environment changes, so it must hold tests: the first test
    # subfolder that has some, else a new one with a test that imports the project.
    canaries = sorted(name for name in os.listdir(root / folderTests)
                      if activePython and re.fullmatch(_FOLDER_PART, name) and name != '__pycache__'
                      and _plain_folder(root / folderTests / name)
                      and any(entry.startswith('test') and entry.endswith('.py')
                              for entry in os.listdir(root / folderTests / name)))
    created = None
    if activePython and not canaries:
        created = root / folderTests / 'canary'
        canaries = ['canary']
        if os.path.lexists(created):
            raise ValueError(f'{folderTests}/canary exists but holds no tests: add a quick test there and run init again')
    pytestConfig = 'pytest.ini' if (root / 'pytest.ini').is_file() else 'pyproject.toml'
    quoted = lambda items: '[' + ', '.join(json.dumps(item) for item in items) + ']'
    lines = ['[tool.test_graph]',
             '# Written by `python dev/tools/test_graph.py init`; see dev/rules/testing.md.',
             'roots = [',
             *(f'    {{path = {json.dumps(path)}, kind = {json.dumps(kind)}}},' for path, kind in roots),
             ']']
    if pythonpath:
        lines.append(f'pythonpath = {quoted(pythonpath)}')
    lines += ['# A path that only appears in a test\'s text is not a guard; only `Guards:` lines count.',
              'text_guards = false',
              'unread_folders = ["dev/plans", "dev/proposals", "dev/strategy", "dev/reflections"]',
              *(f'{key} = []' for key in ('root_files', 'broad_folders', 'program_folders', 'home_files',
                                          'deps_skip_extras', 'deps_skip_packages', 'programs')),
              *(f'{key} = ""' for key in ('reexport_module', 'dispatch_file', 'dispatch_prefix', 'skip_marker',
                                          'skip_folder'))]
    if activePython:
        lines += ['', '[tool.test_graph.plugins.python]', f'tests = {json.dumps(folderTests)}',
                  f'pytest_config = {json.dumps(pytestConfig)}', f'canary_folders = {quoted(canaries[:1])}']
    if plugin:
        lines += ['', f'[tool.test_graph.plugins.{plugin}]', f'tests = {json.dumps(folderTests)}',
                  f'setup = {json.dumps(setup)}', f'canaries = {quoted(native_canaries)}']
    text = '\n'.join(lines) + '\n'
    _validate_table(tomllib.loads(text)['tool']['test_graph'])
    separator = b'' if not raw else b'\n' if raw.endswith(b'\n') else b'\n\n'
    data = raw + separator + text.encode('utf-8')
    if len(data) > _CONFIG_LIMIT:
        raise ValueError('pyproject.toml would exceed 64 KiB with the table')
    if parsed is not None and read_pyproject(root) != parsed:
        raise ValueError('pyproject.toml changed while init read it')
    made = False

    def write_canary():
        # The canary folder is written before the commit point (the replace); a failure
        # before it removes the folder, so a rerun never meets a half-made canary.
        nonlocal made
        if created is None:
            return
        created.mkdir()
        made = True
        (created / 'test_canary.py').write_text(
            '"""The test environment starts and the project imports.\n\n'
            'Written by `test_graph.py init`: the graph runs tests/canary when the environment\n'
            'changes. Put a few quick tests here instead if you like.\n"""\n'
            'import importlib\n\n\n'
            'def test_the_project_imports():\n'
            f'    for name in {imports!r}:\n'
            '        importlib.import_module(name)\n', encoding='utf-8')

    try:
        session_kernel().write_replacing(target, data, mode=None if os.path.lexists(target) else 0o600,
                                   before_replace=write_canary)
    except BaseException:
        if made:
            (created / 'test_canary.py').unlink(missing_ok=True)
            created.rmdir()
        raise
    return root, [path for path, _kind in roots], pythonpath, canaries[0] if canaries else None, created is not None


def _entry_text(name, entry):
    """Return the ``[tool.test_graph.plugins.<name>]`` section that holds ``entry``, as TOML text."""
    lines = ['', f'[tool.test_graph.plugins.{name}]']
    lines += [f'{key} = {json.dumps(value)}' for key, value in entry.items()]
    return '\n'.join(lines) + '\n'


def convert_table(start):
    """Rewrite an older ``[tool.test_graph]`` table in place so each language has its own entry.

    The keys that used to sit at the top level for Python (see each runner's ``moved_keys``) move into
    ``[tool.test_graph.plugins.python]``, with ``canary`` becoming ``canaries``. Without Python test files the keys
    are removed and no entry is added.

    Promises:
    - Return ``(root, written, text)``; ``text`` is the section to add when ``written`` is False.
    - Write only if the re-parsed table equals the intended one and passes the table's own checks; otherwise write
      nothing, so a multi-line key or any shape this does not understand is left to the person to move.
    - Raise ``ValueError`` with fixed text, writing nothing, for a repository with no table or nothing to convert.
    """
    root = Path(start).resolve()
    while not os.path.lexists(root / '.git'):
        if root.parent == root:
            raise ValueError('no repository (.git) holds the tool')
        root = root.parent
    parsed = read_pyproject(root)
    table = (((parsed or {}).get('tool') or {}).get('test_graph'))
    if not isinstance(table, dict):
        raise ValueError('pyproject.toml has no [tool.test_graph] table to convert')
    moved = {key: value for key, value in table.items() if _moved_key(key) is not None}
    if not moved:
        raise ValueError('the table has no key to move')
    target = root / 'pyproject.toml'
    with open(target, 'rb') as handle:
        original = handle.read(_CONFIG_LIMIT + 1).decode('utf-8')
    tests = next((entry['path'] for entry in table.get('roots', ()) if entry.get('kind') == 'tests'), 'tests')
    names = languages.test_files('python').test_name
    hasPython = False
    for _folder, folders, files in os.walk(root / tests):
        folders[:] = [folder for folder in folders if folder != '__pycache__']
        hasPython = hasPython or any(names(name) for name in files)
    entry = None
    if hasPython:
        entry = {'tests': tests}
        for key in ('pytest_config', 'python_interpreter', 'watched_distributions', 'skip_plugin', 'guard_marker',
                    'host_marker'):
            if key in moved and moved[key] not in ('', []):
                entry[key] = moved[key]
        if isinstance(moved.get('canary'), str):
            entry['canaries'] = [moved['canary']]
        if moved.get('canary_folders'):
            entry['canary_folders'] = moved['canary_folders']
    intended = {key: value for key, value in table.items() if key not in moved}
    if entry is not None:
        intended['plugins'] = {**table.get('plugins', {}), 'python': entry}
    section = _entry_text('python', entry) if entry is not None else ''
    lines = original.splitlines(keepends=True)
    try:
        header = next(index for index, line in enumerate(lines) if line.strip() == '[tool.test_graph]')
        end = next((index for index in range(header + 1, len(lines)) if lines[index].startswith('[')), len(lines))
        drop = []
        for key in moved:
            found = [index for index in range(header + 1, end) if re.match(rf'{re.escape(key)}\s*=', lines[index])]
            if len(found) != 1 or tomllib.loads(lines[found[0]]) != {key: moved[key]}:
                raise ValueError('a moved key spans several lines')
            drop.append(found[0])
        kept = [line for index, line in enumerate(lines) if index not in drop]
        text = ''.join(kept)
        if section:
            text += ('' if text.endswith('\n') else '\n') + section
        again = tomllib.loads(text)['tool']['test_graph']
        if again != intended:
            raise ValueError('the rewritten table does not read back as intended')
        _validate_table(again)
        if len(text.encode('utf-8')) > _CONFIG_LIMIT:
            raise ValueError('pyproject.toml would exceed 64 KiB')
        if read_pyproject(root) != parsed:
            raise ValueError('pyproject.toml changed while it was read')
        session_kernel().write_replacing(target, text.encode('utf-8'), mode=None)
    except (ValueError, StopIteration, tomllib.TOMLDecodeError, KeyError):
        return root, False, section
    return root, True, section


def _junit_seconds(pathJunit):
    """Return ``{test file path: seconds}`` from a junit XML report.

    A test case's file is the dotted class name up to its first ``test_`` part.
    The report is parsed with ``xml.etree.ElementTree.parse`` only.
    """
    seconds = {}
    for case in xml.etree.ElementTree.parse(pathJunit).iter('testcase'):  # nosec B314: the junit file pytest just wrote for this run
        parts = (case.get('classname') or '').split('.')
        starts = [index for index, part in enumerate(parts) if part.startswith('test_')]
        if not starts:
            continue
        path = '/'.join(parts[:starts[0] + 1]) + '.py'
        seconds[path] = seconds.get(path, 0.0) + float(case.get('time') or 0)
    return seconds


def _replay(root, pathCommits, pathJunit, out, err, config):
    """Measure the selector on each commit; return the exit status.

    Every line of ``pathCommits`` is a revision; one that does not verify, or
    has no parent, is refused with status 2. For each commit, the selection is
    computed on two trees that differ only under the package folder: the parent's
    package with the commit's everything else, against the commit's whole tree.
    So a test file the commit itself added or edited is selected only when the
    package change selects it. Each test file the commit added or edited is
    printed as ``selected``, or as ``missed`` with ``new`` or ``edited``; the
    last line gives the pairs selected over all pairs (recall).
    """
    try:
        revs = Path(pathCommits).read_text(encoding='utf-8').split()
        seconds = _junit_seconds(pathJunit) if pathJunit else {}
    except (OSError, UnicodeDecodeError, ValueError, xml.etree.ElementTree.ParseError) as error:
        print(f'replay failed: {type(error).__name__}', file=err)
        return 2
    commits = []
    for rev in revs:
        sha = verify_revision(root, rev)
        parent = None if sha is None else verify_revision(root, sha + '^1')
        if parent is None:
            print(f'refused: {display(rev)} is not a commit with a parent here', file=err)
            return 2
        commits.append((sha, parent))
    total = sum(seconds.values())
    pairs = hits = 0
    spent = []
    sourceRoots = (config['packagePrefix'],) if config['packagePrefix'] else tuple(
        prefix for prefix, kind in config['kinds'].items() if kind == 'code')
    for sha, parent in commits:
        try:
            parentListing = list_revision(root, parent)
            commitListing = list_revision(root, sha)
            # Package from the parent; everything else from the commit.
            oldListing = {
                path: entry for path, entry in commitListing.items()
                if not path.startswith(sourceRoots)
            }
            oldListing.update(
                (path, entry) for path, entry in parentListing.items()
                if path.startswith(sourceRoots)
            )
            oldTree, newTree = build_trees(root, oldListing, commitListing, False, config)
            selected = set(select_tests(oldTree, newTree, config)['selected'])
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'git failed: {error}', file=err)
            return 2
        except Exception as error:  # a crash must never look like "nothing selected"
            print(f'internal error: {type(error).__name__}', file=err)
            return 2
        edited = []
        for path, (blobId, _content) in commitListing.items():
            if is_test_file(path, config) and (
                path not in parentListing or parentListing[path][0] != blobId
            ):
                if not path.isprintable():  # as in select: named on stderr, never a pair
                    print(f'not printed: {display(path)}', file=err)
                    continue
                edited.append((path, 'edited' if path in parentListing else 'new'))
        edited.sort()
        count = sum(1 for path, _kind in edited if path in selected)
        pairs += len(edited)
        hits += count
        print(f'{sha} edited {len(edited)} selected {count}', file=out)
        for path, kind in edited:
            if path in selected:
                print(f'  selected {path}', file=out)
            else:
                print(f'  missed {kind} {path}', file=out)
        if seconds:
            picked = sum(seconds.get(path, 0.0) for path in selected)
            spent.append(picked)
            print(f'  seconds {picked:.1f} of {total:.1f}', file=out)
    recall = f'{100 * hits / pairs:.1f}%' if pairs else 'n/a'
    print(f'pairs {pairs} selected {hits} recall {recall}', file=out)
    if spent:
        print(f'median seconds {statistics.median(spent):.1f} of {total:.1f}', file=out)
    return 0


def _print_selection(result, out, err, config):
    """Print a selection: test paths to ``out``, everything else to ``err``; return 0."""
    for path in result['selected']:
        print(path, file=out)
    for path, name in result['unguarded']:
        print(f'unguarded: {display(path)} {name}'.rstrip(), file=err)
    for path, name in result['fallbacks']:
        print(f'fallback: {display(path)} {name}'.rstrip(), file=err)
    for path, name in result['setupReview']:
        print(f'setup review: {display(path)} {display(name)}'.rstrip(), file=err)
    for path in result['notAnalyzed']:
        print(f'not analyzed: {display(path)}', file=err)
    for path in result['notPrinted']:
        print(f'not printed: {display(path)}', file=err)
    for path in result['opaque']:
        print(f'opaque (cannot be parsed, guards unknown): {display(path)}', file=err)
    if result['worktreeLimited']:
        print(
            f'working tree: changes outside {", ".join(config["kinds"])} are not checked',
            file=err,
        )
    return 0

