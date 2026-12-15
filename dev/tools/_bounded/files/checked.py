# SPDX-License-Identifier: MIT
"""Identity and content checks on regular files and executable paths."""
from __future__ import annotations

import hashlib
import os
import stat

_MAX_ANCESTORS = 512


class FileError(RuntimeError):
    """Promises:
    - Identify a failed file check by its fixed local reason.
    """


def _stat_key(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (int(info.st_dev), int(info.st_ino), int(info.st_mode),
            int(info.st_size), int(info.st_mtime_ns), int(info.st_ctime_ns))


def executable_component_key(info: os.stat_result) -> tuple[int, ...]:
    """Promises:
    - Compare executable path components without directory-time noise.
    """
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
    path_key = executable_component_key(path_info)
    descriptor_key = executable_component_key(descriptor_info)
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


def is_reparse(info: os.stat_result) -> bool:
    """Promises:
    - Identify a Windows reparse point from its attributes.
    """
    return bool(getattr(info, "st_file_attributes", 0) & 0x400)


def absolute(path: str | os.PathLike[str]) -> str:
    """Promises:
    - Normalize an absolute path or refuse a relative, empty or invalid name.
    """
    value = os.fspath(path)
    if not isinstance(value, str) or not value or "\x00" in value:
        raise FileError("invalid-path")
    if not os.path.isabs(value):
        raise FileError("path-not-absolute")
    return os.path.normpath(value)


def component_chain(path: str) -> list[str]:
    """Return an absolute path and its parents, without following links.

    Promises:
    - Return the root first and *path* made absolute last, one entry per
      component, without resolving any link.
    - Raise ``FileError`` for an invalid path or one deeper than the
      ancestor limit.
    """
    normalized = absolute(path)
    drive, tail = os.path.splitdrive(normalized)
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
        raise FileError("path-depth-limit")
    return result


def lstat_chain(path: str, *, leaf_regular: bool = False,
                 allow_leaf_link: bool = False,
                 allow_path_links: bool = False) -> list[os.stat_result]:
    """Promises:
    - Return the ``lstat`` of every component of *path*, root first.
    - Raise ``FileError`` for a missing component, a linked component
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
            raise FileError("path-component-unavailable") from None
        linked = stat.S_ISLNK(info.st_mode) or is_reparse(info)
        if (linked and not allow_path_links
                and not (allow_leaf_link and index == len(names) - 1)):
            raise FileError("linked-path-component")
        target_info = info
        if linked and allow_path_links:
            try:
                target_info = os.stat(name)
            except OSError:
                raise FileError("linked-path-unavailable") from None
        if index < len(names) - 1 and not stat.S_ISDIR(target_info.st_mode):
            raise FileError("nondirectory-path-parent")
        if (index == len(names) - 1 and leaf_regular
                and not stat.S_ISREG(target_info.st_mode)):
            raise FileError("not-regular-file")
        rows.append(info)
    return rows


def checked_bytes(path: str, limit: int) -> tuple[bytes, tuple[int, int, int, int, int, int],
                                                    tuple[tuple[int, int, int, int, int, int], ...]]:
    """Promises:
    - Return the bytes of the regular file *path*, its identity key and its
      path chain's keys, read through link-free components without following
      a link at the leaf.
    - Raise ``FileError`` for a file over *limit* bytes, a linked or missing
      component, or a file or path that changed while it was read.
    """
    before_chain = lstat_chain(path, leaf_regular=True)
    before = before_chain[-1]
    if before.st_size < 0 or before.st_size > limit:
        raise FileError("file-size-limit")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        raise FileError("file-open-failed") from None
    try:
        opened = os.fstat(fd)
        if not _private_file_open_matches(before, opened):
            raise FileError("file-identity-changed")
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
                or not component_signatures_match(tuple(_stat_key(row) for row in before_chain),
                                                   tuple(_stat_key(row) for row in after_chain))):
            raise FileError("file-changed-during-read")
        if len(data) != opened.st_size or len(data) > limit:
            raise FileError("file-size-changed")
        return data, _stat_key(after), tuple(_stat_key(row) for row in after_chain)
    finally:
        os.close(fd)


def checked_digest(path: str, limit: int) -> tuple[tuple[int, int, int, int, int, int], str]:
    """Promises:
    - Return file identity and a streaming SHA-256 digest of an executable.
    - Refuse links, oversized files or identity changes during the read.
    """
    before_chain = lstat_chain(path, leaf_regular=True)
    before = before_chain[-1]
    if before.st_size < 0 or before.st_size > limit:
        raise FileError("executable-size-limit")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        raise FileError("executable-open-failed") from None
    try:
        opened = os.fstat(fd)
        if not _private_file_open_matches(before, opened, executable=True):
            raise FileError("executable-identity-changed")
        digest = hashlib.sha256()
        total = 0
        while True:
            part = os.read(fd, 65536)
            if not part:
                break
            total += len(part)
            if total > limit:
                raise FileError("executable-size-limit")
            digest.update(part)
        after = os.fstat(fd)
        after_chain = lstat_chain(path, leaf_regular=True)
        if (_stat_key(after) != _stat_key(opened)
                or tuple(executable_component_key(row) for row in after_chain)
                != tuple(executable_component_key(row) for row in before_chain)
                or total != after.st_size):
            raise FileError("executable-changed-during-read")
        return _stat_key(after), digest.hexdigest()
    finally:
        os.close(fd)


def path_signature(path: str, *, leaf_regular: bool = False) -> tuple[tuple[int, ...], ...]:
    """Promises:
    - Return keys for every component of a link-free path or refuse a missing or wrong-kind entry.
    """
    return tuple(_stat_key(row) for row in
                 lstat_chain(path, leaf_regular=leaf_regular))


def component_signatures_match(
    expected: tuple[tuple[int, ...], ...],
    actual: tuple[tuple[int, ...], ...],
) -> bool:
    """Promises:
    - Compare path identity throughout and full metadata on the leaf.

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
