#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Cairn self-check -- prose-integrity gate over Cairn's own Markdown tree.

Promises: Whole-tree and layout-only checks reject tracked Git symlinks and
checkout symlinks or Windows junctions without following their targets; an
incomplete checkout inspection fails. Explicit file checks remain scoped to
those files.

Cairn ships a ``claim-check`` *methodology module* and tells adopters to
"absorb tests, docs, and examples into every change."  This script makes
that true of Cairn itself: it runs Cairn's own discipline *on Cairn*, so
the repo visibly passes the gate it preaches.  It is deliberately thin --
a prose-integrity check, **not** a behavioral test suite (Cairn is
methodology, not software; behavioral tests stay scoped to
``tests/``).

Three checks, all deterministic and offline by default:

1. **Link check.**  Every internal Markdown link / image and reference
   definition resolves: relative file targets exist, and intra-document
   heading **anchors** resolve under **GitHub slug rules** (lowercase;
   drop punctuation except hyphen/underscore; spaces -> hyphens; dedupe
   repeats with ``-1``, ``-2`` ...).  This is the one documented target
   rendering convention -- Cairn is read on GitHub.  External
   ``http(s)`` links are NOT fetched unless ``--check-external``.
2. **Claim-path check.**  Cairn *runs the exact tool it ships*: this
   script imports the claim-path checker from the packaged reference
   script (``templates/modules/default-on/claim_check.py``) -- the same
   file the scaffold installs into an adopter's ``scripts/`` -- rather
   than carrying a second, drift-prone copy.  A backticked token whose
   first ``/``-segment is a real top-level entry of the Cairn repo is
   resolved against the tree; fenced / indented code, HTML comments,
   and blockquotes are skipped; ``Proposed path:`` / ``Untracked path:``
   / ``External-repo path:`` markers are exempt.

   **Case studies describe external repos.**  ``case-studies/*.md`` write
   up *other* projects and cite their relative
   paths, which routinely collide with a Cairn top-level dir name
   (``scripts/``, ``docs/``).  Those files are passed to the checker's
   file-scoped **external-path allowance**, so their path-claims are not
   resolved against the Cairn tree -- the generalized, durable form of
   the per-collision patches that were applied by hand as Cairn grew.
3. **Content-integrity check (Layer 2).**  Composes the Cairn-internal
   ``security.py content`` over the prose **by file class** (templates ->
   instruction files strictest, with URL flagging on; doctrine / docs /
   case-study prose lighter).  A **tripwire that forces human review,
   not a safety proof** -- it flags imperative-override / egress /
   suspicious-URL / unicode-obfuscation / instruction-bearing-comment
   patterns; a reviewed hit is cleared with an inline ``cairn-accept``
   marker.  Disable with ``--no-content-scan``.  The same switch covers the
   home-path check: every tracked file, archives included, is read for the
   running user's home folder, and the run exits 2 if no usable home folder
   exists (a shallow one such as ``/root`` in a container).

Scanned set: the whole tracked Markdown tree (``git ls-files '*.md'``)
that exists on disk -- a tracked file deleted but not yet committed is
skipped and counted on stderr.

Usage::

    python scripts/check_cairn.py                 # check the whole tree
    python scripts/check_cairn.py --check-external # also probe http(s) links
    python scripts/check_cairn.py PATH ...         # check specific files

Exit codes: ``0`` clean; ``1`` at least one broken link / anchor / path;
``2`` usage error.

The ``reference-scripts`` arc unified this self-check's claim-path half
onto the packaged generic checker, so the two cannot drift.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import os
import re
import stat
import sys
from dataclasses import dataclass, field
from pathlib import Path

# The isolated delivery check copies this script and its checker inputs to
# the same layout without the source checkout's repository marker.
_CAIRN_SOURCE = Path(__file__).resolve().parents[1]

# --------------------------------------------------------------------------
# Compose the *shipped* generic claim-checker (the dogfood: Cairn runs the
# exact claim-path tool it installs into adopters).  Imported from the
# packaged reference script rather than re-implemented here, so there is
# no second copy to drift.  Loading a module from a file path needs the
# module registered in sys.modules *before* exec, or its @dataclass
# definitions fail their cls.__module__ lookup.

_CLAIM_CHECK_SRC = (
    _CAIRN_SOURCE
    / 'templates' / 'modules' / 'default-on' / 'claim_check.py'
)


#: The content-integrity scanner (Layer 2/3), a sibling Cairn dev tool.
_CONTENT_SCAN_SRC = (
    _CAIRN_SOURCE
    / 'templates' / 'modules' / 'team-gated' / '_security' / 'content' / '__init__.py'
)

#: The shipped generic link-checker (the doc-drift-prevention module's
#: link half).  Imported from the packaged tool the scaffold installs --
#: the same dogfood discipline used for claim_check below -- so Cairn runs
#: the exact link-checker it hands an adopter and there is no second copy.
_LINK_CHECK_SRC = (
    _CAIRN_SOURCE
    / 'templates' / 'modules' / 'team-gated' / 'link_check.py'
)

#: The live-invariant count verifier + its registry (Cairn-maintainer-only
#: dev tools, siblings of this script in ``scripts/``).  check_cairn runs
#: ``verify_counts`` over its own docs so a registered drift-prone count
#: (a doc number annotated ``<!-- verify: <key> -->``) is re-measured on
#: every self-check.  Both are deliberately NOT installed into adopters
#: (not in ``_CORE_MAPPINGS``), and check_cairn is itself Cairn-only, so
#: wiring them here keeps the verifier out of every adopter tree.
_VERIFY_COUNTS_SRC = Path(__file__).resolve().parent / 'verify_counts.py'
_MEASUREMENTS_SRC = Path(__file__).resolve().parent / 'measurements.py'


def _load_module(name: str, path: Path, what: str):
    """Import a Cairn helper module from a file path.  Registers it in
    sys.modules before exec so its @dataclass definitions resolve (the
    spec_from_file_location gotcha)."""
    if not path.is_file():
        raise FileNotFoundError(
            f'check_cairn: packaged {what} not found at {path} -- the '
            f'Cairn tree is incomplete.'
        )
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module          # required before exec_module
    spec.loader.exec_module(module)
    return module


# Compose the shipped claim-path checker and the content-integrity
# scanner -- check_cairn runs the exact tools, no copies.
claim_check = _load_module(
    'cairn_claim_check', _CLAIM_CHECK_SRC, 'claim-checker')
content_scan = _load_module(
    'cairn_content_scan', _CONTENT_SCAN_SRC, 'content scanner')
link_check = _load_module(
    'cairn_link_check', _LINK_CHECK_SRC, 'link-checker')
markdown_links = _load_module(
    'cairn_markdown_links', _LINK_CHECK_SRC.with_name('markdown_links.py'),
    'Markdown parser')
# Loaded as a pair: verify_counts.verify_text does isinstance() against
# measurements.Snapshot, so the registry and the verifier must share one
# measurements module object.
measurements = _load_module(
    'cairn_measurements', _MEASUREMENTS_SRC, 'measurement registry')
verify_counts = _load_module(
    'cairn_verify_counts', _VERIFY_COUNTS_SRC, 'count verifier')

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

# --------------------------------------------------------------------------
# Repo + file discovery


def repo_root() -> Path:
    try:
        result = link_check._GIT_READ.run_git(
            str(Path(__file__).resolve().parent),
            ("rev-parse", "--show-toplevel"))
        if result.state == "completed" and result.returncode == 0:
            value = os.fsdecode(result.stdout).strip()
            if value:
                return Path(value)
    except (RuntimeError, OSError):
        pass
    return _CAIRN_SOURCE


# --------------------------------------------------------------------------
# Link-checking is delegated to the shipped generic ``link_check`` tool
# (composed above), so Cairn runs the exact link-checker it installs into
# an adopter.  ``check_cairn`` passes its own ``scannable_lines`` (from the
# claim-checker) so the link and claim checks see the same prose lines.

# --------------------------------------------------------------------------
# Flags


@dataclass
class Flag:
    file: Path
    line: int
    kind: str        # 'link' | 'anchor' | 'path' | 'line-bounds'
    message: str


@dataclass
class Result:
    flags: list[Flag] = field(default_factory=list)
    external_links: int = 0
    files_scanned: int = 0


# --------------------------------------------------------------------------
# Per-file checks


def _check_links(
    md: Path, root: Path, text: str,
    anchors_by_file: dict[Path, set[str]], result: Result,
    check_external: bool, allow_hosts: set[str] | None = None,
    config: link_check.ScannerConfig | None = None,
    used: set[str] | None = None,
) -> None:
    """Delegate link / anchor checking to the shipped ``link_check`` tool
    and fold its flags + external-link count into ``result``.

    The link check honors ``link_check``'s two exemptions so a ``check_cairn``
    run treats quoted + cross-repo links the same as the standalone tool: each
    scannable line has its **balanced inline code spans stripped**
    (``strip_code_spans``), and the file-level ``link-check-allow`` directive is
    parsed + applied alongside exact configured targets. Invalid configuration
    disables both configured and legacy exemptions. It keeps ``check_cairn``'s own prose extraction
    (``claim_check.scannable_lines`` -- which drops blockquotes / fenced / indented
    code so *illustrative* links in quoted examples are not live-checked), so this
    wiring adds the exemptions without changing which lines count as prose.
    Importing the checker (rather than re-implementing it) keeps a single
    link-check implementation -- including its SSRF-guarded ``--check-external``
    probe."""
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
    md: Path, root: Path, result: Result, external_allow: list[str],
) -> None:
    """Run the *shipped* generic claim-path checker over one file and
    fold its hard flags into ``result``.

    Delegates to ``claim_check.check_file`` -- the exact tool the scaffold
    installs -- including its file-scoped external-path allowance (E).
    Soft (count) flags are advisory and not surfaced by the self-check.
    """
    cr = claim_check.check_file(md, root, external_allow=external_allow)
    for f in cr.hard_flags:
        result.flags.append(Flag(md, f.line, f.kind, f.message))


def _check_counts(md: Path, text: str, result: Result) -> None:
    """Re-measure registered live-invariant counts annotated in one file.

    Delegates to the shipped ``verify_counts`` verifier over the code-side
    ``measurements.REGISTRY``: a doc that annotates a number with
    ``<!-- verify: <key> -->`` is checked against today's measurement (an
    ``Invariant``) or its frozen value (a ``Snapshot``).  A file with no
    annotations is a no-op.

    Only *failures* — drift, an unregistered-key refusal, or a measurement
    error — become check_cairn flags.  A visible *skip* (an ``Invariant``
    whose sibling root is absent) is printed but does **not** fail the
    gate, so a contributor lacking a registered sibling checkout is not
    blocked; the seed registry's roots are local to the Cairn tree, so a
    skip is not normally reached here.
    """
    for r in verify_counts.verify_text(text, md, measurements.REGISTRY,
                                       measurements):
        if r.status in ('drift', 'refused', 'error'):
            result.flags.append(Flag(md, r.line, f'count-{r.status}', r.message))
        elif r.status == 'skipped':
            print(f'  {md}:{r.line}: [count-skip] {r.message}', file=sys.stderr)


def _is_template_instruction(rel: str) -> bool:
    """True for *source template -> instruction* files (Rule 7's
    strictest class) -- the files that become an adopter's agent-loaded
    ``AGENTS.md`` / ``dev/`` tree.  These are scanned with URL flagging
    on (an executed template should carry no live egress target);
    doctrine / docs / case-study prose is the lighter class (URLs are
    legitimate references there)."""
    return rel.startswith('templates/')


def _check_content(md: Path, root: Path, result: Result) -> None:
    """Run the content-integrity scanner (Layer 2) over one file, by
    file class, and fold its flags into ``result``.

    Composes ``content_scan`` -- the exact Cairn-internal tool -- rather
    than re-implementing it (check_cairn stays a thin orchestrator).  A
    flag is a tripwire that forces human review; suppress a reviewed hit
    with an inline ``cairn-accept`` marker.
    """
    try:
        rel = md.resolve().relative_to(root).as_posix()
    except ValueError:
        rel = md.name
    scan_urls = _is_template_instruction(rel)
    for f in content_scan.scan_file(md, scan_urls=scan_urls):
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
    source: str
    line: int
    identifier: str


def _review_id_sources(root: Path, selected_files: list[Path] | None = None
                       ) -> list[Path]:
    """Select files allowed by the same exact predicate as scanner config."""
    if selected_files is None:
        result = link_check._GIT_READ.run_git(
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
            rel = path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            continue
        if link_check._exact_review_source(rel):
            selected.append(path)
    return sorted(set(selected), key=lambda p: p.as_posix())


def _review_id_warnings(root: Path, files: list[Path],
                        config: link_check.ScannerConfig
                        ) -> list[ReviewIdWarning]:
    exceptions = config.review_ids if config.valid else ()
    warnings = []
    for path in files:
        source = link_check.scanner_source(path, root)
        if source is None:
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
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


def _check_dangling_internal_refs(md: Path, root: Path, result: Result,
                                  config: link_check.ScannerConfig,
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
    text = md.read_text(encoding='utf-8', errors='replace')
    allowed: set[str] = set()
    if config.valid:
        for rx in (_INTERNAL_REF_FILE_ALLOW_RE, _INTERNAL_REF_INLINE_RE):
            for m in rx.finditer(text):
                allowed |= _parse_allow_spec(m.group(1))
    configured = link_check.scanner_targets(config, md, root, internal=True)
    for i, line in enumerate(text.splitlines(), start=1):
        targets = [m.group(1) for rx in (_BACKTICK_PATH_RE, _MD_LINK_TARGET_RE)
                   for m in rx.finditer(line)]
        if definition := markdown_links.REFDEF_RE.match(line):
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


def _check_home_paths(root: Path, named: list[Path] | None):
    """Scan tracked files (or the *named* files) for the running user's home
    folder.  Return the hits as ``(path, line)``, or ``None`` when the check
    cannot run (no usable home folder).

    Promises:
    - Read every tracked file's bytes from disk, archives included, NUL bytes
      too, through ``content_scan.check_commit_text`` with instruction checks off.
    - Return ``None``, never an empty list, when no pattern can be built.
    - Name no folder and no line text in what it returns.
    """
    pattern, _reason = content_scan.home_path_pattern()
    if pattern is None:
        return None
    if named is not None:
        rels = []
        for path in named:
            try:
                rels.append(path.resolve().relative_to(root).as_posix())
            except ValueError:
                rels.append(str(path))
    else:
        rels = link_check._tracked_index_paths(root)
    hits: list[tuple[str, int]] = []
    for rel in rels:
        path = root / rel
        try:
            if path.is_symlink() or not path.is_file():
                continue
            data = path.read_bytes()
        except OSError:
            continue
        found, notes = content_scan.check_commit_text(
            root, [(rel, data)], instruction_checks=False)
        if notes:
            return None
        hits.extend((hit_path, line) for hit_path, line, _pid in found)
    return hits


# --------------------------------------------------------------------------
# Driver


def check_tree(root: Path, files: list[Path],
               check_external: bool = False,
               external_allow: list[str] | None = None,
               content_scan_enabled: bool = True,
               allow_hosts: set[str] | None = None,
               scanner_config: link_check.ScannerConfig | None = None) -> Result:
    """Promises:

    - Return counts and findings for the requested documents, including link and claim checks.
    - Flag adopter instructions that point to unshipped Cairn-internal paths
      through inline links, reference definitions or backticked paths unless
      the reference is explicitly allowed.
    - Enable external link probes only when requested and apply the supplied host policy.
    """
    allow = external_allow if external_allow is not None else _EXTERNAL_ALLOW
    anchors_by_file: dict[Path, set[str]] = {}
    result = Result()
    config = scanner_config or link_check.load_scanner_config(root)
    if config.diagnostic:
        print(f'check_cairn: {config.diagnostic}', file=sys.stderr)
    checked_links: dict[str, set[str]] = {}
    checked_refs: dict[str, set[str]] = {}
    for md in files:
        text = md.read_text(encoding='utf-8', errors='replace')
        result.files_scanned += 1
        used_links: set[str] = set()
        _check_links(md, root, text, anchors_by_file, result,
                     check_external, allow_hosts, config, used_links)
        _check_claims(md, root, result, allow)
        _check_counts(md, text, result)
        if content_scan_enabled:
            _check_content(md, root, result)
        try:
            rel = md.resolve().relative_to(root).as_posix()
        except ValueError:
            rel = md.name
        if _is_template_instruction(rel):
            used_refs: set[str] = set()
            _check_dangling_internal_refs(md, root, result, config, used_refs)
            checked_refs.setdefault(rel, set()).update(used_refs)
        source = link_check.scanner_source(md, root)
        if source is not None:
            checked_links.setdefault(source, set()).update(used_links)
    link_check.report_scanner_entries(config, root, 'links', checked_links, 'check_cairn')
    link_check.report_scanner_entries(config, root, 'internal_refs', checked_refs, 'check_cairn')
    return result


def _entry_is_link(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(
        getattr(info, "st_file_attributes", 0) & reparse
        and getattr(info, "st_reparse_tag", 0) in (0xA000000C, 0xA0000003)
    )


def _has_windows_reparse_tag(info: os.stat_result) -> bool:
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(getattr(info, "st_file_attributes", 0) & reparse)


def _entry_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    inode = getattr(info, "st_ino", 0)
    if not inode:
        raise RuntimeError("directory identity is unavailable")
    return (info.st_dev, inode, info.st_mode,
            getattr(info, "st_file_attributes", 0),
            getattr(info, "st_reparse_tag", 0))


def _checked_identity(
    info: os.stat_result, relative: str,
) -> tuple[int, int, int, int, int]:
    try:
        return _entry_identity(info)
    except RuntimeError:
        raise RuntimeError(f"directory identity unavailable: {relative!r}") from None


def _checkout_entry_errors(root: Path) -> list[str]:
    """Reject links in the checkout without resolving or opening their targets.

    POSIX traversal binds every descent to an opened no-follow directory
    descriptor. Windows rechecks path identity around each enumeration; that
    narrows races but cannot defeat arbitrary concurrent directory swaps.
    """
    errors: list[str] = []
    if os.name == "nt":
        def fail_windows(reason: str, relative: str) -> None:
            raise RuntimeError(f"{reason}: {relative!r}") from None

        def stat_windows(path: Path, relative: str) -> os.stat_result:
            try:
                return os.stat(path, follow_symlinks=False)
            except OSError:
                fail_windows("cannot inspect entry", relative)

        def verify_windows_directory(
            path: Path, relative: str,
            expected: tuple[int, int, int, int, int],
        ) -> None:
            current = stat_windows(path, relative)
            if (_entry_is_link(current) or not stat.S_ISDIR(current.st_mode)
                    or _has_windows_reparse_tag(current)
                    or _checked_identity(current, relative) != expected):
                fail_windows("directory identity changed", relative)

        def walk_windows(
            directory: Path, relative: str,
            expected: tuple[int, int, int, int, int],
        ) -> None:
            verify_windows_directory(directory, relative, expected)
            try:
                entries = os.scandir(directory)
            except OSError:
                fail_windows("cannot open directory", relative)
            try:
                # Do not consume an entry until the opened enumeration is
                # checked against the identity observed by the parent.
                verify_windows_directory(directory, relative, expected)
                try:
                    for entry in entries:
                        child_rel = f"{relative}/{entry.name}" if relative else entry.name
                        child_path = directory / entry.name
                        info = stat_windows(child_path, child_rel)
                        if child_rel == ".git":
                            if (_entry_is_link(info)
                                    or _has_windows_reparse_tag(info)
                                    or not (stat.S_ISDIR(info.st_mode)
                                            or stat.S_ISREG(info.st_mode))):
                                errors.append(
                                    f"invalid root Git metadata entry: {child_rel!r}"
                                )
                            continue
                        if _entry_is_link(info):
                            errors.append(f"linked entry: {child_rel!r}")
                        elif _has_windows_reparse_tag(info):
                            if stat.S_ISDIR(info.st_mode):
                                fail_windows(
                                    "unrecognized directory reparse tag; inspection incomplete",
                                    child_rel,
                                )
                            # A non-directory reparse leaf is not opened.
                        elif stat.S_ISDIR(info.st_mode):
                            walk_windows(child_path, child_rel,
                                         _checked_identity(info, child_rel))
                        # Ordinary and special non-directory leaves are never opened.
                except OSError:
                    fail_windows("directory enumeration incomplete", relative)
                verify_windows_directory(directory, relative, expected)
            finally:
                try:
                    entries.close()
                except OSError:
                    fail_windows("cannot close directory enumeration", relative)

        try:
            root_info = os.stat(root, follow_symlinks=False)
        except OSError:
            fail_windows("cannot inspect checkout root", ".")
        if (_entry_is_link(root_info) or _has_windows_reparse_tag(root_info)
                or not stat.S_ISDIR(root_info.st_mode)):
            fail_windows("unverified checkout root", ".")
        walk_windows(root, "", _checked_identity(root_info, "."))
        return errors

    required = (os.open in getattr(os, "supports_dir_fd", set())
                and os.stat in getattr(os, "supports_dir_fd", set())
                and os.stat in getattr(os, "supports_follow_symlinks", set())
                and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"))
    if not required:
        raise RuntimeError(
            "POSIX no-follow directory traversal is unavailable: '.'"
        )
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        root_fd = os.open(root, flags)
    except OSError:
        raise RuntimeError("cannot inspect checkout root: '.'") from None
    try:
        try:
            root_info = os.fstat(root_fd)
            path_info = os.stat(root, follow_symlinks=False)
        except OSError:
            raise RuntimeError("cannot verify checkout root: '.'") from None
        if (not stat.S_ISDIR(root_info.st_mode) or _entry_is_link(path_info)
                or _checked_identity(root_info, ".")
                != _checked_identity(path_info, ".")):
            raise RuntimeError("checkout root identity could not be verified")

        def walk_posix(directory_fd: int, relative: str) -> None:
            try:
                names = os.listdir(directory_fd)
            except OSError:
                raise RuntimeError(
                    f"directory enumeration incomplete: {relative or '.'!r}"
                ) from None
            for name in names:
                child_rel = f"{relative}/{name}" if relative else name
                try:
                    info = os.stat(name, dir_fd=directory_fd,
                                   follow_symlinks=False)
                except OSError:
                    raise RuntimeError(
                        f"cannot inspect entry: {child_rel!r}"
                    ) from None
                if child_rel == ".git":
                    if _entry_is_link(info) or not (
                            stat.S_ISDIR(info.st_mode)
                            or stat.S_ISREG(info.st_mode)):
                        errors.append(f"invalid root Git metadata entry: {child_rel!r}")
                    continue
                if _entry_is_link(info):
                    errors.append(f"linked entry: {child_rel!r}")
                elif stat.S_ISDIR(info.st_mode):
                    try:
                        child_fd = os.open(name, flags, dir_fd=directory_fd)
                    except OSError:
                        raise RuntimeError(
                            f"cannot open directory: {child_rel!r}"
                        ) from None
                    try:
                        try:
                            opened = os.fstat(child_fd)
                        except OSError:
                            raise RuntimeError(
                                f"cannot verify directory: {child_rel!r}"
                            ) from None
                        if (_entry_is_link(opened)
                                or _checked_identity(opened, child_rel)
                                != _checked_identity(info, child_rel)):
                            raise RuntimeError(
                                f"directory identity changed: {child_rel!r}"
                            )
                        walk_posix(child_fd, child_rel)
                    finally:
                        os.close(child_fd)
                # Non-directory leaves other than links are not opened.

        walk_posix(root_fd, "")
    finally:
        os.close(root_fd)
    return errors


def _tracked_link_errors(root: Path) -> list[str]:
    """Read guarded index stages and reject tracked symbolic-link entries."""
    entries = link_check._boundary_index(root)
    return [f"tracked symlink: {path!r} (stage {os.fsdecode(stage)})"
            for path, stages in sorted(entries.items())
            for mode, stage in stages if mode == b"120000"]


# Parent-counting shapes in tools, tests and their template copies. Only the
# allowlist in dev/.cairn/root-count-allow.json may keep one.
ROOT_COUNT_ALLOW = Path("dev/.cairn/root-count-allow.json")
ROOT_COUNT_SCOPE = (
    "dev/tools", "templates/modules", "templates/skills/_lib",
    "tests", "install", "dev/release",
)


def _callee(call: ast.Call) -> str:
    func = call.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


_TOOL_FOLDER_NAMES = frozenset({"tools", "scripts", "team-gated", "_lib"})


def _is_folder_name_test(node: ast.Compare) -> bool:
    """True for ``x.name == "tools"`` or ``basename(x) == "tools"`` shapes."""
    if not all(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
        return False
    sides = [node.left, *node.comparators]
    named = any((isinstance(side, ast.Attribute) and side.attr == "name")
                or (isinstance(side, ast.Call) and _callee(side) == "basename")
                for side in sides)
    folder = any(isinstance(side, ast.Constant) and side.value in _TOOL_FOLDER_NAMES
                 for side in sides)
    return named and folder


def root_count_shapes(source: str) -> list[tuple[int, str]]:
    """Return (line, shape) for each parent-counting shape in *source*, by AST.

    Promises:
    - Count ``x.parents[N]`` with a literal index, ``x.parent.parent``, and a
      nested ``dirname(dirname(...))`` call.
    - Count a folder-name test such as ``here.name == "tools"`` or
      ``basename(here) == "scripts"`` against a Cairn tool folder name.
    - Ignore a single ``.parent`` and an iteration over ``.parents``.
    """
    hits: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute)
                and node.value.attr == "parents" and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, int)):
            hits.append((node.lineno, "parents[N]"))
        elif (isinstance(node, ast.Attribute) and node.attr == "parent"
                and isinstance(node.value, ast.Attribute) and node.value.attr == "parent"):
            hits.append((node.lineno, ".parent.parent"))
        elif (isinstance(node, ast.Call) and _callee(node) == "dirname" and node.args
                and isinstance(node.args[0], ast.Call) and _callee(node.args[0]) == "dirname"):
            hits.append((node.lineno, "dirname(dirname("))
        elif isinstance(node, ast.Compare) and _is_folder_name_test(node):
            hits.append((node.lineno, "folder-name test"))
    return hits


def _root_count_allow(root: Path) -> set[str]:
    import json
    path = root / ROOT_COUNT_ALLOW
    if not path.is_file():
        return set()
    entries = json.loads(path.read_text(encoding="utf-8")).get("allow", [])
    return {entry["path"] for entry in entries if entry.get("reason")}


def root_count_errors(root: Path) -> list[str]:
    """Promises:

    - Report literal `parents[N]`, chained `.parent.parent` and nested
      `dirname` calls in installed tools and templates, tests, the installer,
      and live release tools.
    - Apply each reviewed exception only to its listed repository path.
    """
    allowed = _root_count_allow(root)
    errors: list[str] = []
    for scope in ROOT_COUNT_SCOPE:
        base = root / scope
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(root).as_posix()
            if rel in allowed or rel.startswith("dev/release/evidence/"):
                continue
            for line, shape in root_count_shapes(path.read_text(encoding="utf-8")):
                errors.append(f"parent counting at {rel}:{line} ({shape}); "
                              "use the existing root resolver or pass a known root")
    return errors


def check_layout(root: Path) -> list[str]:
    """Check the installed-source and tracked self-hosted layout.

    Promises:
    - Report missing or unused template sources and tracked tools that have
      no owner in the install manifest.
    """
    # Inspect root Git metadata and local entries before any Git index read or
    # template/data access. The root-only .git metadata entry is never followed.
    errors = _checkout_entry_errors(root)
    if errors:
        return errors
    errors = _tracked_link_errors(root)
    if errors:
        return errors
    errors = root_count_errors(root)
    if errors:
        return errors
    import importlib.util
    launcher = _CAIRN_SOURCE / "install" / "scaffold.py"
    spec = importlib.util.spec_from_file_location("_cairn_layout_scaffold", launcher)
    if spec is None or spec.loader is None:
        raise RuntimeError("layout installer unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    scaffold = sys.modules[spec.name]
    manifest = scaffold.install_manifest()
    source_root = (root / "templates").resolve()
    catalog = sys.modules["install._scaffold.layout_catalog"]
    sources = {source for source, _destination, _verbatim in manifest}
    sources.update(row[0] for row in scaffold._OPTIONAL_TEMPLATES)
    sources.update(f"onboarding/{name}.md" for name in scaffold._ONBOARDING_PRESETS)
    sources.update(new.removeprefix("templates/")
                   for _old, new, _destination in catalog.ONBOARDING_GUIDES)

    # The forge writer itself reads every admitted reference leaf in dry-run;
    # derive the inputs from its actual results, not a permissive folder rule.
    import tempfile
    with tempfile.TemporaryDirectory(prefix="cairn-layout-") as directory:
        target = Path(directory)
        for forge, forge_dir in scaffold._FORGE_REFERENCE_DIRS.items():
            reference = source_root / "modules/team-gated/issue-capture/reference" / forge_dir
            if any(source_root not in path.resolve().parents
                   for path in reference.rglob("*") if path.is_file()):
                raise ValueError(f"forge reference escapes templates: {forge}")
            for destination, _unfilled, _slots, _status in scaffold.install_issue_capture_reference(
                    source_root, target, forge, dry_run=True):
                sources.add("modules/team-gated/issue-capture/reference/"
                            + destination.relative_to(target).as_posix())
    for source in sorted(sources):
        path = (source_root / source).resolve()
        if source_root not in path.parents or not path.is_file():
            errors.append(f"invalid template source: {source}")
    tracked = link_check._tracked_index_paths(root)
    for path in tracked:
        if path.startswith("templates/") and path.removeprefix("templates/") not in sources:
            errors.append(f"unused template: {path}")
    owned = {destination for _source, destination, _verbatim in manifest
             if destination.startswith("dev/tools/")}
    for path in tracked:
        if path.startswith("dev/tools/") and path not in owned:
            errors.append(f"unowned installed tool: {path}")
        if path.startswith(("scripts/", "tools/")):
            errors.append(f"root tool remains: {path}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog='check_cairn',
        description="Cairn self-check: link / anchor / claim-path / "
                    "content-integrity / live-count-verify over Cairn's "
                    "own Markdown tree.",
    )
    parser.add_argument('files', nargs='*', type=Path,
                        help='Specific Markdown files (and selected module Python '
                             'files for review-ID warnings; default: whole tree).')
    parser.add_argument('--root', type=Path, default=None,
                        help='Repo root (default: git toplevel).')
    parser.add_argument('--check-external', action='store_true',
                        help='Also probe http(s) links (network; off by '
                             'default). SSRF-guarded via the shipped '
                             'link_check (http(s) only, per-hop host '
                             'validation, non-public IPs refused).')
    parser.add_argument('--allow-host', action='append', dest='allow_hosts',
                        metavar='HOST', default=None,
                        help='Permit a specific internal hostname under '
                             '--check-external (repeatable).')
    parser.add_argument('--no-content-scan', action='store_true',
                        help='Skip the Layer-2 content-integrity scan '
                             '(link + claim-path checks only).')
    parser.add_argument('--include-archives', action='store_true',
                        help='Also scan sources under dev/**/archive/ and '
                             'dev/reflections/ (skipped by default -- '
                             'archived links rot by design). Mirrors the '
                             'shipped link_check default; ignored when '
                             'explicit files are named.')
    layout_mode = parser.add_mutually_exclusive_group()
    layout_mode.add_argument('--layout-only', action='store_true',
                             help='Check the tracked repository layout only.')
    layout_mode.add_argument('--no-layout-check', action='store_true',
                             help='Skip the repository layout check. For a '
                                  '--root that is not a Cairn tree (a test '
                                  'fixture); the default keeps the check.')
    args = parser.parse_args(argv)

    root = args.root.resolve() if args.root else repo_root()
    if not root.is_dir():
        print(f'check_cairn: root is not a directory: {root}', file=sys.stderr)
        return 2
    if args.layout_only or (not args.files and not args.no_layout_check):
        try:
            layout_errors = check_layout(root)
        except (RuntimeError, OSError, ValueError) as exc:
            print(f'check_cairn: layout check failed: {exc}', file=sys.stderr)
            return 2
        if layout_errors:
            for error in layout_errors:
                print(f'check_cairn: {error}', file=sys.stderr)
            return 1
        if args.layout_only:
            print('check_cairn: layout OK')
            return 0
    try:
        if args.files:
            selected = [f.resolve() for f in args.files]
            files = [f for f in selected if f.suffix == '.md']
        else:
            selected = None
            files = link_check.filter_sources(
                link_check.tracked_markdown(root), root,
                include_archives=args.include_archives,
            )
        review_sources = _review_id_sources(root, selected)
        home_hits = (None if args.no_content_scan else
                     _check_home_paths(root, selected))
    except RuntimeError as exc:
        print(f'check_cairn: Git read failed -- {exc}', file=sys.stderr)
        return 2
    if not args.no_content_scan:
        if home_hits is None:
            print('check_cairn: the home-path check could not run (no usable '
                  'home folder); the release check needs one.',
                  file=sys.stderr)
            return 2
        for hit_path, line in home_hits[:_HOME_HITS_SHOWN]:
            print(f'  {ascii(hit_path)}:{line}: [home-path] the committer\'s '
                  'home folder; write ~ instead', file=sys.stderr)
        if len(home_hits) > _HOME_HITS_SHOWN:
            print(f'  ... and {len(home_hits) - _HOME_HITS_SHOWN} more',
                  file=sys.stderr)
        if home_hits:
            print(f'check_cairn: {len(home_hits)} home-path hit(s).',
                  file=sys.stderr)
    home_failed = bool(home_hits)
    if not files and not review_sources:
        print('check_cairn: no Markdown files found.', file=sys.stderr)
        return 2

    config = link_check.load_scanner_config(root)
    review_warnings = _review_id_warnings(root, review_sources, config)
    for warning in review_warnings:
        print(f'check_cairn: warning: {warning.source}:{warning.line}: '
              f'temporary review ID {warning.identifier}; use a durable '
              'description or a narrow review_ids exception', file=sys.stderr)
    if review_warnings:
        print(f'check_cairn: {len(review_warnings)} advisory review-ID '
              'warning(s); exit status is unchanged.', file=sys.stderr)

    # Explicit module Python can receive the advisory scan without entering
    # Markdown checks; unsupported inputs still take the diagnostic above.
    if not files:
        return 1 if home_failed else 0

    result = check_tree(
        root, files, check_external=args.check_external,
        content_scan_enabled=not args.no_content_scan,
        allow_hosts=set(args.allow_hosts or []),
        scanner_config=config,
    )

    for flag in result.flags:
        try:
            rel = flag.file.resolve().relative_to(root)
        except ValueError:
            rel = flag.file
        print(f'  {rel}:{flag.line}: [{flag.kind}] {flag.message}',
              file=sys.stderr)

    ext = (f'; {result.external_links} external link(s) not probed'
           if not args.check_external and result.external_links else '')
    if result.flags:
        print(f'check_cairn: {len(result.flags)} issue(s) across '
              f'{result.files_scanned} file(s){ext}.', file=sys.stderr)
        return 1
    if home_failed:
        return 1
    print(f'check_cairn: OK -- {result.files_scanned} Markdown file(s) '
          f'scanned; no issues{ext}.')
    return 0


if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
