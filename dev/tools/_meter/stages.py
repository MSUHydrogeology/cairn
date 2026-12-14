# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Plan declarations and the assignment of replies to steps."""
from __future__ import annotations

import json
import re
from bisect import bisect_right
from datetime import datetime, timezone
from operator import itemgetter
from pathlib import Path

from .config import (
    ARCHIVE_STAGE_END,
    MAX_CLAIM_BYTES,
    MAX_CLAIM_LINE,
    MAX_RETAINED_STAGES,
    MAX_RUN_ID_CHARS,
    STAGE_NAME_MAX_CHARS,
    STAGE_RESERVED_NAMES,
    Unavailable,
    _digest,
    _kernel,
    _reject_constant,
    _timestamp,
    _unique_object,
)


def capture_project_stages(project):
    """Read the project's work log (`dev/intents.jsonl`) for stage lines, never through a link.

    Promises:
    - Return ``(stages, skipped, status)`` from the project's
      ``dev/intents.jsonl``, read without following a link.
    - Return no stages and ``attribution_unavailable`` when the log is missing,
      linked, not regular or still changing after one reread.
    - Raise ``Unavailable`` for an oversized log or any other failed read.
    """
    root = Path(project["path"])
    target = root / "dev" / "intents.jsonl"
    kernel = _kernel()
    try:
        for attempt in (1, 2):  # a log another session appends to can change during one read; read again once
            try:
                raw = kernel.read_regular_bytes(target, MAX_CLAIM_BYTES, root=root)
                break
            except kernel.RegularFileTooLarge:
                raise Unavailable("source_budget_exceeded") from None
            except (OSError, kernel.LifecycleError):  # missing, linked, not a regular file or unreadable
                if attempt == 2:
                    return [], 0, "attribution_unavailable"
        lines = raw.splitlines(keepends=True)
        stages, skipped = _stage_snapshot(project["alias"], lines)
        return stages, skipped, "capture_gap" if not stages else "captured"
    except Unavailable:
        raise
    except (OSError, KeyError, TypeError, ValueError):
        raise Unavailable("source_read_unavailable") from None


def _capture_all_stages(config):
    """Capture stage declarations and skip counts across configured projects."""
    stages, status, remotes, skipped_by_alias = [], set(), [], {}
    for project in sorted(config["projects"], key=lambda item: item["alias"]):
        remotes.append({"alias": project["alias"], "remote": project["remote"]})
        project_stages, skipped, stage_status = capture_project_stages(project)
        stages.extend(project_stages)
        skipped_by_alias[project["alias"]] = skipped
        status.add(stage_status)
    if not status:
        status.add("attribution_unavailable")
    return stages, remotes, status, skipped_by_alias


def _utc_stamp(value):
    parsed = datetime.fromisoformat(_timestamp(value).replace("Z", "+00:00"))
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


_CLAIM_AGENT = re.compile(  # vendor-ok: matches existing source-session intent tags
    r"^(codex|claude|antigravity)-([0-9a-f]{8})$")


def _has_control_chars(value):
    return any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)


def _safe_stage_name(value):
    if not isinstance(value, str) or not value or value != value.strip():
        return None
    if len(value) > STAGE_NAME_MAX_CHARS or _has_control_chars(value):
        return None
    if value.startswith("/") or "\\" in value or ":" in value:
        return None
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts) or "/".join(parts) != value:
        return None
    if value in STAGE_RESERVED_NAMES:
        return None
    return value


def _run_key_from_raw(raw_id):
    if not isinstance(raw_id, str):
        return None
    cleaned = raw_id.strip()
    if not cleaned or len(cleaned) > MAX_RUN_ID_CHARS or _has_control_chars(cleaned):
        return None
    return _digest("run", cleaned)


def _scoped_run_key(provider, kind, native_id, parent_session=None):
    """Use the stage command's namespaced digest without retaining any native ID."""
    if (_run_key_from_raw(native_id) is None
            or parent_session is not None and _run_key_from_raw(parent_session) is None):
        return None
    return _digest("run-v2", provider, kind, native_id.strip(),
                   None if parent_session is None else parent_session.strip())


def _parse_utc_instant(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc)


def _stage_snapshot(project_alias, records):
    """Extract deduplicated validated stage declarations and skip count from intents JSONL lines."""
    stages = {}
    skipped = 0
    for line in records:
        if not isinstance(line, (bytes, bytearray)) or not line.endswith(b"\n"):
            skipped += 1
            continue
        if not line.strip():
            continue
        if len(line) > MAX_CLAIM_LINE:
            skipped += 1
            continue
        try:
            record = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_object,
                                parse_constant=_reject_constant)
        except (UnicodeError, ValueError, TypeError, RecursionError):
            skipped += 1
            continue
        if not isinstance(record, dict):
            skipped += 1
            continue
        event = record.get("event")
        if event in {"claim", "release"}:
            continue
        if event != "stage" or set(record) != {"event", "ts", "run", "plan", "step"}:
            skipped += 1
            continue
        run_key = record["run"]
        if not isinstance(run_key, str) or not re.fullmatch(r"[0-9a-f]{64}", run_key):
            skipped += 1
            continue
        try:
            declared_at = _utc_stamp(record["ts"])
        except (ValueError, TypeError, OverflowError):
            skipped += 1
            continue
        plan = _safe_stage_name(record["plan"])
        step = _safe_stage_name(record["step"])
        if plan is None or step is None:
            skipped += 1
            continue
        key = _digest("stage", project_alias, run_key, declared_at, plan, step)
        stages[key] = {
            "stage_key": key,
            "project_alias": project_alias,
            "run_key": run_key,
            "declared_at": declared_at,
            "plan": plan,
            "step": step,
        }
    return [stages[k] for k in sorted(stages)], skipped


def _merge_stage_history(prior, incoming, valid_aliases, changed_aliases):
    """Merge stage declarations across refreshes, dropping removed/changed projects."""
    merged = {}
    for stage in prior:
        alias = stage["project_alias"]
        if alias not in valid_aliases or alias in changed_aliases:
            continue
        merged[stage["stage_key"]] = dict(stage)
    for stage in incoming:
        alias = stage["project_alias"]
        if alias not in valid_aliases:
            continue
        merged[stage["stage_key"]] = dict(stage)
    if len(merged) > MAX_RETAINED_STAGES:
        raise Unavailable("source_budget_exceeded")
    return sorted(
        merged.values(),
        key=lambda item: (item["project_alias"], item["run_key"],
                          item["declared_at"], item["stage_key"]),
    )


def _build_stage_index(stages, events=()):
    """Map (project_alias, run_key) -> sorted [(dt, plan, step)] or None if timestamp collides."""
    grouped = {}
    for stage in stages:
        dt = _parse_utc_instant(stage["declared_at"])
        grouped.setdefault((stage["project_alias"], stage["run_key"]), []).append(
            (dt, stage["plan"], stage["step"])
        )
    index = {}
    for key, entries in grouped.items():
        instants = [entry[0] for entry in entries]
        if len(instants) != len(set(instants)):
            index[key] = None
        else:
            index[key] = sorted(entries, key=lambda entry: entry[0])
    # A legacy link on a merged copy cannot establish which source proved it.
    for row in events:
        link = row.get("delegation")
        if (row["ownership"] != "proven" or row["project_alias"] is None
                or len(row["source_aliases"]) != 1 or row["run_kind"] != "subagent"):
            continue
        key = row["project_alias"], row["run_scope"], row["source_aliases"][0]
        if "delegation_conflict" in row["reasons"]:
            index[key] = None
        elif link and "kind" not in link:
            if index.setdefault(key, link) != link:
                index[key] = None
    return index


def _stage_at(timeline, instant_dt):
    """Return the active entry and the index of the first later declaration."""
    following = bisect_right(timeline, instant_dt, key=itemgetter(0))
    return (timeline[following - 1] if following else None), following


def assign_reply(project_alias, record, instant_dt, stage_index, source_tools):
    """Return status, plan, step and a fixed reason for an unassigned reply.

    Promises:
    - Prefer a run's own declaration. An explicit end stops inheritance.
    - A corroborated launch keeps the parent's step at launch across later
      switches. A child message alone cannot establish that continuity.
    - Before a paired child's first declaration, estimate its step at launch
      only if that first declaration starts work on the same document.
    - Allow one verified intermediary and respect every contributing end.
    - Never inherit through missing, conflicting or out-of-order evidence.
    """
    kind = record["run_kind"]
    if kind is None:
        return "before_run_tracking", None, None, "before_run_tracking"
    scope = record.get("run_scope")
    key = scope or record["run_key"]
    if not project_alias or not key or kind == "unknown" or instant_dt is None:
        return "untied", None, None, "missing_context"
    timeline = stage_index.get((project_alias, key), ())
    if timeline is None:
        return "untied", None, None, "conflict"
    own, _ = _stage_at(timeline, instant_dt)
    if own is None and timeline and kind == "subagent" and not scope:
        own = timeline[0]  # Preserve the original unscoped subagent convention.
    if own is not None:
        if own[2] == ARCHIVE_STAGE_END:
            return "untied", None, None, "ended"
        return "tied", own[1], own[2], None

    if "delegation_conflict" in record["reasons"]:
        return "untied", None, None, "conflict"
    link = record.get("delegation")
    if not link:
        reason = "before_declaration" if timeline else (
            "no_launch" if kind == "subagent" else "no_declaration")
        return "untied", None, None, reason

    inherited = _launch_step(link, project_alias, record, instant_dt, stage_index, source_tools)
    if timeline and "kind" in link:
        _, first_plan, first_step = timeline[0]
        if (first_step == ARCHIVE_STAGE_END or inherited[0] != "tied"
                or first_plan != inherited[1]):
            return "untied", None, None, "before_declaration"
    return inherited


def _launch_step(link, project_alias, record, instant_dt, stage_index, source_tools):
    """Resolve the step at launch through at most one intermediate agent."""
    start = _parse_utc_instant(link["started_at"])
    parent = stage_index.get((project_alias, link["parent_scope"]), ())
    if parent is None or instant_dt < start:
        return "untied", None, None, "conflict"
    launch, following = _stage_at(parent, start)
    if "kind" in link:
        finish = _parse_utc_instant(link["finished_at"])
        if link["kind"] == "call":
            if following < len(parent) and parent[following][0] <= finish:
                return "untied", None, None, "conflict"
        elif instant_dt > finish:
            return "untied", None, None, "no_launch"
        elif not parent:
            ancestor = stage_index.get((project_alias, link["parent_scope"], link["source"]))
            if (not ancestor or ancestor["parent_scope"] == record["run_scope"]
                    or _parse_utc_instant(ancestor["started_at"]) > start):
                return "untied", None, None, "no_launch_step"
            return _launch_step(ancestor, project_alias, record, instant_dt, stage_index, source_tools)
    if launch is None or launch[2] == ARCHIVE_STAGE_END:
        return "untied", None, None, "no_launch_step"
    _, plan, step = launch
    switched = False
    for index in range(following, len(parent)):
        stamp, other_plan, other_step = parent[index]
        if stamp > instant_dt:
            break
        if other_step == ARCHIVE_STAGE_END:
            return "untied", None, None, "parent_ended"
        switched |= (other_plan, other_step) != (plan, step)
    if switched:
        tools = {source_tools.get(alias) for alias in record["source_aliases"]}
        if tools not in ({"claude"}, {"codex"}):  # vendor-ok: only these readers corroborate both sides
            return "untied", None, None, "unverified_switch"
    return "tied", plan, step, None


def _scope_conflicts(prior, incoming):
    left, right = prior.get("run_scope"), incoming.get("run_scope")
    return left is not None and right is not None and left != right


def _merge_delegation(prior, incoming, reasons):
    before, found = prior.get("delegation"), incoming.get("delegation")
    if before is not None and found is not None and before != found:
        reasons.add("delegation_conflict")
    if "delegation_conflict" in reasons:
        prior["delegation"] = None
    elif prior.get("run_scope") == incoming.get("run_scope") and before is None and found is not None:
        prior["delegation"] = found.copy()
