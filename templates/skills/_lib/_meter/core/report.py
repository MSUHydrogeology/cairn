# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The Meter's report: replies and weighted tokens, in plain columns.

``summary.py`` hands this file the project aggregate it has just built from the
ledger (``cairn-meter-project/4``); this file only groups and prints it.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from ..providers import TOOLS, inferred_project_reasons, unattributed_reason
from .config import session_kernel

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
    "models_config_missing", "retained_recovery_partial",
    "resume_failed_file_replaced", "resume_failed_cursor_past_end",
    "resume_failed_not_line_boundary", "resume_failed_digest_mismatch",
})

_UNNAMED_SESSION_REASON = ("the provider names no session for these replies, made during "
                           "this session's time span")
_UNTIED_REASONS = {
    "untied": "no plan assignment was recorded",
    "unclassified": "the saved summary has no assignment detail",
    "missing_context": "the run or reply time is unknown",
    "conflict": "the stage or launch evidence conflicts",
    "ended": "the run had ended its step",
    "parent_ended": "the parent had ended its step",
    "no_launch": "the subagent had no declaration or verified launch",
    "before_declaration": "the reply preceded the first recorded step",
    "no_declaration": "the run had no recorded step",
    "no_launch_step": "the parent had no recorded step at launch",
    "unverified_switch": "the parent switched steps without a corroborated launch",
    "before_run_tracking": "the reply came before runs were tracked",
}


def report_plan_name(plan):
    """Promises:
    - Group active and archived paths by bare plan name and label unassigned work.
    """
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


def _attribution(rows):
    """Count replies before grouping by display name or shortening any table."""
    recorded = sum(row["events"] for row in rows)
    assigned = sum(row["events"] for row in rows if row["tie_status"] == "tied")
    return {"assigned": assigned, "recorded": recorded,
            "percent": round(100 * assigned / recorded, 1) if recorded else None}


def build_report(aggregate, notes=()):
    """Group one project aggregate into the report record.

    Promises:
    - Takes the latest day in the aggregate as "the day", so an old ledger never
      shows an empty table.
    - Report the share of recorded replies assigned to a plan or proposal for the
      latest UTC day and all retained usage. No replies means no percentage.
    - Explain unassigned counts from recorded evidence, leaving missing detail unclassified.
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
            if status == "untied":
                counts = aggregate.get("untied_reasons") or {"unclassified": group["replies"]}
                group["causes"] = [
                    {"reason": _UNTIED_REASONS.get(code, _UNTIED_REASONS["unclassified"]),
                     "replies": count}
                    for code, count in sorted(counts.items())
                ]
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
        "attribution": {"day": _attribution(day_rows), "all": _attribution(rows)},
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


def _attribution_line(report, period):
    counts = report["attribution"][period]
    scope = f"{report['day']} UTC" if period == "day" else "all retained replies"
    if counts["percent"] is None:
        return "Plan attribution unavailable. No replies recorded."
    unit = "reply" if counts["recorded"] == 1 else "replies"
    return (f"Plan attribution ({scope}): {counts['percent']:.1f}% "
            f"({counts['assigned']:,} of {counts['recorded']:,} {unit})")


def _warnings(report):
    """Keep provider assignment diagnostics in JSON, separate from collection warnings."""
    diagnostics = set(inferred_project_reasons(None))
    diagnostics.update(unattributed_reason(tool) for tool in TOOLS)
    if {"source_too_large", "catching_up"}.intersection(report["coverage"]["incomplete"]):
        diagnostics.add("incomplete")
    return [f"Meter warning: {reason}" for reason in report["coverage"]["incomplete"]
            if reason not in diagnostics]


def _shorten(text, width):
    if len(text) <= width:
        return text
    if width <= 3:
        return text[:width]
    return text[:width - 3] + "..."


def _fit_rows(title, labels, groups, max_width, encode):
    if not groups:
        return [], [f"{title}: none"]
    shrunk = [dict(group) for group in groups]
    for _ in range(max_width + 1):
        table = _table(title, labels, shrunk)
        if max(len(encode(line)) for line in table) <= max_width:
            return table[:2], table[2:]
        widest_key = max(labels, key=lambda key: max(len(str(row[key])) for row in shrunk))
        widest_len = max(len(str(row[widest_key])) for row in shrunk)
        if widest_len <= 8:
            break
        target = max(8, widest_len - max(1, (widest_len - 8) // 3))
        for row in shrunk:
            row[widest_key] = _shorten(str(row[widest_key]), target)
    table = _table(title, labels, shrunk)
    return table[:2], table[2:]


def render_day(report, *, max_lines=40, max_bytes=6 * 1024, max_width=160):
    """Plain text for the latest recorded day from the saved ledger within bounds.

    Promises:
    - Prints the latest day's summary, attribution and collection warnings first, then
      tool and plan tables, within the supplied encoded byte, line and width limits.
    - Shortens long labels to preserve row counts and weighted totals, counts omitted
      rows when truncated, and shows unpriced usage as ``unknown`` or ``+``.
    """
    encode = session_kernel().encode_display

    def clip(line):
        if len(encode(line)) <= max_width:
            return line
        lo, hi = 0, len(line)
        suffix = "..." if max_width >= 3 else ""
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if len(encode(line[:mid] + suffix)) <= max_width:
                lo = mid
            else:
                hi = mid - 1
        return line[:lo] + suffix

    def encoded_bytes(lines):
        if not lines:
            return 0
        return len(("\n".join(encode(line) for line in lines) + "\n").encode("utf-8"))

    day = report["day"]
    alias = report["project_alias"]
    warnings = [clip(line) for line in _warnings(report)]
    if day is None:
        head = [clip(f"Meter day for {alias} (saved ledger): No dated usage has been recorded for this project yet."),
                *warnings]
        lines = []
        for line in head[:max_lines]:
            if encoded_bytes([*lines, line]) <= max_bytes:
                lines.append(line)
        return "\n".join(lines) + ("\n" if lines else "")

    day_replies = sum(group["replies"] for group in report["day_by_plan"])
    day_unpriced = sum(group["unpriced_replies"] for group in report["day_by_plan"])
    total_weight = sum(
        (Decimal(group["weighted"]) for group in report["day_by_plan"]
         if group["weighted"] is not None),
        Decimal(0),
    )
    has_priced = any(group["weighted"] is not None for group in report["day_by_plan"])
    if not has_priced and day_unpriced > 0:
        day_weighted = "unknown"
    else:
        formatted = format(int(total_weight.quantize(Decimal(1))), ",")
        day_weighted = formatted + "+" if day_unpriced > 0 else formatted
    unit = "reply" if day_replies == 1 else "replies"
    head = [
        clip(f"Meter day {day} for {alias} (saved ledger): "
             f"{day_replies:,} {unit}, {day_weighted} weighted"),
        clip(_attribution_line(report, "day")),
        *warnings,
    ]
    tool_head, tool_rows = _fit_rows(
        f"Latest day, {day}, by tool, model and tier",
        ("tool", "model", "tier"), report["day_by_tool"], max_width, encode)
    plan_head, plan_rows = _fit_rows(
        f"Latest day, {day}, by plan", ("plan",), report["day_by_plan"], max_width, encode)
    tool_head = [clip(line) for line in tool_head]
    tool_rows = [clip(line) for line in tool_rows]
    plan_head = [clip(line) for line in plan_head]
    plan_rows = [clip(line) for line in plan_rows]

    full = [*head]
    if tool_head or tool_rows:
        full.extend(["", *tool_head, *tool_rows])
    if plan_head or plan_rows:
        full.extend(["", *plan_head, *plan_rows])
    if len(full) <= max_lines and encoded_bytes(full) <= max_bytes:
        return "\n".join(full) + "\n"

    total_data = (len(tool_rows) if tool_head else 0) + (len(plan_rows) if plan_head else 0)
    shown_data = 0
    lines = []
    for line in head:
        if len(lines) + 1 < max_lines and encoded_bytes([*lines, line, "X" * 80]) <= max_bytes:
            lines.append(line)

    def footer_for(omitted):
        return clip(f"{omitted} more rows not shown; run meter.py refresh --report for full tables")

    def try_table(t_head, t_rows):
        nonlocal shown_data
        if not t_head and not t_rows:
            return
        if not t_head:
            cand = ["", *t_rows] if lines else [*t_rows]
            f_line = footer_for(max(1, total_data - shown_data))
            if (len(lines) + len(cand) + 1 <= max_lines
                    and encoded_bytes([*lines, *cand, f_line]) <= max_bytes):
                lines.extend(cand)
            return
        prefix = ["", *t_head] if lines else [*t_head]
        first = [*prefix, t_rows[0]]
        f_first = footer_for(max(1, total_data - (shown_data + 1)))
        if (len(lines) + len(first) + 1 > max_lines
                or encoded_bytes([*lines, *first, f_first]) > max_bytes):
            return
        lines.extend(prefix)
        for row in t_rows:
            next_omitted = max(1, total_data - (shown_data + 1))
            f_next = footer_for(next_omitted)
            if (len(lines) + 2 <= max_lines
                    and encoded_bytes([*lines, row, f_next]) <= max_bytes):
                lines.append(row)
                shown_data += 1
            else:
                break

    try_table(tool_head, tool_rows)
    try_table(plan_head, plan_rows)
    omitted = max(1, total_data - shown_data)
    lines.append(footer_for(omitted))
    return "\n".join(lines[:max_lines]) + "\n"


def render_report(report):
    """Render one report record.

    Promises:
    - Distinguish the latest day's attribution from all retained replies and show collection warnings.
    - Show counts by assignment cause without identifying runs or source logs.
    - Show the latest session separately and explain replies with no session.
    - Keep unpriced usage unknown and omit the display column separator.
    """
    out = [f"Meter report for {report['project_alias']}", *_warnings(report)]
    day = report["day"]
    if day is None:
        out.append("No dated usage has been recorded for this project yet.")
    else:
        out.append(_attribution_line(report, "day"))
        out += ["", *_table(f"Latest day, {day}, by tool, model and tier",
                            ("tool", "model", "tier"), report["day_by_tool"])]
        out += ["", *_table(f"Latest day, {day}, by plan", ("plan",), report["day_by_plan"])]
    if report["all_by_plan"]:
        out += ["", _attribution_line(report, "all"),
                *_table("All retained days, by plan", ("plan",), report["all_by_plan"])]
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
        for group in report["untied"]:
            for cause in group.get("causes", [group]):
                out.append(f"  {cause['replies']:,} replies: {cause['reason']}")
    out.append("")
    out.append("Weighted tokens are about the list price in US dollars times 1,000,000; "
               "unknown means no price; a trailing + means some replies had none.")
    out += [f"Note: {note}" for note in report["notes"]]
    return "\n".join(out) + "\n"
