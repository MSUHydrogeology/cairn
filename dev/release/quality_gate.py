#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Check Cairn's public text for neutrality and its sources for redundancy.

Run both checks with no arguments. Use --sub to select one, --root to
check another tree, and --report for tab-separated output. The review
record lives in dev/measurement/consolidation-review.md.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import runpy
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = runpy.run_path(str(_HERE.parent / "tools" / "tool_startup.py"))["repo_root"]()
_EXCEPTIONS = _HERE / "quality_gate_exceptions.json"


@dataclass
class Finding:
    """One result from a static check.

    Promises:
    - Identify the check, severity, source location, and message.
    """

    sub_gate: str       # "neutrality" | "redundancy"
    severity: str       # "fail" | "info"
    file: str           # repo-relative path; "" for sub-gate-level findings
    line: int           # 1-based; 0 if N/A
    message: str


@dataclass
class GateReport:
    """Results of the requested checks.

    Promises:
    - Keep the findings from all selected checks together.
    """

    findings: list[Finding] = field(default_factory=list)

    def add(self, *fs: Finding) -> None:
        """Promises:
        - Append the supplied findings in order.
        """
        self.findings.extend(fs)

    @property
    def failed(self) -> bool:
        """Promises:
        - Return true if any finding failed a check.
        """
        return any(f.severity == "fail" for f in self.findings)

    def by_sub(self) -> dict[str, list[Finding]]:
        """Promises:
        - Group findings by check, preserving order within each group.
        """
        out: dict[str, list[Finding]] = defaultdict(list)
        for f in self.findings:
            out[f.sub_gate].append(f)
        return dict(out)


# ===========================================================================
# Neutrality
# ===========================================================================

_VENDOR_DENYLIST: frozenset[str] = frozenset({
    "Claude", "Codex",
    "Anthropic", "OpenAI", "Google", "DeepMind", "Microsoft",
    "Gemini", "GPT", "Llama", "LLaMA",
    "Antigravity", "Cursor",
    "Copilot", "Windsurf", "Cline", "OpenCode",
})
_PROJECT_DENYLIST: frozenset[str] = frozenset({
    "modflow_tools", "LHM",
})
_ALL_NEUTRALITY_TOKENS = _VENDOR_DENYLIST | _PROJECT_DENYLIST

_VENDOR_OK_BEGIN_RE = re.compile(
    r"<!--\s*vendor-ok-begin:\s*(?P<reason>.+?)\s*-->"
)
_VENDOR_OK_END_RE = re.compile(r"<!--\s*vendor-ok-end\s*-->")
_VENDOR_OK_LINE_RE = re.compile(
    r"<!--\s*vendor-ok:\s*(?P<reason>.*?)\s*-->"
)
_CASE_STUDY_RE = re.compile(r"<!--\s*case-study\s*-->")
_ANY_DIRECTIVE_RE = re.compile(
    r"<!--\s*(?:vendor-ok|vendor-ok-begin|vendor-ok-end|case-study)"
)


def _is_directive_only_line(line: str) -> bool:
    """True when *line* consists of only an HTML comment (after
    leading/trailing whitespace).  A directive-only line on the line
    above a token is what exempts that token (the line-exemption
    rule).  A directive appearing inside prose is NOT directive-only
    and does not exempt anything by itself.
    """
    stripped = line.strip()
    return stripped.startswith("<!--") and stripped.endswith("-->")


def _scan_neutrality_file(
    path: Path, repo_root: Path,
) -> list[Finding]:
    """Return the neutrality findings for one file.

    Templates path: applies the directive-forbidden rule and scans every
    line for vendor / project tokens, comment lines included; no
    exemption applies there.
    Outside templates: scans for unsanctioned vendor / project
    tokens, with line / block / file exemption directives applied.
    """
    rel = path.relative_to(repo_root).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.split("\n")
    findings: list[Finding] = []

    # Rule: ANY exemption directive inside cairn/templates/ fails the
    # gate (those files ship to adopters and would propagate leaks).
    # AFTER the directive check, continue scanning for vendor / project
    # tokens -- since exemption directives are forbidden in templates,
    # any vendor token there is itself a fail (there's no honest way to
    # exempt it).  Returning early after the directive check would
    # silently let a token leak through unexamined.
    if rel.startswith("templates/"):
        for lineno, line in enumerate(lines, start=1):
            if _ANY_DIRECTIVE_RE.search(line) and _is_directive_only_line(line):
                findings.append(Finding(
                    "neutrality", "fail", rel, lineno,
                    "exemption directive forbidden inside cairn/templates/ "
                    "(templates ship to adopters; a leak would propagate)",
                ))
            # Scan the line for vendor / project tokens -- no exemption
            # path applies in templates, so any token is a fail.  A
            # comment-only line is scanned too: a directive there already
            # fails above, and a name in it would still ship.
            for token in sorted(_ALL_NEUTRALITY_TOKENS):
                if re.search(rf"\b{re.escape(token)}\b", line):
                    findings.append(Finding(
                        "neutrality", "fail", rel, lineno,
                        f"unsanctioned vendor/project token `{token}` in "
                        f"cairn/templates/ (no exemption path; templates "
                        f"must stay clean by construction)",
                    ))
        return findings

    if rel.startswith("docs/case-studies/"):
        return [Finding("neutrality", "info", rel, 1, "case-study directory exemption")]

    # Rule: <!-- case-study --> outside cairn/docs/case-studies/ fails
    # (cannot silence prose elsewhere via a misplaced marker).
    # A case-study mention inside prose (backticks / mid-sentence) is
    # documentation of the syntax, not a live marker -- require the
    # whole line to be a directive-only HTML comment.
    for lineno, line in enumerate(lines, start=1):
        if _CASE_STUDY_RE.search(line) and _is_directive_only_line(line):
            findings.append(Finding(
                "neutrality", "fail", rel, lineno,
                "case-study marker outside cairn/docs/case-studies/ "
                "(cannot exempt non-case-study files)",
            ))

    # Block-exemption + line-exemption + denylist scan.
    #
    # Block markers (vendor-ok-begin / vendor-ok-end) require the line
    # to be a directive-only HTML comment.  A vendor-ok-begin shown
    # mid-prose (inside backticks in a how-to doc) is documentation of
    # the syntax, not a live marker -- consistent with the
    # "shown-in-prose-not-parsed" rule the existing prose claims checker
    # directive surfaces apply.
    block_active = False
    block_reason = ""
    block_open_line = 0
    for lineno, line in enumerate(lines, start=1):
        directive_only = _is_directive_only_line(line)
        # Block-begin / block-end management (handle same-line edge
        # case too, though unusual: vendor-ok-begin and
        # vendor-ok-end on the same line collapse to a zero-width
        # block, exempting only that single line).
        m_begin = _VENDOR_OK_BEGIN_RE.search(line) if directive_only else None
        m_end = _VENDOR_OK_END_RE.search(line) if directive_only else None
        if m_begin and m_end:
            reason = m_begin.group("reason").strip()
            if not reason:
                findings.append(Finding(
                    "neutrality", "fail", rel, lineno,
                    "vendor-ok-begin: empty rationale (rationale required)",
                ))
            findings.append(Finding(
                "neutrality", "info", rel, lineno,
                f'vendor-ok (inline block) "{reason}"',
            ))
            continue
        if m_begin:
            reason = m_begin.group("reason").strip()
            if not reason:
                findings.append(Finding(
                    "neutrality", "fail", rel, lineno,
                    "vendor-ok-begin: empty rationale (rationale required)",
                ))
            block_active = True
            block_reason = reason
            block_open_line = lineno
            findings.append(Finding(
                "neutrality", "info", rel, lineno,
                f'vendor-ok-begin "{reason}"',
            ))
            continue
        if m_end:
            if not block_active:
                findings.append(Finding(
                    "neutrality", "fail", rel, lineno,
                    "vendor-ok-end without matching vendor-ok-begin",
                ))
            else:
                block_active = False
                block_reason = ""
            continue

        # Line-exemption: vendor-ok: REASON.  Applies if the
        # directive is on THIS line, OR on the line above AS A
        # DIRECTIVE-ONLY LINE (so a vendor-ok in mid-prose does NOT
        # silently exempt the next line of prose).
        line_exempt_reason: str | None = None
        m_line = _VENDOR_OK_LINE_RE.search(line)
        if m_line and not _VENDOR_OK_BEGIN_RE.search(line):
            reason = m_line.group("reason").strip()
            if not reason:
                findings.append(Finding(
                    "neutrality", "fail", rel, lineno,
                    "vendor-ok: empty rationale (rationale required)",
                ))
            line_exempt_reason = reason or "<empty>"
        if line_exempt_reason is None and lineno >= 2:
            prev = lines[lineno - 2]
            if (
                _VENDOR_OK_LINE_RE.search(prev)
                and not _VENDOR_OK_BEGIN_RE.search(prev)
                and _is_directive_only_line(prev)
            ):
                m_prev = _VENDOR_OK_LINE_RE.search(prev)
                # The above-line directive applies to THIS line.
                line_exempt_reason = (
                    m_prev.group("reason").strip() or "<empty>"
                ) if m_prev else None

        # Token scan.
        for token in sorted(_ALL_NEUTRALITY_TOKENS):
            # Skip directive-bearing comments to avoid double-flagging.
            # (A line that IS a directive doesn't carry prose tokens.)
            if _is_directive_only_line(line):
                continue
            if not re.search(rf"\b{re.escape(token)}\b", line):
                continue
            if block_active:
                findings.append(Finding(
                    "neutrality", "info", rel, lineno,
                    f'token `{token}` in vendor-ok-block "{block_reason}"',
                ))
            elif line_exempt_reason is not None:
                findings.append(Finding(
                    "neutrality", "info", rel, lineno,
                    f'token `{token}` exempted "{line_exempt_reason}"',
                ))
            else:
                findings.append(Finding(
                    "neutrality", "fail", rel, lineno,
                    f"unsanctioned vendor/project token `{token}`",
                ))

    if block_active:
        findings.append(Finding(
            "neutrality", "fail", rel, block_open_line,
            "orphan vendor-ok-begin without matching vendor-ok-end "
            f'(rationale "{block_reason}")',
        ))

    return findings


#: Per-root file-suffix scope for the neutrality lint.  Markdown
#: prose and config templates carry vendor / project tokens that
#: would be real leaks; code legitimately names the reference
#: deployment in test fixtures, docstrings, and comments and is NOT
#: scanned.  ``templates/`` is the exception: every file of a listed
#: type under ``templates/`` (including .py reference scripts, and
#: .json and .txt files) is scanned for vendor / project tokens,
#: comment lines included, and for the directive-forbidden rule, since
#: those files ship to adopter trees and a leak would propagate.
_NEUTRALITY_FILE_SUFFIXES: dict[str, tuple[str, ...]] = {
    "docs": (".md",),
    "examples": (".md", ".yml", ".yaml"),
    "install": (".md",),
    "templates": (".md", ".yml", ".yaml", ".py", ".m", ".R", ".jl", ".js", ".java",
                  ".c", ".h", ".f90", ".toml", ".json", ".txt", ""),
}


def _walk_neutrality_files(repo_root: Path) -> list[Path]:
    """Yield the file paths the neutrality sub-gate scans.

    Markdown and config files in the selected roots are scanned for
    vendor / project tokens; every file of a listed type under
    ``templates/`` is scanned for tokens (comment lines included) and
    for the directive-forbidden rule (templates ship to adopters).
    Code files (``.py``) outside ``templates/`` are NOT scanned --
    test fixtures and docstrings legitimately name the reference
    deployment.
    """
    files: list[Path] = []
    for root, suffixes in _NEUTRALITY_FILE_SUFFIXES.items():
        d = repo_root / root
        if not d.is_dir():
            continue
        for path in d.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix in suffixes:
                files.append(path)
    return sorted(files)


def _run_neutrality(repo_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_neutrality_files(repo_root):
        findings.extend(_scan_neutrality_file(path, repo_root))
    return findings


# ===========================================================================
# Redundancy
# ===========================================================================

_SHINGLE_SIZE = 5
_JACCARD_THRESHOLD = 0.75
_R1_SCAN_ROOTS = ("install/dimensions", "install/on-ramp", "docs")
_R6_SCAN_ROOTS = ("install", "dev/release", "tests", "templates/modules")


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
    exceptions = json.loads(_EXCEPTIONS.read_text(encoding="utf-8"))
    if not isinstance(exceptions, dict) or not all(
        name.isidentifier() and isinstance(reason, str) and reason.strip()
        for name, reason in exceptions.items()
    ):
        raise ValueError(f"{_EXCEPTIONS.name} must map names to reasons")
    files: list[Path] = []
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


_SUB_GATES = ("neutrality", "redundancy")


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="quality_gate",
        description="Check Cairn's public text for neutrality and its sources for redundancy.",
    )
    p.add_argument(
        "--root", type=Path, default=_REPO_ROOT,
        help=f"Repo root for path resolution. Default: {_REPO_ROOT}.",
    )
    p.add_argument(
        "--sub", action="append", choices=list(_SUB_GATES), default=None,
        help=(
            "Run a single sub-gate (repeatable). "
            f"Choices: {', '.join(_SUB_GATES)}. Default: run all."
        ),
    )
    p.add_argument(
        "--report", action="store_true",
        help="Emit a machine-readable report (one finding per line, "
             "TAB-separated: sub_gate\\tseverity\\tfile\\tline\\tmessage).",
    )
    return p


def _print_report(
    report: GateReport, sub_gates: list[str], machine: bool,
) -> None:
    """Emit *report* on stdout.  Human format (default) prints a
    per-sub-gate header for every sub-gate that ran (whether or not
    it surfaced findings), then lists fails + infos.  Machine
    format emits TAB-separated one-per-line tuples for downstream
    tooling.
    """
    if machine:
        for f in report.findings:
            flat = f.message.replace("\\", "\\\\").replace("\n", "\\n")
            print(
                f"{f.sub_gate}\t{f.severity}\t{f.file}\t{f.line}\t{flat}"
            )
        return
    by = report.by_sub()
    print("Cairn quality_gate report")
    print("=" * 40)
    for sub in _SUB_GATES:
        if sub not in sub_gates:
            continue
        sub_findings = by.get(sub, [])
        fails = [f for f in sub_findings if f.severity == "fail"]
        infos = [f for f in sub_findings if f.severity == "info"]
        print(f"\n[{sub}]  fail={len(fails)}  info={len(infos)}")
        if not sub_findings:
            print("  (no findings)")
            continue
        for f in fails:
            where = f"{f.file}:{f.line}" if f.line else f.file or "(global)"
            print(f"  FAIL  {where}: {f.message}")
        for f in infos:
            where = f"{f.file}:{f.line}" if f.line else f.file or "(global)"
            print(f"  info  {where}: {f.message}")


def run_gates(sub_gates: list[str], repo_root: Path) -> GateReport:
    """Run the selected checks on a repository.

    Promises:
    - Report names that breach neutrality and explain permitted exceptions.
    - Report similar documents and unused definitions. Omit callbacks named
      in the tool's exception file, even when checking another tree.
    """
    report = GateReport()
    if "neutrality" in sub_gates:
        report.add(*_run_neutrality(repo_root))
    if "redundancy" in sub_gates:
        report.add(*_run_r1_redundancy(repo_root))
        report.add(*_run_r6_redundancy(repo_root))
    return report


def main(argv: list[str] | None = None) -> int:
    """Check a project and print the findings.

    Promises:
    - Run neutrality and redundancy by default, or just the named checks.
    - Return 2 for an invalid root, 1 for a failing finding, and 0 otherwise.
    - With --report, print one tab-separated row per finding.
    """
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        print(
            f"quality_gate: --root is not a directory: {args.root}",
            file=sys.stderr,
        )
        return 2
    sub_gates = list(args.sub) if args.sub else list(_SUB_GATES)
    report = run_gates(sub_gates, args.root)
    _print_report(report, sub_gates, machine=args.report)
    return 1 if report.failed else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
