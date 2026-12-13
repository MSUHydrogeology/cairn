"""A roster edited after install needs an explicit finalize for the integrity check.

This test runs the public scaffold and upgrade entry points on a scratch install.

Guards:
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._cmd_finalize_lockfile
- install._scaffold.upgrade._commit_lock_and_caches
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install._install_one
- install/verify_integrity.py
- templates/core/dev/agent_collaboration.md

Whole-file guard reasons:
install/verify_integrity.py — the test asserts the integrity check's exit codes over whole trees, which every check in the file decides.
templates/core/dev/agent_collaboration.md — the test edits a default roster paragraph that the installed copy of this file must still contain.
"""

from __future__ import annotations

from pathlib import Path

from install import scaffold as s  # noqa: E402
from install.verify_integrity import verify  # noqa: E402

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
ROLES = "dev/agent_collaboration.md"


def _install(target: Path, preset: str = "solo-greenfield") -> None:
    target.mkdir(parents=True)
    profile = target / "profile.yml"
    profile.write_text(
        "project_name: AgreementRetirementTest\n"
        "test_command: pytest\n"
        "python_package: agreement_test\n"
        f"preset: {preset}\n",
        encoding="utf-8",
    )
    assert s.main([
        "--config", str(profile), "--target", str(target),
        "--cairn-root", str(ROOT), "--allow-dev",
    ]) == 0


def test_moved_roster_needs_explicit_integrity_finalization(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _install(target)
    roles = target / ROLES
    text = roles.read_text(encoding="utf-8")
    default = (
        "(The bootstrap records the team here: the maintainer; the human\n"
        "contributors and their roles; the agents and their types.\n"
        "Refreshed when the team changes.)"
    )
    assert default in text
    roles.write_text(
        text.replace(default, "* Claude Opus -- author\n* Codex GPT -- reviewer"),
        encoding="utf-8",
    )
    assert verify(target) == 1
    assert s.main(["upgrade", "--target", str(target), "--finalize", ROLES,
                   "--cairn-root", str(ROOT)]) == 0
    assert verify(target) == 0
