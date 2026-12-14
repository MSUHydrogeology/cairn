# SPDX-License-Identifier: MIT
"""Candidate leads from bounded Python discovery facts."""
from __future__ import annotations

from typing import Any


def discover(result: dict[str, Any], sources: dict[str, dict[str, Any]]) -> None:
    """Annotate the scan with leads and gaps.

    Promises:
    - Identify private module-level functions and classes without an exact
      name, attribute or import match in the scanned Python.
    - Flag string matches and decorators for inspection as possible indirect uses.
    - Keep possible and inferred caller evidence for manual inspection.
    - Identify evidence gaps by path and report incomplete coverage when a
      source lacks analysis, a separate tree is omitted or a wildcard import
      leaves names unresolved. Keep Markdown and reStructuredText in the
      inventory without treating prose as missing source.
    """
    references = {name for source in sources.values() for name in source["references"]}
    indirect = {name for source in sources.values() for name in source["indirect"]}
    candidates = []
    possible_uses = []
    callers = {}
    evidence = result.get("caller_evidence", {})
    for caller in evidence.get("callers", ()):
        callers.setdefault((caller["path"], caller["name"]), set()).add(caller["kind"])
    gaps = [
        {"path": row["path"], "language": row["language"],
         "reason": ("no discovery reader for this file type" if row["analysis"] == "unsupported"
                    else "Python reference analysis did not finish")}
        for row in result["files"] if row["analysis"] != "parsed"
        and row["language"] not in {"md", "markdown", "rst"}
    ]
    gaps.extend({"path": row["path"], "reason": row["reason"]}
                for row in result["omissions"] if row["reason"].startswith("separate tree"))
    gaps.extend({"path": row["path"], "reason": row["kind"], "targets": row["targets"]}
                for row in evidence.get("gaps", ()) if row["kind"] != "outside-index")
    for path, source in sorted(sources.items()):
        if source["wildcard_import"]:
            gaps.append({"path": path, "reason": "wildcard import names could not be resolved"})
        for definition in source["private"]:
            name = definition["name"]
            relations = callers.get((path, name), set())
            if name in references or "resolved" in relations:
                continue
            row = {key: definition[key] for key in ("name", "kind", "line")}
            row["path"] = path
            reasons = []
            if definition["decorated"]:
                reasons.append("decorator may register this definition")
            if name in indirect:
                reasons.append("name appears as a string in scanned Python")
            if relations:
                reasons.append("shared source analysis found a possible caller")
            if reasons:
                possible_uses.append({**row, "reasons": reasons})
            else:
                candidates.append({**row, "reason": "no exact reference found in scanned Python"})
    result.update(
        candidates=candidates, possible_indirect_uses=possible_uses, evidence_gaps=gaps,
        limits=["Exact name matches can refer to a different definition.",
                "Computed names, runtime registrations and callers outside the scan may be missed.",
                "Confirm each candidate by inspection before proposing a removal."],
    )
    if gaps:
        result["status"] = "incomplete"
