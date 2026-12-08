"""Tests that ``issue-capture`` installs only the label tool for the profile's
forge (plan ``label-tool-for-configured-forge``).

Guards:
- install._scaffold.config.spec_applies
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.install.install_manifest
- install._scaffold.install.install_modules
- install._scaffold.install.resolve_forge
- install._scaffold.install.trusted_upstream
- install._scaffold.install.write_install_lockfile
- install._scaffold.cli.main
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._cmd_init_lock
- install._scaffold.upgrade._cmd_adopt_module

Covers: the row filter; the published catalog staying whole; install, lockfile
and manifest agreeing; the no-forge and unknown-forge warning (exit 0); upgrade
adding nothing it should not and removing nothing; ``--init-lock`` recording
what is on disk.

Run from the cairn repo root:
    python -m pytest tests/test_forge_label_tool.py
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from install import scaffold as s
from install._scaffold.config import ANY_FORGE, InstallSpec, spec_applies
from install._scaffold.install import (
    install_manifest, resolve_forge, trusted_upstream,
)
from install._scaffold.lockfile import _emit_lock_yaml, _sha256_hex

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
_SRC = CAIRN_ROOT / "templates" / "modules" / "team-gated" / "issue-capture"
_TOOLS = ("github", "gitlab")

_FULL_PROFILE = (
    'project_name: "Demo"\ntest_command: "pytest"\n{forge}'
    "age: greenfield\nsize: small\ncomplexity: simple\nlanguage: single\n"
    "human_team: solo\nagent_team: single\n"
)


def _install(target: Path, forge: str | None) -> int:
    cfg = target / "p.yml"
    cfg.write_text(
        "project_name: T\ntest_command: pytest\n"
        + (f"forge: {forge}\n" if forge else "")
        + "modules:\n  - issue-capture\n"
    )
    return s.main(["--config", str(cfg), "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"])


def _tool(target: Path, forge: str) -> Path:
    return target / "dev" / "tools" / f"bootstrap_{forge}_labels.py"


def _on_disk(target: Path) -> list[str]:
    return [f for f in _TOOLS if _tool(target, f).exists()]


def _locked(target: Path) -> list[str]:
    lock = s.read_lockfile(target)
    assert lock is not None
    return sorted(f for f in _TOOLS
                  if any(r["dst"] == f"dev/tools/bootstrap_{f}_labels.py"
                         for r in lock["files"]))


def _set_profile(target: Path, forge: str | None) -> None:
    path = target / "dev" / ".cairn" / "profile.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_FULL_PROFILE.format(
        forge=f"forge: {forge}\n" if forge else ""), encoding="utf-8")


def _upgrade(target: Path, *flags: str) -> int:
    return s.main(["upgrade", "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), *flags])


def _upgrade_apply(target: Path) -> None:
    assert _upgrade(target, "--stage") == 0
    assert _upgrade(target, "--apply") == 0


# ---------------------------------------------------------------------------
# The filter and the published catalog
# ---------------------------------------------------------------------------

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
    assert {f"dev/tools/bootstrap_{f}_labels.py" for f in _TOOLS} <= dsts
    # A forge passed with no module list does not narrow the catalog.
    assert install_manifest(None, forge="github") == install_manifest(None)
    mapped = trusted_upstream(CAIRN_ROOT).src_for_dst
    assert {f"dev/tools/bootstrap_{f}_labels.py" for f in _TOOLS} <= set(mapped)


@pytest.mark.parametrize("forge, expected", [
    ("github", ["github"]), ("gitlab", ["gitlab"]), (None, []),
    (ANY_FORGE, ["github", "gitlab"]),
])
def test_manifest_with_a_module_list_filters(forge, expected) -> None:
    rows = install_manifest(["issue-capture"], forge=forge)
    got = [f for f in _TOOLS
           if any(d == f"dev/tools/bootstrap_{f}_labels.py" for _s, d, _v in rows)]
    assert got == expected


# ---------------------------------------------------------------------------
# Install
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("forge", ["github", "gitlab"])
def test_install_writes_and_locks_only_the_configured_tool(
        tmp_path: Path, forge: str) -> None:
    assert _install(tmp_path, forge) == 0
    assert _on_disk(tmp_path) == [forge]
    assert _locked(tmp_path) == [forge]
    assert _tool(tmp_path, forge).read_bytes() == (
        _SRC / f"bootstrap_{forge}_labels.py").read_bytes()


@pytest.mark.parametrize("forge", [None, "bitbucket", "github/../x"])
def test_install_without_a_usable_forge_installs_neither_and_warns(
        tmp_path: Path, capsys: pytest.CaptureFixture[str],
        forge: str | None) -> None:
    assert _install(tmp_path, forge) == 0
    assert _on_disk(tmp_path) == []
    assert _locked(tmp_path) == []
    err = capsys.readouterr().err
    assert "no usable `forge:`" in err
    assert "bootstrap_github_labels.py" in err and "bootstrap_gitlab_labels.py" in err
    if forge:
        assert "unknown forge" in err


@pytest.mark.parametrize("forge", ["github", "gitlab", None, "bitbucket"])
def test_manifest_command_agrees_with_install(
        tmp_path: Path, capsys: pytest.CaptureFixture[str],
        forge: str | None) -> None:
    cfg = tmp_path / "p.yml"
    cfg.write_text("project_name: T\ntest_command: pytest\n"
                   + (f"forge: {forge}\n" if forge else "")
                   + "modules:\n  - issue-capture\n")
    assert s.main(["--config", str(cfg), "--manifest"]) == 0
    out = capsys.readouterr().out
    listed = [f for f in _TOOLS if f"dev/tools/bootstrap_{f}_labels.py" in out]
    target = tmp_path / "t"
    target.mkdir()
    assert _install(target, forge) == 0
    assert listed == _on_disk(target) == _locked(target)


# ---------------------------------------------------------------------------
# Upgrade
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("forge", ["github", "gitlab", None])
def test_upgrade_does_not_readd_the_other_tool_or_report_it_missing(
        tmp_path: Path, capsys: pytest.CaptureFixture[str],
        forge: str | None) -> None:
    assert _install(tmp_path, forge) == 0
    before = _on_disk(tmp_path)
    _set_profile(tmp_path, forge)
    capsys.readouterr()
    assert _upgrade(tmp_path, "--plan") == 0
    plan = capsys.readouterr().out
    assert "bootstrap_" not in plan or "missing" not in plan
    _upgrade_apply(tmp_path)
    assert _on_disk(tmp_path) == before == _locked(tmp_path)


def test_forge_set_later_installs_the_matching_tool(tmp_path: Path) -> None:
    assert _install(tmp_path, None) == 0
    assert _on_disk(tmp_path) == []
    _set_profile(tmp_path, "gitlab")
    _upgrade_apply(tmp_path)
    assert _on_disk(tmp_path) == ["gitlab"] == _locked(tmp_path)


def test_tree_locked_with_both_keeps_both(tmp_path: Path) -> None:
    assert _install(tmp_path, "github") == 0
    gitlab = _tool(tmp_path, "gitlab")
    shutil.copy(_SRC / "bootstrap_gitlab_labels.py", gitlab)
    lock = s.read_lockfile(tmp_path)
    assert lock is not None
    record = next(dict(r) for r in lock["files"]
                  if r["dst"].endswith("bootstrap_github_labels.py"))
    record.update(src=record["src"].replace("github", "gitlab"),
                  dst=record["dst"].replace("github", "gitlab"),
                  hash="sha256:" + _sha256_hex(gitlab.read_bytes()))
    lock["files"].append(record)
    (tmp_path / "dev/.cairn/cairn-lock.yml").write_text(
        _emit_lock_yaml(lock), encoding="utf-8")
    _set_profile(tmp_path, "github")
    _upgrade_apply(tmp_path)
    assert _on_disk(tmp_path) == list(_TOOLS) == _locked(tmp_path)


@pytest.mark.parametrize("have", [["github"], ["gitlab"], ["github", "gitlab"], []])
def test_init_lock_records_exactly_the_files_on_disk(
        tmp_path: Path, have: list[str]) -> None:
    assert _install(tmp_path, "github") == 0
    _tool(tmp_path, "github").unlink()
    for forge in have:
        shutil.copy(_SRC / f"bootstrap_{forge}_labels.py", _tool(tmp_path, forge))
    (tmp_path / "dev/.cairn/cairn-lock.yml").unlink()
    _set_profile(tmp_path, None)
    assert _upgrade(tmp_path, "--init-lock") == 0
    assert _on_disk(tmp_path) == have == _locked(tmp_path)


@pytest.mark.parametrize("forge", ["github", "gitlab"])
def test_adopting_the_module_adds_only_the_configured_tool(
        tmp_path: Path, forge: str) -> None:
    cfg = tmp_path / "p.yml"
    cfg.write_text("project_name: T\ntest_command: pytest\nmodules:\n  - reflections\n")
    assert s.main(["--config", str(cfg), "--target", str(tmp_path),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    _set_profile(tmp_path, forge)
    assert _upgrade(tmp_path, "--adopt-module", "issue-capture") == 0
    assert _on_disk(tmp_path) == [forge] == _locked(tmp_path)
