# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Check named and tracked documents with the packaged readers."""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .report import Finding
from .source import confirmed_path, content_scan, installer, load_prose, read_bytes


#: File globs (relative to the repo root) whose backticked path-claims
#: describe an EXTERNAL repository and must not be resolved against the
#: Cairn tree.  Case studies write up other projects.
_EXTERNAL_ALLOW: list[str] = ['case-studies/*.md']

#: #58 loop-fidelity gate -- Cairn-internal-only path prefixes: directories
#: shipped in the Cairn source tree but NOT copied into an adopter's install
#: set, so an adopter-facing surface that references them dangles once
#: installed (the implementation->adoption failure: #57's session-routine
#: doctrine, the 9-lens review roster). Public methodology is in
#: ``docs/methodology/`` and is not copied into adopter installs. Keep the
#: retired ``doctrine/`` spelling too so stale links still fail closed.
_CAIRN_INTERNAL_PREFIXES: tuple[str, ...] = (
    'docs/methodology/', 'doctrine/',
)


@dataclass
class Flag:
    """Promises:
    - Identify a document finding by file, line, kind and message.
    """

    file: Path
    line: int
    kind: str        # 'link' | 'anchor' | 'path' | 'line-bounds'
    message: str


@dataclass
class Result:
    """Promises:
    - Keep failures and advisories distinct and count files and external links.
    """

    flags: list[Flag] = field(default_factory=list)
    infos: list[Flag] = field(default_factory=list)
    external_links: int = 0
    files_scanned: int = 0


# --------------------------------------------------------------------------
# Per-file checks


def _check_links(
    md: Path, root: Path, text: str,
    anchors_by_file: dict[Path, set[str]], result: Result,
    check_external: bool, allow_hosts: set[str] | None = None,
    config=None,
    used: set[str] | None = None,
) -> None:
    """Delegate link / anchor checking to the shipped ``link_check`` tool
    and fold its flags + external-link count into ``result``.

    The link check honors ``link_check``'s two exemptions so a ``quality_check``
    run treats quoted + cross-repo links the same as the standalone tool: each
    scannable line has its **balanced inline code spans stripped**
    (``strip_code_spans``), and the file-level ``link-check-allow`` directive is
    parsed + applied alongside exact configured targets. Invalid configuration
    disables both configured and legacy exemptions. It keeps ``quality_check``'s own prose extraction
    (``claim_check.scannable_lines`` -- which drops blockquotes / fenced / indented
    code so *illustrative* links in quoted examples are not live-checked), so this
    wiring adds the exemptions without changing which lines count as prose.
    Importing the checker (rather than re-implementing it) keeps a single
    link-check implementation -- including its SSRF-guarded ``--check-external``
    probe."""
    link_check = load_prose("links")
    claim_check = load_prose("claims")
    scannable = [(lineno, link_check.strip_code_spans(line))
                 for lineno, line in claim_check.scannable_lines(text)]
    config = config if config is not None else link_check.load_scanner_config(root)
    link_allow = link_check.scanner_link_allow(config, md, root, text)
    flags, n_external = link_check.check_links(
        md, root, scannable, anchors_by_file, check_external=check_external,
        allow_hosts=allow_hosts, link_allow=link_allow, used_link_allow=used)
    for f in flags:
        result.flags.append(Flag(md, f.line, f.kind, f.message))
    result.external_links += n_external


def _check_claims(
    md: Path, root: Path, text: str, result: Result, external_allow: list[str],
) -> None:
    """Run the *shipped* generic claim-path checker over one file and
    fold its hard flags into ``result``.

    Delegates to ``claim_check.check_text`` -- the exact tool the scaffold
    installs -- including its file-scoped external-path allowance (E).
    Soft (count) flags are advisory and not surfaced by the self-check.
    """
    claim_check = load_prose("claims")
    hard_flags, _soft_flags = claim_check.check_text(
        text, root, external_allowed=claim_check.file_is_external(md, root, external_allow),
        doc_rel=md.relative_to(root).as_posix(),
    )
    for f in hard_flags:
        result.flags.append(Flag(md, f.line, f.kind, f.message))


_QUICKSTART = "docs/quickstart.md"
_PRESET_PROFILE = "install/profiles/solo-greenfield.yml"
_PRESET_MARKER = "<!-- verify-preset: solo-greenfield -->"


def _check_counts(md: Path, root: Path, text: str, result: Result) -> None:
    if "verify" not in text:
        return
    counts = load_prose("counts")
    if not counts.parse_annotations(text):
        return
    measurements = counts.measurements
    registry = measurements.load_registry(root=root)
    for row in counts.verify_text(text, md, registry, measurements):
        if row.status in ("drift", "refused", "error"):
            result.flags.append(Flag(md, row.line, f"count-{row.status}", row.message))
        elif row.status == "skipped":
            result.infos.append(Flag(md, row.line, "count-skip", row.message))


def _check_preset_count(md: Path, root: Path, text: str, result: Result) -> None:
    if md.relative_to(root).as_posix() != _QUICKSTART:
        return
    marked_lines = [
        (line, contents.partition(_PRESET_MARKER)[0])
        for line, contents in enumerate(text.splitlines(), 1)
        if _PRESET_MARKER in contents
    ]
    if text.count(_PRESET_MARKER) == 1:
        line, before = marked_lines[0]
        numbers = re.findall(r"\b[0-9]+\b", before)
    else:
        numbers = []
    if not numbers:
        result.flags.append(Flag(md, 0, "preset-count", "Expected one marked Quickstart preset count."))
        return

    scaffold = installer()
    path = root / _PRESET_PROFILE
    profile = scaffold.load_config(path, text=read_bytes(path, root).decode("utf-8"))
    modules, _summary = scaffold.expand_preset(profile)
    number = numbers[-1]
    if int(number) != len(modules):
        result.flags.append(Flag(
            md, line, "preset-count",
            f"Quickstart lists {number} modules. The preset expands to {len(modules)}.",
        ))


def _is_template_instruction(rel: str) -> bool:
    """True for *source template -> instruction* files (Rule 7's
    strictest class) -- the files that become an adopter's agent-loaded
    ``AGENTS.md`` / ``dev/`` tree.  These are scanned with URL flagging
    on (an executed template should carry no live egress target);
    doctrine / docs / case-study prose is the lighter class (URLs are
    legitimate references there)."""
    return rel.startswith('templates/')


def _check_content(md: Path, root: Path, text: str, result: Result) -> None:
    """Run the content-integrity scanner (Layer 2) over one file, by
    file class, and fold its flags into ``result``.

    Composes ``content_scan`` -- the exact Cairn-internal tool -- rather
    than re-implementing it (quality_check stays a thin orchestrator).  A
    flag is a tripwire that forces human review; suppress a reviewed hit
    with an inline ``cairn-accept`` marker.
    """
    rel = md.relative_to(root).as_posix()
    scan_urls = _is_template_instruction(rel)
    for f in content_scan().scan_text(text, scan_urls=scan_urls):
        result.flags.append(
            Flag(md, f.line, 'content', f'[{f.pattern_id}] {f.message}'))


# --------------------------------------------------------------------------
# #58 loop-fidelity gate: dangling Cairn-internal references

#: Exemption markers (parallel to ``claim-check-allow`` / ``cairn-accept``):
#: assert a reference to a Cairn-internal path is a deliberate deeper-why
#: *citation*, not adopter-load-bearing content the install set must carry.
#: File-level ``cairn-internal-ref-allow: <paths…> reason=…`` exempts the
#: named paths for the whole file (like ``claim-check-allow``); inline
#: same-line ``cairn-internal-ref: <paths…> reason=…`` exempts that line.
_INTERNAL_REF_FILE_ALLOW_RE = re.compile(r'cairn-internal-ref-allow:\s*([^\n]*)')
_INTERNAL_REF_INLINE_RE = re.compile(r'(?<!-)cairn-internal-ref:\s*([^\n]*)')
_BACKTICK_PATH_RE = re.compile(r'`([^`\n]+)`')
_MD_LINK_TARGET_RE = re.compile(r'\]\(([^)\s]+)\)')

# This lexical warning intentionally recognizes only reviewed finding labels,
# not bare gate/method identifiers. It is advisory, not a prose parser.
_REVIEW_ID = (
    r'(?:[RFN]\d{1,2}(?:\.r\d+)?|CR\d+(?:-\d+)*|'
    r'SR(?:-(?:[A-Z])?\d+|\d+)(?:-\d+)*)'
)
_REVIEW_ID_TOKEN_RE = re.compile(
    rf'(?<![A-Z0-9_])(?P<identifier>{_REVIEW_ID})(?![A-Z0-9_])')
_REVIEW_ID_WRAPPER_RE = re.compile(r'\[[^\]\n]*\]|\([^\)\n]*\)')
_REVIEW_ID_LABEL_RE = re.compile(
    rf'\b(?i:finding|review)\s+(?P<identifier>{_REVIEW_ID})\b')


@dataclass(frozen=True)
class ReviewIdWarning:
    """Promises:
    - Identify an advisory by source path, line and review ID.
    """

    source: str
    line: int
    identifier: str


def _review_id_sources(root: Path, selected_files: list[Path] | None = None
                       ) -> list[Path]:
    """Select files allowed by the same exact predicate as scanner config."""
    link_check = load_prose("links")
    if selected_files is None:
        result = link_check.git_reader.run_git(
            str(root), ("ls-files", "-z", "--", "CHANGELOG.md", "docs",
                        "templates/modules"),
        )
        if (result.state != "completed" or result.returncode != 0
                or (result.stdout and not result.stdout.endswith(b"\0"))):
            raise RuntimeError("review source discovery failed")
        candidates = [root / os.fsdecode(raw)
                      for raw in result.stdout.split(b'\0') if raw]
    else:
        candidates = selected_files
    selected = []
    for path in candidates:
        if path.suffix not in ('.md', '.py') or not path.is_file():
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if link_check.exact_review_source(rel):
            selected.append(path)
    return sorted(set(selected), key=lambda p: p.as_posix())


def _review_id_warnings(root: Path, files: list[Path],
                        config
                        ) -> list[ReviewIdWarning]:
    link_check = load_prose("links")
    exceptions = config.review_ids if config.valid else ()
    warnings = []
    for path in files:
        source = link_check.scanner_source(path, root)
        if source is None:
            continue
        text = _read_text(path, root)
        line_offset = 0
        for lineno, line in enumerate(text.splitlines(), start=1):
            references = []
            for wrapper in _REVIEW_ID_WRAPPER_RE.finditer(line):
                for token in _REVIEW_ID_TOKEN_RE.finditer(wrapper.group(0)):
                    token_start = wrapper.start() + token.start('identifier')
                    references.append((token_start, token.group('identifier')))
            for label in _REVIEW_ID_LABEL_RE.finditer(line):
                references.append((label.start('identifier'),
                                   label.group('identifier')))
            for token_start, identifier in sorted(references):
                suppressed = False
                for entry in exceptions:
                    if entry.source != source or entry.id != identifier:
                        continue
                    context_start = text.find(entry.context)
                    if (context_start < 0
                            or text.find(entry.context, context_start + 1) >= 0):
                        continue
                    absolute_match = line_offset + token_start
                    if (context_start <= absolute_match
                            and absolute_match + len(identifier)
                            <= context_start + len(entry.context)
                            and text[absolute_match:absolute_match + len(identifier)]
                            == identifier):
                        suppressed = True
                        break
                if not suppressed:
                    warnings.append(ReviewIdWarning(source, lineno, identifier))
            line_offset += len(line) + 1
    return warnings


def _parse_allow_spec(spec: str) -> set[str]:
    """Path tokens listed before an optional ``reason=`` in a
    ``cairn-internal-ref`` marker. A token needs a path separator
    (``docs/methodology/dual-review.md``, or the prefix
    ``docs/methodology/``); a stray prose word is ignored. A bare
    directory name that matches a known internal prefix is normalized
    to its trailing-slash form."""
    out: set[str] = set()
    for raw in re.split(r'[\s,]+', spec.split('reason=')[0]):
        tok = raw.strip().rstrip('.,;:')
        if not tok:
            continue
        bare = tok.rstrip('/')
        if any(prefix.rstrip('/') == bare
               for prefix in _CAIRN_INTERNAL_PREFIXES):
            out.add(bare + '/')
        elif '/' in tok:
            out.add(tok)
    return out


def _ref_is_internal(tok: str) -> str | None:
    """The Cairn-internal path a backtick token / link target names (with a
    trailing anchor and leading ``./`` / ``../`` stripped), or None."""
    path = tok.split('#', 1)[0].strip().rstrip('.,;:)')
    norm = re.sub(r'^(?:\./|\.\./)+', '', path)
    if any(norm.startswith(p) for p in _CAIRN_INTERNAL_PREFIXES):
        return norm
    return None


def _check_dangling_internal_refs(md: Path, root: Path, text: str, result: Result,
                                  config,
                                  used: set[str]) -> None:
    """#58 loop-fidelity gate. In an adopter-facing template surface, flag a
    reference to a Cairn-internal-only path (``docs/methodology/*``) or
    a retired ``doctrine/*`` path that would dangle once installed in an
    adopter tree (neither path is in the install set).

    Scans backticked path tokens, inline link targets and Markdown reference
    definitions (a relative ``[x](docs/methodology/..)`` link resolves in the Cairn source so
    ``link_check`` passes it, then breaks on adoption). Fail-closed. Exempt a
    deliberate deeper-why citation with a ``cairn-internal-ref-allow:
    <paths…> reason=…`` directive (parallel to ``claim-check-allow``) or a
    ``cairn-internal-ref: <paths…> reason=…`` marker. Both forms are collected
    **file-wide** and exempt the *named* paths anywhere in the file (robust to
    wrapped prose). Configured paths match exactly; invalid configuration
    disables both kinds of exemption. Listing the **specific** paths (not a bare methodology
    prefix) keeps the gate sharp -- a new reference to an unlisted internal
    path still fails closed."""
    link_check = load_prose("links")
    allowed: set[str] = set()
    if config.valid:
        for rx in (_INTERNAL_REF_FILE_ALLOW_RE, _INTERNAL_REF_INLINE_RE):
            for m in rx.finditer(text):
                allowed |= _parse_allow_spec(m.group(1))
    configured = link_check.scanner_targets(config, md, root, internal=True)
    for i, line in enumerate(text.splitlines(), start=1):
        targets = [m.group(1) for rx in (_BACKTICK_PATH_RE, _MD_LINK_TARGET_RE)
                   for m in rx.finditer(line)]
        if definition := link_check.markdown.REFDEF_RE.match(line):
            targets.append(definition.group(1))
        for target in targets:
            path = _ref_is_internal(target)
            if path is None:
                continue
            if path in configured:
                used.add(path)
                continue
            if any(path == a or path.startswith(a) for a in allowed):
                continue
            result.flags.append(Flag(
                md, i, 'path',
                f'[loop-fidelity] adopter-facing surface references '
                f'Cairn-internal-only path `{path}` -- it dangles once '
                f'installed (not in the adopter install set). Transplant '
                f'the content into the install set, or mark a deliberate '
                f'citation: file-level `cairn-internal-ref-allow: {path} '
                f'reason=…` or inline `cairn-internal-ref: {path} '
                f'reason=…`.'))


# --------------------------------------------------------------------------
# Home-path check: the committer's own home folder in any tracked file

#: Hits listed on stderr before the rest are counted.
_HOME_HITS_SHOWN = 20


def _check_home_paths(root: Path, selected: list[Path] | None) -> list[Finding]:
    """Inspect all tracked bytes, including non-Markdown and archived files."""
    scanner = content_scan()
    if scanner.home_path_pattern()[0] is None:
        return [Finding("integrity", "fail", "", 0,
                        "The home-path check needs a usable home folder.")]
    if selected is None:
        rels = load_prose("links").tracked.tracked_index_paths(root)
    else:
        rels = [path.relative_to(root).as_posix() for path in selected]
    failures = []
    hits = []
    for rel in rels:
        try:
            data = read_bytes(root / rel, root)
        except (OSError, RuntimeError, ValueError):
            failures.append(Finding("integrity", "fail", rel, 0,
                                    "Could not read this file for the home-path check."))
            continue
        found, notes = scanner.check_commit_text(root, [(rel, data)], instruction_checks=False)
        if notes:
            failures.append(Finding("integrity", "fail", rel, 0, " ".join(notes)))
        hits.extend((path, line) for path, line, _pid in found)
    failures.extend(
        Finding("integrity", "fail", path, line, "[home-path] The committer's home folder. Write ~ instead.")
        for path, line in hits[:_HOME_HITS_SHOWN]
    )
    if len(hits) > _HOME_HITS_SHOWN:
        failures.append(Finding("integrity", "fail", "", 0,
                                f"{len(hits) - _HOME_HITS_SHOWN} more home-path hits."))
    return failures


def _read_text(path: Path, root: Path) -> str:
    return read_bytes(path, root).decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def check_tree(root: Path, files: list[Path],
               check_external: bool = False,
               external_allow: list[str] | None = None,
               content_scan_enabled: bool = True,
               allow_hosts: set[str] | None = None,
               scanner_config=None) -> Result:
    """Promises:

    - Return counts and findings for the requested documents, including link and claim checks.
    - Flag adopter instructions that point to unshipped Cairn-internal paths
      through inline links, reference definitions or backticked paths unless
      the reference is explicitly allowed.
    - Reject invalid scanner exceptions and report the configuration diagnostic
      on standard error.
    - Enable external link probes only when requested and apply the supplied host policy.
    """
    config = scanner_config or load_prose("links").load_scanner_config(root)
    if config.diagnostic:
        print(f"quality_check: {config.diagnostic}", file=sys.stderr)
    return _check_tree(
        root, files, check_external=check_external, external_allow=external_allow,
        content_scan_enabled=content_scan_enabled, allow_hosts=allow_hosts,
        config=config,
    )


def _check_tree(root: Path, files: list[Path], *, check_external: bool,
                content_scan_enabled: bool, allow_hosts: set[str] | None,
                config, external_allow: list[str] | None = None) -> Result:
    link_check = load_prose("links")
    allow = external_allow if external_allow is not None else _EXTERNAL_ALLOW
    anchors_by_file: dict[Path, set[str]] = {}
    result = Result()
    if config.diagnostic:
        result.infos.append(Flag(root, 0, "scanner-config", config.diagnostic))
    checked_links: dict[str, set[str]] = {}
    checked_refs: dict[str, set[str]] = {}
    for md in files:
        md = confirmed_path(md, root)
        text = _read_text(md, root)
        result.files_scanned += 1
        used_links: set[str] = set()
        _check_links(md, root, text, anchors_by_file, result,
                     check_external, allow_hosts, config, used_links)
        _check_claims(md, root, text, result, allow)
        _check_counts(md, root, text, result)
        _check_preset_count(md, root, text, result)
        if content_scan_enabled:
            _check_content(md, root, text, result)
        rel = md.relative_to(root).as_posix()
        if _is_template_instruction(rel):
            used_refs: set[str] = set()
            _check_dangling_internal_refs(md, root, text, result, config, used_refs)
            checked_refs.setdefault(rel, set()).update(used_refs)
        source = link_check.scanner_source(md, root)
        if source is not None:
            checked_links.setdefault(source, set()).update(used_links)
    link_check.report_scanner_entries(config, root, 'links', checked_links, 'quality_check')
    link_check.report_scanner_entries(config, root, 'internal_refs', checked_refs, 'quality_check')
    return result


def check_documents(root: Path, files: list[Path] | None, *, check_external: bool,
                    allow_hosts: set[str], include_archives: bool,
                    content_scan_enabled: bool = True) -> list[Finding]:
    """Promises:
    - Check named files without walking the whole tree, or check tracked
      documents and archived home paths during full integrity.
    - Report the source of incomplete and failed reads. Keep review IDs advisory.
    """
    link_check = load_prose("links")
    findings = []
    if files is not None:
        selected = []
        for path in files:
            try:
                checked = confirmed_path(path, root)
                # Check readability even for non-Markdown named operands.
                read_bytes(checked, root)
            except (OSError, RuntimeError, ValueError):
                findings.append(Finding("integrity", "fail", str(path), 0,
                                        "Could not inspect this path inside the checkout."))
            else:
                selected.append(checked)
        documents = [path for path in selected if path.suffix == ".md"]
    else:
        selected = None
        documents = link_check.filter_sources(
            link_check.tracked.tracked_markdown(root), root,
            include_archives=include_archives,
        )
    if content_scan_enabled:
        findings.extend(_check_home_paths(root, selected))
    review_sources = _review_id_sources(root, selected)
    if not documents and not review_sources and not findings:
        raise ValueError("no Markdown or module review sources found")
    config = link_check.load_scanner_config(root)
    if review_sources:
        for warning in _review_id_warnings(root, review_sources, config):
            findings.append(Finding(
                "integrity", "info", warning.source, warning.line,
                f"temporary review ID {warning.identifier}. Use a durable description "
                "or a narrow review_ids exception.",
            ))
    result = _check_tree(
        root, documents, check_external=check_external,
        content_scan_enabled=content_scan_enabled, allow_hosts=allow_hosts,
        config=config,
    )
    for severity, flags in (("fail", result.flags), ("info", result.infos)):
        for flag in flags:
            file = flag.file.relative_to(root).as_posix()
            findings.append(Finding("integrity", severity, file, flag.line,
                                    f"[{flag.kind}] {flag.message}"))
    if not check_external and result.external_links:
        findings.append(Finding("integrity", "info", "", 0,
                                f"{result.external_links} external link(s) skipped. "
                                "Use --check-external to probe them."))
    return findings
