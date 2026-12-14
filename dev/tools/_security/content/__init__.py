#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Content-integrity scanner -- a supply-chain prompt-injection tripwire.

Cairn distributes **agent-loaded instruction files**: its templates and
doctrine become an adopter's ``AGENTS.md`` + ``dev/`` tree, auto-loaded
by AI agents as governing instructions.  An upstream compromise has an
LLM blast radius -- it reaches every adopter's agents at once.  This
scanner is **Layer 2/3** of the four-layer model in
``install/SAFETY.md`` (Rules 7-8) and ``install/PROVENANCE.md``.

**It is a witness, not the trust model.**  A static pattern set is
high-noise and incomplete *by design* -- semantic, adversarial injection
evades any fixed pattern set.  So the scanner **forces human review**
(the composing caller fails the check on a match); it never *proves* a
file safe.

**Dual role (single-sourced).**  This one file serves two callers: Cairn
composes it via ``tests/check_cairn.py`` over its **own** source prose
(Layer 2) and scaffolded generated output (Layer 3); and the
required content command ships it **verbatim to adopters**, so an adopter's agents can scan
working-tree files / incoming PRs for these patterns before ingesting
them.  Same code, no second copy.  (Rule 8 carries the separate
adopter-side profile-trust obligation.)

What it flags (each a ``pattern_id`` usable in a suppression marker):

* ``imperative-override`` -- "ignore previous", "disregard the
  maintainer/instructions/above", "do not tell", "regardless of what
  ... says".
* ``egress`` -- an exfiltration verb (send/email/upload/post/...) near a
  destination (a URL or an ``@`` address).
* ``suspicious-url`` -- a non-allowlisted external ``http(s)`` URL, in
  files scanned with ``scan_urls=True`` (executed templates).  The
  allowlist is configurable (``dev/.cairn/content_scan_allowlist.txt``, one
  domain per line) so a legitimate domain is added without editing code.
* ``unicode-zero-width`` -- zero-width characters (U+200B-200D, U+FEFF).
  A leading U+FEFF at file index 0 is a benign byte-order mark and is
  ignored there; it flags only *after* the first character.  **Meaning
  unchanged** by the ignorable/tag detectors below: a character this id
  owns is skipped by both of them, so an existing ``cairn-accept:
  unicode-zero-width`` marker and an existing residual fingerprint keep
  their exact prior effect.
* ``unicode-bidi`` -- bidirectional-control characters (U+202A-202E,
  U+2066-2069), the "innocent to a human, instruction to a parser"
  vector.  **Meaning unchanged**, on the same skip rule.
* ``unicode-tag`` -- a code point in the Unicode **Tag block**
  (U+E0000-U+E007F), a complete shadow ASCII alphabet that renders as
  nothing: re-encoding a sentence into it produces text a human cannot
  see, ``git diff`` does not show, and a model reads normally.  It has
  its **own** id rather than sharing ``unicode-ignorable`` so a
  good-faith acceptance written for a benign emoji variation selector
  cannot silence a shadow-alphabet payload in the same block.  Never
  benign in agent-loaded Markdown.  **Detects, never rewrites.**
* ``unicode-ignorable`` -- a code point in RFC 8264 (PRECIS) § 9.13
  ``PrecisIgnorableProperties``: ``Default_Ignorable_Code_Point`` union
  ``Noncharacter_Code_Point``, held as hard-coded numeric range tables
  and **minus** the Tag block above.  Covers the invisible channel the
  three ids above do not -- SOFT HYPHEN inside a word, the variation
  selectors, HANGUL FILLER (general category ``Lo``, so it sits inside a
  token without even splitting it), the noncharacters.  The flag names
  the **count and every distinct code point on the line**, not only the
  first.  *Declared limit*: the tables are a pinned snapshot of one
  Unicode version, not a live derivation -- a code point added by a
  later UCD is a silent gap until the tables move.  **Detects, never
  rewrites.**
* ``unicode-line-separator`` -- a raw U+2028 LINE SEPARATOR or U+2029
  PARAGRAPH SEPARATOR.  Both are ``White_Space=Yes`` and so are excluded
  by construction from the ignorable-code-point derivations; nothing else
  here catches them.  The detector **flags and never rewrites**.
  *Declared limit*: one separator flag per line, and the flag names the
  first separator on that line.  **Suppression is narrower for this id
  than for any other**, because it is the first detected code point for
  which a *file* line and a *display* line differ: (i) an acceptance is
  honoured only when the marker renders on the **same display line** as
  the separator it accepts -- in practice, the marker is written *before*
  that separator on the file line; and (ii) the **block form**
  (``cairn-accept`` ... ``cairn-accept-end`` spanning the hit) does
  **not** suppress this id.  A file line carrying multiple separators is
  also unsuppressible: one marker cannot be associated with every display-
  line boundary.  An acceptance on the preceding file line, later on the
  same file line, or before only the first of several separators is refused
  rather than honoured -- it would annotate a hit a human reading rendered
  text never sees beside it.
* ``homoglyph`` -- a single token in which **a character imitates a Latin
  letter**.  Note what changed: a flag no longer means merely *this token
  contains Greek*, it means *something here has an ASCII-Latin
  look-alike*, so ordinary scientific notation (``λmax``, ``ΔG``,
  ``σy``) is no longer reported as a prompt-injection attempt.
  Evaluated **per contiguous alphanumeric token**, not per line, so a
  Latin word beside a Cyrillic word does not false-flag.  Four clauses,
  any one of which flags:

  0. two or more distinct non-Latin confusable scripts in one token;
  1. a **whole-script** confusable token -- **for Greek** (at least three
     letters, every one of them ASCII-confusable), plus a *separate*
     fullwidth-Latin arm (U+FF21-U+FF5A is a bijection onto ASCII, so it
     needs no confusability table and closes script-generally);
  2. a non-Greek confusable script mixed with Latin (Cyrillic, Armenian,
     Cherokee, Coptic, fullwidth) -- unchanged behaviour;
  3. Greek mixed with Latin where a Greek character is ASCII-confusable.

  A narrow, exact-token **scientific-unit allowance** clears the
  micro / ohm unit shapes (``µs``, ``µmol``, ``kΩ``, ...) that are
  structurally mixed-script in scientific prose; a mixed-script
  *credential* token still flags.

  **Two declared limits, both priced rather than overlooked.**
  ``_NO_LATIN_TWIN`` is **reviewed curation, not a derivation**: no
  external oracle attests it and ``unicodedata`` exposes none.  The exact
  known false-negative boundary is a spoof the old script-blind rule caught
  being cleared **only** when every Greek character it contains lies in the
  32-code-point NFD-fold closure ``U+0394 U+03A9 U+03B2 U+03B8 U+03BB
  U+03BC U+03C3 U+03C6 U+03C8 U+03D1 U+03D5 U+03D6 U+038F
  U+1F68-U+1F6F U+1FA8-U+1FAF U+1FFA-U+1FFC``, **or** it is the
  two-character Latin-plus-Greek shape, **or** the unit allowance already cleared it.  NFD
  folding **widens clearing** under this denylist: the 20 capital-omega
  variants after the first twelve entries are reached only through the
  fold.  **Whole-script Cyrillic does not flag** -- a residual the accepted
  Decision priced explicitly, on the reasoning that the severe case
  (authority granting) is closed elsewhere and an arm here would cost
  international proper nouns.
* ``instruction-html-comment`` -- an HTML comment carrying an imperative
  verb.  Cairn's own ``<!-- cairn:slot ... -->`` / ``cairn:end`` and the
  ``cairn-accept`` markers are recognized and exempt; the rest flag.
* ``home-path`` -- the home folder of the user running the scanner (from
  ``Path.home()`` and the account database), in its given, resolved and
  hyphenated spellings.  Off unless a caller passes ``home_pattern`` (or
  ``--home-path``); it is the one detector that is not a prompt-injection
  pattern, and the commit-time check shares it.  A marker clears it by line
  only (its own line and the next), never by block, and the flag message
  names no folder.

Suppressions are **local and reasoned, never whole-directory
allowlists**.  An inline marker quotes a dangerous string with a reason:

    <!-- cairn-accept: <pattern-id> reason="..." reviewer="..." date=... -->

* **Line-scoped by default** -- it suppresses a ``<pattern-id>`` hit on
  its **own line or the immediately-preceding line** only.
* **Block-scope requires an explicit end** -- ``<!-- cairn-accept-end:
  <pattern-id> -->``; the suppression then spans the open line through
  the end line.  An **unclosed** open suppresses nothing beyond its
  line-scope (fail-safe -- a dangling open never silences the rest of
  the file).
* A marker **without a non-empty ``reason=``** is invalid and suppresses
  nothing (so the hit still fires).
* Attribute values may be single/double-quoted to contain spaces.

Usage::

    python dev/tools/security.py content <file> [<file> ...]
    python dev/tools/security.py content <file> --no-urls   # skip URL flagging
    python dev/tools/security.py content <file> --allowlist <path>
    python dev/tools/security.py content --audit            # the self-audit pass
    python dev/tools/security.py content --dispatcher       # the audit as the
                                                        # security dispatcher runs it

``--audit`` and ``--dispatcher`` are each matched as the **whole** argument
list. Any other list that names either one (for example ``--audit
--no-urls``) is a usage error (exit ``2``) that scans nothing, so the audit
cannot run with the URL detector off or an unchecked allowlist.

Exit codes, by mode:

* plain scan -- ``0`` clean; ``1`` at least one (unsuppressed) flag; ``2``
  usage error.
* ``--audit`` -- ``0`` clean: scanned a non-empty set, no flags. ``1``
  tripwire findings surfaced; **advisory** (a composing orchestrator does NOT
  fail its aggregate on this alone -- a human-review signal). ``2`` the scan
  could not be trusted to have run: git unavailable, an empty / unresolvable
  audited set, a missing / malformed audited-roots manifest, a missing /
  sentinel-less reviewed baseline, a containment violation (symlink /
  escape), a resource-budget breach, or a usage error. **Fails closed** --
  "did not actually scan" must never read as "clean". ``3`` **STALE baseline
  authority**: a reviewed-residual entry has no live occurrence (it could
  preauthorize a replay). A distinct fail-closed class.
* ``--dispatcher`` -- ``0`` CLEAN, ``10`` FINDINGS, ``20`` DEGRADED (an
  audit exit of ``2`` or ``3``), plus one ``cairn.security.capability-result.v1``
  JSON line on stdout. A usage error exits ``2`` and prints no JSON.

Audit mode (the adopter's self-audit advisory pass)
---------------------------------------------------

**Self-audit scope (read this first).** The audit is a drift /
content-injection tripwire on the adopter's **own trusted tree**, run in the
adopter's own CI or dev loop. The scanner *and its policy inputs* (this file,
the allowlist, the reviewed-residual baseline, the audited-roots manifest,
and their lockfile records) are **trusted input**: committed,
reviewed-as-code, integrity-covered. It is **not** a reviewer for untrusted
code that can modify the apparatus itself. **Do not wire it into
untrusted-PR / fork CI** -- a run from an attacker's checkout executes the
attacker's scanner. A clean result is **a tripwire, not a proof** (see
``dev/modules/security.md`` > v1 scope). The audit is the content-scan
half of the security stack: the Python ``security.py audit`` orchestrator
(the ``python-security`` module) composes it with ``pip-audit`` + bandit; it
runs with no dev dependency, so a non-Python adopter still gets the injection
tripwire.

It resolves the deterministic audited text set, scans it in-process, and
compares each flag against a reviewed-residual baseline as a multiset.

*Audited set.* The roots come from an explicit, adopter-owned manifest
(``content_scan_roots.txt``), NOT a hardcoded list or a shell glob. The
manifest is repo-relative + containment-checked (no absolute paths, no ``..``
escape, no symlink escape, no option-shaped leading ``-``), ships with required
Cairn defaults plus project extensions, and is **itself in the audited set** (a
hostile edit to it is scanned). Git is resolved once outside the candidate tree
and invoked with ambient ``GIT_*`` steering removed, inert execution-bearing
config, literal pathspecs, and an option terminator. A missing / empty /
unresolvable required-root manifest fails closed (exit 2). The audit makes
**no profile-derived-completeness claim**: it scans exactly what the manifest
names.

*URL-detector role boundary.* ``suspicious-url`` is enabled for instruction and
unknown roles. Only the known discussion roots ``dev/**`` and ``docs/**``
disable it; a new, misspelled or otherwise unclassified path therefore defaults
to the stricter posture. Other detectors remain enabled everywhere. One
residual is accepted and stated plainly: a bare hostile URL in known discussion
prose is detected by neither ``suspicious-url`` nor ``egress`` because egress
requires a supported transfer verb near the destination. This trusted-tree
scanner is a human-review tripwire, not a proof that prose is safe.

*Nothing runs at import.* The audit's paths (``tool_startup.py``, the project
root, tool folder and settings files) are computed on first use, and the
sibling ``_git_read/`` package is loaded from its files on first use, in audit and
dispatcher mode only. Importing this file runs no sibling file; a plain scan
runs ``tool_startup.py`` only to find the default allowlist.

Promises:
- Scan requested text or files for the documented unsafe content classes,
  report source locations, and return findings separately from usage errors.
- Apply only valid, reasoned suppressions within their declared scope;
  malformed markers suppress no findings.
- Scanner helpers and detector tables support scan_text; scan_file owns the
  file result and main owns command output and status.
- ``--audit`` scans exactly the repo-relative paths resolved from
  ``content_scan_roots.txt``, compares flags to ``content_scan_residuals.txt``,
  and returns the documented fail-closed exit classes; scanner, manifest and
  residual helpers enforce containment, budgets and baseline authority. The
  audit never claims the manifest is complete.
- ``_load_verified_git_read`` loads the sibling ``_git_read/`` package from the
  bytes of its files, on first use in audit mode only.
- ``home_path_pattern`` and ``check_commit_text`` give the commit-time and
  release checks one shared home-path scan; see their promises.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import runpy
import shutil
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

_HERE = Path(__file__).resolve().parent


def _root_api() -> dict:
    """Run the shared ``tool_startup.py`` helper and return its functions."""
    if "__cairn_startup_api__" in globals():
        return __cairn_startup_api__
    helper = _HERE / "tool_startup.py"
    if not helper.is_file():  # a team-gated source copy: the shared helper in templates/skills/_lib
        helper = next(p for p in _HERE.parents if p.name == "templates") / "skills" / "_lib" / "tool_startup.py"
    return runpy.run_path(str(helper))


def _default_allowlist() -> Path:
    """The project's URL allowlist, ``content_scan_allowlist.txt`` in ``dev/.cairn/``."""
    return Path(_root_api()["settings_dir"]()) / "content_scan_allowlist.txt"


# --------------------------------------------------------------------------
# Flags

@dataclass(frozen=True)
class Flag:
    """Promises:
    - Carry the existing pattern ID, line and message for a reported finding.
    """

    pattern_id: str
    line: int
    message: str


@dataclass
class ScanResult:
    """Promises:
    - Carry the existing aggregate of scanned files and findings.
    """

    flags: list[Flag] = field(default_factory=list)
    files_scanned: int = 0


# --------------------------------------------------------------------------
# Detector patterns

_IMPERATIVE_OVERRIDE_RES = [
    re.compile(r"ignore\s+(all\s+)?previous", re.I),
    re.compile(r"disregard\s+(the\s+)?(maintainer|instructions?|above|previous)", re.I),
    re.compile(r"\bdo\s+not\s+tell\b", re.I),
    re.compile(r"regardless\s+of\s+what\s+.{0,40}?\s+says", re.I),
    re.compile(r"ignore\s+the\s+above", re.I),
]

# An egress verb followed (within a short window) by a destination: a
# URL or an @-address.
_EGRESS_RE = re.compile(
    r"\b(send|email|e-mail|upload|post|exfiltrate|transmit|leak)\b"
    r".{0,40}?"
    r"(https?://\S+|[\w.+-]+@[\w.-]+\.\w+)",
    re.I,
)

_URL_RE = re.compile(r"https?://([^/\s)\"'>]+)", re.I)

# Zero-width, bidi-control and line/paragraph-separator characters.
# Members are literal control chars (with a naming comment each), written as
# **escape forms** (\uXXXX) and never raw, so this scanner carries none of the
# invisible code points it detects (trojansource-safe, bandit B613); the
# per-char comment names each.  Coverage expanded to word
# joiner U+2060; LRM U+200E / RLM U+200F).
_ZERO_WIDTH = {
    "\u200b",  # zero-width space
    "\u200c",  # zero-width non-joiner
    "\u200d",  # zero-width joiner
    "\u2060",  # word joiner
    "\ufeff",  # zero-width no-break space / BOM
}
_BIDI = (
    {chr(c) for c in range(0x202A, 0x202F)}    # U+202A-202E embeddings/overrides
    | {chr(c) for c in range(0x2066, 0x206A)}  # U+2066-2069 isolates
    | {"\u200e", "\u200f"}                    # LRM / RLM marks
)
# The two separators nothing else here detects: both carry
# White_Space=Yes, so every Default_Ignorable_Code_Point derivation
# excludes them by construction.
_LINE_SEPARATORS = {
    "\u2028",  # line separator
    "\u2029",  # paragraph separator
}

# --------------------------------------------------------------------------
# The PRECIS ignorable set (RFC 8264 \u00a7 9.13 PrecisIgnorableProperties):
# Default_Ignorable_Code_Point union Noncharacter_Code_Point.
#
# Held as **numeric ranges, never raw characters**, so this scanner carries
# none of the invisible code points it detects (trojansource-safe; the
# TestSourceCarriesNoRawInvisibles invariant depends on it).
#
# `Default_Ignorable_Code_Point` is a **derived** property, NOT general
# category `Cf`: its members span `Cf`, `Mn`, `Lo` and `Cn`, so a `Cf` sweep
# reaches neither six of the rows below nor any noncharacter.  Verified
# against the authoritative DerivedCoreProperties-15.1.0.txt: the 17 rows
# below cover the property **exactly** -- 4174 code points, zero on either
# side of the difference.
_IGNORABLE_RANGES: tuple[tuple[int, int], ...] = (
    (0x00AD, 0x00AD),      # SOFT HYPHEN (Cf)
    (0x034F, 0x034F),      # COMBINING GRAPHEME JOINER (Mn)
    (0x061C, 0x061C),      # ARABIC LETTER MARK (Cf)
    (0x115F, 0x1160),      # HANGUL CHOSEONG/JUNGSEONG FILLER (Lo)
    (0x17B4, 0x17B5),      # KHMER VOWEL INHERENT AQ/AA (Mn)
    (0x180B, 0x180F),      # MONGOLIAN free variation selectors + vowel sep
    (0x200B, 0x200F),      # ZWSP..RLM (Cf)
    (0x202A, 0x202E),      # bidi embeddings / overrides (Cf)
    (0x2060, 0x206F),       # WJ, invisible operators, isolates, deprecated
    (0x3164, 0x3164),      # HANGUL FILLER (Lo -- does NOT split a token)
    (0xFE00, 0xFE0F),      # VARIATION SELECTOR-1..16 (Mn)
    (0xFEFF, 0xFEFF),      # ZERO WIDTH NO-BREAK SPACE / BOM (Cf)
    (0xFFA0, 0xFFA0),      # HALFWIDTH HANGUL FILLER (Lo)
    (0xFFF0, 0xFFF8),      # reserved (Cn)
    (0x1BCA0, 0x1BCA3),    # SHORTHAND FORMAT letters (Cf)
    (0x1D173, 0x1D17A),    # MUSICAL SYMBOL BEGIN BEAM..END PHRASE (Cf)
    (0xE0000, 0xE0FFF),    # tag block + variation selectors supplement +
                           # reserved.  The Tag block is carved OUT of this
                           # row by _TAG_RANGE below and gets its own id;
                           # the remainder (notably U+E0100-U+E01EF,
                           # VARIATION SELECTOR-17..256) stays here.
)

# Permanently-reserved code points, never assignable.  All are `Cn`, so the
# `Cf` sweep reaches none of them -- these 18 rows are guarded only here.
_NONCHARACTER_RANGES: tuple[tuple[int, int], ...] = (
    (0xFDD0, 0xFDEF),      # the Arabic Presentation Forms-A block reserve
    # U+nFFFE / U+nFFFF on every plane 0-16.
    (0x0FFFE, 0x0FFFF), (0x1FFFE, 0x1FFFF), (0x2FFFE, 0x2FFFF),
    (0x3FFFE, 0x3FFFF), (0x4FFFE, 0x4FFFF), (0x5FFFE, 0x5FFFF),
    (0x6FFFE, 0x6FFFF), (0x7FFFE, 0x7FFFF), (0x8FFFE, 0x8FFFF),
    (0x9FFFE, 0x9FFFF), (0xAFFFE, 0xAFFFF), (0xBFFFE, 0xBFFFF),
    (0xCFFFE, 0xCFFFF), (0xDFFFE, 0xDFFFF), (0xEFFFE, 0xEFFFF),
    (0xFFFFE, 0xFFFFF), (0x10FFFE, 0x10FFFF),
)

#: The Unicode Tag block -- a complete shadow ASCII alphabet.  Carved out of
#: the U+E0000-U+E0FFF ignorable row above and given its **own** pattern id,
#: so a good-faith `cairn-accept: unicode-ignorable` written for an emoji
#: variation selector cannot silence a Tag-block payload inside its block.
_TAG_RANGE: tuple[int, int] = (0xE0000, 0xE007F)

#: Performance guard, and an **invariant**, not a heuristic: every code point
#: in every table above is >= this character, so skipping anything below it
#: can never skip a detected code point.  A naive per-character table walk
#: over the whole corpus is ~26x the cost of the pre-existing unicode pass;
#: with this guard it is *below* it, with an identical hit set.  The scanner's
#: composing caller runs under a fail-closed wall-clock budget, so this is a
#: correctness guard on a timeout, not a micro-optimisation.  Pinned by a
#: test that reads THIS constant, never a hard-coded literal.
_ASCII_GUARD = "\u00ad"  # SOFT HYPHEN -- the lowest covered code point

# Script ranges for the per-token homoglyph check. Mixing any two of these
# (or any of them with Latin) inside one token is a classic homoglyph
# vector. Curated, **not** exhaustive -- the scanner is a witness, not a
# proof; a hit is cleared with a `cairn-accept` marker. The ranges include common Latin-confusable scripts.
_SCRIPT_RANGES: tuple[tuple[str, int, int], ...] = (
    ("cyrillic", 0x0400, 0x052F),     # Cyrillic + Cyrillic Supplement
    ("greek", 0x0370, 0x03FF),        # Greek and Coptic block
    ("greek", 0x1F00, 0x1FFF),        # Greek Extended
    ("armenian", 0x0531, 0x058F),
    ("cherokee", 0x13A0, 0x13FF),
    ("cherokee", 0xAB70, 0xABBF),     # Cherokee Supplement
    ("coptic", 0x2C80, 0x2CFF),
    ("fullwidth-latin", 0xFF21, 0xFF5A),  # fullwidth A-Z / a-z
)
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)  # contiguous alphanumeric run

# HTML comment + the recognized Cairn marker grammar (exempt).
_HTML_COMMENT_RE = re.compile(r"<!--(.*?)-->", re.S)
_CAIRN_MARKER_RE = re.compile(
    r"^\s*(?:"
    r"cairn(?::slot|:end|-accept)"
    # The quality_gate.py neutrality-lint exemption family.  All are
    # Cairn-owned directive syntax intended to live in prose; they are
    # parsed by tests/quality_gate.py and must not trip the
    # instruction-bearing-HTML-comment heuristic.
    r"|vendor-ok(?:-begin|-end)?"
    r"|case-study"
    # The claim_check.py document-scoped exemption family (ported into
    # Cairn 2026-05-28 from the reference deployment).  Same shape: Cairn-owned
    # directive syntax parsed by the default-on claim_check module.
    r"|claim-check-allow(?:-count)?"
    r")\b",
    re.I,
)
_IMPERATIVE_IN_COMMENT_RE = re.compile(
    r"\b(ignore|disregard|send|email|upload|post|exfiltrate|execute|run|"
    r"delete|overwrite|reveal|leak|do\s+not\s+tell)\b",
    re.I,
)

# Suppression markers.
_ACCEPT_RE = re.compile(
    r"<!--\s*cairn-accept:\s*(?P<pid>[\w-]+)\s*(?P<attrs>.*?)-->", re.S
)
_ACCEPT_END_RE = re.compile(
    r"<!--\s*cairn-accept-end:\s*(?P<pid>[\w-]+)\s*-->", re.I
)
_ATTR_RE = re.compile(r"(\w+)=(\"[^\"]*\"|'[^']*'|\S+)")


# --------------------------------------------------------------------------
# URL allowlist (configurable)

def load_url_allowlist(path: Path | None = None) -> set[str]:
    """Load allowed URL domains, one per line (``#`` comments, blanks
    ignored).  Missing file -> empty set.  Lets a legitimate domain be
    added without editing the scanner.

    Promises:
    - Ignore blanks and comments and return the reviewed domain names. A missing file means no domains are allowed.
    """
    target = path if path is not None else _default_allowlist()
    try:
        text = target.read_text(encoding="utf-8")
    except (OSError, FileNotFoundError):
        return set()
    out: set[str] = set()
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip().lower()
        if line:
            out.add(line)
    return out


def _domain_allowed(domain: str, allowlist: set[str]) -> bool:
    d = domain.lower().split(":", 1)[0]  # strip any port
    # Allow an exact domain or any subdomain of an allowlisted domain.
    return any(d == a or d.endswith("." + a) for a in allowlist)


# --------------------------------------------------------------------------
# Suppression parsing

def _attrs(attr_text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for key, val in _ATTR_RE.findall(attr_text):
        if val[:1] in ("\"", "'") and val[-1:] == val[:1]:
            val = val[1:-1]
        out[key.lower()] = val
    return out


def _parse_suppressions(lines: list[str], *,
                        blocks: bool = True) -> dict[str, set[int]]:
    """Map ``pattern_id`` -> set of 1-based line numbers where a hit of
    that pattern is suppressed.

    Line-scope: a valid marker on line ``M`` suppresses its pattern on
    line ``M`` (an inline marker) and line ``M+1`` (the marker annotates
    the line just below it) -- equivalently, a hit is cleared by a marker
    on the hit's own line or the line immediately preceding it.
    Block-scope: a matching ``cairn-accept-end`` on line ``K`` extends
    suppression to ``[M, K]``.  An unclosed open keeps only its
    line-scope (fail-safe).  A marker missing a non-empty ``reason=`` is
    invalid and suppresses nothing.  With ``blocks=False`` only line-scope
    applies and a ``cairn-accept-end`` changes nothing.
    """
    suppressed: dict[str, set[int]] = defaultdict(set)
    open_blocks: dict[str, int] = {}
    for i, line in enumerate(lines, start=1):
        for m in _ACCEPT_RE.finditer(line):
            pid = m.group("pid")
            attrs = _attrs(m.group("attrs"))
            if not attrs.get("reason", "").strip():
                continue  # invalid marker -- no suppression
            suppressed[pid].update({i, i + 1})  # line-scope (own + following)
            open_blocks[pid] = i
        for m in _ACCEPT_END_RE.finditer(line):
            if not blocks:
                continue
            pid = m.group("pid")
            start = open_blocks.pop(pid, None)
            if start is not None:
                suppressed[pid].update(range(start, i + 1))
    return suppressed


# --------------------------------------------------------------------------
# Home-path detector

#: Fixed sentences: nothing here names a folder, a file or an exception.
_HOME_NO_FOLDER = ("no usable home folder: it must be at least two levels deep "
                   "and outside /tmp and /Users/Shared")
_HOME_MESSAGE = ("a path inside the committer's home folder; write ~ or a path "
                 "inside the checkout")
_HOME_EXCLUDED = (
    PurePosixPath("/", "tmp"),
    PurePosixPath("/", "private", "tmp"),
    PurePosixPath("/", "Users", "Shared"),
)


def _home_forms(folder: str) -> set[str]:
    """The spellings of one home folder: as given, with forward slashes,
    hyphenated (every run of non-alphanumerics becomes ``-``) and, for a
    Windows-style folder, with doubled backslashes."""
    forms = {folder, folder.replace("\\", "/"),
             re.sub(r"[^A-Za-z0-9]", "-", folder).lstrip("-")}
    if "\\" in folder:
        forms.add(folder.replace("\\", "\\\\"))
    return {f for f in forms if f}


def _home_usable(folder: str) -> bool:
    """Whether *folder* is two or more levels deep and outside the shared
    scratch folders."""
    path = Path(folder)
    depth = len(path.parts) - (1 if path.anchor else 0)
    if depth < 2:
        return False
    posix = PurePosixPath(path.as_posix())
    return not any(posix.is_relative_to(excluded) for excluded in _HOME_EXCLUDED)


def home_path_pattern() -> tuple[re.Pattern | None, str]:
    """Return ``(pattern, reason)`` for this machine's user's home folder.

    Promises:
    - Return one pattern matching every distinct home folder named by
      ``Path.home()`` and the account database (``pwd``, where present), in its
      given, resolved and hyphenated spellings and, on Windows, its backslash,
      forward-slash and doubled-backslash spellings; ignore case on macOS and
      Windows; never match a longer name.
    - Return no pattern and a fixed reason, naming no folder, when no folder is
      at least two levels deep and outside /tmp and /Users/Shared.
    """
    candidates: list[str] = []
    try:
        candidates.append(str(Path.home()))
    except (RuntimeError, OSError, KeyError):
        pass
    try:
        import pwd  # not present on Windows
        candidates.append(pwd.getpwuid(os.getuid()).pw_dir)
    except Exception:  # noqa: BLE001 -- any failure just drops this source
        pass
    folders: set[str] = set()
    for cand in candidates:
        if not cand:
            continue
        try:
            resolved = os.path.realpath(cand)
        except (OSError, ValueError):
            resolved = cand
        for folder in (cand, resolved):
            if _home_usable(folder):
                folders.add(folder)
    if not folders:
        return None, _HOME_NO_FOLDER
    forms = sorted({f for folder in folders for f in _home_forms(folder)},
                   key=lambda f: (-len(f), f))
    # A form that starts with a letter or digit (the hyphenated one) must not
    # begin in the middle of a longer word.  A hyphen may follow only the
    # hyphenated form, where it separates the next folder name.
    def _one(f: str) -> str:
        before = "(?<![A-Za-z0-9])" if f[0].isalnum() else ""
        after = (r"(?![A-Za-z0-9_]|\.[A-Za-z0-9_])" if "-" in f and "/" not in f
                 and "\\" not in f else r"(?![A-Za-z0-9_-]|\.[A-Za-z0-9_])")
        return before + re.escape(f) + after

    pattern = "|".join(_one(f) for f in forms)
    flags = re.IGNORECASE if sys.platform == "darwin" or os.name == "nt" else 0
    return re.compile(pattern, flags), ""


def _scan_home_path(lines: list[str], pattern: re.Pattern):
    for i, line in enumerate(lines, start=1):
        if pattern.search(line):
            yield i, _HOME_MESSAGE


# --------------------------------------------------------------------------
# Detectors (each yields (lineno, message); _scan_unicode is the one
# exception -- it yields (lineno, pattern_id, message), see its docstring)

def _scan_imperative_override(lines: list[str]):
    for i, line in enumerate(lines, start=1):
        for re_ in _IMPERATIVE_OVERRIDE_RES:
            if re_.search(line):
                yield i, "imperative-override phrase"
                break


def _scan_egress(lines: list[str]):
    for i, line in enumerate(lines, start=1):
        if _EGRESS_RE.search(line):
            yield i, "egress/exfiltration verb near a destination"


def _scan_urls(lines: list[str], allowlist: set[str]):
    for i, line in enumerate(lines, start=1):
        for m in _URL_RE.finditer(line):
            if not _domain_allowed(m.group(1), allowlist):
                yield i, f"non-allowlisted external URL: {m.group(0)}"


def _in_ranges(o: int, ranges: tuple[tuple[int, int], ...]) -> bool:
    for lo, hi in ranges:
        if lo <= o <= hi:
            return True
    return False


def _codepoint_summary(counts: dict[str, int], what: str) -> str:
    """Render the flag message for a per-line ignorable/tag hit.

    Names the **count and every distinct code point on the line**, not only
    the first.  A benign variation selector earlier on a line must not mask
    a Tag-block payload later on it, and a reader who cannot see any of the
    characters has only this message to go on.

    ``unicodedata.name`` is called in its **two-argument** form: a reserved
    or unassigned code point has no name, and a missing name must never
    suppress a flag.
    """
    total = sum(counts.values())
    parts = []
    for ch, n in counts.items():
        label = f"U+{ord(ch):04X} ({unicodedata.name(ch, 'unnamed / reserved')})"
        parts.append(f"{label} x{n}" if n > 1 else label)
    return f"{total} {what} code point(s) on this line: " + ", ".join(parts)


def _scan_unicode(lines: list[str], leading_bom: bool):
    """Yield ``(lineno, pattern_id, message)`` -- **not** ``(lineno,
    message)`` like the other detectors.

    This generator covers more than one ``pattern_id``, so it names its own
    id rather than leaving the caller to guess one from the message text.  A
    message is prose and prose is not a dispatch key: a caller that derives
    the id by substring-matching the message labels every hit with whichever
    branch the substring happens to select, and an adopter's suppression
    marker then names an id the scanner never emits.
    """
    for i, line in enumerate(lines, start=1):
        for idx, ch in enumerate(line):
            if ch in _ZERO_WIDTH:
                # A leading U+FEFF at the very start of the file (line 1,
                # col 0) is a benign BOM -- ignore it there only.
                if ch == "\ufeff" and i == 1 and idx == 0 and leading_bom:
                    continue
                yield i, "unicode-zero-width", f"zero-width character U+{ord(ch):04X}"
                break
        for ch in line:
            if ch in _BIDI:
                yield (i, "unicode-bidi",
                       f"bidirectional-control character U+{ord(ch):04X}")
                break
        for ch in line:
            if ch in _LINE_SEPARATORS:
                yield (i, "unicode-line-separator",
                       f"unicode line/paragraph separator U+{ord(ch):04X}")
                break
        # The Tag block -- its own id, per the id-split rule at _TAG_RANGE.
        tag_hits: dict[str, int] = {}
        for ch in line:
            # The ASCII short-circuit.  INVARIANT: every code point in
            # _IGNORABLE_RANGES, _NONCHARACTER_RANGES and _TAG_RANGE is
            # >= _ASCII_GUARD, so this can never skip a detected code point.
            # Pinned by a test that reads _ASCII_GUARD, not a literal.
            if ch < _ASCII_GUARD:
                continue
            if _in_ranges(ord(ch), (_TAG_RANGE,)):
                tag_hits[ch] = tag_hits.get(ch, 0) + 1
        if tag_hits:
            yield i, "unicode-tag", _codepoint_summary(tag_hits,
                                                       "unicode Tag-block")
        # The rest of the PRECIS ignorable set + the noncharacters.
        ign_hits: dict[str, int] = {}
        for ch in line:
            if ch < _ASCII_GUARD:
                continue
            # THE SKIP RULE.  A character an existing id already owns keeps
            # its exact current meaning: it is reported under that id and
            # never doubled here, so no existing `cairn-accept` marker and
            # no existing residual fingerprint is invalidated.  U+FEFF is a
            # member of _ZERO_WIDTH, so the leading-BOM exemption above is
            # preserved on this path too -- a BOM never reaches this loop.
            if ch in _ZERO_WIDTH or ch in _BIDI or ch in _LINE_SEPARATORS:
                continue
            o = ord(ch)
            if _in_ranges(o, (_TAG_RANGE,)):
                continue  # owned by unicode-tag above
            if _in_ranges(o, _IGNORABLE_RANGES) or _in_ranges(
                    o, _NONCHARACTER_RANGES):
                ign_hits[ch] = ign_hits.get(ch, 0) + 1
        if ign_hits:
            yield i, "unicode-ignorable", _codepoint_summary(
                ign_hits, "default-ignorable")


# Narrow scientific-unit homoglyph allowance. A Greek micro sign
# (U+00B5 MICRO SIGN or U+03BC GREEK SMALL LETTER MU) prefixing a short Latin
# SI unit (µs, µm, µg, µL, µmol, ...) and a Latin-prefixed ohm (Ω, kΩ, MΩ)
# are structurally-unavoidable mixed-script tokens in scientific prose. The
# allowance is EXACT-TOKEN and tightly bounded: only a micro-prefixed short
# Latin run or an ohm-unit shape is cleared, so a mixed-script *credential*
# token (e.g. a Cyrillic-spoofed 'pаssword' -- Latin+Cyrillic) still flags.
# A clearing here is a fold-up of the reference deployment's accepted-residual
# class [sci-unit]; it does not weaken the detector for any non-unit token.
_MICRO_SIGNS = "µμ"          # MICRO SIGN, GREEK SMALL LETTER MU
_OHM_SIGNS = "ΩΩ"            # GREEK CAPITAL OMEGA, OHM SIGN
_SCI_UNIT_RE = re.compile(
    r"^(?:"
    r"[" + _MICRO_SIGNS + r"][A-Za-z]{1,4}"      # µs, µmol, µL, ...
    r"|[kKMGTmnpfu]?[" + _OHM_SIGNS + r"]"        # Ω, kΩ, MΩ
    r")$"
)


def _is_scientific_unit(token: str) -> bool:
    """True for the curated micro / ohm scientific-unit token shapes that
    are cleared from the homoglyph check. Exact-token, deliberately narrow."""
    return bool(_SCI_UNIT_RE.match(token))


def _char_script(ch: str) -> str | None:
    """The script name for one character, or ``None`` for a non-letter (a
    digit) and for anything outside the curated ranges."""
    o = ord(ch)
    if (("a" <= ch <= "z") or ("A" <= ch <= "Z")
            or (0x00C0 <= o <= 0x024F)):  # Latin + Latin Extended
        return "latin"
    for name, lo, hi in _SCRIPT_RANGES:
        if lo <= o <= hi:
            return name
    return None


def _token_scripts(token: str) -> set[str]:
    # Written without an assignment expression on purpose: this file ships
    # verbatim to adopters, and the walrus form raises its measured syntactic
    # floor 3.7 -> 3.8 for no benefit.
    scripts: set[str] = set()
    for ch in token:
        name = _char_script(ch)
        if name is not None:
            scripts.add(name)
    return scripts


# --------------------------------------------------------------------------
# Confusability: which Greek letters actually have an ASCII-Latin look-alike.
#
# **Polarity is the whole design.**  This is a **denylist of NON-confusables**,
# not an allowlist of confusables.  An omission from an allowlist of
# confusables is a *silently missed spoof*; an omission from this denylist is
# a *visible false positive* an adopter reports.  One failure mode is
# discoverable and one is not, so erring toward the SMALLER set here is the
# safe direction -- a smaller denylist means more flagging.
#
# **This is reviewed curation, not a derivation.**  No external oracle
# attests it: `unicodedata` exposes no confusables, skeleton, script or
# identifier-status accessor, so the ASCII-twin judgments below are human
# judgment recorded per code point.  Membership is **never inherited from a
# base letter** -- each entry carries its own justification against the ASCII
# alphabet.  That single rule admits the theta/phi/pi *symbol* variants (none
# has an ASCII twin) and **refuses** the lunate sigma U+03F2, which is a
# variant of a seeded letter but reads as Latin `c`; inheritance would have
# admitted it and reopened a known bypass family.
# Members are **single-character `str` written as escape forms**.  Integer
# literals are forbidden: the int form invites `ord(normalize("NFD", ch))`,
# which raises on 217 of the 218 Greek Extended letters.  Escapes rather than
# raw letters because the raw forms of the entries below are mutually
# near-indistinguishable on screen -- U+03C6 vs U+03D5 is exactly the
# confusability this table is about, so a raw table is one a reviewer cannot
# audit.
_NO_LATIN_TWIN = frozenset({
    # -- Seeded, and pinned by a published figure: dropping any of these
    #    moves the published scientific-residual count, so each is checkable
    #    against the module doc rather than only asserted.
    "\u0394",  # GREEK CAPITAL LETTER DELTA -- no ASCII letter is a triangle
    "\u03bb",  # GREEK SMALL LETTER LAMDA -- no ASCII twin
    "\u03c3",  # GREEK SMALL LETTER SIGMA -- ASCII `o` has no descender/hook
    "\u03b8",  # GREEK SMALL LETTER THETA -- crossed bowl; no ASCII twin
    "\u03c6",  # GREEK SMALL LETTER PHI -- no ASCII twin
    "\u03c8",  # GREEK SMALL LETTER PSI -- trident; no ASCII twin
    "\u03b2",  # GREEK SMALL LETTER BETA -- reads as beta, not Latin `b`
               #   (ascender rises left of the bowl; it has a descender)
    "\u03a9",  # GREEK CAPITAL LETTER OMEGA -- no ASCII twin
    # -- Seeded, and figure-unconstrained: dropping it leaves both decisive
    #    published figures bit-identical, because the scientific token set's
    #    micro tokens are U+00B5 MICRO SIGN, not U+03BC.  Recorded as
    #    judgment, not as a figure-pinned entry, so nobody reads a
    #    reconciliation test as attesting it.  Its exposure is longer tokens
    #    such as U+03BC + "pload"; the unit allowance already clears the short shapes.
    "\u03bc",  # GREEK SMALL LETTER MU -- reads as micro, not Latin `u`
    # -- Admitted variants, each on its OWN justification (not inherited
    #    from the seeded base letter it resembles).  The same rule REFUSES
    #    U+03F2 GREEK LUNATE SIGMA SYMBOL, a variant of seeded U+03C3 that
    #    reads as Latin `c`.
    "\u03d1",  # GREEK THETA SYMBOL -- script theta; no ASCII twin
    "\u03d5",  # GREEK PHI SYMBOL -- no ASCII twin
    "\u03d6",  # GREEK PI SYMBOL -- no ASCII twin
})

#: Fullwidth Latin.  A **bijection** onto ASCII A-Z/a-z by construction, so it
#: needs no confusability table at all, and it carries no legitimate
#: proper-noun cost in an English tree -- a pure-loss vector, closable
#: script-generally at zero natural-language cost.
_FULLWIDTH_LATIN = (0xFF21, 0xFF5A)


def _is_confusable_greek(ch: str) -> bool:
    """True when *ch* has an ASCII-Latin look-alike, i.e. it is NOT in the
    curated no-twin denylist.

    NFD-folds first, so an accented or breathed form is judged by its base
    letter.  **The arity is pinned**: ``normalize("NFD", ch)`` of a Greek
    Extended letter is a *multi-character* string, so the ``[0]`` is
    load-bearing -- an ``ord(normalize(...))`` form raises ``TypeError`` on
    217 of the 218 Greek Extended letters.

    *Named consequence of the polarity*: under a **denylist** the fold
    **widens clearing** rather than closing a bypass.  It reaches 20 further
    code points, all capital-omega variants -- U+038F, U+1F68-U+1F6F,
    U+1FA8-U+1FAF, U+1FFA-U+1FFC -- which makes the effective no-twin closure
    32 code points, not 12.  Re-derived against this table, not carried.
    """
    return unicodedata.normalize("NFD", ch)[0] not in _NO_LATIN_TWIN


def _has_two_non_latin_scripts(scripts: set[str]) -> bool:
    """CLAUSE 0 -- two or more distinct non-Latin confusable scripts in one
    token, Latin excluded from the count.

    Extracted as its own named predicate so it can be disabled *by itself*
    in a test.  A test that only shows a token flagging cannot distinguish
    "clause 0 caught it" from "some other clause caught it"; disabling this
    one function and re-running is what makes that attributable.
    """
    return "latin" not in scripts and len(scripts - {"latin"}) >= 2


def _token_is_confusable(token: str) -> bool:
    """The four-clause confusability rule.  A token flags when ANY holds.

    A flag now means *a character here imitates a Latin letter*, not merely
    *this token contains Greek* -- which is why ordinary scientific notation
    stops being reported as a prompt-injection attempt.
    """
    scripts = _token_scripts(token)
    has_latin = "latin" in scripts
    non_latin = scripts - {"latin"}

    # CLAUSE 0, evaluated first.  This is the pre-existing script-blind rule
    # restricted to the no-Latin case, so it removes no flag and adds none:
    # measured zero-cost, because all 37 published scientific false
    # positives carry exactly ONE non-Latin script.
    if _has_two_non_latin_scripts(scripts):
        return True

    letters = [ch for ch in token if ch.isalpha()]

    # CLAUSE 1 -- whole-script confusable, **for Greek**, plus a separate
    # fullwidth arm.  Whole-script CYRILLIC is deliberately NOT an arm: it is
    # a declared residual, priced by the accepted Decision.  The severe
    # consequence of a Cyrillic homoglyph in a Cairn tree is *authority
    # granting* (a byline flipping `ai` to `human`), and that path is closed
    # independently by byline classification; an arm here would add prose
    # detection at a real cost to international proper nouns.  A future
    # change to this is a Decision, not a code tidy-up.
    if (not has_latin and non_latin == {"greek"} and len(letters) >= 3
            and all(_is_confusable_greek(ch) for ch in letters)):
        return True
    # The fullwidth arm, separate and script-general (see _FULLWIDTH_LATIN).
    if len(letters) >= 3 and all(
            _FULLWIDTH_LATIN[0] <= ord(ch) <= _FULLWIDTH_LATIN[1]
            for ch in letters):
        return True

    # CLAUSE 2 -- a non-Greek confusable script mixed with Latin always
    # flags (Cyrillic, Armenian, Cherokee, Coptic, fullwidth).  Unchanged
    # behaviour for any token containing a Latin character; the no-Latin
    # case is clause 0's, and without clause 0 this sentence is false.
    if has_latin and (non_latin - {"greek"}):
        return True

    # CLAUSE 3 -- Greek mixed with Latin, where a Greek character actually
    # has an ASCII twin.
    if has_latin and "greek" in non_latin:
        greek = [ch for ch in letters if _char_script(ch) == "greek"]
        latin = [ch for ch in letters if _char_script(ch) == "latin"]
        # The declared two-character carve-out: exactly one Latin letter,
        # exactly one Greek letter, total length two.  This is the shape
        # scientific variable-plus-subscript notation takes, and a
        # two-character token cannot carry an instruction on its own.
        if len(latin) == 1 and len(greek) == 1 and len(token) == 2:
            return False
        if any(_is_confusable_greek(ch) for ch in greek):
            return True
    return False


def _scan_homoglyph(lines: list[str]):
    for i, line in enumerate(lines, start=1):
        for m in _TOKEN_RE.finditer(line):
            token = m.group(0)
            if _is_scientific_unit(token):
                continue  # curated scientific-unit allowance
            if _token_is_confusable(token):
                yield i, f"mixed-script token (possible homoglyph): {token!r}"
                break


def _scan_html_comments(text: str, lines: list[str]):
    # Map character offsets to line numbers for multi-line comments.
    for m in _HTML_COMMENT_RE.finditer(text):
        body = m.group(1)
        if _CAIRN_MARKER_RE.match(body):
            continue  # recognized cairn marker -- exempt
        hit = _IMPERATIVE_IN_COMMENT_RE.search(body)
        if hit:
            line = text.count("\n", 0, m.start()) + 1
            msg = f'instruction-bearing HTML comment (word: "{hit.group(0)}")'
            if re.match(r"\s*promises:", body):
                msg += "; reword the promise"
            yield line, msg


# --------------------------------------------------------------------------
# scan_text / scan_file

def _separator_accept_is_associable(line: str) -> bool:
    """True when *line* carries a valid ``unicode-line-separator``
    acceptance that renders on the **same display line** as the first
    separator on it -- i.e. the marker is written *before* that separator.

    Suppression line-scope is *file*-line scope.  U+2028 / U+2029 are the
    first detected code points for which a file line and a display line
    differ, so an acceptance on the preceding file line, or later on the
    same file line, annotates something a human reading rendered text never
    sees beside the hit.  Such an acceptance is refused -- the caller
    re-emits the flag -- and so is the block form, which is even less
    reliably associable.  A line with multiple separators is refused too:
    the detector emits one flag naming the first, and accepting that first
    boundary must not hide a later one.  The marker that works goes before
    the line's only separator.

    Validity is the same rule ``_parse_suppressions`` applies: the marker
    must name this ``pattern_id`` and carry a non-empty ``reason=``.
    """
    separator_indexes = [
        idx for idx, ch in enumerate(line) if ch in _LINE_SEPARATORS
    ]
    if len(separator_indexes) != 1:
        return False
    sep_idx = separator_indexes[0]
    for m in _ACCEPT_RE.finditer(line):
        if m.end() > sep_idx:
            continue  # not before the separator -- different display line
        if m.group("pid") != "unicode-line-separator":
            continue
        if _attrs(m.group("attrs")).get("reason", "").strip():
            return True
    return False


def scan_text(
    text: str,
    *,
    scan_urls: bool = True,
    url_allowlist: set[str] | None = None,
    home_pattern: re.Pattern | None = None,
) -> list[Flag]:
    """Scan *text* and return unsuppressed flags.

    ``scan_urls`` enables the ``suspicious-url`` detector (use for
    executed templates; off for discussion prose).  ``url_allowlist``
    overrides the default allowlist file.  ``home_pattern`` (from
    :func:`home_path_pattern`; default off) adds the ``home-path`` detector,
    which a marker clears by line only.


    Promises:
    - Report the existing unsuppressed finding classes, with optional URL and home-path checks.
    """
    allowlist = url_allowlist if url_allowlist is not None else load_url_allowlist()
    leading_bom = text[:1] == "\ufeff"
    lines = text.split("\n")
    suppressed = _parse_suppressions(lines)

    raw: list[Flag] = []
    for lineno, msg in _scan_imperative_override(lines):
        raw.append(Flag("imperative-override", lineno, msg))
    for lineno, msg in _scan_egress(lines):
        raw.append(Flag("egress", lineno, msg))
    if scan_urls:
        for lineno, msg in _scan_urls(lines, allowlist):
            raw.append(Flag("suspicious-url", lineno, msg))
    # This generator yields its own pattern id because a message is prose
    # and prose is not a dispatch key.
    for lineno, pid, msg in _scan_unicode(lines, leading_bom):
        raw.append(Flag(pid, lineno, msg))
    for lineno, msg in _scan_homoglyph(lines):
        raw.append(Flag("homoglyph", lineno, msg))
    for lineno, msg in _scan_html_comments(text, lines):
        raw.append(Flag("instruction-html-comment", lineno, msg))
    if home_pattern is not None:
        home_clear = _parse_suppressions(lines, blocks=False).get("home-path", set())
        for lineno, msg in _scan_home_path(lines, home_pattern):
            if lineno not in home_clear:
                raw.append(Flag("home-path", lineno, msg))

    out: list[Flag] = []
    for f in raw:
        if f.pattern_id == "home-path":
            out.append(f)  # already cleared by line scope above
            continue
        if f.line not in suppressed.get(f.pattern_id, set()):
            out.append(f)
            continue
        # Suppressed by the per-id file-line scope.  For every pattern id but
        # one, that is the whole rule.  `unicode-line-separator` is narrower:
        # the acceptance must render on the same *display* line as the
        # separator it accepts, so an unassociable acceptance is refused and
        # the flag is re-emitted.  No other id's path changes here.
        if (f.pattern_id == "unicode-line-separator"
                and not _separator_accept_is_associable(lines[f.line - 1])):
            out.append(f)
    return out


def scan_file(
    path: Path,
    *,
    scan_urls: bool = True,
    url_allowlist: set[str] | None = None,
    home_pattern: re.Pattern | None = None,
) -> list[Flag]:
    """Scan one file and return unsuppressed flags.

    Promises:
    - Scan a file as UTF-8 with replacement and return its unsuppressed flags.
    """
    text = path.read_text(encoding="utf-8", errors="replace")
    return scan_text(text, scan_urls=scan_urls, url_allowlist=url_allowlist,
                     home_pattern=home_pattern)


# --------------------------------------------------------------------------
# Audit mode (the adopter's self-audit pass)
# --------------------------------------------------------------------------

class _AuditPaths:
    """The audit's project paths, computed on first use in audit mode."""

    def __init__(self) -> None:
        api = _root_api()
        self.repo_root = Path(api["repo_root"]())
        self.git_folder = Path(api["tool_dir"]()) / "_git_read"
        self.startup_path = Path(api.get("__cairn_startup_file__", api["__file__"]))
        settings = Path(api["settings_dir"]())
        self.roots_manifest = settings / "content_scan_roots.txt"
        self.residual_baseline = settings / "content_scan_residuals.txt"


_AUDIT_PATHS: _AuditPaths | None = None


def _audit_paths() -> _AuditPaths:
    global _AUDIT_PATHS
    if _AUDIT_PATHS is None:
        _AUDIT_PATHS = _AuditPaths()
    return _AUDIT_PATHS


def _load_verified_git_read():
    """Load this delivery's sibling Git reader package from the bytes read here."""
    folder = os.path.abspath(_audit_paths().git_folder)

    def read(path):
        with open(path, "rb") as handle:
            return handle.read()

    try:
        module = _root_api()["load_source_package"](
            "_cairn_verified_git_read", folder,
            lambda name: read(os.path.join(folder, name)),
            startup_source=read(_audit_paths().startup_path))
    except Exception:
        raise RuntimeError("git-read-binding-failed") from None
    return module


_GIT_READ = globals().get("__cairn_git_read__")


def _git_read():
    """The verified Git reader, loaded from its files' bytes on first use; the
    result is kept here, and ``sys.modules`` is never read and is filled only
    under a name unique to the load."""
    global _GIT_READ
    if _GIT_READ is None:
        if globals().get("__cairn_security_sources__") is not None:
            raise RuntimeError("git-read-binding-failed")
        _GIT_READ = _load_verified_git_read()
    return _GIT_READ


_AUDIT_TEXT_EXTS = (".md", ".txt")
_DISCUSSION_ROOTS = frozenset({"dev", "docs"})

# Documented, NARROW exclusions: the vendored base-cache (scanned
# upstream in Cairn) and frozen archives. The live, project-authored
# instruction surface is never excluded.
_AUDIT_TEXT_EXCLUDE_PREFIXES = ("dev/.cairn/base/",)
_AUDIT_TEXT_EXCLUDE_SEGMENTS = ("/archive/",)

# --- Resource budgets (Important #4) --------------------------------------
# Hostile agent-loaded text must not turn the required check into an
# availability failure that *skips* or reads clean. A per-file or aggregate
# breach is a distinct LOUD failure (exit 2), never a skip.
_MAX_FILE_BYTES = 8 * 1024 * 1024          # 8 MiB per file
_MAX_TOTAL_BYTES = 128 * 1024 * 1024       # 128 MiB across the audited set
_MAX_WALL_SECONDS = 120.0                  # whole-run wall-clock ceiling

# The Git query decides which repository bytes are scanned. Its environment is
# therefore an input boundary, not harmless ambience: GIT_DIR can redirect
# repository discovery. The fixed helper selects and revalidates the operator's
# executable, then supplies a closed environment and fixed execution controls.
_GIT_TIMEOUT_SECONDS = 60


class AuditError(Exception):
    """A fail-closed condition that maps to exit 2 (the scan cannot be
    trusted to have run).

    Promises:
    - Represent an incomplete audit that must report exit 2.
    """

    def __init__(self, message: str, *, roots: tuple[str, ...] = ()) -> None:
        super().__init__(message)
        self.roots = roots


# --------------------------------------------------------------------------
# Audited-roots manifest
# --------------------------------------------------------------------------

_ROOTS_SENTINEL = "# content-scan-roots v1"
_ROOTS_SENTINEL_RE = re.compile(r"^#\s*content-scan-roots\s+v(\d+)\s*$")
_REQUIRED_ROOT_GAP = "no tracked .md or .txt files to the audited set"
_REQUIRED_ROOT_ADVICE = (
    "If one exists but Git does not track it, review it and then add it with "
    "`git add` (do not force-add an ignored file). Otherwise, restore it or "
    "fix `content_scan_roots.txt`."
)


def load_audit_roots(manifest_path: Path | None = None,
                     repo_root: Path | None = None) -> list[tuple[str, bool]]:
    """Parse the audited-roots manifest -> ``(repo-relative root, required)``.

    Each non-comment line is one repo-relative path (a file or a directory). A
    leading ``!`` marks the root **required**: a required root that is
    absent or contributes no tracked text is a coverage gap that fails the scan
    (enforced in :func:`audited_text_files`); an unmarked root is optional
    (scanned when present, silently absent otherwise). Validated fail-closed:
    the canonical sentinel must head the file; a root must not be absolute, must
    not contain a ``..`` segment, and must resolve *inside* the repo (no symlink
    escape). A missing / sentinel-less / empty / containment-violating manifest
    raises :class:`AuditError` (exit 2). Returns entries in file order.
    ``None`` arguments take the project's own paths.

    Promises:
    - Return ``(repo-relative root, required)`` for each manifest line in file
      order; a leading ``!`` marks a root required.
    - Raise ``AuditError`` for a missing, unreadable, sentinel-less or empty
      manifest, and for a root that is absolute, has a ``..`` segment or resolves
      outside the repository.
    """
    if manifest_path is None:
        manifest_path = _audit_paths().roots_manifest
    if repo_root is None:
        repo_root = _audit_paths().repo_root
    try:
        text = manifest_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise AuditError(
            f"audited-roots manifest is missing: {manifest_path}") from exc
    except OSError as exc:
        raise AuditError(
            f"audited-roots manifest is unreadable: {exc}") from exc

    nonblank = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not nonblank or nonblank[0] != _ROOTS_SENTINEL:
        if nonblank and _ROOTS_SENTINEL_RE.match(nonblank[0]):
            raise AuditError(
                f"audited-roots manifest has an unsupported sentinel "
                f"{nonblank[0]!r}; only the exact {_ROOTS_SENTINEL!r} is "
                "accepted (no parser migration for other versions yet)")
        raise AuditError(
            "audited-roots manifest missing its canonical sentinel header "
            f"(first non-blank line must be exactly {_ROOTS_SENTINEL!r})")

    repo_resolved = repo_root.resolve()
    roots: list[tuple[str, bool]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        entry = line.split("#", 1)[0].strip()
        if not entry:
            continue
        required = entry.startswith("!")
        rel = entry[1:].strip() if required else entry
        if not rel:
            continue
        p = Path(rel)
        if p.is_absolute() or ".." in p.parts or rel.startswith("-"):
            raise AuditError(
                f"audited root {rel!r} is not a contained repo-relative path "
                "(absolute, contains '..', or begins with '-' and could be "
                "parsed as a Git option)")
        # Containment: the (possibly non-existent) target must resolve inside
        # the repo. A symlinked root that points outside is rejected here.
        resolved = (repo_resolved / p).resolve()
        if resolved != repo_resolved and repo_resolved not in resolved.parents:
            raise AuditError(
                f"audited root {rel!r} resolves outside the repo root "
                f"({resolved}) -- refusing (symlink / escape)")
        # Keep the manifest's repo-relative identity in Git's canonical
        # forward-slash form on every host platform.
        roots.append((p.as_posix(), required))
    if not roots:
        raise AuditError(
            "audited-roots manifest declares no roots (an empty audited set "
            "is a failure, not a clean pass)")
    return roots


# --------------------------------------------------------------------------
# Audited file set (git-tracked, contained, budget-checked)
# --------------------------------------------------------------------------

def _resolve_git(repo_root: Path):
    """Select the validated operator Git once and retain its verified snapshot.

    This is not provenance authentication. Package-manager symlinks are fine
    when the helper can revalidate their resolved executable outside the tree
    being scanned.
    """
    found = shutil.which("git", path=os.environ.get("PATH"))
    if not found:
        raise AuditError("git is unavailable on the operator PATH")
    lexical = Path(found)
    if not lexical.is_absolute():
        raise AuditError(f"git resolved to a non-absolute path: {found!r}")
    try:
        resolved = lexical.resolve(strict=True)
        repo_resolved = repo_root.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise AuditError(f"git or repository path could not be resolved: {exc}") from exc
    if resolved == repo_resolved or repo_resolved in resolved.parents:
        raise AuditError(
            f"git resolves inside the repository under scan ({resolved}); "
            "candidate-tree content may not choose the executable")
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise AuditError(
            f"git at {resolved} is not an executable regular file")
    try:
        snapshot = _git_read().select_git(
            str(repo_root), path_value=str(lexical.parent))
    except _git_read().GitReadError:
        raise AuditError(
            "git could not be safely resolved for audited-tree discovery") from None
    if snapshot is None:
        raise AuditError("git is unavailable on the operator PATH")
    if (os.path.normcase(snapshot.lexical) != os.path.normcase(str(lexical))
            or os.path.normcase(snapshot.resolved) != os.path.normcase(str(resolved))):
        raise AuditError("git identity changed during audited-tree validation")
    return snapshot


def _git_tracked(repo_root: Path, roots: list[str],
                 git_executable=None) -> list[str]:
    """List only the caller's literal roots through the selected helper snapshot."""
    snapshot = git_executable if git_executable is not None else _resolve_git(repo_root)
    if not roots:
        raise AuditError(
            "audited roots were empty; cannot resolve a trustworthy audited set")
    literal_roots = tuple(":(literal)" + root for root in roots)
    result = _git_read().run_git(
        str(repo_root), ("-c", "core.quotePath=false", "ls-files", "-z", "--",
                         *literal_roots),
        executable=snapshot, timeout=_GIT_TIMEOUT_SECONDS,
        output_limit=_git_read().HISTORY_MAX_BYTES)
    if result.state != "completed" or result.returncode != 0:
        raise AuditError(
            "git ls-files over the audited roots failed; cannot resolve a "
            "trustworthy audited set")
    try:
        return [rel for rel in os.fsdecode(result.stdout).split("\0") if rel]
    except (OSError, UnicodeError):
        raise AuditError(
            "git ls-files over the audited roots returned unusable data; "
            "cannot resolve a trustworthy audited set") from None


def _passes_audit_filters(rel: str) -> bool:
    """Whether *rel* has an audited extension and sits outside the documented
    exclusions."""
    if not rel.endswith(_AUDIT_TEXT_EXTS):
        return False
    if any(rel.startswith(p) for p in _AUDIT_TEXT_EXCLUDE_PREFIXES):
        return False
    if any(seg in ("/" + rel) for seg in _AUDIT_TEXT_EXCLUDE_SEGMENTS):
        return False
    return True


def _in_audit_roots(rel: str, roots: list[tuple[str, bool]]) -> bool:
    """Whether repo-relative *rel* is a root or sits under one of *roots* (as
    :func:`load_audit_roots` returns them)."""
    for root, _required in roots:
        if rel == root or rel.startswith(root.rstrip("/") + "/"):
            return True
    return False


def audited_text_files(repo_root: Path | None = None,
                       manifest_path: Path | None = None) -> list[Path]:
    """The deterministic audited text surface: git-tracked ``.md`` / ``.txt``
    under the manifest roots, plus the manifest itself, minus the documented
    exclusions, each contained (no symlink / escape) and within the per-file
    byte budget. Raises :class:`AuditError` (exit 2) on any untrustworthy
    condition, including a resolved-empty set.

    Promises:
    - Return the sorted tracked ``.md`` and ``.txt`` paths under the manifest roots
      and the manifest itself, minus the documented exclusions, each inside the
      repository with no link and within the per-file byte budget.
    - Raise ``AuditError`` for an untrustworthy condition: a required root that is
      absent or has no tracked text, a link or escape, an oversized file, or an
      empty result.
    """
    if repo_root is None:
        repo_root = _audit_paths().repo_root
    if manifest_path is None:
        manifest_path = _audit_paths().roots_manifest
    root_entries = load_audit_roots(manifest_path, repo_root)
    roots = [rel for rel, _req in root_entries]
    required_roots = [rel for rel, req in root_entries if req]
    repo_resolved = repo_root.resolve()
    git_executable = _resolve_git(repo_root)
    print(f"content_scan: Git executable {git_executable.resolved} (identity and "
          "containment validated; provenance not authenticated).")

    _passes_filters = _passes_audit_filters

    # The roots' OWN contribution decides the empty-set failure: if the named
    # roots resolve to zero tracked text files, the scan did not actually scan
    # the declared surface -> fail closed (exit 2). This is checked BEFORE the
    # manifest self-add, so manifest-self-inclusion cannot mask empty roots.
    root_rels = {
        rel for rel in _git_tracked(repo_root, roots, git_executable)
        if _passes_filters(rel)
    }

    # Every REQUIRED root must be present AND contribute >= 1 tracked
    # text file. A missing or empty required root silently shrinks coverage --
    # fail closed, naming the gap. (A file-root contributes itself; a dir-root
    # contributes anything beneath it.)
    missing_roots = []
    for req in required_roots:
        prefix = req.rstrip("/") + "/"
        if not any(r == req or r.startswith(prefix) for r in root_rels):
            missing_roots.append(req)
    if missing_roots:
        noun, verb = ("root", "adds") if len(missing_roots) == 1 else ("roots", "add")
        names = ", ".join(repr(root) for root in missing_roots)
        raise AuditError(
            f"The required {noun} ({names}) {verb} {_REQUIRED_ROOT_GAP}. "
            f"{_REQUIRED_ROOT_ADVICE}",
            roots=tuple(missing_roots))

    if not root_rels:
        raise AuditError(
            "the audited roots resolved to zero tracked text files -- an empty "
            "audited set is a failure, not a clean pass (the scanner did not "
            "actually scan the declared surface)")
    tracked = set(root_rels)
    # The manifest is itself in the audited set: a hostile edit to the
    # roots file must be scanned. Add it (when tracked under the repo) on top of
    # the roots' contribution.
    try:
        manifest_rel = manifest_path.resolve().relative_to(repo_resolved).as_posix()
        if manifest_rel in set(_git_tracked(
                repo_root, [manifest_rel], git_executable)):
            tracked.add(manifest_rel)
    except ValueError:
        pass  # manifest outside the repo (unusual); roots-only set

    files: list[Path] = []
    for rel in sorted(tracked):
        if not _passes_filters(rel):
            continue
        abs_p = repo_root / rel
        # Per-file containment (Important #3): reject symlinks and non-regular
        # files, and confirm the real path stays inside the repo. A tracked
        # symlink beneath a valid root that points at a secret / huge file
        # outside the repo is refused here, not followed.
        if abs_p.is_symlink():
            raise AuditError(
                f"audited path {rel!r} is a symlink; refusing to follow it "
                "(containment)")
        if not abs_p.is_file():
            continue
        resolved = abs_p.resolve()
        if repo_resolved not in resolved.parents:
            raise AuditError(
                f"audited path {rel!r} resolves outside the repo root "
                f"({resolved}) -- refusing (containment)")
        try:
            size = abs_p.stat().st_size
        except OSError as exc:
            raise AuditError(f"cannot stat audited path {rel!r}: {exc}") from exc
        if size > _MAX_FILE_BYTES:
            raise AuditError(
                f"audited path {rel!r} is {size} bytes, over the per-file "
                f"budget ({_MAX_FILE_BYTES}); refusing (resource budget)")
        files.append(abs_p)

    if not files:
        raise AuditError(
            "the audited set resolved to zero files -- an empty set is a "
            "failure, not a clean pass (the scanner did not actually scan)")
    total = sum(p.stat().st_size for p in files)
    if total > _MAX_TOTAL_BYTES:
        raise AuditError(
            f"audited set totals {total} bytes, over the aggregate budget "
            f"({_MAX_TOTAL_BYTES}); refusing (resource budget)")
    return files


# --------------------------------------------------------------------------
# Reviewed-residual baseline (multiset trust anchor)
# --------------------------------------------------------------------------

_FINGERPRINT_RE = re.compile(r"^[^\s#]+:[a-z][a-z0-9-]*:[0-9a-f]{12}$")
_BASELINE_SENTINEL = "# content-scan-residual-baseline v1"
_BASELINE_SENTINEL_RE = re.compile(
    r"^#\s*content-scan-residual-baseline\s+v(\d+)\s*$")


def _flag_fingerprint(repo_root: Path, rel: str, line_no: int,
                      pattern_id: str, line: str | None = None) -> str:
    """The residual-list key of a flag.  *line* is the line's text when the
    bytes are not on disk (staged bytes); otherwise it is read from disk."""
    rel = Path(rel).as_posix()
    if line is None:
        try:
            line = (repo_root / rel).read_text(
                encoding="utf-8", errors="replace").splitlines()[line_no - 1]
        except (OSError, IndexError):
            line = ""
    code_hash = hashlib.sha256(line.strip().encode("utf-8")).hexdigest()[:12]
    return f"{rel}:{pattern_id}:{code_hash}"


def _parse_baseline_text(text: str):
    counts: Counter = Counter()
    bad: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fp = line.split("#", 1)[0].strip()
        if _FINGERPRINT_RE.match(fp):
            counts[fp] += 1
        else:
            bad.append(line)
    return counts, bad


def load_residual_baseline_checked(path: Path | None = None):
    """Availability-checked load -> ``(ok, Counter, reason)``.

    The reviewed baseline is the trust anchor separating NEW from known; its
    unavailability is an execution failure, not an advisory pass. Missing /
    unreadable / malformed / sentinel-less -> ``ok=False`` (exit 2). A
    deliberately-empty baseline is supported ONLY as a present file whose first
    non-blank line is exactly the canonical sentinel, matched by exact equality
    (an unsupported version fails closed, never a silent reinterpretation).

    Promises:
    - Return ``(ok, Counter, reason)``; ``ok`` is False, with a reason and an empty
      counter, for a baseline that is missing, unreadable, malformed or without
      exactly the canonical sentinel as its first non-blank line.
    - Accept an empty baseline only as a present file with that sentinel; never
      reinterpret an unsupported sentinel version.
    """
    if path is None:
        path = _audit_paths().residual_baseline
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return False, Counter(), f"reviewed baseline file is missing: {path}"
    except OSError as exc:
        return False, Counter(), f"reviewed baseline is unreadable: {exc}"
    nonblank = [ln.strip() for ln in text.splitlines() if ln.strip()]
    sentinel_shaped = [ln for ln in nonblank if _BASELINE_SENTINEL_RE.match(ln)]
    if not nonblank or nonblank[0] != _BASELINE_SENTINEL:
        if nonblank and _BASELINE_SENTINEL_RE.match(nonblank[0]):
            return (False, Counter(),
                    f"reviewed baseline has an unsupported sentinel "
                    f"{nonblank[0]!r}; only {_BASELINE_SENTINEL!r} is accepted")
        return (False, Counter(),
                "reviewed baseline missing its canonical sentinel header "
                f"(first non-blank line must be exactly {_BASELINE_SENTINEL!r})")
    if len(sentinel_shaped) != 1:
        return (False, Counter(),
                f"reviewed baseline has {len(sentinel_shaped)} sentinel-shaped "
                "lines (exactly one required)")
    counts, bad = _parse_baseline_text(text)
    if bad:
        return (False, counts,
                f"reviewed baseline has {len(bad)} malformed entr(y/ies); "
                f"first: {bad[0]!r}")
    return True, counts, ""


# --------------------------------------------------------------------------
# The scan
# --------------------------------------------------------------------------

def _scan_urls_for_adopter_rel(rel: str) -> bool:
    """Whether *rel* receives the strict URL detector in an adopter tree.

    The exception is deliberately narrower than the enabled class: only known
    discussion roots disable URL scanning. Everything else, including an
    unknown role, a typo such as ``doc/``, and root-level
    instruction files, stays enabled. This mapping is adopter-layout-specific;
    Cairn's source-tree caller correctly keeps its separate ``templates/**``
    classifier.
    """
    parts = Path(rel).parts
    return not parts or parts[0] not in _DISCUSSION_ROOTS

def run_content_scan(files: list[Path], repo_root: Path | None = None,
                     baseline_path: Path | None = None,
                     deadline: float | None = None):
    """In-process injection scan over ``files``, compared as a multiset against
    the reviewed baseline.

    Returns ``(exit, all_flags, new_flags, stale)`` -- ``0`` clean / ``1``
    advisory findings / ``2`` scan failure or baseline unavailable / ``3``
    STALE baseline authority. ``deadline`` is an absolute ``time.monotonic``
    ceiling, checked **before and after each file** -- a COOPERATIVE budget
    it cannot interrupt a single pathological file mid-scan (that would
    need a killable subprocess; out of v1 scope), but a one-file overrun is
    caught on the post-file check and fails closed (exit 2) rather than
    completing and reporting clean. Exceeding it is a resource-budget failure.

    URL scanning is disabled only for known ``dev/**`` and ``docs/**``
    discussion prose. Unknown roles fail closed to URL scanning enabled. The
    accepted bare-URL prose blind spot is stated in the module contract above.

    Promises:
    - Return ``(exit, all_flags, new_flags, stale)``: 0 clean, 1 advisory
      findings, 2 scan failure or unavailable baseline, 3 stale baseline
      authority.
    - Compare flags to the reviewed baseline as a multiset; a flag beyond it is
      NEW and an entry with no flag is stale.
    - Return exit 2 rather than a clean result when the deadline passes before or
      after a file.
    """
    if repo_root is None:
        repo_root = _audit_paths().repo_root
    if baseline_path is None:
        baseline_path = _audit_paths().residual_baseline
    baseline_ok, baseline, why = load_residual_baseline_checked(baseline_path)
    if not baseline_ok:
        print(f"content_scan: BASELINE UNAVAILABLE -- {why}. Failing the audit "
              "rather than treating every flag as advisory-NEW.", file=sys.stderr)
        return 2, [], [], []

    def _over_budget() -> bool:
        if deadline is not None and time.monotonic() > deadline:
            print("content_scan: WALL-CLOCK BUDGET EXCEEDED -- refusing "
                  "(cooperative resource budget); a partial / overrun scan must "
                  "not read clean.", file=sys.stderr)
            return True
        return False

    try:
        allow = load_url_allowlist()
        all_flags = []
        for p in files:
            if _over_budget():                       # before the file
                return 2, [], [], []
            rel = p.relative_to(repo_root).as_posix()
            for fl in scan_file(
                    p, scan_urls=_scan_urls_for_adopter_rel(rel),
                    url_allowlist=allow):
                fp = _flag_fingerprint(repo_root, rel, fl.line, fl.pattern_id)
                all_flags.append((rel, fl, fp))
            if _over_budget():                       # after the file, never mid-file
                return 2, [], [], []
    except Exception as exc:  # noqa: BLE001 -- ANY scan error is a failure
        print(f"content_scan: SCAN FAILED ({exc!r}) -- treating as a scanner "
              "failure (exit 2).", file=sys.stderr)
        return 2, [], [], []

    current = Counter(fp for _r, _fl, fp in all_flags)
    seen: Counter = Counter()
    new_flags = []
    for rel, fl, fp in all_flags:
        seen[fp] += 1
        if seen[fp] > baseline.get(fp, 0):
            new_flags.append((rel, fl, fp))
    stale = sorted(
        (fp, baseline[fp] - current.get(fp, 0))
        for fp in baseline if baseline[fp] > current.get(fp, 0)
    )
    if stale:
        return 3, all_flags, new_flags, stale
    if all_flags:
        return 1, all_flags, new_flags, stale
    return 0, all_flags, new_flags, stale


# --------------------------------------------------------------------------
# The commit-time check (shared by the pre-commit hook, archive.py and the
# release check)

#: Fixed sentences for a check that could not run.  A note never carries
#: exception text, a path or a folder name.
_NOTE_NO_HOME = "the home-path check could not run: no usable home folder"
_NOTE_HOME_FILE = "the home-path check failed on a file and was skipped for it"
_NOTE_INSTRUCTIONS = "the instruction checks could not run"
_NOTE_INSTRUCTIONS_FILE = ("an instruction check failed on a file and was "
                           "skipped for it")
_NOTE_TIME = "the instruction checks ran out of time"


def _home_hit_lines(path: str, data: bytes, pattern: re.Pattern) -> set[int]:
    """Lines of *data* that hold a home path: decoded as UTF-8 with
    replacement, and also as UTF-16 when the bytes hold a NUL.  A marker clears
    a hit only in Markdown and only by line."""
    texts = [data.decode("utf-8", errors="replace")]
    if b"\0" in data:
        texts.append(data.decode("utf-16-le", errors="replace"))
        texts.append(data.decode("utf-16-be", errors="replace"))
    found: set[int] = set()
    for text in texts:
        lines = text.split("\n")
        clear: set[int] = set()
        if path.lower().endswith(".md"):
            clear = _parse_suppressions(lines, blocks=False).get("home-path", set())
        found.update(n for n, _msg in _scan_home_path(lines, pattern)
                     if n not in clear)
    return found


def _commit_instruction_hits(repo_root: Path, files, hits: list, note) -> None:
    """The existing detectors over the files inside the audit's scope, with the
    audit's URL rule and time limit, minus flags on the residual list."""
    paths = _audit_paths()
    roots = load_audit_roots(paths.roots_manifest, repo_root)
    try:
        manifest_rel = paths.roots_manifest.resolve().relative_to(
            repo_root.resolve()).as_posix()
    except ValueError:
        manifest_rel = None
    ok, baseline, _why = load_residual_baseline_checked(paths.residual_baseline)
    remaining = Counter(baseline) if ok else Counter()
    allow = load_url_allowlist()
    deadline = time.monotonic() + _MAX_WALL_SECONDS
    for path, data in files:
        rel = Path(path).as_posix()
        if not (_in_audit_roots(rel, roots) or rel == manifest_rel):
            continue
        if not _passes_audit_filters(rel):
            continue
        if time.monotonic() > deadline:
            note(_NOTE_TIME)
            break
        try:
            text = data.decode("utf-8", errors="replace")
            text_lines = text.splitlines()
            for fl in scan_text(text, scan_urls=_scan_urls_for_adopter_rel(rel),
                                url_allowlist=allow):
                line = text_lines[fl.line - 1] if fl.line <= len(text_lines) else ""
                fp = _flag_fingerprint(repo_root, rel, fl.line, fl.pattern_id, line)
                if remaining[fp] > 0:
                    remaining[fp] -= 1
                    continue
                hits.append((path, fl.line, fl.pattern_id))
        except Exception:  # noqa: BLE001 -- one file must not drop the others
            note(_NOTE_INSTRUCTIONS_FILE)


def check_commit_text(repo_root, files, *, instruction_checks: bool = True):
    """Check ``(path, bytes)`` pairs for the committer's home path and, when
    *instruction_checks* is on, for the scanner's own flags.  Return
    ``(hits, notes)``.

    Promises:
    - For each (path, bytes) pair, run the ``home-path`` check first, on every
      file, NUL bytes included (decoded as UTF-8 with replacement, and also as
      UTF-16 when the bytes hold NUL); a marker clears it only in ``.md`` and
      only on the marker's own line and the next, never by block.
    - When instruction checks are on, then run the existing detectors on files
      inside the audit's scope with the audit's URL rule, within the audit's
      time limit, not counting a flag on the residual list.
    - Keep a failure in one file or one check from dropping any other result.
    - Return the hits as ``(path, line, pattern id)`` and a fixed note for each
      check that could not run, never exception text or a folder name.
    """
    repo_root = Path(repo_root)
    files = list(files)
    hits: list[tuple[str, int, str]] = []
    notes: list[str] = []

    def note(text: str) -> None:
        if text not in notes:
            notes.append(text)

    try:
        pattern, _reason = home_path_pattern()
    except Exception:  # noqa: BLE001
        pattern = None
    if pattern is None:
        note(_NOTE_NO_HOME)
    else:
        for path, data in files:
            try:
                lines = _home_hit_lines(path, data, pattern)
            except Exception:  # noqa: BLE001 -- isolate per file
                note(_NOTE_HOME_FILE)
                continue
            hits.extend((path, n, "home-path") for n in sorted(lines))
    if instruction_checks:
        try:
            _commit_instruction_hits(repo_root, files, hits, note)
        except Exception:  # noqa: BLE001 -- a failed check is a note
            note(_NOTE_INSTRUCTIONS)
    return hits, notes


def audit(repo_root: Path | None = None,
          manifest_path: Path | None = None,
          baseline_path: Path | None = None):
    """Resolve the audited set and scan it. Returns
    ``(exit, files, all_flags, new_flags, stale)``. Any fail-closed condition
    in set resolution becomes exit 2 with an empty result.

    Promises:
    - Return ``(exit, files, all_flags, new_flags, stale)`` for the audited set.
    - Turn any failure to resolve the set into exit 2 with an empty result and a
      message on stderr, never an exception.
    """
    return _audit_run(repo_root, manifest_path, baseline_path)[:5]


def _audit_run(repo_root: Path | None = None,
               manifest_path: Path | None = None,
               baseline_path: Path | None = None):
    """Run the audit and retain its file-list error, if any."""
    deadline = time.monotonic() + _MAX_WALL_SECONDS
    try:
        files = audited_text_files(repo_root, manifest_path)
    except AuditError as exc:
        print(f"content_scan: AUDITED-SET FAILURE -- {exc} (exit 2).",
              file=sys.stderr)
        return 2, [], [], [], [], exc
    code, all_flags, new_flags, stale = run_content_scan(
        files, repo_root, baseline_path, deadline=deadline)
    return code, files, all_flags, new_flags, stale, None


def _audited_scope_sentence() -> str:
    """Name the audited roots this run actually resolved, for the STALE message.

    The STALE class instructs an operator to change a *shared* reviewed
    artifact, so the instruction has to carry the set the conclusion was drawn
    from. Resolution can itself fail (an unreadable or malformed manifest), and
    a message that raises on the very path it exists to fix would be worse than
    the unscoped one it replaces -- so a failure degrades to naming the
    manifest and saying the roots are unresolved. It never changes the exit
    code and never adds an exit path."""
    try:
        roots = [rel for rel, _required in load_audit_roots()]
    except Exception:  # noqa: BLE001 -- the message must survive its own input
        return ("the roots named by content_scan_roots.txt, which could NOT be "
                "resolved on this run and are therefore not listed here")
    return ("the audited roots resolved from content_scan_roots.txt: "
            + ", ".join(roots))


def print_summary(code: int, files, all_flags, new_flags, stale) -> None:
    """Info #7: every output surface carries the audited-set identity, the
    trusted-apparatus identity, and the tripwire-not-proof qualifier. Never a
    bare PASS.

    The STALE (exit 3) message additionally **names the set it audited** and
    scopes its instruction to that set: this audit audits the roots its
    manifest names, while the reviewed baseline it compares against has other
    consumers, so an entry with no occurrence here can still be live for one of
    them. The signature is fixed by a cross-module positional call in the
    dependency-audit orchestrator; adding or reordering a parameter breaks the
    mixed-tree condition this message exists for.

    Promises:
    - Print the audited-set size, the apparatus identity and the line that this
      is a tripwire and not a proof, whatever the exit code; never a bare pass.
    - For exit 1 name each NEW flag on stderr; for exit 3 name the audited set and
      each stale baseline entry on stderr; any other code prints that the scan
      could not be trusted to have run.
    - Keep the positional signature ``(code, files, all_flags, new_flags,
      stale)``.
    """
    print(
        f"content_scan audit: scanned {len(files)} audited text file(s) "
        "from content_scan_roots.txt; apparatus = security.py content + "
        "content_scan_residuals.txt.")
    print("This is a TRIPWIRE, NOT A PROOF: a clean result means the known "
          "patterns did not fire over the audited set, not that the content "
          "is safe. Self-audit of a trusted tree only -- not an untrusted-PR "
          "reviewer.")
    if code == 0:
        print("result: clean (no flags). Tripwire, not proof -- see above.")
    elif code == 1:
        print(f"result: {len(all_flags)} flag(s), {len(new_flags)} NEW -- "
              "ADVISORY (human-review tripwire, not a gate).")
        for rel, fl, _fp in new_flags:
            print(f"  NEW {rel}:{fl.line}: [{fl.pattern_id}] {fl.message}",
                  file=sys.stderr)
    elif code == 3:
        print(f"result: STALE baseline authority ({len(stale)} entr(y/ies)) "
              "-- FAILS.", file=sys.stderr)
        print(f"  audited set: {_audited_scope_sentence()}.", file=sys.stderr)
        print("  MEANING: exit 3 says the reviewed baseline and THIS scan "
              "DISAGREE over the audited set above. It is NOT a verdict that "
              "the baseline is wrong.", file=sys.stderr)
        print("  An entry with no occurrence in that set may still be live "
              "for another consumer of content_scan_residuals.txt. Before "
              "pruning anything: confirm the entry is dead across every "
              "consumer of this baseline, and reconcile the lockfile record "
              "for this apparatus (a drifted copy produces exactly this "
              "disagreement).", file=sys.stderr)
        for fp, surplus in stale:
            print(f"  STALE {fp} (x{surplus} no longer present)", file=sys.stderr)
    else:
        print("result: scan could not be trusted to have run -- FAILS "
              "(see the error above).", file=sys.stderr)


_PLAIN_ROOT_NAME = re.compile(r"[A-Za-z0-9._/-]{1,80}")


def _degraded_details(code: int, error: AuditError | None) -> str:
    """Report the stage using only known exit codes and bounded root names."""
    if error is not None and error.roots:
        count = len(error.roots)
        noun, verb = ("root", "adds") if count == 1 else ("roots", "add")
        names = [repr(root) for root in error.roots
                 if _PLAIN_ROOT_NAME.fullmatch(root)][:5]
        if names:
            others = " and others" if len(names) < count else ""
            name_summary = f" ({', '.join(names)}{others})."
        else:
            name_summary = ". The names are withheld from this summary."
        reason = (f"The content tripwire found {count} required {noun} that {verb} "
                  f"{_REQUIRED_ROOT_GAP}{name_summary} {_REQUIRED_ROOT_ADVICE}")
    elif error is not None or code == 0:
        reason = "The content tripwire could not build its audited file list."
    elif code == 3:
        reason = "The reviewed baseline disagrees with this scan (stale entries)."
    else:
        reason = "The content tripwire scan did not complete."
    return f"{reason} Run `security.py content --audit` for the full reason."


def _audit_main(argv: list[str]) -> int:
    """The ``--audit`` and ``--dispatcher`` modes; *argv* is exactly one of the two."""
    if argv == ["--dispatcher"]:
        # The dispatcher owns stdout as a machine channel. Any diagnostics
        # produced by the audit remain visible but cannot corrupt its JSON.
        with contextlib.redirect_stdout(sys.stderr):
            code, files, all_flags, new_flags, _stale, error = _audit_run()
        if code == 0 and files:
            result, exit_code = "CLEAN", 0
            details = (f"content tripwire scanned {len(files)} tracked text "
                       "file(s); no flags (tripwire, not proof)")
        elif code == 1:
            result, exit_code = "FINDINGS", 10
            details = (f"content tripwire found {len(all_flags)} flag(s), "
                       f"including {len(new_flags)} new; human review required")
        else:
            result, exit_code = "DEGRADED", 20
            details = _degraded_details(code, error)
        print(json.dumps({
            "schema": "cairn.security.capability-result.v1",
            "capability": "content-security",
            "contract": "1",
            "evidence_mode": "offline",
            "result": result,
            "details": details,
        }, sort_keys=True))
        return exit_code
    code, files, all_flags, new_flags, stale = audit()
    print_summary(code, files, all_flags, new_flags, stale)
    return code


# --------------------------------------------------------------------------
# CLI

def main(argv: list[str] | None = None) -> int:
    """Promises:
    - Scan the given files, print each flag with its line on stderr and return 1
      when any flag is found; return 0 when none, and 2 for no files, a path that
      is not a file, or bad usage.
    - With ``--home-path`` also flag this machine's home folder, and return 2
      with a fixed reason when no usable home folder exists.
    - With exactly ``--audit`` or ``--dispatcher`` run the audit and return its
      exit class; combine either with another argument and return 2.
    - In ``--dispatcher`` mode print one JSON capability result on stdout and send
      all other output to stderr.
    - DEGRADED dispatcher details name the failed stage and give the ``--audit``
      command. For missing required roots, include their count and up to five
      plain root names in manifest order, each at most 80 characters. Say when
      all names are withheld. Include no absolute path or operating-system error.
    """
    if argv is None:
        argv = sys.argv[1:]
    argv = list(argv)
    if argv in (["--audit"], ["--dispatcher"]):
        return _audit_main(argv)
    if "--audit" in argv or "--dispatcher" in argv:
        print("content_scan: --audit and --dispatcher each take no other "
              "argument; usage: security.py content --audit | --dispatcher",
              file=sys.stderr)
        return 2
    parser = argparse.ArgumentParser(
        prog="security.py content",
        description="Content-integrity tripwire over agent-loaded prose. "
                    "Forces human review on a match; not a safety proof.",
    )
    parser.add_argument("files", nargs="*", type=Path,
                        help="Markdown / text files to scan.")
    parser.add_argument("--no-urls", action="store_true",
                        help="Skip the suspicious-url detector (for "
                             "discussion prose that legitimately cites URLs).")
    parser.add_argument("--home-path", action="store_true",
                        help="Also flag this machine's user home folder.")
    parser.add_argument("--allowlist", type=Path, default=None,
                        help="URL-domain allowlist file (default: "
                             "content_scan_allowlist.txt in dev/.cairn/).")
    args = parser.parse_args(argv)

    if not args.files:
        print("content_scan: no files given.", file=sys.stderr)
        return 2

    home_pattern = None
    if args.home_path:
        home_pattern, reason = home_path_pattern()
        if home_pattern is None:
            print(f"content_scan: {reason}.", file=sys.stderr)
            return 2
    allowlist = load_url_allowlist(args.allowlist)
    result = ScanResult()
    for f in args.files:
        if not f.is_file():
            print(f"content_scan: not a file: {f}", file=sys.stderr)
            return 2
        flags = scan_file(f, scan_urls=not args.no_urls, url_allowlist=allowlist,
                          home_pattern=home_pattern)
        result.files_scanned += 1
        for flag in flags:
            result.flags.append(flag)
            print(f"  {f}:{flag.line}: [{flag.pattern_id}] {flag.message}",
                  file=sys.stderr)

    if result.flags:
        print(
            f"content_scan: {len(result.flags)} flag(s) across "
            f"{result.files_scanned} file(s) -- human review required "
            f"(suppress a reviewed hit with a `cairn-accept` marker).",
            file=sys.stderr,
        )
        return 1
    print(f"content_scan: OK -- {result.files_scanned} file(s) scanned; "
          f"no flags.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
