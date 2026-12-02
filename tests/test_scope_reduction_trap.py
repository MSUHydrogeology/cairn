# SPDX-License-Identifier: MIT
"""Keep both-profile installation of the shipped plan template intact.

Guards:
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install._install_one
- install/profiles/solo-greenfield.yml
- install/profiles/high-rigor-legacy.yml
- templates/core/dev/plans/_template.md

Whole-file guard reasons:
install/profiles/solo-greenfield.yml — the test installs from this whole profile and expects exit 0.
install/profiles/high-rigor-legacy.yml — the test installs from this whole profile and expects exit 0.
templates/core/dev/plans/_template.md — the test compares every byte of the installed copy with this file.
"""
import subprocess
import sys
from pathlib import Path

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))


def test_scope_reduction_plan_template_installs_from_source(tmp_path: Path) -> None:
    """Both profiles install the shipped plan template without drift."""
    profiles = ("solo-greenfield.yml", "high-rigor-legacy.yml")
    source = (CAIRN_ROOT / "templates/core/dev/plans/_template.md").read_bytes()
    for profile_name in profiles:
        target = tmp_path / profile_name.removesuffix(".yml")
        target.mkdir()
        result = subprocess.run(
            [
                sys.executable,
                str(CAIRN_ROOT / "install/scaffold.py"),
                "--config", str(CAIRN_ROOT / "install/profiles" / profile_name),
                "--target", str(target),
                "--cairn-root", str(CAIRN_ROOT),
                "--non-interactive", "--allow-dev",
            ],
            cwd=CAIRN_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        installed = (target / "dev/plans/_template.md").read_bytes()
        assert installed == source, (
            f"{profile_name} installed a plan template that differs from its source"
        )
