# SPDX-License-Identifier: MIT
"""Path and executable checks for the Git reader: link-free path chains,
checked file reads, worktree exclusions and selecting the Git executable.
"""
from __future__ import annotations

import hashlib
import os
import stat

from . import (
    EXECUTABLE_MAX_BYTES, GitReadError, _MAX_ANCESTORS, _Snapshot,
)


def _stat_key(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (int(info.st_dev), int(info.st_ino), int(info.st_mode),
            int(info.st_size), int(info.st_mtime_ns), int(info.st_ctime_ns))


def _executable_component_key(info: os.stat_result) -> tuple[int, ...]:
    """Compare executable path components without directory-time noise."""
    suffix = tuple(int(getattr(info, name, 0) or 0) for name in
                   ("st_uid", "st_gid", "st_file_attributes", "st_reparse_tag"))
    if stat.S_ISDIR(info.st_mode):
        return (int(info.st_dev), int(info.st_ino), int(info.st_mode), *suffix)
    return (*_stat_key(info), *suffix)


def _private_file_open_matches(path_info: os.stat_result,
                              descriptor_info: os.stat_result, *,
                              executable: bool = False) -> bool:
    """Compare a path stat to its opened descriptor without dropping fields."""
    if (not stat.S_ISREG(path_info.st_mode)
            or not stat.S_ISREG(descriptor_info.st_mode)):
        return False
    path_key = _executable_component_key(path_info)
    descriptor_key = _executable_component_key(descriptor_info)
    if os.name != "nt":
        return path_key == descriptor_key

    path_birth = getattr(path_info, "st_birthtime_ns", None)
    descriptor_birth = getattr(descriptor_info, "st_birthtime_ns", None)
    if (type(path_birth) is not int or type(descriptor_birth) is not int
            or path_info.st_ctime_ns != path_birth
            or path_birth != descriptor_birth):
        return False
    descriptor_compare_key = list(descriptor_key)
    descriptor_compare_key[5] = descriptor_birth
    if executable and path_key[2] != descriptor_key[2]:
        descriptor_mode = int(descriptor_info.st_mode)
        path_mode = int(path_info.st_mode)
        if ((descriptor_mode & 0o111) != 0
                or path_mode != (descriptor_mode | 0o111)):
            return False
        path_key = list(path_key)
        path_key[2] = descriptor_mode
    return tuple(path_key) == tuple(descriptor_compare_key)


def _private_executable_open_matches(path_info: os.stat_result,
                                     descriptor_info: os.stat_result) -> bool:
    """Match path and opened executable metadata without dropping fields."""
    return _private_file_open_matches(
        path_info, descriptor_info, executable=True)


def _is_reparse(info: os.stat_result) -> bool:
    return bool(getattr(info, "st_file_attributes", 0) & 0x400)


def _absolute(path: str | os.PathLike[str]) -> str:
    value = os.fspath(path)
    if not isinstance(value, str) or not value or "\x00" in value:
        raise GitReadError("invalid-path")
    if not os.path.isabs(value):
        raise GitReadError("path-not-absolute")
    return os.path.normpath(value)


def component_chain(path: str) -> list[str]:
    """Return an absolute path and its parents, without following links.

    Promises:
    - Return the root first and *path* made absolute last, one entry per
      component, without resolving any link.
    - Raise ``GitReadError`` for an invalid path or one deeper than the
      ancestor limit.
    """
    absolute = _absolute(path)
    drive, tail = os.path.splitdrive(absolute)
    if os.name == "nt":
        current = drive + os.sep
        parts = [part for part in tail.replace("/", "\\").split("\\") if part]
        result = [current]
        for part in parts:
            current = os.path.join(current, part)
            result.append(current)
    else:
        result = [os.sep]
        current = os.sep
        for part in tail.split(os.sep):
            if part:
                current = os.path.join(current, part)
                result.append(current)
    if len(result) > _MAX_ANCESTORS:
        raise GitReadError("path-depth-limit")
    return result


def lstat_chain(path: str, *, leaf_regular: bool = False,
                 allow_leaf_link: bool = False,
                 allow_path_links: bool = False) -> list[os.stat_result]:
    """Promises:
    - Return the ``lstat`` of every component of *path*, root first.
    - Raise ``GitReadError`` for a missing component, a linked component
      (unless *allow_leaf_link* covers the leaf or *allow_path_links* any
      component whose target exists), a parent that is not a folder, or, with
      *leaf_regular*, a leaf that is not a regular file.
    """
    names = component_chain(path)
    rows: list[os.stat_result] = []
    for index, name in enumerate(names):
        try:
            info = os.lstat(name)
        except OSError:
            raise GitReadError("path-component-unavailable") from None
        linked = stat.S_ISLNK(info.st_mode) or _is_reparse(info)
        if (linked and not allow_path_links
                and not (allow_leaf_link and index == len(names) - 1)):
            raise GitReadError("linked-path-component")
        target_info = info
        if linked and allow_path_links:
            try:
                target_info = os.stat(name)
            except OSError:
                raise GitReadError("linked-path-unavailable") from None
        if index < len(names) - 1 and not stat.S_ISDIR(target_info.st_mode):
            raise GitReadError("nondirectory-path-parent")
        if (index == len(names) - 1 and leaf_regular
                and not stat.S_ISREG(target_info.st_mode)):
            raise GitReadError("not-regular-file")
        rows.append(info)
    return rows


def checked_bytes(path: str, limit: int) -> tuple[bytes, tuple[int, int, int, int, int, int],
                                                    tuple[tuple[int, int, int, int, int, int], ...]]:
    """Promises:
    - Return the bytes of the regular file *path*, its identity key and its
      path chain's keys, read through link-free components without following
      a link at the leaf.
    - Raise ``GitReadError`` for a file over *limit* bytes, a linked or missing
      component, or a file or path that changed while it was read.
    """
    before_chain = lstat_chain(path, leaf_regular=True)
    before = before_chain[-1]
    if before.st_size < 0 or before.st_size > limit:
        raise GitReadError("file-size-limit")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        raise GitReadError("file-open-failed") from None
    try:
        opened = os.fstat(fd)
        if not _private_file_open_matches(before, opened):
            raise GitReadError("file-identity-changed")
        chunks: list[bytes] = []
        remaining = limit + 1
        while remaining:
            part = os.read(fd, min(65536, remaining))
            if not part:
                break
            chunks.append(part)
            remaining -= len(part)
        data = b"".join(chunks)
        after = os.fstat(fd)
        after_chain = lstat_chain(path, leaf_regular=True)
        # A busy parent folder changes its times; compare folders by identity, the file in full.
        if (_stat_key(after) != _stat_key(opened)
                or not _component_signatures_match(tuple(_stat_key(row) for row in before_chain),
                                                   tuple(_stat_key(row) for row in after_chain))):
            raise GitReadError("file-changed-during-read")
        if len(data) != opened.st_size or len(data) > limit:
            raise GitReadError("file-size-changed")
        return data, _stat_key(after), tuple(_stat_key(row) for row in after_chain)
    finally:
        os.close(fd)


def _checked_digest(path: str, limit: int) -> tuple[tuple[int, int, int, int, int, int], str]:
    """Hash a bounded executable without retaining hundreds of MiB in memory."""
    before_chain = lstat_chain(path, leaf_regular=True)
    before = before_chain[-1]
    if before.st_size < 0 or before.st_size > limit:
        raise GitReadError("executable-size-limit")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        raise GitReadError("executable-open-failed") from None
    try:
        opened = os.fstat(fd)
        if not _private_executable_open_matches(before, opened):
            raise GitReadError("executable-identity-changed")
        digest = hashlib.sha256()
        total = 0
        while True:
            part = os.read(fd, 65536)
            if not part:
                break
            total += len(part)
            if total > limit:
                raise GitReadError("executable-size-limit")
            digest.update(part)
        after = os.fstat(fd)
        after_chain = lstat_chain(path, leaf_regular=True)
        if (_stat_key(after) != _stat_key(opened)
                or tuple(_executable_component_key(row) for row in after_chain)
                != tuple(_executable_component_key(row) for row in before_chain)
                or total != after.st_size):
            raise GitReadError("executable-changed-during-read")
        return _stat_key(after), digest.hexdigest()
    finally:
        os.close(fd)


def _path_identity(path: str) -> tuple[str, str]:
    lexical = _absolute(path)
    try:
        resolved = os.path.realpath(lexical, strict=True)
        info = os.stat(resolved, follow_symlinks=False)
    except (OSError, TypeError):
        raise GitReadError("executable-unavailable") from None
    if not stat.S_ISREG(info.st_mode) or _is_reparse(info):
        raise GitReadError("executable-not-regular")
    if os.name != "nt" and not (info.st_mode & 0o111):
        raise GitReadError("executable-not-executable")
    return lexical, os.path.normpath(resolved)


def _under(path: str, root: str) -> bool:
    path = os.path.normcase(os.path.normpath(path))
    root = os.path.normcase(os.path.normpath(root))
    try:
        return os.path.commonpath((path, root)) == root
    except ValueError:
        return False


def worktree_exclusions(target: str | os.PathLike[str]) -> tuple[str, ...]:
    """Discover enclosing worktree/bare-repository roots before Git executes."""
    lexical_target = _absolute(target)
    try:
        resolved_target = os.path.realpath(lexical_target, strict=True)
        os.stat(resolved_target)
    except OSError:
        raise GitReadError("target-path-unavailable") from None
    roots: set[str] = set()
    paths = tuple(dict.fromkeys((lexical_target, resolved_target)))
    for value in paths:
        try:
            info = os.stat(value)
            start = value if stat.S_ISDIR(info.st_mode) else os.path.dirname(value)
        except OSError:
            raise GitReadError("target-path-unavailable") from None
        chain = component_chain(start)
        for directory in reversed(chain):
            try:
                marker = os.path.join(directory, ".git")
                try:
                    os.lstat(marker)
                    roots.add(os.path.normcase(os.path.abspath(directory)))
                    roots.add(os.path.normcase(os.path.realpath(directory)))
                except FileNotFoundError:
                    pass
                except OSError:
                    raise GitReadError("repository-marker-unreadable") from None
                present = []
                for name in ("HEAD", "config", "objects", "refs"):
                    try:
                        os.lstat(os.path.join(directory, name))
                        present.append(name)
                    except FileNotFoundError:
                        pass
                    except OSError:
                        raise GitReadError("repository-marker-unreadable") from None
                if len(present) == 4:
                    roots.add(os.path.normcase(os.path.abspath(directory)))
                    roots.add(os.path.normcase(os.path.realpath(directory)))
            except GitReadError:
                raise
    return tuple(sorted(roots))


def _merged_worktree_exclusions(target: str | os.PathLike[str],
                                additional_roots: tuple[str | os.PathLike[str], ...] = ()) -> tuple[str, ...]:
    roots: set[str] = set()
    for path in (target, *additional_roots):
        roots.update(worktree_exclusions(path))
    return tuple(sorted(roots))


def assert_off_target(lexical: str, resolved: str, exclusions: tuple[str, ...]) -> None:
    """Promises:
    - Raise ``GitReadError`` when either spelling of a path lies under any of
      *exclusions*; return None otherwise.
    """
    for candidate in (lexical, resolved):
        for root in exclusions:
            if _under(candidate, root):
                raise GitReadError("git-inside-inspected-repository")


def snapshot_executable(path: str) -> _Snapshot:
    """Promises:
    - Return the identity, metadata and SHA-256 of the regular executable at
      *path* and its resolved target.
    - Raise ``GitReadError`` when the path, its components or the target
      change while it is read, or the target is over the size limit.
    """
    lexical, resolved = _path_identity(path)
    before_chain = lstat_chain(lexical, leaf_regular=True, allow_path_links=True)
    # The resolved target is opened directly: symlinked PATH entries are
    # allowed only when both spellings remain stable and outside the target.
    identity_key, digest = _checked_digest(resolved, EXECUTABLE_MAX_BYTES)
    current_resolved = os.path.realpath(lexical, strict=True)
    current_chain = lstat_chain(lexical, leaf_regular=True, allow_path_links=True)
    if (os.path.normcase(current_resolved) != os.path.normcase(resolved)
            or tuple(_executable_component_key(row) for row in current_chain)
            != tuple(_executable_component_key(row) for row in before_chain)):
        raise GitReadError("executable-path-changed")
    info = os.stat(resolved, follow_symlinks=False)
    if (int(info.st_dev), int(info.st_ino)) != (identity_key[0], identity_key[1]):
        raise GitReadError("executable-identity-changed")
    return _Snapshot(lexical, resolved, (identity_key[0], identity_key[1]),
                     identity_key[3], identity_key[4], identity_key[5], identity_key[2],
                     digest)


def _select_git_with_exclusions(target: str | os.PathLike[str], path_value: str | None,
                                exclusions: tuple[str, ...]) -> _Snapshot | None:
    if path_value is None:
        path_value = os.environ.get("PATH", "")
    if not isinstance(path_value, str) or "\x00" in path_value:
        raise GitReadError("invalid-path-environment")
    leaf = "git.exe" if os.name == "nt" else "git"
    for entry in path_value.split(os.pathsep):
        if not entry or not os.path.isabs(entry):
            continue
        candidate = os.path.join(entry, leaf)
        if not os.path.lexists(candidate):
            continue
        lexical, resolved = _path_identity(candidate)
        assert_off_target(lexical, resolved, exclusions)
        return snapshot_executable(lexical)
    return None


def select_git(target: str | os.PathLike[str], path_value: str | None = None) -> _Snapshot | None:
    """Select the first absolute PATH Git executable, after exclusion discovery."""
    return _select_git_with_exclusions(target, path_value, worktree_exclusions(target))


def snapshot_still_matches(snapshot: _Snapshot) -> bool:
    """Promises:
    - Return true only when a fresh ``snapshot_executable`` of the same path
      equals *snapshot*; raise ``GitReadError`` when it cannot be taken.
    """
    current = snapshot_executable(snapshot.lexical)
    return current == snapshot


def _path_signature(path: str, *, leaf_regular: bool = False) -> tuple[tuple[int, ...], ...]:
    return tuple(_stat_key(row) for row in
                 lstat_chain(path, leaf_regular=leaf_regular))


def _component_signatures_match(
    expected: tuple[tuple[int, ...], ...],
    actual: tuple[tuple[int, ...], ...],
) -> bool:
    """Compare path identity throughout and full metadata on its leaf.

    Creating the private snapshot can update a shared ancestor directory's
    timestamps. Ancestor identity and mode must remain stable, while the
    selected file or repository root/admin leaf retains its full signature.
    """
    if len(expected) != len(actual) or not expected:
        return False
    return all(
        old[:3] == new[:3] and (index < len(expected) - 1 or old == new)
        for index, (old, new) in enumerate(zip(expected, actual))
    )
