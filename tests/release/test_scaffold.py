"""
Unit tests for install/scaffold.py.

Guards:
- install._scaffold.slotmerge.substitute_tokens
- install._scaffold.slotmerge.find_unfilled_tokens
- install._scaffold.slotmerge.find_unpaired_slots
- install._scaffold.slotmerge.find_block_slots
- install._scaffold.config._minimal_yaml_parse
- install._scaffold.config.load_config
- install._scaffold.config.select_optional_templates
- install._scaffold.config.KNOWN_TOKENS
- install._scaffold.config._DEFAULT_ON_MODULES
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.install.install_core
- install._scaffold.install.install_modules
- install._scaffold.install.install_optional
- install._scaffold.install.create_dev_tree
- install._scaffold.install._install_one
- install._scaffold.install._display_name
- install._scaffold.install.install_onboarding
- install._scaffold.install._substitute_module_inventory
- install._scaffold.install._render_module_inventory
- install._scaffold.config.expand_preset
- install._scaffold.config._yaml_load
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.cli.build_arg_parser
- install._scaffold.cli.main
- install._scaffold.security._assert_safe_write
- templates/core/OPERATOR.md
- templates/core/AGENTS.md
- templates/core/VENDOR.md
- templates/core/CHANGELOG.md
- templates/core/dev/README.md
- templates/modules/team-gated/code_map.py

Whole-file guard reasons:
templates/core/OPERATOR.md — the real core install renders this file and the starter install records the destination.
templates/core/AGENTS.md — the test edits the installed file, checks a normal rerun preserves it and checks force replaces that edit.
templates/core/VENDOR.md — the real core install renders this file and the starter install records the destination.
templates/core/CHANGELOG.md — the test reads the installed heading with the project name substituted.
templates/core/dev/README.md — the real core install renders this file and the starter install records the destination.
templates/modules/team-gated/code_map.py — the test installs and plans from the source template tree. The guard stays because I could not rule out the source read.

Run from the cairn repo root:
    python -B dev/tools/test_graph.py run --files tests/release/test_scaffold.py
"""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import pytest

# Allow tests to import scaffold without installing a package
import sys
from tests._repo_root import repository_root

sys.path.insert(0, str(repository_root(Path(__file__))))

from install.scaffold import (  # noqa: E402
    KNOWN_TOKENS,
    _DEFAULT_ON_MODULES,
    _minimal_yaml_parse,
    build_arg_parser,
    create_dev_tree,
    find_block_slots,
    find_unfilled_tokens,
    find_unpaired_slots,
    install_core,
    install_modules,
    install_optional,
    load_config,
    select_optional_templates,
    substitute_tokens,
)


# ---------------------------------------------------------------------------
# Token substitution
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Unfilled-token detection
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Paired-marker detection (find_unpaired_slots)
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Block-slot detection
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Minimal YAML parser
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# dev/ tree creation
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Core and module installation
# ---------------------------------------------------------------------------


class TestInstallCore:


    @pytest.mark.parametrize("name,history,regenerated", [
        ("CHANGELOG.md",
         b"# Project history\r\n\r\nLocal bytes stay as written.\r\n",
         "# Changelog — SkipTest"),
        ("RULES.md", b"# Local rules\r\nKeep these exact bytes.\r\n", None),
    ])
    def test_normal_install_preserves_existing_project_bytes(
        self, tmp_path: Path, name: str, history: bytes, regenerated: str | None,
    ) -> None:
        cairn_root = repository_root(Path(__file__))
        living = tmp_path / name
        living.write_bytes(history)
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: SkipTest\ntest_command: pytest\nmodules: []\n")
        from install.scaffold import main

        assert main(["--config", str(cfg), "--target", str(tmp_path),
                     "--cairn-root", str(cairn_root)]) == 0
        assert living.read_bytes() == history
        assert main(["--config", str(cfg), "--target", str(tmp_path),
                     "--cairn-root", str(cairn_root), "--force"]) == 0
        if regenerated is None:
            assert living.read_bytes() == history
        else:
            assert regenerated in living.read_text(encoding="utf-8")





class TestNewTeamGatedModules:
    """The two team-gated modules added by the cairn-fidelity-gaps
    sync (security-review, issue-capture). Each must be registered in
    _MODULE_MAPPINGS and installable when its gate selects it -- a
    documented module file that is never selectable would satisfy the
    docs but not the scaffold."""




class TestArchitectureReviewModule:
    """architecture-review (modflow_tools doctrine-parity fold) ships a
    *3-spec* contract -- the module doctrine, a forkable rubric frame and
    the code-map script. All must be
    registered in _MODULE_MAPPINGS and install when the gate selects it,
    so a documented-but-uninstallable module cannot slip through."""




class TestModelSelectionWired:
    """`model-selection` shipped as a team-gated module *file* but was
    never registered in _MODULE_MAPPINGS, so a profile listing it printed
    `unknown module` and skipped it -- the LHM bootstrap had to copy it in
    by hand. cairn-foldbacks item 1 / ledger #1."""




    # Declared exception (internal hook): monkeypatches bootstrap._scaffold.install.find_unpaired_slots and calls the private _install_one; a template with an unpaired slot name cannot reach t.


# ---------------------------------------------------------------------------
# Optional templates — human-team-gated CONTRIBUTING.md (foldback #10)
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Entry-page word budget
# ---------------------------------------------------------------------------

class TestEntryPages:
    """A fresh install delivers concise role entry pages."""



# ---------------------------------------------------------------------------
# Vendor wrapper — generic, neutral VENDOR.md (foldback #12)
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

class TestCLI:





    def test_omitted_selection_installs_the_scientific_starter(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """An omitted choice selects the same starter in previews and on disk."""
        cairn_root = repository_root(Path(__file__))
        if not (cairn_root / "templates").exists():
            pytest.skip("Cairn templates not available")
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: DefaultOnTest\ntest_command: pytest\n")
        from install.scaffold import main
        assert main(["--summary", "--config", str(cfg)]) == 0
        assert "Preset: scientific-starter" in capsys.readouterr().out
        assert main(["--manifest", "--config", str(cfg)]) == 0
        destinations = {
            line.split("\t", 1)[0] for line in capsys.readouterr().out.splitlines()
            if not line.startswith("#")
        }
        rc = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
            ]
        )
        assert rc == 0
        from install.scaffold import read_lockfile
        lock = read_lockfile(tmp_path)
        assert lock["profile"]["preset"] == "scientific-starter"
        assert lock["modules"] == ["content-security"]
        assert {row["dst"] for row in lock["files"]} == destinations
        assert not (tmp_path / "dev/tools/meter.py").exists()
        assert not (tmp_path / "dev/tools/test_graph.py").exists()
        assert main(["upgrade", "--target", str(tmp_path), "--cairn-root", str(cairn_root), "--stage"]) == 0
        assert main(["upgrade", "--target", str(tmp_path), "--cairn-root", str(cairn_root), "--apply"]) == 0
        assert read_lockfile(tmp_path)["profile"]["preset"] == "scientific-starter"
        assert not (tmp_path / "dev/tools/meter.py").exists()


    def test_rerun_skips_existing_files_by_default(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Re-running the scaffold against an already-installed target
        preserves the existing files (so an adopter's filled block slots
        survive a second run)."""
        cairn_root = repository_root(Path(__file__))
        if not (cairn_root / "templates").exists():
            pytest.skip("Cairn templates not available")
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: SkipTest\ntest_command: pytest\nmodules: []\n"
        )
        # First install
        from install.scaffold import main
        rc1 = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
            ]
        )
        assert rc1 == 0

        # Customize AGENTS.md to simulate a filled block slot
        agents_md = tmp_path / "AGENTS.md"
        original = agents_md.read_text()
        custom = original + "\n<!-- CUSTOMIZED CONTENT -->\n"
        agents_md.write_text(custom)

        # Second install -- should NOT clobber
        rc2 = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
            ]
        )
        assert rc2 == 0
        assert agents_md.read_text() == custom, (
            "Re-running the scaffold without --force clobbered customizations"
        )
        captured = capsys.readouterr()
        # A skip warning should appear on stderr
        assert "[skip]" in captured.err.lower() or "skip" in captured.err.lower()

    def test_force_overwrites_existing_files(
        self, tmp_path: Path
    ) -> None:
        """--force opts into overwriting existing target files."""
        cairn_root = repository_root(Path(__file__))
        if not (cairn_root / "templates").exists():
            pytest.skip("Cairn templates not available")
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: ForceTest\ntest_command: pytest\nmodules: []\n"
        )
        from install.scaffold import main
        rc1 = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
            ]
        )
        assert rc1 == 0
        agents_md = tmp_path / "AGENTS.md"
        agents_md.write_text("# Hand-edited content the user wants gone\n")

        # --force overwrites
        rc2 = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
                "--force",
            ]
        )
        assert rc2 == 0
        # Content should be the template again, not the hand-edited version
        content = agents_md.read_text()
        assert "Hand-edited content" not in content
        assert "ForceTest" in content  # token substitution happened
