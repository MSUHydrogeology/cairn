"""Onboarding-integration tests for the lifecycle skills (Chunk 8 of the
executing plan `2026-06-01-claude-cairn-vendor-neutral-skills`).

Decision 7: the scaffolder reports the installed skill count, and a single
**passive** ``onboarding-tasks`` pointer ("try `session-start`") is seeded into
``dev/PLANNING.md`` at install -- a low-key day-one task, not an active-surfacing
row.

Guards:
- install._scaffold.install._substitute_slot
- install._scaffold.install._render_onboarding_slot
- install._scaffold.install._extract_seed_tasks
- install._scaffold.install._rendered_onboarding_overlay
- install._scaffold.cli.main
- install._scaffold.install.install_skills
- install._scaffold.install.install_onboarding
- install._scaffold.config._SKILLS_MAPPINGS
- templates/onboarding/solo-greenfield.md
- templates/onboarding/collaborative-team.md
- templates/onboarding/high-rigor-legacy.md
- templates/core/dev/PLANNING.md

Whole-file guard reasons:
templates/onboarding/solo-greenfield.md — the test counts the session-start pointer that this preset's whole seed list contributes.
templates/onboarding/collaborative-team.md — the test counts the session-start pointer that this preset's whole seed list contributes.
templates/onboarding/high-rigor-legacy.md — the test counts the session-start pointer that this preset's whole seed list contributes.
templates/core/dev/PLANNING.md — the test counts `/session-start` in the installed copy of this file, so a second mention here changes the count.

Checks:
- A fresh install of any preset reports the installed lifecycle skill count.
- A fresh install seeds one session-start task into the day-one list, naming
  the session-start command once, and it is a passive entry, not an
  active-surfacing row.

Run from the cairn repo root:
    python -m pytest tests/test_skills_onboarding.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import main  # noqa: E402

TEMPLATES_ROOT = CAIRN_ROOT / "templates"

pytestmark = pytest.mark.skipif(
    not (TEMPLATES_ROOT / "skills").exists(),
    reason="templates/skills not available",
)


def _scaffold(target: Path, preset: str) -> int:
    cfg = target / "profile.yml"
    cfg.write_text(
        f"project_name: OnbTest\ntest_command: pytest\npreset: {preset}\n",
        encoding="utf-8",
    )
    return main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])


@pytest.mark.parametrize(
    "preset", ["solo-greenfield", "collaborative-team", "high-rigor-legacy"]
)
def test_passive_session_start_pointer_seeded_once(tmp_path, preset, capsys):
    target = tmp_path.resolve()
    assert _scaffold(target, preset) == 0

    # The scaffold reports the installed skill count (Decision 7).
    out = capsys.readouterr().out
    assert "lifecycle skill" in out

    # The source seed ID is internal; the installed task must remain usable.
    planning = (target / "dev" / "PLANNING.md").read_text(encoding="utf-8")
    assert planning.count("/session-start") == 1
    assert planning.count("python dev/tools/session.py session-start") == 1
