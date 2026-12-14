# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Conversation path matching without filesystem access."""
import os

_NAME_ALNUM = frozenset(b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
_NAME_BEFORE_BLOCKED = _NAME_ALNUM | frozenset(b"._-~%/")
_NAME_AFTER_BLOCKED = _NAME_ALNUM | frozenset(b"_-")


def spellings(path):
    """Promises:
    - Return the byte spellings of a project path that a saved file may hold.
    """
    spellings = [path.encode("utf-8", "surrogatepass")]
    if os.name == "nt":                       # JSON text doubles each backslash
        doubled = path.replace("\\", "\\\\").encode("utf-8", "surrogatepass")
        if doubled != spellings[0]:
            spellings.append(doubled)
    return spellings


def names_project(window, spelling, at_start, at_end):
    """Promises:
    - Identify whole project names in a bounded byte window.

    Whether `spelling` occurs in `window` as a whole name.

    The byte before is not a letter, digit, `.`, `_`, `-`, `~`, `%` or `/`, but
    the `/` of a literal `file://` is allowed. The byte after is not a letter,
    digit, `_`, `-` or a byte of 0x80 or above; a `.` after counts as an end
    when the byte after it is not a letter, digit, `_` or `-`. A match is judged
    only when the 7 bytes before it and the 2 after it are in the window, or the
    window starts or ends the file; the overlap between windows makes that so.
    """
    size, length = len(spelling), len(window)
    position = window.find(spelling)
    while position >= 0:
        end = position + size
        if (position >= 7 or at_start) and (end + 2 <= length or at_end):
            before = window[position - 1] if position > 0 else None
            after = window[end] if end < length else None
            before_ok = (before is None or before not in _NAME_BEFORE_BLOCKED
                         or (before == 0x2F and position >= 7
                             and window[position - 7:position] == b"file://"))
            if after is None:
                after_ok = True
            elif after >= 0x80 or after in _NAME_AFTER_BLOCKED:
                after_ok = False
            elif after == 0x2E:
                following = window[end + 1] if end + 1 < length else None
                after_ok = following is None or following not in _NAME_AFTER_BLOCKED
            else:
                after_ok = True
            if before_ok and after_ok:
                return True
        position = window.find(spelling, position + 1)
    return False


def decide(counts, incomplete, declared_projects, lead_factor):
    """Promises:
    - Select a corroborated project or return the existing attribution reason.
    """
    if incomplete:
        return None, "antigravity_search_incomplete"
    if declared_projects:
        if len(declared_projects) == 1:
            declared, = declared_projects
            if declared in counts:
                return declared, None
        return None, "antigravity_stage_project_unverified"
    if not counts:
        return None, "antigravity_project_not_named"
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    next_count = ranked[1][1] if len(ranked) > 1 else 0
    if ranked[0][1] < lead_factor * next_count:
        return None, "antigravity_projects_ambiguous"
    return ranked[0][0], None
