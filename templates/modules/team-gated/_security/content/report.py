# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Render the audit summary and bounded dispatcher advice."""

from __future__ import annotations

import re
import sys

from .selection import AuditError, _REQUIRED_ROOT_ADVICE, _REQUIRED_ROOT_GAP, load_audit_roots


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


def degraded_details(code: int, error: AuditError | None) -> str:
    """Promises:
    - Summarize the failed audit stage and next step using only known exit
      codes and up to five bounded plain root names. Omit system errors.
    """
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
