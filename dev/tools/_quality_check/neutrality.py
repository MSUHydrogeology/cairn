# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Check Cairn's public text for vendor and project neutrality."""
from __future__ import annotations

import re
from pathlib import Path

from .report import Finding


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


def run_neutrality(repo_root: Path) -> list[Finding]:
    """Promises:
    - Report vendor and project tokens across the public text and templates
      in the supplied root, with findings for the existing directive rules.
    """
    findings: list[Finding] = []
    for path in _walk_neutrality_files(repo_root):
        findings.extend(_scan_neutrality_file(path, repo_root))
    return findings
