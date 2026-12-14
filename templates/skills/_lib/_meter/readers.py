# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Readers that turn one provider log into usage records.

Promises:
- Count usage that appears in two copies of a transcript once, and mark conflicting copies unknown.
- Read a log only up to its limits, and mark what it cannot read unknown.
"""
from __future__ import annotations

import hashlib
import json
from itertools import chain
import os
import re
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from .config import (
    MAX_LINE,
    MAX_NORMALIZED_EVENTS,
    READER_VERSION,
    TOOLS,
    Unavailable,
    _SUMMARY_FIELDS,
    _SUMMARY_FRAME,
    _cache_read_marker,
    _counter,
    _digest,
    _reject_constant,
    _safe_alias,
    _strip_remote,
    _text,
    _timestamp,
    _unique_object,
    _windows_absolute_parts,
    validate_config_bytes,
)
from .linereader import (
    ApprovedLineStream,
    _codex_uuid,
)
from .stages import (
    _merge_delegation,
    _parse_utc_instant,
    _run_key_from_raw,
    _scoped_run_key,
    _utc_stamp,
)
from .pricing import (
    _unknown_kinds,
)
from .ledger import (
    _LEDGER_EVENT_FIELDS,
    _dedupe_checkpoint_sequence,
    _empty_agent_runs,
)


def reconcile_checkpoints(checkpoints, *, baseline):
    """Calculate one counter's deltas after a separately established baseline.

    The caller must establish source identity, ordering, lineage and completeness;
    this arithmetic alone proves none of them. Unknown or invalid inputs cannot
    produce a partial total. This function does not read or persist any data.
    """
    if not isinstance(checkpoints, (list, tuple)) or not checkpoints:
        return None
    try:
        previous = _counter(baseline)
        deltas = []
        for checkpoint in checkpoints:
            current = _counter(checkpoint)
            if current < previous:
                return None
            deltas.append(current - previous)
            previous = current
    except ValueError:
        return None
    return {"deltas": deltas, "total": sum(deltas), "last_checkpoint": previous}


def _codex_usage(data):  # vendor-ok: normalize the supported input protocol
    raw = {key: _counter(data[key]) for key in (
        "input_tokens", "cached_input_tokens", "output_tokens",
        "reasoning_output_tokens", "total_tokens",
    )}
    if (raw["cached_input_tokens"] > raw["input_tokens"]
            or raw["reasoning_output_tokens"] > raw["output_tokens"]
            or raw["total_tokens"] != raw["input_tokens"] + raw["output_tokens"]):
        raise ValueError
    # Absence is not a measured zero, even though the producer defaults it.
    if "cache_write_input_tokens" in data:
        write = _counter(data["cache_write_input_tokens"])
        if write != 0:
            # Its inclusion in input is not established by the pinned type alone.
            raise ValueError
    else:
        write = None
    return {
        "fresh_input": raw["input_tokens"] - raw["cached_input_tokens"],
        "cache_read": raw["cached_input_tokens"],
        "cache_write": None if write is None else 0,
        "output": raw["output_tokens"],
    }


def _codex_header(payload):  # vendor-ok: validate the supported input protocol
    thread = _codex_uuid(payload["id"])
    session_value = payload["session_id"] if "session_id" in payload else thread
    session = _codex_uuid(session_value)
    attached = payload.get("attached_thread", False)
    if type(attached) is not bool or attached:
        raise ValueError
    fork_fields = ("forked_from_id", "parent_thread_id")
    forked = any(payload.get(field) is not None for field in fork_fields)
    if any(payload.get(field) is not None for field in (
            "forked_from_ordinal_exclusive", "history_base",
            "subagent_history_start_ordinal")):
        raise ValueError
    if forked:
        parent = _codex_uuid(payload["parent_thread_id"])
        if session != parent or thread == parent or payload.get("thread_source") != "subagent":
            raise ValueError
        source = payload.get("source")
        if not isinstance(source, dict) or set(source) != {"subagent"}:
            raise ValueError
        subagent = source["subagent"]
        if not isinstance(subagent, dict) or set(subagent) != {"thread_spawn"}:
            raise ValueError
        spawn = subagent["thread_spawn"]
        expected_spawn = {"parent_thread_id": parent, "depth": 1}
        mode = payload.get("history_mode")
        if mode == "paginated" and payload.get("forked_from_id") is None:
            if (not isinstance(spawn, dict)
                    or type(spawn.get("depth")) is not int or spawn["depth"] != 1
                    or _codex_uuid(spawn.get("parent_thread_id")) != parent):
                raise ValueError
            kind = "paginated_subagent"
        elif (mode == "legacy" and _codex_uuid(payload["forked_from_id"]) == parent
              and spawn == expected_spawn):
            kind = "copied_legacy_subagent"
        else:
            raise ValueError
        return (thread, session), {
            "kind": kind, "child": thread, "parent": parent,
            "session": session,
        }
    if (payload["source"] not in {"cli", "vscode", "exec", "mcp"}
            or payload.get("thread_source") not in {None, "user"}
            or payload.get("history_mode") not in {"legacy", "paginated"}):
        raise ValueError
    return (thread, session), None


def _codex_header_key(owner, payload):
    """Hash only the stable validated owner-protocol fields for copied-header comparison."""
    source = payload["source"]
    if payload.get("history_mode") == "paginated" and payload.get("thread_source") == "subagent":
        source = {"subagent": {"thread_spawn": {"parent_thread_id": owner[1], "depth": 1}}}
    return _digest("codex-header", owner[0], owner[1], source,
                   payload.get("thread_source"),
                   payload.get("history_mode"),
                   payload.get("attached_thread", False),
                   payload.get("forked_from_id"),
                   payload.get("parent_thread_id"))


def _codex_project_for(cwd, source_alias, projects, workdir_maps):
    """Return the project whose path is `cwd`, else the one mapped from `(source_alias, cwd)`.

    The label is compared as text only; the pair, not the label, is the key.
    """
    if cwd is None:
        return None
    matches = [item for item in projects if item.get("path") == cwd]
    if not matches and source_alias is not None:
        names = {entry["project"] for entry in workdir_maps
                 if entry["source"] == source_alias and entry["workdir"] == cwd}
        matches = [item for item in projects if item.get("alias") in names]
    return matches[0] if len(matches) == 1 else None


def _codex_context(payload, owner, source_alias=None, workdir_maps=()):  # vendor-ok: validate the supported input protocol
    turn = _text(payload["turn_id"])
    root_value = payload.get("root_turn_id")
    root = turn if root_value is None else _text(root_value)
    cwd = payload.get("cwd")
    if cwd is not None:
        cwd = _text(cwd)
        if os.name == "nt":
            try:
                _windows_absolute_parts(cwd)
            except Unavailable:
                raise ValueError from None
        elif (not cwd.startswith("/")
              or any(part in {".", ".."} for part in cwd.split("/"))):
            mapped = any(entry["source"] == source_alias and entry["workdir"] == cwd
                         for entry in workdir_maps)
            if not mapped:
                raise ValueError
    model = payload.get("model")
    if model is not None:
        model = _safe_alias(model)
    return {"turn": turn, "root": root, "cwd": cwd, "model": model,
            "owner": owner}


def _project_for_folder(cwd, projects):
    """Return the one configured project whose path holds `cwd` as text, or None.

    The folder is never opened, linked or resolved; it is compared as text.
    """
    if not isinstance(cwd, str):
        return None
    try:
        cwd = _text(cwd)
    except ValueError:
        return None
    if os.name == "nt":
        try:
            _windows_absolute_parts(cwd)
        except Unavailable:
            return None
        sep = "\\"
    else:
        if not cwd.startswith("/") or any(part in {".", ".."} for part in cwd.split("/")):
            return None
        sep = "/"
    containing = []
    for project in projects:
        path = project.get("path")
        if not isinstance(path, str):
            continue
        if cwd == path:
            containing.append(project)
            continue
        prefix = path if path.endswith(sep) else path + sep
        if cwd.startswith(prefix):
            rest = cwd[len(prefix):]
            if rest and all(rest.split(sep)):
                containing.append(project)
    return containing[0] if len(containing) == 1 else None


def _codex_identity(payload):  # vendor-ok: extract the supported input protocol
    thread = _codex_uuid(payload["thread_id"])
    session = _codex_uuid(payload["session_id"])
    turn = _text(payload["turn_id"])
    root = _text(payload["root_turn_id"])
    response = _text(payload["response_id"])
    return thread, session, turn, root, response


def _codex_direct(payload):  # vendor-ok: extract the supported input protocol
    thread, session, turn, root, response = _codex_identity(payload)
    kinds = _codex_usage(payload["usage"])
    return thread, session, turn, root, response, kinds


def _claude_usage(data):  # vendor-ok: normalize the supported input protocol
    kinds = {out: _counter(data[key]) for out, key in (
        ("fresh_input", "input_tokens"), ("output", "output_tokens"),
        ("cache_write", "cache_creation_input_tokens"),
        ("cache_read", "cache_read_input_tokens"),
    )}
    _claude_cache_ttl(data, kinds["cache_write"])
    return kinds


def _antigravity_usage(record, *, cache_read_field=None):  # vendor-ok: normalize the supported input protocol
    """The kinds of one antigravity token record, or None when it holds neither token field.

    One field, or a number that is not a non-negative whole number (a boolean
    included), raises ValueError. Both cache kinds stay unknown (None) unless a
    configured `cache_read_field` is present on the record.
    """
    names = ("input_tokens", "output_tokens")
    present = [name in record for name in names]
    if not any(present):
        return None
    if not all(present):
        raise ValueError
    kinds = _unknown_kinds()
    kinds["fresh_input"] = _counter(record["input_tokens"])
    kinds["output"] = _counter(record["output_tokens"])
    if cache_read_field is not None and cache_read_field in record:
        kinds["cache_read"] = _counter(record[cache_read_field])
    return kinds


def _antigravity_conversation_id(conversation, lines):  # vendor-ok: the conversation a log belongs to
    """The canonical conversation id of a batch, or None when there is no usable one.

    The `conversation` keyword (synthetic lines) wins; otherwise the id is the
    second part of the stream's relative path (`brain/<id>/...`).
    """
    value = conversation
    if value is None:
        relative = getattr(lines, "relative", None)
        if isinstance(relative, str):
            parts = PurePosixPath(relative).parts
            value = parts[1] if len(parts) >= 2 else None
    try:
        return _codex_uuid(value)
    except (ValueError, TypeError):
        return None


def _antigravity_attribution(entry):  # vendor-ok: one conversation's attribution
    """A conversation's attribution, `(project alias, None)` or `(None, reason)`; else ValueError."""
    if not isinstance(entry, tuple) or len(entry) != 2:
        raise ValueError
    alias, reason = entry
    if (alias is None) == (reason is None):
        raise ValueError
    if alias is not None:
        _safe_alias(alias)
    elif not isinstance(reason, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", reason):
        raise ValueError
    return alias, reason


def _claude_cache_ttl(data, cache_write=None):  # vendor-ok: retain supported input protocol detail
    if "cache_creation" not in data:
        return {"five_minute": None, "one_hour": None}
    ttl = data["cache_creation"]
    if (not isinstance(ttl, dict)
            or set(ttl) != {"ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens"}):
        raise ValueError
    five = _counter(ttl["ephemeral_5m_input_tokens"])
    hour = _counter(ttl["ephemeral_1h_input_tokens"])
    if cache_write is not None and five + hour != cache_write:
        raise ValueError
    return {"five_minute": five, "one_hour": hour}


def _short_session_digest(raw_id):
    """Match the existing intent session digest without importing its writer."""
    if not isinstance(raw_id, str) or not raw_id.strip():
        return None
    return hashlib.sha256(raw_id.strip().encode("utf-8")).hexdigest()[:8]


def _event_record(*, tool, event_key, aliases, thread, session=None, turn=None,
                  root=None, timestamp=None, time_known=False, kinds=None,
                  project_alias=None, project_state="unknown", ownership="unknown",
                  model=None, model_provenance="unknown", effective_model=None,
                  cache_write_ttl=None, session_digest=None, reasons=(),
                  run_key=None, run_kind="unknown", run_scope=None):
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
        "thread_key": _digest(tool, thread) if thread else None,
        "session_digest": session_digest,
        "session_key": _digest(tool, session) if session else None,
        "turn_key": _digest(tool, thread, turn) if thread and turn else None,
        "root_turn_key": _digest(tool, session, root) if session and root else None,
        "run_key": resolved_run_key,
        "run_kind": resolved_run_kind,
        "run_scope": run_scope if resolved_run_key is not None else None,
        "delegation": None,
        "observed_at": timestamp,
        "time_coverage": "known" if time_known else "unknown",
        "kinds": dict(kinds) if kinds is not None else _unknown_kinds(),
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


def _merge_normalized_event(existing, incoming):
    """Merge copied responses without choosing between conflicts."""
    existing["source_aliases"] = sorted(set(existing["source_aliases"])
                                        | set(incoming["source_aliases"]))
    existing["reasons"] = sorted(set(existing["reasons"]) | set(incoming["reasons"]))
    if (existing["kinds"] != incoming["kinds"]
            or existing["cache_write_ttl"] != incoming["cache_write_ttl"]):
        existing["kinds"] = _unknown_kinds()
        existing["cache_write_ttl"] = {"five_minute": None, "one_hour": None}
        existing["reasons"] = sorted(set(existing["reasons"]) | {"conflicting_usage"})
    binding_fields = ("thread_key", "session_digest", "session_key", "turn_key", "root_turn_key",
                      "run_key", "run_kind", "run_scope", "project_alias", "project_association",
                      "ownership", "model", "model_provenance", "effective_model")
    if any(existing[field] != incoming[field] for field in binding_fields):
        existing["thread_key"] = None
        existing["session_key"] = None
        existing["session_digest"] = None
        existing["turn_key"] = None
        existing["root_turn_key"] = None
        existing["run_key"] = None
        existing["run_scope"] = None
        existing["delegation"] = None
        existing["run_kind"] = "unknown"
        existing["project_alias"] = None
        existing["project_association"] = "unknown"
        existing["ownership"] = "unknown"
        existing["model"] = None
        existing["model_provenance"] = "unknown"
        existing["effective_model"] = None
        existing["reasons"] = sorted(set(existing["reasons"]) | {"conflicting_binding"})
    elif existing["lineage_key"] is None:
        existing["lineage_key"] = incoming["lineage_key"]
    elif (incoming["lineage_key"] is not None
          and existing["lineage_key"] != incoming["lineage_key"]):
        existing["run_key"] = None
        existing["run_scope"] = None
        existing["delegation"] = None
        existing["run_kind"] = "unknown"
        existing["reasons"] = sorted(set(existing["reasons"]) | {"conflicting_binding"})
    if existing["observed_at"] != incoming["observed_at"]:
        existing["observed_at"] = None
        existing["time_coverage"] = "unknown"
        existing["reasons"] = sorted(set(existing["reasons"]) | {"ambiguous_time"})
    reasons = set(existing["reasons"])
    if "conflicting_binding" not in reasons:
        _merge_delegation(existing, incoming, reasons)
    existing["reasons"] = sorted(reasons)


def _merge_event_batches(batches):
    """Deduplicate normalized events across files; never reconcile private history."""
    merged = {}
    for batch in batches:
        for event in batch.get("events", ()):
            if not isinstance(event, dict) or set(event) != _LEDGER_EVENT_FIELDS:
                raise ValueError("unsupported normalized event")
            key = event["event_key"]
            if key not in merged:
                merged[key] = {name: (value.copy() if isinstance(value, (dict, list)) else value)
                               for name, value in event.items()}
            else:
                _merge_normalized_event(merged[key], event)
    return list(merged.values())


def _usage_values(record):
    """Return every value stored under a `usage` key inside the record.

    Walks without recursion: a list is used as a stack over dict values and
    list items, so a deeply nested record cannot exhaust the call stack.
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


def _summary_shape(value):
    if not isinstance(value, dict) or set(value) != _SUMMARY_FIELDS:
        return False
    try:
        for name in _SUMMARY_FIELDS:
            _counter(value[name])
    except ValueError:
        return False
    return True


def _summary_run(record):
    """Return the digest of the run a finished sub-agent's summary names.

    None when the record's usage values are not the summary shape. "" when the
    frame names no run, or more than one. The id is read only inside the frame.
    """
    values = _usage_values(record)
    if not values or not all(_summary_shape(value) for value in values):
        return None
    found = set()
    pending = [record]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
        elif isinstance(item, str):
            for match in _SUMMARY_FRAME.finditer(item):
                found.add(match.group(1))
                if len(found) > 1:
                    return ""
    if len(found) != 1:
        return ""
    return _digest("agent-id", next(iter(found)))


def _claude_delegation(record, projects, launch_requests, results):
    """Recognize a native Agent tool request and its matching successful result."""
    if record.get("isSidechain") is True or record.get("type") not in {"assistant", "user"}:
        return
    project = _project_for_folder(record.get("cwd"), projects)
    message = record.get("message")
    entries = message.get("content") if isinstance(message, dict) else None
    if project is None or not isinstance(entries, list):
        return
    session = _text(record["sessionId"])
    parent = _scoped_run_key("claude", "session", session)
    for item in entries:
        if not isinstance(item, dict):
            continue
        if (record["type"] == "assistant" and item.get("type") == "tool_use"
                and item.get("name") in {"Agent", "Task"}):
            request = (parent, _text(item["id"]))
            proof = (_text(record["uuid"]), project["alias"], _utc_stamp(record["timestamp"]))
            launch_requests.setdefault(request, set()).add(proof)
        result = record.get("toolUseResult")
        if (record["type"] == "user" and item.get("type") == "tool_result"
                and item.get("is_error", False) is False and isinstance(result, dict)
                and "agentId" in result):
            request = (parent, _text(item["tool_use_id"]))
            matches = launch_requests.get(request, ())
            if len(matches) != 1:
                continue
            (source_id, alias, started), = matches
            if (record.get("sourceToolAssistantUUID") == source_id and alias == project["alias"]
                    and _parse_utc_instant(_utc_stamp(record["timestamp"])) >= _parse_utc_instant(started)):
                child = _scoped_run_key("claude", "agent", result["agentId"], session)
                if child is not None and parent is not None:
                    results.setdefault(request, set()).add((child, parent, source_id, alias, started))


def _codex_delegation(record, owner, contexts, projects, creation_remote,
                      source_alias=None, workdir_maps=()):
    """Accept a provider spawn only in its own parent thread and turn context."""
    payload = record["payload"]
    parent = _codex_uuid(payload["sender_thread_id"])
    child = _codex_uuid(payload["new_agent_thread_id"])
    turn = _text(payload["turn_id"])
    entry = contexts.get((owner, turn))
    if child == parent or owner != (parent, parent) or not entry or entry[1]["root"] != turn:
        return None
    match = _codex_project_for(entry[1].get("cwd"), source_alias, projects, workdir_maps)
    if match is not None and (creation_remote is None or creation_remote == match["remote"]):
        proof = (_scoped_run_key("codex", "thread", child),  # vendor-ok: source adapter
                 _scoped_run_key("codex", "thread", parent),  # vendor-ok: source adapter
                 match["alias"], _utc_stamp(record["timestamp"]))
        return proof, (owner, turn), _digest("codex", child)  # vendor-ok: source adapter
    return None


def _attach_delegations(batches, retained, claude_aliases, codex_aliases=()):  # vendor-ok: source adapter
    """Join agreeing native parent and child records in the same approved source."""
    candidates = {}
    claude_proofs = {}
    claude_conflicts = set()
    codex_proofs = {}  # vendor-ok: source adapter
    codex_conflicts = set()  # vendor-ok: source adapter
    codex_parents = {}  # vendor-ok: source adapter
    for batch in batches:
        alias = batch["source_alias"]
        for child, parent, project, started in batch.get("native_spawns", ()):
            candidates.setdefault((alias, child), set()).add((parent, project, started))
            if batch["tool"] == "claude":
                claude_proofs.setdefault((alias, child, project), set()).add((parent, started))
            elif batch["tool"] == "codex":  # vendor-ok: source adapter
                codex_proofs.setdefault((alias, child), set()).add((parent, project, started))
        if batch["tool"] == "codex":  # vendor-ok: source adapter
            for child, parent in batch.get("native_parents", {}).items():
                codex_parents.setdefault((alias, child), set()).add(parent)

    children = []
    codex_children = []  # vendor-ok: source adapter
    codex_set = set(codex_aliases)
    for row in retained:
        if (row["ownership"] != "proven" or row["run_kind"] != "subagent"
                or row["project_alias"] is None or row["run_scope"] is None):
            continue
        c_aliases = codex_set.intersection(row["source_aliases"])
        if c_aliases:
            codex_children.append(row)
            for alias in c_aliases:
                key = (alias, row["run_scope"])
                if "delegation_conflict" in row["reasons"]:
                    codex_conflicts.add(key)
                link = row["delegation"]
                if link is not None:
                    codex_proofs.setdefault(key, set()).add(
                        (link["parent_scope"], row["project_alias"], link["started_at"]))
        aliases = claude_aliases.intersection(row["source_aliases"])
        if not aliases:
            continue
        children.append(row)
        for alias in aliases:
            key = (alias, row["run_scope"], row["project_alias"])
            if "delegation_conflict" in row["reasons"]:
                claude_conflicts.add(key)
            link = row["delegation"]
            if link is not None:
                claude_proofs.setdefault(key, set()).add((link["parent_scope"], link["started_at"]))

    def verified_claude_link(row, aliases):
        keys = [(alias, row["run_scope"], row["project_alias"]) for alias in aliases]
        found = set().union(*(claude_proofs.get(key, ()) for key in keys))
        if len(found) > 1 or any(key in claude_conflicts for key in keys):
            return None, True
        if found and row["observed_at"] is not None:
            (parent, started), = found
            if _parse_utc_instant(row["observed_at"]) >= _parse_utc_instant(started):
                return {"parent_scope": parent, "started_at": started}, False
        return None, False

    def verified_codex_link(row, aliases, parent_claims):  # vendor-ok: source adapter
        child = row["run_scope"]
        found = set().union(*(codex_proofs.get((alias, child), ()) for alias in aliases))
        conflict = (any((alias, child) in codex_conflicts for alias in aliases)
                    or len(found) > 1 or len(parent_claims) > 1)
        if conflict:
            return None, True
        if found and len(parent_claims) == 1:
            (parent, project, started), = found
            claimed_parent, = parent_claims
            if (claimed_parent == parent and row["project_alias"] == project
                    and row["observed_at"] is not None
                    and _parse_utc_instant(row["observed_at"]) >= _parse_utc_instant(started)):
                return {"parent_scope": parent, "started_at": started}, False
        return None, False

    for batch in batches:
        parents = batch.get("native_parents", {})
        alias = batch["source_alias"]
        for row in batch.get("events", ()):
            child = row.get("run_scope")
            if child not in parents or row["ownership"] != "proven":
                continue
            if batch["tool"] == "claude":
                link, conflict = verified_claude_link(row, (alias,))
                if conflict:
                    row["reasons"] = sorted(set(row["reasons"]) | {"delegation_conflict"})
                elif link is not None and link["parent_scope"] == parents[child]:
                    row["delegation"] = link
                continue
            if batch["tool"] == "codex":  # vendor-ok: source adapter
                link, conflict = verified_codex_link(row, (alias,), {parents[child]})
                if conflict:
                    row["reasons"] = sorted(set(row["reasons"]) | {"delegation_conflict"})
                elif link is not None:
                    row["delegation"] = link
                continue
            found = candidates.get((alias, child), ())
            if len(found) != 1:
                continue
            (parent, project, started), = found
            if parents[child] == parent and row["project_alias"] == project:
                row["delegation"] = {"parent_scope": parent, "started_at": started}
    revisions = []
    for row in children:
        link, conflict = verified_claude_link(row, claude_aliases.intersection(row["source_aliases"]))
        if conflict and "delegation_conflict" not in row["reasons"]:
            revisions.append({**row, "delegation": None,
                              "reasons": sorted(set(row["reasons"]) | {"delegation_conflict"})})
        elif link is not None and row["delegation"] != link:
            revisions.append({**row, "delegation": link})
    for row in codex_children:
        c_aliases = codex_set.intersection(row["source_aliases"])
        child = row["run_scope"]
        parent_claims = set().union(*(codex_parents.get((alias, child), ()) for alias in c_aliases))
        if not parent_claims and row["delegation"] is not None:
            parent_claims = {row["delegation"]["parent_scope"]}
        link, conflict = verified_codex_link(row, c_aliases, parent_claims)
        if conflict:
            if row["delegation"] is not None or "delegation_conflict" not in row["reasons"]:
                revisions.append({**row, "delegation": None,
                                  "reasons": sorted(set(row["reasons"]) | {"delegation_conflict"})})
        elif row["delegation"] is None and link is not None:
            revisions.append({**row, "delegation": link})
    return revisions


def _resumed_metadata(tool, stream):
    """Replay bounded provider metadata in memory, without counting its usage."""
    header = [stream.resume_header] if stream.resume_header else []
    if tool == "antigravity":
        return header
    kinds = {"session_meta", "turn_context", "event_msg"} if tool == "codex" else {"assistant", "user"}
    for raw in stream.resume_window.splitlines(keepends=True):
        if not any(f'"{kind}"'.encode("ascii") in raw for kind in kinds):
            continue
        try:
            record = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                                parse_constant=_reject_constant)
        except (ValueError, UnicodeError, RecursionError):
            continue
        if not isinstance(record, dict) or record.get("type") not in kinds:
            continue
        if tool == "codex" and record.get("type") == "event_msg":
            payload = record.get("payload")
            if not isinstance(payload, dict) or payload.get("type") != "collab_agent_spawn_end":
                continue
        if raw.endswith(b"\n"):
            header.append(raw)
    return header


def read_records(tool, lines, *, config=None, source_aliases=(), source_root=None,
                 conversation=None, attribution=None, cache_read_field=None):
    """Normalize a bounded source batch without exposing raw IDs or paths.

    `lines` may be synthetic bytes or an exhausted `ApprovedLineStream`. Any
    terminal reader failure invalidates the entire batch. This normalizer is not
    a collector or a ledger input while global coverage remains unknown.

    The last two keywords serve one source reader only. `conversation` is
    the id of the conversation synthetic lines belong to (a stream's id is the
    second part of its relative path). `attribution` maps a conversation id to
    a pair, the project alias its saved files name (or None) and the reason it
    names none; without it, or without the conversation in it, no reply is read.
    `cache_read_field` names the token record's cache-read field (or None).

    Promises:
    - Return normalized events and unsaved context metadata (`native_spawns`,
      `native_parents`, `native_spawn_owners`, `native_parent_owners`) within
      the reader's size and line caps without exposing raw IDs or paths.
    - When `cache_read_field` is named and absent on a record in that source,
      mark the normalized reply with `_cache_read_marker(cache_read_field)`.
    """
    if tool not in TOOLS:
        raise ValueError("unsupported source")
    issues, contexts, candidates = set(), {}, []
    agent_transcripts, agent_summaries, agent_unclassified = set(), set(), 0
    native_spawns, native_parents, claude_requests = set(), {}, {}
    native_spawn_owners, native_parent_owners = {}, {}
    codex_spawns, claude_results = set(), {}
    config_supplied = config is not None

    def verify_project(project, excluded_roots):
        # The project's remote is the one the user wrote in the consent file.
        return project["remote"], None
    owner = None
    active_owner = None
    source_header_key = None
    parent_header_key = None
    fork_metadata = None
    native_parent = None
    fork_marker = None
    fork_parent_header = False
    fork_invalid = False
    line_ordinal = 0
    checkpoint_sequence = []
    direct_record_count = 0
    owner_conflict = False
    header_eligible = True
    creation_remote = None
    creation_remote_conflict = False
    aliases = []
    source_root_approved = False
    projects = []
    source_alias = None
    workdir_maps = ()
    verified_projects = {}
    excluded_roots = []
    if config is not None:
        try:
            config = validate_config_bytes(json.dumps(config, allow_nan=False).encode("utf-8"))
        except (TypeError, ValueError, UnicodeError, Unavailable, RecursionError,
                OverflowError):
            config = None
            issues.add("invalid_record")
    if config_supplied and config is None:
        return {"schema": READER_VERSION, "tool": tool, "events": [],
                "coverage": "unknown", "identity_coverage": "unknown",
                "ownership_coverage": "unknown", "issues": ["invalid_record"],
                "agent_runs": _empty_agent_runs()}
    if isinstance(config, dict) and not config["enabled"]:
        return {"schema": READER_VERSION, "tool": tool, "events": [],
                "coverage": "unknown", "identity_coverage": "unknown",
                "ownership_coverage": "unknown", "issues": ["disabled"],
                "agent_runs": _empty_agent_runs()}
    if isinstance(config, dict) and isinstance(source_aliases, (list, tuple, set)):
        if any(not isinstance(alias, str) for alias in source_aliases):
            source_aliases = ()
            issues.add("invalid_record")
        sources = [source for source in config.get("sources", [])
                   if isinstance(source, dict) and source.get("tool") == tool]
        input_root = source_root
        if input_root is None and isinstance(lines, ApprovedLineStream):
            input_root = lines.root
        try:
            input_root = str(Path(os.path.abspath(input_root))) if input_root is not None else None
        except (TypeError, ValueError, OSError):
            input_root = None
        root_aliases = {source.get("alias") for source in sources
                        if input_root is not None and source.get("root") == input_root}
        source_root_approved = bool(root_aliases)
        aliases = sorted((set(source_aliases) & root_aliases) if source_aliases
                         else root_aliases)
        projects = [project for project in config.get("projects", [])
                    if isinstance(project, dict)]
        source_alias = aliases[0] if len(aliases) == 1 else None
        workdir_maps = config.get("workdir_maps", ())
        excluded_roots = [source.get("root") for source in config.get("sources", [])
                          if isinstance(source, dict)]
        excluded_roots.extend(project.get("path") for project in projects)
    elif config is not None:
        issues.add("invalid_record")

    antigravity_id = (_antigravity_conversation_id(conversation, lines)
                      if tool == "antigravity" else None)  # vendor-ok: one id per log
    kind = None
    ag_parent = ag_started = ag_model = None  # vendor-ok: a delegated run names its parent in its first message
    stream = lines if isinstance(lines, ApprovedLineStream) else None
    prefix_size = 0
    if stream is not None and stream.context:
        body = iter(stream)
        first = next(body, None)
        prefix = _resumed_metadata(tool, stream) if stream.resume_failure is None else []
        prefix_size = len(prefix)
        lines = chain(prefix, () if first is None else (first,), body)
    for line in lines:
        kind = None
        line_ordinal += 1
        try:
            if not isinstance(line, bytes) or len(line) > MAX_LINE or not line.endswith(b"\n"):
                raise ValueError
            record = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_object,
                                parse_constant=_reject_constant)
            if not isinstance(record, dict):
                raise ValueError
            kind = record.get("type")
            if tool == "claude" and source_root_approved:
                try:
                    _claude_delegation(record, projects, claude_requests, claude_results)
                except (KeyError, TypeError, ValueError, OverflowError):
                    issues.add("delegation_proof_unavailable")
            if line_ordinal <= prefix_size and tool == "claude":
                continue
            if tool == "antigravity":  # vendor-ok: producer token-record shape
                if line_ordinal == 1 and antigravity_id is not None:
                    found = re.search(r"\[Message\][^\n]*? sender=([0-9A-Fa-f-]{36})",
                                      record.get("content") if isinstance(record.get("content"), str) else "")
                    try:
                        parent = _codex_uuid(found.group(1)) if found else None
                        ag_started = _utc_stamp(record.get("created_at"))
                    except (ValueError, TypeError, OverflowError):
                        parent = None
                    ag_parent = _scoped_run_key("antigravity", "conversation", parent) \
                        if parent not in (None, antigravity_id) else None
                if line_ordinal <= prefix_size:
                    continue
                # A reply is a complete token record with a zone-aware time; a
                # line with neither token field is skipped (a `usage` key shows
                # a changed format); anything half-formed is closed and uncounted.
                try:
                    kinds = _antigravity_usage(
                        record, cache_read_field=cache_read_field)
                    if kinds is not None:
                        timestamp = _timestamp(record.get("created_at"))
                        if "model" in record:
                            record_model = _safe_alias(record["model"])
                            model_provenance = "usage_record"
                            effective_model = record_model
                            ag_model = record_model
                        else:
                            # no model on the record: price it as the conversation's latest named model
                            record_model = ag_model
                            model_provenance = "unknown" if ag_model is None else "selected_context"
                            effective_model = None
                except (ValueError, TypeError, OverflowError):
                    issues.add("invalid_record")
                    continue
                if kinds is None:
                    if _usage_values(record):
                        issues.add("unsupported_usage_contract")
                    continue
                if antigravity_id is None:
                    issues.add("invalid_record")
                    continue
                if any(name in record and record[name] != antigravity_id
                       for name in ("conversationId", "conversation_id")):
                    issues.add("conflicting_binding")
                    continue
                try:
                    folder_alias, folder_reason = _antigravity_attribution(
                        attribution.get(antigravity_id)
                        if isinstance(attribution, dict) else None)
                except ValueError:
                    issues.add("invalid_record")
                    continue
                reasons = set()
                if cache_read_field is not None and kinds["cache_read"] is None:
                    reasons.add(_cache_read_marker(cache_read_field))
                bound = None
                # The same instant in two spellings (`Z` or an offset) is one reply.
                instant = datetime.fromisoformat(timestamp).astimezone(
                    timezone.utc).isoformat()
                event_key = _digest(tool, antigravity_id, instant,
                                    kinds["fresh_input"], kinds["output"])
                if folder_alias is None:
                    reasons.add(folder_reason)
                else:
                    folder_project = next(
                        (item for item in projects if item.get("alias") == folder_alias),
                        None) if source_root_approved else None
                    if folder_project is None:
                        reasons.add("project_path_unapproved")
                    else:
                        cache_key = (folder_project.get("alias"), folder_project.get("path"))
                        if cache_key not in verified_projects:
                            verified_projects[cache_key] = verify_project(folder_project,
                                                                          excluded_roots)
                        current_remote, remote_reason = verified_projects[cache_key]
                        if remote_reason is None:
                            bound = folder_project
                        else:
                            reasons.add(remote_reason)
                ag_run_key = _run_key_from_raw(antigravity_id)
                candidate = _event_record(
                    tool=tool, event_key=event_key, aliases=aliases,
                    thread=antigravity_id, session=antigravity_id,
                    session_digest=_short_session_digest(antigravity_id),
                    timestamp=timestamp, time_known=True, kinds=kinds,
                    reasons=reasons,
                    model=record_model,
                    model_provenance=model_provenance,
                    effective_model=effective_model,
                    project_alias=bound["alias"] if bound else None,
                    project_state="current_local_verified" if bound else "unknown",
                    ownership="proven" if bound else "unknown",
                    run_key=ag_run_key,
                    run_kind=("unknown" if ag_run_key is None
                              else "subagent" if ag_parent is not None else "session"),
                    run_scope=_scoped_run_key("antigravity", "conversation", antigravity_id))
                if ag_parent is not None and candidate["run_scope"] is not None:
                    candidate["delegation"] = {"parent_scope": ag_parent, "started_at": ag_started}
                candidates.append((candidate, tuple(candidate["kinds"].items()),
                                   (antigravity_id, None, None, None), None, line_ordinal))
                continue
            if tool == "claude":  # vendor-ok: producer assistant usage shape
                if kind != "assistant":
                    if kind in {"user", "system", "progress", "file-history-snapshot"}:
                        continue
                    if not _usage_values(record):
                        continue
                    run = _summary_run(record)
                    try:
                        session_key = _digest(tool, _text(record["sessionId"]))
                    except (KeyError, ValueError):
                        session_key = None
                    if not run or session_key is None:
                        issues.add("agent_runs_incomplete")
                        agent_unclassified += 1
                        continue
                    agent_summaries.add((session_key, run))
                    continue
                message = record["message"]
                session = _text(record["sessionId"])
                if record.get("isSidechain") is True:
                    claude_run_key = _run_key_from_raw(record.get("agentId"))
                    claude_run_kind = ("subagent" if claude_run_key is not None else "unknown")
                    claude_scope = _scoped_run_key("claude", "agent", record.get("agentId"), session)
                    if claude_scope is not None:
                        native_parents[claude_scope] = _scoped_run_key("claude", "session", session)
                    try:
                        agent_key = _digest("agent-id", _text(record["agentId"]))
                    except (KeyError, ValueError):
                        pass
                    else:
                        agent_transcripts.add((_digest(tool, session), agent_key))
                else:
                    claude_run_key = _run_key_from_raw(session)
                    claude_run_kind = ("session" if claude_run_key is not None else "unknown")
                    claude_scope = _scoped_run_key("claude", "session", session)
                message_id = _text(message["id"])
                request = record.get("requestId")
                response = _text(request) if request is not None else message_id
                event_key = _digest(tool, response, message_id)
                try:
                    kinds = _claude_usage(message["usage"])
                    cache_write_ttl = _claude_cache_ttl(
                        message["usage"], kinds["cache_write"])
                    usage_invalid = False
                except (ValueError, TypeError, KeyError):
                    kinds = _unknown_kinds()
                    cache_write_ttl = {"five_minute": None, "one_hour": None}
                    issues.add("invalid_record")
                    usage_invalid = True
                try:
                    timestamp = _timestamp(record.get("timestamp"))
                    time_known = True
                except (ValueError, TypeError, KeyError, OverflowError):
                    timestamp, time_known = None, False
                model = message.get("model")
                model_invalid = False
                if model is not None:
                    try:
                        model = _safe_alias(model)
                    except (ValueError, TypeError):
                        model = None
                        issues.add("invalid_record")
                        model_invalid = True
                reasons = set()
                bound = None
                folder_project = (_project_for_folder(record.get("cwd"), projects)
                                  if source_root_approved else None)
                if request is None:
                    reasons.add("conflicting_binding")
                elif folder_project is None:
                    reasons.add("project_path_unapproved")
                else:
                    cache_key = (folder_project.get("alias"), folder_project.get("path"))
                    if cache_key not in verified_projects:
                        verified_projects[cache_key] = verify_project(folder_project,
                                                                      excluded_roots)
                    current_remote, remote_reason = verified_projects[cache_key]
                    if remote_reason is None:
                        bound = folder_project
                    else:
                        reasons.add(remote_reason)
                if usage_invalid or model_invalid:
                    reasons.add("invalid_record")
                candidate = _event_record(
                    tool=tool, event_key=event_key, aliases=aliases, thread=session,
                    session=session, session_digest=_short_session_digest(session),
                    timestamp=timestamp, time_known=time_known,
                    kinds=kinds, model=model,
                    model_provenance=("usage_record" if model is not None else "unknown"),
                    effective_model=model,
                    cache_write_ttl=cache_write_ttl, reasons=reasons,
                    project_alias=bound["alias"] if bound else None,
                    project_state="current_local_verified" if bound else "unknown",
                    ownership="proven" if bound else "unknown",
                    run_key=claude_run_key, run_kind=claude_run_kind, run_scope=claude_scope)
                candidates.append((candidate, tuple(candidate["kinds"].items()),
                                   (session, None, None, None), None, line_ordinal))
                continue

            payload = record.get("payload")
            if kind == "session_meta":
                try:
                    candidate_owner, candidate_fork = _codex_header(payload)
                except (ValueError, TypeError, KeyError, AttributeError):
                    header_eligible = False
                    fork_invalid = fork_invalid or fork_metadata is not None
                    issues.add("unsupported_or_invalid_session_metadata")
                    continue
                candidate_header_key = _codex_header_key(candidate_owner, payload)
                candidate_parent = None
                if candidate_fork is not None and candidate_fork["kind"] == "paginated_subagent":
                    candidate_parent = candidate_fork["parent"]
                    candidate_fork = None
                if owner is None:
                    owner = candidate_owner
                    active_owner = owner
                    fork_metadata = candidate_fork
                    native_parent = candidate_parent
                    source_header_key = candidate_header_key
                elif candidate_owner == owner:
                    if (candidate_fork != fork_metadata or candidate_parent != native_parent
                            or candidate_header_key != source_header_key):
                        owner_conflict = True
                        fork_invalid = fork_invalid or fork_metadata is not None
                        issues.add("conflicting_session_metadata")
                    active_owner = owner
                elif (fork_metadata is not None and fork_marker is None
                      and candidate_owner == (fork_metadata["parent"], fork_metadata["parent"])
                      and candidate_fork is None):
                    if parent_header_key is not None and parent_header_key != candidate_header_key:
                        fork_invalid = True
                        issues.add("conflicting_session_metadata")
                        continue
                    active_owner = candidate_owner
                    parent_header_key = candidate_header_key
                    fork_parent_header = True
                else:
                    owner_conflict = True
                    fork_invalid = fork_invalid or fork_metadata is not None
                    issues.add("conflicting_session_metadata")
                git_info = payload.get("git")
                source_remote = None
                if git_info is not None:
                    try:
                        if not isinstance(git_info, dict):
                            raise ValueError
                        raw_remote = git_info.get("repository_url")
                        if raw_remote is not None:
                            source_remote = _strip_remote(raw_remote)
                    except (ValueError, TypeError):
                        creation_remote_conflict = True
                        issues.add("project_remote_mismatch")
                if source_remote is not None:
                    if creation_remote is None:
                        creation_remote = source_remote
                    elif creation_remote != source_remote:
                        creation_remote_conflict = True
                        issues.add("project_remote_mismatch")
            elif kind == "turn_context":
                context = _codex_context(payload, active_owner if header_eligible else None,
                                        source_alias, workdir_maps)
                turn = context["turn"]
                normalized = (context["root"], context["cwd"], context["model"], context["owner"])
                context_key = (context["owner"], turn)
                previous = contexts.get(context_key)
                if previous is not None and previous[0] != normalized:
                    contexts[context_key] = None
                    issues.add("conflicting_turn_context")
                elif context_key not in contexts:
                    contexts[context_key] = (normalized, context)
            elif (kind == "event_msg" and isinstance(payload, dict)
                  and payload.get("type") in {"task_started", "turn_started"}):
                if fork_metadata is not None:
                    try:
                        marker_turn = _text(payload["turn_id"])
                        parent_pair = (fork_metadata["parent"], fork_metadata["parent"])
                        if (owner != (fork_metadata["child"], fork_metadata["session"])
                                or active_owner not in {owner, parent_pair}
                                or owner_conflict or not header_eligible
                                or fork_marker is not None
                                or not fork_parent_header
                                or not any(item["role"] == "parent_prefix"
                                           for item in checkpoint_sequence)
                                or payload.get("trigger_turn") is False
                                or (parent_pair, marker_turn) in contexts):
                            raise ValueError
                        fork_marker = {"turn": marker_turn, "line": line_ordinal}
                        active_owner = owner
                    except (ValueError, TypeError, KeyError):
                        fork_invalid = True
                        issues.add("unsupported_fork_boundary")
            elif (kind == "event_msg" and isinstance(payload, dict)
                  and payload.get("type") == "collab_agent_spawn_end"
                  and source_root_approved):
                link = _codex_delegation(record, owner, contexts, projects, creation_remote,
                                         source_alias, workdir_maps)
                if link is not None:
                    codex_spawns.add(link)
            elif kind == "token_usage_record":
                direct_record_count += 1
                thread, session, turn, root, response = _codex_identity(payload)
                event_key = _digest(tool, thread, response)
                reasons = set()
                try:
                    timestamp = _timestamp(record.get("timestamp"))
                    time_known = True
                except (ValueError, TypeError, KeyError, OverflowError):
                    timestamp, time_known = None, False
                try:
                    direct = _codex_direct(payload)
                    kinds = direct[-1]
                except (ValueError, TypeError, KeyError):
                    kinds = _unknown_kinds()
                    reasons.add("invalid_record")
                cache_write_ttl = (
                    {"five_minute": 0, "one_hour": 0}
                    if kinds["cache_write"] == 0
                    else {"five_minute": None, "one_hour": None})
                try:
                    # Cumulative snapshots are validated but never charge inputs.
                    turn_snapshot = _codex_usage(payload["turn_token_usage"])
                    thread_snapshot = _codex_usage(payload["thread_token_usage"])
                    snapshots_valid = True
                except (ValueError, TypeError, KeyError):
                    reasons.add("snapshot_conflict")
                    issues.add("snapshot_conflict")
                    turn_snapshot = thread_snapshot = None
                    snapshots_valid = False
                context_entry = contexts.get(((thread, session), turn))
                context = None if context_entry is None else context_entry[1]
                valid_normal = bool(
                    fork_metadata is None and not owner_conflict and header_eligible
                    and owner == (thread, session) and context is not None
                    and context.get("owner") == (thread, session)
                    and context.get("turn") == turn and context.get("root") == root
                    and (native_parent is not None or root == turn))
                parent_pair = (fork_metadata["parent"], fork_metadata["parent"]) \
                    if fork_metadata is not None else None
                child_pair = (fork_metadata["child"], fork_metadata["session"]) \
                    if fork_metadata is not None else None
                copied_parent = bool(fork_metadata is not None and not fork_invalid
                    and fork_parent_header and fork_marker is None
                    and (thread, session) == parent_pair and context is not None
                    and context.get("owner") == parent_pair and root == turn
                    and context.get("root") == turn)
                fork_child = bool(fork_metadata is not None and not fork_invalid
                    and fork_marker is not None and active_owner == owner == child_pair
                    and (thread, session) == child_pair and turn == fork_marker["turn"]
                    and context is not None and context.get("owner") == child_pair
                    and context.get("turn") == turn and context.get("root") == root)
                if fork_metadata is not None and not (copied_parent or fork_child):
                    fork_invalid = True
                    issues.add("unsupported_fork_boundary")
                if fork_metadata is not None and (not snapshots_valid
                                                  or kinds == _unknown_kinds()):
                    fork_invalid = True
                    issues.add("snapshot_conflict" if not snapshots_valid
                               else "invalid_record")
                binding_proven = valid_normal or copied_parent or fork_child
                project = None
                model = context.get("model") if context is not None else None
                if (binding_proven and source_root_approved
                        and context.get("cwd") is not None):
                    project = _codex_project_for(context["cwd"], source_alias,
                                                 projects, workdir_maps)
                    if project is None:
                        reasons.add("project_path_unapproved")
                else:
                    reasons.add("project_path_unapproved")
                ownership = "proven" if binding_proven else "unknown"
                if not binding_proven:
                    reasons.add("conflicting_binding")
                codex_run_key = _run_key_from_raw(thread) if binding_proven else None
                codex_run_kind = ("unknown" if codex_run_key is None else
                                  "subagent" if native_parent is not None else "session")
                candidate = _event_record(
                    tool=tool, event_key=event_key, aliases=aliases, thread=thread,
                    session=session, turn=turn, root=root,
                    timestamp=timestamp, time_known=time_known, kinds=kinds,
                    ownership=ownership, model=model,
                    model_provenance=("selected_context" if model is not None else "unknown"),
                    effective_model=None, cache_write_ttl=cache_write_ttl,
                    session_digest=(_short_session_digest(thread) if binding_proven else None),
                    reasons=reasons,
                    run_key=codex_run_key, run_kind=codex_run_kind,
                    run_scope=_scoped_run_key("codex", "thread", thread) if valid_normal else None)
                candidates.append((candidate, None, None,
                                   (turn, context, project, binding_proven, fork_child,
                                    copied_parent), line_ordinal))
                if kinds != _unknown_kinds() and snapshots_valid and context is not None:
                    checkpoint_sequence.append({
                        "event_key": event_key,
                        "owner_key": _digest(tool, thread),
                        "session_key": _digest(tool, session),
                        "turn_key": _digest(tool, thread, turn),
                        "root_key": _digest(tool, session, root),
                        "counter_family_key": _digest(
                            "codex-counter-family", _digest(tool, session),
                            _digest(tool, session, root)),
                        "ordinal": line_ordinal,
                        "parent_ordinal": None,
                        "kinds": dict(kinds),
                        "turn_snapshot": turn_snapshot,
                        "thread_snapshot": thread_snapshot,
                        "context_key": _digest(context.get("root"), context.get("cwd"),
                                               context.get("model")),
                        "role": ("parent_prefix" if copied_parent else
                                 "child" if fork_child else "direct"),
                    })
            elif kind == "event_msg" and payload.get("type") == "token_count":
                issues.add("legacy_checkpoint_unreconciled")
            elif kind not in {"response_item", "event_msg", "compacted", "world_state"}:
                issues.add("unsupported_record")
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeError,
                OverflowError, RecursionError):
            issues.add("invalid_record")
            if kind == "token_usage_record" and fork_metadata is not None:
                fork_invalid = True
                issues.add("unsupported_fork_boundary")

    if stream is not None and stream.terminal_reason is not None:
        candidates.clear()
        agent_transcripts.clear()
        agent_summaries.clear()
        native_spawns.clear()
        native_parents.clear()
        codex_spawns.clear()
        claude_results.clear()
        agent_unclassified = 0
        issues.add(stream.terminal_reason)
    if len(candidates) > MAX_NORMALIZED_EVENTS:
        candidates.clear()
        agent_transcripts.clear()
        agent_summaries.clear()
        native_spawns.clear()
        native_parents.clear()
        codex_spawns.clear()
        claude_results.clear()
        agent_unclassified = 0
        issues.add("source_budget_exceeded")

    merged = {}
    merge_signatures = {}
    event_last_line = {}
    for event, usage_signature, binding_signature, details, ordinal in candidates:
        if details is not None:
            turn, context, project, binding_proven, fork_child, copied_parent = details
            current = contexts.get((context.get("owner"), turn)) if context is not None else None
            if copied_parent:
                continue
            if (owner_conflict or not header_eligible or context is None or current is None
                    or current[1] != context):
                event["session_key"] = None
                event["session_digest"] = None
                event["turn_key"] = None
                event["root_turn_key"] = None
                event["run_key"] = None
                event["run_scope"] = None
                event["delegation"] = None
                event["run_kind"] = "unknown"
                event["project_alias"] = None
                event["project_association"] = "unknown"
                event["ownership"] = "unknown"
                event["model"] = None
                event["model_provenance"] = "unknown"
                event["effective_model"] = None
                event["reasons"] = sorted(set(event["reasons"]) | {"conflicting_binding"})
            elif binding_proven and project is not None:
                project_cache_key = (project.get("alias"), project.get("path"))
                if project_cache_key not in verified_projects:
                    verified_projects[project_cache_key] = verify_project(
                        project, excluded_roots)
                current_remote, remote_reason = verified_projects[project_cache_key]
                if remote_reason is not None:
                    event["reasons"] = sorted(set(event["reasons"]) | {remote_reason})
                elif creation_remote_conflict or (creation_remote is not None
                                                  and creation_remote != current_remote):
                    event["reasons"] = sorted(set(event["reasons"]) | {"project_remote_mismatch"})
                else:
                    event["project_alias"] = project.get("alias")
                    event["project_association"] = "current_local_verified"
            if fork_child:
                event["ownership"] = "unknown"
                event["run_key"] = None
                event["run_scope"] = None
                event["delegation"] = None
                event["run_kind"] = "unknown"
                event["reasons"] = sorted(set(event["reasons"])
                                          | {"conflicting_binding"})
            if creation_remote_conflict and project is not None:
                event["project_alias"] = None
                event["project_association"] = "unknown"
                event["reasons"] = sorted(set(event["reasons"]) | {"project_remote_mismatch"})
            usage_signature = (tuple(event["kinds"].items()),
                               tuple(event["cache_write_ttl"].items()))
            binding_signature = (event["thread_key"], event["session_key"],
                                 event["session_digest"],
                                 event["turn_key"], event["root_turn_key"],
                                 event["run_key"], event["run_kind"],
                                 event["project_alias"], event["project_association"],
                                 event["ownership"], event["model"],
                                 event["model_provenance"], event["effective_model"])
        else:
            usage_signature = (tuple(event["kinds"].items()),
                               tuple(event["cache_write_ttl"].items()))
            binding_signature = (event["thread_key"], event["session_key"],
                                 event["session_digest"],
                                 event["turn_key"], event["root_turn_key"],
                                 event["run_key"], event["run_kind"],
                                 event["project_alias"], event["project_association"],
                                 event["ownership"], event["model"],
                                 event["model_provenance"], event["effective_model"])
        key = event["event_key"]
        event_last_line[key] = max(event_last_line.get(key, 0), ordinal)
        if key not in merged:
            merged[key] = event
            merge_signatures[key] = (usage_signature, binding_signature)
            continue
        prior_usage, prior_binding = merge_signatures[key]
        earlier = None
        if tool == "claude":
            first, second = merged[key]["observed_at"], event["observed_at"]
            if first is not None and second is not None and first != second:
                earlier = min(first, second, key=lambda text: datetime.fromisoformat(
                    text.replace("Z", "+00:00")))
        _merge_normalized_event(merged[key], event)
        if earlier is not None:
            merged[key]["observed_at"] = earlier
            merged[key]["time_coverage"] = "known"
            merged[key]["reasons"] = sorted(set(merged[key]["reasons"]) - {"ambiguous_time"})
        if prior_usage != usage_signature:
            merged[key]["kinds"] = _unknown_kinds()
            merged[key]["cache_write_ttl"] = {
                "five_minute": None, "one_hour": None}
            merged[key]["reasons"] = sorted(set(merged[key]["reasons"]) | {"conflicting_usage"})
        if prior_binding != binding_signature:
            merged[key]["session_key"] = None
            merged[key]["session_digest"] = None
            merged[key]["turn_key"] = None
            merged[key]["root_turn_key"] = None
            merged[key]["run_key"] = None
            merged[key]["run_scope"] = None
            merged[key]["delegation"] = None
            merged[key]["run_kind"] = "unknown"
            merged[key]["project_alias"] = None
            merged[key]["project_association"] = "unknown"
            merged[key]["ownership"] = "unknown"
            merged[key]["model"] = None
            merged[key]["model_provenance"] = "unknown"
            merged[key]["effective_model"] = None
            merged[key]["reasons"] = sorted(set(merged[key]["reasons"]) | {"conflicting_binding"})
        merge_signatures[key] = (prior_usage, prior_binding)

    normalized = list(merged.values())
    if not normalized and not issues:
        issues.add("no_supported_usage")
    checkpoint_sequence = _dedupe_checkpoint_sequence(checkpoint_sequence) or checkpoint_sequence
    direct_record_count = len(checkpoint_sequence)
    fork_evidence = None
    if fork_metadata is not None:
        parent_prefix = [item for item in checkpoint_sequence
                         if item["role"] == "parent_prefix"]
        child_sequence = [item for item in checkpoint_sequence
                          if item["role"] == "child"]
        fork_evidence = {
            "contract": "codex-copied-legacy/1",
            "source_aliases": aliases,
            "child_key": _digest(tool, fork_metadata["child"]),
            "child_run_key": _run_key_from_raw(fork_metadata["child"]),
            "parent_key": _digest(tool, fork_metadata["parent"]),
            "session_key": _digest(tool, fork_metadata["session"]),
            "parent_header": fork_parent_header,
            "parent_header_key": parent_header_key,
            "invalid": fork_invalid or owner_conflict or not header_eligible,
            "boundary_turn_key": (_digest(tool, fork_metadata["child"],
                                          fork_marker["turn"]) if fork_marker else None),
            "boundary_line": (fork_marker["line"] if fork_marker else None),
            "direct_record_count": direct_record_count,
            "parent_prefix": parent_prefix,
            "child_sequence": child_sequence,
        }
    if tool == "claude":
        for request, results in claude_results.items():
            if len(results) == 1:
                (child, parent, source_id, alias, started), = results
                if claude_requests[request] == {(source_id, alias, started)}:
                    native_spawns.add((child, parent, alias, started))
    if tool == "codex":
        if header_eligible and not owner_conflict and not creation_remote_conflict:
            for proof, turn_key, child_owner_key in codex_spawns:
                context = contexts.get(turn_key)
                project = next((item for item in projects if item["alias"] == proof[2]), None)
                if (context is not None and project is not None
                        and (creation_remote is None or creation_remote == project["remote"])
                        and _codex_project_for(context[1].get("cwd"), source_alias,
                                               projects, workdir_maps) is project):
                    native_spawns.add(proof)
                    native_spawn_owners[proof[0]] = child_owner_key
        if native_parent is not None and owner is not None and header_eligible and not owner_conflict:
            child_scope = _scoped_run_key("codex", "thread", owner[0])  # vendor-ok: source adapter
            native_parents[child_scope] = _scoped_run_key(
                "codex", "thread", native_parent)  # vendor-ok: source adapter
            native_parent_owners[child_scope] = _digest("codex", native_parent)  # vendor-ok: source adapter
    return {"schema": READER_VERSION, "tool": tool,
            "events": normalized, "event_last_line": event_last_line,
            "checkpoint_sequence": checkpoint_sequence,
            "fork_evidence": fork_evidence,
            "direct_record_count": direct_record_count,
            "source_owner_key": (_digest(tool, owner[0]) if owner else None),
            "source_session_key": (_digest(tool, owner[1]) if owner else None),
            "source_header_key": source_header_key,
            "source_header_valid": bool(owner is not None and header_eligible
                                        and not owner_conflict),
            "native_spawns": sorted(native_spawns),
            "native_parents": native_parents,
            "native_spawn_owners": native_spawn_owners,
            "native_parent_owners": native_parent_owners,
            "coverage": "unknown", "identity_coverage": "unknown",
            "ownership_coverage": "unknown", "issues": sorted(issues),
            "agent_runs": {
                "transcripts": [{"session_key": session_key, "agent_key": agent_key}
                                for session_key, agent_key in sorted(agent_transcripts)],
                "summaries": [{"session_key": session_key, "agent_key": agent_key}
                              for session_key, agent_key in sorted(agent_summaries)],
                "unclassified": agent_unclassified}}
