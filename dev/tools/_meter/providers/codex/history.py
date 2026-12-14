# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate and reconcile saved copied-history proofs and checkpoint sequences."""

from __future__ import annotations

import json
import re

from ...core.config import (
    MAX_COUNTER,
    MAX_RETAINED_EVENTS,
    checked_counter,
    identity_digest,
    safe_alias,
    unsigned64,
)
from ...core.pricing import _EVENT_KIND_NAMES


HISTORY_CONTRACT = "codex-copied-legacy/1"

_LINEAGE_SEQUENCE_FIELDS = {
    "event_key", "owner_key", "session_key", "turn_key", "root_key",
    "counter_family_key", "ordinal", "parent_ordinal", "kinds",
    "turn_snapshot", "thread_snapshot", "context_key",
}
_LINEAGE_PROOF_FIELDS = {
    "contract", "source_alias", "child_file_key", "child_generation",
    "child_dev", "child_ino", "child_offset", "child_line", "parent_cursors",
    "parent_key", "child_key", "session_key", "root_key", "boundary_turn_key",
    "parent_header_key", "counter_family_key", "boundary_line",
    "direct_record_count", "parent_prefix", "parent_terminal",
    "child_sequence",
    "child_event_keys",
}
_LINEAGE_FIELDS = {"lineage_key", "state", "proofs", "reasons"}


def _validate_lineage_sequence(sequence):
    if not isinstance(sequence, list) or not sequence or len(sequence) > MAX_RETAINED_EVENTS:
        raise ValueError
    for item in sequence:
        if not isinstance(item, dict) or set(item) != _LINEAGE_SEQUENCE_FIELDS:
            raise ValueError
        for key in ("event_key", "owner_key", "session_key", "turn_key",
                    "root_key", "counter_family_key", "context_key"):
            if not isinstance(item[key], str) or not re.fullmatch(r"[0-9a-f]{64}", item[key]):
                raise ValueError
        checked_counter(item["ordinal"])
        if item["parent_ordinal"] is not None:
            checked_counter(item["parent_ordinal"])
        for vector_name in ("kinds", "turn_snapshot", "thread_snapshot"):
            vector = item[vector_name]
            if not complete_vector(vector):
                raise ValueError
    event_keys = [item["event_key"] for item in sequence]
    if len(event_keys) != len(set(event_keys)):
        raise ValueError


def _validate_lineage_proof(proof):
    if not isinstance(proof, dict) or set(proof) != _LINEAGE_PROOF_FIELDS:
        raise ValueError
    if proof["contract"] != HISTORY_CONTRACT:
        raise ValueError
    safe_alias(proof["source_alias"])
    for name in ("child_file_key", "parent_key", "child_key", "session_key",
                 "root_key", "parent_header_key", "counter_family_key",
                 "boundary_turn_key"):
        if not isinstance(proof[name], str) or not re.fullmatch(r"[0-9a-f]{64}", proof[name]):
            raise ValueError
    for name in ("child_dev", "child_ino", "child_generation",
                 "child_offset", "child_line", "boundary_line",
                 "direct_record_count"):
        (unsigned64 if name in {"child_dev", "child_ino"} else checked_counter)(proof[name])
    parents = proof["parent_cursors"]
    if (not isinstance(parents, list) or not parents
            or parents != sorted(parents, key=lambda item: item.get("file_key", ""))):
        raise ValueError
    for parent in parents:
        if not isinstance(parent, dict) or set(parent) != {
                "file_key", "dev", "ino", "generation", "offset", "line"}:
            raise ValueError
        if not isinstance(parent["file_key"], str) or not re.fullmatch(
                r"[0-9a-f]{64}", parent["file_key"]):
            raise ValueError
        for name in ("dev", "ino"):
            unsigned64(parent[name])
        for name in ("generation", "offset", "line"):
            checked_counter(parent[name])
    _validate_lineage_sequence(proof["parent_prefix"])
    _validate_lineage_sequence(proof["child_sequence"])
    if len(proof["parent_prefix"]) + len(proof["child_sequence"]) > MAX_RETAINED_EVENTS:
        raise ValueError
    if proof["parent_terminal"] != proof["parent_prefix"][-1]:
        raise ValueError
    if any(parent["file_key"] == proof["child_file_key"] for parent in parents):
        raise ValueError
    child_keys = sorted(item["event_key"] for item in proof["child_sequence"])
    if proof["child_event_keys"] != sorted(set(proof["child_event_keys"])) \
            or proof["child_event_keys"] != child_keys:
        raise ValueError
    if any(item["owner_key"] != proof["parent_key"]
           or item["session_key"] != proof["session_key"]
           for item in proof["parent_prefix"]):
        raise ValueError
    if any(item["parent_ordinal"] is None for item in proof["parent_prefix"]):
        raise ValueError
    if any(item["parent_ordinal"] is not None for item in proof["child_sequence"]):
        raise ValueError
    if any(item["owner_key"] != proof["child_key"]
           or item["session_key"] != proof["session_key"]
           or item["root_key"] != proof["root_key"]
           or item["turn_key"] != proof["boundary_turn_key"]
           for item in proof["child_sequence"]):
        raise ValueError
    if proof["counter_family_key"] != identity_digest(
            "codex-counter-family", proof["session_key"], proof["root_key"]):
        raise ValueError
    if proof["parent_terminal"]["counter_family_key"] != proof["counter_family_key"]:
        raise ValueError
    if any(item["counter_family_key"] != identity_digest(
            "codex-counter-family", item["session_key"], item["root_key"])
           for item in proof["parent_prefix"] + proof["child_sequence"]):
        raise ValueError
    baseline = proof["parent_terminal"]["thread_snapshot"]
    running = {name: 0 for name in _EVENT_KIND_NAMES}
    for item in proof["child_sequence"]:
        running = add_vectors(running, item["kinds"])
        if item["turn_snapshot"] != running:
            raise ValueError
        if item["thread_snapshot"] != add_vectors(baseline, running):
            raise ValueError


def _lineage_semantics(proof):
    return {key: proof[key] for key in (
        "contract", "parent_key", "child_key", "session_key", "root_key",
        "parent_header_key", "counter_family_key", "boundary_turn_key",
        "parent_prefix", "parent_terminal",
        "child_sequence", "child_event_keys")}


def _proof_only_gained_turns(old, new):
    """True when `new` is `old` plus later child turns and nothing else changed."""
    before, after = old["child_sequence"], new["child_sequence"]
    rest = {key for key in _lineage_semantics(old)
            if key not in {"child_sequence", "child_event_keys"}}
    return (len(after) > len(before) and after[:len(before)] == before
            and all(old[key] == new[key] for key in rest))


def merge_lineage_history(retained, incoming, conflicts=()):
    """Promises:
    - Merge corroborated proofs, retain conflicting history and mark disputed children.
    """
    history = {item["lineage_key"]: {
        "lineage_key": item["lineage_key"], "state": item["state"],
        "proofs": [dict(proof) for proof in item["proofs"]],
        "reasons": list(item["reasons"]),
    } for item in retained}
    for proof in incoming:
        _validate_lineage_proof(proof)
        key = identity_digest("codex-lineage", proof["child_key"])
        prior = history.get(key)
        if prior is None:
            history[key] = {"lineage_key": key, "state": "verified",
                            "proofs": [proof], "reasons": []}
            continue
        if any(_lineage_semantics(old) == _lineage_semantics(proof)
               for old in prior["proofs"]):
            continue
        if (prior["state"] == "verified" and len(prior["proofs"]) == 1
                and _proof_only_gained_turns(prior["proofs"][0], proof)):
            prior["proofs"] = [proof]
            continue
        if not any(old == proof for old in prior["proofs"]):
            prior["proofs"].append(proof)
        prior["proofs"].sort(key=lambda item: identity_digest(json.dumps(
            item, sort_keys=True, separators=(",", ":"))))
        prior["state"] = "conflicting"
        prior["reasons"] = ["conflicting_binding"]
    for key in conflicts:
        prior = history.get(key)
        if prior is not None:
            prior["state"] = "conflicting"
            prior["reasons"] = ["conflicting_binding"]
    return [history[key] for key in sorted(history)]


def validate_lineage(lineage):
    """Promises:
    - Refuse saved copied-history evidence whose proofs, identity or state disagree.
    """
    if not isinstance(lineage, dict) or set(lineage) != _LINEAGE_FIELDS:
        raise ValueError
    if (not isinstance(lineage["lineage_key"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", lineage["lineage_key"])
            or not isinstance(lineage["proofs"], list) or not lineage["proofs"]
            or not isinstance(lineage["reasons"], list)
            or lineage["reasons"] != sorted(set(lineage["reasons"]))
            or any(reason not in {"conflicting_binding"} for reason in lineage["reasons"])):
        raise ValueError
    for proof in lineage["proofs"]:
        _validate_lineage_proof(proof)
        if lineage["lineage_key"] != identity_digest("codex-lineage", proof["child_key"]):
            raise ValueError
    expected = ("verified" if len(lineage["proofs"]) == 1 and not lineage["reasons"]
                else "conflicting")
    if lineage["state"] != expected:
        raise ValueError


def fork_sequence_identity(item):
    """Promises:
    - Return the evidence fields identifying one copied checkpoint.
    """
    return {key: item[key] for key in (
        "event_key", "owner_key", "session_key", "turn_key", "root_key",
        "counter_family_key", "ordinal", "parent_ordinal",
        "kinds", "turn_snapshot", "thread_snapshot", "context_key")}


def fork_sequence_compare(item):
    """Promises:
    - Return checkpoint identity without its position in either log.
    """
    identity = fork_sequence_identity(item)
    identity.pop("ordinal")
    identity.pop("parent_ordinal")
    return identity


def complete_vector(value):
    """Promises:
    - Accept a bounded usage vector with at least one measured token kind.
    """
    return (isinstance(value, dict) and set(value) == set(_EVENT_KIND_NAMES)
            and any(value[name] is not None for name in _EVENT_KIND_NAMES)
            and all(item is None or (type(item) is int and 0 <= item <= MAX_COUNTER)
                    for item in value.values()))


def add_vectors(left, right):
    """Promises:
    - Add usage counts by kind, preserving unknowns and refusing overflow.
    """
    result = {name: (None if left[name] is None or right[name] is None
                     else left[name] + right[name]) for name in _EVENT_KIND_NAMES}
    if any(value is not None and value > MAX_COUNTER for value in result.values()):
        raise ValueError
    return result


def dedupe_checkpoint_sequence(sequence):
    """Promises:
    - Keep the first agreeing checkpoint per event, refusing conflicting repeats.
    """
    unique, seen = [], {}
    for item in sequence:
        prior = seen.get(item["event_key"])
        if prior is None:
            seen[item["event_key"]] = item
            unique.append(item)
        elif fork_sequence_compare(prior) != fork_sequence_compare(item):
            return None
    return unique


def checkpoint_sequence_matches_direct(sequence):
    """Promises:
    - Check that both thread and turn counters agree with direct usage.
    """
    thread_total = {name: 0 for name in _EVENT_KIND_NAMES}
    turn_totals = {}
    try:
        for item in sequence:
            thread_total = add_vectors(thread_total, item["kinds"])
            turn_total = turn_totals.setdefault(
                item["turn_key"], {name: 0 for name in _EVENT_KIND_NAMES})
            turn_total = add_vectors(turn_total, item["kinds"])
            turn_totals[item["turn_key"]] = turn_total
            if item["thread_snapshot"] != thread_total or item["turn_snapshot"] != turn_total:
                return False
    except (KeyError, TypeError, ValueError):
        return False
    return bool(sequence)
