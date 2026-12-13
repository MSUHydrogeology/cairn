"""The review and revise guidance installs cleanly and stays upgradable.

Guards:
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install._install_one
- install/profiles/collaborative-team.yml
- install/profiles/high-rigor-legacy.yml
- install/profiles/solo-greenfield.yml
- templates/core/dev/agent_collaboration.md
- dev/agent_collaboration.md

Whole-file guard reasons:
install/profiles/collaborative-team.yml — the test installs from this whole profile and expects exit 0.
install/profiles/high-rigor-legacy.yml — the test installs from this whole profile and expects exit 0.
install/profiles/solo-greenfield.yml — the test installs from this whole profile and expects exit 0.
templates/core/dev/agent_collaboration.md — the test locates the review sweep by heading anywhere in this file, checks it holds no `cairn:` marker and compares the installed copy's section with it.
dev/agent_collaboration.md — the test locates the review sweep by heading in this copy of the loop and checks it holds no `cairn:` slot marker.

Checked on the real files and on a real install of every shipped profile.

What this file no longer does, since 2026-11-10: it does not pin the wording
of the sweep, the plan and proposal templates or `AGENTS.md`. Wording is
reviewed by readers; a test that fails on a reword is a development aid, not a
promise.

Run from the Cairn repo root:
    python -m pytest bootstrap/tests/test_review_sweep_ships.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
SCAFFOLD = CAIRN_ROOT / "install" / "scaffold.py"
PROFILES = sorted((CAIRN_ROOT / "install" / "profiles").glob("*.yml"))

#: The two source copies of the review-loop document.
SHIPPED_LOOP = "templates/core/dev/agent_collaboration.md"
OWN_LOOP = "dev/agent_collaboration.md"
_LOOP_IDS = {SHIPPED_LOOP: "shipped-loop", OWN_LOOP: "own-loop"}


def _sweep(text: str) -> str:
    """The raw text of the sweep: its heading to the next `## ` heading."""
    start = re.search(r"^## The review sweep$", text, re.M)
    assert start, "no '## The review sweep' heading"
    end = re.search(r"^## ", text[start.end():], re.M)
    stop = start.end() + end.start() if end else len(text)
    return text[start.start():stop]


@pytest.mark.parametrize("rel", sorted(_LOOP_IDS), ids=_LOOP_IDS.get)
def test_the_sweep_is_body_text_not_a_slot(rel: str) -> None:
    """A slot is frozen at its first fill, so the roster would stop updating."""
    text = (CAIRN_ROOT / rel).read_text(encoding="utf-8")
    assert "cairn:" not in _sweep(text)


@pytest.fixture(scope="session")
def installs(tmp_path_factory) -> dict[str, Path]:
    """Install each shipped profile once; return profile stem -> target tree.

    The profiles are globbed, so one added later is installed and checked
    without editing this file; the three that ship today must be among them,
    or a broken glob would pass by checking nothing.
    """
    assert {"solo-greenfield", "collaborative-team",
            "high-rigor-legacy"} <= {p.stem for p in PROFILES}
    out: dict[str, Path] = {}
    for profile in PROFILES:
        target = tmp_path_factory.mktemp(f"install-{profile.stem}")
        result = subprocess.run(
            [sys.executable, str(SCAFFOLD), "--config", str(profile),
             "--target", str(target)],
            capture_output=True, text=True, check=False,
            stdin=subprocess.DEVNULL,
        )
        assert result.returncode == 0, (
            f"installing {profile.name} exited {result.returncode}:\n"
            f"{result.stderr}")
        out[profile.stem] = target
    return out


@pytest.mark.parametrize("profile", PROFILES, ids=lambda p: p.stem)
def test_every_install_carries_the_sweep_as_shipped(
        installs: dict[str, Path], profile: Path) -> None:
    installed = installs[profile.stem] / "dev" / "agent_collaboration.md"
    text = installed.read_text(encoding="utf-8")
    if profile.stem == "scientific-starter":
        assert "## The review sweep" not in text
        return
    source = (CAIRN_ROOT / SHIPPED_LOOP).read_text(encoding="utf-8")
    assert _sweep(text) == _sweep(source)
