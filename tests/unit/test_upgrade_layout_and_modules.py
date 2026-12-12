"""Focused module-upgrade and layout-migration checks.

Guards:
- install._scaffold.cli.main
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- install/_scaffold/upgrade.py
- install/_scaffold/layout_migration.py
- install/_scaffold/layout_catalog.py

Whole-file guard reasons:
install/_scaffold/upgrade.py — public upgrade actions drive the layout and module cases, including their refusal paths.
install/_scaffold/layout_migration.py — layout planning and healing depend on the migration logic and its guarded writes.
install/_scaffold/layout_catalog.py — layout recovery uses the shipped inventory of known moves.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from install import scaffold
from install._scaffold import upgrade


LOCK = "dev/.cairn/cairn-lock.yml"
RECEIPT = "dev/.cairn-upgrade/layout/receipt.json"
OLD = ("tools/board.py", "tools/git_read.py")
NEW = ("dev/tools/board.py", "dev/tools/git_read.py")
ORIGINAL = (b"# original board\n", b"# original git_read\n")
LATEST = (b"# latest board\n", b"# latest git_read\n")
FORK = b"# user's git_read\n"


def _put(root: Path, name: str, raw: bytes) -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def _git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), "-c", "core.fsmonitor=false", "-c", "core.autocrlf=false",
         "-c", "user.name=Layout test", "-c", "user.email=layout@example.invalid",
         "-c", "commit.gpgsign=false", *args],
        stderr=subprocess.PIPE, timeout=20,
    ).decode("utf-8").strip()


def _commit(root: Path, message: str) -> str:
    _git(root, "add", "--all")
    _git(root, "commit", "-m", message)
    return _git(root, "rev-parse", "HEAD")


def _digest(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


@pytest.fixture
def layout(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    for root in (source, target):
        root.mkdir()
        _git(root, "init", "-q")
    names = tuple(f"skills/_lib/{Path(path).name}" for path in OLD)
    for paths, contents in ((OLD, ORIGINAL), (NEW, LATEST)):
        rows = tuple(zip(names, paths, (True, True)))
        _put(source, "bootstrap/_scaffold/config.py", (
            "_CORE_MAPPINGS: tuple = ()\n_MODULE_MAPPINGS: dict = {}\n"
            f"_SKILLS_MAPPINGS: tuple = {rows!r}\n"
        ).encode("utf-8"))
        for name, raw in zip(names, contents):
            _put(source, f"templates/{name}", raw)
        if paths == OLD:
            _put(source, "docs/dev-tour.md", b"Old tour\n")
        else:
            _put(source, "templates/onboarding/dev-tour.md", b"New tour\n")
        revision = _commit(source, str(paths))
        if paths == OLD:
            old_rev = revision
    lock = {"schema": 1, "cairn_commit": old_rev, "modules": [],
            "profile": {"preset": "solo-greenfield"}, "files": []}
    for name, path, base, installed in zip(names, OLD, ORIGINAL, (ORIGINAL[0], FORK)):
        _put(target, path, installed)
        lock["files"].append({"src": name, "dst": path, "verbatim": True,
                              "base_hash": _digest(base), "hash": _digest(installed)})
    _put(target, "tools/project.py", b"# unrelated project tool\n")
    _put(target, "CLAUDE.md", b"@AGENTS.md\nProject wrapper\n")
    lock["files"].append({"src": "core/VENDOR.md", "dst": "VENDOR.md", "verbatim": False})
    _put(target, "dev/modules/onboarding/agent-team-onboarding.md", b"Project onboarding\n")
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    _commit(target, "pre-layout project")
    return source, target, old_rev


def _upgrade(layout, *args: str) -> int:
    source, target, _ = layout
    return upgrade.cmd_upgrade(["--cairn-root", str(source), "--target", str(target), *args])


def test_packaged_source_only_needs_history_for_legacy_paths(layout, capsys):
    source, target, _ = layout
    def make_writable(function, name, _error):
        # Windows marks Git's object files read-only and will not delete one
        # until that is lifted.
        os.chmod(name, stat.S_IWRITE)
        function(name)

    shutil.rmtree(source / ".git", onexc=make_writable)
    assert _upgrade(layout, "--plan") == 2
    error = capsys.readouterr().err
    assert "Git checkout" in error and OLD[0] in error

    lock = scaffold.read_lockfile(target)
    for record in lock["files"]:
        if record["dst"] in OLD:
            old = record["dst"]
            record["dst"] = NEW[OLD.index(old)]
            destination = target / record["dst"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            (target / old).rename(destination)
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    assert _upgrade(layout, "--plan") == 0
    assert not (target / RECEIPT).exists()


def _keyed_moved_record(old_rev: str) -> dict:
    return {"src": "skills/_lib/board.py", "dst": NEW[0], "verbatim": True,
            "base_hash": _digest(LATEST[0]), "hash": _digest(LATEST[0]),
            "layout_ancestry": "verified", "layout_base_commit": old_rev,
            "layout_fork": False}


def test_heal_layout_removes_keys_from_moved_records_only(layout, capsys):
    _, target, old_rev = layout
    _put(target, NEW[0], LATEST[0])
    lock = scaffold.read_lockfile(target)
    lock["files"].append(_keyed_moved_record(old_rev))
    for row in lock["files"]:
        if row["dst"] == OLD[0]:
            row.update(layout_ancestry="verified", layout_base_commit=old_rev, layout_fork=False)
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    _commit(target, "lock with layout keys on a moved record and an old path")
    expected = scaffold.read_lockfile(target)
    for row in expected["files"]:
        if row["dst"] == NEW[0]:
            for key in ("layout_ancestry", "layout_base_commit", "layout_fork"):
                row.pop(key)

    assert _upgrade(layout, "--heal-layout") == 0
    assert "Removed layout keys from 1 lock record(s). Commit dev/.cairn/cairn-lock.yml." \
        in capsys.readouterr().out
    assert scaffold.read_lockfile(target) == expected
    records = {row["dst"]: row for row in scaffold.read_lockfile(target)["files"]}
    assert records[OLD[0]]["layout_base_commit"] == old_rev

    assert _upgrade(layout, "--heal-layout") == 0
    assert "Nothing to heal." in capsys.readouterr().out


def test_heal_layout_refuses_a_dirty_lock(layout, capsys):
    _, target, old_rev = layout
    _put(target, NEW[0], LATEST[0])
    lock = scaffold.read_lockfile(target)
    lock["files"].append(_keyed_moved_record(old_rev))
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    before = (target / LOCK).read_bytes()

    assert _upgrade(layout, "--heal-layout") == 1
    assert (target / LOCK).read_bytes() == before
    assert "unsaved edits" in capsys.readouterr().err


SHALLOW_TEXT = ("unproved ancestry; the Cairn checkout is shallow, so the release "
                "this copy came from is not in it")
SHALLOW_FETCH = ("Fetch the full history in the Cairn checkout (git fetch --unshallow "
                 "--tags), then run this again.")


def test_shallow_cairn_checkout_says_to_fetch_the_history(layout, capsys, tmp_path):
    source, target, _ = layout
    shallow = tmp_path / "shallow"
    _git(tmp_path, "clone", "--depth", "1", "file://" + source.as_posix(), str(shallow))

    assert scaffold.main(["upgrade", "--cairn-root", str(shallow), "--target", str(target),
                          "--plan", "--to", "HEAD"]) == 2
    error = capsys.readouterr().err
    assert f"{OLD[0]}: {SHALLOW_TEXT}" in error
    assert error.count(SHALLOW_FETCH) == 1


def test_stale_hash_with_crlf_base_is_planned_as_a_copy(layout, capsys):
    _, target, _ = layout
    lock = scaffold.read_lockfile(target)
    record = next(row for row in lock["files"] if row["dst"] == OLD[0])
    crlf = ORIGINAL[0].replace(b"\n", b"\r\n")
    record["hash"] = record["base_hash"] = _digest(crlf)
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    _commit(target, "lock whose base hash is the CRLF form of the original")

    assert _upgrade(layout, "--plan", "--to", "HEAD") == 0
    assert "  copy: " + OLD[0] + " -> " + NEW[0] in capsys.readouterr().out


CHECK_DST = "dev/modules/claim-check.md"
CHECK_BASE = "dev/.cairn/base/" + CHECK_DST
CHECK_TEMPLATE = b"Run `{{claim_check_command}}` on a document.\n"
CHECK_OLD = b"Run `python scripts/claim_check.py` on a document.\n"
CHECK_NEW = b"Run `python dev/tools/claim_check.py` on a document.\n"
CHECK_EDITED = b"Run `python scripts/claim_check.py` on a document. Mine.\n"


def _claim_check_tree(layout, *, edited: bytes = CHECK_OLD, token: str = "python scripts/claim_check.py"):
    """A lock whose claim_check_command still names the pre-0.8 script, with the
    moved script's record and the rendered module doc as an adopter has it."""
    _, target, _ = layout
    _put(target, CHECK_BASE, CHECK_TEMPLATE)
    _put(target, CHECK_DST, edited)
    _put(target, "dev/tools/claim_check.py", b"# claim check\n")
    lock = scaffold.read_lockfile(target)
    lock["tokens"] = {"claim_check_command": token}
    lock["files"].append({"src": "modules/default-on/claim-check.md", "dst": CHECK_DST,
                          "verbatim": False, "base_cache": CHECK_BASE,
                          "base_hash": _digest(CHECK_TEMPLATE), "hash": _digest(edited)})
    lock["files"].append({"src": "modules/default-on/claim_check.py",
                          "dst": "dev/tools/claim_check.py", "verbatim": True,
                          "base_hash": _digest(b"# claim check\n"),
                          "hash": _digest(b"# claim check\n")})
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    _commit(target, "pre-0.8 claim-check setting")


def test_heal_layout_corrects_the_token_and_an_unedited_file(layout, capsys):
    _, target, _ = layout
    _claim_check_tree(layout)

    assert _upgrade(layout, "--heal-layout") == 0
    lock = scaffold.read_lockfile(target)
    assert lock["tokens"]["claim_check_command"] == "python dev/tools/claim_check.py"
    assert (target / CHECK_DST).read_bytes() == CHECK_NEW
    record = next(row for row in lock["files"] if row["dst"] == CHECK_DST)
    assert record["hash"] == _digest(CHECK_NEW)
    assert record["base_hash"] == _digest(CHECK_TEMPLATE)


def test_heal_layout_keeps_and_names_an_edited_file(layout, capsys):
    _, target, _ = layout
    _claim_check_tree(layout, edited=CHECK_EDITED)

    assert _upgrade(layout, "--heal-layout") == 0
    assert (f"kept {CHECK_DST}: you edited it, so it still names the old path; "
            "correct it by hand") in capsys.readouterr().out
    assert (target / CHECK_DST).read_bytes() == CHECK_EDITED
    lock = scaffold.read_lockfile(target)
    assert lock["tokens"]["claim_check_command"] == "python dev/tools/claim_check.py"
    record = next(row for row in lock["files"] if row["dst"] == CHECK_DST)
    assert record["hash"] == _digest(CHECK_EDITED)


def test_heal_layout_second_run_has_nothing_to_heal(layout, capsys):
    _claim_check_tree(layout)
    assert _upgrade(layout, "--heal-layout") == 0
    capsys.readouterr()

    assert _upgrade(layout, "--heal-layout") == 0
    assert "Nothing to heal." in capsys.readouterr().out


def test_heal_layout_leaves_a_custom_token_value_alone(layout, capsys):
    _, target, _ = layout
    _claim_check_tree(layout, token="python tools/my_check.py")
    before = (target / LOCK).read_bytes()

    assert _upgrade(layout, "--heal-layout") == 0
    assert "Nothing to heal." in capsys.readouterr().out
    assert (target / LOCK).read_bytes() == before
    assert (target / CHECK_DST).read_bytes() == CHECK_OLD
