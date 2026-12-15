# SPDX-License-Identifier: MIT
"""``read_hook_index``: read a hook's index through a private snapshot of the
repository's index file.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
import tempfile

from . import (
    DEFAULT_TIMEOUT_SECONDS, GitReadError, HOOK_INDEX_LOCATOR_MAX_BYTES,
    HOOK_INDEX_MAX_BYTES, OUTPUT_MAX_BYTES, ReadResult, _HOOK_INDEX_READS, Snapshot,
)
from . import paths, reads, files


def _one_git_path(target: str, args: tuple[str, ...]) -> str:
    result = reads.run_git(target, args, output_limit=4096)
    if result.state != "completed" or result.returncode != 0:
        raise GitReadError("hook-index-repository-unavailable")
    try:
        value = result.stdout.decode("utf-8", "strict").strip()
    except UnicodeError:
        raise GitReadError("hook-index-repository-unavailable") from None
    if not value or not os.path.isabs(value) or "\n" in value or "\r" in value:
        raise GitReadError("hook-index-repository-unavailable")
    return os.path.normpath(value)


def _pointer_value(path: str) -> str:
    try:
        data, _identity, _chain = files.checked_bytes(path, 64 * 1024)
        value = data.decode("utf-8", "strict").strip()
    except (GitReadError, UnicodeError):
        raise GitReadError("hook-index-repository-unavailable") from None
    if not value or "\n" in value or "\r" in value:
        raise GitReadError("hook-index-repository-unavailable")
    return value


def _hook_repository(
    target: str,
) -> tuple[str, str, tuple[tuple[str, tuple[tuple[int, ...], ...]], ...]]:
    """Confirm the worktree/admin directory and retain their identities."""
    root = _one_git_path(target, ("rev-parse", "--show-toplevel"))
    admin = _one_git_path(target, ("rev-parse", "--absolute-git-dir"))
    git_entry = os.path.join(root, ".git")
    common_path = None
    try:
        admin_info = os.lstat(admin)
        if (not stat.S_ISDIR(admin_info.st_mode) or files.is_reparse(admin_info)
                or stat.S_ISLNK(admin_info.st_mode)):
            raise GitReadError("hook-index-repository-unavailable")
        entry = os.lstat(git_entry)
        if files.is_reparse(entry) or stat.S_ISLNK(entry.st_mode):
            raise GitReadError("hook-index-repository-unavailable")
        if stat.S_ISDIR(entry.st_mode):
            if (os.path.normcase(os.path.abspath(git_entry)) != os.path.normcase(admin)
                    or os.path.normcase(os.path.realpath(git_entry))
                    != os.path.normcase(os.path.realpath(admin))):
                raise GitReadError("hook-index-repository-unavailable")
        elif stat.S_ISREG(entry.st_mode):
            pointer = _pointer_value(git_entry)
            if not pointer.startswith("gitdir: "):
                raise GitReadError("hook-index-repository-unavailable")
            gitdir = pointer[len("gitdir: "):]
            if not os.path.isabs(gitdir):
                gitdir = os.path.join(root, gitdir)
            if os.path.normcase(os.path.realpath(gitdir)) != os.path.normcase(os.path.realpath(admin)):
                raise GitReadError("hook-index-repository-unavailable")
            common_file = os.path.join(admin, "commondir")
            try:
                common_info = os.lstat(common_file)
            except FileNotFoundError:
                common_info = None
            if common_info is not None:
                common_value = _pointer_value(common_file)
                common = common_value if os.path.isabs(common_value) else os.path.join(admin, common_value)
                common = os.path.normpath(common)
                common_info = os.lstat(common)
                if (not stat.S_ISDIR(common_info.st_mode) or files.is_reparse(common_info)
                        or stat.S_ISLNK(common_info.st_mode)):
                    raise GitReadError("hook-index-repository-unavailable")
                common_path = common
                backpointer = os.path.join(admin, "gitdir")
                back = _pointer_value(backpointer)
                back = back if os.path.isabs(back) else os.path.join(admin, back)
                if (os.path.normcase(os.path.realpath(back)) != os.path.normcase(os.path.realpath(git_entry))
                        or os.path.normcase(os.path.realpath(os.path.join(common, "worktrees", os.path.basename(admin))))
                        != os.path.normcase(os.path.realpath(admin))):
                    raise GitReadError("hook-index-repository-unavailable")
        else:
            raise GitReadError("hook-index-repository-unavailable")
        files.path_signature(root)
        files.path_signature(admin)
    except (OSError, GitReadError):
        raise GitReadError("hook-index-repository-unavailable") from None
    guards = [(root, files.path_signature(root)), (admin, files.path_signature(admin))]
    if stat.S_ISREG(entry.st_mode):
        guards.append((git_entry, files.path_signature(git_entry, leaf_regular=True)))
        if common_path is not None:
            guards.append((common_path, files.path_signature(common_path)))
        common_file = os.path.join(admin, "commondir")
        if os.path.lexists(common_file):
            guards.append((common_file, files.path_signature(common_file, leaf_regular=True)))
            guards.append((os.path.join(admin, "gitdir"),
                           files.path_signature(os.path.join(admin, "gitdir"), leaf_regular=True)))
    return root, admin, tuple(guards)


def _hook_guards_match(guards: tuple[tuple[str, tuple[tuple[int, ...], ...]], ...]) -> bool:
    try:
        return all(files.component_signatures_match(
            signature,
            files.path_signature(path, leaf_regular=not os.path.isdir(path)))
                   for path, signature in guards)
    except (OSError, GitReadError):
        return False


def _index_locator_bytes(
    locator: str, hook_cwd: str, admin: str,
) -> tuple[str, bytes, str, tuple[tuple[int, ...], ...]]:
    drive, tail = os.path.splitdrive(locator) if isinstance(locator, str) else ("", "")
    windows_bad = (os.name == "nt" and (
        locator.startswith(("\\\\", "//", "\\", "/"))
        and not (drive and os.path.isabs(locator))))
    windows_bad = windows_bad or (os.name == "nt" and (
        (drive and not re.fullmatch(r"[A-Za-z]:", drive)) or ":" in tail))
    if (not isinstance(locator, str) or not locator or "\0" in locator
            or len(locator.encode("utf-8", "surrogatepass")) > HOOK_INDEX_LOCATOR_MAX_BYTES
            or locator.startswith(("\\\\", "//")) or windows_bad):
        raise GitReadError("hook-index-locator-invalid")
    lexical = os.path.normpath(locator if os.path.isabs(locator)
                               else os.path.join(hook_cwd, locator))
    if os.path.normcase(os.path.dirname(lexical)) != os.path.normcase(admin):
        raise GitReadError("hook-index-locator-outside-admin")
    name = os.path.basename(lexical)
    if name not in {"index", "index.lock"} and not re.fullmatch(r"next-index-[1-9][0-9]*[.]lock", name):
        raise GitReadError("hook-index-locator-invalid")
    if os.path.normcase(os.path.dirname(os.path.realpath(lexical))) != os.path.normcase(os.path.realpath(admin)):
        raise GitReadError("hook-index-locator-outside-admin")
    data, _identity, chain = files.checked_bytes(lexical, HOOK_INDEX_MAX_BYTES)
    if (len(data) < 8 or data[:4] != b"DIRC"
            or int.from_bytes(data[4:8], "big") not in (2, 3, 4)):
        raise GitReadError("hook-index-format-invalid")
    return lexical, data, hashlib.sha256(data).hexdigest(), chain


def _hook_index_source_matches(
    path: str, expected_digest: str,
    expected_chain: tuple[tuple[int, ...], ...],
) -> bool:
    try:
        data, _identity, chain = files.checked_bytes(path, HOOK_INDEX_MAX_BYTES)
        return (hashlib.sha256(data).hexdigest() == expected_digest
                and files.component_signatures_match(expected_chain, chain))
    except (OSError, GitReadError):
        return False


def _materialize_hook_index(data: bytes, target: str,
                            exclusions: tuple[str, ...]) -> tuple[str, str, Snapshot]:
    parent_candidate = os.path.abspath(tempfile.gettempdir())
    parent = os.path.realpath(parent_candidate, strict=True)
    paths.assert_off_target(parent_candidate, parent, exclusions)
    files.lstat_chain(parent)
    parent_resolved = os.path.realpath(parent, strict=True)
    paths.assert_off_target(parent, parent_resolved, exclusions)
    try:
        directory = tempfile.mkdtemp(prefix="cairn-hook-index-", dir=parent_resolved)
        if os.name != "nt":
            os.chmod(directory, 0o700)
        files.lstat_chain(directory)
        resolved_dir = os.path.realpath(directory, strict=True)
        paths.assert_off_target(directory, resolved_dir, exclusions)
        path = os.path.join(directory, "index")
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(path, flags, 0o600)
        try:
            view = memoryview(data)
            while view:
                count = os.write(fd, view[:65536])
                if count <= 0:
                    raise GitReadError("hook-index-snapshot-write-failed")
                view = view[count:]
            os.fsync(fd)
        finally:
            os.close(fd)
        copied, identity, chain = files.checked_bytes(path, HOOK_INDEX_MAX_BYTES)
        digest = hashlib.sha256(copied).hexdigest()
        if copied != data or digest != hashlib.sha256(data).hexdigest():
            raise GitReadError("hook-index-snapshot-mismatch")
        info = os.lstat(path)
        snapshot = Snapshot(os.path.abspath(path), os.path.realpath(path, strict=True),
                             (identity[0], identity[1]), info.st_size,
                             info.st_mtime_ns, info.st_ctime_ns, info.st_mode, digest)
        paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
        return directory, path, snapshot
    except BaseException:
        try:
            if "path" in locals() and os.path.lexists(path):
                info = os.lstat(path)
                if stat.S_ISREG(info.st_mode) and not files.is_reparse(info):
                    os.unlink(path)
            if "directory" in locals() and os.path.isdir(directory):
                os.rmdir(directory)
        except OSError:
            pass
        raise


def hook_snapshot_matches(snapshot: Snapshot) -> bool:
    """Promises:
    - Report whether the private hook index and its directory still match.
    """
    try:
        parent = os.path.dirname(snapshot.lexical)
        files.lstat_chain(parent)
        parent_info = os.lstat(parent)
        if (not stat.S_ISDIR(parent_info.st_mode) or files.is_reparse(parent_info)
                or stat.S_ISLNK(parent_info.st_mode)
                or os.path.basename(snapshot.lexical) != "index"
                or (os.name != "nt" and parent_info.st_mode & 0o077)):
            return False
        data, identity, _chain = files.checked_bytes(snapshot.lexical, HOOK_INDEX_MAX_BYTES)
        info = os.lstat(snapshot.lexical)
        return (hashlib.sha256(data).hexdigest() == snapshot.digest
                and identity[:2] == snapshot.identity
                and info.st_size == snapshot.size
                and info.st_mtime_ns == snapshot.mtime_ns
                and info.st_ctime_ns == snapshot.ctime_ns
                and os.path.realpath(snapshot.lexical, strict=True) == snapshot.resolved)
    except (OSError, GitReadError):
        return False


def _cleanup_hook_index(directory: str, path: str) -> bool:
    try:
        if os.path.lexists(path):
            info = os.lstat(path)
            if (not stat.S_ISREG(info.st_mode) or files.is_reparse(info)
                    or stat.S_ISLNK(info.st_mode)):
                return False
            os.unlink(path)
        info = os.lstat(directory)
        if not stat.S_ISDIR(info.st_mode) or files.is_reparse(info) or stat.S_ISLNK(info.st_mode):
            return False
        os.rmdir(directory)
        return True
    except OSError:
        return False


def read_hook_index(target: str | os.PathLike[str], args: tuple[str, ...], *,
                    index_file: str | None = None) -> ReadResult:
    """Promises:
    - Run only an allowed hook index read. With an explicit index, read a private
      snapshot and report failure for an invalid locator, changed index or
      repository, or incomplete cleanup.
    """
    try:
        if not isinstance(args, tuple) or args not in _HOOK_INDEX_READS:
            raise GitReadError("unsupported-hook-index-read")
        target_path = files.absolute(target)
        if index_file is None:
            return reads.run_git(target_path, args)
        hook_cwd = os.path.abspath(os.getcwd())
        root, admin, guards = _hook_repository(target_path)
        locator, data, source_digest, source_chain = _index_locator_bytes(
            index_file, hook_cwd, admin)
        exclusions = paths.worktree_exclusions(target_path)
        if not _hook_guards_match(guards):
            raise GitReadError("hook-index-repository-changed")
        directory, snapshot_path, snapshot = _materialize_hook_index(
            data, target_path, exclusions)
        try:
            if (not hook_snapshot_matches(snapshot)
                    or not _hook_index_source_matches(locator, source_digest, source_chain)
                    or not _hook_guards_match(guards)):
                result = ReadResult("failed", None, b"",
                                    "hook-index-snapshot-changed")
            else:
                executable = paths.select_git(target_path)
                if executable is None:
                    result = ReadResult("absent", None, b"", "git-not-found")
                else:
                    result = reads.run_once(
                        executable, target_path, args,
                        timeout=DEFAULT_TIMEOUT_SECONDS,
                        output_limit=OUTPUT_MAX_BYTES,
                        hook_index_snapshot=snapshot,
                    )
                    if (not hook_snapshot_matches(snapshot)
                            or not _hook_index_source_matches(locator, source_digest, source_chain)
                            or not _hook_guards_match(guards)):
                        result = ReadResult("failed", result.returncode, b"",
                                            "hook-index-source-changed")
        except BaseException:
            if not _cleanup_hook_index(directory, snapshot_path):
                raise GitReadError("hook-index-cleanup-incomplete") from None
            raise
        if not _cleanup_hook_index(directory, snapshot_path):
            return ReadResult("failed", None, b"", "hook-index-cleanup-incomplete")
        return result
    except GitReadError as exc:
        return ReadResult("failed", None, b"", str(exc))
    except (OSError, ValueError, TypeError):
        return ReadResult("failed", None, b"", "hook-index-input-invalid")
