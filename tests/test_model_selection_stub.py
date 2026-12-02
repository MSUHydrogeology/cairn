"""Tests for the Fold 5 model-selection stub mapping + fidelity gate.

Promises:
- An interactive fresh install records a frontier assignment after high, medium
  and low when supplied, or skips frontier on a blank answer; filled or
  hard-linked mappings remain safe.

Guards:
- install._scaffold.cli.main
- install._scaffold.install.capture_model_selection_mapping
- install._scaffold.install.model_selection_notice_lines
- install._scaffold.install.install_modules
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._cmd_adopt_module
- install._scaffold.upgrade._apply_upgrade
- install._scaffold.upgrade._print_upgrade_report
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.security._read_regular_bytes
- install._scaffold.security._write_by_replacing
- install._scaffold.security._assert_safe_write
- templates/modules/team-gated/check_model_selection.py
- templates/modules/team-gated/model_selection_mapping_stub.yml
- install._scaffold.install._install_one
- install._scaffold.install._mapping_is_unfilled
- install._scaffold.install._yaml_dq
- dev/tools/meter.py
- dev/.cairn/meter-models.json
- dev/.cairn/model-selection-mapping.yml

Whole-file guard reasons:
templates/modules/team-gated/check_model_selection.py — the test runs the whole checker on many mappings.
templates/modules/team-gated/model_selection_mapping_stub.yml — the test checks the installed stub against this whole file.
dev/tools/meter.py — the alignment test loads this whole script and resolves model names with it.
dev/.cairn/meter-models.json — the alignment test validates and reads this whole file.
dev/.cairn/model-selection-mapping.yml — the alignment test reads every row of this whole file.

Run from the cairn repo root::

    python -m pytest tests/test_model_selection_stub.py
"""
from __future__ import annotations

import builtins
import io
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
_TEAM_GATED = TEMPLATES_ROOT / "modules" / "team-gated"
_CHECKER_SRC = _TEAM_GATED / "check_model_selection.py"
_STUB_SRC = _TEAM_GATED / "model_selection_mapping_stub.yml"

sys.path.insert(0, str(CAIRN_ROOT))
from install.scaffold import _MODULE_MAPPINGS, main as scaffold_main  # noqa: E402
from install._scaffold.install import (  # noqa: E402
    capture_model_selection_mapping,
)
from install._scaffold.security import ScaffoldSecurityError  # noqa: E402
from tests._windows_programs import make_symlink

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


def _load_checker(name: str = "_cairn_check_model_sel_under_test") -> ModuleType:
    if not _CHECKER_SRC.exists():
        pytest.skip("check_model_selection.py template not available")
    spec = importlib.util.spec_from_file_location(name, _CHECKER_SRC)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _run_bare_checker(checker: ModuleType, mapping: Path, monkeypatch) -> int:
    real_import = builtins.__import__

    def _no_yaml(name, *args, **kwargs):
        if name == "yaml":
            raise ImportError("simulated: PyYAML not installed")
        return real_import(name, *args, **kwargs)

    with monkeypatch.context() as mp:
        mp.setattr(builtins, "__import__", _no_yaml)
        return checker.check_mapping(mapping, quiet=True)


def _scaffold(target: Path) -> int:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: ModelSelTest\ntest_command: pytest\nmodules:\n"
        "  - model-selection\n"
    )
    return scaffold_main(
        ["--config", str(cfg), "--target", str(target),
         "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]
    )


# ---------------------------------------------------------------------------
# Module registration
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Install-path
# ---------------------------------------------------------------------------

class TestInstallPath:
    def test_stub_installed_on_scaffold(self, tmp_path: Path) -> None:
        assert _scaffold(tmp_path) == 0
        stub = tmp_path / "dev" / ".cairn" / "model-selection-mapping.yml"
        assert stub.is_file(), "model-selection-mapping.yml not installed"

    def test_checker_installed_on_scaffold(self, tmp_path: Path) -> None:
        assert _scaffold(tmp_path) == 0
        checker = tmp_path / "dev" / "tools" / "check_model_selection.py"
        assert checker.is_file(), "check_model_selection.py not installed"
        assert checker.read_bytes() == _CHECKER_SRC.read_bytes(), (
            "Installed check_model_selection.py differs from template"
        )


# ---------------------------------------------------------------------------
# Seed-vs-gate sequencing: fresh install passes the gate
# ---------------------------------------------------------------------------

class TestSeedVsGate:
    """A fresh scaffold seeds an unfilled FILL-ME stub that FAILS the gate
    (forced, not silent) — while the scaffold install itself succeeds."""


    def test_fresh_scaffold_fails_gate_until_filled(self, tmp_path: Path) -> None:
        assert _scaffold(tmp_path) == 0
        stub = tmp_path / "dev" / ".cairn" / "model-selection-mapping.yml"
        assert stub.is_file()

        checker = _load_checker()
        # A fresh, unfilled mapping carries FILL ME -> the gate FAILS,
        # forcing the adopter to record their assignments (not silent-empty).
        rc = checker.check_mapping(stub, quiet=True)
        assert rc == 1, (
            f"Fresh scaffold stub is unfilled (carries FILL ME) and MUST fail "
            f"the gate to force the adopter to complete it; got exit code {rc}"
        )


# ---------------------------------------------------------------------------
# Fidelity check: pass / fail / missing
# ---------------------------------------------------------------------------

class TestFidelityCheck:
    @pytest.fixture(scope="class")
    def checker(self) -> ModuleType:
        return _load_checker()

    def test_filled_mapping_passes(self, tmp_path: Path, checker) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            "# Model selection mapping\n"
            "mapping:\n"
            "  - tier: high\n"
            "    model: vendor-a/flagship\n"
            "    date_verified: 2025-01-01\n"
            "    task_family: strategy\n"
            "    source: benchmark-jan-2025\n"
        )
        rc = checker.check_mapping(mapping, quiet=True)
        assert rc == 0, f"Fully filled mapping should pass; got {rc}"

    def test_unfilled_mapping_fails_nonzero(self, tmp_path: Path, checker) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            "mapping:\n"
            "  - tier: high\n"
            "    model: FILL ME\n"
            "    date_verified: FILL ME\n"
            "    task_family: strategy\n"
            "    source: FILL ME\n"
        )
        rc = checker.check_mapping(mapping, quiet=True)
        assert rc != 0, "Mapping with FILL ME should fail the gate"
        assert rc == 1, f"Expected exit code 1, got {rc}"

    def test_missing_mapping_exits_2(self, tmp_path: Path, checker) -> None:
        missing = tmp_path / "no-such.yml"
        rc = checker.check_mapping(missing, quiet=True)
        assert rc == 2, f"Missing mapping file should exit 2, got {rc}"

    def test_partial_fill_still_fails(self, tmp_path: Path, checker) -> None:
        """A partially filled mapping that still contains one FILL ME fails."""
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            "mapping:\n"
            "  - tier: high\n"
            "    model: vendor-a/flagship\n"
            "    date_verified: 2025-01-01\n"
            "    task_family: strategy\n"
            "    source: FILL ME\n"  # still unfilled
        )
        rc = checker.check_mapping(mapping, quiet=True)
        assert rc == 1, f"Partial fill with FILL ME should fail; got {rc}"

    def test_cli_failure_message_mentions_fill_me(
        self, tmp_path: Path, checker, capsys
    ) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text("mapping:\n  - tier: high\n    model: FILL ME\n")
        rc = checker.main(["--mapping", str(mapping)])
        assert rc == 1
        err = capsys.readouterr().err
        assert "FILL ME" in err

    def test_cli_success_no_error_output(
        self, tmp_path: Path, checker, capsys
    ) -> None:
        assert _scaffold(tmp_path) == 0
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            "mapping:\n"
            "  - tier: high\n"
            "    model: vendor/flagship\n"
            "    date_verified: 2025-01-01\n"
            "    task_family: strategy\n"
            "    source: benchmark\n"
        )
        installed = tmp_path / "dev" / "tools" / "check_model_selection.py"
        result = subprocess.run(
            [sys.executable, str(installed), "--mapping", str(mapping)],
            cwd=tmp_path, text=True, capture_output=True, check=False,
        )
        assert result.returncode == 0, result.stderr
        assert result.stderr == ""


# ---------------------------------------------------------------------------
# Full-line comments are not placeholders
# ---------------------------------------------------------------------------

class TestCommentsAreNotPlaceholders:
    """Full-line comments (leading spaces then ``#``) are skipped so the seeded
    stub's explanatory comments do not fail a hand-filled mapping, while
    trailing comments and value lines still fail."""

    @pytest.fixture(scope="class")
    def checker(self) -> ModuleType:
        return _load_checker()

    def test_hand_filled_stub_with_comments_kept_passes(
        self, tmp_path: Path, checker, monkeypatch
    ) -> None:
        stub_text = _STUB_SRC.read_text(encoding="utf-8")
        filled = (
            stub_text.replace("tier: FILL ME", "tier: high")
            .replace("model: FILL ME", "model: vendor-a/flagship-family")
            .replace("date_verified: FILL ME", "date_verified: 2026-10-18")
            .replace("task_family: FILL ME", "task_family: strategy")
            .replace("source: FILL ME", "source: maintainer")
        )
        assert "# " in filled and "FILL ME" in filled
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(filled, encoding="utf-8")
        assert checker.check_mapping(mapping, quiet=True) == 0
        assert _run_bare_checker(checker, mapping, monkeypatch) == 0

    def test_shipped_stub_fails(
        self, tmp_path: Path, checker, monkeypatch
    ) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(_STUB_SRC.read_text(encoding="utf-8"), encoding="utf-8")
        assert checker.check_mapping(mapping, quiet=True) == 1
        assert _run_bare_checker(checker, mapping, monkeypatch) == 1

    def test_trailing_comment_with_fill_me_on_value_line_fails(
        self, tmp_path: Path, checker, monkeypatch
    ) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            "mapping:\n"
            "  - tier: high\n"
            "    model: vendor-a/flagship  # FILL ME\n",
            encoding="utf-8",
        )
        assert checker.check_mapping(mapping, quiet=True) == 1
        assert _run_bare_checker(checker, mapping, monkeypatch) == 1

    def test_todo_fill_me_full_line_comment_above_filled_rows_passes(
        self, tmp_path: Path, checker, monkeypatch
    ) -> None:
        """The check attests shape, not intent: a full-line ``# TODO: FILL ME``
        comment above filled rows passes because full-line comments are skipped
        so the stub's own header comments can remain in place."""
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            "# TODO: FILL ME -- add medium-tier model here\n"
            "mapping:\n"
            "  - tier: high\n"
            "    model: vendor-a/flagship-family\n"
            "    date_verified: 2026-10-18\n"
            "    task_family: strategy\n"
            "    source: maintainer\n",
            encoding="utf-8",
        )
        assert checker.check_mapping(mapping, quiet=True) == 0
        assert _run_bare_checker(checker, mapping, monkeypatch) == 0


# ---------------------------------------------------------------------------
# Row requirement
# ---------------------------------------------------------------------------

class TestAMappingNeedsAtLeastOneRow:
    @pytest.fixture(scope="class")
    def checker(self) -> ModuleType:
        return _load_checker()

    def test_empty_mapping_list_with_comments_fails_on_both_paths(
        self, tmp_path: Path, checker, monkeypatch, capsys
    ) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            "# Header comment\n"
            "mapping: []\n",
            encoding="utf-8",
        )
        assert checker.check_mapping(mapping, quiet=False) == 1
        err_yaml = capsys.readouterr().err
        assert "no rows" in err_yaml
        assert "FILL ME" not in err_yaml

        assert _run_bare_checker(checker, mapping, monkeypatch) == 1

    def test_comments_only_file_exits_1_bare_and_3_with_yaml(
        self, tmp_path: Path, checker, monkeypatch
    ) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text("# Only comments here\n", encoding="utf-8")
        assert checker.check_mapping(mapping, quiet=True) == 3
        assert _run_bare_checker(checker, mapping, monkeypatch) == 1

    @pytest.mark.parametrize(
        "body",
        [
            "other_key: 1\n",
            "mapping: not-a-list\n",
            "mapping: {}\n",
        ],
    )
    def test_missing_or_non_list_mapping_exits_1_with_yaml(
        self, tmp_path: Path, checker, body: str
    ) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(body, encoding="utf-8")
        assert checker.check_mapping(mapping, quiet=True) == 1


# ---------------------------------------------------------------------------
# Parsed values scanned when PyYAML is present
# ---------------------------------------------------------------------------

class TestParsedValuesAreScannedWhenYamlIsPresent:
    @pytest.fixture(scope="class")
    def checker(self) -> ModuleType:
        return _load_checker()

    @pytest.mark.parametrize(
        "body",
        [
            "mapping:\n  - tier: high\n    model: |\n      # FILL ME\n",
            "mapping:\n  - tier: high\n    model: FILL\n      ME\n",
            'mapping:\n  - tier: high\n    model: "FILL\n      ME"\n',
            'mapping:\n  - tier: high\n    model: "FILL \\\n      ME"\n',
            'mapping:\n  - tier: high\n    model: "FILL\\x20ME"\n',
            "mapping:\n  - tier: high\n    model: !!binary RklMTCBNRQ==\n",
            'mapping:\n  - tier: high\n    extra: !!set {"FILL\\x20ME"}\n',
            'mapping:\n  - tier: high\n    "FILL\\x20ME": vendor-a/flagship\n',
        ],
    )
    def test_parsed_value_carrying_fill_me_fails(
        self, tmp_path: Path, checker, body: str
    ) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(body, encoding="utf-8")
        assert checker.check_mapping(mapping, quiet=True) == 1


# ---------------------------------------------------------------------------
# Merge keys refused and depth / aliasing bounds
# ---------------------------------------------------------------------------

class TestMergeKeysAreRefused:
    @pytest.fixture(scope="class")
    def checker(self) -> ModuleType:
        return _load_checker()

    def test_merge_key_chain_exits_3_within_timeout(self, tmp_path: Path) -> None:
        lines = ["l0: &l0 {k0: 1}"]
        for i in range(1, 25):
            prev = f"*l{i - 1}"
            lines.append(f"l{i}: &l{i} {{<<: [{prev}, {prev}], k{i}: 1}}")
        lines.append("mapping:\n  - tier: high\n    model: vendor-a/flagship\n")
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text("\n".join(lines), encoding="utf-8")

        proc = subprocess.run(
            [sys.executable, str(_CHECKER_SRC), "--mapping", str(mapping)],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        assert proc.returncode == 3
        assert "not valid YAML" in proc.stderr


class TestValueScanVisitsEachObjectOnce:
    def test_nested_alias_document_completes_quickly(self, tmp_path: Path) -> None:
        lines = ['a0: &a0 ["vendor-a/flagship", "vendor-a/flagship"]']
        for i in range(1, 23):
            prev = f"*a{i - 1}"
            lines.append(f"a{i}: &a{i} [{prev}, {prev}]")
        lines.append("mapping:\n  - tier: high\n    model: vendor-a/flagship\n")
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text("\n".join(lines), encoding="utf-8")

        proc = subprocess.run(
            [sys.executable, str(_CHECKER_SRC), "--mapping", str(mapping)],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        assert proc.returncode == 0

    def test_deep_flow_sequence_exits_3_without_traceback(
        self, tmp_path: Path, capsys
    ) -> None:
        checker = _load_checker()
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            "mapping:\n  - tier: high\n    extra: " + ("[" * 5000) + ("]" * 5000) + "\n",
            encoding="utf-8",
        )
        rc = checker.main(["--mapping", str(mapping)])
        assert rc == 3
        err = capsys.readouterr().err
        assert "not valid YAML" in err
        assert "Traceback" not in err


# ---------------------------------------------------------------------------
# Checker messages carry no parsed value
# ---------------------------------------------------------------------------

class TestCheckerMessagesCarryNoParsedValue:
    def test_escape_sequences_in_values_never_reach_output(
        self, tmp_path: Path, capsys
    ) -> None:
        checker = _load_checker()
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text(
            'mapping:\n  - tier: high\n    model: "\\e]0;PWNED\\aFILL\\x20ME"\n',
            encoding="utf-8",
        )
        assert checker.main(["--mapping", str(mapping)]) == 1
        captured = capsys.readouterr()
        assert "\x1b" not in captured.out and "\x1b" not in captured.err
        assert "\x07" not in captured.out and "\x07" not in captured.err

        no_row = tmp_path / "no-row.yml"
        no_row.write_text(
            'mapping: []\nnote: "\\e]0;PWNED\\a"\n',
            encoding="utf-8",
        )
        assert checker.main(["--mapping", str(no_row)]) == 1
        captured_no_row = capsys.readouterr()
        assert "\x1b" not in captured_no_row.out and "\x1b" not in captured_no_row.err
        assert "\x07" not in captured_no_row.out and "\x07" not in captured_no_row.err
        assert "FILL ME" not in captured_no_row.err


# ---------------------------------------------------------------------------
# Bare-path residual and docstring
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Repository's own mapping passes
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Corpus and named spelling table
# ---------------------------------------------------------------------------

_LEADS: tuple[tuple[str, str], ...] = (
    ("none", ""),
    ("space", "  "),
    ("tab", "\t"),
    ("nbsp", "\u00a0"),
    ("ff", "\x0c"),
    ("bom", "\ufeff"),
)

_BREAKS: tuple[tuple[str, str], ...] = (
    ("crlf", "\r\n"),
    ("lf", "\n"),
    ("cr", "\r"),
    ("nel", "\x85"),
    ("ls", "\u2028"),
    ("ps", "\u2029"),
)

_POSITIONS: tuple[str, ...] = ("comment", "value", "row")


def _build_generated_corpus() -> list[tuple[str, str, int]]:
    """Build 108 files: 6 leads x 6 breaks x 3 positions.
    Returns (case_id, text, expected_bare_rc) tuples."""
    cases: list[tuple[str, str, int]] = []
    for lead_name, lead in _LEADS:
        for brk_name, brk in _BREAKS:
            for pos in _POSITIONS:
                if pos == "comment":
                    text = (
                        f"{lead}# FILL ME{brk}"
                        f"mapping:{brk}"
                        f"  - tier: high{brk}"
                        f"    model: vendor-a/flagship{brk}"
                    )
                    # Only empty or ASCII spaces before '#' makes a comment.
                    expected_rc = 0 if lead in ("", "  ") else 1
                elif pos == "value":
                    text = (
                        f"# header{brk}"
                        f"mapping:{brk}"
                        f"  - tier: high{brk}"
                        f"{lead}model: FILL ME{brk}"
                    )
                    expected_rc = 1
                else:
                    text = (
                        f"# header{brk}"
                        f"mapping:{brk}"
                        f"{lead}- tier: high{brk}"
                        f"    model: vendor-a/flagship{brk}"
                    )
                    # Only empty or ASCII spaces before '- tier:' matches row regex.
                    expected_rc = 0 if lead in ("", "  ") else 1
                cases.append((f"{lead_name}-{brk_name}-{pos}", text, expected_rc))
    assert len(cases) == 108
    return cases


#: Named spelling table: (name, text, bare_rc, yaml_rc, engine_unfilled, category).
_NAMED_SPELLINGS: tuple[tuple[str, str, int, int, bool, str], ...] = (
    (
        "block-scalar-hash-fill-me",
        "mapping:\n  - tier: high\n    model: |\n      # FILL ME\n",
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "folded-plain-fill-me",
        "mapping:\n  - tier: high\n    model: FILL\n      ME\n",
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "folded-quoted-fill-me",
        'mapping:\n  - tier: high\n    model: "FILL\n      ME"\n',
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "line-continuation-fill-me",
        'mapping:\n  - tier: high\n    model: "FILL \\\n      ME"\n',
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "hex-escape-fill-me",
        'mapping:\n  - tier: high\n    model: "FILL\\x20ME"\n',
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "repeated-empty-mapping-key",
        "mapping:\n  - tier: high\n    model: vendor-a/flagship\nmapping: []\n",
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "binary-tag-fill-me",
        "mapping:\n  - tier: high\n    model: !!binary RklMTCBNRQ==\n",
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "set-tag-fill-me",
        'mapping:\n  - tier: high\n    extra: !!set {"FILL\\x20ME"}\n',
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "row-under-other-key",
        "mapping: []\nother:\n  - tier: high\n",
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "row-inside-block-scalar",
        "mapping: []\nnote: |\n  - tier: high\n",
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "row-inside-multiline-quoted-value",
        'mapping: []\nnote: "hello\n  - tier: high"\n',
        0,
        1,
        False,
        "stricter_with_yaml",
    ),
    (
        "one-line-list-first-key-not-tier",
        "mapping: [{model: vendor-a/flagship, tier: high}]\n",
        1,
        0,
        True,
        "looser_with_yaml",
    ),
    (
        "mapping-item-without-tier-key",
        "mapping:\n  - model: vendor-a/flagship\n",
        1,
        0,
        True,
        "looser_with_yaml",
    ),
    (
        "list-of-non-mappings",
        "mapping:\n  - vendor-a/flagship\n",
        1,
        0,
        True,
        "looser_with_yaml",
    ),
    (
        "tier-colon-inside-another-value",
        'mapping:\n  - model: "tier: high"\n',
        1,
        0,
        True,
        "looser_with_yaml",
    ),
    (
        "double-quoted-tier-key",
        'mapping:\n  - "tier": high\n    model: vendor-a/flagship\n',
        0,
        0,
        False,
        "agreed_after_widening",
    ),
    (
        "single-quoted-tier-key",
        "mapping:\n  - 'tier': high\n    model: vendor-a/flagship\n",
        0,
        0,
        False,
        "agreed_after_widening",
    ),
    (
        "one-line-list-starting-with-tier",
        "mapping: [{tier: high, model: vendor-a/flagship}]\n",
        0,
        0,
        False,
        "agreed_after_widening",
    ),
    (
        "comments-only-file",
        "# only a comment\n",
        1,
        3,
        True,
        "comments_only",
    ),
)


class TestEngineAndCheckerAgreeOnUnfilled:
    @pytest.fixture(scope="class")
    def checker(self) -> ModuleType:
        return _load_checker()

    def test_generated_108_corpus_on_bare_checker(
        self, tmp_path: Path, checker, monkeypatch
    ) -> None:
        corpus = _build_generated_corpus()
        for case_id, text, expected_rc in corpus:
            mapping = tmp_path / f"{case_id}.yml"
            mapping.write_bytes(text.encode("utf-8"))
            actual_rc = _run_bare_checker(checker, mapping, monkeypatch)
            assert actual_rc == expected_rc, (
                f"{case_id}: expected bare rc {expected_rc}, got {actual_rc}"
            )

    def test_named_spelling_table_on_bare_and_yaml_checker(
        self, tmp_path: Path, checker, monkeypatch
    ) -> None:
        for name, text, expected_bare, expected_yaml, _eng, category in _NAMED_SPELLINGS:
            mapping = tmp_path / f"{name}.yml"
            mapping.write_text(text, encoding="utf-8")
            bare_rc = _run_bare_checker(checker, mapping, monkeypatch)
            yaml_rc = checker.check_mapping(mapping, quiet=True)
            assert bare_rc == expected_bare, (
                f"{name}: expected bare rc {expected_bare}, got {bare_rc}"
            )
            assert yaml_rc == expected_yaml, (
                f"{name}: expected yaml rc {expected_yaml}, got {yaml_rc}"
            )
            if category == "stricter_with_yaml":
                assert bare_rc == 0 and yaml_rc == 1, name
            elif category == "looser_with_yaml":
                assert bare_rc == 1 and yaml_rc == 0, name
            elif category == "agreed_after_widening":
                assert bare_rc == 0 and yaml_rc == 0, name
            elif category == "comments_only":
                assert bare_rc == 1 and yaml_rc == 3, name
            else:
                pytest.fail(f"unexpected category {category} for {name}")


# ---------------------------------------------------------------------------
# Structural validity: yaml.safe_load + graceful
# degradation when PyYAML is absent.
# ---------------------------------------------------------------------------

class TestStructuralValidity:
    @pytest.fixture(scope="class")
    def checker(self) -> ModuleType:
        return _load_checker()


    def test_malformed_yaml_filled_fails_3(
        self, tmp_path: Path, checker
    ) -> None:
        """A filled (no FILL ME) but malformed-YAML mapping passes the sentinel
        scan yet fails the structural check -- exit 3, not a silent pass that
        crashes the loader later."""
        mapping = tmp_path / "model-selection-mapping.yml"
        # Unbalanced flow sequence -> yaml.safe_load raises YAMLError. No
        # "FILL ME" present, so it clears the sentinel scan.
        mapping.write_text("mapping: [unclosed\n  - tier: high\n")
        rc = checker.check_mapping(mapping, quiet=True)
        assert rc == 3, f"Malformed YAML should exit 3, got {rc}"

    def test_non_mapping_top_level_fails_3(
        self, tmp_path: Path, checker
    ) -> None:
        """A filled file that parses but is not a top-level mapping (e.g. a bare
        list) fails structurally -- the loader expects a mapping."""
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text("- tier: high\n- tier: low\n")
        rc = checker.check_mapping(mapping, quiet=True)
        assert rc == 3, f"Non-mapping top level should exit 3, got {rc}"

    def test_malformed_message_is_clean(
        self, tmp_path: Path, checker, capsys
    ) -> None:
        mapping = tmp_path / "model-selection-mapping.yml"
        mapping.write_text("mapping: [unclosed\n")
        rc = checker.main(["--mapping", str(mapping)])
        assert rc == 3
        err = capsys.readouterr().err
        assert "not valid YAML" in err
        assert "Traceback" not in err

    def test_pyyaml_absent_degrades_gracefully(
        self, tmp_path: Path, checker, capsys, monkeypatch
    ) -> None:
        """With PyYAML unavailable, structural validation is skipped (a clean
        note, not a ModuleNotFoundError traceback) and the sentinel-only result
        stands -- the gate never crashes a dependency-bare CI."""
        real_import = builtins.__import__

        def _no_yaml(name, *args, **kwargs):
            if name == "yaml":
                raise ImportError("simulated: PyYAML not installed")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", _no_yaml)

        mapping = tmp_path / "model-selection-mapping.yml"
        # A filled mapping that is ALSO malformed YAML: with PyYAML absent the
        # structural check is skipped, so this still PASSES (sentinel-only) --
        # proving the dependency is genuinely optional, not silently enforced.
        mapping.write_text("mapping: [unclosed\n  - tier: high\n")
        rc = checker.check_mapping(mapping, quiet=False)
        assert rc == 0, "PyYAML-absent must degrade to sentinel-only pass"
        err = capsys.readouterr().err
        assert "structural validation skipped" in err
        assert "PyYAML not installed" in err


# ---------------------------------------------------------------------------
# Interactive capture (foldback #2): fill the stub at install so the gate ships
# green; non-interactive / CI keeps the FILL ME stub fallback.
# ---------------------------------------------------------------------------

def _seed_stub(target: Path) -> Path:
    """Seed the FILL-ME stub at its install destination under *target*."""
    mapping = target / "dev" / ".cairn" / "model-selection-mapping.yml"
    mapping.parent.mkdir(parents=True, exist_ok=True)
    mapping.write_text(_STUB_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    return mapping


class TestInteractiveCapture:
    @pytest.mark.parametrize("case", ["fresh", "filled", "hard-linked", "skipped-frontier"])
    def test_interactive_install_fills_the_stub_without_overwriting_or_writing_through_a_link(
        self, tmp_path: Path, monkeypatch, case: str,
    ) -> None:
        """Promise: an interactive install fills the FILL ME stub from the
        answers (a ``:`` in an answer included), so the fidelity check passes;
        it never overwrites a mapping that is already filled; and it never
        writes through a hard link, so the other name keeps its bytes."""

        class Terminal(io.StringIO):
            def isatty(self) -> bool:
                return True

        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: Demo\ntest_command: pytest\nmodules:\n"
            "  - model-selection\n", encoding="utf-8"
        )
        mapping = tmp_path / "dev" / ".cairn" / "model-selection-mapping.yml"

        def install(answers: list[str]) -> int:
            monkeypatch.setattr(sys, "stdin", Terminal("\n".join(answers) + "\n"))
            return scaffold_main([
                "--config", str(cfg), "--target", str(tmp_path),
                "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
            ])

        # High is filled; medium and low are skipped; frontier is last.
        answers = ["vendor:flagship-v2", "2025-06-01", "strategy: review",
                   "price: $15/1M", "", ""]
        if case == "skipped-frontier":
            answers.append("")
        else:
            answers.extend(["vendor:frontier", "2025-06-02", "architecture",
                            "recorded for C1"])
        other_name = tmp_path / "other-name"
        if case == "hard-linked":
            mapping.parent.mkdir(parents=True)
            mapping.write_bytes(_STUB_SRC.read_bytes())
            os.link(mapping, other_name)
        assert install(answers) == 0
        mapping_text = mapping.read_text(encoding="utf-8")
        if case == "skipped-frontier":
            assert "tier: frontier" not in mapping_text
        else:
            assert "tier: frontier" in mapping_text
        if case == "filled":
            settled = mapping.read_bytes()
            assert install(["other/model", "", "", "", "", "", "", "", "", ""]) == 0
            assert mapping.read_bytes() == settled
        assert _load_checker().main(["--mapping", str(mapping)]) == 0
        if case == "hard-linked":
            assert other_name.read_bytes() == _STUB_SRC.read_bytes()
            assert mapping.stat().st_nlink == 1

    def test_full_noninteractive_scaffold_keeps_stub(self, tmp_path: Path) -> None:
        """The CLI wiring: a full scaffold install in a non-TTY test run leaves
        the FILL ME stub (the gate then flags it)."""
        assert _scaffold(tmp_path) == 0
        mapping = tmp_path / "dev" / ".cairn" / "model-selection-mapping.yml"
        assert mapping.is_file() and "FILL ME" in mapping.read_text()


class TestNoticeOnEveryInstallPath:


    def test_noninteractive_install_prints_notice(self, tmp_path: Path, capsys) -> None:
        assert _scaffold(tmp_path) == 0
        assert "NOTE (model-selection)" in capsys.readouterr().out

    def test_plan_stage_and_apply_print_after_success(self, tmp_path: Path, capsys) -> None:
        assert _scaffold(tmp_path) == 0
        capsys.readouterr()
        base = ["upgrade", "--target", str(tmp_path),
                "--cairn-root", str(CAIRN_ROOT)]
        for action in ("--plan", "--stage", "--apply"):
            assert scaffold_main(base + [action]) == 0
            out = capsys.readouterr().out
            assert "NOTE (model-selection)" in out, action
            assert out.rstrip().endswith("Mapping-record schema\"."), action

    def test_other_module_does_not_print_notice(self, tmp_path: Path, capsys) -> None:
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n",
            encoding="utf-8",
        )
        assert scaffold_main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ]) == 0
        assert "NOTE (model-selection)" not in capsys.readouterr().out
        assert scaffold_main([
            "upgrade", "--target", str(tmp_path), "--cairn-root",
            str(CAIRN_ROOT), "--plan",
        ]) == 0
        assert "NOTE (model-selection)" not in capsys.readouterr().out

    def test_refused_apply_prints_no_notice(self, tmp_path: Path, capsys) -> None:
        assert _scaffold(tmp_path) == 0
        capsys.readouterr()
        assert scaffold_main([
            "upgrade", "--target", str(tmp_path), "--cairn-root",
            str(CAIRN_ROOT), "--apply",
        ]) != 0
        assert "NOTE (model-selection)" not in capsys.readouterr().out

    def test_adopting_mapping_module_prints_notice(self, tmp_path: Path, capsys) -> None:
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n",
            encoding="utf-8",
        )
        assert scaffold_main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ]) == 0
        capsys.readouterr()
        assert scaffold_main([
            "upgrade", "--target", str(tmp_path), "--cairn-root",
            str(CAIRN_ROOT), "--adopt-module", "model-selection",
        ]) == 0
        out = capsys.readouterr().out
        assert "Adopted module 'model-selection'" in out
        assert "NOTE (model-selection)" in out


class TestNoticeTextIgnoresFileContent:


    @pytest.mark.parametrize("shape", ["control-chars", "non-utf8", "link", "directory"])
    def test_notice_and_refusals_never_echo_mapping_content_or_link_target(
        self, tmp_path: Path, capsys, shape: str,
    ) -> None:
        """Promise: whatever the mapping file holds (escape characters,
        non-text bytes) or points at (a link), nothing the install or upgrade
        prints repeats its content or the link's target.  A non-text mapping
        is reached through the install, because ``upgrade --plan`` cannot read
        it."""
        mapping = tmp_path / "dev" / ".cairn" / "model-selection-mapping.yml"
        if shape == "non-utf8":
            mapping.parent.mkdir(parents=True)
            mapping.write_bytes(b"distinctive-content\xff")
            assert _scaffold(tmp_path) == 0
        else:
            assert _scaffold(tmp_path) == 0
            if shape == "control-chars":
                mapping.write_text(
                    "mapping:\n  - tier: high\n"
                    "    model: FILL ME distinctive-content\x1b\x07\n",
                    encoding="utf-8",
                )
            elif shape == "link":
                mapping.unlink()
                make_symlink(mapping, tmp_path / "distinctive-target")
            else:
                mapping.unlink()
                mapping.mkdir()
            capsys.readouterr()
            rc = scaffold_main(["upgrade", "--target", str(tmp_path),
                                "--cairn-root", str(CAIRN_ROOT), "--plan"])
            assert (rc != 0) == (shape == "link")
        captured = capsys.readouterr()
        shown = captured.out + captured.err
        if shape != "link":
            assert "NOTE (model-selection)" in captured.out
        assert "distinctive-content" not in shown
        assert "distinctive-target" not in shown
        assert "\x1b" not in shown and "\x07" not in shown


class TestCaptureWritesByReplacing:
    # Declared exception (internal hook): Swaps a link in during the prompt callback of private capture_model_selection_mapping(prompt=...). Public install reads input() with no hook, so no pu.
    def test_link_swapped_during_answers_refused(self, tmp_path: Path) -> None:
        mapping = _seed_stub(tmp_path)
        victim = tmp_path / "victim"
        victim.write_bytes(b"outside")
        def swap(_prompt: str) -> str:
            mapping.unlink()
            make_symlink(mapping, victim)
            return "vendor/family"
        with pytest.raises(ScaffoldSecurityError):
            capture_model_selection_mapping(tmp_path, prompt=swap)
        assert victim.read_bytes() == b"outside"

    def test_real_interactive_install_refuses_link_without_leaking_target(
        self, tmp_path: Path, monkeypatch, capsys
    ) -> None:
        from install._scaffold import cli

        class Terminal(io.StringIO):
            def isatty(self) -> bool:
                return True

        monkeypatch.setattr(cli.sys, "stdin", Terminal())
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: Demo\ntest_command: pytest\nmodules:\n"
            "  - model-selection\n", encoding="utf-8"
        )
        mapping = tmp_path / "dev/.cairn/model-selection-mapping.yml"
        mapping.parent.mkdir(parents=True)
        victim = tmp_path / "distinctive-outside-file"
        victim.write_bytes(_STUB_SRC.read_bytes())
        make_symlink(mapping, victim)
        before = victim.read_bytes()
        assert scaffold_main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ]) == 2
        captured = capsys.readouterr()
        assert "error: model-selection capture refused (containment)" in captured.err
        assert "Replace it with a regular file" in captured.err
        assert "distinctive-outside-file" not in captured.err
        refusal = next(
            line for line in captured.err.splitlines()
            if line.startswith("error: model-selection capture refused")
        )
        assert str(tmp_path) not in refusal
        assert victim.read_bytes() == before
        assert not (tmp_path / "dev/.cairn/cairn-lock.yml").exists()


class TestCairnMeterModelsAlignment:
    """Self-check that Cairn's external meter model config agrees with model-selection-mapping."""

    def test_meter_models_config_matches_model_selection_mapping(self) -> None:
        import yaml

        meter_path = CAIRN_ROOT / "dev" / "tools" / "meter.py"
        spec = importlib.util.spec_from_file_location("meter_selfcheck", meter_path)
        assert spec is not None and spec.loader is not None
        meter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(meter)

        models_raw = (CAIRN_ROOT / "dev" / ".cairn" / "meter-models.json").read_bytes()
        cfg = meter.validate_models_config_bytes(models_raw)
        assert cfg["tiers"] == ["frontier", "high", "medium", "low"]

        mapping = yaml.safe_load(
            (CAIRN_ROOT / "dev" / ".cairn" / "model-selection-mapping.yml").read_text(
                encoding="utf-8"
            )
        )["mapping"]
        by_family = {str(row["model"]).lower(): row["tier"] for row in mapping}
        assert set(by_family) == {
            "fable", "astra", "carbon",
            "opus", "sol", "argon",
            "sonnet", "terra", "neon",
            "haiku", "luna", "hydrogen",
        }
        assert {k for k, v in by_family.items() if v == "frontier"} == {
            "fable", "astra", "carbon",
        }
        assert {k for k, v in by_family.items() if v == "high"} == {
            "opus", "sol", "argon",
        }
        samples = {
            "fable": "claude-fable-5-2",
            "astra": "gemini-4-astra-high",
            "carbon": "gemini-4-carbon-xhigh",
            "opus": "claude-opus-5-5",
            "sol": "gpt-6.2-sol",
            "argon": "gemini-4-argon-high",
            "sonnet": "claude-sonnet-4-6",
            "terra": "gpt-6.1-terra",
            "neon": "gemini-4-neon-high",
            "haiku": "claude-haiku-4-5-20251001",
            "luna": "gpt-6-luna",
            "hydrogen": "gemini-4-hydrogen-xhigh",
        }
        for family, model_id in samples.items():
            assert meter._resolve_model_tier(model_id, cfg) == by_family[family]
