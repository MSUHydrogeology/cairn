# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Check installed audit inputs and adopted Python sources."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from . import AuditDegraded, _AGG_CLEAN, _AGG_DEGRADED, _REPO_ROOT, command_source_paths

_LOCKFILE = _REPO_ROOT / "dev/.cairn/cairn-lock.yml"
_CONTENT_SETTINGS = (
    "dev/.cairn/content_scan_roots.txt",
    "dev/.cairn/content_scan_residuals.txt",
    "dev/.cairn/content_scan_allowlist.txt",
)


def load_lockfile(path: Path = _LOCKFILE) -> dict:
    """Parse the install lockfile (JSON after its ``#`` comment header).

    Fail-closed: a missing / unparseable lockfile is a DEGRADED condition --
    the orchestrator cannot establish authoritative installed state without
    it.

    Promises:
    - Read the stored record from the install lockfile. Raise AuditDegraded
      when the record cannot be established.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise AuditDegraded(
            f"install lockfile unavailable ({exc}); cannot establish "
            "authoritative installed state") from exc
    # Strip the leading comment lines, then JSON-parse the object.
    brace = text.find("{")
    if brace < 0:
        raise AuditDegraded("install lockfile has no JSON object")
    try:
        return json.loads(text[brace:])
    except json.JSONDecodeError as exc:
        raise AuditDegraded(f"install lockfile is unparseable: {exc}") from exc


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------
# SR-1 -- integrity preflight over the apparatus + policy inputs
# --------------------------------------------------------------------------

def required_apparatus_dsts(lock: dict) -> list[str]:
    """The complete apparatus file set the INSTALLED security modules require
    Derived from the lockfile module roster, not from whichever
    records happen to exist -- so a dropped record cannot shrink the checked
    set.

    Promises:
    - Return the required security-apparatus destinations for the installed
      module roster. Missing file records do not shrink that set.
    """
    return [*command_source_paths("audit"), *_CONTENT_SETTINGS]


def integrity_preflight(repo_root: Path, lock: dict) -> None:
    """Verify the COMPLETE apparatus + policy file set the installed security
    modules require, against the lockfile.

    Standalone stdlib reimplementation of the lockfile-integrity check scoped
    to the security apparatus (Cairn's ``verify_integrity`` is an engine tool,
    not shipped to adopters). For every file an installed security module ships,
    a lockfile record MUST exist and the on-disk file MUST be present, a regular
    file, and hash-match. A **missing record fails closed** (it is not skipped):
    otherwise a surviving clean record would let an unrecorded, tampered sibling
    (e.g. the content scanner) load. Any failure -> DEGRADED; a self-audit
    must not run from an unverified apparatus.

    Promises:
    - Return only when every file an installed security module requires has one
      lockfile record and is a present, regular, unlinked file whose hash matches
      it.
    - Raise ``AuditDegraded``, before any audit runs, for no installed security
      module, a missing or duplicate record, a missing, linked or non-regular file,
      or a hash mismatch; a missing record is never skipped.
    """
    required = required_apparatus_dsts(lock)
    by_dst = {}
    for record in lock.get("files", []):
        if not isinstance(record, dict):
            raise AuditDegraded("invalid installed apparatus record")
        dst = record.get("dst")
        if not isinstance(dst, str):
            raise AuditDegraded("invalid installed apparatus destination")
        if dst in required and dst in by_dst:
            raise AuditDegraded(f"duplicate lockfile records for required helper {dst!r}")
        by_dst[dst] = record
    for dst in required:
        rec = by_dst.get(dst)
        if rec is None:
            raise AuditDegraded(
                f"required apparatus file {dst!r} for an installed module has "
                "no lockfile record (incomplete / tampered apparatus); "
                "refusing to self-audit")
        abs_p = repo_root / dst
        if abs_p.is_symlink() or not abs_p.is_file():
            raise AuditDegraded(
                f"required apparatus file {dst!r} is recorded but missing / "
                "not a regular file on disk (tamper)")
        want = str(rec.get("hash", ""))
        got = "sha256:" + _sha256_hex(abs_p.read_bytes())
        if want != got:
            raise AuditDegraded(
                f"apparatus file {dst!r} does not match its lockfile hash "
                "(tamper / drift); refusing to self-audit from an unverified "
                "apparatus")


# --------------------------------------------------------------------------
def run_adopted_executable_gate(repo_root: Path, lock: dict) -> tuple[str, int]:
    """The Cairn-adopted-executable **source gate**: confirm every ``.py``
    this install adopted (the lockfile-recorded ``dst``s) is byte-for-byte the
    vetted, lockfile-recorded source. It is an *integrity* gate, not a re-lint:
    Cairn's shipped scripts are already Cairn-bandit-gated and trusted, so the
    adopter-side concern is *tamper* -- has an adopted executable source drifted
    from what was vetted? A mismatched / missing adopted ``.py`` fails closed
    (DEGRADED). Binary provenance (downloaded solver / compiler executables and
    their behavior) is explicitly **out of scope** -- this gate covers adopted
    Python *sources* only.

    Promises:
    - Degrades when recorded adopted Python source is missing, linked or changed.
    """
    py_recs = [rec for rec in lock.get("files", [])
               if str(rec.get("dst", "")).endswith(".py")]
    if not py_recs:
        return "no-adopted-py", _AGG_CLEAN
    tampered: list[str] = []
    for rec in py_recs:
        dst = rec["dst"]
        abs_p = repo_root / dst
        if abs_p.is_symlink() or not abs_p.is_file():
            tampered.append(f"{dst} (missing / not a regular file)")
            continue
        want = str(rec.get("hash", ""))
        got = "sha256:" + _sha256_hex(abs_p.read_bytes())
        if want != got:
            tampered.append(f"{dst} (hash mismatch)")
    if tampered:
        print("\n[adopted-exec] adopted Python source(s) drifted from their "
              "vetted lockfile record -- FAILING closed:", file=sys.stderr)
        for t in tampered:
            print(f"  TAMPER {t}", file=sys.stderr)
        return "adopted-exec:tamper", _AGG_DEGRADED
    print(f"\n[adopted-exec] {len(py_recs)} adopted Python source(s) verified "
          "against the lockfile (integrity gate; binary provenance out of "
          "scope).")
    return "adopted-exec:clean", _AGG_CLEAN
