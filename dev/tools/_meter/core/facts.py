# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate batches, assemble normalized facts and deduplicate replies."""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from itertools import chain
from pathlib import Path

from .config import (
    MAX_LINE,
    MAX_NORMALIZED_EVENTS,
    READER_VERSION,
    Unavailable,
    checked_counter,
    identity_digest,
    reject_constant,
    unique_object,
    validate_config_bytes,
)
from .linereader import ApprovedLineStream
from .pricing import unknown_kinds
from .stages import merge_delegation
from .validation import LEDGER_EVENT_FIELDS, empty_agent_runs


def reconcile_checkpoints(checkpoints, *, baseline):
    """Calculate one counter's deltas after a separately established baseline.

    Promises:
    - Return the ordered deltas, their sum and the last checkpoint when
      every counter is valid and the sequence never decreases.
    - Return None for an empty, invalid or decreasing sequence.
    """
    if not isinstance(checkpoints, (list, tuple)) or not checkpoints:
        return None
    try:
        previous = checked_counter(baseline)
        deltas = []
        for checkpoint in checkpoints:
            current = checked_counter(checkpoint)
            if current < previous:
                return None
            deltas.append(current - previous)
            previous = current
    except ValueError:
        return None
    return {"deltas": deltas, "total": sum(deltas), "last_checkpoint": previous}


def short_session_digest(raw_id):
    """Promises:
    - Match the intent session digest for a nonblank string.
    - Return None for a blank or non-string session ID.
    """
    if not isinstance(raw_id, str) or not raw_id.strip():
        return None
    return hashlib.sha256(raw_id.strip().encode("utf-8")).hexdigest()[:8]


def event_record(*, tool, event_key, aliases, thread, session=None, turn=None,
                  root=None, timestamp=None, time_known=False, kinds=None,
                  project_alias=None, project_state="unknown", ownership="unknown",
                  model=None, model_provenance="unknown", effective_model=None,
                  cache_write_ttl=None, session_digest=None, reasons=(),
                  run_key=None, run_kind="unknown", run_scope=None):
    """Promises:
    - Build one ledger-shaped event with hashed source identities.
    - Treat run evidence with a conflicting or missing binding as unknown.
    """
    reason_set = set(reasons)
    if ("conflicting_binding" in reason_set or run_key is None
            or run_kind not in {"session", "subagent"}):
        resolved_run_key = None
        resolved_run_kind = "unknown"
    else:
        resolved_run_key = run_key
        resolved_run_kind = run_kind
    return {
        "event_key": event_key,
        "source_aliases": sorted(set(aliases)),
        "thread_key": identity_digest(tool, thread) if thread else None,
        "session_digest": session_digest,
        "session_key": identity_digest(tool, session) if session else None,
        "turn_key": identity_digest(tool, thread, turn) if thread and turn else None,
        "root_turn_key": identity_digest(tool, session, root) if session and root else None,
        "run_key": resolved_run_key,
        "run_kind": resolved_run_kind,
        "run_scope": run_scope if resolved_run_key is not None else None,
        "delegation": None,
        "observed_at": timestamp,
        "time_coverage": "known" if time_known else "unknown",
        "kinds": dict(kinds) if kinds is not None else unknown_kinds(),
        "cache_write_ttl": (dict(cache_write_ttl) if cache_write_ttl is not None
                            else {"five_minute": None, "one_hour": None}),
        "project_alias": project_alias,
        "project_association": project_state,
        "ownership": ownership,
        "model": model,
        "model_provenance": model_provenance,
        "effective_model": effective_model,
        "account": None,
        "lineage_key": None,
        "reasons": sorted(reason_set),
    }


def merge_event_batches(batches):
    """Promises:
    - Combine normalized batches by event key, rejecting rows outside the ledger format.
    """
    merged = {}
    for batch in batches:
        for event in batch.get("events", ()):
            if not isinstance(event, dict) or set(event) != LEDGER_EVENT_FIELDS:
                raise ValueError("unsupported normalized event")
            key = event["event_key"]
            if key not in merged:
                merged[key] = {name: (value.copy() if isinstance(value, (dict, list)) else value)
                               for name, value in event.items()}
            else:
                _merge_normalized_event(merged[key], event)
    return list(merged.values())


def usage_values(record):
    """Return every value stored under a `usage` key inside the record.

    Promises:
    - Find usage fields in nested objects and arrays without recursion.
    """
    found = []
    pending = [record]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            if "usage" in item:
                found.append(item["usage"])
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return found


def merge_usage(prior, incoming, reasons, *, retain_conflict=False):
    """Promises:
    - Clear counts and cache lifetimes when two copies report different usage.
    - Keep usage unknown on a retained conflict when requested.
    """
    differs = (prior["kinds"] != incoming["kinds"]
               or prior["cache_write_ttl"] != incoming["cache_write_ttl"])
    if differs or (retain_conflict and "conflicting_usage" in reasons):
        _clear_usage(prior)
    if differs:
        reasons.add("conflicting_usage")


def _clear_usage(event):
    event["kinds"] = unknown_kinds()
    event["cache_write_ttl"] = {"five_minute": None, "one_hour": None}


def clear_binding(event, *, clear_thread=False):
    """Promises:
    - Clear the event's project, model and run binding and record the conflict.
    - Preserve the reply's thread key unless its identity is also disputed.
    """
    if clear_thread:
        event["thread_key"] = None
    event.update(session_key=None, session_digest=None, turn_key=None,
                 root_turn_key=None, run_key=None, run_scope=None, delegation=None,
                 run_kind="unknown", project_alias=None, project_association="unknown",
                 ownership="unknown", model=None, model_provenance="unknown",
                 effective_model=None)
    event["reasons"] = sorted(set(event["reasons"]) | {"conflicting_binding"})


_BINDING_FIELDS = ("thread_key", "session_digest", "session_key", "turn_key", "root_turn_key",
                   "run_key", "run_kind", "run_scope", "project_alias", "project_association",
                   "ownership", "model", "model_provenance", "effective_model")
_SOURCE_BINDING_FIELDS = tuple(field for field in _BINDING_FIELDS if field != "run_scope")


def _merge_normalized_event(existing, incoming):
    """Merge copied responses without choosing between conflicts."""
    existing["source_aliases"] = sorted(set(existing["source_aliases"])
                                        | set(incoming["source_aliases"]))
    reasons = set(existing["reasons"]) | set(incoming["reasons"])
    merge_usage(existing, incoming, reasons)
    if any(existing[field] != incoming[field] for field in _BINDING_FIELDS):
        clear_binding(existing, clear_thread=True)
        reasons.add("conflicting_binding")
    elif existing["lineage_key"] is None:
        existing["lineage_key"] = incoming["lineage_key"]
    elif (incoming["lineage_key"] is not None
          and existing["lineage_key"] != incoming["lineage_key"]):
        existing.update(run_key=None, run_scope=None, delegation=None, run_kind="unknown")
        reasons.add("conflicting_binding")
    if existing["observed_at"] != incoming["observed_at"]:
        existing["observed_at"] = None
        existing["time_coverage"] = "unknown"
        reasons.add("ambiguous_time")
    if "conflicting_binding" not in reasons:
        merge_delegation(existing, incoming, reasons)
    existing["reasons"] = sorted(reasons)


def _dedupe_candidates(candidates, *, earliest_duplicate_time):
    merged, signatures, last_lines = {}, {}, {}
    for event, ordinal in candidates:
        key = event["event_key"]
        last_lines[key] = max(last_lines.get(key, 0), ordinal)
        usage = (tuple(event["kinds"].items()), tuple(event["cache_write_ttl"].items()))
        # The per-file binding comparison excludes run_scope. The common
        # merge still compares it along with the other binding fields.
        binding = tuple(event[field] for field in _SOURCE_BINDING_FIELDS)
        if key not in merged:
            merged[key] = event
            signatures[key] = (usage, binding)
            continue
        previous = merged[key]
        prior_usage, prior_binding = signatures[key]
        earlier = None
        if earliest_duplicate_time:
            first, second = previous["observed_at"], event["observed_at"]
            if first is not None and second is not None and first != second:
                earlier = min(first, second, key=lambda text: datetime.fromisoformat(
                    text.replace("Z", "+00:00")))
        _merge_normalized_event(previous, event)
        if earlier is not None:
            previous["observed_at"] = earlier
            previous["time_coverage"] = "known"
            previous["reasons"] = sorted(set(previous["reasons"]) - {"ambiguous_time"})
        if prior_usage != usage:
            _clear_usage(previous)
            previous["reasons"] = sorted(set(previous["reasons"]) | {"conflicting_usage"})
        if prior_binding != binding:
            clear_binding(previous)
    return list(merged.values()), last_lines


@dataclass
class SourceBatch:
    """Promises:
    - Share the approved project/source labels and provisional facts for one read.
    """
    aliases: tuple = ()
    projects: tuple = ()
    workdir_maps: tuple = ()
    approved: bool = False
    relative: str | None = None
    conversation: str | None = None
    attribution: dict | None = None
    cache_read_field: str | None = None
    issues: set = field(default_factory=set)
    candidates: list = field(default_factory=list)


class FactReader:
    """Promises:
    - Decode parsed records using only the batch's approved source context.
    - Keep raw provider data inside the reader and report normalized facts.
    """

    resume_types = ()
    earliest_duplicate_time = False

    def __init__(self, batch):
        """Promises:
        - Keep one batch as the destination for this reader’s evidence without opening a log.
        """
        self.batch = batch

    def resume_record(self, record):
        """Promises:
        - Admit a record matching a declared resume type unless the reader narrows it.
        """
        return True

    def invalid_record(self, record):
        """Promises:
        - Allow a reader to invalidate evidence that depends on a malformed record.
        """

    def finish(self, *, usable):
        """Promises:
        - Supply only the evidence the reader can corroborate after decoding.
        - Omit launch evidence when the source is unusable.
        """
        return {}


def _resumed_metadata(reader, stream):
    """Replay bounded provider metadata in memory, without counting its usage."""
    header = [stream.resume_header] if stream.resume_header else []
    kinds = reader.resume_types
    if not kinds:
        return header
    markers = tuple(f'"{kind}"'.encode("ascii") for kind in kinds)
    for raw in stream.resume_window.splitlines(keepends=True):
        if not any(marker in raw for marker in markers):
            continue
        try:
            record = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                                parse_constant=reject_constant)
        except (ValueError, UnicodeError, RecursionError):
            continue
        if not isinstance(record, dict) or record.get("type") not in kinds:
            continue
        if raw.endswith(b"\n") and reader.resume_record(record):
            header.append(raw)
    return header


def _apply_consent(batch, tool, config, source_aliases, source_root):
    if not isinstance(source_aliases, (list, tuple, set)):
        batch.issues.add("invalid_record")
        return
    if any(not isinstance(alias, str) for alias in source_aliases):
        source_aliases = ()
        batch.issues.add("invalid_record")
    try:
        root = str(Path(os.path.abspath(source_root))) if source_root is not None else None
    except (TypeError, ValueError, OSError):
        root = None
    aliases = {source["alias"] for source in config["sources"]
               if root is not None and source["tool"] == tool and source["root"] == root}
    batch.approved = bool(aliases)
    batch.aliases = tuple(sorted((set(source_aliases) & aliases) if source_aliases else aliases))
    batch.projects = tuple(config["projects"])
    batch.workdir_maps = tuple(config.get("workdir_maps", ()))


def _batch_result(tool, issues=()):
    return {"schema": READER_VERSION, "tool": tool, "events": [],
            "coverage": "unknown", "identity_coverage": "unknown",
            "ownership_coverage": "unknown", "issues": sorted(issues),
            "agent_runs": empty_agent_runs()}


def read_records(tool, lines, *, config=None, source_aliases=(), source_root=None,
                 conversation=None, attribution=None, cache_read_field=None):
    """Normalize a bounded source batch without exposing raw IDs or paths.

    `lines` may be synthetic bytes or an `ApprovedLineStream`. Any terminal
    reader failure invalidates the observations in the batch. A conversation
    reader can use the synthetic conversation ID or read the ID from the
    stream's relative path. The attribution dictionary maps each ID to a
    project alias and reason pair. One member of the pair must be None.

    Promises:
    - Return normalized events and unsaved context metadata within the reader's
      size and line caps without exposing raw IDs or paths.
    - Count duplicated replies once and mark conflicting evidence unknown.
    - Emit only hashed identities, project aliases and times for paired calls,
      nested launches and child headers. Failed reads provide no launch proof.
    - Mark a reply when its configured cache-read field is absent.
    """
    from ..providers import provider_for

    provider = provider_for(tool)
    if provider is None:
        raise ValueError("unsupported source")
    stream = lines if isinstance(lines, ApprovedLineStream) else None
    batch = SourceBatch(relative=getattr(lines, "relative", None),
                        conversation=conversation, attribution=attribution,
                        cache_read_field=cache_read_field)
    if config is not None:
        try:
            config = validate_config_bytes(json.dumps(config, allow_nan=False).encode("utf-8"))
        except (TypeError, ValueError, UnicodeError, Unavailable, RecursionError, OverflowError):
            return _batch_result(tool, ["invalid_record"])
        if not config["enabled"]:
            return _batch_result(tool, ["disabled"])
        root = stream.root if source_root is None and stream is not None else source_root
        _apply_consent(batch, tool, config, source_aliases, root)
    reader = provider.reader.Reader(batch)
    prefix = []
    if stream is not None and stream.context:
        body = iter(stream)
        first = next(body, None)
        if stream.resume_failure is None:
            prefix = _resumed_metadata(reader, stream)
        lines = chain(prefix, () if first is None else (first,), body)
    for ordinal, line in enumerate(lines, 1):
        record = None
        try:
            if not isinstance(line, bytes) or len(line) > MAX_LINE or not line.endswith(b"\n"):
                raise ValueError
            record = json.loads(line.decode("utf-8"), object_pairs_hook=unique_object,
                                parse_constant=reject_constant)
            if not isinstance(record, dict):
                raise ValueError
            reader.decode(record, ordinal, replay=ordinal <= len(prefix))
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeError,
                OverflowError, RecursionError):
            batch.issues.add("invalid_record")
            if isinstance(record, dict):
                reader.invalid_record(record)
    if stream is not None and stream.terminal_reason is not None:
        batch.candidates.clear()
        batch.issues.add(stream.terminal_reason)
    if len(batch.candidates) > MAX_NORMALIZED_EVENTS:
        batch.candidates.clear()
        batch.issues.add("source_budget_exceeded")
    usable = not (stream and stream.terminal_reason) and "source_budget_exceeded" not in batch.issues
    evidence = reader.finish(usable=usable)
    events, last_lines = _dedupe_candidates(
        batch.candidates, earliest_duplicate_time=reader.earliest_duplicate_time)
    if not events and not batch.issues:
        batch.issues.add("no_supported_usage")
    result = _batch_result(tool, batch.issues)
    result.update(events=events, event_last_line=last_lines,
                  checkpoint_sequence=[], fork_evidence=None, direct_record_count=0,
                  source_owner_key=None, source_session_key=None, source_header_key=None,
                  source_header_valid=False, native_spawns=[], spawn_calls=[],
                  nested_spawns=[], launch_sessions=[], child_header=None,
                  header_conflict=False, native_parents={}, native_spawn_owners={},
                  native_parent_owners={})
    result.update(evidence)
    return result
