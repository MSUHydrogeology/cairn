#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Work-intent engine — CLI subsystem.

The argparse command surface: claim / release / list / whoami / install-hook /
install-precommit / hooks-status / precommit-check / auto-release dispatch, plus
``main``. The top layer — imports downward from every other subsystem.

"""
from __future__ import annotations

import pathlib

import argparse
import difflib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import List, Optional

from .shared import (
    INTENTS_LOG_PATH, _REPO_ROOT, _read_nul_delimited_paths, claim_covers, normalize_path,
)
from .record_io import (
    ARCHIVE_STAGE_END,
    DEFAULT_PRUNE_GRACE_DAYS,
    _ShortAppend,
    _claim_span_base,
    _claim_state,
    _release_group,
    active_intents,
    claim_has_expired,
    conflict_check,
    prune_released_pairs,
    read_log,
    validate_stage_name,
    write_claim,
    write_release,
    write_stage,
)
from .identity import (
    AGENT_ENV_VAR,
    _load_config,
    effective_harness_vars,
    resolve_agent_identity,
    resolve_session_token,
    stage_identity,
)
from .conflict import (
    _read_claim_ttl_hours,
    INVOKE_HINT,
    _format_conflict_warning,
    _committed_paths_via_git,
    _git_read,
    _head_commit_via_git,
    precommit_check_impl,
    _git_toplevel,
    split_file_tokens,
)
from .hooks import (
    cmd_install_hook,
    _cmd_install_precommit,
    _hook_status,
    _migration_hooks_dir,
)


def _cmd_claim(args) -> int:
    """``intent claim`` -- append claim + emit conflict-warning."""
    log_path = (
        Path(args.log_path) if args.log_path is not None else INTENTS_LOG_PATH
    )
    agent = args.agent or resolve_agent_identity() or "unknown-agent"
    try:
        hold = (_archive_source(args.until_archived)
                if args.until_archived is not None else None)
        record = write_claim(
            agent=agent,
            files=split_file_tokens(args.files),
            action=args.action,
            stem=args.stem,
            hold=hold,
            log_path=log_path,
        )
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"intent: {exc}\n")
        return 2
    overlap = [
        active for active in conflict_check(record.files, log_path=log_path)
        if active.get("id") != record.id
        and not (active.get("agent") == record.agent
                 and _claim_span_base(active) == record.id)
    ]
    if overlap:
        sys.stderr.write(_format_conflict_warning(record, overlap))
    else:
        sys.stderr.write(
            f"intent: claim recorded (id: {record.id}); no active overlaps "
            f"on your file set.\n"
        )
    sys.stdout.write(record.id + "\n")
    return 0


def _unknown_claim_refusal(claim_id: str, claims, released) -> str:
    """Prefer close IDs that have no release yet."""
    unreleased = [cid for cid in claims if cid not in released]
    near = (difflib.get_close_matches(claim_id, unreleased, n=3)
            or difflib.get_close_matches(claim_id, claims, n=3))
    message = f"no claim has id {claim_id!r}; nothing was recorded."
    if near:
        message += " Closest claim ids: " + ", ".join(near) + "."
    return message


def _cmd_release(args) -> int:
    """``intent release`` -- append release record by id."""
    log_path = (
        Path(args.log_path) if args.log_path is not None else INTENTS_LOG_PATH
    )
    claims, released = _claim_state(read_log(log_path=log_path))
    group = _release_group(args.id, claims)
    if not group:
        refusal = _unknown_claim_refusal(args.id, claims, released)
        sys.stderr.write(f"intent: {refusal}\n")
        return 2
    spanned = _claim_span_base(group[0]) is not None
    try:
        for member in group:
            claim_id = str(member["id"])
            if not spanned or claim_id not in released:
                write_release(claim_id=claim_id, commit=args.commit, log_path=log_path)
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"intent: {exc}\n")
        return 2
    sys.stderr.write(
        f"intent: release recorded (id: {args.id}"
        + (f", commit: {args.commit}" if args.commit else "")
        + ").\n"
    )
    return 0


def _committed_archive_header(root, git, object_id):
    """Read a lifecycle header from the exact blob named by the commit diff."""
    if not re.fullmatch(rb"[a-f0-9]{40}(?:[a-f0-9]{24})?", object_id):
        raise ValueError("could not verify the committed archive document")
    result = git.run_git(root, ("cat-file", "blob", object_id.decode("ascii")),
                         output_limit=16 * 1024 * 1024)
    if result.state != "completed" or result.returncode != 0:
        raise ValueError("could not read the committed archive document")
    header = re.split(r"(?m)^## ", result.stdout.decode("utf-8"), maxsplit=1)[0]
    titles = re.findall(r"(?m)^# ([^\r\n]+)", header)
    statuses = re.findall(r"(?m)^\*\*Status\*\*:[ \t]*([^\r\n]+)", header)
    if len(titles) != 1 or len(statuses) != 1 or not titles[0].strip() or not statuses[0].strip():
        raise ValueError("expected one title and one status in the committed archive document")
    living = bool(re.search(r"(?m)^\*\*Type\*\*:[ \t]*living-reference\b", header))
    return titles[0].strip(), statuses[0].strip(), living


def _archive_source(source: str) -> str:
    """Validate an exact active lifecycle document path; no git access."""
    safe = validate_stage_name(source, field="plan")
    path = PurePosixPath(safe)
    if (len(path.parts) != 3 or path.parts[0] != "dev"
            or path.parts[1] not in {"plans", "proposals", "strategy"}
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[^/]+\.md", path.name)
            or path.name.endswith("--appendix.md") or any(c in safe for c in "*?[]")
            or not safe.isprintable()):
        raise ValueError("archive close requires an exact active lifecycle document")
    return safe


def _archive_move(root: Path, source: str, commit: str) -> tuple[int, bytes]:
    """Prove the exact commit moved the lifecycle document into its archive."""
    safe = _archive_source(source)
    path = PurePosixPath(safe)
    target = (path.parent / "archive" / path.name).as_posix()
    git = _git_read()
    move = git.run_git(root, ("diff-tree", "--no-commit-id", "--no-renames", "-r", "-z",
                              commit, "--", safe, target), output_limit=8192)
    if move.state != "completed" or move.returncode != 0:
        raise ValueError("could not read the archive commit")
    fields = move.stdout.split(b"\0")
    changes = {}
    if fields[-1] == b"" and len(fields) == 5:
        for metadata, name in zip(fields[0:4:2], fields[1:4:2]):
            fields_in_change = metadata.split()
            if len(fields_in_change) != 5:
                break
            changes[name] = fields_in_change
    regular = (b"100644", b"100755")
    old_mode, gone, old_blob, _, delete = changes.get(safe.encode(), (None,) * 5)
    absent, new_mode, _, new_blob, add = changes.get(target.encode(), (None,) * 5)
    if (old_mode not in (b":100644", b":100755") or gone != b"000000" or delete != b"D"
            or absent != b":000000" or new_mode not in regular or add != b"A"):
        raise ValueError("the current commit does not move that document to its archive")
    old_title, old_status, old_living = _committed_archive_header(root, git, old_blob)
    new_title, new_status, new_living = _committed_archive_header(root, git, new_blob)
    kind = path.parts[1]
    if kind == "plans":
        valid_transition = (old_status, new_status) == ("ready-to-archive", "archived")
    else:
        terminal = {"accepted", "rejected", "superseded"} if kind == "proposals" else {"settled", "promoted"}
        valid_transition = old_status == new_status and old_status.split(" ", 1)[0] in terminal
        if kind == "strategy" and (old_living or new_living):
            valid_transition = False
    if old_title != new_title or not valid_transition:
        raise ValueError("the committed archive does not preserve the title and expected lifecycle status")
    stamp = git.run_git(root, ("show", "-s", "--format=%ct", commit), output_limit=256)
    if stamp.state != "completed" or stamp.returncode != 0 or not stamp.stdout.strip().isdigit():
        raise ValueError("could not read the archive commit time")
    return int(stamp.stdout.strip()), new_blob


def _archive_commit(root: Path, source: str) -> tuple[str, int]:
    """Prove the move at HEAD for the post-commit hook."""
    _archive_source(source)
    if _git_toplevel() != root:
        raise ValueError("run archive close from the tool's checkout")
    head = _head_commit_via_git(root)
    if head is None:
        raise ValueError("could not read the archive commit")
    stamp, _blob = _archive_move(root, source, head)
    return head, stamp


def _latest_archive_touch(root: Path, source: str, tip: str) -> int:
    """Prove the latest path touch and its archive blob at the captured tip."""
    safe = _archive_source(source)
    path = PurePosixPath(safe)
    target = (path.parent / "archive" / path.name).as_posix()
    git = _git_read()
    result = git.run_git(root, ("log", "--first-parent", "--full-history", "-1",
                                "--format=%H", "--no-renames", tip, "--",
                                ":(literal)" + safe, ":(literal)" + target),
                         output_limit=256)
    candidate = result.stdout.strip()
    if (result.state != "completed" or result.returncode != 0
            or not re.fullmatch(rb"[a-f0-9]{40}(?:[a-f0-9]{24})?", candidate)):
        raise ValueError("could not identify the latest archive path change")
    parents = git.run_git(root, ("rev-list", "--parents", "-n", "1",
                                 candidate.decode("ascii")), output_limit=256)
    if (parents.state != "completed" or parents.returncode != 0
            or len(parents.stdout.split()) != 2
            or parents.stdout.split()[0] != candidate):
        raise ValueError("the archive commit must have exactly one parent")
    stamp, blob = _archive_move(root, safe, candidate.decode("ascii"))
    tree = git.run_git(root, ("ls-tree", "-z", "--full-tree", tip, "--",
                              ":(literal)" + safe, ":(literal)" + target),
                       output_limit=8192)
    expected = (b"100644 blob " + blob + b"\t" + target.encode() + b"\0",
                b"100755 blob " + blob + b"\t" + target.encode() + b"\0")
    if tree.state != "completed" or tree.returncode != 0 or tree.stdout not in expected:
        raise ValueError("the archive document changed after the archive commit")
    return stamp


def _run_declarations(run: str, log_path: Path):
    """Return ``[(when, row)]`` stage declarations for ``run`` via strict read."""
    try:
        rows = read_log(log_path=log_path, strict=True)
    except OSError as exc:
        if isinstance(exc.__cause__, FileNotFoundError):
            return []
        raise
    declarations = []
    for row in rows:
        if row["event"] == "stage" and row["run"] == run:
            when = datetime.fromisoformat(row["ts"].replace("Z", "+00:00"))
            if when.tzinfo is None:
                raise ValueError("this run has a stage without a timezone")
            declarations.append((when, row))
    return declarations


def _close_archived_stage(run, plan, log_path):
    """End the captured declaration after the matching archive commit."""
    line = sys.stdin.readline(4096)
    if not line.endswith("\n") or sys.stdin.read(1):
        raise ValueError("supply the captured stage JSON as one line")
    captured = json.loads(line)
    if (not isinstance(captured, dict)
            or set(captured) != {"event", "ts", "run", "plan", "step"}
            or captured["event"] != "stage" or captured["run"] != run
            or captured["plan"] != plan or captured["step"] == ARCHIVE_STAGE_END):
        raise ValueError("the captured stage is not this run's declaration for the document")
    if _git_toplevel() != _REPO_ROOT:
        raise ValueError("run archive close from the tool's checkout")
    head = _head_commit_via_git(_REPO_ROOT)
    if head is None:
        raise ValueError("could not read the current commit")
    committed_at = _latest_archive_touch(_REPO_ROOT, plan, head)
    # Fix the marker time before reading the stage log. A declaration made
    # while this operation finishes will sort after the marker.
    closed_at = datetime.now(timezone.utc)
    declarations = _run_declarations(run, log_path)
    latest = max((when for when, _row in declarations), default=None)
    latest_rows = [row for when, row in declarations if when == latest]
    if latest_rows != [captured]:
        raise ValueError("the captured stage is no longer this run's latest declaration")
    if int(latest.timestamp()) > committed_at or latest >= closed_at:
        raise ValueError("the captured stage must precede the archive commit")
    if _head_commit_via_git(_REPO_ROOT) != head:
        raise ValueError("the current commit changed before stage close")
    return write_stage(run=run, plan=plan, step=ARCHIVE_STAGE_END, ts=closed_at, log_path=log_path)


def _end_stage(run: str, plan: str, log_path: Path):
    """End this run's active step on ``plan``, or refuse without writing."""
    safe_plan = validate_stage_name(plan, field="plan")
    ended_at = datetime.now(timezone.utc)
    declarations = _run_declarations(run, log_path)
    if not declarations:
        raise ValueError("this run has no step declared; nothing ended")
    latest = max(when for when, _row in declarations)
    latest_rows = [row for when, row in declarations if when == latest]
    if len(latest_rows) != 1:
        raise ValueError("this run has competing stage declarations at its latest time; nothing ended")
    current = latest_rows[0]
    if current["step"] == ARCHIVE_STAGE_END:
        raise ValueError(f"this run's step on {current['plan']} has already ended; nothing ended")
    if current["plan"] != safe_plan:
        raise ValueError(
            f"this run's current step is {current['plan']}, step {current['step']}; nothing ended"
        )
    if latest >= ended_at:
        raise ValueError("the current declaration must precede the end marker; nothing ended")
    return write_stage(run=run, plan=safe_plan, step=ARCHIVE_STAGE_END, ts=ended_at, log_path=log_path)


def _current_stage(run: str, log_path: Path):
    """Return ``(latest_row_or_None, status_line)`` describing ``run``'s latest declaration."""
    declarations = _run_declarations(run, log_path)
    if not declarations:
        return None, "intent: no step declared for this run.\n"
    latest = max(when for when, _row in declarations)
    latest_rows = [row for when, row in declarations if when == latest]
    if len(latest_rows) != 1:
        raise ValueError("this run has competing stage declarations at its latest time")
    current = latest_rows[0]
    if current["step"] == ARCHIVE_STAGE_END:
        return current, (
            f"intent: step on {current['plan']} ended at {current['ts']} "
            f"(run={current['run'][:12]}...).\n"
        )
    return current, (
        f"intent: current step is {current['plan']}, step {current['step']}, "
        f"declared at {current['ts']} (run={current['run'][:12]}...).\n"
    )


def _cmd_stage(args) -> int:
    """``intent stage`` -- declare, inspect, or end a stage for the current run."""
    log_path = (
        Path(args.log_path) if args.log_path is not None else INTENTS_LOG_PATH
    )
    if args.current:
        if args.plan is not None:
            sys.stderr.write("intent: --current takes no --plan.\n")
            return 2
    elif args.plan is None:
        sys.stderr.write("intent: --plan is required with --step, --close-archive, and --end.\n")
        return 2
    try:
        run_hash, provider, run_kind, unidentified = stage_identity(
            args.provider, args.run_kind, args.run, args.parent_session)
        if args.current:
            current, line = _current_stage(run_hash, log_path)
            if getattr(args, "json", False):
                sys.stdout.write(json.dumps(current, ensure_ascii=True, sort_keys=True) + "\n")
            else:
                sys.stdout.write(line)
            return 0
        if args.close_archive:
            record = _close_archived_stage(run_hash, args.plan, log_path)
            action = "closed"
        elif args.end:
            record = _end_stage(run_hash, args.plan, log_path)
            action = "ended"
        else:
            if args.step == ARCHIVE_STAGE_END:
                raise ValueError("the archive end step is reserved")
            record = write_stage(run=run_hash, plan=args.plan, step=args.step, log_path=log_path)
            action = "recorded"
    except (ValueError, OSError, RuntimeError) as exc:
        sys.stderr.write(f"intent: {exc}\n")
        return 2
    if getattr(args, "json", False):
        sys.stdout.write(
            json.dumps(record.to_dict(), ensure_ascii=True, sort_keys=True) + "\n"
        )
    else:
        kind_note = f", kind={run_kind}" if run_kind is not None else ""
        sys.stderr.write(
            f"intent: stage {action} (plan={record.plan!r}, "
            f"step={record.step!r}, run={record.run[:12]}...{kind_note}).\n"
        )
    if provider == "claude" and run_kind == "session" and unidentified:
        sys.stderr.write(f"intent: this step was recorded against the session ({unidentified}). If the "
                         "caller is a delegated agent, it may have replaced the parent's step; the "
                         "parent should declare a step before launching it.\n")
    return 0


#: The versioned machine contract for ``list --format json``.
#: **The schema string is the compatibility fence**: a consumer
#: reads this exact value or refuses, so widening the payload shape means bumping
#: the version rather than hoping every reader copes.  The derived lifecycle
#: board is the first consumer and refuses anything else outright.
LIST_JSON_SCHEMA = "cairn-intent-list/1"

#: The exact record fields the JSON form publishes, in a fixed order.  A closed,
#: enumerated projection rather than the raw log record: the log is append-only
#: and may carry fields a future version adds, and passing those through
#: unfiltered would make the "versioned" claim false the first time one appears.
_LIST_JSON_FIELDS = ("id", "agent", "ts", "action", "stem", "files")


def _cmd_list(args) -> int:
    """``intent list`` -- print active intents (optionally filtered).

    Two projections of **one** reduction: the long-standing human form, and
    ``--format json``, the versioned machine contract.  Both read the same
    ``active_intents`` / ``conflict_check`` result, so the JSON form cannot come
    to disagree with the human one about which claims are active -- and claim /
    release semantics, the conflict rules, the log schema, the hooks and module
    activation are all untouched by it (this addition is *"solely to add the
    versioned JSON `list` output"*).

    The JSON form is deterministic and ASCII-safe: records sort by id, keys sort,
    and ``ensure_ascii=True`` means no raw non-ASCII byte reaches a consumer's
    terminal through this path.  An empty result is an empty ``claims`` list with
    the schema still present -- never the human "no active intents" sentence,
    which a machine reader would have to guess at.
    """
    log_path = (
        Path(args.log_path) if args.log_path is not None else INTENTS_LOG_PATH
    )
    if args.conflicts_with:
        actives = conflict_check(
            split_file_tokens(args.conflicts_with), log_path=log_path,
        )
    else:
        actives = active_intents(log_path=log_path)
    if getattr(args, "format", "text") == "json":
        return _emit_list_json(actives)
    if not actives:
        sys.stdout.write("intent: no active intents.\n")
        return 0
    for active in actives:
        sys.stdout.write(
            f"id={active.get('id')!r}\n"
            f"  agent={active.get('agent')!r}\n"
            f"  ts={active.get('ts')!r}\n"
            f"  files={active.get('files')!r}\n"
            f"  action={active.get('action')!r}\n"
        )
        if active.get("stem"):
            sys.stdout.write(f"  stem={active.get('stem')!r}\n")
    return 0


def _emit_list_json(actives) -> int:
    """Render the active set as the versioned ``cairn-intent-list/1`` payload.

    Every value is coerced to the type the schema promises -- text for the five
    scalar fields, a list of text for ``files`` -- because the log is a
    hand-appendable JSONL file and a reader that trusted its types would be
    trusting a file any editor can corrupt.  A record whose ``files`` is not a
    list contributes an empty list rather than a crash: the human form already
    tolerates that shape, and refusing here would make one malformed historical
    line hide every live claim.
    """
    claims = []
    for active in actives:
        files = active.get("files")
        claims.append({
            "id": str(active.get("id") or ""),
            "agent": str(active.get("agent") or ""),
            "ts": str(active.get("ts") or ""),
            "action": str(active.get("action") or ""),
            "stem": str(active.get("stem") or ""),
            "files": [str(entry) for entry in files]
            if isinstance(files, list) else [],
        })
    claims.sort(key=lambda claim: claim["id"])
    payload = {"schema": LIST_JSON_SCHEMA, "claims": claims}
    sys.stdout.write(
        json.dumps(payload, ensure_ascii=True, sort_keys=True, indent=2) + "\n"
    )
    return 0


def _cmd_prune(args) -> int:
    """Drop released claim/release PAIRS older than the grace window.

    The log is a coordination surface, not an archive.  This never deletes an
    unreleased claim (that is a bug signal -- a session died holding a lock) and
    never drops a line it could not parse; both are reported instead.

    Refuses while an **unreleased claim newer than the adopter's claim-TTL**
    exists, because a recent claim means a live session may still be appending to
    the file this command rewrites.  Not "while *any* claim is active": every
    unreleased claim is active by :func:`active_intents`, so that reading would
    refuse forever and make the never-released report unreachable.

    This command carries the liveness refusal but **not** the handoff owner
    marker or the concurrent-handoff lock.  The rewrite's quiet-window
    precondition -- the full handoff is the session-day's last act -- is an
    operating rule of the ``session-end`` path, so a hand-run prune during active
    sessions relies on the liveness refusal alone.  Prefer ``--dry-run`` there.
    """
    # Single-source the liveness horizon.  `record_io` cannot import
    # `conflict` (conflict imports record_io -- the layering runs one way), so
    # the CLI, which imports both, resolves the ADOPTER-CONFIGURED
    # `claim_ttl_hours` and passes it in.  Without this, an adopter running a
    # 24h TTL would have prune treat a 5h claim as a dead appender while the
    # commit path still treated it as live.
    report = prune_released_pairs(
        older_than_days=args.older_than_days, dry_run=args.dry_run,
        live_within_hours=_read_claim_ttl_hours(pathlib.Path.cwd()),
    )
    if report["refused"]:
        sys.stdout.write(f"intent: prune refused -- {report['refused']}\n")
        return 0
    stale = report["stale_unreleased"]
    if stale:
        sys.stdout.write(
            f"intent: {len(stale)} claim(s) older than "
            f"{args.older_than_days}d were NEVER RELEASED -- reported, not "
            f"deleted (a session that died holding a lock):\n"
        )
        for entry in stale[:10]:
            files = entry.get("files") or []
            shown = ", ".join(files[:3]) + ("..." if len(files) > 3 else "")
            sys.stdout.write(
                f"  {entry['ts']}  {entry.get('agent')}  {shown}\n"
            )
    verb = "would prune" if report["dry_run"] else "pruned"
    sys.stdout.write(
        f"intent: {verb} {report['pruned_pairs']} released pair(s) "
        f"({report['pruned_lines']} line(s)); {report['kept_lines']} kept"
        + (f", {report['unparseable_kept']} unparseable preserved"
           if report["unparseable_kept"] else "")
        + "\n"
    )
    return 0


def _cmd_whoami(args) -> int:
    """``intent whoami`` -- print the resolved per-session agent identity.

    The default output is exactly the ``agent`` field stamped on every
    claim/release record in ``dev/intents.jsonl`` -- so it is the link
    anchor between the intent log and any other per-session surface.

    ``--session-token`` prints just the per-session token (the 8-hex
    ``sha256`` slice of the harness session id) -- the value a per-session
    surface outside the intent log reuses to link back to the same
    session.  Concretely, the reflections channel's filename
    ``<date>-<agent>-<session>.md`` sets ``<session>`` to this token, so
    its ``<agent>-<session>`` tail reconstructs this command's default
    output.  Exits non-zero with no stdout when no harness session id is
    exposed, signalling the caller to fall back to a random token.
    """
    if args.session_token:
        token = resolve_session_token()
        if token is None:
            sys.stderr.write(
                "intent whoami: no harness session id exposed -- no "
                "per-session token (fall back to a random token).\n"
            )
            return 1
        sys.stdout.write(token + "\n")
        return 0
    identity = resolve_agent_identity()
    if identity is None:
        sys.stderr.write(
            "intent whoami: agent identity unresolved (no $CAIRN_AGENT, "
            "harness session id, or config 'agent').\n"
        )
        return 1
    sys.stdout.write(identity + "\n")
    return 0


def _archived_holds(root, actives, committed_list) -> set:
    """The held documents this commit archives, proven by :func:`_archive_commit`.

    Only a held path the commit deletes is checked. Any failure of the check
    leaves that claim held and prints nothing, so a commit is never blamed for
    an unrelated move.
    """
    archived: set = set()
    for row in actives:
        hold = row.get("hold")
        if (not isinstance(hold, str)
                or hold in archived or hold not in committed_list):
            continue
        try:
            _archive_commit(root, hold)
        except Exception:  # noqa: BLE001 -- a failed check keeps the claim held
            continue
        archived.add(hold)
    return archived


def _held_release_notes(released_by_doc: dict[str, set[str]]) -> list[str]:
    """Format one stderr line per archived document naming other sessions' released holds."""
    notes = []
    for doc in sorted(released_by_doc):
        agents = sorted(released_by_doc[doc])
        if len(agents) > 3:
            shown = ", ".join(agents[:3]) + f", and {len(agents) - 3} more"
        else:
            shown = ", ".join(agents)
        notes.append(
            f"intent: released held claims of {shown} at the commit that archives {doc}.\n"
        )
    return notes


def _cmd_auto_release(args) -> int:
    """``intent _auto_release`` -- internal; called by the post-commit hook.

    Resolves identity (fail-soft), reads committed paths, and appends
    release records for the resolved agent's ordinary claims whose files
    intersect the commit and any held claim whose document the commit
    archives. Always exits 0 -- the commit has already landed; the hook must
    never be a nuisance.
    """
    log_path = (
        Path(args.log_path) if args.log_path is not None else INTENTS_LOG_PATH
    )
    try:
        # 1. Read the log first: if nothing is active, return quietly without
        # triggering path discovery or identity warnings.
        claims, released = _claim_state(read_log(log_path=log_path))
        actives = [row for cid, row in claims.items()
                   if cid not in released and not claim_has_expired(row)]
        if not actives:
            return 0

        # 2. Resolve identity quietly before path discovery.
        agent = resolve_agent_identity()

        # 3. Discover committed paths via the verified Git route (or hand-supplied list).
        commit = args.commit
        archived_holds: set = set()
        if args.paths_from_file is None:
            top = _git_toplevel()
            if top is None:
                sys.stderr.write(
                    "intent: WARNING -- committed path discovery is "
                    "unavailable; skipping auto-release.\n"
                )
                return 0
            head = _head_commit_via_git(top)
            if head is None:
                sys.stderr.write(
                    "intent: WARNING -- committed revision is unavailable; "
                    "skipping auto-release.\n"
                )
                return 0
            commit = commit or head
            committed_paths = _committed_paths_via_git(top, head)
            if committed_paths is None:
                sys.stderr.write(
                    "intent: WARNING -- committed path discovery is "
                    "unavailable; skipping auto-release.\n"
                )
                return 0
        else:
            committed_paths = _read_nul_delimited_paths(args.paths_from_file)
        if not committed_paths:
            return 0

        # 4. Warn about CAIRN_AGENT shadowing only when an active claim exists
        # and the commit has paths.
        if agent is not None:
            env_override = os.environ.get(AGENT_ENV_VAR)
            if env_override and env_override.strip():
                config = _load_config()
                shadowed = None
                for _tag, sv in effective_harness_vars(config):
                    if os.environ.get(sv):
                        shadowed = sv
                        break
                if shadowed is not None:
                    sys.stderr.write(
                        f"intent: WARNING -- {AGENT_ENV_VAR}="
                        f"{env_override.strip()!r} is shadowing the per-session "
                        f"identity that would derive from ${shadowed}. A global "
                        f"{AGENT_ENV_VAR} export collapses concurrent same-tool "
                        f"sessions to one identity and can cross-release other "
                        f"sessions' claims; unset it to use per-session "
                        f"derivation (it is an escape hatch, not a profile "
                        f"setting).\n"
                    )

        # 5. Find archived holds on the verified Git route only.
        committed_list = [normalize_path(p) for p in committed_paths]
        if args.paths_from_file is None:
            archived_holds = _archived_holds(top, actives, committed_list)

        # 6. Single release loop: ordinary claims require matching agent; held
        # claims release at their archive commit whichever session holds them.
        released_count = 0
        seen = set()
        released_by_doc: dict[str, set[str]] = {}
        for active in actives:
            claim_id = str(active["id"])
            if claim_id in seen:
                continue
            has_hold = "hold" in active
            if not has_hold and (agent is None or active.get("agent") != agent):
                continue
            group = _release_group(claim_id, claims)
            seen.update(row["id"] for row in group)
            if has_hold:
                hold = active.get("hold")
                ends_now = isinstance(hold, str) and hold in archived_holds
            else:
                original_paths = [
                    str(f) for row in group
                    if isinstance(row.get("files"), list) for f in row["files"]
                ]
                ends_now = any(claim_covers(e, c) for e in original_paths
                               for c in committed_list)
            if ends_now:
                doc_released = 0
                for member in group:
                    member_id = str(member["id"])
                    if member_id in released:
                        continue
                    try:
                        write_release(
                            claim_id=member_id,
                            commit=commit,
                            log_path=log_path,
                        )
                        released_count += 1
                        doc_released += 1
                        released.add(member_id)
                    except (OSError, ValueError) as inner:
                        sys.stderr.write(
                            f"intent: auto-release failed for claim "
                            f"{member_id}: {inner}\n"
                        )
                        if isinstance(inner, _ShortAppend):
                            return 0
                if doc_released and has_hold and active.get("agent") != agent:
                    released_by_doc.setdefault(hold, set()).add(
                        str(active.get("agent") or "unknown-agent")
                    )

        # 7. Count line, then one line per archived document naming other sessions.
        if released_count > 0:
            sys.stderr.write(
                f"intent: auto-released {released_count} "
                f"{'claim' if released_count == 1 else 'claims'} on commit "
                f"{(commit or '')[:8]}.\n"
            )
        for note in _held_release_notes(released_by_doc):
            sys.stderr.write(note)

        # 8. If identity is unresolved, warn only if unreleased active claims remain.
        if agent is None and any(str(row["id"]) not in released for row in actives):
            sys.stderr.write(
                "intent: agent identity not configured ($CAIRN_AGENT "
                "unset, no harness session var, and ~/.cairn/agent.json "
                "missing or unreadable); skipping auto-release for "
                f"commit {(commit or '')[:8]}.\n"
            )
    except Exception as exc:  # noqa: BLE001 -- never block commits
        sys.stderr.write(
            f"intent: _auto_release internal error (commit already landed; "
            f"ignoring): {exc}\n"
        )
    return 0


def _cmd_precommit_check(args) -> int:
    """``intent _precommit_check`` -- the pre-commit hook's worker.

    Emits classified warnings to stderr, then applies the configured enforce
    mode (#53): ``warn`` (exit 0, the shipped default) or opt-in ``block``.
    A block requires a **fresh** (within-TTL) claim from a *different live
    session* on a staged path **and** a per-session token for the committer.
    An unclaimed path still only warns. The bypass environment variable and
    solo mode always exempt the committer. **Fail-open by
    construction:** any internal error returns 0 (the hook no longer carries
    ``|| true``, so a crash must not wedge commits)."""
    try:
        return precommit_check_impl(args)
    except Exception as exc:  # noqa: BLE001 -- fail-open is the contract
        sys.stderr.write(
            f"intent: pre-commit check errored ({exc!r}); allowing the "
            "commit (fail-open).\n"
        )
        return 0


def _cmd_hooks_status(args) -> int:
    """Report both hook states and how to handle any stale or custom hook."""
    try:
        hooks_dir = _migration_hooks_dir()
    except (OSError, RuntimeError) as exc:
        print(f"intent: cannot report hook status: {exc}.", file=sys.stderr)
        return 1
    print("intent hooks-status:")
    for name, label, command in (
        ("post-commit", "auto-release", "install-hook"),
        ("pre-commit", "work-intent check", "install-precommit"),
    ):
        status = _hook_status(hooks_dir, name)
        print(f"  {name} ({label}): {status}")
        if status == "stale":
            print(f"  -> refresh {name}: {INVOKE_HINT} {command} --refresh")
        elif status == "manual-review":
            print(f"  -> inspect {name} locally or update it through its hook framework.")
        elif status == "not-installed":
            print(f"  -> optional install {name}: {INVOKE_HINT} {command}")
    return 0


def _build_parser():
    import argparse

    parser = argparse.ArgumentParser(
        prog=INVOKE_HINT,
        description=(
            "Work-intent helper: append-only JSONL substrate for pre-edit "
            "coordination signals. See the work-intents module for "
            "the commands."
        ),
    )
    parser.add_argument(
        "--log-path",
        default=None,
        help=(
            "Override the active intent log path (default: "
            "dev/intents.jsonl in the repo root). Mainly for tests."
        ),
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_claim = sub.add_parser(
        "claim",
        help=(
            "Record a new claim. Runs an immediate conflict-check against "
            "active claims; warns to stderr on overlap. Prints the new "
            "claim id to stdout."
        ),
    )
    p_claim.add_argument(
        "--files", nargs="+", required=True,
        help=(
            "One or more files this claim covers. Space- or comma-separated "
            "(or a mix)."
        ),
    )
    p_claim.add_argument(
        "--action", required=True, help="Short verb-phrase naming the work.",
    )
    p_claim.add_argument(
        "--stem", default=None,
        help=(
            "Optional short topic key. Use when long --files lists + verbose "
            "--action would blow the 512-byte record cap."
        ),
    )
    p_claim.add_argument(
        "--until-archived", default=None, metavar="PATH",
        help=(
            "Hold this claim until the commit that archives PATH (the exact "
            "active proposal, plan or strategy document, e.g. "
            "dev/proposals/2026-12-08-x.md). Only the implementer's claim, "
            "taken after acceptance, carries it. Released at that archive "
            "commit, whichever session makes that commit, or after the 7-day "
            "claim expiry; an ordinary commit does not release it."
        ),
    )
    p_claim.add_argument(
        "--agent", default=None,
        help=(
            "Override agent identity (default: $CAIRN_AGENT, a harness "
            "session id, ~/.cairn/agent.json, or 'unknown-agent')."
        ),
    )
    p_claim.set_defaults(func=_cmd_claim)

    p_release = sub.add_parser(
        "release", help="Record a release event for an existing claim.",
    )
    p_release.add_argument(
        "id", help="The claim id (as returned by `intent claim`).",
    )
    p_release.add_argument(
        "--commit", default=None,
        help=(
            "Optional short SHA of the releasing commit (populated by the "
            "post-commit hook; omit for manual release)."
        ),
    )
    p_release.set_defaults(func=_cmd_release)

    p_stage = sub.add_parser(
        "stage",
        help="Record, inspect, or end the active plan/step stage declaration for the current run.",
    )
    p_stage.add_argument(
        "--plan", default=None,
        help="Relative forward-slash plan path or identifier (required with --step, --close-archive, or --end).",
    )
    stage_action = p_stage.add_mutually_exclusive_group(required=True)
    stage_action.add_argument(
        "--step",
        help="Active step name or identifier within the plan.",
    )
    stage_action.add_argument(
        "--close-archive", action="store_true",
        help="Close the stage captured on stdin after its document's archive commit.",
    )
    stage_action.add_argument(
        "--end", action="store_true",
        help="End this run's active step on --plan so later work stays untied.",
    )
    stage_action.add_argument(
        "--current", action="store_true",
        help="Print this run's active or ended step without writing to the log.",
    )
    p_stage.add_argument(
        "--run", default=None,
        help="Native run ID when the harness cannot supply it. Pair it with --provider.",
    )
    p_stage.add_argument("--provider", choices=("codex", "claude", "antigravity"),
                         help="Which provider supplied the native run ID.")
    p_stage.add_argument("--run-kind", choices=("thread", "session", "agent", "conversation"),
                         help="Native run kind. A delegated run uses agent.")
    p_stage.add_argument("--parent-session", help="Native parent session of a delegated run.")
    p_stage.add_argument(
        "--json", action="store_true",
        help="Emit the hashed JSON stage record to stdout.",
    )
    p_stage.set_defaults(func=_cmd_stage)

    p_list = sub.add_parser(
        "list", help="Print active intents (claims without matching releases).",
    )
    p_list.add_argument(
        "--conflicts-with", nargs="+", default=None,
        help=(
            "Filter to active intents whose file sets intersect these paths. "
            "Space- or comma-separated (or a mix)."
        ),
    )
    p_list.add_argument(
        "--format", choices=("text", "json"), default="text",
        metavar="{text,json}",
        help=(
            f"'json' emits the versioned {LIST_JSON_SCHEMA} machine contract "
            "(deterministic, ASCII-safe); 'text' (default) is the unchanged "
            "human form."
        ),
    )
    p_list.set_defaults(func=_cmd_list)

    p_prune = sub.add_parser(
        "prune",
        help=(
            "Drop RELEASED claim/release pairs older than the grace window. "
            "Never deletes an unreleased claim or an unparseable line; "
            "refuses while any claim is active."
        ),
    )
    p_prune.add_argument(
        "--older-than-days", type=int, default=DEFAULT_PRUNE_GRACE_DAYS,
        help=f"Grace window in days (default: {DEFAULT_PRUNE_GRACE_DAYS}).",
    )
    p_prune.add_argument(
        "--dry-run", action="store_true",
        help="Report what would be pruned and write nothing.",
    )
    p_prune.set_defaults(func=_cmd_prune)

    p_whoami = sub.add_parser(
        "whoami",
        help=(
            "Print the resolved per-session agent identity (the intent "
            "log's `agent` field). --session-token prints just the "
            "per-session hash token, the value the reflections channel "
            "reuses as <session> so the two surfaces link."
        ),
    )
    p_whoami.add_argument(
        "--session-token", action="store_true",
        help=(
            "Print only the per-session token (8-hex sha256 of the harness "
            "session id), not the full <tool_tag>-<token> identity. Exits "
            "non-zero with no output when no harness session id is exposed."
        ),
    )
    p_whoami.set_defaults(func=_cmd_whoami)

    p_install = sub.add_parser(
        "install-hook",
        help=(
            "Install (or uninstall) the post-commit auto-release hook. "
            "Opt-in: the scaffold never runs this for you."
        ),
    )
    post_mode = p_install.add_mutually_exclusive_group()
    post_mode.add_argument(
        "--uninstall", action="store_true",
        help="Remove the previously-installed sentinel block.",
    )
    post_mode.add_argument(
        "--refresh", action="store_true",
        help="Refresh only a recognized stale Cairn block.",
    )
    p_install.add_argument(
        "--python", default=None,
        help=(
            "Interpreter to bake into the generated hook (default: "
            "$CAIRN_PYTHON or this run's interpreter). Never a bare 'python'."
        ),
    )
    p_install.set_defaults(func=cmd_install_hook)

    p_install_pre = sub.add_parser(
        "install-precommit",
        help=(
            "Install (or uninstall) the pre-commit work-intent check. "
            "It is opt-in; by default it only warns, including on proven fresh "
            "cross-session conflicts (set enforce to block to refuse them). The scaffold never "
            "runs this for you."
        ),
    )
    pre_mode = p_install_pre.add_mutually_exclusive_group()
    pre_mode.add_argument(
        "--uninstall", action="store_true",
        help="Remove the previously-installed sentinel block.",
    )
    pre_mode.add_argument(
        "--refresh", action="store_true",
        help="Refresh only a recognized stale Cairn block.",
    )
    p_install_pre.add_argument(
        "--python", default=None,
        help=(
            "Interpreter to bake into the generated hook (default: "
            "$CAIRN_PYTHON or this run's interpreter). Never a bare 'python'."
        ),
    )
    p_install_pre.set_defaults(func=_cmd_install_precommit)

    p_status = sub.add_parser(
        "hooks-status",
        help=(
            "Report install state of BOTH the post-commit auto-release "
            "and the pre-commit work-intent-check hooks."
        ),
    )
    p_status.set_defaults(func=_cmd_hooks_status)

    p_precheck = sub.add_parser(
        "_precommit_check",
        help="Internal: called by the pre-commit work-intent-check hook.",
    )
    p_precheck.add_argument(
        "--paths-from-file", default=None,
        help="Path to a NUL-delimited file listing the staged paths.",
    )
    p_precheck.set_defaults(func=_cmd_precommit_check)

    p_auto = sub.add_parser(
        "_auto_release", help="Internal: called by the post-commit hook.",
    )
    p_auto.add_argument(
        "--commit", default=None, help="SHA of the just-landed commit.",
    )
    p_auto.add_argument(
        "--paths-from-file", default=None,
        help="Path to a NUL-delimited file listing the committed paths.",
    )
    p_auto.set_defaults(func=_cmd_auto_release)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Dispatch work-intent commands.

    Promises:
    - Dispatch claim, release, stage, listing and hook commands to their owning operations.
    - Close only the captured current stage of the same run after its document's verified archive, including after unrelated commits.
    - Release every claim held on a document at the commit that archives it, whichever session holds it.
    - Report command outcomes and conflicting claims through the CLI.
    - Report retired hook launchers and offer per-hook opt-in refresh.
    """
    parser = _build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
