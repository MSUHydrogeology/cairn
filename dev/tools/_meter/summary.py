# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Build the project report and exact archive detail from one checked ledger."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction

from .config import MAX_LEDGER_BYTES, MAX_RETAINED_EVENTS, Unavailable, validate_config_bytes
from .ledger import _check_project_remote, aggregate_events, load_ledger
from .pricing import (
    _EVENT_KIND_NAMES,
    _fraction_text,
    _has_unknown_kind,
    _resolve_model_tier,
    _weighted_reference_tokens,
)
from .stages import _parse_utc_instant


def _utc_microseconds(dt):
    return int((dt - datetime(1970, 1, 1, tzinfo=timezone.utc)) // timedelta(microseconds=1))


def _format_utc_z(dt):
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _resolved_aggregate_model(row):
    return (row["effective_model"] if row["effective_model"] is not None
            else (row["model"] if row["model_provenance"] == "selected_context" else None))


def _sum_usage_rows(rows):
    kinds = {
        name: (None if any(r["kinds"][name] is None for r in rows)
               else sum(r["kinds"][name] for r in rows))
        for name in _EVENT_KIND_NAMES
    }
    reference = {
        name: (None if any(r["reference_tokens"][name] is None for r in rows)
               else _fraction_text(sum(
                   (Fraction(Decimal(r["reference_tokens"][name])) for r in rows),
                   Fraction(0))))
        for name in (*_EVENT_KIND_NAMES, "total")
    }
    return {
        "events": sum(r["events"] for r in rows),
        "unknown_events": sum(r["unknown_events"] for r in rows),
        "kinds": kinds,
        "reference_tokens": reference,
    }


def _session_rows(entries, models_config):
    """Sum retained replies by tool and model for the session block."""
    groups = {}
    for event, tool, _instant in entries:
        key = (tool, event["model"], event["model_provenance"], event["effective_model"])
        groups.setdefault(key, []).append(event)
    rows = []
    for (tool, model, provenance, effective), events in sorted(
            groups.items(), key=lambda item: tuple("" if v is None else str(v) for v in item[0])):
        kinds, reference = {}, {}
        for name in _EVENT_KIND_NAMES:
            values = [event["kinds"][name] for event in events]
            kinds[name] = None if any(value is None for value in values) else sum(values)
        weighted = [_weighted_reference_tokens(event, models_config) for event in events]
        for name in (*_EVENT_KIND_NAMES, "total"):
            values = [row[name] for row in weighted]
            reference[name] = (None if any(value is None for value in values)
                               else _fraction_text(sum(
                                   (Fraction(Decimal(value)) for value in values),
                                   Fraction(0))))
        resolved_model = (effective if effective is not None
                          else (model if provenance == "selected_context" else None))
        rows.append({
            "tool": tool, "model": model, "model_provenance": provenance,
            "effective_model": effective,
            "tier": _resolve_model_tier(resolved_model, models_config),
            "events": len(events),
            "unknown_events": sum(1 for event in events
                                  if _has_unknown_kind(event, models_config)),
            "kinds": kinds, "reference_tokens": reference,
        })
    return rows


def _session_block(project_events, models_config):
    """The project's latest session and the replies that cannot name one.

    Promises:
    - "This session" is the run of the latest retained reply that carries a
      session run key, together with the sub-agent replies scoped to it.
    - A reply with no run key, made between that session's first and last reply,
      is counted apart under `unnamed_rows`; it is never added to the session
      and never dropped.
    - With no retained reply that names a session, `named` is False and both
      lists are empty.
    """
    named = [(event, tool, instant) for event, tool, instant in project_events
             if instant is not None and event["run_kind"] == "session"
             and event["run_key"] is not None]
    if not named:
        return {"named": False, "rows": [], "unnamed_rows": []}
    key = max(named, key=lambda item: item[2])[0]["run_key"]
    mine = [item for item in project_events if item[0]["run_key"] == key]
    in_session = {id(item) for item in mine}
    scopes = {item[0].get("run_scope") for item in mine if item[0].get("run_scope") is not None}
    added = True
    while added:
        added = False
        for item in project_events:
            if id(item) in in_session:
                continue
            link = item[0].get("delegation")
            if isinstance(link, dict) and link.get("parent_scope") in scopes:
                mine.append(item)
                in_session.add(id(item))
                scope = item[0].get("run_scope")
                if scope is not None:
                    scopes.add(scope)
                added = True
    instants = [item[2] for item in mine if item[2] is not None]
    start, end = min(instants), max(instants)
    unnamed = [item for item in project_events
               if item[0]["run_key"] is None and item[0].get("run_scope") is None
               and item[2] is not None and start <= item[2] <= end]
    return {"named": True, "rows": _session_rows(mine, models_config),
            "unnamed_rows": _session_rows(unnamed, models_config)}


def _plan_rows(tied_records, archive_paths):
    """Group the exact archive selection or roll up overflow for the display."""
    plan_step_groups = {}
    plan_groups = {}
    for row, first_dt, last_dt in tied_records:
        if archive_paths is not None and row["plan"] not in archive_paths:
            continue
        resolved_model = _resolved_aggregate_model(row)
        ps_key = (row["plan"], row["step"], resolved_model, row["tier"])
        ps_bucket = plan_step_groups.setdefault(ps_key, {"rows": [], "first": [], "last": []})
        ps_bucket["rows"].append(row)
        ps_bucket["first"].append(first_dt)
        ps_bucket["last"].append(last_dt)
        p_bucket = plan_groups.setdefault(row["plan"], {"rows": [], "first": [], "last": []})
        p_bucket["rows"].append(row)
        p_bucket["first"].append(first_dt)
        p_bucket["last"].append(last_dt)

    plan_step_entries = []
    for (plan, step, model, tier), bucket in plan_step_groups.items():
        first_dt = min(bucket["first"])
        last_dt = max(bucket["last"])
        plan_step_entries.append({
            "plan": plan, "step": step, "model": model, "tier": tier,
            **_sum_usage_rows(bucket["rows"]),
            "first_at": _format_utc_z(first_dt), "last_at": _format_utc_z(last_dt),
            "_first_dt": first_dt, "_last_dt": last_dt, "_rows": bucket["rows"],
        })
    plan_step_entries.sort(key=lambda item: (
        -_utc_microseconds(item["_last_dt"]),
        item["plan"], item["step"], item["model"] or "", item["tier"],
    ))
    if archive_paths is None and len(plan_step_entries) > 200:
        kept_entries = plan_step_entries[:200]
        overflow_entries = plan_step_entries[200:]
        overflow_rows = [row for entry in overflow_entries for row in entry["_rows"]]
        by_plan_step = [
            {k: v for k, v in entry.items() if not k.startswith("_")}
            for entry in kept_entries
        ]
        by_plan_step.append({
            "plan": "other", "step": "other", "model": None, "tier": "unknown",
            **_sum_usage_rows(overflow_rows),
            "first_at": _format_utc_z(min(e["_first_dt"] for e in overflow_entries)),
            "last_at": _format_utc_z(max(e["_last_dt"] for e in overflow_entries)),
        })
    else:
        by_plan_step = [
            {k: v for k, v in entry.items() if not k.startswith("_")}
            for entry in plan_step_entries
        ]

    by_plan_entries = []
    for plan, bucket in plan_groups.items():
        first_dt = min(bucket["first"])
        last_dt = max(bucket["last"])
        by_plan_entries.append({
            "plan": plan,
            **_sum_usage_rows(bucket["rows"]),
            "first_at": _format_utc_z(first_dt), "last_at": _format_utc_z(last_dt),
            "_last_dt": last_dt,
        })
    by_plan_entries.sort(key=lambda item: (-_utc_microseconds(item["_last_dt"]), item["plan"]))
    by_plan = [{k: v for k, v in entry.items() if not k.startswith("_")}
               for entry in by_plan_entries]

    return by_plan_step, by_plan


def _project_export(ledger, config, project_alias, models_config, archive_paths, saved_at):
    """Build one sanitized project-only aggregate without filesystem access."""
    if isinstance(config, bytes):
        config = validate_config_bytes(config)
    elif isinstance(config, dict):
        try:
            config = validate_config_bytes(json.dumps(
                config, allow_nan=False).encode("utf-8"))
        except (TypeError, ValueError, UnicodeError, RecursionError,
                OverflowError):
            raise Unavailable("config_invalid") from None
    else:
        raise Unavailable("config_invalid")
    if not config["enabled"]:
        raise Unavailable("disabled")
    projects = [item for item in config["projects"] if item["alias"] == project_alias]
    if len(projects) != 1:
        raise Unavailable("project_path_unapproved")
    if isinstance(ledger, dict):
        try:
            encoded = (json.dumps(ledger, sort_keys=True, separators=(",", ":"),
                                  allow_nan=False) + "\n").encode("ascii")
        except (TypeError, ValueError, UnicodeError, OverflowError):
            raise Unavailable("ledger_invalid") from None
    elif isinstance(ledger, bytes):
        encoded = ledger
    else:
        raise Unavailable("ledger_invalid")
    verified_ledger = load_ledger(encoded, saved_at)
    if saved_at is not None:
        _check_project_remote(projects[0], verified_ledger)
    return _validated_export(verified_ledger, config, project_alias, models_config, archive_paths)


def _validated_export(verified_ledger, config, project_alias, models_config, archive_paths):
    """Aggregate the validated project without another ledger round trip."""
    if len(verified_ledger["events"]) > MAX_RETAINED_EVENTS:
        raise Unavailable("source_budget_exceeded")
    retained, project_events, untied_reasons = aggregate_events(
        verified_ledger["events"], config, {project_alias: models_config},
        verified_ledger["stages"], project_alias=project_alias)
    daily = [item for item in verified_ledger["daily"] if item["project_alias"] == project_alias]
    untied_reasons["unclassified"] += sum(
        item["events"] for item in daily if item["tie_status"] == "untied")
    aggregates = []
    tied_records = []
    for item in (*retained, *daily):
        week = None
        if item["day"] is not None:
            iso = datetime.fromisoformat(item["day"]).date().isocalendar()
            week = f"{iso.year}-W{iso.week:02d}"
        resolved_model = _resolved_aggregate_model(item)
        tier = _resolve_model_tier(resolved_model, models_config)
        row = {
            "week": week, "day": item["day"],
            "plan": item["plan"], "step": item["step"], "tie_status": item["tie_status"],
            "tool": item["tool"], "model": item["model"],
            "model_provenance": item["model_provenance"],
            "effective_model": item["effective_model"],
            "tier": tier, "events": item["events"],
            "unknown_events": item["unknown_events"], "kinds": dict(item["kinds"]),
            "reference_tokens": dict(item["reference_tokens"]),
        }
        aggregates.append(row)
        if item["tie_status"] == "tied":
            tied_records.append((
                row, _parse_utc_instant(item["first_at"]), _parse_utc_instant(item["last_at"]),
            ))
    aggregates.sort(key=lambda item: tuple("" if value is None else str(value) for value in (
        item["week"], item["day"], item["tie_status"], item["plan"], item["step"],
        item["tool"], item["model"], item["model_provenance"], item["effective_model"])))
    tier_buckets = {}
    for row in aggregates:
        tier_buckets.setdefault(row["tier"], []).append(row)
    configured_tiers = tuple(models_config["tiers"]) if models_config is not None else ()
    extra_tiers = sorted(t for t in tier_buckets
                         if t not in configured_tiers and t != "unknown")
    ordered_tiers = []
    for tier in (*configured_tiers, *extra_tiers, "unknown"):
        if tier in tier_buckets and tier not in ordered_tiers:
            ordered_tiers.append(tier)
    by_tier = [{"tier": tier, **_sum_usage_rows(tier_buckets[tier])}
               for tier in ordered_tiers]

    by_plan_step, by_plan = _plan_rows(tied_records, archive_paths)
    untied_rows = [row for row in aggregates if row["tie_status"] == "untied"]
    before_rows = [row for row in aggregates if row["tie_status"] == "before_run_tracking"]
    untied = _sum_usage_rows(untied_rows) if untied_rows else None
    before_run_tracking = _sum_usage_rows(before_rows) if before_rows else None
    stage_skipped_lines = verified_ledger["stage_skipped_lines"].get(project_alias, 0)

    reasons = set(verified_ledger["coverage"]["reasons"])
    reasons.add("global_completeness_unknown")
    # A row's tool comes from the consent file's sources today, so a row whose source
    # was removed has tool None and may be an inferred one: label it too (it can also
    # label a removed source of another tool, the safe direction).
    if any(row["tool"] in ("antigravity", None) for row in aggregates):  # vendor-ok: text match is an inference
        reasons.add("antigravity_project_inferred")
    return {
        "schema": "cairn-meter-project/4",
        "project_alias": project_alias,
        "ratio_version": (None if models_config is None else models_config["ratio_version"]),
        "aggregates": aggregates,
        "by_tier": by_tier,
        "by_plan_step": by_plan_step,
        "by_plan": by_plan,
        "untied": untied,
        "untied_reasons": {name: count for name, count in untied_reasons.items() if count},
        "before_run_tracking": before_run_tracking,
        "stage_skipped_lines": stage_skipped_lines,
        "wait": {"coverage": "unknown", "observed": None, "by_day": [], "by_plan_step": []},
        "session": _session_block(project_events, models_config),
        "coverage": {"global": "unknown", "reasons": sorted(reasons)},
    }


def project_export_bytes(ledger, config, project_alias, models_config=None, archive_paths=None,
                         *, saved_at=None):
    """Build a project report or the detail requested by an archive batch.

    Promises:
    - Validate the ledger and enabled project before reporting its usage.
      Check the registered remote when reading a saved report at saved_at.
    - Keep all matching step rows for exact archive paths. Only the ordinary
      display rolls up combinations beyond the newest 200.
    - Refuse output over the byte limit without returning a truncated report.
    """
    output = _project_export(ledger, config, project_alias, models_config, archive_paths, saved_at)
    payload = (json.dumps(output, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")
    if len(payload) > MAX_LEDGER_BYTES:
        raise Unavailable("source_budget_exceeded")
    return payload
