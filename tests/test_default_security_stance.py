"""Literal selection-contract pins for the default security stance.

Guards:
- install._scaffold.config.security_modules
- install._scaffold.config.security_settings
- install._scaffold.config.expand_preset
- install._scaffold.config.format_profile_summary
- install._scaffold.cli._fresh_selection
- install._scaffold.config._DEFAULT_ON_MODULES
- install._scaffold.config._PRESETS
- install._scaffold.config._TOKEN_GATED_MODULES

"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import expand_preset, format_profile_summary, main, read_lockfile  # noqa: E402

PRESETS = ("solo-greenfield", "collaborative-team", "high-rigor-legacy")
NO_PRESET_MODULE_SENTINELS = {
    "lifecycle-metrics": "dev/tools/lifecycle_metrics.py",
    "reflections": "dev/reflections/README.md",
    "claim-check": "dev/tools/_prose/claims.py",
    "fold-back-ledger": "dev/.cairn/cairn_foldback.md",
    "documentation-plan": "dev/DOCUMENTATION_PLAN.md",
    "content-security": "dev/tools/security.py",
    "security": "dev/tools/_security/audit/__init__.py",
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
    assert (target / "dev" / "tools" / "security.py").is_file()


def test_an_exact_list_includes_the_required_scanner(
        tmp_path: Path) -> None:
    rc, target = _install(tmp_path, "modules:\n  - claim-check\n")
    assert rc == 0
    assert (target / "dev" / "tools" / "security.py").is_file()
    assert (target / "dev" / "modules" / "security.md").is_file()


def test_empty_list_installs_only_the_baseline(tmp_path: Path) -> None:
    rc, target = _install(tmp_path, "python_package: mypkg\nmodules: []\n")
    assert rc == 0
    assert (target / "dev" / "tools" / "security.py").is_file()
    assert not (target / "dev" / "tools" / "_security" / "audit" / "__init__.py").exists()


def test_python_security_is_selected_when_the_token_is_declared(
        tmp_path: Path) -> None:
    rc, target = _install(
        tmp_path, "preset: solo-greenfield\npython_package: mypkg\n")
    assert rc == 0
    assert (target / "dev" / "tools" / "_security" / "audit" / "__init__.py").is_file()
    assert "python-security" in read_lockfile(target)["security"]["checks"]


def test_python_audit_duty_is_absent_without_the_token(tmp_path: Path) -> None:
    rc, target = _install(tmp_path, "preset: solo-greenfield\n")
    assert rc == 0
    assert "python-security" not in read_lockfile(target)["security"]["checks"]


def test_the_token_gate_does_not_override_modules_remove() -> None:
    modules, _summary = expand_preset({
        "preset": "solo-greenfield",
        "python_package": "mypkg",
        "modules_remove": ["python-security"],
    })
    assert "python-security" not in _summary["security"]["checks"]


def test_content_security_removal_is_superseded_loudly() -> None:
    modules, summary = expand_preset({
        "preset": "solo-greenfield",
        "modules_remove": ["content-security"],
    })
    assert modules.count("content-security") == 1
    assert not summary["removed_default_on"]
    assert summary["staffability_warnings"]


@pytest.mark.parametrize("value", ["{{python_package}}", "   "])
def test_unfilled_python_package_token_does_not_select_through_public_roster(
        value: str) -> None:
    modules, _summary = expand_preset({
        "preset": "solo-greenfield", "python_package": value,
    })
    assert "python-security" not in _summary["security"]["checks"]

    healthy, _summary = expand_preset({
        "preset": "solo-greenfield", "python_package": "mypkg",
    })
    assert "security" in healthy and "python-security" in _summary["security"]["checks"]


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
    assert "security" in _summary_roster(summary)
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
    assert _summary_roster(exact_summary) == {"claim-check", "content-security"}
    assert "Token-gated (selected by a declared token)" not in exact_summary


def test_a_declared_token_never_conscripts_a_module_into_an_exact_list(
        tmp_path: Path) -> None:
    rc, target = _install(
        tmp_path,
        "python_package: mypkg\nmodules:\n  - claim-check\n",
    )
    assert rc == 0
    assert not (target / "dev" / "tools" / "_security" / "audit" / "__init__.py").exists()


def test_upgrade_offers_only_the_additional_security_toolset(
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
    assert "security" in output.split("new modules available (opt-in)", 1)[1]
    assert "content-security" not in output.split("new modules available (opt-in)", 1)[1].splitlines()[0]
    assert (target / "dev" / "tools" / "security.py").is_file()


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
    assert summary_modules == {"content-security", "security"}
    assert main(install) == 0
    installed_modules = {
        module for module, sentinel in NO_PRESET_MODULE_SENTINELS.items()
        if (target / sentinel).is_file()
    }
    assert summary_modules == installed_modules
