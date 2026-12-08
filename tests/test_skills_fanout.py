"""Public installer fan-out behavior for receipt-owned vendor skill copies.

Guards:
- install/_scaffold/install.py
- install/_scaffold/security.py
- templates/skills/_lib/_session/skill_copies.py
- templates/skills/_data/vendor_targets.yml
- install._scaffold.lockfile._git_read_helper
- templates/skills/_lib/git_read.py

Whole-file guard reasons:
install/_scaffold/install.py — the test's refusals of unsafe, redirected and linked skill destinations run in fan_out_skills and its path checks (protected: refusal path stays whole).
install/_scaffold/security.py — the write and read refusals the test asserts run in this file (protected: refusal path stays whole).
templates/skills/_lib/_session/skill_copies.py — the receipt rules that decide refresh, preserve and refuse run in this whole file (protected: refusal path stays whole).
templates/skills/_data/vendor_targets.yml — the test reads the whole target list to decide which copies are made.
templates/skills/_lib/git_read.py — the receipt code reads the project's ignore state through this helper's git read, so every copy the test expects depends on it.

Checks:
- Alias and manual targets emit no alternate copy.
- `.claude/skills` is absent when `.claude` is absent; with the parent present,
  missing canonical files are created as regular receipt-owned copies.
- A changed canonical file refreshes only an unchanged copy named by the
  digest receipt. Unrecorded and locally edited files remain unchanged.
- An unresolved legacy link is preserved, and unsafe destinations are refused.
- A linked or non-folder `.claude` is left alone with a warning row; nothing
  is written through or beside it.
- Cairn's own `.agents`, `.agents/skills` and `.claude` are not links
  (local setups only; `.claude` is untracked).

Run from the Cairn repo root:
    python -m pytest tests/test_skills_fanout.py
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install import scaffold as s  # noqa: E402

TEMPLATES_ROOT = CAIRN_ROOT / "templates"

pytestmark = pytest.mark.skipif(
    not (TEMPLATES_ROOT / "skills").exists(),
    reason="templates/skills not available",
)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    """A minimal project with canonical skills and machine-local state."""
    root = tmp_path.resolve()
    canon = root / ".agents" / "skills" / "session-start"
    canon.mkdir(parents=True)
    (canon / "SKILL.md").write_text(
        "---\nname: session-start\n---\nbody\n", encoding="utf-8",
    )
    (root / "dev" / ".cairn").mkdir(parents=True)
    (root / ".gitignore").write_text(".claude/skills/\n", encoding="utf-8")
    return root


COPY_ROW = {"target": "claude-code", "tier": "copy", "path": ".claude/skills"}
ALIAS_ROW = {"target": "agents-native", "tier": "alias", "path": ".agents/skills"}
MANUAL_ROW = {"target": "cursor", "tier": "manual", "path": ".cursor/rules"}


def _run(repo: Path, *, targets: list[dict] | None = None):
    return s.fan_out_skills(TEMPLATES_ROOT, repo, targets=targets)


def _claude_result(rows: list[tuple[str, str, str]]) -> tuple[str, str, str]:
    return next(row for row in rows if row[0] == "claude-code")


def _receipt(repo: Path) -> dict:
    return json.loads(
        (repo / "dev/.cairn/skill-copy-receipt.json").read_text(encoding="utf-8")
    )


def test_alias_and_manual_emit_nothing(repo: Path) -> None:
    res = _run(repo, targets=[ALIAS_ROW, MANUAL_ROW])
    by = {name: (tier, status) for name, tier, status in res}
    assert by["agents-native"] == ("alias", "noop")
    assert by["cursor"][1] == "manual-fallback"
    assert not (repo / ".cursor").exists()


def test_fresh_copy_requires_parent_and_is_receipt_owned(repo: Path) -> None:
    absent = _claude_result(_run(repo))
    assert absent[1:] == ("copy", "skipped-vendor-absent")
    assert not (repo / ".claude" / "skills").exists()
    assert not (repo / "dev/.cairn/skill-copy.lock").exists()
    assert not (repo / "dev/.cairn/skill-copy-receipt.json").exists()

    (repo / ".claude").mkdir()
    before_ignore = (repo / ".gitignore").read_bytes()
    result = _claude_result(_run(repo))
    copied = repo / ".claude/skills/session-start/SKILL.md"
    canonical = repo / ".agents/skills/session-start/SKILL.md"
    assert result[:2] == ("claude-code", "copy")
    assert stat.S_ISREG(os.lstat(copied).st_mode)
    assert copied.read_bytes() == canonical.read_bytes()
    receipt = _receipt(repo)
    assert receipt["schema"] == "cairn-skill-copy/1"
    assert receipt["files"]["session-start/SKILL.md"] == hashlib.sha256(
        canonical.read_bytes()
    ).hexdigest()
    lock = repo / "dev/.cairn/skill-copy.lock"
    assert stat.S_ISREG(os.lstat(lock).st_mode)
    assert _claude_result(_run(repo))[:2] == ("claude-code", "copy")
    assert copied.read_bytes() == canonical.read_bytes()
    assert (repo / ".gitignore").read_bytes() == before_ignore


def test_only_unchanged_receipted_copy_refreshes(repo: Path) -> None:
    (repo / ".claude").mkdir()
    _run(repo, targets=[COPY_ROW])
    copied = repo / ".claude/skills/session-start/SKILL.md"
    canonical = repo / ".agents/skills/session-start/SKILL.md"
    canonical.write_text("canonical revision two\n", encoding="utf-8")
    _run(repo, targets=[COPY_ROW])
    assert copied.read_bytes() == canonical.read_bytes()

    old_receipt = (repo / "dev/.cairn/skill-copy-receipt.json").read_bytes()
    copied.write_text("locally edited\n", encoding="utf-8")
    canonical.write_text("canonical revision three\n", encoding="utf-8")
    _run(repo, targets=[COPY_ROW])
    assert copied.read_text(encoding="utf-8") == "locally edited\n"
    assert (repo / "dev/.cairn/skill-copy-receipt.json").read_bytes() == old_receipt


def test_unrecorded_copy_is_preserved(repo: Path) -> None:
    (repo / ".claude/skills/session-start").mkdir(parents=True)
    copied = repo / ".claude/skills/session-start/SKILL.md"
    copied.write_text("user-owned bytes\n", encoding="utf-8")
    _run(repo, targets=[COPY_ROW])
    assert copied.read_text(encoding="utf-8") == "user-owned bytes\n"
    receipt = repo / "dev/.cairn/skill-copy-receipt.json"
    assert not receipt.exists() or "session-start/SKILL.md" not in _receipt(repo)["files"]


def test_legacy_link_is_preserved_for_its_owner(repo: Path, tmp_path: Path) -> None:
    (repo / ".claude").mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "owner.txt").write_text("leave untouched", encoding="utf-8")
    legacy = repo / ".claude/skills"
    try:
        os.symlink(outside, legacy, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("creating a symbolic link is unavailable on this host")
    before = (outside / "owner.txt").read_bytes()

    _run(repo, targets=[COPY_ROW])

    assert legacy.is_symlink()
    assert (outside / "owner.txt").read_bytes() == before


@pytest.mark.parametrize("bad_path", ["/etc/evil", "../escape", "a/../../b"])
def test_unsafe_copy_path_fails_closed(repo: Path, bad_path: str) -> None:
    row = {**COPY_ROW, "path": bad_path}
    with pytest.raises(s.ScaffoldSecurityError):
        _run(repo, targets=[row])


def test_redirected_copy_parent_is_not_written_through(
        repo: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "marker.txt").write_text("untouched", encoding="utf-8")
    try:
        os.symlink(outside, repo / ".claude", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("creating a symbolic link is unavailable on this host")
    link_before = os.readlink(repo / ".claude")

    # A linked `.claude` is left alone with a warning, by the Maintainer's
    # decision of 2026-11-30 (install/SAFETY.md, residual risk 3): no error.
    rows = _run(repo, targets=[COPY_ROW])
    assert "preserved: `.claude` is a link or not a folder" in _claude_result(rows)[2]
    assert (outside / "marker.txt").read_text(encoding="utf-8") == "untouched"
    assert not (outside / "skills").exists()
    assert not (repo / "dev/.cairn/skill-copy-receipt.json").exists()
    assert os.readlink(repo / ".claude") == link_before


def test_cairns_own_claude_folder_is_not_a_link() -> None:
    """Cairn's own checkout keeps its harness skill folders ordinary.

    `.claude` is untracked, so this guards local setups only: it catches a
    link when the suite runs on that checkout. `.agents` and `.agents/skills`
    must be ordinary folders; `.claude` and `.claude/skills`, where present,
    likewise. No link is allowed, the older `../.agents/skills` link included
    (the Maintainer, 2026-11-30); `tests/check_cairn.py` refuses it too.
    """
    def ordinary_folder(path: Path) -> bool:
        info = os.lstat(path)
        return stat.S_ISDIR(info.st_mode) and not (
            getattr(info, "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))

    agents = CAIRN_ROOT / ".agents"
    assert ordinary_folder(agents), ".agents is not an ordinary folder"
    assert ordinary_folder(agents / "skills"), ".agents/skills is not an ordinary folder"
    claude = CAIRN_ROOT / ".claude"
    if not os.path.lexists(claude):
        return
    assert ordinary_folder(claude), ".claude is not an ordinary folder"
    skills = claude / "skills"
    if not os.path.lexists(skills):
        return
    assert ordinary_folder(skills), ".claude/skills is not an ordinary folder"
