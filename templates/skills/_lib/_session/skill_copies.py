# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Receipt-owned copies of the canonical skills at the alternate harness path.

``session-start`` refreshes the copies through ``_heal_skills_fanout``; the
installer and the upgrader reach the same ``reconcile_skill_copies`` through the
loaded package, so there is one copy of the receipt and lock code. The caller
supplies its guarded regular-file read, contained-path check, and fresh-sibling
replacement writer. This file owns the receipt format, exclusive creates, and
the stable cross-process advisory lock shared by installer, upgrader, and
session-start. The vendor-target table reader sits here too. Moved whole from
``session.py`` and from the former ``skill_copy_receipts.py``.

Promises:
- Creates missing canonical copies exclusively and refreshes only unchanged
  copies named by the receipt; preserves unowned, edited, unsafe and retired
  paths, and writes the receipt only after successful copy writes.
- Serializes refreshes through one fixed, verified lock without replacing or
  deleting it; refuses an unreadable, redirected, or unbound lock.
- Refuses Git-tracked state paths and receipts bound to another lock identity
  or project root; no Git metadata remains supported.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import secrets
import stat
from pathlib import Path, PurePosixPath
from typing import Callable, Iterator, List, Optional, Tuple


_LOCK_REL = Path("dev") / ".cairn" / "skill-copy.lock"
_RECEIPT_REL = Path("dev") / ".cairn" / "skill-copy-receipt.json"
_LOCK_BINDING_PREFIX = b"cairn-skill-copy-lock/1:"
_LOCK_BINDING_RE = re.compile(rb"^cairn-skill-copy-lock/1:([0-9a-f]{64})\n$")
_LOCK_BINDING_MAX_BYTES = len(_LOCK_BINDING_PREFIX) + 64 + 1
_RECEIPT_MAX_BYTES = 1_000_000
_LOCK_REFUSAL = (
    "skill-copy lock refused: redirected, unreadable, or unbound; "
    "no copy or receipt updates were made"
)
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


class SkillCopyError(RuntimeError):
    """A lock, receipt, or path refused safe copy reconciliation."""


def _safe_rel(value: object) -> str | None:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        return None
    path = PurePosixPath(value)
    if path.is_absolute() or path.as_posix() != value:
        return None
    parts = path.parts
    if len(parts) < 2 or any(
        part in ("", ".", "..") or not _NAME_RE.fullmatch(part)
        or part.rstrip(".").casefold() == ".git"
        for part in parts
    ):
        return None
    return value


def _ordinary_directory(path: Path, root: Path) -> None:
    try:
        rel = path.relative_to(root)
    except ValueError as exc:
        raise SkillCopyError("path is outside the project") from exc
    current = root
    try:
        root_mode = os.lstat(root).st_mode
    except OSError as exc:
        raise SkillCopyError("project root is unavailable") from exc
    if not stat.S_ISDIR(root_mode) or _redirected(os.lstat(root)):
        raise SkillCopyError("project root is not an ordinary directory")
    for part in rel.parts:
        current = current / part
        try:
            mode = os.lstat(current).st_mode
        except FileNotFoundError:
            raise SkillCopyError("required state directory is missing") from None
        except OSError as exc:
            raise SkillCopyError("state path could not be inspected") from exc
        if not stat.S_ISDIR(mode) or _redirected(os.lstat(current)):
            raise SkillCopyError("state path is not an ordinary directory")


def _same_file_id(left: os.stat_result, right: os.stat_result) -> bool:
    if not left.st_ino or not right.st_ino:
        return False
    return (left.st_dev, left.st_ino) == (right.st_dev, right.st_ino)


def _redirected(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    return bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        and getattr(info, "st_reparse_tag", 0) in (0xA000000C, 0xA0000003)
    )


def _read_lock_binding(fd: int) -> bytes | None:
    os.lseek(fd, 0, os.SEEK_SET)
    raw = os.read(fd, _LOCK_BINDING_MAX_BYTES + 1)
    return raw if _LOCK_BINDING_RE.fullmatch(raw) else None


def _normalized_root(root: Path) -> str:
    return os.path.normcase(os.path.realpath(root))


def _verify_untracked_state(
    root: Path,
    git_read: Callable[[tuple[str, ...]], object] | None,
) -> None:
    """Refuse when either machine-local state path is tracked or uncertain."""
    marker_found = False
    current = root
    while True:
        marker = current / ".git"
        try:
            marker_info = os.lstat(marker)
        except FileNotFoundError:
            pass
        except OSError as exc:
            raise SkillCopyError(
                "skill-copy tracked-state check refused: Git metadata could not be inspected"
            ) from exc
        else:
            marker_found = True
            if (_redirected(marker_info)
                    or not (stat.S_ISDIR(marker_info.st_mode)
                            or stat.S_ISREG(marker_info.st_mode))):
                raise SkillCopyError(
                    "skill-copy tracked-state check refused: Git metadata is redirected or irregular"
                )
        if current.parent == current:
            break
        current = current.parent
    if not marker_found:
        return
    if git_read is None:
        raise SkillCopyError(
            "skill-copy tracked-state check refused: Git read is unavailable"
        )
    args = (
        "ls-files", "-z", "--",
        _LOCK_REL.as_posix(), _RECEIPT_REL.as_posix(),
    )
    try:
        result = git_read(args)
        state = getattr(result, "state", None)
        returncode = getattr(result, "returncode", None)
        stdout = getattr(result, "stdout", None)
        if state != "completed" or returncode != 0 or not isinstance(stdout, bytes):
            raise ValueError("incomplete Git read")
        if stdout and not stdout.endswith(b"\0"):
            raise ValueError("malformed Git path list")
        paths = set(stdout.split(b"\0")) - {b""}
        expected = {
            _LOCK_REL.as_posix().encode("ascii"),
            _RECEIPT_REL.as_posix().encode("ascii"),
        }
        if not paths.issubset(expected):
            raise ValueError("unexpected Git path result")
        if paths:
            raise SkillCopyError(
                "skill-copy tracked-state check refused: lock or receipt is tracked; no copy or receipt updates were made"
            )
    except SkillCopyError:
        raise
    except Exception as exc:
        raise SkillCopyError(
            "skill-copy tracked-state check refused: Git read was uncertain; no copy or receipt updates were made"
        ) from exc


@contextlib.contextmanager
def _locked(root: Path, assert_path: Callable[[Path], None]) -> Iterator[dict[str, object]]:
    path = root / _LOCK_REL
    state_dir = path.parent
    try:
        _ordinary_directory(state_dir, root)
        parent_before = os.lstat(state_dir)
        if not parent_before.st_ino:
            raise SkillCopyError(_LOCK_REFUSAL)
        assert_path(path)
    except Exception as exc:
        raise SkillCopyError(_LOCK_REFUSAL) from exc
    flags = os.O_RDWR | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    created = False
    new_binding = _LOCK_BINDING_PREFIX + secrets.token_hex(32).encode("ascii") + b"\n"
    try:
        fd = os.open(path, flags | os.O_CREAT | os.O_EXCL, 0o600)
        created = True
    except FileExistsError:
        try:
            fd = os.open(path, flags | getattr(os, "O_NONBLOCK", 0))
        except OSError as exc:
            raise SkillCopyError(_LOCK_REFUSAL) from exc
    try:
        before = os.lstat(path)
        opened = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or _redirected(before)
                or not stat.S_ISREG(opened.st_mode)
                or not _same_file_id(before, opened)):
            raise SkillCopyError(_LOCK_REFUSAL)
        if created:
            _ordinary_directory(state_dir, root)
            assert_path(path)
            parent_after = os.lstat(state_dir)
            expected = os.path.join(os.path.realpath(state_dir), path.name)
            if (_redirected(before) or not _same_file_id(parent_before, parent_after)
                    or not opened.st_ino
                    or os.path.normcase(os.path.realpath(path)) != os.path.normcase(expected)):
                raise SkillCopyError(_LOCK_REFUSAL)
            if os.write(fd, new_binding) != len(new_binding):
                raise SkillCopyError(_LOCK_REFUSAL)
            os.fsync(fd)
        else:
            locked_bytes = _read_lock_binding(fd)
            if locked_bytes is None:
                raise SkillCopyError(_LOCK_REFUSAL)
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        _ordinary_directory(state_dir, root)
        assert_path(path)
        current = os.lstat(path)
        opened = os.fstat(fd)
        if (_redirected(current) or not _same_file_id(current, opened)
                or not stat.S_ISREG(current.st_mode)):
            raise SkillCopyError(_LOCK_REFUSAL)
        locked_bytes = _read_lock_binding(fd)
        match = _LOCK_BINDING_RE.fullmatch(locked_bytes or b"")
        if match is None or (created and locked_bytes != new_binding):
            raise SkillCopyError(_LOCK_REFUSAL)
        yield {
            "device": int(opened.st_dev),
            "inode": int(opened.st_ino),
            "nonce": match.group(1).decode("ascii"),
            "root": _normalized_root(root),
        }
    finally:
        os.close(fd)


def _load_receipt(
    path: Path,
    read_regular: Callable[[Path, int | None], bytes],
    expected_binding: dict[str, object],
) -> tuple[dict[str, str], bytes | None]:
    try:
        raw = read_regular(path, _RECEIPT_MAX_BYTES + 1)
    except FileNotFoundError:
        return {}, None
    except Exception as exc:
        raise SkillCopyError(
            "skill-copy receipt refused: unreadable or redirected; no copy or receipt updates were made"
        ) from exc
    def no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate receipt key")
            result[key] = value
        return result

    try:
        if len(raw) > _RECEIPT_MAX_BYTES:
            raise ValueError("receipt exceeds size limit")
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicates)
    except (UnicodeError, ValueError) as exc:
        raise SkillCopyError(
            "skill-copy receipt refused: malformed; no copy or receipt updates were made"
        ) from exc
    if not isinstance(value, dict) or set(value) != {"schema", "files", "binding"}:
        raise SkillCopyError(
            "skill-copy receipt refused: malformed; no copy or receipt updates were made"
        )
    if value.get("schema") != "cairn-skill-copy/1" or not isinstance(value.get("files"), dict):
        raise SkillCopyError(
            "skill-copy receipt refused: malformed; no copy or receipt updates were made"
        )
    binding = value.get("binding")
    if (not isinstance(binding, dict)
            or set(binding) != {"device", "inode", "nonce", "root"}
            or type(binding.get("device")) is not int
            or type(binding.get("inode")) is not int
            or not isinstance(binding.get("nonce"), str)
            or not isinstance(binding.get("root"), str)
            or binding != expected_binding):
        raise SkillCopyError(
            "skill-copy receipt refused: binding mismatch; no copy or receipt updates were made"
        )
    files: dict[str, str] = {}
    for rel, digest in value["files"].items():
        if _safe_rel(rel) is None or not isinstance(digest, str) or not _DIGEST_RE.fullmatch(digest):
            raise SkillCopyError(
                "skill-copy receipt refused: malformed; no copy or receipt updates were made"
            )
        files[rel] = digest
    return files, raw


def _source_files(
    root: Path,
    canonical: Path,
    assert_path: Callable[[Path], None],
    read_regular: Callable[[Path, int | None], bytes],
) -> dict[str, bytes]:
    _ordinary_directory(canonical, root)
    assert_path(canonical)
    try:
        canonical_info = os.lstat(canonical)
    except OSError as exc:
        raise SkillCopyError("canonical skills source is unavailable") from exc
    if not stat.S_ISDIR(canonical_info.st_mode) or _redirected(canonical_info):
        raise SkillCopyError("canonical skills source is not an ordinary directory")
    result: dict[str, bytes] = {}
    def walk_error(error: OSError) -> None:
        raise SkillCopyError("canonical skills source could not be enumerated") from error

    assert_path(canonical)
    for current, dirs, files in os.walk(canonical, followlinks=False, onerror=walk_error):
        folder = Path(current)
        assert_path(folder)
        for name in list(dirs):
            child = folder / name
            try:
                child_info = os.lstat(child)
            except Exception as exc:
                raise SkillCopyError("canonical skills source changed during reading") from exc
            if not stat.S_ISDIR(child_info.st_mode) or _redirected(child_info):
                raise SkillCopyError("canonical skills source contains a redirected folder")
            assert_path(child)
        for name in files:
            source = folder / name
            rel = source.relative_to(canonical).as_posix()
            if _safe_rel(rel) is None:
                raise SkillCopyError("canonical skills source contains an unsafe name")
            try:
                source_info = os.lstat(source)
                if not stat.S_ISREG(source_info.st_mode) or _redirected(source_info):
                    raise OSError("not a regular file")
                assert_path(source)
                result[rel] = read_regular(source, None)
            except Exception as exc:
                raise SkillCopyError("canonical skills source contains a redirected file") from exc
    return result


def _ensure_parents(
    path: Path,
    root: Path,
    assert_path: Callable[[Path], None],
) -> None:
    rel = path.parent.relative_to(root)
    current = root
    for part in rel.parts:
        current = current / part
        try:
            mode = os.lstat(current).st_mode
        except FileNotFoundError:
            assert_path(current)
            current.mkdir()
            mode = os.lstat(current).st_mode
        except OSError as exc:
            raise SkillCopyError("copy parent could not be inspected") from exc
        current_info = os.lstat(current)
        if not stat.S_ISDIR(current_info.st_mode) or _redirected(current_info):
            raise SkillCopyError("copy parent is not an ordinary directory")
        assert_path(current)


def _create_exclusive(
    root: Path,
    path: Path,
    data: bytes,
    assert_path: Callable[[Path], None],
) -> None:
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise SkillCopyError("copy destination is outside the project") from exc
    parent = path.parent
    assert_path(parent)
    parent_before = os.lstat(parent)
    if (not stat.S_ISDIR(parent_before.st_mode) or _redirected(parent_before)
            or not parent_before.st_ino):
        raise SkillCopyError("copy parent identity is unavailable")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "wb") as stream:
        opened = os.fstat(stream.fileno())
        named = os.lstat(path)
        parent_after = os.lstat(parent)
        assert_path(parent)
        assert_path(path)
        expected = os.path.join(os.path.realpath(root), *path.relative_to(root).parts)
        if (not stat.S_ISREG(opened.st_mode) or not _same_file_id(opened, named)
                or _redirected(named) or not _same_file_id(parent_before, parent_after)
                or os.path.normcase(os.path.realpath(path)) != os.path.normcase(expected)):
            raise SkillCopyError("new copy path changed before its contents were written")
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
        named_after = os.lstat(path)
        parent_final = os.lstat(parent)
        assert_path(parent)
        if (not _same_file_id(opened, named_after)
                or _redirected(named_after)
                or not _same_file_id(parent_after, parent_final)
                or os.path.normcase(os.path.realpath(path)) != os.path.normcase(expected)):
            raise SkillCopyError("new copy path changed while its contents were written")


def _publish_initial_receipt(
    root: Path,
    path: Path,
    payload: bytes,
    assert_path: Callable[[Path], None],
) -> None:
    """Publish a missing receipt atomically without replacing a raced-in name."""
    parent = path.parent
    _ordinary_directory(parent, root)
    parent_before = os.lstat(parent)
    if not parent_before.st_ino:
        raise SkillCopyError("skill-copy receipt parent identity is unavailable")
    temp = parent / (".skill-copy-receipt." + secrets.token_hex(16) + ".tmp")
    expected_temp = os.path.join(os.path.realpath(root), *temp.relative_to(root).parts)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    assert_path(temp)
    assert_path(path)
    fd = os.open(temp, flags, 0o600)
    opened: os.stat_result | None = None
    try:
        with os.fdopen(fd, "wb") as stream:
            opened = os.fstat(stream.fileno())
            named = os.lstat(temp)
            parent_after = os.lstat(parent)
            assert_path(parent)
            assert_path(temp)
            assert_path(path)
            try:
                os.lstat(path)
            except FileNotFoundError:
                pass
            else:
                raise SkillCopyError("skill-copy receipt already exists")
            if (not stat.S_ISREG(opened.st_mode) or _redirected(named)
                    or not _same_file_id(opened, named)
                    or not _same_file_id(parent_before, parent_after)
                    or os.path.normcase(os.path.realpath(temp))
                    != os.path.normcase(expected_temp)):
                raise SkillCopyError("skill-copy receipt sibling changed before write")
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
            named_after = os.lstat(temp)
            parent_final = os.lstat(parent)
            assert_path(parent)
            assert_path(temp)
            if (_redirected(named_after) or not _same_file_id(opened, named_after)
                    or not _same_file_id(parent_after, parent_final)
                    or os.path.normcase(os.path.realpath(temp))
                    != os.path.normcase(expected_temp)):
                raise SkillCopyError("skill-copy receipt sibling changed during write")
        assert_path(parent)
        assert_path(temp)
        assert_path(path)
        temp_before_publish = os.lstat(temp)
        parent_before_publish = os.lstat(parent)
        if (opened is None or not _same_file_id(opened, temp_before_publish)
                or _redirected(temp_before_publish)
                or not _same_file_id(parent_final, parent_before_publish)
                or os.path.normcase(os.path.realpath(temp))
                != os.path.normcase(expected_temp)):
            raise SkillCopyError("skill-copy receipt sibling changed before publication")
        try:
            os.lstat(path)
        except FileNotFoundError:
            pass
        else:
            raise SkillCopyError("skill-copy receipt already exists")
        if os.name == "nt":
            # Windows rename is non-replacing; an existing destination fails.
            os.rename(temp, path)
        else:
            # POSIX link creates the destination only if absent.
            os.link(temp, path, follow_symlinks=False)
        final_info = os.lstat(path)
        parent_published = os.lstat(parent)
        assert_path(parent)
        assert_path(path)
        if (_redirected(final_info) or not _same_file_id(opened, final_info)
                or not _same_file_id(parent_final, parent_published)):
            raise SkillCopyError("skill-copy receipt publication could not be verified")
        if os.name != "nt":
            cleanup_info = os.lstat(temp)
            if _same_file_id(opened, cleanup_info) and stat.S_ISREG(cleanup_info.st_mode):
                os.unlink(temp)
            else:
                raise SkillCopyError("skill-copy receipt sibling changed during cleanup")
    except BaseException:
        try:
            temp_info = os.lstat(temp)
            if (opened is not None and stat.S_ISREG(temp_info.st_mode)
                    and _same_file_id(opened, temp_info)):
                os.unlink(temp)
        except OSError:
            pass
        raise


def reconcile_skill_copies(
    root: Path,
    canonical: Path,
    vendor_dir: Path,
    *,
    assert_path: Callable[[Path], None],
    read_regular: Callable[[Path, int | None], bytes],
    replace_regular: Callable[[Path, bytes], None],
    git_read: Callable[[tuple[str, ...]], object] | None,
) -> list[str]:
    """Create or refresh only copies owned by the digest receipt.

    A missing destination is created exclusively. An existing path is
    refreshable only when its digest matches the receipt. The receipt changes
    after all copy writes succeed; partial writes remain unowned and are kept
    on a later run.
    """
    if vendor_dir != root / ".claude" / "skills":
        raise SkillCopyError("only the known .claude/skills path may be refreshed")
    try:
        parent_mode = os.lstat(vendor_dir.parent).st_mode
    except FileNotFoundError:
        return [".claude/skills parent is absent or redirected; no copy attempted"]
    except OSError as exc:
        raise SkillCopyError("vendor skills parent could not be inspected") from exc
    if not stat.S_ISDIR(parent_mode) or _redirected(os.lstat(vendor_dir.parent)):
        return [".claude/skills parent is absent or redirected; no copy attempted"]
    assert_path(vendor_dir.parent)
    try:
        vendor_mode = os.lstat(vendor_dir).st_mode
    except FileNotFoundError:
        vendor_mode = None
    except OSError as exc:
        raise SkillCopyError("vendor skills path could not be inspected") from exc
    if vendor_mode is not None and _redirected(os.lstat(vendor_dir)):
        return [".claude/skills is an unowned redirect; preserved for its owner"]
    if vendor_mode is not None and not stat.S_ISDIR(vendor_mode):
        return [".claude/skills is not an ordinary directory; preserved"]
    assert_path(vendor_dir)

    messages: list[str] = []
    _verify_untracked_state(root, git_read)
    with _locked(root, assert_path) as binding:
        _verify_untracked_state(root, git_read)
        receipt_path = root / _RECEIPT_REL
        try:
            assert_path(receipt_path)
        except Exception as exc:
            raise SkillCopyError(
                "skill-copy receipt refused: redirected or unsafe; no copy or receipt updates were made"
            ) from exc
        old_receipt, old_receipt_raw = _load_receipt(
            receipt_path, read_regular, binding
        )
        sources = _source_files(root, canonical, assert_path, read_regular)
        next_receipt = dict(old_receipt)
        write_failed = False
        for rel, data in sorted(sources.items()):
            digest = hashlib.sha256(data).hexdigest()
            destination = vendor_dir.joinpath(*PurePosixPath(rel).parts)
            try:
                mode = os.lstat(destination).st_mode
            except FileNotFoundError:
                try:
                    _ensure_parents(destination, root, assert_path)
                    assert_path(destination)
                    _create_exclusive(root, destination, data, assert_path)
                    next_receipt[rel] = digest
                    messages.append(rel + ": copied")
                except Exception as exc:
                    write_failed = True
                    messages.append(rel + ": unresolved after copy failure")
                continue
            except Exception:
                messages.append(rel + ": existing path could not be read; preserved")
                continue
            try:
                _ordinary_directory(destination.parent, root)
            except Exception:
                messages.append(rel + ": redirected or unsafe parent preserved")
                continue
            if not stat.S_ISREG(mode):
                messages.append(rel + ": non-regular path preserved")
                continue
            try:
                assert_path(destination)
            except Exception:
                messages.append(rel + ": unsafe existing path preserved")
                continue
            recorded = old_receipt.get(rel)
            if recorded is None:
                messages.append(rel + ": unrecorded copy preserved")
                continue
            try:
                before = read_regular(destination, None)
            except Exception:
                messages.append(rel + ": unreadable copy preserved")
                continue
            if hashlib.sha256(before).hexdigest() != recorded:
                messages.append(rel + ": locally changed copy preserved")
                continue
            if before == data:
                next_receipt[rel] = digest
                continue
            try:
                parent_before = os.lstat(destination.parent)
                assert_path(destination.parent)
                assert_path(destination)
                if read_regular(destination, None) != before:
                    messages.append(rel + ": copy changed during refresh; preserved")
                    continue
                replace_regular(destination, data)
                parent_after = os.lstat(destination.parent)
                assert_path(destination.parent)
                if (not _same_file_id(parent_before, parent_after)
                        or read_regular(destination, None) != data):
                    write_failed = True
                    messages.append(rel + ": refreshed copy could not be verified")
                    continue
                next_receipt[rel] = digest
                messages.append(rel + ": refreshed")
            except Exception:
                write_failed = True
                messages.append(rel + ": unresolved after refresh failure")
        for rel in sorted(set(old_receipt) - set(sources)):
            messages.append(rel + ": retired copy left in place")
        if write_failed:
            messages.append("receipt unchanged; reconcile any partially written copy with its canonical source")
            return messages
        if next_receipt != old_receipt:
            receipt = {
                "schema": "cairn-skill-copy/1",
                "binding": binding,
                "files": dict(sorted(next_receipt.items())),
            }
            payload = (json.dumps(receipt, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")
            try:
                receipt_parent_before = os.lstat(receipt_path.parent)
                assert_path(receipt_path.parent)
                if old_receipt_raw is None:
                    try:
                        os.lstat(receipt_path)
                    except FileNotFoundError:
                        _publish_initial_receipt(root, receipt_path, payload, assert_path)
                    else:
                        raise SkillCopyError(
                            "skill-copy receipt changed before publication"
                        )
                else:
                    assert_path(receipt_path)
                    if read_regular(receipt_path, _RECEIPT_MAX_BYTES + 1) != old_receipt_raw:
                        raise SkillCopyError(
                            "skill-copy receipt changed before publication"
                        )
                    replace_regular(receipt_path, payload)
                receipt_parent_after = os.lstat(receipt_path.parent)
                assert_path(receipt_path.parent)
                if (not _same_file_id(receipt_parent_before, receipt_parent_after)
                        or read_regular(receipt_path, _RECEIPT_MAX_BYTES + 1) != payload):
                    raise SkillCopyError("skill-copy receipt publication could not be verified")
            except Exception as exc:
                messages.append(
                    "receipt update failed; reconcile any copy whose bytes no longer match its canonical source"
                )
                raise SkillCopyError(
                    "skill-copy receipt could not be updated; reconcile any changed copy with its canonical source"
                ) from exc
    return messages or ["all receipted copies current"]


#: The canonical lifecycle-skills source (read directly by alias-tier
#: harnesses and copied under receipt ownership to ``.claude/skills``).
_AGENTS_SKILLS_DIR = (".agents", "skills")


#: The installed vendor table the copy refresh reads at runtime (the
#: single source of which harness paths are eligible) -- propagated to adopters
#: alongside the canonical skills, so the routine never needs a sibling Cairn
#: checkout to know its targets.  A vendor refresh is a row edit there.
_VENDOR_TARGETS_REL = (".agents", "skills", "_data", "vendor_targets.yml")


_VENDOR_TARGETS_MAX_BYTES = 256 * 1024


def _load_vendor_targets(
    root: Path, read_regular: Callable[[Path, int | None], bytes],
) -> List[dict]:
    """Read the installed vendor fan-out table.  JSON-encoded (valid YAML 1.2)
    so it parses stdlib-only, like the lockfile.  Absent / unreadable / wrong
    shape -> ``[]`` (the self-heal simply does nothing -- it never crashes the
    orientation gather)."""
    path = root.joinpath(*_VENDOR_TARGETS_REL)
    try:
        raw = read_regular(path, _VENDOR_TARGETS_MAX_BYTES)
    except FileNotFoundError:
        return []
    except LifecycleError:
        raise
    except OSError:
        _warn("vendor skill table could not be verified; copy refresh skipped")
        return []
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        _warn("vendor skill table could not be verified; copy refresh skipped")
        return []
    targets = data.get("targets") if isinstance(data, dict) else None
    return [r for r in targets if isinstance(r, dict)] if isinstance(targets, list) else []


#: One folder name in a harness read-path.  Narrow on purpose: the text becomes a
#: path and a line in ``.gitignore``, and the project chooses it, so nothing with
#: meaning to a shell, a glob, a comment or a negation, and no newline, gets in.
_VENDOR_PART_RE = re.compile(r"[A-Za-z0-9._-]+")


def _vendor_path_parts(path: str) -> Optional[Tuple[str, ...]]:
    """The folder names of *path* if it is a safe harness read-path, else ``None``.

    Safe means: relative; at least two names, because the read-path sits inside a
    harness folder and the "is that harness in use?" test looks at that folder;
    the last name is ``skills`` -- a row names a harness's folder of skills, and a
    row that named anything else (the user's ``.venv/bin/python`` link, their
    ``dev/reflections`` link) would have it replaced by a link or, in copy mode,
    filled with the project's files; every name matches `_VENDOR_PART_RE` and is
    not ``.`` or ``..``; and the path does not enter ``.git`` or the
    machine-local state folder.  Copy mode puts every canonical file under the
    row's folder, so a row that named ``.git`` would replace ``.git/config`` and
    one that named ``dev/.cairn`` would write the interpreter binding -- places
    the project's own files must not fill.  Names are compared
    case-insensitively and without trailing dots, because some filesystems treat
    ``.GIT`` and ``.git.`` as ``.git``.
    """
    if not isinstance(path, str) or not path:
        return None
    parts = tuple(path.rstrip("/").split("/"))
    if len(parts) < 2 or parts[-1] != "skills":
        return None
    for part in parts:
        if part in ("", ".", "..") or not _VENDOR_PART_RE.fullmatch(part):
            return None
    shown = tuple(part.rstrip(".").casefold() for part in parts)
    if ".git" in shown or shown[:len(_CAIRN_STATE_DIR)] == _CAIRN_STATE_DIR:
        return None
    return parts


def _heal_skills_fanout(root: Path) -> List[Tuple[str, str, str]]:
    """Refresh receipt-owned copies at the configured alternate skill path.

    The canonical ``.agents/skills/`` tree remains the editable source. The
    old symlink row is recognized only at ``claude-code/.claude/skills`` for
    compatibility; an existing link is preserved and reported because no
    receipt proves Cairn owns it. Session-start never edits ``.gitignore``.
    """
    def read_regular(candidate: Path, limit: int | None = None) -> bytes:
        return _read_regular_bytes(candidate, limit, root=root)

    def assert_copy_path(candidate: Path) -> None:
        _ordinary_path_components(
            candidate, root, leaf="any", allow_missing=True,
        )

    def git_read(args: tuple[str, ...]):
        return _load_git_read_helper().run_git(str(root), args)

    canonical = root / ".agents" / "skills"
    try:
        source_info = _ordinary_path_components(
            canonical, root, leaf="directory", allow_missing=True,
        )
    except FileNotFoundError:
        return []
    if source_info is None:
        return []
    results: List[Tuple[str, str, str]] = []
    for row in _load_vendor_targets(root, read_regular):
        name = str(row.get("target", "?"))
        tier = row.get("tier")
        path = row.get("path")
        if tier not in ("copy", "symlink"):
            continue
        if name != "claude-code" or path != ".claude/skills":
            _warn("skills copy refresh skipped an unknown or unsafe vendor row")
            results.append((name, "copy", "unresolved vendor row"))
            continue
        destination = root / ".claude" / "skills"
        try:
            parent_info = _ordinary_path_components(
                destination.parent, root, leaf="directory", allow_missing=True,
            )
        except FileNotFoundError:
            continue
        except LifecycleError as exc:
            _warn("skills copy refresh refused: " + encode_display(str(exc)))
            results.append((name, "copy", "unresolved parent"))
            continue
        if parent_info is None:
            # The parent folder is missing: a project that never used this
            # agent has no such folder, so skip quietly. Redirects and
            # non-directories raise LifecycleError above instead.
            continue
        try:
            messages = reconcile_skill_copies(
                root,
                canonical,
                destination,
                assert_path=assert_copy_path,
                read_regular=read_regular,
                replace_regular=_write_replacing,
                git_read=git_read,
            )
        except Exception as exc:
            _warn(
                "skills copy refresh refused: "
                + encode_display(str(exc))
                + "; resolve the reported path issue and run session-start again"
            )
            results.append((name, "copy", "incomplete; retry after resolving path issue"))
            continue
        if not messages:
            messages = ["all receipted copies current"]
        results.extend((name, "copy", message) for message in messages)
    return results


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .contained import (  # noqa: E402
    _ordinary_path_components,
    _read_regular_bytes,
    _write_replacing,
)
from .encoder import encode_display  # noqa: E402
from .shared import (  # noqa: E402
    LifecycleError,
    _CAIRN_STATE_DIR,
    _load_git_read_helper,
    _warn,
)
