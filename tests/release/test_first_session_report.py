"""Tests for honest fan-out
report + real invitation).

Guards:
- install._scaffold.cli.main
- install._scaffold.install.fan_out_skills
- install._scaffold.install.install_skills
- install._scaffold.install.load_vendor_targets
- install._scaffold.install.print_report
- install/scaffold.py
- templates/skills/_data/vendor_targets.yml

Whole-file guard reasons:
install/scaffold.py — the test imports the public scaffold facade and uses it for both installs and their fan-out report.
templates/skills/_data/vendor_targets.yml — the real vendor table selects the claude-code row whose repeat-install report the test checks.

Run from the cairn repo root:
    python -B dev/tools/test_graph.py run --files tests/release/test_first_session_report.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

sys.path.insert(0, str(repository_root(Path(__file__))))

from install.scaffold import main  # noqa: E402

CAIRN_ROOT = repository_root(Path(__file__))


def _scaffold(target: Path, extra_yaml: str = "") -> int:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: FirstSessionTest\ntest_command: pytest\n"
        "modules: []\n" + extra_yaml,
        encoding="utf-8",
    )
    return main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])






def test_calm_advisory_is_idempotent_across_a_force_rerun(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    """A re-run (still no `.claude/`) keeps printing the same calm,
    no-action line -- not a first-run-only message, and never escalates
    to "skipped"/"error" phrasing on a repeat."""
    rc1 = _scaffold(tmp_path)
    assert rc1 == 0
    capsys.readouterr()  # discard first-run output
    rc2 = _scaffold(tmp_path, extra_yaml="")
    assert rc2 == 0
    out = capsys.readouterr().out
    claude_lines = [
        ln for ln in out.splitlines()
        if "Skills fan-out" in ln and "claude-code" in ln
    ]
    assert claude_lines, "expected the claude-code row on the re-run too"
    for line in claude_lines:
        assert "skipped" not in line.lower()
        assert "error" not in line.lower()
