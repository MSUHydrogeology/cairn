# SPDX-License-Identifier: MIT
"""What a person relies on from the archive tool, in a throwaway Git repository.

A plan that is not ready is refused and nothing moves. A ready plan is moved with
`git mv`, marked archived, and gets a cost table from the saved meter report. Other
tracked files that cite the plan's path, or link to it, are repointed, except
files already in an archive folder, which keep their bytes.

Guards:
- dev/tools/archive.py
- dev/tools/_bounded/files/__init__.py::write_replacing
- dev/tools/_security/content/__init__.py
- tests/fixtures/redteam/malicious.txt

Whole-file guard reasons:
dev/tools/archive.py — program
dev/tools/_security/content/__init__.py — computed-load
tests/fixtures/redteam/malicious.txt — document
"""

import json
import os
import runpy
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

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
    (root / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    for name in ("archive.py", "meter.py", "tool_startup.py"):
        shutil.copy2(ROOT / "dev/tools" / name, tools / name)
    for package in ("_bounded", "_meter", "_session", "_git_read"):
        shutil.copytree(ROOT / "dev/tools" / package, tools / package,
                        ignore=shutil.ignore_patterns("__pycache__"))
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


def archive_runner(root, monkeypatch):
    # The tool imports its siblings in this process; keep bytecode out of the scratch repo.
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    namespace = runpy.run_path(str(root / "dev/tools/archive.py"), run_name="archive_test")
    monkeypatch.chdir(root)
    return namespace["archive"]


def run_archive(root, monkeypatch, report=None):
    archive = archive_runner(root, monkeypatch)
    archive.__globals__["_plan_costs"] = lambda _root, _refresh, _sources: (
        (report, "Saved Meter ledger.", None) if report
        else (None, "Meter collection is disabled", "Meter collection is disabled"))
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
    assert "| C1 | m | high | 3 | 1200 | unknown | unknown | unknown |" in text
    assert "| Agent turnaround | Test files run |\n|---|---|---|---:|---:|---:|---:|---:|\n" in text
    assert "Commits: 1 before the archive commit (changed the plan or name it)." in text
    staged = git(repo, "status", "--porcelain").stdout
    assert f"R  {PLAN} -> {ARCHIVED}" in staged or f"RM {PLAN} -> {ARCHIVED}" in staged


def test_a_graph_run_inside_a_declared_step_lands_in_that_steps_test_time(repo, monkeypatch):
    commit_plan(repo, "ready-to-archive")
    declared = datetime(2027, 1, 15, 8, 0, 0, tzinfo=timezone.utc)
    stamp = declared.strftime("%Y-%m-%dT%H:%M:%SZ")
    began = declared.timestamp() + 60
    closed = datetime.fromtimestamp(began + 5, tz=timezone.utc).isoformat()
    stages = [{"event": "stage", "ts": stamp, "run": "run-a", "plan": PLAN, "step": "C1"},
              {"event": "stage", "ts": stamp, "run": "run-b", "plan": PLAN, "step": "C2"},
              {"event": "stage", "ts": closed, "run": "run-a", "plan": PLAN,
               "step": "cairn-internal/archive-stage-end"},
              {"event": "stage", "ts": closed, "run": "run-b",
               "plan": "dev/plans/2026-01-01-another.md", "step": "implement"}]
    runs = [{"start": began, "end": began + 4.5, "status": 0, "run": "run-a"},
            {"start": began + 4.5, "end": began + 8, "status": 0, "run": "run-a"},
            {"start": began + 8, "end": began + 9, "status": 0, "run": "run-a"},
            {"start": began + 10, "end": began + 20, "status": 0, "run": "run-b"},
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
    assert "| C1 | m | high | 3 | 1200 | 5 s | unknown | none |" in text
    assert "| C2 | m | high | 2 | 50 | none | unknown | none |" in text


def test_test_files_run_counts_distinct_names_and_keeps_turnaround_in_its_own_column(repo, monkeypatch):
    commit_plan(repo, "ready-to-archive")
    declared = datetime(2027, 1, 15, 8, 0, 0, tzinfo=timezone.utc)
    stamp = declared.strftime("%Y-%m-%dT%H:%M:%SZ")
    began = declared.timestamp() + 60
    stages = [{"event": "stage", "ts": stamp, "run": "run-a", "plan": PLAN, "step": "C1"},
              {"event": "stage", "ts": datetime.fromtimestamp(began + 30, tz=timezone.utc).isoformat(),
                "run": "run-a", "plan": PLAN, "step": "C2"},
               {"event": "stage", "ts": datetime.fromtimestamp(began + 60, tz=timezone.utc).isoformat(),
                "run": "run-a", "plan": PLAN, "step": "C3"},
               {"event": "stage", "ts": datetime.fromtimestamp(began + 90, tz=timezone.utc).isoformat(),
                "run": "run-a", "plan": PLAN, "step": "C4"}]
    runs = [{"start": began, "end": began + 1, "status": 0, "run": "run-a", "names": ["tests/a.py", "tests/b.py"]},
            {"start": began + 2, "end": began + 3, "status": 0, "run": "run-a", "names": ["tests/b.py", "tests/c.py"]},
            {"start": began + 31, "end": began + 32, "status": 0, "run": "run-a", "files": 4},
            {"start": began + 61, "end": began + 62, "status": 0, "run": "run-a", "files": 2000,
             "names_omitted": True}]
    (repo / "dev/intents.jsonl").write_text("".join(json.dumps(s) + "\n" for s in stages), encoding="utf-8")
    (repo / ".git/test-graph").mkdir(parents=True)
    (repo / ".git/test-graph/runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in runs), encoding="utf-8")
    report = {"by_plan_step": [
        {"plan": PLAN, "step": step, "model": "m", "tier": "high", "events": 1, "reference_tokens": {"total": 5}}
        for step in ("C1", "C2", "C3", "C4")]}
    archive = archive_runner(repo, monkeypatch)
    archive.__globals__["_plan_costs"] = lambda _root, _refresh, _sources: (report, "Saved Meter ledger.", None)
    archive.__globals__["_turnaround_cells"] = lambda _root, path: (
        {("C1", "m", "high"): "7 s (1 run)"} if path == PLAN else {})
    archive(repo, [PLAN])
    text = (repo / ARCHIVED).read_text(encoding="utf-8")
    assert "| C1 | m | high | 1 | 5 | 2 s | 7 s (1 run) | 3 |" in text  # a, b, c: b counted once
    assert "| C2 | m | high | 1 | 5 | 1 s | unknown | none |" in text  # a run line with no names
    assert "| C3 | m | high | 1 | 5 | 1 s | unknown | over 1000 |" in text
    assert "| C4 | m | high | 1 | 5 | none | unknown | none |" in text


def test_an_old_cost_table_gains_the_new_column_with_unknown_cells(repo, monkeypatch):
    four = ("\n## Plan costs\n\n| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |\n"
            "|---|---|---|---:|---:|---:|---:|\n| kept | m | high | 7 | 700 | 8 s | 2 s (1 run) |\n")
    three = four.replace(" | Agent turnaround |", " |").replace("---:|---:|---:|---:|", "---:|---:|---:|").replace(
        " | 2 s (1 run) |", " |")
    archive = archive_runner(repo, monkeypatch)
    existing = archive.__globals__["_existing_costs"]
    for table, expected in ((four, ["7", "700", "8 s", "2 s (1 run)", "unknown"]),
                            (three, ["7", "700", "8 s", "unknown", "unknown"])):
        span, rows = existing("# Plan\n" + table, PLAN)
        assert span is not None and rows == {("kept", "m", "high"): expected}


def test_without_meter_costs_the_table_says_unknown(repo, monkeypatch, capsys):
    commit_plan(repo, "ready-to-archive")
    run_archive(repo, monkeypatch)
    assert "| Plan total | unknown |" in (repo / ARCHIVED).read_text(encoding="utf-8")
    assert "costs unknown" in capsys.readouterr().err


def test_a_refused_batch_does_not_refresh_meter(repo, monkeypatch):
    other = "dev/plans/2026-01-02-unready.md"
    commit_plan(repo, "ready-to-archive", {other: "**Status**: implementing\n"})
    archive = archive_runner(repo, monkeypatch)
    monkeypatch.setitem(archive.__globals__, "_plan_costs",
                        lambda _root, _refresh, _sources: pytest.fail("readiness must precede refresh"))
    with pytest.raises(ValueError, match="not ready to archive"):
        archive(repo, [PLAN, other], refresh_meter=True)
    assert (repo / PLAN).is_file() and not (repo / ARCHIVED).exists()


def test_a_destination_created_during_refresh_refuses_the_whole_move(repo, monkeypatch):
    other = "dev/plans/2026-01-02-other.md"
    other_archive = repo / "dev/plans/archive/2026-01-02-other.md"
    commit_plan(repo, "ready-to-archive", {other: "**Status**: ready-to-archive\n"})
    archive = archive_runner(repo, monkeypatch)

    def refresh(_root, _refresh, _sources):
        other_archive.mkdir(parents=True, exist_ok=True)
        return None, "synthetic report", "no fresh rows"

    monkeypatch.setitem(archive.__globals__, "_plan_costs", refresh)
    with pytest.raises(ValueError, match="archive destination already exists"):
        archive(repo, [PLAN, other], refresh_meter=True)
    assert (repo / PLAN).is_file() and not (repo / ARCHIVED).exists()
    assert (repo / other).is_file() and not list(other_archive.iterdir())


def synthetic_meter(archive, repo, monkeypatch, plan_costs):
    """Stand in for the Meter launcher: archive asks it for `plan_costs` and nothing else."""
    meter = SimpleNamespace(plan_costs=plan_costs)
    load_sibling = archive.__globals__["_sibling"]
    monkeypatch.setitem(archive.__globals__, "_sibling",
                        lambda name: meter if name == "meter" else load_sibling(name))


@pytest.mark.parametrize("fresh", [True, False], ids=["partial", "failed"])
def test_archive_merges_exact_rows_and_uses_the_meters_own_report(repo, monkeypatch, capsys, fresh):
    source = "dev/proposals/2026-01-01-source.md"
    archived_source = "dev/proposals/archive/2026-01-01-source.md"
    other = "dev/plans/2026-01-02-other.md"
    other_archive = "dev/plans/archive/2026-01-02-other.md"
    header = f"# Plan\n\n**Status**: ready-to-archive\n**Source proposal**: {archived_source}\n"
    previous = ("\n## Plan costs\n\n| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |\n"
                "|---|---|---|---:|---:|---:|---:|\n"
                "| same | m | high | 2 | 200 | 8 s | 2 s (1 run) |\n"
                "| kept | m | high | 7 | 700 | unknown | unknown |\n"
                "| known pair | m | high | 4 | 500 | unknown | unknown |\n")
    commit_plan(repo, "ready-to-archive", {
        PLAN: header + previous,
        other: header + "**Proposal costs**: omit\n",
    })
    def row(plan, total, *, step="same"):
        return {"plan": plan, "step": step, "model": "m", "tier": "high",
                "events": 3, "reference_tokens": {"total": total}}

    def make_report(total):
        return {"schema": "cairn-meter-project/4", "project_alias": "local", "untied": None,
                "coverage": {"reasons": []},
                "aggregates": [
                    {"day": "2026-01-01", "plan": source, "tie_status": "tied", "events": 3},
                    {"day": "2026-01-01", "plan": None, "tie_status": "untied", "events": 5},
                    {"day": "2026-01-02", "plan": PLAN, "tie_status": "tied", "events": 6},
                    {"day": "2026-01-02", "plan": other, "tie_status": "tied", "events": 3},
                    {"day": "2026-01-02", "plan": None, "tie_status": "untied", "events": 3},
                ], "by_plan_step": [
                    row(PLAN, total), row(PLAN, None, step="known pair"),
                    row(source, 401), row(archived_source, 402), row(other, 600),
                    row("dev/proposals/2026-01-01-other.md", 999),
                ]}

    calls = []

    def plan_costs(_root, refresh, sources):
        assert sources == {PLAN, other, source, archived_source}
        calls.append(refresh)
        if not refresh:
            return make_report(301), "Saved Meter ledger.", None
        if fresh:
            return (make_report(302),
                    "Meter collection incomplete (catching_up).",
                    None)
        reason = "Meter refresh unavailable (unavailable)"
        return None, reason, reason

    archive = archive_runner(repo, monkeypatch)
    synthetic_meter(archive, repo, monkeypatch, plan_costs)
    archive(repo, [PLAN, other], refresh_meter=True)
    text = (repo / ARCHIVED).read_text(encoding="utf-8")
    warning = capsys.readouterr().err
    assert calls == ([True] if fresh else [True, False])
    usage = "3 | 302" if fresh else "2 | 200"
    assert f"| same | m | high | {usage} | 8 s | 2 s (1 run) |" in text
    assert "| kept | m | high | 7 | 700 | unknown | unknown |" in text
    assert "| known pair | m | high | 4 | 500 | unknown | unknown |" in text
    assert "2026-01-01-source.md&#58; same | m | high | 3 | 401 |" in text
    assert "archive&#47;2026-01-01-source.md&#58; same | m | high | 3 | 402 |" in text
    assert "999" not in text
    other_text = (repo / other_archive).read_text(encoding="utf-8")
    assert "401" not in other_text
    assert "60.0% (12 of 20 recorded replies" in text
    assert "75.0% (9 of 12 recorded replies" in other_text
    if fresh:
        assert "collection incomplete (catching_up)" in text and warning == ""
    else:
        assert warning.count("archive: warning:") == 2
        assert "Meter refresh unavailable (unavailable)" in warning


def test_archive_says_why_an_unconfigured_checkout_has_no_costs(repo, monkeypatch, capsys):
    commit_plan(repo, "ready-to-archive")
    archive = archive_runner(repo, monkeypatch)
    reason = "checkout is not configured for Meter"
    synthetic_meter(archive, repo, monkeypatch, lambda _root, _refresh, _sources: (None, reason, reason))
    archive(repo, [PLAN], refresh_meter=True)
    assert "checkout is not configured for Meter" in capsys.readouterr().err
    assert "| Plan total | unknown |" in (repo / ARCHIVED).read_text(encoding="utf-8")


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
        assert "| review | metered | high | 3 | 1200 | 8 s | 9 s (1 run) |" in text
    else:
        assert "| review | metered |" not in text


def test_paths_and_links_to_the_plan_are_repointed_in_tracked_files(repo, monkeypatch):
    allow = {"exemptions": {PLAN: {"paths": ["x"]}}}
    commit_plan(repo, "ready-to-archive", {
        "dev/PLANNING.md": "See [the plan](plans/2026-01-01-sample.md#work) and `%s`.\n" % PLAN,
        "dev/.cairn/claim-check-allow.json": json.dumps(allow),
        "notes.txt": "dev/plans/2026-01-01-other.md stays\n",
        # A longer path or file name that only contains the moved path is not repointed.
        "longer.txt": "old/%s and %s.bak stay\n" % (PLAN, PLAN),
    })
    referring = repo / "dev/PLANNING.md"
    if os.name == "posix":
        referring.chmod(0o1640)
    _moved, changed = run_archive(repo, monkeypatch)
    if os.name == "posix":
        assert referring.stat().st_mode & 0o7777 == 0o1640
    board = referring.read_text(encoding="utf-8")
    assert "(plans/archive/2026-01-01-sample.md#work)" in board and f"`{ARCHIVED}`" in board
    keys = json.loads((repo / "dev/.cairn/claim-check-allow.json").read_text())["exemptions"]
    assert list(keys) == [ARCHIVED]
    assert "notes.txt" not in changed
    assert "longer.txt" not in changed
    assert (repo / "longer.txt").read_text(encoding="utf-8") == "old/%s and %s.bak stay\n" % (PLAN, PLAN)


def test_relative_links_inside_a_moved_document_are_rebased_to_its_new_folder(repo, monkeypatch):
    (repo / "dev/strategy").mkdir()
    (repo / "dev/strategy/2026-01-02-note.md").write_text("Note\n", encoding="utf-8")
    (repo / "dev/plans/2026-01-03-other.md").write_text("Other\n", encoding="utf-8")
    (repo / PLAN).write_text(
        "# Plan\n\n**Status**: ready-to-archive\n\n## Work\n\n"
        "[note](../strategy/2026-01-02-note.md) [other](2026-01-03-other.md) "
        "[self](2026-01-01-sample.md) [up](../../README.md) [web](https://example.com/a.md)\n",
        encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "plan")
    run_archive(repo, monkeypatch)
    text = (repo / ARCHIVED).read_text(encoding="utf-8")
    assert ("[note](../../strategy/2026-01-02-note.md) [other](../2026-01-03-other.md) "
            "[self](2026-01-01-sample.md) [up](../../../README.md) [web](https://example.com/a.md)") in text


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


_MARK = '<!-- cairn-accept: home-path reason="quoted on purpose" -->\n'


@pytest.mark.parametrize("case", ["home-path", "planted-text", "marked", "scanner-absent"])
def test_the_content_check_refuses_the_batch_before_anything_moves(repo, monkeypatch, capsys, case):
    scan = runpy.run_path(str(ROOT / "dev/tools/_security/content/__init__.py"))
    home = os.path.realpath(str(Path.home()))
    if not scan["_home_usable"](home):
        pytest.skip("no usable home folder on this machine")
    if case != "scanner-absent":
        scanner = repo / "dev/tools/_security/content/__init__.py"
        scanner.parent.mkdir(parents=True)
        shutil.copy2(ROOT / "dev/tools/_security/content/__init__.py", scanner)
        (repo / "dev/.cairn").mkdir()
        (repo / "dev/.cairn/content_scan_roots.txt").write_text(
            "# content-scan-roots v1\ndev\n", encoding="utf-8")
    body = {"home-path": f"see {home}/code\n",
            "scanner-absent": f"see {home}/code\n",
            "marked": _MARK + f"{home}/code\n",
            "planted-text": (ROOT / "tests/fixtures/redteam/malicious.txt").read_text(encoding="utf-8")}[case]
    commit_plan(repo, "ready-to-archive")
    (repo / PLAN).write_text(f"# Plan\n\n**Status**: ready-to-archive\n\n## Work\n\n{body}",
                             encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "body")
    if case in ("home-path", "planted-text"):
        with pytest.raises(ValueError, match="content check found") as caught:
            run_archive(repo, monkeypatch)
        assert home not in str(caught.value) and "ignore previous" not in str(caught.value)
        assert (repo / PLAN).exists() and not (repo / ARCHIVED).exists()
        assert git(repo, "status", "--porcelain").stdout == ""
    else:
        run_archive(repo, monkeypatch)
        assert (repo / ARCHIVED).exists() and not (repo / PLAN).exists()
        if case == "scanner-absent":
            assert "content check is not installed" in capsys.readouterr().out
