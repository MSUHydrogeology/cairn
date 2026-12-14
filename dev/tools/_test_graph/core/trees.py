# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read Git listings and file contents into the trees the selector compares.

It reads Git only through the session kernel's ``git_read`` (offline, ignoring replace refs and the user's Git
configuration, ``rev-parse``, ``ls-tree``, ``cat-file --batch``, ``ls-files``, ``diff-tree``) and writes no file.

Promises:
- A revision supplies its own tracked files. In the working tree, tracked roots
  and root files use the committed list and compare complete file content. Linked
  roots or parents are not followed, a missing tracked file reads as deleted, and
  unsafe or unreadable paths are omitted or represented without opening them.
"""

import hashlib
import os
import re
import sys
from pathlib import Path

from . import facts, paths as test_graph_paths
from .. import languages


def _declared_input(path, raw, blobId):
    """Turn unverifiable input into a marker while retaining its recorded digest."""
    if len(raw) <= facts.SIZE_LIMIT_BYTES and b'\0' not in raw:
        try:
            languages.reader_for(path).declared_input(path, raw)
            return raw
        except facts.OPAQUE_ERRORS:
            pass
    return b'\0unverified ' + blobId.encode('ascii')


def _has_source_bytes(path, config):
    """Return whether comparison needs bytes alongside the unchanged snapshot ID."""
    return test_graph_paths.is_code_path(path, config) or test_graph_paths.is_declared_markdown(path, config) or test_graph_paths.source_plugin(path, config) is not None
_GIT_SNAPSHOTS = {}


def git_reader():
    """Get the Git reader beside the graph tools.

    Promises:
    - Load the verified Git reader through the session kernel.
    """
    return test_graph_paths.session_kernel().load_git_read_helper()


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
    if not result.ok or not re.fullmatch(test_graph_paths.HEX40, sha):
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
                    raise RuntimeError(f'{test_graph_paths.display(name)} is over the {git.BLOB_LIMIT_MAX_BYTES >> 20} MiB read cap')
        found[blobId] = b'\0missing ' + blobId.encode('ascii')
    return found


def read_local_blobs(root, blobIds):
    """Read bounded, exact local Git blobs (each at most ``facts.SIZE_LIMIT_BYTES``) in one batch: ``{blob id: bytes or None}``.

    Promises:
    - Verify the object IDs of the requested blobs and enforce the source size bound.
    - Return None for a missing, non-blob or oversized object and raise RuntimeError on a failed Git read.
    """
    wanted = sorted({blobId for blobId in blobIds if re.fullmatch(test_graph_paths.HEX40, blobId)})
    if root is None or not wanted:
        return {}
    git = git_reader()
    try:
        return git.read_blobs(root, wanted, limit=facts.SIZE_LIMIT_BYTES, executable=git_snapshot(root))
    except git.GitReadError as error:
        raise RuntimeError(f'git cat-file failed ({error.args[0]})') from None


def read_local_blob(root, blobId):
    """Read at most one bounded, exact local Git blob (at most ``facts.SIZE_LIMIT_BYTES``), or None.

    Promises:
    - Return the bytes of one exact local Git blob of at most ``facts.SIZE_LIMIT_BYTES``, or None when it cannot be
      read within those limits.
    """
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
            and not part.endswith(('.', ' ')) and part.split('.', 1)[0].rstrip(' ').upper() not in test_graph_paths.RESERVED_NAMES
            and part.casefold() != '.git' for part in path.split('/'))
        if not valid or path in entries or not re.fullmatch(test_graph_paths.HEX40, oid):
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
        if not re.fullmatch(test_graph_paths.HEX40, blobId):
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
    kernel = test_graph_paths.session_kernel()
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
    suffixes = {suffix for group in test_graph_paths.prebuilt_suffixes(config).values() for suffix in group}
    listing = list_revision(root, sha) if committed is None else committed
    for path, (blobId, content) in listing.items():
        kind = test_graph_paths.kind(path, config)
        prebuilt = test_graph_paths.is_prebuilt(path, suffixes, config)
        if not prebuilt and (kind is None or kind == 'walked' and test_graph_paths.source_plugin(path, config) is None):
            continue
        readDocument = declarations and test_graph_paths.is_declaration_document(path, config)
        readSource = _has_source_bytes(path, config) or readDocument
        symlink = content is not None and content.startswith(b'\0symlink ')
        try:
            path.encode('utf-8')
            valid = (content is None or symlink) and path.isprintable() and all(
                part not in ('', '.', '..') and not set(part) & set('\\:*?"<>|')
                and not part.endswith(('.', ' ')) and part.split('.', 1)[0].rstrip(' ').upper() not in test_graph_paths.RESERVED_NAMES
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
        print(f'refused tracked path, not opened: {test_graph_paths.display(path)}', file=err)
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
        if test_graph_paths.refused_source(content) and not _is_tracked(path, content):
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
    suffixes = {suffix for group in test_graph_paths.prebuilt_suffixes(config).values() for suffix in group}
    for rootName in walked:
        if rootName + '/' in ignored:
            continue
        pathTop = root.joinpath(*rootName.split('/'))
        usable = pathTop.is_dir() and not test_graph_paths.session_kernel().path_has_link(pathTop, root=root)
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
                elif test_graph_paths.source_plugin(relative, config) is not None or test_graph_paths.is_prebuilt(relative, suffixes, config):
                    # Read plugin source and prebuilt inputs through the tracked listing, even under walked roots.
                    continue
                elif pathChild.is_file() and test_graph_paths.code_reader(relative, config) is None:
                    document = test_graph_paths.document_reader(relative)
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


def data_value(path, blobId, content):
    """Keep data file type or refusal beside its blob id for later comparisons.

    Promises:
    - Return the Markdown reader's value for a Markdown file; otherwise the blob ID as bytes, prefixed with
      ``refused:`` for an unreadable blob or refused content.
    """
    reader = test_graph_paths.document_reader(path)
    if reader is not None and reader.is_markdown(path):
        return reader.data_value(path, blobId, content)
    encoded = blobId.encode('ascii')
    return b'refused:' + encoded if blobId == facts.UNREADABLE_ID or test_graph_paths.refused_source(content) else encoded


def _tag_tracked(path, found):
    """Mark a tracked document's content so its file type is kept, as its reader does."""
    reader = test_graph_paths.document_reader(path)
    return found if reader is None else reader.tag_tracked(path, found)


def untag_tracked(path, content):
    """Return a tracked document's content without its type mark.

    Promises:
    - Return a tracked document's content without its type mark, or the content unchanged when no document reader
      handles the path.
    """
    reader = test_graph_paths.document_reader(path)
    return content if reader is None else reader.untag_tracked(content)


def _is_tracked(path, content):
    """Return True for a tracked document's content that carries its type mark."""
    reader = test_graph_paths.document_reader(path)
    return reader is not None and reader.is_tracked(content)


def regular_prose(path, value):
    """Return True for the value of a regular Markdown file (not a link or an unreadable one).

    Promises:
    - Return True only for the value of a regular Markdown file: not a link and not unreadable.
    """
    reader = test_graph_paths.document_reader(path)
    return reader is not None and reader.is_regular_value(value)


class _Snapshot(dict):
    """A tree with side-specific reader and compiler inputs separate from its normal values."""

    def __init__(self):
        super().__init__()
        self.reader_inputs = {}
        self.prebuilt_inputs = {}


def _prebuilt_inputs(entries, config):
    suffixes = {suffix for group in test_graph_paths.prebuilt_suffixes(config).values() for suffix in group}
    return {path: blob for path, (blob, _raw) in entries.items() if test_graph_paths.is_prebuilt(path, suffixes, config)}


def _snapshot_inputs(root, entries, config, *, worktree):
    """Read enabled readers' requested paths from this listing, retaining IDs beside bounded bytes."""
    paths = tuple(entries)
    readers = {reader for path in paths if (reader := test_graph_paths.code_reader(path, config)) is not None}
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
        if test_graph_paths.is_code_path(path, config):
            tree[path] = _declared_input(path, content, blobId) if test_graph_paths.is_declared_source(path, config) else content
            ids[path] = blobId
            continue
        value = data_value(path, blobId, content)
        ids[path] = value.decode('ascii')
        if test_graph_paths.is_declared_markdown(path, config):
            tree[path] = _declared_input(path, untag_tracked(path, content), blobId)
        elif test_graph_paths.source_plugin(path, config) is not None:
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
                and (test_graph_paths.kind(path, config) in ('plain', 'declared') or test_graph_paths.source_plugin(path, config) is not None)}

    local = read_local_blobs(root, bounded(headEntries) | bounded(baseEntries))

    def load_source(path, blobId, content, blobs):
        if content is None:
            if test_graph_paths.kind(path, config) in ('plain', 'declared') or test_graph_paths.source_plugin(path, config) is not None:
                recovered = local[blobId] if blobId in local else read_local_blob(root, blobId)
                content = recovered if recovered is not None else b'\0missing ' + blobId.encode('ascii')
            else:
                content = blobs[blobId]
        if test_graph_paths.is_declared_source(path, config):
            return _declared_input(path, untag_tracked(path, content), blobId)
        return content

    needHead = [
        entry[0] for path, entry in headEntries.items()
        if _has_source_bytes(path, config) and test_graph_paths.kind(path, config) not in ('plain', 'declared') and entry[1] is None
        and test_graph_paths.source_plugin(path, config) is None
    ]
    blobs = _read_blobs(root, needHead, {entry[0]: path for path, entry in headEntries.items()})
    newTree = _Snapshot()
    for path, (blobId, content) in headEntries.items():
        if _has_source_bytes(path, config):
            newTree[path] = load_source(path, blobId, content, blobs)
        elif not worktreeUsed or test_graph_paths.is_data(path, config):
            newTree[path] = data_value(path, blobId, content)
    needBase = [
        entry[0] for path, entry in baseEntries.items()
        if _has_source_bytes(path, config) and test_graph_paths.kind(path, config) not in ('plain', 'declared') and entry[1] is None
        and test_graph_paths.source_plugin(path, config) is None
        and (path not in headEntries or headEntries[path][0] != entry[0] or test_graph_paths.refused_source(headEntries[path][1]))
    ]
    blobs = _read_blobs(root, needBase, {entry[0]: path for path, entry in baseEntries.items()})
    oldTree = _Snapshot()
    for path, (blobId, content) in baseEntries.items():
        if _has_source_bytes(path, config):
            same_blob = path in headEntries and headEntries[path][0] == blobId
            same_type = same_blob and test_graph_paths.refused_source(content) == test_graph_paths.refused_source(headEntries[path][1])
            if same_type and test_graph_paths.is_declared_markdown(path, config):
                same_type = data_value(path, blobId, content) == data_value(path, *headEntries[path])
            if same_blob and same_type:
                oldTree[path] = newTree[path]
            else:
                oldTree[path] = load_source(path, blobId, content, blobs)
        elif not worktreeUsed or test_graph_paths.is_data(path, config):
            oldTree[path] = data_value(path, blobId, content)
    newTree.reader_inputs = _snapshot_inputs(root, headEntries, config, worktree=isinstance(headEntries, _WorktreeListing))
    oldTree.reader_inputs = _snapshot_inputs(root, baseEntries, config, worktree=isinstance(baseEntries, _WorktreeListing))
    newTree.prebuilt_inputs = _prebuilt_inputs(headEntries, config)
    oldTree.prebuilt_inputs = _prebuilt_inputs(baseEntries, config)
    return oldTree, newTree
