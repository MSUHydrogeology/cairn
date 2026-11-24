# SPDX-License-Identifier: MIT
"""Public JUnit pulse behavior through the gauge command line.

Promises:
- Pulse reports aggregate growth and runtime deltas between before and after reports and keeps unknown values unknown.
- Pulse refuses malformed, duplicate-key, oversized, linked or secret-bearing inputs without echoing their content.
- Pulse refuses an artifact snapshot with an unknown field, more than 512 files or more than 128 model families, and accepts exactly those limits.
- A missing baseline, timing value or artifact snapshot is reported as unknown, never as zero.
- Ordinary gauge reads history through verified Git and refuses when history is unavailable.
- Pulse never runs Git or imports the target's Python code.
- Pulse refuses more than eight JUnit reports across the before and after sets together.
- --json without --pulse, and --snapshot with --pulse, are refused.
- The gauge command runs its pinned helper and refuses a relinked or mutated helper binding.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from tests.test_verify_counts import (
    _assert_public_route_triplet,
    _assert_bound_member_mutation,
    _assert_bound_member_positive,
    _assert_linked_caller_parent_positive,
    _BINDING_MUTATIONS,
)

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
GAUGE = ROOT / "tests" / "gauge.py"
PULSE = ROOT / "dev" / "tools" / "pulse.py"


def _run(*args: str, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(GAUGE), "--pulse", *args],
        cwd=ROOT, env=env, capture_output=True, text=True, check=False,
    )


def _run_ordinary(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(GAUGE), *args],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )


def _git(repo: Path, *args: str, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=repo, env=env, capture_output=True,
        text=True, check=False,
    )


def _seed_history(repo: Path) -> None:
    repo.mkdir()
    env = os.environ.copy()
    env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_AUTHOR_NAME": "Cairn test",
        "GIT_AUTHOR_EMAIL": "cairn-test@example.invalid",
        "GIT_COMMITTER_NAME": "Cairn test",
        "GIT_COMMITTER_EMAIL": "cairn-test@example.invalid",
        "GIT_AUTHOR_DATE": "2026-11-06T12:00:00+00:00",
        "GIT_COMMITTER_DATE": "2026-11-06T12:00:00+00:00",
    })
    assert _git(repo, "init", "--quiet", env=env).returncode == 0
    assert _git(repo, "config", "commit.gpgsign", "false", env=env).returncode == 0
    assert _git(repo, "config", "core.hooksPath", os.devnull, env=env).returncode == 0
    (repo / "bootstrap").mkdir()
    (repo / "bootstrap" / "scaffold.py").write_text("one\ntwo\n", encoding="utf-8")
    assert _git(repo, "add", "bootstrap/scaffold.py", env=env).returncode == 0
    assert _git(repo, "commit", "--quiet", "-m", "seed", env=env).returncode == 0


def _junit(path: Path) -> Path:
    path.write_text(
        """<?xml version="1.0"?>
<testsuites tests="4" failures="1" errors="1" skipped="1" time="10">
  <testsuite tests="4" failures="1" errors="1" skipped="1" time="9">
    <testcase classname="pkg.a" name="pass" time="1" />
    <testcase classname="pkg.a" name="failure" time="2"><failure>private body</failure></testcase>
    <testcase classname="pkg.b" name="error" time="3"><error>private body</error></testcase>
    <testcase classname="pkg.b" name="skip" time="0"><skipped /></testcase>
  </testsuite>
</testsuites>
""",
        encoding="utf-8",
    )
    return path


def _inventory(path: Path, tiers: list[dict], total: dict | None = None) -> Path:
    value = {
        "schema": "cairn-test-inventory/1",
        "counting_method": "recursive-test-files-utf8-replace-splitlines-v1",
        "tiers": tiers,
        "total": total or {
            "files": sum(tier["files"] for tier in tiers),
            "lines": sum(tier["lines"] for tier in tiers),
        },
    }
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def _record(result: subprocess.CompletedProcess) -> dict:
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_testsuites_and_testsuite_counts_keep_phase_and_session_time_distinct(tmp_path):
    suite = _junit(tmp_path / "suite.xml")
    single = tmp_path / "single.xml"
    single.write_text(
        '<testsuite tests="1" time="2"><testcase name="one" time="0.5" /></testsuite>',
        encoding="utf-8",
    )
    record = _record(_run("--json", "--junit-report", str(suite),
                          "--junit-report", str(single)))

    assert record["schema"] == "cairn-pulse/1"
    assert record["reports"][0]["case_records"] == 4
    assert record["reports"][0]["outcomes"]["failures"] == 1
    assert record["reports"][1]["case_records"] == 1
    assert record["reports"][1]["outcomes"]["passed"] == 1
    assert record["case_records"] == 5
    assert record["outcomes"] == {
        "passed": 2, "failures": 1, "errors": 1, "skipped": 1,
    }
    assert record["testcase_phase_seconds"] == 6.5
    assert record["testsuite_session_seconds"] == 12.0
    assert record["coverage"]["report_count"] == 2
    assert record["coverage"]["possible_duplicate_case_records"] is True
    assert record["coverage"]["case_records_are_unique_tests"] is False
    assert record["coverage"]["comparability"] == "unknown"
    assert set(record["coverage"]["usage"].values()) == {"UNKNOWN"}
    assert "private body" not in result_text(record)


def test_explicit_project_meter_aggregate_joins_pulse_without_private_reads(tmp_path):
    meter = tmp_path / "meter.json"
    meter.write_text(json.dumps({
        "schema": "cairn-meter-project/1",
        "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2027-01-15",
        "aggregates": [{
            "week": "2026-W45", "day": "2026-11-05", "artifact": "src/app.py",
            "tool": "codex", "model": "gpt-5.3-codex",
            "model_provenance": "selected_context", "effective_model": None,
            "events": 1, "unknown_events": 0,
            "kinds": {"fresh_input": 12, "cache_read": 8,
                      "cache_write": None, "output": 4},
            "reference_tokens": {"fresh_input": None, "cache_read": None,
                                 "cache_write": None, "output": None, "total": None},
        }],
        "wait": {"seconds": None, "coverage": "unknown"},
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }), encoding="utf-8")
    record = _record(_run("--json", "--meter-aggregate", str(meter)))
    assert record["schema"] == "cairn-pulse/1"
    assert record["project_usage"]["project_alias"] == "sample"
    assert record["project_usage"]["aggregates"][0]["artifact"] == "src/app.py"
    assert record["coverage"]["usage"] == {
        "claude": "UNKNOWN", "codex": "PARTIAL", "antigravity": "UNKNOWN"}
    assert record["coverage"]["private_collection_join"] == "explicit_project_aggregate"
    assert "session.jsonl" not in result_text(record)

    value = json.loads(meter.read_text(encoding="utf-8"))
    value["ratio_version"] = "cairn-api-token-index/latest"
    meter.write_text(json.dumps(value), encoding="utf-8")
    rejected = _run("--json", "--meter-aggregate", str(meter))
    assert rejected.returncode == 2
    assert "meter aggregate is unreadable or invalid" in rejected.stderr


@pytest.mark.parametrize("reasons, expected", [
    (["incomplete", "future_reason"], ["future_reason", "incomplete"]),
    (["future_reason"], ["future_reason"]),
    (["catching_up"], ["catching_up"]),
    (["source_too_large"], ["source_too_large"]),
    (["partial_tail"], ["partial_tail"]),
    (["global_completeness_unknown"], []),
])
def test_pulse_marks_unknown_meter_reasons_incomplete(tmp_path, reasons, expected):
    meter = tmp_path / "meter.json"
    meter.write_text(json.dumps({
        "schema": "cairn-meter-project/2", "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2026-11-06", "aggregates": [],
        "wait": {"coverage": "unknown", "observed": None,
                 "by_day": [], "by_artifact": []},
        "coverage": {"global": "unknown", "reasons": sorted(reasons)},
    }), encoding="utf-8")
    report = _junit(tmp_path / "report.xml")

    result = _run("--json", "--junit-report", str(report),
                  "--meter-aggregate", str(meter))
    record = _record(result)
    assert record["project_usage"]["incomplete_reasons"] == sorted(expected)

    text = _run("--junit-report", str(report), "--meter-aggregate", str(meter))
    assert text.returncode == 0, text.stderr
    if expected:
        assert "INCOMPLETE (" + ", ".join(sorted(expected)) + ")" in text.stdout
    else:
        assert "INCOMPLETE (" not in text.stdout


def test_project_meter_v2_wait_rows_validate_and_reconcile(tmp_path):
    meter = tmp_path / "meter-v2.json"
    value = {
        "schema": "cairn-meter-project/2", "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2026-11-06", "aggregates": [],
        "wait": {
            "coverage": "unknown",
            "observed": {"executions": 1, "execution_ms": 2500, "wall_wait_ms": 2500},
            "by_day": [{"day": "2026-11-05", "executions": 1,
                        "execution_ms": 2500, "wall_wait_ms": 2500}],
            "by_artifact": [{"day": "2026-11-05", "artifact": "src/app.py",
                             "executions": 1, "execution_ms": 2500,
                             "wall_wait_ms": 2500}],
        },
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }
    meter.write_text(json.dumps(value), encoding="utf-8")
    record = _record(_run("--json", "--meter-aggregate", str(meter)))
    assert record["project_usage"]["wait"] == value["wait"]
    value["wait"]["by_day"][0]["wall_wait_ms"] = 2400
    meter.write_text(json.dumps(value), encoding="utf-8")
    rejected = _run("--json", "--meter-aggregate", str(meter))
    assert rejected.returncode == 2
    assert "meter aggregate is unreadable or invalid" in rejected.stderr


def test_project_meter_zero_duration_and_text_usage_are_visible(tmp_path):
    meter = tmp_path / "meter-v2.json"
    value = {
        "schema": "cairn-meter-project/2", "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2026-11-06",
        "aggregates": [{
            "week": "2026-W45", "day": "2026-11-05", "artifact": "src/app.py",
            "tool": "codex", "model": "gpt-5.3-codex",
            "model_provenance": "selected_context", "effective_model": None,
            "events": 1, "unknown_events": 0,
            "kinds": {"fresh_input": 12, "cache_read": 8,
                      "cache_write": None, "output": 4},
            "reference_tokens": {"fresh_input": None, "cache_read": None,
                                 "cache_write": None, "output": None, "total": None},
        }],
        "wait": {
            "coverage": "unknown",
            "observed": {"executions": 1, "execution_ms": 0, "wall_wait_ms": 0},
            "by_day": [{"day": "2026-11-05", "executions": 1,
                        "execution_ms": 0, "wall_wait_ms": 0}],
            "by_artifact": [{"day": "2026-11-05", "artifact": "src/app.py",
                             "executions": 1, "execution_ms": 0,
                             "wall_wait_ms": 0}],
        },
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }
    meter.write_text(json.dumps(value), encoding="utf-8")

    record = _record(_run("--json", "--meter-aggregate", str(meter)))
    assert record["project_usage"]["wait"] == value["wait"]
    assert record["project_usage"]["aggregates"][0]["kinds"] == value["aggregates"][0]["kinds"]
    assert record["coverage"]["private_collection_join"] == "explicit_project_aggregate"

    text = _run("--meter-aggregate", str(meter))
    assert text.returncode == 0, text.stderr
    assert "gauge: supplied project usage alias=sample aggregates=1; coverage=unknown" in text.stdout
    assert ("week=2026-W45 day=2026-11-05 artifact=src/app.py tool=codex "
            "model=gpt-5.3-codex events=1 unknown-events=0 fresh_input=12 "
            "cache_read=8 cache_write=unknown output=4 weighted=unknown") in text.stdout
    assert ("gauge: test waits executions=1 execution-ms=0 wall-wait-ms=0; "
            "coverage=unknown") in text.stdout
    assert "gauge: usage Claude=unknown, Codex=partial, Antigravity=unknown; " \
           "private collection join=explicit project aggregate" in text.stdout
    assert "usage unknown: Claude, Codex, Antigravity" not in text.stdout


def test_meter_aggregate_rejects_paths_and_unknown_fields_without_echoing_input(tmp_path):
    meter = tmp_path / "meter.json"
    value = {
        "schema": "cairn-meter-project/1", "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2026-11-06",
        "aggregates": [{
            "week": "2026-W45", "day": "2026-11-05", "artifact": "../SECRET",
            "tool": "codex", "model": "gpt-5.3-codex",
            "model_provenance": "selected_context", "effective_model": None,
            "events": 1, "unknown_events": 1,
            "kinds": {"fresh_input": None, "cache_read": None,
                      "cache_write": None, "output": None},
            "reference_tokens": {"fresh_input": None, "cache_read": None,
                                 "cache_write": None, "output": None, "total": None},
        }],
        "wait": {"seconds": None, "coverage": "unknown"},
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }
    meter.write_text(json.dumps(value), encoding="utf-8")
    result = _run("--json", "--meter-aggregate", str(meter))
    assert result.returncode == 2
    assert "meter aggregate is unreadable or invalid" in result.stderr
    assert "SECRET" not in result.stderr + result.stdout


def test_project_meter_v3_tier_and_by_tier_validation_and_rendering(tmp_path):
    meter = tmp_path / "meter-v3.json"
    third_a = "0.3333333333333333333333333333"
    value = {
        "schema": "cairn-meter-project/3",
        "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2026-11-22",
        "aggregates": [
            {
                "week": "2026-W45", "day": "2026-11-05", "artifact": "src/a.py",
                "tool": "claude", "model": "claude-fable-5-2",
                "model_provenance": "usage_record", "effective_model": "claude-fable-5-2",
                "tier": "frontier",
                "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 1, "cache_read": 0, "cache_write": 0, "output": 0},
                "reference_tokens": {
                    "fresh_input": third_a, "cache_read": "0",
                    "cache_write": "0", "output": "0", "total": third_a,
                },
            },
            {
                "week": "2026-W45", "day": "2026-11-05", "artifact": "src/b.py",
                "tool": "claude", "model": "claude-fable-5-2",
                "model_provenance": "usage_record", "effective_model": "claude-fable-5-2",
                "tier": "frontier",
                "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 1, "cache_read": 0, "cache_write": 0, "output": 0},
                "reference_tokens": {
                    "fresh_input": third_a, "cache_read": "0",
                    "cache_write": "0", "output": "0", "total": third_a,
                },
            },
            {
                "week": "2026-W45", "day": "2026-11-05", "artifact": None,
                "tool": "antigravity", "model": None,
                "model_provenance": "unknown", "effective_model": None,
                "tier": "unknown",
                "events": 1, "unknown_events": 1,
                "kinds": {"fresh_input": 10, "cache_read": None, "cache_write": None, "output": 2},
                "reference_tokens": {
                    "fresh_input": None, "cache_read": None,
                    "cache_write": None, "output": None, "total": None,
                },
            },
        ],
        "by_tier": [
            {
                "tier": "frontier", "events": 2, "unknown_events": 0,
                "kinds": {"fresh_input": 2, "cache_read": 0, "cache_write": 0, "output": 0},
                "reference_tokens": {
                    "fresh_input": "0.6666666666666666666666666666", "cache_read": "0",
                    "cache_write": "0", "output": "0",
                    "total": "0.6666666666666666666666666666",
                },
            },
            {
                "tier": "unknown", "events": 1, "unknown_events": 1,
                "kinds": {"fresh_input": 10, "cache_read": None, "cache_write": None, "output": 2},
                "reference_tokens": {
                    "fresh_input": None, "cache_read": None,
                    "cache_write": None, "output": None, "total": None,
                },
            },
        ],
        "wait": {"coverage": "unknown", "observed": None,
                 "by_day": [], "by_artifact": []},
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }
    meter.write_text(json.dumps(value), encoding="utf-8")
    record = _record(_run("--json", "--meter-aggregate", str(meter)))
    assert len(record["project_usage"]["by_tier"]) == 2
    text = _run("--meter-aggregate", str(meter))
    assert text.returncode == 0, text.stderr
    assert "tier=frontier events=1" in text.stdout
    assert "gauge: usage by tier tier=frontier events=2 unknown-events=0" in text.stdout
    assert "gauge: usage by tier tier=unknown events=1 unknown-events=1" in text.stdout

    # Unconfigured /3 allows ratio_version: None and models_config_missing without INCOMPLETE.
    empty = {
        "schema": "cairn-meter-project/3", "project_alias": "sample",
        "ratio_version": None, "aggregates": [], "by_tier": [],
        "wait": {"coverage": "unknown", "observed": None, "by_day": [], "by_artifact": []},
        "coverage": {"global": "unknown",
                     "reasons": ["global_completeness_unknown", "models_config_missing"]},
    }
    empty_path = tmp_path / "empty-v3.json"
    empty_path.write_text(json.dumps(empty), encoding="utf-8")
    empty_rec = _record(_run("--json", "--meter-aggregate", str(empty_path)))
    assert empty_rec["project_usage"]["incomplete_reasons"] == []
    empty_text = _run("--meter-aggregate", str(empty_path))
    assert "INCOMPLETE" not in empty_text.stdout

    # /1 and /2 still forbid ratio_version: None.
    bad_v2 = {
        "schema": "cairn-meter-project/2", "project_alias": "sample",
        "ratio_version": None, "aggregates": [],
        "wait": {"coverage": "unknown", "observed": None, "by_day": [], "by_artifact": []},
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }
    bad_v2_path = tmp_path / "bad-v2.json"
    bad_v2_path.write_text(json.dumps(bad_v2), encoding="utf-8")
    assert _run("--json", "--meter-aggregate", str(bad_v2_path)).returncode == 2

    # Tampered /3 payloads fail closed.
    import copy

    def reject(mutator):
        bad = copy.deepcopy(value)
        mutator(bad)
        meter.write_text(json.dumps(bad), encoding="utf-8")
        res = _run("--json", "--meter-aggregate", str(meter))
        assert res.returncode == 2

    reject(lambda d: d["by_tier"][0].update(events=99))
    reject(lambda d: d.update(by_tier=list(reversed(d["by_tier"]))))  # unknown not last
    reject(lambda d: d["by_tier"].pop())                             # missing tier
    reject(lambda d: d["aggregates"][1].update(tier="high"))         # per-model inconsistency
    reject(lambda d: d["aggregates"][2].update(tier="high"))         # None model non-unknown
    reject(lambda d: d["by_tier"][0]["reference_tokens"].update(total="0.666667"))
    reject(lambda d: d["by_tier"][0].update(tier="unspecified"))
    reject(lambda d: d["by_tier"][0].update(extra=1))


def result_text(record: dict) -> str:
    return json.dumps(record)


def test_repeated_execution_is_counted_again_and_missing_values_stay_unknown(tmp_path):
    report = _junit(tmp_path / "same.xml")
    record = _record(_run("--json", "--junit-report", str(report),
                          "--junit-report", str(report),
                          "--commit-label", "abc", "--python-label", "3.13.13",
                          "--selection-label", "bounded", "--seed-label", "0"))
    assert record["case_records"] == 8
    assert record["testcase_phase_seconds"] == 12.0
    assert record["testsuite_session_seconds"] == 20.0
    assert record["coverage"]["comparability"] == "not_assessed"
    assert all(record["coverage"]["labels_present"].values())
    assert record["coverage"]["labels_present"]["python"] == "3.13.13"


def test_before_after_pulse_reports_aggregate_growth_and_runtime_deltas(tmp_path):
    before_report = _junit(tmp_path / "before.xml")
    after_report = tmp_path / "after.xml"
    after_report.write_text(
        '<testsuite tests="2" time="4">'
        '<testcase classname="pkg.a" name="pass" time="1" />'
        '<testcase classname="pkg.a" name="second" time="2" />'
        '</testsuite>',
        encoding="utf-8",
    )
    before_inventory = _inventory(tmp_path / "before-inventory.json", [
        {"name": "unit", "files": 2, "lines": 10},
        {"name": "contract", "files": 1, "lines": 5},
    ])
    after_inventory = _inventory(tmp_path / "after-inventory.json", [
        {"name": "unit", "files": 3, "lines": 14},
        {"name": "integration", "files": 1, "lines": 8},
    ])
    record = _record(_run(
        "--json", "--before-junit-report", str(before_report),
        "--junit-report", str(after_report),
        "--before-tier-inventory", str(before_inventory),
        "--tier-inventory", str(after_inventory),
        "--before-commit-label", "baseline-a", "--commit-label", "candidate-b",
        "--before-python-label", "3.13.13", "--python-label", "3.13.13",
        "--before-selection-label", "bounded", "--selection-label", "bounded",
        "--before-seed-label", "0", "--seed-label", "0",
    ))

    assert record["case_records"] == 2
    assert record["comparison"]["snapshot_commits_distinct"] is True
    assert record["comparison"]["labels"]["python_selection_seed"] == "not_assessed"
    assert record["comparison"]["case_record_delta"] == -2
    assert record["comparison"]["case_records_are_unique_tests"] is False
    assert record["comparison"]["testcase_phase_seconds_delta"] == -3.0
    assert record["comparison"]["testsuite_session_seconds_delta"] == -6.0
    growth = record["comparison"]["tier_inventory"]
    assert growth["status"] == "known"
    assert growth["files_delta"] == 1
    assert growth["lines_delta"] == 7
    assert growth["shared_tiers"] == [{
        "name": "unit", "before_files": 2, "after_files": 3,
        "files_delta": 1, "before_lines": 10, "after_lines": 14,
        "lines_delta": 4,
    }]
    assert growth["unequal_tiers"] == {
        "before_only": ["contract"], "after_only": ["integration"],
    }


def test_growth_does_not_fill_missing_tiers_or_imply_test_equivalence(tmp_path):
    report_before = _junit(tmp_path / "before.xml")
    report_after = tmp_path / "after.xml"
    report_after.write_text(
        '<testsuite tests="4" failures="0" time="10">'
        '<testcase classname="different" name="a" time="1" />'
        '<testcase classname="different" name="b" time="2" />'
        '<testcase classname="different" name="c" time="3" />'
        '<testcase classname="different" name="d" time="0" />'
        '</testsuite>', encoding="utf-8")
    inv_before = _inventory(tmp_path / "before-inventory.json", [
        {"name": "unit", "files": 1, "lines": 3},
    ])
    inv_after = _inventory(tmp_path / "after-inventory.json", [
        {"name": "contract", "files": 1, "lines": 3},
    ])
    record = _record(_run(
        "--json", "--before-junit-report", str(report_before),
        "--junit-report", str(report_after),
        "--before-tier-inventory", str(inv_before),
        "--tier-inventory", str(inv_after),
        "--before-python-label", "3.13.13", "--python-label", "3.13.13",
        "--before-selection-label", "same", "--selection-label", "same",
        "--before-seed-label", "1", "--seed-label", "1",
    ))
    comparison = record["comparison"]
    assert comparison["case_record_delta"] == 0
    assert comparison["labels"]["python_selection_seed"] == "not_assessed"
    assert comparison["tier_inventory"]["shared_tiers"] == []
    assert comparison["tier_inventory"]["unequal_tiers"] == {
        "before_only": ["unit"], "after_only": ["contract"],
    }
    assert record["outcomes"] != record["baseline"]["observations"]["outcomes"]


def test_missing_baseline_or_timing_stays_unknown(tmp_path):
    report = tmp_path / "untimed.xml"
    report.write_text('<testsuite tests="1"><testcase name="missing" /></testsuite>',
                      encoding="utf-8")
    record = _record(_run("--json", "--junit-report", str(report)))
    comparison = record["comparison"]
    assert comparison["case_record_delta"] is None
    assert comparison["testcase_phase_seconds_delta"] is None
    assert comparison["testsuite_session_seconds_delta"] is None
    assert comparison["labels"]["python_selection_seed"] == "unknown"
    assert comparison["tier_inventory"]["status"] == "unknown"
    assert comparison["tier_inventory"]["files_delta"] is None
    assert record["baseline"]["observations"] is None


def test_human_pulse_labels_absent_baseline_times_unknown(tmp_path):
    before = tmp_path / "before.xml"
    before.write_text('<testsuite><testcase name="untimed" /></testsuite>',
                      encoding="utf-8")
    after = tmp_path / "after.xml"
    after.write_text(
        '<testsuite time="1"><testcase name="timed" time="1" /></testsuite>',
        encoding="utf-8")
    args = ("--before-junit-report", str(before), "--junit-report", str(after))

    result = _run(*args)

    assert result.returncode == 0, result.stderr
    assert "baseline reports=1 case-records=1" in result.stdout
    assert "testcase-phase-seconds=unknown (known cases=0, unknown=1)" in result.stdout
    assert "testsuite-session-seconds=unknown (known reports=0, unknown=1)" in result.stdout
    assert "testcase phase delta=unknown; testsuite session delta=unknown" in result.stdout

    record = _record(_run("--json", *args))
    observations = record["baseline"]["observations"]
    assert observations["phase_time_known_cases"] == 0
    assert observations["phase_time_unknown_cases"] == 1
    assert observations["session_time_known_reports"] == 0
    assert observations["session_time_unknown_reports"] == 1
    assert record["comparison"]["testcase_phase_seconds_delta"] is None
    assert record["comparison"]["testsuite_session_seconds_delta"] is None


def test_human_pulse_labels_partial_baseline_times_partial(tmp_path):
    before_known = tmp_path / "before-known.xml"
    before_known.write_text(
        '<testsuite time="2"><testcase name="known" time="1" />'
        '<testcase name="unknown" /></testsuite>',
        encoding="utf-8")
    before_session_unknown = tmp_path / "before-session-unknown.xml"
    before_session_unknown.write_text(
        '<testsuite><testcase name="known-case-time" time="3" /></testsuite>',
        encoding="utf-8")
    after = tmp_path / "after.xml"
    after.write_text(
        '<testsuite time="1"><testcase name="timed" time="1" /></testsuite>',
        encoding="utf-8")
    args = (
        "--before-junit-report", str(before_known),
        "--before-junit-report", str(before_session_unknown),
        "--junit-report", str(after),
    )

    result = _run(*args)

    assert result.returncode == 0, result.stderr
    assert "testcase-phase-seconds=partial 4.000000 " \
           "(known cases=2, unknown=1)" in result.stdout
    assert "testsuite-session-seconds=partial 2.000000 " \
           "(known reports=1, unknown=1)" in result.stdout

    record = _record(_run("--json", *args))
    observations = record["baseline"]["observations"]
    assert observations["phase_time_known_cases"] == 2
    assert observations["phase_time_unknown_cases"] == 1
    assert observations["session_time_known_reports"] == 1
    assert observations["session_time_unknown_reports"] == 1
    assert record["comparison"]["testcase_phase_seconds_delta"] is None
    assert record["comparison"]["testsuite_session_seconds_delta"] is None


@pytest.mark.parametrize("inventory", [
    '{"schema":"cairn-test-inventory/1","schema":"cairn-test-inventory/1",'
    '"counting_method":"recursive-test-files-utf8-replace-splitlines-v1",'
    '"tiers":[],"total":{"files":0,"lines":0}}',
    '{"schema":"wrong","counting_method":"recursive-test-files-utf8-replace-splitlines-v1",'
    '"tiers":[],"total":{"files":0,"lines":0}}',
    '{"schema":"cairn-test-inventory/1","counting_method":"wrong",'
    '"tiers":[],"total":{"files":0,"lines":0}}',
])
def test_inventory_duplicate_keys_and_wrong_schema_are_rejected(tmp_path, inventory):
    path = tmp_path / "inventory.json"
    path.write_text(inventory, encoding="utf-8")
    result = _run("--tier-inventory", str(path))
    assert result.returncode != 0
    assert "tier-inventory" in result.stderr
    assert str(tmp_path) not in result.stderr


@pytest.mark.parametrize("files,lines,total_files,total_lines", [
    (True, 0, 1, 0),
    (-1, 0, -1, 0),
    (1, 0, 0, 0),
    (1 << 63, 0, 1 << 63, 0),
])
def test_inventory_rejects_bool_negative_overflow_and_unreconciled_totals(
        tmp_path, files, lines, total_files, total_lines):
    value = {
        "schema": "cairn-test-inventory/1",
        "counting_method": "recursive-test-files-utf8-replace-splitlines-v1",
        "tiers": [{"name": "unit", "files": files, "lines": lines}],
        "total": {"files": total_files, "lines": total_lines},
    }
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    result = _run("--tier-inventory", str(path))
    assert result.returncode != 0
    assert "tier-inventory" in result.stderr
    assert str(tmp_path) not in result.stderr


@pytest.mark.parametrize("tiers", [
    [{"name": "unit", "files": 1, "lines": 0},
     {"name": "unit", "files": 1, "lines": 0}],
    [{"name": "../unit", "files": 0, "lines": 0}],
    [{"name": f"tier-{index}", "files": 0, "lines": 0}
     for index in range(33)],
])
def test_inventory_rejects_duplicate_unsafe_and_excess_tiers(tmp_path, tiers):
    path = _inventory(tmp_path / "inventory.json", tiers)
    result = _run("--tier-inventory", str(path))
    assert result.returncode != 0
    assert "tier-inventory" in result.stderr
    assert str(tmp_path) not in result.stderr


def test_inventory_is_bounded_to_64_kibibytes_and_link_safe(tmp_path):
    oversized = tmp_path / "oversized.json"
    oversized.write_bytes(b" " * (64 * 1024 + 1))
    result = _run("--tier-inventory", str(oversized))
    assert result.returncode != 0
    assert "tier-inventory" in result.stderr
    assert str(tmp_path) not in result.stderr

    target = _inventory(tmp_path / "target.json", [
        {"name": "unit", "files": 0, "lines": 0},
    ])
    link = tmp_path / "linked.json"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    result = _run("--tier-inventory", str(link))
    assert result.returncode != 0
    assert str(tmp_path) not in result.stderr

    real_dir = tmp_path / "real"
    real_dir.mkdir()
    _inventory(real_dir / "nested.json", [])
    parent_link = tmp_path / "linked-dir"
    parent_link.symlink_to(real_dir, target_is_directory=True)
    result = _run("--tier-inventory", str(parent_link / "nested.json"))
    assert result.returncode != 0
    assert str(tmp_path) not in result.stderr

    if hasattr(os, "mkfifo"):
        fifo = tmp_path / "inventory.fifo"
        os.mkfifo(fifo)
        result = _run("--tier-inventory", str(fifo))
        assert result.returncode != 0
        assert str(tmp_path) not in result.stderr


def test_no_report_is_honestly_unknown_and_does_not_call_usage_zero():
    record = _record(_run("--json"))
    assert record["case_records"] == 0
    assert record["coverage"]["complete"] is False
    assert record["coverage"]["report_count"] == 0
    assert record["coverage"]["comparability"] == "unknown"
    assert set(record["coverage"]["usage"].values()) == {"UNKNOWN"}
    assert record["coverage"]["private_collection_join"] == "not_performed"


def test_missing_case_and_session_times_remain_separately_unknown(tmp_path):
    report = tmp_path / "untimed.xml"
    report.write_text('<testsuite tests="1"><testcase name="untimed" /></testsuite>',
                      encoding="utf-8")
    record = _record(_run("--json", "--junit-report", str(report)))
    assert record["testcase_phase_seconds"] == 0
    assert record["testsuite_session_seconds"] == 0
    assert record["coverage"]["phase_time_unknown_cases"] == 1
    assert record["coverage"]["session_time_unknown_reports"] == 1


def test_more_than_eight_reports_is_rejected(tmp_path):
    paths = []
    for index in range(9):
        paths.append(str(_junit(tmp_path / f"report-{index}.xml")))
    result = _run(*sum((["--junit-report", path] for path in paths), []))
    assert result.returncode != 0
    assert "at most 8" in result.stderr
    assert str(tmp_path) not in result.stderr


def test_before_and_after_reports_share_the_eight_report_limit(tmp_path):
    paths = [str(_junit(tmp_path / f"report-{index}.xml")) for index in range(9)]
    result = _run(*sum(([
        ("--before-junit-report" if index < 5 else "--junit-report"), path,
    ] for index, path in enumerate(paths)), []))
    assert result.returncode != 0
    assert "at most 8" in result.stderr
    assert str(tmp_path) not in result.stderr


@pytest.mark.parametrize("xml", [
    "<testsuite>",
    '<!DOCTYPE testsuite [<!ENTITY x "bad">]><testsuite>&x;</testsuite>',
    '<testsuite><testcase time="NaN" /></testsuite>',
    '<testsuite><testcase time="-0.1" /></testsuite>',
    '<testsuites time="1"><testsuite time="Infinity" /></testsuites>',
    '<?xml version="1.0" encoding="UTF-16"?><testsuite/>',
    '<testsuite tests="2"><testcase /></testsuite>',
    '<testsuite failures="1"><testcase><error /></testcase></testsuite>',
    '<testsuite><testcase><failure /><skipped /></testcase></testsuite>',
])
def test_invalid_xml_and_impossible_counts_fail_without_echoing_input(tmp_path, xml):
    report = tmp_path / "bad.xml"
    report.write_text(xml, encoding="utf-8")
    result = _run("--json", "--junit-report", str(report))
    assert result.returncode != 0
    assert "pulse incomplete" in result.stderr
    assert str(report) not in result.stderr
    assert xml not in result.stderr


def test_utf16_and_nul_are_rejected_before_xml_parsing(tmp_path):
    utf16 = tmp_path / "utf16.xml"
    utf16.write_bytes('<testsuite/>'.encode("utf-16"))
    nul = tmp_path / "nul.xml"
    nul.write_bytes(b"<testsuite>\0</testsuite>")
    for report in (utf16, nul):
        result = _run("--junit-report", str(report))
        assert result.returncode != 0
        assert str(report) not in result.stderr


def test_missing_and_oversized_reports_fail_with_only_alias_diagnostics(tmp_path):
    missing = tmp_path / "missing.xml"
    result = _run("--junit-report", str(missing))
    assert result.returncode != 0
    assert "report-1" in result.stderr
    assert str(tmp_path) not in result.stderr

    oversized = tmp_path / "large.xml"
    oversized.write_bytes(b" " * (8 * 1024 * 1024 + 1))
    result = _run("--junit-report", str(oversized))
    assert result.returncode != 0
    assert "report-1" in result.stderr
    assert str(tmp_path) not in result.stderr


def test_linked_report_and_fifo_are_refused(tmp_path):
    target = _junit(tmp_path / "target.xml")
    link = tmp_path / "linked.xml"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    result = _run("--junit-report", str(link))
    assert result.returncode != 0
    assert str(tmp_path) not in result.stderr

    real_dir = tmp_path / "real"
    real_dir.mkdir()
    _junit(real_dir / "nested.xml")
    parent_link = tmp_path / "linked-dir"
    parent_link.symlink_to(real_dir, target_is_directory=True)
    result = _run("--junit-report", str(parent_link / "nested.xml"))
    assert result.returncode != 0
    assert str(tmp_path) not in result.stderr

    if hasattr(os, "mkfifo"):
        fifo = tmp_path / "report.fifo"
        os.mkfifo(fifo)
        result = _run("--junit-report", str(fifo))
        assert result.returncode != 0
        assert str(tmp_path) not in result.stderr


def test_pulse_never_executes_git_or_target_python(tmp_path):
    report = _junit(tmp_path / "public.xml")
    inventory = _inventory(tmp_path / "inventory.json", [
        {"name": "unit", "files": 1, "lines": 2},
    ])
    marker = tmp_path / "executed"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("git", "python", "python3"):
        command = bin_dir / name
        command.write_text(f"#!/bin/sh\nprintf x >> '{marker}'\n", encoding="utf-8")
        command.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = str(bin_dir)
    env.pop("GIT_CONFIG_GLOBAL", None)
    result = _run("--json", "--junit-report", str(report),
                  "--tier-inventory", str(inventory), env=env)
    assert result.returncode == 0, result.stderr
    assert not marker.exists()


def test_ordinary_history_and_snapshot_use_verified_git_reads(tmp_path):
    repo = tmp_path / "repo"
    _seed_history(repo)

    result = _run_ordinary("--since", "2026-11-01", "--root", str(repo),
                           "--snapshot")

    assert result.returncode == 0, result.stderr
    assert "gauge: 2026-11-02 |" in result.stdout
    assert "gauge: every touched path is classified." in result.stdout
    snapshot = repo / "dev" / "measurement" / "gauge-2026-11-06.md"
    assert snapshot.is_file()
    assert snapshot.read_text(encoding="utf-8").startswith(
        "# Gauge snapshot -- 2026-11-06\n")


def _gauge_route_success_driver() -> str:
    return f'''\
import os
import contextlib
import io
import runpy
from pathlib import Path
module = runpy.run_path(os.environ["CAIRN_TEST_CALLER"], run_name="_route_gauge")
root = Path(os.environ["CAIRN_TEST_TARGET_ROOT"])
code = module["main"](["--since", "2026-11-01", "--root", str(root), "--snapshot"])
assert code == 0
snapshot = root / "dev/measurement/gauge-2026-11-06.md"
assert snapshot.read_text(encoding="utf-8").startswith("# Gauge snapshot -- 2026-11-06\\n")
empty_out = io.StringIO()
with contextlib.redirect_stdout(empty_out):
    assert module["main"](["--since", "2099-01-01", "--root", str(root)]) == 0
assert empty_out.getvalue().startswith("gauge: week | dev | security-machinery | other-machinery | product | product share\\n")
assert empty_out.getvalue().endswith("gauge: every touched path is classified.\\n")
print("route-positive")
'''


def _gauge_route_refusal_driver() -> str:
    return f'''\
import contextlib
import io
import os
import runpy
from pathlib import Path
module = runpy.run_path(os.environ["CAIRN_TEST_CALLER"], run_name="_route_gauge")
root = Path(os.environ["CAIRN_TEST_TARGET_ROOT"])
out, err = io.StringIO(), io.StringIO()
with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
    code = module["main"](["--since", "2026-11-01", "--root", str(root), "--snapshot"])
assert code == 2
assert err.getvalue() == "gauge: Git history is unavailable; no measurement was produced.\\n"
assert not (root / "dev/measurement/gauge-2026-11-06.md").exists()
print("route-refused")
'''


def _seed_gauge_route_repo(root: Path) -> None:
    _seed_history(root)


# Declared exception (internal hook): Hook: internal route name _numstat bound by the shared route helper so a target-local git path can shadow Git. No public route makes the target's own .
def test_gauge_numstat_refuses_target_local_path_git_route(tmp_path):
    clean, _safe, _unsafe = _assert_public_route_triplet(
        tmp_path / "gauge-numstat", "tests/gauge.py", "_numstat",
        ("log", "--since=2026-11-01", "--numstat", "--date=short",
         "--pretty=format:C%cd", "--no-merges"),
        _gauge_route_success_driver(), _gauge_route_refusal_driver(),
        seed=_seed_gauge_route_repo)
    assert "gauge: 2026-11-02 |" in clean.stdout
    assert "gauge: wrote dev/measurement/gauge-2026-11-06.md" in clean.stdout
    assert clean.stdout.endswith("route-positive\n")


# Declared exception (internal hook): Hook: internal route name _snapshot_date bound by the shared route helper so a target-local git path can shadow Git. No public route does this.
def test_gauge_snapshot_date_refuses_target_local_path_git_route(tmp_path):
    clean, _safe, _unsafe = _assert_public_route_triplet(
        tmp_path / "gauge-snapshot-date", "tests/gauge.py", "_snapshot_date",
        ("log", "-1", "--date=short", "--pretty=format:%cd"),
        _gauge_route_success_driver(), _gauge_route_refusal_driver(),
        seed=_seed_gauge_route_repo)
    assert "gauge: 2026-11-02 |" in clean.stdout
    assert "gauge: wrote dev/measurement/gauge-2026-11-06.md" in clean.stdout
    assert clean.stdout.endswith("route-positive\n")


def test_ordinary_history_failure_is_not_reported_as_empty_measurement(tmp_path):
    nonrepo = tmp_path / "not-a-repository"
    nonrepo.mkdir()

    result = _run_ordinary("--root", str(nonrepo), "--snapshot")

    assert result.returncode == 2
    assert result.stderr == (
        "gauge: Git history is unavailable; no measurement was produced.\n")
    assert "every touched path is classified" not in result.stdout
    assert not (nonrepo / "dev" / "measurement").exists()


def test_pulse_rejects_snapshot_and_target_root():
    assert _run("--snapshot").returncode != 0
    result = subprocess.run(
        [sys.executable, str(GAUGE), "--pulse", "--root", str(ROOT)],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0


def test_json_without_pulse_refuses_before_git(monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("gauge_cli", GAUGE)
    gauge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gauge)

    def unexpected_git(*args, **kwargs):
        pytest.fail("--json without --pulse must not invoke Git")

    monkeypatch.setattr(gauge.subprocess, "run", unexpected_git)
    with pytest.raises(SystemExit) as stopped:
        gauge.main(["--json"])
    assert stopped.value.code == 2


def test_unsafe_label_is_not_echoed(tmp_path):
    report = _junit(tmp_path / "report.xml")
    result = _run("--junit-report", str(report), "--commit-label", str(tmp_path))
    assert result.returncode != 0
    assert "report labels" in result.stderr
    assert str(tmp_path) not in result.stderr


def test_mismatched_before_labels_are_reported_without_equivalence_claim(tmp_path):
    before = _junit(tmp_path / "before.xml")
    after = _junit(tmp_path / "after.xml")
    record = _record(_run(
        "--json", "--before-junit-report", str(before),
        "--junit-report", str(after),
        "--before-commit-label", "commit-a", "--commit-label", "commit-b",
        "--before-python-label", "3.13.12", "--python-label", "3.13.13",
        "--before-selection-label", "bounded", "--selection-label", "wide",
        "--before-seed-label", "0", "--seed-label", "1",
    ))
    assert record["comparison"]["snapshot_commits_distinct"] is True
    assert record["comparison"]["labels"]["python_selection_seed"] == "labels_differ"
    assert record["comparison"]["case_record_delta"] == 0
    assert record["comparison"]["testcase_phase_seconds_delta"] == 0
    assert record["comparison"]["testsuite_session_seconds_delta"] == 0


def test_non_pulse_mode_rejects_before_and_inventory_inputs(tmp_path):
    inventory = _inventory(tmp_path / "inventory.json", [])
    result = subprocess.run(
        [sys.executable, str(GAUGE), "--tier-inventory", str(inventory)],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert "require --pulse" in result.stderr


def test_explicit_artifact_snapshot_runs_producer_into_pulse(tmp_path):
    root = tmp_path / "public"
    (root / "dev" / "plans").mkdir(parents=True)
    (root / "dev" / "plans" / "example.md").write_text(
        "# Example\n\n## Scope\nWords here.\n\n"
        "## Code review -- Reviewer -- 2026-11-06\n**Model**: Codex 5.3\nReviewed.\n",
        encoding="utf-8")
    (root / "dev" / "plans" / "example.code-review.md").write_text(
        "**Parent plan**: dev/plans/example.md\n\n"
        "## Code review -- Reviewer -- 2026-11-06\n**Model**: Sol\nLooks good.\n",
        encoding="utf-8")
    (root / "AGENTS.md").write_text("Loaded guidance.\n", encoding="utf-8")
    (root / "dev" / "agent_collaboration.md").write_text(
        "Deliberation only.\n", encoding="utf-8")
    bundle = tmp_path / "artifacts.json"
    produced = subprocess.run(
        [sys.executable, str(ROOT / "tests" / "audit_report.py"),
         "--pulse-input", "--root", str(root), "--week", "2026-W45",
         "--project-alias", "cairn", "--artifact", "dev/plans/example.md",
         "--artifact", "dev/plans/example.code-review.md",
         "--always-loaded", "AGENTS.md", "--deliberation",
         "dev/agent_collaboration.md", "--model-tier", "Codex 5.3=high",
         "--model-tier", "Sol=medium"],
        cwd=tmp_path, capture_output=True, text=True, check=False)
    assert produced.returncode == 0, produced.stderr
    bundle.write_text(produced.stdout, encoding="utf-8")
    record = _record(_run("--json", "--artifact-input", str(bundle)))
    artifacts = record["artifacts"]
    assert artifacts["source"] == "explicit_public_snapshot"
    assert artifacts["window"]["week"] == "2026-W45"
    assert artifacts["coverage"]["completeness"] == "unknown"
    assert artifacts["summary"]["artifact_count"] == 1
    assert artifacts["parents"][0]["review_passes"] == 2
    assert artifacts["model_records"]["by_tier"]["high"] == 1
    assert artifacts["model_records"]["by_tier"]["medium"] == 1
    assert artifacts["always_loaded"]["estimated_tokens"] == round(
        len("Loaded guidance.\n") / 4)
    assert "metered" in artifacts["model_records"]["source"]


def test_full_pulse_public_parity(tmp_path):
    report = _junit(tmp_path / "report.xml")
    before_report = _junit(tmp_path / "before-report.xml")
    after_inventory = _inventory(
        tmp_path / "inventory.json", [{"name": "unit", "files": 1, "lines": 10}])
    before_inventory = _inventory(
        tmp_path / "before-inventory.json", [{"name": "unit", "files": 1, "lines": 8}])
    aggregate = tmp_path / "meter.json"
    aggregate.write_text(json.dumps({
        "schema": "cairn-meter-project/2", "project_alias": "cairn",
        "ratio_version": "cairn-api-token-index/2026-11-06",
        "aggregates": [{
            "week": "2026-W45", "day": "2026-11-05", "artifact": "src/app.py",
            "tool": "codex", "model": "gpt-5.3-codex",
            "model_provenance": "selected_context", "effective_model": None,
            "events": 1, "unknown_events": 0,
            "kinds": {"fresh_input": 12, "cache_read": 8,
                      "cache_write": 0, "output": 4},
            "reference_tokens": {"fresh_input": None, "cache_read": None,
                                 "cache_write": None, "output": None, "total": None},
        }],
        "wait": {"coverage": "unknown",
                 "observed": {"executions": 1, "execution_ms": 2000,
                              "wall_wait_ms": 1000},
                 "by_day": [{"day": "2026-11-05", "executions": 1,
                             "execution_ms": 2000, "wall_wait_ms": 1000}],
                 "by_artifact": [{"day": "2026-11-05", "artifact": "src/app.py",
                                  "executions": 1, "execution_ms": 1000,
                                  "wall_wait_ms": 1000}]},
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }), encoding="utf-8")
    artifact = tmp_path / "artifacts.json"
    artifact.write_text(json.dumps({
        "schema": "cairn-pulse-artifacts/1", "project_alias": "cairn",
        "week": "2026-W45", "commit_label": "after",
        "files": [{"artifact": "dev/plans/example.md", "text": "# Public plan\n"}],
        "always_loaded": [], "deliberation": [], "model_tiers": {},
    }), encoding="utf-8")
    inputs = ["--junit-report", str(report),
              "--before-junit-report", str(before_report),
              "--tier-inventory", str(after_inventory),
              "--before-tier-inventory", str(before_inventory),
              "--meter-aggregate", str(aggregate),
              "--artifact-input", str(artifact),
              "--commit-label", "after", "--python-label", "python313",
              "--selection-label", "focused", "--seed-label", "seed-a",
              "--before-commit-label", "before", "--before-python-label", "python313",
              "--before-selection-label", "focused", "--before-seed-label", "seed-a"]

    def run_shared(*args):
        return subprocess.run([sys.executable, str(PULSE), *args], cwd=ROOT,
                              capture_output=True, text=True, check=False)

    for args in (("--json", *inputs), tuple(inputs), ("--json",), ()):
        gauge_args = ("--json", *args[1:]) if args and args[0] == "--json" else args
        gauge = _run(*gauge_args)
        shared = run_shared(*args)
        assert gauge.returncode == shared.returncode == 0, (gauge.stderr, shared.stderr)
        if args and args[0] == "--json":
            assert json.loads(gauge.stdout) == json.loads(shared.stdout)
        else:
            assert gauge.stdout == shared.stdout


def test_pulse_loader_uses_source_sibling_through_leaf_symlink(tmp_path):
    alias_dir = tmp_path / "alias"
    alias_dir.mkdir()
    alias = alias_dir / "gauge.py"
    try:
        alias.symlink_to(GAUGE)
    except (OSError, NotImplementedError):
        pytest.skip("file symlinks unavailable")
    (alias_dir / "pulse.py").write_text(
        "raise RuntimeError('hostile sibling selected')\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(alias), "--pulse"], cwd=ROOT,
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert "hostile sibling selected" not in result.stderr


def test_artifact_snapshot_mismatch_and_secret_fail_closed(tmp_path):
    bundle = {
        "schema": "cairn-pulse-artifacts/1", "project_alias": "other",
        "week": "2026-W45", "commit_label": None,
        "files": [{"artifact": "dev/plans/x.md", "text": "SECRET-CONTENT"}],
        "always_loaded": [], "deliberation": [], "model_tiers": {},
    }
    path = tmp_path / "bundle.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    meter = tmp_path / "meter.json"
    meter.write_text(json.dumps({
        "schema": "cairn-meter-project/1", "project_alias": "cairn",
        "ratio_version": "cairn-api-token-index/2026-11-06", "aggregates": [],
        "wait": {"seconds": None, "coverage": "unknown"},
        "coverage": {"global": "unknown", "reasons": ["unknown"]},
    }), encoding="utf-8")
    bad = _run("--json", "--artifact-input", str(path),
               "--meter-aggregate", str(meter))
    assert bad.returncode != 0
    assert "SECRET-CONTENT" not in bad.stderr
    assert str(tmp_path) not in bad.stderr


def test_omitted_artifact_snapshot_is_unknown_not_zero():
    record = _record(_run("--json"))
    assert record["artifacts"]["source"] == "not_supplied"
    assert record["artifacts"]["summary"]["artifact_count"] is None
    assert record["artifacts"]["always_loaded"] is None


def test_artifact_bundle_empty_manifests_are_zero_only_when_explicit(tmp_path):
    bundle = {
        "schema": "cairn-pulse-artifacts/1", "project_alias": "cairn",
        "week": "2026-W45", "commit_label": None,
        "files": [{"artifact": "dev/plans/x.md", "text": "Public plan.\n"}],
        "always_loaded": [], "deliberation": [], "model_tiers": {},
    }
    path = tmp_path / "empty-manifests.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    artifacts = _record(_run("--json", "--artifact-input", str(path)))["artifacts"]
    assert artifacts["always_loaded"]["files"] == 0
    assert artifacts["always_loaded"]["chars"] == 0
    assert artifacts["always_loaded"]["estimated_tokens"] == 0
    assert artifacts["deliberation"]["completeness"] == "unknown"


def test_artifact_week_stays_separate_from_meter_week(tmp_path):
    bundle = {
        "schema": "cairn-pulse-artifacts/1", "project_alias": "cairn",
        "week": "2026-W45", "commit_label": None,
        "files": [{"artifact": "dev/plans/x.md", "text": "Public plan.\n"}],
        "always_loaded": [], "deliberation": [], "model_tiers": {},
    }
    artifact_path = tmp_path / "artifacts.json"
    artifact_path.write_text(json.dumps(bundle), encoding="utf-8")
    meter_path = tmp_path / "meter.json"
    meter_path.write_text(json.dumps({
        "schema": "cairn-meter-project/1", "project_alias": "cairn",
        "ratio_version": "cairn-api-token-index/2026-11-06", "aggregates": [{
            "week": "2026-W44", "day": "2026-10-30", "artifact": "src/a.py",
            "tool": "codex", "model": None, "model_provenance": "unknown",
            "effective_model": None, "events": 1, "unknown_events": 1,
            "kinds": {"fresh_input": None, "cache_read": None,
                      "cache_write": None, "output": None},
            "reference_tokens": {"fresh_input": None, "cache_read": None,
                                 "cache_write": None, "output": None, "total": None},
        }], "wait": {"seconds": None, "coverage": "unknown"},
        "coverage": {"global": "unknown", "reasons": ["unknown"]},
    }), encoding="utf-8")
    record = _record(_run("--json", "--artifact-input", str(artifact_path),
                          "--meter-aggregate", str(meter_path)))
    assert record["artifacts"]["window"]["week"] == "2026-W45"
    assert record["project_usage"]["aggregates"][0]["week"] == "2026-W44"


def test_artifact_bundle_refuses_duplicate_keys_controls_and_secret_echo(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(
        '{"schema":"cairn-pulse-artifacts/1","schema":"SECRET",'
        '"private":"SECRET"}', encoding="utf-8")
    duplicate = _run("--json", "--artifact-input", str(path))
    assert duplicate.returncode != 0
    assert "SECRET" not in duplicate.stderr
    assert str(tmp_path) not in duplicate.stderr

    value = {
        "schema": "cairn-pulse-artifacts/1", "project_alias": "cairn",
        "week": "2026-W45", "commit_label": None,
        "files": [{"artifact": "dev/plans/x.md", "text": "SECRET\u0001"}],
        "always_loaded": [], "deliberation": [], "model_tiers": {},
    }
    path.write_text(json.dumps(value), encoding="utf-8")
    control = _run("--json", "--artifact-input", str(path))
    assert control.returncode != 0
    assert "SECRET" not in control.stderr
    assert str(tmp_path) not in control.stderr


@pytest.mark.parametrize(
    "file_count, model_count, extra_field, accepted",
    [
        pytest.param(512, 128, False, True, id="at-the-limits"),
        pytest.param(513, 1, False, False, id="one-file-over"),
        pytest.param(1, 129, False, False, id="one-model-family-over"),
        pytest.param(1, 1, True, False, id="unknown-field"),
    ],
)
def test_artifact_bundle_refuses_unknown_fields_and_counts_over_the_limits(
    tmp_path, file_count, model_count, extra_field, accepted
):
    value = {
        "schema": "cairn-pulse-artifacts/1", "project_alias": "cairn",
        "week": "2026-W45", "commit_label": None,
        "files": [{"artifact": f"items/{index:03d}.md", "text": "x"}
                  for index in range(file_count)],
        "always_loaded": [], "deliberation": [],
        "model_tiers": {f"Family {index}": "high" for index in range(model_count)},
    }
    if extra_field:
        value["unexpected"] = True
    path = tmp_path / "bundle.json"
    path.write_text(json.dumps(value), encoding="utf-8")

    result = _run("--json", "--artifact-input", str(path))

    assert (result.returncode == 0) is accepted, result.stderr


def test_artifact_bundle_reader_rejects_link_and_oversize(tmp_path):
    value = {
        "schema": "cairn-pulse-artifacts/1", "project_alias": "cairn",
        "week": "2026-W45", "commit_label": None,
        "files": [{"artifact": "dev/plans/x.md", "text": "x"}],
        "always_loaded": [], "deliberation": [], "model_tiers": {},
    }
    target = tmp_path / "valid.json"
    target.write_text(json.dumps(value), encoding="utf-8")
    link = tmp_path / "linked.json"
    symlink_available = True
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        symlink_available = False
    if symlink_available:
        linked = _run("--json", "--artifact-input", str(link))
        assert linked.returncode != 0
        assert str(tmp_path) not in linked.stderr

    oversized = tmp_path / "oversized.json"
    oversized.write_bytes(b" " * (8 * 1024 * 1024 + 1))
    too_large = _run("--json", "--artifact-input", str(oversized))
    assert too_large.returncode != 0
    assert str(tmp_path) not in too_large.stderr


def test_artifact_producer_does_not_run_git_or_import_target_modules(tmp_path):
    root = tmp_path / "checkout"
    root.mkdir()
    (root / ".git").mkdir()
    (root / "plan.md").write_text("Explicitly selected.\n", encoding="utf-8")
    marker = tmp_path / "executed"
    target = root / "target.py"
    target.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n",
                      encoding="utf-8")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    git = bin_dir / "git"
    git.write_text(f"#!/bin/sh\nprintf x >> '{marker}'\n", encoding="utf-8")
    git.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = str(bin_dir)
    output = subprocess.run(
        [sys.executable, str(ROOT / "tests" / "audit_report.py"),
         "--pulse-input", "--root", str(root), "--week", "2026-W45",
         "--project-alias", "cairn", "--artifact", "plan.md"],
        cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    assert output.returncode == 0, output.stderr
    assert not marker.exists()
    assert "Explicitly selected." not in output.stderr

    outside = tmp_path / "outside.md"
    outside.write_text("PRIVATE OUTSIDE", encoding="utf-8")
    labels = ["../outside.md"]
    try:
        (root / "linked.md").symlink_to(outside)
    except (OSError, NotImplementedError):
        pass
    else:
        labels.append("linked.md")
    for label in labels:
        refused = subprocess.run(
            [sys.executable, str(ROOT / "tests" / "audit_report.py"),
             "--pulse-input", "--root", str(root), "--week", "2026-W45",
             "--project-alias", "cairn", "--artifact", label],
            cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
        assert refused.returncode != 0
        assert "PRIVATE OUTSIDE" not in refused.stderr
        assert str(tmp_path) not in refused.stderr


class TestGaugePhysicalBinding:
    def test_real_cli_executes_its_pinned_helper(self, tmp_path: Path) -> None:
        _assert_bound_member_positive(tmp_path, "tests/gauge.py")

    def test_real_cli_resolves_linked_tools_parent_with_caller_and_helper(
            self, tmp_path: Path) -> None:
        _assert_linked_caller_parent_positive(tmp_path, "tests/gauge.py")

    @pytest.mark.parametrize("mutation", _BINDING_MUTATIONS)
    def test_real_cli_refuses_each_binding_mutation(
            self, mutation: str, tmp_path: Path) -> None:
        _assert_bound_member_mutation(tmp_path, "tests/gauge.py", mutation)


def test_project_meter_v4_validation_and_rendering(tmp_path: Path) -> None:
    import copy

    meter = tmp_path / "meter-v4.json"
    value = {
        "schema": "cairn-meter-project/4",
        "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2026-11-22",
        "aggregates": [
            {
                "week": "2026-W45", "day": "2026-11-05",
                "plan": "dev/plans/p1.md", "step": "C1", "tie_status": "tied",
                "tool": "claude", "model": "claude-fable-5-2",
                "model_provenance": "usage_record", "effective_model": "claude-fable-5-2",
                "tier": "frontier",
                "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 10, "cache_read": 0, "cache_write": 0, "output": 2},
                "reference_tokens": {
                    "fresh_input": "50", "cache_read": "0",
                    "cache_write": "0", "output": "50", "total": "100",
                },
            },
            {
                "week": "2026-W45", "day": "2026-11-05",
                "plan": None, "step": None, "tie_status": "untied",
                "tool": "codex", "model": None,
                "model_provenance": "unknown", "effective_model": None,
                "tier": "unknown",
                "events": 1, "unknown_events": 1,
                "kinds": {"fresh_input": 3, "cache_read": None, "cache_write": None, "output": 1},
                "reference_tokens": {
                    "fresh_input": None, "cache_read": None,
                    "cache_write": None, "output": None, "total": None,
                },
            },
            {
                "week": "2026-W45", "day": "2026-11-04",
                "plan": None, "step": None, "tie_status": "before_run_tracking",
                "tool": "claude", "model": None,
                "model_provenance": "unknown", "effective_model": None,
                "tier": "unknown",
                "events": 1, "unknown_events": 1,
                "kinds": {"fresh_input": 5, "cache_read": None, "cache_write": None, "output": 1},
                "reference_tokens": {
                    "fresh_input": None, "cache_read": None,
                    "cache_write": None, "output": None, "total": None,
                },
            },
        ],
        "by_tier": [
            {
                "tier": "frontier", "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 10, "cache_read": 0, "cache_write": 0, "output": 2},
                "reference_tokens": {
                    "fresh_input": "50", "cache_read": "0",
                    "cache_write": "0", "output": "50", "total": "100",
                },
            },
            {
                "tier": "unknown", "events": 2, "unknown_events": 2,
                "kinds": {"fresh_input": 8, "cache_read": None, "cache_write": None, "output": 2},
                "reference_tokens": {
                    "fresh_input": None, "cache_read": None,
                    "cache_write": None, "output": None, "total": None,
                },
            },
        ],
        "by_plan_step": [
            {
                "plan": "dev/plans/p1.md", "step": "C1",
                "model": "claude-fable-5-2", "tier": "frontier",
                "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 10, "cache_read": 0, "cache_write": 0, "output": 2},
                "reference_tokens": {
                    "fresh_input": "50", "cache_read": "0",
                    "cache_write": "0", "output": "50", "total": "100",
                },
                "first_at": "2026-11-05T10:00:00Z", "last_at": "2026-11-05T10:00:00Z",
            },
        ],
        "by_plan": [
            {
                "plan": "dev/plans/p1.md",
                "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 10, "cache_read": 0, "cache_write": 0, "output": 2},
                "reference_tokens": {
                    "fresh_input": "50", "cache_read": "0",
                    "cache_write": "0", "output": "50", "total": "100",
                },
                "first_at": "2026-11-05T10:00:00Z", "last_at": "2026-11-05T10:00:00Z",
            },
        ],
        "untied": {
            "events": 1, "unknown_events": 1,
            "kinds": {"fresh_input": 3, "cache_read": None, "cache_write": None, "output": 1},
            "reference_tokens": {
                "fresh_input": None, "cache_read": None,
                "cache_write": None, "output": None, "total": None,
            },
        },
        "before_run_tracking": {
            "events": 1, "unknown_events": 1,
            "kinds": {"fresh_input": 5, "cache_read": None, "cache_write": None, "output": 1},
            "reference_tokens": {
                "fresh_input": None, "cache_read": None,
                "cache_write": None, "output": None, "total": None,
            },
        },
        "stage_skipped_lines": 3,
        "wait": {
            "coverage": "unknown",
            "observed": {"executions": 2, "execution_ms": 2000, "wall_wait_ms": 1500},
            "by_day": [{"day": "2026-11-05", "executions": 2,
                        "execution_ms": 2000, "wall_wait_ms": 1500}],
            "by_plan_step": [{"day": "2026-11-05", "plan": "dev/plans/p1.md", "step": "C1",
                              "executions": 1, "execution_ms": 1000, "wall_wait_ms": 1000}],
        },
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }
    meter.write_text(json.dumps(value), encoding="utf-8")
    record = _record(_run("--json", "--meter-aggregate", str(meter)))
    assert record["project_usage"]["stage_skipped_lines"] == 3
    text = _run("--meter-aggregate", str(meter))
    assert text.returncode == 0, text.stderr
    assert "plan=dev/plans/p1.md step=C1" in text.stdout
    assert "untied" in text.stdout
    assert "before_run_tracking" in text.stdout
    assert "stage skipped-lines=3" in text.stdout
    assert "run_key" not in text.stdout

    # Valid 201-row export with overflow "other" at index [200] passes.
    overflow_val = {
        "schema": "cairn-meter-project/4",
        "project_alias": "sample",
        "ratio_version": "cairn-api-token-index/2026-11-22",
        "aggregates": [
            {
                "week": "2026-W45", "day": "2026-11-05",
                "plan": f"dev/plans/m{i:03d}.md", "step": f"S{i:03d}", "tie_status": "tied",
                "tool": "claude", "model": "claude-fable-5-2",
                "model_provenance": "usage_record", "effective_model": "claude-fable-5-2",
                "tier": "frontier", "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 1, "cache_read": 0, "cache_write": 0, "output": 0},
                "reference_tokens": {"fresh_input": "5", "cache_read": "0",
                                     "cache_write": "0", "output": "0", "total": "5"},
            }
            for i in range(202)
        ],
        "by_tier": [{
            "tier": "frontier", "events": 202, "unknown_events": 0,
            "kinds": {"fresh_input": 202, "cache_read": 0, "cache_write": 0, "output": 0},
            "reference_tokens": {"fresh_input": "1010", "cache_read": "0",
                                 "cache_write": "0", "output": "0", "total": "1010"},
        }],
        "by_plan_step": [
            {
                "plan": f"dev/plans/m{i:03d}.md", "step": f"S{i:03d}",
                "model": "claude-fable-5-2", "tier": "frontier",
                "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 1, "cache_read": 0, "cache_write": 0, "output": 0},
                "reference_tokens": {"fresh_input": "5", "cache_read": "0",
                                     "cache_write": "0", "output": "0", "total": "5"},
                "first_at": "2026-11-05T12:00:00Z", "last_at": "2026-11-05T12:00:00Z",
            }
            for i in range(200)
        ] + [{
            "plan": "other", "step": "other", "model": None, "tier": "unknown",
            "events": 2, "unknown_events": 0,
            "kinds": {"fresh_input": 2, "cache_read": 0, "cache_write": 0, "output": 0},
            "reference_tokens": {"fresh_input": "10", "cache_read": "0",
                                 "cache_write": "0", "output": "0", "total": "10"},
            "first_at": "2026-11-05T10:00:00Z", "last_at": "2026-11-05T11:00:00Z",
        }],
        "by_plan": [
            {
                "plan": f"dev/plans/m{i:03d}.md", "events": 1, "unknown_events": 0,
                "kinds": {"fresh_input": 1, "cache_read": 0, "cache_write": 0, "output": 0},
                "reference_tokens": {"fresh_input": "5", "cache_read": "0",
                                     "cache_write": "0", "output": "0", "total": "5"},
                "first_at": ("2026-11-05T11:00:00Z" if i == 200 else ("2026-11-05T10:00:00Z" if i == 201 else "2026-11-05T12:00:00Z")),
                "last_at": ("2026-11-05T11:00:00Z" if i == 200 else ("2026-11-05T10:00:00Z" if i == 201 else "2026-11-05T12:00:00Z")),
            }
            for i in range(202)
        ],
        "untied": None,
        "before_run_tracking": None,
        "stage_skipped_lines": 0,
        "wait": {"coverage": "unknown", "observed": None, "by_day": [], "by_plan_step": []},
        "coverage": {"global": "unknown", "reasons": ["global_completeness_unknown"]},
    }
    ov_path = tmp_path / "meter-v4-overflow.json"
    ov_path.write_text(json.dumps(overflow_val), encoding="utf-8")
    assert _run("--json", "--meter-aggregate", str(ov_path)).returncode == 0

    def reject(mutator):
        bad = copy.deepcopy(value)
        mutator(bad)
        meter.write_text(json.dumps(bad), encoding="utf-8")
        assert _run("--json", "--meter-aggregate", str(meter)).returncode == 2

    reject(lambda d: d["aggregates"][0].update(plan=None))
    reject(lambda d: d["aggregates"][1].update(step="C1"))
    reject(lambda d: d["by_plan_step"][0].update(plan="dev/plans/bad\x9b.md"))
    reject(lambda d: d["by_plan_step"][0].update(plan="dev:plans/bad.md"))
    reject(lambda d: d["by_plan_step"][0].update(plan="../escape"))
    reject(lambda d: d["by_plan_step"][0].update(step="before_run_tracking"))
    reject(lambda d: d["by_plan_step"][0].update(plan="other", step="other", model=None, tier="unknown"))
    reject(lambda d: d["by_plan_step"][0].update(first_at="2026-11-05T11:00:00Z"))
    reject(lambda d: d.update(stage_skipped_lines=True))
    reject(lambda d: d["by_plan_step"][0].update(events=99))
    reject(lambda d: d["wait"]["by_plan_step"][0].update(wall_wait_ms=9999))
