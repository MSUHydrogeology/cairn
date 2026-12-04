# SPDX-License-Identifier: MIT
"""What a person relies on from the archive tool, in a throwaway Git repository.

A plan that is not ready is refused and nothing moves. A ready plan is moved with
`git mv`, marked archived, and gets a cost table from the saved meter report. Other
tracked files that cite the plan's path, or link to it, are repointed, except
files already in an archive folder, which keep their bytes.

Guards:
- dev/tools/archive.py

Whole-file guard reasons:
dev/tools/archive.py — every test runs the tool's public `archive` entry on a real repository.
"""

import json
import os
import runpy
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
PLAN = "dev/plans/2026-01-01-sample.md"
ARCHIVED = "dev/plans/archive/2026-01-01-sample.md"


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


@pytest.fixture()
def repo(tmp_path):
    root = tmp_path.resolve()
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@t")
    git(root, "config", "user.name", "t")
    git(root, "config", "commit.gpgsign", "false")
    tools = root / "dev/tools"
    tools.mkdir(parents=True)
    for name in ("archive.py", "git_read.py", "meter.py", "pulse.py"):
        shutil.copy2(ROOT / "dev/tools" / name, tools / name)
    (root / "dev/plans").mkdir()
    return root


def commit_plan(root, status, extra=None):
    (root / PLAN).write_text(f"# Plan\n\n**Status**: {status}\n\n## Work\n\nDone.\n",
                             encoding="utf-8")
    for name, text in (extra or {}).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        with open(root / name, "w", encoding="utf-8", newline="\n") as handle:  # byte-exact on Windows
            handle.write(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "plan")


def run_archive(root, monkeypatch, report=None):
    # The tool imports its siblings in this process; keep bytecode out of the scratch repo.
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    namespace = runpy.run_path(str(root / "dev/tools/archive.py"), run_name="archive_test")
    archive = namespace["archive"]
    archive.__globals__["_saved_costs"] = lambda _root: (
        (report, "Saved Meter report age 1 min. Overall coverage is unknown.") if report
        else (None, "Meter collection is disabled"))
    monkeypatch.chdir(root)
    return archive(root, [PLAN])


def test_a_plan_that_is_not_ready_is_refused_and_nothing_moves(repo, monkeypatch):
    commit_plan(repo, "implementing")
    with pytest.raises(ValueError, match="not ready to archive"):
        run_archive(repo, monkeypatch)
    assert (repo / PLAN).exists() and not (repo / ARCHIVED).exists()
    assert git(repo, "status", "--porcelain").stdout == ""


def test_a_ready_plan_is_moved_marked_archived_and_gets_its_cost_table(repo, monkeypatch):
    commit_plan(repo, "ready-to-archive")
    report = {"by_plan_step": [{"plan": PLAN, "step": "C1", "model": "m", "tier": "high",
                                "events": 3, "reference_tokens": {"total": 1200}}],
              "wait": {"by_plan_step": []}}
    run_archive(repo, monkeypatch, report)
    text = (repo / ARCHIVED).read_text(encoding="utf-8")
    assert "**Status**: archived" in text
    assert "| Agent turnaround |" in text
    assert "| C1 | m | high | 3 | 1200 | unknown | unknown |" in text
    assert "Commits: 1 before the archive commit (changed the plan or name it)." in text
    staged = git(repo, "status", "--porcelain").stdout
    assert f"R  {PLAN} -> {ARCHIVED}" in staged or f"RM {PLAN} -> {ARCHIVED}" in staged


def test_a_graph_run_inside_a_declared_step_lands_in_that_steps_test_time(repo, monkeypatch):
    commit_plan(repo, "ready-to-archive")
    declared = datetime(2027, 1, 15, 8, 0, 0, tzinfo=timezone.utc)
    stamp = declared.strftime("%Y-%m-%dT%H:%M:%SZ")
    began = declared.timestamp() + 60
    stages = [{"event": "stage", "ts": stamp, "run": "run-a", "plan": PLAN, "step": "C1"},
              {"event": "stage", "ts": stamp, "run": "run-b", "plan": PLAN, "step": "C2"}]
    runs = [{"start": began, "end": began + 4.5, "status": 0, "run": "run-a"},
            {"start": began + 10, "end": began + 11, "status": 0, "run": "run-unknown"},
            {"start": began + 20, "end": began + 25, "status": 0, "run": None}]
    (repo / "dev/intents.jsonl").write_text("".join(json.dumps(s) + "\n" for s in stages), encoding="utf-8")
    (repo / ".git/test-graph").mkdir(parents=True)
    (repo / ".git/test-graph/runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in runs), encoding="utf-8")
    report = {"by_plan_step": [
        {"plan": PLAN, "step": "C1", "model": "m", "tier": "high", "events": 3, "reference_tokens": {"total": 1200}},
        {"plan": PLAN, "step": "C2", "model": "m", "tier": "high", "events": 2, "reference_tokens": {"total": 50}}]}
    run_archive(repo, monkeypatch, report)
    text = (repo / ARCHIVED).read_text(encoding="utf-8")
    assert "| C1 | m | high | 3 | 1200 | 4.5 s | unknown |" in text
    assert "| C2 | m | high | 2 | 50 | none | unknown |" in text


def test_without_meter_costs_the_table_says_unknown(repo, monkeypatch, capsys):
    commit_plan(repo, "ready-to-archive")
    run_archive(repo, monkeypatch)
    assert "| Plan total | unknown |" in (repo / ARCHIVED).read_text(encoding="utf-8")
    assert "costs unknown" in capsys.readouterr().err


@pytest.mark.skipif(os.open not in os.supports_dir_fd, reason="the pilot recorder requires directory-relative open")
@pytest.mark.parametrize("existing_usage", [False, True])
def test_turnaround_preserves_the_launch_stage_and_counts_each_dispatch_once(repo, monkeypatch, existing_usage):
    ledger = "dev/measurement/agent-turnaround.jsonl"
    saved = ""
    if existing_usage:
        saved = ("\n## Plan costs\n\n| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |\n"
                 "|---|---|---|---:|---:|---:|---:|\n| review | metered | high | 3 | 1200 | 8 s | 9 s (1 run) |\n")
    commit_plan(repo, "ready-to-archive", {".gitignore": ledger + "\n",
                PLAN: "# Plan\n\n**Status**: ready-to-archive\n\nDone.\n" + saved})
    path = repo / ledger
    path.parent.mkdir()
    stage = {"event": "stage", "run": "a" * 64, "ts": "2026-01-01T00:00:00Z",
             "plan": PLAN, "step": "review"}
    later = {**stage, "ts": "2026-01-01T00:00:01Z", "step": "archive"}
    (repo / "dev/intents.jsonl").write_text(json.dumps(stage) + "\n" + json.dumps(later) + "\n", encoding="utf-8")
    engine = repo / "dev/tools/_intent"
    engine.mkdir()
    shutil.copy2(ROOT / "dev/tools/_intent/shared.py", engine / "shared.py")

    def record(identity, duration, model="requested", tier="medium"):
        receipt = {"stage": stage, "id": identity, "model": model, "tier": tier, "elapsed_ms": duration}
        return subprocess.run([sys.executable, "-B", "dev/tools/archive.py", "--record-turnaround"],
                              cwd=repo, input=json.dumps(receipt) + "\n", capture_output=True, text=True)

    target = repo / "separate-file"
    target.write_bytes(b"original")
    path.symlink_to(target)
    assert record("b" * 32, 4500).returncode == 1
    assert target.read_bytes() == b"original"
    path.unlink()
    for identity, duration in (("b" * 32, 4500), ("c" * 32, 5500), ("b" * 32, 4500)):
        result = record(identity, duration)
        assert result.returncode == 0, result.stderr
    for duration in (9000, 9500):
        result = record("d" * 32, duration, "metered", "high")
        assert result.returncode == 0, result.stderr

    run_archive(repo, monkeypatch)
    text = (repo / ARCHIVED).read_text(encoding="utf-8")
    assert "| review | requested | medium | unknown | unknown | unknown | 10 s (2 runs) |" in text
    assert "| archive | requested |" not in text
    assert text.count("## Plan costs") == 1
    if existing_usage:
        assert "| review | metered | high | 3 | 1200 | 8 s | unknown |" in text


def test_paths_and_links_to_the_plan_are_repointed_in_tracked_files(repo, monkeypatch):
    allow = {"exemptions": {PLAN: {"paths": ["x"]}}}
    commit_plan(repo, "ready-to-archive", {
        "dev/PLANNING.md": "See [the plan](plans/2026-01-01-sample.md#work) and `%s`.\n" % PLAN,
        "dev/.cairn/claim-check-allow.json": json.dumps(allow),
        "notes.txt": "dev/plans/2026-01-01-other.md stays\n",
        # A longer path or file name that only contains the moved path is not repointed.
        "longer.txt": "old/%s and %s.bak stay\n" % (PLAN, PLAN),
    })
    _moved, changed = run_archive(repo, monkeypatch)
    board = (repo / "dev/PLANNING.md").read_text(encoding="utf-8")
    assert "(plans/archive/2026-01-01-sample.md#work)" in board and f"`{ARCHIVED}`" in board
    keys = json.loads((repo / "dev/.cairn/claim-check-allow.json").read_text())["exemptions"]
    assert list(keys) == [ARCHIVED]
    assert "notes.txt" not in changed
    assert "longer.txt" not in changed
    assert (repo / "longer.txt").read_text(encoding="utf-8") == "old/%s and %s.bak stay\n" % (PLAN, PLAN)


def test_a_failed_git_mv_reports_its_message_with_control_bytes_escaped(repo, monkeypatch):
    """Git's message for a failed move reaches the terminal with control bytes escaped, not raw."""
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    namespace = runpy.run_path(str(repo / "dev/tools/archive.py"), run_name="archive_escape_test")
    git_mv = namespace["_git_mv"]

    class Failed:
        returncode, stdout, stderr = 1, "", "fatal: \x1b[31mbad\x07 path\n"

    monkeypatch.setattr(git_mv.__globals__["subprocess"], "run", lambda *a, **k: Failed())
    with pytest.raises(ValueError) as caught:
        git_mv(repo, "dev/plans/a.md", "dev/plans/archive/a.md")
    message = str(caught.value)
    assert "\x1b" not in message and "\x07" not in message
    assert "\\x1b[31mbad\\x07 path" in message


def test_an_archived_file_citing_the_moved_plan_stays_byte_for_byte(repo, monkeypatch):
    frozen = "dev/plans/archive/2025-06-01-earlier.md"
    body = "Cites %s and [it](../../plans/2026-01-01-sample.md).\n" % PLAN
    commit_plan(repo, "ready-to-archive", {frozen: body})
    _moved, changed = run_archive(repo, monkeypatch)
    assert frozen not in changed
    assert (repo / frozen).read_bytes() == body.encode("utf-8")
