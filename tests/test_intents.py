# SPDX-License-Identifier: MIT
"""What a person relies on from the work-intent tool, exercised through its command line.

A claim is recorded and then released by the commit that covers it. Two claims on one
file are reported as an overlap. `stage` records a run key the usage meter reads, with
no raw session id. The commit hook warns about an unclaimed staged file. A fresh
claim from another session warns by default and blocks in opt-in block mode.
The explicit override allows a blocked commit and still reports the overlap.
A session can commit its own claimed file in block mode.

Guards:
- dev/tools/intent.py
- dev/tools/_intent/__init__.py
- dev/tools/_intent/cli.py
- dev/tools/_intent/conflict.py
- dev/tools/_intent/hooks.py
- dev/tools/_intent/identity.py
- dev/tools/_intent/record_io.py
- dev/tools/_intent/shared.py
- dev/tools/git_read.py
- dev.tools.meter._scoped_run_key

Whole-file guard reasons:
dev/tools/intent.py — the test copies this whole tool into a throwaway repository and runs it.
dev/tools/git_read.py — the test copies this helper beside the tool, which loads it.
dev/tools/_intent/__init__.py — the test copies the whole engine into a throwaway repository and runs it; this file is part of it.
dev/tools/_intent/cli.py — the test copies the whole engine into a throwaway repository and runs it; this file is part of it.
dev/tools/_intent/conflict.py — the test copies the whole engine into a throwaway repository and runs it; this file is part of it.
dev/tools/_intent/hooks.py — the test copies the whole engine into a throwaway repository and runs it; this file is part of it.
dev/tools/_intent/identity.py — the test copies the whole engine into a throwaway repository and runs it; this file is part of it.
dev/tools/_intent/record_io.py — the test copies the whole engine into a throwaway repository and runs it; this file is part of it.
dev/tools/_intent/shared.py — the test copies the whole engine into a throwaway repository and runs it; this file is part of it.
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

    def intent(self, *args, input_text=None, **env):
        return subprocess.run([sys.executable, str(self.root / "tools/intent.py"), *args],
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


def test_stage_names_its_run_kind_and_warns_when_a_subagent_cannot_name_itself(repo):
    session = "claude-session-0003"
    bare = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1",
                       CLAUDE_CODE_SESSION_ID=session)
    assert bare.returncode == 0, bare.stderr
    assert "cannot supply its own ID" in bare.stderr
    assert session not in bare.stderr

    named = repo.intent("stage", "--plan", "dev/plans/p.md", "--step", "C1", "--provider", "claude",
                        "--run-kind", "agent", "--run", "agent-native-2", "--parent-session", session)
    assert named.returncode == 0, named.stderr
    assert "cannot supply its own ID" not in named.stderr


def test_the_commit_hook_warns_about_an_unclaimed_file_and_never_blocks(repo):
    assert repo.intent("install-precommit").returncode == 0
    repo.write("dev/a.md")
    commit = repo.git("commit", "-m", "unclaimed work", check=False)
    assert commit.returncode == 0, commit.stderr
    assert "no active claim" in commit.stderr and "dev/a.md" in commit.stderr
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
    assert claim_id not in commit.stderr and "no active claim" not in commit.stderr


def test_a_folder_claim_covers_its_files_and_not_a_sibling_with_a_longer_name(repo):
    assert repo.intent("install-precommit").returncode == 0
    repo.env = {**repo.env, "CLAUDE_CODE_SESSION_ID": "sess-own"}
    repo.write("dev/folder/a.md")
    repo.write("dev/folder-extra/b.md")
    claim = repo.intent("claim", "--files", "dev/folder", "--action", "edit folder")
    assert claim.returncode == 0 and "no active overlaps" in claim.stderr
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


def test_a_claim_on_a_file_not_yet_created_still_records(repo):
    claim = repo.intent("claim", "--files", "dev/new-plan.md", "--action", "draft")
    assert claim.returncode == 0
    assert repo.records()[0]["files"] == ["dev/new-plan.md"]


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
    assert "no active intents" in repo.intent("list").stdout
