# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Regular file access, independent of any caller's display and path policy.

Promises:
- Check ordinary streams by identity, type, size and modification time,
  also comparing change time where its meaning is consistent across handles.
- Keep stronger executable and snapshot checks in checked.py.
- Replace files through an exclusive sibling without opening the target for writing.
"""
from __future__ import annotations

import contextlib
import os
import secrets
import stat
from pathlib import Path
from typing import Optional

from .checked import (
    FileError, absolute, checked_bytes, checked_digest, component_chain,
    component_signatures_match, executable_component_key, is_reparse,
    lstat_chain, path_signature,
)
from .windows import WindowsAPI, WindowsLimit, WindowsUnavailable

PACKAGE_FILES = ("__init__.py", "windows.py", "checked.py")

#: Open flags that make the OS refuse a link at the last path component, where
#: the platform has them; ``O_BINARY`` stops newline translation on Windows.
_OPEN_NO_LINK = getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)


def linked(info: os.stat_result) -> bool:
    """Whether a stat result is a symlink or, on Windows, any reparse point.

    Promises:
    - Return True for a stat result that is a symlink or, on Windows, any reparse
      point; False otherwise.
    """
    return stat.S_ISLNK(info.st_mode) or is_reparse(info)


def is_link(path: Path, *, _display=ascii) -> bool:
    """Whether *path* itself is a symlink, junction or other reparse point.

    A missing name (or a file where a folder should be) is not linked; any other
    error raises ``FileError``.

    Promises:
    - Return whether the path itself is a symlink, junction or reparse point; a
      missing name, or a file where a folder should be, is not linked.
    - Raise ``FileError`` for any other failure to check it.
    """
    try:
        return linked(os.lstat(path))
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError as exc:
        raise FileError(
            "path could not be verified: " + _display(str(path))) from exc


def path_has_link(path: Path, *, root: Path | None = None, _display=ascii) -> bool:
    """Whether any existing component of *path* is a link (see ``is_link``).

    With *root* only the components below it are checked; with none, every one
    from the filesystem anchor. The path keeps its ``..`` parts, so a link
    followed by ``..`` is still seen.

    Promises:
    - Return True when any existing component of the path below ``root`` (or from
      the filesystem anchor) is a link, keeping ``..`` parts so a link followed by
      ``..`` is seen.
    - Raise ``FileError`` for a path outside ``root`` or one that cannot be
      checked.
    """
    path = Path(path).absolute()
    base = Path(path.anchor) if root is None else Path(root).absolute()
    try:
        parts = path.relative_to(base).parts
    except ValueError:
        raise FileError("path is outside the project") from None
    for part in parts:
        base = base / part
        if is_link(base, _display=_display):
            return True
    return False


def write_replacing(
    dst: Path, data: bytes, *, mode: int | None = None, sync: bool = False,
    before_replace=None, dir_fd: int | None = None, require_mode: bool = False,
) -> None:
    """Put *data* at *dst* without ever opening *dst* itself for writing.

    The bytes go to a fresh sibling that is created exclusively, then one rename
    puts it in place.  ``O_EXCL`` fails on any existing name, links included, and
    a rename replaces a link instead of following it, so a link that appears
    after the caller's check is overwritten as a link, never written through.  A
    hard link is replaced the same way, which leaves the other name's bytes alone.
    The permission bits of a regular file being replaced are kept, unless *mode*
    is given (it is set on the new file). *sync* flushes the bytes to disk before
    the rename. *before_replace* is called after the bytes are written and before
    the rename; if it raises, the old file stays and no temporary file is left (a
    return value is not read, so a recheck must raise to refuse). With *dir_fd*,
    *dst* is a name inside that open folder and every step is made relative to it.

    Promises:
    - Put the bytes at ``dst`` through a fresh exclusively created sibling and one
      rename, so a link that appears after a check is replaced, not written
      through, and another hard link's bytes are untouched.
    - Keep a replaced regular file's mode unless ``mode`` is given; ``sync`` flushes
      before the rename.
    - With ``require_mode``, fail before publishing if the requested or existing
      permission bits cannot be restored.
    - When ``before_replace`` raises, keep the old file and leave no temporary
      file; the return value is not read. With ``dir_fd``, work by name inside that
      folder.
    """
    where = {} if dir_fd is None else {"dir_fd": dir_fd}
    kept_mode = None
    try:
        before = os.lstat(dst, **where)
        if stat.S_ISREG(before.st_mode):
            kept_mode = stat.S_IMODE(before.st_mode)
    except OSError:
        pass
    if require_mode and mode is None and kept_mode is None:
        raise OSError("cannot determine file mode for replacement")
    staged = stage_bytes(dst, data, mode=kept_mode if mode is None else mode,
                         create_mode=0o666 if mode is None else mode,
                         sync=sync, dir_fd=dir_fd, require_mode=require_mode)
    try:
        if before_replace is not None:
            before_replace()
        replace_staged(staged, dst, dir_fd=dir_fd)
    except BaseException:
        discard_staged(staged, dir_fd=dir_fd)
        raise


class StagedFileChanged(OSError):
    """Promises:
    - Report loss of the exclusive sibling before publication.
    """


def _check_staged(staged, where):
    path, created = staged
    try:
        current = os.lstat(path, **where)
    except FileNotFoundError:
        raise StagedFileChanged("staged file disappeared") from None
    if (not created.st_ino or not os.path.samestat(current, created)
            or linked(current) or not stat.S_ISREG(current.st_mode)):
        raise StagedFileChanged("staged file changed before replacement")


def discard_staged(staged, *, dir_fd: int | None = None) -> None:
    """Promises:
    - Remove a temporary name only if it still names the file we opened.
    """
    where = {} if dir_fd is None else {"dir_fd": dir_fd}
    try:
        _check_staged(staged, where)
        os.unlink(staged[0], **where)
    except OSError:
        pass


def stage_bytes(
    dst: Path, data: bytes, *, mode: int | None = None, create_mode: int = 0o666,
    sync: bool = False, dir_fd: int | None = None, require_mode: bool = False,
) -> tuple[Path, os.stat_result]:
    """Promises:
    - Return the exclusive sibling and its original descriptor identity.
    - Write, apply the requested mode and optionally sync on the same handle.
      Fail if a required mode cannot be applied or the name was replaced.
    - With dir_fd, work by name inside that open directory.
    """
    where = {} if dir_fd is None else {"dir_fd": dir_fd}
    name = ".cairn-write-" + secrets.token_hex(8) + ".tmp"
    tmp = Path(name) if dir_fd is not None else Path(dst).with_name(name)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _OPEN_NO_LINK,
                 create_mode, **where)
    staged = None
    try:
        try:
            staged = tmp, os.fstat(fd)
            with os.fdopen(fd, "wb", closefd=False) as handle:
                handle.write(data)
                handle.flush()
            if mode is not None and hasattr(os, "fchmod"):
                try:
                    os.fchmod(fd, mode)
                except OSError:
                    if require_mode:
                        raise
            if require_mode and mode is not None:
                if not hasattr(os, "fchmod"):
                    if os.chmod in os.supports_fd:
                        os.chmod(fd, mode)
                    else:
                        _check_staged(staged, where)
                        os.chmod(tmp, mode, **where)
                mask = stat.S_IWRITE if os.name == "nt" else 0o7777
                if (os.fstat(fd).st_mode ^ mode) & mask:
                    raise OSError("cannot restore file mode for replacement")
            if sync:
                os.fsync(fd)
            _check_staged(staged, where)
        finally:
            os.close(fd)
        return staged
    except BaseException:
        if staged is not None:
            discard_staged(staged, dir_fd=dir_fd)
        raise


def replace_staged(staged, dst: Path, *, dir_fd: int | None = None) -> None:
    """Promises:
    - Check the original sibling identity after caller checks, then rename.
      On refusal leave cleanup to the owner of the staged file.
    """
    _check_staged(staged, {} if dir_fd is None else {"dir_fd": dir_fd})
    os.replace(staged[0], dst, **({} if dir_fd is None else
                                  {"src_dir_fd": dir_fd, "dst_dir_fd": dir_fd}))


class RegularFileTooLarge(OSError):
    """Promises:
    - Distinguish a regular file exceeding the caller's limit from other read errors.
    """


def ordinary_path_components(
    path: Path, root: Path | None, *, leaf: str, allow_missing: bool = False,
    follow_links: bool = False, _display=ascii,
) -> Optional[os.stat_result]:
    """Verify path components with lstat only; never resolve through a redirect.

    Only what is below *root* is checked, not *root* or the folders above it;
    with no *root*, every folder from the filesystem anchor is. With *follow_links*
    the leaf is judged by ``os.stat`` (the file that would be read), a link is
    allowed, and the folders are not walked; a leaf that is not what *leaf* names
    is still refused. A plain file where a folder should be raises
    ``NotADirectoryError``.

    Promises:
    - Return the leaf's stat result after checking, with ``lstat`` only, every
      component below ``root`` (all of them with no ``root``) is not a link, and
      that the leaf is of the kind ``leaf`` names; with ``allow_missing`` return
      None for a missing leaf.
    - With ``follow_links`` judge only the leaf by ``os.stat`` and allow a link.
    - Raise ``FileError`` for a link, a leaf of the wrong kind or a path
      outside the project, ``NotADirectoryError`` for a plain file where a folder
      should be, and ``FileNotFoundError`` for a missing name.
    """
    path = Path(os.path.abspath(path))
    root = Path(path.anchor) if root is None else Path(os.path.abspath(root))
    if follow_links:
        try:
            info = os.stat(path)
        except (FileNotFoundError, NotADirectoryError):
            if allow_missing:
                return None
            raise FileNotFoundError(2, "no such file", _display(path.name)) from None
        except OSError:
            raise FileError("path could not be verified: " + _display(path.name)) from None
        if leaf == "regular" and not stat.S_ISREG(info.st_mode):
            raise FileError("path is not an ordinary file: " + _display(path.name))
        if leaf == "directory" and not stat.S_ISDIR(info.st_mode):
            raise FileError("path is not an ordinary directory: " + _display(path.name))
        return info
    try:
        relative = path.relative_to(root)
    except ValueError:
        raise FileError("path is outside the project") from None
    current = root
    for index, part in enumerate(relative.parts):
        current = current / part
        name = "/".join(relative.parts[:index + 1])
        kind = leaf if index == len(relative.parts) - 1 else "directory"
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            if allow_missing:
                return None
            raise
        except OSError as exc:
            raise FileError(
                "path could not be verified: " + _display(name)) from exc
        if linked(info):
            raise FileError(
                "refusing redirected or reparse path: " + _display(name))
        if kind == "directory" and not stat.S_ISDIR(info.st_mode):
            raise NotADirectoryError(
                "path component is not an ordinary directory: " + _display(name))
        if kind == "regular" and not stat.S_ISREG(info.st_mode):
            raise FileError("path is not an ordinary file: " + _display(name))
    return info if relative.parts else None


def regular_file_key(info: os.stat_result) -> tuple[int, ...]:
    """Promises:
    - Compare ordinary file observations by device, inode, type, size and
      modification time, including change time outside Windows.
    - Raise OSError if the file has no usable inode.
    """
    if not info.st_ino:
        raise OSError("regular file identity is unavailable")
    base = (int(info.st_dev), int(info.st_ino), stat.S_IFMT(info.st_mode),
            int(info.st_size), int(info.st_mtime_ns))
    # Windows path and descriptor stats can expose different creation/change
    # times and attributes. Compare their common identity and content fields.
    return base if os.name == "nt" else (*base, int(info.st_ctime_ns))


#: Whether this platform can open a folder by handle and open names inside it
#: without following a link. Elsewhere (Windows) callers use the path form.
DIR_FD_WALK = bool(
    getattr(os, "O_NOFOLLOW", 0) and getattr(os, "O_DIRECTORY", 0)
    and os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
    and os.scandir in os.supports_fd)


@contextlib.contextmanager
def open_directory(path: Path, *, root: Path | None = None, follow: bool = False, _display=ascii):
    """Open a folder by handle, yielding its descriptor (``None`` where ``DIR_FD_WALK`` is false).

    Without *follow*, each folder below *root* (or from the filesystem anchor, with
    no *root*) is opened from its parent's handle without following a link, so a
    folder swapped for a link after a check is refused, not followed; *root* itself
    is opened by name. With ``follow=True`` the resolved folder is opened and
    checked by identity, so a linked folder, or a folder outside the project, is
    followed. A path that is not a folder raises ``NotADirectoryError``. With
    ``None`` the caller keeps its own path form, and no link check is made here.

    Promises:
    - Yield a descriptor for the folder, or None where the platform cannot open
      one by handle (callers then use the path form).
    - Without ``follow``, open each folder below ``root`` from its parent's handle
      without following a link; with ``follow=True`` open the resolved folder and
      check it by identity.
    - Raise ``NotADirectoryError`` for a path that is not a folder, ``OSError`` if
      it changed while opening, and ``FileError`` for a path outside
      ``root``.
    """
    if not DIR_FD_WALK:
        yield None
        return
    flags = os.O_RDONLY | os.O_DIRECTORY
    path = Path(os.path.abspath(path))
    if follow:
        real = path.resolve()
        expected = os.stat(real)
        if not stat.S_ISDIR(expected.st_mode):
            raise NotADirectoryError("not a directory: " + _display(real.name))
        fd = os.open(real, flags | os.O_NOFOLLOW)
        if not os.path.samestat(expected, os.fstat(fd)):
            os.close(fd)
            raise OSError("folder changed while opening")
    else:
        base = Path(path.anchor) if root is None else Path(os.path.abspath(root))
        try:
            parts = path.relative_to(base).parts
        except ValueError:
            raise FileError("path is outside the project") from None
        fd = os.open(base, flags)
        try:
            for part in parts:
                next_fd = os.open(part, flags | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd)
                fd = next_fd
        except BaseException:
            os.close(fd)
            raise
    try:
        yield fd
    finally:
        os.close(fd)


@contextlib.contextmanager
def open_regular(
    path: Path | str, *, root: Path | None = None, dir_fd: int | None = None,
    one_link: bool = False, follow_links: bool = False, _display=ascii,
):
    """Open one regular file for reading, through verified ordinary path components.

    Yields the binary handle after checking that what was opened is what was
    checked (by device, inode and file type). On a normal exit it checks the
    handle, the path and every folder again and raises ``OSError`` if the file
    changed during the read, so a streaming caller learns of a change without
    holding the bytes. Missing names keep ``FileNotFoundError`` semantics;
    redirects and special files raise ``OSError`` or a ``FileError``.

    Only the folders below *root* are checked (all of them, with no *root*).
    With *dir_fd*, *path* is a name inside that open folder (see
    ``open_directory``) and nothing else is walked. ``one_link=True`` refuses a
    file with another hard link, at the open and again at the exit.
    ``follow_links=True`` reads through a link to a regular file and never opens
    anything that is not regular (the folders are then not walked).

    Promises:
    - Yield a binary handle on a regular file whose identity (device, inode and
      type) matches what was checked.
    - On a normal exit check the handle, path, folders and, with ``one_link``,
      the link count again, and raise ``OSError`` or ``FileError`` if
      anything changed; a block that raises skips that check.
    - Keep ``FileNotFoundError`` for a missing name; refuse a link or a file that
      is not regular unless ``follow_links`` allows a link to a regular file.
    """
    def look() -> os.stat_result:
        if dir_fd is None:
            info = ordinary_path_components(
                path, root, leaf="regular", follow_links=follow_links, _display=_display)
            if info is None:
                raise OSError("not a regular file")
            return info
        info = os.stat(path, dir_fd=dir_fd, follow_symlinks=follow_links)
        if linked(info):
            raise FileError("refusing redirected or reparse path: " + _display(str(path)))
        if not stat.S_ISREG(info.st_mode):
            raise FileError("path is not an ordinary file: " + _display(str(path)))
        return info

    before = look()
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOCTTY", 0) | (
        getattr(os, "O_BINARY", 0) if follow_links else _OPEN_NO_LINK)
    fd = os.open(path, flags | getattr(os, "O_BINARY", 0),
                 **({} if dir_fd is None else {"dir_fd": dir_fd}))
    with os.fdopen(fd, "rb") as handle:
        opened = os.fstat(handle.fileno())
        if (not stat.S_ISREG(opened.st_mode) or linked(opened)
                or regular_file_key(opened) != regular_file_key(before)):
            raise OSError("not the file that was checked")
        if one_link and opened.st_nlink != 1:
            raise OSError("file has another hard link")
        yield handle
        after_fd = os.fstat(handle.fileno())
    after_path = look()
    if (regular_file_key(after_fd) != regular_file_key(opened)
            or regular_file_key(after_path) != regular_file_key(opened)
            or (one_link and (after_fd.st_nlink != 1 or after_path.st_nlink != 1))):
        raise OSError("regular file changed during the read")


def read_regular_bytes(
    path: Path | str, limit: int | None = None, *, root: Path | None = None,
    dir_fd: int | None = None, one_link: bool = False, follow_links: bool = False, _display=ascii,
) -> bytes:
    """Read one regular file through verified ordinary path components.

    The optional byte limit is enforced against the descriptor before reading,
    while reading, and against the descriptor and path metadata after reading.
    Missing names keep ``FileNotFoundError`` semantics; redirects, special
    files, changed identities and oversized input (``RegularFileTooLarge``)
    raise ``OSError`` or a ``FileError`` without returning bytes. The
    options are those of ``open_regular``.

    Promises:
    - Return the bytes of one regular file read through ``open_regular``'s
      checks, never returning bytes from a file that changed during the read.
    - Enforce ``limit`` before, during and after reading; raise
      ``RegularFileTooLarge`` for more, and ``OSError`` for an invalid limit.
    - Keep ``FileNotFoundError`` for a missing name and raise ``OSError`` or
      ``FileError`` for a link, special file or changed identity.
    """
    if limit is not None and (type(limit) is not int or limit < 0):
        raise OSError("invalid read limit")
    with open_regular(path, root=root, dir_fd=dir_fd, one_link=one_link,
                      follow_links=follow_links, _display=_display) as handle:
        size = os.fstat(handle.fileno()).st_size
        if limit is not None and size > limit:
            raise RegularFileTooLarge("regular file exceeds read limit")
        # A read can allocate the entire requested buffer, even for a tiny file.
        data = handle.read(None if limit is None else size + 1)
        if limit is not None and len(data) > size and (
            len(data) > limit or os.fstat(handle.fileno()).st_size > limit
        ):
            raise RegularFileTooLarge("regular file exceeds read limit")
        if len(data) != size:
            raise OSError("regular file changed during the read")
    return data
