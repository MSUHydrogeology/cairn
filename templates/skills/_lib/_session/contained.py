# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Contained file work: no write or read follows a link or leaves the project.

**Every write is contained.**  A checkout is data the operator did not write -- a
link, a folder, a row in the vendor table -- so no write this module makes may
follow a link or leave the project, whatever those say.  The destination is
checked first (`assert_not_linked`), and the write itself cannot follow a link
(`write_replacing`, `_create_text_exclusive`), so a link that appears after the
check is replaced, not followed.  The writes, listed from the tree: receipt-owned skill copies and their receipt,
the reflection scaffold and prune, and the handoff lock. Session-start never
edits `.gitignore` or creates links.
A race between the check and a write that needs a parent folder swapped for a
link (only a process already on the machine can do that) is the one gap left.
Where the platform has no `O_NOFOLLOW` (Windows), `read_regular_bytes` compares
the file it opened with the one it checked, by device and inode, instead of
relying on the flag; that platform has not been run.

Moved whole from ``session.py``, with ``_assert_fanout_contained``, which sat in
the skill-copy range; nothing here changes what a command does.

Promises:
- Refuse to write through a link or outside the project.
- Replace a destination by a fresh sibling, so a link made after the check is
  replaced, not followed; on request set its mode, sync it, or run a check
  before the replace (``before_replace``: raise to refuse; the helper does not
  read a return value) that leaves the old file and no temporary file when it
  raises. Inside an open folder (``dir_fd``) the same, by name.
- Read only regular files, comparing what was opened with what was checked.
- Refuse, on request, a read of a file with another hard link, and read through
  a link to a regular file (never opening a file that is not regular).
- Check the folders below ``root`` only (``root`` itself and what is above it are
  the caller's); with no ``root`` check every folder from the filesystem top down.
  A plain file where a folder should be raises ``NotADirectoryError``.
- ``is_link`` and ``path_has_link`` say whether a path is, or goes through, a
  symlink, junction or other reparse point; a missing name counts as not linked,
  and any other error raises ``LifecycleError`` (a ``RuntimeError``).
- ``open_directory`` yields a folder descriptor (``None`` where the platform
  cannot open one by handle, so callers use the path form), reached without
  following a link; with ``follow=True`` it opens the resolved folder instead.
- ``open_regular`` yields a binary handle on a checked regular file for a
  streaming read; leaving the block normally re-checks the file, its folders and
  (when asked) its link count, and raises ``OSError`` or ``LifecycleError`` if any
  changed. A block that raises skips that check.
"""

from __future__ import annotations

import contextlib
import os
import secrets
import stat
from pathlib import Path
from typing import Optional


def _assert_within(path: Path, base: Path) -> None:
    """Fail closed if `path` would resolve outside `base` (path-containment).

    Defense in depth behind the agent-slug sanitization: every reflection /
    handoff write the CLI performs must land inside its declared surface, so a
    crafted input can never redirect a write elsewhere in (or out of) the repo.
    """
    resolved = (path.parent.resolve() / path.name)
    try:
        resolved.relative_to(base.resolve())
    except ValueError:
        raise LifecycleError(
            f"refusing to write outside {encode_display_path(base)}: "
            f"{encode_display_path(path)}"
        )


_LINK_REFUSAL = "refusing to write through a link: "
_OUTSIDE_REFUSAL = "refusing to write outside the project: "


def _link_refusal(name: str, replace_with: str) -> str:
    """The refusal for a link at *name* (project-relative): which one it is, and
    what to do about it.  The name is passed through ``encode_display``."""
    return (f"{_LINK_REFUSAL}{encode_display(name)} is a link; replace it with a "
            f"real {replace_with} inside the project")


#: Open flags that make the OS refuse a link at the last path component, where
#: the platform has them; ``O_BINARY`` stops newline translation on Windows.
_OPEN_NO_LINK = getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)


def linked(info: os.stat_result) -> bool:
    """Whether a stat result is a symlink or, on Windows, any reparse point.

    Promises:
    - Return True for a stat result that is a symlink or, on Windows, any reparse
      point; False otherwise.
    """
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def is_link(path: Path) -> bool:
    """Whether *path* itself is a symlink, junction or other reparse point.

    A missing name (or a file where a folder should be) is not linked; any other
    error raises ``LifecycleError``.

    Promises:
    - Return whether the path itself is a symlink, junction or reparse point; a
      missing name, or a file where a folder should be, is not linked.
    - Raise ``LifecycleError`` for any other failure to check it.
    """
    try:
        return linked(os.lstat(path))
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError as exc:
        raise LifecycleError(
            "path could not be verified: " + encode_display_path(Path(path))) from exc


def path_has_link(path: Path, *, root: Path | None = None) -> bool:
    """Whether any existing component of *path* is a link (see ``is_link``).

    With *root* only the components below it are checked; with none, every one
    from the filesystem anchor. The path keeps its ``..`` parts, so a link
    followed by ``..`` is still seen.

    Promises:
    - Return True when any existing component of the path below ``root`` (or from
      the filesystem anchor) is a link, keeping ``..`` parts so a link followed by
      ``..`` is seen.
    - Raise ``LifecycleError`` for a path outside ``root`` or one that cannot be
      checked.
    """
    path = Path(path).absolute()
    base = Path(path.anchor) if root is None else Path(root).absolute()
    try:
        parts = path.relative_to(base).parts
    except ValueError:
        raise LifecycleError("path is outside the project") from None
    for part in parts:
        base = base / part
        if is_link(base):
            return True
    return False


def assert_not_linked(dst: Path, root: Path) -> None:
    """Fail closed unless writing *dst* stays inside *root* without crossing a link.

    Three checks, all before anything is written: no folder between *root* and
    *dst* is a link; *dst* itself is not a link (a link to a file inside the
    project is refused too -- the check does not try to judge where a link ends);
    and *dst*, with its folder resolved, is inside *root*.  *dst* must be built
    from *root* (``root / ...``).

    The message names the first link it finds (the project-relative name, passed
    through ``encode_display``) and what to replace it with: a name in a checkout
    is not ours to print raw, and where a link points is never printed.  Callers
    may print the message as is.

    Promises:
    - Return only when ``dst`` is inside ``root`` and neither it nor any folder
      between ``root`` and it is a link.
    - Raise ``LifecycleError`` naming the first link or the outside path with the
      project-relative name through ``encode_display``, never printing where a
      link points.
    """
    root_real = root.resolve()
    try:
        rel = dst.relative_to(root)
    except ValueError:
        raise LifecycleError(_OUTSIDE_REFUSAL + encode_display_path(dst)) from None
    folder = root
    for part in rel.parts[:-1]:
        folder = folder / part
        if is_link(folder):
            raise LifecycleError(
                _link_refusal(folder.relative_to(root).as_posix(), "folder"))
    if is_link(dst):
        raise LifecycleError(_link_refusal(rel.as_posix(), "file or folder"))
    try:
        (dst.parent.resolve() / dst.name).relative_to(root_real)
    except ValueError:
        raise LifecycleError(_OUTSIDE_REFUSAL + encode_display(rel.as_posix())) from None


def write_replacing(
    dst: Path, data: bytes, *, mode: int | None = None, sync: bool = False,
    before_replace=None, dir_fd: int | None = None,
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
    name = ".cairn-write-" + secrets.token_hex(8)
    tmp = name if dir_fd is not None else Path(dst).with_name(name)
    new_mode = kept_mode if mode is None else mode
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _OPEN_NO_LINK,
                 0o666 if mode is None else mode, **where)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            if new_mode is not None and hasattr(os, "fchmod"):
                # on the open descriptor, not by name: a name can be swapped for
                # a link, a descriptor cannot
                try:
                    os.fchmod(handle.fileno(), new_mode)
                except OSError:
                    pass
            if sync:
                os.fsync(handle.fileno())
        if before_replace is not None:
            before_replace()
        os.replace(tmp, dst, **({} if dir_fd is None else
                                {"src_dir_fd": dir_fd, "dst_dir_fd": dir_fd}))
    except BaseException:
        try:
            os.unlink(tmp, **where)
        except OSError:
            pass
        raise


class RegularFileTooLarge(OSError):
    """A regular file is longer than the read limit."""


def ordinary_path_components(
    path: Path, root: Path | None, *, leaf: str, allow_missing: bool = False,
    follow_links: bool = False,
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
    - Raise ``LifecycleError`` for a link, a leaf of the wrong kind or a path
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
            raise FileNotFoundError(2, "no such file", encode_display(path.name)) from None
        except OSError:
            raise LifecycleError("path could not be verified: " + encode_display(path.name)) from None
        if leaf == "regular" and not stat.S_ISREG(info.st_mode):
            raise LifecycleError("path is not an ordinary file: " + encode_display(path.name))
        if leaf == "directory" and not stat.S_ISDIR(info.st_mode):
            raise LifecycleError("path is not an ordinary directory: " + encode_display(path.name))
        return info
    try:
        relative = path.relative_to(root)
    except ValueError:
        raise LifecycleError("path is outside the project") from None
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
            raise LifecycleError(
                "path could not be verified: " + encode_display(name)) from exc
        if linked(info):
            raise LifecycleError(
                "refusing redirected or reparse path: " + encode_display(name))
        if kind == "directory" and not stat.S_ISDIR(info.st_mode):
            raise NotADirectoryError(
                "path component is not an ordinary directory: " + encode_display(name))
        if kind == "regular" and not stat.S_ISREG(info.st_mode):
            raise LifecycleError("path is not an ordinary file: " + encode_display(name))
    return info if relative.parts else None


def _stat_key(info: os.stat_result) -> tuple[int, ...]:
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
def open_directory(path: Path, *, root: Path | None = None, follow: bool = False):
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
      it changed while opening, and ``LifecycleError`` for a path outside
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
            raise NotADirectoryError("not a directory: " + encode_display(real.name))
        fd = os.open(real, flags | os.O_NOFOLLOW)
        if not os.path.samestat(expected, os.fstat(fd)):
            os.close(fd)
            raise OSError("folder changed while opening")
    else:
        base = Path(path.anchor) if root is None else Path(os.path.abspath(root))
        try:
            parts = path.relative_to(base).parts
        except ValueError:
            raise LifecycleError("path is outside the project") from None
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
    one_link: bool = False, follow_links: bool = False,
):
    """Open one regular file for reading, through verified ordinary path components.

    Yields the binary handle after checking that what was opened is what was
    checked (by device, inode and file type). On a normal exit it checks the
    handle, the path and every folder again and raises ``OSError`` if the file
    changed during the read, so a streaming caller learns of a change without
    holding the bytes. Missing names keep ``FileNotFoundError`` semantics;
    redirects and special files raise ``OSError`` or a ``LifecycleError``.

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
      the link count again, and raise ``OSError`` or ``LifecycleError`` if
      anything changed; a block that raises skips that check.
    - Keep ``FileNotFoundError`` for a missing name; refuse a link or a file that
      is not regular unless ``follow_links`` allows a link to a regular file.
    """
    def look() -> os.stat_result:
        if dir_fd is None:
            info = ordinary_path_components(
                path, root, leaf="regular", follow_links=follow_links)
            if info is None:
                raise OSError("not a regular file")
            return info
        info = os.stat(path, dir_fd=dir_fd, follow_symlinks=follow_links)
        if linked(info):
            raise LifecycleError("refusing redirected or reparse path: " + encode_display(str(path)))
        if not stat.S_ISREG(info.st_mode):
            raise LifecycleError("path is not an ordinary file: " + encode_display(str(path)))
        return info

    before = look()
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | (
        getattr(os, "O_BINARY", 0) if follow_links else _OPEN_NO_LINK)
    fd = os.open(path, flags | getattr(os, "O_BINARY", 0),
                 **({} if dir_fd is None else {"dir_fd": dir_fd}))
    with os.fdopen(fd, "rb") as handle:
        opened = os.fstat(handle.fileno())
        if (not stat.S_ISREG(opened.st_mode) or linked(opened)
                or _stat_key(opened) != _stat_key(before)):
            raise OSError("not the file that was checked")
        if one_link and opened.st_nlink != 1:
            raise OSError("file has another hard link")
        yield handle
        after_fd = os.fstat(handle.fileno())
    after_path = look()
    if (_stat_key(after_fd) != _stat_key(opened)
            or _stat_key(after_path) != _stat_key(opened)
            or (one_link and (after_fd.st_nlink != 1 or after_path.st_nlink != 1))):
        raise OSError("regular file changed during the read")


def read_regular_bytes(
    path: Path | str, limit: int | None = None, *, root: Path | None = None,
    dir_fd: int | None = None, one_link: bool = False, follow_links: bool = False,
) -> bytes:
    """Read one regular file through verified ordinary path components.

    The optional byte limit is enforced against the descriptor before reading,
    while reading, and against the descriptor and path metadata after reading.
    Missing names keep ``FileNotFoundError`` semantics; redirects, special
    files, changed identities and oversized input (``RegularFileTooLarge``)
    raise ``OSError`` or a ``LifecycleError`` without returning bytes. The
    options are those of ``open_regular``.

    Promises:
    - Return the bytes of one regular file read through ``open_regular``'s
      checks, never returning bytes from a file that changed during the read.
    - Enforce ``limit`` before, during and after reading; raise
      ``RegularFileTooLarge`` for more, and ``OSError`` for an invalid limit.
    - Keep ``FileNotFoundError`` for a missing name and raise ``OSError`` or
      ``LifecycleError`` for a link, special file or changed identity.
    """
    if limit is not None and (type(limit) is not int or limit < 0):
        raise OSError("invalid read limit")
    with open_regular(path, root=root, dir_fd=dir_fd, one_link=one_link,
                      follow_links=follow_links) as handle:
        size = os.fstat(handle.fileno()).st_size
        if limit is not None and size > limit:
            raise RegularFileTooLarge("regular file exceeds read limit")
        data = handle.read(None if limit is None else limit + 1)
        if limit is not None and len(data) > limit:
            raise RegularFileTooLarge("regular file exceeds read limit")
        if len(data) != size:
            raise OSError("regular file changed during the read")
    return data


def _create_text_exclusive(path: Path, text: str) -> None:
    """Create *path* with *text*; fail (``FileExistsError``) on any existing name,
    a link included, instead of writing through it."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _OPEN_NO_LINK, 0o666)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)


def _assert_fanout_contained(dst: Path, target: Path) -> None:
    """Refuse a fan-out destination reached through a **symlinked parent** or
    resolving **outside** *target*.  ``dst`` itself may be the symlink we
    are about to (re)create, so only its parents are symlink-checked."""
    tr = target.resolve()
    for ancestor in dst.parents:
        if ancestor == tr:
            break
        try:
            ancestor.relative_to(tr)
        except ValueError:
            break
        if ancestor.is_symlink():
            raise LifecycleError(
                "refusing skills fan-out through a symlinked parent: "
                + encode_display_path(ancestor)
            )
    final = dst.parent.resolve() / dst.name
    try:
        final.relative_to(tr)
    except ValueError:
        raise LifecycleError(
            "refusing skills fan-out outside the repo: " + encode_display_path(final)
        )


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .encoder import encode_display, encode_display_path  # noqa: E402
from .shared import LifecycleError  # noqa: E402
