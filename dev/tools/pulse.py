#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Bounded reader and printer of the Meter's project usage aggregate.

Promises:
- Refuses a meter aggregate that holds paths or unknown fields, without
  echoing the input.
- Refuses a linked aggregate file or a named pipe, without echoing the path.
- Starts neither a version-control program nor Python code found in the
  inspected tree.
- Reports a missing aggregate as unknown, never as zero.
"""

from __future__ import annotations

import argparse
import datetime as _dt
from decimal import Decimal
from fractions import Fraction
import json
import os
import re
import stat
import sys
from pathlib import Path
from typing import List, Optional, Tuple

_PULSE_MAX_REPORT_BYTES = 8 * 1024 * 1024
_PULSE_MAX_TOTAL_BYTES = 64 * 1024 * 1024
_PULSE_MAX_METER_ROWS = 100_000
_PULSE_MAX_TIERS = 32
_PULSE_MAX_COUNT = (1 << 63) - 1
_PULSE_OPEN_FLAGS = (os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                     | getattr(os, "O_NONBLOCK", 0)
                     | getattr(os, "O_BINARY", 0))
_PULSE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:+-]{0,127}\Z")
_PULSE_TIER_NAME = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")
# The form of a meter table's version label; the meter loads this module and shares it.
RATIO_VERSION_FORM = re.compile(r"cairn-api-token-index/[0-9]{4}-[0-9]{2}-[0-9]{2}")
_PULSE_BENIGN_REASONS = frozenset({
    "invalid_record", "unsupported_usage_contract", "unsupported_record",
    "unsupported_or_invalid_session_metadata", "conflicting_session_metadata",
    "conflicting_turn_context", "unsupported_fork_boundary", "snapshot_conflict",
    "legacy_checkpoint_unreconciled", "test_command_classification_unknown",
    "timing_identity_unknown", "project_remote_mismatch", "no_supported_usage",
    "fork_parent_unavailable", "capture_gap", "attribution_unavailable",
    "conflicting_binding", "global_completeness_unknown",
    "models_config_missing", "models_config_builtin",
    "resume_failed_file_replaced", "resume_failed_cursor_past_end",
    "resume_failed_not_line_boundary", "resume_failed_digest_mismatch",
})


def _fraction_text(value):
    if value is None:
        return None
    decimal = Decimal(value.numerator) / Decimal(value.denominator)
    return format(decimal, "f")


class _PulseInputError(ValueError):
    """A public report cannot safely contribute to a pulse."""

    def __init__(self, message="unreadable or invalid"):
        super().__init__(message)
        self.message = message


def _is_reparse(st: os.stat_result) -> bool:
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _check_report_path(path: Path) -> os.stat_result:
    """Refuse links/reparse points in every named component and special files."""
    absolute = Path(os.path.abspath(os.fspath(path)))
    parts = list(reversed((absolute, *absolute.parents)))
    for part in parts:
        try:
            mode = os.lstat(part)
        except OSError as exc:
            raise _PulseInputError from exc
        if stat.S_ISLNK(mode.st_mode) or _is_reparse(mode):
            raise _PulseInputError
    leaf = os.lstat(absolute)
    if not stat.S_ISREG(leaf.st_mode) or leaf.st_nlink != 1:
        raise _PulseInputError
    return leaf


def _read_pulse_report(path: Path, limit: int) -> bytes:
    before = _check_report_path(path)
    try:
        fd = os.open(path, _PULSE_OPEN_FLAGS)
    except OSError as exc:
        raise _PulseInputError from exc
    with os.fdopen(fd, "rb") as handle:
        opened = os.fstat(handle.fileno())
        if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1
                or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)):
            raise _PulseInputError
        chunks = []
        remaining = limit + 1
        while remaining:
            chunk = handle.read(min(1024 * 1024, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        after = os.fstat(handle.fileno())
        name_after = _check_report_path(path)
        identity = lambda st: (st.st_dev, st.st_ino, st.st_size,
                               st.st_mtime_ns, st.st_nlink)
        if (identity(opened) != identity(after)
                or opened.st_ctime_ns != after.st_ctime_ns
                or identity(after) != identity(name_after)):
            raise _PulseInputError
    data = b"".join(chunks)
    if len(data) > limit:
        raise _PulseInputError
    return data


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise _PulseInputError
        result[key] = value
    return result


def _reject_json_constant(_value: str):
    raise _PulseInputError


def _count(value: object) -> int:
    if type(value) is not int or value < 0 or value > _PULSE_MAX_COUNT:
        raise _PulseInputError
    return value


_STAGE_NAME_MAX_CHARS = 2048
_STAGE_RESERVED_NAMES = frozenset({
    "untied", "before run tracking", "before_run_tracking", "other",
})


def _validate_stage_name(value: object) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise _PulseInputError
    if len(value) > _STAGE_NAME_MAX_CHARS:
        raise _PulseInputError
    if any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value):
        raise _PulseInputError
    if value.startswith("/") or "\\" in value or ":" in value:
        raise _PulseInputError
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts) or "/".join(parts) != value:
        raise _PulseInputError
    if value in _STAGE_RESERVED_NAMES:
        raise _PulseInputError
    return value


def _parse_utc_z(stamp: object) -> Tuple[str, _dt.datetime]:
    if not isinstance(stamp, str) or not stamp.endswith("Z"):
        raise _PulseInputError
    try:
        parsed = _dt.datetime.fromisoformat(stamp[:-1] + "+00:00")
    except ValueError as exc:
        raise _PulseInputError from exc
    if parsed.tzinfo is None:
        raise _PulseInputError
    utc = parsed.astimezone(_dt.timezone.utc)
    if utc.isoformat().replace("+00:00", "Z") != stamp:
        raise _PulseInputError
    return stamp, utc


def _utc_microseconds(dt: _dt.datetime) -> int:
    return int((dt - _dt.datetime(1970, 1, 1, tzinfo=_dt.timezone.utc))
               // _dt.timedelta(microseconds=1))


def _resolved_model(row: dict) -> Optional[str]:
    if row["effective_model"] is not None:
        return row["effective_model"]
    if row["model_provenance"] == "selected_context":
        return row["model"]
    return None


def _validate_usage_sums(entry: dict, group: list[dict], kind_names: set[str],
                         number_form: re.Pattern[str]) -> tuple[int, int, dict, dict]:
    events = _count(entry["events"])
    unknown = _count(entry["unknown_events"])
    if (events < 1 or unknown > events
            or events != sum(r["events"] for r in group)
            or unknown != sum(r["unknown_events"] for r in group)):
        raise _PulseInputError
    ekinds = entry["kinds"]
    if type(ekinds) is not dict or set(ekinds) != kind_names:
        raise _PulseInputError
    parsed_ekinds = {name: (None if ekinds[name] is None
                            else _count(ekinds[name]))
                     for name in kind_names}
    for name in kind_names:
        exp_kind = (None if any(r["kinds"][name] is None for r in group)
                    else sum(r["kinds"][name] for r in group))
        if parsed_ekinds[name] != exp_kind:
            raise _PulseInputError
    erefs = entry["reference_tokens"]
    if type(erefs) is not dict or set(erefs) != {*kind_names, "total"}:
        raise _PulseInputError
    for name in (*kind_names, "total"):
        amount = erefs[name]
        if amount is not None and (not isinstance(amount, str)
                                   or not number_form.fullmatch(amount)):
            raise _PulseInputError
        vals = [r["reference_tokens"][name] for r in group]
        exp_ref = (None if any(v is None for v in vals)
                   else _fraction_text(sum(
                       (Fraction(Decimal(v)) for v in vals), Fraction(0))))
        if amount != exp_ref:
            raise _PulseInputError
    return events, unknown, parsed_ekinds, erefs


def _parse_meter_aggregate(data: bytes) -> dict:
    """Validate one explicitly supplied, already-sanitized project aggregate."""
    if b"\0" in data:
        raise _PulseInputError
    try:
        value = json.loads(data.decode("utf-8-sig"),
                           object_pairs_hook=_unique_json_object,
                           parse_constant=_reject_json_constant)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError,
            ValueError, TypeError) as exc:
        raise _PulseInputError from exc
    schema = value.get("schema") if type(value) is dict else None
    if schema not in {
            "cairn-meter-project/1", "cairn-meter-project/2",
            "cairn-meter-project/3", "cairn-meter-project/4"}:
        raise _PulseInputError
    required = {"schema", "project_alias", "ratio_version", "aggregates", "wait", "coverage"}
    if schema == "cairn-meter-project/3":
        required = required | {"by_tier"}
    elif schema == "cairn-meter-project/4":
        required = required | {
            "by_tier", "by_plan_step", "by_plan",
            "untied", "before_run_tracking", "stage_skipped_lines",
        }
    if type(value) is not dict or set(value) != required:
        raise _PulseInputError
    ratio_version = value["ratio_version"]
    if ratio_version is None:
        if schema not in {"cairn-meter-project/3", "cairn-meter-project/4"}:
            raise _PulseInputError
    elif (not isinstance(ratio_version, str)
          or not RATIO_VERSION_FORM.fullmatch(ratio_version)):
        raise _PulseInputError
    if (not isinstance(value["project_alias"], str)
            or not _PULSE_LABEL.fullmatch(value["project_alias"])):
        raise _PulseInputError
    rows = value["aggregates"]
    row_fields = {"week", "day", "tool", "model", "model_provenance",
                  "effective_model", "events", "unknown_events", "kinds",
                  "reference_tokens"}
    if schema == "cairn-meter-project/4":
        row_fields = row_fields | {"plan", "step", "tie_status", "tier"}
    else:
        row_fields = row_fields | {"artifact"}
        if schema == "cairn-meter-project/3":
            row_fields = row_fields | {"tier"}
    if type(rows) is not list or len(rows) > _PULSE_MAX_METER_ROWS:
        raise _PulseInputError
    normalized = []
    seen = set()
    kind_names = {"fresh_input", "cache_read", "cache_write", "output"}
    number_form = re.compile(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
    model_tiers = {}
    for row in rows:
        if type(row) is not dict or set(row) != row_fields:
            raise _PulseInputError
        day, week = row["day"], row["week"]
        if day is None:
            if week is not None:
                raise _PulseInputError
        else:
            if not isinstance(day, str):
                raise _PulseInputError
            try:
                parsed_day = _dt.date.fromisoformat(day)
            except ValueError as exc:
                raise _PulseInputError from exc
            if parsed_day.isoformat() != day or week != (
                    f"{parsed_day.isocalendar().year}-W{parsed_day.isocalendar().week:02d}"):
                raise _PulseInputError
        if schema == "cairn-meter-project/4":
            tie_status = row["tie_status"]
            plan, step = row["plan"], row["step"]
            if tie_status not in {"tied", "untied", "before_run_tracking"}:
                raise _PulseInputError
            if tie_status == "tied":
                if plan is None or step is None or day is None:
                    raise _PulseInputError
                _validate_stage_name(plan)
                _validate_stage_name(step)
            elif plan is not None or step is not None:
                raise _PulseInputError
        else:
            artifact = row["artifact"]
            if artifact is not None:
                if (not isinstance(artifact, str) or not artifact or len(artifact) > 4096
                        or artifact.startswith("/") or "\\" in artifact
                        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in artifact)
                        or any(part in {"", ".", ".."} for part in artifact.split("/"))):
                    raise _PulseInputError
        if row["tool"] not in {"codex", "claude", "antigravity", None}:
            raise _PulseInputError
        for model_field in ("model", "effective_model"):
            model = row[model_field]
            if model is not None and (not isinstance(model, str)
                                      or not _PULSE_LABEL.fullmatch(model)):
                raise _PulseInputError
        if row["model_provenance"] not in {
                "usage_record", "selected_context", "unknown"}:
            raise _PulseInputError
        if schema in {"cairn-meter-project/3", "cairn-meter-project/4"}:
            row_tier = row["tier"]
            if (not isinstance(row_tier, str)
                    or not _PULSE_TIER_NAME.fullmatch(row_tier)
                    or row_tier == "unspecified"):
                raise _PulseInputError
            resolved_model = _resolved_model(row)
            if resolved_model is None:
                if row_tier != "unknown":
                    raise _PulseInputError
            else:
                expected_model_tier = model_tiers.setdefault(resolved_model, row_tier)
                if expected_model_tier != row_tier:
                    raise _PulseInputError
        events = _count(row["events"])
        unknown = _count(row["unknown_events"])
        if events < 1 or unknown > events:
            raise _PulseInputError
        kinds = row["kinds"]
        if type(kinds) is not dict or set(kinds) != kind_names:
            raise _PulseInputError
        parsed_kinds = {name: (None if kinds[name] is None
                               else _count(kinds[name]))
                        for name in kind_names}
        references = row["reference_tokens"]
        if type(references) is not dict or set(references) != {*kind_names, "total"}:
            raise _PulseInputError
        for amount in references.values():
            if amount is not None and (not isinstance(amount, str)
                    or not number_form.fullmatch(amount)):
                raise _PulseInputError
        if schema == "cairn-meter-project/4":
            identity = (week, day, row["plan"], row["step"], row["tie_status"],
                        row["tool"], row["model"], row["model_provenance"],
                        row["effective_model"])
        else:
            identity = (week, day, row["artifact"], row["tool"], row["model"],
                        row["model_provenance"], row["effective_model"])
        if identity in seen:
            raise _PulseInputError
        seen.add(identity)
        normalized.append({**row, "events": events, "unknown_events": unknown,
                           "kinds": parsed_kinds})
    if schema in {"cairn-meter-project/3", "cairn-meter-project/4"}:
        by_tier = value["by_tier"]
        if type(by_tier) is not list or len(by_tier) > _PULSE_MAX_TIERS + 1:
            raise _PulseInputError
        tier_groups = {}
        for row in normalized:
            tier_groups.setdefault(row["tier"], []).append(row)
        seen_tiers = []
        seen_tier_set = set()
        tier_fields = {"tier", "events", "unknown_events", "kinds", "reference_tokens"}
        normalized_by_tier = []
        for entry in by_tier:
            if type(entry) is not dict or set(entry) != tier_fields:
                raise _PulseInputError
            tier = entry["tier"]
            if (not isinstance(tier, str)
                    or not _PULSE_TIER_NAME.fullmatch(tier)
                    or tier == "unspecified"
                    or tier in seen_tier_set):
                raise _PulseInputError
            seen_tiers.append(tier)
            seen_tier_set.add(tier)
            group = tier_groups.get(tier)
            if not group:
                raise _PulseInputError
            events, unknown, parsed_ekinds, erefs = _validate_usage_sums(
                entry, group, kind_names, number_form)
            normalized_by_tier.append({
                "tier": tier, "events": events, "unknown_events": unknown,
                "kinds": parsed_ekinds, "reference_tokens": erefs,
            })
        if "unknown" in seen_tier_set and seen_tiers[-1] != "unknown":
            raise _PulseInputError
        if seen_tier_set != set(tier_groups):
            raise _PulseInputError
        value = {**value, "by_tier": normalized_by_tier}
    if schema == "cairn-meter-project/4":
        stage_skipped = _count(value["stage_skipped_lines"])
        tied_rows = [row for row in normalized if row["tie_status"] == "tied"]
        ps_groups = {}
        p_groups = {}
        for row in tied_rows:
            ps_key = (row["plan"], row["step"], _resolved_model(row), row["tier"])
            ps_groups.setdefault(ps_key, []).append(row)
            p_groups.setdefault(row["plan"], []).append(row)
        by_plan_step = value["by_plan_step"]
        if type(by_plan_step) is not list or len(by_plan_step) > 201:
            raise _PulseInputError
        ps_fields = {"plan", "step", "model", "tier", "events", "unknown_events",
                     "kinds", "reference_tokens", "first_at", "last_at"}
        normalized_ps = []
        seen_ps = set()
        covered_ps_rows = []
        previous_ps_sort = None
        prev_ps_last_dt = None
        for idx, entry in enumerate(by_plan_step):
            if type(entry) is not dict or set(entry) != ps_fields:
                raise _PulseInputError
            first_at, first_dt = _parse_utc_z(entry["first_at"])
            last_at, last_dt = _parse_utc_z(entry["last_at"])
            if first_dt > last_dt:
                raise _PulseInputError
            is_overflow = (idx == 200 and len(by_plan_step) == 201)
            if is_overflow:
                if (entry["plan"] != "other" or entry["step"] != "other"
                        or entry["model"] is not None or entry["tier"] != "unknown"
                        or prev_ps_last_dt is None or last_dt > prev_ps_last_dt):
                    raise _PulseInputError
                remainder_keys = set(ps_groups) - seen_ps
                if not remainder_keys:
                    raise _PulseInputError
                group = [row for key in remainder_keys for row in ps_groups[key]]
                seen_ps |= remainder_keys
            else:
                plan = _validate_stage_name(entry["plan"])
                step = _validate_stage_name(entry["step"])
                model = entry["model"]
                if model is not None and (not isinstance(model, str)
                                          or not _PULSE_LABEL.fullmatch(model)):
                    raise _PulseInputError
                tier = entry["tier"]
                if (not isinstance(tier, str)
                        or not _PULSE_TIER_NAME.fullmatch(tier)
                        or tier == "unspecified"):
                    raise _PulseInputError
                if model is None:
                    if tier != "unknown":
                        raise _PulseInputError
                elif model_tiers.get(model) != tier:
                    raise _PulseInputError
                ps_key = (plan, step, model, tier)
                if ps_key in seen_ps or ps_key not in ps_groups:
                    raise _PulseInputError
                seen_ps.add(ps_key)
                group = ps_groups[ps_key]
                covered_ps_rows.extend(group)
                sort_key = (-_utc_microseconds(last_dt), plan, step, model or "", tier)
                if previous_ps_sort is not None and sort_key <= previous_ps_sort:
                    raise _PulseInputError
                previous_ps_sort = sort_key
                prev_ps_last_dt = last_dt
            group_days = [r["day"] for r in group if r["day"] is not None]
            if group_days and (
                    first_dt.date().isoformat() != min(group_days)
                    or last_dt.date().isoformat() != max(group_days)):
                raise _PulseInputError
            events, unknown, parsed_ekinds, erefs = _validate_usage_sums(
                entry, group, kind_names, number_form)
            normalized_ps.append({
                "plan": entry["plan"], "step": entry["step"],
                "model": entry["model"], "tier": entry["tier"],
                "events": events, "unknown_events": unknown,
                "kinds": parsed_ekinds, "reference_tokens": erefs,
                "first_at": first_at, "last_at": last_at,
            })
        if seen_ps != set(ps_groups):
            raise _PulseInputError

        by_plan = value["by_plan"]
        if type(by_plan) is not list or len(by_plan) > len(tied_rows):
            raise _PulseInputError
        p_fields = {"plan", "events", "unknown_events", "kinds",
                    "reference_tokens", "first_at", "last_at"}
        normalized_plans = []
        seen_plans = set()
        previous_plan_sort = None
        for entry in by_plan:
            if type(entry) is not dict or set(entry) != p_fields:
                raise _PulseInputError
            plan = _validate_stage_name(entry["plan"])
            if plan in seen_plans or plan not in p_groups:
                raise _PulseInputError
            seen_plans.add(plan)
            first_at, first_dt = _parse_utc_z(entry["first_at"])
            last_at, last_dt = _parse_utc_z(entry["last_at"])
            if first_dt > last_dt:
                raise _PulseInputError
            sort_key = (-_utc_microseconds(last_dt), plan)
            if previous_plan_sort is not None and sort_key <= previous_plan_sort:
                raise _PulseInputError
            previous_plan_sort = sort_key
            group = p_groups[plan]
            group_days = [r["day"] for r in group if r["day"] is not None]
            if group_days and (
                    first_dt.date().isoformat() != min(group_days)
                    or last_dt.date().isoformat() != max(group_days)):
                raise _PulseInputError
            events, unknown, parsed_ekinds, erefs = _validate_usage_sums(
                entry, group, kind_names, number_form)
            normalized_plans.append({
                "plan": plan, "events": events, "unknown_events": unknown,
                "kinds": parsed_ekinds, "reference_tokens": erefs,
                "first_at": first_at, "last_at": last_at,
            })
        if seen_plans != set(p_groups):
            raise _PulseInputError

        rollup_fields = {"events", "unknown_events", "kinds", "reference_tokens"}
        rollups = {}
        for key_name, target_status in (("untied", "untied"),
                                        ("before_run_tracking", "before_run_tracking")):
            group = [row for row in normalized if row["tie_status"] == target_status]
            raw_bucket = value[key_name]
            if not group:
                if raw_bucket is not None:
                    raise _PulseInputError
                rollups[key_name] = None
            else:
                if type(raw_bucket) is not dict or set(raw_bucket) != rollup_fields:
                    raise _PulseInputError
                events, unknown, parsed_ekinds, erefs = _validate_usage_sums(
                    raw_bucket, group, kind_names, number_form)
                rollups[key_name] = {
                    "events": events, "unknown_events": unknown,
                    "kinds": parsed_ekinds, "reference_tokens": erefs,
                }
        value = {
            **value,
            "by_plan_step": normalized_ps,
            "by_plan": normalized_plans,
            "untied": rollups["untied"],
            "before_run_tracking": rollups["before_run_tracking"],
            "stage_skipped_lines": stage_skipped,
        }
    wait = value["wait"]
    if value["schema"] == "cairn-meter-project/1":
        if (type(wait) is not dict or set(wait) != {"seconds", "coverage"}
                or wait["seconds"] is not None or wait["coverage"] != "unknown"):
            raise _PulseInputError
    else:
        wait_breakdown_key = ("by_plan_step" if value["schema"] == "cairn-meter-project/4"
                              else "by_artifact")
        if (type(wait) is not dict
                or set(wait) != {"coverage", "observed", "by_day", wait_breakdown_key}
                or wait["coverage"] != "unknown"
                or type(wait["by_day"]) is not list
                or type(wait[wait_breakdown_key]) is not list):
            raise _PulseInputError

        def triple(item, fields):
            if type(item) is not dict or set(item) != fields:
                raise _PulseInputError
            executions = _count(item["executions"])
            execution_ms = _count(item["execution_ms"])
            wall_ms = _count(item["wall_wait_ms"])
            if execution_ms < wall_ms or (executions == 0 and execution_ms == 0):
                raise _PulseInputError
            return executions, execution_ms, wall_ms

        observed_fields = {"executions", "execution_ms", "wall_wait_ms"}
        observed = wait["observed"]
        if observed is not None:
            observed_values = triple(observed, observed_fields)
            if observed_values[0] == 0:
                raise _PulseInputError
        day_totals = {}
        day_seen = set()
        previous_day = None
        for item in wait["by_day"]:
            if type(item) is not dict or set(item) != {"day", *observed_fields}:
                raise _PulseInputError
            day = item["day"]
            if not isinstance(day, str):
                raise _PulseInputError
            try:
                parsed_day = _dt.date.fromisoformat(day)
            except ValueError as exc:
                raise _PulseInputError from exc
            if parsed_day.isoformat() != day or day in day_seen or (
                    previous_day is not None and day <= previous_day):
                raise _PulseInputError
            day_seen.add(day)
            previous_day = day
            values = triple({name: item[name] for name in observed_fields}, observed_fields)
            day_totals[day] = values
        breakdown_seen = set()
        previous_breakdown = None
        breakdown_totals = {}
        expected_item_fields = (
            {"day", "plan", "step", *observed_fields}
            if wait_breakdown_key == "by_plan_step"
            else {"day", "artifact", *observed_fields}
        )
        for item in wait[wait_breakdown_key]:
            if type(item) is not dict or set(item) != expected_item_fields:
                raise _PulseInputError
            day = item["day"]
            if day not in day_seen:
                raise _PulseInputError
            if wait_breakdown_key == "by_plan_step":
                plan = _validate_stage_name(item["plan"])
                step = _validate_stage_name(item["step"])
                identity = (day, plan, step)
            else:
                artifact = item["artifact"]
                if not isinstance(artifact, str):
                    raise _PulseInputError
                if (not artifact or len(artifact) > 4096 or artifact.startswith("/")
                        or "\\" in artifact
                        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in artifact)
                        or any(part in {"", ".", ".."} for part in artifact.split("/"))):
                    raise _PulseInputError
                identity = (day, artifact)
            if identity in breakdown_seen or (previous_breakdown is not None
                    and identity <= previous_breakdown):
                raise _PulseInputError
            breakdown_seen.add(identity)
            previous_breakdown = identity
            breakdown_totals[identity] = triple(
                {name: item[name] for name in observed_fields}, observed_fields)
        if observed is None:
            if day_seen or breakdown_seen:
                raise _PulseInputError
        else:
            summed = tuple(sum(values[index] for values in day_totals.values())
                           for index in range(3))
            if summed != observed_values:
                raise _PulseInputError
            for key_id, values in breakdown_totals.items():
                day = key_id[0]
                if any(values[index] > day_totals[day][index] for index in range(3)):
                    raise _PulseInputError
            if wait_breakdown_key == "by_plan_step":
                per_day_sums = {}
                for (day, _plan, _step), values in breakdown_totals.items():
                    prev = per_day_sums.get(day, (0, 0))
                    per_day_sums[day] = (prev[0] + values[0], prev[1] + values[1])
                for day, (sum_exec, sum_exec_ms) in per_day_sums.items():
                    if sum_exec > day_totals[day][0] or sum_exec_ms > day_totals[day][1]:
                        raise _PulseInputError
        # Keep validating older Meter exports before dropping their retired
        # provider timing. Both JSON and text use this normalized report.
        wait = {"coverage": "unknown", "observed": None, "by_day": [],
                wait_breakdown_key: []}
    coverage = value["coverage"]
    if (type(coverage) is not dict or set(coverage) != {"global", "reasons"}
            or coverage["global"] != "unknown"
            or type(coverage["reasons"]) is not list
            or coverage["reasons"] != sorted(set(coverage["reasons"]))
            or any(not isinstance(item, str) or not _PULSE_LABEL.fullmatch(item)
                   for item in coverage["reasons"])):
        raise _PulseInputError
    reasons = value["coverage"]["reasons"]
    incomplete_reasons = sorted(reason for reason in reasons
                                if reason not in _PULSE_BENIGN_REASONS)
    return {**value, "aggregates": normalized, "wait": wait,
            "incomplete_reasons": incomplete_reasons}


def register_arguments(parser: argparse.ArgumentParser, *, include_switch=False,
                       include_json=True):
    if include_switch:
        parser.add_argument("--pulse", action="store_true",
                            help="Report the project usage aggregate.")
    parser.add_argument("--meter-aggregate", metavar="PATH",
                        help="Read one explicit sanitized project meter aggregate JSON.")
    if include_json:
        parser.add_argument("--json", action="store_true",
                            help="Print the cairn-pulse/1 record.")
    return parser


def _read_inputs_error(message):
    raise _PulseInputError(message) from None


def read_inputs(options, meter_aggregate_bytes=None):
    """Read and validate only the explicit, bounded project usage aggregate.

    Promises:
    - Reads only the aggregate the caller supplied, within the shared byte limit.
    - Turns an unreadable, linked, oversized or malformed input into an
      incomplete pulse input; never fills a failed read with an empty result.
    """
    if options.meter_aggregate is not None and meter_aggregate_bytes is not None:
        _read_inputs_error("meter aggregate path and bytes cannot both be used")
    if meter_aggregate_bytes is not None and not isinstance(meter_aggregate_bytes, bytes):
        _read_inputs_error("meter aggregate is unreadable or invalid")

    meter_usage = None
    if meter_aggregate_bytes is not None:
        if len(meter_aggregate_bytes) > _PULSE_MAX_TOTAL_BYTES:
            _read_inputs_error("meter aggregate is unreadable or invalid")
        try:
            meter_usage = _parse_meter_aggregate(meter_aggregate_bytes)
        except (OverflowError, ValueError, TypeError):
            _read_inputs_error("meter aggregate is unreadable or invalid")
    elif options.meter_aggregate is not None:
        try:
            data = _read_pulse_report(Path(options.meter_aggregate), _PULSE_MAX_TOTAL_BYTES)
            meter_usage = _parse_meter_aggregate(data)
        except (OSError, _PulseInputError, OverflowError, ValueError):
            _read_inputs_error("meter aggregate is unreadable or invalid")

    return {"project_usage": meter_usage}


def build_pulse(options, inputs):
    """Build the public cairn-pulse/1 record from the validated aggregate.

    Promises:
    - Preserves the aggregate's incomplete and unknown-usage states in the
      public record.
    """
    meter_usage = inputs["project_usage"]
    usage = {name: "UNKNOWN" for name in ("claude", "codex", "antigravity")}
    if meter_usage is not None:
        for name in usage:
            if any(row["tool"] == name for row in meter_usage["aggregates"]):
                usage[name] = "PARTIAL"
    return {
        "schema": "cairn-pulse/1", "project_usage": meter_usage,
        "coverage": {
            "usage": usage,
            "private_collection_join": (
                "explicit_project_aggregate" if meter_usage is not None
                else "not_performed"),
        },
    }


def render_text(pulse):
    """Render the human-readable pulse from a validated record.

    Promises:
    - Renders the validated record's counts and known/unknown states without
      adding private collection evidence.
    """
    lines = ["gauge: project usage pulse (cairn-pulse/1)"]
    meter_usage = pulse["project_usage"]
    if meter_usage is not None:
        if meter_usage["incomplete_reasons"]:
            labels = ", ".join(meter_usage["incomplete_reasons"])
            lines.append("gauge: supplied project usage alias="
                         + meter_usage["project_alias"]
                         + f" aggregates={len(meter_usage['aggregates'])}; "
                         + f"INCOMPLETE ({labels}); coverage=unknown")
        else:
            lines.append("gauge: supplied project usage alias="
                         + meter_usage["project_alias"]
                         + f" aggregates={len(meter_usage['aggregates'])}; coverage=unknown")
        for row in meter_usage["aggregates"]:
            kind_values = " ".join(
                f"{name}={row['kinds'][name] if row['kinds'][name] is not None else 'unknown'}"
                for name in ("fresh_input", "cache_read", "cache_write", "output"))
            model_part = f"model={row['model'] or 'unknown'} "
            if "tier" in row:
                model_part += f"tier={row['tier']} "
            if meter_usage["schema"] == "cairn-meter-project/4":
                scope_part = (
                    f"plan={row['plan'] or 'none'} "
                    f"step={row['step'] or 'none'} "
                    f"tie={row['tie_status']} "
                )
            else:
                scope_part = f"artifact={row['artifact'] or 'project'} "
            lines.append("gauge: usage "
                         + f"week={row['week'] or 'unknown'} "
                         + f"day={row['day'] or 'unknown'} "
                         + scope_part
                         + f"tool={row['tool'] or 'unknown'} "
                         + model_part
                         + f"events={row['events']} unknown-events={row['unknown_events']} "
                         + kind_values
                         + " weighted="
                         + (str(row['reference_tokens']['total'])
                            if row['reference_tokens']['total'] is not None
                            else 'unknown'))
        for entry in meter_usage.get("by_tier", ()):
            kind_values = " ".join(
                f"{name}={entry['kinds'][name] if entry['kinds'][name] is not None else 'unknown'}"
                for name in ("fresh_input", "cache_read", "cache_write", "output"))
            lines.append("gauge: usage by tier "
                         + f"tier={entry['tier']} "
                         + f"events={entry['events']} unknown-events={entry['unknown_events']} "
                         + kind_values
                         + " weighted="
                         + (str(entry['reference_tokens']['total'])
                            if entry['reference_tokens']['total'] is not None
                            else 'unknown'))
        for entry in meter_usage.get("by_plan_step", ()):
            kind_values = " ".join(
                f"{name}={entry['kinds'][name] if entry['kinds'][name] is not None else 'unknown'}"
                for name in ("fresh_input", "cache_read", "cache_write", "output"))
            lines.append("gauge: usage by plan_step "
                         + f"plan={entry['plan']} step={entry['step']} "
                         + f"model={entry['model'] or 'unknown'} tier={entry['tier']} "
                         + f"events={entry['events']} unknown-events={entry['unknown_events']} "
                         + kind_values
                         + " weighted="
                         + (str(entry['reference_tokens']['total'])
                            if entry['reference_tokens']['total'] is not None
                            else 'unknown')
                         + f" first={entry['first_at']} last={entry['last_at']}")
        for entry in meter_usage.get("by_plan", ()):
            kind_values = " ".join(
                f"{name}={entry['kinds'][name] if entry['kinds'][name] is not None else 'unknown'}"
                for name in ("fresh_input", "cache_read", "cache_write", "output"))
            lines.append("gauge: usage by plan "
                         + f"plan={entry['plan']} "
                         + f"events={entry['events']} unknown-events={entry['unknown_events']} "
                         + kind_values
                         + " weighted="
                         + (str(entry['reference_tokens']['total'])
                            if entry['reference_tokens']['total'] is not None
                            else 'unknown')
                         + f" first={entry['first_at']} last={entry['last_at']}")
        if meter_usage.get("untied") is not None:
            entry = meter_usage["untied"]
            kind_values = " ".join(
                f"{name}={entry['kinds'][name] if entry['kinds'][name] is not None else 'unknown'}"
                for name in ("fresh_input", "cache_read", "cache_write", "output"))
            lines.append("gauge: usage untied "
                         + f"events={entry['events']} unknown-events={entry['unknown_events']} "
                         + kind_values
                         + " weighted="
                         + (str(entry['reference_tokens']['total'])
                            if entry['reference_tokens']['total'] is not None
                            else 'unknown'))
        if meter_usage.get("before_run_tracking") is not None:
            entry = meter_usage["before_run_tracking"]
            kind_values = " ".join(
                f"{name}={entry['kinds'][name] if entry['kinds'][name] is not None else 'unknown'}"
                for name in ("fresh_input", "cache_read", "cache_write", "output"))
            lines.append("gauge: usage before_run_tracking "
                         + f"events={entry['events']} unknown-events={entry['unknown_events']} "
                         + kind_values
                         + " weighted="
                         + (str(entry['reference_tokens']['total'])
                            if entry['reference_tokens']['total'] is not None
                            else 'unknown'))
        if meter_usage.get("stage_skipped_lines"):
            lines.append(
                f"gauge: stage skipped-lines={meter_usage['stage_skipped_lines']}"
            )
        if "retained_recovery_partial" in meter_usage.get("incomplete_reasons", ()):
            lines.append("gauge: recent attribution recovery is partial")
        lines.append("gauge: test waits observed=unknown; coverage=unknown")
    lines.append("gauge: usage " + ", ".join(
        f"{name.title()}={pulse['coverage']['usage'][name].lower()}"
        for name in ("claude", "codex", "antigravity"))
        + "; private collection join="
        + ("explicit project aggregate" if meter_usage is not None
           else "not performed"))
    return "\n".join(lines) + "\n"


def run_pulse(args: argparse.Namespace, parser: argparse.ArgumentParser,
             meter_aggregate_bytes=None) -> int:
    """Promises:
    - Rejects incompatible snapshot and root options, then prints the bounded
      validated pulse as JSON or human-readable text.
    - Returns exit 2 with an incomplete diagnostic when supplied inputs cannot
      be read or validated; it does not perform a private collection join.
    - Accepts valid older Meter exports and reports their provider timing
      as unknown.
    """
    if getattr(args, "snapshot", False):
        parser.error("--pulse cannot be combined with --snapshot")
    if getattr(args, "root", None) is not None:
        parser.error("--root is not available with --pulse")
    try:
        inputs = read_inputs(args, meter_aggregate_bytes=meter_aggregate_bytes)
        pulse = build_pulse(args, inputs)
    except _PulseInputError as exc:
        print(f"gauge: pulse incomplete: {exc.message}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(pulse, sort_keys=True, allow_nan=False))
    else:
        sys.stdout.write(render_text(pulse))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """Promises:
    - Exposes the bounded public pulse command and delegates its result to
      ``run_pulse``.
    """
    parser = argparse.ArgumentParser(
        prog="pulse", description="Build a bounded public Cairn pulse.")
    register_arguments(parser)
    args = parser.parse_args(argv)
    return run_pulse(args, parser)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

