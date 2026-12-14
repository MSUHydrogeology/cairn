"""Cairn installer steps exercised through their public component entries.

Guards:
- install._scaffold.slotmerge.substitute_tokens
- install._scaffold.slotmerge.find_unfilled_tokens
- install._scaffold.slotmerge.find_unpaired_slots
- install._scaffold.slotmerge.find_block_slots
- install._scaffold.config.load_config
- install._scaffold.config._minimal_yaml_parse
- install._scaffold.config.select_optional_templates
- install._scaffold.install.create_dev_tree
- install._scaffold.install._DEV_DIRS
- install._scaffold.install.install_core
- install._scaffold.install.install_modules
- install._scaffold.install.install_optional
- install._scaffold.install._install_one
- install._scaffold.cli.main
- install._scaffold.security._assert_safe_write
- install._scaffold.config.spec_applies
- install._scaffold.config.duplicate_destinations
- install._scaffold.config.strip_conditional_regions
- install._scaffold.config.prose_axes
- install._scaffold.install.install_manifest
- install._scaffold.install.resolve_forge
- install._scaffold.install.trusted_upstream
- install._scaffold.install.install_onboarding
- install._scaffold.install._extract_seed_tasks
- install._scaffold.install._render_onboarding_slot
- install._scaffold.install._rendered_onboarding_overlay
- install._scaffold.install._substitute_slot
- install._scaffold.install.write_install_lockfile
- install._scaffold.lockfile._LIVING_STATE_DSTS
- install/profiles/solo-greenfield.yml
- install/profiles/collaborative-team.yml
- install/profiles/high-rigor-legacy.yml
- templates/core/OPERATOR.md
- templates/modules/default-on/_source_analysis/
- templates/modules/team-gated/architecture.py
- templates/modules/team-gated/_prose/markdown.py
- templates/modules/team-gated/_architecture/__init__.py
- templates/modules/team-gated/_architecture/consumer/__init__.py
- templates/modules/team-gated/_architecture/consumer/discovery.py
- templates/modules/team-gated/_architecture/consumer/checks.py
- templates/modules/team-gated/_architecture/code_map/__init__.py
- templates/modules/team-gated/_architecture/code_map/analysis.py
- templates/modules/team-gated/_architecture/code_map/cli.py
- templates/modules/team-gated/_architecture/code_map/facts.py
- templates/modules/team-gated/_architecture/code_map/filesystem.py
- templates/modules/team-gated/_architecture/code_map/scan.py
- install._scaffold.cli._fresh_selection
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config.module_specs
- install._scaffold.config._SKILLS_MAPPINGS

Whole-file guard reasons:
install/profiles/solo-greenfield.yml — document
install/profiles/collaborative-team.yml — document
install/profiles/high-rigor-legacy.yml — document
templates/core/OPERATOR.md — copy
templates/modules/default-on/_source_analysis/ — folder
templates/modules/team-gated/architecture.py — copy
templates/modules/team-gated/_prose/markdown.py — copy
templates/modules/team-gated/_architecture/__init__.py — copy
templates/modules/team-gated/_architecture/consumer/__init__.py — copy
templates/modules/team-gated/_architecture/consumer/discovery.py — copy
templates/modules/team-gated/_architecture/consumer/checks.py — copy
templates/modules/team-gated/_architecture/code_map/__init__.py — copy
templates/modules/team-gated/_architecture/code_map/analysis.py — copy
templates/modules/team-gated/_architecture/code_map/cli.py — copy
templates/modules/team-gated/_architecture/code_map/facts.py — copy
templates/modules/team-gated/_architecture/code_map/filesystem.py — copy
templates/modules/team-gated/_architecture/code_map/scan.py — copy
"""

from __future__ import annotations

import re
import shutil
import textwrap
from pathlib import Path

import pytest

from install._scaffold.config import (
    ANY_FORGE,
    InstallSpec,
    expand_preset,
    prose_axes,
    spec_applies,
    strip_conditional_regions,
)
from install._scaffold.install import (
    install_board_tokens,
    install_manifest,
    install_onboarding,
    resolve_forge,
    trusted_upstream,
    write_install_lockfile,
)
from install.scaffold import (
    _DEFAULT_ON_MODULES,
    _MODULE_MAPPINGS,
    create_dev_tree,
    find_block_slots,
    find_unfilled_tokens,
    find_unpaired_slots,
    install_core,
    install_modules,
    install_optional,
    load_config,
    read_lockfile,
    select_optional_templates,
    substitute_tokens,
)
from tests._repo_root import repository_root

TEMPLATES = repository_root(Path(__file__)) / "templates"


def _load_profile(tmp_path: Path, text: str):
    profile = tmp_path / "profile.yml"
    profile.write_text(text, encoding="utf-8")
    return load_config(profile)


class TestSubstituteTokens:
    def test_substitutes_known_token(self) -> None:
        text = "Hello {{project_name}}!"
        result = substitute_tokens(text, {"project_name": "Cairn"})
        assert result == "Hello Cairn!"

    def test_substitutes_multiple_tokens(self) -> None:
        # One token repeats, so every occurrence must be replaced.
        text = "{{project_name}} uses {{test_command}}; {{project_name}} again."
        result = substitute_tokens(
            text, {"project_name": "Cairn", "test_command": "pytest"}
        )
        assert result == "Cairn uses pytest; Cairn again."

    @pytest.mark.parametrize("text,tokens", [
        ("See {{unknown_token}} for details.", {"project_name": "Cairn"}),
        ("{{test_command}}", {}),
    ], ids=["other-token-given", "empty-dict"])
    def test_leaves_unknown_token_intact(self, text, tokens) -> None:
        assert substitute_tokens(text, tokens) == text

    def test_empty_text(self) -> None:
        assert substitute_tokens("", {"project_name": "X"}) == ""


class TestFindUnfilledTokens:
    @pytest.mark.parametrize("text,expected", [
        ("Hello Cairn! See {{test_command}}.", ["test_command"]),
        ("{{a}} and {{b}}", ["a", "b"]),
    ], ids=["one", "several"])
    def test_finds_remaining_tokens(self, text, expected) -> None:
        assert find_unfilled_tokens(text) == expected

    def test_empty_when_all_substituted(self) -> None:
        text = "Hello World!"
        assert find_unfilled_tokens(text) == []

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


class TestFindUnpairedSlots:
    @pytest.mark.parametrize("text", [
        "<!-- cairn:slot project-overview -->\n"
        "content\n"
        "<!-- cairn:end project-overview -->",
        "<!-- cairn:slot foo -->\n<!-- cairn:end foo -->\n"
        "<!-- cairn:slot bar -->\n<!-- cairn:end bar -->\n",
    ], ids=["one-pair", "two-pairs"])
    def test_paired_slot_returns_empty(self, text) -> None:
        assert find_unpaired_slots(text) == []

    def test_missing_close_marker_flagged(self) -> None:
        text = "<!-- cairn:slot orphan -->\ncontent (no close)"
        assert find_unpaired_slots(text) == ["orphan"]

    def test_missing_open_marker_flagged(self) -> None:
        text = "content\n<!-- cairn:end stray -->"
        assert find_unpaired_slots(text) == ["stray"]


class TestFindBlockSlots:
    @pytest.mark.parametrize("text,expected", [
        ("<!-- cairn:slot project-overview -->\nsome content\n"
         "<!-- cairn:end project-overview -->", ["project-overview"]),
        ("<!-- cairn:slot foo -->\n<!-- cairn:slot bar -->\n", ["foo", "bar"]),
    ], ids=["one-slot", "two-slots-in-order"])
    def test_finds_slot_name(self, text, expected) -> None:
        assert find_block_slots(text) == expected

    def test_case_insensitive(self) -> None:
        text = "<!-- CAIRN:SLOT my-slot -->"
        assert find_block_slots(text) == ["my-slot"]

    def test_no_slots(self) -> None:
        text = "No slots here."
        assert find_block_slots(text) == []


class TestProfileValues:
    def test_simple_key_value(self, tmp_path: Path) -> None:
        text = "project_name: MyProject\ntest_command: pytest\n"
        result = _load_profile(tmp_path, text)
        assert result["project_name"] == "MyProject"
        assert result["test_command"] == "pytest"

    def test_list_value(self, tmp_path: Path) -> None:
        text = textwrap.dedent("""\
            modules:
              - lifecycle-metrics
              - reflections
        """)
        result = _load_profile(tmp_path, text)
        assert result["modules"] == ["lifecycle-metrics", "reflections"]

    def test_unindented_list_value(self, tmp_path: Path) -> None:
        """Unindented list items retain every declared module."""
        text = textwrap.dedent("""\
            modules:
            - lifecycle-metrics
            - reflections
            - claim-check
        """)
        result = _load_profile(tmp_path, text)
        assert result["modules"] == [
            "lifecycle-metrics",
            "reflections",
            "claim-check",
        ]

    def test_mixed_indent_list_is_refused(self, tmp_path: Path) -> None:
        """List items under one key must have consistent indentation."""
        text = textwrap.dedent("""\
            modules:
              - lifecycle-metrics
            - reflections
        """)
        with pytest.raises(ValueError, match="indentation"):
            _load_profile(tmp_path, text)

    def test_inline_comment_in_list_item(self, tmp_path: Path) -> None:
        text = textwrap.dedent("""\
            modules:
              - lifecycle-metrics  # always on
        """)
        result = _load_profile(tmp_path, text)
        assert result["modules"] == ["lifecycle-metrics"]

    def test_quoted_value(self, tmp_path: Path) -> None:
        text = 'project_name: "My Project"\n'
        result = _load_profile(tmp_path, text)
        assert result["project_name"] == "My Project"


class TestLoadConfig:
    def test_loads_valid_config(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "profile.yml"
        cfg_file.write_text("project_name: Test\nmodules:\n  - reflections\n")
        cfg = load_config(cfg_file)
        assert cfg["project_name"] == "Test"
        assert cfg["modules"] == ["reflections"]

    def test_raises_on_invalid_yaml(self, tmp_path: Path) -> None:
        """A bare list is refused with a source line number."""
        cfg_file = tmp_path / "bad.yml"
        cfg_file.write_text("- item1\n- item2\n")
        with pytest.raises(ValueError) as exc:
            load_config(cfg_file)
        message = str(exc.value)
        assert message.startswith(f"{cfg_file}:1:"), message
        assert "list item" in message, message


class TestCreateDevTree:
    def test_creates_expected_directories(self, tmp_path: Path) -> None:
        create_dev_tree(tmp_path)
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


    def test_default_install_scaffolds_strategy_dirs(self, tmp_path: Path) -> None:
        create_dev_tree(tmp_path)
        assert (tmp_path / "dev/strategy").is_dir()
        assert (tmp_path / "dev/strategy/archive").is_dir()


class TestInstallCore:
    def test_installs_agents_md(self, tmp_path: Path) -> None:
        """install_core delivers both role entry files."""
        templates_root = TEMPLATES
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
        operator = tmp_path / "OPERATOR.md"
        assert operator.read_bytes() == (templates_root / "core/OPERATOR.md").read_bytes()
        assert "project-run-rules" in find_block_slots(operator.read_text(encoding="utf-8"))
        content = agents_md.read_text()
        assert "TestProject" in content
        assert "{{project_name}}" not in content

    def test_token_substitution_in_dev_readme(self, tmp_path: Path) -> None:
        """dev/README.md has {{project_name}} substituted."""
        templates_root = TEMPLATES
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
        templates_root = TEMPLATES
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
        templates_root = TEMPLATES
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        create_dev_tree(tmp_path)
        results = install_modules(
            templates_root, tmp_path, {}, ["nonexistent-module"]
        )
        assert {item[0].relative_to(tmp_path).as_posix() for item in results} == {
            spec.dst for spec in _MODULE_MAPPINGS["content-security"]
        }
        captured = capsys.readouterr()
        assert "warn" in captured.err.lower() or "warn" in captured.out.lower()


class TestNewTeamGatedModules:
    """Explicitly selected team-gated modules are installed."""

    @pytest.mark.parametrize(
        "module_name", ["security", "issue-capture", "model-selection"])
    def test_new_module_installs_when_selected(
        self, tmp_path: Path, module_name: str
    ) -> None:
        templates_root = TEMPLATES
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


class TestArchitectureReviewModule:
    """Architecture review ships its guides, rubric, and tools."""

    def test_installs_guide_and_tools_when_selected(self, tmp_path: Path) -> None:
        templates_root = TEMPLATES
        if not templates_root.exists():
            pytest.skip("Cairn templates not available")
        create_dev_tree(tmp_path)
        results = install_modules(
            templates_root, tmp_path, {}, ["architecture-review"]
        )
        installed_files = [r[0] for r in results]
        for rel in ("dev/modules/architecture-review.md", "dev/modules/consumer.md",
                    "dev/measurement/architecture_review.md"):
            expected = tmp_path / rel
            assert expected in installed_files, f"{rel} not installed"
            assert expected.exists()

        for rel in (
            "architecture.py", "_prose/markdown.py", "_architecture/__init__.py",
            "_architecture/code_map/__init__.py", "_architecture/code_map/analysis.py",
            "_architecture/code_map/cli.py", "_architecture/code_map/facts.py",
            "_architecture/code_map/filesystem.py", "_architecture/code_map/scan.py",
            "_architecture/consumer/__init__.py", "_architecture/consumer/checks.py",
            "_architecture/consumer/discovery.py",
        ):
            member = tmp_path / "dev/tools" / rel
            template = templates_root / "modules/team-gated" / rel
            assert member in installed_files
            assert member.read_bytes() == template.read_bytes()


class TestEntryPages:
    """A fresh install delivers concise role entry pages."""

    def test_full_install_stays_within_entry_page_word_budget(self, tmp_path: Path) -> None:
        templates_root = TEMPLATES
        assert templates_root.is_dir(), "Cairn templates not available"
        tokens = {"project_name": "RulesDemo", "test_command": "pytest"}
        create_dev_tree(tmp_path)
        install_core(templates_root, tmp_path, tokens)
        install_modules(templates_root, tmp_path, tokens, list(_DEFAULT_ON_MODULES))
        sel = select_optional_templates({"human_team": "large-multi"})
        install_optional(templates_root, tmp_path, tokens, sel)
        assert not (tmp_path / "RULES.md").exists()
        word_count = sum(
            len((tmp_path / name).read_text(encoding="utf-8").split())
            for name in ("AGENTS.md", "VENDOR.md", "OPERATOR.md")
        )
        assert word_count <= 1500, f"installed guidance uses {word_count} words"


class TestVendorWrapper:
    def test_vendor_md_installs_by_default(self, tmp_path: Path) -> None:
        templates_root = TEMPLATES
        if not (templates_root / "core" / "VENDOR.md").exists():
            pytest.skip("VENDOR.md template not available")
        create_dev_tree(tmp_path)
        install_core(templates_root, tmp_path, {"project_name": "Demo"})
        assert (tmp_path / "VENDOR.md").exists()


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
        templates_root = TEMPLATES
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
        templates_root = TEMPLATES
        create_dev_tree(tmp_path)
        sel = select_optional_templates({"human_team": "solo"})
        install_optional(templates_root, tmp_path, {"project_name": "Demo"}, sel)
        assert not (tmp_path / "CONTRIBUTING.md").exists()


class TestModelSelectionWired:
    """`model-selection` shipped as a team-gated module *file* but was
    never registered in _MODULE_MAPPINGS, so a profile listing it printed
    `unknown module` and skipped it -- the LHM bootstrap had to copy it in
    by hand. cairn-foldbacks item 1 / ledger #1."""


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
        assert scaffold.main(["--config", str(config), "--target", str(target)]) == 1
        assert not list(target.iterdir())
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


class TestCLI:
    def test_linked_module_parent_refuses_without_escaping(self, tmp_path: Path) -> None:
        from install.scaffold import main
        from install._scaffold.security import ScaffoldSecurityError
        from tests._windows_programs import make_symlink

        target = tmp_path / "project"
        (target / "dev/tools").mkdir(parents=True)
        outside = tmp_path / "outside"
        outside.mkdir()
        make_symlink(target / "dev/tools/_intent", outside, target_is_directory=True)
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: Linked module\nmodules:\n  - work-intents\n", encoding="utf-8")
        with pytest.raises(ScaffoldSecurityError, match="symlinked parent"):
            main(["--config", str(cfg), "--target", str(target),
                  "--cairn-root", str(repository_root(Path(__file__)))])
        assert list(outside.iterdir()) == []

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

    def test_unknown_explicit_module_refuses_before_preview_or_install(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        from install.scaffold import main
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: Unknown module\nmodules:\n  - no-such-module\n")
        root = repository_root(Path(__file__))
        for route in (["--summary"], ["--manifest"], ["--target", str(tmp_path), "--cairn-root", str(root)]):
            assert main(["--config", str(cfg), *route]) != 0
            assert "unknown module(s): no-such-module" in capsys.readouterr().err
        assert list(tmp_path.iterdir()) == [cfg]


FORGES = ("github", "gitlab")


def test_spec_applies_rules() -> None:
    plain = InstallSpec("a", "b")
    gh = InstallSpec("a", "b", forge="github")
    assert spec_applies(plain, None) and spec_applies(plain, "gitlab")
    assert spec_applies(gh, "github")
    assert not spec_applies(gh, "gitlab") and not spec_applies(gh, None)
    assert spec_applies(gh, ANY_FORGE)


@pytest.mark.parametrize("value, expected", [
    ("github", "github"), (" GitLab ", "gitlab"), (None, None), ("", None),
    ("github/../x", None), ("bitbucket", None), (True, None),
])
def test_resolve_forge_returns_only_the_two_literals(value, expected) -> None:
    assert resolve_forge(value, warn=False) == expected


def test_catalog_stays_whole() -> None:
    dsts = {dst for _src, dst, _v in install_manifest(None)}
    assert "dev/modules/issue-capture.md" in dsts
    assert install_manifest(None, forge="github") == install_manifest(None)
    mapped = trusted_upstream(TEMPLATES.parent).src_for_dst
    for roster in (dsts, mapped):
        assert "dev/modules/issue-capture.md" in roster
        assert not any(f"dev/tools/bootstrap_{f}_labels.py" in roster for f in FORGES)


@pytest.mark.parametrize("modules", [[], ["architecture-review"], ["test-graph"],
                                     ["architecture-review", "test-graph"]])
def test_source_readers_follow_either_tools_selection(tmp_path: Path, modules: list[str]) -> None:
    from install.scaffold import main

    target = tmp_path / "project"
    target.mkdir()
    profile = tmp_path / "profile.yml"
    roster = "modules:\n" + "".join(f"  - {name}\n" for name in modules) if modules else "modules: []\n"
    profile.write_text("project_name: Readers\ntest_command: pytest\n" + roster, encoding="utf-8")
    assert main(["--config", str(profile), "--target", str(target), "--allow-dev"]) == 0
    prefix = "dev/tools/_source_analysis/"
    source = TEMPLATES / "modules/default-on/_source_analysis"
    members = (sorted(path.relative_to(source).as_posix() for path in source.rglob("*.py"))
               if modules else [])
    assert members or not modules
    expected = [(f"modules/default-on/_source_analysis/{name}", prefix + name, True)
                for name in members]
    assert [row for row in install_manifest(modules) if row[1].startswith(prefix)] == expected
    lock = read_lockfile(target)
    rows = [(rec["src"], rec["dst"], rec["verbatim"]) for rec in lock["files"]
            if rec["dst"].startswith(prefix)]
    assert rows == expected
    installed = target / prefix
    assert sorted(path.relative_to(installed).as_posix()
                  for path in installed.rglob("*.py")) == members
    for name in members:
        assert (target / prefix / name).read_bytes() == (source / name).read_bytes()
    assert (target / "dev/tools/architecture.py").exists() == ("architecture-review" in modules)
    assert (target / "dev/tools/test_graph.py").exists() == ("test-graph" in modules)


@pytest.mark.parametrize("forge", [*FORGES, None, ANY_FORGE])
def test_issue_capture_manifest_keeps_label_setup_in_the_installer(forge) -> None:
    rows = install_manifest(["issue-capture"], forge=forge)
    paths = {d for _s, d, _v in rows}
    assert "dev/modules/issue-capture.md" in paths
    assert not any(f"dev/tools/bootstrap_{f}_labels.py" in paths for f in FORGES)
    assert "dev/tools/labels.py" not in paths


def test_the_published_manifest_lists_no_activation_helper() -> None:
    rows = install_manifest(modules=None)
    assert not [r for r in rows
                if "onboarding_activate" in r[1] or "_onboarding/" in r[1]
                or "onboarding_activate" in r[0] or "_onboarding/" in r[0]]
    assert rows, "control: the manifest is not empty"


# Declared exception (internal hook): Hook: config._SKILLS_MAPPINGS monkeypatched to add a second row for one destination; shipped tables have no duplicate and no public call builds one.
def test_install_manifest_refuses_a_duplicate_destination(monkeypatch):
    # The published manifest -- and the lockfile
    # derived from it -- must refuse two rows for one destination.
    import install._scaffold.config as config  # noqa: PLC0415
    import install._scaffold.install as inst  # noqa: PLC0415
    dup = config._SKILLS_MAPPINGS + (
        ("skills/_lib/session.py", "dev/tools/board.py", True),)
    monkeypatch.setattr(config, "_SKILLS_MAPPINGS", dup)
    with pytest.raises(ValueError, match="destination-ownership conflict"):
        inst.install_manifest()


ONBOARDING_TASK_COUNTS = {"solo-greenfield": 10, "collaborative-team": 14,
                          "high-rigor-legacy": 15}
BOARD_SOURCE = "core/dev/PLANNING.md"
BOARD_TOOL_SOURCE = "skills/_lib/board.py"
BOARD_TOOL_DESTINATION = "dev/tools/board.py"


def _onboarding_profile(preset: str | None):
    if preset is None:
        return {"project_name": "InstallTimeOnboarding", "test_command": "pytest"}, ["reflections"], {}
    profile = load_config(TEMPLATES.parent / "install" / "profiles" / f"{preset}.yml")
    modules, summary = expand_preset(profile)
    tokens = {name: profile[name] for name in ("project_name", "test_command")}
    return tokens, modules, summary["axes"]


def _seed_board(target, preset, tokens, modules, axes):
    create_dev_tree(target)
    raw = (TEMPLATES / BOARD_SOURCE).read_text(encoding="utf-8")
    content = strip_conditional_regions(substitute_tokens(raw, tokens), prose_axes(preset, axes))
    board = target / "dev" / "PLANNING.md"
    board.write_text(content, encoding="utf-8", newline="\n")
    results = install_onboarding(TEMPLATES, target, preset, modules=modules, axes=axes, seed_tasks=True)
    assert any(path == board and status == "installed" for path, _, _, status in results)
    return board


@pytest.mark.parametrize("preset", ONBOARDING_TASK_COUNTS)
def test_onboarding_seeds_the_pinned_number_of_tasks(tmp_path: Path, preset: str) -> None:
    tokens, modules, axes = _onboarding_profile(preset)
    planning = _seed_board(tmp_path, preset, tokens, modules, axes).read_text(encoding="utf-8")
    start = planning.index("<!-- cairn:slot onboarding-tasks -->")
    slot = planning[start:planning.index("<!-- cairn:end onboarding-tasks -->", start)]
    tasks = re.findall(r"^\* \[ \]", slot, re.MULTILINE)
    module_tasks = re.findall(r"^\* \[ \] \*\*[^*]+\*\* —", slot, re.MULTILINE)
    assert len(tasks) - len(module_tasks) == ONBOARDING_TASK_COUNTS[preset]


class TestInstallLockfileRecordsKeepTheirShape:
    RECORD_KEYS = {"base_cache", "base_hash", "dst", "hash", "living_state",
                   "src", "verbatim"}
    TOP_KEYS = {"board_offers", "cairn_commit", "cairn_version", "files",
                "modules", "optional_templates", "profile", "schema", "security",
                "source_licenses", "source_repository", "tokens"}

    @pytest.mark.parametrize("preset", (*ONBOARDING_TASK_COUNTS, None))
    def test_a_fresh_installs_lockfile_has_the_expected_key_sets(
            self, tmp_path: Path, preset: str | None) -> None:
        target = tmp_path / "project"
        target.mkdir()
        templates = tmp_path / "templates"
        tokens, modules, axes = _onboarding_profile(preset)
        _seed_board(target, preset, tokens, modules, axes)

        # The real living board and one real verbatim tool supply both record types.
        sources = [BOARD_SOURCE, BOARD_TOOL_SOURCE]
        if preset:
            sources.append(f"onboarding/{preset}.md")
        readers = [row for row in install_manifest(modules)
                   if row[1].startswith("dev/tools/_source_analysis/")]
        sources.extend(src for src, _, _ in readers)
        optional = select_optional_templates(axes)
        sources.extend(source for source, _ in optional)
        for relative in sources:
            dst = templates / relative
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(TEMPLATES / relative, dst)
        tool = target / BOARD_TOOL_DESTINATION
        tool.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(templates / BOARD_TOOL_SOURCE, tool)
        for src, dst, _ in readers:
            member = target / dst
            member.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(templates / src, member)
        install_optional(templates, target, tokens, optional)

        assert write_install_lockfile(
            target, TEMPLATES.parent, templates, tokens=tokens, modules=modules, optional=optional,
            profile={"preset": preset, "axes": axes}, onboarding_preset=preset,
            board_offers=install_board_tokens(modules, preset=preset),
        ) is not None
        lock = read_lockfile(target)
        assert lock is not None
        assert set(lock) == self.TOP_KEYS
        assert set(lock["security"]) == {"checks"}
        keys: set[str] = set()
        for record in lock["files"]:
            keys |= set(record)
        assert keys == self.RECORD_KEYS
