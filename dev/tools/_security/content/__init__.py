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

**Dual role (single-sourced).**  This package serves two callers: Cairn
composes it via its local quality checker over its **own** source prose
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

The command loader supplies startup and Git services. Standalone imports
load only the scanner package. A standalone scan looks up startup for its
default allowlist and loads the Git reader only for audited file selection.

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
import json
import runpy
import sys
import time
from pathlib import Path

PACKAGE_FILES = ("__init__.py", "text.py", "selection.py", "report.py")

# These bindings belong to this load. A standalone import has neither.
__cairn_git_read__ = globals().get("__cairn_git_read__")
__cairn_security_sources__ = globals().get("__cairn_security_sources__")


def root_api() -> dict:
    """Promises:
    - Use the supplied startup API when bound. For standalone imports,
      return the helper from the installed or template delivery on demand.
    """
    if "__cairn_startup_api__" in globals():
        return __cairn_startup_api__
    folder = Path(__file__).resolve().parent
    helper = (folder / "../../tool_startup.py").resolve()
    if not helper.is_file():
        templates = next(p for p in folder.parents if p.name == "templates")
        helper = templates / "skills" / "_lib" / "tool_startup.py"
    return runpy.run_path(str(helper))


from .text import Flag, ScanResult, home_path_pattern, load_url_allowlist, scan_file, scan_text
from .selection import (
    AuditError, _MAX_WALL_SECONDS, audited_text_files, check_commit_text, load_audit_roots,
    load_residual_baseline_checked, run_content_scan,
)
from .report import degraded_details, print_summary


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
            details = degraded_details(code, error)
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
