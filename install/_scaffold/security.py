"""Scaffold engine — containment leaf.

The Layer-4 executable hardening for adopter-tree writes: the single
``ScaffoldSecurityError`` identity and the two containment guards
(``_assert_safe_write`` for ordinary writes, ``_assert_fanout_contained`` for the
skills fan-out). This is a **leaf** — it imports only the stdlib; install /
upgrade / fan-out depend on it, never the reverse. Every adopter-tree write in
the engine routes its destination through one of these guards before touching
disk (see the SR6 mutation inventory, ``SECURITY_MUTATIONS.md``).

Loaded via the engine's verifying finder, so this file's
real path is confirmed within the Cairn root before it executes.

Promises:
- Refuses a destination that is a symbolic link.
- Refuses a seed file that is not a regular file.
- Refuses an upstream path outside the templates before reading anything.
- Refuses to write a lock through a link swapped in after the check.
- Needs no Python newer than 3.11.
"""
from __future__ import annotations

import os
import stat
from functools import cache
from pathlib import Path


class ScaffoldSecurityError(Exception):
    """Raised when an install would write through a symlink or escape the
    target directory (Layer-4 executable hardening).  Fail-closed: the
    scaffold refuses the write rather than following the redirect."""


_GIT_READ_MAX_BYTES = 256 * 1024


def read_kernel_bytes(path: str) -> bytes | None:
    """The file's bytes when no part of *path* is a link and the file is a
    regular file of at most ``_GIT_READ_MAX_BYTES``; otherwise ``None``, read
    nothing. A missing file counts as not regular.

    Promises:
    - Return bounded regular-file bytes or None for a missing, linked,
      oversized, substituted or unreadable source.
    """
    current = os.path.splitdrive(path)[0] + os.sep
    info = None
    try:
        for part in path[len(current):].split(os.sep):
            if not part:
                continue
            current = os.path.join(current, part)
            info = os.lstat(current)
            attrs = getattr(info, "st_file_attributes", 0)
            if (stat.S_ISLNK(info.st_mode)
                    or attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
                return None
        if info is None or not stat.S_ISREG(info.st_mode):
            return None
        if info.st_size > _GIT_READ_MAX_BYTES:
            return None
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags | getattr(os, "O_BINARY", 0)), "rb") as handle:
            opened = os.fstat(handle.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(opened, info):
                return None
            raw = handle.read(_GIT_READ_MAX_BYTES + 1)
            if not os.path.samestat(opened, os.lstat(path)):
                return None
    except OSError:
        return None
    return None if len(raw) > _GIT_READ_MAX_BYTES else raw


def kernel_folder() -> str:
    """Promises:
    - Locate the shipped kernel relative to the engine in this download.
    """
    return os.path.abspath(os.path.join(
        os.path.dirname(__file__), "..", "..", "templates", "skills", "_lib"))


def startup_kernel():
    """Promises:
    - Return this download's tool directory, checked startup bytes and loader.
    - Refuse missing, redirected or oversized startup code.
    """
    import runpy
    import tempfile

    lib = kernel_folder()

    try:
        startup_path = os.path.join(lib, "tool_startup.py")
        startup_source = read_kernel_bytes(startup_path)
        if startup_source is None:
            raise RuntimeError("invalid startup helper")
        # Run the bytes just read from a private copy, as the release check does.
        with tempfile.TemporaryDirectory(prefix="cairn-engine-startup-") as private:
            copy = os.path.join(private, "tool_startup.py")
            with open(copy, "wb") as handle:
                handle.write(startup_source)
            startup = runpy.run_path(
                copy, init_globals={"__cairn_startup_file__": startup_path})
        return lib, startup_source, startup
    except Exception:
        raise RuntimeError("could not load the shipped startup helper") from None


@cache
def _files():
    """Load file operations only from the shipped kernel, before installation."""
    try:
        lib, _, startup = startup_kernel()
        return startup["load_service"]("files", folder=lib)
    except Exception:
        raise ScaffoldSecurityError(
            "Cannot load the shipped file service. Restore the Cairn download and retry."
        ) from None


def read_regular_bytes(
    path: Path, *, single_link: bool = False, limit: int | None = None,
) -> bytes | None:
    """Read through one guarded regular-file descriptor.

    Promises:
    - Return bytes for a regular file and None for a missing file.
    - Refuse redirected or non-regular reads. Enforce the requested link
      count and byte limit, distinguishing excess bytes from other refusals.
    """
    files = _files()
    try:
        return files.read_regular_bytes(path, limit, root=path.parent, one_link=single_link)
    except FileNotFoundError:
        return None
    except files.RegularFileTooLarge as exc:
        raise ScaffoldSecurityError("regular file exceeds its read limit") from exc
    except (OSError, files.FileError) as exc:
        raise ScaffoldSecurityError("refusing to read a non-regular file") from exc


def stage_exclusive(
    path: Path, data: bytes, target: Path, *, mode: int | None = None, sync: bool = False,
) -> tuple[Path, os.stat_result]:
    """Stage beside a guarded destination without changing the destination.

    Promises:
    - Return a fresh sibling path and the identity from its open descriptor.
      Refuse a redirected destination or a substituted sibling.
    - Apply an explicit mode and flush to disk when requested. Otherwise
      preserve only ordinary read and write bits of a regular POSIX file.
      Fail if a required permission change fails.
    """
    _assert_safe_write(path, target)
    files = _files()
    if mode is None and hasattr(os, "fchmod"):
        try:
            old = path.lstat()
        except FileNotFoundError:
            pass
        else:
            if stat.S_ISREG(old.st_mode):
                mode = stat.S_IMODE(old.st_mode) & 0o666
    try:
        staged = files.stage_bytes(path, data, mode=mode, sync=sync, require_mode=True)
    except files.StagedFileChanged as exc:
        raise ScaffoldSecurityError("staged file changed during write") from exc
    try:
        _assert_safe_write(staged[0], target)
        return staged
    except BaseException:
        files.discard_staged(staged)
        raise


def replace_staged(staged, path: Path, target: Path) -> None:
    """Promises:
    - Publish only the original exclusive sibling at a guarded destination.
    """
    _assert_safe_write(path, target)
    _assert_safe_write(staged[0], target)
    files = _files()
    try:
        files.replace_staged(staged, path)
    except files.StagedFileChanged as exc:
        raise ScaffoldSecurityError("staged file changed before replacement") from exc


def discard_staged(staged) -> None:
    """Promises:
    - Leave a substituted temporary file untouched on failure.
    """
    _files().discard_staged(staged)


def write_by_replacing(path: Path, data: bytes, target: Path) -> None:
    """Promises:
    - Atomically replace a guarded destination with exclusive staged bytes.
      On failure leave the destination and any substituted sibling untouched.
    """
    staged = stage_exclusive(path, data, target)
    try:
        replace_staged(staged, path, target)
    except BaseException:
        discard_staged(staged)
        raise


def _assert_safe_write(dst: Path, target: Path) -> None:
    """Refuse to write through a symlink or outside *target* (Layer 4).

    Runs before **every** write (fresh or ``--force``), not only
    overwrites: ``Path.exists()`` follows symlinks and returns ``False``
    for a *dangling* symlink, so a guard scoped to the ``--force`` path
    would let a fresh install write through a planted symlink at ``dst``
    -- or through a **symlinked parent directory** -- and escape
    ``target``.  Three fail-closed checks:

    Promises:
    - refuses symlinked destinations, symlinked in-target parents,
    and resolved paths outside the target before an ordinary write.

    1. ``dst`` itself must not be a symlink.
    2. No existing directory **between** ``target`` and ``dst`` may be a
       symlink (a symlinked parent redirects the write even when ``dst``
       is a normal name).
    3. The resolved final write path must stay within ``target`` (defense
       in depth against an ``..`` / absolute ``dst``).

    ``target`` is already ``resolve()``-d by the caller.  The containment
    check is 3.8-safe (``try: relative_to; except ValueError``) -- it does
    **not** use ``Path.is_relative_to`` (3.9+).
    """
    target_resolved = target.resolve()

    # (1) dst must not itself be a symlink.
    if dst.is_symlink():
        raise ScaffoldSecurityError(
            f"refusing to write through a symlinked destination: {dst}"
        )

    # (2) no existing ancestor strictly inside target may be a symlink.
    for ancestor in dst.parents:
        if ancestor == target_resolved:
            break  # reached target itself; don't police above it
        try:
            ancestor.relative_to(target_resolved)
        except ValueError:
            break  # ancestor is at/above target -- stop walking
        if ancestor.is_symlink():
            raise ScaffoldSecurityError(
                f"refusing to write through a symlinked parent: {ancestor}"
            )

    # (3) the resolved final path must stay within target.
    final = dst.parent.resolve() / dst.name
    try:
        final.relative_to(target_resolved)
    except ValueError:
        raise ScaffoldSecurityError(
            f"refusing to write outside the target directory: {final} "
            f"is not under {target_resolved}"
        )


def _assert_fanout_contained(dst: Path, target: Path) -> None:
    """Containment for a fan-out destination.

    Like :func:`_assert_safe_write` but permits ``dst`` *itself* to be a symlink
    (the symlink we are about to (re)create): it still refuses a **symlinked
    parent** and any path resolving **outside** *target*.

    Promises:
    - permits the destination link being created but refuses symlinked
    parents and destinations resolving outside the target."""
    tr = target.resolve()
    for ancestor in dst.parents:
        if ancestor == tr:
            break
        try:
            ancestor.relative_to(tr)
        except ValueError:
            break
        if ancestor.is_symlink():
            raise ScaffoldSecurityError(
                f"refusing fan-out through a symlinked parent: {ancestor}"
            )
    final = dst.parent.resolve() / dst.name
    try:
        final.relative_to(tr)
    except ValueError:
        raise ScaffoldSecurityError(
            f"refusing fan-out outside the target directory: {final}"
        )


def _remove_unchanged_file(
    path: Path, target: Path, expected: bytes | None, *,
    expected_identity: tuple[int, int, int] | None = None,
    durable: bool = False, _after_walk=None,
) -> bool:
    """Remove *path* only if it is a regular file holding exactly *expected*.

    Returns ``True`` when nothing is left at the name (removed, or already gone),
    ``False`` when the file was kept: its bytes are not *expected*, or it was
    replaced between the read and the removal, or the removal did not happen.
    Raises :class:`ScaffoldSecurityError` for a link at the name or above it, a
    name outside *target*, or anything at the name that is not a regular file.
    The caller clears its record of the file only on ``True``.  With *expected*
    ``None`` nothing is removed: the call only confirms, through the same folder
    handles, that nothing is at the name (``True``) or that something is
    (``False``).

    Where ``os.unlink`` takes ``dir_fd`` (every of ``os.open``, ``os.unlink``,
    ``os.rmdir`` and ``os.stat`` is in ``os.supports_dir_fd``, and the platform
    has ``O_DIRECTORY`` and ``O_NOFOLLOW``), the project folder and each folder
    down to the file are opened one level at a time without following links, and
    the file is read, checked and unlinked *by name through the last folder
    handle*.  A folder swapped for a link after the walk then changes nothing: the
    handles still point at the original folders.  Where those are missing
    (Windows), the same steps run by path, and a folder swapped for a link in that
    window can redirect the removal; ``bootstrap/SAFETY.md`` names that residual.

    After the file goes, its own folder is removed if it is now empty -- that one
    folder, never one above it and never *target* -- through the same handles.
    ``_after_walk`` is called once, after the last handle is open and before the
    file is read; it exists so a test can change the tree at that instant.
    """
    _assert_safe_write(path, target)
    try:
        parts = path.relative_to(target).parts
    except ValueError:
        raise ScaffoldSecurityError(
            "refusing to remove a path outside the target directory") from None
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise ScaffoldSecurityError("refusing to remove a path that is not a plain name")
    not_regular = "refusing to remove a non-regular file"

    def matches(data: bytes, opened: os.stat_result) -> bool:
        return data == expected and (
            expected_identity is None
            or (opened.st_dev, opened.st_ino, stat.S_IMODE(opened.st_mode))
            == expected_identity and opened.st_nlink == 1
        )

    read_flags = os.O_RDONLY
    for name in ("O_NOFOLLOW", "O_NONBLOCK", "O_NOCTTY", "O_BINARY", "O_CLOEXEC"):
        read_flags |= getattr(os, name, 0)

    def read_open_file(fd: int) -> tuple[bytes, os.stat_result]:
        try:
            opened = os.fstat(fd)
            if not stat.S_ISREG(opened.st_mode):
                raise ScaffoldSecurityError(not_regular)
            with os.fdopen(fd, "rb", closefd=False) as stream:
                return stream.read(), opened
        except OSError as exc:
            raise ScaffoldSecurityError(not_regular) from exc
        finally:
            os.close(fd)

    can_walk = (
        all(fn in os.supports_dir_fd for fn in (os.open, os.unlink, os.rmdir, os.stat))
        and hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW")
    )
    if not can_walk:
        if expected is None:
            try:
                os.lstat(path)
            except FileNotFoundError:
                return True
            except OSError:
                return False
            return False
        try:
            fd = os.open(path, read_flags)
        except FileNotFoundError:
            return True
        except OSError as exc:
            raise ScaffoldSecurityError(not_regular) from exc
        data, opened = read_open_file(fd)
        if not matches(data, opened):
            return False
        try:
            now = os.lstat(path)
        except FileNotFoundError:
            return True
        if (now.st_dev, now.st_ino) != (opened.st_dev, opened.st_ino):
            return False
        try:
            os.unlink(path)
        except OSError:
            pass
        try:
            os.lstat(path)
        except FileNotFoundError:
            pass
        except OSError:
            return False
        else:
            return False
        if len(parts) > 1:
            try:
                os.rmdir(path.parent)
            except OSError:
                pass
        return True

    folder_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    handles: list[int] = []
    try:
        try:
            handles.append(os.open(target, folder_flags))
        except OSError as exc:
            raise ScaffoldSecurityError("refusing to open the target directory") from exc
        for folder in parts[:-1]:
            try:
                handles.append(os.open(folder, folder_flags, dir_fd=handles[-1]))
            except FileNotFoundError:
                return True
            except OSError as exc:
                raise ScaffoldSecurityError(
                    "refusing to remove through a link or a file standing as a folder"
                ) from exc
        if _after_walk is not None:
            _after_walk()
        name, folder = parts[-1], handles[-1]
        if expected is None:
            try:
                os.stat(name, dir_fd=folder, follow_symlinks=False)
            except FileNotFoundError:
                return True
            except OSError:
                return False
            return False
        try:
            fd = os.open(name, read_flags, dir_fd=folder)
        except FileNotFoundError:
            return True
        except OSError as exc:
            raise ScaffoldSecurityError(not_regular) from exc
        data, opened = read_open_file(fd)
        if not matches(data, opened):
            return False
        try:
            now = os.stat(name, dir_fd=folder, follow_symlinks=False)
        except FileNotFoundError:
            return True
        if (now.st_dev, now.st_ino) != (opened.st_dev, opened.st_ino):
            return False
        try:
            os.unlink(name, dir_fd=folder)
        except OSError:
            pass
        try:
            os.stat(name, dir_fd=folder, follow_symlinks=False)
        except FileNotFoundError:
            pass
        except OSError:
            return False
        else:
            return False
        if durable:
            os.fsync(folder)
        if len(handles) > 1:
            try:
                os.rmdir(parts[-2], dir_fd=handles[-2])
            except OSError:
                pass
            else:
                if durable:
                    os.fsync(handles[-2])
        return True
    finally:
        for handle in handles:
            os.close(handle)
