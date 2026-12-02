"""Public session-start reconciliation for alternate-harness skill copies.

Guards:
- templates/skills/_lib/session.py
- templates/skills/_lib/skill_copy_receipts.py
- templates/skills/_data/vendor_targets.yml
- templates/skills/session-start/SKILL.md

Whole-file guard reasons:
templates/skills/_lib/session.py — the test runs this whole script's self-heal, its legacy-link preservation and its refusal of a redirected lock or a link at a copy (protected: refusal path stays whole).
templates/skills/_lib/skill_copy_receipts.py — the receipt rules that decide refresh, preserve and refuse run in this whole file (protected: refusal path stays whole).
templates/skills/_data/vendor_targets.yml — the self-heal makes copies per this whole target list.
templates/skills/session-start/SKILL.md — the test compares copies with this whole file.

Checks:
- `session-start` creates regular copies only under an existing `.claude`
  parent and leaves `.gitignore` unchanged.
- A changed canonical file refreshes an unchanged receipted copy; a locally
  edited or unrecorded copy is preserved.
- Legacy links and retired paths remain untouched and are diagnosed.
- A redirected copy lock stops before copy or receipt writes and leaves its
  benign target unchanged.
- A symbolic or hard link swapped in at a receipted copy path never writes
  through to the file it names outside the project.
- Session-start remains a public route over an installed vendor table, without
  requiring a sibling Cairn checkout.

Run from the Cairn repo root:
    python -m pytest tests/test_skills_self_heal.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import stat
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"

pytestmark = pytest.mark.skipif(
    not MODULE_PATH.exists(), reason="session.py template not available"
)


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cairn_lifecycle_heal", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lifecycle = _load()

_VENDOR_TABLE = {
    "targets": [
        {"target": "agents-native", "tier": "alias", "path": ".agents/skills"},
        {"target": "claude-code", "tier": "copy", "path": ".claude/skills"},
    ]
}


def _adopter_tree(root: Path, *, claude_parent: bool = True) -> Path:
    """Build a standalone installed tree with a canonical source and state dir."""
    canon = root / ".agents" / "skills" / "session-start"
    canon.mkdir(parents=True)
    (canon / "SKILL.md").write_text(
        "---\nname: session-start\n---\nbody\n", encoding="utf-8",
    )
    (root / ".agents" / "skills" / "_data").mkdir(parents=True)
    (root / ".agents" / "skills" / "_data" / "vendor_targets.yml").write_text(
        json.dumps(_VENDOR_TABLE), encoding="utf-8",
    )
    (root / "dev" / ".cairn").mkdir(parents=True)
    # An installed tree carries the helper that session-start loads.
    (root / "dev" / "tools").mkdir(parents=True)
    (root / "dev" / "tools" / "skill_copy_receipts.py").write_bytes(
        (MODULE_PATH.parent / "skill_copy_receipts.py").read_bytes())
    (root / ".gitignore").write_bytes(b".claude/skills/\r\n")
    if claude_parent:
        (root / ".claude").mkdir()
    return root


def _claude_skills(root: Path) -> Path:
    return root / ".claude" / "skills"


def _init_repo(root: Path) -> None:
    for args in (
        ("init", "-q"),
        ("config", "user.email", "t@example.com"),
        ("config", "user.name", "T"),
        ("config", "commit.gpgsign", "false"),
    ):
        subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True)
    (root / "f.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "add", "f.txt"], cwd=str(root), check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "initial"], cwd=str(root),
        check=True, capture_output=True,
    )


def _start(root: Path, monkeypatch, capsys) -> tuple[int, str, str]:
    monkeypatch.chdir(root)
    capsys.readouterr()
    rc = lifecycle.main(["session-start"])
    captured = capsys.readouterr()
    return rc, captured.out, captured.err


def _receipt(root: Path) -> dict:
    return json.loads(
        (root / "dev/.cairn/skill-copy-receipt.json").read_text(encoding="utf-8")
    )


def _snapshot(*tops: Path) -> dict:
    """Capture kinds and bytes without traversing directory symlinks."""
    state: dict = {}
    for top in tops:
        if top.is_symlink():
            state[str(top)] = ("link", os.readlink(top))
        for dirpath, dirnames, filenames in os.walk(top):
            for name in (*dirnames, *filenames):
                path = Path(dirpath) / name
                if path.is_symlink():
                    state[str(path)] = ("link", os.readlink(path))
                elif path.is_dir():
                    state[str(path)] = ("dir",)
                else:
                    state[str(path)] = ("file", path.read_bytes())
    return state


def test_session_start_creates_regular_copy_and_leaves_ignore_bytes(
        tmp_path: Path, monkeypatch, capsys) -> None:
    root = _adopter_tree(tmp_path.resolve())
    _init_repo(root)
    gitignore = (root / ".gitignore").read_bytes()
    canonical = root / ".agents/skills/session-start/SKILL.md"

    rc, out, _err = _start(root, monkeypatch, capsys)

    copied = _claude_skills(root) / "session-start/SKILL.md"
    assert rc == 0
    assert stat.S_ISREG(os.lstat(copied).st_mode)
    assert copied.read_bytes() == canonical.read_bytes()
    assert _receipt(root)["schema"] == "cairn-skill-copy/1"
    assert _receipt(root)["files"]["session-start/SKILL.md"] == hashlib.sha256(
        canonical.read_bytes()
    ).hexdigest()
    assert stat.S_ISREG(os.lstat(root / "dev/.cairn/skill-copy.lock").st_mode)
    assert (root / ".gitignore").read_bytes() == gitignore
    assert "copied" in out


def test_session_start_skips_absent_claude_parent(
        tmp_path: Path, monkeypatch, capsys) -> None:
    root = _adopter_tree(tmp_path.resolve(), claude_parent=False)
    _init_repo(root)

    rc, _out, _err = _start(root, monkeypatch, capsys)

    assert rc == 0
    assert not (root / ".claude").exists()
    assert not (root / "dev/.cairn/skill-copy.lock").exists()
    assert not (root / "dev/.cairn/skill-copy-receipt.json").exists()


def test_session_start_refreshes_unchanged_receipted_copy(
        tmp_path: Path, monkeypatch, capsys) -> None:
    root = _adopter_tree(tmp_path.resolve())
    _init_repo(root)
    _start(root, monkeypatch, capsys)
    canonical = root / ".agents/skills/session-start/SKILL.md"
    copied = _claude_skills(root) / "session-start/SKILL.md"
    canonical.write_text("canonical revision two\n", encoding="utf-8")

    rc, out, _err = _start(root, monkeypatch, capsys)

    assert rc == 0
    assert copied.read_bytes() == canonical.read_bytes()
    assert "refreshed" in out
    assert _receipt(root)["files"]["session-start/SKILL.md"] == hashlib.sha256(
        canonical.read_bytes()
    ).hexdigest()


def test_session_start_preserves_locally_edited_copy(
        tmp_path: Path, monkeypatch, capsys) -> None:
    root = _adopter_tree(tmp_path.resolve())
    _init_repo(root)
    _start(root, monkeypatch, capsys)
    copied = _claude_skills(root) / "session-start/SKILL.md"
    receipt_before = (root / "dev/.cairn/skill-copy-receipt.json").read_bytes()
    copied.write_text("local edit\n", encoding="utf-8")
    (root / ".agents/skills/session-start/SKILL.md").write_text(
        "canonical revision two\n", encoding="utf-8",
    )

    rc, out, _err = _start(root, monkeypatch, capsys)

    assert rc == 0
    assert copied.read_text(encoding="utf-8") == "local edit\n"
    assert (root / "dev/.cairn/skill-copy-receipt.json").read_bytes() == receipt_before
    assert "locally changed copy preserved" in out + _err


def test_session_start_preserves_unrecorded_copy(
        tmp_path: Path, monkeypatch, capsys) -> None:
    root = _adopter_tree(tmp_path.resolve())
    _init_repo(root)
    copied = _claude_skills(root) / "session-start/SKILL.md"
    copied.parent.mkdir(parents=True)
    copied.write_text("user-owned bytes\n", encoding="utf-8")

    rc, out, _err = _start(root, monkeypatch, capsys)

    assert rc == 0
    assert copied.read_text(encoding="utf-8") == "user-owned bytes\n"
    receipt = root / "dev/.cairn/skill-copy-receipt.json"
    assert not receipt.exists() or "session-start/SKILL.md" not in _receipt(root)["files"]
    assert "unrecorded copy preserved" in out + _err


def test_session_start_preserves_and_reports_retired_copy(
        tmp_path: Path, monkeypatch, capsys) -> None:
    root = _adopter_tree(tmp_path.resolve())
    _init_repo(root)
    _start(root, monkeypatch, capsys)
    canonical = root / ".agents/skills/session-start/SKILL.md"
    copied = _claude_skills(root) / "session-start/SKILL.md"
    old_copy = copied.read_bytes()
    canonical.unlink()

    rc, out, _err = _start(root, monkeypatch, capsys)

    assert rc == 0
    assert copied.read_bytes() == old_copy
    assert "session-start/SKILL.md: retired copy left in place" in out + _err


def test_session_start_preserves_legacy_link_for_owner(
        tmp_path: Path, monkeypatch, capsys) -> None:
    root = _adopter_tree(tmp_path.resolve())
    _init_repo(root)
    outside = tmp_path / "outside"
    outside.mkdir()
    marker = outside / "owner.txt"
    marker.write_text("leave untouched", encoding="utf-8")
    legacy = _claude_skills(root)
    try:
        os.symlink(outside, legacy, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("creating a symbolic link is unavailable on this host")
    before = marker.read_bytes()

    rc, out, err = _start(root, monkeypatch, capsys)

    assert rc == 0
    assert legacy.is_symlink()
    assert marker.read_bytes() == before
    assert ".claude/skills is an unowned redirect; preserved for its owner" in out + err


@pytest.mark.parametrize("redirect", ["symlink", "junction"])
def test_session_start_refuses_redirected_lock_before_updates(
        tmp_path: Path, monkeypatch, capsys, redirect: str) -> None:
    root = _adopter_tree(tmp_path.resolve())
    _init_repo(root)
    outside = tmp_path / "outside-lock"
    outside.mkdir()
    marker = outside / "owner.txt"
    marker.write_bytes(b"untouched lock target")
    state_dir = root / "dev/.cairn"
    lock = root / "dev/.cairn/skill-copy.lock"
    if redirect == "symlink":
        if os.name == "nt":
            pytest.skip("use a native directory junction for Windows lock redirection")
        try:
            os.symlink(marker, lock)
        except (OSError, NotImplementedError):
            pytest.skip("creating a symbolic link is unavailable on this host")
    else:
        if os.name != "nt":
            pytest.skip("lock-parent junction validation requires native Windows")
        state_dir.rmdir()
        junction = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(state_dir), str(outside)],
            capture_output=True, text=True, check=False,
        )
        if junction.returncode:
            pytest.skip(f"could not create benign junction: {junction.stderr}")

    rc, out, err = _start(root, monkeypatch, capsys)

    assert rc == 0
    if redirect == "symlink":
        assert lock.is_symlink()
    else:
        assert os.path.isjunction(state_dir)
    assert marker.read_bytes() == b"untouched lock target"
    assert not (outside / "skill-copy.lock").exists()
    assert not (outside / "skill-copy-receipt.json").exists()
    assert not (root / "dev/.cairn/skill-copy-receipt.json").exists()
    assert not (_claude_skills(root) / "session-start/SKILL.md").exists()
    report = out + err
    assert "skill-copy lock refused" in report
    assert "no copy or receipt updates" in report


def _real_folder(root: Path, outside: Path) -> None:
    skills = _claude_skills(root)
    skills.mkdir(parents=True)
    (skills / "local.txt").write_text("hand-made", encoding="utf-8")


def _real_file(root: Path, outside: Path) -> None:
    (root / ".claude").mkdir()
    _claude_skills(root).write_text("hand-made", encoding="utf-8")


def _linked_harness_folder(root: Path, outside: Path) -> None:
    (outside / "keep.txt").write_text("outside", encoding="utf-8")
    os.symlink(outside, root / ".claude")


@pytest.mark.parametrize(
    "build,diagnostic",
    [
        pytest.param(_real_folder, "copied", id="real-folder"),
        pytest.param(_real_file, "preserved", id="real-file"),
        pytest.param(_linked_harness_folder, "refused", id="linked-harness-folder"),
    ],
)
def test_session_start_leaves_hand_made_content_and_the_outside_alone(
    tmp_path: Path, monkeypatch, capsys, build, diagnostic: str,
) -> None:
    root = _adopter_tree(tmp_path.resolve(), claude_parent=False)
    _init_repo(root)
    outside = tmp_path.resolve() / "outside"
    outside.mkdir()
    build(root, outside)
    before = _snapshot(root / ".claude", outside)

    rc, out, err = _start(root, monkeypatch, capsys)

    assert rc == 0
    after = _snapshot(root / ".claude", outside)
    if diagnostic == "copied":
        # Copies are added beside the hand-made file; nothing that was there changes,
        # and every new path lies inside the project's own .claude/skills folder.
        assert before.items() <= after.items()
        added = set(after) - set(before)
        assert added
        inside = str(_claude_skills(root)) + os.sep
        assert all(path.startswith(inside) for path in added)
        assert _snapshot(outside) == {key: value for key, value in before.items()
                                      if key.startswith(str(outside))}
    else:
        assert after == before
    assert diagnostic in out + err


@pytest.mark.parametrize("swap", ["symlink", "hardlink"])
def test_session_start_never_writes_through_a_link_at_a_receipted_copy(
        tmp_path: Path, monkeypatch, capsys, swap: str) -> None:
    root = _adopter_tree(tmp_path.resolve())
    _init_repo(root)
    _start(root, monkeypatch, capsys)
    copied = _claude_skills(root) / "session-start/SKILL.md"
    old_bytes = copied.read_bytes()
    outside = tmp_path.resolve() / "outside-copy"
    outside.mkdir()
    victim = outside / "SKILL.md"
    # The outside file holds the receipted bytes, so a write-through would
    # look like a routine unchanged-copy refresh.
    victim.write_bytes(old_bytes)
    copied.unlink()
    try:
        if swap == "symlink":
            os.symlink(victim, copied)
        else:
            os.link(victim, copied)
    except (OSError, NotImplementedError):
        pytest.skip(f"creating a {swap} is unavailable on this host")
    (root / ".agents/skills/session-start/SKILL.md").write_text(
        "canonical revision two\n", encoding="utf-8",
    )

    rc, _out, _err = _start(root, monkeypatch, capsys)

    assert rc == 0
    assert _snapshot(outside) == {str(victim): ("file", old_bytes)}
    if swap == "symlink":
        assert copied.is_symlink()
