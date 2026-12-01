# SPDX-License-Identifier: MIT
"""What a person relies on from the staff gauge and its public report, through its command line.

A JUnit report renders into the pulse without echoing failure text. A valid meter
export renders into the report. A malformed or wrong-schema export is refused, not
half-shown. With no report the pulse says unknown, not zero. The ordinary view reports
weekly added lines by class, names unclassified paths, and fails without a measurement
when history cannot be read.

Guards:
- tests/gauge.py
- dev/tools/pulse.py
- dev/tools/git_read.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
GAUGE = ROOT / "tests" / "gauge.py"

KINDS = {"fresh_input": 10, "cache_read": 0, "cache_write": 0, "output": 2}
TOKENS = {"fresh_input": "50", "cache_read": "0", "cache_write": "0", "output": "50", "total": "100"}
SPAN = {"first_at": "2026-11-05T10:00:00Z", "last_at": "2026-11-05T10:00:00Z"}


def run(*args, ordinary=False):
    command = [sys.executable, str(GAUGE)] + ([] if ordinary else ["--pulse"]) + list(args)
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)


def record(result):
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def junit(path):
    path.write_text(
        '<?xml version="1.0"?>\n<testsuites tests="4" failures="1" errors="1" skipped="1" time="10">\n'
        '  <testsuite tests="4" failures="1" errors="1" skipped="1" time="9">\n'
        '    <testcase classname="a" name="pass" time="1" />\n'
        '    <testcase classname="a" name="failure" time="2"><failure>private body</failure></testcase>\n'
        '    <testcase classname="b" name="error" time="3"><error>private body</error></testcase>\n'
        '    <testcase classname="b" name="skip" time="0"><skipped /></testcase>\n'
        '  </testsuite>\n</testsuites>\n', encoding="utf-8")
    return path


def export():
    """A small valid project meter export, as `meter.py refresh` writes it."""
    return {
        "schema": "cairn-meter-project/4", "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2026-11-22",
        "aggregates": [{
            "week": "2026-W45", "day": "2026-11-05", "plan": "dev/plans/p1.md", "step": "C1",
            "tie_status": "tied", "tool": "claude", "model": "claude-fable-5-2",
            "model_provenance": "usage_record", "effective_model": "claude-fable-5-2",
            "tier": "frontier", "events": 1, "unknown_events": 0,
            "kinds": dict(KINDS), "reference_tokens": dict(TOKENS)}],
        "by_tier": [{"tier": "frontier", "events": 1, "unknown_events": 0,
                     "kinds": dict(KINDS), "reference_tokens": dict(TOKENS)}],
        "by_plan_step": [{"plan": "dev/plans/p1.md", "step": "C1", "model": "claude-fable-5-2",
                          "tier": "frontier", "events": 1, "unknown_events": 0,
                          "kinds": dict(KINDS), "reference_tokens": dict(TOKENS), **SPAN}],
        "by_plan": [{"plan": "dev/plans/p1.md", "events": 1, "unknown_events": 0,
                     "kinds": dict(KINDS), "reference_tokens": dict(TOKENS), **SPAN}],
        "untied": None, "before_run_tracking": None, "stage_skipped_lines": 0,
        "wait": {"coverage": "unknown", "observed": None, "by_day": [], "by_plan_step": []},
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }


def write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_junit_reports_are_counted_and_failure_text_is_not_echoed(tmp_path):
    single = tmp_path / "single.xml"
    single.write_text('<testsuite tests="1" time="2"><testcase name="one" time="0.5" /></testsuite>',
                      encoding="utf-8")
    out = record(run("--json", "--junit-report", str(junit(tmp_path / "suite.xml")),
                     "--junit-report", str(single)))
    assert out["schema"] == "cairn-pulse/1" and out["case_records"] == 5
    assert out["outcomes"] == {"passed": 2, "failures": 1, "errors": 1, "skipped": 1}
    assert out["coverage"]["report_count"] == 2
    assert "private body" not in json.dumps(out)


def test_a_valid_meter_export_renders_into_the_report(tmp_path):
    meter = write(tmp_path / "meter.json", export())
    out = record(run("--json", "--meter-aggregate", str(meter)))
    assert out["project_usage"]["project_alias"] == "sample"
    assert out["coverage"]["private_collection_join"] == "explicit_project_aggregate"
    text = run("--meter-aggregate", str(meter))
    assert text.returncode == 0, text.stderr
    assert "plan=dev/plans/p1.md step=C1" in text.stdout


@pytest.mark.parametrize("damage", [
    lambda d: d.update(schema="cairn-meter-project/99"),
    lambda d: d.update(ratio_version="cairn-api-token-index/latest"),
    lambda d: d["aggregates"][0].update(plan="../SECRET"),
    lambda d: d["by_plan_step"][0].update(events=99),
    lambda d: d.update(surprise_field=1),
], ids=["wrong-schema", "unpinned-ratio", "path-in-plan", "totals-disagree", "unknown-field"])
def test_a_damaged_meter_export_is_refused_not_half_shown(tmp_path, damage):
    value = export()
    damage(value)
    result = run("--json", "--meter-aggregate", str(write(tmp_path / "meter.json", value)))
    assert result.returncode == 2
    assert "meter aggregate is unreadable or invalid" in result.stderr
    assert result.stdout == "" and "SECRET" not in result.stderr


def test_a_file_that_is_not_json_is_refused(tmp_path):
    bad = tmp_path / "meter.json"
    bad.write_text("{not json", encoding="utf-8")
    result = run("--json", "--meter-aggregate", str(bad))
    assert result.returncode == 2 and result.stdout == ""


def test_with_no_report_usage_is_unknown_not_zero():
    out = record(run("--json"))
    assert out["case_records"] == 0 and out["coverage"]["complete"] is False
    assert set(out["coverage"]["usage"].values()) == {"UNKNOWN"}
    assert out["coverage"]["private_collection_join"] == "not_performed"


def seed_history(repo, paths):
    repo.mkdir()
    env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
           "GIT_AUTHOR_DATE": "2026-11-06T12:00:00+00:00",
           "GIT_COMMITTER_DATE": "2026-11-06T12:00:00+00:00"}
    for args in (["init", "--quiet"], ["config", "commit.gpgsign", "false"],
                 ["config", "core.hooksPath", os.devnull]):
        subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)
    for name in paths:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("one\ntwo\n", encoding="utf-8")
    subprocess.run(["git", "add", *paths], cwd=repo, env=env, check=True, capture_output=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "seed"], cwd=repo, env=env,
                   check=True, capture_output=True)


def test_weekly_added_lines_are_split_by_class_and_unclassified_paths_are_named(tmp_path):
    repo = tmp_path / "repo"
    seed_history(repo, ["bootstrap/scaffold.py", "mystery/file.txt"])
    result = run("--since", "2026-11-01", "--root", str(repo), ordinary=True)
    assert result.returncode == 0, result.stderr
    assert "gauge: 2026-11-02 | 0 | 0 | 0 | 2 | 100%" in result.stdout
    assert "UNCLASSIFIED" in result.stdout and "mystery/ -- 2 line(s)" in result.stdout


def test_unreadable_history_fails_without_a_measurement(tmp_path):
    nonrepo = tmp_path / "not-a-repository"
    nonrepo.mkdir()
    result = run("--root", str(nonrepo), "--snapshot", ordinary=True)
    assert result.returncode == 2
    assert result.stderr == "gauge: Git history is unavailable; no measurement was produced.\n"
    assert not (nonrepo / "dev").exists()
