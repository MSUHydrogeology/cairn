"""Focused checks for the evidence and mutations used by installer commands.

Guards:
- install._scaffold.upgrade._committed_copy_matches
- install._scaffold.upgrade._git_floor_met
- install._scaffold.upgrade._git_in_project
- install._scaffold.security._remove_unchanged_file
- install._scaffold.security._assert_safe_write
- templates/skills/_lib/git_read.py

Whole-file guard reasons:
templates/skills/_lib/git_read.py -- the retired-file evidence checks exercise the guarded Git read, its environment, its output and its time limits.
"""

from __future__ import annotations

import os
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
from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))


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
