"""Literal selection-contract pins for the default security stance.

Guards:
- install._scaffold.config.expand_preset
- install._scaffold.config.format_profile_summary
- install/_scaffold/config.py

Whole-file guard reasons:
install/_scaffold/config.py — the tests exercise preset expansion, token gating and the installed module choices through the scaffold.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import expand_preset, format_profile_summary, main  # noqa: E402

PRESETS = ("solo-greenfield", "collaborative-team", "high-rigor-legacy")
NO_PRESET_MODULE_SENTINELS = {
    "lifecycle-metrics": "dev/tools/lifecycle_metrics.py",
    "reflections": "dev/reflections/README.md",
    "claim-check": "dev/tools/claim_check.py",
    "fold-back-ledger": "dev/.cairn/cairn_foldback.md",
    "documentation-plan": "dev/DOCUMENTATION_PLAN.md",
    "content-security": "dev/tools/content_scan.py",
    "security-verification": "dev/tools/security_verification.py",
    "python-security": "dev/tools/security_audit.py",
    "work-intents": "dev/tools/intent.py",
    "test-graph": "dev/tools/test_graph.py",
}


def _write_profile(path: Path, body: str) -> Path:
    path.write_text(
        "project_name: security-test\n"
        "test_command: pytest\n"
        + body,
        encoding="utf-8",
    )
    return path


def _install(tmp_path: Path, body: str) -> tuple[int, Path]:
    cfg = _write_profile(tmp_path / "profile.yml", body)
    target = tmp_path / "target"
    target.mkdir()
    rc = main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])
    return rc, target


def _summary_roster(output: str) -> set[str]:
    lines = output.splitlines()
    start = lines.index("Module roster (to install):") + 1
    roster = []
    for line in lines[start:]:
        if not line.startswith("  - "):
            break
        roster.append(line.removeprefix("  - "))
    return set(roster)


@pytest.mark.parametrize("preset", PRESETS)
def test_content_security_is_in_every_shipped_preset_roster(preset: str) -> None:
    modules, _summary = expand_preset({"preset": preset})
    assert "content-security" in modules


def test_content_security_reaches_the_no_key_default_shape(tmp_path: Path) -> None:
    rc, target = _install(tmp_path, "")
    assert rc == 0
    assert (target / "dev" / "tools" / "content_scan.py").is_file()


def test_an_exact_modules_list_is_never_widened_by_the_default_on_module(
        tmp_path: Path) -> None:
    rc, target = _install(tmp_path, "modules:\n  - claim-check\n")
    assert rc == 0
    assert not (target / "dev" / "tools" / "content_scan.py").exists()
    assert not (target / "dev" / "modules" / "content-security.md").exists()


def test_modules_empty_list_opts_out_entirely(tmp_path: Path) -> None:
    rc, target = _install(tmp_path, "python_package: mypkg\nmodules: []\n")
    assert rc == 0
    assert not (target / "dev" / "tools" / "content_scan.py").exists()
    assert not (target / "dev" / "tools" / "security_audit.py").exists()


def test_python_security_is_selected_when_the_token_is_declared(
        tmp_path: Path) -> None:
    rc, target = _install(
        tmp_path, "preset: solo-greenfield\npython_package: mypkg\n")
    assert rc == 0
    assert (target / "dev" / "tools" / "security_audit.py").is_file()


def test_python_security_is_absent_without_the_token(tmp_path: Path) -> None:
    rc, target = _install(tmp_path, "preset: solo-greenfield\n")
    assert rc == 0
    assert not (target / "dev" / "tools" / "security_audit.py").exists()


def test_the_token_gate_does_not_override_modules_remove() -> None:
    modules, _summary = expand_preset({
        "preset": "solo-greenfield",
        "python_package": "mypkg",
        "modules_remove": ["python-security"],
    })
    assert "python-security" not in modules


def test_content_security_opts_out_loudly() -> None:
    modules, summary = expand_preset({
        "preset": "solo-greenfield",
        "modules_remove": ["content-security"],
    })
    assert "content-security" not in modules
    assert summary["removed_default_on"] == ["content-security"]


@pytest.mark.parametrize("value", ["{{python_package}}", "   "])
def test_unfilled_python_package_token_does_not_select_through_public_roster(
        value: str) -> None:
    modules, _summary = expand_preset({
        "preset": "solo-greenfield", "python_package": value,
    })
    assert "python-security" not in modules

    healthy, _summary = expand_preset({
        "preset": "solo-greenfield", "python_package": "mypkg",
    })
    assert "python-security" in healthy


def test_the_profile_summary_names_the_token_gated_addition(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    summary = format_profile_summary({
        "preset": "solo-greenfield", "python_package": "mypkg",
    })
    assert (
        "Token-gated (selected by a declared token): python-security"
        in summary
    )

    cfg = _write_profile(tmp_path / "summary.yml",
                         "preset: solo-greenfield\npython_package: mypkg\n")
    assert main(["--summary", "--config", str(cfg)]) == 0
    summary = capsys.readouterr().out
    assert "python-security" in _summary_roster(summary)
    assert (
        "Token-gated (selected by a declared token): python-security"
        in summary
    )

    exact_cfg = _write_profile(
        tmp_path / "exact-summary.yml",
        "python_package: mypkg\nmodules:\n  - claim-check\n",
    )
    assert main(["--summary", "--config", str(exact_cfg)]) == 0
    exact_summary = capsys.readouterr().out
    assert _summary_roster(exact_summary) == {"claim-check"}
    assert "Token-gated (selected by a declared token)" not in exact_summary


def test_a_declared_token_never_conscripts_a_module_into_an_exact_list(
        tmp_path: Path) -> None:
    rc, target = _install(
        tmp_path,
        "python_package: mypkg\nmodules:\n  - claim-check\n",
    )
    assert rc == 0
    assert not (target / "dev" / "tools" / "security_audit.py").exists()


def test_a_new_default_on_module_stays_opt_in_for_an_existing_adopter(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc, target = _install(tmp_path, "modules:\n  - claim-check\n")
    assert rc == 0
    capsys.readouterr()
    rc = main([
        "upgrade", "--plan", "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT),
    ])
    captured = capsys.readouterr()
    assert rc == 0
    output = captured.out + captured.err
    assert "new modules available (opt-in)" in output
    assert "content-security" in output
    assert "dev/modules/content-security.md" not in output
    assert "dev/tools/content_scan.py" not in output
    assert not (target / "dev" / "tools" / "content_scan.py").exists()


def test_a_python_security_token_requires_an_explicit_install_choice(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cfg = _write_profile(tmp_path / "profile.yml", "python_package: mypkg\n")
    target = tmp_path / "target"
    target.mkdir()
    install = ["--config", str(cfg), "--target", str(target),
               "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]
    assert main(["--summary", "--config", str(cfg)]) == 1
    assert main(install) == 1
    assert not list(target.iterdir())
    result = capsys.readouterr()
    assert not result.out and "choose a preset or an explicit module list" in result.err

    _write_profile(cfg, "python_package: mypkg\nmodules:\n  - python-security\n")
    assert main(["--summary", "--config", str(cfg)]) == 0
    summary_modules = _summary_roster(capsys.readouterr().out)
    assert summary_modules == {"python-security"}
    assert main(install) == 0
    installed_modules = {
        module for module, sentinel in NO_PRESET_MODULE_SENTINELS.items()
        if (target / sentinel).is_file()
    }
    assert summary_modules == installed_modules
