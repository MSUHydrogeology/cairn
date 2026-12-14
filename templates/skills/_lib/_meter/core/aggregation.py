# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Group retained usage by assignment and fold old replies into daily rows."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction

from .config import FOLD_AFTER_DAYS, FOLD_FORCE_EVENTS, RETAINED_EVENT_TARGET
from .pricing import (
    _EVENT_KIND_NAMES,
    _fraction_text,
    _has_unknown_kind,
    _models_for,
    _weighted_reference_tokens,
)
from .stages import _build_stage_index, _parse_utc_instant, assign_reply


def parse_fold_day(value):
    """Promises:
    - Parse an exact YYYY-MM-DD fold horizon or raise ValueError.
    """
    parsed = datetime.strptime(value, "%Y-%m-%d").date()
    if parsed.isoformat() != value:
        raise ValueError
    return parsed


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


def aggregate_key(item):
    """Promises:
    - Group rows by project, day, assignment, tool and model identity.
    """
    return (item["project_alias"], item["day"], item["tie_status"],
            item["plan"], item["step"], item["tool"], item["model"],
            item["model_provenance"], item["effective_model"])


def aggregate_sort_key(item):
    """Promises:
    - Order aggregate rows by their grouping fields, with missing fields first.
    """
    return tuple("" if value is None else str(value) for value in aggregate_key(item))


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


def merge_rows(rows, models=None):
    """Promises:
    - Sum matching daily rows, preserving unknown usage and price fields.
    """
    by_key = {}
    for item in rows:
        key = aggregate_key(item)
        project_models = _models_for(models, item["project_alias"])
        by_key[key] = (_add_rows(by_key[key], item,
                                 None if project_models is None
                                 else project_models["ratio_version"])
                       if key in by_key else item)
    return sorted(by_key.values(), key=aggregate_sort_key)


def _event_day(event):
    """The UTC day of an event with a known time, else None."""
    if event["time_coverage"] != "known" or event["observed_at"] is None:
        return None
    return datetime.fromisoformat(event["observed_at"].replace("Z", "+00:00")
                                  ).astimezone(timezone.utc).date()


def _fold_horizon_day(events, saved, now, catching_up):
    """The first UTC day whose events stay as individual events.

    It is the earliest day from `today - FOLD_AFTER_DAYS` (never before the saved
    horizon) at which no more than RETAINED_EVENT_TARGET events would stay, counting
    every event of unknown time. A run that is catching up raises nothing, unless the
    ledger holds more than FOLD_FORCE_EVENTS: a reply whose usage lines straddle a
    piece boundary must still meet its first half in the retained events.
    """
    saved_day = None if saved is None else parse_fold_day(saved)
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


def fold_events(events, daily, config, saved, now, catching_up, models=None, stages=()):
    """Promises:
    - Return retained events, daily rows and horizon, folding only replies of known
      day before the horizon. Preserve unknown-time replies.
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
        daily = merge_rows([*daily, *folded], models)
    return events, daily, horizon.isoformat()
