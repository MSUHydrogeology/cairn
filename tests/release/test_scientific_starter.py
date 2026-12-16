"""Check the scientific starter's roster, ownership and supported promotion.

Guards:
- install._scaffold.config.offers_meter
- install._scaffold.config._SKILLS_MAPPINGS
- install._scaffold.cli.main
- install._scaffold.config.expand_preset
- install._scaffold.upgrade.cmd_upgrade
- install/profiles/scientific-starter.yml
- templates/onboarding/scientific-starter.md
- dev/tools/security.py
- dev/tools/_security/sweep/__init__.py::main
- install.verify_integrity.verify

Whole-file guard reasons:
install/profiles/scientific-starter.yml — document
templates/onboarding/scientific-starter.md — document
dev/tools/security.py — program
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
    "dev/tools/_meter/core/__init__.py",
    "dev/tools/_meter/core/aggregation.py",
    "dev/tools/_meter/core/cli.py",
    "dev/tools/_meter/core/config.py",
    "dev/tools/_meter/core/delegation.py",
    "dev/tools/_meter/core/facts.py",
    "dev/tools/_meter/core/ledger.py",
    "dev/tools/_meter/core/linereader.py",
    "dev/tools/_meter/core/pricing.py",
    "dev/tools/_meter/core/report.py",
    "dev/tools/_meter/core/scan.py",
    "dev/tools/_meter/core/stages.py",
    "dev/tools/_meter/core/summary.py",
    "dev/tools/_meter/core/validation.py",
    "dev/tools/_meter/providers/__init__.py",
    "dev/tools/_meter/providers/registry.py",
    "dev/tools/_meter/providers/antigravity/__init__.py",
    "dev/tools/_meter/providers/antigravity/attribution.py",
    "dev/tools/_meter/providers/antigravity/reader.py",
    "dev/tools/_meter/providers/antigravity/settings.py",
    "dev/tools/_meter/providers/claude/__init__.py",
    "dev/tools/_meter/providers/claude/reader.py",
    "dev/tools/_meter/providers/codex/__init__.py",
    "dev/tools/_meter/providers/codex/forks.py",
    "dev/tools/_meter/providers/codex/history.py",
    "dev/tools/_meter/providers/codex/reader.py",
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
    assert "python dev/tools/security.py sweep" in guide
    assert "python dev/tools/session.py session-start" not in guide
    board = (project / "dev/PLANNING.md").read_text(encoding="utf-8")
    source = (ROOT / "templates/onboarding/scientific-starter.md").read_text(encoding="utf-8")
    seed = source.split("* [seed; id: record-reference-result]\n", 1)[1]
    task = seed.split("\n* [seed;", 1)[0].rstrip()
    assert f"* [ ]\n{task}\n" in board
    assert "<!-- cairn:board-offer id=meter -->" not in board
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
    assert guide.count("python dev/tools/session.py session-start") == 1
    assert "--adopt-module security" not in guide
    if owner_text:
        assert "Scientist owns the water budget." in guide
    assert (project / "reference.ipynb").read_bytes() == NOTEBOOK
    assert (project / "dev/tools/intent.py").is_file()
    assert verify_integrity.main(["--target", str(project)]) == 0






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
    assert "--adopt-module security" in guide
    _profile(project, "solo-greenfield")
    assert _upgrade(project, "--plan") == 0
    assert _upgrade(project, "--stage") == 0
    assert _upgrade(project, "--apply") == 0
    assert _upgrade(project, "--adopt-module", "security") == 0
    result = subprocess.run(
        [sys.executable, "-B", str(project / "dev/tools/security.py"), "sweep",
         "--target", str(project), "--json"], cwd=project,
        env={**os.environ, "PATH": ""}, capture_output=True, check=False,
    )
    assert result.returncode == 5
