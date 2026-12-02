"""
Tests for the install-time onboarding scaffold integration.

Covers:

* `_extract_seed_tasks` parses seed list-items from preset
  onboarding files and ignores non-task prose.
* The scaffold turns selected seed tasks into plain checkboxes in a fresh
  board's `onboarding-tasks` slot, without persistent preset metadata.
* A profile without `preset:` (explicit-modules path) seeds only module tasks.
* `--dry-run` reports the planned onboarding install without
  writing.

Guards:
- install._scaffold.install._rendered_onboarding_overlay
- install._scaffold.config.strip_conditional_regions
- install._scaffold.cli.main
- install._scaffold.install.install_onboarding
- install._scaffold.install._module_task_blocks
- install._scaffold.install._render_module_task_overlay
- install._scaffold.install._install_one
- install._scaffold.install.install_core
- install._scaffold.install.install_modules
- install._scaffold.config.load_config
- install._scaffold.config._MODULE_DISCOVERY
- install._scaffold.layout_catalog.ONBOARDING_GUIDES
- install._scaffold.install._render_onboarding_slot
- install._scaffold.install._substitute_slot
- install._scaffold.install._extract_seed_tasks
- install._scaffold.install._ONBOARDING_PRESETS
- install._scaffold.config._PRESETS
- install._scaffold.config.expand_preset
- install._scaffold.config.resolve_axes
- templates/core/dev/PLANNING.md
- templates/onboarding/agent-team-onboarding.md
- templates/onboarding/dev-tour.md
- templates/onboarding/solo-greenfield.md
- templates/onboarding/collaborative-team.md
- templates/onboarding/high-rigor-legacy.md
- templates/modules/default-on/documentation-plan.md

Whole-file guard reasons:
templates/core/dev/PLANNING.md — the shipped board supplies the slots into which seeds are inserted.
templates/onboarding/agent-team-onboarding.md — the adopter install keeps this separate document with resolved references.
templates/onboarding/dev-tour.md — the adopter install keeps the tour with resolved references.
templates/onboarding/solo-greenfield.md — the preset document supplies source onboarding text and slots.
templates/onboarding/collaborative-team.md — the preset document supplies source onboarding text and slots.
templates/onboarding/high-rigor-legacy.md — the preset document supplies source onboarding text and slots.
templates/modules/default-on/documentation-plan.md — the test reads the installed copy for its '## Style guide' heading, to show the guide was delivered.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_onboarding_slot_substitution.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from install.scaffold import (  # noqa: E402
    _ONBOARDING_PRESETS,
    _extract_seed_tasks,
    _render_onboarding_slot,
    _substitute_slot,
    main,
)

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
ONBOARDING_TEMPLATES = TEMPLATES_ROOT / "onboarding"

# The three preset onboarding files the scaffold ships.  They start
# as placeholders and are filled with real content later.  Either way
# the seed/deferred distinction holds.
PRESETS = ("solo-greenfield", "collaborative-team", "high-rigor-legacy")


pytestmark = pytest.mark.skipif(
    not ONBOARDING_TEMPLATES.exists(),
    reason="Cairn onboarding templates not available",
)


def _scaffold(target: Path, preset: str | None, *, without_documentation: bool = False) -> int:
    """Scaffold into *target* via the real CLI.

    *preset* None -> no `preset:` key (explicit-modules path);
    a string -> `preset: <name>`.
    """
    cfg = target / "profile.yml"
    body = "project_name: OnboardingTest\ntest_command: pytest\n"
    if preset is None:
        body += "modules:\n  - reflections\n"  # explicit-modules path
    else:
        body += f"preset: {preset}\n"
    if without_documentation:
        body += "modules_remove:\n  - documentation-plan\n"
    cfg.write_text(body)
    return main(
        ["--config", str(cfg), "--target", str(target),
         "--cairn-root", str(CAIRN_ROOT)]
    )


# ---------------------------------------------------------------------------
# Registration: the three named presets are first-class
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Seed-task extraction unit tests
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Slot-substitution unit tests
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Scaffold integration: each preset substitutes correctly
# ---------------------------------------------------------------------------


class TestInstallPath:
    @pytest.mark.parametrize("preset", PRESETS)
    def test_preset_install_inlines_seeds_only(
        self, tmp_path: Path, preset: str,
    ) -> None:
        """Scaffold with each preset yields a PLANNING slot containing
        plain checkbox tasks, without persistent preset metadata."""
        assert _scaffold(tmp_path, preset) == 0

        planning = (tmp_path / "dev" / "PLANNING.md").read_text(
            encoding="utf-8"
        )
        # The slot delimiters are present.
        assert "<!-- cairn:slot onboarding-tasks -->" in planning
        assert "<!-- cairn:end onboarding-tasks -->" in planning
        a = planning.index("<!-- cairn:slot onboarding-tasks -->")
        b = planning.index("<!-- cairn:end onboarding-tasks -->", a)
        slot_body = planning[a:b]
        assert "* [ ]" in slot_body
        assert "[seed;" not in slot_body
        assert "<!-- preset:" not in slot_body

    @pytest.mark.parametrize("preset", PRESETS)
    @pytest.mark.parametrize("without_documentation", [False, True])
    def test_style_task_delivered_with_or_without_module(
        self, tmp_path: Path, preset: str, without_documentation: bool,
    ) -> None:
        """The task survives opt-out; an available board-relative guide resolves."""
        assert _scaffold(tmp_path, preset, without_documentation=without_documentation) == 0
        board = (tmp_path / "dev/PLANNING.md").read_text(encoding="utf-8")
        tasks = board.split("* [ ]")
        reference = "modules/documentation-plan.md"
        matches = [task for task in tasks if reference in task]
        assert len(matches) == 1
        task = matches[0].split("\n\n", 1)[0]
        # This is a conditional code path, not a hyperlink to an absent file.
        assert f"]({reference}" not in task
        installed = tmp_path / "dev" / reference
        if without_documentation:
            assert not installed.exists()
        else:
            assert installed.is_file()
            assert "## Style guide" in installed.read_text(encoding="utf-8")

    @pytest.mark.parametrize("preset", PRESETS)
    def test_slot_seed_count_matches_source(
        self, tmp_path: Path, preset: str,
    ) -> None:
        """Every selected source seed becomes one plain checkbox task.
        """
        assert _scaffold(tmp_path, preset) == 0

        planning = (tmp_path / "dev" / "PLANNING.md").read_text(
            encoding="utf-8"
        )
        source = (ONBOARDING_TEMPLATES / f"{preset}.md").read_text(
            encoding="utf-8"
        )

        slot_start = planning.index("<!-- cairn:slot onboarding-tasks -->")
        slot_end = planning.index(
            "<!-- cairn:end onboarding-tasks -->", slot_start,
        )
        slot_body = planning[slot_start:slot_end]

        checkbox_lines = [line for line in slot_body.splitlines()
                          if line.startswith("* [ ]")]
        module_lines = [line for line in checkbox_lines
                        if line.startswith("* [ ] **")]
        slot_seeds = len(checkbox_lines) - len(module_lines)
        src_seeds = source.count("* [seed;")
        assert slot_seeds == src_seeds > 0, (
            f"task-count mismatch for {preset}: slot has {slot_seeds}, "
            f"source has {src_seeds}"
        )


class TestOnboardingDocDelivery:
    """Write E (fold-back onboarding-doc-delivery): a preset install
    ships the two shared reference docs from ``cairn/docs/`` into the
    adopter's ``dev/modules/onboarding/`` so the presets' "walk this
    doc" refs resolve on first run instead of pointing at never-shipped
    ``docs/`` paths."""

    DOC_NAMES = ("agent-team-onboarding.md", "dev-tour.md")

    @pytest.mark.parametrize("preset", PRESETS)
    def test_preset_install_ships_both_docs(
        self, tmp_path: Path, preset: str,
    ) -> None:
        assert _scaffold(tmp_path, preset) == 0
        onboarding = tmp_path / "dev" / "modules" / "onboarding"
        for name in self.DOC_NAMES:
            installed = onboarding / name
            source = CAIRN_ROOT / "templates" / "onboarding" / name
            assert installed.is_file(), (
                f"onboarding doc {name} not shipped for preset={preset}"
            )
            assert (
                installed.read_text(encoding="utf-8")
                == source.read_text(encoding="utf-8")
            ), f"shipped {name} differs from cairn/docs source"

    @pytest.mark.parametrize("preset", PRESETS)
    def test_preset_walk_refs_resolve_post_ship(
        self, tmp_path: Path, preset: str,
    ) -> None:
        """Every ``dev/modules/onboarding/<doc>`` ref the installed
        task list (the PLANNING slot) names points at a file that now
        exists -- the delivery's whole point (no dead "walk this doc"
        links)."""
        assert _scaffold(tmp_path, preset) == 0
        planning = (tmp_path / "dev" / "PLANNING.md").read_text(encoding="utf-8")
        a = planning.index("<!-- cairn:slot onboarding-tasks -->")
        preset_src = planning[a: planning.index(
            "<!-- cairn:end onboarding-tasks -->", a)]
        for name in self.DOC_NAMES:
            ref = f"dev/modules/onboarding/{name}"
            if ref in preset_src:
                assert (tmp_path / ref).is_file(), (
                    f"preset {preset} references {ref} but it was not "
                    f"shipped"
                )

    def test_no_preset_ships_no_docs(self, tmp_path: Path) -> None:
        """Explicit-modules path (no preset) ships neither doc -- Write E
        is gated behind a named-preset selection."""
        assert _scaffold(tmp_path, None) == 0
        onboarding = tmp_path / "dev" / "modules" / "onboarding"
        for name in self.DOC_NAMES:
            assert not (onboarding / name).exists(), (
                f"onboarding doc {name} shipped under explicit-modules path"
            )


class TestNoPresetPath:
    def test_explicit_modules_install_adds_tasks_without_preset_seeds(
        self, tmp_path: Path,
    ) -> None:
        """A profile that uses `modules:` without `preset:` is the
        explicit-modules path. It gets plain module tasks, without preset metadata
        or preset-only seed content."""
        assert _scaffold(tmp_path, None) == 0

        planning = (tmp_path / "dev" / "PLANNING.md").read_text(
            encoding="utf-8"
        )
        # Slot still present (the template ships with it).
        assert "<!-- cairn:slot onboarding-tasks -->" in planning
        # No preset metadata comment was written INTO THE SLOT BODY.
        # (The template's intro prose mentions the `<!-- preset: -->`
        # syntax as documentation; the assertion narrows to the slot
        # body between the cairn:slot / cairn:end markers.)
        slot_start = planning.index("<!-- cairn:slot onboarding-tasks -->")
        slot_end = planning.index(
            "<!-- cairn:end onboarding-tasks -->", slot_start,
        )
        slot_body = planning[
            slot_start + len("<!-- cairn:slot onboarding-tasks -->")
            : slot_end
        ]
        assert "<!-- preset:" not in slot_body, (
            f"preset metadata leaked into slot under explicit-modules "
            f"path; slot body:\n{slot_body}"
        )
        assert "* [ ] **reflections**" in slot_body
        assert "module-task" not in slot_body
        # No preset source file installed.
        onboarding_dir = tmp_path / "dev" / "modules" / "onboarding"
        assert onboarding_dir.is_dir()
        # The core install ships the folder's own README.md for every
        # install; only a preset source document would be a leak.
        installed = [
            path for path in onboarding_dir.glob("*.md")
            if path.name != "README.md"
        ]
        assert installed == [], (
            f"unexpected onboarding files installed: {installed}"
        )


# ---------------------------------------------------------------------------
# Dry-run mode: shows the plan, writes nothing
# ---------------------------------------------------------------------------


class TestDryRun:
    def test_dry_run_does_not_write_planning(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        """`--dry-run` with a preset prints the planned onboarding
        install line without creating any files in the target."""
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: DryRunTest\n"
            "test_command: pytest\n"
            "preset: solo-greenfield\n",
            encoding="utf-8",
        )
        # Scaffold requires the target dir to exist; create it but
        # confirm no scaffold-side files land inside.
        target = tmp_path / "would-install-here"
        target.mkdir()
        rc = main([
            "--config", str(cfg), "--target", str(target),
            "--cairn-root", str(CAIRN_ROOT),
            "--dry-run",
        ])
        assert rc == 0
        # Target untouched by the scaffold (no dev/ etc.).
        assert not (target / "dev").exists()
        # The onboarding-plan line was printed.
        out = capsys.readouterr().out
        assert "Onboarding:" in out
        assert "templates/onboarding/solo-greenfield.md" in out
