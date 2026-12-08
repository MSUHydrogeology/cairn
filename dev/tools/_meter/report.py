# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The Meter's report: replies and weighted tokens, in plain columns.

``core.py`` hands this file the project aggregate it has just built from the
ledger (``cairn-meter-project/4``); this file only groups and prints it.

Promises:
- Prints counts, tool and model names, tiers and plan names only: no path,
  session identity or conversation text.
- Shows usage with no price as unknown, never as zero.
- Shows the latest session apart from the day; replies in its time span that
  the provider cannot place in a session are counted under a stated reason.
- Counts replies tied to no plan under "outside plans" and says why they are
  untied.
- Prints no ``|`` column, so every line can go through ``encode_display`` unchanged.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

REPORT_SCHEMA = "cairn-meter-report/1"
OUTSIDE_PLANS = "outside plans"

# Coverage reasons that say the reading was careful, not that usage is missing.
_REPORT_BENIGN_REASONS = frozenset({
    "invalid_record", "unsupported_usage_contract", "unsupported_record",
    "unsupported_or_invalid_session_metadata", "conflicting_session_metadata",
    "conflicting_turn_context", "unsupported_fork_boundary", "snapshot_conflict",
    "legacy_checkpoint_unreconciled", "test_command_classification_unknown",
    "timing_identity_unknown", "project_remote_mismatch", "no_supported_usage",
    "fork_parent_unavailable", "capture_gap", "attribution_unavailable",
    "conflicting_binding", "global_completeness_unknown",
    "models_config_missing",
    "resume_failed_file_replaced", "resume_failed_cursor_past_end",
    "resume_failed_not_line_boundary", "resume_failed_digest_mismatch",
})

_UNNAMED_SESSION_REASON = ("the provider names no session for these replies, made during "
                           "this session's time span")
_UNTIED_REASONS = {
    "untied": "no plan step was declared when the reply was made",
    "before_run_tracking": "the reply came before runs were tracked",
}


def report_plan_name(plan):
    """A plan's bare name: ``dev/plans/archive/x.md``, ``dev/plans/x.md`` and ``x`` are one."""
    if not isinstance(plan, str) or not plan:
        return OUTSIDE_PLANS
    name = plan.replace("\\", "/").rsplit("/", 1)[-1]
    if name.endswith(".md"):
        name = name[:-3]
    return name or OUTSIDE_PLANS


def _weight(row):
    total = (row.get("reference_tokens") or {}).get("total")
    if total is None:
        return None
    try:
        value = Decimal(str(total))
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def _blank(**labels):
    return {**labels, "replies": 0, "unknown_kind_replies": 0,
            "_weighted": Decimal(0), "_priced": 0, "unpriced_replies": 0}


def _add(group, row):
    replies = row["events"]
    group["replies"] += replies
    group["unknown_kind_replies"] += row["unknown_events"]
    weight = _weight(row)
    if weight is None:
        group["unpriced_replies"] += replies
    else:
        group["_weighted"] += weight
        group["_priced"] += replies


def _finish(group):
    priced = group.pop("_priced")
    weighted = group.pop("_weighted")
    group["weighted"] = (None if priced == 0 and group["unpriced_replies"] > 0
                         else format(weighted.quantize(Decimal(1)), "f"))
    return group


def _grouped(rows, key, labels):
    groups = {}
    for row in rows:
        k = key(row)
        if k not in groups:
            groups[k] = _blank(**labels(row))
        _add(groups[k], row)
    return [_finish(group) for _, group in sorted(groups.items(), key=lambda item: item[0])]


def build_report(aggregate, notes=()):
    """Group one project aggregate into the report record.

    Promises:
    - Takes the latest day in the aggregate as "the day", so an old ledger never
      shows an empty table.
    - Sums only the rows it is given; a row without a price adds to the reply
      count and to ``unpriced_replies``, never to the weighted total.
    """
    rows = aggregate["aggregates"]
    day = max((row["day"] for row in rows if row["day"]), default=None)
    day_rows = [row for row in rows if day is not None and row["day"] == day]

    def by_tool(row):
        return (row["tool"] or "unknown", row["model"] or "unknown", row["tier"] or "unknown")

    def plan_of(row):
        return report_plan_name(row["plan"] if row["tie_status"] == "tied" else None)

    untied = []
    for status in ("untied", "before_run_tracking"):
        group = _blank(reason=_UNTIED_REASONS[status])
        for row in rows:
            if row["tie_status"] == status:
                _add(group, row)
        if group["replies"]:
            untied.append(_finish(group))
    reasons = aggregate["coverage"]["reasons"]
    session = aggregate.get("session") or {"named": False, "rows": [], "unnamed_rows": []}
    unnamed = _blank(reason=_UNNAMED_SESSION_REASON)
    for row in session["unnamed_rows"]:
        _add(unnamed, row)
    return {
        "schema": REPORT_SCHEMA,
        "project_alias": aggregate["project_alias"],
        "day": day,
        "day_by_tool": _grouped(day_rows, by_tool, lambda row: {
            "tool": row["tool"] or "unknown", "model": row["model"] or "unknown",
            "tier": row["tier"] or "unknown"}),
        "day_by_plan": _grouped(day_rows, plan_of, lambda row: {"plan": plan_of(row)}),
        "all_by_plan": _grouped(rows, plan_of, lambda row: {"plan": plan_of(row)}),
        "session_named": bool(session["named"]),
        "session_by_tool": _grouped(session["rows"], by_tool, lambda row: {
            "tool": row["tool"] or "unknown", "model": row["model"] or "unknown",
            "tier": row["tier"] or "unknown"}),
        "session_unnamed": _finish(unnamed) if unnamed["replies"] else None,
        "untied": untied,
        "coverage": {"global": "unknown",
                     "incomplete": sorted(r for r in reasons if r not in _REPORT_BENIGN_REASONS)},
        "notes": list(notes),
    }


def _number(text):
    return "unknown" if text is None else format(int(text), ",")


def _weighted(group):
    text = _number(group["weighted"])
    return text + "+" if group["unpriced_replies"] and group["weighted"] is not None else text


def _table(title, labels, groups):
    if not groups:
        return [f"{title}: none"]
    cells = [[*(g[name] for name in labels), format(g["replies"], ","), _weighted(g)]
             for g in groups]
    head = [*labels, "replies", "weighted"]
    widths = [max(len(head[i]), *(len(c[i]) for c in cells)) for i in range(len(head))]

    def line(values):
        return "  ".join(v.ljust(widths[i]) if i < len(labels) else v.rjust(widths[i])
                         for i, v in enumerate(values)).rstrip()
    return [title, line(head), *(line(c) for c in cells)]


def render_report(report):
    """Plain text for one report record; one short line per row."""
    out = [f"Meter report for {report['project_alias']}"]
    day = report["day"]
    if day is None:
        out.append("No usage has been recorded for this project yet.")
    else:
        out += ["", *_table(f"Latest day, {day}, by tool, model and tier",
                            ("tool", "model", "tier"), report["day_by_tool"])]
        out += ["", *_table(f"Latest day, {day}, by plan", ("plan",), report["day_by_plan"])]
        out += ["", *_table("All retained days, by plan", ("plan",), report["all_by_plan"])]
    if day is not None:
        if report["session_named"]:
            out += ["", *_table("This session, by tool, model and tier",
                                ("tool", "model", "tier"), report["session_by_tool"])]
        else:
            out += ["", "This session: none of the retained replies names a session"]
        unnamed = report["session_unnamed"]
        if unnamed:
            out.append(f"  not counted above, {unnamed['replies']:,} replies: {unnamed['reason']}")
    if report["untied"]:
        out += ["", "Replies tied to no plan, by reason"]
        out += [f"  {g['replies']:,} replies: {g['reason']}" for g in report["untied"]]
    out.append("")
    incomplete = report["coverage"]["incomplete"]
    out.append("Coverage: unknown overall"
               + (f"; incomplete: {', '.join(incomplete)}" if incomplete else ""))
    out.append("Weighted tokens are about the list price in US dollars times 1,000,000; "
               "unknown means no price; a trailing + means some replies had none.")
    out += [f"Note: {note}" for note in report["notes"]]
    return "\n".join(out) + "\n"
