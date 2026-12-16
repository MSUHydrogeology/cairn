# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate child evidence and report the most severe result."""

from __future__ import annotations

import json
from typing import Any

from .registry import CLEAN, DEGRADED, FINDINGS, INCOMPLETE, RegistryEntry

_AGGREGATE_LABELS: dict[int, str] = {
    CLEAN: "CLEAN", INCOMPLETE: "INCOMPLETE",
    FINDINGS: "FINDINGS", DEGRADED: "DEGRADED",
}
_AGGREGATE_EXIT: dict[str, int] = {v: k for k, v in _AGGREGATE_LABELS.items()}

_SCHEMA = "cairn.security_verification.dispatcher/v1"

#: Words a NOT_APPLICABLE (or any no-coverage) rendering must never contain
#: the absence of evidence must never read as a passing check.
_FORBIDDEN_COVERAGE_WORDS = (
    "CLEAN", "secure", "passed security", "no vulnerabilities", "verified",
)

#: Control characters kept verbatim when rendering a leg's ``detail`` text
#: TAB, LF. Everything else in C0/DEL/C1 is rendered as ``\xNN``, so a
#: crafted child ``details`` string cannot forge a terminal control sequence
#: (cursor moves, line erasure, OSC-8 hyperlinks) into the operator's
#: terminal. This sanitizes control characters only; it never truncates,
#: rewrites, or re-encodes the text, and it is the ONLY channel a child's
#: text ever reaches the report through -- raw stdout/stderr bytes are never
#: relayed, at any aggregate level.
_CONTROL_KEEP = frozenset((0x09, 0x0A))

#: The child result JSON's exact, closed key set (the "unknown extra key"
#: row + the missing-key row, checked as a single set-equality assertion).
_REQUIRED_CHILD_KEYS = frozenset(
    {"schema", "capability", "contract", "evidence_mode", "result",
     "details"})


def safe_render(text: str) -> str:
    """Neutralize C0 (except TAB/LF) / DEL / C1 control characters in text
    that reaches the operator's terminal or the JSON report.

    Promises:
    - Escape terminal control characters except tab and line feed.
    """
    out: list[str] = []
    for ch in text:
        cp = ord(ch)
        if cp in _CONTROL_KEEP:
            out.append(ch)
        elif cp < 0x20 or cp == 0x7F or 0x80 <= cp <= 0x9F:
            out.append(f"\\x{cp:02x}")
        else:
            out.append(ch)
    return "".join(out)


# ---------------------------------------------------------------------------
# Child result validation -- strict UTF-8, strict JSON,
# closed key set, exact identity match against the registry entry, and the
# process-exit / declared-result agreement.
# ---------------------------------------------------------------------------

def _decode_strict(raw: bytes) -> str | None:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _parse_child_object(text: str) -> dict[str, Any] | None:
    try:
        obj = json.loads(text)
    except (ValueError, RecursionError):
        return None
    return obj if isinstance(obj, dict) else None


def degraded_leg(entry: RegistryEntry, reason: str, *,
                   child_launched: bool,
                   runner_digest: str | None = None,
                   policy: dict[str, Any] | None = None) -> dict[str, Any]:
    """Promises:
    - Report unusable evidence with escaped detail and the known launch
      and binding information.
    """
    return {
        "module_id": entry.module_id, "aggregate": DEGRADED,
        "aggregate_label": "DEGRADED", "detail": safe_render(reason),
        "evidence_mode": entry.evidence_mode,
        "child_launched": child_launched,
        "runner_digest": runner_digest, "policy": policy,
    }


def validate_reply(entry: RegistryEntry, result, out_bytes: bytes,
                   runner_digest: str, policy_report: dict[str, Any] | None) -> dict[str, Any]:
    """Promises:
    - Return a report for the registered check using the parent's digest and policy.
    - Degrade on failed cleanup, limits, malformed evidence, identity mismatch,
      or disagreement between the declared result and the process exit.
    - Escape detail and never relay raw streams.
    """
    code = result.returncode
    if not result.cleanup_ok or result.reason == "process-or-cleanup-incomplete":
        return degraded_leg(entry, "child cleanup incomplete", child_launched=True,
                             runner_digest=runner_digest, policy=policy_report)
    if result.reason == "timeout":
        return degraded_leg(entry, "child timed out", child_launched=True,
                              runner_digest=runner_digest,
                              policy=policy_report)
    if result.reason == "overflow":
        return degraded_leg(
            entry, "child output exceeded the byte cap", child_launched=True,
            runner_digest=runner_digest, policy=policy_report)

    text = _decode_strict(out_bytes)
    if text is None:
        return degraded_leg(
            entry, "child stdout is not valid UTF-8", child_launched=True,
            runner_digest=runner_digest, policy=policy_report)
    obj = _parse_child_object(text)
    if obj is None:
        return degraded_leg(
            entry, "child stdout is not a single valid JSON object",
            child_launched=True, runner_digest=runner_digest,
            policy=policy_report)

    if set(obj) != _REQUIRED_CHILD_KEYS:
        extra = sorted(set(obj) - _REQUIRED_CHILD_KEYS)
        missing = sorted(_REQUIRED_CHILD_KEYS - set(obj))
        return degraded_leg(
            entry,
            f"child result schema mismatch (extra={extra}, "
            f"missing={missing})",
            child_launched=True, runner_digest=runner_digest,
            policy=policy_report)

    id_checks = (
        ("schema", entry.child_schema_version),
        ("capability", entry.module_id),
        ("contract", entry.capability_contract_version),
        ("evidence_mode", entry.evidence_mode),
    )
    for key, expected in id_checks:
        if obj.get(key) != expected:
            return degraded_leg(
                entry, f"child {key} does not match the registry entry",
                child_launched=True, runner_digest=runner_digest,
                policy=policy_report)

    result = obj.get("result")
    details = obj.get("details")
    if not isinstance(result, str) or \
            result not in entry.result_to_aggregate_mapping:
        return degraded_leg(
            entry, "child result is not a recognized state",
            child_launched=True, runner_digest=runner_digest,
            policy=policy_report)
    if not isinstance(details, str):
        return degraded_leg(
            entry, "child details is not a string", child_launched=True,
            runner_digest=runner_digest, policy=policy_report)

    expected_exit, aggregate = entry.result_to_aggregate_mapping[result]
    if code not in entry.accepted_process_exits or code != expected_exit:
        return degraded_leg(
            entry, f"child exit code and declared result disagree "
            f"(exit={code!r}, result={result!r})",
            child_launched=True, runner_digest=runner_digest,
            policy=policy_report)

    return {
        "module_id": entry.module_id, "aggregate": aggregate,
        "aggregate_label": _AGGREGATE_LABELS[aggregate],
        "detail": safe_render(details),
        "evidence_mode": entry.evidence_mode, "child_launched": True,
        "runner_digest": runner_digest, "policy": policy_report,
    }


# ---------------------------------------------------------------------------
# Aggregation + report assembly
# ---------------------------------------------------------------------------

def build_report(legs: list[dict[str, Any]]) -> dict[str, Any]:
    """Promises:
    - Report each evaluated check and the most severe aggregate tier.
    """
    aggregate = max((leg["aggregate"] for leg in legs), default=CLEAN)
    return {
        "schema": _SCHEMA,
        "status": "evaluated",
        "ok": aggregate == CLEAN,
        "aggregate": _AGGREGATE_LABELS[aggregate],
        "evidence_count": len(legs),
        "legs": legs,
        "reason": "",
    }


def _not_applicable_report(reason: str) -> dict[str, Any]:
    return {
        "schema": _SCHEMA,
        "status": "not_applicable",
        "ok": True,
        "aggregate": "NOT_APPLICABLE",
        "evidence_count": 0,
        "legs": [],
        "reason": reason,
    }


def print_not_applicable(reason: str) -> int:
    """Promises:
    - Print an empty selection and its reason without claiming coverage. Return 0.
    """
    print("NOT APPLICABLE: no selected local security capability")
    print(json.dumps(_not_applicable_report(reason), sort_keys=True))
    return 0


def print_result(report: dict[str, Any]) -> int:
    """Promises:
    - Print the human and JSON reports and return the aggregate exit code.
    """
    print(f"{report['aggregate']}: {report['evidence_count']} capability "
          "leg(s) evaluated")
    for leg in report["legs"]:
        print(f"  [{leg['aggregate_label']}] {leg['module_id']}: "
              f"{leg.get('detail', '')}")
    print(json.dumps(report, sort_keys=True))
    return _AGGREGATE_EXIT[report["aggregate"]]
