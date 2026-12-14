# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Decode assistant usage, child transcripts and nested launch evidence."""

import os
import re

from . import NAME
from ...core.config import (
    Unavailable, checked_counter, identity_digest, safe_alias, checked_text, checked_timestamp, windows_absolute_parts,
)
from ...core.facts import FactReader, event_record, short_session_digest, usage_values
from ...core.pricing import unknown_kinds
from ...core.stages import parse_utc_instant, run_key_from_raw, scoped_run_key, utc_stamp

# A finished sub-agent's summary carries all three counts and frames the run ID.
_SUMMARY_FIELDS = frozenset({"totalTokens", "toolUses", "durationMs"})
_SUMMARY_FRAME = re.compile(r"<task-id>([A-Za-z0-9]{8,64})</task-id>")


def _project_for_folder(cwd, projects):
    """Return the one configured project whose path holds `cwd` as text, or None.

    The folder is never opened, linked or resolved; it is compared as text.
    """
    if not isinstance(cwd, str):
        return None
    try:
        cwd = checked_text(cwd)
    except ValueError:
        return None
    if os.name == "nt":
        try:
            windows_absolute_parts(cwd)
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


def _usage(data):  # vendor-ok: normalize the supported input protocol
    kinds = {out: checked_counter(data[key]) for out, key in (
        ("fresh_input", "input_tokens"), ("output", "output_tokens"),
        ("cache_write", "cache_creation_input_tokens"),
        ("cache_read", "cache_read_input_tokens"),
    )}
    return kinds, _cache_ttl(data, kinds["cache_write"])


def _cache_ttl(data, cache_write=None):  # vendor-ok: retain supported input protocol detail
    if "cache_creation" not in data:
        return {"five_minute": None, "one_hour": None}
    ttl = data["cache_creation"]
    if (not isinstance(ttl, dict)
            or set(ttl) != {"ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens"}):
        raise ValueError
    five = checked_counter(ttl["ephemeral_5m_input_tokens"])
    hour = checked_counter(ttl["ephemeral_1h_input_tokens"])
    if cache_write is not None and five + hour != cache_write:
        raise ValueError
    return {"five_minute": five, "one_hour": hour}


def _summary_shape(value):
    if not isinstance(value, dict) or set(value) != _SUMMARY_FIELDS:
        return False
    try:
        for name in _SUMMARY_FIELDS:
            checked_counter(value[name])
    except ValueError:
        return False
    return True


def _summary_run(record, values):
    """Return the digest of the run a finished sub-agent's summary names.

    None when the record's usage values are not the summary shape. "" when the
    frame names no run, or more than one. The id is read only inside the frame.
    """
    if not all(_summary_shape(value) for value in values):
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
    return identity_digest("agent-id", next(iter(found)))


def _closing_child(content):
    """Read only a complete, final provider footer in the last text entry."""
    if not isinstance(content, list) or not content or not isinstance(content[-1], dict):
        return None
    last = content[-1]
    text = last.get("text")
    if last.get("type") != "text" or not isinstance(text, str):
        return None
    tail = text[-512:]
    if len(text) > len(tail):
        tail = tail.partition("\n")[2]
    if tail.count("agentId:") != 1:
        return None
    match = re.search(
        r"(?:^|\n)agentId: ([A-Za-z0-9_-]{6,128})(?: [^\n]*)?\n"
        r"<usage>subagent_tokens: [0-9]+\ntool_uses: [0-9]+\nduration_ms: [0-9]+</usage>\s*\Z",
        tail)
    return match[1] if match else None


def _record_launch(record, project, pending_calls, call_results):  # vendor-ok: source adapter
    """Collect request and result evidence for one transcript.

    A closing text block provides an ID only for a nested call without a
    structured ID. Its usage counts are ignored.
    """
    message = record.get("message")
    entries = message.get("content") if isinstance(message, dict) else None
    if project is None or not isinstance(entries, list):
        return
    session = checked_text(record["sessionId"])
    nested = record.get("isSidechain") is True
    parent = (scoped_run_key(NAME, "agent", record.get("agentId"), session)
              if nested else scoped_run_key(NAME, "session", session))
    if parent is None:
        return
    for item in entries:
        if not isinstance(item, dict):
            continue
        if (record["type"] == "assistant" and item.get("type") == "tool_use"
                and item.get("name") in {"Agent", "Task"}):
            key = (parent, checked_text(item["id"]))
            proof = (checked_text(record["uuid"]), project["alias"], utc_stamp(record["timestamp"]))
            pending_calls[key] = None if key in pending_calls else proof
        if record["type"] != "user" or item.get("type") != "tool_result":
            continue
        key = (parent, checked_text(item["tool_use_id"]))
        request = pending_calls.get(key)
        if request is None:
            continue
        duplicate = key in call_results
        call_results[key] = None
        message_id, alias, start = request
        if (duplicate or item.get("is_error", False) is not False
                or record.get("sourceToolAssistantUUID") != message_id or project["alias"] != alias):
            continue
        end = utc_stamp(record["timestamp"])
        if parse_utc_instant(end) < parse_utc_instant(start):
            continue
        result = record.get("toolUseResult", {})
        if not isinstance(result, dict):
            continue
        hinted = _closing_child(item.get("content")) if nested else None
        raw = result.get("agentId", hinted)
        if hinted is not None and raw != hinted:
            continue
        child = scoped_run_key(NAME, "agent", raw, session)
        if child is not None and child != parent:
            call_results[key] = (child, parent, alias, start, end if nested else None,
                            identity_digest(NAME, session))


class Reader(FactReader):
    """Promises:
    - Recognize assistant replies and hashed evidence from sub-agent runs.
    """

    resume_types = {"assistant", "user"}
    earliest_duplicate_time = True

    def __init__(self, batch):
        """Promises:
        - Start a fresh batch without carrying over calls, results or summaries.
        """
        super().__init__(batch)
        self.pending_calls, self.call_results = {}, {}
        self.transcripts, self.summaries = set(), set()
        self.unclassified = 0
        self.native_parents = {}

    def decode(self, record, ordinal, *, replay):
        """Promises:
        - Read assistant reply usage, including any measured cache lifetimes.
        - Preserve the earliest known timestamp on repeated replies.
        - Read launches in replayed records without charging replayed usage.
        """
        batch = self.batch
        kind = record.get("type")
        if batch.approved and kind in ("assistant", "user"):
            try:
                _record_launch(record, _project_for_folder(record.get("cwd"), batch.projects),
                               self.pending_calls, self.call_results)
            except (KeyError, TypeError, ValueError, OverflowError):
                batch.issues.add("delegation_proof_unavailable")
        if replay:
            return
        if kind != "assistant":
            self._read_summary(kind, record)
            return
        message = record["message"]
        session = checked_text(record["sessionId"])
        if record.get("isSidechain") is True:
            run_key = run_key_from_raw(record.get("agentId"))
            run_kind = "subagent" if run_key is not None else "unknown"
            run_scope = scoped_run_key(NAME, "agent", record.get("agentId"), session)
            if run_scope is not None:
                self.native_parents[run_scope] = scoped_run_key(NAME, "session", session)
            try:
                agent_key = identity_digest("agent-id", checked_text(record["agentId"]))
            except (KeyError, ValueError):
                pass
            else:
                self.transcripts.add((identity_digest(NAME, session), agent_key))
        else:
            run_key = run_key_from_raw(session)
            run_kind = "session" if run_key is not None else "unknown"
            run_scope = scoped_run_key(NAME, "session", session)
        message_id = checked_text(message["id"])
        request = record.get("requestId")
        response = checked_text(request) if request is not None else message_id
        event_key = identity_digest(NAME, response, message_id)
        reasons = set()
        try:
            kinds, cache_write_ttl = _usage(message["usage"])
        except (ValueError, TypeError, KeyError):
            kinds = unknown_kinds()
            cache_write_ttl = {"five_minute": None, "one_hour": None}
            reasons.add("invalid_record")
            batch.issues.add("invalid_record")
        try:
            timestamp = checked_timestamp(record.get("timestamp"))
            time_known = True
        except (ValueError, TypeError, KeyError, OverflowError):
            timestamp, time_known = None, False
        model = message.get("model")
        if model is not None:
            try:
                model = safe_alias(model)
            except (ValueError, TypeError):
                model = None
                reasons.add("invalid_record")
                batch.issues.add("invalid_record")
        bound = None
        if request is None:
            reasons.add("conflicting_binding")
        else:
            bound = _project_for_folder(record.get("cwd"), batch.projects) if batch.approved else None
            if bound is None:
                reasons.add("project_path_unapproved")
        candidate = event_record(
            tool=NAME, event_key=event_key, aliases=batch.aliases, thread=session,
            session=session, session_digest=short_session_digest(session),
            timestamp=timestamp, time_known=time_known, kinds=kinds, model=model,
            model_provenance="usage_record" if model is not None else "unknown",
            effective_model=model, cache_write_ttl=cache_write_ttl, reasons=reasons,
            project_alias=bound["alias"] if bound else None,
            project_state="current_local_verified" if bound else "unknown",
            ownership="proven" if bound else "unknown",
            run_key=run_key, run_kind=run_kind, run_scope=run_scope)
        batch.candidates.append((candidate, ordinal))

    def _read_summary(self, kind, record):
        if kind in {"user", "system", "progress", "file-history-snapshot"}:
            return
        values = usage_values(record)
        if not values:
            return
        run = _summary_run(record, values)
        try:
            session_key = identity_digest(NAME, checked_text(record["sessionId"]))
        except (KeyError, ValueError):
            session_key = None
        if not run or session_key is None:
            self.batch.issues.add("agent_runs_incomplete")
            self.unclassified += 1
            return
        self.summaries.add((session_key, run))

    def finish(self, *, usable):
        """Promises:
        - Pair a launch only with a successful result from the same launcher,
          session, project, tool call and source message.
        - Report hashed child and parent evidence only for a usable batch.
        """
        if not usable:
            return {}
        native_spawns, nested, launch_sessions = set(), set(), set()
        for key, result in self.call_results.items():
            if result and self.pending_calls.get(key):
                child, parent, alias, start, end, session_key = result
                launch_sessions.add(session_key)
                if end is None:
                    native_spawns.add((child, parent, alias, start))
                else:
                    nested.add((child, parent, alias, start, end, identity_digest("call", *key)))
        return {"native_spawns": sorted(native_spawns), "nested_spawns": sorted(nested),
                "launch_sessions": sorted(launch_sessions), "native_parents": self.native_parents,
                "agent_runs": {
                    "transcripts": [{"session_key": session_key, "agent_key": agent_key}
                                    for session_key, agent_key in sorted(self.transcripts)],
                    "summaries": [{"session_key": session_key, "agent_key": agent_key}
                                  for session_key, agent_key in sorted(self.summaries)],
                    "unclassified": self.unclassified}}
