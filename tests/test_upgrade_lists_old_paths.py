"""Exercise the old-path advisory through the upgrade command.

Guards:
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._old_path_names
- install._scaffold.upgrade._old_path_lines
- install._scaffold.upgrade._LAYOUT_MOVES
- install._scaffold.config._RETIRED_INSTALLS
- install._scaffold.install.install_manifest
- install._scaffold.layout_migration.SourceRevision
- install._scaffold.merge.parse_slots
- install._scaffold.security._assert_safe_write
- install._scaffold.security._read_regular_bytes
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
SCAFFOLD = ROOT / "install" / "scaffold.py"
OLD_PATH = "dev/tools/run_security_verification.py"
NEW_PATH = "dev/tools/security_verification.py"


def _git(project: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)


def _scaffold(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCAFFOLD), *args], check=True, capture_output=True,
        encoding="utf-8", timeout=120,
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n",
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
    assert "may still name" in bounded
    assert "--plan --full-list" in bounded
    assert sum(ascii(name) in bounded for name in notes) < len(notes)

    full = _scaffold(*plan, "--full-list").stdout
    assert all(ascii(name) in full for name in notes)
    for name, reference, destination in (
        ("notes.md", OLD_PATH, NEW_PATH),
        ("loader.py", "test_graph_run", "dev/tools/test_graph.py run"),
        ("loader.py", "test_graph_plugins", "dev/tools/_test_graph/core/plugins.py"),
        ("Makefile", "test_graph_plugins", "dev/tools/_test_graph/core/plugins.py"),
        ("AGENTS.md", "dev/tools/prune_intents.py", "dev/tools/intent.py prune"),
    ):
        assert any(ascii(name) in line and reference in line and destination in line
                   for line in full.splitlines()), full
    for name in ("untracked.md", "current.md", "dev/plans/archive/history.md", "CHANGELOG.md"):
        assert ascii(name) not in full
    assert "dev/tools/pulse.py" not in full

    historical = _scaffold(*plan, "--full-list", "--to", "v0.10.1").stdout
    note = next(line for line in historical.splitlines() if ascii("notes.md") in line)
    assert "scripts/run_security_verification.py" in note
    assert "dev/tools/intent.py prune" in note
    assert OLD_PATH not in note and NEW_PATH not in note


def test_old_path_list_reads_only_what_it_may(project: Path, tmp_path: Path):
    outside = tmp_path / "outside.md"
    outside.write_text(OLD_PATH + "\n", encoding="utf-8")
    # Windows file names cannot contain an escape character. The link still
    # exercises the guarded read there.
    link = "link.md" if os.name == "nt" else "link-\x1b.md"
    (project / link).symlink_to(outside)
    (project / "oversize.md").write_bytes(OLD_PATH.encode() + b" " * (256 * 1024))
    (project / "undecodable.md").write_bytes(OLD_PATH.encode() + b"\xff")
    names = [link, "oversize.md", "undecodable.md"]
    if os.name != "nt":
        escaped = "name-\x1b.md"
        (project / escaped).write_text(OLD_PATH + "\n", encoding="utf-8")
        names.append(escaped)
    _git(project, "add", "-A")

    out = _scaffold("upgrade", "--target", str(project), "--plan").stdout
    skipped = out.split("Files skipped by the old-path check", 1)[1]
    assert all(ascii(name) in skipped for name in names)
    assert "\x1b" not in out
    assert str(outside) not in out
    assert OLD_PATH not in out
