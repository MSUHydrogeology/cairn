# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate scan reports and Git evidence, then render the public result."""
from __future__ import annotations

import json
import os
import subprocess
import stat
from contextlib import nullcontext
from pathlib import Path
from typing import Any, NamedTuple

from .policy import (
    Degraded, Resolved, _ADAPTER, _AGG_CLEAN, _AGG_DEGRADED, _AGG_FINDINGS, _AGG_INCOMPLETE,
    _CAPABILITY, _CONTRACT, _EVIDENCE_MODE, _PRECEDENCE, _SCHEMA,
)
from .workspace import (
    WindowsInvocation, Workspace, _INVOCATION_LOG_MAX_BYTES, _INVOCATION_LOG_MAX_RECORDS,
    _INVOCATION_RECORD_MAX_BYTES, invocation_bytes, win_private_open,
)
from .git import _ADAPTER_TIMEOUT, _SCAN_TIMEOUT, _WINDOWS_LOG_OPTS, supervised_process


# --- the aggregate -----------------------------------------------------------


def aggregate(results: list[int]) -> int:
    """``20 > 10 > 5 > 0``.  A finding is never hidden by an incomplete
    sibling leg, which is the whole reason this is a precedence and not a
    minimum.

    Promises:
    - Give degraded, findings, incomplete and clean results precedence in that order.
    """
    worst = _AGG_CLEAN
    for result in results:
        if _PRECEDENCE[result] > _PRECEDENCE[worst]:
            worst = result
    return worst


class LegOutcome(NamedTuple):
    """One scan question's answer.  ``result`` is ``None`` for a NOT
    APPLICABLE leg, which contributes nothing to the aggregate.

    Promises:
    - Record one scan leg's outcome, excluding a nonapplicable leg from aggregate status.
    """

    leg: str
    result: int | None
    status: str
    reason: str
    findings: tuple[dict[str, Any], ...] = ()


def escape(value: Any) -> str:
    """Render *value* so it cannot become a terminal control or forge a report
    line.  ``ensure_ascii=True`` escapes C0/C1 controls, newlines, ANSI escapes
    and bidi code points into their ``\\uXXXX`` forms rather than emitting the
    raw byte.

    Promises:
    - Render a value as ASCII JSON without raw terminal controls.
    """
    return json.dumps(value, ensure_ascii=True, sort_keys=True)


# --- the output contract ------------------------------------------------------
_REPORT_MAX_BYTES = 8 * 1024 * 1024
_MAX_FINDINGS = 5000
_STDERR_DIAGNOSTIC_BYTES = 512

#: The **only** fields selected out of an adapter result.  Secret, Match,
#: Author, Email, Message and Date are never selected -- a secrets scanner that
#: harvests secrets into a JSON artifact and a terminal report is the one
#: failure mode in which this module would be strictly worse than not existing.
_SELECTED_FIELDS = ("RuleID", "File", "StartLine", "Commit", "Fingerprint")

#: Fields that must never appear in any sink -- the summary, the human report or
#: the child document.  They are simply never **selected**; their presence in
#: the adapter's own output is ordinary and is not itself a defect.
FORBIDDEN_RESULT_FIELDS = ("Secret", "Match", "Author", "Email", "Message")

#: The subset that ``--redact=100`` is supposed to have emptied.  A live value
#: here means the redaction did not happen, which is a report the runner cannot
#: trust -- distinct from the fields above, which are metadata rather than
#: secrets and are excluded by selection rather than by refusal.
_MUST_BE_REDACTED = ("Secret", "Match")

#: Adapter exit codes this runner has a documented meaning for.  Anything else
#: is DEGRADED: an undocumented exit is not a clean scan.
#:
#: **The adapter overloads exit 1.**  Measured on 8.30.1 darwin/arm64: a clean
#: scan exits ``0``, findings under ``--exit-code 42`` exit ``42``, an invalid
#: ``--timeout`` value exits ``1`` and an unknown flag exits ``126``.  Left at
#: ``1``, a usage error and a findings result are the same code, and the
#: admission ceremony's argv guard can never fire on the case it was written
#: for.  ``_EXIT_FINDINGS`` is the value ``leg_argv`` pins with
#: ``--exit-code``; the two move together or the contract is broken.
_EXIT_NO_FINDINGS = 0
_EXIT_FINDINGS = 42

_REDACTION_MARKER = "REDACTED"
_TRIAGE_FIELD_MAX = 512


def _redaction_is_intact(secret: Any, match: Any) -> bool:
    """``--redact=100`` is requested; for Gitleaks 8.30.1 require
    ``Secret == "REDACTED"`` and a string ``Match`` containing that exact
    marker.  ``Match`` is treated as tainted and discarded wholesale."""
    if not isinstance(secret, str) or secret != _REDACTION_MARKER:
        return False
    if not isinstance(match, str) or _REDACTION_MARKER not in match:
        return False
    return True


def _sanitize_triage_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)[1:-1][:_TRIAGE_FIELD_MAX]


def read_report(path: str) -> list[dict[str, Any]]:
    """Read and validate an adapter report.

    The file's **size is checked before the read**, so an oversized report is
    refused rather than loaded; the parse is the standard library's; the
    result-list shape and field types are validated rather than ``.get()``-ed
    with defaults; and only :data:`_SELECTED_FIELDS` are carried forward.

    Promises:
    - Read the entire bounded adapter report or refuse an oversized or malformed report.
    """
    if not os.path.exists(path):
        raise Degraded(f"the adapter wrote no report at {path!r}")
    try:
        size = os.path.getsize(path)
    except OSError as exc:
        raise Degraded(f"the adapter report is unreadable: {exc}") from None
    if size > _REPORT_MAX_BYTES:
        raise Degraded(
            f"the adapter report is {size} bytes, over the "
            f"{_REPORT_MAX_BYTES}-byte cap; refused without reading it"
        )
    try:
        with open(path, "rb") as handle:
            raw = handle.read(_REPORT_MAX_BYTES + 1)
    except OSError as exc:
        raise Degraded(f"the adapter report could not be read: {exc}") from None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Degraded("the adapter report is not valid UTF-8") from None
    if not text.strip():
        return []
    try:
        doc = json.loads(text)
    except ValueError as exc:
        raise Degraded(f"the adapter report is not valid JSON: {exc}") from None
    if not isinstance(doc, list):
        raise Degraded(
            f"the adapter report is a {type(doc).__name__}, not a result list; "
            f"an unknown shape is degraded, never clean"
        )
    if len(doc) > _MAX_FINDINGS:
        raise Degraded(
            f"the adapter reported {len(doc)} results, over the "
            f"{_MAX_FINDINGS} cap; refused"
        )
    findings: list[dict[str, Any]] = []
    for index, item in enumerate(doc):
        if not isinstance(item, dict):
            raise Degraded(f"adapter result {index} is not an object")
        for field in ("RuleID", "File", "Fingerprint"):
            if not isinstance(item.get(field), str):
                raise Degraded(
                    f"adapter result {index} has no string {field!r}; the "
                    f"result shape is not the one this runner validated"
                )
        if not isinstance(item.get("StartLine"), int) or isinstance(
            item.get("StartLine"), bool
        ):
            raise Degraded(f"adapter result {index} has no integer 'StartLine'")
        if "Commit" in item and item["Commit"] is not None and not isinstance(item["Commit"], str):
            raise Degraded(f"adapter result {index} has a non-string 'Commit'")
        if not _redaction_is_intact(item.get("Secret"), item.get("Match")):
            raise Degraded(
                f"adapter result {index} carries an unredacted secret or missing "
                f"redaction marker; the report is not trustworthy and no finding "
                f"is relayed"
            )
        findings.append({
            "rule": _sanitize_triage_str(item["RuleID"]),
            "path": _sanitize_triage_str(item["File"]),
            "line": item["StartLine"],
            "commit": _sanitize_triage_str(item["Commit"] or ""),
            "fingerprint": _sanitize_triage_str(item["Fingerprint"]),
        })
    return findings


def _diagnostic(raw: bytes) -> str:
    """A **bounded, escaped, opaque** diagnostic.  No child stdout or stderr is
    ever relayed verbatim: forged status text on either stream must not be able
    to read as this runner's own output."""
    return escape(raw[:_STDERR_DIAGNOSTIC_BYTES].decode("utf-8", "replace"))


def classify_leg(
    leg: str, mode: str, returncode: int, report_path: str, stderr: bytes,
) -> LegOutcome:
    """Map one leg's exit code and report onto the aggregate space.

    Reduced mode can reach ``10`` and ``20``; it can **never** reach ``0`` and
    never describes itself as offline-verified.

    **``stderr`` is accepted and deliberately never read.**  Every reason
    below is runner-owned text carrying the numeric exit or signal and nothing
    from the adapter.  ``_diagnostic`` bounds and escapes; it does **not**
    redact, and bounding arbitrary bytes does not make secret material
    non-secret.  Both branches below run *before* ``read_report``, so a relay
    here put unredacted adapter bytes into ``LegOutcome.reason`` and from there
    into the summary JSON, the human report and the child document -- the sinks
    ``FORBIDDEN_RESULT_FIELDS`` exists to close.  The parameter stays so the
    invariant has something to be tested against.

    Promises:
    - Validate the adapter exit and report together and preserve reduced-mode limits.
    """
    if returncode < 0:
        return LegOutcome(leg, _AGG_DEGRADED, "DEGRADED",
                          f"the adapter died on signal {-returncode}; no "
                          f"adapter output is relayed into this record")
    if returncode not in (_EXIT_NO_FINDINGS, _EXIT_FINDINGS):
        return LegOutcome(leg, _AGG_DEGRADED, "DEGRADED",
                          f"the adapter exited {returncode}, which this runner "
                          f"has no documented meaning for; no adapter output "
                          f"is relayed into this record")
    try:
        findings = read_report(report_path)
    except Degraded as exc:
        return LegOutcome(leg, _AGG_DEGRADED, "DEGRADED", str(exc))
    if findings:
        if returncode != _EXIT_FINDINGS:
            return LegOutcome(
                leg, _AGG_DEGRADED, "DEGRADED",
                f"the adapter exited {returncode} while reporting findings; "
                f"the result is not trustworthy",
            )
        return LegOutcome(
            leg, _AGG_FINDINGS, "FINDINGS",
            f"{len(findings)} validated finding(s)", tuple(findings),
        )
    if returncode == _EXIT_FINDINGS:
        return LegOutcome(leg, _AGG_DEGRADED, "DEGRADED",
                          "the adapter signalled findings and reported none; "
                          "the result is not trustworthy")
    if mode == "reduced":
        return LegOutcome(
            leg, _AGG_INCOMPLETE, "INCOMPLETE",
            "no finding, but the adapter version is not admitted on this "
            "platform: reduced provenance cannot report CLEAN, and this run is "
            "not offline-verified",
        )
    return LegOutcome(leg, _AGG_CLEAN, "CLEAN", "no validated finding")


#: The rows the admission matrix measures for **each** subcommand.  The runner
#: depends on the candidate's exit contract -- a findings result and a usage
#: error must be different codes -- so an admission records that contract
#: measured against *this* candidate rather than assumed from its major.  A
#: record missing a row is refused: an incomplete measurement is not a weaker
#: admission, it is no admission.
MATRIX_SCENARIOS = ("clean", "planted_finding", "invalid_argv")

def invocation_log_problem(path: str, invocation_id: str,
                            remote_urls_present: bool,
                            require_log: bool,
                            required_scenario: str | None = None, *,
                            private: WindowsInvocation | None = None) -> str | None:
    """Promises:
    - Identify invalid, incomplete or inconsistent records for the requested run and scenario.
    """
    try:
        raw = invocation_bytes(path, private)
        if os.name != "nt":
            info = os.stat(path, follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
                return "the private Git invocation record permissions changed"
        if len(raw) > _INVOCATION_LOG_MAX_BYTES:
            return "the private Git invocation record exceeds its cap"
        if raw and not raw.endswith(b"\n"):
            return "the private Git invocation record ends with an incomplete row"
        lines = raw[:-1].split(b"\n") if raw else []
        if len(lines) > _INVOCATION_LOG_MAX_RECORDS:
            return "the private Git invocation record exceeds its record cap"
        pending: dict[tuple[str, str, str | None], int] = {}
        operations: list[tuple[str, str, str | None, int | None, str]] = []
        for line in lines:
            if len(line) > _INVOCATION_RECORD_MAX_BYTES:
                return "a private Git invocation record exceeds its record cap"
            def unique_object(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("duplicate key")
                    result[key] = value
                return result
            row = json.loads(line.decode("ascii", "strict"),
                             object_pairs_hook=unique_object)
            if not isinstance(row, dict) or row.get("id") != invocation_id:
                return "a Git invocation record is malformed or belongs to another run"
            source, operation, phase = (row.get("source"), row.get("operation"),
                                        row.get("phase"))
            scenario = row.get("scenario")
            if source not in ("runner", "shim") or not isinstance(operation, str):
                return "a Git invocation record has an unknown source or operation"
            allowed_scenarios = {"production"} | {
                f"{leg}:{name}" for leg in ("current-tree", "history")
                for name in MATRIX_SCENARIOS
            }
            if ((source == "runner" and scenario is not None)
                    or (source == "shim" and scenario not in allowed_scenarios)):
                return "a Git invocation record has an invalid scenario"
            allowed = ({"version", "common-dir", "config", "commit"}
                       if source == "runner" else {"version", "log", "url", "unknown"})
            if operation not in allowed:
                return "a Git invocation record has an unknown operation"
            start_shape = {"id", "source", "operation", "phase"}
            if scenario is not None:
                start_shape.add("scenario")
            if phase == "start" and set(row) == start_shape:
                key = (source, operation, scenario)
                pending[key] = pending.get(key, 0) + 1
            elif phase == "outcome" and pending.get((source, operation, scenario), 0):
                outcome_shape = {"id", "source", "operation", "phase", "state",
                                 "code", "reason"}
                if scenario is not None:
                    outcome_shape.add("scenario")
                if set(row) != outcome_shape:
                    return "a Git invocation outcome has an invalid shape"
                state, code, reason = row["state"], row["code"], row["reason"]
                if state not in ("completed", "failed", "absent"):
                    return "a Git invocation outcome has an unknown state"
                if code is not None and (not isinstance(code, int) or isinstance(code, bool)):
                    return "a Git invocation outcome has an invalid exit code"
                if reason not in ("", "read-failed", "no-remote", "no-commit", "cancelled",
                                  "unsupported-operation", "shim-failed"):
                    return "a Git invocation outcome has an unknown reason"
                operations.append((source, operation, scenario, code, reason))
                key = (source, operation, scenario)
                pending[key] -= 1
                if not pending[key]:
                    del pending[key]
            else:
                return "a Git invocation record is out of order or duplicated"
        if pending:
            return "a Git invocation is missing its terminal record"
    except Exception:
        return "the private Git invocation record is absent, unreadable or malformed"
    if any(operation == "unknown" for _source, operation, _scenario, _code, _reason in operations):
        return "the adapter attempted an unsupported Git operation"
    if any(source == "runner" and reason
           and not (operation == "commit" and reason == "no-commit")
           for source, operation, _scenario, _code, reason in operations):
        return "a runner-owned Git read failed"
    shim = [(operation, scenario, code, reason)
            for source, operation, scenario, code, reason in operations
            if source == "shim"]
    if require_log and not any(op == "log" and scenario == required_scenario
                               and code == 0 and not reason
                               for op, scenario, code, reason in shim):
        return "the required Git history operation did not complete successfully"
    for operation, _scenario, code, reason in shim:
        if operation == "version" and (code != 0 or reason):
            return "the Git version operation failed"
        if operation == "log" and (code != 0 or reason):
            return "the Git history operation failed"
        if operation == "url":
            if code == 0 and not reason:
                continue
            if (code == 128 and reason == "no-remote"
                    and not remote_urls_present):
                continue
            return "the Git remote URL operation failed"
    return None


def invocation_labels(path: str, invocation_id: str, *,
                       private: WindowsInvocation | None = None) -> list[str]:
    """Return source-owned operation labels, without any argv or remote data.

    Promises:
    - Return sorted operation labels from the private record for this invocation.
    """
    raw = invocation_bytes(path, private)
    labels = {
        f"{row['source']}:{row['operation']}"
        for line in raw.splitlines()
        for row in (json.loads(line.decode("ascii", "strict")),)
        if row.get("phase") == "outcome" and row.get("id") == invocation_id
    }
    return sorted(labels)


#: The history leg's fixed ``--log-opts``.  ``--text`` defeats a tracked
#: ``.gitattributes`` ``binary`` rule that otherwise made a committed token
#: invisible; ``--no-textconv`` and ``--no-ext-diff`` keep Git diff drivers from
#: extending the scan into executable helpers.
_LOG_OPTS = "--all --full-history --text --no-textconv --no-ext-diff"


def leg_argv(
    exe: Resolved, leg: str, target: Path, work: Workspace,
) -> tuple[list[str], str]:
    """The **runner-owned** argv for one leg, and that leg's report path.

    The policy contributes **no** argv element, ever.  Every path the adapter
    is told to read or write is off-tree.

    Promises:
    - Return fixed scanner arguments and a private report path for one leg.
    """
    report = os.path.join(work.report_dir, f"{leg}.json")
    argv = [exe.resolved, "dir" if leg == "current-tree" else "git", str(target)]
    if leg == "history":
        argv += ["--log-opts", " ".join(_WINDOWS_LOG_OPTS) if os.name == "nt" else _LOG_OPTS]
    else:
        # The current-tree leg does not follow symlinks, and adds no
        # .gitignore filter: a .gitignore'd ordinary file is still scanned.
        argv += ["--follow-symlinks=false"]
    argv += [
        "--config", work.config,
        "--gitleaks-ignore-path", work.ignore,
        "--ignore-gitleaks-allow",
        "--redact=100",
        "--no-color",
        "--no-banner",
        "--report-format", "json",
        "--report-path", report,
        "--max-archive-depth=0",
        "--max-decode-depth=0",
        # A findings exit outside every code the adapter chooses on its own,
        # so a usage error stays distinguishable from a findings result.
        "--exit-code", str(_EXIT_FINDINGS),
        # Integer seconds, no suffix: the adapter declares ``--timeout int ...
        # in seconds`` and refuses a suffixed value with a ParseInt error,
        # writing no report -- measured on 8.30.1.
        f"--timeout={_ADAPTER_TIMEOUT}",
    ]
    return argv, report


def run_legs(context: dict[str, Any]) -> list[LegOutcome]:
    """Execute the adapter's legs and classify each one.

    Promises:
    - Supervise and classify the requested scans, degrading failures and invalid Git evidence.
    """
    exe: Resolved = context["adapter"]
    target: Path = context["target"]
    env: dict[str, str] = context["env"]
    mode: str = context["mode"]
    private = context.get("windows_private")
    relay = context.get("windows_relay")
    if relay is not None:
        if private is not None and private != relay.private:
            raise Degraded("the Windows relay and reports have different private workspaces")
        private = relay.private
    legs: list[LegOutcome] = []
    for leg, argv, report in context["legs"]:
        try:
            hold_report_dir = nullcontext()
            if private is not None:
                hold_report_dir = win_private_open(
                    Path(report).parent, target=target, directory=True,
                    protected_root=private.root)
            with hold_report_dir:
                if relay is not None:
                    proc = supervised_process(
                        argv, exe, target, env, context["cwd"], _SCAN_TIMEOUT, windows_relay=relay)
                else:
                    proc = supervised_process(
                        argv, exe, target, env, context["cwd"], _SCAN_TIMEOUT,
                        context.get("git_shim"), context.get("git_interpreter"))
                hold_report = nullcontext()
                if private is not None and proc.returncode in (_EXIT_NO_FINDINGS, _EXIT_FINDINGS):
                    hold_report = win_private_open(
                        report, target=target, directory=False, protected_root=private.root)
                with hold_report:
                    outcome = classify_leg(leg, mode, proc.returncode, report, proc.stderr or b"")
        except Degraded as exc:
            legs.append(LegOutcome(
                leg, _AGG_DEGRADED, "DEGRADED", str(exc),
            ))
            continue
        except (OSError, subprocess.SubprocessError) as exc:
            legs.append(LegOutcome(leg, _AGG_DEGRADED, "DEGRADED",
                                   f"adapter invocation failed: {exc}"))
            continue
        legs.append(outcome)
    record = context.get("invocation_log")
    invocation_id = context.get("invocation_id")
    if record and invocation_id:
        problem = invocation_log_problem(
            record, invocation_id, bool(context.get("remote_urls_present")),
            bool(context.get("require_log")),
            context.get("required_scenario", "production"),
            private=private,
        )
        if problem:
            return [LegOutcome(row.leg, _AGG_DEGRADED, "DEGRADED", problem)
                    for row in legs]
    return legs


def summarize(
    target: Path,
    policy_path: Path,
    legs: list[LegOutcome],
    mode: str | None,
    mode_reason: str,
    adapter_facts: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The deterministic summary.  The human report is a rendering of *this*
    validated structure and never of scanner text.

    Promises:
    - Build the deterministic summary without exposing private raw findings.
    """
    scored = [leg.result for leg in legs if leg.result is not None]
    return {
        "schema": _SCHEMA,
        "capability": _CAPABILITY,
        "contract": _CONTRACT,
        "evidence_mode": _EVIDENCE_MODE,
        "adapter": _ADAPTER,
        "target": str(target),
        "policy": str(policy_path),
        "mode": mode,
        "mode_reason": mode_reason,
        "adapter_facts": dict(adapter_facts or {}),
        "legs": [
            {
                "leg": leg.leg,
                "result": leg.result,
                "status": leg.status,
                "reason": leg.reason,
                "finding_count": len(leg.findings),
            }
            for leg in legs
        ],
        "result": aggregate(scored),
        "residuals": list(RESIDUALS),
    }


#: Residuals printed with every run.  A residual that lives only in a doctrine
#: file an adopter may never open is a shelf artifact.
RESIDUALS = (
    "This is a tripwire on a trusted checkout, not a proof and not a reviewer "
    "for untrusted changes.",
    "Host executables are validated for shape and containment, never for "
    "provenance: v1 does not authenticate them.",
    "The pre-execution screens (candidate ignore file, repository-local "
    "configuration) are snapshots; a same-user delete/create race between the "
    "screen and execution is accepted, not closed.",
    "The repository-local configuration screen bounds configuration only, and "
    "the counted Git config keys are defence in depth over the keys they name "
    "-- not a boundary.",
)


def render_report(summary: dict[str, Any]) -> str:
    """Render the validated summary.  Every interpolated string goes through
    ``escape``; no child stdout or stderr is ever relayed.

    Promises:
    - Render the public summary with escaped text and no raw child output.
    """
    lines = [
        f"[portable] adapter={_ADAPTER} mode={escape(summary['mode'])}",
        f"[portable] target={escape(summary['target'])}",
        f"[portable] mode-reason: {escape(summary['mode_reason'])}",
    ]
    for name in sorted(summary["adapter_facts"]):
        lines.append(
            f"[portable] fact {name}={escape(summary['adapter_facts'][name])}"
        )
    for leg in summary["legs"]:
        status = leg["status"]
        result = "n/a" if leg["result"] is None else str(leg["result"])
        lines.append(
            f"[portable] leg={escape(leg['leg'])} status={status} "
            f"result={result} reason={escape(leg['reason'])}"
        )
        if leg["finding_count"]:
            lines.append(
                f"[portable]   finding_count={leg['finding_count']}"
            )
    for residual in summary["residuals"]:
        lines.append(f"[portable] residual: {residual}")
    lines.append(f"[portable] aggregate={summary['result']}")
    return "\n".join(lines)


def child_document(summary: dict[str, Any]) -> dict[str, Any]:
    """The ``security-verification`` child document -- one bounded strict-UTF-8
    JSON document, with ``details`` under its own bounded schema.

    Promises:
    - Return the bounded JSON-compatible child result with its existing schema and identity.
    """
    return {
        "schema": _SCHEMA,
        "capability": _CAPABILITY,
        "contract": _CONTRACT,
        "evidence_mode": _EVIDENCE_MODE,
        "result": summary["result"],
        "details": {
            "adapter": summary["adapter"],
            "mode": summary["mode"],
            "mode_reason": summary["mode_reason"],
            "legs": [
                {
                    "leg": leg["leg"],
                    "result": leg["result"],
                    "status": leg["status"],
                    "reason": leg["reason"],
                    "finding_count": leg["finding_count"],
                }
                for leg in summary["legs"]
            ],
        },
    }
