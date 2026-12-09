# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Contained file work: no write or read follows a link or leaves the project.

**Every write is contained.**  A checkout is data the operator did not write -- a
link, a folder, a row in the vendor table -- so no write this module makes may
follow a link or leave the project, whatever those say.  The destination is
checked first (`_assert_not_linked`), and the write itself cannot follow a link
(`_write_replacing`, `_create_text_exclusive`), so a link that appears after the
check is replaced, not followed.  The writes, listed from the tree: receipt-owned skill copies and their receipt,
the reflection scaffold and prune, and the handoff lock. Session-start never
edits `.gitignore` or creates links.
A race between the check and a write that needs a parent folder swapped for a
link (only a process already on the machine can do that) is the one gap left.
Where the platform has no `O_NOFOLLOW` (Windows), `_read_regular_bytes` compares
the file it opened with the one it checked, by device and inode, instead of
relying on the flag; that platform has not been run.

Moved whole from ``session.py``, with ``_assert_fanout_contained``, which sat in
the skill-copy range; nothing here changes what a command does.

Promises:
- Refuse to write through a link or outside the project.
- Replace a destination by a fresh sibling, so a link made after the check is
  replaced, not followed; on request set its mode, sync it, retry a refused
  replace, or run a check before the replace that leaves the old file and no
  temporary file when it raises.
- Read only regular files, comparing what was opened with what was checked.
- Refuse, on request, a read of a file with another hard link, and read through
  a link to a regular file (never opening a file that is not regular).
- Check only the root folder and what is below it, on request, instead of every
  folder from the filesystem top down; or only what is below it, not the root.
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
import time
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


def _is_redirect(path: Path) -> bool:
    """Whether *path* is a link or, on Windows, any reparse point (a junction too)."""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _assert_not_linked(dst: Path, root: Path) -> None:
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
    """
    root_real = root.resolve()
    try:
        rel = dst.relative_to(root)
    except ValueError:
        raise LifecycleError(_OUTSIDE_REFUSAL + encode_display_path(dst)) from None
    folder = root
    for part in rel.parts[:-1]:
        folder = folder / part
        if _is_redirect(folder):
            raise LifecycleError(
                _link_refusal(folder.relative_to(root).as_posix(), "folder"))
    if _is_redirect(dst):
        raise LifecycleError(_link_refusal(rel.as_posix(), "file or folder"))
    try:
        (dst.parent.resolve() / dst.name).relative_to(root_real)
    except ValueError:
        raise LifecycleError(_OUTSIDE_REFUSAL + encode_display(rel.as_posix())) from None


def _write_replacing(
    dst: Path, data: bytes, *, mode: int | None = None, sync: bool = False,
    retries: int = 0, pause: float = 0.05, before_replace=None,
) -> None:
    """Put *data* at *dst* without ever opening *dst* itself for writing.

    The bytes go to a fresh sibling that is created exclusively, then one rename
    puts it in place.  ``O_EXCL`` fails on any existing name, links included, and
    a rename replaces a link instead of following it, so a link that appears
    after the caller's check is overwritten as a link, never written through.  A
    hard link is replaced the same way, which leaves the other name's bytes alone.
    The permission bits of a regular file being replaced are kept, unless *mode*
    is given (it is set on the new file). *sync* flushes the bytes to disk before
    the rename. *retries* repeats the rename that many more times, *pause*
    seconds apart, while it is refused with ``PermissionError``. *before_replace*
    is called after the bytes are written and before the rename; if it raises,
    the old file stays and no temporary file is left.
    """
    kept_mode = None
    try:
        before = os.lstat(dst)
        if stat.S_ISREG(before.st_mode):
            kept_mode = stat.S_IMODE(before.st_mode)
    except OSError:
        pass
    tmp = dst.with_name(".cairn-write-" + secrets.token_hex(8))
    new_mode = kept_mode if mode is None else mode
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _OPEN_NO_LINK,
                 0o666 if mode is None else mode)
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
        for attempt in range(retries + 1):
            try:
                os.replace(tmp, dst)
                break
            except PermissionError:
                if attempt == retries:
                    raise
                time.sleep(pause)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _redirect_or_reparse(info: os.stat_result) -> bool:
    """Whether an entry redirects path lookup on this platform."""
    if stat.S_ISLNK(info.st_mode):
        return True
    attrs = getattr(info, "st_file_attributes", 0)
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    if not attrs & reparse:
        return False
    # Windows follows these tags: symbolic links and mount points (junctions).
    return getattr(info, "st_reparse_tag", 0) in (0xA000000C, 0xA0000003)


class RegularFileTooLarge(OSError):
    """A regular file is longer than the read limit."""


def _ordinary_path_components(
    path: Path, root: Path, *, leaf: str, allow_missing: bool = False,
    trusted_root: bool | str = False, follow_links: bool = False,
) -> Optional[os.stat_result]:
    """Verify path components with lstat only; never resolve through a redirect.

    With *trusted_root* only *root* itself and what is below it are checked, not
    the folders above it; ``"below"`` checks only what is below *root* (not *root*
    itself either). With *follow_links* the leaf is judged by ``os.stat``
    (the file that would be read), a link is allowed, and the folders are not
    walked; a leaf that is not what *leaf* names is still refused.
    """
    root = Path(os.path.abspath(root))
    path = Path(os.path.abspath(path))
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

    def inspect(candidate: Path, name: str, kind: str) -> Optional[os.stat_result]:
        try:
            info = os.lstat(candidate)
        except FileNotFoundError:
            if allow_missing:
                return None
            raise
        except OSError as exc:
            raise LifecycleError(
                "path could not be verified: " + encode_display(name)
            ) from exc
        if _redirect_or_reparse(info) or (
                getattr(info, "st_file_attributes", 0)
                & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
            raise LifecycleError(
                "refusing redirected or reparse path: " + encode_display(name)
            )
        if kind == "directory" and not stat.S_ISDIR(info.st_mode):
            raise LifecycleError(
                "path component is not an ordinary directory: "
                + encode_display(name)
            )
        if kind == "regular" and not stat.S_ISREG(info.st_mode):
            raise LifecycleError(
                "path is not an ordinary file: " + encode_display(name)
            )
        return info

    # Check every component from the filesystem anchor through the project root
    # (a trusted root: the root itself only; "below": nothing above the first part).
    if trusted_root == "below":
        pass
    elif trusted_root:
        if relative.parts and inspect(root, ".", "directory") is None:
            return None
    else:
        parts = root.parts
        current = Path(parts[0])
        for part in parts[1:]:
            current = current / part
            info = inspect(current, ".", "directory")
            if info is None:
                return None

    if not relative.parts:
        return inspect(root, ".", leaf)
    current = root
    for index, part in enumerate(relative.parts):
        current = current / part
        name = "/".join(relative.parts[:index + 1])
        kind = leaf if index == len(relative.parts) - 1 else "directory"
        info = inspect(current, name, kind)
        if info is None:
            return None
        if index == len(relative.parts) - 1:
            return info
    return None


def _stat_key(info: os.stat_result) -> tuple[int, ...]:
    if not info.st_ino:
        raise OSError("regular file identity is unavailable")
    base = (int(info.st_dev), int(info.st_ino), stat.S_IFMT(info.st_mode),
            int(info.st_size), int(info.st_mtime_ns))
    # Windows path and descriptor stats can expose different creation/change
    # times and attributes. Compare their common identity and content fields.
    return base if os.name == "nt" else (*base, int(info.st_ctime_ns))


@contextlib.contextmanager
def open_regular(
    path: Path, *, root: Path, one_link: bool = False,
    trusted_root: bool | str = False, follow_links: bool = False,
):
    """Open one regular project file for reading, through verified ordinary path components.

    Yields the binary handle after checking that what was opened is what was
    checked (by device, inode and file type). On a normal exit it checks the
    handle, the path and every folder again and raises ``OSError`` if the file
    changed during the read, so a streaming caller learns of a change without
    holding the bytes. Missing names keep ``FileNotFoundError`` semantics;
    redirects and special files raise ``OSError`` or a ``LifecycleError``.

    ``one_link=True`` refuses a file with another hard link, at the open and again at
    the exit. ``trusted_root=True`` checks *root* and what is below it, not the
    folders above it; ``"below"`` checks only what is below *root*. ``follow_links=True``
    reads through a link to a regular file and never opens anything that is not
    regular (*root* is then not used).
    """
    where = {"trusted_root": trusted_root, "follow_links": follow_links}
    before = _ordinary_path_components(path, root, leaf="regular", **where)
    if before is None:
        raise OSError("not a regular file")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | (
        getattr(os, "O_BINARY", 0) if follow_links else _OPEN_NO_LINK)
    fd = os.open(path, flags | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd, "rb") as handle:
        opened = os.fstat(handle.fileno())
        if (not stat.S_ISREG(opened.st_mode) or _redirect_or_reparse(opened)
                or _stat_key(opened) != _stat_key(before)):
            raise OSError("not the file that was checked")
        if one_link and opened.st_nlink != 1:
            raise OSError("file has another hard link")
        yield handle
        after_fd = os.fstat(handle.fileno())
    after_path = _ordinary_path_components(path, root, leaf="regular", **where)
    if (after_path is None or _stat_key(after_fd) != _stat_key(opened)
            or _stat_key(after_path) != _stat_key(opened)
            or (one_link and (after_fd.st_nlink != 1 or after_path.st_nlink != 1))):
        raise OSError("regular file changed during the read")


def _read_regular_bytes(
    path: Path, limit: int | None = None, *, root: Path,
    one_link: bool = False, trusted_root: bool | str = False, follow_links: bool = False,
) -> bytes:
    """Read one regular project file through verified ordinary path components.

    The optional byte limit is enforced against the descriptor before reading,
    while reading, and against the descriptor and path metadata after reading.
    Missing names keep ``FileNotFoundError`` semantics; redirects, special
    files, changed identities and oversized input (``RegularFileTooLarge``)
    raise ``OSError`` or a ``LifecycleError`` without returning bytes. The
    options are those of ``open_regular``.
    """
    if limit is not None and (type(limit) is not int or limit < 0):
        raise OSError("invalid read limit")
    with open_regular(path, root=root, one_link=one_link, trusted_root=trusted_root,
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


def _has_symlink_component(path: Path) -> bool:
    """True if `path` or any of its parents is a symlink.

    The interpreter trust root must not be reachable through a symlink (leaf or
    parent), since a symlink can be retargeted out-of-band to redirect which
    binary runs.
    """
    cur = path
    while True:
        if cur.is_symlink():
            return True
        if cur.parent == cur:
            return False
        cur = cur.parent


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
