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
from typing import List, Tuple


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
