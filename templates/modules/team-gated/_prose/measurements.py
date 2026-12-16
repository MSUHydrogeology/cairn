#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Fixed, contained operations for the installed count checker.

Promises:
- Measure a registered line count and reject a target that escapes the project root.
"""
from __future__ import annotations

import ast
import datetime
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

_FILE_LIMIT = 16 * 1024 * 1024
_REGISTRY_LIMIT = 1024 * 1024

#: A rev-range accepted by :func:`git_commits_in_range`.  Deliberately
#: narrow -- ref characters plus the ``..`` / ``...`` range operators
#: only, so a range can never carry a shell metacharacter or a path
#: traversal.  (git itself is invoked ``shell=False`` regardless; this is
#: defence in depth.)
_REV_RANGE_RE = re.compile(r'^[0-9A-Za-z._/~^-]+\.\.\.?[0-9A-Za-z._/~^-]+$')


@dataclass(frozen=True)
class Invariant:
    """A live count re-measured *today* and compared to the annotated
    number; a mismatch is drift.

    ``fn`` is a key into :data:`MEASURE_FNS` (the closed allowlist);
    ``root`` is a code-given directory (a project root or a sibling
    checkout) and ``target`` a root-relative path (or, for
    ``git_commits_in_range``, a rev-range).
    """

    root: Path
    fn: str
    target: str


@dataclass(frozen=True)
class Snapshot:
    """A measurement frozen *at a moment*, recorded as evidence and
    **never re-measured**. The count checker confirms the annotated
    number equals :attr:`value` and that the verified line carries the
    ISO :attr:`as_of` date -- re-running would erase the evidence the
    snapshot is."""

    value: int
    as_of: str  # ISO YYYY-MM-DD


def _resolve_within(root: Path, target: str) -> Path:
    """Resolve ``root/target`` and refuse a result that escapes ``root``.

    Both sides are fully resolved (symlinks followed), so a symlink or a
    ``..`` segment inside *target* that would leave the tree is caught
    (containment). The count checker reports an absent root as a visible
    skip before calling this function.

    Promises:
    - Returns a resolved target only when it remains under the resolved root.
    - Refuses any target that escapes the root.
    """
    root_real = root.resolve(strict=True)
    candidate = (root / target).resolve()
    if not candidate.is_relative_to(root_real):
        raise ValueError(
            f'measurement target {target!r} resolves to {candidate}, which '
            f'escapes its root {root_real} -- refusing (containment, IR3)'
        )
    return candidate


def count_lines(root: Path, target: str) -> int:
    """Number of newline-terminated lines in the contained ``target`` file.

    Promises:
    - Counts lines only in a file resolved within the supplied root.
    - Refuses an escaping target or a target that is not a file.
    """
    path = _resolve_within(root, target)
    if not path.is_file():
        raise FileNotFoundError(f'count_lines: not a file: {path}')
    source = _SESSION.read_regular_bytes(path, _FILE_LIMIT, root=root)
    return len(source.decode('utf-8', errors='replace').splitlines())


def count_files(root: Path, target: str) -> int:
    """Number of files (not directories) under the contained ``target``
    directory, excluding dot-entries (``.git`` and friends).  Bounded by
    the target subtree -- a registered target is a small dir.

    Promises:
    - Counts files beneath the resolved target directory and excludes every
      path with a dot-prefixed component.
    - Refuses an escaping descendant, incomplete walk or non-directory target.
    """
    path = _resolve_within(root, target)
    if not path.is_dir():
        raise NotADirectoryError(f'count_files: not a directory: {path}')
    root = root.resolve(strict=True)

    def fail(error):
        raise error

    total = 0
    for directory, dirs, files in os.walk(path, onerror=fail, followlinks=False):
        dirs[:] = [name for name in dirs if not name.startswith('.')]
        visible_files = [name for name in files if not name.startswith('.')]
        for name in dirs + visible_files:
            item = Path(directory) / name
            if not item.resolve(strict=True).is_relative_to(root):
                raise ValueError(f"child escapes root: {item}")
            if (item.is_symlink() and item.is_dir()) or item.is_junction():
                raise ValueError(f"directory link prevents complete inventory: {item}")
        total += len(visible_files)
    return total


def count_defs(root: Path, target: str) -> int:
    """Number of ``def`` / ``async def`` / ``class`` statements in the
    contained ``target`` Python file (every level, via :mod:`ast`).

    Promises:
    - Counts every function, async function and class definition at every
      nesting level in the contained target file.
    - Refuses an escaping target or a target that is not a file.
    """
    path = _resolve_within(root, target)
    if not path.is_file():
        raise FileNotFoundError(f'count_defs: not a file: {path}')
    source = _SESSION.read_regular_bytes(path, _FILE_LIMIT, root=root)
    tree = ast.parse(source.decode('utf-8', errors='replace'))
    return sum(
        1 for node in ast.walk(tree)
        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        )
    )


def git_commits_in_range(root: Path, target: str) -> int:
    """Number of commits in the rev-range ``target`` (e.g. ``A..B``) in
    the git repo at ``root``.  Runs ``git`` with a **fixed argument
    vector** (``shell=False``) and a validated range -- no shell, no
    document-supplied command.

    Promises:
    - Counts commits only for the accepted ref-range grammar in the exact Git
      worktree root, using fixed Git read forms without a shell.
    - Refuses unsupported Git, invalid ranges, and unavailable history.
    """
    if target.startswith("-") or not _REV_RANGE_RE.fullmatch(target):
        raise ValueError(
            f'git_commits_in_range: unsafe rev-range {target!r} -- expected '
            f'`<ref>..<ref>` / `<ref>...<ref>` ref characters only'
        )
    root_real = root.resolve(strict=True)
    version = _GIT_READ.read_version(str(root_real))
    match = re.match(rb"git version (\d+)\.(\d+)", version.stdout)
    if version.state != "completed" or version.returncode != 0 or not match or tuple(map(int, match.groups())) < (2, 45):
        raise RuntimeError("Git 2.45 or later required")
    top = _GIT_READ.run_git(str(root_real), ("rev-parse", "--show-toplevel"))
    if top.state != "completed" or top.returncode != 0 or Path(os.fsdecode(top.stdout.strip())).resolve() != root_real:
        raise RuntimeError("selected root is not Git worktree root")
    result = _GIT_READ.run_git(
        str(root_real), ("log", "--oneline", target, "--"))
    if result.state != "completed" or result.returncode != 0:
        raise RuntimeError("git_commits_in_range: Git history unavailable")
    return sum(1 for line in result.stdout.splitlines() if line.strip())


MEASURE_FNS = {
    "count_lines": count_lines,
    "count_files": count_files,
    "count_defs": count_defs,
    "git_commits_in_range": git_commits_in_range,
}


def measure(invariant: Invariant) -> int:
    """Measure one invariant using only the fixed ``MEASURE_FNS`` allowlist.

    Promises:
    - Dispatches the invariant to the named registered counter with its
      supplied root and target.
    - Does not execute a function name or command supplied by a document.
    """
    return MEASURE_FNS[invariant.fn](invariant.root, invariant.target)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate registry key")
        result[key] = value
    return result


def load_registry(*, root: Path | None = None) -> dict[str, Invariant | Snapshot]:
    """Load and validate the supplied project's registry, defaulting to this install.

    Promises:
    - Reads only the project-contained ``dev/.cairn/measurements.json`` and
      rejects duplicate keys, unknown fields, invalid values and escaping roots.
    - Returns only the closed ``Invariant`` and ``Snapshot`` entry types.
    """
    project = (_REPO_ROOT if root is None else root).resolve(strict=True)
    registry_path = (project / "dev/.cairn/measurements.json").resolve(strict=True)
    if not registry_path.is_relative_to(project):
        raise ValueError("registry escapes project")
    raw = _SESSION.read_regular_bytes(registry_path, _REGISTRY_LIMIT, root=project)
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    if not isinstance(data, dict):
        raise ValueError("registry must be an object")
    registry = {}
    for key, entry in data.items():
        if not re.fullmatch(r"[\w-]+", key) or not isinstance(entry, dict):
            raise ValueError("invalid registry entry")
        kind = entry.get("kind")
        if kind == "snapshot" and set(entry) == {"kind", "value", "as_of"}:
            value, date = entry["value"], entry["as_of"]
            if type(value) is not int or value < 0 or not isinstance(date, str):
                raise ValueError("invalid snapshot")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
                raise ValueError("invalid snapshot date")
            datetime.date.fromisoformat(date)
            registry[key] = Snapshot(value, date)
        elif kind == "invariant" and set(entry) in ({"kind", "fn", "target"}, {"kind", "fn", "target", "root"}):
            fn, target, relative_root = entry["fn"], entry["target"], entry.get("root", ".")
            if not all(isinstance(x, str) and x for x in (fn, target, relative_root)) or fn not in MEASURE_FNS:
                raise ValueError("invalid invariant")
            root_path = Path(relative_root)
            if root_path.anchor:
                raise ValueError("root must be project-relative")
            resolved = (project / root_path).resolve()
            if not resolved.is_relative_to(project):
                raise ValueError("root escapes project")
            if fn == "git_commits_in_range":
                if target.startswith("-") or not _REV_RANGE_RE.fullmatch(target):
                    raise ValueError("unsafe Git range")
            else:
                if Path(target).anchor:
                    raise ValueError("target must be root-relative")
                candidate = (resolved / target).resolve()
                if not candidate.is_relative_to(resolved):
                    raise ValueError("target escapes root")
            registry[key] = Invariant(resolved, fn, target)
        else:
            raise ValueError("invalid registry entry fields")
    return registry
