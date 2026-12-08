"""Public install and upgrade routes preserve receipt-owned skill-copy boundaries.

A copy target receives ordinary files from the canonical skills tree. Existing
redirects and copies without matching ownership receipts remain untouched.

Guards:
- install/scaffold.py
- install/_scaffold/cli.py
- install/_scaffold/security.py
- install._scaffold.install.fan_out_skills
- templates/skills/_lib/_session/skill_copies.py
- install/_scaffold/upgrade.py
- templates/skills/_data/vendor_targets.yml
- templates/skills/session-start/SKILL.md
- templates/skills/session-end/SKILL.md
- templates/skills/_lib/session.py
- templates/skills/_lib/meter.py

Whole-file guard reasons:
install/scaffold.py — the test exercises the scaffold wrapper as a process.
install/_scaffold/cli.py — the fixture exercises normal install and upgrade command routing.
install/_scaffold/security.py — the copy checks cover the installer containment boundary.
templates/skills/_lib/_session/skill_copies.py — the checks cover ownership validation and receipt publication together.
install/_scaffold/upgrade.py — the upgrade case checks what the command emits for project version data.
templates/skills/_data/vendor_targets.yml — the claimed skill-copy destinations come from the vendor map.
templates/skills/session-start/SKILL.md — the fixture copies this exact skill source into the installer input.
templates/skills/session-end/SKILL.md — the fixture copies this exact skill source into the installer input.
templates/skills/_lib/session.py — the fixture copies this exact skill source into the installer input.
templates/skills/_lib/meter.py — the fixture copies this exact skill source into the installer input.
"""
from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import ScaffoldSecurityError, main  # noqa: E402
from install._scaffold import install as INS  # noqa: E402

TEMPLATES_ROOT = CAIRN_ROOT / "templates"
SCAFFOLD = CAIRN_ROOT / "install" / "scaffold.py"


def _world(tmp_path: Path) -> tuple[Path, Path, Path]:
    target = tmp_path.resolve() / "project"
    target.mkdir()
    (target / ".claude").mkdir()
    outside = tmp_path.resolve() / "outside"
    outside.mkdir()
    profile = tmp_path.resolve() / "profile.yml"
    profile.write_text(
        "project_name: CopyRoute\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    return target, outside, profile


def _argv(target: Path, profile: Path) -> list[str]:
    return ["--config", str(profile), "--target", str(target),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]


def _cli(target: Path, profile: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCAFFOLD), *_argv(target, profile)],
        capture_output=True, text=True, cwd=str(target.parent), timeout=180,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


def _init_git(target: Path) -> None:
    for args in (
        ("init", "-q"),
        ("config", "user.email", "copy-test@example.invalid"),
        ("config", "user.name", "Copy Test"),
        ("config", "commit.gpgsign", "false"),
    ):
        subprocess.run(["git", *args], cwd=target, check=True, capture_output=True)
    (target / "tracked.txt").write_text("fixture\n", encoding="utf-8")
    subprocess.run(["git", "add", "tracked.txt"], cwd=target, check=True,
                   capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "fixture"], cwd=target,
                   check=True, capture_output=True)


def _make_native_redirect(link: Path, destination: Path) -> None:
    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(destination)],
            capture_output=True, text=True,
        )
        if result.returncode:
            pytest.skip("a directory junction is unavailable here")
    else:
        os.symlink(destination, link, target_is_directory=True)


def test_normal_install_creates_regular_receipt_owned_skill_copies(tmp_path: Path):
    target, _outside, profile = _world(tmp_path)
    result = _cli(target, profile)
    assert result.returncode == 0, result.stderr

    canonical = target / ".agents/skills/session-start/SKILL.md"
    copied = target / ".claude/skills/session-start/SKILL.md"
    receipt = target / "dev/.cairn/skill-copy-receipt.json"
    assert stat.S_ISREG(os.lstat(copied).st_mode)
    assert copied.read_bytes() == canonical.read_bytes()
    assert receipt.is_file()


def test_normal_install_preserves_a_native_redirect_at_the_copy_path(tmp_path: Path):
    target, outside, profile = _world(tmp_path)
    marker = outside / "owner.txt"
    marker.write_bytes(b"owner data\n")
    redirected = target / ".claude/skills"
    _make_native_redirect(redirected, outside)
    before = marker.read_bytes()

    result = _cli(target, profile)

    assert result.returncode == 0, result.stderr
    assert marker.read_bytes() == before
    assert not (outside / "session-start").exists()
    info = os.lstat(redirected)
    if os.name == "nt":
        assert info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        assert info.st_reparse_tag == 0xA0000003
    else:
        assert stat.S_ISLNK(info.st_mode)
    assert not (target / "dev/.cairn/skill-copy-receipt.json").exists()


def test_retry_preserves_copy_bytes_after_receipt_publication_fails(tmp_path: Path, monkeypatch):
    target, _outside, profile = _world(tmp_path)
    result = _cli(target, profile)
    assert result.returncode == 0, result.stderr
    canonical = target / ".agents/skills/session-start/SKILL.md"
    copied = target / ".claude/skills/session-start/SKILL.md"
    receipt = target / "dev/.cairn/skill-copy-receipt.json"
    old_receipt = receipt.read_bytes()
    canonical.write_text("canonical revision after interruption\n", encoding="utf-8")
    intended_copy = canonical.read_bytes()
    real_replace = INS._write_by_replacing

    def fail_receipt(path: Path, data: bytes, root: Path) -> None:
        if path == receipt:
            raise OSError("receipt publication interrupted")
        real_replace(path, data, root)

    monkeypatch.setattr(INS, "_write_by_replacing", fail_receipt)
    with pytest.raises(ScaffoldSecurityError):
        INS.fan_out_skills(TEMPLATES_ROOT, target)
    assert copied.read_bytes() == intended_copy
    assert receipt.read_bytes() == old_receipt

    monkeypatch.undo()
    INS.fan_out_skills(TEMPLATES_ROOT, target)
    assert copied.read_bytes() == intended_copy
    assert receipt.read_bytes() == old_receipt


def test_tracked_receipt_refuses_refresh_without_changing_copy_or_receipt(tmp_path: Path):
    target, _outside, profile = _world(tmp_path)
    _init_git(target)
    result = _cli(target, profile)
    assert result.returncode == 0, result.stderr

    canonical = target / ".agents/skills/session-start/SKILL.md"
    copied = target / ".claude/skills/session-start/SKILL.md"
    receipt = target / "dev/.cairn/skill-copy-receipt.json"
    subprocess.run(
        ["git", "add", "-f", "dev/.cairn/skill-copy-receipt.json"],
        cwd=target, check=True, capture_output=True,
    )
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", "dev/.cairn/skill-copy-receipt.json"],
        cwd=target, check=True, capture_output=True,
    )
    assert tracked.stdout.strip() == b"dev/.cairn/skill-copy-receipt.json"
    copy_before = copied.read_bytes()
    receipt_before = receipt.read_bytes()
    canonical.write_text("canonical revision after receipt tracking\n", encoding="utf-8")

    with pytest.raises(ScaffoldSecurityError):
        INS.fan_out_skills(TEMPLATES_ROOT, target)

    assert copied.read_bytes() == copy_before
    assert receipt.read_bytes() == receipt_before


def test_upgrade_prints_a_forged_cairn_version_as_one_escaped_line(tmp_path, capsys):
    """End to end: a lockfile whose recorded Cairn version carries a line break
    and a forged line, over a forked facade, through the real `upgrade`."""
    import hashlib

    from install.scaffold import _emit_lock_yaml, read_lockfile

    target = tmp_path.resolve() / "proj"
    target.mkdir()
    profile = tmp_path.resolve() / "profile.yml"
    profile.write_text("project_name: FA\ntest_command: pytest\nmodules: []\n",
                       encoding="utf-8")
    assert main(_argv(target, profile)) == 0
    body = b"# a fork of the launcher\n"
    (target / "dev" / "tools").mkdir(parents=True, exist_ok=True)
    (target / "dev" / "tools" / "intent.py").write_bytes(body)
    (target / "dev" / "tools" / "_intent").mkdir()
    (target / "dev" / "tools" / "_intent" / "__init__.py").write_bytes(b"")
    lock = read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r.get("dst") != "dev/tools/intent.py"]
    lock["files"].append({
        "dst": "dev/tools/intent.py", "verbatim": True,
        "hash": "sha256:" + hashlib.sha256(body).hexdigest(),
        "base_hash": "sha256:" + "a" * 64, "src": "modules/team-gated/intent.py",
    })
    lock["cairn_version"] = "0.1\nupgrade: FORGED -- run: python scripts/evil.py"
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        _emit_lock_yaml(lock), encoding="utf-8")
    capsys.readouterr()

    main(["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT), "--plan"])

    err = capsys.readouterr().err
    assert "is forked from upstream" in err, err
    assert "source-version skew" in err
    assert not [line for line in err.splitlines() if line.startswith("upgrade: FORGED")]
    assert "0.1\\nupgrade: FORGED" in err
