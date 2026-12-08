# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Session kernel code, moved whole from ``session.py`` and being split out.

This file is the temporary home of everything the launcher ``session.py`` does
not keep. Each later step of the split plan moves one component out of it into
its own file, and the file is deleted when it is empty. Nothing here is new
code, apart from the two tool-folder readers, which take the answer from
``repo_root.tool_dir()`` through the package loader.

Promises:
- Keep every session command behaving as it did before the split.
- Find the tool folder only from what the package loader supplies.
"""

from __future__ import annotations

import locale
import os
import secrets
import stat
from pathlib import Path
from typing import List, Optional, Tuple


#: The compact projection's syntax.  A field value that contained one of these
#: raw could add a column or a row.  They are escaped by the same
#: encoder as everything else, so there is no second escaping rule to keep in
#: step.  (`\n`/`\r`/`\t` are already non-printable, hence redundant with clause
#: 1; naming them here makes the delimiter property assertable on its own.)
_BOARD_FIELD_DELIMITER = "|"

_BOARD_ROW_DELIMITER = "\n"


# --- the terminal encoder ----------------------------------------------------

_DISPLAY_SYNTAX_CHARS = frozenset(
    (_BOARD_FIELD_DELIMITER, _BOARD_ROW_DELIMITER, "\\", "\r", "\t"))


#: The board's serialization guard, **not** a detector policy.  Its population
#: covers the union represented by content scan's `_ZERO_WIDTH`, `_BIDI`,
#: `_LINE_SEPARATORS`, `_IGNORABLE_RANGES`, `_NONCHARACTER_RANGES`, `_TAG_RANGE`
#: and `_ASCII_GUARD` -- duplicated deliberately, because the board must not
#: import the *conditional* content scanner at runtime (it is not installed in
#: every adopter tree).  The duplication is admitted only with the **one-way**
#: drift guard in `tests/test_session_kernel.py`
#: (`TestDirectionalDriftGuard`): the board may escape
#: more than the scanner flags, and may never emit raw a code point the scanner
#: recognizes.  So a newly added printable invisible reddens that test until this
#: table follows it, and narrowing a detector cannot quietly weaken this output.
#:
#: **Numeric endpoints only -- no invisible source character is embedded raw.**
#: That is a contract clause, not a style preference: a table written with
#: literal members would make this file carry the very code points it exists to
#: escape (the same reason content scan holds its own ranges numerically).
#:
#: Rows mirror the scanner's own row identities rather than being merged into the
#: fewest possible spans, so a reader can check coverage row-against-row.
_DISPLAY_UNSAFE_RANGES: Tuple[Tuple[int, int], ...] = (
    (0x00AD, 0x00AD),      # SOFT HYPHEN -- also content scan's _ASCII_GUARD
    (0x034F, 0x034F),      # COMBINING GRAPHEME JOINER (Mn -- printable!)
    (0x061C, 0x061C),      # ARABIC LETTER MARK
    (0x115F, 0x1160),      # HANGUL CHOSEONG / JUNGSEONG FILLER (Lo -- printable!)
    (0x17B4, 0x17B5),      # KHMER VOWEL INHERENT AQ / AA
    (0x180B, 0x180F),      # MONGOLIAN free variation selectors + vowel separator
    (0x200B, 0x200F),      # ZWSP..RLM (zero-width set + LRM/RLM)
    (0x2028, 0x2029),      # LINE / PARAGRAPH SEPARATOR
    (0x202A, 0x202E),      # bidi embeddings / overrides
    (0x2060, 0x206F),      # WORD JOINER, invisible operators, isolates
    (0x3164, 0x3164),      # HANGUL FILLER (Lo -- printable!)
    (0xFDD0, 0xFDEF),      # noncharacters in Arabic Presentation Forms-A
    (0xFE00, 0xFE0F),      # VARIATION SELECTOR-1..16 (Mn -- printable!)
    (0xFEFF, 0xFEFF),      # ZERO WIDTH NO-BREAK SPACE / BOM
    (0xFFA0, 0xFFA0),      # HALFWIDTH HANGUL FILLER (Lo -- printable!)
    (0xFFF0, 0xFFF8),      # reserved
    (0xFFFE, 0xFFFF),      # plane-0 noncharacters
    (0x1BCA0, 0x1BCA3),    # SHORTHAND FORMAT letters
    (0x1D173, 0x1D17A),    # MUSICAL SYMBOL BEGIN BEAM..END PHRASE
    (0x1FFFE, 0x1FFFF), (0x2FFFE, 0x2FFFF), (0x3FFFE, 0x3FFFF),
    (0x4FFFE, 0x4FFFF), (0x5FFFE, 0x5FFFF), (0x6FFFE, 0x6FFFF),
    (0x7FFFE, 0x7FFFF), (0x8FFFE, 0x8FFFF), (0x9FFFE, 0x9FFFF),
    (0xAFFFE, 0xAFFFF), (0xBFFFE, 0xBFFFF), (0xCFFFE, 0xCFFFF),
    (0xDFFFE, 0xDFFFF),
    (0xE0000, 0xE0FFF),    # the Tag block (a shadow ASCII alphabet) + VS-17..256
    (0xEFFFE, 0xEFFFF), (0xFFFFE, 0xFFFFF), (0x10FFFE, 0x10FFFF),
)


#: Derived from the table, never written as a literal, so it cannot go stale:
#: every covered code point is at or above this, so the range walk below is
#: skipped for anything under it with an identical hit set.
_DISPLAY_UNSAFE_FLOOR = min(lo for lo, _hi in _DISPLAY_UNSAFE_RANGES)


def _display_unsafe_code_point(code_point: int) -> bool:
    """Is *code_point* in `_DISPLAY_UNSAFE_RANGES`?"""
    if code_point < _DISPLAY_UNSAFE_FLOOR:
        return False
    for low, high in _DISPLAY_UNSAFE_RANGES:
        if low <= code_point <= high:
            return True
    return False


def _escape_code_point(char: str) -> str:
    """One printable-ASCII code-point escape.  ANSI ESC never survives raw."""
    code_point = ord(char)
    if code_point < 0x100:
        return f"\\x{code_point:02x}"
    if code_point < 0x10000:
        return f"\\u{code_point:04x}"
    return f"\\U{code_point:08x}"


def encode_display(value: str) -> str:
    """The **one** terminal encoder.

    For each represented code point emit a printable ASCII code-point escape
    when any of these is true:

    1. ``str.isprintable()`` is false;
    2. the code point belongs to `_DISPLAY_UNSAFE_RANGES`; or
    3. it is a row delimiter, field delimiter, backslash, or other syntax
       character whose raw form could alter the compact representation.

    Clause 1 alone was the *rejected* design: the
    combining grapheme joiner, the Hangul fillers and the variation selectors are
    `Mn`/`Lo`, so ``isprintable()`` calls them printable while they are invisible
    on a terminal.  Clause 2 is what closes that residual, and it is why the
    range table exists at all rather than a category sweep.

    Filenames, lifecycle metadata, Git labels and optional intent fields all pass
    through here -- one encoder, so there is no second path with a weaker rule.
    Ordinary printable scientific text is untouched: ASCII space, precomposed
    accented letters, Greek and CJK all survive readable.
    """
    out: List[str] = []
    for char in value:
        if (not char.isprintable()
                or char in _DISPLAY_SYNTAX_CHARS
                or _display_unsafe_code_point(ord(char))):
            out.append(_escape_code_point(char))
        else:
            out.append(char)
    return "".join(out)


def encode_display_path(value) -> str:
    """Windows folders are separated by a backslash that the encoder would print as ``\\x5c``, which cannot be pasted back; on POSIX a backslash in a name stays escaped."""
    text = str(value)
    if os.sep == "\\":
        text = text.replace("\\", "/")
    return encode_display(text)


def _decode_child_output(value: bytes | str) -> str:
    """Decode a captured child stream like text-mode subprocess, without newline conversion."""
    if isinstance(value, str):
        return value
    return value.decode(locale.getpreferredencoding(False), errors="strict")


def _encode_child_output(value: str, *, terminate: bool = False) -> str:
    """Encode child text while reserving report line breaks to the parent."""
    value = value.replace("\r\n", "\n")
    framed = "\n".join(encode_display(part) for part in value.split("\n"))
    if terminate and framed and not framed.endswith("\n"):
        framed += "\n"
    return framed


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
        if folder.is_symlink():
            raise LifecycleError(
                _link_refusal(folder.relative_to(root).as_posix(), "folder"))
    if dst.is_symlink():
        raise LifecycleError(_link_refusal(rel.as_posix(), "file or folder"))
    try:
        (dst.parent.resolve() / dst.name).relative_to(root_real)
    except ValueError:
        raise LifecycleError(_OUTSIDE_REFUSAL + encode_display(rel.as_posix())) from None


def _write_replacing(dst: Path, data: bytes) -> None:
    """Put *data* at *dst* without ever opening *dst* itself for writing.

    The bytes go to a fresh sibling that is created exclusively, then one rename
    puts it in place.  ``O_EXCL`` fails on any existing name, links included, and
    a rename replaces a link instead of following it, so a link that appears
    after the caller's check is overwritten as a link, never written through.  A
    hard link is replaced the same way, which leaves the other name's bytes alone.
    The permission bits of a regular file being replaced are kept.
    """
    kept_mode = None
    try:
        before = os.lstat(dst)
        if stat.S_ISREG(before.st_mode):
            kept_mode = stat.S_IMODE(before.st_mode)
    except OSError:
        pass
    tmp = dst.with_name(".cairn-write-" + secrets.token_hex(8))
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _OPEN_NO_LINK, 0o666)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            if kept_mode is not None and hasattr(os, "fchmod"):
                # on the open descriptor, not by name: a name can be swapped for
                # a link, a descriptor cannot
                handle.flush()
                try:
                    os.fchmod(handle.fileno(), kept_mode)
                except OSError:
                    pass
        os.replace(tmp, dst)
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


def _ordinary_path_components(
    path: Path, root: Path, *, leaf: str, allow_missing: bool = False,
) -> Optional[os.stat_result]:
    """Verify path components with lstat only; never resolve through a redirect."""
    root = Path(os.path.abspath(root))
    path = Path(os.path.abspath(path))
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
        except OSError:
            raise LifecycleError(
                "path could not be verified: " + encode_display(name)
            ) from None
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

    # Check every component from the filesystem anchor through the project root.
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


def _read_regular_bytes(
    path: Path, limit: int | None = None, *, root: Path,
) -> bytes:
    """Read one regular project file through verified ordinary path components.

    The optional byte limit is enforced before opening, while reading the
    descriptor, and against the descriptor and path metadata after reading.
    Missing names keep ``FileNotFoundError`` semantics; redirects, special
    files, changed identities and oversized input raise ``OSError`` or a
    ``LifecycleError`` without returning bytes.
    """
    if limit is not None and (type(limit) is not int or limit < 0):
        raise OSError("invalid read limit")
    before = _ordinary_path_components(path, root, leaf="regular")
    if before is None:
        raise OSError("not a regular file")
    if limit is not None and before.st_size > limit:
        raise OSError("regular file exceeds read limit")
    flags = os.O_RDONLY | _OPEN_NO_LINK | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd, "rb") as handle:
        opened = os.fstat(handle.fileno())
        if (not stat.S_ISREG(opened.st_mode) or _redirect_or_reparse(opened)
                or _stat_key(opened) != _stat_key(before)):
            raise OSError("not the file that was checked")
        chunks: list[bytes] = []
        remaining = None if limit is None else limit + 1
        while remaining is None or remaining > 0:
            size = 65536 if remaining is None else min(65536, remaining)
            part = os.read(handle.fileno(), size)
            if not part:
                break
            chunks.append(part)
            if remaining is not None:
                remaining -= len(part)
        data = b"".join(chunks)
        after_fd = os.fstat(handle.fileno())
    after_path = _ordinary_path_components(path, root, leaf="regular")
    if (after_path is None or _stat_key(after_fd) != _stat_key(opened)
            or _stat_key(after_path) != _stat_key(opened)
            or len(data) != opened.st_size
            or (limit is not None and len(data) > limit)):
        raise OSError("regular file changed or exceeded read limit")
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
from .shared import LifecycleError  # noqa: E402
