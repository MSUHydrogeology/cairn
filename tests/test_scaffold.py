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
- templates/core/OPERATOR.md
- templates/core/AGENTS.md
- templates/core/RULES.md
- templates/core/VENDOR.md
- templates/core/CHANGELOG.md
- templates/core/dev/README.md
- templates/modules/team-gated/code_map.py

Whole-file guard reasons:
templates/core/OPERATOR.md — the test compares every byte of the installed copy with this file.
templates/core/AGENTS.md — the test checks the installed copy's slots and a customized block across the whole file.
templates/core/RULES.md — the test checks the installed starter's word budget and that a rerun keeps the project's bytes.
templates/core/VENDOR.md — the test checks the wrapper installs by default as a whole file.
templates/core/CHANGELOG.md — the test reads the installed heading with the project name substituted.
templates/core/dev/README.md — the test reads the installed copy for the substituted project name.
templates/modules/team-gated/code_map.py — the test compares the installed copy byte for byte with this file.

Run from the cairn repo root:
    python -m pytest tests/test_scaffold.py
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

class TestSubstituteTokens:
    def test_substitutes_known_token(self) -> None:
        text = "Hello {{project_name}}!"
        result = substitute_tokens(text, {"project_name": "Cairn"})
        assert result == "Hello Cairn!"

    def test_substitutes_multiple_tokens(self) -> None:
        text = "{{project_name}} uses {{test_command}} for testing."
        result = substitute_tokens(
            text, {"project_name": "Cairn", "test_command": "pytest"}
        )
        assert result == "Cairn uses pytest for testing."

    def test_leaves_unknown_token_intact(self) -> None:
        text = "See {{unknown_token}} for details."
        result = substitute_tokens(text, {"project_name": "Cairn"})
        assert result == "See {{unknown_token}} for details."

    def test_leaves_token_intact_when_not_in_dict(self) -> None:
        text = "{{test_command}}"
        result = substitute_tokens(text, {})
        assert result == "{{test_command}}"

    def test_empty_text(self) -> None:
        assert substitute_tokens("", {"project_name": "X"}) == ""

    def test_repeated_token(self) -> None:
        text = "{{project_name}} and {{project_name}} again."
        result = substitute_tokens(text, {"project_name": "Cairn"})
        assert result == "Cairn and Cairn again."


# ---------------------------------------------------------------------------
# Unfilled-token detection
# ---------------------------------------------------------------------------

class TestFindUnfilledTokens:
    def test_finds_remaining_tokens(self) -> None:
        text = "Hello Cairn! See {{test_command}}."
        assert find_unfilled_tokens(text) == ["test_command"]

    def test_empty_when_all_substituted(self) -> None:
        text = "Hello World!"
        assert find_unfilled_tokens(text) == []

    def test_multiple_tokens(self) -> None:
        text = "{{a}} and {{b}}"
        assert find_unfilled_tokens(text) == ["a", "b"]

    def test_excludes_doc_author_placeholders(self) -> None:
        """{{Maintainer}}, {{author}}, {{reviewer}}, {{assessor}} are
        document-author placeholders the scaffold deliberately leaves
        unfilled at install -- they should not appear in the warning."""
        text = (
            "## Review -- {{reviewer}} -- 2026-05-20\n"
            "## Response -- {{author}} -- 2026-05-20\n"
            "## Decision -- {{Maintainer}} -- 2026-05-20\n"
            "Profile by {{assessor}}\n"
            "But {{claim_check_command}} is genuinely unfilled.\n"
        )
        assert find_unfilled_tokens(text) == ["claim_check_command"]

# ---------------------------------------------------------------------------
# Paired-marker detection (find_unpaired_slots)
# ---------------------------------------------------------------------------

class TestFindUnpairedSlots:
    def test_paired_slot_returns_empty(self) -> None:
        text = (
            "<!-- cairn:slot project-overview -->\n"
            "content\n"
            "<!-- cairn:end project-overview -->"
        )
        assert find_unpaired_slots(text) == []

    def test_missing_close_marker_flagged(self) -> None:
        text = "<!-- cairn:slot orphan -->\ncontent (no close)"
        assert find_unpaired_slots(text) == ["orphan"]

    def test_missing_open_marker_flagged(self) -> None:
        text = "content\n<!-- cairn:end stray -->"
        assert find_unpaired_slots(text) == ["stray"]

    def test_multiple_paired_slots(self) -> None:
        text = (
            "<!-- cairn:slot foo -->\n<!-- cairn:end foo -->\n"
            "<!-- cairn:slot bar -->\n<!-- cairn:end bar -->\n"
        )
        assert find_unpaired_slots(text) == []


# ---------------------------------------------------------------------------
# Block-slot detection
# ---------------------------------------------------------------------------

class TestFindBlockSlots:
    def test_finds_slot_name(self) -> None:
        text = "<!-- cairn:slot project-overview -->\nsome content\n<!-- cairn:end project-overview -->"
        assert find_block_slots(text) == ["project-overview"]

    def test_finds_multiple_slots(self) -> None:
        text = (
            "<!-- cairn:slot foo -->\n"
            "<!-- cairn:slot bar -->\n"
        )
        assert find_block_slots(text) == ["foo", "bar"]

    def test_case_insensitive(self) -> None:
        text = "<!-- CAIRN:SLOT my-slot -->"
        assert find_block_slots(text) == ["my-slot"]

    def test_no_slots(self) -> None:
        text = "No slots here."
        assert find_block_slots(text) == []


# ---------------------------------------------------------------------------
# Minimal YAML parser
# ---------------------------------------------------------------------------

class TestMinimalYamlParse:
    def test_simple_key_value(self) -> None:
        text = "project_name: MyProject\ntest_command: pytest\n"
        result = _minimal_yaml_parse(text)
        assert result["project_name"] == "MyProject"
        assert result["test_command"] == "pytest"

    def test_list_value(self) -> None:
        text = textwrap.dedent("""\
            modules:
              - lifecycle-metrics
              - reflections
        """)
        result = _minimal_yaml_parse(text)
        assert result["modules"] == ["lifecycle-metrics", "reflections"]

    def test_unindented_list_value(self) -> None:
        """Unindented list items under a key (PyYAML accepts this; the
        minimal parser must honor the same shape so no-PyYAML
        environments do not silently drop the modules list)."""
        text = textwrap.dedent("""\
            modules:
            - lifecycle-metrics
            - reflections
            - claim-check
        """)
        result = _minimal_yaml_parse(text)
        assert result["modules"] == [
            "lifecycle-metrics",
            "reflections",
            "claim-check",
        ]

    def test_mixed_indent_list_is_refused(self) -> None:
        """Mixed indented and unindented items under one key is not valid
        YAML -- PyYAML raises ``ParserError`` on it -- so the recognizer
        **refuses** it.  This test used to
        assert the opposite, endorsing the best-effort posture that change
        reverses."""
        text = textwrap.dedent("""\
            modules:
              - lifecycle-metrics
            - reflections
        """)
        with pytest.raises(ValueError, match="indentation"):
            _minimal_yaml_parse(text)

    def test_skips_comments(self) -> None:
        text = "# comment\nproject_name: MyProject\n"
        result = _minimal_yaml_parse(text)
        assert "project_name" in result

    def test_inline_comment_in_list_item(self) -> None:
        text = textwrap.dedent("""\
            modules:
              - lifecycle-metrics  # always on
        """)
        result = _minimal_yaml_parse(text)
        assert result["modules"] == ["lifecycle-metrics"]

    def test_quoted_value(self) -> None:
        text = 'project_name: "My Project"\n'
        result = _minimal_yaml_parse(text)
        assert result["project_name"] == "My Project"


# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------

class TestLoadConfig:
    def test_loads_valid_config(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "profile.yml"
        cfg_file.write_text("project_name: Test\nmodules:\n  - reflections\n")
        cfg = load_config(cfg_file)
        assert cfg["project_name"] == "Test"
        assert cfg["modules"] == ["reflections"]

    def test_raises_on_invalid_yaml(self, tmp_path: Path) -> None:
        """A bare list is not a mapping, so the profile is refused with a line
        number.

        This node previously asserted **nothing** -- a `write_text` followed by
        three comment lines ending "We tolerate the minimal parser's inaccuracy
        here."  It could not fail; at HEAD the reader turned this input into a
        mapping-shaped `{}` and installed a default tree at exit 0."""
        cfg_file = tmp_path / "bad.yml"
        cfg_file.write_text("- item1\n- item2\n")
        with pytest.raises(ValueError) as exc:
            load_config(cfg_file)
        message = str(exc.value)
        assert message.startswith(f"{cfg_file}:1:"), message
        assert "list item" in message, message


# ---------------------------------------------------------------------------
# dev/ tree creation
# ---------------------------------------------------------------------------

class TestCreateDevTree:
    def test_creates_expected_directories(self, tmp_path: Path) -> None:
        created = create_dev_tree(tmp_path)
        for rel in (
            "dev",
            "dev/proposals",
            "dev/proposals/archive",
            "dev/plans",
            "dev/plans/archive",
            "dev/modules",
        ):
            assert (tmp_path / rel).is_dir(), f"Missing dir: {rel}"

    def test_returns_only_newly_created(self, tmp_path: Path) -> None:
        # Pre-create dev/
        (tmp_path / "dev").mkdir()
        created = create_dev_tree(tmp_path)
        # dev/ already existed; should not be in the created list
        created_names = [p.name for p in created]
        # "dev" was already present; only sub-dirs newly created
        assert "dev" not in created_names or len(created) < 6  # at least one was new

    def test_dry_run_creates_nothing(self, tmp_path: Path) -> None:
        created = create_dev_tree(tmp_path, dry_run=True)
        assert not (tmp_path / "dev").exists()
        assert len(created) > 0  # still reports what *would* be created


# ---------------------------------------------------------------------------
# Core and module installation
# ---------------------------------------------------------------------------


class TestInstallCore:
    def test_installs_agents_md(self, tmp_path: Path) -> None:
        """install_core delivers both role entry files and the project rule starter."""
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        tokens = {"project_name": "TestProject", "test_command": "pytest"}
        create_dev_tree(tmp_path)
        before_preview = set(tmp_path.rglob("*"))
        preview = install_core(templates_root, tmp_path, tokens, dry_run=True)
        assert set(tmp_path.rglob("*")) == before_preview
        assert preview and all(result[3] == "dry-run" for result in preview)
        results = install_core(templates_root, tmp_path, tokens)
        installed_files = [r[0].name for r in results]
        assert "AGENTS.md" in installed_files
        agents_md = tmp_path / "AGENTS.md"
        assert agents_md.exists()
        assert (tmp_path / "RULES.md").is_file()
        operator = tmp_path / "OPERATOR.md"
        assert operator.read_bytes() == (templates_root / "core/OPERATOR.md").read_bytes()
        content = agents_md.read_text()
        assert "TestProject" in content
        assert "{{project_name}}" not in content


    def test_normal_install_preserves_existing_changelog_bytes(self, tmp_path: Path) -> None:
        cairn_root = repository_root(Path(__file__))
        history = b"# Project history\r\n\r\nLocal bytes stay as written.\r\n"
        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_bytes(history)
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: SkipTest\ntest_command: pytest\nmodules: []\n")
        from install.scaffold import main

        assert main(["--config", str(cfg), "--target", str(tmp_path),
                     "--cairn-root", str(cairn_root)]) == 0
        assert changelog.read_bytes() == history
        assert (tmp_path / "RULES.md").is_file()
        assert main(["--config", str(cfg), "--target", str(tmp_path),
                     "--cairn-root", str(cairn_root), "--force"]) == 0
        assert "# Changelog — SkipTest" in changelog.read_text(encoding="utf-8")

    def test_token_substitution_in_dev_readme(self, tmp_path: Path) -> None:
        """dev/README.md has {{project_name}} substituted."""
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        tokens = {"project_name": "AwesomeRepo", "test_command": "make test"}
        create_dev_tree(tmp_path)
        install_core(templates_root, tmp_path, tokens)
        dev_readme = tmp_path / "dev" / "README.md"
        assert dev_readme.exists()
        content = dev_readme.read_text()
        assert "AwesomeRepo" in content


class TestInstallModules:
    def test_installs_selected_module(self, tmp_path: Path) -> None:
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        create_dev_tree(tmp_path)
        results = install_modules(
            templates_root, tmp_path, {}, ["reflections"]
        )
        installed_files = [r[0] for r in results]
        assert (tmp_path / "dev" / "modules" / "reflections.md") in installed_files
        # fold-back #42: reflections also installs a tracked directory guide
        # so dev/reflections/ materializes on a fresh scaffold (the entries
        # themselves stay untracked via the .gitignore seed).
        assert (
            tmp_path / "dev" / "reflections" / "README.md"
        ) in installed_files

    def test_unknown_module_skipped(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        create_dev_tree(tmp_path)
        results = install_modules(
            templates_root, tmp_path, {}, ["nonexistent-module"]
        )
        assert results == []
        captured = capsys.readouterr()
        assert "warn" in captured.err.lower() or "warn" in captured.out.lower()


class TestNewTeamGatedModules:
    """The two team-gated modules added by the cairn-fidelity-gaps
    sync (security-review, issue-capture). Each must be registered in
    _MODULE_MAPPINGS and installable when its gate selects it -- a
    documented module file that is never selectable would satisfy the
    docs but not the scaffold."""


    @pytest.mark.parametrize("module_name", ["security-review", "issue-capture"])
    def test_new_module_installs_when_selected(
        self, tmp_path: Path, module_name: str
    ) -> None:
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        create_dev_tree(tmp_path)
        results = install_modules(
            templates_root, tmp_path, {}, [module_name]
        )
        installed_files = [r[0] for r in results]
        expected = tmp_path / "dev" / "modules" / f"{module_name}.md"
        assert expected in installed_files
        assert expected.exists()

    def test_lhm_shaped_profile_selects_both_new_modules(
        self, tmp_path: Path
    ) -> None:
        """An LHM-shaped profile -- legacy + multi-language +
        multi-agent + a trust boundary + an issue tracker -- selects
        every team-gated module, including the two new ones. The
        generated tree must *contain* both, not leave them as files
        that exist but are never installed."""
        cairn_root = repository_root(Path(__file__))
        if not (cairn_root / "templates").exists():
            pytest.skip("Cairn templates not available")
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: LhmShaped\n"
            "test_command: pytest\n"
            "modules:\n"
            "  - lifecycle-metrics\n"
            "  - reflections\n"
            "  - claim-check\n"
            "  - dual-review\n"
            "  - domain-agents\n"
            "  - legacy-agent\n"
            "  - dual-language-tests\n"
            "  - work-intents\n"
            "  - security-review\n"
            "  - issue-capture\n"
        )
        from install.scaffold import main

        rc = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
            ]
        )
        assert rc == 0
        for module_file in ("security-review.md", "issue-capture.md"):
            assert (tmp_path / "dev" / "modules" / module_file).exists(), (
                f"new team-gated module {module_file} not installed for "
                f"the LHM-shaped profile"
            )


class TestArchitectureReviewModule:
    """architecture-review (modflow_tools doctrine-parity fold) ships a
    *3-spec* contract -- the module doctrine, a forkable rubric frame and
    the code-map script. All must be
    registered in _MODULE_MAPPINGS and install when the gate selects it,
    so a documented-but-uninstallable module cannot slip through."""


    def test_installs_both_files_when_selected(self, tmp_path: Path) -> None:
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        create_dev_tree(tmp_path)
        results = install_modules(
            templates_root, tmp_path, {}, ["architecture-review"]
        )
        installed_files = [r[0] for r in results]
        for rel in ("dev/modules/architecture-review.md",
                    "dev/architecture_review.md", "dev/tools/code_map.py"):
            expected = tmp_path / rel
            assert expected in installed_files, f"{rel} not installed"
            assert expected.exists()
        assert (tmp_path / "dev/tools/code_map.py").read_bytes() == (
            templates_root / "modules/team-gated/code_map.py").read_bytes()


class TestModelSelectionWired:
    """`model-selection` shipped as a team-gated module *file* but was
    never registered in _MODULE_MAPPINGS, so a profile listing it printed
    `unknown module` and skipped it -- the LHM bootstrap had to copy it in
    by hand. cairn-foldbacks item 1 / ledger #1."""


    def test_model_selection_installs_when_selected(
        self, tmp_path: Path
    ) -> None:
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        create_dev_tree(tmp_path)
        results = install_modules(
            templates_root, tmp_path, {}, ["model-selection"]
        )
        installed_files = [r[0] for r in results]
        expected = tmp_path / "dev" / "modules" / "model-selection.md"
        assert expected in installed_files
        assert expected.exists()

    def test_model_selection_no_unknown_warning(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The bug's signature: listing model-selection printed an
        `unknown module` warning and skipped it. After wiring, it must
        not."""
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        create_dev_tree(tmp_path)
        install_modules(templates_root, tmp_path, {}, ["model-selection"])
        captured = capsys.readouterr()
        assert "unknown module" not in (captured.err + captured.out).lower()

    def test_unknown_module_warning_escapes_invisible_and_backslash_names(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        cairn_root = repository_root(Path(__file__))
        supplied = "unknown-" + "\u202e" + r"-literal\u202e"
        install_modules(cairn_root / "templates", tmp_path, {}, [supplied])
        output = capsys.readouterr().err
        assert "unknown module" in output
        assert "\u202e" not in output
        assert "\\u202e" in output
        assert r"literal\\u202e" in output

    def test_install_command_escapes_supplied_module_name(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        from install import scaffold

        target = tmp_path / "target"
        target.mkdir()
        config = tmp_path / "profile.yml"
        config.write_text(
            "project_name: Demo\ntest_command: pytest\nmodules:\n"
            "  - 'unknown-\u202e'\n", encoding="utf-8")
        assert scaffold.main(["--config", str(config), "--target", str(target)]) == 0
        captured = capsys.readouterr()
        output = captured.out + captured.err
        assert "unknown-\u202e" not in output
        assert "unknown-\\u202e" in output

    # Declared exception (internal hook): monkeypatches bootstrap._scaffold.install.find_unpaired_slots and calls the private _install_one; a template with an unpaired slot name cannot reach t.
    def test_unpaired_slot_warning_escapes_supplied_source_and_slot(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch,
    ) -> None:
        from install._scaffold import install as install_module

        target = tmp_path / "target"
        target.mkdir()
        source = tmp_path / "template-\u202e.md"
        source.write_text("<!-- cairn:slot visible -->\n", encoding="utf-8")
        monkeypatch.setattr(
            install_module, "find_unpaired_slots",
            lambda _text: ["hidden-\u202e", r"literal\u202e"],
        )
        install_module._install_one(
            source, target / "out.md", {}, target, dry_run=False)
        output = capsys.readouterr().err
        assert "\u202e" not in output
        assert "\\u202e" in output
        assert "literal\\\\u202e" in output


# ---------------------------------------------------------------------------
# Optional templates — human-team-gated CONTRIBUTING.md (foldback #10)
# ---------------------------------------------------------------------------

class TestOptionalContributing:
    def test_selected_at_small_multi(self) -> None:
        sel = select_optional_templates({"human_team": "small-multi"})
        assert ("optional/CONTRIBUTING.md", "CONTRIBUTING.md") in sel

    def test_selected_at_large_multi(self) -> None:
        sel = select_optional_templates({"human_team": "large-multi"})
        assert ("optional/CONTRIBUTING.md", "CONTRIBUTING.md") in sel

    def test_not_selected_for_solo(self) -> None:
        assert select_optional_templates({"human_team": "solo"}) == []

    def test_not_selected_when_axis_absent(self) -> None:
        assert select_optional_templates({}) == []

    def test_small_multi_install_writes_contributing(
        self, tmp_path: Path
    ) -> None:
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not (templates_root / "optional" / "CONTRIBUTING.md").exists():
            pytest.skip("optional CONTRIBUTING.md template not available")
        create_dev_tree(tmp_path)
        sel = select_optional_templates({"human_team": "small-multi"})
        results = install_optional(
            templates_root, tmp_path, {"project_name": "Demo"}, sel
        )
        installed = [r[0] for r in results]
        contributing = tmp_path / "CONTRIBUTING.md"
        assert contributing in installed
        assert contributing.exists()

    def test_solo_install_writes_no_contributing(
        self, tmp_path: Path
    ) -> None:
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        create_dev_tree(tmp_path)
        sel = select_optional_templates({"human_team": "solo"})
        install_optional(templates_root, tmp_path, {"project_name": "Demo"}, sel)
        assert not (tmp_path / "CONTRIBUTING.md").exists()


# ---------------------------------------------------------------------------
# RULES.md project-owned starter
# ---------------------------------------------------------------------------

class TestRulesMdStarter:
    """The core install seeds a concise, project-owned rules router."""

    def test_full_install_seeds_rules_md_within_word_budget(self, tmp_path: Path) -> None:
        """A full install seeds rules and stays within the combined cap."""
        cairn_root = Path(__file__).resolve().parent.parent
        templates_root = cairn_root / "templates"
        assert templates_root.is_dir(), "Cairn templates not available"
        tokens = {"project_name": "RulesDemo", "test_command": "pytest"}
        create_dev_tree(tmp_path)
        install_core(templates_root, tmp_path, tokens)
        for module in _DEFAULT_ON_MODULES:
            install_modules(templates_root, tmp_path, tokens, [module])
        sel = select_optional_templates({"human_team": "large-multi"})
        install_optional(templates_root, tmp_path, tokens, sel)
        rules = tmp_path / "RULES.md"
        assert rules.is_file()
        assert rules.read_text(encoding="utf-8").strip()
        word_count = sum(
            len((tmp_path / name).read_text(encoding="utf-8").split())
            for name in ("AGENTS.md", "VENDOR.md", "RULES.md")
        )
        assert word_count <= 1500, f"installed guidance uses {word_count} words"

    def test_normal_install_preserves_existing_rules_bytes(self, tmp_path: Path) -> None:
        cairn_root = Path(__file__).resolve().parent.parent
        original = b"# Local rules\r\nKeep these exact bytes.\r\n"
        rules = tmp_path / "RULES.md"
        rules.write_bytes(original)
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: RulesTest\ntest_command: pytest\nmodules: []\n")
        from install.scaffold import main

        assert main(["--config", str(cfg), "--target", str(tmp_path),
                     "--cairn-root", str(cairn_root)]) == 0
        assert rules.read_bytes() == original

    def test_force_overwrites_existing_rules(self, tmp_path: Path) -> None:
        cairn_root = repository_root(Path(__file__))
        rules = tmp_path / "RULES.md"
        rules.write_text("local rules\n", encoding="utf-8")
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: RulesForce\ntest_command: pytest\nmodules: []\n")
        from install.scaffold import main

        assert main(["--config", str(cfg), "--target", str(tmp_path),
                     "--cairn-root", str(cairn_root), "--force"]) == 0
        assert rules.read_text(encoding="utf-8") != "local rules\n"


# ---------------------------------------------------------------------------
# Vendor wrapper — generic, neutral VENDOR.md (foldback #12)
# ---------------------------------------------------------------------------

class TestVendorWrapper:
    def test_vendor_md_installs_by_default(self, tmp_path: Path) -> None:
        cairn_root = repository_root(Path(__file__))
        templates_root = cairn_root / "templates"
        if not (templates_root / "core" / "VENDOR.md").exists():
            pytest.skip("VENDOR.md template not available")
        create_dev_tree(tmp_path)
        install_core(templates_root, tmp_path, {"project_name": "Demo"})
        assert (tmp_path / "VENDOR.md").exists()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

class TestCLI:
    def test_dry_run_exits_zero(self, tmp_path: Path) -> None:
        cairn_root = repository_root(Path(__file__))
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: DryRunTest\ntest_command: pytest\nmodules:\n  - reflections\n")
        config_before = cfg.read_bytes()

        from install.scaffold import main
        rc = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
                "--dry-run",
            ]
        )
        assert rc == 0
        assert list(tmp_path.iterdir()) == [cfg]
        assert cfg.read_bytes() == config_before

    def test_missing_config_returns_error(self, tmp_path: Path) -> None:
        from install.scaffold import main
        rc = main(
            [
                "--config", str(tmp_path / "nonexistent.yml"),
                "--target", str(tmp_path),
            ]
        )
        assert rc == 1

    def test_missing_target_returns_error(self, tmp_path: Path) -> None:
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: Test\n")
        from install.scaffold import main
        rc = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path / "no_such_dir"),
            ]
        )
        assert rc == 1

    def test_omitted_modules_installs_default_on_set(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """When the profile YAML omits `modules:`, the scaffold installs
        the default-on set (BOOTSTRAP Act I-5 step 2 doctrine) and
        warns explicitly."""
        cairn_root = repository_root(Path(__file__))
        if not (cairn_root / "templates").exists():
            pytest.skip("Cairn templates not available")
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: DefaultOnTest\ntest_command: pytest\n")
        from install.scaffold import main
        rc = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
            ]
        )
        assert rc == 0
        # Default-on module files should be present
        for module_file in (
            "reflections.md",
            "claim-check.md",
        ):
            assert (tmp_path / "dev" / "modules" / module_file).exists(), (
                f"default-on module {module_file} not installed"
            )
        # The info banner should appear on stderr
        captured = capsys.readouterr()
        assert "default-on" in captured.err.lower()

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

    def test_empty_modules_list_installs_nothing(
        self, tmp_path: Path
    ) -> None:
        """An explicit `modules: []` means "install no modules" (opt-out
        of even the default-on set)."""
        cairn_root = repository_root(Path(__file__))
        if not (cairn_root / "templates").exists():
            pytest.skip("Cairn templates not available")
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: NoModulesTest\ntest_command: pytest\nmodules: []\n"
        )
        from install.scaffold import main
        rc = main(
            [
                "--config", str(cfg),
                "--target", str(tmp_path),
                "--cairn-root", str(cairn_root),
            ]
        )
        assert rc == 0
        modules_dir = tmp_path / "dev" / "modules"
        assert modules_dir.exists()
        # The generated inventory is always present, but an empty selection
        # must not claim any module or create module task entries.
        assert [p.name for p in modules_dir.glob("*.md")] == ["README.md"]
        assert "<!-- cairn:module id=" not in (modules_dir / "README.md").read_text()
