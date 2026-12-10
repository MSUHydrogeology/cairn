# SPDX-License-Identifier: MIT
"""How the Meter's report names plans and groups untied work.

A plan is named the same whether it is bare or archived, and work with no plan step
says why it is untied.

Guards:
- dev/tools/_meter/report.py
- dev/tools/meter.py

Whole-file guard reasons:
dev/tools/_meter/report.py — the test builds and renders a report through this file.
dev/tools/meter.py — the test loads the launcher with `runpy` and calls the names it forwards.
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
    assert "no plan step was declared" in text
