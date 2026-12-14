# SPDX-License-Identifier: MIT
"""How the Meter's report names plans and groups untied work.

A plan is named the same whether it is bare or archived, and work with no plan step
says why it is untied.

Guards:
- dev.tools._meter.core.report.report_plan_name
- dev.tools._meter.core.report.build_report
- dev.tools._meter.core.report.render_day
- dev.tools._meter.core.report.render_report
- dev/tools/meter.py

Whole-file guard reasons:
dev/tools/meter.py — computed-load
"""

import os
import runpy

import pytest

from tests.meter_support import METER

pytestmark = pytest.mark.skipif(os.name != "posix", reason="the meter keeps its files private by POSIX modes")


def test_a_plan_is_named_the_same_whether_bare_or_archived_and_untied_work_says_why():
    namespace = runpy.run_path(str(METER), run_name="meter_report_test")
    build, render = namespace["build_report"], namespace["render_report"]
    zero = {"fresh_input": 0, "cache_read": 0, "cache_write": 0, "output": 0, "total": None}

    def row(plan, status, events, total=None):
        return {"week": "2026-W45", "day": "2026-11-05", "tool": "claude", "model": "m",
                "tier": "high", "plan": plan, "step": None, "tie_status": status,
                "events": events, "unknown_events": 0, "kinds": {},
                "reference_tokens": {**zero, "total": total}}
    aggregate = {"project_alias": "p", "coverage": {"global": "unknown", "reasons": []},
                 "aggregates": [row("dev/plans/archive/x.md", "tied", 2, "1500"),
                                row("dev/plans/x.md", "tied", 1, "500"),
                                row("x", "tied", 1),
                                row(None, "untied", 3),
                                row(None, "before_run_tracking", 4, "10")]}
    report = build(aggregate)
    by_plan = {g["plan"]: g for g in report["all_by_plan"]}
    assert set(by_plan) == {"x", "outside plans"}
    assert by_plan["x"]["replies"] == 4 and by_plan["x"]["weighted"] == "2000"
    assert by_plan["x"]["unpriced_replies"] == 1
    assert by_plan["outside plans"]["replies"] == 7
    assert [g["replies"] for g in report["untied"]] == [3, 4]
    text = render(report)
    assert "2,000+" in text and "unknown" in text and "|" not in text
    assert report["untied"][0]["causes"][0]["replies"] == 3
    assert "no assignment detail" in text
    assert report["attribution"]["all"] == {"assigned": 4, "recorded": 11, "percent": 36.4}
    assert "36.4% (4 of 11 replies)" in text


def test_render_day_bounds_large_tables_and_preserves_latest_day_totals():
    namespace = runpy.run_path(str(METER), run_name="meter_day_report_test")
    build, render_day = namespace["build_report"], namespace["render_day"]
    zero = {"fresh_input": 0, "cache_read": 0, "cache_write": 0, "output": 0, "total": None}
    rows = []
    for day_idx in range(120):
        day = "2026-12-01" if day_idx < 30 else f"2026-{(day_idx // 28) + 1:02d}-{(day_idx % 28) + 1:02d}"
        plan = f"dev/plans/2026-12-11-very-long-plan-name-number-{day_idx:03d}-" + ("x" * 180) + ".md"
        rows.append({
            "week": "2026-W49", "day": day, "tool": "claude",
            "model": ("claude-opus-5-5-" + ("m" * 140), "claude-sonnet", "claude-haiku")[day_idx % 3],
            "tier": "high", "plan": plan, "step": None, "tie_status": "tied",
            "events": 2, "unknown_events": 0, "kinds": {},
            "reference_tokens": {**zero, "total": None if day_idx == 0 else "100"},
        })
    latest = max(r["day"] for r in rows)
    latest_rows = [r for r in rows if r["day"] == latest]
    assert len(latest_rows) == 30
    rows[-1].update(plan=None, tie_status="untied")  # An older day only affects the overall rate.
    aggregate = {
        "project_alias": "p",
        "coverage": {"global": "unknown", "reasons": [
            "antigravity_unattributed", "retained_recovery_partial", "source_too_large"]},
        "aggregates": rows,
    }
    report = build(aggregate)
    text = render_day(report)
    output_lines = text.splitlines()
    assert len(output_lines) <= 40
    assert len(text.encode("utf-8")) <= 6 * 1024
    assert all(len(line) <= 160 for line in output_lines)
    assert f"Meter day {latest}" in output_lines[0]
    assert "60 replies" in output_lines[0] and "2,900+" in output_lines[0]
    assert "100.0% (60 of 60 replies)" in output_lines[1]
    assert report["attribution"]["all"]["percent"] == 99.2
    assert "source_too_large" in output_lines[2] and "partial" not in text
    assert "antigravity_unattributed" in report["coverage"]["incomplete"]
    assert "more rows not shown; run meter.py refresh --report for full tables" in output_lines[-1]
