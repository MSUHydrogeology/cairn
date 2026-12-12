"""Focused module-upgrade and layout-migration checks.

Guards:
- install._scaffold.cli.main
- install._scaffold.security._assert_safe_write
- install._scaffold.security._remove_unchanged_file
- install._scaffold.security._write_by_replacing
- install._scaffold.security._stage_exclusive
- install._scaffold.install.write_install_lockfile
- install._scaffold.install.install_core
- install._scaffold.install.install_modules
- install._scaffold.install._substitute_module_inventory
- install._scaffold.install._module_task_blocks
- install._scaffold.install.reconcile_generated_blocks
- install._scaffold.config.InstallSpec
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.config.expand_preset
- install._scaffold.config.select_optional_templates
- install._scaffold.install.install_optional
- install._scaffold.install.install_skills
- install.verify_integrity.verify
- install._scaffold.config._MODULE_REQUIRED_TOKENS
- install._scaffold.lockfile._refuse_secret_tokens
- install._scaffold.lockfile.classify_verbatim
- install._scaffold.merge.merge_file
- install._scaffold.merge.parse_slots
- install._scaffold.slotmerge.substitute_tokens
- templates/skills/_lib/git_read.py
- templates/core/AGENTS.md
- templates/core/VENDOR.md
- templates/core/CHANGELOG.md
- templates/core/dev/PLANNING.md
- templates/core/dev/modules/README.md
- templates/modules/team-gated/dual-review.md
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- install/_scaffold/upgrade.py
- install/_scaffold/layout_migration.py
- install/_scaffold/layout_catalog.py

Whole-file guard reasons:
templates/core/AGENTS.md — the tests exercise the ungated installed rules and mergeable destination observations.
templates/core/VENDOR.md — upgrade resolves and records the installed wrapper at its actual path.
templates/core/CHANGELOG.md — occupied changelog destinations stay intact across the guarded adoption attempts.
templates/core/dev/PLANNING.md — module adoption retains the project's board bytes while appending a task.
templates/core/dev/modules/README.md — adoption reconciles the generated module inventory while retaining project edits.
templates/modules/team-gated/dual-review.md — the tests adopt this module and verify its recorded discovery state.
templates/skills/_lib/git_read.py — distinguish the exact shipped reader bytes from changed or unavailable bytes.
install/_scaffold/upgrade.py — public upgrade actions drive the layout and module cases, including their refusal paths.
install/_scaffold/layout_migration.py — layout planning and healing depend on the migration logic and its guarded writes.
install/_scaffold/layout_catalog.py — layout recovery uses the shipped inventory of known moves.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from install import scaffold, verify_integrity
from install._scaffold import upgrade
from install._scaffold.config import InstallSpec, _MODULE_MAPPINGS, expand_preset
from tests._repo_root import repository_root
from tests._windows_programs import make_symlink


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


GIT_READ_CRLF = (
    "Cairn's copy of templates/skills/_lib/git_read.py has Windows line endings, "
    "so the installer cannot trust it. Git did this when it cloned Cairn with "
    "core.autocrlf=true. In the Cairn checkout run `git config core.autocrlf "
    "false`, delete that file, and run `git checkout -- "
    "templates/skills/_lib/git_read.py`. Then run this command again. A new clone "
    "made with `git clone -c core.autocrlf=false` also works."
)
GIT_READ_OTHER = (
    "Cairn's copy of templates/skills/_lib/git_read.py could not be loaded "
    "(it was edited, is a link, or is damaged). Restore it from the Cairn "
    "release you are installing from, then run this command again."
)


def test_unbound_git_reader_names_its_cause(layout, capsys, monkeypatch, tmp_path):
    helper = repository_root(Path(__file__)) / "templates/skills/_lib/git_read.py"
    raw = helper.read_bytes().replace(b"\n", b"\r\n")
    copy = tmp_path / "git_read.py"
    copy.write_bytes(raw)

    def unbound():
        raise RuntimeError("Git read helper binding failed")

    monkeypatch.setattr(upgrade, "_git_read_helper", unbound)
    monkeypatch.setattr(upgrade, "_git_read_helper_path", lambda: str(copy))
    assert _upgrade(layout, "--plan") == 2
    error = capsys.readouterr().err
    assert GIT_READ_CRLF in error


def test_exact_copy_is_not_called_line_endings(layout, capsys, monkeypatch, tmp_path):
    helper = repository_root(Path(__file__)) / "templates/skills/_lib/git_read.py"
    copy = tmp_path / "git_read.py"
    copy.write_bytes(helper.read_bytes())

    def unbound():
        raise RuntimeError("Git read helper binding failed")

    monkeypatch.setattr(upgrade, "_git_read_helper", unbound)
    monkeypatch.setattr(upgrade, "_git_read_helper_path", lambda: str(copy))
    assert _upgrade(layout, "--plan") == 2
    error = capsys.readouterr().err
    assert GIT_READ_CRLF not in error
    assert GIT_READ_OTHER in error


@pytest.mark.parametrize("case", ("oversize", "missing", "linked"))
def test_a_helper_that_cannot_be_read_safely_is_not_called_line_endings(
        layout, capsys, monkeypatch, tmp_path, case):
    helper = repository_root(Path(__file__)) / "templates/skills/_lib/git_read.py"
    crlf = helper.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    copy = tmp_path / "git_read.py"
    if case == "oversize":
        copy.write_bytes(crlf + b"#" * (upgrade._GIT_READ_MAX_BYTES + 1))
    elif case == "linked":
        real = tmp_path / "real.py"
        real.write_bytes(crlf)
        try:
            make_symlink(copy, real)
        except OSError:
            pytest.skip("links cannot be made on this host")

    def unbound():
        raise RuntimeError("Git read helper binding failed")

    monkeypatch.setattr(upgrade, "_git_read_helper", unbound)
    monkeypatch.setattr(upgrade, "_git_read_helper_path", lambda: str(copy))
    assert _upgrade(layout, "--plan") == 2
    error = capsys.readouterr().err
    assert GIT_READ_CRLF not in error
    assert GIT_READ_OTHER in error


def test_unbound_git_reader_names_its_cause_for_a_to_upgrade(layout, capsys, monkeypatch, tmp_path):
    helper = repository_root(Path(__file__)) / "templates/skills/_lib/git_read.py"
    copy = tmp_path / "git_read.py"
    copy.write_bytes(helper.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))

    def unbound():
        raise RuntimeError("Git read helper binding failed")

    monkeypatch.setattr(upgrade, "_git_read_helper", unbound)
    monkeypatch.setattr(upgrade, "_git_read_helper_path", lambda: str(copy))
    code = _upgrade(layout, "--plan", "--to", "HEAD")
    error = capsys.readouterr().err
    assert GIT_READ_CRLF in error
    assert code == 1, (code, error)


def test_apply_refusal_prints_no_terminal_escape_from_the_error_text(layout, capsys, monkeypatch):
    def refuse(*_args, **_kwargs):
        raise upgrade.ScaffoldSecurityError("path\x1b[31m\nforged")

    monkeypatch.setattr(upgrade, "_layout_command", refuse)
    assert _upgrade(layout, "--apply") == 2
    err = capsys.readouterr().err
    assert "\x1b" not in err and "forged" in err
    assert len(err.splitlines()) == 1



def test_containment_refusal_prints_no_terminal_escape_from_the_error_text(layout, capsys, monkeypatch):
    def refuse(*_args, **_kwargs):
        raise upgrade.ScaffoldSecurityError("path\x1b[31m\nforged")

    monkeypatch.setattr(upgrade, "_check_lockfile_paths", refuse)
    assert _upgrade(layout, "--apply") == 2
    err = capsys.readouterr().err
    assert "\x1b" not in err and "forged" in err
    assert len(err.splitlines()) == 1



def test_profile_read_warning_prints_no_terminal_escape_from_the_error_text(layout, capsys, monkeypatch):
    _, target, _ = layout
    _put(target, "dev/.cairn/profile.yml", b"profile: x\n")

    def refuse(*_args, **_kwargs):
        raise ValueError("bad\x1b[31m\nforged")

    monkeypatch.setattr(upgrade, "load_config", refuse)
    upgrade._resolve_current_profile(target, scaffold.read_lockfile(target))
    err = capsys.readouterr().err
    assert "\x1b" not in err and "forged" in err and "could not read" in err
    assert not any(line.startswith("forged") for line in err.splitlines())



def test_heal_layout_prints_no_token_name_from_the_lock_that_is_not_plain(layout, capsys):
    _, target, _ = layout
    _claim_check_tree(layout)
    lock = scaffold.read_lockfile(target)
    lock["tokens"]["evil\x1b]0;x\x07"] = "python scripts/claim_check.py"
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    _commit(target, "a token name holding a terminal escape")

    assert _upgrade(layout, "--heal-layout") == 0
    assert "\x1b" not in capsys.readouterr().out
    lock = scaffold.read_lockfile(target)
    assert lock["tokens"]["claim_check_command"] == "python dev/tools/claim_check.py"
    assert lock["tokens"]["evil\x1b]0;x\x07"] == "python scripts/claim_check.py"


s = scaffold
CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"

requires_intent_package = pytest.mark.skipif(
    not (TEMPLATES_ROOT / "modules" / "team-gated" / "_intent").exists(),
    reason="the _intent split package is not in templates",
)

_MODULE = "work-intents"
_PKG_NAMES = ("__init__", "shared", "record_io", "identity", "conflict", "hooks", "cli")
_PKG_DSTS = [f"dev/tools/_intent/{name}.py" for name in _PKG_NAMES]


def _install(target: Path, *, include_report: bool = False) -> None:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n"
        f"modules_add:\n  - {_MODULE}\n" + ("  - doc-drift-prevention\n" if include_report else ""),
        encoding="utf-8",
    )
    assert s.main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ]) == 0


def _write_lock(target: Path, lock: dict) -> None:
    (target / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")


def _make_pre_split(target: Path, *, keep_on_disk: tuple[str, ...] = ()) -> None:
    """Mutate a freshly-installed tree to look like a **pre-split adopter**: drop
    the `_lifecycle_metrics/*` package entries from the lockfile and delete the
    on-disk package files, so the lockfile no longer knows the package exists
    (the state an adopter who bootstrapped before the split lands in). The facade
    stays tracked. `keep_on_disk` leaves named dsts on disk (un-tracked) to model
    an occupied-destination collision."""
    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] not in _PKG_DSTS]
    _write_lock(target, lock)
    for dst in _PKG_DSTS:
        if dst in keep_on_disk:
            continue
        p = target / dst
        if p.exists():
            p.unlink()


@requires_intent_package
class TestLockfileWritersWriteByReplacing:
    def test_install_does_not_write_through_a_hardlink(self, tmp_path: Path):
        target = tmp_path / "target"
        target.mkdir()
        lock = target / s._LOCKFILE_REL
        lock.parent.mkdir(parents=True)
        victim = tmp_path / "victim"
        victim.write_bytes(b"junk")
        os.link(victim, lock)
        _install(target)
        assert victim.read_bytes() == b"junk"
        assert lock.stat().st_nlink == 1
        assert s.read_lockfile(target) is not None

    def test_init_lock_does_not_write_through_a_hardlink(self, tmp_path: Path):
        target = tmp_path.resolve()
        _install(target)
        lock = target / s._LOCKFILE_REL
        lock.unlink()
        profile = target / "dev/.cairn/profile.yml"
        profile.write_text(
            "project_name: Demo\ntest_command: pytest\nage: greenfield\n"
            "size: small\ncomplexity: simple\nlanguage: single\n"
            "human_team: solo\nagent_team: single\n", encoding="utf-8"
        )
        victim = tmp_path / "victim-init"
        victim.write_bytes(b"junk")
        os.link(victim, lock)
        assert s.main(["upgrade", "--target", str(target), "--init-lock",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        assert victim.read_bytes() == b"junk"
        assert lock.stat().st_nlink == 1

    def test_finalize_does_not_write_through_a_hardlink(self, tmp_path: Path):
        target = tmp_path.resolve()
        _install(target)
        lock = target / s._LOCKFILE_REL
        victim = tmp_path / "victim-finalize"
        victim.write_bytes(lock.read_bytes())
        lock.unlink()
        os.link(victim, lock)
        before = victim.read_bytes()
        assert s.main(["upgrade", "--target", str(target), "--finalize",
                       "AGENTS.md", "--cairn-root", str(CAIRN_ROOT)]) == 0
        assert victim.read_bytes() == before
        assert lock.stat().st_nlink == 1

    def test_apply_refuses_a_hardlinked_lock_before_writing(
            self, tmp_path: Path, capsys: pytest.CaptureFixture[str]):
        target = tmp_path.resolve()
        _install(target)
        _make_pre_split(target)
        base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
        assert s.main(base + ["--stage"]) == 0
        lock = target / s._LOCKFILE_REL
        victim = tmp_path / "victim-apply"
        victim.write_bytes(lock.read_bytes())
        lock.unlink()
        os.link(victim, lock)
        before = victim.read_bytes()
        capsys.readouterr()
        assert s.main(base + ["--apply"]) == 2
        assert "cairn-lock.yml has unexpected hard links" in capsys.readouterr().err
        assert victim.read_bytes() == before
        assert lock.read_bytes() == before
        assert lock.samefile(victim)


@requires_intent_package
class TestLockCommitWritesThroughExclusiveTemporaries:
    @pytest.mark.parametrize("plant", ["symlink", "hardlink"])
    def test_finalize_never_writes_through_links_at_the_old_fixed_temporary_names(
        self, tmp_path: Path, plant: str,
    ):
        target = tmp_path / "target"
        target.mkdir()
        target = target.resolve()
        _install(target)
        lock = target / s._LOCKFILE_REL
        cache = target / "dev/.cairn/base/new-template.txt"
        cache.parent.mkdir(parents=True, exist_ok=True)
        victim = tmp_path / "victim"
        victim.write_bytes(b"outside")
        old_names = [
            lock.with_name(lock.name + ".tmp"),
            cache.with_name(cache.name + ".tmp"),
        ]
        for name in old_names:
            if plant == "symlink":
                make_symlink(name, victim)
            else:
                os.link(victim, name)
        assert s.main(["upgrade", "--target", str(target), "--finalize",
                       "AGENTS.md", "--cairn-root", str(CAIRN_ROOT)]) == 0
        assert victim.read_bytes() == b"outside"
        assert all(name.read_bytes() == b"outside" for name in old_names)
        assert s.read_lockfile(target) is not None


@requires_intent_package
def test_occupied_destination_is_hard_blocked_not_ack_bypassable(tmp_path: Path):
    target = tmp_path.resolve()
    _install(target)
    # Drop the package from the lockfile but leave ONE package file on disk
    # (unlocked) with adopter-local content -> a genuine new-upstream spec whose
    # destination already exists outside the lockfile.
    collide = _PKG_DSTS[1]   # tools/_lifecycle_metrics/config.py
    _make_pre_split(target, keep_on_disk=(collide,))
    (target / collide).write_text("# adopter-local content\n", encoding="utf-8")

    lock = s.read_lockfile(target)
    plans, _ = s._compute_upgrade(
        target, CAIRN_ROOT, TEMPLATES_ROOT, lock, to_ref=None)
    by_dst = {p.dst: p for p in plans}

    # The collision is a DISTINCT hard-blocking kind (NOT ordinary review-only),
    # so generic --ack-review-only cannot bypass it; the rest add as new-module.
    assert by_dst[collide].kind == "new-module-blocked"
    assert by_dst[collide].kind not in s._ADVANCING_KINDS
    assert all(by_dst[d].kind == "new-module" for d in _PKG_DSTS if d != collide)

    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    # Neither plain --apply, NOR --ack-review-only, NOR --force may advance.
    assert s.main(base + ["--apply"]) != 0
    assert s.main(base + ["--apply", "--ack-review-only"]) != 0
    assert s.main(base + ["--apply", "--ack-review-only", "--force"]) != 0
    # The adopter-local content is untouched; the lock did NOT advance to record
    # the collided file (it must never be left importable-but-unattested); and
    # the sibling adds did not land either (the whole apply failed closed).
    assert (target / collide).read_text() == "# adopter-local content\n"
    lock_after = s.read_lockfile(target)
    assert not any(r["dst"] == collide for r in lock_after["files"])
    assert not (target / _PKG_DSTS[0]).exists()


@requires_intent_package
@pytest.mark.parametrize("force", [False, True])
def test_destination_appearing_after_stage_blocks_apply(tmp_path: Path, force: bool):
    target = tmp_path.resolve()
    _install(target)
    _make_pre_split(target)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0

    # Another process creates one staged (expected-absent) destination AFTER
    # --stage, with its own content.
    appeared = target / _PKG_DSTS[2]
    appeared.parent.mkdir(parents=True, exist_ok=True)
    appeared.write_text("# created after stage\n", encoding="utf-8")

    apply = base + ["--apply"] + (["--force"] if force else [])
    assert s.main(apply) != 0, "apply must fail closed on a reappeared dst"
    # The content created since --stage is NOT overwritten.
    assert appeared.read_text() == "# created after stage\n"


@requires_intent_package
def test_symlinked_destination_after_stage_blocks_apply(tmp_path: Path):
    target = tmp_path.resolve()
    _install(target)
    _make_pre_split(target)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0

    # A symlink appears at a staged destination -> fail closed (broken symlinks
    # do not satisfy exists(), so the guard checks is_symlink() too).
    link = target / _PKG_DSTS[3]
    link.parent.mkdir(parents=True, exist_ok=True)
    make_symlink(link, target / "nonexistent-target")
    assert s.main(base + ["--apply"]) != 0


@requires_intent_package
@pytest.mark.parametrize("changed", ["planning", "inventory"])
def test_staged_module_discovery_refuses_changed_inputs(
    tmp_path: Path, changed: str,
) -> None:
    """A staged apply refuses changed discovery bytes without partial writes."""
    target = tmp_path.resolve()
    _install(target)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    planning = target / "dev/PLANNING.md"
    inventory = target / "dev/modules/README.md"
    lock = target / s._LOCKFILE_REL
    before = (planning.read_bytes(), inventory.read_bytes(), lock.read_bytes())
    path = planning if changed == "planning" else inventory
    path.write_bytes(path.read_bytes() + b"\nchanged after stage\n")
    changed_bytes = path.read_bytes()
    assert s.main(base + ["--apply"]) != 0
    assert planning.read_bytes() == (changed_bytes if path == planning else before[0])
    assert inventory.read_bytes() == (changed_bytes if path == inventory else before[1])
    assert lock.read_bytes() == before[2]


@requires_intent_package
def test_module_additions_under_explicit_to_are_hard_blocked(tmp_path: Path):
    target = tmp_path.resolve()
    _install(target)
    _make_pre_split(target)

    lock = s.read_lockfile(target)
    # Under an explicit --to, structural additions are enumerated from the
    # running registry (which need not match the ref) -> NOT silently skipped,
    # but a hard block, so a facade cannot advance without its package.
    plans, _ = s._compute_upgrade(
        target, CAIRN_ROOT, TEMPLATES_ROOT, lock, to_ref="HEAD")
    assert [p for p in plans if p.kind == "new-module"] == []   # no silent add
    blocked = [p for p in plans if p.kind == "new-module-blocked"]
    assert len(blocked) == len(_PKG_DSTS), f"expected all blocked, got {len(blocked)}"
    assert all(p.kind not in s._ADVANCING_KINDS for p in blocked)

    # Public path: a --to upgrade with pending additions fails closed at apply
    # (nothing advances), proving the facade cannot move without its package.
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT),
            "--to", "HEAD"]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) != 0
    assert s.main(base + ["--apply", "--ack-review-only", "--force"]) != 0


# Declared exception (internal hook): Hook: UP._MODULE_MAPPINGS patched; registry is code, no public input.
@requires_intent_package
@pytest.mark.parametrize("case", ["duplicate", "core-collision", "absent-first-source"])
def test_duplicate_destination_ownership_is_refused(
    tmp_path: Path, monkeypatch, case: str,
):
    target = tmp_path.resolve()
    _install(target)
    if case == "duplicate":
        _make_pre_split(target)

    import install._scaffold.upgrade as UP  # noqa: PLC0415
    lock = s.read_lockfile(target)
    lifecycle = "default-on/_lifecycle_metrics/__init__.py"
    if case == "duplicate":
        # A second adopted-module spec claims an already-claimed NEW
        # destination (the first package file).
        extra = [InstallSpec(lifecycle, _PKG_DSTS[0], verbatim=True),
                 InstallSpec(lifecycle, _PKG_DSTS[0], verbatim=True)]
    elif case == "core-collision":
        # A module spec claims an existing core destination.
        extra = [InstallSpec(lifecycle, UP._CORE_MAPPINGS[0][1], verbatim=True)]
    else:
        # Two specs claim the same NEW dst; the FIRST points at a non-existent
        # template. The source-state-blind preflight still refuses (a per-file
        # check could skip the first on source absence and miss the duplicate).
        dup_dst = "tools/_lifecycle_metrics/dup_target.py"
        extra = [InstallSpec("default-on/_lifecycle_metrics/does_not_exist.py",
                             dup_dst, verbatim=True),
                 InstallSpec(lifecycle, dup_dst, verbatim=True)]
    patched = dict(UP._MODULE_MAPPINGS)
    adopted = next(m for m in lock.get("modules", []) if m in patched)
    patched[adopted] = list(patched[adopted]) + extra
    monkeypatch.setattr(UP, "_MODULE_MAPPINGS", patched)

    with pytest.raises(ValueError, match="mapping ownership conflict"):
        upgrade.cmd_upgrade(["--target", str(target), "--cairn-root", str(CAIRN_ROOT), "--plan"])


# Declared exception (internal hook): Hook: UP._MODULE_MAPPINGS patched with traversing dst; registry is code, so no public input yields it. Asserts via public --stage.
@requires_intent_package
def test_malformed_module_destination_is_refused_at_stage(tmp_path: Path, monkeypatch):
    target = tmp_path.resolve()
    _install(target)
    _make_pre_split(target)
    escaped = tmp_path / "escaped.txt"   # OUTSIDE the adopter target
    assert not escaped.exists()

    # Inject a hypothetical malformed hard-coded InstallSpec.dst with traversal
    # (a real src so the template resolves; the dst escapes the target).
    import install._scaffold.upgrade as UP  # noqa: PLC0415
    lock = s.read_lockfile(target)
    patched = dict(UP._MODULE_MAPPINGS)
    adopted = next(m for m in lock.get("modules", []) if m in patched)
    patched[adopted] = list(patched[adopted]) + [
        InstallSpec("team-gated/_intent/__init__.py",
                    "../../../../escaped.txt", verbatim=True)]
    monkeypatch.setattr(UP, "_MODULE_MAPPINGS", patched)

    # --stage fails closed (ScaffoldSecurityError -> CLI exit 2) and writes
    # NOTHING outside the target.
    rc = s.main(["upgrade", "--target", str(target),
                 "--cairn-root", str(CAIRN_ROOT), "--stage"])
    assert rc != 0
    assert not escaped.exists()


@requires_intent_package
def test_symlinked_dev_parent_does_not_escape_at_stage(tmp_path: Path):
    # The stage ROOT mutation (rmtree/mkdir) must be containment-
    # guarded BEFORE it runs -- a symlinked ``target/dev`` parent must not let
    # --stage delete/recreate an EXTERNAL directory.
    target = tmp_path.resolve()
    _install(target)
    _make_pre_split(target)
    # Move dev/ outside the target, symlink target/dev -> it, and seed an
    # external staging dir with a sentinel that must survive.
    external_dev = tmp_path / "external_dev"
    (target / "dev").rename(external_dev)
    make_symlink(target / "dev", external_dev, target_is_directory=True)
    ext_stage = external_dev / ".cairn-upgrade"
    ext_stage.mkdir(parents=True, exist_ok=True)
    sentinel = ext_stage / "sentinel.txt"
    sentinel.write_text("survive me\n", encoding="utf-8")

    rc = s.main(["upgrade", "--target", str(target),
                 "--cairn-root", str(CAIRN_ROOT), "--stage"])
    # Refuses (containment exit 2) AND the external staging dir is untouched.
    assert rc != 0
    assert ext_stage.exists(), "external stage dir was deleted (containment escape)"
    assert sentinel.read_text() == "survive me\n"


# Declared exception (internal hook): forces os.replace to fail inside internal _commit_lock_and_caches; no public way to fail the replace.
@requires_intent_package
@pytest.mark.parametrize("failing", ["first-replace", "lockfile-replace"])
def test_commit_lock_and_caches_is_atomic_on_replace_failure(
    tmp_path, monkeypatch, failing,
):
    # An interrupted multi-file commit leaves the prior authority coherent --
    # the old lockfile is unchanged, no staged temporary is left behind, and
    # when the very first replace fails no live cache was replaced.
    import os  # noqa: PLC0415
    import install._scaffold.upgrade as UP  # noqa: PLC0415
    target = tmp_path.resolve()
    _install(target)
    lock = s.read_lockfile(target)
    before = (target / s._LOCKFILE_REL).read_bytes()
    real_replace = os.replace

    if failing == "first-replace":
        new_cache = target / "dev/.cairn/base/new-template.txt"
        new_cache.parent.mkdir(parents=True, exist_ok=True)

        def boom(*_args):
            raise OSError("replace refused")
        lock2 = lock
    else:
        new_cache = target / "dev/.cairn/base/tools/_fork/x.py"   # a NEW cache path

        def boom(src, dst):
            if str(dst) == str(target / s._LOCKFILE_REL):
                raise OSError("injected lockfile replace failure")
            return real_replace(src, dst)
        lock2 = dict(lock)
        lock2["files"] = list(lock["files"]) + [
            {"src": "modules/x/x.py", "dst": "tools/_fork/x.py", "verbatim": False,
             "hash": "sha256:" + s._sha256_hex(b"fork"), "base_hash": "sha256:00",
             "base_cache": "dev/.cairn/base/tools/_fork/x.py"}]

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        UP._commit_lock_and_caches(target, lock2, [(new_cache, b"upstream")])
    assert (target / s._LOCKFILE_REL).read_bytes() == before
    assert list(target.rglob("*.tmp")) == []
    if failing == "first-replace":
        assert not new_cache.exists()


def _printed_triple_for(out: str, collide: str) -> str | None:
    for tok in out.split():
        if tok.startswith(collide + "@"):
            return tok
    return None


def _minimal_module_lock(target: Path, *, modules=(), files=(), tokens=None) -> None:
    _write_lock(target, {
        "schema": 1,
        "profile": {"preset": None, "axes": {}},
        "modules": list(modules),
        "files": list(files),
        "tokens": dict(tokens or {}),
    })


@requires_intent_package
def test_plan_points_to_stage_without_a_live_digest(tmp_path: Path, capsys):
    collide = _PKG_DSTS[1]
    _put(tmp_path, collide, b"# adopter fork\n")
    _minimal_module_lock(tmp_path, modules=[_MODULE])
    assert upgrade.cmd_upgrade([
        "--target", str(tmp_path), "--cairn-root", str(CAIRN_ROOT), "--plan",
    ]) == 0
    out = capsys.readouterr().out
    assert "upgrade --stage" in out
    assert _printed_triple_for(out, collide) is None


# Expected adoptable modules, kept independent of the installer registry.
_ADOPTION_MODULES = (
    "reflections", "claim-check", "documentation-plan",
    "dual-review", "domain-agents", "legacy-agent", "dual-language-tests",
    "work-intents", "security-review", "issue-capture", "model-selection",
    "test-graph", "doc-drift-prevention", "examples-gallery",
    "content-security", "python-security", "portable-security-sweeps",
    "api-access-security", "web-hosting-security", "architecture-review",
    "security-verification", "adopter-release", "scientific-operator",
    "benchmarking", "validation", "remote",
)


def _minimal_discovery_project(target: Path, *, files=(), modules=(), tokens=None) -> None:
    if tokens is None:
        tokens = {"project_name": "AdoptionDiscovery", "test_command": "pytest", "python_package": "src"}
    for relative in ("dev/PLANNING.md", "dev/modules/README.md"):
        template = TEMPLATES_ROOT / "core" / relative
        data = s.substitute_tokens(template.read_text(encoding="utf-8"), tokens)
        _put(target, relative, data.encode("utf-8"))
    _minimal_module_lock(target, modules=modules, files=files, tokens=tokens)


@pytest.fixture(scope="module")
def empty_adoption_seed(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Install the empty module roster once for independent matrix copies."""
    target = tmp_path_factory.mktemp("empty-adoption").resolve()
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: AdoptionDiscovery\ntest_command: pytest\n"
        "python_package: src\nmodules: []\n", encoding="utf-8")
    assert s.main(["--config", str(cfg), "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    return target


@requires_intent_package
@pytest.mark.parametrize("old_roster", [True, False], ids=["before-upgrade", "after-upgrade"])
def test_adoption_preserves_an_edited_retired_inventory_entry(tmp_path: Path, old_roster: bool) -> None:
    target = tmp_path.resolve()
    _install(target)
    lock = s.read_lockfile(target)
    if old_roster:
        lock["modules"].append("incident-trackers")
        _write_lock(target, lock)
    inventory = target / "dev/modules/README.md"
    edited = (b"<!-- cairn:module id=incident-trackers -->\r\n"
              b"My project note.\r\n<!-- cairn:module-end id=incident-trackers -->")
    marker = b"<!-- cairn:generated-modules:start -->"
    inventory.write_bytes(inventory.read_bytes().replace(marker, marker + b"\n" + edited, 1))
    assert s.main(["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT),
                   "--adopt-module", "examples-gallery"]) == 0
    assert edited in inventory.read_bytes()
    assert b"<!-- cairn:module id=examples-gallery -->" in inventory.read_bytes()


@requires_intent_package
@pytest.mark.parametrize("module", _ADOPTION_MODULES)
def test_each_first_adoption_appends_its_task_after_original_board(
    tmp_path: Path, module: str, empty_adoption_seed: Path,
) -> None:
    assert set(_ADOPTION_MODULES) == set(_MODULE_MAPPINGS)
    target = tmp_path.resolve()
    shutil.copytree(empty_adoption_seed, target, symlinks=True, dirs_exist_ok=True)
    lock = s.read_lockfile(target)
    assert lock is not None and module not in lock["modules"]
    planning = target / "dev/PLANNING.md"
    original = (b"\xef\xbb\xbf" + planning.read_bytes().replace(b"\n", b"\r\n")
                .rstrip(b"\r\n") + b"\r\nHuman work kept exactly")
    planning.write_bytes(original)
    assert s.main(["upgrade", "--target", str(target), "--cairn-root",
                   str(CAIRN_ROOT), "--adopt-module", module]) == 0
    result = planning.read_bytes()
    assert result.startswith(original)
    suffix = result[len(original):]
    header = f"* [ ] **{module}**".encode()
    assert suffix.startswith(b"\n" + header)
    assert suffix.count(header) == 1
    lines = suffix.decode("utf-8").splitlines()
    assert len(lines) == 4
    assert lines[1][len(header):].strip(" \u2014")
    first_use = "  First use: "
    assert lines[2].startswith(first_use)
    action, separator, expected = lines[2][len(first_use):].partition(
        " Expected result: ")
    assert separator and action.strip() and expected.strip()
    entry = "  Entry point: `"
    assert lines[3].startswith(entry) and lines[3].endswith("`.")
    assert lines[3][len(entry):-2].strip()


@requires_intent_package
def test_adoption_treats_legacy_task_markers_as_project_text(
    tmp_path: Path,
) -> None:
    """Legacy task tags do not parse, authorize selection, or block adoption."""
    target = tmp_path.resolve()
    _install(target)
    planning = target / "dev/PLANNING.md"
    inventory = target / "dev/modules/README.md"
    text = planning.read_text(encoding="utf-8")
    marker = "<!-- cairn:end onboarding-tasks -->"
    legacy = ("<!-- cairn:module-task id=retired-module -->\n"
              "* [x] My preserved work\n"
              "<!-- cairn:module-task-end id=retired-module -->\n")
    text = text.replace(marker, legacy + marker)
    planning.write_text(text, encoding="utf-8", newline="\n")
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    prefix = planning.read_bytes()
    assert s.main(base + ["--adopt-module", "dual-review"]) == 0
    assert planning.read_bytes().startswith(prefix)
    assert legacy.encode() in planning.read_bytes()


@requires_intent_package
@pytest.mark.parametrize("already_recorded", [False, True], ids=["new", "recorded"])
def test_adoption_refuses_ambiguous_markers_without_writes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
    already_recorded: bool,
) -> None:
    """Malformed discovery markers refuse both adoption branches before writes."""
    target = tmp_path.resolve()
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: AdoptionDiscovery\ntest_command: pytest\n"
        "preset: solo-greenfield\n", encoding="utf-8")
    assert s.main(["--config", str(cfg), "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    if already_recorded:
        assert s.main(base + ["--adopt-module", "dual-review"]) == 0

    planning = target / "dev/PLANNING.md"
    inventory = target / "dev/modules/README.md"
    lock = target / s._LOCKFILE_REL
    path = inventory
    contents = path.read_text(encoding="utf-8")
    region = "<!-- cairn:generated-modules:start -->"
    malformed = "<!-- cairn:module id=dual-review"
    assert region in contents
    path.write_text(contents.replace(region, region + "\n" + malformed, 1),
                     encoding="utf-8")
    before = tuple(item.read_bytes() for item in (planning, inventory, lock))

    assert s.main(base + ["--adopt-module", "dual-review"]) == 2
    output = capsys.readouterr()
    assert "manually" in output.out + output.err
    assert tuple(item.read_bytes() for item in (planning, inventory, lock)) == before


@requires_intent_package
def test_adoption_refuses_unusable_lock_before_writes(tmp_path: Path) -> None:
    """A JSON object without usable roster/file records is not adoption authority."""
    target = tmp_path.resolve()
    _install(target)
    lock_path = target / s._LOCKFILE_REL
    lock = s.read_lockfile(target)
    assert lock is not None
    lock["files"][0].pop("dst")
    lock_path.write_text(s._emit_lock_yaml(lock), encoding="utf-8")
    before_lock = lock_path.read_bytes()
    planning = target / "dev/PLANNING.md"
    inventory = target / "dev/modules/README.md"
    before = (planning.read_bytes(), inventory.read_bytes())
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--adopt-module", "dual-review"]) == 2
    assert lock_path.read_bytes() == before_lock
    assert (planning.read_bytes(), inventory.read_bytes()) == before


@requires_intent_package
@pytest.mark.parametrize("already_recorded", [False, True])
@pytest.mark.parametrize("damage", [
    "hash-malformed", "hash-missing", "base-hash-malformed",
    "base-hash-missing", "base-cache-missing", "base-cache-invalid",
    "base-pair-missing",
])
def test_adoption_refuses_damaged_baseline_before_writes(
    tmp_path: Path, already_recorded: bool, damage: str,
) -> None:
    target = tmp_path.resolve()
    _install(target)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    if already_recorded:
        assert s.main(base + ["--adopt-module", "dual-review"]) == 0
    lock_path = target / s._LOCKFILE_REL
    lock = s.read_lockfile(target)
    record = next(rec for rec in lock["files"] if rec["dst"] == "AGENTS.md")
    if damage == "hash-malformed":
        record["hash"] = "broken"
    elif damage == "hash-missing":
        record.pop("hash")
    elif damage == "base-hash-malformed":
        record["base_hash"] = "sha256:1234"
    elif damage == "base-hash-missing":
        record.pop("base_hash")
    elif damage == "base-cache-missing":
        record.pop("base_cache")
    elif damage == "base-cache-invalid":
        record["base_cache"] = None
    else:
        record.pop("base_cache")
        record.pop("base_hash")
    lock_path.write_text(s._emit_lock_yaml(lock), encoding="utf-8")
    planning = target / "dev/PLANNING.md"
    inventory = target / "dev/modules/README.md"
    before = tuple(path.read_bytes() for path in (lock_path, planning, inventory))
    assert s.main(base + ["--adopt-module", "dual-review"]) == 2
    assert tuple(path.read_bytes() for path in (lock_path, planning, inventory)) == before
    assert ("dual-review" in s.read_lockfile(target)["modules"]) == already_recorded


@requires_intent_package
def test_adoption_accepts_legacy_verbatim_without_base_hash(tmp_path: Path) -> None:
    source = "skills/_lib/board.py"
    destination = "dev/tools/board.py"
    old_tool = (TEMPLATES_ROOT / source).read_bytes()
    _put(tmp_path, destination, old_tool)
    _minimal_discovery_project(tmp_path, files=[{
        "src": source, "dst": destination, "verbatim": True, "hash": _digest(old_tool),
    }])
    assert upgrade.cmd_upgrade([
        "--target", str(tmp_path), "--cairn-root", str(CAIRN_ROOT), "--adopt-module", "dual-review",
    ]) == 0


@requires_intent_package
@pytest.mark.parametrize("state", ["missing", "malformed"])
def test_adoption_refuses_missing_or_malformed_lock_before_writes(
    tmp_path: Path, state: str,
) -> None:
    target = tmp_path.resolve()
    _install(target)
    lock_path = target / s._LOCKFILE_REL
    if state == "missing":
        lock_path.unlink()
    else:
        lock_path.write_bytes(b"not a lock\n")
    planning = target / "dev/PLANNING.md"
    inventory = target / "dev/modules/README.md"
    before = (planning.read_bytes(), inventory.read_bytes(), lock_path.exists())
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--adopt-module", "work-intents"]) == 1
    assert (planning.read_bytes(), inventory.read_bytes(), lock_path.exists()) == before


@requires_intent_package
def test_adoption_refuses_invalid_utf8_board_before_lock_success(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    target = tmp_path.resolve()
    _install(target)
    planning = target / "dev/PLANNING.md"
    planning.write_bytes(b"\xff\xfe")
    lock_path = target / s._LOCKFILE_REL
    before_lock = lock_path.read_bytes()
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--adopt-module", "dual-review"]) == 2
    err = capsys.readouterr().err
    assert "not UTF-8" in err and "Traceback" not in err
    assert planning.read_bytes() == b"\xff\xfe"
    assert lock_path.read_bytes() == before_lock


@requires_intent_package
def test_adoption_refuses_missing_board_before_lock_success(tmp_path: Path) -> None:
    target = tmp_path.resolve()
    _install(target)
    planning = target / "dev/PLANNING.md"
    planning.unlink()
    lock_path = target / s._LOCKFILE_REL
    before_lock = lock_path.read_bytes()
    inventory = target / "dev/modules/README.md"
    before_inventory = inventory.read_bytes()
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--adopt-module", "work-intents"]) == 2
    assert not planning.exists()
    assert lock_path.read_bytes() == before_lock
    assert inventory.read_bytes() == before_inventory


@requires_intent_package
def test_repeat_adoption_does_not_restore_deleted_task_but_updates_inventory(
    tmp_path: Path,
) -> None:
    """A deleted task stays deleted while independent inventory repair continues."""
    target = tmp_path.resolve()
    _minimal_discovery_project(target)
    base = ["--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert upgrade.cmd_upgrade(base + ["--adopt-module", "dual-review"]) == 0
    planning = target / "dev/PLANNING.md"
    planning.write_text(re.sub(
        r"(?m)^\* \[ \] \*\*dual-review\*\*.*\n"
        r"(?:  .*\n)*", "", planning.read_text(encoding="utf-8")), encoding="utf-8")
    board_before = planning.read_bytes()
    inventory = target / "dev/modules/README.md"
    inventory.write_text(re.sub(
        r"(?ms)^<!-- cairn:module id=dual-review -->.*?"
        r"^<!-- cairn:module-end id=dual-review -->\n?", "",
        inventory.read_text(encoding="utf-8")), encoding="utf-8")
    assert upgrade.cmd_upgrade(base + ["--adopt-module", "dual-review"]) == 0
    assert planning.read_bytes() == board_before
    assert "module id=dual-review" in inventory.read_text(encoding="utf-8")


@requires_intent_package
@pytest.mark.parametrize("rel", ["dev/PLANNING.md", "dev/modules/README.md"])
@pytest.mark.parametrize("location", ["outside", "inside"])
def test_adoption_refuses_linked_discovery_destinations(
    tmp_path: Path, rel: str, location: str,
) -> None:
    """Adoption preflights both generated paths before changing any state."""
    target = tmp_path / "target"
    target.mkdir()
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: AdoptionDiscovery\ntest_command: pytest\n"
        "preset: solo-greenfield\n", encoding="utf-8")
    assert s.main(["--config", str(cfg), "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    lock_path = target / s._LOCKFILE_REL
    lock_before = lock_path.read_bytes()
    destination = target / rel
    victim = (tmp_path if location == "outside" else target) / "victim.md"
    victim_bytes = (b"outside-preserved\n" if location == "outside"
                    else destination.read_bytes())
    victim.write_bytes(victim_bytes)
    destination.unlink()
    make_symlink(destination, victim)
    module_doc = target / "dev/modules/dual-review.md"
    assert not module_doc.exists()
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--adopt-module", "dual-review"]) == 2
    assert victim.read_bytes() == victim_bytes
    assert lock_path.read_bytes() == lock_before
    assert destination.is_symlink()
    assert not module_doc.exists()


@requires_intent_package
def test_adoption_refuses_linked_inventory_parent_before_writes(tmp_path: Path) -> None:
    target = tmp_path.resolve()
    _install(target)
    lock_path = target / s._LOCKFILE_REL
    lock_before = lock_path.read_bytes()
    modules = target / "dev/modules"
    moved = target / "dev/modules-real"
    modules.rename(moved)
    make_symlink(modules, moved, target_is_directory=True)
    module_doc = moved / "dual-review.md"
    assert not module_doc.exists()
    assert s.main(["upgrade", "--target", str(target), "--cairn-root",
                   str(CAIRN_ROOT), "--adopt-module", "dual-review"]) == 2
    assert modules.is_symlink()
    assert not module_doc.exists()
    assert lock_path.read_bytes() == lock_before


@requires_intent_package
@pytest.mark.parametrize("rel", ["dev/PLANNING.md", "dev/modules/README.md"])
def test_adoption_replaces_hardlinked_discovery_without_changing_victim(
    tmp_path: Path, rel: str,
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    _install(target)
    destination = target / rel
    original = destination.read_bytes()
    victim = tmp_path / "victim.md"
    victim.write_bytes(original)
    destination.unlink()
    os.link(victim, destination)
    assert s.main(["upgrade", "--target", str(target), "--cairn-root",
                   str(CAIRN_ROOT), "--adopt-module", "dual-review"]) == 0
    assert victim.read_bytes() == original
    assert destination.read_bytes() != original
    assert destination.stat().st_nlink == 1


# Declared exception (internal hook): injects a failure in internal _stage_exclusive during adoption; no public way to fail the stage.
@requires_intent_package
def test_adoption_failed_board_stage_does_not_record_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from install._scaffold import upgrade as U

    target = tmp_path.resolve()
    _install(target)
    lock_path = target / s._LOCKFILE_REL
    planning = target / "dev/PLANNING.md"
    lock_before, board_before = lock_path.read_bytes(), planning.read_bytes()
    stage = U._stage_exclusive

    def refuse_board(path: Path, data: bytes, root: Path) -> Path:
        if path == planning:
            raise PermissionError("board staging refused")
        return stage(path, data, root)

    monkeypatch.setattr(U, "_stage_exclusive", refuse_board)
    with pytest.raises(PermissionError, match="board staging refused"):
        s.main(["upgrade", "--target", str(target), "--cairn-root",
                str(CAIRN_ROOT), "--adopt-module", "dual-review"])
    assert planning.read_bytes() == board_before
    assert lock_path.read_bytes() == lock_before
    assert "dual-review" not in s.read_lockfile(target)["modules"]


def _staged_collision(target: Path, *collides: str) -> list[str]:
    """Install, drop the package, leave `collides` on disk as adopter forks, and
    `--stage`. Returns the base CLI argv. Each collide gets distinct fork bytes."""
    _install(target)
    _make_pre_split(target, keep_on_disk=collides)
    for c in collides:
        (target / c).write_text(f"# adopter fork of {c}\n", encoding="utf-8")
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    return base


@pytest.fixture(scope="session")
def collision_seed(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("collision-seed").resolve()
    _staged_collision(target, _PKG_DSTS[1])
    return target


def _prepare_new_core_upgrade(target: Path, dst: str) -> None:
    """Remove one newly mapped root file from an install to model an older
    adopter before collision handling."""
    _install(target)
    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] != dst]
    _write_lock(target, lock)
    (target / dst).unlink()


_DUMMY_AUTH = "x.py@" + "0" * 64 + "@" + "0" * 64


@requires_intent_package
@pytest.mark.parametrize("kind", ["link", "directory"])
def test_new_core_changelog_link_collision_cannot_be_adopted(
    tmp_path: Path, kind: str,
):
    dst = "CHANGELOG.md"
    target = tmp_path.resolve()
    _prepare_new_core_upgrade(target, dst)
    victim = tmp_path.parent / f"{tmp_path.name}-outside-history.md"
    history = b"# External history\n"
    sentinel = None
    if kind == "link":
        victim.write_bytes(history)
        make_symlink(target / dst, victim)
    else:
        collision_dir = target / dst
        collision_dir.mkdir()
        sentinel = collision_dir / "adopter-data.txt"
        sentinel.write_bytes(history)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]

    assert s.main(base + ["--stage"]) != 0
    assert s.main(base + ["--adopt-collisions",
                          dst + "@" + "0" * 64 + "@" + "0" * 64]) != 0
    if kind == "link":
        assert (target / dst).is_symlink()
        assert victim.read_bytes() == history
    else:
        assert (target / dst).is_dir()
        assert sentinel is not None and sentinel.read_bytes() == history
    assert not any(r["dst"] == dst
                   for r in s.read_lockfile(target)["files"])


@requires_intent_package
@pytest.mark.parametrize("change", [
    "none",
    "bytes-swapped",
    "bytes-swapped-and-restaged",
    "wrong-upstream-digest",
    "planted-path-instead",
    "planted-path-beside",
    "collision-appeared",
])
def test_adopt_collisions_refuses_an_authorization_that_no_longer_matches_the_stage(
        tmp_path, collision_seed, capsys, change):
    """`--stage` prints the `dst@observed@upstream` triple to authorize. Pasting
    that triple adopts the file as a fork; once the reviewed bytes, the upstream
    or the set of collisions has changed (even if the stage was redone over the
    changed bytes), the same authorization is refused and nothing is recorded."""
    target = tmp_path.resolve()
    shutil.copytree(collision_seed, target, symlinks=True, dirs_exist_ok=True)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    collide, second = _PKG_DSTS[1], _PKG_DSTS[2]
    capsys.readouterr()
    assert s.main(base + ["--stage"]) == 0
    triple = _printed_triple_for(capsys.readouterr().out, collide)
    assert triple is not None
    authorizations = [triple]
    if change == "bytes-swapped":
        (target / collide).write_text("# swapped after review\n", encoding="utf-8")
    elif change == "bytes-swapped-and-restaged":
        (target / collide).write_text("# swapped after review\n", encoding="utf-8")
        assert s.main(base + ["--stage"]) == 0
    elif change == "wrong-upstream-digest":
        dst, observed, _upstream = triple.split("@")
        authorizations = [f"{dst}@{observed}@" + "b" * 64]
    elif change.startswith("planted-path"):
        (target / "unreviewed.py").write_text("# planted, never adoptable\n",
                                              encoding="utf-8")
        planted = hashlib.sha256(b"# planted, never adoptable\n").hexdigest()
        forged = f"unreviewed.py@{planted}@" + "0" * 64
        authorizations = ([forged] if change == "planted-path-instead"
                          else [triple, forged])
    elif change == "collision-appeared":
        (target / second).write_text("# appeared after authorization\n",
                                     encoding="utf-8")

    rc = s.main(base + ["--adopt-collisions", *authorizations])

    recorded = {r["dst"] for r in s.read_lockfile(target)["files"]} & {
        collide, second, "unreviewed.py"}
    assert (rc == 0, recorded) == (
        (True, {collide}) if change == "none" else (False, set()))


@requires_intent_package
@pytest.mark.parametrize("combo", [
    ["--plan", "--adopt-collisions", _DUMMY_AUTH],
    ["--stage", "--adopt-collisions", _DUMMY_AUTH],
    ["--apply", "--adopt-collisions", _DUMMY_AUTH],
    ["--adopt-collisions", _DUMMY_AUTH, "--finalize"],
    ["--plan", "--apply"],
    ["--stage", "--apply"],
])
def test_upgrade_actions_are_mutually_exclusive(tmp_path: Path, combo):
    # Every mixed-action invocation refuses before any mutation -- in
    # particular `--plan --adopt-collisions` (a "read-only" combo) must not adopt.
    target = tmp_path.resolve()
    collide = _PKG_DSTS[1]
    _minimal_module_lock(target, modules=[_MODULE])
    base = ["--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert upgrade.cmd_upgrade(base + combo) == 2
    assert not any(r["dst"] == collide for r in s.read_lockfile(target)["files"])


@requires_intent_package
def test_adopt_collisions_requires_explicit_authorization(tmp_path: Path):
    with pytest.raises(SystemExit):
        upgrade.cmd_upgrade(["--target", str(tmp_path), "--adopt-collisions"])


@requires_intent_package
@pytest.mark.parametrize("dst,expected", [
    (_PKG_DSTS[1], "new-module-lockconflict"),
    ("CHANGELOG.md", "new-core-lockconflict"),
])
def test_lockconflict_destination_is_distinct_and_not_adoptable(
    tmp_path: Path, dst: str, expected: str
):
    # A new-upstream spec whose dst is already tracked under ANOTHER source
    # is a provenance conflict, never an adoptable fork.
    target = tmp_path.resolve()
    _install(target)
    collide = dst
    (target / collide).write_text("# adopter fork\n", encoding="utf-8")
    lock = s.read_lockfile(target)
    if collide == "CHANGELOG.md":
        rec = next(r for r in lock["files"] if r["dst"] == collide)
        rec["src"] = "modules/bogus/elsewhere.py"
    else:
        _make_pre_split(target, keep_on_disk=(collide,))
        lock = s.read_lockfile(target)
        lock["files"].append({"src": "modules/bogus/elsewhere.py", "dst": collide,
                              "verbatim": True,
                              "hash": "sha256:" + s._sha256_hex(b"x")})
    _write_lock(target, lock)

    lock = s.read_lockfile(target)
    plans = {p.dst: p for p in s._compute_upgrade(
        target, CAIRN_ROOT, TEMPLATES_ROOT, lock, to_ref=None)[0]}
    assert plans[collide].kind == expected
    assert plans[collide].kind not in s._ADVANCING_KINDS
    # Authorizing it refuses (it is not in the live adoptable set).
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    obs = s._sha256_hex((target / collide).read_bytes())
    assert s.main(base + ["--adopt-collisions", f"{collide}@{obs}@" + "0" * 64]) != 0


@requires_intent_package
def test_adopt_collisions_refuses_to_ref(tmp_path: Path):
    _minimal_module_lock(tmp_path, modules=[_MODULE])
    assert upgrade.cmd_upgrade([
        "--target", str(tmp_path), "--cairn-root", str(CAIRN_ROOT),
        "--adopt-collisions", _DUMMY_AUTH, "--to", "HEAD",
    ]) == 2


requires_shipped_templates = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available",
)


def _prepare_adoption_project(target: Path, *, modules=(), write_profile=True) -> None:
    _minimal_discovery_project(target, modules=modules, tokens={"project_name": "Demo", "test_command": "pytest"})
    if write_profile:
        _put(target, "profile.yml", b"project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n")


@requires_shipped_templates
class TestAdoptModule:
    """`upgrade --adopt-module <name>` (#49): record an already-on-disk opt-in
    module into the lockfile so it 3-way-merges on later upgrades."""

    NAME = "architecture-review"  # team-gated, opt-in; not in solo-greenfield

    def test_adopt_records_on_disk_content_not_template(self, tmp_path: Path) -> None:
        # The LHM scenario: the module's files are already on disk + customized.
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        victim = min(spec.dst for spec in s._MODULE_MAPPINGS[self.NAME])
        original = b"ADOPTER-FILLED\n"
        _put(target, victim, original)

        rc = s.main(["upgrade", "--target", str(target),
                     "--cairn-root", str(CAIRN_ROOT), "--adopt-module", self.NAME])
        assert rc == 0
        rec = next(r for r in s.read_lockfile(target)["files"]
                   if r["dst"] == victim)
        assert (target / victim).read_bytes() == original
        on_disk = "sha256:" + s._sha256_hex((target / victim).read_bytes())
        assert rec["hash"] == on_disk             # records the on-disk (filled) content
        # base cache is the RAW upstream template -- distinct from the fill, so a
        # 3-way merge later treats the fill as a local modification, not a fork.
        assert (target / rec["base_cache"]).read_text() != "ADOPTER-FILLED\n"

    def test_adopt_idempotent(self, tmp_path: Path) -> None:
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        for _ in range(2):
            rc = s.main(["upgrade", "--target", str(target),
                         "--cairn-root", str(CAIRN_ROOT),
                         "--adopt-module", self.NAME])
            assert rc == 0  # second run: already-recorded no-op
        assert s.read_lockfile(target)["modules"].count(self.NAME) == 1

    def test_adopt_unknown_module_fails_closed(self, tmp_path: Path) -> None:
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", "no-such-module"])
        assert rc == 1

    # -- D1: required-token resolution (profile seed + lockfile authority,
    # the strict placeholder predicate, the secret-token guard) --------------

    #: `python-security` (not `architecture-review`): the one module with a
    #: declared required token (`_MODULE_REQUIRED_TOKENS`), so it is the
    #: right fixture for D1's token-resolution + refusal edge cases.
    TOKEN_NAME = "python-security"

    def test_adopt_required_token_absent_entirely_refuses_closed(
        self, tmp_path: Path,
    ) -> None:
        """No dev/.cairn/profile.yml AND no lockfile value: the required
        token resolves from nowhere -- refuse before any write or lockfile
        mutation (edge cases: no profile.yml; token absent)."""
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        before = s.read_lockfile(target)
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.TOKEN_NAME])
        assert rc == 2
        assert not (target / "scripts" / "security_audit.py").exists()
        assert not (target / "dev" / "modules" / "python-security.md").exists()
        assert s.read_lockfile(target) == before  # lockfile byte-for-byte unchanged

    @pytest.mark.parametrize(
        "value", ["", " ", "\t", "{{python_package}}", "<my package>"])
    def test_adopt_required_token_blank_refuses_closed(
        self, tmp_path: Path, value: str,
    ) -> None:
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        lock = s.read_lockfile(target)
        lock["tokens"]["python_package"] = value
        lock_path = target / "dev/.cairn/cairn-lock.yml"
        lock_path.write_text(s._emit_lock_yaml(lock), encoding="utf-8")
        before = lock_path.read_bytes()
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.TOKEN_NAME])
        assert rc == 2
        assert not (target / "dev/tools/security_audit.py").exists()
        assert lock_path.read_bytes() == before

    def test_adopt_refusal_names_a_remedy_that_works(
        self, tmp_path: Path, capsys
    ) -> None:
        """The refusal must point at something that fills the token.  Adopting
        needs a lockfile, and --init-lock answers "already exists" once there
        is one, so naming it sends the adopter nowhere.  Following the
        message's own advice -- the install profile, with the value added, at
        the committed install-config path -- must make the retry succeed."""
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        capsys.readouterr()
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.TOKEN_NAME])
        assert rc == 2
        err = capsys.readouterr().err
        assert "init-lock" not in err
        assert "dev/.cairn/profile.yml" in err and "python_package" in err
        config = target / "dev" / ".cairn" / "profile.yml"
        config.write_text((target / "profile.yml").read_text(encoding="utf-8")
                          + "python_package: mypkg\n", encoding="utf-8")
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.TOKEN_NAME])
        assert rc == 0
        assert self.TOKEN_NAME in s.read_lockfile(target)["modules"]

    def test_adopt_refusal_says_what_a_complete_profile_is(
        self, tmp_path: Path, capsys
    ) -> None:
        """dev/.cairn/profile.yml seeds a token only when it is a complete
        profile -- a preset, or every axis.  An install from a literal
        `modules:` list has neither, so copying that profile there, as told,
        is refused again, by a warning that points at --init-lock, which a
        tree with a lockfile answers "already exists".  The refusal has to
        say what complete means, and following it must succeed."""
        target = tmp_path.resolve()
        cfg = target / "profile.yml"
        cfg.write_text("project_name: Demo\ntest_command: pytest\n"
                       "modules:\n  - claim-check\n", encoding="utf-8")
        _prepare_adoption_project(target, modules=["claim-check"], write_profile=False)
        capsys.readouterr()
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.TOKEN_NAME])
        assert rc == 2
        err = capsys.readouterr().err
        assert "preset:" in err
        assert "age, size, complexity, language, human_team, agent_team" in err
        config = target / "dev" / ".cairn" / "profile.yml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(
            cfg.read_text(encoding="utf-8")
            + "age: greenfield\nsize: small\ncomplexity: simple\n"
            "language: single\nhuman_team: solo\nagent_team: single\n"
            "python_package: mypkg\n", encoding="utf-8")
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.TOKEN_NAME])
        assert rc == 0
        assert self.TOKEN_NAME in s.read_lockfile(target)["modules"]

    def test_adopt_required_token_seeded_from_profile(
        self, tmp_path: Path,
    ) -> None:
        """D1: a required token absent from the lockfile resolves from the
        committed `dev/.cairn/profile.yml` and is PERSISTED into the
        lockfile by the adopt itself -- the profile is a seed, and after
        adoption the lockfile is the single authority, as before."""
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        assert "python_package" not in s.read_lockfile(target)["tokens"]
        (target / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
        (target / "dev" / ".cairn" / "profile.yml").write_text(
            "project_name: Demo\ntest_command: pytest\n"
            "age: greenfield\nsize: small\ncomplexity: simple\n"
            "language: single\nhuman_team: solo\nagent_team: single\n"
            "python_package: mypkg\n",
            encoding="utf-8",
        )
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.TOKEN_NAME])
        assert rc == 0
        lock = s.read_lockfile(target)
        assert self.TOKEN_NAME in lock["modules"]
        assert lock["tokens"]["python_package"] == "mypkg"
        # a previously-tracked token this profile read doesn't mention
        # survives -- merged into the lockfile map, never assigned over it.
        assert lock["tokens"]["project_name"] == "Demo"

    def test_adopt_required_token_lockfile_wins_over_profile(
        self, tmp_path: Path,
    ) -> None:
        """Token in both sources, disagreeing: the lockfile value wins
        (the lockfile is the single post-adoption authority; the profile is
        only ever a seed for a gap)."""
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        lock = s.read_lockfile(target)
        lock["tokens"]["python_package"] = "from_lockfile"
        (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
            s._emit_lock_yaml(lock), encoding="utf-8")
        (target / "dev" / ".cairn" / "profile.yml").write_text(
            "project_name: Demo\ntest_command: pytest\n"
            "age: greenfield\nsize: small\ncomplexity: simple\n"
            "language: single\nhuman_team: solo\nagent_team: single\n"
            "python_package: from_profile\n",
            encoding="utf-8",
        )
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.TOKEN_NAME])
        assert rc == 0
        assert s.read_lockfile(target)["tokens"]["python_package"] == "from_lockfile"

    def test_adopt_secret_shaped_required_token_refuses_closed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The secret-token guard now runs on `--adopt-module`, before any
        write. No real `KNOWN_TOKENS` name is secret-shaped today, so this
        ARRANGES its own known required token (per the plan's S2) rather
        than deriving an expectation from the live registry -- a test that
        reads its expectation from the thing it checks cannot fail."""
        from install._scaffold import upgrade as UP  # noqa: PLC0415

        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        monkeypatch.setitem(
            UP._MODULE_REQUIRED_TOKENS, self.NAME, ("api_secret_key",))
        lock = s.read_lockfile(target)
        lock["tokens"]["api_secret_key"] = "sk-not-a-real-secret"
        (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
            s._emit_lock_yaml(lock), encoding="utf-8")
        before = s.read_lockfile(target)

        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.NAME])
        assert rc == 2
        # no destination written (the no-destination-written assertion the
        # plan's S2 table names for this exact mutation's regression)
        assert not (target / "dev" / "architecture_review.md").exists()
        assert not (target / "dev" / "modules" / "architecture-review.md").exists()
        assert s.read_lockfile(target) == before

    # -- D2: advisory on both quiet branches ----------------------------------

    def test_adopt_advisory_fires_when_kept_file_differs(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A kept (already-on-disk) destination that differs from what this
        spec would install gets an advisory -- never blocks, never
        overwrites. `dev/measurement/architecture_review.md` is ALSO a declared
        superseded surface for this same module (`config.py:1144-1145` vs.
        `:1209`), so this also pins the D2/`_superseded_surface_note`
        must-not-both-fire edge case: only the more precise D2 advisory
        fires, not the coarser 'reconcile or retire' note."""
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        dst = target / "dev" / "measurement" / "architecture_review.md"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text("ADOPTER-CUSTOM-CONTENT\n", encoding="utf-8")

        capsys.readouterr()
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.NAME])
        assert rc == 0
        err = capsys.readouterr().err
        assert "dev/measurement/architecture_review.md" in err
        assert "differs from what module" in err
        assert "reconcile or retire" not in err  # D2 covers it; the note must not also fire
        # advisory only: the customized content survives untouched
        assert dst.read_text() == "ADOPTER-CUSTOM-CONTENT\n"

    def test_adopt_advisory_silent_when_kept_file_matches(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        """The paired case: a kept destination byte-identical to what this
        spec would install gets NO advisory -- without this pair, the byte
        comparison could always-fire and still pass the differs-case alone."""
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        assert s.main(["upgrade", "--target", str(target), "--cairn-root",
                       str(CAIRN_ROOT), "--adopt-module", self.NAME]) == 0
        # Strip the module back out of the lockfile; the files stay on disk,
        # UNTOUCHED -- still byte-identical to what adoption would install.
        lock = s.read_lockfile(target)
        dsts = {sp.dst for sp in s._MODULE_MAPPINGS[self.NAME]}
        lock["modules"] = [m for m in lock["modules"] if m != self.NAME]
        lock["files"] = [r for r in lock["files"] if r["dst"] not in dsts]
        (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
            s._emit_lock_yaml(lock), encoding="utf-8")

        capsys.readouterr()
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.NAME])
        assert rc == 0
        err = capsys.readouterr().err
        assert "differs from what module" not in err

    def test_adopt_advisory_and_count_when_destination_already_tracked(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        """The OTHER quiet branch (`continue`, not `else`): a destination
        already tracked under another roster entry is skipped, but now
        advises instead of producing no output whatsoever -- and the
        `recorded N file(s)` line is reconciled to say what happened rather
        than silently under-counting."""
        target = tmp_path.resolve()
        _prepare_adoption_project(target)
        lock = s.read_lockfile(target)
        base_cache = "dev/.cairn/base/dev/modules/architecture-review.md"
        base_bytes = b"previous upstream\n"
        cache_path = target / base_cache
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(base_bytes)
        lock["files"].append({
            "src": "modules/other/placeholder.md",
            "dst": "dev/modules/architecture-review.md",
            "verbatim": False,
            "hash": "sha256:" + s._sha256_hex(b"pre-existing\n"),
            "base_hash": "sha256:" + s._sha256_hex(base_bytes),
            "base_cache": base_cache,
        })
        (target / "dev" / "modules").mkdir(parents=True, exist_ok=True)
        (target / "dev" / "modules" / "architecture-review.md").write_text(
            "pre-existing\n", encoding="utf-8")
        (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
            s._emit_lock_yaml(lock), encoding="utf-8")

        capsys.readouterr()
        rc = s.main(["upgrade", "--target", str(target), "--cairn-root",
                     str(CAIRN_ROOT), "--adopt-module", self.NAME])
        assert rc == 0
        out = capsys.readouterr()
        assert "dev/modules/architecture-review.md" in out.err
        assert "already tracked under another roster entry" in out.err
        assert "recorded 2 file(s)" in out.out
        assert "1 already tracked under another roster entry" in out.out
        lock2 = s.read_lockfile(target)
        assert "dev/measurement/architecture_review.md" in {r["dst"] for r in lock2["files"]}
        assert "dev/tools/code_map.py" in {r["dst"] for r in lock2["files"]}
        assert (target / "dev/tools/code_map.py").read_bytes() == (
            CAIRN_ROOT / "templates/modules/team-gated/code_map.py").read_bytes()
        # the pre-existing record for the skipped destination is untouched
        pre = next(r for r in lock2["files"]
                   if r["dst"] == "dev/modules/architecture-review.md")
        assert pre["src"] == "modules/other/placeholder.md"


_GATING_SOURCES = ("core/AGENTS.md", "optional/CONTRIBUTING.md")
_DIRECTORY_SOURCES = (
    "core/AGENTS.md", "core/VENDOR.md", "core/NOTICE.md",
    "core/dev/modules/README.md", "skills/_data/vendor_targets.yml",
)


@pytest.fixture
def install_selected_templates(tmp_path_factory: pytest.TempPathFactory):
    def install(target: Path, names, preset: str = "solo-greenfield") -> Path:
        source = tmp_path_factory.mktemp("scaffold-subset")
        templates = source / "templates"
        for name in names:
            _put(templates, name, (TEMPLATES_ROOT / name).read_bytes())
        with_inventory = "core/dev/modules/README.md" in names
        if with_inventory:
            # The public stage route reads its renderer from the selected publisher.
            for name in ("config.py", "install.py"):
                path = f"install/_scaffold/{name}"
                _put(source, path, (CAIRN_ROOT / path).read_bytes())

        profile = s.load_config(CAIRN_ROOT / "install/profiles" / f"{preset}.yml")
        modules, summary = expand_preset(profile)
        axes = summary["axes"]
        tokens = {"project_name": "Demo", "test_command": "pytest"}
        optional = s.select_optional_templates(axes)
        s.create_dev_tree(target)
        s.install_core(templates, target, tokens, axes=axes, preset=preset)
        s.install_skills(templates, target, tokens, preset=preset)
        s.install_optional(templates, target, tokens, optional)
        if with_inventory:
            s.install_onboarding(templates, target, None, modules=modules)
        assert s.write_install_lockfile(
            target, source, templates, tokens=tokens, modules=modules, optional=optional,
            profile={"preset": preset, "axes": axes},
        ) is not None
        return source

    return install


@requires_shipped_templates
class TestTemplateGatingSafety:
    def _template(self) -> str:
        return (TEMPLATES_ROOT / "core" / "AGENTS.md").read_text(
            encoding="utf-8")

    def test_optional_contributor_file_is_selected_by_human_team(self) -> None:
        """The human-team axis selects the optional file, not core rules."""
        from install._scaffold.config import select_optional_templates  # noqa: PLC0415,E501
        text = self._template()
        assert "cairn:if human_team" not in text
        assert select_optional_templates({"human_team": "solo"}) == []
        expected = [("optional/CONTRIBUTING.md", "CONTRIBUTING.md")]
        assert select_optional_templates({"human_team": "small-multi"}) == expected
        assert select_optional_templates({"human_team": "large-multi"}) == expected

    def test_solo_keeps_all_brightlines_without_contributor_file(
        self, tmp_path: Path, install_selected_templates,
    ) -> None:
        install_selected_templates(tmp_path, _GATING_SOURCES, "solo-greenfield")
        agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
        assert not (tmp_path / "CONTRIBUTING.md").exists()
        assert "cairn:if" not in agents and "cairn:endif" not in agents
        assert verify_integrity.verify(tmp_path) == 0

    def test_multi_keeps_brightlines_and_installs_contributor_file(
        self, tmp_path: Path, install_selected_templates,
    ) -> None:
        install_selected_templates(tmp_path, _GATING_SOURCES, "collaborative-team")
        agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
        contributing = (tmp_path / "CONTRIBUTING.md").read_text(encoding="utf-8")
        assert "# Contributing to Demo" in contributing
        assert "{{project_name}}" not in contributing
        assert "cairn:if" not in agents and "cairn:endif" not in agents
        assert verify_integrity.verify(tmp_path) == 0


def _diverge_agents_base(target: Path) -> None:
    """Model an *old install + adopter customization*: the cached base
    AND the adopter's file both carry the old header (so it matches the
    old base), while the current upstream template carries the new
    header -> a real upstream change folds into ours, and ours' added
    line is preserved, with no conflict."""
    base = target / "dev" / ".cairn" / "base" / "AGENTS.md"
    base.write_text(
        base.read_text(encoding="utf-8").replace("# AGENTS.md", "# OLD", 1),
        encoding="utf-8", newline="\n")
    a = target / "AGENTS.md"
    a.write_text(
        a.read_text(encoding="utf-8").replace("# AGENTS.md", "# OLD", 1)
        + "\n<!-- keep me -->\n", encoding="utf-8", newline="\n")
    lock = s.read_lockfile(target)
    rec = next(r for r in lock["files"] if r["dst"] == "AGENTS.md")
    rec["base_hash"] = "sha256:" + s._sha256_hex(base.read_bytes())
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")


@requires_shipped_templates
class TestTrackedDirectoryCollisions:
    def test_plan_prefers_custom_wrapper_file_to_known_name_directory(
        self, install_selected_templates, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        (tmp_path / "VENDOR.md").rename(tmp_path / "CUSTOM.md")
        (tmp_path / "CUSTOM.md").write_text(
            "# Custom wrapper\n@AGENTS.md\n", encoding="utf-8",
        )
        (tmp_path / "CLAUDE.md").mkdir()

        assert s.main(["upgrade", "--target", str(tmp_path), "--plan",
                       "--cairn-root", str(source)]) == 0
        out = capsys.readouterr().out
        assert "CUSTOM.md" in out, out
        assert "CLAUDE.md  directory-blocked" not in out, out

    def test_finalize_prefers_custom_wrapper_file_to_known_name_directory(
        self, install_selected_templates, tmp_path: Path,
    ) -> None:
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        (tmp_path / "VENDOR.md").rename(tmp_path / "CUSTOM.md")
        custom = tmp_path / "CUSTOM.md"
        custom.write_text("# Custom wrapper\n@AGENTS.md\n", encoding="utf-8")
        (tmp_path / "CLAUDE.md").mkdir()

        assert s.main(["upgrade", "--finalize", "VENDOR.md", "--target",
                       str(tmp_path), "--cairn-root", str(source)]) == 0
        wrapper = next(r for r in s.read_lockfile(tmp_path)["files"]
                       if r["src"] == "core/VENDOR.md")
        assert wrapper["dst"] == "CUSTOM.md"
        assert wrapper["hash"] == "sha256:" + s._sha256_hex(custom.read_bytes())

    @pytest.mark.parametrize("review_only", [False, True])
    def test_stage_catches_directory_that_appears_after_classification(
        self, install_selected_templates, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
        review_only: bool,
    ) -> None:
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        _diverge_agents_base(tmp_path)
        if review_only:
            (tmp_path / "dev/.cairn/base/AGENTS.md").unlink()
        dst = tmp_path / "AGENTS.md"
        assert s.main(["upgrade", "--target", str(tmp_path), "--plan",
                       "--cairn-root", str(source)]) == 0

        real_compute = s._compute_upgrade
        changed = False

        def classify_then_replace_with_directory(*args, **kwargs):
            nonlocal changed
            plans, structural = real_compute(*args, **kwargs)
            planned = next(fp for fp in plans if fp.dst == "AGENTS.md")
            assert planned.kind == ("review-only" if review_only else
                                    "clean-locally-modified")
            dst.unlink()
            dst.mkdir()
            (dst / "nested.txt").write_bytes(b"preserve")
            changed = True
            return plans, structural

        upgrade_module = sys.modules[s._compute_upgrade.__module__]
        monkeypatch.setattr(upgrade_module, "_compute_upgrade",
                            classify_then_replace_with_directory)
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(source)]) == 0
        assert changed
        meta = json.loads((tmp_path / "dev/.cairn-upgrade" / s._STAGE_META).read_text())
        assert "AGENTS.md" in meta["directory_blocked"]
        assert "AGENTS.md" not in meta["staged_files"]
        assert "AGENTS.md" not in meta["review_only"]
        assert not (tmp_path / "dev/.cairn-upgrade/review-only/AGENTS.md.ours").exists()
        assert (dst / "nested.txt").read_bytes() == b"preserve"

    @pytest.mark.parametrize("observation", ["complete", "missing", "empty", "omitted"])
    def test_noop_tracked_file_becoming_directory_blocks_apply(
        self, install_selected_templates, tmp_path: Path, capsys: pytest.CaptureFixture[str], observation: str,
    ) -> None:
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        _diverge_agents_base(tmp_path)
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(source)]) == 0
        stage = tmp_path / "dev/.cairn-upgrade"
        meta = json.loads((stage / s._STAGE_META).read_text())
        lock = s.read_lockfile(tmp_path)
        rec = next(r for r in lock["files"]
                   if r["src"] != "core/VENDOR.md"
                   and r["dst"] in meta["directory_observed"]
                   and r["dst"] not in meta["staged_files"]
                   and (tmp_path / r["dst"]).is_file())
        if observation == "missing":
            del meta["directory_observed"]
        elif observation == "empty":
            meta["directory_observed"] = []
        elif observation == "omitted":
            meta["directory_observed"].remove(rec["dst"])
        (stage / s._STAGE_META).write_text(json.dumps(meta))
        dst = tmp_path / rec["dst"]
        dst.unlink()
        dst.mkdir()
        content = dst / "adopter-data"
        content.write_bytes(b"preserve")
        before = content.stat()
        lock_path = tmp_path / "dev/.cairn/cairn-lock.yml"
        lock_before = lock_path.read_bytes()
        cache_path = tmp_path / "dev/.cairn/base/AGENTS.md"
        cache_before = cache_path.read_bytes()
        rc = s.main(["upgrade", "--target", str(tmp_path), "--apply",
                     "--force", "--ack-review-only",
                     "--cairn-root", str(source)])
        err = capsys.readouterr().err
        assert rc == 1
        expected = {"complete": "became directories",
                    "missing": "lacks directory observations",
                    "empty": "incomplete directory observations",
                    "omitted": "incomplete directory observations"}
        assert expected[observation] in err
        assert content.read_bytes() == b"preserve"
        assert content.stat().st_mode == before.st_mode
        assert content.stat().st_mtime_ns == before.st_mtime_ns
        assert lock_path.read_bytes() == lock_before
        assert cache_path.read_bytes() == cache_before
        assert stage.exists()

    @pytest.mark.parametrize("wrapper_name", ["VENDOR.md", "CUSTOM.md"])
    def test_wrapper_observation_cannot_be_omitted(
        self, install_selected_templates, tmp_path: Path, capsys: pytest.CaptureFixture[str],
        wrapper_name: str,
    ) -> None:
        """Apply requires the canonical or custom recorded wrapper destination."""
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        if wrapper_name != "VENDOR.md":
            (tmp_path / "VENDOR.md").rename(tmp_path / wrapper_name)
            if wrapper_name == "CUSTOM.md":
                (tmp_path / wrapper_name).write_text(
                    "# Custom vendor wrapper\n@AGENTS.md\n", encoding="utf-8")
            lock_before = s.read_lockfile(tmp_path)
            other_records_before = [r for r in lock_before["files"]
                                    if r["src"] != "core/VENDOR.md"]
            stage = tmp_path / "dev/.cairn-upgrade"
            capsys.readouterr()
            rc = s.main(["upgrade", "--target", str(tmp_path), "--stage",
                         "--cairn-root", str(source)])
            err = capsys.readouterr().err
            assert rc == 1
            assert "Review the full contents" in err
            assert "--finalize VENDOR.md" in err
            assert not stage.exists()

            assert s.main(["upgrade", "--target", str(tmp_path), "--finalize",
                           "VENDOR.md", "--cairn-root", str(source)]) == 0
            lock_after = s.read_lockfile(tmp_path)
            wrapper = next(r for r in lock_after["files"]
                           if r["src"] == "core/VENDOR.md")
            assert wrapper["dst"] == wrapper_name
            assert wrapper["hash"] == "sha256:" + s._sha256_hex(
                (tmp_path / wrapper_name).read_bytes())
            assert [r for r in lock_after["files"]
                    if r["src"] != "core/VENDOR.md"] == other_records_before
        _diverge_agents_base(tmp_path)
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(source)]) == 0
        stage = tmp_path / "dev/.cairn-upgrade"
        meta = json.loads((stage / s._STAGE_META).read_text())
        assert wrapper_name in meta["directory_observed"]
        meta["directory_observed"].remove(wrapper_name)
        (stage / s._STAGE_META).write_text(json.dumps(meta))

        dst = tmp_path / wrapper_name
        dst.unlink()
        dst.mkdir()
        content = dst / "adopter-data"
        content.write_bytes(b"preserve wrapper data")
        before = content.stat()
        lock_path = tmp_path / "dev/.cairn/cairn-lock.yml"
        lock_before = lock_path.read_bytes()
        cache_path = tmp_path / "dev/.cairn/base/VENDOR.md"
        cache_before = cache_path.read_bytes()

        rc = s.main(["upgrade", "--target", str(tmp_path), "--apply",
                     "--force", "--ack-review-only",
                     "--cairn-root", str(source)])
        err = capsys.readouterr().err
        assert rc == 1
        assert "incomplete directory observations" in err
        assert content.read_bytes() == b"preserve wrapper data"
        assert content.stat().st_mode == before.st_mode
        assert content.stat().st_mtime_ns == before.st_mtime_ns
        assert lock_path.read_bytes() == lock_before
        assert cache_path.read_bytes() == cache_before
        assert stage.exists()

    @pytest.mark.parametrize("malformation", [
        "missing-src", "missing-dst", "files-not-list",
    ])
    def test_lock_record_without_src_refuses_apply_cleanly(
        self, install_selected_templates, tmp_path: Path, capsys: pytest.CaptureFixture[str], malformation: str,
    ) -> None:
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(source)]) == 0
        lock_path = tmp_path / "dev/.cairn/cairn-lock.yml"
        lock = s.read_lockfile(tmp_path)
        if malformation == "missing-src":
            lock["files"][0].pop("src")
            diagnostic = "'src' is missing or not text"
        elif malformation == "missing-dst":
            lock["files"][0].pop("dst")
            diagnostic = "'dst' is missing or not text"
        else:
            lock["files"] = {"invalid": "record"}
            diagnostic = "'files' is not a list of records"
        lock_path.write_text(s._emit_lock_yaml(lock), encoding="utf-8")
        malformed_lock = lock_path.read_bytes()
        cache_path = tmp_path / "dev/.cairn/base/AGENTS.md"
        cache_before = cache_path.read_bytes()

        rc = s.main(["upgrade", "--target", str(tmp_path), "--apply",
                     "--force", "--ack-review-only",
                     "--cairn-root", str(source)])
        err = capsys.readouterr().err
        assert rc == 2
        assert diagnostic in err
        assert "Traceback" not in err
        assert lock_path.read_bytes() == malformed_lock
        assert cache_path.read_bytes() == cache_before

    @pytest.mark.parametrize(
        "missing_ancestor", [False, True], ids=["valid-base", "missing-base"])
    def test_upgrade_refuses_invalid_tracked_utf8_before_stage_writes(
        self, install_selected_templates, tmp_path: Path, capsys: pytest.CaptureFixture[str],
        missing_ancestor: bool,
    ) -> None:
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        agents = tmp_path / "AGENTS.md"
        agents.write_bytes(b"# invalid tracked text\n\xff")
        bad_agents = agents.read_bytes()
        lock_path = tmp_path / "dev/.cairn/cairn-lock.yml"
        lock_before = lock_path.read_bytes()
        cache = tmp_path / "dev/.cairn/base/AGENTS.md"
        if missing_ancestor:
            cache.unlink()
        cache_before = cache.read_bytes() if cache.exists() else None

        rc = s.main(["upgrade", "--target", str(tmp_path), "--stage",
                     "--cairn-root", str(source)])
        err = capsys.readouterr().err
        assert rc == 2
        assert "AGENTS.md" in err and "not valid UTF-8" in err
        assert "Traceback" not in err
        assert agents.read_bytes() == bad_agents
        assert lock_path.read_bytes() == lock_before
        assert (cache.read_bytes() if cache.exists() else None) == cache_before
        assert not (tmp_path / "dev/.cairn-upgrade").exists()


    def test_plan_stage_and_recovery_preserve_mergeable_directory(
        self, install_selected_templates, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        _diverge_agents_base(tmp_path)
        dst = tmp_path / "AGENTS.md"
        original_file = dst.read_bytes()
        assert s.main(["upgrade", "--target", str(tmp_path), "--plan",
                       "--cairn-root", str(source)]) == 0
        dst.unlink()
        dst.mkdir()
        nested = dst / "adopter" / "notes.txt"
        nested.parent.mkdir()
        nested.write_bytes(b"keep these bytes\x00\n")
        nested.chmod(0o640)
        before_stat = nested.stat()
        expected_lock = (tmp_path / "dev/.cairn/cairn-lock.yml").read_bytes()
        expected_cache = (tmp_path / "dev/.cairn/base/AGENTS.md").read_bytes()

        assert s.main(["upgrade", "--target", str(tmp_path), "--plan",
                       "--cairn-root", str(source)]) == 0
        assert "BLOCKED" in capsys.readouterr().out

        rc = s.main(["upgrade", "--target", str(tmp_path), "--stage",
                     "--cairn-root", str(source)])
        out = capsys.readouterr().out
        assert rc == 0
        assert "BLOCKED" in out
        assert "clean (untouched)" in out
        stage = tmp_path / "dev/.cairn-upgrade"
        meta = json.loads((stage / s._STAGE_META).read_text())
        assert "AGENTS.md" in meta["directory_blocked"]
        assert "AGENTS.md" not in meta["staged_files"]
        assert nested.read_bytes() == b"keep these bytes\x00\n"
        assert nested.stat().st_mode == before_stat.st_mode
        assert nested.stat().st_mtime_ns == before_stat.st_mtime_ns
        assert (tmp_path / "dev/.cairn/cairn-lock.yml").read_bytes() == expected_lock
        assert (tmp_path / "dev/.cairn/base/AGENTS.md").read_bytes() == expected_cache

        # Repairing the live path cannot unlock a stage that recorded a block.
        saved_dir = tmp_path / "AGENTS.md.saved"
        saved_nested = saved_dir / nested.relative_to(dst)
        dst.rename(saved_dir)
        dst.write_bytes(original_file)
        rc = s.main(["upgrade", "--target", str(tmp_path), "--apply",
                     "--ack-review-only", "--force",
                     "--cairn-root", str(source)])
        err = capsys.readouterr().err
        assert rc == 1 and "directories" in err and "upgrade --stage" in err
        assert "restore the tracked path as a regular file" in err
        assert "choose its absence" not in err
        assert dst.read_bytes() == original_file
        assert saved_nested.read_bytes() == b"keep these bytes\x00\n"
        assert saved_nested.stat().st_mode == before_stat.st_mode
        assert saved_nested.stat().st_mtime_ns == before_stat.st_mtime_ns
        assert (tmp_path / "dev/.cairn/cairn-lock.yml").read_bytes() == expected_lock
        assert stage.exists()

        # Restore the tracked file and create a fresh stage; normal apply works.
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(source)]) == 0
        assert s.main(["upgrade", "--target", str(tmp_path), "--apply",
                       "--cairn-root", str(source)]) == 0

    def test_verbatim_directory_and_directory_after_stage_block_apply(
        self, install_selected_templates, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        source = install_selected_templates(tmp_path, _DIRECTORY_SOURCES)
        lock = s.read_lockfile(tmp_path)
        rec = next(r for r in lock["files"]
                   if r.get("verbatim") and (tmp_path / r["dst"]).is_file())
        dst = tmp_path / rec["dst"]
        dst.unlink()
        dst.mkdir(parents=True)
        content = dst / "nested.txt"
        content.write_text("adopter data")
        assert s.main(["upgrade", "--target", str(tmp_path), "--plan",
                       "--cairn-root", str(source)]) == 0
        assert "BLOCKED" in capsys.readouterr().out
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(source)]) == 0
        meta = json.loads((tmp_path / "dev/.cairn-upgrade" / s._STAGE_META).read_text())
        assert rec["dst"] in meta["directory_blocked"]
        assert content.read_text() == "adopter data"

        # A separate staged file becoming a directory is caught before any
        # destination, lockfile or base-cache write.
        second = tmp_path / "second"
        second.mkdir()
        second_source = install_selected_templates(second, _DIRECTORY_SOURCES)
        _diverge_agents_base(second)
        assert s.main(["upgrade", "--target", str(second), "--stage",
                       "--cairn-root", str(second_source)]) == 0
        second_agents = second / "AGENTS.md"
        second_agents.unlink()
        second_agents.mkdir()
        nested = second_agents / "nested.txt"
        nested.write_bytes(b"preserve")
        lock_before = (second / "dev/.cairn/cairn-lock.yml").read_bytes()
        cache_before = (second / "dev/.cairn/base/AGENTS.md").read_bytes()
        rc = s.main(["upgrade", "--target", str(second), "--apply",
                     "--force", "--cairn-root", str(second_source)])
        err = capsys.readouterr().err
        assert rc == 1 and "became directories" in err
        assert nested.read_bytes() == b"preserve"
        assert (second / "dev/.cairn/cairn-lock.yml").read_bytes() == lock_before
        assert (second / "dev/.cairn/base/AGENTS.md").read_bytes() == cache_before
        assert (second / "dev/.cairn-upgrade").exists()
