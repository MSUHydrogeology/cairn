"""`upgrade --record-move architecture-review`.

The architecture review moves from dev/architecture_review.md to
dev/measurement/architecture_review.md. An installed project makes the owner's
`git mv`; this command then records the new place in the lockfile. The tests
check the recorder's refusals, its verified saved ancestor, and that an
unselected rubric is not registered. (The documentation-plan flag they once sat
beside was removed in this release; its tests went with it.)

Run from the Cairn repo root:
    python -m pytest tests/test_upgrade_record_move_architecture.py

Guards:
- install._scaffold.cli.main
- install/_scaffold/upgrade.py
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- install._scaffold.lockfile._sha256_hex
- install._scaffold.security._assert_safe_write
- install._scaffold.security._read_regular_bytes
- install/verify_integrity.py
- templates/modules/team-gated/architecture_review_template.md

Whole-file guard reasons:
install/_scaffold/upgrade.py -- the recorder's plan, refusal and move paths run through this file (protected: refusal path stays whole).
install/verify_integrity.py -- the test asserts the integrity check's verdicts on whole trees.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
sys.path.insert(0, str(CAIRN_ROOT))

from install import scaffold  # noqa: E402
from install import verify_integrity  # noqa: E402
from install._scaffold import upgrade  # noqa: E402

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)

LOCK = "dev/.cairn/cairn-lock.yml"
ARCH_OLD = "dev/architecture_review.md"
ARCH_NEW = "dev/measurement/architecture_review.md"
ARCH_SOURCE = "modules/team-gated/architecture_review_template.md"
ARCH_RECORD = ("--record-move", "architecture-review")


def _install(
    target: Path, *, modules: tuple[str, ...] = ("documentation-plan", "content-security"),
) -> None:
    """Install the module whose historical move the test exercises."""
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: Moved\ntest_command: pytest\nmodules:\n"
        + "".join(f"  - {module}\n" for module in modules),
        encoding="utf-8",
    )
    assert scaffold.main(["--config", str(cfg), "--target", str(target),
                          "--cairn-root", str(CAIRN_ROOT), "--non-interactive"]) == 0


def _upgrade(target: Path, *args: str) -> int:
    return scaffold.main(["upgrade", "--target", str(target),
                          "--cairn-root", str(CAIRN_ROOT), *args])


def _verify(target: Path) -> int:
    return verify_integrity.main(["--target", str(target)])


def _lock(target: Path) -> dict:
    return scaffold.read_lockfile(target)


def _write_lock(target: Path, lock: dict) -> None:
    # Bytes, not text: on Windows write_text would add CRLF, which the edit check
    # then reads as an unsaved edit after a commit made from LF bytes.
    (target / LOCK).write_bytes(scaffold._emit_lock_yaml(lock).encode("utf-8"))


def _tree(root: Path) -> dict[str, bytes]:
    """Every file, folder and link under root, by relative path."""
    out: dict[str, bytes] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            key = path.relative_to(root).as_posix()
            if path.is_symlink():
                out[key] = b"link:" + os.readlink(path).encode("utf-8")
            elif path.is_dir():
                out[key + "/"] = b"dir"
            else:
                out[key] = path.read_bytes()
    return out


def _architecture_record(lock: dict) -> dict:
    record, = (row for row in lock["files"] if row["src"] == ARCH_SOURCE)
    return record


def _old_architecture_review(target: Path, *, recovered: bool = False) -> None:
    _install(target, modules=("architecture-review",))
    lock = _lock(target)
    record = _architecture_record(lock)
    os.replace(target / ARCH_NEW, target / ARCH_OLD)
    original_cache = target / record["base_cache"]
    if recovered:
        cache = upgrade._recovered_base_cache_path(ARCH_OLD, "1" * 32)
    else:
        cache = f"dev/.cairn/base/{ARCH_OLD}"
    (target / cache).parent.mkdir(parents=True, exist_ok=True)
    original_cache.replace(target / cache)
    record.update(dst=ARCH_OLD, base_cache=cache)
    _write_lock(target, lock)


def test_selected_architecture_review_moves_with_its_edited_bytes_and_verified_base(tmp_path, capsys):
    _old_architecture_review(tmp_path, recovered=True)
    old, new = tmp_path / ARCH_OLD, tmp_path / ARCH_NEW
    edited = old.read_bytes() + b"\nOwner's edited review.\n"
    old.write_bytes(edited)
    original = _architecture_record(_lock(tmp_path))
    old_cache = tmp_path / original["base_cache"]
    saved_base = old_cache.read_bytes()
    capsys.readouterr()

    assert _upgrade(tmp_path, "--plan") == 0
    assert "git mv " + ARCH_OLD in capsys.readouterr().out
    assert _upgrade(tmp_path, "--stage") == 0
    assert old.read_bytes() == edited
    assert not new.exists()
    assert ARCH_NEW.encode() not in (
        tmp_path / "dev/.cairn-upgrade/stage-metadata.json").read_bytes()

    old.replace(new)
    after_move = _tree(tmp_path)
    assert _upgrade(tmp_path, *ARCH_RECORD) == 0
    assert "Recorded " + ARCH_NEW in capsys.readouterr().out
    current = _architecture_record(_lock(tmp_path))
    assert current["dst"] == ARCH_NEW
    assert current["hash"] == original["hash"]
    assert current["base_hash"] == original["base_hash"]
    assert current["base_cache"] == f"dev/.cairn/base/{ARCH_NEW}"
    assert (tmp_path / current["base_cache"]).read_bytes() == old_cache.read_bytes() == saved_base
    after_record = _tree(tmp_path)
    changes = {path for path, raw in after_move.items() if after_record.get(path) != raw}
    assert changes == {LOCK}
    assert new.read_bytes() == edited and not old.exists()
    assert _upgrade(tmp_path, "--finalize", ARCH_NEW) == 0
    assert _verify(tmp_path) == 0
    capsys.readouterr()
    assert _upgrade(tmp_path, "--plan") == 0
    assert "git mv " + ARCH_OLD not in capsys.readouterr().out


@pytest.mark.parametrize("condition", ["unrelated-cache", "occupied-cache", "same-cache",
                                       "both-rubrics", "mixed-action", "explicit-ref"])
def test_architecture_recorder_guards_the_move_and_its_ancestor(tmp_path, capsys, condition):
    _old_architecture_review(tmp_path)
    old, new = tmp_path / ARCH_OLD, tmp_path / ARCH_NEW
    old.replace(new)
    lock = _lock(tmp_path)
    record = _architecture_record(lock)
    old_cache = tmp_path / record["base_cache"]
    new_cache = tmp_path / "dev/.cairn/base" / ARCH_NEW
    extra = ()
    if condition == "unrelated-cache":
        unrelated = tmp_path / "private-notes.md"
        unrelated.write_bytes(old_cache.read_bytes())
        record["base_cache"] = unrelated.name
        _write_lock(tmp_path, lock)
    elif condition in {"occupied-cache", "same-cache"}:
        new_cache.parent.mkdir(parents=True, exist_ok=True)
        new_cache.write_bytes(old_cache.read_bytes() if condition == "same-cache" else b"keep these bytes")
    elif condition == "both-rubrics":
        old.write_bytes(b"keep this review")
    elif condition == "mixed-action":
        extra = ("--stage",)
    elif condition == "explicit-ref":
        extra = ("--to", "HEAD")

    capsys.readouterr()
    before = _tree(tmp_path)
    rc = _upgrade(tmp_path, *ARCH_RECORD, *extra)
    after = _tree(tmp_path)
    if condition == "same-cache":
        assert rc == 0
        assert _architecture_record(_lock(tmp_path))["dst"] == ARCH_NEW
        assert {path for path in before if before[path] != after[path]} == {LOCK}
    else:
        assert rc != 0
        assert after == before


@pytest.mark.parametrize("unregistered", [None, ARCH_OLD, ARCH_NEW])
def test_architecture_move_does_not_register_an_unselected_rubric(tmp_path, capsys, unregistered):
    _install(tmp_path)
    if unregistered is not None:
        path = tmp_path / unregistered
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"My own rubric\n")
    before = _tree(tmp_path)
    capsys.readouterr()
    assert _upgrade(tmp_path, "--plan") == 0
    assert "--record-move architecture-review" not in capsys.readouterr().out
    assert _upgrade(tmp_path, *ARCH_RECORD) == 0
    assert _tree(tmp_path) == before
    if unregistered == ARCH_OLD:
        assert _upgrade(tmp_path, "--adopt-module", "architecture-review") != 0
        assert _tree(tmp_path) == before
    assert not any(row["src"] == ARCH_SOURCE for row in _lock(tmp_path)["files"])

