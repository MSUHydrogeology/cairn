"""Check the scientific starter's roster, ownership and supported promotion.

Guards:
- install._scaffold.cli.main
- install._scaffold.config.expand_preset
- install._scaffold.install.install_manifest
- install._scaffold.upgrade.cmd_upgrade
- install.verify_integrity.verify
- templates/core/AGENTS.md
- templates/core/dev/agent_collaboration.md
- templates/core/dev/rules/testing.md
- templates/onboarding/scientific-starter.md

Whole-file guard reasons:
templates/core/AGENTS.md — the entry must route the starter to the available process.
templates/core/dev/agent_collaboration.md — both rendered profiles and owner text are used.
templates/core/dev/rules/testing.md — the projected rules must work without the graph.
templates/onboarding/scientific-starter.md — the installed tasks must point to real checks.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
if not (ROOT / "install/scaffold.py").exists():
    pytest.skip("Cairn scaffold sources are unavailable", allow_module_level=True)

from install import scaffold, verify_integrity  # noqa: E402
from install._scaffold.install import install_manifest  # noqa: E402


GUIDE = "dev/agent_collaboration.md"
LOCK = "dev/.cairn/cairn-lock.yml"
USAGE_TOOLS = {
    "dev/tools/meter.py",
    "dev/tools/_meter/__init__.py",
    "dev/tools/_meter/report.py",
    "dev/tools/_meter/config.py",
    "dev/tools/_meter/linereader.py",
    "dev/tools/_meter/stages.py",
    "dev/tools/_meter/pricing.py",
    "dev/tools/_meter/ledger.py",
    "dev/tools/_meter/scan.py",
    "dev/tools/_meter/readers.py",
}
NOTEBOOK = json.dumps({
    "nbformat": 4, "nbformat_minor": 5, "metadata": {},
    "cells": [{"id": "reference", "cell_type": "code", "execution_count": 1, "metadata": {},
               "source": "print(3 + 4)", "outputs": [
                   {"name": "stdout", "output_type": "stream", "text": "7\n"},
               ]}],
}).encode()


def _install(project):
    return scaffold.main(["--config", str(ROOT / "install/profiles/scientific-starter.yml"),
                          "--target", str(project), "--cairn-root", str(ROOT),
                          "--allow-dev", "--non-interactive"])


def _upgrade(project, *action):
    return scaffold.main(["upgrade", "--target", str(project), "--cairn-root", str(ROOT), *action])


def _profile(project, preset):
    (project / "dev/.cairn/profile.yml").write_text(
        f"preset: {preset}\nproject_name: Scientific starter\n"
        'test_command: "Use the project\'s recorded result check"\n', encoding="utf-8",
    )


def _project(tmp_path):
    project = tmp_path.resolve()
    (project / "reference.ipynb").write_bytes(NOTEBOOK)
    (project / "RULES.md").write_bytes(b"# My local rules\nUse millimetres.\n")
    return project


def test_starter_preserves_notebook_and_records_only_its_intended_install(tmp_path):
    project = _project(tmp_path)
    assert _install(project) == 0
    lock = scaffold.read_lockfile(project)
    assert lock["modules"] == ["content-security"]
    expected = {dst for _, dst, _ in install_manifest(["content-security"])}
    recorded = {row["dst"] for row in lock["files"]}
    assert recorded == expected - USAGE_TOOLS
    assert "RULES.md" not in recorded
    for path in (*USAGE_TOOLS, "dev/tools/intent.py", "dev/tools/test_graph.py"):
        assert not (project / path).exists()
    assert (project / "reference.ipynb").read_bytes() == NOTEBOOK
    assert "millimetres" in (project / "RULES.md").read_text(encoding="utf-8")
    assert scaffold.read_lockfile(project)["profile"]["preset"] == "scientific-starter"
    guide = (project / GUIDE).read_text(encoding="utf-8")
    assert "Adoption history check" in guide and "## Agent execution retries" not in guide
    board = (project / "dev/PLANNING.md").read_text(encoding="utf-8")
    assert "Record a reference result" in board and "Turn on the usage meter" not in board
    assert verify_integrity.main(["--target", str(project)]) == 0
    assert _upgrade(project, "--stage") == 0
    assert _upgrade(project, "--apply") == 0
    assert all(not (project / path).exists() for path in USAGE_TOOLS)


@pytest.mark.parametrize("owner_text", [False, True])
def test_promoting_the_starter_uses_the_verified_short_base(tmp_path, owner_text):
    project = _project(tmp_path)
    assert _install(project) == 0
    guide_path = project / GUIDE
    old_lock = scaffold.read_lockfile(project)
    if owner_text:
        guide = guide_path.read_text(encoding="utf-8")
        marker = "<!-- cairn:end team-roster -->"
        guide_path.write_text(guide.replace(marker, "Scientist owns the water budget.\n" + marker),
                              encoding="utf-8", newline="\n")
    _profile(project, "solo-greenfield")
    assert _upgrade(project, "--plan") == 0
    assert _upgrade(project, "--stage") == 0
    assert _upgrade(project, "--apply") == 0
    assert _upgrade(project, "--adopt-module", "work-intents") == 0
    new_lock = scaffold.read_lockfile(project)
    assert new_lock["profile"]["axes"] == old_lock["profile"]["axes"]
    assert new_lock["profile"]["preset"] == "solo-greenfield"
    guide = guide_path.read_text(encoding="utf-8")
    assert guide.count("## Development lifecycle") == 1
    assert "## Agent execution retries" in guide and "### Adoption history check" not in guide
    if owner_text:
        assert "Scientist owns the water budget." in guide
    assert (project / "reference.ipynb").read_bytes() == NOTEBOOK
    assert (project / "dev/tools/intent.py").is_file()
    assert verify_integrity.main(["--target", str(project)]) == 0


def test_promotion_cannot_advance_past_a_damaged_guide_base(tmp_path):
    project = _project(tmp_path)
    assert _install(project) == 0
    guide = (project / GUIDE).read_bytes()
    lock_bytes = (project / LOCK).read_bytes()
    (project / "dev/.cairn/base" / GUIDE).write_bytes(b"An unverified merge base\n")
    _profile(project, "solo-greenfield")
    assert _upgrade(project, "--stage") == 0
    metadata = json.loads((project / "dev/.cairn-upgrade/stage-metadata.json").read_bytes())
    assert GUIDE in metadata["review_only"]
    assert _upgrade(project, "--apply", "--ack-review-only") != 0
    assert (project / GUIDE).read_bytes() == guide
    assert (project / LOCK).read_bytes() == lock_bytes


def test_starter_checks_late_destination_before_writing(tmp_path):
    project = _project(tmp_path)
    collision = project / "dev/.cairn/base"
    collision.mkdir(parents=True)
    (collision / "owner.txt").write_bytes(b"keep me")
    before = set(project.rglob("*"))
    assert _install(project) != 0
    assert set(project.rglob("*")) == before
    assert (collision / "owner.txt").read_bytes() == b"keep me"


def test_installed_history_route_has_an_incomplete_outcome_without_adapter(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("Git is unavailable")
    project = _project(tmp_path)
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    subprocess.run(["git", "-C", str(project), "add", "reference.ipynb"], check=True)
    subprocess.run(["git", "-C", str(project), "-c", "user.email=fixture@example.test",
                    "-c", "user.name=Fixture", "commit", "-qm", "synthetic history"], check=True)
    assert _install(project) == 0
    subprocess.run(["git", "-C", str(project), "check-ignore", "-q", "--",
                    "dev/reflections/example.md"], check=True)
    guide = (project / GUIDE).read_text(encoding="utf-8")
    assert "--adopt-module portable-security-sweeps" in guide
    assert _upgrade(project, "--adopt-module", "portable-security-sweeps") == 0
    result = subprocess.run(
        [sys.executable, "-B", str(project / "dev/tools/portable_security_sweeps.py"),
         "--target", str(project), "--json"], cwd=project,
        env={**os.environ, "PATH": ""}, capture_output=True, check=False,
    )
    assert result.returncode == 5
