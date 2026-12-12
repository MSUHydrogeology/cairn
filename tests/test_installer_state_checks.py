"""Focused checks for the evidence and mutations used by installer commands.

Guards:
- install._scaffold.upgrade._committed_copy_matches
- install._scaffold.upgrade._git_floor_met
- install._scaffold.upgrade._git_in_project
- install._scaffold.upgrade._classify_retired_records
- install._scaffold.upgrade._cmd_remove_retired
- install._scaffold.security._remove_unchanged_file
- install._scaffold.security._assert_safe_write
- templates/skills/_lib/git_read.py
- install._scaffold.cli.main
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config._RETIRED_INSTALLS
- install._scaffold.config._SKILLS_MAPPINGS
- install._scaffold.config.expand_preset
- install._scaffold.install._install_one
- install._scaffold.install.install_core
- install._scaffold.install.install_manifest
- install._scaffold.install.install_skills
- install._scaffold.install.install_onboarding
- install._scaffold.install.write_install_lockfile
- install._scaffold.install.preflight_scientific_starter
- install._scaffold.lockfile._emit_lock_yaml
- install._scaffold.lockfile._sha256_hex
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._KEPT_EXISTING_DSTS
- install._scaffold.lockfile._LIVING_STATE_DSTS
- install._scaffold.security._read_regular_bytes
- install/_scaffold/upgrade.py
- install/_scaffold/layout_migration.py
- install/verify_integrity.py
- install/UPGRADE.md
- templates/core/gitattributes.txt
- templates/core/dev/PLANNING.md
- templates/core/dev/agent_collaboration.md
- templates/core/AGENTS.md
- templates/modules/team-gated/architecture_review_template.md
- templates/modules/team-gated/issue-capture.md
- templates/onboarding/solo-greenfield.md
- templates/skills/_lib/board.py

Whole-file guard reasons:
templates/skills/_lib/git_read.py -- the retired-file evidence checks exercise the guarded Git read, its environment, its output and its time limits.
install/_scaffold/upgrade.py — the focused protected cases exercise the public finalize, stage, apply, lock initialization and architecture recorder through this file.
install/_scaffold/layout_migration.py — the layout move participates in the occupied-destination decision for the board tool.
install/verify_integrity.py — the kept-file and attributes cases check actual integrity verdicts after on-disk edits.
install/UPGRADE.md — the retirement check reads the guide and compares its command with the upgrade report.
templates/core/gitattributes.txt — the lock and verifier use attributes installed from this template.
templates/core/dev/PLANNING.md — the lock-refusal case checks that the planning file was still installed.
templates/core/dev/agent_collaboration.md — the scientific starter case protects the installed guide when its saved base is damaged.
templates/core/AGENTS.md — the staged dirty-tree cases merge an older base and adopter content with the actual upstream template.
templates/modules/team-gated/architecture_review_template.md — the installed rubric and its matching saved bytes form the recorder's write-set fixture.
templates/modules/team-gated/issue-capture.md — the legacy-profile fixture carries the actual installed module page alongside the forge tools.
templates/onboarding/solo-greenfield.md — its task list is the source of the pointer that must be suppressed when the lock write fails.
templates/skills/_lib/board.py — these collision cases depend on the actual shipped content of the board tool at the occupied path.
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

from install._scaffold import security as SEC
from install._scaffold import upgrade as U
from install import scaffold as s
from install import verify_integrity
from install._scaffold import config as C
from install.verify_integrity import verify
from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = ROOT / "templates"


posix_only = pytest.mark.skipif(
    os.name == "nt", reason="the stand-in git programs here are shell scripts")
_LS = shutil.which("ls")
_WC = shutil.which("wc")
_TR = shutil.which("tr")
_ENV = shutil.which("env")
_SLEEP = shutil.which("sleep")
_YES = shutil.which("yes")


def _reset_git_floor(monkeypatch: pytest.MonkeyPatch) -> None:
    """Forget the once-per-process `git --version` answer."""
    monkeypatch.setattr(U, "_GIT_FLOOR_MET", None)


def _stand_in_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *,
                  version: str = "git version 2.54.0 (Apple Git-157)",
                  cat_file: str = "printf '%s' 'payload'",
                  name: str = "standin") -> Path:
    """Put a fake `git` first on PATH; it logs every call and answers by the script.

    Each call writes `<n>.argv` and `<n>.env` under the returned folder."""
    log = tmp_path / name / "log"
    log.mkdir(parents=True)
    bindir = tmp_path / name / "bin"
    bindir.mkdir()
    assert all((_LS, _WC, _TR, _ENV, _SLEEP, _YES)), \
        "the POSIX stand-in needs core utilities"
    ls_cmd, wc_cmd, tr_cmd, env_cmd = (
        shlex.quote(path) for path in (_LS, _WC, _TR, _ENV)
    )
    script = bindir / "git"
    script.write_text(
        "#!/bin/sh\n"
        f"n=$({ls_cmd} '{log}'/*.argv 2>/dev/null | {wc_cmd} -l | {tr_cmd} -d ' ')\n"
        f"for a in \"$@\"; do printf '%s\\n' \"$a\"; done > '{log}'/$n.argv\n"
        f"{env_cmd} > '{log}'/$n.env\n"
        "case \"$1\" in\n"
        f"  --version) printf '%s\\n' '{version}'; exit 0;;\n"
        "esac\n"
        f"{cat_file}\n",
        encoding="utf-8",
    )
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    _reset_git_floor(monkeypatch)
    return log


def _logged_calls(log: Path) -> list[list[str]]:
    return [argv.read_text(encoding="utf-8").splitlines()
            for argv in sorted(
                (p for p in log.glob("*.argv") if p.stem.isdecimal()),
                key=lambda p: int(p.stem),
            )]


@posix_only
@pytest.mark.native("posix")
def test_committed_copy_matches_runs_git_with_fixed_overrides_and_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("DATA", "payload")
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("git_ssh_command", "lower-case spelling")
    monkeypatch.setenv("GIT_NO_LAZY_FETCH", "0")
    log = _stand_in_git(tmp_path, monkeypatch)
    assert U._committed_copy_matches(project, "scripts/x.py", b"payload") is True
    calls = _logged_calls(log)
    assert calls[0] == ["--version"]
    assert calls[1] == [
        "--no-pager", "-C", str(project), "--no-optional-locks",
        "-c", "protocol.allow=never", "-c", "protocol.file.allow=never",
        "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
        "-c", "core.pager=", "-c", "color.ui=false",
        "-c", "log.showSignature=false", "-c", "diff.external=",
        "-c", "diff.textconv=false", "--no-replace-objects",
        "cat-file", "blob",
        "HEAD:./scripts/x.py",
    ]
    for number in (0, 1):
        env = dict(
            line.split("=", 1)
            for line in (log / f"{number}.env").read_text(encoding="utf-8").splitlines()
            if "=" in line
        )
        git_vars = {k: v for k, v in env.items() if k.upper().startswith("GIT_")}
        helper_env = U._git_read_helper()._base_environment()
        expected_git_vars = {
            k: v for k, v in helper_env.items() if k.upper().startswith("GIT_")
        }
        assert git_vars == expected_git_vars, f"call {number} saw {git_vars}"
        assert "DATA" not in env


@posix_only
@pytest.mark.native("posix")
def test_committed_copy_matches_passes_only_on_exactly_the_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("DATA", "payload")
    _stand_in_git(tmp_path, monkeypatch)
    assert U._committed_copy_matches(project, "a.py", b"payload") is True
    assert U._committed_copy_matches(project, "a.py", b"payloa") is False
    assert U._committed_copy_matches(project, "a.py", b"payload2") is False
    assert U._committed_copy_matches(project, "a.py", b"") is False


@posix_only
@pytest.mark.native("posix")
def test_committed_copy_matches_refuses_a_name_that_is_not_a_plain_project_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("DATA", "payload")
    log = _stand_in_git(tmp_path, monkeypatch)
    for bad in ("", "/etc/passwd", "../x", "a/../b", "a//b", "a\nb", "a\0b", "./a", "a/."):
        assert U._committed_copy_matches(project, bad, b"payload") is False, bad
    assert _logged_calls(log) in ([], [["--version"]])


@posix_only
@pytest.mark.native("posix")
def test_a_git_that_does_not_finish_or_prints_too_much_keeps_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("DATA", "payload")
    monkeypatch.setattr(U, "_GIT_TIMEOUT_SECONDS", 0.5)
    # Control: git prints exactly the bytes at once.
    _stand_in_git(tmp_path, monkeypatch, name="prompt")
    assert U._committed_copy_matches(project, "a.py", b"payload") is True
    # Sleeps, then prints exactly the bytes: too late.
    _stand_in_git(tmp_path, monkeypatch, name="slow",
                  cat_file=f"exec {shlex.quote(_SLEEP)} 5; "
                           "printf '%s' 'payload'")
    started = time.monotonic()
    assert U._committed_copy_matches(project, "a.py", b"payload") is False
    assert time.monotonic() - started < 4, "the call must not wait for a hung git"
    # Sleeps in a child that outlives git and keeps the pipe open.
    _stand_in_git(tmp_path, monkeypatch, name="orphan",
                  cat_file=f"{shlex.quote(_SLEEP)} 5 & "
                           "printf '%s' 'payload'; wait")
    started = time.monotonic()
    assert U._committed_copy_matches(project, "a.py", b"payload") is False
    assert time.monotonic() - started < 4
    # Prints without end: cut at one byte past the copy, well before the timeout.
    monkeypatch.setattr(U, "_GIT_TIMEOUT_SECONDS", 30)
    _stand_in_git(tmp_path, monkeypatch, name="endless",
                  cat_file=f"{shlex.quote(_YES)} payload")
    started = time.monotonic()
    assert U._committed_copy_matches(project, "a.py", b"payload") is False
    assert time.monotonic() - started < 4, "the output was not cut off"
    monkeypatch.setattr(U, "_GIT_TIMEOUT_SECONDS", 0.5)
    # Prints one byte more than the copy and stops.
    _stand_in_git(tmp_path, monkeypatch, name="plusone",
                  cat_file="printf '%s' 'payloadx'")
    assert U._committed_copy_matches(project, "a.py", b"payload") is False


def _version_answer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str) -> tuple[bool, Path]:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("DATA", "payload")
    # A cache left warm by an earlier node would hide the stand-in's version, so
    # the answer is read cold here: warm it first, and the stand-in must clear it.
    monkeypatch.setattr(U, "_GIT_FLOOR_MET", "met")
    log = _stand_in_git(tmp_path, monkeypatch, version=version)
    answer = U._committed_copy_matches(project, "a.py", b"payload")
    assert _logged_calls(log)[0] == ["--version"], "the version must be the first call"
    return answer, log


@posix_only
@pytest.mark.native("posix")
def test_a_git_with_an_apple_suffix_at_2_54_0_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    ok, log = _version_answer(tmp_path, monkeypatch, "git version 2.54.0 (Apple Git-157)")
    assert ok is True and len(_logged_calls(log)) == 2


@posix_only
@pytest.mark.native("posix")
def test_a_git_with_an_apple_suffix_at_2_44_9_keeps_the_file_and_runs_no_cat_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    ok, log = _version_answer(tmp_path, monkeypatch, "git version 2.44.9 (Apple Git-1)")
    assert ok is False and _logged_calls(log) == [["--version"]]


@posix_only
@pytest.mark.parametrize("version, expected", [
    ("git version 2.45.0", True),
    ("git version 2.45.0.windows.1", True),
    ("git version 2.44.0", False),
    ("git version 1.99.99", False),
    ("git version 3.0.0", True),
    ("git version 2.100.0", True),
    ("2.54.0", False),
    ("", False),
    ("git version", False),
    ("git version two.five.zero", False),
])
@pytest.mark.native(
    "posix",
    variants=(
        "-False",
        "2.54.0-False",
        "git version 1.99.99-False",
        "git version 2.100.0-True",
        "git version 2.44.0-False",
        "git version 2.45.0-True",
        "git version 2.45.0.windows.1-True",
        "git version 3.0.0-True",
        "git version two.five.zero-False",
        "git version-False",
    ),
)
def test_a_git_older_than_2_45_or_unreadable_keeps_the_file_and_runs_no_cat_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str, expected: bool,
) -> None:
    ok, log = _version_answer(tmp_path, monkeypatch, version)
    assert ok is expected
    assert (len(_logged_calls(log)) == 2) is expected, _logged_calls(log)


@posix_only
@pytest.mark.native("posix")
def test_git_version_output_longer_than_the_cap_is_unreadable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    ok, log = _version_answer(
        tmp_path, monkeypatch, "git version 2.54.0 " + "x" * 5000)
    assert ok is False and _logged_calls(log) == [["--version"]]


@posix_only
@pytest.mark.native("posix")
def test_a_git_that_fails_or_is_missing_keeps_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("DATA", "payload")
    _stand_in_git(tmp_path, monkeypatch, cat_file="exit 128")
    assert U._committed_copy_matches(project, "a.py", b"payload") is False
    _stand_in_git(tmp_path, monkeypatch, name="failing-output",
                  cat_file="printf '%s' 'payload'; exit 1")
    assert U._committed_copy_matches(project, "a.py", b"payload") is False
    monkeypatch.setenv("PATH", str(tmp_path / "no-such-folder"))
    _reset_git_floor(monkeypatch)
    assert U._committed_copy_matches(project, "a.py", b"payload") is False


@posix_only
@pytest.mark.native("posix")
def test_git_version_is_read_once_per_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("DATA", "payload")
    log = _stand_in_git(tmp_path, monkeypatch)
    for _ in range(3):
        assert U._committed_copy_matches(project, "a.py", b"payload") is True
    versions = [c for c in _logged_calls(log) if c == ["--version"]]
    assert len(versions) == 1 and len(_logged_calls(log)) == 4


# ---------------------------------------------------------------------------
# The delete: one guarded leaf, through folder handles where the platform has them
# ---------------------------------------------------------------------------

BODY = b"print('shipped')\n"
HANDLES = "folder handles"
BY_PATH = "by path"
handles_only = pytest.mark.skipif(
    not (hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW")
         and {os.open, os.unlink, os.rmdir, os.stat} <= os.supports_dir_fd),
    reason="this platform has no folder-relative unlink (dir_fd); the by-path "
           "branch runs instead and the handle tests cannot",
)


@pytest.fixture(params=[pytest.param(HANDLES, marks=handles_only), BY_PATH])
def branch(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> str:
    """Run a test over both removal branches.

    `by path` is forced on POSIX by hiding `rmdir` from `os.supports_dir_fd`."""
    if request.param == BY_PATH:
        monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) - {os.rmdir})
    return request.param


def _project_file(tmp_path: Path, rel: str = "a/b/tool.py") -> tuple[Path, Path]:
    target = (tmp_path / "project").resolve()
    path = target / rel
    path.parent.mkdir(parents=True)
    path.write_bytes(BODY)
    return target, path


def _supports_wrapped_dir_fd(monkeypatch: pytest.MonkeyPatch, original, replacement) -> None:
    """Keep the handle branch selected when its os.open/stat callable is wrapped."""
    supported = set(os.supports_dir_fd)
    if original in supported:
        supported.add(replacement)
    monkeypatch.setattr(os, "supports_dir_fd", supported)


def _removal(path: Path, target: Path, expected: bytes = BODY, **kwargs: object) -> str:
    try:
        removed = SEC._remove_unchanged_file(path, target, expected, **kwargs)
    except SEC.ScaffoldSecurityError:
        return "refused"
    return "removed" if removed else "kept"


@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_an_unchanged_file_is_removed_and_its_emptied_folder_with_it(
    tmp_path: Path, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    assert _removal(path, target) == "removed"
    assert not os.path.lexists(path)
    assert not path.parent.exists(), "the file's own folder was left empty"
    assert (target / "a").is_dir(), "the folder above the file's own is never removed"
    assert target.is_dir()


@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_confirming_that_nothing_is_at_the_name_removes_nothing(
    tmp_path: Path, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    assert _removal(path, target, None) == "kept"
    assert path.read_bytes() == BODY and path.parent.is_dir()
    path.unlink()
    assert _removal(path, target, None) == "removed"
    assert path.parent.is_dir(), "a confirmation never removes the emptied folder"
    shutil.rmtree(path.parent)
    assert _removal(path, target, None) == "removed"
    path.parent.mkdir()
    path.mkdir()
    assert _removal(path, target, None) == "kept"
    assert path.is_dir()


@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_an_emptied_folder_goes_and_a_non_empty_one_stays(
    tmp_path: Path, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    (path.parent / "keep.txt").write_text("mine", encoding="utf-8")
    sub = path.parent / "nested"
    sub.mkdir()
    (sub / "deep.txt").write_text("mine too", encoding="utf-8")
    assert _removal(path, target) == "removed"
    assert not path.exists()
    assert (path.parent / "keep.txt").read_text(encoding="utf-8") == "mine"
    assert (sub / "deep.txt").is_file(), "nothing below the file's folder is touched"
    # A file in the project folder itself never takes the project folder with it.
    (target / "top.py").write_bytes(BODY)
    assert _removal(target / "top.py", target) == "removed"
    assert target.is_dir()


@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_a_missing_file_counts_as_removed_and_a_folder_in_its_place_is_not(
    tmp_path: Path, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    path.unlink()
    assert _removal(path, target) == "removed"
    target, path = _project_file(tmp_path / "second")
    path.unlink()
    path.mkdir()
    assert _removal(path, target) in ("kept", "refused")
    assert path.is_dir()


@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_a_link_a_linked_folder_and_a_folder_in_place_are_kept(
    tmp_path: Path, branch: str,
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    victim = outside / "tool.py"
    victim.write_bytes(BODY)
    # a link at the name
    target, path = _project_file(tmp_path / "one")
    path.unlink()
    make_symlink(path, victim)
    assert _removal(path, target) in ("kept", "refused")
    assert victim.read_bytes() == BODY and path.is_symlink()
    # a linked folder above the name
    target, path = _project_file(tmp_path / "two")
    shutil.rmtree(path.parent)
    make_symlink(path.parent, outside, target_is_directory=True)
    assert _removal(path, target) in ("kept", "refused")
    assert victim.read_bytes() == BODY and path.parent.is_symlink()
    # a folder in place
    target, path = _project_file(tmp_path / "three")
    path.unlink()
    path.mkdir()
    (path / "inner").write_text("x", encoding="utf-8")
    assert _removal(path, target) in ("kept", "refused")
    assert (path / "inner").is_file()
    # a dangling link at the name
    target, path = _project_file(tmp_path / "four")
    path.unlink()
    make_symlink(path, tmp_path / "nowhere")
    assert _removal(path, target) in ("kept", "refused")
    assert path.is_symlink()
    # a name that is not inside the project
    target, _ = _project_file(tmp_path / "five")
    assert _removal(victim, target) == "refused"
    assert victim.read_bytes() == BODY


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_bytes_changed_between_the_decision_and_the_removal_are_kept(
    tmp_path: Path, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    path.write_bytes(BODY + b"# edited\n")
    assert _removal(path, target) == "kept"
    assert path.read_bytes() == BODY + b"# edited\n"
    assert path.parent.is_dir()
    path.write_bytes(b"")
    assert _removal(path, target) == "kept"


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.native(
    "posix",
    variants=(
        "by path",
        "folder handles",
    ),
)
def test_a_file_replaced_between_the_read_and_the_removal_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    real_fstat = os.fstat
    swapped: list[bool] = []

    def replace_the_file_just_after_it_is_opened(fd: int) -> os.stat_result:
        info = real_fstat(fd)
        if not swapped:
            swapped.append(True)
            replacement = path.with_name("replacement")
            replacement.write_bytes(b"the project's own work\n")
            try:
                os.replace(replacement, path)
            except PermissionError:
                pytest.skip("Windows will not replace a file while it is open, "
                            "so the swap cannot happen")
        return info

    monkeypatch.setattr(SEC.os, "fstat", replace_the_file_just_after_it_is_opened)
    assert _removal(path, target) == "kept"
    assert swapped, "the swap hook must have run"
    assert path.read_bytes() == b"the project's own work\n"


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.parametrize("failure", ["open", "fstat"])
@pytest.mark.native(
    "posix",
    variants=(
        "folder handles-fstat",
        "folder handles-open",
    ),
)
def test_a_leaf_read_error_is_refused_in_each_removal_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, branch: str, failure: str,
) -> None:
    target, path = _project_file(tmp_path)
    real_open, real_fstat = os.open, os.fstat
    opened: set[int] = set()
    reached: list[bool] = []

    def is_leaf(file, kwargs) -> bool:
        if branch == HANDLES:
            return file == path.name and kwargs.get("dir_fd") is not None
        return Path(file) == path and kwargs.get("dir_fd") is None

    def open_file(file, flags, *args, **kwargs):
        if is_leaf(file, kwargs):
            reached.append(True)
            if failure == "open":
                raise PermissionError("injected leaf open denial")
        fd = real_open(file, flags, *args, **kwargs)
        if is_leaf(file, kwargs):
            opened.add(fd)
        return fd

    def fstat(fd):
        if failure == "fstat" and fd in opened:
            reached.append(True)
            raise OSError("injected leaf fstat failure")
        return real_fstat(fd)

    monkeypatch.setattr(os, "open", open_file)
    _supports_wrapped_dir_fd(monkeypatch, real_open, open_file)
    monkeypatch.setattr(os, "fstat", fstat)
    assert _removal(path, target) == "refused"
    assert reached, "the selected leaf read error site was not reached"
    assert path.read_bytes() == BODY


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@handles_only
@pytest.mark.native("posix")
def test_opening_the_removal_target_directory_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    target, path = _project_file(tmp_path)
    real_open = os.open
    reached: list[bool] = []

    def open_target(file, flags, *args, **kwargs):
        if Path(file) == target and kwargs.get("dir_fd") is None:
            reached.append(True)
            raise PermissionError("injected target directory open denial")
        return real_open(file, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", open_target)
    _supports_wrapped_dir_fd(monkeypatch, real_open, open_target)
    assert _removal(path, target) == "refused"
    assert reached, "the handles branch must attempt the target directory open"
    assert path.read_bytes() == BODY


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_the_removal_is_confirmed_by_looking_at_the_name_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, branch: str,
) -> None:
    target, path = _project_file(tmp_path)

    def does_nothing(*_args: object, **_kwargs: object) -> None:
        return None

    monkeypatch.setattr(SEC.os, "unlink", does_nothing)
    if branch == HANDLES:
        monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) | {does_nothing})
    assert _removal(path, target) == "kept"
    assert path.read_bytes() == BODY


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_confirmation_only_stat_denial_does_not_claim_absence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    reached: list[bool] = []
    if branch == HANDLES:
        real_stat = os.stat

        def deny_name(file, *args, **kwargs):
            if file == path.name and kwargs.get("dir_fd") is not None:
                reached.append(True)
                raise PermissionError("injected confirmation stat denial")
            return real_stat(file, *args, **kwargs)

        monkeypatch.setattr(os, "stat", deny_name)
        _supports_wrapped_dir_fd(monkeypatch, real_stat, deny_name)
    else:
        real_guard, real_lstat = SEC._assert_safe_write, os.lstat
        guard_completed = False

        def guard(path_arg, target_arg):
            nonlocal guard_completed
            real_guard(path_arg, target_arg)
            if path_arg == path:
                guard_completed = True

        def deny_final_lstat(name):
            if guard_completed and Path(name) == path:
                reached.append(True)
                raise PermissionError("injected confirmation lstat denial")
            return real_lstat(name)

        monkeypatch.setattr(SEC, "_assert_safe_write", guard)
        monkeypatch.setattr(os, "lstat", deny_final_lstat)

    assert _removal(path, target, None) == "kept"
    assert reached, "the confirmation-only error site must be exercised"
    assert path.read_bytes() == BODY


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.native(
    "posix",
    variants=(
        "folder handles",
    ),
)
def test_post_unlink_stat_denial_does_not_claim_absence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    reached: list[bool] = []
    if branch == HANDLES:
        real_stat, real_unlink = os.stat, os.unlink
        unlinked = False

        def unlink(file, *args, **kwargs):
            nonlocal unlinked
            result = real_unlink(file, *args, **kwargs)
            if file == path.name and kwargs.get("dir_fd") is not None:
                unlinked = True
            return result

        def deny_after_unlink(file, *args, **kwargs):
            if unlinked and file == path.name and kwargs.get("dir_fd") is not None:
                reached.append(True)
                raise PermissionError("injected post-unlink stat denial")
            return real_stat(file, *args, **kwargs)

        monkeypatch.setattr(os, "unlink", unlink)
        monkeypatch.setattr(os, "stat", deny_after_unlink)
        _supports_wrapped_dir_fd(monkeypatch, real_unlink, unlink)
        _supports_wrapped_dir_fd(monkeypatch, real_stat, deny_after_unlink)
    else:
        real_unlink, real_lstat = os.unlink, os.lstat
        unlink_attempted = False

        def unlink(file, *args, **kwargs):
            nonlocal unlink_attempted
            result = real_unlink(file, *args, **kwargs)
            if Path(file) == path:
                unlink_attempted = True
            return result

        def deny_final_lstat(name):
            if unlink_attempted and Path(name) == path:
                reached.append(True)
                raise PermissionError("injected post-unlink lstat denial")
            return real_lstat(name)

        monkeypatch.setattr(os, "unlink", unlink)
        monkeypatch.setattr(os, "lstat", deny_final_lstat)

    result = _removal(path, target)
    assert reached, "the post-unlink confirmation error site must be exercised"
    assert result == "kept"
    assert not path.exists()


@pytest.mark.skipif(os.name != "posix" or not hasattr(os, "mkfifo"),
                    reason="POSIX FIFO read behavior")
@pytest.mark.native("posix")
def test_retired_fifo_is_refused_in_a_bounded_owned_child(tmp_path: Path) -> None:
    target = tmp_path / "project"
    target.mkdir()
    fifo = target / "retired.py"
    os.mkfifo(fifo)
    code = "\n".join((
        "from pathlib import Path",
        "import sys",
        "from install._scaffold import security as S",
        "p, t = Path(sys.argv[1]), Path(sys.argv[2])",
        "try:",
        "    S._remove_unchanged_file(p, t, b'payload')",
        "except S.ScaffoldSecurityError:",
        "    print('refused')",
        "else:",
        "    raise SystemExit('FIFO was accepted')",
    ))
    result = subprocess.run(
        [sys.executable, "-c", code, str(fifo), str(target)],
        cwd=ROOT, capture_output=True, text=True, timeout=3, check=False,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert result.stdout.strip() == "refused"
    assert stat.S_ISFIFO(fifo.stat().st_mode), "the refused FIFO must remain"


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0,
                    reason="a read-only folder stops unlink only for a non-root user on POSIX")
@pytest.mark.native(
    "posix",
    variants=(
        "by path",
        "folder handles",
    ),
)
def test_a_folder_that_refuses_the_removal_keeps_the_file(
    tmp_path: Path, branch: str,
) -> None:
    target, path = _project_file(tmp_path)
    path.parent.chmod(0o555)
    try:
        assert _removal(path, target) == "kept"
        assert path.read_bytes() == BODY
    finally:
        path.parent.chmod(0o755)


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@handles_only
@pytest.mark.native("posix")
def test_a_parent_swapped_for_a_link_between_the_check_and_the_removal_leaves_the_outside_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    target, path = _project_file(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    victim = outside / "tool.py"
    victim.write_bytes(BODY)
    real_guard = SEC._assert_safe_write
    swapped: list[bool] = []

    def swap_after_the_check(dst: Path, tgt: Path) -> None:
        real_guard(dst, tgt)
        if not swapped:
            swapped.append(True)
            moved = path.parent.with_name("b-moved")
            os.rename(path.parent, moved)
            make_symlink(path.parent, outside, target_is_directory=True)

    monkeypatch.setattr(SEC, "_assert_safe_write", swap_after_the_check)
    assert _removal(path, target) in ("kept", "refused")
    assert swapped
    assert victim.read_bytes() == BODY, "the file outside the project was removed"


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@handles_only
@pytest.mark.parametrize("outside_holds", ["a file", "an empty folder"])
@pytest.mark.native(
    "posix",
    variants=(
        "a file",
        "an empty folder",
    ),
)
def test_a_parent_swapped_after_the_folders_are_open_leaves_the_outside_file_and_folder(
    tmp_path: Path, outside_holds: str,
) -> None:
    target, path = _project_file(tmp_path)
    outside = tmp_path / "outside"
    (outside / "b").mkdir(parents=True)
    if outside_holds == "a file":
        (outside / "b" / "tool.py").write_bytes(BODY)
    calls: list[bool] = []

    def swap_the_folder_above() -> None:
        calls.append(True)
        grandparent = target / "a"
        os.rename(grandparent, target / "a-moved")
        make_symlink(grandparent, outside, target_is_directory=True)

    assert _removal(path, target, _after_walk=swap_the_folder_above) == "removed"
    assert calls == [True]
    assert not (target / "a-moved" / "b" / "tool.py").exists(), \
        "the project's own copy, reached through the open folders, was removed"
    assert (outside / "b").is_dir(), "the folder outside the project was removed"
    if outside_holds == "a file":
        assert (outside / "b" / "tool.py").read_bytes() == BODY


@handles_only
@pytest.mark.native("posix")
def test_the_walk_runs_only_when_open_unlink_rmdir_and_stat_all_take_dir_fd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    target, path = _project_file(tmp_path)
    assert _removal(path, target, _after_walk=lambda: calls.append("walked")) == "removed"
    assert calls == ["walked"]
    for missing in (os.open, os.unlink, os.rmdir, os.stat):
        target, path = _project_file(tmp_path / missing.__name__)
        with monkeypatch.context() as patch:
            patch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) - {missing})
            calls.clear()
            assert _removal(path, target, _after_walk=lambda: calls.append("walked")) == "removed"
        assert calls == [], f"the folder-handle walk ran without {missing.__name__}"
    target, path = _project_file(tmp_path / "no-flag")
    with monkeypatch.context() as patch:
        patch.delattr(os, "O_NOFOLLOW")
        calls.clear()
        assert _removal(path, target, _after_walk=lambda: calls.append("walked")) == "removed"
    assert calls == []


def _upgrade_project_state(target: Path, *flags: str) -> int:
    return U.cmd_upgrade(["--target", str(target), "--cairn-root", str(ROOT), *flags])


def _install_solo_project(target: Path) -> int:
    config = target / "profile.yml"
    config.write_text(
        "project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n",
        encoding="utf-8",
    )
    return s.main([
        "--config", str(config), "--target", str(target),
        "--cairn-root", str(ROOT), "--allow-dev",
    ])


# Finalize and integrity checks for an older living-state record


LOCK_REL = "dev/.cairn/cairn-lock.yml"


LEDGER = "dev/.cairn/cairn_foldback.md"


ROWS = {row[1]: row for row in C._RETIRED_INSTALLS}


SHIPPED_LEDGER = b"# Fold-back ledger\n"


EDITED_LEDGER = SHIPPED_LEDGER + b"\n## Candidate\n\nAn entry the project wrote.\n"


PROFILE = (
    "project_name: FinalizeLivingStateTest\n"
    "test_command: pytest\n"
    "python_package: finalize_living_state_test\n"
    "preset: solo-greenfield\n"
)


assert LEDGER in ROWS, "the ledger is no longer on the retired list; update this file"
assert LEDGER not in s._LIVING_STATE_DSTS, "the ledger is living state again; the defect is gone"


def _state_digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _ledger_git(project: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(project), "-c", "user.name=t", "-c", "user.email=t@t",
         "-c", "commit.gpgsign=false", *args],
        capture_output=True, text=True, check=True)


def _commit_all(project: Path) -> None:
    _ledger_git(project, "add", "-A")
    _ledger_git(project, "commit", "-q", "--allow-empty", "-m", "state")


def _lock(project: Path) -> dict:
    lock = s.read_lockfile(project)
    assert lock is not None
    return lock


def _record(project: Path, dst: str) -> dict:
    return next(r for r in _lock(project)["files"] if r["dst"] == dst)


def _edit_records(project: Path, edit) -> None:
    lock = _lock(project)
    edit(lock["files"])
    # LF, as the installer writes it: the project's `.gitattributes` asks for LF
    # and the dirty-tree check hashes the bytes it finds.
    (project / LOCK_REL).write_text(s._emit_lock_yaml(lock), encoding="utf-8", newline="\n")


@pytest.fixture(scope="module")
def pristine_ledger_install(tmp_path_factory: pytest.TempPathFactory) -> Path:
    base = tmp_path_factory.mktemp("pristine")
    target = base / "project"
    target.mkdir()
    profile = base / "profile.yml"
    profile.write_text(PROFILE, encoding="utf-8")
    assert s.main(["--config", str(profile), "--target", str(target),
                   "--cairn-root", str(ROOT), "--allow-dev"]) == 0
    _ledger_git(target, "init", "-q", "-b", "main")
    _commit_all(target)
    return target


@pytest.fixture
def retired_ledger_project(pristine_ledger_install: Path, tmp_path: Path) -> Path:
    """A project from v0.3.0: its lockfile records an edited fold-back ledger."""
    copy = tmp_path / "project"
    shutil.copytree(pristine_ledger_install, copy, symlinks=True)
    (copy / LEDGER).write_bytes(EDITED_LEDGER)
    _edit_records(copy, lambda files: files.append({
        "dst": LEDGER, "src": ROWS[LEDGER][0], "verbatim": False,
        "hash": _state_digest(SHIPPED_LEDGER), "base_hash": _state_digest(SHIPPED_LEDGER),
        "living_state": True}))
    _commit_all(copy)
    return copy


def _finalize(capsys: pytest.CaptureFixture[str], project: Path, *paths: str) -> int:
    code = _upgrade_project_state(project, "--finalize", *paths)
    capsys.readouterr()
    return code


def _integrity(capsys: pytest.CaptureFixture[str], project: Path) -> tuple[int, str]:
    code = verify_integrity.verify(project)
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_a_bare_finalize_leaves_an_edited_retired_ledger_and_its_flag_alone(
    retired_ledger_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    before = _record(retired_ledger_project, LEDGER)
    assert _finalize(capsys, retired_ledger_project) == 0
    assert _record(retired_ledger_project, LEDGER) == before
    assert before["living_state"] is True


def test_the_flag_stays_on_a_path_the_integrity_check_still_lists(
    retired_ledger_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    allowed = "dev/PLANNING.md"
    assert allowed in s._LIVING_STATE_DSTS
    assert _finalize(capsys, retired_ledger_project, allowed) == 0
    assert _record(retired_ledger_project, allowed)["living_state"] is True


def test_a_stray_flag_on_a_file_that_is_not_retired_stays_and_still_fails_the_check(
    retired_ledger_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    plain = "dev/README.md"
    assert plain not in ROWS and plain not in s._LIVING_STATE_DSTS

    def flag(files: list) -> None:
        for record in files:
            if record["dst"] == plain:
                record["living_state"] = True

    _edit_records(retired_ledger_project, flag)
    assert _finalize(capsys, retired_ledger_project, plain) == 0
    assert _record(retired_ledger_project, plain)["living_state"] is True
    code, text = _integrity(capsys, retired_ledger_project)
    assert code == 1
    assert f"illegal living_state opt-out: {plain}" in text


# Initial lock records for forge label tools


_SRC = ROOT / "templates" / "modules" / "team-gated" / "issue-capture"


_TOOLS = ("github", "gitlab")


_FULL_PROFILE = (
    'project_name: "Demo"\ntest_command: "pytest"\n{forge}'
    "age: greenfield\nsize: small\ncomplexity: simple\nlanguage: single\n"
    "human_team: solo\nagent_team: single\n"
)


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


@pytest.mark.parametrize("have", [["github"], ["gitlab"], ["github", "gitlab"], []])
def test_init_lock_records_exactly_the_files_on_disk(
        tmp_path: Path, have: list[str]) -> None:
    # A legacy project has a profile and installed files but no lock yet.
    # Keep the module itself present so this still exercises the tool roster
    # for a project which already adopted issue capture.
    module = tmp_path / "dev/modules/issue-capture.md"
    module.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / "templates/modules/team-gated/issue-capture.md", module)
    (tmp_path / "dev/tools").mkdir()
    for forge in have:
        shutil.copy(_SRC / f"bootstrap_{forge}_labels.py", _tool(tmp_path, forge))
    _set_profile(tmp_path, None)
    assert _upgrade_project_state(tmp_path, "--init-lock") == 0
    assert _on_disk(tmp_path) == have == _locked(tmp_path)


# Attributes-file ownership and integrity


def test_no_other_differing_file_gets_the_exemption(tmp_path: Path) -> None:
    target = tmp_path.resolve()
    target.mkdir(parents=True, exist_ok=True)
    (target / "dev" / "tools").mkdir(parents=True)
    (target / "dev" / "tools" / "board.py").write_bytes(b"planted\n")
    (target / "NOTICE.md").write_bytes(b"planted\n")
    (target / ".gitattributes").write_bytes(b"# mine\n")
    assert _install_solo_project(target) == 0
    assert (target / "dev" / "tools" / "board.py").read_bytes() == b"planted\n"
    assert (target / ".gitattributes").read_bytes() == b"# mine\n"
    assert not (target / "dev" / ".cairn" / "cairn-lock.yml").exists()


def test_verify_integrity_accepts_an_edited_copy(tmp_path: Path) -> None:
    target = tmp_path.resolve()
    assert _install_solo_project(target) == 0
    attrs = target / ".gitattributes"
    attrs.write_bytes(attrs.read_bytes() + b"*.csv -text\n")
    assert verify_integrity.verify(target) == 0
    board = target / "dev" / "tools" / "board.py"
    board.write_bytes(board.read_bytes() + b"\n# changed\n")
    assert verify_integrity.verify(target) != 0


# Onboarding lock and retired helper records


POINTER = (
    "Your next tasks and decisions are in `dev/PLANNING.md` under Onboarding. "
    "Ask your agent about invoking the session start skill to begin working "
    "through them.")


OLD_HELPER_DSTS = ("scripts/onboarding_activate.py",) + tuple(
    f"scripts/_onboarding/{name}.py" for name in (
        "__init__", "activation", "cli", "prompts", "security", "shared",
        "slotparse", "triggers"))


def _install_onboarding_fixture(target: Path, preset: str | None, agent_team: str | None = None,
             extra: tuple[str, ...] = ()) -> int:
    """Install through the real CLI; ``preset`` None is the no-profile path."""
    target.mkdir(parents=True, exist_ok=True)
    lines = ["project_name: InstallTimeOnboarding", "test_command: pytest"]
    if preset is None:
        lines += ["modules:", "  - reflections"]
    else:
        lines.append(f"preset: {preset}")
    if agent_team is not None:
        lines.append(f"agent_team: {agent_team}")
    cfg = target.parent / f"{target.name}-profile.yml"
    cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return s.main(["--config", str(cfg), "--target", str(target),
                   "--cairn-root", str(ROOT), *extra])


def _old_helper_project(target: Path) -> dict[str, bytes]:
    """An install plus the nine retired files and their lockfile records.

    The installer can no longer write them, so they are synthesized. Each
    record has the field set of a real verbatim record (control below); the
    source path names a template that no longer exists, which is what makes
    the planner read it as removed upstream.
    """
    assert _install_onboarding_fixture(target, "solo-greenfield") == 0
    lock = s.read_lockfile(target)
    assert lock is not None
    template = next(r for r in lock["files"]
                    if r["dst"] == "dev/tools/claim_check.py")
    contents: dict[str, bytes] = {}
    for dst in OLD_HELPER_DSTS:
        data = f"# retired helper file {dst}\n".encode()
        (target / dst).parent.mkdir(parents=True, exist_ok=True)
        (target / dst).write_bytes(data)
        src = ("modules/default-on/onboarding_activate.py"
               if dst == OLD_HELPER_DSTS[0]
               else "modules/default-on/_onboarding/" + dst.rsplit("/", 1)[1])
        record = {"base_hash": _state_digest(data), "dst": dst, "hash": _state_digest(data),
                  "src": src, "verbatim": True}
        assert set(record) == set(template), "control: same field set as a real record"
        lock["files"].append(record)
        contents[dst] = data
    (target / "dev/.cairn/cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")
    return contents


def test_it_is_absent_and_the_refusal_stands_when_the_lockfile_is_refused(
        tmp_path: Path, capsys) -> None:
    target = tmp_path / "t"
    target.mkdir()
    (target / "AGENTS.md").write_text("# my own agents file\n", encoding="utf-8")
    assert _install_onboarding_fixture(target, "solo-greenfield") == 0
    captured = capsys.readouterr()
    assert "NOT written" in captured.err, "control: the lockfile was refused"
    assert (target / "dev/PLANNING.md").is_file()
    assert POINTER not in captured.out
    assert "Wrote dev/.cairn/cairn-lock.yml" not in captured.out


@pytest.mark.parametrize("force", ((), ("--force",)))
def test_deleting_one_of_the_nine_is_cleared_by_finalize_and_names_it(
        tmp_path: Path, capsys, force: tuple[str, ...]) -> None:
    target = tmp_path / "project"
    _old_helper_project(target)
    (target / OLD_HELPER_DSTS[3]).unlink()
    capsys.readouterr()
    assert _upgrade_project_state(target, "--finalize", *force) == 0
    assert OLD_HELPER_DSTS[3] in capsys.readouterr().out
    kept = {r["dst"] for r in s.read_lockfile(target)["files"]}
    assert OLD_HELPER_DSTS[3] not in kept
    assert set(OLD_HELPER_DSTS) - {OLD_HELPER_DSTS[3]} <= kept


def test_a_committed_edit_to_one_of_the_nine_is_named_and_exits_one(
        tmp_path: Path, capsys) -> None:
    target = tmp_path / "project"
    _old_helper_project(target)
    assert verify_integrity.main(["--target", str(target)]) == 0, "control"

    def git(*args: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t",
                        "-c", "commit.gpgsign=false", *args],
                       cwd=target, check=True, capture_output=True)

    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "install")
    edited = target / OLD_HELPER_DSTS[2]
    edited.write_text("# edited after install\n", encoding="utf-8")
    git("commit", "-q", "-am", "edit one retired file")
    capsys.readouterr()
    assert verify_integrity.main(["--target", str(target)]) == 1
    captured = capsys.readouterr()
    assert (f"modified (hash mismatch): {OLD_HELPER_DSTS[2]}"
            in captured.out + captured.err)


# Scientific starter preflight and promotion


GUIDE = "dev/agent_collaboration.md"


NOTEBOOK = json.dumps({
    "nbformat": 4, "nbformat_minor": 5, "metadata": {},
    "cells": [{"id": "reference", "cell_type": "code", "execution_count": 1, "metadata": {},
               "source": "print(3 + 4)", "outputs": [
                   {"name": "stdout", "output_type": "stream", "text": "7\n"},
               ]}],
}).encode()


def _install_starter(project):
    return s.main(["--config", str(ROOT / "install/profiles/scientific-starter.yml"),
                          "--target", str(project), "--cairn-root", str(ROOT),
                          "--allow-dev", "--non-interactive"])


def _promotion_profile(project, preset):
    (project / "dev/.cairn/profile.yml").write_text(
        f"preset: {preset}\nproject_name: Scientific starter\n"
        'test_command: "Use the project\'s recorded result check"\n', encoding="utf-8",
    )


def _starter_project(tmp_path):
    project = tmp_path.resolve()
    (project / "reference.ipynb").write_bytes(NOTEBOOK)
    (project / "RULES.md").write_bytes(b"# My local rules\nUse millimetres.\n")
    return project


_requires_starter_source = pytest.mark.skipif(
    not (ROOT / "install/scaffold.py").exists(), reason="Cairn scaffold sources are unavailable",
)


@_requires_starter_source
def test_promotion_cannot_advance_past_a_damaged_guide_base(tmp_path):
    project = _starter_project(tmp_path)
    assert _install_starter(project) == 0
    guide = (project / GUIDE).read_bytes()
    lock_bytes = (project / LOCK_REL).read_bytes()
    (project / "dev/.cairn/base" / GUIDE).write_bytes(b"An unverified merge base\n")
    _promotion_profile(project, "solo-greenfield")
    assert _upgrade_project_state(project, "--stage") == 0
    metadata = json.loads((project / "dev/.cairn-upgrade/stage-metadata.json").read_bytes())
    assert GUIDE in metadata["review_only"]
    assert _upgrade_project_state(project, "--apply", "--ack-review-only") != 0
    assert (project / GUIDE).read_bytes() == guide
    assert (project / LOCK_REL).read_bytes() == lock_bytes


@_requires_starter_source
def test_starter_checks_late_destination_before_writing(tmp_path):
    project = _starter_project(tmp_path)
    collision = project / "dev/.cairn/base"
    collision.mkdir(parents=True)
    (collision / "owner.txt").write_bytes(b"keep me")
    before = set(project.rglob("*"))
    assert _install_starter(project) != 0
    assert set(project.rglob("*")) == before
    assert (collision / "owner.txt").read_bytes() == b"keep me"


# Skill upgrade stage and write refusals


SKILL_START = ".agents/skills/session-start/SKILL.md"


METER = "dev/tools/meter.py"


def _install_skills_fixture(target: Path) -> None:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: Demo\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    assert s.main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(ROOT), "--allow-dev",
    ]) == 0


SKILL_END = ".agents/skills/session-end/SKILL.md"


LIFECYCLE = "dev/tools/session.py"


_SKILL_DSTS = {SKILL_START, SKILL_END, LIFECYCLE, METER}


def _make_pre_skills(target: Path) -> None:
    """Mutate a freshly-installed tree to look like a **pre-skills adopter**:
    drop the skills entries from the lockfile and delete the on-disk skill
    files + their base caches, so the lockfile no longer knows the skills exist
    (the state an adopter who bootstrapped before skills lands in)."""
    import shutil

    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] not in _SKILL_DSTS]
    (target / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")
    for rel in (".agents", LIFECYCLE, METER, "dev/.cairn/base/.agents"):
        p = target / rel
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()


_OUTSIDE_BYTES = b"# a file that belongs to someone else\nalias ll='ls -l'\n"


_REMEDY = "replace the link with a regular file, then re-run"


def _link_gitignore_outside(target: Path, outside: Path) -> None:
    """Replace the installed ``.gitignore`` with a link to *outside*."""
    outside.parent.mkdir(parents=True, exist_ok=True)
    outside.write_bytes(_OUTSIDE_BYTES)
    (target / ".gitignore").unlink()
    make_symlink(target / ".gitignore", outside)


_requires_skill_templates = pytest.mark.skipif(
    not (ROOT / "templates/skills").exists(), reason="templates/skills not available",
)


@_requires_skill_templates
def test_stage_metadata_new_entries_are_refs_only(tmp_path: Path):
    """Plan-review rec 4b: stage-metadata carries only references for new-core
    files (src / verbatim / base_cache), never file bodies."""
    import json

    target = tmp_path.resolve()
    _install_skills_fixture(target)
    _make_pre_skills(target)
    assert s.main([
        "upgrade", "--target", str(target),
        "--cairn-root", str(ROOT), "--stage",
    ]) == 0

    meta = json.loads(
        (target / "dev/.cairn-upgrade/stage-metadata.json").read_text())
    new_entries = meta["new_entries"]
    assert _SKILL_DSTS <= set(new_entries)
    for info in new_entries.values():
        assert set(info) <= {"src", "verbatim", "base_cache"}, info


@_requires_skill_templates
def test_stage_over_a_linked_gitignore_refuses_before_staging_anything(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
):
    """``--stage`` seeds the ignore entry for its review surface as its last
    step. A linked ``.gitignore`` must stop it before the review surface is
    written, not after: a stage that exists but could not be ignored invites a
    broad ``git add`` to commit it."""
    target = tmp_path.resolve()
    _install_skills_fixture(target)
    _make_pre_skills(target)
    outside = tmp_path / "elsewhere" / "startup-file"
    _link_gitignore_outside(target, outside)
    lock_path = target / "dev" / ".cairn" / "cairn-lock.yml"
    lock_before = lock_path.read_bytes()
    capsys.readouterr()

    rc = s.main(["upgrade", "--target", str(target),
                 "--cairn-root", str(ROOT), "--stage"])

    err = capsys.readouterr().err
    assert rc == 2, err
    assert ".gitignore seed refused (containment)" in err
    assert "symlinked destination" in err
    assert _REMEDY in err
    assert not (target / "dev" / ".cairn-upgrade").exists()
    assert lock_path.read_bytes() == lock_before
    assert outside.read_bytes() == _OUTSIDE_BYTES


@_requires_skill_templates
def test_apply_over_a_linked_gitignore_refuses_before_applying_anything(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
):
    """An upgrade that adds skills seeds ``.gitignore`` after the files are
    swapped in and the lockfile has advanced. A link planted after ``--stage``
    must stop ``--apply`` before the first of those writes: a refusal that
    arrives once the upgrade is applied reports a failure for work that
    happened. The stage is left intact so the apply can be re-run once the
    link is replaced."""
    target = tmp_path.resolve()
    _install_skills_fixture(target)
    _make_pre_skills(target)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(ROOT)]
    assert s.main(base + ["--stage"]) == 0
    stage_meta = target / "dev" / ".cairn-upgrade" / "stage-metadata.json"
    stage_before = stage_meta.read_bytes()
    # The apply's first write is the profile self-heal, which materializes the
    # committed config from a lockfile profile when the config is absent. Set
    # that up so a refusal that came after it would show.
    lock_path = target / "dev" / ".cairn" / "cairn-lock.yml"
    lock = s.read_lockfile(target)
    lock["profile"] = {"axes": {
        "age": "greenfield", "size": "small", "complexity": "simple",
        "language": "single", "human_team": "solo", "agent_team": "single"}}
    lock_path.write_text(s._emit_lock_yaml(lock), encoding="utf-8")
    profile_path = target / "dev" / ".cairn" / "profile.yml"
    profile_path.unlink(missing_ok=True)
    outside = tmp_path / "elsewhere" / "startup-file"
    _link_gitignore_outside(target, outside)
    lock_before = lock_path.read_bytes()
    capsys.readouterr()

    rc = s.main(base + ["--apply"])

    err = capsys.readouterr().err
    assert rc == 2, err
    assert ".gitignore seed refused (containment)" in err
    assert "symlinked destination" in err
    assert _REMEDY in err
    assert not (target / SKILL_START).exists(), "the staged skills were applied"
    assert not (target / LIFECYCLE).exists(), "the staged skills were applied"
    assert lock_path.read_bytes() == lock_before, "the lockfile advanced"
    assert not profile_path.exists(), "the profile self-heal wrote before the refusal"
    assert stage_meta.read_bytes() == stage_before, "the stage was consumed"
    assert outside.read_bytes() == _OUTSIDE_BYTES


@_requires_skill_templates
def test_plan_over_a_linked_gitignore_stays_read_only_and_unaffected(
    tmp_path: Path,
):
    """``--plan`` writes nothing, so a linked ``.gitignore`` is not its
    business."""
    target = tmp_path.resolve()
    _install_skills_fixture(target)
    _make_pre_skills(target)
    outside = tmp_path / "elsewhere" / "startup-file"
    _link_gitignore_outside(target, outside)
    lock_path = target / "dev" / ".cairn" / "cairn-lock.yml"
    lock_before = lock_path.read_bytes()

    rc = s.main(["upgrade", "--target", str(target),
                 "--cairn-root", str(ROOT), "--plan"])

    assert rc == 0
    assert not (target / "dev" / ".cairn-upgrade").exists()
    assert lock_path.read_bytes() == lock_before
    assert outside.read_bytes() == _OUTSIDE_BYTES


# Architecture review record move


ARCH_OLD = "dev/architecture_review.md"


ARCH_NEW = "dev/measurement/architecture_review.md"


ARCH_SOURCE = "modules/team-gated/architecture_review_template.md"


ARCH_RECORD = ("--record-move", "architecture-review")


def _install_architecture_fixture(
    target: Path, *, modules: tuple[str, ...] = ("documentation-plan", "content-security"),
) -> None:
    """Install the module whose historical move the test exercises."""
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: Moved\ntest_command: pytest\nmodules:\n"
        + "".join(f"  - {module}\n" for module in modules),
        encoding="utf-8",
    )
    assert s.main(["--config", str(cfg), "--target", str(target),
                          "--cairn-root", str(ROOT), "--non-interactive"]) == 0


def _write_project_lock(target: Path, lock: dict) -> None:
    # Bytes, not text: on Windows write_text would add CRLF, which the edit check
    # then reads as an unsaved edit after a commit made from LF bytes.
    (target / LOCK_REL).write_bytes(s._emit_lock_yaml(lock).encode("utf-8"))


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
    _install_architecture_fixture(target, modules=("architecture-review",))
    lock = _lock(target)
    record = _architecture_record(lock)
    os.replace(target / ARCH_NEW, target / ARCH_OLD)
    original_cache = target / record["base_cache"]
    if recovered:
        cache = U._recovered_base_cache_path(ARCH_OLD, "1" * 32)
    else:
        cache = f"dev/.cairn/base/{ARCH_OLD}"
    (target / cache).parent.mkdir(parents=True, exist_ok=True)
    original_cache.replace(target / cache)
    record.update(dst=ARCH_OLD, base_cache=cache)
    _write_project_lock(target, lock)


_requires_templates = pytest.mark.skipif(
    not (ROOT / "templates").exists(), reason="Cairn templates not available",
)


@_requires_templates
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
        _write_project_lock(tmp_path, lock)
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
    rc = _upgrade_project_state(tmp_path, *ARCH_RECORD, *extra)
    after = _tree(tmp_path)
    if condition == "same-cache":
        assert rc == 0
        assert _architecture_record(_lock(tmp_path))["dst"] == ARCH_NEW
        assert {path for path in before if before[path] != after[path]} == {LOCK_REL}
    else:
        assert rc != 0
        assert after == before


# Occupied destinations already locked to a different source


_TARGET = "dev/tools/board.py"


def _write_collision_lock(target: Path, lock: dict) -> None:
    (target / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")


def _make_untracked(target: Path, *, keep_on_disk: bool = False) -> None:
    """Mutate a freshly-installed tree so the lockfile no longer tracks the
    target file: drop its lockfile entry and, unless `keep_on_disk`, delete the
    file. Kept on disk it models an occupied-destination collision."""
    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] != _TARGET]
    _write_collision_lock(target, lock)
    path = target / _TARGET
    if not keep_on_disk and path.exists():
        path.unlink()


def _base(target: Path) -> list[str]:
    return ["upgrade", "--target", str(target), "--cairn-root", str(ROOT)]


def test_present_and_locked_under_another_source_is_a_distinct_conflict(tmp_path: Path):
    # Dst tracked under ANOTHER lockfile source -> new-core-lockconflict, a
    # provenance conflict adoption never clears (never adoptable).
    target = tmp_path.resolve()
    _install_solo_project(target)
    _make_untracked(target, keep_on_disk=True)
    (target / _TARGET).write_text("# adopter fork\n", encoding="utf-8")
    lock = s.read_lockfile(target)
    lock["files"].append({"src": "modules/bogus/elsewhere.py", "dst": _TARGET,
                          "verbatim": True,
                          "hash": "sha256:" + s._sha256_hex(b"x")})
    _write_collision_lock(target, lock)

    lock = s.read_lockfile(target)
    plans = {p.dst: p for p in s._compute_upgrade(
        target, ROOT, TEMPLATES_ROOT, lock, to_ref=None)[0]}
    assert plans[_TARGET].kind == "new-core-lockconflict"
    assert plans[_TARGET].kind not in s._ADVANCING_KINDS

    # Authorizing it refuses (it is not in the live adoptable set).
    obs = s._sha256_hex((target / _TARGET).read_bytes())
    assert s.main(_base(target)
                  + ["--adopt-collisions", f"{_TARGET}@{obs}@" + "0" * 64]) != 0


# Retirement decisions through the same upgrade command used by the installer.

SCRIPT = "scripts/onboarding_activate.py"
SCRIPT_2 = "scripts/foldback_suggest.py"
NEXT_SESSION = "dev/NEXT_SESSION.md"
PLAIN_MARKDOWN = "dev/modules/fold-back-ledger.md"
MATCHES_NONE = "matches none of the versions this Cairn knows"
CANNOT_TELL = "cannot show it is unchanged"


@pytest.fixture
def project(pristine_ledger_install: Path, tmp_path: Path) -> Path:
    target = tmp_path / "project"
    shutil.copytree(pristine_ledger_install, target, symlinks=True)
    return target


def _add_record(project: Path, record: dict) -> None:
    _edit_records(project, lambda records: records.append(record))


def _retirement_command(
    capsys: pytest.CaptureFixture[str], project: Path, *flags: str,
) -> tuple[int, str, str]:
    code = _upgrade_project_state(project, *flags)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def _git_blob(blob: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", str(ROOT), "cat-file", "blob", blob],
        capture_output=True, check=False, timeout=60,
    )


@functools.lru_cache(maxsize=None)
def _shipped_versions(dst: str) -> tuple[bytes, ...]:
    """Every version of the template for *dst* the list knows, oldest first."""
    versions = []
    for _digest, _commit, blob in ROWS[dst][3]:
        result = _git_blob(blob)
        assert result.returncode == 0, f"git has no blob {blob}"
        versions.append(result.stdout)
    return tuple(versions)


def _retirement_git(project: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(
        ["git", "-C", str(project), "-c", "user.name=t", "-c", "user.email=t@t",
         "-c", "commit.gpgsign=false", *args],
        capture_output=True, text=True, check=check,
    )
    return done.stdout.strip()


def _remove_git_folder(path: Path) -> None:
    """Remove a `.git` folder: Windows marks Git's object files read-only, and
    will not delete one until that is lifted."""
    def make_writable(function, name, _error):
        os.chmod(name, stat.S_IWRITE)
        function(name)

    shutil.rmtree(path, onexc=make_writable)


def _script_record(dst: str, data: bytes, *, base: bytes | None = None) -> dict:
    return {"dst": dst, "src": ROWS[dst][0], "verbatim": True,
            "hash": _state_digest(data), "base_hash": _state_digest(data if base is None else base)}


def _add_script(project: Path, dst: str = SCRIPT, data: bytes | None = None, *,
                base: bytes | None = None, write: bool = True) -> Path:
    """Model a project that installed *dst* from an older Cairn."""
    data = _shipped_versions(dst)[-1] if data is None else data
    path = project / dst
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    _add_record(project, _script_record(dst, data, base=base))
    return path


def _rebuilt(project: Path, cache: bytes) -> bytes:
    """The text an install writes for a Markdown template: sized, then tokens."""
    lock = _lock(project)
    tokens = {str(k): str(v) for k, v in (lock.get("tokens") or {}).items()}
    axes = U._embedded_axes(lock.get("profile"))
    text = cache.decode("utf-8")
    text = C.strip_conditional_regions(text, axes) if axes else text
    return s.substitute_tokens(text, tokens).encode("utf-8")


def _add_markdown(project: Path, dst: str = NEXT_SESSION, *,
                  cache: bytes | None = None, file: bytes | None = None,
                  write_cache: bool = True, write_file: bool = True,
                  base_cache: str | None = None) -> tuple[Path, Path]:
    """Model a project that installed the Markdown file *dst* from an older Cairn."""
    cache = _shipped_versions(dst)[-1] if cache is None else cache
    file = _rebuilt(project, cache) if file is None else file
    cache_rel = f"dev/.cairn/base/{dst}"
    path, cache_path = project / dst, project / cache_rel
    if write_file:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(file)
    if write_cache:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(cache)
    record = {"dst": dst, "src": ROWS[dst][0], "verbatim": False,
              "hash": _state_digest(file), "base_hash": _state_digest(cache),
              "base_cache": base_cache or cache_rel}
    if dst in s._LIVING_STATE_DSTS:
        record["living_state"] = True
    _add_record(project, record)
    return path, cache_path


def _kind_names(report: str, label: str) -> list[str]:
    """The names a report line `<label>  N: a, b` carries; [] if there is none."""
    found = re.search(rf"^\s*{re.escape(label)}\s+\d+: (.*)$", report, re.M)
    return [] if found is None else [n.strip() for n in found.group(1).rstrip(".").split(",")]


def _flag(report: str, dst: str) -> str | None:
    found = re.search(rf"^\s*\[flag\] {re.escape(dst)}: (.*)$", report, re.M)
    return None if found is None else found.group(1)


def _tree_state(root: Path) -> dict[str, str]:
    """Every file and link under *root* (git's own folder included) with its bytes."""
    state: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        # Git's background maintenance creates this lock for a moment.
        if path.parent == root / ".git" / "objects" and path.suffix == ".lock":
            continue
        if path.is_symlink():
            state[rel] = "link->" + os.readlink(path)
        elif path.is_file():
            state[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            state[rel] = "dir"
    return state


def _step(capsys: pytest.CaptureFixture[str], project: Path, *flags: str,
          ) -> tuple[int, str, str]:
    return _retirement_command(capsys, project, "--remove-retired", *flags)


def _records(project: Path) -> dict[str, dict]:
    return {r["dst"]: r for r in _lock(project)["files"]}


def _old_project(project: Path) -> tuple[Path, Path]:
    """An untouched script and an untouched Markdown copy, committed."""
    script = _add_script(project, SCRIPT)
    markdown, _cache = _add_markdown(project, NEXT_SESSION)
    _commit_all(project)
    return script, markdown


def test_retired_file_replacements_are_installed():
    installed = {dst for _, dst, _ in s.install_manifest()}
    for _, old_path, _, _, replacement in C._RETIRED_INSTALLS:
        if replacement is not None:
            assert replacement.split()[0] in installed, (old_path, replacement)


def test_a_planted_record_for_a_plain_project_file_is_never_retired(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    analysis = project / "analysis.py"
    analysis.write_text("print('mine')\n", encoding="utf-8")
    _add_record(project, {
        "dst": "analysis.py", "src": "modules/default-on/nothing-here.py",
        "verbatim": True, "hash": _state_digest(analysis.read_bytes()),
        "base_hash": _state_digest(analysis.read_bytes())})
    # A record one letter off a real row, and one with another source, are not rows.
    other_case = SCRIPT.replace("scripts", "Scripts", 1)
    (project / other_case).parent.mkdir(exist_ok=True)
    (project / other_case).write_bytes(_shipped_versions(SCRIPT)[-1])
    _add_record(project, {**_script_record(SCRIPT, b"x"), "dst": other_case})
    other_source = {**_script_record(SCRIPT_2, b"y"), "src": ROWS[SCRIPT_2][0] + "x"}
    (project / SCRIPT_2).parent.mkdir(exist_ok=True)   # `Scripts/` above is this folder only on a case-insensitive disk
    (project / SCRIPT_2).write_bytes(_shipped_versions(SCRIPT_2)[-1])
    _add_record(project, other_source)
    _commit_all(project)
    code, out, _err = _retirement_command(capsys, project, "--plan")
    assert code == 0, out
    assert sorted(_kind_names(out, "removed-upstream")) == sorted(
        ["analysis.py", other_case, SCRIPT_2])
    assert "retired," not in out


def test_an_edit_after_init_lock_and_a_bare_finalize_is_kept(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    edited = _shipped_versions(SCRIPT)[-1] + b"# local change\n"
    # --init-lock records the disk as `hash` and a bare --finalize then copies it into
    # `base_hash`, so the record itself vouches for the edit.
    _add_script(project, data=edited)
    _commit_all(project)
    code, out, _err = _retirement_command(capsys, project, "--plan")
    assert code == 0, out
    assert _kind_names(out, "retired, kept") == [SCRIPT]
    assert _flag(out, SCRIPT) == MATCHES_NONE
    assert _kind_names(out, "retired, untouched") == []


def test_an_untouched_markdown_copy_is_untouched_an_added_line_matches_none_and_a_migrated_lockfile_cannot_tell(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    def judged(name: str, setup) -> tuple[str, str | None]:
        copy = tmp_path / name
        shutil.copytree(project, copy, symlinks=True)
        setup(copy)
        _commit_all(copy)
        code, out, _err = _retirement_command(capsys, copy, "--plan")
        assert code == 0, out
        for label in ("retired, untouched", "retired, kept", "retired, already deleted"):
            if _kind_names(out, label) == [NEXT_SESSION]:
                return label, _flag(out, NEXT_SESSION)
        raise AssertionError(out)

    assert judged("untouched", _add_markdown) == ("retired, untouched", None)

    def added_line(copy: Path) -> None:
        _add_markdown(copy, file=_rebuilt(copy, _shipped_versions(NEXT_SESSION)[-1]) + b"mine\n")
    assert judged("added", added_line) == ("retired, kept", MATCHES_NONE)

    def migrated(copy: Path) -> None:
        _add_markdown(copy)
        lock = _lock(copy)
        lock["migrated"] = True
        _write_project_lock(copy, lock)
    assert judged("migrated", migrated) == ("retired, kept", CANNOT_TELL)

    def cache_not_a_shipped_version(copy: Path) -> None:
        _add_markdown(copy, cache=b"# a cache nobody shipped\n")
    assert judged("unlisted-cache", cache_not_a_shipped_version) == ("retired, kept", CANNOT_TELL)

    def no_cache(copy: Path) -> None:
        _add_markdown(copy, write_cache=False)
    assert judged("no-cache", no_cache) == ("retired, kept", CANNOT_TELL)

    # A second Markdown row classifies on its own, as the first does.
    copy = tmp_path / "second-row"
    shutil.copytree(project, copy, symlinks=True)
    _add_markdown(copy, PLAIN_MARKDOWN)
    _commit_all(copy)
    code, out, _err = _retirement_command(capsys, copy, "--plan")
    assert code == 0 and _kind_names(out, "retired, untouched") == [PLAIN_MARKDOWN], out


def test_a_base_cache_another_record_also_names_is_cannot_tell(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_markdown(project)
    _add_record(project, {
        "dst": "docs/other.md", "src": "modules/default-on/nothing.md", "verbatim": False,
        "hash": _state_digest(b"x"), "base_hash": _state_digest(b"x"),
        "base_cache": f"dev/.cairn/base/{NEXT_SESSION}"})
    _commit_all(project)
    code, out, _err = _retirement_command(capsys, project, "--plan")
    assert code == 0, out
    assert _kind_names(out, "retired, kept") == [NEXT_SESSION]
    assert _flag(out, NEXT_SESSION) == CANNOT_TELL


def test_a_dangling_link_a_folder_and_a_linked_parent_are_blocked_not_gone(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    def blocked(name: str, setup) -> None:
        copy = tmp_path / name
        shutil.copytree(project, copy, symlinks=True)
        dst = setup(copy)
        _commit_all(copy)
        code, out, _err = _retirement_command(capsys, copy, "--plan")
        assert code == 0, out
        assert _kind_names(out, "retired, already deleted") == [], (name, out)
        assert _kind_names(out, "retired, kept") == [dst], (name, out)
        assert "link" in (_flag(out, dst) or ""), (name, out)

    def dangling(copy: Path) -> str:
        _add_script(copy, write=False)
        (copy / "scripts").mkdir(exist_ok=True)  # an older install's folder
        make_symlink(copy / SCRIPT, copy / "dev" / "nowhere")
        return SCRIPT

    def folder(copy: Path) -> str:
        _add_script(copy, write=False)
        (copy / "scripts").mkdir(exist_ok=True)  # an older install's folder
        (copy / SCRIPT).mkdir()
        return SCRIPT

    def linked_parent(copy: Path) -> str:
        dst = "scripts/_onboarding/cli.py"
        _add_script(copy, dst, write=False)
        (copy / "dev" / "real-folder").mkdir()
        (copy / "scripts").mkdir(exist_ok=True)  # an older install's folder
        make_symlink(copy / "scripts" / "_onboarding", copy / "dev" / "real-folder")
        return dst

    blocked("dangling", dangling)
    blocked("folder", folder)
    blocked("linked-parent", linked_parent)


def test_plan_names_each_retired_state_in_fixed_words(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(project, SCRIPT)                                    # untouched
    _add_markdown(project, NEXT_SESSION, write_file=False, write_cache=False)  # gone
    _add_script(project, SCRIPT_2, data=_shipped_versions(SCRIPT_2)[-1] + b"#\n",
                base=_shipped_versions(SCRIPT_2)[-1])               # matches none
    _add_markdown(project, PLAIN_MARKDOWN, cache=b"# unlisted\n")   # cannot tell
    _add_record(project, {                                          # not on the list
        "dst": "docs/old.md", "src": "modules/default-on/old.md", "verbatim": False,
        "hash": _state_digest(b"x"), "base_hash": _state_digest(b"x")})
    _commit_all(project)
    code, out, _err = _retirement_command(capsys, project, "--plan")
    assert code == 0, out
    assert _kind_names(out, "retired, untouched") == [SCRIPT]
    assert _kind_names(out, "retired, already deleted") == [NEXT_SESSION]
    assert sorted(_kind_names(out, "retired, kept")) == sorted([SCRIPT_2, PLAIN_MARKDOWN])
    assert _flag(out, SCRIPT_2) == MATCHES_NONE
    assert _flag(out, PLAIN_MARKDOWN) == CANNOT_TELL
    assert _flag(out, SCRIPT) is None and _flag(out, NEXT_SESSION) is None
    assert _kind_names(out, "removed-upstream") == ["docs/old.md"]
    assert "differs from every version" not in out


def test_plan_writes_nothing_and_a_folder_at_a_retired_name_does_not_crash_it(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(project, SCRIPT)
    _add_script(project, SCRIPT_2, write=False)
    (project / SCRIPT_2).mkdir()
    (project / SCRIPT_2 / "inner").write_text("x", encoding="utf-8")
    _add_markdown(project, NEXT_SESSION, write_file=False, write_cache=False)
    _commit_all(project)
    before = _tree_state(project)
    code, out, err = _retirement_command(capsys, project, "--plan")
    assert code == 0, (out, err)
    assert "Traceback" not in err
    assert _tree_state(project) == before
    assert _kind_names(out, "retired, kept") == [SCRIPT_2]


def test_an_uncommitted_or_ignored_copy_is_kept(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    def kept_words(copy: Path, dst: str = SCRIPT) -> tuple[str, str | None]:
        code, out, _err = _retirement_command(capsys, copy, "--plan")
        assert code == 0, out
        if dst in _kind_names(out, "retired, untouched"):
            return "retired, untouched", None
        assert dst in _kind_names(out, "retired, kept"), out
        return "retired, kept", _flag(out, dst)

    # Control: committed and untouched.
    _add_script(project)
    _commit_all(project)
    assert kept_words(project) == ("retired, untouched", None)
    # Untracked: never committed.
    other = project.parent / "untracked"
    shutil.copytree(project, other, symlinks=True)
    _retirement_git(other, "rm", "-q", "--cached", SCRIPT)
    _retirement_git(other, "commit", "-q", "-m", "stop tracking the file")
    assert (other / SCRIPT).is_file()
    assert kept_words(other) == ("retired, kept", CANNOT_TELL)
    # Ignored.
    ignored = project.parent / "ignored"
    shutil.copytree(project, ignored, symlinks=True)
    _retirement_git(ignored, "rm", "-q", "--cached", SCRIPT)
    with (ignored / ".gitignore").open("a", encoding="utf-8") as stream:
        stream.write(f"\n{SCRIPT}\n")
    _commit_all(ignored)
    assert kept_words(ignored) == ("retired, kept", CANNOT_TELL)
    # The last commit holds another version of the file than the disk does.
    changed = project.parent / "committed-edit"
    shutil.copytree(project, changed, symlinks=True)
    (changed / SCRIPT).write_bytes(_shipped_versions(SCRIPT)[0])
    _commit_all(changed)
    (changed / SCRIPT).write_bytes(_shipped_versions(SCRIPT)[-1])
    assert kept_words(changed) == ("retired, kept", CANNOT_TELL)
    # A Markdown copy whose cached template was never committed.
    markdown = project.parent / "markdown-cache"
    shutil.copytree(project, markdown, symlinks=True)
    _add_markdown(markdown)
    _commit_all(markdown)
    assert kept_words(markdown, NEXT_SESSION) == ("retired, untouched", None)
    _retirement_git(markdown, "rm", "-q", "--cached", f"dev/.cairn/base/{NEXT_SESSION}")
    _retirement_git(markdown, "commit", "-q", "-m", "stop tracking the cached template")
    assert kept_words(markdown, NEXT_SESSION) == ("retired, kept", CANNOT_TELL)
    # No git at all.
    no_git = project.parent / "no-git"
    shutil.copytree(project, no_git, symlinks=True)
    _remove_git_folder(no_git / ".git")
    assert kept_words(no_git) == ("retired, kept", CANNOT_TELL)


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0,
                    reason="a read-only folder stops a removal only for a non-root user on POSIX")
@pytest.mark.native("posix")
def test_a_folder_that_will_not_let_the_file_go_keeps_its_record(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    nested = _add_script(project, "scripts/_onboarding/cli.py")
    _commit_all(project)
    nested.parent.chmod(0o555)
    try:
        code, out, _err = _step(capsys, project)
    finally:
        nested.parent.chmod(0o755)
    assert code == 0, out
    assert nested.is_file() and "scripts/_onboarding/cli.py" in _records(project)


def test_remove_retired_refuses_to_and_force_with_exit_2(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    script, markdown = _old_project(project)
    before = _tree_state(project)
    for flags in (("--to", "v0.3.0"), ("--force",)):
        code, out, err = _step(capsys, project, *flags)
        assert code == 2, (flags, out, err)
        assert _tree_state(project) == before
    code, _out, err = _retirement_command(capsys, project, "--remove-retired", "--plan")
    assert code == 2 and "mutually exclusive" in err


def test_the_step_with_nothing_to_do_exits_0_and_writes_nothing(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    before = _tree_state(project)
    code, out, _err = _step(capsys, project)
    assert code == 0 and "nothing" in out.lower(), out
    assert _tree_state(project) == before


def test_a_kept_file_is_not_an_error_and_is_named_in_fixed_words(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(project, SCRIPT, data=_shipped_versions(SCRIPT)[-1] + b"# mine\n")
    _add_script(project, SCRIPT_2)
    (project / "scripts" / "_onboarding").mkdir()
    _add_script(project, "scripts/_onboarding/cli.py", write=False)
    (project / "scripts" / "_onboarding" / "cli.py").mkdir()
    _commit_all(project)
    code, out, _err = _step(capsys, project)
    assert code == 0, out
    assert re.search(rf"kept\s+{re.escape(SCRIPT)}: {re.escape(MATCHES_NONE)}", out), out
    assert re.search(r"kept\s+scripts/_onboarding/cli.py: a link, a folder", out), out
    assert {SCRIPT, "scripts/_onboarding/cli.py"} <= set(_records(project))
    assert SCRIPT_2 not in _records(project)
    assert (project / SCRIPT).is_file()


def test_remove_retired_refuses_a_linked_profile_and_reads_nothing(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _old_project(project)
    outside = tmp_path / "outside-profile.yml"
    outside.write_text("project_name: elsewhere\n", encoding="utf-8")
    profile = project / "dev" / ".cairn" / "profile.yml"
    profile.unlink(missing_ok=True)
    make_symlink(profile, outside)
    before = _tree_state(project)
    code, out, err = _step(capsys, project)
    assert code == 2, (out, err)
    assert "link" in err
    assert _tree_state(project) == before


def test_an_uncommitted_or_ignored_copy_is_kept_by_the_step_too(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(project, SCRIPT)
    _add_script(project, SCRIPT_2, data=_shipped_versions(SCRIPT_2)[0])
    _commit_all(project)
    # SCRIPT: no longer tracked. SCRIPT_2: the commit holds an earlier shipped version.
    _retirement_git(project, "rm", "-q", "--cached", SCRIPT)
    _retirement_git(project, "commit", "-q", "-m", "stop tracking")
    (project / SCRIPT_2).write_bytes(_shipped_versions(SCRIPT_2)[-1])
    code, out, _err = _step(capsys, project)
    assert code == 0, out
    assert (project / SCRIPT).is_file() and (project / SCRIPT_2).is_file()
    assert {SCRIPT, SCRIPT_2} <= set(_records(project))
    for dst in (SCRIPT, SCRIPT_2):
        assert re.search(rf"kept\s+{re.escape(dst)}: {re.escape(CANNOT_TELL)}", out), out


def test_a_subfolder_project_keeps_an_edited_tracked_file(
    tmp_path: Path, pristine_ledger_install: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    repo = tmp_path / "repo"
    sub = repo / "inner"
    shutil.copytree(pristine_ledger_install, sub, symlinks=True)
    _remove_git_folder(sub / ".git")
    _retirement_git(repo, "init", "-q", "-b", "main")
    _add_script(sub, SCRIPT)
    _add_script(sub, SCRIPT_2)
    _commit_all(repo)
    # SCRIPT_2: a later shipped version on disk, the earlier one committed.
    (sub / SCRIPT_2).write_bytes(_shipped_versions(SCRIPT_2)[0])
    _commit_all(repo)
    (sub / SCRIPT_2).write_bytes(_shipped_versions(SCRIPT_2)[-1])
    code, out, _err = _step(capsys, sub)
    assert code == 0, out
    assert not (sub / SCRIPT).exists(), "the committed, untouched copy goes, judged by project names"
    assert (sub / SCRIPT_2).is_file() and SCRIPT_2 in _records(sub)


# Additional retirement controls and historical inputs


RETIRED_FIXTURE_PROFILE = (
    "project_name: RetiredFilesTest\n"
    "test_command: pytest\n"
    "python_package: retired_test\n"
    "preset: solo-greenfield\n"
)


RULES = "RULES.md"


def _commit_retirement_state(retirement_project: Path, message: str = "state") -> None:
    _retirement_git(retirement_project, "add", "-A")
    _retirement_git(retirement_project, "commit", "-q", "--allow-empty", "-m", message)


@pytest.fixture(scope="session")
def _pristine_retirement_install(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A fresh install of this Cairn, committed in git; tests copy it."""
    base = tmp_path_factory.mktemp("pristine")
    target = base / "project"
    target.mkdir()
    profile = base / "profile.yml"
    profile.write_text(RETIRED_FIXTURE_PROFILE, encoding="utf-8")
    assert s.main(["--config", str(profile), "--target", str(target),
                   "--cairn-root", str(ROOT), "--allow-dev"]) == 0
    _retirement_git(target, "init", "-q", "-b", "main")
    _commit_retirement_state(target, "install")
    return target


@pytest.fixture
def retirement_project(_pristine_retirement_install: Path, tmp_path: Path) -> Path:
    copy = tmp_path / "project"
    shutil.copytree(_pristine_retirement_install, copy, symlinks=True)
    return copy


def _spy(path: Path, marker: Path) -> str:
    path.write_text(f"#!/bin/sh\necho ran >> '{marker}'\nexit 1\n", encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def _swap_for_link_after_the_decision(
    monkeypatch: pytest.MonkeyPatch, retirement_project: Path, folder: str, outside: Path,
) -> None:
    """After the step has decided what to remove, put a link where *folder* was."""
    real = U._classify_retired_records
    swapped = False

    def decide_then_swap(*args: object, **kwargs: object) -> list:
        nonlocal swapped
        decided = real(*args, **kwargs)
        if not kwargs.get("git_gate") or swapped:
            return decided
        swapped = True
        moved = retirement_project / (folder + "-moved")
        os.rename(retirement_project / folder, moved)
        make_symlink(retirement_project / folder, outside, target_is_directory=True)
        return decided

    monkeypatch.setattr(U, "_classify_retired_records", decide_then_swap)


def _finalize_retirement(capsys: pytest.CaptureFixture[str], retirement_project: Path, *flags: str,
              ) -> tuple[int, str, str]:
    return _retirement_command(capsys, retirement_project, "--finalize", *flags)


def _swap_inside_the_guard_after_the_decision(
    monkeypatch: pytest.MonkeyPatch, retirement_project: Path, watched: Path, folder: str,
    outside: Path,
) -> list[bool]:
    """After the step has decided, the first containment check of *watched* is
    followed by a swap of *folder* for a link to *outside*.

    The check is patched where the leaf calls it and where the step module
    calls it, so a removal that runs its own check by path is caught as well."""
    real_guard = SEC._assert_safe_write
    real_decide = U._classify_retired_records
    state = {"armed": False}
    swapped: list[bool] = []

    def guard(dst: Path, target: Path) -> None:
        real_guard(dst, target)
        if state["armed"] and not swapped and Path(dst) == watched:
            swapped.append(True)
            os.rename(retirement_project / folder, retirement_project / (folder + "-moved"))
            make_symlink(retirement_project / folder, outside, target_is_directory=True)

    def decide(*args: object, **kwargs: object) -> list:
        decided = real_decide(*args, **kwargs)
        state["armed"] = True
        return decided

    monkeypatch.setattr(SEC, "_assert_safe_write", guard)
    monkeypatch.setattr(U, "_assert_safe_write", guard)
    monkeypatch.setattr(U, "_classify_retired_records", decide)
    return swapped


def test_plan_to_an_older_ref_never_labels_a_shipped_file_retired(
    retirement_project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    notice = ("core/NOTICE.md", "NOTICE.md")
    assert (ROOT / "templates" / notice[0]).is_file()
    old = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"v0.3.0:templates/{notice[0]}"],
                         capture_output=True)
    if old.returncode == 0:
        pytest.skip("v0.3.0 shipped NOTICE.md; the control needs a ref without it")
    # A list row for a template that the running tree still ships is not retired,
    # whatever an older ref says.
    monkeypatch.setattr(U, "_RETIRED_INSTALLS", (
        (notice[0], notice[1], False, ((hashlib.sha256(b"x").hexdigest(), "a" * 40, "b" * 40),), None),
        *C._RETIRED_INSTALLS))
    code, out, _err = _retirement_command(capsys, retirement_project, "--plan", "--to", "v0.3.0")
    assert code == 0, out
    assert "NOTICE.md" in _kind_names(out, "removed-upstream"), out
    assert "retired," not in out


def test_directory_at_retired_destination_does_not_block_other_apply(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(retirement_project, SCRIPT)
    _add_script(retirement_project, SCRIPT_2, write=False)
    retired_dir = retirement_project / SCRIPT_2
    retired_dir.mkdir()
    (retired_dir / "adopter-data").write_bytes(b"preserve retired directory")
    _commit_retirement_state(retirement_project)
    lock_before = _lock(retirement_project)
    data_before = (retired_dir / "adopter-data").read_bytes()

    for flag in ("--stage", "--apply"):
        code, out, err = _retirement_command(capsys, retirement_project, flag)
        assert code == 0, (flag, out, err)
        assert "Traceback" not in err

    assert (retired_dir / "adopter-data").read_bytes() == data_before
    retired_before = {r["dst"]: r for r in lock_before["files"]
                      if r["dst"] == SCRIPT_2}
    retired_after = {r["dst"]: r for r in _lock(retirement_project)["files"]
                     if r["dst"] == SCRIPT_2}
    assert retired_after == retired_before


def test_an_untouched_copy_of_the_old_graph_runner_is_removed_and_an_edited_one_stays(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    """``dev/tools/test_graph_run.py`` (v0.9.0 to v0.10.1) is now ``test_graph.py`` and
    the ``_test_graph`` package, so an unedited copy goes; an edited copy of another
    old graph file stays."""
    runner, roster = "dev/tools/test_graph_run.py", "dev/tools/test_graph_roster.py"
    script = _add_script(retirement_project, runner)
    edited = _add_script(retirement_project, roster)
    edited.write_bytes(edited.read_bytes() + b"# mine\n")
    _commit_retirement_state(retirement_project)
    code, out, err = _step(capsys, retirement_project)
    assert code == 0, (out, err)
    assert not script.exists() and runner not in _records(retirement_project)
    assert edited.is_file() and roster in _records(retirement_project)
    assert re.search(rf"kept\s+{re.escape(roster)}", out), out


@pytest.mark.parametrize("runner", [
    "scripts/content_scan_runner.py",  # v0.3.0 to v0.7.0, the oldest layout the list carries
    "dev/tools/content_scan_runner.py",  # v0.8.0 to v0.10.1
])
def test_an_untouched_content_scan_runner_is_removed_and_an_edited_one_is_kept_and_named(
    retirement_project: Path, capsys: pytest.CaptureFixture[str], runner: str,
) -> None:
    """The self-audit moved into ``content_scan.py --audit``, so an unedited
    runner from any release goes with its lock record; one the project edited is
    kept, named, and keeps its lock record, and the upgrade goes on (nothing
    loads the old runner any more)."""
    versions = _shipped_versions(runner)
    script = _add_script(retirement_project, runner, versions[0])
    _commit_retirement_state(retirement_project)
    code, out, err = _step(capsys, retirement_project)
    assert code == 0, (out, err)
    assert not script.exists() and runner not in _records(retirement_project)
    assert verify(retirement_project) == 0

    script = _add_script(retirement_project, runner, versions[-1] + b"# mine\n", base=versions[-1])
    _commit_retirement_state(retirement_project)
    code, out, err = _step(capsys, retirement_project)
    assert code == 0, (out, err)
    assert script.is_file() and script.read_bytes().endswith(b"# mine\n")
    assert runner in _records(retirement_project)
    assert re.search(rf"kept\s+{re.escape(runner)}", out), out
    code, out, err = _retirement_command(capsys, retirement_project, "--plan")
    assert code == 0, (out, err)


def test_an_untouched_markdown_copy_goes_with_its_cache_and_a_gone_one_removes_a_leftover_cache(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    markdown, cache = _add_markdown(retirement_project, NEXT_SESSION)
    _gone_file, leftover = _add_markdown(retirement_project, PLAIN_MARKDOWN, write_file=False)
    _commit_retirement_state(retirement_project)
    code, out, err = _step(capsys, retirement_project)
    assert code == 0, (out, err)
    assert not markdown.exists() and not cache.exists()
    assert not leftover.exists(), "the cached template of an already deleted file went too"
    records = _records(retirement_project)
    assert NEXT_SESSION not in records and PLAIN_MARKDOWN not in records
    assert verify(retirement_project) == 0


@pytest.mark.parametrize("state,reason", [
    ("one-byte-edit", MATCHES_NONE),
    ("missing-cache", CANNOT_TELL),
    ("migrated-lock", CANNOT_TELL),
    ("link", "a link, a folder"),
    ("folder", "a link, a folder"),
])
def test_remove_retired_keeps_rules_without_proof_that_it_can_delete_them(
    retirement_project: Path, capsys: pytest.CaptureFixture[str], state: str, reason: str,
) -> None:
    raw = _shipped_versions(RULES)[-1]
    expected = _rebuilt(retirement_project, raw)
    if state == "one-byte-edit":
        assert expected.startswith(b"#")
        expected = b"!" + expected[1:]
    path, cache = _add_markdown(
        retirement_project, RULES, cache=raw, file=expected, write_cache=state != "missing-cache",
        write_file=state not in ("link", "folder"),
    )
    if state == "migrated-lock":
        lock = _lock(retirement_project)
        lock["migrated"] = True
        _write_project_lock(retirement_project, lock)
    sentinel = retirement_project / "dev/rule-sentinel.md"
    if state == "link":
        make_symlink(path, sentinel)  # The note must find even a dangling link.
    if state == "folder":
        path.mkdir()
        sentinel = path / "rule-sentinel.md"
        sentinel.write_bytes(b"Private rule bytes.\n")
    _commit_retirement_state(retirement_project)
    before = _records(retirement_project)[RULES]

    code, out, err = _retirement_command(capsys, retirement_project, "--plan")
    assert code == 0, (out, err)
    assert _kind_names(out, "retired, kept") == [RULES]
    assert reason in (_flag(out, RULES) or "")
    assert "Cairn no longer reads RULES.md." in out
    code, out, err = _step(capsys, retirement_project)
    assert code == 0, (out, err)
    assert re.search(rf"kept\s+{re.escape(RULES)}: {re.escape(reason)}", out), out
    assert _records(retirement_project)[RULES] == before
    if state != "missing-cache":
        assert cache.read_bytes() == raw
    if state == "link":
        assert path.is_symlink() and not sentinel.exists()
    elif state == "folder":
        assert sentinel.read_bytes() == b"Private rule bytes.\n"
    else:
        assert path.read_bytes() == expected
        assert verify(retirement_project) == 0


def test_remove_retired_leaves_an_unrecorded_rules_copy_alone(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    path = retirement_project / RULES
    expected = _rebuilt(retirement_project, _shipped_versions(RULES)[-1])
    path.write_bytes(expected)
    _commit_retirement_state(retirement_project)
    code, out, err = _retirement_command(capsys, retirement_project, "--plan")
    assert code == 0, (out, err)
    assert "Cairn no longer reads RULES.md." in out
    assert _kind_names(out, "retired, untouched") == []
    assert _step(capsys, retirement_project)[0] == 0
    assert path.read_bytes() == expected
    assert RULES not in _records(retirement_project)


@pytest.mark.parametrize("action,cache_remains", [
    ("--remove-retired", False), ("--finalize", True),
])
def test_clear_a_deleted_rules_record(
    retirement_project: Path, capsys: pytest.CaptureFixture[str], action: str, cache_remains: bool,
) -> None:
    _path, cache = _add_markdown(retirement_project, RULES, write_file=False)
    _commit_retirement_state(retirement_project)
    code, out, err = _retirement_command(capsys, retirement_project, "--plan")
    assert code == 0, (out, err)
    assert _kind_names(out, "retired, already deleted") == [RULES]

    code, out, err = _retirement_command(capsys, retirement_project, action)
    assert code == 0, (out, err)
    assert cache.exists() == cache_remains
    assert RULES not in _records(retirement_project)
    code, out, err = _retirement_command(capsys, retirement_project, "--plan")
    assert code == 0, (out, err)
    assert RULES not in out


def test_base_cache_pointed_at_another_file_removes_nothing(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    other = retirement_project / "dev" / "my-notes.md"
    other.write_bytes(_shipped_versions(NEXT_SESSION)[-1])
    markdown, cache = _add_markdown(retirement_project, NEXT_SESSION, base_cache="dev/my-notes.md")
    assert cache.is_file(), "the row's own cache is there too"
    _commit_retirement_state(retirement_project)
    before = _tree_state(retirement_project)
    code, out, _err = _step(capsys, retirement_project)
    assert code == 0, out
    assert _tree_state(retirement_project) == before
    assert NEXT_SESSION in _records(retirement_project)
    assert re.search(rf"kept\s+{re.escape(NEXT_SESSION)}: {re.escape(CANNOT_TELL)}", out), out


# Declared exception (internal hook): Hook: SEC.os.unlink patched to a silent no-op; no public route makes unlink succeed without removing the file.
def test_a_record_is_cleared_only_after_absence_is_confirmed(
    retirement_project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    script = _add_script(retirement_project, SCRIPT)
    _commit_retirement_state(retirement_project)

    def does_nothing(*_args: object, **_kwargs: object) -> None:
        return None

    with monkeypatch.context() as patch:
        patch.setattr(SEC.os, "unlink", does_nothing)
        patch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) | {does_nothing})
        code, out, _err = _step(capsys, retirement_project)
    assert code == 0, out
    assert script.is_file(), "the removal did nothing, so the file is still there"
    assert SCRIPT in _records(retirement_project), "a record was cleared for a file that is still there"
    assert re.search(rf"kept\s+{re.escape(SCRIPT)}", out), out
    # Control: the same project, nothing patched.
    code, out, _err = _step(capsys, retirement_project)
    assert code == 0 and not script.exists() and SCRIPT not in _records(retirement_project)


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
def test_access_denied_confirmation_cannot_clear_a_retired_record(
    retirement_project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    script = _add_script(retirement_project, SCRIPT)
    _commit_retirement_state(retirement_project)
    attempted_unlink: list[bool] = []
    real_unlink = os.unlink
    unlink_attempted = False

    def denied_unlink(path, *args, **kwargs):
        nonlocal unlink_attempted
        if Path(path) == script:
            attempted_unlink.append(True)
            unlink_attempted = True
            raise PermissionError("injected unlink EACCES")
        return real_unlink(path, *args, **kwargs)

    real_lstat = os.lstat

    def denied_lstat(path_arg):
        if unlink_attempted and Path(path_arg) == script:
            confirmation_seen.append(True)
            raise PermissionError("injected confirmation lstat EACCES")
        return real_lstat(path_arg)

    confirmation_seen: list[bool] = []

    monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) - {os.rmdir})
    monkeypatch.setattr(os, "unlink", denied_unlink)
    monkeypatch.setattr(os, "lstat", denied_lstat)
    code, out, err = _step(capsys, retirement_project)

    assert attempted_unlink, "the by-path unlink attempt must be reached"
    assert confirmation_seen, "the post-unlink confirmation lstat must be reached"
    assert code == 0, (out, err)
    assert script.is_file(), "the injected EACCES must leave the destination in place"
    assert SCRIPT in _records(retirement_project), "an inaccessible destination cannot clear its record"


def test_a_cached_template_that_will_not_go_keeps_the_record_so_a_rerun_finishes(
    retirement_project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    markdown, cache = _add_markdown(retirement_project, NEXT_SESSION)
    _commit_retirement_state(retirement_project)
    real = SEC._remove_unchanged_file

    def refuse_the_cache(path: Path, target: Path, expected: bytes | None, **kw: object) -> bool:
        if Path(path) == cache:
            return False
        return real(path, target, expected, **kw)

    monkeypatch.setattr(U, "_remove_unchanged_file", refuse_the_cache)
    code, out, _err = _step(capsys, retirement_project)
    assert code == 0, out
    assert not markdown.exists() and cache.is_file()
    assert NEXT_SESSION in _records(retirement_project)
    monkeypatch.undo()
    code, out, _err = _step(capsys, retirement_project)
    assert code == 0, out
    assert not cache.exists() and NEXT_SESSION not in _records(retirement_project)


@pytest.mark.skipif(shutil.which("git") is None, reason="needs a real git")
def test_a_replace_ref_cannot_make_an_edited_committed_copy_look_shipped(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    shipped = _shipped_versions(SCRIPT)[-1]
    _add_script(retirement_project, SCRIPT)
    _add_script(retirement_project, SCRIPT_2)
    (retirement_project / SCRIPT).write_bytes(shipped + b"# a local edit\n")
    _commit_retirement_state(retirement_project)
    # The last commit holds an edit of SCRIPT; the working file shows the shipped bytes.
    (retirement_project / SCRIPT).write_bytes(shipped)
    edited_blob = _retirement_git(retirement_project, "rev-parse", f"HEAD:{SCRIPT}")
    shipped_blob = subprocess.run(
        ["git", "-C", str(retirement_project), "hash-object", "-w", "--stdin"],
        input=shipped, capture_output=True, check=True,
    ).stdout.decode().strip()
    _retirement_git(retirement_project, "replace", edited_blob, shipped_blob)
    through_the_ref = subprocess.run(
        ["git", "-C", str(retirement_project), "cat-file", "blob", f"HEAD:{SCRIPT}"],
        capture_output=True, check=True,
    ).stdout
    assert through_the_ref == shipped, "control: git itself must show the replaced bytes"
    code, out, err = _step(capsys, retirement_project)
    assert code == 0, (out, err)
    assert (retirement_project / SCRIPT).read_bytes() == shipped and SCRIPT in _records(retirement_project)
    assert not (retirement_project / SCRIPT_2).exists(), "control: an untouched committed copy still goes"


@posix_only
@pytest.mark.native("posix")
def test_git_config_programs_never_run_during_plan_or_the_step(
    retirement_project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    marker = tmp_path / "ran.txt"
    spy = _spy(tmp_path / "spy.sh", marker)
    _add_script(retirement_project, SCRIPT)
    _commit_retirement_state(retirement_project)
    _retirement_git(retirement_project, "config", "core.fsmonitor", spy)
    _retirement_git(retirement_project, "config", "filter.spy.clean", spy)
    _retirement_git(retirement_project, "config", "filter.spy.smudge", spy)
    _retirement_git(retirement_project, "config", "core.sshCommand", spy)
    (retirement_project / ".gitattributes").write_text(f"{SCRIPT} filter=spy\n", encoding="utf-8")
    for flags in (("--plan",), ("--finalize",), ("--remove-retired",)):
        code, out, err = _retirement_command(capsys, retirement_project, *flags)
        assert code == 0, (flags, out, err)
    assert not marker.exists(), "a program named in the project's git settings ran"
    assert not (retirement_project / SCRIPT).exists(), "control: the untouched copy still went"


@posix_only
@pytest.mark.native("posix")
def test_a_blobless_clone_with_an_upload_pack_program_runs_none_and_keeps_the_copy(
    tmp_path: Path, _pristine_retirement_install: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    origin = tmp_path / "origin"
    shutil.copytree(_pristine_retirement_install, origin, symlinks=True)
    _add_script(origin, SCRIPT)
    _commit_retirement_state(origin)
    _retirement_git(origin, "config", "uploadpack.allowFilter", "true")
    _retirement_git(origin, "config", "uploadpack.allowAnySHA1InWant", "true")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", "--no-checkout", "--filter=blob:none",
                    f"file://{origin}", str(clone)], check=True, capture_output=True)
    for path in origin.rglob("*"):
        rel = path.relative_to(origin)
        if rel.parts[0] == ".git" or not path.is_file():
            continue
        (clone / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, clone / rel)
    marker = tmp_path / "ran.txt"
    _retirement_git(clone, "config", "remote.origin.uploadpack", _spy(tmp_path / "spy.sh", marker))
    lazy_off = {**os.environ, "GIT_NO_LAZY_FETCH": "1"}
    assert subprocess.run(
        ["git", "-C", str(clone), "cat-file", "-e", "HEAD:" + SCRIPT],
        env=lazy_off, capture_output=True).returncode != 0, "the blob must be missing here"
    for flags in (("--plan",), ("--remove-retired",)):
        code, out, err = _retirement_command(capsys, clone, *flags)
        assert code == 0, (flags, out, err)
    assert not marker.exists(), "the upload-pack program ran"
    assert (clone / SCRIPT).is_file() and SCRIPT in _records(clone)


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.parametrize("site", ["the file", "a copy's cached template", "a leftover cached template"])
def test_a_folder_swapped_for_a_link_after_the_decision_leaves_the_outside_copy(
    retirement_project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], site: str,
) -> None:
    outside = tmp_path / "outside"
    if site == "the file":
        dst = "scripts/_onboarding/cli.py"
        _add_script(retirement_project, dst)
        folder = "scripts/_onboarding"
        (outside).mkdir()
        (outside / "cli.py").write_bytes(_shipped_versions(dst)[-1])
        victims = [outside / "cli.py"]
    else:
        cache_dst = NEXT_SESSION if site == "a copy's cached template" else PLAIN_MARKDOWN
        _add_markdown(retirement_project, cache_dst, write_file=(site == "a copy's cached template"))
        folder = "dev/.cairn/base"
        (outside / "dev" / "modules").mkdir(parents=True)
        for rel in (NEXT_SESSION, PLAIN_MARKDOWN):
            (outside / rel).write_bytes(_shipped_versions(rel)[-1])
        victims = [outside / cache_dst]
    _commit_retirement_state(retirement_project)
    _swap_for_link_after_the_decision(monkeypatch, retirement_project, folder, outside)
    code, out, err = _step(capsys, retirement_project)
    assert code in (0, 2), (out, err)
    for victim in victims:
        assert victim.is_file(), f"{victim} outside the project was removed"


@pytest.mark.parametrize("base_links_to", ["outside", "inside"])
def test_a_linked_base_cache_folder_removes_nothing_outside_the_project(
    retirement_project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], base_links_to: str,
) -> None:
    outside = tmp_path / "outside"
    for rel in (NEXT_SESSION, PLAIN_MARKDOWN):
        (outside / rel).parent.mkdir(parents=True, exist_ok=True)
        (outside / rel).write_bytes(_shipped_versions(rel)[-1])
    # An untouched copy whose record names the row's cache, and a deleted file whose
    # record names none; both find a linked folder where the cache folder should be.
    _add_markdown(retirement_project, NEXT_SESSION, write_cache=False)
    _add_markdown(retirement_project, PLAIN_MARKDOWN, write_file=False, write_cache=False)
    lock = _lock(retirement_project)
    for rec in lock["files"]:
        if rec["dst"] == PLAIN_MARKDOWN:
            rec.pop("base_cache")
    _write_project_lock(retirement_project, lock)
    base = retirement_project / "dev" / ".cairn" / "base"
    shutil.rmtree(base, ignore_errors=True)
    if base_links_to == "outside":
        make_symlink(base, outside, target_is_directory=True)
        expect_refused = True
    else:
        real = retirement_project / "dev" / "real-base"
        shutil.copytree(outside, real)
        make_symlink(base, real, target_is_directory=True)
        expect_refused = False
    _retirement_git(retirement_project, "add", "-A", "-f")
    _retirement_git(retirement_project, "commit", "-q", "--allow-empty", "-m", "state")
    before = _tree_state(outside)
    before_inside = _tree_state(retirement_project / "dev" / "real-base") if not expect_refused else {}
    code, out, err = _step(capsys, retirement_project)
    assert _tree_state(outside) == before
    if expect_refused:
        assert code == 2, (out, err)
        assert NEXT_SESSION in _records(retirement_project)
        return
    assert code == 0, (out, err)
    assert _tree_state(retirement_project / "dev" / "real-base") == before_inside, "a cache behind a link was removed"
    assert (retirement_project / NEXT_SESSION).is_file() and NEXT_SESSION in _records(retirement_project)
    assert re.search(rf"kept\s+{re.escape(NEXT_SESSION)}: {re.escape(CANNOT_TELL)}", out), out


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
def test_a_name_that_is_taken_after_the_decision_keeps_its_record(
    retirement_project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(retirement_project, SCRIPT, write=False)
    _commit_retirement_state(retirement_project)
    real = U._classify_retired_records

    def decide_then_a_file_appears(*args: object, **kwargs: object) -> list:
        decided = real(*args, **kwargs)
        (retirement_project / SCRIPT).parent.mkdir(exist_ok=True)
        (retirement_project / SCRIPT).write_bytes(b"new work\n")
        return decided

    monkeypatch.setattr(U, "_classify_retired_records", decide_then_a_file_appears)
    code, out, _err = _step(capsys, retirement_project)
    assert code == 0, out
    assert (retirement_project / SCRIPT).read_bytes() == b"new work\n"
    assert SCRIPT in _records(retirement_project)


def test_a_blocked_name_still_refuses_bare_finalize_with_exit_1(
    retirement_project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    def refused(name: str, setup) -> None:
        copy = tmp_path / name
        shutil.copytree(retirement_project, copy, symlinks=True)
        dst = setup(copy)
        _commit_retirement_state(copy)
        code, _out, err = _finalize_retirement(capsys, copy)
        assert code == 1, (name, err)
        assert dst in err and dst in _records(copy), name
        assert "a link, a folder or another non-file is in the way" in err, (name, err)

    def dangling(copy: Path) -> str:
        _add_script(copy, write=False)
        (copy / "scripts").mkdir(exist_ok=True)  # an older install's folder
        make_symlink(copy / SCRIPT, copy / "dev" / "nowhere")
        return SCRIPT

    def folder(copy: Path) -> str:
        _add_script(copy, write=False)
        (copy / "scripts").mkdir(exist_ok=True)  # an older install's folder
        (copy / SCRIPT).mkdir()
        return SCRIPT

    def linked_parent(copy: Path) -> str:
        dst = "scripts/_onboarding/cli.py"
        _add_script(copy, dst)
        (copy / "dev" / "real-folder").mkdir()
        shutil.move(str(copy / "scripts" / "_onboarding"), str(copy / "dev" / "real-folder" / "x"))
        make_symlink(copy / "scripts" / "_onboarding", copy / "dev" / "real-folder" / "x")
        return dst

    refused("dangling", dangling)
    refused("folder", folder)
    refused("linked-parent", linked_parent)


def test_a_missing_unlisted_file_and_a_deleted_shipped_file_still_refuse(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    mine = retirement_project / "analysis.py"
    mine.write_text("print('mine')\n", encoding="utf-8", newline="\n")
    _add_record(retirement_project, {
        "dst": "analysis.py", "src": "modules/default-on/nothing-here.py", "verbatim": True,
        "hash": _state_digest(mine.read_bytes()), "base_hash": _state_digest(mine.read_bytes())})
    _commit_retirement_state(retirement_project)
    mine.unlink()
    code, _out, err = _finalize_retirement(capsys, retirement_project)
    assert code == 1 and "analysis.py" in err
    assert "analysis.py" in _records(retirement_project)
    mine.write_text("print('mine')\n", encoding="utf-8", newline="\n")
    (retirement_project / "NOTICE.md").unlink()
    _commit_retirement_state(retirement_project)
    code, _out, err = _finalize_retirement(capsys, retirement_project)
    assert code == 1 and "NOTICE.md" in err
    assert "NOTICE.md" in _records(retirement_project)


@pytest.mark.parametrize("force", [(), ("--force",)])
def test_a_copy_that_matches_none_or_cannot_be_shown_unchanged_is_skipped_by_bare_and_force_finalize(
    retirement_project: Path, capsys: pytest.CaptureFixture[str], force: tuple[str, ...],
) -> None:
    shipped = _shipped_versions(SCRIPT)[-1]
    edited = _add_script(retirement_project, SCRIPT, data=shipped + b"# mine\n", base=shipped)
    _add_markdown(retirement_project, PLAIN_MARKDOWN, cache=b"# a cache nobody shipped\n")
    fine = _add_script(retirement_project, SCRIPT_2)
    lock = _lock(retirement_project)
    next(r for r in lock["files"] if r["dst"] == SCRIPT_2)["hash"] = _state_digest(b"stale")
    _write_project_lock(retirement_project, lock)
    _commit_retirement_state(retirement_project)
    before = _records(retirement_project)
    code, out, err = _finalize_retirement(capsys, retirement_project, *force)
    assert code == 0, (out, err)
    after = _records(retirement_project)
    assert after[SCRIPT]["hash"] == before[SCRIPT]["hash"], "an edited retired copy was recorded"
    assert after[PLAIN_MARKDOWN]["hash"] == before[PLAIN_MARKDOWN]["hash"]
    assert after[SCRIPT_2]["hash"] == _state_digest(fine.read_bytes()), "an untouched copy is recorded as today"
    assert re.search(rf"{re.escape(SCRIPT)}: {re.escape(MATCHES_NONE)}", out), out
    assert re.search(rf"{re.escape(PLAIN_MARKDOWN)}: {re.escape(CANNOT_TELL)}", out), out
    assert "now attests this tree" not in out, "the closing line must not claim that"
    assert re.search(r"2 retired .*not recorded", out), out
    assert edited.is_file()


def test_an_edited_living_state_copy_is_neither_counted_nor_recorded(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    agreement = "dev/collaboration_agreement.md"
    _add_markdown(retirement_project, agreement, file=b"# Project-owned agreement\nLocal terms.\n")
    _add_markdown(retirement_project, NEXT_SESSION, file=b"# my notes\n")
    _commit_retirement_state(retirement_project)
    before = _records(retirement_project)
    code, out, err = _finalize_retirement(capsys, retirement_project)
    assert code == 0, (out, err)
    after = _records(retirement_project)
    for dst in (agreement, NEXT_SESSION):
        assert after[dst]["hash"] == before[dst]["hash"]
        assert dst not in out, f"{dst} is living state: finalize neither counts nor names it"
    assert "now attests this tree" in out


def test_the_upgrade_guide_and_the_printed_line_name_the_same_flag(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(retirement_project, SCRIPT)
    _commit_retirement_state(retirement_project)
    code, out, _err = _retirement_command(capsys, retirement_project, "--plan")
    assert code == 0, out
    printed = [line.strip() for line in out.splitlines()
               if line.strip().startswith("python install/scaffold.py upgrade")
               and "--remove-retired" in line]
    assert len(printed) == 1, out
    guide = (ROOT / "install" / "UPGRADE.md").read_text(encoding="utf-8")
    start = guide.index("## Files Cairn stopped shipping")
    end = guide.find("\n## ", start + 1)
    section = " ".join(guide[start:end].split())
    assert " ".join(printed[0].split()) in section, "the guide must quote the printed command"
    # The guide's own example lines use the labels the report prints.
    for label in ("retired, untouched", "retired, already deleted", "retired, kept"):
        assert label in section and label in U._KIND_DISPLAY_LABEL.values()


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
@pytest.mark.parametrize("site", [
    "the file", "a copy's cached template", "a leftover cached template"])
def test_a_folder_swapped_for_a_link_inside_the_guard_leaves_the_outside_copy(
    retirement_project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], site: str,
) -> None:
    outside = tmp_path / "outside"
    if site == "the file":
        dst = "scripts/_onboarding/cli.py"
        _add_script(retirement_project, dst)
        folder, watched = "scripts/_onboarding", retirement_project / dst
        outside.mkdir()
        (outside / "cli.py").write_bytes(_shipped_versions(dst)[-1])
        victim = outside / "cli.py"
    else:
        dst = NEXT_SESSION if site == "a copy's cached template" else PLAIN_MARKDOWN
        _add_markdown(retirement_project, dst, write_file=(site == "a copy's cached template"))
        folder, watched = "dev/.cairn/base", retirement_project / "dev/.cairn/base" / dst
        (outside / "dev" / "modules").mkdir(parents=True)
        for rel in (NEXT_SESSION, PLAIN_MARKDOWN):
            (outside / rel).write_bytes(_shipped_versions(rel)[-1])
        victim = outside / dst
    _commit_retirement_state(retirement_project)
    swapped = _swap_inside_the_guard_after_the_decision(
        monkeypatch, retirement_project, watched, folder, outside)
    code, out, err = _step(capsys, retirement_project)
    assert swapped, "the swap hook must have run"
    assert code in (0, 2), (out, err)
    assert victim.is_file(), f"{victim} outside the project was removed"


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.
def test_a_gone_record_is_kept_when_a_folder_is_swapped_for_a_link_inside_the_guard(
    retirement_project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dst = "scripts/_onboarding/cli.py"
    _add_script(retirement_project, dst, write=False)
    (retirement_project / "scripts" / "_onboarding").mkdir(parents=True)
    (retirement_project / "scripts" / "_onboarding" / "keep.txt").write_text("mine", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    _commit_retirement_state(retirement_project)
    swapped = _swap_inside_the_guard_after_the_decision(
        monkeypatch, retirement_project, retirement_project / dst, "scripts/_onboarding", outside)
    code, out, err = _step(capsys, retirement_project)
    assert swapped, "the swap hook must have run"
    assert code in (0, 2), (out, err)
    assert dst in _records(retirement_project), "absence could not be confirmed, so the record stays"


def test_a_retired_intent_tool_copy_is_removed_and_an_edited_reflection_tool_copy_is_kept(
    retirement_project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    # A copy that matches a released version goes; a copy with a local edit stays.
    gone = "dev/tools/prune_intents.py"
    kept = "dev/tools/prune_reflections.py"
    gone_path = _add_script(retirement_project, gone, data=_shipped_versions(gone)[0])
    kept_data = _shipped_versions(kept)[0] + b"# local change\n"
    kept_path = _add_script(retirement_project, kept, data=kept_data, base=_shipped_versions(kept)[0])
    _commit_retirement_state(retirement_project)
    code, out, err = _step(capsys, retirement_project)
    assert code == 0, (out, err)
    assert not gone_path.exists(), "an unmodified released copy is removed"
    assert kept_path.read_bytes() == kept_data, "an edited copy is kept with its local change"


# Managed upgrade state and original Git evidence


def _git_reads_recorded_release() -> bool:
    """True when ``git`` is on PATH and is 2.45 or newer (the safe Git reader
    refuses older versions, so the recorded-release read cannot run)."""
    import subprocess
    try:
        said = subprocess.run(["git", "--version"], capture_output=True,
                              text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    m = re.match(r"git version (\d+)\.(\d+)", said)
    return m is not None and (int(m.group(1)), int(m.group(2))) >= (2, 45)


_VERBATIM_CRLF_DETAIL = (
    "differs only in line endings (core.autocrlf?); see UPGRADE.md")


_VERBATIM_FORK_DETAIL_FRAGMENTS = (
    "install baseline", "--finalize", "--stage", "--apply")


def _assert_fork_detail(detail: str) -> None:
    """The fork flag says what differs and what to do (66.1), and is not the
    line-ending text."""
    for fragment in _VERBATIM_FORK_DETAIL_FRAGMENTS:
        assert fragment in detail, (fragment, detail)
    assert "line endings" not in detail, detail


def _seed_profile(target: Path, **overrides: str) -> Path:
    """Write a complete six-axis dev/.cairn/profile.yml so `init-lock` can run
    (init-lock now requires a committed install-config)."""
    axes = {"age": "greenfield", "size": "small", "complexity": "simple",
            "language": "single", "human_team": "solo", "agent_team": "single"}
    axes.update(overrides)
    lines = ['project_name: "Demo"', 'test_command: "pytest"']
    lines += [f"{k}: {v}" for k, v in axes.items()]
    p = target / "dev" / ".cairn" / "profile.yml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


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


@_requires_templates
@pytest.mark.skipif(not _git_reads_recorded_release(),
                    reason="needs git 2.45 or newer")
class TestVerbatimEqualToRecordedRelease:
    """A verbatim file whose bytes equal both the lockfile ``hash`` and the
    template at the lockfile's ``cairn_commit`` was never edited, so it is an
    update even when ``base_hash`` is stale. The commit comes from the project's
    lockfile, so only a plain hexadecimal id may reach Git."""

    def _git(self, scratch: Path, *args: str) -> str:
        import subprocess
        return subprocess.run(
            ["git", "-C", str(scratch), "-c", "user.name=t",
             "-c", "user.email=t@example.test", "-c", "commit.gpgsign=false",
             *args],
            check=True, capture_output=True, text=True).stdout.strip()

    def _world(self, tmp_path: Path) -> tuple[Path, Path, dict, dict, str]:
        """A project installed from CAIRN_ROOT and a scratch source repository
        whose one commit holds the same ``templates/``. One verbatim template
        then changes in the scratch working tree only, so the project copy
        equals the template at the scratch commit and differs from the new
        upstream. The record's ``base_hash`` is stale."""
        project = tmp_path / "proj"
        project.mkdir()
        assert _install_solo_project(project) == 0
        scratch = tmp_path / "scratch"
        shutil.copytree(TEMPLATES_ROOT, scratch / "templates")
        self._git(scratch, "init", "-q")
        self._git(scratch, "add", "-A")
        self._git(scratch, "commit", "-q", "-m", "recorded release")
        commit = self._git(scratch, "rev-parse", "HEAD")
        lock = s.read_lockfile(project)
        vrec = next(r for r in lock["files"] if r.get("verbatim")
                    and (project / r["dst"]).is_file())
        changed = scratch / "templates" / vrec["src"]
        changed.write_bytes(changed.read_bytes() + b"\n# upstream change\n")
        assert vrec["hash"] == "sha256:" + s._sha256_hex(
            (project / vrec["dst"]).read_bytes())
        vrec["base_hash"] = "sha256:" + "0" * 64   # well formed, not this file's
        lock["cairn_commit"] = commit
        return project, scratch, lock, vrec, commit

    def _plan(self, project: Path, scratch: Path, lock: dict, dst: str):
        plans, _ = s._compute_upgrade(
            project, scratch, scratch / "templates", lock, to_ref=None)
        return next(p for p in plans if p.dst == dst)

    def test_stale_base_hash_on_an_unedited_file_is_an_update(
        self, tmp_path: Path,
    ) -> None:
        project, scratch, lock, vrec, _commit = self._world(tmp_path)
        fp = self._plan(project, scratch, lock, vrec["dst"])
        assert fp.kind == "verbatim-update"
        assert fp.applied == (scratch / "templates" / vrec["src"]).read_text(
            encoding="utf-8")

    def test_an_edited_file_is_never_reclassified_as_an_update(
        self, tmp_path: Path,
    ) -> None:
        """The lockfile ``hash`` is project data: a file whose bytes differ
        from it stays flagged, and so does one whose bytes differ from the
        recorded release even when ``hash`` matches them."""
        project, scratch, lock, vrec, _commit = self._world(tmp_path)
        forked = project / vrec["dst"]
        forked.write_bytes(forked.read_bytes() + b"\n# adopter edit\n")
        # hash no longer matches the bytes on disk
        assert self._plan(project, scratch, lock, vrec["dst"]).kind == (
            "verbatim-locally-modified")
        # hash matches the edited bytes, but the recorded release differs
        vrec["hash"] = "sha256:" + s._sha256_hex(forked.read_bytes())
        fp = self._plan(project, scratch, lock, vrec["dst"])
        assert fp.kind == "verbatim-locally-modified"
        _assert_fork_detail(fp.detail)

    def test_crlf_copy_is_flagged_with_the_line_ending_detail_never_updated(
        self, tmp_path: Path,
    ) -> None:
        assert _install_solo_project(tmp_path) == 0
        lock = s.read_lockfile(tmp_path)
        vrec = next(r for r in lock["files"] if r.get("verbatim")
                    and (tmp_path / r["dst"]).is_file())
        script = tmp_path / vrec["dst"]
        lf_bytes = script.read_bytes()
        assert b"\r\n" not in lf_bytes and b"\n" in lf_bytes
        script.write_bytes(lf_bytes.replace(b"\n", b"\r\n"))
        plans, _ = s._compute_upgrade(
            tmp_path, ROOT, TEMPLATES_ROOT, lock, to_ref=None)
        fp = next(p for p in plans if p.dst == vrec["dst"])
        assert fp.kind == "verbatim-locally-modified"
        assert fp.detail == _VERBATIM_CRLF_DETAIL

    def test_head_as_the_recorded_commit_is_not_read(self, tmp_path: Path) -> None:
        """Passes before the change (no read exists yet); it guards the new
        read. Without the hexadecimal test, ``HEAD`` resolves in the scratch
        repository and its committed template equals the project copy."""
        project, scratch, lock, vrec, _commit = self._world(tmp_path)
        lock["cairn_commit"] = "HEAD"
        fp = self._plan(project, scratch, lock, vrec["dst"])
        assert fp.kind == "verbatim-locally-modified"

    def test_option_shaped_recorded_commit_creates_no_file_and_is_not_read(
        self, tmp_path: Path,
    ) -> None:
        """A regression guard only: ``--end-of-options`` already stops
        ``--output=`` from creating a file, with or without the hexadecimal
        test."""
        project, scratch, lock, vrec, _commit = self._world(tmp_path)
        marker = tmp_path / "created-by-git"
        lock["cairn_commit"] = f"--output={marker}"
        fp = self._plan(project, scratch, lock, vrec["dst"])
        assert fp.kind == "verbatim-locally-modified"
        assert not marker.exists()
        assert not list(tmp_path.glob("created-by-git*"))
        assert not list(scratch.glob("created-by-git*"))

    def test_unknown_recorded_commit_leaves_the_file_flagged(
        self, tmp_path: Path,
    ) -> None:
        """A well-formed commit id that the source repository does not hold
        makes Git fail; that failure is not an upgrade error."""
        project, scratch, lock, vrec, _commit = self._world(tmp_path)
        lock["cairn_commit"] = "0123456789abcdef0123456789abcdef01234567"
        fp = self._plan(project, scratch, lock, vrec["dst"])
        assert fp.kind == "verbatim-locally-modified"


@_requires_templates
class TestLivingStatePartition:
    """`verify_integrity` excludes adopter-authored *living-state* files (a
    living roadmap, the per-goodnight handoff, the fold-back ledger, the signed
    agreement) from the tamper check -- they are tracked for upgrade but their
    constant churn must not red the supply-chain check on the shipped
    apparatus. Captured by the modflow_tools reference adopter (finalize-cadence
    fold-up)."""

    def test_install_flags_living_state_records(self, tmp_path: Path) -> None:
        assert _install_solo_project(tmp_path) == 0
        lock = s.read_lockfile(tmp_path)
        flagged = {r["dst"] for r in lock["files"] if r.get("living_state")}
        # PLANNING.md is core -> always present + flagged. A handoff file is
        # no longer shipped, so a new install records none.
        assert "dev/PLANNING.md" in flagged
        assert "CHANGELOG.md" in flagged
        assert "dev/NEXT_SESSION.md" not in flagged
        # Apparatus is never flagged.
        assert "AGENTS.md" not in flagged
        # Every flagged dst is in the authoritative policy set.
        assert flagged <= set(s._LIVING_STATE_DSTS)

    def test_editing_living_state_does_not_fail_integrity(
        self, tmp_path: Path
    ) -> None:
        from install.verify_integrity import verify

        assert _install_solo_project(tmp_path) == 0
        assert verify(tmp_path) == 0
        # A routine edit to a living-state file stays clean (excluded).
        for name in ("dev/PLANNING.md", "CHANGELOG.md"):
            p = tmp_path / name
            p.write_text(p.read_text(encoding="utf-8") + "\nRoutine edit.\n",
                         encoding="utf-8")
            assert verify(tmp_path) == 0
        # But tampering with shipped apparatus still fails closed.
        ag = tmp_path / "AGENTS.md"
        ag.write_text(ag.read_text() + "\n<!-- tampered apparatus -->\n")
        assert verify(tmp_path) == 1

    def test_finalize_migrates_pre_living_state_lockfile(
        self, tmp_path: Path
    ) -> None:
        """An older lockfile (no ``living_state`` flags) is migrated by
        ``--finalize``: the flag is stamped from the policy set, so a churned
        living-state file stops tripping the verifier."""
        from install.verify_integrity import verify

        assert _install_solo_project(tmp_path) == 0
        lock = s.read_lockfile(tmp_path)
        for r in lock["files"]:
            r.pop("living_state", None)  # simulate a pre-partition lockfile
        (tmp_path / s._LOCKFILE_REL).write_text(
            s._emit_lock_yaml(lock), encoding="utf-8")
        p = tmp_path / "dev" / "PLANNING.md"
        p.write_text(p.read_text() + "\n<!-- edit -->\n")
        assert verify(tmp_path) == 1  # stale recorded hash trips pre-migration
        assert _upgrade_project_state(tmp_path, "--finalize") == 0
        lock2 = s.read_lockfile(tmp_path)
        rec = next(r for r in lock2["files"] if r["dst"] == "dev/PLANNING.md")
        assert rec.get("living_state") is True
        assert verify(tmp_path) == 0

    def test_living_state_flag_rejected_outside_authoritative_set(
        self, tmp_path: Path
    ) -> None:
        """The living-state opt-out is a *verifier policy*, not
        a self-asserted lockfile escape hatch.  A record whose ``dst`` is not in
        ``_LIVING_STATE_DSTS`` may not exclude itself from the tamper check by
        setting ``living_state: true`` -- otherwise a modified script could be
        hidden from ``verify_integrity`` by flipping one lockfile field."""
        from install.verify_integrity import verify

        assert _install_solo_project(tmp_path) == 0
        assert verify(tmp_path) == 0
        lock = s.read_lockfile(tmp_path)
        vrec = next(r for r in lock["files"]
                    if r.get("verbatim") and r["dst"].endswith(".py"))
        # Tamper the script on disk -> caught (no flag).
        f = tmp_path / vrec["dst"]
        f.write_text(f.read_text() + "\n# tampered\n")
        assert verify(tmp_path) == 1
        # Attempt the bypass: mark the *script* record living_state.
        for r in lock["files"]:
            if r["dst"] == vrec["dst"]:
                r["living_state"] = True
        (tmp_path / s._LOCKFILE_REL).write_text(
            s._emit_lock_yaml(lock), encoding="utf-8")
        # Still fails closed -- the flag is honored only for the policy set.
        assert verify(tmp_path) == 1


@_requires_templates
@pytest.mark.skipif(shutil.which("git") is None, reason="git not available")
class TestDirtyTreeGuard:
    def _git(self, target: Path, *argv: str) -> None:
        import subprocess
        subprocess.run(["git", "-C", str(target), *argv],
                       check=True, capture_output=True, text=True)

    def _init_committed(self, target: Path) -> None:
        """Install, then commit the whole pristine install -> a clean tree."""
        assert _install_solo_project(target) == 0
        self._git(target, "init", "-q")
        self._git(target, "config", "user.email", "t@example.com")
        self._git(target, "config", "user.name", "Test")
        self._git(target, "add", "-A")
        self._git(target, "commit", "-q", "-m", "install")

    def _stage_agents_change(self, target: Path) -> None:
        """Diverge AGENTS.md (now uncommitted-dirty vs HEAD) and stage the
        upgrade -- staged_files includes AGENTS.md, the write-set/dirt overlap."""
        _diverge_agents_base(target)
        assert _upgrade_project_state(target, "--stage") == 0

    def test_apply_refuses_on_dirty_tracked_intersection(
        self, tmp_path: Path, capsys
    ) -> None:
        """(v) --apply refuses when the write-set overlaps a tracked,
        uncommitted path -- it would clobber in-flight work."""
        self._init_committed(tmp_path)
        self._stage_agents_change(tmp_path)  # AGENTS.md dirty + staged
        rc = _upgrade_project_state(tmp_path, "--apply")
        assert rc == 1
        err = capsys.readouterr().err
        assert "refusing --apply" in err and "AGENTS.md" in err
        # Not swapped: the diverged ("# OLD") content is untouched on disk.
        assert "# OLD" in (tmp_path / "AGENTS.md").read_text()
        # Stage not cleaned -- the upgrade did not proceed.
        assert (tmp_path / "dev" / ".cairn-upgrade").exists()

    @pytest.mark.skipif(sys.platform == "win32", reason="Windows forbids colon and asterisks in filenames")
    @pytest.mark.native("posix")
    def test_literal_pathspec_name_is_a_single_tracked_path(self, tmp_path: Path) -> None:
        """Caller paths that resemble Git pathspec syntax remain literal."""
        self._init_committed(tmp_path)
        special = ":(glob)**.md"
        (tmp_path / special).write_text("initial\n")
        self._git(tmp_path, "add", "--", special)
        self._git(tmp_path, "commit", "-q", "-m", "track literal pathspec name")

        (tmp_path / special).write_text("changed literal path\n")
        (tmp_path / "AGENTS.md").write_text("ordinary dirty path\n")
        assert s._dirty_tracked_paths(tmp_path, [special]) == {special}
        assert s._dirty_tracked_paths(tmp_path, ["AGENTS.md"]) == {"AGENTS.md"}
        self._git(tmp_path, "add", "--", special)
        assert s._dirty_tracked_paths(tmp_path, [special]) == {special}

    def test_force_overrides_dirty_guard(self, tmp_path: Path) -> None:
        """--force overrides the guard: --apply proceeds and swaps."""
        self._init_committed(tmp_path)
        self._stage_agents_change(tmp_path)
        rc = _upgrade_project_state(tmp_path, "--apply", "--force")
        assert rc == 0
        ag = (tmp_path / "AGENTS.md").read_text()
        assert "keep me" in ag and "# OLD" not in ag  # upstream header folded
        assert not (tmp_path / "dev" / ".cairn-upgrade").exists()  # cleaned

    def test_stage_advises_but_completes_on_dirty(
        self, tmp_path: Path, capsys
    ) -> None:
        """--stage writes only the gitignored review surface: it
        completes on a dirty tree but advises about the overlap."""
        self._init_committed(tmp_path)
        _diverge_agents_base(tmp_path)  # AGENTS.md dirty
        rc = _upgrade_project_state(tmp_path, "--stage")
        assert rc == 0  # completes
        err = capsys.readouterr().err
        assert "advisory" in err and "AGENTS.md" in err
        assert (tmp_path / "dev" / ".cairn-upgrade" / "files" /
                "AGENTS.md").exists()

    def test_benign_untracked_dirt_does_not_trip(
        self, tmp_path: Path
    ) -> None:
        """(vii) Untracked scratch is not a tracked uncommitted change -- the
        guard ignores it and --apply proceeds."""
        # Install + diverge, then commit the diverged state -> clean tree whose
        # committed base still differs from upstream, so AGENTS.md still stages.
        assert _install_solo_project(tmp_path) == 0
        _diverge_agents_base(tmp_path)
        self._git(tmp_path, "init", "-q")
        self._git(tmp_path, "config", "user.email", "t@example.com")
        self._git(tmp_path, "config", "user.name", "Test")
        self._git(tmp_path, "add", "-A")
        self._git(tmp_path, "commit", "-q", "-m", "install+diverge")
        # Benign dirt: an untracked scratch file, disjoint from the write-set.
        (tmp_path / "scratch-notes.md").write_text("local scratch\n")
        assert _upgrade_project_state(tmp_path, "--stage") == 0
        rc = _upgrade_project_state(tmp_path, "--apply")
        assert rc == 0  # untracked dirt did not trip the guard
        ag = (tmp_path / "AGENTS.md").read_text()
        assert "keep me" in ag and "# OLD" not in ag

    def test_disjoint_tracked_dirt_does_not_trip(
        self, tmp_path: Path
    ) -> None:
        """A tracked file with uncommitted edits that is *not* in the write-set
        does not trip the guard (the intersection, not mere dirtiness, gates)."""
        assert _install_solo_project(tmp_path) == 0
        _diverge_agents_base(tmp_path)
        self._git(tmp_path, "init", "-q")
        self._git(tmp_path, "config", "user.email", "t@example.com")
        self._git(tmp_path, "config", "user.name", "Test")
        self._git(tmp_path, "add", "-A")
        self._git(tmp_path, "commit", "-q", "-m", "install+diverge")
        # Dirty a tracked file outside the write-set (profile.yml is committed
        # but never part of an upgrade stage).
        (tmp_path / "profile.yml").write_text("project_name: Edited\n")
        assert _upgrade_project_state(tmp_path, "--stage") == 0
        rc = _upgrade_project_state(tmp_path, "--apply")
        assert rc == 0  # disjoint tracked dirt did not trip the guard


@_requires_templates
class TestManifestHomeAndSelfHeal:
    """The citation check finds the manifest in `dev/.cairn/` first
    (legacy `dev/strategy/` fallback); a missing `profile.yml` self-heals
    from the lockfile (merging tokens + profile), composing with the #56
    dirty-tree guard."""

    def test_plan_reports_citation_status_through_public_command(
        self, tmp_path: Path, capsys,
    ) -> None:
        assert _install_solo_project(tmp_path) == 0
        lock = s.read_lockfile(tmp_path)
        args = ["upgrade", "--target", str(tmp_path), "--plan",
                "--cairn-root", str(ROOT)]

        canonical = tmp_path / "dev" / ".cairn" / "x-fidelity-manifest.yml"
        canonical.write_text(f'cairn_commit: "{lock["cairn_commit"]}"\n')
        assert s.main(args) == 0
        out, _err = capsys.readouterr()
        assert "fidelity manifest does NOT cite" not in out

        canonical.write_text('cairn_commit: "0000000"\n')
        assert s.main(args) == 0
        out, _err = capsys.readouterr()
        assert "fidelity manifest does NOT cite" in out

        canonical.unlink()
        legacy = tmp_path / "dev" / "strategy" / "x-fidelity-manifest.yml"
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text(f'cairn_commit: "{lock["cairn_commit"]}"\n')
        assert s.main(args) == 0
        out, err = capsys.readouterr()
        assert "fidelity manifest does NOT cite" not in out
        assert "legacy" in err

        canonical.write_text(f'cairn_commit: "{lock["cairn_commit"]}"\n')
        legacy.write_text('cairn_commit: "0000000"\n')
        assert s.main(args) == 0
        out, err = capsys.readouterr()
        assert "fidelity manifest does NOT cite" not in out
        assert "legacy" not in err

    @pytest.mark.parametrize("profile_state", ["present", "empty-lock-profile"])
    def test_apply_self_heal_preserves_present_profile_or_skips_stub(
        self, tmp_path: Path, profile_state: str,
    ) -> None:
        assert _install_solo_project(tmp_path) == 0
        profile = tmp_path / "dev" / ".cairn" / "profile.yml"
        lock_path = tmp_path / "dev" / ".cairn" / "cairn-lock.yml"
        if profile_state == "present":
            _seed_profile(tmp_path, size="large")
            profile_before = profile.read_bytes()
            assert _upgrade_project_state(tmp_path, "--stage") == 0
            assert _upgrade_project_state(tmp_path, "--apply") == 0
            assert profile.read_bytes() == profile_before
        else:
            lock = s.read_lockfile(tmp_path)
            lock["profile"] = {}
            lock_path.write_text(s._emit_lock_yaml(lock), encoding="utf-8")
            lock_before = lock_path.read_bytes()
            profile.unlink(missing_ok=True)
            assert _upgrade_project_state(tmp_path, "--apply") != 0
            assert not profile.exists()
            assert lock_path.read_bytes() == lock_before

    def test_self_heal_through_apply_not_stage(self, tmp_path: Path) -> None:
        """(T-1) self-heal is wired through `cmd_upgrade --apply`; (S-1) `--stage`
        is a non-mutating preview and must NOT materialize the config."""
        assert _install_solo_project(tmp_path) == 0
        prof = tmp_path / "dev" / ".cairn" / "profile.yml"
        assert not prof.exists()  # install does not write the config there
        # --stage is a preview: it must not self-heal (S-1).
        assert _upgrade_project_state(tmp_path, "--stage") == 0
        assert not prof.exists()
        # --apply self-heals through the public entry point (T-1).
        assert _upgrade_project_state(tmp_path, "--apply") == 0
        assert prof.exists()
        cfg = s.load_config(prof)
        assert cfg["project_name"] == "Demo" and all(cfg.get(a) for a in s._AXES)

    @pytest.mark.skipif(shutil.which("git") is None, reason="git not available")
    def test_self_heal_composes_with_dirty_tree_guard(self, tmp_path: Path) -> None:
        """(invariant vi) The self-healed profile.yml is untracked, so the #56
        tracked-only dirty-tree guard does not see it as a collision."""
        import subprocess
        assert _install_solo_project(tmp_path) == 0
        for c in (["init", "-q"], ["config", "user.email", "t@t"],
                  ["config", "user.name", "t"], ["add", "-A"],
                  ["commit", "-q", "-m", "install"]):
            subprocess.run(["git", "-C", str(tmp_path), *c],
                           check=True, capture_output=True, text=True)
        # self-heal now writes an untracked profile.yml on a clean committed tree
        assert s._self_heal_profile_config(tmp_path, s.read_lockfile(tmp_path))
        dirty = s._dirty_tracked_paths(tmp_path)
        assert dirty is not None
        assert "dev/.cairn/profile.yml" not in dirty   # untracked -> excluded

    def test_self_heal_does_not_write_retired_metrics_command(
            self, tmp_path: Path) -> None:
        """Defect 18: an old lockfile still carries the retired
        ``metrics_command`` token. The self-heal writer must not write it, so
        the materialized profile.yml loads with no unrecognized key."""
        lock = {
            "profile": {
                "preset": "collaborative-team",
                "axes": {
                    "age": "greenfield", "size": "medium",
                    "complexity": "moderate", "language": "single",
                    "human_team": "small-multi",
                    "agent_team": "concurrent-multi-type",
                },
            },
            "tokens": {
                "project_name": "Demo",
                "test_command": "pytest -q",
                "metrics_command": "python tools/metrics.py",
            },
            "modules": ["claim-check"],
        }
        assert s._self_heal_profile_config(tmp_path, lock) is True
        prof = tmp_path / "dev" / ".cairn" / "profile.yml"
        assert "metrics_command" not in prof.read_text(encoding="utf-8")
        cfg = s.load_config(prof)  # raises on any unrecognized key
        assert cfg["project_name"] == "Demo"
