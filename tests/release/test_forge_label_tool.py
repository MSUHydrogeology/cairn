"""Install label declarations for the selected forge and retire only stock scripts.

Guards:
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config._RETIRED_INSTALLS
- install._scaffold.install.install_modules
- install._scaffold.install.install_issue_capture_reference
- install._scaffold.install.write_install_lockfile
- install._scaffold.cli.main
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._cmd_adopt_module
- install._scaffold.upgrade._cmd_remove_retired
- install._scaffold.upgrade._project_tool_replacement_ready
- install._scaffold.install.install_manifest
- install._scaffold.install.resolve_forge
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from install import scaffold as s
from install._scaffold.lockfile import _emit_lock_yaml, _sha256_hex

from tests._repo_root import repository_root
from tests._upgrade_fixture import _commit, _git

ROOT = repository_root(Path(__file__))
REFERENCE = ROOT / "templates/modules/team-gated/issue-capture/reference"
FORGES = ("github", "gitlab")
TOOLS = {f"dev/tools/bootstrap_{forge}_labels.py" for forge in FORGES}
GUIDE = "dev/modules/issue-capture.md"
RELEASE = "v0.11.0"


def _profile(path: Path, forge: str | None, module: str = "issue-capture") -> None:
    path.write_text(
        "project_name: T\ntest_command: pytest\n"
        "age: greenfield\nsize: small\ncomplexity: simple\nlanguage: single\n"
        "human_team: solo\nagent_team: single\n"
        + (f"forge: {forge}\n" if forge else "")
        + f"modules:\n  - {module}\n",
        encoding="utf-8",
    )


def _install(target: Path, forge: str | None, module: str = "issue-capture") -> Path:
    profile = target / "profile.yml"
    _profile(profile, forge, module)
    assert s.main(["--config", str(profile), "--target", str(target),
                   "--cairn-root", str(ROOT), "--allow-dev"]) == 0
    return profile


def _locked(target: Path) -> dict:
    lock = s.read_lockfile(target)
    assert lock is not None
    return {row["dst"]: row for row in lock["files"]}


def _upgrade(target: Path, *flags: str) -> int:
    return s.main(["upgrade", "--target", str(target), "--cairn-root", str(ROOT), *flags])


@pytest.mark.parametrize("forge", [*FORGES, None, "bitbucket", "github/../x"])
def test_fresh_install_keeps_forge_reference_without_owning_label_scripts(
        tmp_path: Path, forge: str | None, capsys):
    profile = _install(tmp_path, forge)
    messages = capsys.readouterr()
    assert s.main(["--config", str(profile), "--manifest"]) == 0
    manifest = capsys.readouterr().out
    lock = _locked(tmp_path)
    assert GUIDE in lock and GUIDE in manifest
    assert TOOLS.isdisjoint(lock) and "bootstrap_" not in manifest
    assert all(not (tmp_path / path).exists() for path in TOOLS)
    assert not (tmp_path / "install/labels.py").exists()
    for option in FORGES:
        source = REFERENCE / f".{option}"
        expected = [entry for entry in source.rglob("*") if entry.is_file()]
        assert len(expected) >= 2
        for entry in expected:
            rel = f".{option}/{entry.relative_to(source).as_posix()}"
            target_file = tmp_path / rel
            if option == forge:
                assert target_file.read_bytes() == entry.read_bytes()
            else:
                assert not target_file.exists()
            # Forge starter files belong to the project as soon as they are copied.
            assert rel not in lock
    if forge and forge not in FORGES:
        assert repr(forge) in messages.err
        assert all(option in messages.err for option in FORGES)


def _former_tool(target: Path, forge: str, *, edited: bool = False) -> tuple[str, bytes]:
    """Seed the exact script and ownership record from a released source."""
    destination = f"dev/tools/bootstrap_{forge}_labels.py"
    source = f"modules/team-gated/issue-capture/bootstrap_{forge}_labels.py"
    stock = subprocess.check_output(
        ["git", "-C", str(ROOT), "show", f"{RELEASE}:templates/{source}"], timeout=30,
    )
    content = stock + b"\n# Our local label policy.\n" if edited else stock
    (target / destination).write_bytes(content)
    lock = s.read_lockfile(target)
    assert lock is not None
    digest = "sha256:" + _sha256_hex(stock)
    lock["files"].append({"src": source, "dst": destination, "verbatim": True,
                          "hash": digest, "base_hash": digest})
    (target / "dev/.cairn/cairn-lock.yml").write_text(_emit_lock_yaml(lock), encoding="utf-8")
    return destination, content


@pytest.mark.parametrize("forge", FORGES)
def test_upgrade_advises_replacement_and_retires_only_stock_copy(tmp_path, forge, capsys):
    _git(tmp_path, "init", "-q")
    _install(tmp_path, forge)
    other = next(option for option in FORGES if option != forge)
    old, stock = _former_tool(tmp_path, forge)
    edited, custom_script = _former_tool(tmp_path, other, edited=True)
    manifest = tmp_path / f".{forge}/labels.yml"
    custom_manifest = manifest.read_bytes() + b"\n# Local label declarations.\n"
    manifest.write_bytes(custom_manifest)
    (tmp_path / "Makefile").write_text(f"labels:\n\tpython {old}\n", encoding="utf-8")
    _commit(tmp_path, "Legacy label ownership and automation")

    capsys.readouterr()
    assert _upgrade(tmp_path, "--plan") == 0
    preview = capsys.readouterr().out
    assert any("Makefile" in line and old in line
               and f"install/labels.py --target <project> --forge {forge} --dry-run" in line
               for line in preview.splitlines())
    assert (tmp_path / old).read_bytes() == stock
    assert (tmp_path / edited).read_bytes() == custom_script
    assert _upgrade(tmp_path, "--stage") == 0
    assert _upgrade(tmp_path, "--apply") == 0
    assert _upgrade(tmp_path, "--remove-retired") == 0
    assert not (tmp_path / old).exists()
    assert (tmp_path / edited).read_bytes() == custom_script
    assert manifest.read_bytes() == custom_manifest
    lock = _locked(tmp_path)
    assert old not in lock and edited in lock
    assert GUIDE in lock and f".{forge}/labels.yml" not in lock


def test_upgrade_without_forge_leaves_reference_starters_unselected(tmp_path):
    _install(tmp_path, None)
    assert _upgrade(tmp_path, "--plan") == 0
    assert _upgrade(tmp_path, "--stage") == 0
    assert _upgrade(tmp_path, "--apply") == 0
    assert all(not (tmp_path / f".{forge}/labels.yml").exists() for forge in FORGES)
    assert TOOLS.isdisjoint(_locked(tmp_path))


@pytest.mark.parametrize("forge", FORGES)
def test_adopting_module_owns_the_guide_without_restoring_legacy_scripts(tmp_path, forge):
    _install(tmp_path, forge, module="reflections")
    assert _upgrade(tmp_path, "--adopt-module", "issue-capture") == 0
    lock = _locked(tmp_path)
    assert GUIDE in lock and TOOLS.isdisjoint(lock)
    assert all(not (tmp_path / path).exists() for path in TOOLS)
