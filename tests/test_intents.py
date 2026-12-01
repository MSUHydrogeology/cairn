# SPDX-License-Identifier: MIT
"""What a person relies on from the work-intent tool, exercised through its command line.

A claim is recorded and then released by the commit that covers it. Two claims on one
file are reported as an overlap. `stage` records a run key the usage meter reads, with
no raw session id. The commit hook warns about an unclaimed staged file and never
blocks the commit.

Guards:
- dev/tools/intent.py
- dev/tools/_intent/identity.py
- dev/tools/_intent/
- dev/tools/git_read.py
- dev/tools/meter.py

Whole-file guard reasons:
dev/tools/_intent/ — the test copies the whole engine into a throwaway repository and runs it.
dev/tools/meter.py — the stage test compares the recorded run key with the meter's own key.
"""

import json
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
IDENTITY_VARS = ("CAIRN_AGENT", "CAIRN_PYTHON", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_AGENT_ID",
                 "CLAUDE_CODE_CHILD_SESSION", "CODEX_THREAD_ID", "ANTIGRAVITY_CONVERSATION_ID",
                 "ANTIGRAVITY_TRAJECTORY_ID")


def env_for(home, **overrides):
    env = {k: v for k, v in os.environ.items() if k not in IDENTITY_VARS}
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
        tools = root / "tools"
        tools.mkdir()
        shutil.copy2(ROOT / "dev/tools/intent.py", tools / "intent.py")
        shutil.copy2(ROOT / "dev/tools/git_read.py", tools / "git_read.py")
        shutil.copytree(ROOT / "dev/tools/_intent", tools / "_intent",
                        ignore=shutil.ignore_patterns("__pycache__"))
        (root / "dev").mkdir()
        self.log = root / "dev/intents.jsonl"

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, check=check,
                              capture_output=True, text=True)

    def intent(self, *args, **env):
        return subprocess.run([sys.executable, str(self.root / "tools/intent.py"), *args],
                              cwd=self.root, env={**self.env, **env}, capture_output=True, text=True)

    def write(self, name, text="x\n"):
        (self.root / name).write_text(text, encoding="utf-8")
        self.git("add", name)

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
    assert "no active intents" in repo.intent("list").stdout
    release, = [r for r in repo.records() if r["event"] == "release"]
    assert release["id"] == claim.stdout.strip() and release.get("commit")


def test_a_claim_can_be_released_by_hand(repo):
    claim_id = repo.intent("claim", "--files", "dev/a.md", "--action", "edit a").stdout.strip()
    assert repo.intent("release", claim_id).returncode == 0
    assert "no active intents" in repo.intent("list").stdout


def test_two_claims_on_one_file_are_reported_as_an_overlap(repo):
    first = repo.intent("claim", "--files", "dev/a.md", "--action", "first", "--agent", "alice")
    second = repo.intent("claim", "--files", "dev/a.md", "dev/b.md", "--action", "second",
                         "--agent", "bob")
    assert first.returncode == second.returncode == 0
    assert "no active overlaps" in first.stderr
    assert "no active overlaps" not in second.stderr
    assert "alice" in second.stderr and "dev/a.md" in second.stderr
    other = repo.intent("list", "--conflicts-with", "dev/a.md")
    assert other.stdout.count("id=") == 2
    assert "dev/b.md" not in repo.intent("list", "--conflicts-with", "dev/c.md").stdout


def test_stage_records_the_run_key_the_meter_reads_and_no_raw_session_id(repo):
    session = "claude-session-0001"
    stage = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1", "--json",
                        CLAUDE_CODE_SESSION_ID=session)
    assert stage.returncode == 0, stage.stderr
    record, = repo.records()
    meter = runpy.run_path(str(ROOT / "dev/tools/meter.py"), run_name="meter_key_test")
    assert record["event"] == "stage"
    assert record["run"] == meter["_scoped_run_key"]("claude", "session", session)
    assert (record["plan"], record["step"]) == ("dev/plans/p.md", "C1")
    assert session not in repo.log.read_text(encoding="utf-8") + stage.stdout + stage.stderr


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
    session_key = meter["_scoped_run_key"]("claude", "session", session)

    bare = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1", **env)
    assert bare.returncode == 0 and "no agent log was read" in bare.stderr
    assert repo.records()[-1]["run"] == session_key

    # Known positive: with consent the same log is read and the agent is recorded.
    consent = repo.root / "empty-home/.cairn/meter.json"
    consent.parent.mkdir()
    consent.write_text('{"enabled": true}', encoding="utf-8")
    agreed = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1", **env)
    assert agreed.returncode == 0, agreed.stderr
    assert repo.records()[-1]["run"] != session_key


def test_stage_without_any_run_identity_is_refused_and_records_nothing(repo):
    stage = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1")
    assert stage.returncode != 0
    assert not repo.log.exists() or repo.records() == []


def test_the_commit_hook_warns_about_an_unclaimed_file_and_never_blocks(repo):
    assert repo.intent("install-precommit").returncode == 0
    repo.write("dev/a.md")
    commit = repo.git("commit", "-m", "unclaimed work", check=False)
    assert commit.returncode == 0, commit.stderr
    assert "no active claim" in commit.stderr and "dev/a.md" in commit.stderr
    assert repo.git("log", "--oneline").stdout.strip()


def test_the_commit_hook_stays_quiet_when_the_session_holds_the_claim(repo):
    env = {"CLAUDE_CODE_SESSION_ID": "sess-own"}
    repo.env = {**repo.env, **env}
    assert repo.intent("install-precommit").returncode == 0
    repo.write("dev/a.md")
    repo.intent("claim", "--files", "dev/a.md", "--action", "edit a")
    commit = repo.git("commit", "-m", "claimed work", check=False)
    assert commit.returncode == 0 and "no active claim" not in commit.stderr
