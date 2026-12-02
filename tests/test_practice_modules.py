"""
Tests for the practice-discipline modules.

* Install-path: each new module installs to the modules tree on selection
  and respects skip-if-exists.
* Classification -- the two modules are team-gated and NOT default-on
  (an omit-`modules:` install does not pull them in).

Guards:
- install._scaffold.cli.main
- install._scaffold.install.install_modules
- install._scaffold.install._install_one
- install._scaffold.config._DEFAULT_ON_MODULES
- install._scaffold.config._MODULE_MAPPINGS
- templates/modules/team-gated/doc-drift-prevention.md
- templates/modules/team-gated/examples-gallery.md

Whole-file guard reasons:
templates/modules/team-gated/doc-drift-prevention.md — the test reads one string, `further-reading.md`, from the installed copy; it reads nothing else in the file.
templates/modules/team-gated/examples-gallery.md — the test reads one string, `further-reading.md`, from the installed copy and appends to that copy to check a reinstall keeps it; it reads nothing else in the file.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import (  # noqa: E402
    _DEFAULT_ON_MODULES,
    _MODULE_MAPPINGS,
    install_modules,
    main,
)

_PRACTICE_MODULES = (
    "doc-drift-prevention",
    "examples-gallery",
)

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------

class TestClassification:


    def test_omit_modules_does_not_install_practice(
        self, tmp_path: Path
    ) -> None:
        """An omit-`modules:` install pulls in the default-on set only --
        none of the practice modules."""
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: T\ntest_command: pytest\n")
        rc = main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
        assert rc == 0
        for module in _PRACTICE_MODULES:
            assert not (tmp_path / "dev" / "modules" / f"{module}.md").exists()


# ---------------------------------------------------------------------------
# Install-path
# ---------------------------------------------------------------------------

class TestInstallPath:
    def test_modules_install_on_selection(self, tmp_path: Path) -> None:
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: T\ntest_command: pytest\nmodules:\n"
            + "".join(f"  - {m}\n" for m in _PRACTICE_MODULES)
        )
        rc = main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
        assert rc == 0
        for module in _PRACTICE_MODULES:
            installed = tmp_path / "dev" / "modules" / f"{module}.md"
            assert installed.is_file(), f"{module} not installed"
            # Cross-links to the signpost layer survive the install.
            content = installed.read_text()
            assert "further-reading.md" in content

    def test_scaffold_dry_run_reports_selected_module_without_writing_its_tool(
        self, tmp_path: Path
    ) -> None:
        cfg = tmp_path / "profile.yml"
        target = tmp_path / "target"
        target.mkdir()
        cfg.write_text(
            "project_name: T\ntest_command: pytest\nmodules:\n"
            "  - doc-drift-prevention\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            [
                sys.executable, str(CAIRN_ROOT / "install" / "scaffold.py"),
                "--config", str(cfg), "--target", str(target),
                "--cairn-root", str(CAIRN_ROOT), "--dry-run", "--allow-dev",
            ],
            cwd=CAIRN_ROOT, capture_output=True, text=True, check=False,
        )
        assert result.returncode == 0, result.stderr
        assert "[dry-run] Modules:" in result.stdout
        assert "doc-drift-prevention" in result.stdout
        assert not (target / "dev" / "tools" / "link_check.py").exists()

    def test_skip_if_exists(self, tmp_path: Path) -> None:
        (tmp_path / "dev" / "modules").mkdir(parents=True)
        install_modules(TEMPLATES_ROOT, tmp_path, {}, ["examples-gallery"])
        target = tmp_path / "dev" / "modules" / "examples-gallery.md"
        edited = target.read_text() + "\n<!-- adopter note -->\n"
        target.write_text(edited)
        install_modules(TEMPLATES_ROOT, tmp_path, {}, ["examples-gallery"])
        assert target.read_text() == edited, "re-install clobbered an edit"
