# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Find overlapping documents and Python definitions without references."""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from .report import Finding
from .source import read_bytes, repo_root as delivery_root


_SHINGLE_SIZE = 5
_JACCARD_THRESHOLD = 0.75
_R1_SCAN_ROOTS = ("install/dimensions", "install/on-ramp", "docs")
_R6_SCAN_ROOTS = ("install", "dev/release", "dev/tools/_quality_check", "tests", "templates/modules")


def _word_shingles(text: str, size: int) -> set[tuple[str, ...]]:
    """Return the set of N-word shingles in *text*.

    Lower-cases + word-tokenizes; punctuation is discarded.  A
    document shorter than *size* words yields an empty set (it
    cannot meaningfully overlap on a per-shingle basis).
    """
    words = re.findall(r"[\w']+", text.lower())
    if len(words) < size:
        return set()
    return {tuple(words[i:i + size]) for i in range(len(words) - size + 1)}


def _jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def _run_r1_redundancy(repo_root: Path) -> list[Finding]:
    """Report document pairs whose word sequences substantially overlap."""
    findings: list[Finding] = []
    files: list[tuple[str, set]] = []
    for root in _R1_SCAN_ROOTS:
        d = repo_root / root
        if not d.is_dir():
            continue
        for path in sorted(d.rglob("*.md")):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            shingles = _word_shingles(text, _SHINGLE_SIZE)
            if shingles:
                files.append((path.relative_to(repo_root).as_posix(), shingles))
    for i, (a_rel, a_sh) in enumerate(files):
        for b_rel, b_sh in files[i + 1:]:
            j = _jaccard(a_sh, b_sh)
            if j >= _JACCARD_THRESHOLD:
                findings.append(Finding(
                    "redundancy", "info", a_rel, 0,
                    f"R1 overlap with {b_rel}: Jaccard={j:.2f} "
                    f"(shingle={_SHINGLE_SIZE}, threshold>={_JACCARD_THRESHOLD:.2f})",
                ))
    return findings


def _collect_py_defs_and_refs(
    path: Path,
) -> tuple[list[tuple[str, int]], set[str]]:
    """Return ``([(name, lineno), ...], referenced_names)`` for one
    .py file.  Defs are top-level function / class definitions; refs
    are every ``ast.Name`` / ``ast.Attribute`` *target* name and every
    ``from X import Y`` imported symbol name seen anywhere in the file
    (including its own body, so a recursive helper counts as
    referenced).
    """
    try:
        src = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=str(path))
    except (OSError, SyntaxError):
        return [], set()
    defs: list[tuple[str, int]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs.append((node.name, node.lineno))
    refs: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            refs.add(node.id)
        elif isinstance(node, ast.Attribute):
            refs.add(node.attr)
        elif isinstance(node, ast.ImportFrom):
            # `from X import Y` binds Y as a reference to the def named
            # Y in module X.  The alias nodes are neither Name nor
            # Attribute, so without this branch a def whose only
            # in-corpus reference is a package-facade re-export reads
            # as dead.  `alias.name` only, not `alias.asname`: the def
            # being matched is named `alias.name`, and the local
            # rebinding is already an ast.Name at every use site.
            for alias in node.names:
                refs.add(alias.name)
    return defs, refs


def _run_r6_redundancy(repo_root: Path) -> list[Finding]:
    """Find definitions with no visible caller in the combined sources."""
    source = delivery_root()
    path = source / "dev/release/quality_check_exceptions.json"
    exceptions = json.loads(read_bytes(path, source).decode("utf-8"))
    if not isinstance(exceptions, dict) or not all(
        name.isidentifier() and isinstance(reason, str) and reason.strip()
        for name, reason in exceptions.items()
    ):
        raise ValueError(f"{path.name} must map names to reasons")
    files: list[Path] = [repo_root / "dev/tools/quality_check.py"]
    for root in _R6_SCAN_ROOTS:
        d = repo_root / root
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*.py")):
            rel = p.relative_to(repo_root).as_posix()
            if rel.startswith("tests/") and (p.parent != repo_root / "tests"
                    or p.name.startswith(("test_", "_", "conftest"))):
                continue
            files.append(p)
    all_defs: list[tuple[Path, str, int]] = []
    all_refs: set[str] = set()
    for path in files:
        defs, refs = _collect_py_defs_and_refs(path)
        for name, lineno in defs:
            all_defs.append((path, name, lineno))
        all_refs |= refs
    findings: list[Finding] = []
    for path, name, lineno in all_defs:
        if name in all_refs or name in exceptions:
            continue
        # Dunder methods on a class are referenced implicitly; skip.
        if name.startswith("__") and name.endswith("__"):
            continue
        if name.startswith("Test") or name.startswith("test_"):
            continue
        # Private helpers can be referenced in tests we don't scan
        # here; surface as info, not fail, so this stays informative
        # rather than hostile to common patterns.
        sev = "info" if name.startswith("_") else "fail"
        findings.append(Finding(
            "redundancy", sev,
            path.relative_to(repo_root).as_posix(), lineno,
            f"R6 def `{name}` is never referenced in the scanned "
            f"corpus. Check for calls by name before removing it.",
        ))
    return findings


def run_redundancy(repo_root: Path) -> list[Finding]:
    """Promises:
    - Report overlapping documents and unreferenced Python definitions in
      the supplied root, honoring the delivery's callback exceptions.
    """
    return _run_r1_redundancy(repo_root) + _run_r6_redundancy(repo_root)
