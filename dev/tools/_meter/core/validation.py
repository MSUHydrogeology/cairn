# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate saved usage, attribution, bookmarks and daily aggregates."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from ..providers import TOOLS, copied_history
from .aggregation import aggregate_key, parse_fold_day
from .config import (
    MAX_AGENT_SUMMARIES,
    MAX_AGENT_TRANSCRIPTS,
    MAX_COUNTER,
    MAX_LEDGER_BYTES,
    MAX_RETAINED_EVENTS,
    MAX_RETAINED_STAGES,
    READER_VERSION,
    Unavailable,
    checked_counter,
    identity_digest,
    now_utc,
    reject_constant,
    safe_alias,
    strip_remote,
    unique_object,
    unsigned64,
)
from .pricing import RATIO_VERSION_FORM, _EVENT_KIND_NAMES
from .stages import parse_utc_instant, safe_stage_name, utc_stamp


LEDGER_SCHEMA = "cairn-meter-ledger/9"
_OLD_LEDGER_SCHEMAS = frozenset({"cairn-meter-ledger/3", "cairn-meter-ledger/4",
                                 "cairn-meter-ledger/5"})


def check_project_remote(project, ledger):
    """Promises:
    - Refuse a saved project with a missing or mismatched remote.
    """
    candidate_remote = {item["alias"]: item["remote"]
                        for item in ledger["project_remotes"]}.get(project["alias"])
    if candidate_remote is None:
        raise Unavailable("project_remote_unavailable")
    if candidate_remote != project["remote"]:
        raise Unavailable("project_remote_mismatch")


_SCOPED_EVIDENCE_FIELDS = {"run_scope", "delegation"}
LEDGER_EVENT_FIELDS = {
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


def start_stamp(moment):
    """Promises:
    - Format a ledger start time in UTC to whole seconds.
    """
    return moment.astimezone(timezone.utc).strftime(_START_STAMP)


def parse_start(value):
    """Promises:
    - Return a UTC datetime for an exact ledger start stamp, refusing other spellings.
    """
    parsed = datetime.strptime(value, _START_STAMP).replace(tzinfo=timezone.utc)
    if parsed.strftime(_START_STAMP) != value:
        raise ValueError
    return parsed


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
                or utc_stamp(link["started_at"]) != link["started_at"]):
            raise ValueError
        if "kind" in link and (
                link["kind"] not in ("nested", "call") or link["source"] not in row["source_aliases"]
                or not isinstance(link["proof"], str) or not re.fullmatch(r"[0-9a-f]{64}", link["proof"])
                or utc_stamp(link["finished_at"]) != link["finished_at"]
                or parse_utc_instant(link["finished_at"]) < parse_utc_instant(link["started_at"])):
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
    safe_alias(stage["project_alias"])
    if (not isinstance(stage["run_key"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", stage["run_key"])):
        raise ValueError
    if not isinstance(stage["declared_at"], str) or utc_stamp(stage["declared_at"]) != stage["declared_at"]:
        raise ValueError
    if safe_stage_name(stage["plan"]) != stage["plan"]:
        raise ValueError
    if safe_stage_name(stage["step"]) != stage["step"]:
        raise ValueError
    if stage["stage_key"] != identity_digest(
            "stage", stage["project_alias"], stage["run_key"],
            stage["declared_at"], stage["plan"], stage["step"]):
        raise ValueError


def validate_event(event, *, check_conflict=True):
    """Promises:
    - Refuse malformed saved replies and invalid attribution or usage evidence.
    """
    if not isinstance(event, dict) or set(event) != LEDGER_EVENT_FIELDS:
        raise ValueError
    if (not isinstance(event["event_key"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", event["event_key"])):
        raise ValueError
    if (not isinstance(event["source_aliases"], list)
            or event["source_aliases"] != sorted(set(event["source_aliases"]))):
        raise ValueError
    for alias in event["source_aliases"]:
        safe_alias(alias)
    for key in ("thread_key", "session_key", "turn_key", "root_turn_key"):
        if event[key] is not None and (not isinstance(event[key], str)
                                       or not re.fullmatch(r"[0-9a-f]{64}", event[key])):
            raise ValueError
    if event["session_digest"] is not None and (
            not isinstance(event["session_digest"], str)
            or not re.fullmatch(r"[0-9a-f]{8}", event["session_digest"])):
        raise ValueError
    if event["observed_at"] is not None:
        utc_stamp(event["observed_at"])
    if event["time_coverage"] not in {"known", "unknown"}:
        raise ValueError
    if (event["time_coverage"] == "known") != (event["observed_at"] is not None):
        raise ValueError
    if not isinstance(event["kinds"], dict) or set(event["kinds"]) != set(_EVENT_KIND_NAMES):
        raise ValueError
    for value in event["kinds"].values():
        if value is not None:
            checked_counter(value)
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
        safe_alias(event["project_alias"])
    if event["project_association"] not in {"current_local_verified", "unknown"}:
        raise ValueError
    if (event["project_association"] == "current_local_verified") != (
            event["project_alias"] is not None):
        raise ValueError
    if event["ownership"] not in {"proven", "unknown"}:
        raise ValueError
    if event["model"] is not None:
        safe_alias(event["model"])
    if event["model_provenance"] not in {"usage_record", "selected_context", "unknown"}:
        raise ValueError
    if event["effective_model"] is not None:
        safe_alias(event["effective_model"])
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


def _validate_aggregate_row(aggregate):
    if not isinstance(aggregate, dict) or set(aggregate) != _AGGREGATE_FIELDS:
        raise ValueError
    if aggregate["project_alias"] is not None:
        safe_alias(aggregate["project_alias"])
    if aggregate["day"] is not None:
        parsed_day = datetime.fromisoformat(aggregate["day"])
        if parsed_day.date().isoformat() != aggregate["day"]:
            raise ValueError
    if aggregate["tool"] is not None and aggregate["tool"] not in TOOLS:
        raise ValueError
    if aggregate["model"] is not None:
        safe_alias(aggregate["model"])
    if aggregate["effective_model"] is not None:
        safe_alias(aggregate["effective_model"])
    if aggregate["model_provenance"] not in {
            "usage_record", "selected_context", "unknown"}:
        raise ValueError
    event_count = checked_counter(aggregate["events"])
    unknown_count = checked_counter(aggregate["unknown_events"])
    if unknown_count > event_count:
        raise ValueError
    kinds = aggregate["kinds"]
    if not isinstance(kinds, dict) or set(kinds) != set(_EVENT_KIND_NAMES):
        raise ValueError
    for value in kinds.values():
        if value is not None:
            checked_counter(value)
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
        if safe_stage_name(plan) != plan or safe_stage_name(step) != step:
            raise ValueError
        if (not isinstance(first_at, str) or not isinstance(last_at, str)
                or utc_stamp(first_at) != first_at
                or utc_stamp(last_at) != last_at
                or parse_utc_instant(first_at) > parse_utc_instant(last_at)):
            raise ValueError
    elif (plan is not None or step is not None
          or first_at is not None or last_at is not None):
        raise ValueError


def _validate_agent_runs(value):
    if not isinstance(value, dict) or set(value) != {"transcripts", "summaries", "unclassified"}:
        raise ValueError
    checked_counter(value["unclassified"])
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
            "agent_runs": empty_agent_runs(),
            "coverage": {"global": "unknown", "reasons": []},
        }
    try:
        if not isinstance(raw, bytes) or len(raw) > MAX_LEDGER_BYTES:
            raise ValueError
        ledger = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                            parse_constant=reject_constant)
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
            safe_alias(alias)
            checked_counter(count)
        _validate_agent_runs(ledger["agent_runs"])
        now = now_utc() if now is None else now
        if ledger["fold_horizon"] is not None and (
                not isinstance(ledger["fold_horizon"], str)
                or parse_fold_day(ledger["fold_horizon"])
                > now.astimezone(timezone.utc).date()):
            raise ValueError
        start_aliases = set()
        for start in ledger["starts"]:
            if not isinstance(start, dict) or set(start) != _START_FIELDS:
                raise ValueError
            safe_alias(start["source_alias"])
            if (not isinstance(start["started_at"], str)
                    or parse_start(start["started_at"]) > now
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
            validate_event(event)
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
            safe_alias(cursor["source_alias"])
            if (not isinstance(cursor["file_key"], str)
                    or not re.fullmatch(r"[0-9a-f]{64}", cursor["file_key"])):
                raise ValueError
            for field in ("dev", "ino"):
                unsigned64(cursor[field])
            for field in ("generation", "offset", "line", "size", "mtime_ns", "ctime_ns"):
                checked_counter(cursor[field])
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
                    or strip_remote(remote["remote"]) != remote["remote"]):
                raise ValueError
            safe_alias(remote["alias"])
        remote_aliases = [remote["alias"] for remote in ledger["project_remotes"]]
        if len(remote_aliases) != len(set(remote_aliases)):
            raise ValueError
        lineage_keys = []
        lineage_by_key = {}
        for lineage in ledger["lineages"]:
            if not isinstance(lineage, dict) or not isinstance(lineage.get("proofs"), list) or not lineage["proofs"]:
                raise ValueError
            copied_history(lineage["proofs"][0]).validate_lineage(lineage)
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
            key = aggregate_key(aggregate)
            if (aggregate["day"] is None or key in daily_keys
                    or ledger["fold_horizon"] is None
                    or aggregate["day"] >= ledger["fold_horizon"]):
                raise ValueError
            if aggregate["tie_status"] == "tied" and (
                    parse_utc_instant(aggregate["first_at"]).date().isoformat() != aggregate["day"]
                    or parse_utc_instant(aggregate["last_at"]).date().isoformat() != aggregate["day"]):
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


def empty_agent_runs():
    """Promises:
    - Return empty transcript, summary and unclassified counts for a new batch.
    """
    return {"transcripts": [], "summaries": [], "unclassified": 0}
