# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Which proposals and plans are in flight, and whether their statuses are real.

Reads each open artifact's ``Status`` line, checks it against the published
status words for its kind (``AGENTS.md > Lifecycle and records``) and builds the
advisory ``session-start`` prints. ``board.py`` loads ``_STATUS_VOCABULARY``
and ``_STATUS_WORD_RE`` from here through ``session.py``. Moved whole from
``session.py``; nothing here changes what a command does.

Promises:
- Report an artifact's status line, or say it has none.
- Name an unknown or retired status in the advisory instead of failing.
- Cut a long list of problem names at a fixed limit.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple


_LINE_ENDING_RE = re.compile(r"\r\n?|\n")


def _split_lines(text: str) -> List[str]:
    """Split on markdown line endings with ``str.splitlines`` tail semantics."""
    if not text:
        return []
    lines = _LINE_ENDING_RE.split(text)
    if lines[-1] == "":
        lines.pop()
    return lines


def _status_of(path: Path) -> str:
    """Best-effort read of a proposal/plan ``**Status**:`` line for the survey."""
    try:
        for line in _split_lines(path.read_text(encoding="utf-8"))[:40]:
            stripped = line.strip()
            low = stripped.lower()
            if low.startswith("**status**:") or low.startswith("status:"):
                value = stripped.split(":", 1)[1].strip().strip("*").strip()
                return value or "(unspecified)"
    except (OSError, UnicodeError):
        pass
    return "(no status line)"


#: The published status words, by artifact kind (AGENTS.md > Lifecycle and records;
#: docs/methodology/lifecycle.md for proposals, docs/methodology/plans.md for plans and change
#: notes). The board loads this table from here rather than keeping its own.
_STATUS_VOCABULARY = {
    "proposal": ("awaiting-review", "revising", "awaiting-decision",
                 "accepted", "rejected", "superseded"),
    "plan": ("awaiting-plan-review", "revising-plan", "ready-to-implement",
             "implementing", "awaiting-code-review", "revising-code",
             "ready-to-archive", "archived"),
}


#: Old words that stay readable on archived records and are named "retired"
#: on an active one. `proposed`, `reviewed` and `revised` are the three the
#: lifecycle doctrine names (docs/methodology/lifecycle.md, the paragraph on the
#: earlier flat tokens). `open`, `executing` and `review` were the plan states
#: retired with them (commit 3defdb78, "retire the legacy status vocabulary").
_RETIRED_STATUSES = ("proposed", "reviewed", "revised",
                     "open", "executing", "review")


#: The word a status line opens with, before any note (`awaiting-decision --
#: ...`, `implementing (round 2)`). Underscores, digits and hyphens stay inside
#: the word, so `awaiting-decision2` and `awaiting-decision-x` are different
#: words from `awaiting-decision`. The word must end at the end of the text, a
#: space or tab, or ASCII punctuation: a non-ASCII or invisible character
#: right after it (`awaiting-decision` plus a zero-width space) makes the word
#: something else rather than being silently dropped.
_STATUS_WORD_RE = re.compile(
    r"^`?(?P<word>[A-Za-z][A-Za-z0-9_-]*)(?=\Z|[ \t]|[!-,./:-@\[-^`{-~])")


#: Most names one advisory line spells out; the rest are counted.
_ADVISORY_NAME_LIMIT = 10


def _status_problem(kind: str, status: str) -> str:
    """`""` if `status` opens with an allowed word for `kind` ("proposal" or
    "plan"), else `"retired"` or `"unknown"`. A blank status, or this survey's
    own placeholder for a line it could not read, has nothing to judge. Bold or
    italic asterisks around the value are not part of the word (the board hands
    over its raw header value; session-start has already stripped them)."""
    text = status.strip().strip("*").strip()
    if not text or text in ("(unspecified)", "(no status line)"):
        return ""
    match = _STATUS_WORD_RE.match(text)
    word = match.group("word") if match else ""
    if word in _STATUS_VOCABULARY[kind]:
        return ""
    return "retired" if word in _RETIRED_STATUSES else "unknown"


def _status_advisory(items: List[Tuple[str, str, str]], encode) -> str:
    """One advisory line naming active artifacts whose status is outside the
    vocabulary, or `""` when there are none. `items` is `(name, kind, status)`;
    `encode` renders an untrusted value inert for the terminal, and the caller
    adds its own line prefix. This only warns: every artifact stays listed. The
    line spells out the first ten and counts the rest."""
    found = []
    total = 0
    for name, kind, status in items:
        problem = _status_problem(kind, status)
        if problem:
            total += 1
            if len(found) < _ADVISORY_NAME_LIMIT:
                found.append(
                    f"{encode(name)} ({encode(status.split()[0])}: {problem})")
    if not total:
        return ""
    noun = "artifact carries" if total == 1 else "artifacts carry"
    listing = ", ".join(found)
    if total > len(found):
        listing += f", and {total - len(found)} more"
    return (f"advisory -- {total} active {noun} a status outside the "
            f"vocabulary: {listing}. The allowed statuses are in "
            f"AGENTS.md > Lifecycle and records.")


def _in_flight_items(root: Path) -> List[Tuple[str, str, str]]:
    """`(kind, file name, status)` for each open proposal and plan under
    `root`, `kind` being `"proposal"` or `"plan"`. The one walk behind the
    in-flight list and the status advisory, so they cannot disagree about which
    files count."""
    items: List[Tuple[str, str, str]] = []
    for kind in ("proposal", "plan"):
        base = root / "dev" / f"{kind}s"
        if not base.is_dir():
            continue
        for path in sorted(base.glob("*.md")):
            if not path.name.startswith("_") and path.name.lower() != "readme.md":
                items.append((kind, path.name, _status_of(path)))
    return items


def _in_flight_status_advisory(root: Path) -> str:
    """The advisory line for the open proposals and plans under `root`."""
    return _status_advisory(
        [(f"{kind}s/{name}", kind, status)
         for kind, name, status in _in_flight_items(root)], _safe_field)


def _in_flight(root: Path) -> List[str]:
    """List open proposals/plans (live `dev/` files, excluding archives).

    These are the live multi-agent threads the session-start move surfaces and
    the reflection-only goodnight notes as open work.
    """
    return [f"{kind}s/{_safe_field(name)} -- {_safe_field(status)}"
            for kind, name, status in _in_flight_items(root)]


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .shared import _safe_field  # noqa: E402
