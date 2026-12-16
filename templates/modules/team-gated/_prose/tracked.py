# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Tracked Markdown discovery shared by the prose checks."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def repo_root() -> Path:
    """Return the installed tool’s Git top level when available, or the current
    working directory.

    Promises:
    - Return the installed tool’s Git top level when available, or the current
      working directory.
    """
    try:
        result = _GIT_READ.run_git(
            str(_TOOL_DIR), ("rev-parse", "--show-toplevel"))
        if result.state == "completed" and result.returncode == 0:
            value = os.fsdecode(result.stdout).strip()
            if value:
                return Path(value)
    except (RuntimeError, OSError):
        pass
    try:
        return Path.cwd()
    except OSError:
        return Path.cwd()


def tracked_index_paths(root: Path) -> list[str]:
    """Return the sorted unique tracked paths. Refuse failed, truncated or malformed
    Git index output.

    Promises:
    - Return the sorted unique tracked paths. Refuse failed, truncated or malformed
      Git index output.
    """
    result = _GIT_READ.run_git(
        str(root), ("ls-files", "-z", "--cached", "--stage"))
    if result.state != "completed" or result.returncode != 0:
        raise RuntimeError("tracked Markdown discovery failed")
    if result.stdout and not result.stdout.endswith(b"\0"):
        raise RuntimeError("tracked Markdown discovery was incomplete")
    paths = set()
    for record in result.stdout.split(b"\0")[:-1]:
        metadata, separator, path = record.partition(b"\t")
        fields = metadata.split()
        if (not separator or len(fields) != 3
                or len(fields[0]) != 6
                or any(byte not in b"01234567" for byte in fields[0])
                or len(fields[1]) not in (40, 64)
                or any(byte not in b"0123456789abcdefABCDEF" for byte in fields[1])
                or fields[2] not in (b"0", b"1", b"2", b"3") or not path):
            raise RuntimeError("tracked Markdown discovery was malformed")
        paths.add(os.fsdecode(path))
    return sorted(paths)


def tracked_markdown(root: Path) -> list[Path]:
    """Tracked ``*.md`` paths that exist on disk.

    ``git ls-files`` still lists a file whose deletion is not yet committed
    (and a tracked symlink whose target is gone); reading either raises, so
    both are dropped and counted.  The note on stderr names no tool on
    purpose: the quality checker calls this same function, so a tool-name prefix
    here would sometimes name the wrong tool.

    Promises:
    - Return existing tracked Markdown paths and report how many indexed Markdown
      paths are absent.
    """
    # -z: NUL-separated, unquoted names.  Without it git prints a name with
    # non-ASCII characters quoted with octal escapes, which never resolves.
    listed = [root / name for name in tracked_index_paths(root)
              if name.endswith(".md")]
    present = [path for path in listed if path.is_file()]
    skipped = len(listed) - len(present)
    if skipped:
        print(f'skipped {skipped} tracked Markdown file(s) not present on '
              f'disk', file=sys.stderr)
    return sorted(present, key=lambda path: path.as_posix())
