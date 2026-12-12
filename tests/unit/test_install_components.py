"""Cairn installer steps exercised through their public component entries.

Guards:
- install._scaffold.slotmerge.substitute_tokens
- install._scaffold.slotmerge.find_unfilled_tokens
- install._scaffold.slotmerge.find_unpaired_slots
- install._scaffold.slotmerge.find_block_slots
- install._scaffold.config.load_config
- install._scaffold.config._minimal_yaml_parse
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from install.scaffold import (
    find_block_slots,
    find_unfilled_tokens,
    find_unpaired_slots,
    load_config,
    substitute_tokens,
)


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
