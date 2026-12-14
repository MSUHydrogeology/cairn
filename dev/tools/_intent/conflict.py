#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Work-intent engine — conflict-check subsystem.

Pre-commit conflict detection: claim-TTL / stale-claim policy, the
staged-path-vs-other-claim decision, and warn/block enforcement. Its
fail-open TTL/stale fallback (`_claim_is_stale` errors -> treat-as-stale ->
dropped from the block set) is preserved verbatim across the move.

Depends on the shared, record-I/O, and identity leaves. A few cross-subsystem
primitives are co-located here, at their earliest consumer, to keep the package
acyclic (the later git-hook-install + CLI layers import them from here):
PRECOMMIT_SENTINEL_BEGIN / PRECOMMIT_SENTINEL_END, _git_path, _git_toplevel, INVOKE_HINT.

Promises:
- Compare staged paths with active claims and apply the configured pre-commit mode.
- Treat stale claims as advisory and block only overlaps with a proven different live session.
- Warn, and never block, when a staged lock-tracked file has no matching staged lock row.
- Refuse a commit in every mode, with no bypass, when the staged bytes hold the committer's home path or trip the content scanner's checks; print each hit as escaped path, line and pattern id and never the line's text.
- Let a commit through with one fixed line when the content check cannot run (scanner absent, load or check failure, unreadable staged list); a staged file over the read limit gets a note and is not checked.
- Split a claimed name that is a space-joined list of at least two existing paths into one claim per piece, and say so; keep a real path with a space whole.
"""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
import os
import runpy
import shlex
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .shared import (
    INTENTS_LOG_PATH,
    _REPO_ROOT,
    _read_nul_delimited_paths,
    claim_covers,
    normalize_path,
)
from .record_io import ClaimRecord, active_intents
from .identity import (
    AGENT_ENV_VAR,
    resolve_agent_identity,
    resolve_session_token,
)


#: Sentinel markers wrapping the opt-in **pre-commit** work-intent-check
#: block.  Mirror the post-commit grammar so ``--uninstall`` and
#: ``hooks-status`` find / strip exactly the helper-managed lines.
PRECOMMIT_SENTINEL_BEGIN = "# >>> cairn/intent/pre-commit BEGIN"


PRECOMMIT_SENTINEL_END = "# <<< cairn/intent/pre-commit END"


#: Per-commit env override: when set non-empty, the pre-commit
#: work-intent check suppresses the *self-directed* warnings (no-claim +
#: unknown-identity) for this one commit.  An **other-session overlap**
#: warning is NEVER suppressed -- coordination is the payoff that must
#: always surface.  Deterministic exemption: no semantic auto-exemption.
ALLOW_UNCLAIMED_ENV_VAR = "CAIRN_INTENT_ALLOW_UNCLAIMED"


#: Optional tracked repo-local solo-mode config, read relative to the
#: repo root.  ``{"solo_mode": true}`` suppresses the self-directed
#: warnings repo-wide (a deliberate, tracked opt-out for a solo-agent
#: repo).  Absent / false / malformed = warn.
INTENT_CONFIG_RELPATH = "dev/intent-config.json"


#: Canonical config location going forward: the ``dev/.cairn/`` convention --
#: that directory holds machine-owned config.  Reads
#: prefer this; ``INTENT_CONFIG_RELPATH`` above stays a **transitional
#: fallback** so an existing adopter is not broken (no flag-day).  Resolution
#: lives in :func:`_resolve_intent_config`.
INTENT_CONFIG_RELPATH_CANONICAL = "dev/.cairn/intent-config.json"


#: Default claim TTL (hours) for the pre-commit block decision. A claim
#: older than this is **stale**: it still WARNS, but a stale cross-claim
#: never *blocks* a commit -- a crashed / abandoned session must not wedge a
#: live committer. Configurable via ``dev/intent-config.json``
#: ``"claim_ttl_hours"``.
DEFAULT_CLAIM_TTL_HOURS = 4.0


#: Adopter-facing invocation hint for run-guidance strings.  The scaffold
#: installs this tool verbatim at ``<target>/tools/intent.py`` -- there is
#: no ``intent`` console entry point -- so every command we *suggest* an
#: adopter type uses the installed script shape, matching the
#: ``work-intents`` doc and the session-start routine.  (Internal
#: docstrings keep the bare ``intent <subcommand>`` man-page label.)
INVOKE_HINT = "python dev/tools/intent.py"


def _format_conflict_warning(
    just_claimed: ClaimRecord,
    overlap: List[Dict[str, object]],
) -> str:
    """Build the conflict-warning string for the signaler.

    The warning fires when a fresh claim overlaps active claims from
    other agents (or other sessions of the same agent), giving the
    signaler immediate, actionable value at the moment of signaling.
    """
    if not overlap:
        return ""
    if len(overlap) == 1:
        header = (
            "intent: CONFLICT CHECK: 1 active claim overlaps your file set:"
        )
    else:
        header = (
            f"intent: CONFLICT CHECK: {len(overlap)} active claims overlap "
            f"your file set:"
        )
    lines = [
        f"intent: claim recorded (id: {just_claimed.id}).",
        header,
    ]
    for active in overlap:
        active_files = active.get("files") or []
        if not isinstance(active_files, list):
            active_files = []
        overlapping = [
            f for f in active_files
            if any(claim_covers(str(f), j) or claim_covers(j, str(f))
                   for j in just_claimed.files)
        ]
        non_overlapping = [f for f in active_files if f not in overlapping]
        files_summary_parts: List[str] = []
        for f in overlapping:
            files_summary_parts.append(f"{f} (overlap)")
        files_summary_parts.extend(non_overlapping)
        files_summary = ", ".join(files_summary_parts) or "(none)"
        action = active.get("action") or ""
        lines.append(
            f"  - id: {active.get('id')}\n"
            f"    agent: {active.get('agent')}\n"
            f"    files: {files_summary}\n"
            f"    action: {action!r}"
        )
    lines.append("")
    lines.append(
        "Consider coordinating with the active claimants or waiting; their "
        "claims cover files you also need to edit."
    )
    return "\n".join(lines) + "\n"


def split_file_tokens(files: Sequence[str]) -> List[str]:
    """Flatten comma-separated ``--files`` / ``--conflicts-with`` tokens
    into individual paths.

    Both CLI options use ``nargs='+'`` (space-separated), but a single
    comma-joined string (``--files "a,b,c"``) is common.  Splitting on
    commas (dropping empties / whitespace) makes space-separated,
    comma-separated, and mixed forms all yield a flat path list.
    Idempotent on already-split input.

    A part with spaces that is not an existing path, and whose
    whitespace-separated pieces include at least two existing paths (read
    from the working tree under the repository root), is a space-joined list
    (a shell variable that was not split). Every piece is recorded, and one
    line on stderr names them. A real path with a space, or a single new
    file with a space in its name, stays one path.
    """
    root = _REPO_ROOT
    out: List[str] = []
    for token in files:
        for part in str(token).split(","):
            part = part.strip()
            if not part:
                continue
            pieces = part.split()
            if (len(pieces) >= 2 and not os.path.lexists(root / part)
                    and sum(os.path.lexists(root / p) for p in pieces) >= 2):
                sys.stderr.write(
                    f"intent: {part!r} is not a path; recorded as "
                    f"{len(pieces)} claims: {', '.join(pieces)}. Quote the "
                    "name and claim again if it is one file.\n"
                )
                out.extend(pieces)
            else:
                out.append(part)
    return out


def _git_path(*args: str) -> Optional[str]:
    """Run an allowlisted ordinary Git read; failure remains unavailable."""
    if args not in {("rev-parse", "--show-toplevel"),
                    ("rev-parse", "--absolute-git-dir")}:
        return None
    try:
        result = _git_read().run_git(str(Path.cwd()), args)
    except RuntimeError:
        return None
    if result.state != "completed" or result.returncode != 0:
        return None
    try:
        value = result.stdout.decode("utf-8", errors="strict").strip()
    except UnicodeError:
        return None
    return value or None


_GIT_READ_MODULE = None


def _git_read():
    """Load the Git reader beside this delivered tools tree by its file path."""
    global _GIT_READ_MODULE
    if _GIT_READ_MODULE is not None:
        return _GIT_READ_MODULE
    caller_dir = os.path.abspath(os.path.dirname(__file__))
    source_suffix = os.path.join(
        "templates", "modules", "team-gated", "_intent")
    if caller_dir.endswith(source_suffix):
        source_root = os.path.abspath(os.path.join(
            caller_dir, os.pardir, os.pardir, os.pardir, os.pardir))
        helper = os.path.join(
            source_root, "templates", "skills", "_lib", "git_read.py")
    else:
        helper = os.path.abspath(os.path.join(
            caller_dir, os.pardir, "git_read.py"))
    spec = importlib.util.spec_from_file_location(
        "_cairn_verified_intent_git_read", helper)
    if spec is None or spec.loader is None:
        raise RuntimeError("intent: Git read helper binding failed")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception:
        raise RuntimeError("intent: Git read helper binding failed") from None
    _GIT_READ_MODULE = module
    return module


def _git_toplevel() -> Optional[Path]:
    """Return the git working-tree root, or ``None`` outside a tree."""
    top = _git_path("rev-parse", "--show-toplevel")
    return Path(top) if top else None


def _resolve_intent_config(repo_root: Path) -> Path:
    """Resolve the intent-config path, preferring the canonical ``dev/.cairn/``
    location with a transitional fallback to the legacy ``dev/intent-config.json``.

    Prefer the canonical path when it exists; fall back to the legacy path when
    only it exists; otherwise return the canonical path -- the location a new
    adopter should use.  A non-existent target reads as "absent", which every
    caller already handles as the warn / default case, so returning the
    canonical path when neither exists changes no behavior for a config-less
    adopter.  Prefer-new (both present) lets an adopter migrate by writing the
    new file without first deleting the old one.
    """
    canonical = repo_root / INTENT_CONFIG_RELPATH_CANONICAL
    if canonical.exists():
        return canonical
    legacy = repo_root / INTENT_CONFIG_RELPATH
    if legacy.exists():
        return legacy
    return canonical


def _read_solo_mode(repo_root: Path) -> bool:
    """Read the tracked solo-mode flag from the intent-config (``dev/.cairn/``
    canonical, ``dev/intent-config.json`` legacy fallback).

    Returns ``True`` only when the file exists, parses as a JSON object,
    and carries ``"solo_mode": true``.  Absent / malformed / false all
    return ``False`` (warn).  A deterministic exemption -- no semantic
    auto-exemption.
    """
    cfg = _resolve_intent_config(repo_root)
    if not cfg.exists():
        return False
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("solo_mode") is True


#: Enforce modes for the pre-commit coordination check (concurrent-session
#: coordination Layer 2 / #53). ``warn`` = surface, exit 0 (never blocks);
#: ``block`` = refuse (non-zero exit) a commit touching a
#: *different* active session's claimed path. **The shipped default (absent /
#: malformed / unrecognized config) is ``warn``** -- Cairn's process checks
#: warn and do not block. An adopter opts in to refusal with an explicit
#: ``"enforce": "block"``.
ENFORCE_MODES = ("warn", "block")


def _read_enforce_mode(repo_root: Path) -> str:
    """Read ``"enforce"`` from the intent configuration. Absent, malformed or
    unrecognized values use ``warn``, the shipped default. Parallel to
    :func:`_read_solo_mode`.

    Note: ``block`` is opt-in; it only refuses a commit when a **different
    live session** holds a **fresh** (within-TTL) claim on a staged path *and*
    the committer has a per-session token (see :func:`precommit_check_impl`).
    An unclaimed staged path only warns in every mode."""
    cfg = _resolve_intent_config(repo_root)
    if not cfg.exists():
        return "warn"
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "warn"
    if not isinstance(data, dict):
        return "warn"
    mode = data.get("enforce")
    return mode if mode in ENFORCE_MODES else "warn"


def _read_claim_ttl_hours(repo_root: Path) -> float:
    """Read ``"claim_ttl_hours"`` from ``dev/intent-config.json``.

    Returns the configured positive float, or :data:`DEFAULT_CLAIM_TTL_HOURS`
    (4.0) when absent / malformed / non-numeric / non-positive. **Fail-safe:**
    any read or parse error degrades to the default rather than raising -- this
    feeds the pre-commit hook, which must never crash."""
    cfg = _resolve_intent_config(repo_root)
    if not cfg.exists():
        return DEFAULT_CLAIM_TTL_HOURS
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return DEFAULT_CLAIM_TTL_HOURS
    if not isinstance(data, dict):
        return DEFAULT_CLAIM_TTL_HOURS
    raw = data.get("claim_ttl_hours")
    if raw is None:
        return DEFAULT_CLAIM_TTL_HOURS
    try:
        ttl = float(raw)
    except (TypeError, ValueError):
        return DEFAULT_CLAIM_TTL_HOURS
    if ttl <= 0:
        return DEFAULT_CLAIM_TTL_HOURS
    return ttl


def _claim_is_stale(
    claim: Dict[str, object],
    ttl_hours: float,
    *,
    now: Optional[datetime.datetime] = None,
) -> bool:
    """True when *claim*'s timestamp is older than *ttl_hours*.

    **A real pre-commit crash class.** Claims stamp an
    **offset-aware** ISO timestamp (``datetime.now().astimezone()``,
    :func:`write_claim`). This parses ``ts`` offset-aware
    (``datetime.fromisoformat``) and compares against an offset-aware *now*, so
    the subtraction never raises the ``TypeError`` an aware/naive mismatch
    would -- the failure mode that would otherwise wedge the git pre-commit
    hook. **Fail-safe:** any missing / non-string / unparseable /
    non-comparable ``ts`` returns ``True`` (treat as stale → excluded from the
    block decision, i.e. *do not block*) and NEVER raises -- a degraded
    timestamp must not wedge the commit (composes with the hook's never-wedge
    invariant). A naive ``ts`` (no offset -- only from a hand-edited or
    foreign-writer log) is localized via ``astimezone()`` so the compare stays
    offset-aware-safe."""
    if now is None:
        now = datetime.datetime.now().astimezone()
    ts_raw = claim.get("ts")
    if not isinstance(ts_raw, str):
        return True
    try:
        claimed = datetime.datetime.fromisoformat(ts_raw)
        if claimed.tzinfo is None:
            # Naive ts: localize so the subtraction is aware-minus-aware.
            claimed = claimed.astimezone()
        return (now - claimed) > datetime.timedelta(hours=ttl_hours)
    except (ValueError, TypeError, OverflowError, OSError):
        # Fail-safe: an unparseable ts must not block (and must not crash).
        return True


def _drop_stale_claims(
    claims: List[Dict[str, object]],
    ttl_hours: float,
    *,
    now: Optional[datetime.datetime] = None,
) -> List[Dict[str, object]]:
    """The subset of *claims* still within *ttl_hours* (fresh enough to block).

    Stale claims are dropped from the **enforcement** set only -- they still
    surface as warnings (the warning path reads the full active set, so a stale
    cross-claim is *seen* but does not *block*). A non-positive *ttl_hours* is
    normalized to the default by :func:`_read_claim_ttl_hours`, so the filter
    always applies a real window."""
    if now is None:
        now = datetime.datetime.now().astimezone()
    return [
        claim for claim in claims
        if not _claim_is_stale(claim, ttl_hours, now=now)
    ]


def _precommit_shebang_is_shell(first_line: str) -> bool:
    """True when ``first_line`` is a shebang naming a POSIX shell.

    The pre-commit installer's narrow-composition guard: a hook whose
    shebang is not a shell (e.g. ``#!/usr/bin/env python``) is foreign
    and refused.  (Distinct from :func:`_first_shebang_is_shell`, which
    governs the post-commit *append* path and treats a missing shebang
    as shell.)
    """
    line = first_line.strip()
    if not line.startswith("#!"):
        return False
    return any(sh in line for sh in ("sh", "bash", "zsh", "dash"))


def _classify_existing_precommit(hook_file: Path) -> str:
    """Classify an existing ``pre-commit`` hook for install safety.

    Returns ``'absent'``, ``'sentinel'`` (carries our block -- safe to
    replace), ``'framework'`` (pre-commit.com / husky), ``'non-shell'``,
    ``'non-executable'``, or ``'foreign'``.  Only ``'absent'`` and
    ``'sentinel'`` are install targets; everything else is refused
    without mutation (narrow v1 composition).
    """
    if not hook_file.exists():
        return "absent"
    try:
        text = hook_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "foreign"
    if PRECOMMIT_SENTINEL_BEGIN in text:
        return "sentinel"
    framework_markers = (
        "generated by pre-commit",
        "pre-commit.com",
        "INSTALL_PYTHON",
        "husky.sh",
        "_/husky",
    )
    if any(marker in text for marker in framework_markers):
        return "framework"
    lines = text.splitlines()
    first = lines[0] if lines else ""
    if not _precommit_shebang_is_shell(first):
        return "non-shell"
    if os.name != "nt" and not (hook_file.stat().st_mode & 0o111):
        return "non-executable"
    return "foreign"


def _precommit_hook_block(python_exe: str, intent_path: Path) -> str:
    """Build the sentinel-wrapped pre-commit hook block.

    The Python handler reads the staged set through the verified Git boundary.
    The shell does not invoke Git or stage a paths file.
    Like the post-commit block, the interpreter + script paths are baked
    in via ``shlex.quote`` (no ``python -m`` PATH/package assumption, no
    shell expansion of a metacharacter-bearing path).  The check's exit code
    **propagates** (no ``|| true``) so ``block`` can refuse the commit.
    The check is fail-open by construction (an internal error returns 0).
    The shipped default is ``warn``, which exits 0. Only ``block`` refuses
    a commit that touches a *different live session's* claimed path.
    With ``warn``, an exemption or no session token, the check exits 0
    and lets any later hook content run, as it does after a clean check.
    """
    py_q = shlex.quote(python_exe)
    path_q = shlex.quote(str(intent_path))
    body = (
        f'{py_q} {path_q} _precommit_check\n'
        'INTENT_RC=$?\n'
        '[ "${INTENT_RC}" -eq 0 ] || exit "${INTENT_RC}"'
    )
    return f"{PRECOMMIT_SENTINEL_BEGIN}\n{body}\n{PRECOMMIT_SENTINEL_END}"


def _strip_precommit_block(text: str) -> str:
    """Return ``text`` with the pre-commit sentinel block removed
    (inclusive of the BEGIN/END marker lines)."""
    out: List[str] = []
    skip = False
    for line in text.splitlines():
        if line.strip() == PRECOMMIT_SENTINEL_BEGIN:
            skip = True
            continue
        if line.strip() == PRECOMMIT_SENTINEL_END:
            skip = False
            continue
        if not skip:
            out.append(line)
    return "\n".join(out)


def _unclaimed_warning(paths: Sequence[str]) -> str:
    """Self-directed warning: staged path(s) with no active claim."""
    lines = [
        "intent: PRE-COMMIT CHECK -- staged path(s) with no active claim:"
    ]
    lines.extend(f"  - {p}" for p in paths)
    lines.append(
        f"Consider `{INVOKE_HINT} claim --files <path> --action <summary>` "
        "before editing,"
    )
    lines.append(
        f"or set {ALLOW_UNCLAIMED_ENV_VAR}=1 for an intentional unclaimed "
        f'commit (or "solo_mode": true in {INTENT_CONFIG_RELPATH_CANONICAL}).'
    )
    return "\n".join(lines) + "\n"


def _other_session_warning(
    overlaps: Dict[str, List[Dict[str, object]]],
) -> str:
    """Coordination warning: staged path(s) held by another active
    claim.  ALWAYS surfaced -- never suppressed by an exemption."""
    lines = [
        "intent: PRE-COMMIT CHECK -- staged path(s) HELD BY ANOTHER "
        "active claim:"
    ]
    for path in sorted(overlaps):
        for claim in overlaps[path]:
            lines.append(
                f"  - {path}  (claim {claim.get('id')!r} by "
                f"{claim.get('agent')!r}: {claim.get('action')!r})"
            )
    lines.append(
        "Another session has an active claim covering these paths; "
        "coordinate before committing."
    )
    return "\n".join(lines) + "\n"


def _unknown_identity_warning() -> str:
    """Self-directed warning: this session's agent identity is
    unresolvable, so a same-session claim cannot be proven."""
    return (
        "intent: PRE-COMMIT CHECK -- UNKNOWN IDENTITY: cannot resolve "
        "this session's agent identity\n"
        f"  ({AGENT_ENV_VAR} unset, no harness session var, and "
        "~/.cairn/agent.json missing or unreadable).\n"
        "  Cannot verify whether you hold claims on the staged paths; "
        "any active-claim overlaps are shown below.\n"
    )


def _compute_overlaps(
    staged_set: set,
    actives: List[Dict[str, object]],
    repo_root: Optional[Path],
    rename_map: Optional[Dict[str, str]],
) -> Dict[str, List[Dict[str, object]]]:
    """Map each staged path to the active claims covering it (rename-aware:
    a staged destination is covered when a claim covers the destination OR
    its rename source -- a `git mv` of a claimed file is the claimed edit)."""
    overlaps: Dict[str, List[Dict[str, object]]] = {}
    renames = rename_map or {}
    for claim in actives:
        claim_files = claim.get("files") or []
        if not isinstance(claim_files, list):
            continue
        stored = [str(f) for f in claim_files]
        for path in staged_set:
            source = renames.get(path)
            names = [path] if source is None else [path, source]
            if any(claim_covers(e, n) for e in stored for n in names):
                overlaps.setdefault(path, []).append(claim)
    return overlaps


def other_session_overlaps(
    overlaps: Dict[str, List[Dict[str, object]]],
    identity: Optional[str],
    token_resolved: bool,
) -> Dict[str, List[Dict[str, object]]]:
    """The subset of *overlaps* held by a **different active session**.

    **The cry-wolf / false-suppress fix:** own-claim suppression runs
    **only** when the committer has a resolvable per-session token
    (*token_resolved*) AND a known identity. Without a token, the identity is
    the bare agent name (shared by every concurrent same-type session), so
    matching on it would *false-suppress* a genuinely different session's
    claim -- a silent coordination miss. In that case every overlap is treated
    as other-session (fail-safe: over-warn, never silently drop)."""
    own_match = (
        token_resolved and bool(identity) and identity != "unknown-agent"
    )
    if not own_match:
        return dict(overlaps)
    out: Dict[str, List[Dict[str, object]]] = {}
    for path, claims in overlaps.items():
        others = [c for c in claims if c.get("agent") != identity]
        if others:
            out[path] = others
    return out


def classify_precommit_warnings(
    staged_set: set,
    actives: List[Dict[str, object]],
    identity: Optional[str],
    *,
    exempt: bool,
    repo_root: Optional[Path] = None,
    rename_map: Optional[Dict[str, str]] = None,
    token_resolved: bool = True,
) -> List[str]:
    """Classify a commit's staged set into ordered warning strings.

    Warning precedence:

    * **Other-session overlap** -- a staged path covered by a *different*
      active session's claim. ALWAYS surfaced -- never suppressed by
      ``exempt``. This is the coordination payoff. Own vs other is gated on
      ``token_resolved``: no per-session token → every overlap is
      other-session (own cannot be proven without a token).
    * **Unclaimed** -- identity known, staged path covered by no claim at
      all.  Suppressed when ``exempt``.
    * **Unknown identity** -- identity unresolved.  Emits the loud
      unknown-identity warning **plus** any visible overlaps (suppressed
      identity line when ``exempt``).
    """
    identity_known = bool(identity) and identity != "unknown-agent"
    overlaps = _compute_overlaps(staged_set, actives, repo_root, rename_map)

    warnings: List[str] = []
    if not identity_known:
        if not exempt:
            warnings.append(_unknown_identity_warning())
        if overlaps:
            warnings.append(_other_session_warning(overlaps))
        return warnings

    other_overlaps = other_session_overlaps(overlaps, identity, token_resolved)
    if other_overlaps:
        warnings.append(_other_session_warning(other_overlaps))
    # Unclaimed = staged paths covered by no claim at all.
    unclaimed = sorted(p for p in staged_set if p not in overlaps)
    if unclaimed and not exempt:
        warnings.append(_unclaimed_warning(unclaimed))
    return warnings


def _nul_paths(data: bytes) -> Optional[List[str]]:
    if not data:
        return []
    if not data.endswith(b"\x00"):
        return None
    try:
        return [part.decode("utf-8", errors="strict")
                for part in data[:-1].split(b"\x00")]
    except UnicodeError:
        return None


def _staged_paths_via_git(
    repo_root: Path, index_file: Optional[str] = None,
) -> Optional[List[str]]:
    """Read staged paths through the verified host-Git boundary.

    ``None`` means unavailable/incomplete; an empty list is a completed empty
    index result and is deliberately distinct for the caller's policy.
    """
    try:
        result = _git_read().read_hook_index(
            str(repo_root), ("diff", "--cached", "--name-only", "-z"),
            index_file=index_file,
        )
    except RuntimeError:
        return None
    if result.state != "completed" or result.returncode != 0:
        return None
    return _nul_paths(result.stdout)


def _committed_paths_via_git(
    repo_root: Path, commit: str,
) -> Optional[List[str]]:
    try:
        result = _git_read().run_git(
            str(repo_root),
            ("diff-tree", "--root", "--no-commit-id", "--name-only",
             "-r", "-z", commit),
        )
    except RuntimeError:
        return None
    if result.state != "completed" or result.returncode != 0:
        return None
    return _nul_paths(result.stdout)


def _head_commit_via_git(repo_root: Path) -> Optional[str]:
    try:
        result = _git_read().run_git(
            str(repo_root), ("rev-parse", "--verify", "HEAD"),
            output_limit=256,
        )
    except RuntimeError:
        return None
    if result.state != "completed" or result.returncode != 0:
        return None
    try:
        value = result.stdout.decode("ascii", errors="strict").strip()
    except UnicodeError:
        return None
    if len(value) not in (40, 64) or any(ch not in "0123456789abcdefABCDEF" for ch in value):
        return None
    return value


def _rename_map_via_git(
    repo_root: Path, index_file: Optional[str] = None,
) -> Optional[Dict[str, str]]:
    """Return ``{normalized_destination: normalized_source}`` for staged
    renames (``git diff --cached --name-status -M -z``).

    Lets the pre-commit check credit a claim on a rename's *source* to its
    staged *destination*, so a ``git mv`` of a claimed file is not flagged
    unclaimed (the claim sits on the source). ``-M`` detects renames (not
    ``-C`` copies). Both sides are normalized with the same
    ``normalize_path`` the claim/staged sets use, so they match. ``None`` is
    unavailable/incomplete; an empty mapping is a completed result."""
    try:
        out = _git_read().read_hook_index(
            str(repo_root),
            ("diff", "--cached", "--name-status", "-M", "-z"),
            index_file=index_file,
        )
    except RuntimeError:
        return None
    if out.state != "completed" or out.returncode != 0:
        return None
    tokens = _nul_paths(out.stdout)
    if tokens is None:
        return None
    rename_map: Dict[str, str] = {}
    i = 0
    while i < len(tokens):
        status = tokens[i]
        if status[:1] == "R":
            # name-status -z renames: ``R<score>\0<source>\0<dest>``.
            if i + 2 < len(tokens):
                source = tokens[i + 1]
                dest = tokens[i + 2]
                rename_map[normalize_path(dest, repo_root=repo_root)] = (
                    normalize_path(source, repo_root=repo_root)
                )
            else:
                return None
            i += 3
        else:
            # ``<status>\0<path>`` for A / M / D / T.
            if i + 1 >= len(tokens):
                return None
            i += 2
    return rename_map


LOCK_RELPATH = "dev/.cairn/cairn-lock.yml"


#: Largest staged file or lock the lock-row check reads (bytes).
_LOCK_ROW_READ_LIMIT = 16 * 1024 * 1024


def _staged_blob_ids(
    repo_root: Path, index_file: Optional[str],
) -> Optional[Dict[str, str]]:
    """Map each staged path to its blob id from the staged index, or ``None``."""
    try:
        result = _git_read().read_hook_index(
            str(repo_root), ("ls-files", "-z", "--cached", "--stage"),
            index_file=index_file,
        )
    except RuntimeError:
        return None
    if result.state != "completed" or result.returncode != 0:
        return None
    ids: Dict[str, str] = {}
    try:
        for record in result.stdout.decode("utf-8", errors="strict").split("\0"):
            if not record:
                continue
            meta, _, path = record.partition("\t")
            fields = meta.split(" ")
            if len(fields) != 3 or not path:
                return None
            if fields[2] == "0" and fields[0] != "160000":  # not a submodule
                ids[path] = fields[1]
    except UnicodeError:
        return None
    return ids


def lock_row_warnings(
    staged: Sequence[str], repo_root: Path, index_file: Optional[str] = None,
) -> Optional[List[str]]:
    """Staged lock-tracked files whose staged bytes do not match the staged
    lock row. ``None`` means the check could not run; an empty list means every
    staged lock-tracked file matches (or none is tracked).

    Reads only staged bytes, so another writer's unstaged edit is never looked
    at. Living-state rows are skipped: they are adopter-written by design.
    Warn-only: the caller never turns this into a refusal.

    Promises:
    - Return the sorted staged lock-tracked paths whose staged bytes differ from
      the staged lock row; an empty list when none differ or no lock is staged.
    - Return None when the check cannot run, never raise for a git or lock-file
      read failure.
    - Read only staged bytes, skip living-state rows, and never turn a mismatch
      into a refusal.
    """
    ids = _staged_blob_ids(repo_root, index_file)
    if ids is None:
        return None
    lock_id = ids.get(LOCK_RELPATH)
    if lock_id is None:
        return []  # no staged lock: not a Cairn-locked tree
    try:
        blobs = _git_read().read_blobs(
            str(repo_root), [lock_id], limit=_LOCK_ROW_READ_LIMIT)
        raw = blobs.get(lock_id)
        if raw is None:
            return None
        text = "\n".join(
            line for line in raw.decode("utf-8").splitlines()
            if not line.lstrip().startswith("#"))
        rows = {
            row["dst"]: row for row in json.loads(text).get("files", [])
            if isinstance(row, dict) and isinstance(row.get("dst"), str)
        }
    except (RuntimeError, OSError, UnicodeError, ValueError, AttributeError):
        return None
    tracked = [
        path for path in staged
        if path in rows and path in ids and not rows[path].get("living_state")
    ]
    if not tracked:
        return []
    try:
        contents = _git_read().read_blobs(
            str(repo_root), [ids[p] for p in tracked],
            limit=_LOCK_ROW_READ_LIMIT)
    except RuntimeError:
        return None
    stale: List[str] = []
    for path in sorted(tracked):
        data = contents.get(ids[path])
        if data is None:
            return None
        want = rows[path].get("hash")
        if want != "sha256:" + hashlib.sha256(data).hexdigest():
            stale.append(path)
    return stale


#: Largest staged file the content check reads (bytes).
_CONTENT_READ_LIMIT = 16 * 1024 * 1024
#: Most hits the refusal lists; the rest are counted.
_CONTENT_HITS_SHOWN = 20
_CONTENT_SCAN_MODULE = None

# Fixed lines: a note never carries exception text, a path or a folder name.
_CONTENT_NOTE_ABSENT = (
    "intent: NOTE -- the content check is not installed; it did not run.\n")
_CONTENT_NOTE_FAILED = (
    "intent: NOTE -- the content check could not run; the commit is "
    "allowed.\n")
_CONTENT_NOTE_LIST = (
    "intent: NOTE -- the content check did not run: the staged list is "
    "unavailable.\n")
_CONTENT_NOTE_BIG = (
    "intent: NOTE -- a staged file over the read limit was not checked for "
    "content.\n")


def _load_content_scan():
    """Load the sibling content scanner by file path from its bytes, with
    no bytecode cache, registered so its dataclasses load.  Raises
    ``FileNotFoundError`` when it is absent and ``RuntimeError`` for any other
    failure."""
    global _CONTENT_SCAN_MODULE
    if _CONTENT_SCAN_MODULE is not None:
        return _CONTENT_SCAN_MODULE
    caller_dir = os.path.abspath(os.path.dirname(__file__))
    parent = os.path.abspath(os.path.join(caller_dir, os.pardir))
    source_suffix = os.path.join(
        "templates", "modules", "team-gated", "_intent")
    if caller_dir.endswith(source_suffix):
        source_root = os.path.abspath(os.path.join(
            caller_dir, os.pardir, os.pardir, os.pardir, os.pardir))
        helper = os.path.join(
            source_root, "templates", "skills", "_lib", "tool_startup.py")
    else:
        helper = os.path.join(parent, "tool_startup.py")
    scanner = os.path.join(parent, "_security", "content", "__init__.py")
    if not os.path.isfile(scanner):
        raise FileNotFoundError("content scanner absent")
    try:
        with open(scanner, "rb") as handle:
            source = handle.read()
        startup = runpy.run_path(helper)
        module = startup["load_source"](
            "_cairn_commit_content_scan", scanner, source, register=True,
            attrs={"__cairn_startup_api__": startup})
    except Exception:
        raise RuntimeError("content scanner binding failed") from None
    _CONTENT_SCAN_MODULE = module
    return module


def _staged_content_refusal(
    staged: Sequence[str], repo_root: Path, index_file: Optional[str] = None,
) -> int:
    """Check staged bytes for the committer's home path and the scanner's
    flags; print the hits and return 1 to refuse, else 0.

    Promises:
    - Return 1 when the staged bytes of any file hold a hit, whatever the
      enforce mode or environment; return 0 otherwise.
    - Print each hit as escaped path, line and pattern id, capped, never the
      line's text, an exception's text or a folder name.
    - Return 0 with one fixed line when the check cannot run; never raise.
    - Skip a staged path with no blob; note a file over the read limit.
    """
    try:
        scan = _load_content_scan()
    except FileNotFoundError:
        sys.stderr.write(_CONTENT_NOTE_ABSENT)
        return 0
    except Exception:  # noqa: BLE001 -- the hook must never wedge a commit
        sys.stderr.write(_CONTENT_NOTE_FAILED)
        return 0
    try:
        ids = _staged_blob_ids(repo_root, index_file)
        if ids is None:
            sys.stderr.write(_CONTENT_NOTE_LIST)
            return 0
        wanted = {p: ids[p] for p in staged if p in ids}
        blobs = _git_read().read_blobs(
            str(repo_root), list(wanted.values()),
            limit=_CONTENT_READ_LIMIT)
        files = []
        too_big = False
        for path in sorted(wanted):
            data = blobs.get(wanted[path])
            if data is None:
                too_big = True
            else:
                files.append((path, data))
        hits, notes = scan.check_commit_text(repo_root, files)
        hits = sorted(hits)
    except Exception:  # noqa: BLE001
        sys.stderr.write(_CONTENT_NOTE_FAILED)
        return 0
    for note in notes:
        sys.stderr.write(f"intent: NOTE -- {note}.\n")
    if too_big:
        sys.stderr.write(_CONTENT_NOTE_BIG)
    if not hits:
        return 0
    lines = [
        f"intent: refusing this commit -- {len(hits)} content hit(s) in "
        "staged files:\n"]
    for path, line, pattern_id in hits[:_CONTENT_HITS_SHOWN]:
        lines.append(f"  - {ascii(path)} line {int(line)}: "
                     f"{ascii(pattern_id)[1:-1]}\n")
    if len(hits) > _CONTENT_HITS_SHOWN:
        lines.append(f"  ... and {len(hits) - _CONTENT_HITS_SHOWN} more\n")
    lines.append(
        "To clear a home-path hit, write ~ or a path inside the checkout. "
        "A cairn-accept marker with a reason (Markdown only, that line and "
        "the next) is for a path that must stay. For another hit, remove "
        "the flagged text, or mark it after reading it. No setting skips "
        "this check.\n")
    sys.stderr.write("".join(lines))
    return 1


def _format_lock_row_warning(stale: Sequence[str]) -> str:
    lines = [
        f"intent: LOCK ROW: {len(stale)} staged file(s) have no matching "
        f"staged row in {LOCK_RELPATH}:"
    ]
    lines.extend(f"  - {path}" for path in stale)
    lines.append(
        "Record each one you changed, then stage the lock: "
        "python install/scaffold.py upgrade --target . --finalize <path>. "
        "Finalize only your own paths (it records whatever is on disk).\n"
    )
    return "\n".join(lines)


def precommit_check_impl(args) -> int:
    """Promises:
    - Return 0 when staged paths or renames cannot be discovered, writing a
      warning to stderr; the check never wedges a commit on its own failure.
    - Warn on stderr for an unclaimed or overlapping staged path and for a stale
      lock row.
    - Return 1 only in ``block`` mode, for a path claimed by a different live
      session whose per-session token is proven; otherwise return 0.
    - Return 1 in every mode, and for an exempt session, when the staged bytes
      hold a content hit (the committer's home path or a scanner flag);
      when that check cannot run, print one fixed line and carry on.
    """
    log_path = (
        Path(args.log_path) if args.log_path is not None else INTENTS_LOG_PATH
    )
    top = _git_toplevel()
    if top is None:
        sys.stderr.write(
            "intent: WARNING -- staged path discovery is unavailable; "
            "pre-commit coordination is unknown (allowing under existing "
            "policy).\n"
        )
        return 0
    # Capture Git's hook-provided index locator once; the helper validates and
    # snapshots it independently for both fixed index comparisons.
    hook_index_file = os.environ.get("GIT_INDEX_FILE")
    if args.paths_from_file:
        try:
            staged = _read_nul_delimited_paths(args.paths_from_file)
        except OSError:
            staged = None
    else:
        staged = _staged_paths_via_git(top, hook_index_file)
    if staged is None:
        sys.stderr.write(
            "intent: WARNING -- staged path discovery is unavailable; "
            "pre-commit coordination is unknown (allowing under existing "
            "policy).\n"
        )
        sys.stderr.write(_CONTENT_NOTE_LIST)
        return 0
    if not staged:
        return 0
    staged_set = {normalize_path(p, repo_root=top) for p in staged}
    # Content check: staged bytes, every mode, no bypass.  It runs before the
    # rename, warn and exempt returns below.
    if _staged_content_refusal(staged, top, hook_index_file):
        return 1
    # Self-derive the rename map regardless of how the staged set arrived
    # (hook --paths-from-file or the fallback) -- the hook body stays
    # --name-only, so the rename info comes from this dedicated call.
    rename_map = _rename_map_via_git(top, hook_index_file)
    if rename_map is None:
        sys.stderr.write(
            "intent: WARNING -- staged rename discovery is unavailable; "
            "pre-commit coordination is unknown (allowing under existing "
            "policy).\n"
        )
        return 0
    identity = resolve_agent_identity()
    # Own-claim suppression requires a real per-session token, not the
    # static agent-name fallback (which collides across same-type sessions).
    token_resolved = resolve_session_token() is not None
    exempt = bool(
        (os.environ.get(ALLOW_UNCLAIMED_ENV_VAR) or "").strip()
    ) or _read_solo_mode(top)
    actives = active_intents(log_path=log_path)
    for warning in classify_precommit_warnings(
        staged_set, actives, identity, exempt=exempt, repo_root=top,
        rename_map=rename_map, token_resolved=token_resolved,
    ):
        sys.stderr.write(warning)

    # Lock rows: always warns, never blocks, and ignores ``enforce``.
    try:
        stale_rows = lock_row_warnings(
            sorted(staged_set), top, hook_index_file)
    except Exception:  # the hook must never wedge a commit
        stale_rows = None
    if stale_rows:
        sys.stderr.write(_format_lock_row_warning(stale_rows))

    # Enforce decision (Layer 2 / #53). Only a *different live session's*
    # fresh (within-TTL) claim can block; warn-mode and any bypass always
    # proceed. The shipped default is ``warn``; refusal is opt-in.
    mode = _read_enforce_mode(top)
    if mode == "warn" or exempt:
        return 0
    # Stale-claim safety: a claim past the TTL still WARNS (above)
    # but cannot block -- a crashed / abandoned session must not wedge a live
    # committer. The TTL parse/compare is fail-safe (never crashes the hook).
    ttl_hours = _read_claim_ttl_hours(top)
    fresh_actives = _drop_stale_claims(actives, ttl_hours)
    overlaps = _compute_overlaps(staged_set, fresh_actives, top, rename_map)
    other = other_session_overlaps(overlaps, identity, token_resolved)
    if not other:
        return 0  # no different-session live claim -> nothing to enforce
    # A no-token committer cannot establish "a *different* live session" (
    # a static identity is shared across same-type sessions, so ownership of an
    # overlapping claim cannot be proven). We do NOT escalate an
    # unprovable-ownership overlap to a block -- the warning already surfaced
    # above (the block keys on a different *live session*; blocking a
    # possibly-own claim is the misfire the proposal's risk section names). But
    # we emit a one-line note so a no-token team sees enforcement was
    # *downgraded*, not that nothing was held -- the proposal's "warn-only with
    # a louder signal" fallback. The real cure (worktree isolation) is in the
    # commit-hygiene doctrine note.
    if not token_resolved:
        sys.stderr.write(
            "intent: cross-claim block WITHHELD -- no per-session token, so "
            "ownership of the overlapping claim cannot be proven (a static "
            "identity is shared across same-type sessions). The overlap is "
            "warned above but not enforced; provide a session token, or use "
            "per-agent worktree isolation (the durable cure).\n"
        )
        return 0
    sys.stderr.write(
        "intent: enforce=block -- refusing this commit (a different "
        f"active session claims a staged path). Override: set "
        f"{ALLOW_UNCLAIMED_ENV_VAR}=1 to commit anyway.\n"
    )
    return 1
