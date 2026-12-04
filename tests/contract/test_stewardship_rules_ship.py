# SPDX-License-Identifier: MIT
"""Keep the small-fix rule and its capture pointer on the real install path.

Guards:
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install.install_modules
- install._scaffold.install._install_one
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config.strip_conditional_regions
- install._scaffold.slotmerge.substitute_tokens
- templates/core/AGENTS.md
- templates/modules/team-gated/issue-capture.md

Whole-file guard reasons:
templates/core/AGENTS.md — the test compares the installed copy with this whole file after selecting the lifecycle and filling the project name.
templates/modules/team-gated/issue-capture.md — the test compares the installed copy byte for byte with this whole file.
"""
from pathlib import Path
import subprocess
import sys


from install._scaffold.config import strip_conditional_regions
from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))


def test_small_fix_rule_and_capture_pointer_reach_install(tmp_path: Path) -> None:
    """The real install preserves the corresponding source guidance."""
    config = tmp_path / "profile.yml"
    config.write_text(
        "project_name: Stewardship-Test\ntest_command: pytest\n"
        "modules:\n  - issue-capture\n",
        encoding="utf-8",
    )
    target = tmp_path / "project"
    target.mkdir()
    result = subprocess.run(
        [sys.executable, str(ROOT / "install/scaffold.py"),
         "--config", str(config), "--target", str(target),
         "--cairn-root", str(ROOT), "--allow-dev"],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    source_agents = (ROOT / "templates/core/AGENTS.md").read_text(encoding="utf-8")
    installed_agents = (target / "AGENTS.md").read_bytes()
    rendered_agents = strip_conditional_regions(source_agents, {"lifecycle": "full"})
    rendered_agents = rendered_agents.replace("{{project_name}}", "Stewardship-Test").encode("utf-8")
    assert installed_agents == rendered_agents
    assert (target / "dev/modules/issue-capture.md").read_bytes() == (
        ROOT / "templates/modules/team-gated/issue-capture.md").read_bytes()
