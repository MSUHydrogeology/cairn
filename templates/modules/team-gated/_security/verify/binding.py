# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Bind installed runners and policies to approved records before launch."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from . import _REPO_ROOT, __cairn_startup_api__, command_source_paths, load_network_policy
from .registry import Degraded, RegistryEntry

_LOCKFILE_REL = "dev/.cairn/cairn-lock.yml"
_LOCKFILE = _REPO_ROOT / _LOCKFILE_REL
_SOURCE_LIMIT = 4 * 1024 * 1024

#: The lockfile-record keys this dispatcher recognizes for a runner or policy
#: destination it binds (shared contract with ``api-web-security-modules``
#: / ``security-verification-activation``). ``{src, dst, verbatim, hash}`` are
#: the install-time required fields; ``living_state`` / ``base_cache`` /
#: ``base_hash`` are the optional ones ``write_install_lockfile`` may add.
#: Any OTHER key on a record this dispatcher reads is refused -- DEGRADED,
#: naming the key -- never ignored. Recorded gap, not closed here:
#: ``verify()`` in ``install/verify_integrity.py`` reads the same record
#: shape with ``rec.get(...)`` and ignores an unrecognized key; that half is a
#: lasting truth neither plan in this pair closes (see this module's shipped
#: doctrine).
_ALLOWED_RECORD_KEYS: frozenset[str] = frozenset({
    "src", "dst", "verbatim", "hash", "living_state", "base_cache",
    "base_hash",
})

#: THIS dispatcher's own authoritative living-state destination set --
#: distinct from ``install/_scaffold/lockfile.py``'s ``_LIVING_STATE_DSTS``
#: (an engine-only constant this shipped, adopter-tree file cannot import; an
#: adopter checkout never has Cairn's ``install/`` directory). Carries exactly the
#: two policy destinations of the two ``policy_binding_mode: living_state``
#: entries admitted in registry.py,
#: added in the SAME commit as those registry entries, per this constant's
#: own standing rule: a future capability plan that earns living-state status
#: adds its policy destination here in the SAME commit that adds its
#: registry entry -- never before, never separately. The Maintainer ratified
#: the living-state narrowing before either landed; the policy row
#: (``701be3a``) added these same two destinations to the DIFFERENT,
#: engine-side ``_LIVING_STATE_DSTS`` in ``install/_scaffold/lockfile.py``
#: (what makes the install lockfile mark them ``living_state: true`` in the
#: first place) -- that landing does not, by itself, populate this
#: dispatcher's own set; each is a separate source edit, and this one is
#: this commit's.
_LIVING_STATE_DSTS: frozenset[str] = frozenset({
    "dev/.cairn/api-access-policy.json",
    "dev/.cairn/web-hosting-policy.json",
})

# ---------------------------------------------------------------------------
# Lockfile (read-only, stdlib JSON -- the lockfile is JSON-encoded YAML;
# ships as an adopter-tree file with no install/ engine to import, so this
# is a standalone re-implementation of ``read_lockfile``'s comment-stripping
# parse, not an import of it).
# ---------------------------------------------------------------------------

def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate object key")
        result[key] = value
    return result


def load_lockfile(path: Path | None = None) -> dict[str, Any] | None:
    """Parse the install lockfile. ``None`` on any missing/unparseable
    condition or non-object body; callers fail closed on ``None``.

    ``path`` defaults to the CURRENT module-level ``_LOCKFILE`` at CALL time
    (looked up in the function body, not bound as a parameter default) so a
    test can monkeypatch ``_LOCKFILE`` and have ``main()`` observe it --a
    parameter default is bound once at import time and would silently ignore
    a later monkeypatch.

    Promises:
    - Return a parsed lock object or None for missing, unreadable, invalid,
      or duplicate-key input.
    """
    if path is None:
        path = _LOCKFILE
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    body = "\n".join(
        ln for ln in text.splitlines() if not ln.lstrip().startswith("#")
    )
    try:
        data = json.loads(body, object_pairs_hook=_unique_object)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def records_by_dst(lock: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Promises:
    - Index installed records by destination. Raise Degraded for malformed,
      empty, or duplicate destinations.
    """
    out: dict[str, dict[str, Any]] = {}
    files = lock.get("files")
    if not isinstance(files, list):
        raise Degraded("install lockfile files field is not a list")
    for index, rec in enumerate(files):
        if not isinstance(rec, dict) or not isinstance(rec.get("dst"), str):
            raise Degraded(
                f"install lockfile file record {index} is malformed")
        dst = rec["dst"]
        if not dst or dst in out:
            raise Degraded(
                f"install lockfile has an empty or duplicate destination {dst!r}")
        out[dst] = rec
    return out


# ---------------------------------------------------------------------------
# Parent-computed binding (T16-T19, T36-T39): the parent verifies the
# runner's and (per mode) the policy's on-disk state against the lockfile
# and computes every digest itself -- it never reads a digest, a runner path,
# or an argv/env value from anything a child says or from any adopter file
# outside the registry entry.
# ---------------------------------------------------------------------------

def _sha256_of(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _record_keys_ok(rec: dict[str, Any]) -> str | None:
    unknown = sorted(set(rec) - _ALLOWED_RECORD_KEYS)
    if unknown:
        return f"unrecognized lockfile-record key(s): {', '.join(unknown)}"
    return None


def _is_regular_and_unsymlinked(path: Path, root: Path) -> bool:
    """True iff every path component from ``root`` down to and including
    ``path`` is a real (non-symlink) entry and ``path`` is a regular file.
    Refuses BOTH a symlinked leaf and a symlinked parent directory; the
    third row -- a same-user race between this check and the later
    read/launch -- is a named, accepted residual (this module's doctrine),
    not something this check (or any check performed once, before use) can
    close."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    cur = root
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            return False
    return path.is_file()


def bind_runner(entry: RegistryEntry, records: dict[str, Any],
                  repo_root: Path,
                  command: str) -> dict[str, bytes]:
    """Promises:
    - Return the fixed command sources after checking all immutable records.
    - Raise Degraded for unsafe paths, missing or invalid records, changed
      bytes, or oversized sources.
    """
    source_paths = command_source_paths(command)
    if entry.runner_repository_path not in source_paths:
        raise Degraded("runner does not match its fixed security command")
    captured = {}
    for rel in dict.fromkeys((*source_paths, *entry.additional_immutable_paths)):
        if not isinstance(rel, str):
            raise Degraded("runner apparatus path has an invalid type")
        rel_path = Path(rel)
        if (rel_path.is_absolute() or rel.startswith("/") or "\\" in rel
                or any(part in {"", ".", ".."} for part in rel.split("/"))):
            raise Degraded(f"runner apparatus path {rel!r} is unsafe")
        rec = records.get(rel)
        if not isinstance(rec, dict):
            raise Degraded(f"no valid lockfile record for runner apparatus {rel!r}")
        bad = _record_keys_ok(rec)
        if bad:
            raise Degraded(f"runner record for {rel!r}: {bad}")
        if (rec.get("dst") != rel or not isinstance(rec.get("src"), str)
                or rec.get("verbatim") is not True):
            raise Degraded(f"runner apparatus record for {rel!r} has invalid fields")
        if ("living_state" in rec
                and not isinstance(rec["living_state"], bool)):
            raise Degraded(
                f"runner apparatus record for {rel!r} has a wrongly typed living_state")
        if "base_cache" in rec and not isinstance(rec["base_cache"], str):
            raise Degraded(
                f"runner apparatus record for {rel!r} has a wrongly typed base_cache")
        if ("base_hash" in rec and (not isinstance(rec["base_hash"], str)
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", rec["base_hash"]))):
            raise Degraded(
                f"runner apparatus record for {rel!r} has an invalid base_hash")
        path = repo_root / rel
        if not _is_regular_and_unsymlinked(path, repo_root):
            raise Degraded(
                f"runner apparatus {rel!r} is missing, not a regular file, "
                "or reached through a symlink (tamper)")
        if rec.get("living_state"):
            raise Degraded(
                f"runner apparatus {rel!r} record declares living_state; "
                "runner_binding_mode is immutable_digest-only")
        digest_record = rec.get("hash")
        if not isinstance(digest_record, str) or not re.fullmatch(
                r"sha256:[0-9a-f]{64}", digest_record):
            raise Degraded(f"runner apparatus record for {rel!r} has an invalid hash")
        try:
            source = __cairn_startup_api__["read_source"](path, _SOURCE_LIMIT, root=repo_root)
        except OSError as exc:
            raise Degraded(f"runner apparatus {rel!r} became unreadable") from exc
        if "sha256:" + hashlib.sha256(source).hexdigest() != digest_record:
            raise Degraded(f"runner apparatus {rel!r} digest mismatch (tamper / drift)")
        if rel in source_paths:
            captured[rel] = source
    if sum(map(len, captured.values())) > _SOURCE_LIMIT:
        raise Degraded("combined runner source exceeds its size limit")
    return captured


def load_api_local_credential_names(
        repo_root: Path, sources: dict[str, bytes]) -> tuple[str, ...]:
    """Validate the local API policy using the exact engine bytes bound to the child.

    Promises:
    - Return only local credential names from the checked API policy.
    - Raise Degraded if the engine or policy fails validation.
    """
    try:
        engine = load_network_policy(repo_root, __cairn_startup_api__, sources)
        policy_path = repo_root / "dev/.cairn/api-access-policy.json"
        policy = engine.load_policy(policy_path, kind="api")
        return tuple(policy.credential_names("local"))
    except Exception:
        raise Degraded("API policy validation failed") from None


def bind_policy(entry: RegistryEntry, records: dict[str, Any],
                  repo_root: Path) -> dict[str, Any] | None:
    """Promises:
    - Return the applicable policy binding or None for a policy-free check.
    - Raise Degraded on missing or unsafe policy paths, invalid records,
      digest mismatch, or an unapproved editable policy.
    """
    if entry.policy_binding_mode == "none":
        return None
    path_rel = entry.policy_repository_path
    if path_rel is None:
        # Unreachable given __post_init__'s agreement rule (policy_binding_
        # mode != "none" iff policy_repository_path is not None); guarded
        # explicitly rather than with `assert` (stripped under -O) so this
        # stays a real refusal in every build.
        raise Degraded(
            "policy_binding_mode is not 'none' but policy_repository_path "
            "is None (unreachable via RegistryEntry's own construction "
            "rule; refusing rather than trusting it)")
    rec = records.get(path_rel)
    if rec is None:
        raise Degraded(f"no lockfile record for policy {path_rel!r}")
    bad = _record_keys_ok(rec)
    if bad:
        raise Degraded(f"policy record for {path_rel!r}: {bad}")
    path = repo_root / path_rel
    if not _is_regular_and_unsymlinked(path, repo_root):
        raise Degraded(
            f"policy {path_rel!r} is missing, not a regular file, or "
            "reached through a symlink (tamper)")
    if entry.policy_binding_mode == "immutable_digest":
        if rec.get("living_state"):
            raise Degraded(
                f"policy {path_rel!r} record declares living_state under "
                "immutable_digest binding (misdeclaration, not a pass)")
        digest = _sha256_of(path)
        if digest != rec.get("hash"):
            raise Degraded(
                f"policy {path_rel!r} digest mismatch (tamper / drift)")
        return {"path": path_rel, "binding": "immutable_digest"}
    # policy_binding_mode == "living_state"
    if not rec.get("living_state"):
        raise Degraded(
            f"policy {path_rel!r} binding_mode is living_state but its "
            "lockfile record lacks living_state: true")
    if path_rel not in _LIVING_STATE_DSTS:
        raise Degraded(
            f"policy {path_rel!r} is not in this dispatcher's authoritative "
            "living-state set")
    return {"path": path_rel, "binding": "living_state",
            "digest_not_compared": True}
