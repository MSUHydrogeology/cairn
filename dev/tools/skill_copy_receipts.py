"""Receipt-owned copies of canonical skills for alternate harness paths.

The caller supplies its guarded regular-file read, contained-path check, and
fresh-sibling replacement writer. This module owns the receipt format,
exclusive creates, and the stable cross-process advisory lock shared by
installer, upgrader, and session-start.

Promises:
- Creates missing canonical copies exclusively and refreshes only unchanged
  copies named by the receipt; preserves unowned, edited, unsafe and retired
  paths, and writes the receipt only after successful copy writes.
- Serializes refreshes through one fixed, verified lock without replacing or
  deleting it; refuses an unreadable, redirected, or unbound lock.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import stat
from pathlib import Path, PurePosixPath
from typing import Callable, Iterator

_LOCK_REL = Path("dev") / ".cairn" / "skill-copy.lock"
_RECEIPT_REL = Path("dev") / ".cairn" / "skill-copy-receipt.json"
_LOCK_BINDING = b"cairn-skill-copy-lock/1\n"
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


def _read_lock_binding(fd: int) -> bytes:
    os.lseek(fd, 0, os.SEEK_SET)
    return os.read(fd, len(_LOCK_BINDING) + 1)


@contextlib.contextmanager
def _locked(root: Path, assert_path: Callable[[Path], None]) -> Iterator[None]:
    path = root / _LOCK_REL
    state_dir = path.parent
    _ordinary_directory(state_dir, root)
    parent_before = os.lstat(state_dir)
    if not parent_before.st_ino:
        raise SkillCopyError(_LOCK_REFUSAL)
    try:
        assert_path(path)
    except Exception as exc:
        raise SkillCopyError(_LOCK_REFUSAL) from exc
    flags = os.O_RDWR | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    created = False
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
            if os.write(fd, _LOCK_BINDING) != len(_LOCK_BINDING):
                raise SkillCopyError(_LOCK_REFUSAL)
            os.fsync(fd)
        else:
            if _read_lock_binding(fd) != _LOCK_BINDING:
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
        if _read_lock_binding(fd) != _LOCK_BINDING:
            raise SkillCopyError(_LOCK_REFUSAL)
        yield
    finally:
        os.close(fd)


def _load_receipt(
    path: Path, read_regular: Callable[[Path], bytes]
) -> tuple[dict[str, str], bytes | None]:
    try:
        raw = read_regular(path)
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
        if len(raw) > 1_000_000:
            raise ValueError("receipt exceeds size limit")
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicates)
    except (UnicodeError, ValueError) as exc:
        raise SkillCopyError(
            "skill-copy receipt refused: malformed; no copy or receipt updates were made"
        ) from exc
    if not isinstance(value, dict) or set(value) != {"schema", "files"}:
        raise SkillCopyError(
            "skill-copy receipt refused: malformed; no copy or receipt updates were made"
        )
    if value.get("schema") != "cairn-skill-copy/1" or not isinstance(value.get("files"), dict):
        raise SkillCopyError(
            "skill-copy receipt refused: malformed; no copy or receipt updates were made"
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
    read_regular: Callable[[Path], bytes],
) -> dict[str, bytes]:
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
                result[rel] = read_regular(source)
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


def reconcile_skill_copies(
    root: Path,
    canonical: Path,
    vendor_dir: Path,
    *,
    assert_path: Callable[[Path], None],
    read_regular: Callable[[Path], bytes],
    replace_regular: Callable[[Path, bytes], None],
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
    with _locked(root, assert_path):
        receipt_path = root / _RECEIPT_REL
        try:
            assert_path(receipt_path)
        except Exception as exc:
            raise SkillCopyError(
                "skill-copy receipt refused: redirected or unsafe; no copy or receipt updates were made"
            ) from exc
        old_receipt, old_receipt_raw = _load_receipt(receipt_path, read_regular)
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
                before = read_regular(destination)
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
                if read_regular(destination) != before:
                    messages.append(rel + ": copy changed during refresh; preserved")
                    continue
                replace_regular(destination, data)
                parent_after = os.lstat(destination.parent)
                assert_path(destination.parent)
                if (not _same_file_id(parent_before, parent_after)
                        or read_regular(destination) != data):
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
                        _create_exclusive(root, receipt_path, payload, assert_path)
                    else:
                        raise SkillCopyError(
                            "skill-copy receipt changed before publication"
                        )
                else:
                    assert_path(receipt_path)
                    if read_regular(receipt_path) != old_receipt_raw:
                        raise SkillCopyError(
                            "skill-copy receipt changed before publication"
                        )
                    replace_regular(receipt_path, payload)
                receipt_parent_after = os.lstat(receipt_path.parent)
                assert_path(receipt_path.parent)
                if (not _same_file_id(receipt_parent_before, receipt_parent_after)
                        or read_regular(receipt_path) != payload):
                    raise SkillCopyError("skill-copy receipt publication could not be verified")
            except Exception as exc:
                messages.append(
                    "receipt update failed; reconcile any copy whose bytes no longer match its canonical source"
                )
                raise SkillCopyError(
                    "skill-copy receipt could not be updated; reconcile any changed copy with its canonical source"
                ) from exc
    return messages or ["all receipted copies current"]
