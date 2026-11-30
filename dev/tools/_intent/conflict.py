#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Work-intent engine — conflict-check subsystem.

Pre-commit conflict detection: claim-TTL / stale-claim policy, the
staged-path-vs-other-claim decision, incident-tracker recording, and the
warn/confirm/block enforcement (incl. the no-TTY confirm degrade-to-block). Its
fail-open TTL/stale fallback (`_claim_is_stale` errors -> treat-as-stale ->
dropped from the block set) is preserved verbatim across the move.

Depends on the shared, record-I/O, and identity leaves. A few cross-subsystem
primitives are co-located here, at their earliest consumer, to keep the package
acyclic (the later git-hook-install + CLI layers import them from here):
PRECOMMIT_SENTINEL_BEGIN / PRECOMMIT_SENTINEL_END, _git_path, _git_toplevel, INVOKE_HINT.

Promises:
- Compare staged paths with active claims and apply the configured pre-commit mode.
- Treat stale claims as advisory and block only overlaps with a proven different live session.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import shlex
import stat
import sys
import types
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .shared import (
    INTENTS_LOG_PATH,
    _REPO_ROOT,
    _read_nul_delimited_paths,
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


#: Sensing write-path (self-evolution-loop Part B): where the pre-commit hook
#: records a work-intent collision as an ``incident-trackers`` row, and the
#: adopter-defined event-class name for it. Both overridable in
#: ``dev/intent-config.json`` (``"incident_log_path"`` / ``"incident_event_class"``).
#: The default tracker is the staged-index / coordination collision log (the
#: D-IR3-cited surface). Recording is **best-effort & fail-safe**: it never
#: blocks, slows, or fails a commit, and only ever *appends a row* -- never
#: a ``git reset`` or index mutation.
INCIDENT_LOG_RELPATH_DEFAULT = "dev/measurement/collision_log.md"


INCIDENT_EVENT_CLASS_DEFAULT = "work-intent-claim-conflict"


#: Adopter-facing invocation hint for run-guidance strings.  The scaffold
#: installs this tool verbatim at ``<target>/tools/intent.py`` -- there is
#: no ``intent`` console entry point -- so every command we *suggest* an
#: adopter type uses the installed script shape, matching the
#: ``coordination-tiers`` doc and the session-start routine.  (Internal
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
    just_claimed_set = set(just_claimed.files)
    for active in overlap:
        active_files = active.get("files") or []
        if not isinstance(active_files, list):
            active_files = []
        overlapping = [f for f in active_files if f in just_claimed_set]
        non_overlapping = [
            f for f in active_files if f not in just_claimed_set
        ]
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
    """
    out: List[str] = []
    for token in files:
        for part in str(token).split(","):
            part = part.strip()
            if part:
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


_GIT_READ_SHA256 = "e29f38935490c2619130bdf79fc072088618221bb0d2e64ff404c61aff3d5a7a"
_GIT_READ_MAX_BYTES = 256 * 1024
_GIT_READ_MODULE = None


def _git_read():
    """Execute the once-read, pinned helper beside this delivered tools tree."""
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
    drive, tail = os.path.splitdrive(helper)
    current = drive + os.sep
    checked = []
    try:
        for part in tail.lstrip(os.sep).split(os.sep):
            if not part:
                continue
            current = os.path.join(current, part)
            info = os.lstat(current)
            attrs = getattr(info, "st_file_attributes", 0)
            if (stat.S_ISLNK(info.st_mode)
                    or attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
                raise OSError
            if current != helper and not stat.S_ISDIR(info.st_mode):
                raise OSError
            checked.append((current, info))
        before = checked[-1][1]
        if (not stat.S_ISREG(before.st_mode) or before.st_size < 0
                or before.st_size > _GIT_READ_MAX_BYTES):
            raise OSError
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(helper, flags)
        try:
            opened = os.fstat(fd)

            def key(row):
                owner = (
                    int(getattr(row, "st_uid", 0) or 0),
                    int(getattr(row, "st_gid", 0) or 0),
                    int(getattr(row, "st_file_attributes", 0) or 0),
                    int(getattr(row, "st_reparse_tag", 0) or 0),
                )
                if stat.S_ISDIR(row.st_mode):  # folder times are noise
                    return (int(row.st_dev), int(row.st_ino),
                            int(row.st_mode), *owner)
                return (
                    int(row.st_dev), int(row.st_ino), int(row.st_mode),
                    int(row.st_size), int(row.st_mtime_ns),
                    int(row.st_ctime_ns), *owner,
                )

            def opened_matches(path_info, descriptor_info):
                if (not stat.S_ISREG(path_info.st_mode)
                        or not stat.S_ISREG(descriptor_info.st_mode)):
                    return False
                opened_compare_key = list(key(descriptor_info))
                if os.name == "nt":
                    path_birth = getattr(path_info, "st_birthtime_ns", None)
                    descriptor_birth = getattr(
                        descriptor_info, "st_birthtime_ns", None)
                    if (type(path_birth) is not int
                            or type(descriptor_birth) is not int
                            or path_info.st_ctime_ns != path_birth
                            or path_birth != descriptor_birth):
                        return False
                    opened_compare_key[5] = descriptor_birth
                return tuple(opened_compare_key) == key(path_info)

            if not opened_matches(before, opened):
                raise OSError
            chunks = []
            remaining = _GIT_READ_MAX_BYTES + 1
            while remaining:
                part = os.read(fd, min(65536, remaining))
                if not part:
                    break
                chunks.append(part)
                remaining -= len(part)
            source = b"".join(chunks)
            after = os.fstat(fd)
            after_chain = [(name, os.lstat(name)) for name, _ in checked]
            if (key(after) != key(opened)
                    or tuple((name, key(row)) for name, row in after_chain)
                    != tuple((name, key(row)) for name, row in checked)
                    or len(source) != opened.st_size
                    or len(source) > _GIT_READ_MAX_BYTES):
                raise OSError
        finally:
            os.close(fd)
    except (OSError, IndexError):
        raise RuntimeError("intent: Git read helper binding failed") from None
    if hashlib.sha256(source).hexdigest() != _GIT_READ_SHA256:
        raise RuntimeError("intent: Git read helper binding failed")
    module = types.ModuleType("_cairn_verified_intent_git_read")
    module.__file__ = "<verified tools/git_read.py buffer>"
    try:
        exec(compile(source, module.__file__, "exec", dont_inherit=True),
             module.__dict__)
        module.bind_verified_source(source, _GIT_READ_SHA256)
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
#: ``confirm`` = prompt, proceed on acknowledgement, degrade to ``block`` with
#: no TTY; ``block`` = refuse (non-zero exit) a commit touching a
#: *different* active session's claimed path. **The shipped default (absent /
#: malformed / unrecognized config) is ``warn``** -- Cairn's process checks
#: warn and do not block. An adopter opts in to refusal with an explicit
#: ``"enforce": "block"`` (or ``"confirm"``).
ENFORCE_MODES = ("warn", "confirm", "block")


def _read_enforce_mode(repo_root: Path) -> str:
    """Read ``"enforce"`` from ``dev/intent-config.json`` -- ``warn`` /
    ``confirm`` / ``block``. **Absent / malformed / unrecognized → ``warn``**
    -- the shipped default: surface the overlap, never refuse. An adopter opts
    in to refusal with an explicit ``"enforce": "block"``. Parallel to
    :func:`_read_solo_mode`.

    Note: ``block`` is opt-in; it only refuses a commit when a **different
    live session** holds a **fresh** (within-TTL) claim on a staged path *and*
    the committer has a per-session token (see :func:`_precommit_check_impl`).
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


def _read_incident_config(repo_root: Path) -> Tuple[str, str]:
    """``(incident_log_path, event_class)`` from ``dev/intent-config.json``.

    Fail-safe: absent / malformed / non-string values fall back to
    :data:`INCIDENT_LOG_RELPATH_DEFAULT` / :data:`INCIDENT_EVENT_CLASS_DEFAULT`.
    """
    log_path = INCIDENT_LOG_RELPATH_DEFAULT
    event_class = INCIDENT_EVENT_CLASS_DEFAULT
    cfg = _resolve_intent_config(repo_root)
    try:
        if cfg.exists():
            data = json.loads(cfg.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                lp = data.get("incident_log_path")
                ec = data.get("incident_event_class")
                if isinstance(lp, str) and lp.strip():
                    log_path = lp.strip()
                if isinstance(ec, str) and ec.strip():
                    event_class = ec.strip()
    except (OSError, ValueError):
        pass
    return log_path, event_class


def _describe_collision(other: Dict[str, List[Dict[str, object]]]) -> str:
    """A one-line, pipe-safe description of an other-session overlap."""
    paths = sorted(other.keys())
    agents = sorted({
        str(c.get("agent", "?"))
        for claims in other.values() for c in claims
    })
    return (
        f"work-intent collision: staged path(s) {', '.join(paths[:5])} "
        f"held by another session ({', '.join(agents[:5])})"
    )


def _incident_tracker_skeleton(event_class: str) -> str:
    """A minimal but machine-evaluable incident tracker (created when the
    configured log is absent -- the 'closed' failure mode: create the log,
    do not silently drop the incident)."""
    return (
        "# Coordination incident log (auto-created by the work-intent hook)\n\n"
        "**Rolling window**: 14 days.\n\n"
        "## What counts\n\n"
        f"* **Class name** -- `{event_class}` (auto-recorded by the "
        "work-intent pre-commit hook).\n"
        "* **Criteria for \"same shape\" recurrence** -- <define>; until you "
        "do, the rate-limit gate counts by event-class match within the "
        "rolling window.\n"
        "* **What does NOT count** -- `Impact = prevented` / `non-conflict` "
        "rows (base-rate visibility only).\n\n"
        "## Incidents\n\n"
        "| Date | Event Class | Description | Recurrence-Window Match "
        "| Impact | Migrated From Reflection | Resolved By |\n"
        "|------|-------------|-------------|------------------------"
        "|--------|-------------------------|-------------|\n"
    )


def _insert_incident_row(path: Path, row: str) -> None:
    """Insert *row* after the last data row of the ``## Incidents`` markdown
    table, atomically (write a temp file + ``os.replace``). Falls back to an
    EOF append if the table cannot be located -- the row is never dropped."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    insert_at: Optional[int] = None
    in_incidents = False
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("## ") and stripped[3:].strip().lower().startswith(
            "incidents"
        ):
            in_incidents = True
            continue
        if in_incidents:
            if stripped.startswith("## "):
                break  # next section -- the table ended above
            if stripped.startswith("|"):
                insert_at = i + 1  # just after this table row
    if insert_at is None:
        new_text = text + ("" if text.endswith("\n") else "\n") + row
    else:
        new_text = "".join(lines[:insert_at]) + row + "".join(lines[insert_at:])
    tmp = path.with_name(path.name + ".intent-incident.tmp")
    tmp.write_text(new_text, encoding="utf-8")
    os.replace(tmp, path)


def _record_incident(
    repo_root: Path, *, impact: str, description: str,
) -> None:
    """Append one incident row to the configured tracker -- **best-effort,
    fail-safe, non-blocking**. Creates a minimal tracker if absent
    ('closed': create, don't drop). On ANY error, writes a *visible* skip note
    to stderr and returns -- it never raises and never affects the
    commit's exit code. Only ever appends a row."""
    try:
        log_path, event_class = _read_incident_config(repo_root)
        today = datetime.datetime.now().astimezone().date().isoformat()
        desc = description.replace("|", r"\|").replace("\n", " ").strip()[:200]
        # ``direct`` = logged without passing through a reflection; ``pending``
        # = no resolution yet; ``auto`` = recurrence to be evaluated by the
        # inference tool, not computed in the fail-safe hot path.
        row = (
            f"| {today} | {event_class} | {desc} | auto | {impact} "
            "| direct | pending |\n"
        )
        path = repo_root / log_path
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(_incident_tracker_skeleton(event_class), encoding="utf-8")
        _insert_incident_row(path, row)
    except Exception as exc:  # noqa: BLE001 -- fail-safe; never wedge a commit
        sys.stderr.write(
            f"intent: could not record the coordination incident "
            f"({exc!r}); the commit is unaffected. Record it by hand if your "
            "team tracks recurrence.\n"
        )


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
    **propagates** (no ``|| true``) so the ``confirm`` / ``block`` enforce
    modes can refuse the commit; the check is fail-open by construction (an
    internal error returns 0). The shipped default is ``warn``, which exits 0;
    only an opted-in ``block`` (or ``confirm``) refuses a claim on a path a
    *different live session* holds. ``warn`` mode, an exempt/no-token
    committer, and any clean (0) result exit 0 and fall through to any
    composed later hook content.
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
        claim_set = {
            normalize_path(str(f), repo_root=repo_root) for f in claim_files
        }
        for path in staged_set:
            source = renames.get(path)
            if path in claim_set or (source is not None and source in claim_set):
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


def _confirm_tty():
    """An open ``r+`` handle to the controlling terminal, or ``None``.

    ``confirm`` mode prompts here -- not via ``sys.stdin``, which a git hook
    redirects to ``/dev/null``. No controlling terminal (a headless / CI
    agent) → ``None`` → ``confirm`` degrades to ``block``. Factored for
    test injection."""
    try:
        return open("/dev/tty", "r+")  # noqa: SIM115
    except OSError:
        return None


def _confirm_proceed() -> bool:
    """Prompt the controlling terminal for explicit acknowledgement.
    No TTY → ``False`` (caller degrades to ``block``)."""
    tty = _confirm_tty()
    if tty is None:
        return False
    try:
        tty.write(
            "intent: a DIFFERENT active session claims a staged path. "
            "Proceed with this commit? [y/N] "
        )
        tty.flush()
        ans = (tty.readline() or "").strip().lower()
    except OSError:
        return False
    finally:
        try:
            tty.close()
        except OSError:
            pass
    return ans in ("y", "yes")


def _precommit_check_impl(args) -> int:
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
        return 0
    if not staged:
        return 0
    staged_set = {normalize_path(p, repo_root=top) for p in staged}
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
        # No-token ownership is unprovable -> not classifiable as a different
        # session's collision, so we record NO incident (tagging it would
        # over-count the rate-limit gate -- the named mis-tag failure).
        return 0
    # A provably-different live session's fresh claim overlaps a staged path
    # (the incident's Impact bakes in the enforce decision under an opted-in
    # block or confirm). The recording is best-effort & fail-safe -- it never
    # changes the return value below.
    incident_desc = _describe_collision(other)
    if mode == "block":
        sys.stderr.write(
            "intent: enforce=block -- refusing this commit (a different "
            f"active session claims a staged path). Override: set "
            f"{ALLOW_UNCLAIMED_ENV_VAR}=1 to commit anyway.\n"
        )
        # Blocked -> the collision was *prevented* by the structural gate.
        _record_incident(top, impact="prevented", description=incident_desc)
        return 1
    # confirm: proceed only on explicit acknowledgement; no TTY -> block.
    if _confirm_proceed():
        # Proceeded past a confirmed different-session claim -> *occurred*
        # (a knowing override; the signal the rate-limit gate counts).
        _record_incident(top, impact="occurred", description=incident_desc)
        return 0
    sys.stderr.write(
        "intent: enforce=confirm -- not acknowledged (or no TTY); refusing "
        f"(degraded to block). Override: set {ALLOW_UNCLAIMED_ENV_VAR}=1.\n"
    )
    # Degraded to block -> *prevented*.
    _record_incident(top, impact="prevented", description=incident_desc)
    return 1
