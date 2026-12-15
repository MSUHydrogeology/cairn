"""Exercise the old-path advisory through the upgrade command.

Guards:
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._old_path_names
- install._scaffold.upgrade._old_path_lines
- install._scaffold.upgrade._LAYOUT_MOVES
- install._scaffold.config._RETIRED_INSTALLS
- install._scaffold.install.install_manifest
- install._scaffold.layout_migration.SourceRevision
- install/scaffold.py
- install._scaffold.upgrade._old_path_source_rows
- install._scaffold.upgrade._old_tool_hook_notes

Whole-file guard reasons:
install/scaffold.py — program
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root
from tests._upgrade_fixture import _commit_all, _install_from_tag

ROOT = repository_root(Path(__file__))
SCAFFOLD = ROOT / "install" / "scaffold.py"
OLD_PATH = "dev/tools/run_security_verification.py"
NEW_PATH = "dev/tools/security.py verify"


def _git(project: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)


def _scaffold(*args: str) -> subprocess.CompletedProcess[str]:
    # A historical plan reads the tagged files individually through Git.
    timeout = 600 if "--to" in args else 120
    return subprocess.run(
        [sys.executable, str(SCAFFOLD), *args], check=True, capture_output=True,
        encoding="utf-8", timeout=timeout,
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n"
                       "modules_add:\n  - security\n",
                       encoding="utf-8")
    _scaffold("--config", str(profile), "--target", str(project), "--allow-dev")
    _git(project, "init", "-q")
    return project


def test_plan_lists_tracked_references_and_can_show_every_result(project: Path):
    (project / "notes.md").write_text(
        f"Run `./{OLD_PATH}` or `scripts/run_security_verification.py`.\n"
        "Check `tools/prune_intents.py`.\n", encoding="utf-8")
    (project / "loader.py").write_text(
        "def load():\n\timport test_graph_run as run, os, test_graph_plugins\n",
        encoding="utf-8")
    (project / "Makefile").write_text("check:\n\tpython -m test_graph_plugins\n", encoding="utf-8")
    agents = project / "AGENTS.md"
    slot = "<!-- cairn:slot project-overview -->"
    text = agents.read_text(encoding="utf-8")
    assert slot in text
    agents.write_text(f"Read `dev/tools/pulse.py`.\n\n" + text.replace(
        slot, f"{slot}\nUse `dev/tools/prune_intents.py`.\n", 1), encoding="utf-8")
    archive = project / "dev" / "plans" / "archive" / "history.md"
    archive.parent.mkdir(parents=True, exist_ok=True)
    for path, content in ((archive, OLD_PATH),
                          (project / "CHANGELOG.md", OLD_PATH),
                          (project / "current.md", "dev/tools/board.py tools/board.pyc\n"
                           "import os as test_graph_plugins")):
        path.write_text(content + "\n", encoding="utf-8")
    notes = [f"extra-{i:02}.md" for i in range(21)]
    for name in notes:
        (project / name).write_text(OLD_PATH + "\n", encoding="utf-8")
    _git(project, "add", "-A")
    (project / "untracked.md").write_text(OLD_PATH + "\n", encoding="utf-8")

    plan = ("upgrade", "--target", str(project), "--plan")
    bounded = _scaffold(*plan).stdout
    assert "--plan --full-list" in bounded
    assert sum(ascii(name) in bounded for name in notes) < len(notes)

    full = _scaffold(*plan, "--full-list").stdout
    assert all(ascii(name) in full for name in notes)
    for name, reference, destination in (
        ("notes.md", OLD_PATH, NEW_PATH),
        ("loader.py", "test_graph_run", "dev/tools/test_graph.py run"),
        ("loader.py", "test_graph_plugins", "dev/tools/_test_graph/core/paths.py"),
        ("Makefile", "test_graph_plugins", "dev/tools/_test_graph/core/paths.py"),
        ("AGENTS.md", "dev/tools/prune_intents.py", "dev/tools/intent.py prune"),
    ):
        assert any(ascii(name) in line and reference in line and destination in line
                   for line in full.splitlines()), full
    for name in ("untracked.md", "current.md", "dev/plans/archive/history.md", "CHANGELOG.md"):
        assert ascii(name) not in full
    assert "dev/tools/pulse.py" not in full

    historical = _scaffold(*plan, "--full-list", "--to", "v0.10.1").stdout
    note, = [line for line in historical.splitlines() if ascii("notes.md") in line]
    assert "scripts/run_security_verification.py" in note
    # The selected tag still ships the verifier and pruning script in dev/tools.
    assert OLD_PATH not in note and NEW_PATH not in note
    assert "prune_intents.py" not in note and "dev/tools/intent.py prune" not in note


def test_consolidated_tool_advice_respects_historical_sources_and_keeps_automation(tmp_path):
    project = _install_from_tag(tmp_path, tag="v0.11.0", selection=(
        "modules:\n  - content-security\n  - model-selection\n  - issue-capture\nforge: github\n"))
    old_checker = "dev/tools/check_model_selection.py"
    old_labels = "dev/tools/bootstrap_github_labels.py"
    automation = f"models:\n\tpython {old_checker}\nlabels:\n\tpython {old_labels}\n".encode()
    makefile = project / "Makefile"
    makefile.write_bytes(automation)
    _commit_all(project)
    hook = project / ".git/hooks/pre-commit"
    hook_text = f"#!/bin/sh\npython {old_checker}\n# private hook comment\n".encode()
    hook.write_bytes(hook_text)

    base = ("upgrade", "--target", str(project))
    for flag in ("--plan", "--stage", "--apply"):
        result = _scaffold(*base, flag)
        if flag != "--stage":
            detail = next(line for line in result.stdout.splitlines() if ascii("Makefile") in line)
            assert old_checker in detail and "python dev/tools/session.py check-models" in detail
            assert old_labels in detail and "python install/labels.py --target <project> --forge github --dry-run" in detail
            mapping = next(line for line in result.stdout.splitlines()
                           if ascii("dev/.cairn/model-selection-mapping.yml") in line)
            assert old_checker in mapping and "python dev/tools/session.py check-models" in mapping
            assert "FILL ME" not in mapping
        assert "pre-commit" in result.stderr and old_checker in result.stderr
        assert "private hook comment" not in result.stderr
        assert makefile.read_bytes() == automation and hook.read_bytes() == hook_text

    historic = _scaffold(*base, "--plan", "--to", "v0.11.0")
    assert ascii("Makefile") not in historic.stdout
    assert old_checker not in historic.stderr
