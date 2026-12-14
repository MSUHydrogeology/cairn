# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Decode thread replies, provider checkpoints and launch evidence."""

import json
import os

from . import NAME
from .history import HISTORY_CONTRACT, dedupe_checkpoint_sequence
from ...core.config import (
    Unavailable, checked_counter, identity_digest, reject_constant, safe_alias, strip_remote, checked_text,
    checked_timestamp, unique_object, windows_absolute_parts,
)
from ...core.facts import FactReader, clear_binding, event_record, short_session_digest
from ...core.linereader import canonical_uuid
from ...core.pricing import unknown_kinds
from ...core.stages import parse_utc_instant, run_key_from_raw, scoped_run_key, utc_stamp

CODEX_CONTRACT = "49f0c6022596c361fe676a5c4738fb2be34e3a93"  # vendor-ok: reviewed input contract


def _codex_usage(data):  # vendor-ok: normalize the supported input protocol
    raw = {key: checked_counter(data[key]) for key in (
        "input_tokens", "cached_input_tokens", "output_tokens",
        "reasoning_output_tokens", "total_tokens",
    )}
    if (raw["cached_input_tokens"] > raw["input_tokens"]
            or raw["reasoning_output_tokens"] > raw["output_tokens"]
            or raw["total_tokens"] != raw["input_tokens"] + raw["output_tokens"]):
        raise ValueError
    # Absence is not a measured zero, even though the producer defaults it.
    if "cache_write_input_tokens" in data:
        write = checked_counter(data["cache_write_input_tokens"])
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
    thread = canonical_uuid(payload["id"])
    session_value = payload["session_id"] if "session_id" in payload else thread
    session = canonical_uuid(session_value)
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
        parent = canonical_uuid(payload["parent_thread_id"])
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
                    or canonical_uuid(spawn.get("parent_thread_id")) != parent):
                raise ValueError
            kind = "paginated_subagent"
        elif (mode == "legacy" and canonical_uuid(payload["forked_from_id"]) == parent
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
    return identity_digest("codex-header", owner[0], owner[1], source,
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
    turn = checked_text(payload["turn_id"])
    root_value = payload.get("root_turn_id")
    root = turn if root_value is None else checked_text(root_value)
    cwd = payload.get("cwd")
    if cwd is not None:
        cwd = checked_text(cwd)
        if os.name == "nt":
            try:
                windows_absolute_parts(cwd)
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
        model = safe_alias(model)
    return {"turn": turn, "root": root, "cwd": cwd, "model": model,
            "owner": owner}


def _codex_identity(payload):  # vendor-ok: extract the supported input protocol
    thread = canonical_uuid(payload["thread_id"])
    session = canonical_uuid(payload["session_id"])
    turn = checked_text(payload["turn_id"])
    root = checked_text(payload["root_turn_id"])
    response = checked_text(payload["response_id"])
    return thread, session, turn, root, response


def _typed_launch(record, owner, contexts, resolve):  # vendor-ok: source adapter
    """Decode the provider's typed launch event."""
    payload = record["payload"]
    parent = canonical_uuid(payload["sender_thread_id"])
    child = canonical_uuid(payload["new_agent_thread_id"])
    turn = checked_text(payload["turn_id"])
    entry = contexts.get((owner, turn))
    if child == parent or owner != (parent, parent) or not entry or entry[1]["root"] != turn:
        return None
    match = resolve(entry[1].get("cwd"))
    if match is not None:
        proof = (scoped_run_key(NAME, "thread", child),
                 scoped_run_key(NAME, "thread", parent),
                 match["alias"], utc_stamp(record["timestamp"]))
        return proof, (owner, turn), identity_digest(NAME, child)


def _child_header(payload):
    """Identify a child by the metadata inside its validated spawn header."""
    spawn = payload["source"]["subagent"]["thread_spawn"]
    paths = {checked_text(obj["agent_path"]) for obj in (payload, spawn) if "agent_path" in obj}
    if len(paths) != 1:
        raise ValueError
    return identity_digest("task", paths.pop()), utc_stamp(payload["timestamp"])


def _spawn_call(record, context_key, pending_calls, call_results):
    """Decode a function call or its result. Never inspect arguments."""
    payload = record["payload"]
    if not isinstance(payload, dict) or not payload.get("call_id"):
        return
    key = checked_text(payload["call_id"])
    if payload.get("type") == "function_call":
        if key in pending_calls:
            pending_calls[key] = None
        elif payload.get("name") in {"spawn_agent", "collaboration.spawn_agent", "multi_agent.spawn_agent"}:
            if context_key and payload.get("turn_id", context_key[1]) == context_key[1]:
                pending_calls[key] = (context_key, utc_stamp(record["timestamp"]))
    if payload.get("type") != "function_call_output" or not pending_calls.get(key):
        return
    previous = key in call_results
    call_results[key] = None
    turn, start = pending_calls[key]
    raw = payload.get("output")
    if (previous or turn != context_key or payload.get("turn_id", turn[1]) != turn[1]
            or not isinstance(raw, str) or len(raw) > 512):
        return
    data = json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)
    end = utc_stamp(record["timestamp"])
    if (isinstance(data, dict) and set(data) == {"task_name"}
            and parse_utc_instant(start) <= parse_utc_instant(end)):
        call_results[key] = (identity_digest("task", checked_text(data["task_name"])), start, end, identity_digest("call", key))


class Reader(FactReader):
    """Promises:
    - Decode thread replies and launch evidence with separate checks for
      ownership, turn binding and copied history.
    """

    resume_types = {"session_meta", "turn_context", "event_msg", "response_item"}

    def __init__(self, batch):
        """Promises:
        - Start without a verified owner or prior turns and bind only a single source alias.
        """
        super().__init__(batch)
        self.owner = self.active_owner = self.source_header_key = self.parent_header_key = None
        self.fork_metadata = self.native_parent = self.fork_marker = None
        self.fork_parent_header = self.fork_invalid = self.owner_conflict = False
        self.header_eligible = True
        self.creation_remote = None
        self.creation_remote_conflict = False
        self.checkpoint_sequence = []
        self.bindings = []
        self.contexts = {}
        self.context_key = None
        self.pending_calls, self.call_results = {}, {}
        self.headers, self.typed_spawns = set(), set()
        self.source_alias = batch.aliases[0] if len(batch.aliases) == 1 else None

    def resume_record(self, record):
        """Promises:
        - Rebuild session, turn and launch context from allowed metadata.
        """
        if record.get("type") not in {"event_msg", "response_item"}:
            return True
        payload = record.get("payload")
        return isinstance(payload, dict) and payload.get("type") in (
            "collab_agent_spawn_end", "function_call", "function_call_output")

    def invalid_record(self, record):
        """Promises:
        - Invalidate copied-history evidence if a usage record is malformed.
        """
        if record.get("type") == "token_usage_record" and self.fork_metadata is not None:
            self.fork_invalid = True
            self.batch.issues.add("unsupported_fork_boundary")

    def decode(self, record, line_ordinal, *, replay):
        """Promises:
        - Tie direct replies to validated session and turn metadata.
        - Keep copied-history checkpoint amounts separate from billable replies.
        - Collect typed launches, paired calls and child header evidence.
        """
        kind, payload = record.get("type"), record.get("payload")
        if kind == "session_meta":
            self._read_metadata(payload)
        elif (kind == "response_item" and self.batch.approved and self.owner
              and self.owner[0] == self.owner[1]):
            try:
                _spawn_call(record, self.context_key, self.pending_calls, self.call_results)
            except (KeyError, TypeError, ValueError, OverflowError, RecursionError):
                self.batch.issues.add("delegation_proof_unavailable")
        elif kind == "turn_context":
            self._read_context(payload)
        elif (kind == "event_msg" and isinstance(payload, dict)
              and payload.get("type") in {"task_started", "turn_started"}):
            self._read_boundary(payload, line_ordinal)
        elif (kind == "event_msg" and isinstance(payload, dict)
              and payload.get("type") == "collab_agent_spawn_end" and self.batch.approved):
            link = _typed_launch(record, self.owner, self.contexts, self._launch_project)
            if link is not None:
                self.typed_spawns.add(link)
        elif kind == "token_usage_record":
            self._read_usage(record, payload, line_ordinal)
        elif kind == "event_msg" and payload.get("type") == "token_count":
            self.batch.issues.add("legacy_checkpoint_unreconciled")
        elif kind not in {"response_item", "event_msg", "compacted", "world_state"}:
            self.batch.issues.add("unsupported_record")

    def _launch_project(self, cwd):
        project = _codex_project_for(cwd, self.source_alias, self.batch.projects,
                                     self.batch.workdir_maps)
        if project and self.creation_remote in (None, project["remote"]):
            return project

    def _read_metadata(self, payload):
        self.context_key = None
        try:
            candidate_owner, candidate_fork = _codex_header(payload)
        except (ValueError, TypeError, KeyError, AttributeError):
            self.header_eligible = False
            self.fork_invalid = self.fork_invalid or self.fork_metadata is not None
            self.batch.issues.add("unsupported_or_invalid_session_metadata")
            return
        candidate_header_key = _codex_header_key(candidate_owner, payload)
        candidate_parent = None
        if candidate_fork is not None and candidate_fork["kind"] == "paginated_subagent":
            try:
                self.headers.add(_child_header(payload))
            except (KeyError, ValueError, TypeError, OverflowError):
                self.headers.add(None)
            candidate_parent = candidate_fork["parent"]
            candidate_fork = None
        if self.owner is None:
            self.owner = candidate_owner
            self.active_owner = self.owner
            self.fork_metadata = candidate_fork
            self.native_parent = candidate_parent
            self.source_header_key = candidate_header_key
        elif candidate_owner == self.owner:
            if (candidate_fork != self.fork_metadata or candidate_parent != self.native_parent
                    or candidate_header_key != self.source_header_key):
                self.owner_conflict = True
                self.fork_invalid = self.fork_invalid or self.fork_metadata is not None
                self.batch.issues.add("conflicting_session_metadata")
            self.active_owner = self.owner
        elif (self.fork_metadata is not None and self.fork_marker is None
              and candidate_owner == (self.fork_metadata["parent"], self.fork_metadata["parent"])
              and candidate_fork is None):
            if self.parent_header_key is not None and self.parent_header_key != candidate_header_key:
                self.fork_invalid = True
                self.batch.issues.add("conflicting_session_metadata")
                return
            self.active_owner = candidate_owner
            self.parent_header_key = candidate_header_key
            self.fork_parent_header = True
        else:
            self.owner_conflict = True
            self.fork_invalid = self.fork_invalid or self.fork_metadata is not None
            self.batch.issues.add("conflicting_session_metadata")
        git_info = payload.get("git")
        source_remote = None
        if git_info is not None:
            try:
                if not isinstance(git_info, dict):
                    raise ValueError
                raw_remote = git_info.get("repository_url")
                if raw_remote is not None:
                    source_remote = strip_remote(raw_remote)
            except (ValueError, TypeError):
                self.creation_remote_conflict = True
                self.batch.issues.add("project_remote_mismatch")
        if source_remote is not None:
            if self.creation_remote is None:
                self.creation_remote = source_remote
            elif self.creation_remote != source_remote:
                self.creation_remote_conflict = True
                self.batch.issues.add("project_remote_mismatch")

    def _read_context(self, payload):
        self.context_key = None
        context = _codex_context(payload, self.active_owner if self.header_eligible else None,
                                self.source_alias, self.batch.workdir_maps)
        turn = context["turn"]
        normalized = (context["root"], context["cwd"], context["model"], context["owner"])
        self.context_key = (context["owner"], turn)
        previous = self.contexts.get(self.context_key)
        if previous is not None and previous[0] != normalized:
            self.contexts[self.context_key] = None
            self.batch.issues.add("conflicting_turn_context")
        elif self.context_key not in self.contexts:
            self.contexts[self.context_key] = (normalized, context)

    def _read_boundary(self, payload, line_ordinal):
        if self.fork_metadata is not None:
            try:
                marker_turn = checked_text(payload["turn_id"])
                parent_pair = (self.fork_metadata["parent"], self.fork_metadata["parent"])
                if (self.owner != (self.fork_metadata["child"], self.fork_metadata["session"])
                        or self.active_owner not in {self.owner, parent_pair}
                        or self.owner_conflict or not self.header_eligible
                        or self.fork_marker is not None
                        or not self.fork_parent_header
                        or not any(item["role"] == "parent_prefix"
                                   for item in self.checkpoint_sequence)
                        or payload.get("trigger_turn") is False
                        or (parent_pair, marker_turn) in self.contexts):
                    raise ValueError
                self.fork_marker = {"turn": marker_turn, "line": line_ordinal}
                self.active_owner = self.owner
            except (ValueError, TypeError, KeyError):
                self.fork_invalid = True
                self.batch.issues.add("unsupported_fork_boundary")

    def _read_usage(self, record, payload, line_ordinal):
        thread, session, turn, root, response = _codex_identity(payload)
        event_key = identity_digest(NAME, thread, response)
        reasons = set()
        try:
            timestamp = checked_timestamp(record.get("timestamp"))
            time_known = True
        except (ValueError, TypeError, KeyError, OverflowError):
            timestamp, time_known = None, False
        try:
            kinds = _codex_usage(payload["usage"])
        except (ValueError, TypeError, KeyError):
            kinds = unknown_kinds()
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
            self.batch.issues.add("snapshot_conflict")
            turn_snapshot = thread_snapshot = None
            snapshots_valid = False
        context_entry = self.contexts.get(((thread, session), turn))
        context = None if context_entry is None else context_entry[1]
        valid_normal = bool(
            self.fork_metadata is None and not self.owner_conflict and self.header_eligible
            and self.owner == (thread, session) and context is not None
            and context.get("owner") == (thread, session)
            and context.get("turn") == turn and context.get("root") == root
            and (self.native_parent is not None or root == turn))
        parent_pair = (self.fork_metadata["parent"], self.fork_metadata["parent"]) \
            if self.fork_metadata is not None else None
        child_pair = (self.fork_metadata["child"], self.fork_metadata["session"]) \
            if self.fork_metadata is not None else None
        copied_parent = bool(self.fork_metadata is not None and not self.fork_invalid
            and self.fork_parent_header and self.fork_marker is None
            and (thread, session) == parent_pair and context is not None
            and context.get("owner") == parent_pair and root == turn
            and context.get("root") == turn)
        fork_child = bool(self.fork_metadata is not None and not self.fork_invalid
            and self.fork_marker is not None and self.active_owner == self.owner == child_pair
            and (thread, session) == child_pair and turn == self.fork_marker["turn"]
            and context is not None and context.get("owner") == child_pair
            and context.get("turn") == turn and context.get("root") == root)
        if self.fork_metadata is not None and not (copied_parent or fork_child):
            self.fork_invalid = True
            self.batch.issues.add("unsupported_fork_boundary")
        if self.fork_metadata is not None and (not snapshots_valid or kinds == unknown_kinds()):
            self.fork_invalid = True
            self.batch.issues.add("snapshot_conflict" if not snapshots_valid else "invalid_record")
        binding_proven = valid_normal or copied_parent or fork_child
        project = None
        model = context.get("model") if context is not None else None
        if (binding_proven and self.batch.approved
                and context.get("cwd") is not None):
            project = _codex_project_for(context["cwd"], self.source_alias,
                                         self.batch.projects, self.batch.workdir_maps)
            if project is None:
                reasons.add("project_path_unapproved")
        else:
            reasons.add("project_path_unapproved")
        ownership = "proven" if binding_proven else "unknown"
        if not binding_proven:
            reasons.add("conflicting_binding")
        codex_run_key = run_key_from_raw(thread) if binding_proven else None
        codex_run_kind = ("unknown" if codex_run_key is None else
                          "subagent" if self.native_parent is not None else "session")
        candidate = event_record(
            tool=NAME, event_key=event_key, aliases=self.batch.aliases, thread=thread,
            session=session, turn=turn, root=root,
            timestamp=timestamp, time_known=time_known, kinds=kinds,
            ownership=ownership, model=model,
            model_provenance=("selected_context" if model is not None else "unknown"),
            effective_model=None, cache_write_ttl=cache_write_ttl,
            session_digest=(short_session_digest(thread) if binding_proven else None),
            reasons=reasons,
            run_key=codex_run_key, run_kind=codex_run_kind,
            run_scope=scoped_run_key(NAME, "thread", thread) if valid_normal else None)
        self.batch.candidates.append((candidate, line_ordinal))
        self.bindings.append((turn, context, project, binding_proven, fork_child, copied_parent))
        if kinds != unknown_kinds() and snapshots_valid and context is not None:
            self.checkpoint_sequence.append({
                "event_key": event_key,
                "owner_key": identity_digest(NAME, thread),
                "session_key": identity_digest(NAME, session),
                "turn_key": identity_digest(NAME, thread, turn),
                "root_key": identity_digest(NAME, session, root),
                "counter_family_key": identity_digest(
                    "codex-counter-family", identity_digest(NAME, session),
                    identity_digest(NAME, session, root)),
                "ordinal": line_ordinal,
                "parent_ordinal": None,
                "kinds": dict(kinds),
                "turn_snapshot": turn_snapshot,
                "thread_snapshot": thread_snapshot,
                "context_key": identity_digest(context.get("root"), context.get("cwd"),
                                       context.get("model")),
                "role": ("parent_prefix" if copied_parent else
                         "child" if fork_child else "direct"),
            })

    def _finish_bindings(self):
        candidates = []
        for (event, ordinal), binding in zip(self.batch.candidates, self.bindings, strict=True):
            turn, context, project, binding_proven, fork_child, copied_parent = binding
            if copied_parent:
                continue
            current = self.contexts.get((context.get("owner"), turn)) if context is not None else None
            if (self.owner_conflict or not self.header_eligible or context is None
                    or current is None or current[1] != context):
                clear_binding(event)
            elif binding_proven and project is not None:
                if self.creation_remote_conflict or self.creation_remote not in (None, project["remote"]):
                    event["reasons"] = sorted(set(event["reasons"]) | {"project_remote_mismatch"})
                else:
                    event["project_alias"] = project["alias"]
                    event["project_association"] = "current_local_verified"
            if fork_child:
                event.update(ownership="unknown", run_key=None, run_scope=None,
                             delegation=None, run_kind="unknown")
                event["reasons"] = sorted(set(event["reasons"]) | {"conflicting_binding"})
            if self.creation_remote_conflict and project is not None:
                event["project_alias"] = None
                event["project_association"] = "unknown"
                event["reasons"] = sorted(set(event["reasons"]) | {"project_remote_mismatch"})
            candidates.append((event, ordinal))
        self.batch.candidates = candidates

    def _fork_evidence(self, checkpoints):
        if self.fork_metadata is None:
            return None
        child = self.fork_metadata["child"]
        mark = self.fork_marker
        return {
            "contract": HISTORY_CONTRACT,
            "source_aliases": list(self.batch.aliases),
            "child_key": identity_digest(NAME, child),
            "child_run_key": run_key_from_raw(child),
            "parent_key": identity_digest(NAME, self.fork_metadata["parent"]),
            "session_key": identity_digest(NAME, self.fork_metadata["session"]),
            "parent_header": self.fork_parent_header,
            "parent_header_key": self.parent_header_key,
            "invalid": self.fork_invalid or self.owner_conflict or not self.header_eligible,
            "boundary_turn_key": identity_digest(NAME, child, mark["turn"]) if mark else None,
            "boundary_line": mark["line"] if mark else None,
            "direct_record_count": len(checkpoints),
            "parent_prefix": [item for item in checkpoints if item["role"] == "parent_prefix"],
            "child_sequence": [item for item in checkpoints if item["role"] == "child"],
        }

    def _finish_launches(self):
        calls, native_spawns, native_spawn_owners = set(), set(), {}
        if self.header_eligible and not self.owner_conflict and not self.creation_remote_conflict:
            for key, result in self.call_results.items():
                if not result or not self.pending_calls.get(key):
                    continue
                turn_key, _ = self.pending_calls[key]
                entry = self.contexts.get(turn_key)
                if entry and turn_key[0] == self.owner and entry[1]["root"] == turn_key[1]:
                    match = self._launch_project(entry[1]["cwd"])
                    if match:
                        parent = scoped_run_key(NAME, "thread", self.owner[0])
                        calls.add((parent, match["alias"], *result))
            projects = {item["alias"]: item for item in self.batch.projects}
            for proof, turn_key, child_owner_key in self.typed_spawns:
                context = self.contexts.get(turn_key)
                project = projects.get(proof[2])
                if (context is not None and project is not None
                        and self.creation_remote in (None, project["remote"])
                        and _codex_project_for(context[1].get("cwd"), self.source_alias,
                                               self.batch.projects, self.batch.workdir_maps) is project):
                    native_spawns.add(proof)
                    native_spawn_owners[proof[0]] = child_owner_key
        native_parents, native_parent_owners = {}, {}
        if (self.native_parent is not None and self.owner is not None
                and self.header_eligible and not self.owner_conflict):
            child_scope = scoped_run_key(NAME, "thread", self.owner[0])
            native_parents[child_scope] = scoped_run_key(NAME, "thread", self.native_parent)
            native_parent_owners[child_scope] = identity_digest(NAME, self.native_parent)
        child_header = (next(iter(self.headers)) if len(self.headers) == 1 and None not in self.headers
                        and native_parents and not self.creation_remote_conflict else None)
        return {"native_spawns": sorted(native_spawns), "spawn_calls": sorted(calls),
                "native_parents": native_parents, "native_spawn_owners": native_spawn_owners,
                "native_parent_owners": native_parent_owners, "child_header": child_header}

    def finish(self, *, usable):
        """Promises:
        - Return project and ownership bindings only after corroborating the
          final owner, turn context and configured project.
        - Return launch evidence only from a usable batch and a corroborated
          parent turn, paired call or child header as appropriate.
        """
        if self.batch.candidates:
            self._finish_bindings()
        checkpoints = dedupe_checkpoint_sequence(self.checkpoint_sequence) or self.checkpoint_sequence
        evidence = {"checkpoint_sequence": checkpoints,
                    "fork_evidence": self._fork_evidence(checkpoints),
                    "direct_record_count": len(checkpoints),
                    "source_owner_key": identity_digest(NAME, self.owner[0]) if self.owner else None,
                    "source_session_key": identity_digest(NAME, self.owner[1]) if self.owner else None,
                    "source_header_key": self.source_header_key,
                    "source_header_valid": bool(self.owner is not None and self.header_eligible
                                                and not self.owner_conflict),
                    "header_conflict": len(self.headers) > 1}
        if usable:
            evidence.update(self._finish_launches())
        return evidence
