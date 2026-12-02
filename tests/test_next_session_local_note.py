"""The next-session handoff is a local note, not a shipped file.

Guards:
- dev/tools/verify_stems.py
- templates/modules/default-on/verify_stems.py
- dev/tools/session.py
- templates/skills/_lib/session.py
- templates/modules/default-on/prune_reflections.py
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._compute_upgrade
- install._scaffold.upgrade._print_upgrade_report
- install._scaffold.upgrade._apply_upgrade
- install._scaffold.upgrade._cmd_finalize_lockfile
- install._scaffold.upgrade._classify_retired_records
- install._scaffold.config._RETIRED_INSTALLS
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install.install_manifest
- install._scaffold.lockfile._LIVING_STATE_DSTS
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- install.verify_integrity.verify
- install.verify_integrity._slot_note
- install.verify_integrity._note_file
- .gitignore
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.install._install_one
- install._scaffold.install.install_modules
- install._scaffold.install.write_install_lockfile
- install._scaffold.upgrade._write_stage
- install/verify_integrity.py

Whole-file guard reasons:
dev/tools/verify_stems.py — the test runs this whole script and compares it byte for byte with its shipped twin.
templates/modules/default-on/verify_stems.py — the test runs this whole script and compares it byte for byte with its installed twin.
dev/tools/session.py — the test compares the kernel copies and checks that the whole file names no retired file.
templates/skills/_lib/session.py — the test compares this whole file byte for byte with its kernel twin.
templates/modules/default-on/prune_reflections.py — the test loads and runs this whole script on a reflections folder.
.gitignore — the test asks git whether the note path is ignored in this repository; any rule can change that answer.
install/verify_integrity.py — the test asserts the integrity check's exit code and its unreadable count for whole trees, which every check in the file decides.

Cairn no longer installs ``dev/NEXT_SESSION.md``; the owner writes a local,
git-ignored note at ``dev/reflections/next-session.md`` instead. These nodes
pin the properties of that change, one per property, through the public entry
points (the scripts, the installer, ``upgrade``). A node that checks prose
lists its sources from the tree, so a new copy cannot be missed.
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from install import scaffold as s  # noqa: E402
from install.verify_integrity import verify  # noqa: E402

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
HANDOFF = "dev/NEXT_SESSION.md"
PLANNING = "dev/PLANNING.md"

# Both copies of the script: Cairn's own and the one adopters receive.
VERIFY_STEMS_TWINS = (
    ROOT / "dev" / "tools" / "verify_stems.py",
    ROOT / "templates" / "modules" / "default-on" / "verify_stems.py",
)


NOTE = "dev/reflections/next-session.md"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-C", str(repo), *args],
        capture_output=True, text=True, check=False,
    )


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_verify_stems(
    script: Path, repo: Path, *args: str,
) -> subprocess.CompletedProcess[str]:
    done = subprocess.run(
        [sys.executable, "-I", str(script), "--root", str(repo), *args],
        capture_output=True, text=True, check=False,
    )
    # The script names a file in the host's own spelling (`dev\PLANNING.md` on
    # Windows); the checks below spell it with `/`.
    done.stdout = done.stdout.replace(os.sep, "/")
    done.stderr = done.stderr.replace(os.sep, "/")
    return done


def _planning_only_repo(root: Path) -> Path:
    """A repository with a board file and no handoff file."""
    (root / "dev" / "proposals").mkdir(parents=True)
    (root / "dev" / "plans").mkdir(parents=True)
    (root / PLANNING).write_text("# Board\n", encoding="utf-8")
    return root


def test_the_two_verify_stems_copies_are_byte_identical() -> None:
    first, second = (path.read_bytes() for path in VERIFY_STEMS_TWINS)
    assert first == second


@pytest.mark.parametrize("script", VERIFY_STEMS_TWINS, ids=lambda p: p.parent.name)
def test_verify_stems_skips_an_absent_default_file_and_says_so(
    script: Path, tmp_path: Path,
) -> None:
    repo = _planning_only_repo(tmp_path)
    result = _run_verify_stems(script, repo)
    assert result.returncode == 0, result.stderr
    assert f"verify_stems: skipped {HANDOFF} (absent)" in result.stdout
    ok_line = next(
        line for line in result.stdout.splitlines()
        if line.startswith("verify_stems: OK")
    )
    assert PLANNING in ok_line
    assert HANDOFF not in ok_line


@pytest.mark.parametrize("script", VERIFY_STEMS_TWINS, ids=lambda p: p.parent.name)
def test_verify_stems_flags_a_stem_in_a_present_handoff_file(
    script: Path, tmp_path: Path,
) -> None:
    repo = _planning_only_repo(tmp_path)
    (repo / HANDOFF).write_text(
        "See `2026-01-01-nobody-nothing`.\n", encoding="utf-8",
    )
    result = _run_verify_stems(script, repo)
    assert result.returncode == 1
    assert "2026-01-01-nobody-nothing" in result.stderr
    assert "skipped" not in result.stdout
    installed_root = tmp_path / "installed"
    installed_root.mkdir()
    cfg = installed_root / "profile.yml"
    cfg.write_text(
        "project_name: StemTest\ntest_command: pytest\nmodules:\n"
        "  - claim-check\n", encoding="utf-8",
    )
    assert s.main(
        ["--config", str(cfg), "--target", str(installed_root),
         "--cairn-root", str(ROOT), "--allow-dev"]
    ) == 0
    installed = _run_verify_stems(
        installed_root / "dev" / "tools" / "verify_stems.py", repo,
    )
    assert installed.returncode == 1
    assert "2026-01-01-nobody-nothing" in installed.stderr


@pytest.mark.parametrize("script", VERIFY_STEMS_TWINS, ids=lambda p: p.parent.name)
@pytest.mark.parametrize(
    "scan",
    ([HANDOFF], [PLANNING, HANDOFF]),
    ids=("handoff-alone", "both-default-files-named"),
)
def test_verify_stems_refuses_an_explicit_scan_of_a_missing_file(
    script: Path, scan: list[str], tmp_path: Path,
) -> None:
    repo = _planning_only_repo(tmp_path)
    result = _run_verify_stems(script, repo, "--scan", *scan)
    assert result.returncode == 1
    assert f"{HANDOFF}: file not found" in result.stderr
    assert "skipped" not in result.stdout


@pytest.mark.parametrize("script", VERIFY_STEMS_TWINS, ids=lambda p: p.parent.name)
@pytest.mark.parametrize("kind", ("folder", "dangling-link"))
def test_verify_stems_refuses_a_folder_or_dangling_link_at_the_default_path(
    script: Path, kind: str, tmp_path: Path,
) -> None:
    repo = _planning_only_repo(tmp_path)
    if kind == "folder":
        (repo / HANDOFF).mkdir()
    else:
        make_symlink(repo / HANDOFF, tmp_path / "nowhere.md")
    result = _run_verify_stems(script, repo)
    assert result.returncode == 1
    assert f"{HANDOFF}: file not found" in result.stderr
    assert "skipped" not in result.stdout


@pytest.mark.parametrize("script", VERIFY_STEMS_TWINS, ids=lambda p: p.parent.name)
def test_verify_stems_still_refuses_an_absent_planning_file(
    script: Path, tmp_path: Path,
) -> None:
    repo = _planning_only_repo(tmp_path)
    # Control: with the board file present, the absent handoff file is skipped.
    assert _run_verify_stems(script, repo).returncode == 0
    (repo / PLANNING).unlink()
    result = _run_verify_stems(script, repo)
    assert result.returncode == 1
    assert f"{PLANNING}: file not found" in result.stderr


# --- the note's rules -------------------------------------------------------


def test_the_note_path_is_ignored_and_both_prunes_spare_it(
    tmp_path: Path,
) -> None:
    ignored = _git(ROOT, "check-ignore", "-q", NOTE)
    assert ignored.returncode == 0
    # Control: the folder's guide is tracked, so it is not ignored.
    assert _git(ROOT, "check-ignore", "-q",
                "dev/reflections/README.md").returncode == 1

    folder = tmp_path / "dev" / "reflections"
    folder.mkdir(parents=True)
    old_dated = "2020-01-01-000000-agent-role.md"
    kept_dated = "2099-01-01-000000-agent-role.md"
    for name in (old_dated, kept_dated, "README.md", "next-session.md"):
        (folder / name).write_text("x\n", encoding="utf-8")

    standalone = _load(
        "_nsl_prune_reflections",
        ROOT / "templates" / "modules" / "default-on" / "prune_reflections.py",
    )
    listed = {p.name for p in standalone.prune_reflections(
        folder, keep=1, dry_run=True)}
    assert listed == {old_dated}

    kernel = _load("_nsl_session_kernel", ROOT / "dev" / "tools" / "session.py")
    pruned = {p.name for p in kernel._prune_reflections(
        tmp_path, 14, dry_run=True)}
    assert pruned == {old_dated}


def test_the_session_kernel_copies_are_identical_and_name_no_retired_file() -> None:
    kernel = (ROOT / "dev" / "tools" / "session.py").read_bytes()
    assert kernel == (ROOT / "templates" / "skills" / "_lib" / "session.py").read_bytes()
    assert b"NEXT_SESSION" not in kernel


# --- the read side ----------------------------------------------------------


# --- stop shipping the handoff file ----------------------------------------

def _install(target: Path, preset: str = "solo-greenfield") -> None:
    target.mkdir(parents=True)
    profile = target / "profile.yml"
    profile.write_text(
        "project_name: HandoffRetirementTest\n"
        "test_command: pytest\n"
        "python_package: handoff_test\n"
        f"preset: {preset}\n",
        encoding="utf-8",
    )
    assert s.main([
        "--config", str(profile), "--target", str(target),
        "--cairn-root", str(ROOT), "--allow-dev",
    ]) == 0


@pytest.mark.parametrize(
    "preset", ("solo-greenfield", "collaborative-team", "high-rigor-legacy")
)
def test_a_fresh_install_writes_no_handoff_file_record_or_row(
    tmp_path: Path, preset: str,
) -> None:
    rows = s.install_manifest(modules=None)
    assert HANDOFF not in {dst for _src, dst, _verbatim in rows}
    assert not any(src.endswith("NEXT_SESSION.md") for src, _d, _v in rows)
    # An older project's record must stay living state, or its upgraded tree
    # fails the integrity check as a tamper.
    assert HANDOFF in s._LIVING_STATE_DSTS

    target = tmp_path / preset
    _install(target, preset)
    assert not (target / HANDOFF).exists()
    lock = s.read_lockfile(target)
    assert lock is not None
    assert HANDOFF not in {rec["dst"] for rec in lock["files"]}
    assert verify(target) == 0


def _old_project_with_handoff(target: Path) -> tuple[Path, Path, dict]:
    """A project that installed the handoff file before Cairn stopped shipping
    it: a fresh install plus its former living-state record and cached base."""
    _install(target)
    old_file = target / HANDOFF
    old_file.write_text("# Project-owned handoff\nLocal notes stay.\n",
                        encoding="utf-8")
    base = target / "dev/.cairn/base/dev/NEXT_SESSION.md"
    base.parent.mkdir(parents=True, exist_ok=True)
    base.write_text("# Former upstream handoff\n", encoding="utf-8")
    lock = s.read_lockfile(target)
    assert lock is not None
    record = {
        "dst": HANDOFF,
        "src": "core/dev/NEXT_SESSION.md",
        "verbatim": False,
        "living_state": True,
        "hash": "sha256:" + hashlib.sha256(old_file.read_bytes()).hexdigest(),
        "base_cache": "dev/.cairn/base/dev/NEXT_SESSION.md",
        "base_hash": "sha256:" + hashlib.sha256(base.read_bytes()).hexdigest(),
    }
    lock["files"].append(record)
    (target / "dev/.cairn/cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8",
    )
    return old_file, base, record


# Declared exception (internal hook): Fixture injects an old project's lock record through internal writer _emit_lock_yaml; no public route yields a project that installed the handoff befo.
def test_upgrade_plan_reports_the_retired_handoff_once_and_apply_leaves_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    target = tmp_path / "project"
    old_file, base, record = _old_project_with_handoff(target)
    assert verify(target) == 0
    before = (old_file.read_bytes(), base.read_bytes(), record.copy())
    assert s.main(["upgrade", "--target", str(target), "--plan",
                   "--cairn-root", str(ROOT)]) == 0
    report = capsys.readouterr().out
    assert len(re.findall(
        rf"^\s*retired, kept\s+1: {re.escape(HANDOFF)}$", report, re.M,
    )) == 1, report
    assert s.main(["upgrade", "--target", str(target), "--stage",
                   "--cairn-root", str(ROOT)]) == 0
    assert s.main(["upgrade", "--target", str(target), "--apply",
                   "--cairn-root", str(ROOT)]) == 0
    after_lock = s.read_lockfile(target)
    assert after_lock is not None
    after_record = next(
        rec for rec in after_lock["files"] if rec["dst"] == HANDOFF)
    assert (old_file.read_bytes(), base.read_bytes(), after_record) == before
    assert verify(target) == 0


# Files that name the retired path on purpose: the upgrade guide tells an
# existing project what to do with its copy, the two stem checkers still scan
# a copy that exists, and the engine keeps its record as living state.
RETIRED_PATH_EXEMPT = frozenset({
    "bootstrap/UPGRADE.md",
    "scripts/verify_stems.py",
    "templates/modules/default-on/verify_stems.py",
    "bootstrap/_scaffold/lockfile.py",
    "bootstrap/_scaffold/config.py",
})


# --- what an existing project is told ---------------------------------------

def _all_output(capsys: pytest.CaptureFixture[str]) -> str:
    captured = capsys.readouterr()
    return captured.out + captured.err


# Declared exception (internal hook): Same old-project fixture injected through internal writer _emit_lock_yaml; no public route yields the pre-change record.
def test_a_deleted_handoff_leaves_integrity_passing_and_an_emptied_one_lists_no_slot(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    target = tmp_path / "project"
    old_file, _base, _record = _old_project_with_handoff(target)
    capsys.readouterr()

    old_file.unlink()
    assert verify(target) == 0
    deleted = _all_output(capsys)
    assert "unreadable 1" in deleted, deleted
    # Cairn no longer ships the file, so finalize clears the record of a deleted one.
    assert s.main(["upgrade", "--target", str(target), "--finalize",
                   "--cairn-root", str(ROOT)]) == 0
    assert HANDOFF not in {rec["dst"] for rec in s.read_lockfile(target)["files"]}
    capsys.readouterr()
    assert verify(target) == 0
    assert "unreadable 0" in _all_output(capsys)

    kept = tmp_path / "emptied"
    emptied_file, _base, _record = _old_project_with_handoff(kept)
    capsys.readouterr()
    emptied_file.write_text("", encoding="utf-8")
    assert verify(kept) == 0
    assert s.main(["upgrade", "--target", str(kept), "--finalize",
                   "--cairn-root", str(ROOT)]) == 0
    capsys.readouterr()
    assert verify(kept) == 0
    emptied = _all_output(capsys)
    assert "unreadable 0" in emptied, emptied
    assert "NEXT_SESSION" not in emptied, emptied


UPGRADE_GUIDE = ROOT / "install" / "UPGRADE.md"


def _guide_section(heading_prefix: str) -> str:
    text = UPGRADE_GUIDE.read_text(encoding="utf-8")
    start = text.index(heading_prefix)
    end = text.find("\n## ", start + 1)
    return text[start:end if end != -1 else len(text)]


# --- Cairn's own tree -------------------------------------------------------


# --- the action of each rule, not only its condition ------------------------
