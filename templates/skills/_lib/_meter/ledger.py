# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The usage ledger: validation, persistence, recovery and folding.

Promises:
- Refuse a hand-edited ledger as invalid.
- Write the ledger beside its place and rename it in, readable by its owner alone.
- Take over the ledger lock of a dead run only after 15 minutes.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections import Counter
from fractions import Fraction
from decimal import Decimal
from datetime import datetime, timezone, timedelta
from pathlib import Path

from .config import (
    _kernel,
    FOLD_AFTER_DAYS,
    FOLD_FORCE_EVENTS,
    LEDGER_LOCK_NAME,
    LEDGER_NAME,
    LOCK_TAKEOVER_SECONDS,
    MAX_AGENT_SUMMARIES,
    MAX_AGENT_TRANSCRIPTS,
    MAX_COUNTER,
    MAX_LEDGER_BYTES,
    MAX_RETAINED_EVENTS,
    MAX_RETAINED_STAGES,
    READER_VERSION,
    RETAINED_EVENT_TARGET,
    TOOLS,
    Unavailable,
    _counter,
    _digest,
    _now_utc,
    _reject_constant,
    _safe_alias,
    _strip_remote,
    _unique_object,
    _unsigned64,
    _cache_read_marker,
)
from .stages import (
    _build_stage_index,
    _merge_delegation,
    _merge_stage_history,
    _parse_utc_instant,
    _safe_stage_name,
    _scope_conflicts,
    assign_reply,
    _utc_stamp,
)
from .pricing import (
    RATIO_VERSION_FORM,
    _EVENT_KIND_NAMES,
    _fraction_text,
    _has_unknown_kind,
    _models_for,
    _unknown_kinds,
    _weighted_reference_tokens,
)


LEDGER_SCHEMA = "cairn-meter-ledger/9"
_OLD_LEDGER_SCHEMAS = frozenset({"cairn-meter-ledger/3", "cairn-meter-ledger/4",
                                 "cairn-meter-ledger/5"})


def _meter_area(home):
    """`~/.cairn/meter`, made if it is missing."""
    area = Path(home) / ".cairn" / "meter"
    try:
        os.makedirs(area, mode=0o700, exist_ok=True)
        if not area.is_dir():
            raise Unavailable("ledger_unavailable")
    except OSError:
        raise Unavailable("ledger_unavailable") from None
    return area


_LEASE_BEAT_SECONDS = 60
_LEASE = {"lock": None, "beat": 0.0}


def _take_lock(area):
    """Take the ledger lock: the session kernel's lease lock at `ledger.lock`, owner-only.

    A live holder on this host is never taken over; a lock from another host or a dead
    holder is reclaimed once its lease is `LOCK_TAKEOVER_SECONDS` old.
    """
    kernel = _kernel()
    path = Path(area) / LEDGER_LOCK_NAME
    lock = kernel.HandoffLock(Path(area), "meter", path=path, mode=0o600,
                              foreign_after=LOCK_TAKEOVER_SECONDS)
    try:
        lock.acquire()
    except kernel.LockHeld:
        raise Unavailable("ledger_busy") from None
    except (kernel.LifecycleError, OSError):
        raise Unavailable("ledger_unavailable") from None
    _LEASE["lock"], _LEASE["beat"] = lock, time.monotonic()
    return lock


def _beat():
    """Renew the lease of the held ledger lock when a minute has passed since the last renewal."""
    lock = _LEASE["lock"]
    if lock is not None and time.monotonic() - _LEASE["beat"] >= _LEASE_BEAT_SECONDS:
        _LEASE["beat"] = time.monotonic()
        try:
            lock.heartbeat()
        except OSError:
            pass


def _release_lock(lock):
    """Release the ledger lock; the file is removed only if this run's lock is still the one at the path."""
    _LEASE["lock"] = None
    lock.release()


def _atomic_replace_ledger(area, candidate):
    data = (json.dumps(candidate, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")
    if len(data) > MAX_LEDGER_BYTES:
        raise Unavailable("ledger_budget_exceeded")
    if load_ledger(data) != candidate:
        raise Unavailable("ledger_invalid")
    kernel = _kernel()
    try:
        kernel.write_replacing(Path(area) / LEDGER_NAME, data, mode=0o600, sync=True)
    except (OSError, ValueError, TypeError, kernel.LifecycleError):
        raise Unavailable("ledger_write_failed") from None
    return "written"


_SET_ASIDE_LEDGER_SCHEMAS = ("cairn-meter-ledger/6", "cairn-meter-ledger/7",
                             "cairn-meter-ledger/8")


def _set_aside_old_ledger(area, ledger_path, raw, now):
    """Rename a ledger of schema 6 to 8 aside, owner-only, and return None; else return `raw`.

    The set-aside file is never read again. The caller holds the ledger lock, so
    the rename cannot race another refresh.
    """
    if raw is None:
        return None
    try:
        ledger = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                            parse_constant=_reject_constant)
    except (ValueError, UnicodeError, RecursionError):
        return raw
    if not isinstance(ledger, dict) or ledger.get("schema") not in _SET_ASIDE_LEDGER_SCHEMAS:
        return raw
    number = ledger["schema"].rsplit("/", 1)[1]
    stamp = now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for attempt in range(100):
        suffix = "" if attempt == 0 else f"-{attempt}"
        target = Path(area) / f"ledger-schema-{number}-{stamp}{suffix}.json"
        if not target.exists() and not os.path.islink(target):
            try:
                os.chmod(ledger_path, 0o600)
                os.rename(ledger_path, target)
            except OSError:
                raise Unavailable("ledger_write_failed") from None
            return None
    raise Unavailable("ledger_write_failed")


def _check_project_remote(project, ledger):
    """Refuse a refresh whose ledger has no remote for a consented project, or a different one."""
    candidate_remote = {item["alias"]: item["remote"]
                        for item in ledger["project_remotes"]}.get(project["alias"])
    if candidate_remote is None:
        raise Unavailable("project_remote_unavailable")
    if candidate_remote != project["remote"]:
        raise Unavailable("project_remote_mismatch")


_SCOPED_EVIDENCE_FIELDS = {"run_scope", "delegation"}
_LEDGER_EVENT_FIELDS = {
    "event_key", "source_aliases", "thread_key", "session_digest", "session_key",
    "turn_key", "root_turn_key", "observed_at", "time_coverage", "kinds",
    "cache_write_ttl", "project_alias", "project_association", "ownership",
    "model", "model_provenance", "effective_model", "account", "lineage_key",
    "reasons", "run_key", "run_kind",
} | _SCOPED_EVIDENCE_FIELDS
_STAGE_FIELDS = {
    "stage_key", "project_alias", "run_key", "declared_at", "plan", "step",
}
_CURSOR_FIELDS = {
    "source_alias", "file_key", "dev", "ino", "generation", "offset", "line",
    "size", "mtime_ns", "ctime_ns", "digest", "owner_key", "event_anchor",
}
_START_FIELDS = {"source_alias", "started_at"}
_START_STAMP = "%Y-%m-%dT%H:%M:%SZ"
_LINEAGE_SEQUENCE_FIELDS = {
    "event_key", "owner_key", "session_key", "turn_key", "root_key",
    "counter_family_key", "ordinal", "parent_ordinal", "kinds",
    "turn_snapshot", "thread_snapshot", "context_key",
}
_LINEAGE_PROOF_FIELDS = {
    "contract", "source_alias", "child_file_key", "child_generation",
    "child_dev", "child_ino", "child_offset", "child_line", "parent_cursors",
    "parent_key", "child_key", "session_key", "root_key", "boundary_turn_key",
    "parent_header_key", "counter_family_key", "boundary_line",
    "direct_record_count", "parent_prefix", "parent_terminal",
    "child_sequence",
    "child_event_keys",
}
_LINEAGE_FIELDS = {"lineage_key", "state", "proofs", "reasons"}
_AGGREGATE_FIELDS = {
    "project_alias", "day", "tool", "model", "model_provenance",
    "effective_model", "events", "unknown_events", "kinds",
    "reference_index", "reference_tokens",
    "tie_status", "plan", "step", "first_at", "last_at",
}
_LEDGER_FIELDS = {
    "schema", "reader_version", "ratio_version", "ratio_index", "events", "cursors",
    "project_remotes", "aggregates", "lineages", "waits", "coverage",
    "starts", "fold_horizon", "daily", "agent_runs",
    "stages", "stage_skipped_lines",
}


def _start_stamp(moment):
    """A start time as the ledger spells it: UTC, whole seconds."""
    return moment.astimezone(timezone.utc).strftime(_START_STAMP)


def _parse_start(value):
    """Parse a saved start time; only the exact ledger spelling is accepted."""
    parsed = datetime.strptime(value, _START_STAMP).replace(tzinfo=timezone.utc)
    if parsed.strftime(_START_STAMP) != value:
        raise ValueError
    return parsed


def _parse_fold_day(value):
    """Parse a saved fold horizon, `YYYY-MM-DD` and nothing else."""
    parsed = datetime.strptime(value, "%Y-%m-%d").date()
    if parsed.isoformat() != value:
        raise ValueError
    return parsed


def _copy_event(event):
    return {name: (value.copy() if isinstance(value, (dict, list)) else value)
            for name, value in event.items()}


def _validate_run_fields(row, *, check_conflict=True):
    run_kind = row["run_kind"]
    run_key = row["run_key"]
    if run_kind not in {"session", "subagent", "unknown", None}:
        raise ValueError
    if run_kind in {"session", "subagent"}:
        if not isinstance(run_key, str) or not re.fullmatch(r"[0-9a-f]{64}", run_key):
            raise ValueError
    elif run_key is not None:
        raise ValueError
    scope = row["run_scope"]
    if scope is not None and (run_key is None or not isinstance(scope, str)
                              or not re.fullmatch(r"[0-9a-f]{64}", scope)):
        raise ValueError
    link = row["delegation"]
    if link is not None:
        if (scope is None or run_kind != "subagent" or not isinstance(link, dict)
                or set(link) not in ({"parent_scope", "started_at"},
                                     {"parent_scope", "started_at", "kind", "source",
                                      "proof", "finished_at"})
                or not isinstance(link["parent_scope"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", link["parent_scope"])
                or link["parent_scope"] == scope
                or _utc_stamp(link["started_at"]) != link["started_at"]):
            raise ValueError
        if "kind" in link and (
                link["kind"] not in ("nested", "call") or link["source"] not in row["source_aliases"]
                or not isinstance(link["proof"], str) or not re.fullmatch(r"[0-9a-f]{64}", link["proof"])
                or _utc_stamp(link["finished_at"]) != link["finished_at"]
                or _parse_utc_instant(link["finished_at"]) < _parse_utc_instant(link["started_at"])):
            raise ValueError
    if check_conflict and "conflicting_binding" in row["reasons"] and (
            run_key is not None or run_kind not in {"unknown", None}):
        raise ValueError


def _validate_stage(stage):
    if not isinstance(stage, dict) or set(stage) != _STAGE_FIELDS:
        raise ValueError
    if (not isinstance(stage["stage_key"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", stage["stage_key"])):
        raise ValueError
    _safe_alias(stage["project_alias"])
    if (not isinstance(stage["run_key"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", stage["run_key"])):
        raise ValueError
    if not isinstance(stage["declared_at"], str) or _utc_stamp(stage["declared_at"]) != stage["declared_at"]:
        raise ValueError
    if _safe_stage_name(stage["plan"]) != stage["plan"]:
        raise ValueError
    if _safe_stage_name(stage["step"]) != stage["step"]:
        raise ValueError
    if stage["stage_key"] != _digest(
            "stage", stage["project_alias"], stage["run_key"],
            stage["declared_at"], stage["plan"], stage["step"]):
        raise ValueError


def _validate_event(event, *, check_conflict=True):
    if not isinstance(event, dict) or set(event) != _LEDGER_EVENT_FIELDS:
        raise ValueError
    if (not isinstance(event["event_key"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", event["event_key"])):
        raise ValueError
    if (not isinstance(event["source_aliases"], list)
            or event["source_aliases"] != sorted(set(event["source_aliases"]))):
        raise ValueError
    for alias in event["source_aliases"]:
        _safe_alias(alias)
    for key in ("thread_key", "session_key", "turn_key", "root_turn_key"):
        if event[key] is not None and (not isinstance(event[key], str)
                                       or not re.fullmatch(r"[0-9a-f]{64}", event[key])):
            raise ValueError
    if event["session_digest"] is not None and (
            not isinstance(event["session_digest"], str)
            or not re.fullmatch(r"[0-9a-f]{8}", event["session_digest"])):
        raise ValueError
    if event["observed_at"] is not None:
        _utc_stamp(event["observed_at"])
    if event["time_coverage"] not in {"known", "unknown"}:
        raise ValueError
    if (event["time_coverage"] == "known") != (event["observed_at"] is not None):
        raise ValueError
    if not isinstance(event["kinds"], dict) or set(event["kinds"]) != set(_EVENT_KIND_NAMES):
        raise ValueError
    for value in event["kinds"].values():
        if value is not None:
            _counter(value)
    ttl = event["cache_write_ttl"]
    if (not isinstance(ttl, dict) or set(ttl) != {"five_minute", "one_hour"}
            or any(value is not None and (type(value) is not int
                                          or value < 0 or value > MAX_COUNTER)
                   for value in ttl.values())):
        raise ValueError
    if (ttl["five_minute"] is None) != (ttl["one_hour"] is None):
        raise ValueError
    if (ttl["five_minute"] is not None
            and (event["kinds"]["cache_write"] is None
                 or ttl["five_minute"] + ttl["one_hour"]
                 != event["kinds"]["cache_write"])):
        raise ValueError
    if event["project_alias"] is not None:
        _safe_alias(event["project_alias"])
    if event["project_association"] not in {"current_local_verified", "unknown"}:
        raise ValueError
    if (event["project_association"] == "current_local_verified") != (
            event["project_alias"] is not None):
        raise ValueError
    if event["ownership"] not in {"proven", "unknown"}:
        raise ValueError
    if event["model"] is not None:
        _safe_alias(event["model"])
    if event["model_provenance"] not in {"usage_record", "selected_context", "unknown"}:
        raise ValueError
    if event["effective_model"] is not None:
        _safe_alias(event["effective_model"])
        if (event["model_provenance"] != "usage_record"
                or event["effective_model"] != event["model"]):
            raise ValueError
    if (event["model_provenance"] == "selected_context"
            and event["effective_model"] is not None):
        raise ValueError
    if event["account"] is not None:
        raise ValueError
    if event["lineage_key"] is not None and (
            not isinstance(event["lineage_key"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", event["lineage_key"])):
        raise ValueError
    if (not isinstance(event["reasons"], list)
            or event["reasons"] != sorted(set(event["reasons"]))
            or any(not isinstance(reason, str)
                   or not re.fullmatch(r"[a-z][a-z0-9_]*", reason)
                   for reason in event["reasons"])):
        raise ValueError
    _validate_run_fields(event, check_conflict=check_conflict)


def _validate_lineage_sequence(sequence):
    if not isinstance(sequence, list) or not sequence or len(sequence) > MAX_RETAINED_EVENTS:
        raise ValueError
    for item in sequence:
        if not isinstance(item, dict) or set(item) != _LINEAGE_SEQUENCE_FIELDS:
            raise ValueError
        for key in ("event_key", "owner_key", "session_key", "turn_key",
                    "root_key", "counter_family_key", "context_key"):
            if not isinstance(item[key], str) or not re.fullmatch(r"[0-9a-f]{64}", item[key]):
                raise ValueError
        _counter(item["ordinal"])
        if item["parent_ordinal"] is not None:
            _counter(item["parent_ordinal"])
        for vector_name in ("kinds", "turn_snapshot", "thread_snapshot"):
            vector = item[vector_name]
            if not _complete_vector(vector):
                raise ValueError
    event_keys = [item["event_key"] for item in sequence]
    if len(event_keys) != len(set(event_keys)):
        raise ValueError


def _validate_lineage_proof(proof):
    if not isinstance(proof, dict) or set(proof) != _LINEAGE_PROOF_FIELDS:
        raise ValueError
    if proof["contract"] != "codex-copied-legacy/1":
        raise ValueError
    _safe_alias(proof["source_alias"])
    for name in ("child_file_key", "parent_key", "child_key", "session_key",
                 "root_key", "parent_header_key", "counter_family_key",
                 "boundary_turn_key"):
        if not isinstance(proof[name], str) or not re.fullmatch(r"[0-9a-f]{64}", proof[name]):
            raise ValueError
    for name in ("child_dev", "child_ino", "child_generation",
                 "child_offset", "child_line", "boundary_line",
                 "direct_record_count"):
        (_unsigned64 if name in {"child_dev", "child_ino"} else _counter)(proof[name])
    parents = proof["parent_cursors"]
    if (not isinstance(parents, list) or not parents
            or parents != sorted(parents, key=lambda item: item.get("file_key", ""))):
        raise ValueError
    for parent in parents:
        if not isinstance(parent, dict) or set(parent) != {
                "file_key", "dev", "ino", "generation", "offset", "line"}:
            raise ValueError
        if not isinstance(parent["file_key"], str) or not re.fullmatch(
                r"[0-9a-f]{64}", parent["file_key"]):
            raise ValueError
        for name in ("dev", "ino"):
            _unsigned64(parent[name])
        for name in ("generation", "offset", "line"):
            _counter(parent[name])
    _validate_lineage_sequence(proof["parent_prefix"])
    _validate_lineage_sequence(proof["child_sequence"])
    if len(proof["parent_prefix"]) + len(proof["child_sequence"]) > MAX_RETAINED_EVENTS:
        raise ValueError
    if proof["parent_terminal"] != proof["parent_prefix"][-1]:
        raise ValueError
    if any(parent["file_key"] == proof["child_file_key"] for parent in parents):
        raise ValueError
    child_keys = sorted(item["event_key"] for item in proof["child_sequence"])
    if proof["child_event_keys"] != sorted(set(proof["child_event_keys"])) \
            or proof["child_event_keys"] != child_keys:
        raise ValueError
    if any(item["owner_key"] != proof["parent_key"]
           or item["session_key"] != proof["session_key"]
           for item in proof["parent_prefix"]):
        raise ValueError
    if any(item["parent_ordinal"] is None for item in proof["parent_prefix"]):
        raise ValueError
    if any(item["parent_ordinal"] is not None for item in proof["child_sequence"]):
        raise ValueError
    if any(item["owner_key"] != proof["child_key"]
           or item["session_key"] != proof["session_key"]
           or item["root_key"] != proof["root_key"]
           or item["turn_key"] != proof["boundary_turn_key"]
           for item in proof["child_sequence"]):
        raise ValueError
    if proof["counter_family_key"] != _digest(
            "codex-counter-family", proof["session_key"], proof["root_key"]):
        raise ValueError
    if proof["parent_terminal"]["counter_family_key"] != proof["counter_family_key"]:
        raise ValueError
    if any(item["counter_family_key"] != _digest(
            "codex-counter-family", item["session_key"], item["root_key"])
           for item in proof["parent_prefix"] + proof["child_sequence"]):
        raise ValueError
    baseline = proof["parent_terminal"]["thread_snapshot"]
    running = {name: 0 for name in _EVENT_KIND_NAMES}
    for item in proof["child_sequence"]:
        running = _add_vectors(running, item["kinds"])
        if item["turn_snapshot"] != running:
            raise ValueError
        if item["thread_snapshot"] != _add_vectors(baseline, running):
            raise ValueError


def _lineage_semantics(proof):
    return {key: proof[key] for key in (
        "contract", "parent_key", "child_key", "session_key", "root_key",
        "parent_header_key", "counter_family_key", "boundary_turn_key",
        "parent_prefix", "parent_terminal",
        "child_sequence", "child_event_keys")}


def _proof_only_gained_turns(old, new):
    """True when `new` is `old` plus later child turns and nothing else changed."""
    before, after = old["child_sequence"], new["child_sequence"]
    rest = {key for key in _lineage_semantics(old)
            if key not in {"child_sequence", "child_event_keys"}}
    return (len(after) > len(before) and after[:len(before)] == before
            and all(old[key] == new[key] for key in rest))


def _merge_lineage_history(retained, incoming, conflicts=()):
    history = {item["lineage_key"]: {
        "lineage_key": item["lineage_key"], "state": item["state"],
        "proofs": [dict(proof) for proof in item["proofs"]],
        "reasons": list(item["reasons"]),
    } for item in retained}
    for proof in incoming:
        _validate_lineage_proof(proof)
        key = _digest("codex-lineage", proof["child_key"])
        prior = history.get(key)
        if prior is None:
            history[key] = {"lineage_key": key, "state": "verified",
                            "proofs": [proof], "reasons": []}
            continue
        if any(_lineage_semantics(old) == _lineage_semantics(proof)
               for old in prior["proofs"]):
            continue
        if (prior["state"] == "verified" and len(prior["proofs"]) == 1
                and _proof_only_gained_turns(prior["proofs"][0], proof)):
            prior["proofs"] = [proof]
            continue
        if not any(old == proof for old in prior["proofs"]):
            prior["proofs"].append(proof)
        prior["proofs"].sort(key=lambda item: _digest(json.dumps(
            item, sort_keys=True, separators=(",", ":"))))
        prior["state"] = "conflicting"
        prior["reasons"] = ["conflicting_binding"]
    for key in conflicts:
        prior = history.get(key)
        if prior is not None:
            prior["state"] = "conflicting"
            prior["reasons"] = ["conflicting_binding"]
    return [history[key] for key in sorted(history)]


def _validate_lineage(lineage):
    if not isinstance(lineage, dict) or set(lineage) != _LINEAGE_FIELDS:
        raise ValueError
    if (not isinstance(lineage["lineage_key"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", lineage["lineage_key"])
            or not isinstance(lineage["proofs"], list) or not lineage["proofs"]
            or not isinstance(lineage["reasons"], list)
            or lineage["reasons"] != sorted(set(lineage["reasons"]))
            or any(reason not in {"conflicting_binding"} for reason in lineage["reasons"])):
        raise ValueError
    for proof in lineage["proofs"]:
        _validate_lineage_proof(proof)
        if lineage["lineage_key"] != _digest("codex-lineage", proof["child_key"]):
            raise ValueError
    expected = ("verified" if len(lineage["proofs"]) == 1 and not lineage["reasons"]
                else "conflicting")
    if lineage["state"] != expected:
        raise ValueError


def _validate_aggregate_row(aggregate):
    if not isinstance(aggregate, dict) or set(aggregate) != _AGGREGATE_FIELDS:
        raise ValueError
    if aggregate["project_alias"] is not None:
        _safe_alias(aggregate["project_alias"])
    if aggregate["day"] is not None:
        parsed_day = datetime.fromisoformat(aggregate["day"])
        if parsed_day.date().isoformat() != aggregate["day"]:
            raise ValueError
    if aggregate["tool"] is not None and aggregate["tool"] not in TOOLS:
        raise ValueError
    if aggregate["model"] is not None:
        _safe_alias(aggregate["model"])
    if aggregate["effective_model"] is not None:
        _safe_alias(aggregate["effective_model"])
    if aggregate["model_provenance"] not in {
            "usage_record", "selected_context", "unknown"}:
        raise ValueError
    event_count = _counter(aggregate["events"])
    unknown_count = _counter(aggregate["unknown_events"])
    if unknown_count > event_count:
        raise ValueError
    kinds = aggregate["kinds"]
    if not isinstance(kinds, dict) or set(kinds) != set(_EVENT_KIND_NAMES):
        raise ValueError
    for value in kinds.values():
        if value is not None:
            _counter(value)
    ref_index = aggregate["reference_index"]
    if (not isinstance(aggregate["reference_tokens"], dict)
            or set(aggregate["reference_tokens"])
            != {*_EVENT_KIND_NAMES, "total"}):
        raise ValueError
    if ref_index is None:
        if any(value is not None for value in aggregate["reference_tokens"].values()):
            raise ValueError
    elif (not isinstance(ref_index, str)
            or not RATIO_VERSION_FORM.fullmatch(ref_index)):
        raise ValueError
    for value in aggregate["reference_tokens"].values():
        if value is not None and (not isinstance(value, str)
                or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value)):
            raise ValueError
    tie_status = aggregate["tie_status"]
    if tie_status not in {"tied", "untied", "before_run_tracking"}:
        raise ValueError
    plan = aggregate["plan"]
    step = aggregate["step"]
    first_at = aggregate["first_at"]
    last_at = aggregate["last_at"]
    if tie_status == "tied":
        if aggregate["project_alias"] is None:
            raise ValueError
        if _safe_stage_name(plan) != plan or _safe_stage_name(step) != step:
            raise ValueError
        if (not isinstance(first_at, str) or not isinstance(last_at, str)
                or _utc_stamp(first_at) != first_at
                or _utc_stamp(last_at) != last_at
                or _parse_utc_instant(first_at) > _parse_utc_instant(last_at)):
            raise ValueError
    elif (plan is not None or step is not None
          or first_at is not None or last_at is not None):
        raise ValueError


def _validate_agent_runs(value):
    if not isinstance(value, dict) or set(value) != {"transcripts", "summaries", "unclassified"}:
        raise ValueError
    _counter(value["unclassified"])
    for name, cap in (("transcripts", MAX_AGENT_TRANSCRIPTS),
                      ("summaries", MAX_AGENT_SUMMARIES)):
        rows = value[name]
        if not isinstance(rows, list) or len(rows) > cap:
            raise ValueError
        keys = []
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"session_key", "agent_key"}:
                raise ValueError
            for field in ("session_key", "agent_key"):
                if (not isinstance(row[field], str)
                        or not re.fullmatch(r"[0-9a-f]{64}", row[field])):
                    raise ValueError
            keys.append((row["session_key"], row["agent_key"]))
        if keys != sorted(keys) or len(set(keys)) != len(keys):
            raise ValueError


def load_ledger(raw, now=None):
    """Validate the ledger before using its records.

    Promises:
    - Return an empty ledger only for absent input. Refuse oversized,
      malformed or inconsistent saved data.
    """
    if raw is None:
        return {
            "schema": LEDGER_SCHEMA, "reader_version": READER_VERSION,
            "ratio_version": None, "ratio_index": None,
            "events": [], "stages": [], "stage_skipped_lines": {}, "cursors": [],
            "project_remotes": [], "aggregates": [], "lineages": [],
            "waits": [], "starts": [], "fold_horizon": None, "daily": [],
            "agent_runs": _empty_agent_runs(),
            "coverage": {"global": "unknown", "reasons": []},
        }
    try:
        if not isinstance(raw, bytes) or len(raw) > MAX_LEDGER_BYTES:
            raise ValueError
        ledger = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                            parse_constant=_reject_constant)
        if isinstance(ledger, dict) and ledger.get("schema") in _OLD_LEDGER_SCHEMAS:
            raise Unavailable("ledger_old_schema")
        if not isinstance(ledger, dict):
            raise ValueError
        pair = (ledger.get("schema"), ledger.get("reader_version"))
        if set(ledger) != _LEDGER_FIELDS or pair != (LEDGER_SCHEMA, READER_VERSION):
            raise ValueError
        ratio_version = ledger["ratio_version"]
        ratio_index = ledger["ratio_index"]
        if (ratio_version is None) != (ratio_index is None):
            raise ValueError
        if ratio_version is not None and (
                not isinstance(ratio_version, str)
                or not RATIO_VERSION_FORM.fullmatch(ratio_version)
                or not isinstance(ratio_index, dict)):
            raise ValueError
        list_keys = ("events", "stages", "cursors", "project_remotes",
                     "aggregates", "lineages", "waits", "starts", "daily")
        if any(not isinstance(ledger[key], list) for key in list_keys):
            raise ValueError
        skipped_map = ledger["stage_skipped_lines"]
        if not isinstance(skipped_map, dict):
            raise ValueError
        for alias, count in skipped_map.items():
            _safe_alias(alias)
            _counter(count)
        _validate_agent_runs(ledger["agent_runs"])
        now = _now_utc() if now is None else now
        if ledger["fold_horizon"] is not None and (
                not isinstance(ledger["fold_horizon"], str)
                or _parse_fold_day(ledger["fold_horizon"])
                > now.astimezone(timezone.utc).date()):
            raise ValueError
        start_aliases = set()
        for start in ledger["starts"]:
            if not isinstance(start, dict) or set(start) != _START_FIELDS:
                raise ValueError
            _safe_alias(start["source_alias"])
            if (not isinstance(start["started_at"], str)
                    or _parse_start(start["started_at"]) > now
                    or start["source_alias"] in start_aliases):
                raise ValueError
            start_aliases.add(start["source_alias"])
        if (len(ledger["events"]) > MAX_RETAINED_EVENTS
                or len(ledger["lineages"]) > MAX_RETAINED_EVENTS):
            raise ValueError
        # The Meter keeps no test-wait timing; a ledger that still holds some has it dropped.
        ledger["waits"] = []
        event_keys = set()
        events_by_key = {}
        for event in ledger["events"]:
            _validate_event(event)
            if event["event_key"] in event_keys:
                raise ValueError
            event_keys.add(event["event_key"])
            events_by_key[event["event_key"]] = event
            if (ledger["fold_horizon"] is not None
                    and event["time_coverage"] == "known"
                    and event["observed_at"] is not None
                    and datetime.fromisoformat(event["observed_at"].replace("Z", "+00:00"))
                    .astimezone(timezone.utc).date().isoformat()
                    < ledger["fold_horizon"]):
                raise ValueError
        if len(ledger["stages"]) > MAX_RETAINED_STAGES:
            raise ValueError
        stage_keys = set()
        for stage in ledger["stages"]:
            _validate_stage(stage)
            if stage["stage_key"] in stage_keys:
                raise ValueError
            stage_keys.add(stage["stage_key"])
        for cursor in ledger["cursors"]:
            if not isinstance(cursor, dict) or set(cursor) != _CURSOR_FIELDS:
                raise ValueError
            _safe_alias(cursor["source_alias"])
            if (not isinstance(cursor["file_key"], str)
                    or not re.fullmatch(r"[0-9a-f]{64}", cursor["file_key"])):
                raise ValueError
            for field in ("dev", "ino"):
                _unsigned64(cursor[field])
            for field in ("generation", "offset", "line", "size", "mtime_ns", "ctime_ns"):
                _counter(cursor[field])
            for field in ("digest", "owner_key", "event_anchor"):
                if cursor[field] is not None and (
                        not isinstance(cursor[field], str)
                        or not re.fullmatch(r"[0-9a-f]{64}", cursor[field])):
                    raise ValueError
            if (cursor["digest"] is None) != (cursor["offset"] == 0):
                raise ValueError
        cursor_keys = [cursor["file_key"] for cursor in ledger["cursors"]]
        if len(cursor_keys) != len(set(cursor_keys)):
            raise ValueError
        for remote in ledger["project_remotes"]:
            if (not isinstance(remote, dict) or set(remote) != {"alias", "remote"}
                    or _strip_remote(remote["remote"]) != remote["remote"]):
                raise ValueError
            _safe_alias(remote["alias"])
        remote_aliases = [remote["alias"] for remote in ledger["project_remotes"]]
        if len(remote_aliases) != len(set(remote_aliases)):
            raise ValueError
        lineage_keys = []
        lineage_by_key = {}
        for lineage in ledger["lineages"]:
            _validate_lineage(lineage)
            lineage_keys.append(lineage["lineage_key"])
            lineage_by_key[lineage["lineage_key"]] = lineage
        if len(lineage_keys) != len(set(lineage_keys)):
            raise ValueError
        for event in ledger["events"]:
            if event["lineage_key"] is not None:
                lineage = lineage_by_key.get(event["lineage_key"])
                if lineage is None or (
                        lineage["state"] != "verified" and event["ownership"] == "proven"):
                    raise ValueError
        for lineage in ledger["lineages"]:
            for proof in lineage["proofs"]:
                for event_key in proof["child_event_keys"]:
                    # An event before a bookmark, or a folded one, is not held.
                    event = events_by_key.get(event_key)
                    if event is not None and event["lineage_key"] != lineage["lineage_key"]:
                        raise ValueError
        for aggregate in ledger["aggregates"]:
            _validate_aggregate_row(aggregate)
        for aggregate in ledger["daily"]:
            _validate_aggregate_row(aggregate)
        daily_keys = set()
        for aggregate in ledger["daily"]:
            key = _aggregate_key(aggregate)
            if (aggregate["day"] is None or key in daily_keys
                    or ledger["fold_horizon"] is None
                    or aggregate["day"] >= ledger["fold_horizon"]):
                raise ValueError
            if aggregate["tie_status"] == "tied" and (
                    _parse_utc_instant(aggregate["first_at"]).date().isoformat() != aggregate["day"]
                    or _parse_utc_instant(aggregate["last_at"]).date().isoformat() != aggregate["day"]):
                raise ValueError
            daily_keys.add(key)
        coverage = ledger["coverage"]
        if (not isinstance(coverage, dict) or set(coverage) != {"global", "reasons"}
                or coverage["global"] != "unknown"
                or not isinstance(coverage["reasons"], list)
                or coverage["reasons"] != sorted(set(coverage["reasons"]))
                or any(not isinstance(reason, str)
                       or not re.fullmatch(r"[a-z][a-z0-9_]*", reason)
                       for reason in coverage["reasons"])):
            raise ValueError
        return ledger
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError,
            OverflowError, AttributeError):
        raise Unavailable("ledger_invalid") from None


def _merge_retained_event(prior, incoming):
    """Merge full rescans; conflict evidence is sticky and never selects a winner."""
    prior["source_aliases"] = sorted(set(prior["source_aliases"])
                                     | set(incoming["source_aliases"]))
    reasons = set(prior["reasons"]) | set(incoming["reasons"])
    usage_difference = (prior["kinds"] != incoming["kinds"]
                        or prior["cache_write_ttl"] != incoming["cache_write_ttl"])
    if "conflicting_usage" in reasons or usage_difference:
        prior["kinds"] = _unknown_kinds()
        prior["cache_write_ttl"] = {"five_minute": None, "one_hour": None}
        if usage_difference:
            reasons.add("conflicting_usage")

    if prior["observed_at"] is None or incoming["observed_at"] is None:
        if prior["observed_at"] != incoming["observed_at"]:
            reasons.add("ambiguous_time")
        prior["observed_at"] = None
        prior["time_coverage"] = "unknown"
    elif prior["observed_at"] != incoming["observed_at"]:
        prior["observed_at"] = None
        prior["time_coverage"] = "unknown"
        reasons.add("ambiguous_time")

    fields = ("thread_key", "session_digest", "session_key", "turn_key", "root_turn_key")
    identity_conflict = any(prior[field] is not None and incoming[field] is not None
                            and prior[field] != incoming[field] for field in fields)
    run_conflict = (prior["run_kind"] is not None
                    and incoming["run_kind"] is not None
                    and (prior["run_key"] != incoming["run_key"]
                         or prior["run_kind"] != incoming["run_kind"]))
    lineage_conflict = (prior["lineage_key"] is not None
                        and incoming["lineage_key"] is not None
                        and prior["lineage_key"] != incoming["lineage_key"])
    if lineage_conflict or run_conflict or _scope_conflicts(prior, incoming):
        reasons.add("conflicting_binding")
    model_conflict = (prior["model"] != incoming["model"]
                      or prior["effective_model"] != incoming["effective_model"]
                      or prior["model_provenance"] != incoming["model_provenance"])
    if model_conflict:
        reasons.add("conflicting_binding")
    if "conflicting_binding" in reasons or identity_conflict:
        for field in ("thread_key", "session_digest", "session_key", "turn_key",
                      "root_turn_key"):
            prior[field] = None
        prior["run_key"] = None
        prior["run_scope"] = None
        prior["delegation"] = None
        prior["run_kind"] = "unknown"
        prior["project_alias"] = None
        prior["project_association"] = "unknown"
        prior["ownership"] = "unknown"
        prior["model"] = None
        prior["model_provenance"] = "unknown"
        prior["effective_model"] = None
        reasons.add("conflicting_binding")
    else:
        if prior["ownership"] == "unknown" and incoming["ownership"] == "proven":
            prior["ownership"] = "proven"
        if prior["session_digest"] is None:
            prior["session_digest"] = incoming["session_digest"]
        if prior["thread_key"] is None:
            prior["thread_key"] = incoming["thread_key"]
        if prior["lineage_key"] is None:
            prior["lineage_key"] = incoming["lineage_key"]
        for field in ("session_key", "turn_key", "root_turn_key"):
            if prior[field] is None:
                prior[field] = incoming[field]
        if prior["project_association"] == "current_local_verified":
            if (incoming["project_association"] == "current_local_verified"
                    and prior["project_alias"] != incoming["project_alias"]):
                prior["run_key"] = None
                prior["run_scope"] = None
                prior["delegation"] = None
                prior["run_kind"] = "unknown"
                prior["project_alias"] = None
                prior["project_association"] = "unknown"
                prior["ownership"] = "unknown"
                prior["model"] = None
                prior["model_provenance"] = "unknown"
                prior["effective_model"] = None
                reasons.add("conflicting_binding")
        elif incoming["project_association"] == "current_local_verified":
            prior["project_alias"] = incoming["project_alias"]
            prior["project_association"] = "current_local_verified"
    if "conflicting_binding" in reasons:
        for field in ("thread_key", "session_digest", "session_key", "turn_key", "root_turn_key"):
            prior[field] = None
        prior["run_key"] = None
        prior["run_scope"] = None
        prior["delegation"] = None
        prior["run_kind"] = "unknown"
        prior["project_alias"] = None
        prior["project_association"] = "unknown"
        prior["ownership"] = "unknown"
        prior["model"] = None
        prior["model_provenance"] = "unknown"
        prior["effective_model"] = None
    if "project_remote_mismatch" in reasons:
        prior["project_alias"] = None
        prior["project_association"] = "unknown"
    if "conflicting_binding" not in reasons:
        _merge_delegation(prior, incoming, reasons)
    prior["reasons"] = sorted(reasons)


def _merge_events(retained, incoming):
    by_key = {event["event_key"]: _copy_event(event) for event in retained}
    for event in incoming:
        _validate_event(event, check_conflict=False)
        prior = by_key.get(event["event_key"])
        if prior is None:
            by_key[event["event_key"]] = _copy_event(event)
        else:
            _merge_retained_event(prior, event)
    return [by_key[key] for key in sorted(by_key)]


def aggregate_events(events, config, models=None, stages=(), *, project_alias=None):
    """Compute the daily usage shared by storage and project reporting.

    Promises:
    - Count each retained event once using its project, day, assigned step
      and model. Keep unknown prices unknown.
    - For a named project, include only verified replies with proven ownership
      and return their session inputs and unassigned counts alongside the rows.
    """
    project_events = []
    untied_reasons = Counter()
    tool_by_alias = {source["alias"]: source["tool"] for source in config["sources"]}
    if iter(events) is events:
        events = list(events)
    stage_index = _build_stage_index(stages, events)
    groups = {}
    for event in events:
        aliases = event["source_aliases"]
        tools = {tool_by_alias[alias] for alias in aliases if alias in tool_by_alias}
        tool = next(iter(tools)) if len(tools) == 1 else None
        project = (event["project_alias"]
                   if event["project_association"] == "current_local_verified"
                   and event["ownership"] == "proven" else None)
        if project_alias is not None and project != project_alias:
            continue
        day = None
        instant_dt = None
        if event["time_coverage"] == "known" and event["observed_at"] is not None:
            instant_dt = _parse_utc_instant(event["observed_at"])
            day = instant_dt.date().isoformat()
        tie_status, plan, step, reason = assign_reply(
            project, event, instant_dt, stage_index, tool_by_alias,
        )
        if project_alias is not None:
            project_events.append((event, tool, instant_dt))
            if tie_status == "untied":
                untied_reasons[reason] += 1
        key = (project, day, tie_status, plan, step, tool, event["model"],
               event["model_provenance"], event["effective_model"])
        group = groups.setdefault(key, {"events": [], "unknown": 0, "instants": []})
        group["events"].append(event)
        if tie_status == "tied" and instant_dt is not None:
            group["instants"].append(instant_dt)
        if _has_unknown_kind(event, _models_for(models, project)):
            group["unknown"] += 1
    result = []
    for (project, day, tie_status, plan, step, tool, model, model_provenance, effective_model), group in sorted(
            groups.items(), key=lambda item: tuple("" if v is None else str(v)
                                                   for v in item[0])):
        kinds = {}
        for name in _EVENT_KIND_NAMES:
            values = [event["kinds"][name] for event in group["events"]]
            kinds[name] = None if any(value is None for value in values) else sum(values)
        project_models = _models_for(models, project)
        current_ratio_version = (None if project_models is None
                                 else project_models["ratio_version"])
        weighted = [_weighted_reference_tokens(event, project_models)
                    for event in group["events"]]
        reference = {}
        for name in (*_EVENT_KIND_NAMES, "total"):
            values = [row[name] for row in weighted]
            reference[name] = (None if any(value is None for value in values)
                               else _fraction_text(sum(
                                   (Fraction(Decimal(value)) for value in values),
                                   Fraction(0))))
        if tie_status == "tied" and group["instants"]:
            first_at = min(group["instants"]).isoformat().replace("+00:00", "Z")
            last_at = max(group["instants"]).isoformat().replace("+00:00", "Z")
        else:
            first_at = None
            last_at = None
        result.append({"project_alias": project, "day": day,
                       "tie_status": tie_status, "plan": plan, "step": step,
                       "first_at": first_at, "last_at": last_at,
                       "tool": tool,
                       "model": model, "model_provenance": model_provenance,
                       "effective_model": effective_model, "events": len(group["events"]),
                       "unknown_events": group["unknown"], "kinds": kinds,
                       "reference_index": current_ratio_version,
                       "reference_tokens": reference})
    return result, project_events, untied_reasons


def _aggregate_key(item):
    return (item["project_alias"], item["day"], item["tie_status"],
            item["plan"], item["step"], item["tool"], item["model"],
            item["model_provenance"], item["effective_model"])


def _aggregate_sort_key(item):
    return tuple("" if value is None else str(value) for value in _aggregate_key(item))


def _add_rows(left, right, current_ratio_version=None):
    """Add two aggregate rows of equal key, as one pass over all their events would."""
    kinds = {}
    for name in _EVENT_KIND_NAMES:
        pair = (left["kinds"][name], right["kinds"][name])
        kinds[name] = None if None in pair else pair[0] + pair[1]
    ref_index = (left["reference_index"]
                 if left["reference_index"] == right["reference_index"]
                 else current_ratio_version)
    if ref_index is None:
        reference = {name: None for name in (*_EVENT_KIND_NAMES, "total")}
    else:
        reference = {}
        for name in (*_EVENT_KIND_NAMES, "total"):
            pair = (left["reference_tokens"][name], right["reference_tokens"][name])
            reference[name] = None if None in pair else _fraction_text(
                Fraction(Decimal(pair[0])) + Fraction(Decimal(pair[1])))
    if left["tie_status"] == "tied":
        instants = [_parse_utc_instant(ts)
                    for ts in (left["first_at"], left["last_at"],
                               right["first_at"], right["last_at"])
                    if ts is not None]
        first_at = min(instants).isoformat().replace("+00:00", "Z") if instants else None
        last_at = max(instants).isoformat().replace("+00:00", "Z") if instants else None
    else:
        first_at = None
        last_at = None
    return {
        "project_alias": left["project_alias"], "day": left["day"],
        "tie_status": left["tie_status"], "plan": left["plan"], "step": left["step"],
        "first_at": first_at, "last_at": last_at,
        "tool": left["tool"], "model": left["model"],
        "model_provenance": left["model_provenance"],
        "effective_model": left["effective_model"],
        "events": left["events"] + right["events"],
        "unknown_events": left["unknown_events"] + right["unknown_events"],
        "kinds": kinds,
        "reference_index": ref_index,
        "reference_tokens": reference,
    }


def _merge_rows(rows, models=None):
    """Rows of equal key added into one; sorted like `aggregates`."""
    by_key = {}
    for item in rows:
        key = _aggregate_key(item)
        project_models = _models_for(models, item["project_alias"])
        by_key[key] = (_add_rows(by_key[key], item,
                                 None if project_models is None
                                 else project_models["ratio_version"])
                       if key in by_key else item)
    return sorted(by_key.values(), key=_aggregate_sort_key)


def _event_day(event):
    """The UTC day of an event with a known time, else None."""
    if event["time_coverage"] != "known" or event["observed_at"] is None:
        return None
    return datetime.fromisoformat(event["observed_at"].replace("Z", "+00:00")
                                  ).astimezone(timezone.utc).date()


def _fold_horizon_day(events, saved, now, catching_up):
    """The first UTC day whose events stay as individual events (plan D9).

    It is the earliest day from `today - FOLD_AFTER_DAYS` (never before the saved
    horizon) at which no more than RETAINED_EVENT_TARGET events would stay, counting
    every event of unknown time. A run that is catching up raises nothing, unless the
    ledger holds more than FOLD_FORCE_EVENTS: a reply whose usage lines straddle a
    piece boundary must still meet its first half in the retained events.
    """
    saved_day = None if saved is None else _parse_fold_day(saved)
    if catching_up and len(events) <= FOLD_FORCE_EVENTS:
        return saved_day
    today = now.astimezone(timezone.utc).date()
    horizon = today - timedelta(days=FOLD_AFTER_DAYS)
    if saved_day is not None and saved_day > horizon:
        horizon = saved_day
    per_day, kept = {}, 0
    for event in events:
        day = _event_day(event)
        if day is None or day >= horizon:
            kept += 1
            if day is not None:
                per_day[day] = per_day.get(day, 0) + 1
    while kept > RETAINED_EVENT_TARGET and horizon < today:
        kept -= per_day.get(horizon, 0)
        horizon += timedelta(days=1)
    return horizon


def _fold_events(events, daily, config, saved, now, catching_up, models=None, stages=()):
    """Fold events of a known day before the horizon into the daily rows.

    Returns the events that stay, the daily rows and the saved horizon text. An event
    of unknown time never folds.
    """
    horizon = _fold_horizon_day(events, saved, now, catching_up)
    if horizon is None:
        return events, daily, None
    old = [event for event in events
           if (day := _event_day(event)) is not None and day < horizon]
    if old:
        gone = {event["event_key"] for event in old}
        events = [event for event in events if event["event_key"] not in gone]
        folded, _, _ = aggregate_events(old, config, models, stages)
        daily = _merge_rows([*daily, *folded], models)
    return events, daily, horizon.isoformat()


def _drop_folded_lineages(lineages, events):
    """Drop a verified lineage when no retained usage cites it."""
    held = {event["event_key"] for event in events}
    cited = {event["lineage_key"] for event in events}
    return [lineage for lineage in lineages
            if lineage["state"] != "verified" or lineage["lineage_key"] in cited
            or any(key in held for proof in lineage["proofs"]
                   for key in proof["child_event_keys"])]


def _current_report_project(config, current_directory):
    try:
        current = os.path.normcase(os.path.abspath(os.fspath(current_directory)))
    except (OSError, TypeError, ValueError):
        return None
    matches = [project for project in config["projects"]
               if os.path.normcase(os.path.abspath(project["path"])) == current]
    return matches[0] if len(matches) == 1 else None


def _fork_sequence_identity(item):
    """Fields that must be identical when copied history is independently retained."""
    return {key: item[key] for key in (
        "event_key", "owner_key", "session_key", "turn_key", "root_key",
        "counter_family_key", "ordinal", "parent_ordinal",
        "kinds", "turn_snapshot", "thread_snapshot", "context_key")}


def _fork_sequence_compare(item):
    identity = _fork_sequence_identity(item)
    identity.pop("ordinal")
    identity.pop("parent_ordinal")
    return identity


def _complete_vector(value):
    return (isinstance(value, dict) and set(value) == set(_EVENT_KIND_NAMES)
            and any(value[name] is not None for name in _EVENT_KIND_NAMES)
            and all(item is None or (type(item) is int and 0 <= item <= MAX_COUNTER)
                    for item in value.values()))


def _add_vectors(left, right):
    result = {name: (None if left[name] is None or right[name] is None
                     else left[name] + right[name]) for name in _EVENT_KIND_NAMES}
    if any(value is not None and value > MAX_COUNTER for value in result.values()):
        raise ValueError
    return result


def _dedupe_checkpoint_sequence(sequence):
    unique, seen = [], {}
    for item in sequence:
        prior = seen.get(item["event_key"])
        if prior is None:
            seen[item["event_key"]] = item
            unique.append(item)
        elif _fork_sequence_compare(prior) != _fork_sequence_compare(item):
            return None
    return unique


def _checkpoint_sequence_matches_direct(sequence):
    thread_total = {name: 0 for name in _EVENT_KIND_NAMES}
    turn_totals = {}
    try:
        for item in sequence:
            thread_total = _add_vectors(thread_total, item["kinds"])
            turn_total = turn_totals.setdefault(
                item["turn_key"], {name: 0 for name in _EVENT_KIND_NAMES})
            turn_total = _add_vectors(turn_total, item["kinds"])
            turn_totals[item["turn_key"]] = turn_total
            if item["thread_snapshot"] != thread_total or item["turn_snapshot"] != turn_total:
                return False
    except (KeyError, TypeError, ValueError):
        return False
    return bool(sequence)


def _new_ledger(prior, config, incoming_events, cursors, incoming_stages,
                project_remotes, capture_status, scan_reasons, verified_forks,
                fork_conflicts, starts=None, now=None, agent_runs=None,
                models=None, stage_skipped_lines=None, models_status=None):
    starts = prior["starts"] if starts is None else starts
    now = _now_utc() if now is None else now
    if agent_runs is None:
        incoming_runs = _empty_agent_runs()
    else:
        incoming_runs = {
            "transcripts": [{"session_key": session_key, "agent_key": agent_key}
                            for session_key, agent_key in sorted(agent_runs["transcripts"])],
            "summaries": [{"session_key": session_key, "agent_key": agent_key}
                          for session_key, agent_key in sorted(agent_runs["summaries"])],
            "unclassified": agent_runs["unclassified"]}
    runs = _merge_agent_runs(prior["agent_runs"], incoming_runs)
    events = _merge_events(prior["events"], incoming_events)
    old_remotes = {item["alias"]: item["remote"] for item in prior["project_remotes"]}
    current_remotes = {item["alias"]: item["remote"] for item in project_remotes}
    valid_aliases = set(current_remotes)
    changed_aliases = {
        alias for alias, old_remote in old_remotes.items()
        if alias in current_remotes and old_remote != current_remotes[alias]
    }
    for event in events:
        alias = event["project_alias"]
        if alias is None or event["project_association"] != "current_local_verified":
            continue
        if alias not in current_remotes:
            event["project_alias"] = None
            event["project_association"] = "unknown"
            event["reasons"] = sorted(set(event["reasons"])
                                      | {"project_path_unapproved"})
        elif alias in changed_aliases:
            event["project_alias"] = None
            event["project_association"] = "unknown"
            event["reasons"] = sorted(set(event["reasons"])
                                      | {"project_remote_mismatch"})
    daily = []
    for item in prior["daily"]:
        alias = item["project_alias"]
        if alias is not None and (alias not in current_remotes or alias in changed_aliases):
            item = {**item, "project_alias": None}
            if item["tie_status"] == "tied":
                item["tie_status"] = "untied"
                item["plan"] = None
                item["step"] = None
                item["first_at"] = None
                item["last_at"] = None
        daily.append(item)
    daily = _merge_rows(daily, models)
    stages = _merge_stage_history(
        prior["stages"], incoming_stages, valid_aliases, changed_aliases,
    )
    skipped_lines = {}
    if stage_skipped_lines is not None:
        skipped_lines = {
            alias: _counter(stage_skipped_lines[alias])
            for alias in sorted(stage_skipped_lines)
            if alias in valid_aliases
        }
    lineages = _merge_lineage_history(prior["lineages"], verified_forks, fork_conflicts)
    conflicting_children = {
        proof["child_key"]
        for lineage in lineages if lineage["state"] == "conflicting"
        for proof in lineage["proofs"]
    }
    for event in events:
        if event["thread_key"] in conflicting_children:
            event["ownership"] = "unknown"
            event["project_alias"] = None
            event["project_association"] = "unknown"
            event["session_digest"] = None
            event["run_key"] = None
            event["run_scope"] = None
            event["delegation"] = None
            event["run_kind"] = "unknown"
            event["reasons"] = sorted(set(event["reasons"]) | {"conflicting_binding"})
    for event in events:
        _merge_retained_event(event, _copy_event(event))
    events, daily, fold_horizon = _fold_events(
        events, daily, config, prior["fold_horizon"], now, "catching_up" in scan_reasons,
        models=models, stages=stages)
    if len(events) > MAX_RETAINED_EVENTS:
        raise Unavailable("source_budget_exceeded")
    lineages = _drop_folded_lineages(lineages, events)
    retained, _, _ = aggregate_events(events, config, models, stages)
    aggregates = sorted([*retained, *daily], key=_aggregate_sort_key)
    reasons = set(scan_reasons)
    states = set((models_status or {}).values())
    if "absent" in states or not config["projects"]:
        reasons.add("models_config_missing")
    if "refused" in states:
        reasons.add("models_config_refused")
    if runs["summaries"] or runs["unclassified"] > 0:
        reasons.add("agent_runs_incomplete")
    if any(row["project_alias"] is None and row["tool"] == "antigravity"  # vendor-ok: tokens that may be any project's
           for row in aggregates):
        reasons.add("antigravity_unattributed")
    if reasons & {"catching_up", "source_too_large"}:
        reasons.add("incomplete")
    reasons.update(status for status in capture_status if status != "captured")
    if fork_conflicts or any(item["state"] == "conflicting" for item in lineages):
        reasons.add("conflicting_binding")
    return {
        "schema": LEDGER_SCHEMA, "reader_version": READER_VERSION,
        # Each project is priced by its own file, so the ledger keeps no table.
        "ratio_version": None, "ratio_index": None,
        # The old ledger field stays readable. New refreshes keep no provider
        # command timing; usage checkpoints move with the atomic replacement.
        "events": events, "waits": [], "stages": stages,
        "stage_skipped_lines": skipped_lines, "cursors": cursors,
        "project_remotes": sorted(project_remotes, key=lambda item: item["alias"]),
        "aggregates": aggregates,
        "lineages": lineages,
        "starts": sorted(starts, key=lambda item: item["source_alias"]),
        "fold_horizon": fold_horizon, "daily": daily, "agent_runs": runs,
        "coverage": {"global": "unknown", "reasons": sorted(reasons)},
    }


def recover_retained(prior, recovery, stages, changed_projects, config):
    """Reconcile only already counted rows without erasing a proven association.

    Promises:
    - Preserve existing assignments and reply counts. Skip conflicting evidence
      and return a partial result when some missing information cannot be recovered.
    """
    tool_by_alias = {source["alias"]: source["tool"] for source in config["sources"]}
    stage_index = _build_stage_index(stages, prior["events"])
    blocking = {"conflicting_binding", "conflicting_usage", "conflicting_timing",
                "delegation_conflict", "ambiguous_time", "project_remote_mismatch"}
    identity = ("thread_key", "session_key", "session_digest", "turn_key",
                "root_turn_key", "lineage_key")
    fields = (*identity, "project_alias", "project_association", "ownership",
              "run_key", "run_kind", "run_scope", "delegation")
    known_attribution = (*identity, "model", "effective_model", "project_alias",
                         "run_scope", "delegation", "account")
    partial = any(row["tie_status"] != "tied" for row in prior["daily"])
    result = {**prior}
    counts = ("kinds", "cache_write_ttl", "observed_at", "time_coverage")
    available = {row["event_key"]: row for row in recovery["events"]}
    retained = []
    for saved in prior["events"]:
        retained.append(saved)
        observed = saved["observed_at"]
        instant = _parse_utc_instant(_utc_stamp(observed)) if observed is not None else None
        before = assign_reply(saved["project_alias"], saved, instant, stage_index, tool_by_alias)
        if before[0] == "tied" and saved["model"] is not None:
            continue
        if instant is None:
            partial = True
            continue
        found = available.get(saved["event_key"])
        if (found is None or found["ownership"] != "proven"
                or found["project_alias"] is None or found["run_scope"] is None
                or found["project_alias"] in changed_projects
                or saved["source_aliases"] != found["source_aliases"]
                or blocking.intersection(saved["reasons"] + found["reasons"])
                or any(saved[f] != found[f] for f in counts)
                or any(saved.get(f) is not None and found.get(f) is not None
                       and saved[f] != found[f] for f in known_attribution)):
            partial = True
            continue
        revised = {**saved, **{f: found[f] for f in fields if found[f] is not None}}
        if saved["model"] is None and found["model"] is not None:
            revised["model"] = found["model"]
            revised["model_provenance"] = found["model_provenance"]
            if saved["effective_model"] is None:
                revised["effective_model"] = found["effective_model"]
        after = assign_reply(revised["project_alias"], revised, instant, stage_index, tool_by_alias)
        if before[0] == "tied" and after != before:
            partial = True
            continue
        partial |= after[0] != "tied" or revised["model"] is None
        retained[-1] = revised
    result["events"] = retained
    return result, partial


def _fill_unknown_cache_reads(prior, repair):
    """Fill held replies' unknown cache-read counts from exact re-read matches."""
    field = repair["field"]
    if field is None:
        return prior
    aliases = repair["aliases"]
    marker = _cache_read_marker(field)
    complete = {
        skey: {row["event_key"]: row for row in events}
        for skey, events in repair["events"].items()
    }
    failed = repair["failed"]
    updated = []
    for saved in prior["events"]:
        skey = saved["session_key"]
        if (not saved["source_aliases"]
                or not set(saved["source_aliases"]).issubset(aliases)
                or saved["kinds"]["cache_read"] is not None
                or saved["kinds"]["fresh_input"] is None
                or saved["kinds"]["output"] is None
                or marker in saved["reasons"]
                or skey is None):
            updated.append(saved)
            continue
        if skey in failed:
            updated.append({
                **saved,
                "reasons": sorted(set(saved["reasons"]) | {marker}),
            })
            continue
        by_key = complete.get(skey)
        if by_key is None:
            updated.append(saved)
            continue
        found = by_key.get(saved["event_key"])
        if (found is not None
                and "conflicting_usage" not in found["reasons"]
                and found["observed_at"] == saved["observed_at"]
                and found["kinds"]["fresh_input"] == saved["kinds"]["fresh_input"]
                and found["kinds"]["output"] == saved["kinds"]["output"]
                and found["kinds"]["cache_read"] is not None):
            updated.append({
                **saved,
                "kinds": {**saved["kinds"], "cache_read": found["kinds"]["cache_read"]},
            })
        else:
            updated.append({
                **saved,
                "reasons": sorted(set(saved["reasons"]) | {marker}),
            })
    return {**prior, "events": updated}


def _empty_agent_runs():
    return {"transcripts": [], "summaries": [], "unclassified": 0}


def _gather_agent_runs(gathered, batch):
    """Add one batch's sub-agent rows to a refresh's sets; nothing is covered here."""
    runs = batch["agent_runs"]
    gathered["transcripts"].update(
        (row["session_key"], row["agent_key"]) for row in runs["transcripts"])
    gathered["summaries"].update(
        (row["session_key"], row["agent_key"]) for row in runs["summaries"])
    gathered["unclassified"] = min(MAX_COUNTER,
                                   gathered["unclassified"] + runs["unclassified"])


def _merge_agent_runs(first, second):
    """Union two sub-agent records, drop covered summaries, then apply the caps."""
    transcripts = {(row["session_key"], row["agent_key"])
                   for row in [*first["transcripts"], *second["transcripts"]]}
    summaries = {(row["session_key"], row["agent_key"])
                 for row in [*first["summaries"], *second["summaries"]]}
    unclassified = min(MAX_COUNTER, first["unclassified"] + second["unclassified"])
    summaries -= transcripts
    kept_transcripts = sorted(transcripts)
    kept_summaries = sorted(summaries)
    cut = max(0, len(kept_transcripts) - MAX_AGENT_TRANSCRIPTS)
    cut += max(0, len(kept_summaries) - MAX_AGENT_SUMMARIES)
    kept_transcripts = kept_transcripts[:MAX_AGENT_TRANSCRIPTS]
    kept_summaries = kept_summaries[:MAX_AGENT_SUMMARIES]
    return {
        "transcripts": [{"session_key": session_key, "agent_key": agent_key}
                        for session_key, agent_key in kept_transcripts],
        "summaries": [{"session_key": session_key, "agent_key": agent_key}
                      for session_key, agent_key in kept_summaries],
        "unclassified": min(MAX_COUNTER, unclassified + cut)}
