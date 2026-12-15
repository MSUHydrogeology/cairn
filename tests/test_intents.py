# SPDX-License-Identifier: MIT
"""What a person relies on from the work-intent tool, exercised through its command line.

A claim is recorded and then released by the commit that covers it. Two claims on one
file are reported as an overlap. `stage` records a run key the usage meter reads, with
no raw session id. The commit hook warns about an unclaimed staged file. A fresh
claim from another session warns by default and blocks in opt-in block mode.
The explicit override allows a blocked commit and still reports the overlap.
A session can commit its own claimed file in block mode. A record over the size cap is
refused and nothing is written.

Guards:
- dev.tools._meter.core.stages.scoped_run_key
- dev.tools._intent.cli.main
- dev.tools._intent.conflict.precommit_check_impl
- dev.tools._intent.conflict.other_session_overlaps
- dev.tools._intent.conflict.lock_row_warnings
- dev.tools._intent.conflict._staged_content_refusal
- dev.tools._intent.shared.shared_intents_path
- dev/tools/_security/content/__init__.py::check_commit_text
- dev/tools/_security/content/__init__.py::home_path_pattern
- dev.tools._intent.record_io.write_claim
- dev.tools._intent.record_io.append_record
- dev.tools._intent.record_io.write_release
- dev.tools._intent.record_io.active_intents
- dev.tools._intent.record_io.read_log
- dev.tools._intent.record_io._strict_log
- dev.tools._intent.identity.resolve_agent_identity
- dev.tools._intent.hooks.cmd_install_hook
- dev.tools._intent.hooks._refresh_hook
- dev.tools._intent.hooks._replace_inspected_hook
- dev/tools/_bounded/files/__init__.py::regular_file_key
- dev/tools/intent.py
- dev.tools._intent.cli._cmd_auto_release
- dev.tools._intent.cli._cmd_claim
- dev.tools._intent.cli._cmd_prune
- dev.tools._intent.cli._cmd_stage
- dev.tools._intent.cli._run_declarations
- dev.tools._intent.conflict.classify_precommit_warnings
- dev.tools._intent.conflict.split_file_tokens
- dev.tools._intent.hooks._cmd_install_precommit
- dev.tools._intent.identity.stage_identity
- dev.tools._intent.record_io.claim_has_expired
- dev.tools._intent.record_io.prune_released_pairs
- dev.tools._intent.shared.claim_covers

Whole-file guard reasons:
dev/tools/intent.py — program
"""

import datetime
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
INTENT_ENV_VARS = (
    "CAIRN_AGENT", "CAIRN_PYTHON", "CAIRN_INTENT_ALLOW_UNCLAIMED",
    "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_AGENT_ID", "CLAUDE_CODE_CHILD_SESSION",
    "CODEX_THREAD_ID", "ANTIGRAVITY_CONVERSATION_ID", "ANTIGRAVITY_TRAJECTORY_ID",
)


def env_for(home, **overrides):
    env = {k: v for k, v in os.environ.items() if k not in INTENT_ENV_VARS}
    env["HOME"] = env["USERPROFILE"] = str(home)  # Path.home() reads USERPROFILE on Windows
    env.update(overrides)
    return env


class Repo:
    """A throwaway git repository holding a copy of the tool, so its log stays inside it."""

    def __init__(self, root):
        self.root = root
        self.env = env_for(root / "empty-home", CAIRN_AGENT="alice")
        (root / "empty-home").mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "t@t")
        self.git("config", "user.name", "t")
        self.git("config", "commit.gpgsign", "false")
        tools = root / "dev/tools"
        tools.mkdir(parents=True)
        (root / "AGENTS.md").write_text("# test root\n", encoding="utf-8")
        shutil.copy2(ROOT / "dev/tools/tool_startup.py", tools / "tool_startup.py")
        shutil.copy2(ROOT / "dev/tools/intent.py", tools / "intent.py")
        for package in ("_bounded", "_intent", "_session", "_git_read"):
            shutil.copytree(ROOT / "dev/tools" / package, tools / package,
                            ignore=shutil.ignore_patterns("__pycache__"))
        self.log = root / "dev/intents.jsonl"

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, check=check,
                              capture_output=True, text=True)

    def intent(self, *args, input_text=None, **env):
        return subprocess.run([sys.executable, str(self.root / "dev/tools/intent.py"), *args],
                              cwd=self.root, env={**self.env, **env}, input=input_text,
                              capture_output=True, text=True)

    def write(self, name, text="x\n"):
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_text(text, encoding="utf-8")
        self.git("add", name)

    def set_enforcement(self, mode):
        config = self.root / "dev/.cairn/intent-config.json"
        config.parent.mkdir(exist_ok=True)
        config.write_text(json.dumps({"enforce": mode}), encoding="utf-8")

    def active_claims(self, *args):
        result = self.intent("list", "--format", "json", *args)
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)["claims"]

    def records(self):
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]


@pytest.fixture()
def repo(tmp_path):
    return Repo(tmp_path)


def test_a_claim_is_recorded_and_released_by_the_commit(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write("dev/a.md")
    claim = repo.intent("claim", "--files", "dev/a.md", "--action", "edit a")
    assert claim.returncode == 0
    assert "dev/a.md" in repo.intent("list").stdout
    repo.git("commit", "-q", "-m", "work")
    assert repo.active_claims() == []
    release, = [r for r in repo.records() if r["event"] == "release"]
    assert release["id"] == claim.stdout.strip() and release.get("commit")


def _bind(repo, text):
    """Write the worktree's interpreter binding (in the Git administration folder); return its path."""
    git_dir = Path(repo.git("rev-parse", "--absolute-git-dir").stdout.strip())
    path = git_dir / "cairn" / "local-env.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a POSIX file mode")
@pytest.mark.parametrize("hook", ["install-hook", "install-precommit"])
def test_the_hook_installer_bakes_the_bound_interpreter_and_refuses_a_bad_binding(repo, tmp_path, hook):
    program = tmp_path / "bound-python"
    program.write_text("#!/bin/sh\n", encoding="utf-8")
    program.chmod(0o755)
    name = "post-commit" if hook == "install-hook" else "pre-commit"
    hook_file = repo.root / ".git" / "hooks" / name
    binding = _bind(repo, json.dumps({"interpreter": str(program)}))
    assert repo.intent(hook).returncode == 0
    assert str(program) in hook_file.read_text(encoding="utf-8")
    hook_file.unlink()
    # --python and $CAIRN_PYTHON come first, so a bad binding does not matter to them
    binding.write_text("not json", encoding="utf-8")
    assert repo.intent(hook, "--python", "/chosen/python").returncode == 0
    assert "/chosen/python" in hook_file.read_text(encoding="utf-8")
    hook_file.unlink()
    assert repo.intent(hook, CAIRN_PYTHON="/from/env/python").returncode == 0
    assert "/from/env/python" in hook_file.read_text(encoding="utf-8")
    hook_file.unlink()
    # a malformed or linked binding refuses and writes no hook
    refused = repo.intent(hook)
    assert refused.returncode == 4 and not hook_file.exists()
    assert binding.read_text(encoding="utf-8") == "not json"
    binding.unlink()
    real = tmp_path / "real-binding.json"
    real.write_text(json.dumps({"interpreter": str(program)}), encoding="utf-8")
    binding.symlink_to(real)
    refused = repo.intent(hook)
    assert refused.returncode == 4 and not hook_file.exists()
    assert binding.is_symlink()
    assert json.loads(real.read_text(encoding="utf-8")) == {"interpreter": str(program)}


def test_a_claim_can_be_released_by_hand(repo):
    claim = repo.intent("claim", "--files", "dev/new-plan.md", "--action", "draft")
    assert claim.returncode == 0
    assert repo.records()[0]["files"] == ["dev/new-plan.md"]
    claim_id = claim.stdout.strip()
    assert repo.intent("release", claim_id).returncode == 0
    assert repo.active_claims() == []


def test_two_claims_on_one_file_are_reported_as_an_overlap(repo):
    first = repo.intent("claim", "--files", "dev/a.md", "--action", "first", "--agent", "alice")
    second = repo.intent("claim", "--files", "dev/a.md", "dev/b.md", "--action", "second",
                         "--agent", "bob")
    assert first.returncode == second.returncode == 0
    assert "dev/a.md" not in first.stderr
    assert "alice" in second.stderr and "dev/a.md" in second.stderr
    other = repo.intent("list", "--conflicts-with", "dev/a.md")
    assert other.stdout.count("id=") == 2
    assert repo.active_claims("--conflicts-with", "dev/c.md") == []


def test_stage_records_the_run_key_the_meter_reads_and_no_raw_session_id(repo):
    session = "claude-session-0001"
    stage = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1", "--json",
                        CLAUDE_CODE_SESSION_ID=session)
    assert stage.returncode == 0, stage.stderr
    record, = repo.records()
    assert record["event"] == "stage"
    assert record["run"] and session not in record["run"]
    assert (record["plan"], record["step"]) == ("dev/plans/p.md", "C1")
    assert session not in repo.log.read_text(encoding="utf-8") + stage.stdout + stage.stderr


def test_archive_close_ends_only_the_captured_run_after_the_exact_commit(repo):
    plan = "dev/plans/2026-12-07-sample.md"
    archived = "dev/plans/archive/2026-12-07-sample.md"
    repo.write(plan, "# Plan\n\n**Status**: ready-to-archive\n")
    repo.git("commit", "-qm", "prepare plan")

    def declare(thread, step="archive"):
        result = repo.intent("stage", "--plan", plan, "--step", step, "--json", CODEX_THREAD_ID=thread)
        assert result.returncode == 0, result.stderr
        return result.stdout

    def close(captured, thread="archiving-thread"):
        return repo.intent("stage", "--plan", plan, "--close-archive", "--json",
                           input_text=captured, CODEX_THREAD_ID=thread)

    original = declare("archiving-thread")
    assert repo.intent("stage", "--plan", plan, "--end", CODEX_THREAD_ID="archiving-thread").returncode == 0
    other = declare("other-thread", step="review")
    (repo.root / archived).parent.mkdir()
    repo.git("mv", "--", plan, archived)
    staged = repo.records()
    assert close(original).returncode != 0
    assert repo.records() == staged
    latest = declare("archiving-thread")
    repo.write(archived, "# Plan\n\n**Status**: archived\n")
    repo.git("commit", "-qm", "archive plan")
    before_close = repo.records()
    assert close(original).returncode != 0
    assert close(other).returncode != 0
    assert repo.records() == before_close

    result = close(latest)
    assert result.returncode == 0, result.stderr
    marker = json.loads(result.stdout)
    assert (marker["event"], marker["run"], marker["plan"], marker["step"]) == (
        "stage", json.loads(latest)["run"], plan, "cairn-internal/archive-stage-end")
    assert repo.records() == [*before_close, marker]
    assert close(latest).returncode != 0   # a retry cannot end a later stage
    following = json.loads(declare("archiving-thread", step="follow-up"))
    assert repo.records() == [*before_close, marker, following]


@pytest.mark.parametrize("replacement", [
    pytest.param("Unrelated replacement\n", id="no-lifecycle-header"),
    pytest.param("# Different plan\n\n**Status**: archived\n", id="different-title"),
    pytest.param("# Plan\n\n**Status**: ready-to-archive\n", id="wrong-terminal-status"),
])
def test_archive_close_refuses_a_replacement_document_and_leaves_the_stage_active(repo, replacement):
    plan = "dev/plans/2026-12-07-sample.md"
    archived = "dev/plans/archive/2026-12-07-sample.md"
    repo.write(plan, "# Plan\n\n**Status**: ready-to-archive\n")
    repo.git("commit", "-qm", "prepare plan")
    identity = {"CODEX_THREAD_ID": "archiving-thread"}
    captured = repo.intent("stage", "--plan", plan, "--step", "archive", "--json", **identity)
    assert captured.returncode == 0, captured.stderr

    repo.git("rm", "--", plan)
    repo.write(archived, replacement)
    repo.git("commit", "-qm", "replace plan at archive path")
    saved = repo.log.read_bytes()
    result = repo.intent("stage", "--plan", plan, "--close-archive", "--json",
                         input_text=captured.stdout, **identity)
    assert result.returncode != 0
    assert repo.log.read_bytes() == saved


def test_stage_reads_a_delegated_agent_log_only_with_meter_consent(repo):
    session = "claude-session-0002"
    agents = repo.root / "claude-config/projects/p" / session / "subagents"
    agents.mkdir(parents=True)
    command = "python tools/intent.py stage --plan dev/plans/p.md --step C1"
    (agents / "agent-a.jsonl").write_text(json.dumps(
        {"agentId": "agent-native-1", "message": {"content": [
            {"type": "tool_use", "input": {"command": command}}]}}) + "\n", encoding="utf-8")
    env = {"CLAUDE_CODE_SESSION_ID": session, "CLAUDE_CODE_CHILD_SESSION": "1",
           "CLAUDE_CONFIG_DIR": str(repo.root / "claude-config")}
    meter = runpy.run_path(str(ROOT / "dev/tools/meter.py"), run_name="meter_key_test")
    session_key = meter["scoped_run_key"]("claude", "session", session)

    bare = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1", **env)
    assert bare.returncode == 0, bare.stderr
    assert repo.records()[-1]["run"] == session_key

    # Known positive: with consent the same log is read and the agent is recorded.
    consent = repo.root / "empty-home/.cairn/meter.json"
    consent.parent.mkdir()
    consent.write_text('{"enabled": true}', encoding="utf-8")
    agreed = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1", **env)
    assert agreed.returncode == 0, agreed.stderr
    assert repo.records()[-1]["run"] != session_key


def test_a_record_over_the_size_cap_is_refused_and_nothing_is_written(repo):
    stage = repo.intent("stage", "--plan", "dev/plans/" + "p" * 600 + ".md", "--step", "C1",
                        CODEX_THREAD_ID="codex-cap-test")
    assert stage.returncode != 0 and "512" in stage.stderr
    assert not repo.log.exists() or repo.records() == []


def test_stage_without_any_run_identity_is_refused_and_records_nothing(repo):
    stage = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1")
    assert stage.returncode != 0
    assert not repo.log.exists() or repo.records() == []


def test_stage_names_its_run_kind_and_warns_only_when_the_caller_is_unknown(repo):
    session = "claude-session-0003"
    config = repo.root / "claude-config"
    consent = repo.root / "empty-home/.cairn/meter.json"
    consent.parent.mkdir()
    consent.write_text('{"enabled": true}', encoding="utf-8")
    env = {"CLAUDE_CODE_SESSION_ID": session, "CLAUDE_CONFIG_DIR": str(config)}
    stage = ("stage", "--plan", "dev/plans/p.md", "--step", "C1")
    # Known positive: no matching main transcript, so the caller is unknown and warns.
    bare = repo.intent(*stage, **env)
    assert bare.returncode == 0, bare.stderr
    status, warning = bare.stderr.splitlines()
    assert "kind=session" in status and warning.strip()
    assert session not in bare.stderr

    transcript = config / "projects/folder" / f"{session}.jsonl"
    transcript.parent.mkdir(parents=True)

    def call(call_id, answered):
        rows = [{"message": {"content": [{"type": "tool_use", "id": call_id, "input": {
            "command": "python dev/tools/intent.py stage --plan dev/plans/p.md --step C1"}}]}}]
        if answered:
            rows.append({"message": {"content": [{"type": "tool_result", "tool_use_id": call_id}]}})
        transcript.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    # A declaration still running in the main transcript names the main session: no warning.
    call("toolu_running", answered=False)
    main = repo.intent(*stage, **env)
    assert main.returncode == 0, main.stderr
    assert main.stderr.splitlines() == [status]
    assert repo.records()[-1]["run"] == repo.records()[-2]["run"]

    # An identical declaration that already has its result is an earlier one: warn.
    call("toolu_done", answered=True)
    done = repo.intent(*stage, **env)
    assert done.returncode == 0, done.stderr
    assert done.stderr.splitlines() == [status, warning]

    named = repo.intent(*stage, "--provider", "claude",
                        "--run-kind", "agent", "--run", "agent-native-2", "--parent-session", session, **env)
    assert named.returncode == 0, named.stderr
    agent_status, = named.stderr.splitlines()
    assert "kind=agent" in agent_status and session not in agent_status
    assert repo.records()[-1]["run"] != repo.records()[-2]["run"]


def test_end_closes_the_current_step_and_current_reports_each_state(repo):
    env = {"CODEX_THREAD_ID": "codex-stage-end-test"}
    empty_json = repo.intent("stage", "--current", "--json", **env)
    assert empty_json.returncode == 0 and json.loads(empty_json.stdout) is None

    declared = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "S1", "--json", **env)
    assert declared.returncode == 0, declared.stderr
    decl_row = json.loads(declared.stdout)

    cur_declared = repo.intent("stage", "--current", **env)
    assert cur_declared.returncode == 0
    assert all(decl_row[field] in cur_declared.stdout for field in ("plan", "step", "ts"))
    cur_json = repo.intent("stage", "--current", "--json", **env)
    assert cur_json.returncode == 0 and json.loads(cur_json.stdout) == decl_row

    ended = repo.intent("stage", "--plan", "dev/plans/p.md", "--end", "--json", **env)
    assert ended.returncode == 0, ended.stderr
    end_row = json.loads(ended.stdout)
    assert (end_row["event"], end_row["run"], end_row["plan"], end_row["step"]) == (
        "stage", decl_row["run"], "dev/plans/p.md", "cairn-internal/archive-stage-end"
    )
    assert datetime.datetime.fromisoformat(end_row["ts"]) > datetime.datetime.fromisoformat(decl_row["ts"])

    cur_ended = repo.intent("stage", "--current", **env)
    assert cur_ended.returncode == 0
    assert all(end_row[field] in cur_ended.stdout for field in ("plan", "ts"))
    cur_ended_json = repo.intent("stage", "--current", "--json", **env)
    assert cur_ended_json.returncode == 0 and json.loads(cur_ended_json.stdout) == end_row


@pytest.mark.parametrize("case", [
    "no-step",
    "another-plan",
    "already-ended",
    "future-declaration",
    "missing-plan",
    "plan-with-current",
])
def test_end_and_current_stage_refusals(repo, case):
    env = {"CODEX_THREAD_ID": "codex-stage-refusal-test"}
    if case == "no-step":
        args = ("stage", "--plan", "dev/plans/p.md", "--end")
    elif case == "another-plan":
        assert repo.intent("stage", "--plan", "plan-A", "--step", "S1", **env).returncode == 0
        assert repo.intent("stage", "--plan", "plan-B", "--step", "S2", **env).returncode == 0
        args = ("stage", "--plan", "plan-A", "--end")
    elif case == "already-ended":
        assert repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "S1", **env).returncode == 0
        assert repo.intent("stage", "--plan", "dev/plans/p.md", "--end", **env).returncode == 0
        args = ("stage", "--plan", "dev/plans/p.md", "--end")
    elif case == "future-declaration":
        seed = json.loads(repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "S1", "--json", **env).stdout)
        future_row = {**seed, "ts": _iso(days_ago=0, hours_ago=-1), "step": "S2"}
        with repo.log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(future_row) + "\n")
        args = ("stage", "--plan", "dev/plans/p.md", "--end")
    elif case == "missing-plan":
        assert repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "S1", **env).returncode == 0
        args = ("stage", "--end")
    else:
        assert repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "S1", **env).returncode == 0
        args = ("stage", "--plan", "dev/plans/p.md", "--current")

    before = repo.log.read_bytes() if repo.log.exists() else b""
    refused = repo.intent(*args, **env)
    assert refused.returncode == 2
    after = repo.log.read_bytes() if repo.log.exists() else b""
    assert after == before
    if case == "another-plan":
        assert "plan-B" in refused.stderr and "S2" in refused.stderr
    elif case == "already-ended":
        assert "dev/plans/p.md" in refused.stderr


def test_the_commit_hook_warns_about_an_unclaimed_file_and_never_blocks(repo):
    assert repo.intent("install-precommit").returncode == 0
    repo.write("dev/a.md")
    commit = repo.git("commit", "-m", "unclaimed work", check=False)
    assert commit.returncode == 0, commit.stderr
    assert "dev/a.md" in commit.stderr
    assert repo.git("log", "--oneline").stdout.strip()


@pytest.mark.parametrize("mode", ["warn", "block"])
def test_the_commit_hook_reports_a_fresh_claim_from_another_session(repo, mode):
    repo.env["CLAUDE_CODE_SESSION_ID"] = "sess-committer"
    if mode == "block":
        repo.set_enforcement(mode)
    assert repo.intent("install-precommit").returncode == 0
    repo.write("dev/a.md")
    claim = repo.intent("claim", "--files", "dev/a.md", "--action", "edit a",
                        CAIRN_AGENT="bob", CLAUDE_CODE_SESSION_ID="sess-claimant")
    claim_id = claim.stdout.strip()
    assert claim.returncode == 0 and claim_id, claim.stderr

    commit = repo.git("commit", "-m", "overlapping work", check=False)
    assert claim_id in commit.stderr
    if mode == "warn":
        assert commit.returncode == 0, commit.stderr
        return

    assert commit.returncode != 0
    assert repo.git("rev-parse", "--verify", "HEAD", check=False).returncode != 0
    repo.env["CAIRN_INTENT_ALLOW_UNCLAIMED"] = "1"
    override = repo.git("commit", "-m", "overlapping work", check=False)
    assert override.returncode == 0 and claim_id in override.stderr, override.stderr


def test_the_commit_hook_stays_quiet_when_the_session_holds_the_claim(repo):
    repo.env["CLAUDE_CODE_SESSION_ID"] = "sess-own"
    repo.set_enforcement("block")
    assert repo.intent("install-precommit").returncode == 0
    repo.write("dev/a.md")
    claim = repo.intent("claim", "--files", "dev/a.md", "--action", "edit a")
    claim_id = claim.stdout.strip()
    assert claim.returncode == 0 and claim_id, claim.stderr
    commit = repo.git("commit", "-m", "claimed work", check=False)
    assert commit.returncode == 0, commit.stderr
    assert claim_id not in commit.stderr and "dev/a.md" not in commit.stderr


def test_a_space_joined_claim_is_split_and_a_real_spaced_path_is_kept(repo):
    repo.write("dev/a.md")
    repo.write("dev/b.md")
    repo.write("dev/with space.md")
    joined = repo.intent("claim", "--files", "dev/a.md dev/b.md", "--action", "joined")
    assert joined.returncode == 0, joined.stderr
    assert repo.records()[0]["files"] == ["dev/a.md", "dev/b.md"]
    mixed = repo.intent("claim", "--files", "dev/a.md dev/new.md dev/b.md", "--action", "mixed")
    assert mixed.returncode == 0, mixed.stderr
    assert repo.records()[1]["files"] == ["dev/a.md", "dev/new.md", "dev/b.md"]
    spaced = repo.intent("claim", "--files", "dev/with space.md", "--action", "spaced")
    assert spaced.returncode == 0, spaced.stderr
    assert repo.records()[2]["files"] == ["dev/with space.md"]


def test_a_folder_claim_covers_its_files_and_not_a_sibling_with_a_longer_name(repo):
    assert repo.intent("install-precommit").returncode == 0
    repo.env = {**repo.env, "CLAUDE_CODE_SESSION_ID": "sess-own"}
    repo.write("dev/folder/a.md")
    repo.write("dev/folder-extra/b.md")
    claim = repo.intent("claim", "--files", "dev/folder", "--action", "edit folder")
    assert claim.returncode == 0, claim.stderr
    assert repo.records()[0]["files"] == ["dev/folder/"]
    commit = repo.git("commit", "-m", "mixed work", check=False)
    assert commit.returncode == 0, commit.stderr
    assert "dev/folder-extra/b.md" in commit.stderr
    assert "dev/folder/a.md" not in commit.stderr


def test_folder_and_file_claims_conflict_in_both_directions(repo):
    repo.write("dev/folder/a.md")
    repo.write("dev/other/k.md")
    assert repo.intent("claim", "--files", "dev/folder/", "--action", "folder",
                       "--agent", "alice").returncode == 0
    into_folder = repo.intent("claim", "--files", "dev/folder/a.md", "--action", "file",
                              "--agent", "bob")
    assert into_folder.returncode == 0
    assert "alice" in into_folder.stderr and "dev/folder" in into_folder.stderr
    assert repo.intent("claim", "--files", "dev/other/k.md", "--action", "file",
                       "--agent", "dave").returncode == 0
    over_file = repo.intent("claim", "--files", "dev/other", "--action", "folder",
                            "--agent", "erin")
    assert over_file.returncode == 0
    assert "dev/other/k.md" in over_file.stderr
    assert repo.intent("list", "--conflicts-with", "dev/folder").stdout.count("id=") == 2
    assert repo.intent("list", "--conflicts-with", "dev/folder/a.md").stdout.count("id=") == 2
    assert repo.intent("list", "--conflicts-with", "dev/folder-extra").stdout.count("id=") == 0


def test_claims_refuse_the_root_a_link_an_outside_path_and_a_missing_folder(repo):
    repo.write("dev/folder/a.md")
    os.symlink(repo.root / "dev/folder", repo.root / "linked")
    for target in (".", "..", str(repo.root), "/etc", "linked", "dev/nope/",
                   "dev/../dev/folder"):
        refused = repo.intent("claim", "--files", target, "--action", "bad")
        assert refused.returncode != 0, target
    assert not repo.log.exists()


def test_the_first_commit_under_a_claimed_folder_releases_the_claim(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write("dev/folder/a.md")
    assert repo.intent("claim", "--files", "dev/folder", "--action", "edit folder").returncode == 0
    repo.git("commit", "-q", "-m", "work")
    assert repo.active_claims() == []


def _stale_post_commit(repo):
    """A post-commit hook with the v0.9.0 block (it also ran board.py), which --refresh rewrites."""
    import shlex
    hook = repo.root / ".git/hooks/post-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    python, tool, board = (shlex.quote(str(p)) for p in
                           (sys.executable, repo.root / "dev/tools/intent.py", repo.root / "dev/tools/board.py"))
    hook.write_text("#!/usr/bin/env bash\n# >>> cairn/intent/post-commit BEGIN\n"
                    f"{python} {tool} _auto_release || true\n{python} {board} --next || true\n"
                    "# <<< cairn/intent/post-commit END\n", encoding="utf-8")
    hook.chmod(0o755)
    return hook


@pytest.mark.skipif(os.name == "nt", reason="the hook is a shell script")
def test_hook_refresh_rewrites_a_stale_block_in_place_and_leaves_no_temporary_file(repo):
    hook = _stale_post_commit(repo)
    done = repo.intent("install-hook", "--refresh")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "board.py" not in hook.read_text(encoding="utf-8") and os.access(hook, os.X_OK)
    assert not [p for p in hook.parent.iterdir() if p.name.startswith(".cairn-write-")]
    before = (hook.read_bytes(), hook.stat().st_mtime_ns)
    assert repo.intent("install-hook", "--refresh").returncode == 0
    assert (hook.read_bytes(), hook.stat().st_mtime_ns) == before


@pytest.mark.skipif(os.name == "nt", reason="the hook is a shell script")
def test_hook_refresh_refuses_a_hook_changed_in_place_after_it_was_read(repo):
    hook = _stale_post_commit(repo)
    engine = repo.root / "dev/tools/_intent/hooks.py"
    source = engine.read_text(encoding="utf-8")
    anchor = "    def unchanged():\n"
    assert source.count(anchor) == 1
    engine.write_text(source.replace(anchor, anchor +
        "        _edit = os.open(path, os.O_WRONLY | os.O_APPEND, **({} if fd is None else {'dir_fd': fd}))\n"
        "        os.write(_edit, b'# edited by someone else\\n'); os.close(_edit)\n"), encoding="utf-8")
    inode = hook.stat().st_ino
    refused = repo.intent("install-hook", "--refresh")
    assert refused.returncode == 4
    text = hook.read_text(encoding="utf-8")
    assert "# edited by someone else" in text and "board.py" in text and hook.stat().st_ino == inode
    assert not [p for p in hook.parent.iterdir() if p.name.startswith(".cairn-write-")]


def test_hook_commands_refuse_by_name_without_a_usable_session_kernel(repo):
    kernel = repo.root / "dev/tools/_session"
    kernel.rename(repo.root / "kernel-elsewhere")
    refused = repo.intent("install-hook", "--python", sys.executable)
    assert refused.returncode != 0 and "Traceback" not in refused.stderr
    assert not (repo.root / ".git/hooks/post-commit").exists()


@pytest.mark.skipif(os.name == "nt", reason="the hook is a shell script")
def test_list_and_the_hook_still_answer_when_the_session_folder_is_linked(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write("dev/a.md")
    assert repo.intent("claim", "--files", "dev/a.md", "--action", "edit").returncode == 0
    kernel = repo.root / "dev/tools/_session"
    elsewhere = repo.root / "kernel-elsewhere"
    kernel.rename(elsewhere)
    try:
        kernel.symlink_to(elsewhere, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")
    listed = repo.intent("list")
    assert "Traceback" not in listed.stderr, listed.stderr
    assert listed.returncode == 0 and "dev/a.md" in listed.stdout
    assert kernel.is_symlink()
    repo.git("add", "dev/a.md")
    assert repo.git("commit", "-q", "-m", "work").returncode == 0


def test_prune_names_the_missing_session_kernel_and_leaves_the_log_unchanged(repo):
    repo.write("dev/a.md", "x\n")
    assert repo.intent("claim", "--files", "dev/a.md", "--action", "edit").returncode == 0
    (repo.root / "dev/tools/_session").rename(repo.root / "kernel-elsewhere")
    before = repo.log.read_bytes()
    pruned = repo.intent("prune", "--older-than-days", "1")
    assert "Traceback" not in pruned.stderr, pruned.stderr
    assert not (repo.root / "dev/tools/_session").exists()
    assert repo.log.read_bytes() == before


HELD = "dev/proposals/2026-12-08-held.md"
HELD_ARCHIVED = "dev/proposals/archive/2026-12-08-held.md"


def _proposal(status="accepted"):
    return f"# Held claim\n\n**Status**: {status}\n\nBody.\n"


def test_a_held_claim_survives_an_ordinary_commit_on_its_files(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write(HELD, _proposal())
    claim = repo.intent("claim", "--files", HELD, "--action", "implement",
                        "--until-archived", HELD)
    assert claim.returncode == 0, claim.stderr
    repo.git("commit", "-q", "-m", "implement")
    assert HELD in repo.intent("list").stdout


def test_the_archive_move_releases_a_held_claim(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write(HELD, _proposal())
    repo.git("commit", "-q", "-m", "proposal")
    claim = repo.intent("claim", "--files", HELD, "dev/PLANNING.md", "--action", "implement",
                        "--until-archived", HELD)
    assert claim.returncode == 0, claim.stderr
    repo.write("dev/PLANNING.md", "board\n")
    repo.git("commit", "-q", "-m", "board")
    assert HELD in repo.intent("list").stdout
    (repo.root / HELD_ARCHIVED).parent.mkdir(parents=True)
    repo.git("mv", HELD, HELD_ARCHIVED)
    repo.git("commit", "-q", "-m", "archive")
    assert repo.active_claims() == []


def test_archiving_from_another_session_or_without_identity_releases_all_held_claims(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write(HELD, _proposal())
    repo.git("commit", "-q", "-m", "proposal")
    for holder in ("bob", "carol"):
        c = repo.intent("claim", "--files", HELD, "--action", "implement", "--until-archived", HELD, CAIRN_AGENT=holder)
        assert c.returncode == 0, c.stderr
    (repo.root / HELD_ARCHIVED).parent.mkdir(parents=True, exist_ok=True)
    repo.git("mv", HELD, HELD_ARCHIVED)
    commit_alice = repo.git("commit", "-m", "archive by alice")
    assert commit_alice.returncode == 0
    assert repo.active_claims() == []
    archived_commit = repo.git("rev-parse", "HEAD").stdout.strip()
    assert sum(row.get("commit") == archived_commit for row in repo.records()
               if row["event"] == "release") == 2
    assert "bob, carol" in commit_alice.stderr and HELD in commit_alice.stderr

    held2 = "dev/proposals/2026-12-08-held2.md"
    held2_arch = "dev/proposals/archive/2026-12-08-held2.md"
    repo.write(held2, _proposal())
    repo.git("commit", "-q", "-m", "proposal 2")
    for holder in ("bob", "carol"):
        c = repo.intent("claim", "--files", held2, "--action", "implement", "--until-archived", held2, CAIRN_AGENT=holder)
        assert c.returncode == 0, c.stderr
    repo.git("mv", held2, held2_arch)
    no_id_env = env_for(repo.root / "empty-home")
    commit_noid = subprocess.run(["git", "commit", "-m", "archive without identity"],
                                 cwd=repo.root, env=no_id_env, check=True, capture_output=True, text=True)
    assert repo.active_claims() == []
    assert "bob, carol" in commit_noid.stderr and held2 in commit_noid.stderr
    assert "CAIRN_AGENT" not in commit_noid.stderr


def test_held_claim_of_other_session_survives_non_archive_routes(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write(HELD, _proposal())
    held2 = "dev/proposals/2026-12-08-title-changed.md"
    held2_arch = "dev/proposals/archive/2026-12-08-title-changed.md"
    repo.write(held2, _proposal())
    held3 = "dev/proposals/2026-12-08-paths-file.md"
    held3_arch = "dev/proposals/archive/2026-12-08-paths-file.md"
    repo.write(held3, _proposal())
    repo.git("commit", "-q", "-m", "proposals")

    for path in (HELD, held2, held3):
        assert repo.intent("claim", "--files", path, "--action", "implement",
                           "--until-archived", path, CAIRN_AGENT="bob").returncode == 0

    repo.git("rm", "-q", HELD)
    rm_commit = repo.git("commit", "-m", "delete without archive")
    assert "intent:" not in rm_commit.stderr

    (repo.root / held2_arch).parent.mkdir(parents=True, exist_ok=True)
    repo.git("mv", held2, held2_arch)
    repo.write(held2_arch, "# Different title\n\n**Status**: accepted\n\nBody.\n")
    title_commit = repo.git("commit", "-m", "archive with changed title")
    assert "intent:" not in title_commit.stderr

    repo.git("mv", held3, held3_arch)
    repo.git("commit", "-q", "-m", "archive held3")
    # Even when HEAD archived held3, --paths-from-file never triggers archive release.
    assert repo.intent("claim", "--files", held3, "--action", "implement",
                       "--until-archived", held3, CAIRN_AGENT="carol").returncode == 0
    paths_file = repo.root / "nul-paths.bin"
    paths_file.write_bytes(f"{HELD}\0{held3}\0{held3_arch}\0".encode("utf-8"))
    hook_res = repo.intent("_auto_release", "--paths-from-file", str(paths_file))
    assert hook_res.returncode == 0 and hook_res.stderr == ""

    listed = repo.intent("list").stdout
    assert HELD in listed and held2 in listed and held3 in listed


def test_ordinary_claim_and_identity_warning_rules_under_reordered_hook(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write("dev/bob.md")
    repo.write("dev/other.md", "one\n")
    repo.git("commit", "-q", "-m", "seed")
    assert repo.intent("claim", "--files", "dev/bob.md", "--action", "edit", CAIRN_AGENT="bob").returncode == 0

    repo.write("dev/bob.md", "edited by alice\n")
    commit_alice = repo.git("commit", "-q", "-m", "alice edits bob file")
    assert "dev/bob.md" in repo.intent("list").stdout

    no_id_env = env_for(repo.root / "empty-home")
    empty_commit = subprocess.run(["git", "commit", "--allow-empty", "-m", "empty"],
                                  cwd=repo.root, env=no_id_env, check=True, capture_output=True, text=True)
    assert "CAIRN_AGENT" not in empty_commit.stderr

    repo.write("dev/other.md", "two\n")
    repo.git("add", "dev/other.md")
    noid_commit = subprocess.run(["git", "commit", "-m", "non-empty without id"],
                                 cwd=repo.root, env=no_id_env, check=True, capture_output=True, text=True)
    assert "CAIRN_AGENT" in noid_commit.stderr
    assert "dev/bob.md" in repo.intent("list").stdout


def test_deleting_a_held_document_without_archiving_it_keeps_the_claim_silently(repo):
    assert repo.intent("install-hook").returncode == 0
    repo.write(HELD, _proposal())
    repo.git("commit", "-q", "-m", "proposal")
    assert repo.intent("claim", "--files", HELD, "--action", "implement",
                       "--until-archived", HELD).returncode == 0
    repo.git("rm", "-q", HELD)
    commit = repo.git("commit", "-q", "-m", "delete")
    assert "intent:" not in commit.stderr
    assert HELD in repo.intent("list").stdout


def test_until_archived_refuses_a_path_that_is_not_an_active_document(repo):
    for bad in ("dev/a.md", HELD_ARCHIVED, "dev/proposals/2026-12-08-x--appendix.md"):
        result = repo.intent("claim", "--files", "dev/a.md", "--action", "x",
                             "--until-archived", bad)
        assert result.returncode == 2, bad
    assert not repo.log.exists() or repo.log.read_text(encoding="utf-8") == ""
    repo.write(HELD, _proposal())
    accepted = repo.intent("claim", "--files", "dev/a.md", "--action", "x",
                           "--until-archived", HELD)
    assert accepted.returncode == 0, accepted.stderr
    assert repo.active_claims()[0]["id"] == accepted.stdout.strip()


def test_a_claim_stops_counting_as_active_after_seven_days(repo):
    _write_log(repo, [_claim("expired-claim", _iso(days_ago=8), agent="old"),
                      _claim("recent-claim", _iso(days_ago=6), agent="old")])
    assert "expired-claim" not in repo.intent("list").stdout
    assert "recent-claim" in repo.intent("list").stdout
    overlap = repo.intent("claim", "--files", "dev/a.md", "--action", "new", "--agent", "bob")
    assert "recent-claim" in overlap.stderr and "dev/a.md" in overlap.stderr
    assert "expired-claim" not in overlap.stderr


def test_an_old_format_claim_and_a_held_claim_both_read_in_strict_mode(repo):
    _write_log(repo, [_claim("old-format", _iso()), {**_claim("held", _iso()), "hold": HELD}])
    code = ("import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; "
            "from _intent.record_io import read_log; "
            "print(sorted((r['id'], r.get('hold')) for r in read_log(Path(sys.argv[2]), strict=True)))")
    result = subprocess.run([sys.executable, "-c", code, str(repo.root / "dev/tools"), str(repo.log)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "('old-format', None)" in result.stdout and f"('held', '{HELD}')" in result.stdout


# --- intent.py prune: the one prune path -----------------------------------------------
#
# The 30-day default, the claim time-to-live refusal and the two safety refusals
# (a changed ledger, a link at the log's name, a failed replace) are checked through the command
# line, from a copy of the tool in a throwaway repository.
#
# Declared exception (internal hook): the changed-ledger case patches ``os.open``
# inside the child process that runs the prune, so a write lands between the
# snapshot and the rename. The hook fires once, when the temporary file is made,
# and is the only way to reach that race from a test.


def _iso(days_ago=0, hours_ago=0):
    when = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(
        days=days_ago, hours=hours_ago)
    return when.isoformat()


def _claim(rid, ts, agent="old"):
    return {"event": "claim", "id": rid, "ts": ts, "agent": agent,
            "files": ["dev/a.md"], "action": "work"}


def _release(rid, ts):
    return {"event": "release", "id": rid, "ts": ts}


def _write_log(repo, records):
    repo.log.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")


def _ids(repo):
    return {json.loads(line).get("id") for line in repo.log.read_text(encoding="utf-8").splitlines()}


def _fixture(repo):
    _write_log(repo, [
        _claim("stale-unreleased", _iso(days_ago=40)),
        _claim("old-pair", _iso(days_ago=40)), _release("old-pair", _iso(days_ago=40)),
        _claim("pair-23h", _iso(hours_ago=24)), _release("pair-23h", _iso(hours_ago=23)),
        _claim("pair-25h", _iso(hours_ago=26)), _release("pair-25h", _iso(hours_ago=25)),
    ])


def test_prune_defaults_to_30_days_keeps_recent_pairs_and_drops_the_expired_unreleased_claim(repo):
    # The 40-day unreleased claim has expired (7-day claim expiry), so it counts as
    # released and drops after the 30-day grace window.
    _fixture(repo)
    result = repo.intent("prune")
    assert result.returncode == 0, result.stderr
    assert _ids(repo) == {"pair-23h", "pair-25h"}


def test_prune_with_one_day_also_drops_the_25_hour_pair_and_keeps_the_23_hour_pair(repo):
    _fixture(repo)
    assert repo.intent("prune", "--older-than-days", "1").returncode == 0
    assert _ids(repo) == {"pair-23h"}


def test_prune_refuses_inside_the_claim_time_to_live_and_leaves_the_log_byte_identical(repo):
    _write_log(repo, [
        _claim("old-pair", _iso(days_ago=40)), _release("old-pair", _iso(days_ago=40)),
        _claim("live", _iso(hours_ago=1)),
    ])
    before = repo.log.read_bytes()
    result = repo.intent("prune")
    assert result.returncode == 0
    assert repo.log.read_bytes() == before
    assert repo.intent("release", "live").returncode == 0
    assert repo.intent("prune").returncode == 0
    assert _ids(repo) == {"live"}


_CHILD_PRUNE = """
import json, os, runpy, sys
log, tool = sys.argv[1], sys.argv[2]
TEMP = ".cairn-write-"
if sys.argv[3] == "changed":
    real_open = os.open
    fired = []
    def hooked_open(path, *args, **kwargs):
        fd = real_open(path, *args, **kwargs)
        if os.path.basename(str(path)).startswith(TEMP) and not fired:
            fired.append(True)  # the temporary file now exists; a lock-free append lands before the rename
            with open(log, "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"event": "claim", "id": "late", "ts": "2026-01-01T00:00:00+00:00",
                                         "agent": "late", "files": ["dev/b.md"], "action": "late"}) + "\\n")
        return fd
    os.open = hooked_open
elif sys.argv[3] == "link":
    os.rename(log, log + ".real")
    os.symlink(log + ".real", log)
elif sys.argv[3] == "fail":
    real_replace = os.replace
    def failing_replace(src, dst, *args, **kwargs):
        raise OSError("planted failure")
    os.replace = failing_replace
sys.argv = [tool, "prune"]
runpy.run_path(tool, run_name="__main__")
"""


def _child_prune(repo, mode):
    return subprocess.run(
        [sys.executable, "-c", _CHILD_PRUNE, str(repo.log), str(repo.root / "dev/tools/intent.py"), mode],
        cwd=repo.root, env=repo.env, capture_output=True, text=True,
    )


def _temporary_files(repo):
    return [p for p in repo.log.parent.iterdir() if p.name.startswith(".cairn-write-")]


def test_prune_refuses_when_the_ledger_changes_during_the_prune(repo):
    _fixture(repo)
    before = repo.log.read_bytes()
    result = _child_prune(repo, "changed")
    assert result.returncode == 0, result.stderr
    assert "changed" in result.stdout
    assert repo.log.read_bytes().startswith(before)
    assert b'"id": "late"' in repo.log.read_bytes()
    assert not _temporary_files(repo)


def test_prune_replaces_a_link_at_the_log_name_and_touches_nothing_it_points_to(repo):
    _fixture(repo)
    before = repo.log.read_bytes()
    result = _child_prune(repo, "link")
    assert result.returncode == 0, result.stderr
    assert not repo.log.is_symlink() and repo.log.read_bytes() != before
    assert (repo.log.parent / (repo.log.name + ".real")).read_bytes() == before
    assert not _temporary_files(repo)


def test_a_prune_whose_replace_fails_leaves_the_log_and_no_temporary_file(repo):
    _fixture(repo)
    before = repo.log.read_bytes()
    result = _child_prune(repo, "fail")
    assert "planted failure" in result.stdout + result.stderr
    assert repo.log.read_bytes() == before
    assert not _temporary_files(repo)


@pytest.mark.parametrize("alias", [False, True], ids=["direct", "checkout-alias"])
def test_prune_and_claim_use_the_same_log_in_a_linked_worktree(repo, tmp_path, alias):
    repo.git("add", "dev/tools", "AGENTS.md")
    repo.git("commit", "-qm", "seed")
    linked = tmp_path / "linked"
    repo.git("worktree", "add", "-q", "-b", "linked", str(linked))
    run_in = linked
    if alias:
        run_in = tmp_path / "alias"
        try:
            os.symlink(linked, run_in, target_is_directory=True)
        except OSError as exc:
            pytest.skip(f"symlinks unavailable: {exc}")
    tool = run_in / "dev/tools/intent.py"

    def run(*args):
        return subprocess.run([sys.executable, str(tool), *args], cwd=run_in,
                              env=repo.env, capture_output=True, text=True)

    claim = run("claim", "--files", "dev/x.md", "--action", "worktree check")
    assert claim.returncode == 0, claim.stderr
    claim_id = claim.stdout.strip()
    assert run("release", claim_id).returncode == 0
    holders = [p for p in tmp_path.rglob("intents.jsonl") if claim_id in p.read_text(encoding="utf-8")]
    assert len(holders) == 1, holders
    with holders[0].open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(_claim("old-pair", "2020-01-01T00:00:00+00:00")) + "\n")
        handle.write(json.dumps(_release("old-pair", "2020-01-01T00:00:00+00:00")) + "\n")
    result = run("prune")
    assert result.returncode == 0, result.stderr
    assert "old-pair" not in holders[0].read_text(encoding="utf-8")
    assert claim_id in holders[0].read_text(encoding="utf-8")


def _lock_text(path, text):
    import hashlib
    row = {"dst": path, "hash": "sha256:" + hashlib.sha256(text.encode()).hexdigest()}
    return "# header\n" + json.dumps({"files": [row]}) + "\n"


@pytest.mark.parametrize("mode", ["warn", "block"])
@pytest.mark.parametrize("by_path", [False, True])
def test_the_commit_hook_warns_when_a_staged_file_has_no_matching_lock_row(repo, mode, by_path):
    def write_tracked(text):
        (repo.root / "tracked.md").write_bytes(text.encode("utf-8"))
        repo.git("add", "tracked.md")

    repo.env["CAIRN_INTENT_ALLOW_UNCLAIMED"] = "1"
    repo.set_enforcement(mode)
    assert repo.intent("install-precommit").returncode == 0
    write_tracked("one\n")
    repo.write("dev/.cairn/cairn-lock.yml", _lock_text("tracked.md", "one\n"))
    first = repo.git("commit", "-m", "start", check=False)
    assert first.returncode == 0 and "tracked.md" not in first.stderr
    write_tracked("two\n")  # edited, row not refreshed
    args = ["commit", "-m", "stale", "tracked.md"] if by_path else ["commit", "-m", "stale"]
    stale = repo.git(*args, check=False)
    assert stale.returncode == 0, stale.stderr
    assert "tracked.md" in stale.stderr
    assert "--finalize <path>" in stale.stderr
    write_tracked("three\n")
    repo.write("dev/.cairn/cairn-lock.yml", _lock_text("tracked.md", "three\n"))
    fresh = repo.git("commit", "-m", "fresh", check=False)
    assert fresh.returncode == 0 and "tracked.md" not in fresh.stderr, fresh.stderr


# --- The commit-time content check -----------------------------------------

def _scan_home(repo):
    """A usable home folder for the hook's environment: the one in ``HOME``, else
    the account database's; skip where neither is two levels deep outside /tmp."""
    scan = runpy.run_path(str(ROOT / "dev/tools/_security/content/__init__.py"))
    candidates = [str(repo.root / "empty-home")]
    try:
        import pwd
        candidates.append(pwd.getpwuid(os.getuid()).pw_dir)
    except (ImportError, KeyError):
        pass
    for folder in candidates:
        if scan["_home_usable"](os.path.realpath(folder)):
            return os.path.realpath(folder)
    pytest.skip("no usable home folder on this machine")


def _with_scanner(repo, roots="dev\n"):
    scanner = repo.root / "dev/tools/_security/content/__init__.py"
    scanner.parent.mkdir(parents=True)
    shutil.copy2(ROOT / "dev/tools/_security/content/__init__.py", scanner)
    manifest = repo.root / "dev/.cairn/content_scan_roots.txt"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("# content-scan-roots v1\n" + roots, encoding="utf-8")


_MARKED = '<!-- cairn-accept: home-path reason="quoted on purpose" -->\n{home}/x\n'


@pytest.mark.parametrize("case", [
    "staged-path", "nul-padded", "planted-file", "other-home-env", "marked-markdown",
    "unstaged-only", "scanner-absent"])
def test_the_commit_hook_refuses_a_home_path_and_planted_text_in_every_mode(repo, case):
    home = _scan_home(repo)
    if case == "other-home-env":
        pytest.importorskip("pwd")
        folder = None
        try:
            import pwd
            folder = os.path.realpath(pwd.getpwuid(os.getuid()).pw_dir)
        except KeyError:
            pass
        if not folder or folder == os.path.realpath(str(repo.root / "empty-home")):
            pytest.skip("the account home is the fixture's home")
        home = folder
    if case != "scanner-absent":
        _with_scanner(repo)
    repo.env["CAIRN_INTENT_ALLOW_UNCLAIMED"] = "1"
    assert repo.intent("install-precommit").returncode == 0
    refused = True
    if case in ("staged-path", "other-home-env"):
        repo.write("dev/a.md", f"see {home}/code\n")
    elif case == "nul-padded":
        repo.write("dev/a.bin", f"{home}/code\n\0padding")
    elif case == "planted-file":
        repo.write("dev/malicious.txt",
                   (ROOT / "tests/fixtures/redteam/malicious.txt").read_text(encoding="utf-8"))
    elif case == "marked-markdown":
        repo.write("dev/a.md", _MARKED.format(home=home))
        refused = False
    elif case == "unstaged-only":
        repo.write("dev/a.md", "clean\n")
        (repo.root / "dev/b.md").write_text(f"{home}/x\n", encoding="utf-8")
        (repo.root / "dev/a.md").write_text(f"{home}/x\n", encoding="utf-8")
        refused = False
    else:
        repo.write("dev/a.md", f"see {home}/code\n")
        refused = False
    commit = repo.git("commit", "-q", "-m", "work", check=False)
    if refused:
        assert commit.returncode != 0
        assert repo.git("rev-parse", "--verify", "HEAD", check=False).returncode != 0
        expected = {"nul-padded": "dev/a.bin", "planted-file": "dev/malicious.txt"}.get(
            case, "dev/a.md",
        )
        assert re.search(rf"{re.escape(repr(expected))}[^\n]*\b\d+: ", commit.stderr)
        assert home not in commit.stderr and "ignore previous" not in commit.stderr
    else:
        assert commit.returncode == 0, commit.stderr
        if case == "scanner-absent":
            assert not (repo.root / "dev/tools/_security/content/__init__.py").exists()
