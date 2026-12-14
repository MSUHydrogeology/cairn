# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Decode launch records without opening logs or assigning plans."""

import json
import re

from .config import _digest, _reject_constant, _text, _unique_object
from .linereader import _codex_uuid
from .stages import _parse_utc_instant, _scoped_run_key, _utc_stamp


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


def claude_delegation(record, project, requests, results):  # vendor-ok: source adapter
    """Collect request and result evidence for one transcript.

    Promises:
    - Pair an Agent or Task launch only with a successful result from the
      same launcher, session, project, tool call and source message.
    - Use a closing block only for a nested call without a structured ID.
      Never read usage counts from the block.
    """
    message = record.get("message")
    entries = message.get("content") if isinstance(message, dict) else None
    if project is None or not isinstance(entries, list):
        return
    session = _text(record["sessionId"])
    nested = record.get("isSidechain") is True
    parent = (_scoped_run_key("claude", "agent", record.get("agentId"), session)
              if nested else _scoped_run_key("claude", "session", session))
    if parent is None:
        return
    for item in entries:
        if not isinstance(item, dict):
            continue
        if (record["type"] == "assistant" and item.get("type") == "tool_use"
                and item.get("name") in {"Agent", "Task"}):
            key = (parent, _text(item["id"]))
            proof = (_text(record["uuid"]), project["alias"], _utc_stamp(record["timestamp"]))
            requests[key] = None if key in requests else proof
        if record["type"] != "user" or item.get("type") != "tool_result":
            continue
        key = (parent, _text(item["tool_use_id"]))
        request = requests.get(key)
        if request is None:
            continue
        duplicate = key in results
        results[key] = None
        message_id, alias, start = request
        if (duplicate or item.get("is_error", False) is not False
                or record.get("sourceToolAssistantUUID") != message_id or project["alias"] != alias):
            continue
        end = _utc_stamp(record["timestamp"])
        if _parse_utc_instant(end) < _parse_utc_instant(start):
            continue
        result = record.get("toolUseResult", {})
        if not isinstance(result, dict):
            continue
        hinted = _closing_child(item.get("content")) if nested else None
        raw = result.get("agentId", hinted)
        if hinted is not None and raw != hinted:
            continue
        child = _scoped_run_key("claude", "agent", raw, session)
        if child is not None and child != parent:
            results[key] = (child, parent, alias, start, end if nested else None,
                            _digest("claude", session))


def codex_delegation(record, owner, contexts, resolve):  # vendor-ok: source adapter
    """Decode the provider's typed launch event.

    Promises:
    - Accept a typed launch only from its own verified parent turn and project.
    """
    payload = record["payload"]
    parent = _codex_uuid(payload["sender_thread_id"])
    child = _codex_uuid(payload["new_agent_thread_id"])
    turn = _text(payload["turn_id"])
    entry = contexts.get((owner, turn))
    if child == parent or owner != (parent, parent) or not entry or entry[1]["root"] != turn:
        return None
    match = resolve(entry[1].get("cwd"))
    if match is not None:
        proof = (_scoped_run_key("codex", "thread", child),
                 _scoped_run_key("codex", "thread", parent),
                 match["alias"], _utc_stamp(record["timestamp"]))
        return proof, (owner, turn), _digest("codex", child)


def child_header(payload):
    """Identify a child by the metadata inside its validated spawn header.

    Promises:
    - Return only the hashed unambiguous task path and creation time.
      Never substitute the time at which the log line was written.
    """
    spawn = payload["source"]["subagent"]["thread_spawn"]
    paths = {_text(obj["agent_path"]) for obj in (payload, spawn) if "agent_path" in obj}
    if len(paths) != 1:
        raise ValueError
    return _digest("task", paths.pop()), _utc_stamp(payload["timestamp"])


def spawn_call(record, context_key, requests, results):
    """Decode a function call or its result. Never inspect arguments.

    Promises:
    - Pair a structured task name with one matching launch in the same
      parent context. Reject ambiguous calls and malformed results.
    """
    payload = record["payload"]
    if not isinstance(payload, dict) or not payload.get("call_id"):
        return
    key = _text(payload["call_id"])
    if payload.get("type") == "function_call":
        if key in requests:
            requests[key] = None
        elif payload.get("name") in {"spawn_agent", "collaboration.spawn_agent", "multi_agent.spawn_agent"}:
            if context_key and payload.get("turn_id", context_key[1]) == context_key[1]:
                requests[key] = (context_key, _utc_stamp(record["timestamp"]))
    if payload.get("type") != "function_call_output" or not requests.get(key):
        return
    previous = key in results
    results[key] = None
    turn, start = requests[key]
    raw = payload.get("output")
    if (previous or turn != context_key or payload.get("turn_id", turn[1]) != turn[1]
            or not isinstance(raw, str) or len(raw) > 512):
        return
    data = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    end = _utc_stamp(record["timestamp"])
    if (isinstance(data, dict) and set(data) == {"task_name"}
            and _parse_utc_instant(start) <= _parse_utc_instant(end)):
        results[key] = (_digest("task", _text(data["task_name"])), start, end, _digest("call", key))
