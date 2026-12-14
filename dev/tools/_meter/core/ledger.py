# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Store and reconcile the bounded usage ledger."""

from __future__ import annotations

import json
import os
import time
from datetime import timezone
from pathlib import Path

from ..providers import copied_history, unattributed_reason
from .aggregation import (
    aggregate_events,
    aggregate_sort_key,
    fold_events,
    merge_rows,
)
from .config import (
    LEDGER_LOCK_NAME,
    LEDGER_NAME,
    LOCK_TAKEOVER_SECONDS,
    MAX_AGENT_SUMMARIES,
    MAX_AGENT_TRANSCRIPTS,
    MAX_COUNTER,
    MAX_LEDGER_BYTES,
    MAX_RETAINED_EVENTS,
    READER_VERSION,
    Unavailable,
    cache_read_marker,
    checked_counter,
    session_kernel,
    now_utc,
    reject_constant,
    unique_object,
)
from .facts import merge_usage
from .stages import (
    build_stage_index,
    merge_delegation,
    merge_stage_history,
    parse_utc_instant,
    scope_conflicts,
    utc_stamp,
    assign_reply,
)
from .validation import (
    LEDGER_SCHEMA,
    empty_agent_runs,
    load_ledger,
    validate_event,
)


def meter_area(home):
    """Promises:
    - Return the local Meter directory, creating it with owner-only permissions if absent.
    """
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


def take_lock(area):
    """Promises:
    - Refuse a live local holder and reclaim a dead or foreign holder only after
      the takeover interval. Report a busy or unavailable ledger on failure.
    """
    kernel = session_kernel()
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


def beat():
    """Promises:
    - Renew the active ledger lease after a minute, tolerating a failed heartbeat.
    """
    lock = _LEASE["lock"]
    if lock is not None and time.monotonic() - _LEASE["beat"] >= _LEASE_BEAT_SECONDS:
        _LEASE["beat"] = time.monotonic()
        try:
            lock.heartbeat()
        except OSError:
            pass


def release_lock(lock):
    """Promises:
    - Release the held lease through Session's ownership check.
    """
    _LEASE["lock"] = None
    lock.release()


def atomic_replace_ledger(area, candidate):
    """Promises:
    - Validate and atomically replace the bounded ledger with owner-only permissions.
    """
    data = (json.dumps(candidate, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")
    if len(data) > MAX_LEDGER_BYTES:
        raise Unavailable("ledger_budget_exceeded")
    if load_ledger(data) != candidate:
        raise Unavailable("ledger_invalid")
    kernel = session_kernel()
    try:
        kernel.write_replacing(Path(area) / LEDGER_NAME, data, mode=0o600, sync=True)
    except (OSError, ValueError, TypeError, kernel.LifecycleError):
        raise Unavailable("ledger_write_failed") from None
    return "written"


_SET_ASIDE_LEDGER_SCHEMAS = ("cairn-meter-ledger/6", "cairn-meter-ledger/7",
                             "cairn-meter-ledger/8")


def set_aside_old_ledger(area, ledger_path, raw, now):
    """Promises:
    - With the ledger locked, set schemas 6 through 8 aside with owner-only access.
      Return None after a rename and preserve other input for validation.
    """
    if raw is None:
        return None
    try:
        ledger = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                            parse_constant=reject_constant)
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


def _copy_event(event):
    return {name: (value.copy() if isinstance(value, (dict, list)) else value)
            for name, value in event.items()}


def _merge_retained_event(prior, incoming):
    """Merge full rescans; conflict evidence is sticky and never selects a winner."""
    prior["source_aliases"] = sorted(set(prior["source_aliases"])
                                     | set(incoming["source_aliases"]))
    reasons = set(prior["reasons"]) | set(incoming["reasons"])
    merge_usage(prior, incoming, reasons, retain_conflict=True)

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
    if lineage_conflict or run_conflict or scope_conflicts(prior, incoming):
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
        merge_delegation(prior, incoming, reasons)
    prior["reasons"] = sorted(reasons)


def _merge_events(retained, incoming):
    by_key = {event["event_key"]: _copy_event(event) for event in retained}
    for event in incoming:
        validate_event(event, check_conflict=False)
        prior = by_key.get(event["event_key"])
        if prior is None:
            by_key[event["event_key"]] = _copy_event(event)
        else:
            _merge_retained_event(prior, event)
    return [by_key[key] for key in sorted(by_key)]


def _drop_folded_lineages(lineages, events):
    """Drop a verified lineage when no retained usage cites it."""
    held = {event["event_key"] for event in events}
    cited = {event["lineage_key"] for event in events}
    return [lineage for lineage in lineages
            if lineage["state"] != "verified" or lineage["lineage_key"] in cited
            or any(key in held for proof in lineage["proofs"]
                   for key in proof["child_event_keys"])]


def current_report_project(config, current_directory):
    """Promises:
    - Return the single configured project at the current directory, if present.
    """
    try:
        current = os.path.normcase(os.path.abspath(os.fspath(current_directory)))
    except (OSError, TypeError, ValueError):
        return None
    matches = [project for project in config["projects"]
               if os.path.normcase(os.path.abspath(project["path"])) == current]
    return matches[0] if len(matches) == 1 else None


def new_ledger(prior, config, incoming_events, cursors, incoming_stages,
                project_remotes, capture_status, scan_reasons, verified_forks,
                fork_conflicts, starts=None, now=None, agent_runs=None,
                models=None, stage_skipped_lines=None, models_status=None):
    """Promises:
    - Combine retained and incoming usage, preserve conflicts and fold eligible replies.
    """
    starts = prior["starts"] if starts is None else starts
    now = now_utc() if now is None else now
    if agent_runs is None:
        incoming_runs = empty_agent_runs()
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
    daily = merge_rows(daily, models)
    stages = merge_stage_history(
        prior["stages"], incoming_stages, valid_aliases, changed_aliases,
    )
    skipped_lines = {}
    if stage_skipped_lines is not None:
        skipped_lines = {
            alias: checked_counter(stage_skipped_lines[alias])
            for alias in sorted(stage_skipped_lines)
            if alias in valid_aliases
        }
    # Saved proofs identify the format even when their source is no longer enabled.
    histories = {}
    for row in prior["lineages"]:
        histories.setdefault(copied_history(row["proofs"][0]), ([], []))[0].append(row)
    for proof in verified_forks:
        histories.setdefault(copied_history(proof), ([], []))[1].append(proof)
    lineages = [row for handler, (saved, fresh) in histories.items()
                for row in handler.merge_lineage_history(saved, fresh, fork_conflicts)]
    lineages.sort(key=lambda row: row["lineage_key"])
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
    events, daily, fold_horizon = fold_events(
        events, daily, config, prior["fold_horizon"], now, "catching_up" in scan_reasons,
        models=models, stages=stages)
    if len(events) > MAX_RETAINED_EVENTS:
        raise Unavailable("source_budget_exceeded")
    lineages = _drop_folded_lineages(lineages, events)
    retained, _, _ = aggregate_events(events, config, models, stages)
    aggregates = sorted([*retained, *daily], key=aggregate_sort_key)
    reasons = set(scan_reasons)
    states = set((models_status or {}).values())
    if "absent" in states or not config["projects"]:
        reasons.add("models_config_missing")
    if "refused" in states:
        reasons.add("models_config_refused")
    if runs["summaries"] or runs["unclassified"] > 0:
        reasons.add("agent_runs_incomplete")
    for tool in {row["tool"] for row in aggregates if row["project_alias"] is None}:
        reason = unattributed_reason(tool)
        if reason is not None:
            reasons.add(reason)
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
    stage_index = build_stage_index(stages, prior["events"])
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
        instant = parse_utc_instant(utc_stamp(observed)) if observed is not None else None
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


def fill_unknown_cache_reads(prior, repair):
    """Promises:
    - Fill only unknown retained cache-read counts on an exact transcript match.
    """
    field = repair["field"]
    if field is None:
        return prior
    aliases = repair["aliases"]
    marker = cache_read_marker(field)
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


def gather_agent_runs(gathered, batch):
    """Promises:
    - Collect transcript and summary identities and cap the unclassified count.
    """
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


def read_ledger_bytes(ledger_path):
    """Read the saved usage ledger.

    Promises:
    - Apply the ledger byte limit and Session's existing link policy.
      Propagate file errors so each caller can handle an absent ledger.
    """
    return session_kernel().read_regular_bytes(
        ledger_path, MAX_LEDGER_BYTES, root=ledger_path.parent, follow_links=True)
