"""Component controls for the mirrored bounded Git read implementation.

Guards:
- templates.skills._lib._git_read.BLOB_BATCH_MAX_IDS
- templates.skills._lib._git_read.BLOB_LIMIT_MAX_BYTES
- templates.skills._lib._bounded.files.checked.FileError
- templates.skills._lib._bounded.process.windows.capture
- templates.skills._lib._bounded.process.jobs.WindowsJob.enroll
- templates.skills._lib._bounded.inspection.select_posix_wait_observer
- templates.skills._lib._git_read.worker.service_payload
- templates.skills._lib._git_read.reads.read_release
- templates.skills._lib._git_read.reads.release_command
- templates.skills._lib._git_read.ORIGIN_CONFIG_MAX_BYTES
- templates.skills._lib._git_read.ReadResult
- templates.skills._lib._git_read._HOOK_INDEX_READS
- templates.skills._lib._git_read.worker._WINDOWS_BOOTSTRAP
- templates.skills._lib._git_read.worker._WORKER_REASONS
- templates.skills._lib._git_read.reads.argv
- templates.skills._lib._git_read.reads._blob_call
- templates.skills._lib._bounded.process.posix.capture
- templates.skills._lib._bounded.files.checked.checked_bytes
- templates.skills._lib._bounded.files.checked.checked_digest
- templates.skills._lib._bounded.files.checked.executable_component_key
- templates.skills._lib._bounded.process.posix.kill_posix_group
- templates.skills._lib._bounded.files.checked._stat_key
- templates.skills._lib._git_read.worker.windows_worker_run
- templates.skills._lib._git_read.worker._worker_reply_result
- templates.skills._lib._git_read.reads.read_blobs
- templates.skills._lib._git_read.hook_index.read_hook_index
- templates.skills._lib._git_read.reads.read_hooks_path
- templates.skills._lib._git_read.reads.read_origin_from_config
- templates.skills._lib._git_read.reads.read_version
- templates.skills._lib._git_read.reads.run_git
- templates.skills._lib._git_read.paths.select_git
- templates.skills._lib._git_read.paths.worktree_exclusions
- tests/fixtures/native_git_fixture.cs
- templates.skills._lib._git_read.worker.capture_windows_git
- templates/skills/_lib/_git_read/

Whole-file guard reasons:
tests/fixtures/native_git_fixture.cs — program
templates/skills/_lib/_git_read/ — folder
"""
from __future__ import annotations

import ast
import base64
import ctypes
import errno
import hashlib
import json
import os
import re
import runpy
import shutil
import shlex
import signal
import stat
import subprocess
import sys
import threading
import time
import types
import uuid
from pathlib import Path

import pytest


from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
LIB = ROOT / "templates/skills/_lib"
HELPER_DIR = LIB / "_git_read"
_STARTUP = LIB / "tool_startup.py"
_API = runpy.run_path(str(_STARTUP))


def _load_reader(replace: dict[str, bytes] | None = None):
    """Build a checked reader, optionally changing a process module."""
    services = {key: _API["load_service"](key, folder=LIB) for key in ("files", "process")}
    if replace:
        process = services["process"]
        services["process"] = _API["load_service"](
            "process", folder=LIB, sources={**process.__cairn_sources__, **replace},
            inspection=process.inspection)
    return _API["load_git_reader"](LIB, startup_source=_STARTUP.read_bytes(), services=services)


git_read = _load_reader()
HELPER_TEXT = "".join((HELPER_DIR / member).read_text(encoding="utf-8")
                      for member in git_read.PACKAGE_FILES)


def _fake_git(directory: Path, body: str, name: str = "git") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    exe = directory / name
    exe.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    exe.chmod(stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
    return exe


# A Windows PATH search selects only ``git.exe``. The controls that pass this name
# never execute the shell-script stand-in (the helper refuses or only hashes it), so
# they run natively. Controls that execute it stay POSIX-only.
SELECTED_GIT_NAME = "git.exe" if os.name == "nt" else "git"


# Declared exception (internal hook): Hook: clears git_read.reads._VERSION_CACHE so each Windows case probes its own Git; the cache is module-internal.
def _fresh_version_cache() -> None:
    """Windows: forget earlier version probes."""
    if os.name == "nt":
        git_read.reads._VERSION_CACHE.clear()


# Declared exception (internal hook): Hook: replaces git_read.reads._git_version so the compiled stand-in, which always reports 2.53.0, counts as an old Git; the version floor is a fixed constant inside argv.
def _native_old_git_case(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                         request: pytest.FixtureRequest):
    """Windows: the compiled stand-in launched by the real worker, reported as Git 2.44."""
    _fresh_version_cache()
    case, target, _executable = _native_git_case(
        tmp_path, request.getfixturevalue("native_git_exe"), "ordinary")
    monkeypatch.setattr(git_read.reads, "_git_version", lambda _snapshot, _target: (2, 44, 0))
    return case, target


# Declared exception (internal hook): Hook: replaces git_read.capture_process, the seam between the argv the helper builds and the process that runs it; a shell stand-in's scripted answers cannot run on Windows, and the native worker has its own controls.
def _script_capture(monkeypatch: pytest.MonkeyPatch, answer):
    """Windows: answer each launch from Python and record its argv."""
    calls: list[list[str]] = []

    def capture(argv, env, cwd, timeout, stdout_limit, stderr_limit, snapshot,
                target, input_data=None, exclusions=None, hook_index_snapshot=None):
        calls.append(list(argv))
        return git_read.ReadResult("completed", 0, answer(list(argv)))

    monkeypatch.setattr(git_read.reads, "capture_process", capture)
    return calls


# Declared exception (internal hook): Hook: monkeypatched git_read.paths.os.read (module-internal os reference). Monkeypatches git_read.paths.os.read (an internal seam) to change the executable mid-re.
def test_checked_bytes_refuses_descriptor_change_time_during_read(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "changing.py"
    source.write_bytes(b"VALUE = 'stable'\n")
    original = source.stat()
    identity = (original.st_dev, original.st_ino)
    real_read = git_read.paths.os.read
    mutation: dict[str, int] = {}

    def change_native_change_time(fd: int, size: int) -> bytes:
        before = os.fstat(fd)
        data = real_read(fd, size)
        if (before.st_dev, before.st_ino) == identity and not mutation:
            # Linux stamps a change time from a clock that moves every few
            # milliseconds, so a change made in the same tick as the file's
            # creation can leave the stamp equal; wait for the clock to move.
            time.sleep(0.05)
            current = source.stat()
            os.utime(source, ns=(current.st_atime_ns,
                                 current.st_mtime_ns + 4_000_000_000))
            after = os.fstat(fd)
            mutation["before_ctime"] = before.st_ctime_ns
            mutation["after_ctime"] = after.st_ctime_ns
            mutation["before_mtime"] = before.st_mtime_ns
            mutation["after_mtime"] = after.st_mtime_ns
        return data

    monkeypatch.setattr(git_read.paths.os, "read", change_native_change_time)
    with pytest.raises(git_read.GitReadError, match="file-changed-during-read"):
        git_read.files.checked_bytes(str(source), git_read.HELPER_MAX_BYTES)
    assert mutation
    if os.name == "nt":
        # Windows reports creation time as st_ctime, which a time change cannot move.
        assert mutation["after_mtime"] != mutation["before_mtime"]
    else:
        assert mutation["after_ctime"] != mutation["before_ctime"]


def test_enclosing_gitfile_and_bare_markers_are_excluded_before_probe(
        tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    nested = checkout / "nested" / "target"
    nested.mkdir(parents=True)
    (checkout / ".git").write_text("gitdir: /outside/admin\n", encoding="utf-8")
    # The helper returns case-folded roots on Windows (os.path.normcase).
    assert os.path.normcase(str(checkout)) in git_read.worktree_exclusions(str(nested))

    bare = tmp_path / "bare"
    (bare / "objects").mkdir(parents=True)
    (bare / "refs").mkdir()
    (bare / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (bare / "config").write_text("[core]\n bare = true\n", encoding="utf-8")
    below_bare = bare / "objects" / "target"
    below_bare.mkdir()
    assert os.path.normcase(str(bare)) in git_read.worktree_exclusions(str(below_bare))


def test_relative_path_entries_are_not_selected(tmp_path: Path) -> None:
    assert git_read.select_git(str(tmp_path), path_value=".") is None
    assert git_read.select_git(str(tmp_path), path_value=os.pathsep) is None
    assert git_read.read_version(str(tmp_path), path_value=".").state == "absent"


def test_executable_inside_enclosing_repository_is_refused_before_version(
        tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    target = repo / "nested"
    target.mkdir(parents=True)
    (repo / ".git").mkdir()
    executable = _fake_git(repo / "bin", "printf 'git version 2.45.0\\n'\n",
                           name=SELECTED_GIT_NAME)
    with pytest.raises(git_read.GitReadError, match="git-inside-inspected-repository"):
        git_read.select_git(str(target), path_value=str(executable.parent))


@pytest.mark.skipif(
    os.name != "posix",
    reason=("POSIX shell-script stand-in; Windows closed-input and bounded-output "
            "controls: test_native_worker_positive_version_and_closed_input_eof, "
            "test_native_worker_rejects_each_output_cap_overflow (the hostile GIT_DIR "
            "scrub has no native control yet)"))
@pytest.mark.native("posix")
def test_host_git_runs_with_closed_input_and_reports_bounded_completion(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    body = (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        "if read value; then printf 'input-open'; else printf 'input-closed'; fi\n"
        "printf '|%s' \"${GIT_DIR-unset}\"\n"
    )
    executable = _fake_git(tmp_path / "bin", body)
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "hostile"))
    result = git_read.run_git(str(target), ("rev-parse", "--show-toplevel"),
                              path_value=str(executable.parent))
    assert result.state == "completed" and result.returncode == 0
    assert result.stdout == b"input-closed|unset"

    limited = git_read.run_git(str(target), ("rev-parse", "--show-toplevel"),
                               path_value=str(executable.parent), output_limit=3)
    assert limited.state == "failed" and limited.stdout == b""


def test_version_cache_is_bound_to_revalidated_executable_bytes(
        tmp_path: Path, request: pytest.FixtureRequest,
        monkeypatch: pytest.MonkeyPatch) -> None:
    if os.name == "nt":
        # Same promise on a native executable: the compiled fixture logs each launch.
        _fresh_version_cache()
        case, native_target, executable = _native_git_case(
            tmp_path, request.getfixturevalue("native_git_exe"), "ordinary")
        launches = case / "launches.txt"
        first = git_read.read_version(native_target, path_value=str(case))
        second = git_read.read_version(native_target, path_value=str(case))
        assert first.state == second.state == "completed"
        assert first.stdout == second.stdout == b"git version 2.53.0\n"
        assert launches.read_text(encoding="utf-8").count("--version") == 1
        with executable.open("ab") as handle:
            handle.write(b"\0")
        changed = git_read.read_version(native_target, path_value=str(case))
        assert changed.state == "completed" and changed.stdout == b"git version 2.53.0\n"
        assert launches.read_text(encoding="utf-8").count("--version") == 2
        return
    target = tmp_path / "repo"
    target.mkdir()
    marker = tmp_path / "versions"
    exe = _fake_git(tmp_path / "bin", (
        "if [ \"$1\" = \"--version\" ]; then printf x >> '" + str(marker) + "'; "
        "printf 'git version 2.45.0\\n'; exit 0; fi\n"
    ))
    first = git_read.read_version(str(target), path_value=str(exe.parent))
    second = git_read.read_version(str(target), path_value=str(exe.parent))
    assert first.state == second.state == "completed"
    assert first.stdout == second.stdout == b"git version 2.45.0\n"
    assert marker.read_text(encoding="ascii") == "x"

    exe.write_text(
        "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then printf x >> '"
        + str(marker) + "'; printf 'git version 2.46.0\\n'; exit 0; fi\n",
        encoding="utf-8")
    exe.chmod(stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
    changed = git_read.read_version(str(target), path_value=str(exe.parent))
    assert changed.state == "completed" and changed.stdout == b"git version 2.46.0\n"
    assert marker.read_text(encoding="ascii") == "xx"


def _component_stat_rows(path: Path) -> tuple[tuple[str, os.stat_result], ...]:
    names = git_read.files.component_chain(str(path))
    rows = git_read.files.lstat_chain(str(path), leaf_regular=True)
    return tuple(zip(names, rows))


def _changed_stat_fields(before: os.stat_result,
                         after: os.stat_result) -> tuple[str, ...]:
    names = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns",
             "st_ctime_ns")
    return tuple(name for name in names
                 if getattr(before, name) != getattr(after, name))


# Declared exception (internal hook): Hook: monkeypatched git_read.paths.os.read creates a sibling mid-read. Monkeypatches git_read.paths.os.read (an internal seam) to change the executable mid-read; .
def test_executable_digest_refuses_an_unrelated_ancestor_change_during_read(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    exe = _fake_git(tmp_path / "bin", "printf 'git version 2.45.0\\n'\n",
                    name=SELECTED_GIT_NAME)
    sibling = tmp_path / "unrelated-sibling"
    real_read = git_read.paths.os.read
    executable_info = exe.stat()
    captured: dict[str, object] = {}
    created = False

    def create_sibling_after_executable_read(fd: int, size: int) -> bytes:
        nonlocal created
        is_executable = (os.fstat(fd).st_dev, os.fstat(fd).st_ino) == (
            executable_info.st_dev, executable_info.st_ino)
        before = _component_stat_rows(exe) if is_executable and not created else ()
        data = real_read(fd, size)
        if is_executable and not created:
            # File times tick coarsely on Windows and on Linux (every few
            # milliseconds); let the clock move so the new sibling changes them.
            time.sleep(0.05)
            sibling.write_text("unrelated\n", encoding="utf-8")
            after = _component_stat_rows(exe)
            changes = {
                name: _changed_stat_fields(old, new)
                for (name, old), (_, new) in zip(before, after)
                if _changed_stat_fields(old, new)
            }
            captured["changes"] = changes
            created = True
        return data

    monkeypatch.setattr(git_read.paths.os, "read", create_sibling_after_executable_read)
    selected = git_read.select_git(str(target), path_value=str(exe.parent))

    assert created and sibling.read_text(encoding="utf-8") == "unrelated\n"
    changes = captured["changes"]
    # Other processes may touch shared parents (pytest base, system temp) too.
    assert str(tmp_path) in changes, changes
    changed_fields = set(changes[str(tmp_path)])
    # Windows reports creation time as st_ctime, which a new sibling cannot move.
    moved = {"st_mtime_ns"} if os.name == "nt" else {"st_mtime_ns", "st_ctime_ns"}
    assert moved <= changed_fields, changes
    assert changed_fields <= {"st_size", "st_mtime_ns", "st_ctime_ns"}, changes
    after_executable_info = exe.stat()
    assert (git_read.files.checked._stat_key(executable_info)
            == git_read.files.checked._stat_key(after_executable_info))
    assert (git_read.files.checked.executable_component_key(executable_info)
            == git_read.files.checked.executable_component_key(after_executable_info))
    assert selected is not None
    assert selected.digest == hashlib.sha256(exe.read_bytes()).hexdigest()


# Declared exception (internal hook): Hook: monkeypatched git_read.paths.os.read replaces the executable mid-read. Monkeypatches git_read.paths.os.read (an internal seam) to change the executable mid-.
@pytest.mark.skipif(
    os.name == "nt",
    reason=("Windows refuses to replace a file held open (WinError 5), so this "
            "mid-read replacement cannot happen; the same refusal runs natively in "
            "test_executable_change_still_refuses_with_directory_churn[bytes]"))
@pytest.mark.native("posix")
def test_executable_digest_refuses_replacement_during_read(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    exe = _fake_git(tmp_path / "bin", "printf 'git version 2.45.0\\n'\n")
    replacement = tmp_path / "replacement-git"
    replacement.write_text("#!/bin/sh\nprintf 'different\\n'\n", encoding="utf-8")
    replacement.chmod(stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
    executable_info = exe.stat()
    real_read = git_read.paths.os.read
    replaced = False
    sibling = tmp_path / "unrelated-sibling"

    def replace_after_executable_read(fd: int, size: int) -> bytes:
        nonlocal replaced
        is_executable = (os.fstat(fd).st_dev, os.fstat(fd).st_ino) == (
            executable_info.st_dev, executable_info.st_ino)
        data = real_read(fd, size)
        if is_executable and not replaced:
            sibling.write_text("unrelated\n", encoding="utf-8")
            os.replace(replacement, exe)
            replaced = True
        return data

    monkeypatch.setattr(git_read.paths.os, "read", replace_after_executable_read)
    with pytest.raises(git_read.GitReadError,
                       match="executable-changed-during-read"):
        git_read.select_git(str(target), path_value=str(exe.parent))
    assert replaced and sibling.exists()


# Declared exception (internal hook): Hook: monkeypatched git_read.paths.os.read causes directory churn mid-read. Monkeypatches git_read.paths.os.read (an internal seam) to change the executable mid-r.
@pytest.mark.parametrize("change", ["bytes", "timestamp", pytest.param(
    "mode", marks=pytest.mark.skipif(os.name == "nt", reason="Windows lacks executable mode bits"))])
@pytest.mark.native(
    "posix",
    variants=(
        "mode",
    ),
)
def test_executable_change_still_refuses_with_directory_churn(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    exe = _fake_git(tmp_path / "bin", "printf 'git version 2.45.0\\n'\n",
                    name=SELECTED_GIT_NAME)
    sibling = tmp_path / "unrelated-sibling"
    executable_info = exe.stat()
    real_read = git_read.paths.os.read
    changed = False

    def mutate_after_executable_read(fd: int, size: int) -> bytes:
        nonlocal changed
        is_executable = (os.fstat(fd).st_dev, os.fstat(fd).st_ino) == (
            executable_info.st_dev, executable_info.st_ino)
        data = real_read(fd, size)
        if is_executable and not changed:
            sibling.write_text("unrelated\n", encoding="utf-8")
            if change == "bytes":
                exe.write_text("#!/bin/sh\nprintf changed\n", encoding="utf-8")
            elif change == "timestamp":
                info = exe.stat()
                os.utime(exe, ns=(info.st_atime_ns, info.st_mtime_ns + 2_000_000_000))
            else:
                info = exe.stat()
                exe.chmod(info.st_mode ^ stat.S_IXUSR)
            changed = True
        return data

    monkeypatch.setattr(git_read.paths.os, "read", mutate_after_executable_read)
    original_mode = executable_info.st_mode
    try:
        with pytest.raises(git_read.GitReadError,
                           match="executable-changed-during-read"):
            git_read.select_git(str(target), path_value=str(exe.parent))
    finally:
        if change == "mode" and exe.exists():
            exe.chmod(original_mode)
    assert changed and sibling.exists()


# Declared exception (internal hook): Hook: monkeypatched git_read.paths.os.read changes an ancestor mode mid-read. Monkeypatches git_read.paths.os.read (an internal seam) to change the executable mid.
@pytest.mark.skipif(os.name == "nt", reason="POSIX directory mode bits")
@pytest.mark.native("posix")
def test_executable_digest_refuses_persistent_ancestor_mode_change(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    exe = _fake_git(tmp_path / "bin", "printf 'git version 2.45.0\\n'\n")
    directory = exe.parent
    original_mode = stat.S_IMODE(directory.stat().st_mode)
    real_read = git_read.paths.os.read
    changed = False

    def chmod_after_executable_read(fd: int, size: int) -> bytes:
        nonlocal changed
        is_executable = (os.fstat(fd).st_dev, os.fstat(fd).st_ino) == (
            exe.stat().st_dev, exe.stat().st_ino)
        data = real_read(fd, size)
        if is_executable and not changed:
            directory.chmod(original_mode ^ stat.S_IWUSR)
            changed = True
        return data

    monkeypatch.setattr(git_read.paths.os, "read", chmod_after_executable_read)
    try:
        with pytest.raises(git_read.GitReadError,
                           match="executable-changed-during-read"):
            git_read.select_git(str(target), path_value=str(exe.parent))
    finally:
        directory.chmod(original_mode)
    assert changed


# Declared exception (internal hook): Hook: wraps checked_digest to swap the parent directory after digest; public select_git cannot time that race. Distinct from file-replace test.
def test_executable_digest_refuses_directory_replacement(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    exe = _fake_git(tmp_path / "bin", "printf 'git version 2.45.0\\n'\n",
                    name=SELECTED_GIT_NAME)
    directory = exe.parent
    replacement_directory = tmp_path / "bin-original"
    original_digest = git_read.files.checked_digest
    changed = False

    def replace_parent_after_digest(path: str, limit: int):
        nonlocal changed
        result = original_digest(path, limit)
        if not changed:
            os.rename(directory, replacement_directory)
            directory.mkdir()
            os.link(replacement_directory / exe.name, exe)
            changed = True
        return result

    monkeypatch.setattr(git_read.files, "checked_digest", replace_parent_after_digest)
    try:
        with pytest.raises(git_read.GitReadError,
                           match="executable-path-changed"):
            git_read.select_git(str(target), path_value=str(exe.parent))
    finally:
        if exe.exists():
            exe.unlink()
        if directory.exists():
            directory.rmdir()
        if replacement_directory.exists():
            os.rename(replacement_directory, directory)
    assert changed


# Declared exception (internal hook): Hook: monkeypatched git_read.paths.os.read retargets a symlink mid-read. Monkeypatches git_read.paths.os.read (an internal seam) to change the executable mid-read.
def test_executable_path_refuses_lexical_symlink_retarget_during_read(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    first = _fake_git(tmp_path / "first-bin", "printf 'git version 2.45.0\\n'\n",
                      name=SELECTED_GIT_NAME)
    second = _fake_git(tmp_path / "second-bin", "printf 'git version 2.46.0\\n'\n",
                       name=SELECTED_GIT_NAME)
    bindir = tmp_path / "path"
    bindir.mkdir()
    lexical = bindir / SELECTED_GIT_NAME
    lexical.symlink_to(first)
    first_info = first.stat()
    real_read = git_read.paths.os.read
    retargeted = False

    def retarget_after_executable_read(fd: int, size: int) -> bytes:
        nonlocal retargeted
        is_first = (os.fstat(fd).st_dev, os.fstat(fd).st_ino) == (
            first_info.st_dev, first_info.st_ino)
        data = real_read(fd, size)
        if is_first and not retargeted:
            lexical.unlink()
            lexical.symlink_to(second)
            retargeted = True
        return data

    monkeypatch.setattr(git_read.paths.os, "read", retarget_after_executable_read)
    with pytest.raises(git_read.GitReadError, match="executable-path-changed"):
        git_read.select_git(str(target), path_value=str(bindir))
    assert retargeted


def test_old_git_never_receives_an_object_read(
        tmp_path: Path, request: pytest.FixtureRequest,
        monkeypatch: pytest.MonkeyPatch) -> None:
    if os.name == "nt":
        case, native_target = _native_old_git_case(tmp_path, monkeypatch, request)
        result = git_read.run_git(native_target, ("show", "HEAD"),
                                  path_value=str(case))
        assert result.state == "failed"
        assert result.reason == "git-version-below-read-floor"
        assert not (case / "launches.txt").exists()
        return
    target = tmp_path / "repo"
    target.mkdir()
    marker = tmp_path / "object-read"
    body = (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.44.0\\n'; exit 0; fi\n"
        f"printf called > '{marker}'\n"
    )
    executable = _fake_git(tmp_path / "bin", body)
    result = git_read.run_git(str(target), ("show", "HEAD"),
                              path_value=str(executable.parent))
    assert result.state == "failed"
    assert result.reason == "git-version-below-read-floor"
    assert not marker.exists()


def test_old_git_admits_only_reviewed_metadata_config_and_index_list_forms(
        tmp_path: Path, request: pytest.FixtureRequest,
        monkeypatch: pytest.MonkeyPatch) -> None:
    allowed = (
        ("rev-parse", "--show-toplevel"),
        ("rev-parse", "--verify", "-q", "HEAD"),
        ("rev-parse", "--verify", "HEAD"),
        ("config", "--includes", "--null", "--list"),
        ("config", "--list", "--local", "--includes", "--show-origin", "-z"),
        ("config", "-z", "--get-regexp",
         r"core\.filemode|core\.autocrlf|core\.eol|promisor|partialclone"),
        ("ls-files", "-z", "--cached", "--stage"),
        ("ls-files", "-z", "--", "literal.md"),
        ("ls-files", "-z", "-s", "--", "tests"),
    )
    rejected = (
        ("diff", "--cached", "--name-only", "-z"),
        ("diff", "--cached", "--name-status", "-M", "-z"),
        ("diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", "HEAD"),
        ("rev-parse", "--verify", "-q", "HEAD^{commit}"),
        ("rev-parse", "--verify", "HEAD~1"),
        ("config", "-z", "--get-regexp",
         r"core\.filemode|remote[.]origin[.]url|partialclone"),
        ("for-each-ref", "--format=%(objectname)"),
        ("config", "--list", "--global", "--includes", "--show-origin", "-z"),
        ("ls-tree", "-r", "-z", "--full-tree", "HEAD"),
        ("cat-file", "--batch"),
        ("ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--", "tests"),
        ("ls-files", "--others", "--ignored", "--exclude-standard", "--directory",
         "-z", "--", ":(literal)tests", ":(literal)src"),
        ("rev-parse", "--path-format=absolute", "--git-common-dir", "--show-toplevel"),
    )
    if os.name == "nt":
        case, native_target = _native_old_git_case(tmp_path, monkeypatch, request)
        launches = case / "launches.txt"
        for args in allowed:
            result = git_read.run_git(native_target, args, path_value=str(case))
            assert result.state == "completed", (args, result)
        assert len(launches.read_text(encoding="utf-8").splitlines()) == len(allowed)
        launches.unlink()
        for args in rejected:
            result = git_read.run_git(native_target, args, path_value=str(case))
            assert result.state == "failed"
            assert result.reason == "git-version-below-read-floor"
        assert not launches.exists()
        return
    target = tmp_path / "repo"
    target.mkdir()
    marker = tmp_path / "called"
    executable = _fake_git(tmp_path / "bin", (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.44.0\\n'; exit 0; fi\n"
        f"printf called >> '{marker}'\n"
        "printf 'ok\\n'\n"
    ))
    for args in allowed:
        result = git_read.run_git(str(target), args, path_value=str(executable.parent))
        assert result.state == "completed", (args, result)
    assert marker.read_text(encoding="ascii") == "called" * len(allowed)
    marker.unlink()
    for args in rejected:
        result = git_read.run_git(str(target), args, path_value=str(executable.parent))
        assert result.state == "failed"
        assert result.reason == "git-version-below-read-floor"
    assert not marker.exists()


@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
@pytest.mark.skipif(os.name == "nt",
                    reason="the test replaces the POSIX capture function; Windows runs "
                           "the hook-index read in its worker")
def test_hook_index_uses_private_snapshot_and_closed_child_environment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    git = shutil.which("git")
    assert git is not None
    path_value = str(Path(git).parent)
    monkeypatch.setenv("PATH", path_value)
    repo = tmp_path / "repo"
    repo.mkdir()
    env = {"PATH": path_value, "HOME": str(tmp_path),
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}

    def git_run(*args: str) -> None:
        subprocess.run([git, "-C", str(repo), *args], env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, check=True)

    git_run("init", "-q")
    (repo / "a.md").write_text("base\n")
    (repo / "b.md").write_text("base\n")
    git_run("add", "a.md", "b.md")
    git_run("commit", "-qm", "base")
    (repo / "a.md").write_text("staged a\n")
    (repo / "b.md").write_text("staged b\n")
    git_run("add", "a.md", "b.md")
    admin = repo / ".git"
    locator = admin / "next-index-123.lock"
    shutil.copyfile(admin / "index", locator)
    original = git_read.process.posix.capture
    seen: list[str] = []

    def capture(argv, child_env, cwd, timeout, stdout_limit, stderr_limit,
                input_data=None, **options):
        if "diff" in argv:
            snapshot = Path(child_env["GIT_INDEX_FILE"])
            assert snapshot != locator
            assert snapshot.parent != admin
            assert snapshot.read_bytes() == locator.read_bytes()
            assert "GIT_DIR" not in child_env
            seen.append(str(snapshot))
        return original(argv, child_env, cwd, timeout, stdout_limit,
                        stderr_limit, input_data, **options)

    monkeypatch.setattr(git_read.process.posix, "capture", capture)
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "wrong-git-dir"))
    monkeypatch.chdir(repo)
    result = git_read.read_hook_index(
        str(repo), ("diff", "--cached", "--name-only", "-z"),
        index_file=str(locator))
    version = git_read.read_version(str(repo))
    parsed = git_read.reads._parse_version(version.stdout)
    if version.state != "completed" or parsed is None or parsed < (2, 45, 0):
        pytest.skip("real Git 2.45 or newer is required for hook index reads")
    assert result.state == "completed" and result.returncode == 0
    assert result.stdout.split(b"\0")[:-1] == [b"a.md", b"b.md"]
    assert seen and not Path(seen[0]).exists()
    assert locator.exists()

    outside = tmp_path / "outside-index"
    shutil.copyfile(locator, outside)
    rejected = git_read.read_hook_index(
        str(repo), ("diff", "--cached", "--name-only", "-z"),
        index_file=str(outside))
    assert rejected.state == "failed"


@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
def test_hook_index_rejects_wrong_commands_paths_and_malformed_indexes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    git = shutil.which("git")
    assert git is not None
    path_value = str(Path(git).parent)
    monkeypatch.setenv("PATH", path_value)
    _fresh_version_cache()
    repo = tmp_path / "repo"
    repo.mkdir()
    env = {"PATH": path_value, "HOME": str(tmp_path),
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
    subprocess.run([git, "-C", str(repo), "init", "-q"], env=env, check=True)
    (repo / "item").write_text("base\n")
    subprocess.run([git, "-C", str(repo), "add", "item"], env=env, check=True)
    subprocess.run([git, "-C", str(repo), "commit", "-qm", "base"],
                   env=env, check=True)
    admin = repo / ".git"
    malformed = admin / "index.lock"
    malformed.write_bytes(b"not-a-git-index")
    monkeypatch.chdir(repo)

    unsupported = git_read.read_hook_index(str(repo), ("status",))
    assert unsupported.state == "failed"
    assert unsupported.reason == "unsupported-hook-index-read"
    empty = git_read.read_hook_index(
        str(repo), ("diff", "--cached", "--name-only", "-z"), index_file="")
    assert empty.state == "failed" and empty.reason == "hook-index-locator-invalid"
    bad_header = git_read.read_hook_index(
        str(repo), ("diff", "--cached", "--name-only", "-z"),
        index_file=str(malformed))
    assert bad_header.state == "failed" and bad_header.reason == "hook-index-format-invalid"
    malformed.unlink()
    linked = admin / "next-index-1.lock"
    linked.symlink_to(admin / "index")
    linked_result = git_read.read_hook_index(
        str(repo), ("diff", "--cached", "--name-only", "-z"),
        index_file=str(linked))
    assert linked_result.state == "failed"
    linked.unlink()


# Declared exception (internal hook): Hook: monkeypatches the internal capture to drift the index source mid-read; no public route changes the source between snapshot and read.
@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
def test_hook_index_source_drift_discards_read_result(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    git = shutil.which("git")
    assert git is not None
    path_value = str(Path(git).parent)
    monkeypatch.setenv("PATH", path_value)
    repo = tmp_path / "repo"
    repo.mkdir()
    env = {"PATH": path_value, "HOME": str(tmp_path),
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
    subprocess.run([git, "-C", str(repo), "init", "-q"], env=env, check=True)
    (repo / "item").write_text("base\n")
    subprocess.run([git, "-C", str(repo), "add", "item"], env=env, check=True)
    subprocess.run([git, "-C", str(repo), "commit", "-qm", "base"],
                   env=env, check=True)
    (repo / "item").write_text("staged\n")
    subprocess.run([git, "-C", str(repo), "add", "item"], env=env, check=True)
    locator = repo / ".git" / "next-index-2.lock"
    shutil.copyfile(repo / ".git" / "index", locator)
    monkeypatch.chdir(repo)
    _fresh_version_cache()
    # Windows runs Git through its own capture function, so drift the source there.
    seam = "capture_windows_git" if os.name == "nt" else "capture"
    owner = git_read.worker if os.name == "nt" else git_read.process.posix
    original = getattr(owner, seam)

    def mutate_after_read(argv, *args, **kwargs):
        result = original(argv, *args, **kwargs)
        if "diff" in argv:
            locator.write_bytes(b"changed after snapshot")
        return result

    monkeypatch.setattr(owner, seam, mutate_after_read)
    result = git_read.read_hook_index(
        str(repo), ("diff", "--cached", "--name-only", "-z"),
        index_file=str(locator))
    assert result.state == "failed" and result.stdout == b""
    assert result.reason == "hook-index-source-changed"


def test_status_neutralizes_every_configured_filter_before_read(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    marker = tmp_path / "status-argv"
    body = (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        "case \"$*\" in\n"
        "  *config*) printf 'filter.demo.clean\\nrun-clean\\000filter.demo.process\\nrun-process\\000filter.demo.required\\ntrue\\000';;\n"
        f"  *) printf '%s\\n' \"$@\" > '{marker}'; printf clean\\n;;\n"
        "esac\n"
    )
    executable = _fake_git(tmp_path / "bin", body, name=SELECTED_GIT_NAME)
    calls = None
    if os.name == "nt":
        # The shell body above is the POSIX script; here Python gives the same answers.
        def answer(argv: list[str]) -> bytes:
            if "--version" in argv:
                return b"git version 2.45.0\n"
            if "config" in argv:
                return (b"filter.demo.clean\nrun-clean\x00filter.demo.process\n"
                        b"run-process\x00filter.demo.required\ntrue\x00")
            return b"clean\n"

        calls = _script_capture(monkeypatch, answer)
    result = git_read.run_git(str(target), ("-c", "core.quotePath=false",
                                           "status", "--porcelain=v1"),
                              path_value=str(executable.parent))
    assert result.state == "completed" and result.returncode == 0
    argv = (marker.read_text(encoding="utf-8") if calls is None
            else "\n".join(calls[-1][1:]) + "\n")
    assert "filter.demo.clean=" in argv
    assert "filter.demo.smudge=" in argv
    assert "filter.demo.process=" in argv
    assert "filter.demo.required=false" in argv
    assert "core.quotePath=false" in argv


@pytest.mark.skipif(os.name != "posix", reason="POSIX Git filter command control")
@pytest.mark.native("posix")
def test_real_status_cannot_execute_a_mixed_case_clean_filter(tmp_path: Path) -> None:
    real_git = shutil.which("git")
    if not real_git:
        pytest.skip("git not available")
    repo = tmp_path / "repo"
    repo.mkdir()
    env = os.environ.copy()
    env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_AUTHOR_NAME": "Cairn test", "GIT_COMMITTER_NAME": "Cairn test",
                "GIT_AUTHOR_EMAIL": "test@example.invalid",
                "GIT_COMMITTER_EMAIL": "test@example.invalid"})

    def git(*args: str) -> None:
        subprocess.run([real_git, "-C", str(repo), *args], env=env,
                       check=True, capture_output=True)

    git("init", "-q")
    (repo / ".gitattributes").write_text("*.dat filter=DeMo\n", encoding="ascii")
    data = repo / "tracked.dat"
    data.write_bytes(b"aaaa\n")
    git("add", ".gitattributes", "tracked.dat")
    git("commit", "-qm", "fixture")
    marker = tmp_path / "clean-filter-ran"
    git("config", "filter.DeMo.clean",
        f"sh -c 'printf x >> {marker}; cat'")
    git("config", "filter.DeMo.required", "true")
    data.write_bytes(b"bbbb\n")
    unsafe = subprocess.run([real_git, "-C", str(repo), "status", "--porcelain=v1"],
                            env=env, capture_output=True, check=False)
    assert unsafe.returncode == 0 and marker.exists()

    marker.unlink()
    result = git_read.run_git(
        str(repo), ("status", "--porcelain=v1"),
        path_value=str(Path(real_git).resolve().parent),
    )
    assert result.state == "completed" and result.returncode == 0
    assert not marker.exists()


def test_ls_remote_admits_only_the_no_contact_url_query(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    marker = tmp_path / "git-argv"
    executable = _fake_git(
        tmp_path / "bin",
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        f"printf '%s\\n' \"$@\" > '{marker}'\n"
        "printf 'ssh://example.invalid/repo\\n'\nexit 0\n",
        name=SELECTED_GIT_NAME,
    )
    calls = None
    if os.name == "nt":
        # The shell body above is the POSIX script; here Python gives the same answers.
        calls = _script_capture(monkeypatch, lambda argv: (
            b"git version 2.45.0\n" if "--version" in argv
            else b"ssh://example.invalid/repo\n"))
    result = git_read.run_git(
        str(target), ("ls-remote", "--quiet", "--get-url"),
        path_value=str(executable.parent), output_limit=128,
    )
    assert result.state == "completed" and result.returncode == 0
    assert result.stdout == b"ssh://example.invalid/repo\n"
    assert "ls-remote" in (marker.read_text(encoding="utf-8") if calls is None
                           else "\n".join(calls[-1][1:]))

    refused = git_read.run_git(
        str(target), ("ls-remote", "--quiet", "--get-url", "origin"),
        path_value=str(tmp_path / "no-git"),
    )
    assert refused.state == "failed"
    assert refused.reason == "unsupported-read-form"


@pytest.mark.skipif(os.name != "posix", reason="POSIX group ownership control")
@pytest.mark.native("posix")
def test_timeout_kills_the_owned_process_group_and_returns_incomplete(
        tmp_path: Path) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    marker = tmp_path / "surviving-child"
    body = (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        f"(/bin/sleep 0.5; printf leaked > '{marker}') &\nwait\n"
    )
    executable = _fake_git(tmp_path / "bin", body)
    started = time.monotonic()
    result = git_read.run_git(str(target), ("rev-parse", "--show-toplevel"),
                              path_value=str(executable.parent), timeout=0.2)
    elapsed = time.monotonic() - started
    assert result.state == "failed" and result.stdout == b""
    assert elapsed < 3.0
    time.sleep(0.7)
    assert not marker.exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX owned-group cleanup control")
@pytest.mark.native("posix")
def test_normal_git_exit_kills_a_quiet_term_ignoring_descendant(
        tmp_path: Path) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    pid_file = tmp_path / "quiet-child.pid"
    child = (
        "import os,signal,time; from pathlib import Path; "
        "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        f"Path({str(pid_file)!r}).write_text(str(os.getpid())); "
        "time.sleep(60)"
    )
    executable = _fake_git(tmp_path / "bin", (
        "if [ \"$1\" = \"--version\" ]; then "
        "printf 'git version 2.45.0\\n'; exit 0; fi\n"
        f"{shlex.quote(sys.executable)} -c {shlex.quote(child)} "
        ">/dev/null 2>&1 &\n"
        f"while [ ! -f {shlex.quote(str(pid_file))} ]; do /bin/sleep 0.01; done\n"
        "printf 'clean\\n'\n"
    ))
    result = git_read.run_git(
        str(target), ("rev-parse", "--show-toplevel"),
        path_value=str(executable.parent), timeout=60,
    )
    assert result.state == "completed" and result.returncode == 0
    assert pid_file.is_file()
    pid = int(pid_file.read_text(encoding="ascii"))
    deadline = time.monotonic() + 1.0
    try:
        while time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.01)
        else:
            pytest.fail("the quiet owned-group descendant survived normal completion")
    finally:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


@pytest.mark.skipif(os.name != "posix", reason="POSIX bounded-overflow cleanup control")
@pytest.mark.native("posix")
def test_continuous_overflow_cannot_renew_owned_group_cleanup_budget(
        tmp_path: Path) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    pid_file = tmp_path / "flooding-git.pid"
    child = (
        "import os,signal,sys; from pathlib import Path; "
        "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        f"Path({str(pid_file)!r}).write_text(str(os.getpid())); "
        "\nwhile True:\n os.write(1, b'x' * 65536)\n"
    )
    executable = _fake_git(tmp_path / "bin", (
        "if [ \"$1\" = \"--version\" ]; then "
        "printf 'git version 2.45.0\\n'; exit 0; fi\n"
        f"exec {shlex.quote(sys.executable)} -c {shlex.quote(child)}\n"
    ))
    outcome: dict[str, object] = {}

    def invoke() -> None:
        outcome["result"] = git_read.run_git(
            str(target), ("rev-parse", "--show-toplevel"),
            path_value=str(executable.parent), timeout=0.15, output_limit=32,
        )

    started = time.monotonic()
    caller = threading.Thread(target=invoke)
    caller.start()
    caller.join(timeout=2.5)
    pid = int(pid_file.read_text(encoding="ascii")) if pid_file.exists() else None
    try:
        assert not caller.is_alive(), "continuous overflow renewed cleanup indefinitely"
        elapsed = time.monotonic() - started
        assert elapsed < 2.5
        result = outcome["result"]
        assert result.state == "failed" and result.stdout == b""
        assert pid is not None
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)
    finally:
        if caller.is_alive() and pid is not None:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            caller.join(timeout=2)


# Declared exception (internal hook): Hook: patched selector.select raises KeyboardInterrupt mid-read; Ctrl-C timing has no deterministic public route. Distinct from cancel-flag test.
@pytest.mark.skipif(os.name != "posix", reason="POSIX group ownership control")
@pytest.mark.native("posix")
def test_capture_cancellation_kills_and_reaps_its_owned_group(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    marker = tmp_path / "surviving-child"
    ready = tmp_path / "child-ready"
    executable = _fake_git(tmp_path / "bin", (
        f"printf ready > '{ready}'\n"
        f"(/bin/sleep 0.5; printf leaked > '{marker}') &\n"
        "wait\n"
    ))
    original_select = git_read.process.posix.selectors.DefaultSelector.select

    def cancel_after_child_starts(selector, timeout=None):
        deadline = time.monotonic() + 2.0
        while not ready.exists() and time.monotonic() < deadline:
            time.sleep(0.005)
        assert ready.exists()
        raise KeyboardInterrupt

    monkeypatch.setattr(git_read.process.posix.selectors.DefaultSelector, "select",
                        cancel_after_child_starts)
    with pytest.raises(KeyboardInterrupt):
        git_read.process.posix.capture([str(executable)], {}, str(tmp_path), 5.0,
                                    1024, 1024)
    monkeypatch.setattr(git_read.process.posix.selectors.DefaultSelector, "select", original_select)
    time.sleep(0.7)
    assert not marker.exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX helper cancellation control")
@pytest.mark.native("posix")
def test_private_cancellation_flag_closes_a_live_git_descendant(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "repo"
    target.mkdir()
    marker = tmp_path / "surviving-child"
    ready = tmp_path / "child-ready"
    executable = _fake_git(tmp_path / "bin", (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        f"printf started > '{ready}'\n"
        f"(/bin/sleep 0.5; printf leaked > '{marker}') &\n"
        "wait\n"
    ))
    git_read.set_cancel_check(lambda: ready.exists())
    try:
        result = git_read.run_git(
            str(target), ("rev-parse", "--show-toplevel"),
            path_value=str(executable.parent), timeout=60,
        )
    finally:
        git_read.set_cancel_check(None)
    assert result.state == "failed"
    time.sleep(0.7)
    assert not marker.exists()


# Declared exception (internal hook): Hook: monkeypatches the internal kill_posix_group to force the EPERM fallback; no public route makes the OS return EPERM for the owned group.
@pytest.mark.skipif(
    os.name != "posix",
    reason=("POSIX process-group fallback (os.killpg, signal.SIGKILL); Windows "
            "kill-on-close Job control: "
            "test_native_worker_job_close_kills_quiet_live_descendant"))
@pytest.mark.native("posix")
def test_darwin_group_eperm_fallback_requires_exact_bounded_membership(
        monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeProcList:
        argtypes = None
        restype = None

        def __init__(self, byte_count: int, values: tuple[int, ...], error: int = 0):
            self.byte_count = byte_count
            self.values = values
            self.error = error

        def __call__(self, selector, group_id, output, capacity):
            assert selector == 2
            assert capacity == 2 * ctypes.sizeof(ctypes.c_int)
            target = ctypes.cast(output, ctypes.POINTER(ctypes.c_int))
            for index, value in enumerate(self.values):
                target[index] = value
            ctypes.set_errno(self.error)
            return self.byte_count

    class FakeLibrary:
        def __init__(self, proc_listpids):
            self.proc_listpids = proc_listpids

    class MissingLibrary:
        pass

    monkeypatch.setattr(git_read.process.posix.sys, "platform", "darwin")
    monkeypatch.setattr(git_read.process.inspection.ctypes, "CDLL",
                        lambda path, use_errno: FakeLibrary(current))

    def deny_group_signal(group, sig):
        raise PermissionError(errno.EPERM, "denied")

    monkeypatch.setattr(git_read.paths.os, "killpg", deny_group_signal)

    current = FakeProcList(4, (4321,))
    assert git_read.process.posix.kill_posix_group(4321, leader_exited=True)
    current = FakeProcList(0, ())
    assert git_read.process.posix.kill_posix_group(4321, leader_exited=True)
    current = FakeProcList(8, (4321, 4322))
    assert not git_read.process.posix.kill_posix_group(4321, leader_exited=True)
    current = FakeProcList(4, (4321,), errno.EPERM)
    assert not git_read.process.posix.kill_posix_group(4321, leader_exited=True)
    current = FakeProcList(0, (), errno.EPERM)
    assert not git_read.process.posix.kill_posix_group(4321, leader_exited=True)
    current = FakeProcList(3, (4321,))
    assert not git_read.process.posix.kill_posix_group(4321, leader_exited=True)
    current = FakeProcList(4, (4322,))
    assert not git_read.process.posix.kill_posix_group(4321, leader_exited=True)
    current = FakeProcList(8, (4321, 4322))
    assert not git_read.process.posix.kill_posix_group(4321, leader_exited=False)
    current = FakeProcList(4, (4321,))
    monkeypatch.setattr(git_read.process.posix.sys, "platform", "linux")
    assert not git_read.process.posix.kill_posix_group(4321, leader_exited=True)
    monkeypatch.setattr(git_read.process.posix.sys, "platform", "darwin")
    monkeypatch.setattr(git_read.process.inspection.ctypes, "CDLL",
                        lambda path, use_errno: MissingLibrary())
    assert not git_read.process.posix.kill_posix_group(4321, leader_exited=True)


@pytest.mark.parametrize("failure", ("library", "layout", "observation"))
@pytest.mark.skipif(os.name != "posix", reason="POSIX native observer refusal controls")
@pytest.mark.native(
    "posix",
    variants=(
        "layout",
        "library",
        "observation",
    ),
)
def test_native_wait_observer_refuses_unavailable_or_invalid_results(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str) -> None:
    target = tmp_path / "target"
    target.mkdir()
    executable = _fake_git(tmp_path / "bin", "printf 'git version 2.45.0\\n'\n")
    monkeypatch.setattr(git_read.process.posix.sys, "platform", "darwin")
    monkeypatch.delattr(git_read.paths.os, "waitid", raising=False)

    if failure == "library":
        monkeypatch.setattr(git_read.process.inspection.ctypes, "CDLL",
                            lambda *args, **kwargs: (_ for _ in ()).throw(OSError()))
    elif failure == "layout":
        original_sizeof = git_read.process.inspection.ctypes.sizeof

        def wrong_layout(value):
            if value is git_read.process.inspection.ctypes.c_long:
                return 4
            return original_sizeof(value)

        monkeypatch.setattr(git_read.process.inspection.ctypes, "sizeof", wrong_layout)
    else:
        class NativeWaitid:
            argtypes = None
            restype = None

            def __init__(self):
                self.calls = 0

            def __call__(self, kind, pid, output, flags):
                assert (kind, flags) == (1, 0x25)
                info = ctypes.cast(output, ctypes.POINTER(
                    git_read.process.inspection._DarwinSiginfo)).contents
                self.calls += 1
                info.si_signo = signal.SIGCHLD
                info.si_code = 1
                info.si_pid = pid + (1 if self.calls == 1 else 0)
                return 0

        native = NativeWaitid()

        class Library:
            waitid = native

        monkeypatch.setattr(git_read.process.inspection.ctypes, "CDLL",
                            lambda path, use_errno: Library())

    result = git_read.read_version(str(target), path_value=str(executable.parent))
    assert result.state == "failed"


@pytest.mark.skipif(os.name != "posix", reason="POSIX bounded input control")
@pytest.mark.native("posix")
def test_read_origin_from_config_uses_fixed_no_target_argv_and_exact_buffer(
        tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    argv_record = tmp_path / "argv"
    body = (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        f"printf '%s' \"$*\" > '{argv_record}'\n"
        "IFS= read -r first || exit 31\n"
        "IFS= read -r second || exit 32\n"
        "[ \"$first\" = '[remote \"origin\"]' ] || exit 33\n"
        "[ \"$second\" = ' url = https://example.invalid/repo.git' ] || exit 34\n"
        "if IFS= read -r extra; then exit 35; fi\n"
        "printf 'remote.origin.url\\nhttps://example.invalid/repo.git\\000'\n"
    )
    executable = _fake_git(tmp_path / "bin", body)
    config = b'[remote "origin"]\n url = https://example.invalid/repo.git\n'
    result = git_read.read_origin_from_config(
        config, target=target, path_value=str(executable.parent))
    assert result.state == "completed" and result.returncode == 0
    assert result.stdout == b"https://example.invalid/repo.git\0"
    argv = argv_record.read_text(encoding="utf-8")
    assert "config --file - --no-includes --null --get-regexp" in argv
    assert "-C " not in argv and str(target) not in argv


def test_read_origin_rejects_embedded_nul_and_oversize_before_git_probe(
        tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    marker = tmp_path / "version-probed"
    executable = _fake_git(tmp_path / "bin", (
        f"printf probed >> '{marker}'\n"
        "printf 'git version 2.45.0\\n'\n"
    ))
    for config in (b"[remote]\0origin", b"x" * (git_read.ORIGIN_CONFIG_MAX_BYTES + 1)):
        result = git_read.read_origin_from_config(
            config, target=target, path_value=str(executable.parent))
        assert result.state == "failed" and result.stdout == b""
    assert not marker.exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX bounded input control")
@pytest.mark.native("posix")
def test_read_origin_early_exit_cannot_claim_unwritten_input(
        tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    executable = _fake_git(tmp_path / "bin", (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        "printf 'remote.origin.url\\nhttps://example.invalid/repo.git\\000'\n"
        "exit 0\n"
    ))
    config = b"x" * git_read.ORIGIN_CONFIG_MAX_BYTES
    result = git_read.read_origin_from_config(
        config, target=target, path_value=str(executable.parent))
    assert result.state == "failed" and result.stdout == b""


@pytest.mark.skipif(os.name != "posix", reason="POSIX bounded input control")
@pytest.mark.native("posix")
def test_read_origin_discards_include_paths_and_origin_on_parser_refusal(
        tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    executable = _fake_git(tmp_path / "bin", (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        "/bin/cat > /dev/null\n"
        "printf 'include.path\\n/private/secret\\000remote.origin.url\\n"
        "https://example.invalid/repo.git\\000'\n"
    ))
    result = git_read.read_origin_from_config(
        b"[remote]\n", target=target, path_value=str(executable.parent))
    assert result.state == "failed" and result.stdout == b""
    assert b"secret" not in result.stdout and result.reason == "origin-config-result-unavailable"


@pytest.mark.skipif(os.name != "posix", reason="POSIX bounded input control")
@pytest.mark.native("posix")
def test_read_origin_bounds_input_while_draining_both_output_streams(
        tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    executable = _fake_git(tmp_path / "bin", (
        "if [ \"$1\" = \"--version\" ]; then printf 'git version 2.45.0\\n'; exit 0; fi\n"
        "/usr/bin/head -c 20000 /dev/zero | /usr/bin/tr '\\000' o\n"
        "/usr/bin/head -c 10000 /dev/zero | /usr/bin/tr '\\000' e >&2\n"
        "exit 0\n"
    ))
    result = git_read.read_origin_from_config(
        b"x" * git_read.ORIGIN_CONFIG_MAX_BYTES, target=target,
        path_value=str(executable.parent))
    assert result.state == "failed" and result.stdout == b""


@pytest.mark.skipif(shutil.which("git") is None, reason="real Git control unavailable")
def test_read_origin_uses_git_parser_for_quoted_and_continued_values(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _fresh_version_cache()
    target = tmp_path / "target"
    target.mkdir()
    git_path = shutil.which("git")
    assert git_path is not None
    path_value = str(Path(git_path).parent)
    version = git_read.read_version(target, path_value=path_value)
    parsed_version = git_read.reads._parse_version(version.stdout)
    if version.state != "completed" or parsed_version is None \
            or parsed_version < (2, 44, 0):
        pytest.skip("real Git 2.44 or newer is required for the config control")
    for config, expected in (
            (b'[remote "origin"]\n url = "https://example.invalid/path with spaces.git"\n',
             b"https://example.invalid/path with spaces.git\0"),
            (b'[remote "origin"]\n url = https://example.invalid/\\\nrepo.git\n',
             b"https://example.invalid/repo.git\0")):
        result = git_read.read_origin_from_config(
            config, target=target, path_value=path_value)
        assert result.state == "completed" and result.returncode == 0
        assert result.stdout == expected


_WORKTREE_EXTENSION = b"[extensions]\n\tworktreeConfig = true\n"
_WORKTREE_ORIGIN = b'[remote "origin"]\n\turl = https://example.invalid/repo.git\n'


def _real_git_config_control(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, str]:
    """A target folder and PATH for real Git 2.44 or newer, else skip the control."""
    _fresh_version_cache()
    target = tmp_path / "target"
    target.mkdir()
    git_path = shutil.which("git")
    if git_path is None:
        pytest.skip("real Git control unavailable")
    path_value = str(Path(git_path).parent)
    version = git_read.read_version(target, path_value=path_value)
    parsed_version = git_read.reads._parse_version(version.stdout)
    if version.state != "completed" or parsed_version is None \
            or parsed_version < (2, 44, 0):
        pytest.skip("real Git 2.44 or newer is required for the config control")
    return target, path_value


@pytest.mark.parametrize(("config", "expected"), [
    (_WORKTREE_EXTENSION + _WORKTREE_ORIGIN, b"https://example.invalid/repo.git\0"),
    (_WORKTREE_EXTENSION
     + b'[remote "origin"]\n\turl = git@example.invalid:team/project.git\n',
     b"git@example.invalid:team/project.git\0"),
    (_WORKTREE_ORIGIN + _WORKTREE_EXTENSION, b"https://example.invalid/repo.git\0"),
], ids=["https", "ssh", "extension-after-origin"])
def test_read_origin_ignores_the_worktree_config_extension(
        config: bytes, expected: bytes, tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch) -> None:
    target, path_value = _real_git_config_control(tmp_path, monkeypatch)
    result = git_read.read_origin_from_config(
        config, target=target, path_value=path_value)
    assert result.state == "completed" and result.returncode == 0
    assert result.stdout == expected


@pytest.mark.parametrize("config", [
    _WORKTREE_EXTENSION + b"[include]\n\tpath = /synthetic/other-config\n"
    + _WORKTREE_ORIGIN,
    _WORKTREE_EXTENSION + b'[includeIf "gitdir:/synthetic/"]\n\tpath = /synthetic/c\n'
    + _WORKTREE_ORIGIN,
    _WORKTREE_EXTENSION,
    _WORKTREE_EXTENSION
    + b'[remote "origin"]\n\turl = https://example.invalid/a.git\n'
    + b"\turl = https://example.invalid/b.git\n",
    _WORKTREE_EXTENSION + b'[remote "origin"]\n\turl =\n',
    _WORKTREE_EXTENSION + b'[remote "origin"]\n\turl\n',
], ids=["include", "includeif", "no-origin", "two-origins", "empty-origin",
        "valueless-origin"])
def test_read_origin_with_the_worktree_config_extension_still_refuses_other_shapes(
        config: bytes, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target, path_value = _real_git_config_control(tmp_path, monkeypatch)
    result = git_read.read_origin_from_config(
        config, target=target, path_value=path_value)
    assert result.state == "failed" and result.stdout == b""


def test_read_origin_excludes_git_from_every_supplied_root(tmp_path: Path) -> None:
    target = tmp_path / "target"
    source = tmp_path / "source"
    target.mkdir()
    (source / ".git").mkdir(parents=True)
    marker = tmp_path / "version-probed"
    executable = _fake_git(source / "bin", (
        f"printf probed >> '{marker}'\n"
        "printf 'git version 2.45.0\\n'\n"
    ), name=SELECTED_GIT_NAME)
    result = git_read.read_origin_from_config(
        b"[remote]\n", target=target, excluded_roots=(source,),
        path_value=str(executable.parent))
    assert result.state == "failed" and result.stdout == b""
    assert not marker.exists()


NATIVE_GIT_FIXTURE = ROOT / "tests/fixtures/native_git_fixture.cs"
NATIVE_CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")


@pytest.fixture(scope="session")
def native_git_exe(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if os.name != "nt":
        pytest.skip("native Windows worker controls")
    assert NATIVE_CSC.is_file(), "the authorized Windows compiler is unavailable"
    output = tmp_path_factory.mktemp("cairn-native-git") / "git.exe"
    compiled = subprocess.run(
        [str(NATIVE_CSC), "/nologo", "/out:" + str(output), str(NATIVE_GIT_FIXTURE)],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=30, check=False)
    assert compiled.returncode == 0, compiled.stderr.decode("utf-8", "replace")
    assert output.is_file()
    return output


def _native_git_case(tmp_path: Path, native_git_exe: Path, mode: str,
                     ready_event: str = "", release_event: str = ""):
    case = tmp_path / "case"
    case.mkdir()
    executable = case / "git.exe"
    shutil.copyfile(native_git_exe, executable)
    (case / "control.txt").write_text(
        f"{mode}\nready={ready_event}\nrelease={release_event}\n", encoding="ascii")
    target = tmp_path / "target"
    target.mkdir()
    git_read.reads._VERSION_CACHE.clear()
    return case, target, executable


def _native_wait_for(path: Path, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    event = __import__("threading").Event()
    while not path.exists() and time.monotonic() < deadline:
        event.wait(0.01)
    assert path.is_file(), f"native fixture did not reach {path.name}"


def _native_process_handle(pid: int):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel.WaitForSingleObject.restype = ctypes.c_uint32
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.CloseHandle.restype = ctypes.c_int
    kernel.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel.TerminateProcess.restype = ctypes.c_int
    handle = kernel.OpenProcess(0x00100001, 0, pid)  # SYNCHRONIZE | PROCESS_TERMINATE
    assert handle, f"could not capture owned child handle for pid {pid}"
    return kernel, handle


def _native_named_event():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_wchar_p]
    kernel.CreateEventW.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel.WaitForSingleObject.restype = ctypes.c_uint32
    kernel.SetEvent.argtypes = [ctypes.c_void_p]
    kernel.SetEvent.restype = ctypes.c_int
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.CloseHandle.restype = ctypes.c_int
    name = "CairnGit-" + uuid.uuid4().hex
    handle = kernel.CreateEventW(None, 1, 0, name)
    assert handle, "could not create owned fixture synchronization event"
    return kernel, handle, name


@pytest.fixture
def native_pipe_threads(monkeypatch: pytest.MonkeyPatch):
    records = []
    if os.name == "nt":
        original = threading.Thread

        class RecordingThread(original):
            def __init__(self, *args, **kwargs):
                target = kwargs.get("target", args[0] if args else None)
                super().__init__(*args, **kwargs)
                if getattr(target, "__name__", "") in {"drain", "transmit"}:
                    records.append(self)

        monkeypatch.setattr(threading, "Thread", RecordingThread)
    yield records
    assert all(not thread.is_alive() for thread in records), \
        "a native helper reader or writer thread remained alive after the call"


def _native_wait_handle(kernel, handle, timeout_ms: int) -> int:
    return int(kernel.WaitForSingleObject(handle, timeout_ms))


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_git_fixture_compiles_and_runs_owned_control(
        tmp_path: Path, native_git_exe: Path) -> None:
    case = tmp_path / "smoke"
    case.mkdir()
    executable = case / "git.exe"
    shutil.copyfile(native_git_exe, executable)
    (case / "control.txt").write_text("ordinary\nready=\nrelease=\n", encoding="ascii")
    completed = subprocess.run(
        [str(executable), "--version"], cwd=case, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5, check=False)
    assert completed.returncode == 0
    assert completed.stdout == b"git version 2.53.0\n"
    assert (case / "launches.txt").read_text(encoding="utf-8").strip() == "--version"

    kernel, ready, ready_name = _native_named_event()
    _release_kernel, release, release_name = _native_named_event()
    direct_root = tmp_path / "direct"
    direct_root.mkdir()
    case, _target, executable = _native_git_case(
        direct_root, native_git_exe, "quiet-descendant", ready_name, release_name)
    direct = subprocess.Popen(
        [str(executable), "rev-parse"], cwd=case, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False, close_fds=True)
    assert direct.stdout is not None and direct.stderr is not None
    output: dict[str, bytes] = {}
    stdout_done = threading.Event()
    stderr_done = threading.Event()

    def collect(stream, key: str, done: threading.Event) -> None:
        try:
            output[key] = stream.read()
        finally:
            done.set()

    stdout_reader = threading.Thread(target=collect,
                                     args=(direct.stdout, "stdout", stdout_done), daemon=True)
    stderr_reader = threading.Thread(target=collect,
                                     args=(direct.stderr, "stderr", stderr_done), daemon=True)
    stdout_reader.start()
    stderr_reader.start()
    child_kernel = None
    child_handle = None
    try:
        assert _native_wait_handle(kernel, ready, 5000) == 0
        child_pid = int((case / "child.pid").read_text(encoding="ascii"))
        child_kernel, child_handle = _native_process_handle(child_pid)
        assert _native_wait_handle(child_kernel, child_handle, 0) == 258
        _release_kernel.SetEvent(release)
        assert direct.wait(timeout=5) == 0
        assert _native_wait_handle(child_kernel, child_handle, 0) == 258
        stdout_closed = stdout_done.wait(2)
        stderr_closed = stderr_done.wait(2)
        assert stdout_closed and stderr_closed, \
            "quiet fixture descendant retained an original captured pipe"
        assert output["stdout"] == b"true\r\n" and output["stderr"] == b""
    finally:
        if child_kernel is not None and child_handle:
            if _native_wait_handle(child_kernel, child_handle, 0) == 258:
                child_kernel.TerminateProcess(child_handle, 1)
                _native_wait_handle(child_kernel, child_handle, 5000)
            child_kernel.CloseHandle(child_handle)
        if direct.poll() is None:
            direct.kill()
            direct.wait(timeout=5)
        for stream in (direct.stdin, direct.stdout, direct.stderr):
            if stream is not None:
                stream.close()
        stdout_reader.join(5)
        stderr_reader.join(5)
        kernel.CloseHandle(ready)
        _release_kernel.CloseHandle(release)


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_positive_version_and_closed_input_eof(
        tmp_path: Path, native_git_exe: Path, native_pipe_threads,
        monkeypatch: pytest.MonkeyPatch) -> None:
    case, target, _executable = _native_git_case(tmp_path, native_git_exe, "ordinary")
    version = git_read.read_version(target, path_value=str(case))
    assert version.state == "completed" and version.stdout == b"git version 2.53.0\n"
    replaced_source = tmp_path / "replaced_reader.py"
    replaced_source.write_text("raise SystemExit(42)\n", encoding="utf-8")
    for member in git_read.PACKAGE_FILES:
        module = git_read if member == "__init__.py" else getattr(git_read, member[:-3])
        monkeypatch.setattr(module, "__file__", str(replaced_source))
    result = git_read.run_git(target, ("rev-parse", "--is-inside-work-tree"),
                              path_value=str(case), timeout=60)
    assert result.state == "completed" and result.returncode == 0
    assert result.stdout == b"true\r\n"
    assert (case / "ordinary-eof.txt").read_text(encoding="ascii") == "eof"
    assert "--version" in (case / "launches.txt").read_text(encoding="utf-8")


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_origin_config_writes_exact_buffer_then_eof(
        tmp_path: Path, native_git_exe: Path, native_pipe_threads) -> None:
    case, target, _executable = _native_git_case(tmp_path, native_git_exe, "ordinary")
    config = b'[remote "origin"]\n url = https://example.invalid/repo.git\n'
    result = git_read.read_origin_from_config(
        config, target=target, path_value=str(case), timeout=3)
    assert result.state == "completed" and result.returncode == 0
    assert result.stdout == b"https://example.invalid/repo.git\0"
    assert (case / "config-eof.txt").read_text(encoding="ascii") == str(len(config))


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.parametrize(("mode", "marker"), [
    ("stdout-flood", "stdout"), ("stderr-flood", "stderr"),
])
@pytest.mark.native(
    "nt",
    variants=(
        "stderr-flood-stderr",
        "stdout-flood-stdout",
    ),
)
def test_native_worker_rejects_each_output_cap_overflow(
        mode: str, marker: str, tmp_path: Path, native_git_exe: Path,
        native_pipe_threads) -> None:
    case, target, _executable = _native_git_case(tmp_path, native_git_exe, mode)
    result = git_read.read_origin_from_config(
        b'[remote "origin"]\n url = https://example.invalid/repo.git\n',
        target=target, path_value=str(case), timeout=2)
    assert result.state == "failed" and result.stdout == b""
    assert (case / "ready.txt").read_text(encoding="ascii") == marker


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_version_hang_is_not_absence_or_empty_success(
        tmp_path: Path, native_git_exe: Path, native_pipe_threads) -> None:
    case, target, _executable = _native_git_case(tmp_path, native_git_exe, "version-hang")
    result = git_read.read_origin_from_config(
        b'[remote "origin"]\n url = https://example.invalid/repo.git\n',
        target=target, path_value=str(case), timeout=5)
    assert result.state == "failed" and result.stdout == b""
    assert (case / "ready.txt").read_text(encoding="ascii") == "version"


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_config_hang_is_not_absence_or_empty_success(
        tmp_path: Path, native_git_exe: Path, native_pipe_threads) -> None:
    case, target, _executable = _native_git_case(tmp_path, native_git_exe, "config-hang")
    result = git_read.read_origin_from_config(
        b'[remote "origin"]\n url = https://example.invalid/repo.git\n',
        target=target, path_value=str(case), timeout=5)
    assert result.state == "failed" and result.stdout == b""
    assert (case / "ready.txt").read_text(encoding="ascii") == "config"


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_early_config_exit_cannot_claim_unwritten_input(
        tmp_path: Path, native_git_exe: Path, native_pipe_threads) -> None:
    case, target, _executable = _native_git_case(
        tmp_path, native_git_exe, "early-config-exit")
    config = b"x" * git_read.ORIGIN_CONFIG_MAX_BYTES
    result = git_read.read_origin_from_config(
        config, target=target, path_value=str(case), timeout=3)
    assert result.state == "failed" and result.stdout == b""
    assert (case / "ready.txt").read_text(encoding="ascii") == "early-config"


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_timeout_kills_pipe_holding_git_descendant(
        tmp_path: Path, native_git_exe: Path, native_pipe_threads) -> None:
    kernel, ready, ready_name = _native_named_event()
    case, target, _executable = _native_git_case(
        tmp_path, native_git_exe, "hold-pipes", ready_name)
    outcome: dict[str, object] = {}

    def invoke() -> None:
        outcome["result"] = git_read.run_git(
            target, ("rev-parse", "--is-inside-work-tree"),
            path_value=str(case), timeout=6)

    caller = threading.Thread(target=invoke)
    caller.start()
    process_kernel = None
    handle = None
    try:
        assert _native_wait_handle(kernel, ready, 5000) == 0
        pid = int((case / "child.pid").read_text(encoding="ascii"))
        process_kernel, handle = _native_process_handle(pid)
        assert _native_wait_handle(process_kernel, handle, 0) == 258  # WAIT_TIMEOUT while owned
        caller.join(20)
        assert not caller.is_alive()
        result = outcome["result"]
        assert result.state == "failed" and result.stdout == b""
        assert _native_wait_handle(process_kernel, handle, 15000) == 0  # WAIT_OBJECT_0
    finally:
        if process_kernel is not None and handle:
            if _native_wait_handle(process_kernel, handle, 0) == 258:
                process_kernel.TerminateProcess(handle, 1)
                _native_wait_handle(process_kernel, handle, 5000)
            process_kernel.CloseHandle(handle)
        kernel.CloseHandle(ready)
        caller.join(5)


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_job_close_kills_quiet_live_descendant(
        tmp_path: Path, native_git_exe: Path, native_pipe_threads) -> None:
    kernel, ready, ready_name = _native_named_event()
    _release_kernel, release, release_name = _native_named_event()
    case, target, _executable = _native_git_case(
        tmp_path, native_git_exe, "quiet-descendant", ready_name, release_name)
    outcome: dict[str, object] = {}

    def invoke() -> None:
        outcome["result"] = git_read.run_git(
            target, ("rev-parse", "--is-inside-work-tree"),
            path_value=str(case), timeout=60)

    caller = threading.Thread(target=invoke)
    caller.start()
    process_kernel = None
    handle = None
    try:
        assert _native_wait_handle(kernel, ready, 5000) == 0
        pid = int((case / "child.pid").read_text(encoding="ascii"))
        process_kernel, handle = _native_process_handle(pid)
        assert _native_wait_handle(process_kernel, handle, 0) == 258
        _release_kernel.SetEvent(release)
        caller.join(8)
        assert not caller.is_alive()
        result = outcome["result"]
        assert result.state == "completed" and result.stdout == b"true\r\n", result
        assert _native_wait_handle(process_kernel, handle, 5000) == 0
    finally:
        if process_kernel is not None and handle:
            if _native_wait_handle(process_kernel, handle, 0) == 258:
                process_kernel.TerminateProcess(handle, 1)
                _native_wait_handle(process_kernel, handle, 5000)
            process_kernel.CloseHandle(handle)
        kernel.CloseHandle(ready)
        _release_kernel.CloseHandle(release)
        caller.join(5)


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_job_setup_failure_precedes_git_launch(
        tmp_path: Path, native_git_exe: Path, native_pipe_threads) -> None:
    case, target, _executable = _native_git_case(tmp_path, native_git_exe, "ordinary")
    positive = git_read.read_version(target, path_value=str(case))
    assert positive.state == "completed" and positive.stdout == b"git version 2.53.0\n"

    source = git_read.process.__cairn_sources__["jobs.py"]
    old = b"job, 9, C.byref(limits), C.sizeof(limits)"
    new = b"job, 0x7fffffff, C.byref(limits), C.sizeof(limits)"
    assert old in source
    broken = _load_reader({"jobs.py": source.replace(old, new, 1)})
    (case / "launches.txt").unlink()
    result = broken.read_version(target, path_value=str(case))
    assert result.state == "failed" and result.stdout == b""
    assert not (case / "launches.txt").exists()


@pytest.mark.skipif(os.name != "nt", reason="native Windows worker controls")
@pytest.mark.native("nt")
def test_native_worker_cancellation_cleans_worker_and_owned_threads(
        tmp_path: Path, native_git_exe: Path, monkeypatch: pytest.MonkeyPatch,
        native_pipe_threads) -> None:
    case, target, _executable = _native_git_case(tmp_path, native_git_exe, "version-hang")
    original_popen = git_read.process.windows.subprocess.Popen
    owned_workers = []

    def record_popen(*args, **kwargs):
        process = original_popen(*args, **kwargs)
        owned_workers.append(process)
        return process

    def interrupt_supervision(_seconds: float) -> None:
        _native_wait_for(case / "ready.txt", timeout=5)
        raise KeyboardInterrupt

    monkeypatch.setattr(git_read.process.windows.subprocess, "Popen", record_popen)
    monkeypatch.setattr(git_read.reads.time, "sleep", interrupt_supervision)
    try:
        with pytest.raises(KeyboardInterrupt):
            git_read.read_version(target, path_value=str(case))
        assert (case / "ready.txt").read_text(encoding="ascii") == "version"
        assert owned_workers, "the native worker process was not created"
        assert all(process.poll() is not None for process in owned_workers), \
            "cancellation propagated before the isolated worker was stopped"
        assert native_pipe_threads and all(not thread.is_alive()
                                           for thread in native_pipe_threads), \
            "cancellation propagated with a worker reader or writer thread alive"
    finally:
        for process in owned_workers:
            if process.poll() is None:
                process.kill()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        for thread in native_pipe_threads:
            thread.join(5)
        for process in owned_workers:
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except OSError:
                        pass


# ---- Windows worker failure reasons (adopter defect 63.1) ----------------------

_EXCEPTION_MARKER = "EXCMARK"


def _run_worker_bootstrap(stdin: bytes) -> "subprocess.CompletedProcess[bytes]":
    return subprocess.run([sys.executable, "-I", "-c", git_read.worker._WINDOWS_BOOTSTRAP],
                          input=stdin, capture_output=True, timeout=60, check=False)


def _worker_payload(source: bytes, pin: str | None = None) -> bytes:
    """A worker request carrying the real startup helper and a two-file package
    whose ``worker.py`` is *source*; *pin* replaces that file's pin."""
    startup = _STARTUP.read_bytes()
    files = {"__init__.py": b"PACKAGE_FILES = ('__init__.py', 'worker.py')\nfrom . import worker\n",
             "worker.py": source}
    pins = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    if pin is not None:
        pins["worker.py"] = pin
    return json.dumps({
        **git_read.worker.service_payload(),
        "startup": base64.b64encode(startup).decode("ascii"),
        "startup_pin": hashlib.sha256(startup).hexdigest(),
        "files": {name: base64.b64encode(data).decode("ascii") for name, data in files.items()},
        "pins": pins}).encode("ascii")


def _worker_stub(returns: str) -> bytes:
    return ("import types\n"
            "def windows_worker_run(request):\n"
            f"    return {returns}\n").encode("ascii")


@pytest.mark.parametrize(("payload", "reason"), [
    pytest.param(b"this is not json", "worker-request-invalid", id="not-json"),
    pytest.param(b"x" * 2097153, "worker-request-invalid", id="over-two-mib"),
    pytest.param(_worker_payload(b"VALUE = 1\n", pin="0" * 64),
                 "worker-source-mismatch", id="wrong-digest"),
    pytest.param(_worker_payload(b'raise RuntimeError("EXCMARK")\n'),
                 "worker-load-failed", id="source-raises-when-loaded"),
    pytest.param(_worker_payload(
        b'def windows_worker_run(request):\n    raise RuntimeError("EXCMARK")\n'),
        "worker-run-failed", id="run-raises"),
    pytest.param(_worker_payload(_worker_stub("None")),
                 "worker-reply-failed", id="run-returns-none"),
])
def test_worker_bootstrap_names_the_failed_stage_and_never_the_exception(
        payload: bytes, reason: str) -> None:
    done = _run_worker_bootstrap(payload)
    assert done.returncode == 2
    assert json.loads(done.stdout) == {
        "state": "failed", "returncode": None, "stdout": "", "reason": reason}
    assert _EXCEPTION_MARKER.encode("ascii") not in done.stdout + done.stderr


@pytest.mark.parametrize(("returns", "forwarded"), [
    pytest.param('types.SimpleNamespace(state="failed", returncode=None, stdout=b"", '
                 'reason="\\x1b[2J")', "\x1b[2J", id="escape-sequence-stays-json-escaped"),
    pytest.param('types.SimpleNamespace(state="failed", returncode=None, stdout=b"", '
                 'reason="worker-run-failed")', "worker-run-failed", id="member-forwarded"),
    pytest.param('types.SimpleNamespace(state="failed", returncode=None, stdout=b"", '
                 'reason=123)', None, id="non-string-reason-dropped"),
    pytest.param('types.SimpleNamespace(state="completed", returncode=0, stdout=b"ok", '
                 'reason="worker-run-failed")', None, id="completed-carries-no-reason"),
])
def test_worker_bootstrap_forwards_only_a_string_reason_of_a_failed_result(
        returns: str, forwarded: str | None) -> None:
    done = _run_worker_bootstrap(_worker_payload(_worker_stub(returns)))
    assert done.returncode == 0
    assert b"\x1b" not in done.stdout
    reply = json.loads(done.stdout)
    if forwarded is None:
        assert "reason" not in reply
    else:
        assert reply["reason"] == forwarded


def _worker_reply(state: str = "failed", **extra: object) -> bytes:
    reply: dict[str, object] = {"state": state, "returncode": None, "stdout": ""}
    reply.update(extra)
    return json.dumps(reply).encode("ascii")


@pytest.mark.parametrize("hostile", [
    pytest.param("\x1b[2J", id="escape-sequence"),
    pytest.param("worker-run-failed\n", id="trailing-newline"),
    pytest.param("C:\\Users\\bob\\repo", id="windows-path"),
    pytest.param("a" * 10000, id="ten-thousand-characters"),
    pytest.param(123, id="integer"),
    pytest.param(["worker-run-failed"], id="list"),
    pytest.param("worker-run-timeout", id="plausible-code-outside-the-set"),
    pytest.param("worker-incomplete", id="the-fallback-itself"),
])
def test_worker_reply_accepts_a_reason_only_by_exact_match_against_the_set(
        hostile: object) -> None:
    for raw in (_worker_reply(reason=hostile), _worker_reply()):
        result = git_read.worker._worker_reply_result(raw, 1000, 7)
        assert result.state == "failed" and result.stdout == b""
        assert result.reason == "worker-incomplete"


def test_worker_reply_reads_a_member_only_from_a_failed_reply_and_never_from_a_completed_one(
        ) -> None:
    result = git_read.worker._worker_reply_result(
        _worker_reply(reason="worker-run-failed", returncode=3), 1000, 7)
    assert result == git_read.ReadResult("failed", 3, b"", "worker-run-failed")
    ok = base64.b64encode(b"ok").decode("ascii")
    completed = git_read.worker._worker_reply_result(
        _worker_reply("completed", returncode=0, stdout=ok,
                      reason="worker-run-failed"), 1000, 7)
    assert completed == git_read.ReadResult("completed", 0, b"ok", None)
    parse_failure = git_read.worker._worker_reply_result(b"not json", 1000, 7)
    assert parse_failure == git_read.ReadResult("failed", 7, b"", "worker-incomplete")


def _worker_request(directory: Path, **override: object) -> dict[str, object]:
    request: dict[str, object] = {
        "operation": "read", "env": {}, "cwd": str(directory), "timeout": 5.0,
        "stdout_limit": 100, "stderr_limit": 100, "target": str(directory),
        "snapshot": ["lexical", "resolved", [1, 2], 3, 4, 5, 6, "0" * 64],
        "exclusions": [str(directory)],
    }
    request.update(override)
    return request


# Declared exception (internal hook): Hook: replaces git_read.worker._worker_job, _assert_off_target and _snapshot_still_matches, the seams inside the real windows_worker_run; a Windows run would otherwise place the test process in a job object, and the failures forwarded here cannot be produced from outside the worker.
def test_real_worker_run_forwards_only_set_members_and_hides_everything_else(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(git_read.worker, "_worker_job", lambda: None)
    invalid = git_read.worker.windows_worker_run(_worker_request(tmp_path, env=5))
    assert invalid == git_read.ReadResult("failed", None, b"", "worker-request-invalid")

    monkeypatch.setattr(git_read.paths, "assert_off_target", lambda *args, **kwargs: None)
    monkeypatch.setattr(git_read.paths, "snapshot_still_matches", lambda snapshot: False)
    forwarded = git_read.worker.windows_worker_run(_worker_request(tmp_path))
    assert forwarded == git_read.ReadResult(
        "failed", None, b"", "executable-changed-before-launch")

    for exc in (git_read.GitReadError("C:\\Users\\bob"), RuntimeError(_EXCEPTION_MARKER)):
        def refuse(snapshot, exc=exc):
            raise exc
        monkeypatch.setattr(git_read.paths, "snapshot_still_matches", refuse)
        hidden = git_read.worker.windows_worker_run(_worker_request(tmp_path))
        assert hidden == git_read.ReadResult("failed", None, b"", "worker-run-failed")
        assert _EXCEPTION_MARKER not in repr(hidden) and "bob" not in repr(hidden)


def test_worker_reason_set_is_a_closed_literal_that_names_every_helper_failure() -> None:
    text = HELPER_TEXT
    reasons = git_read.worker._WORKER_REASONS
    assert isinstance(reasons, frozenset)
    for member in reasons:
        assert re.fullmatch(r"[a-z][a-z0-9-]{2,63}", member), member
        assert f'"{member}"' in text, member
    for message in re.findall(r'GitReadError\("([a-z0-9-]*)"\)', text):
        assert message in reasons, message
    for stage in ("worker-request-invalid", "worker-source-mismatch",
                  "worker-load-failed", "worker-run-failed", "worker-reply-failed",
                  "process-or-cleanup-incomplete", "git-start-failed"):
        assert stage in reasons, stage
    assert "worker-incomplete" not in reasons
    literal = next(
        node.value for node in ast.parse(text).body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "_WORKER_REASONS"
                for target in node.targets))
    assert (isinstance(literal, ast.Call) and isinstance(literal.func, ast.Name)
            and literal.func.id == "frozenset" and len(literal.args) == 1
            and isinstance(literal.args[0], ast.Set))
    elements = literal.args[0].elts
    assert all(isinstance(element, ast.Constant) and isinstance(element.value, str)
               for element in elements)
    assert len(elements) == len(reasons)


_HOOK_INDEX_EXPECTED = {
    ("diff", "--cached", "--name-only", "-z"): b"a.md\0",
    ("diff", "--cached", "--name-status", "-M", "-z"): b"M\0a.md\0",
    ("ls-files", "-z", "--cached", "--stage"): b"100644 b06133acd1c62f908814738d9f1442dc034aea96 0\ta.md\0",
}


def _hook_index_repo(directory: Path,
                     monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """One repository with a staged change, and the private copy of its index."""
    git = shutil.which("git")
    assert git is not None
    path_value = str(Path(git).parent)
    monkeypatch.setenv("PATH", path_value)
    repo = directory / "repo"
    repo.mkdir()
    env = {"PATH": path_value, "HOME": str(directory),
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}

    def git_run(*args: str) -> None:
        subprocess.run([git, "-C", str(repo), *args], env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, check=True)

    git_run("init", "-q")
    (repo / "a.md").write_bytes(b"base\n")
    git_run("add", "a.md")
    git_run("commit", "-qm", "base")
    (repo / "a.md").write_bytes(b"staged a\n")
    git_run("add", "a.md")
    locator = repo / ".git" / "next-index-123.lock"
    shutil.copyfile(repo / ".git" / "index", locator)
    monkeypatch.chdir(repo)
    return repo, locator


@pytest.mark.skipif(os.name != "nt", reason="the real Windows worker runs only on Windows")
@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
@pytest.mark.native("nt")
def test_hook_index_reads_staged_paths_through_the_real_windows_worker(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, locator = _hook_index_repo(tmp_path.resolve(), monkeypatch)
    _fresh_version_cache()
    version = git_read.read_version(str(repo))
    parsed = git_read.reads._parse_version(version.stdout)
    if version.state != "completed" or parsed is None or parsed < (2, 45, 0):
        pytest.skip("real Git 2.45 or newer is required for hook index reads")
    for form in sorted(git_read._HOOK_INDEX_READS):
        result = git_read.read_hook_index(str(repo), form, index_file=str(locator))
        assert (result.state, result.returncode) == ("completed", 0), result.reason
        assert result.stdout == _HOOK_INDEX_EXPECTED[form]


@pytest.mark.native("nt")
@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
def test_a_git_read_through_the_windows_worker_needs_no_binding(
        tmp_path: Path) -> None:
    result = git_read.read_version(str(tmp_path))
    assert result.state == "completed", result.reason
    assert result.stdout.startswith(b"git version ")


# Declared exception (internal hook): Hook: replaces git_read.capture_process with capture_windows_git, so the Windows worker route runs on this OS; only Windows takes that route. It also records the request bytes the parent writes to the worker (windows._StreamWriter), which no public route exposes.
@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
def test_hook_index_completes_through_the_windows_route_on_any_os(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, locator = _hook_index_repo(tmp_path.resolve(), monkeypatch)
    version = git_read.read_version(str(repo))
    parsed = git_read.reads._parse_version(version.stdout)
    if version.state != "completed" or parsed is None or parsed < (2, 45, 0):
        pytest.skip("real Git 2.45 or newer is required for hook index reads")
    monkeypatch.setattr(git_read.reads, "capture_process", git_read.capture_windows_git)
    sent: list[bytes] = []

    class RecordingWriter(git_read.process.windows._StreamWriter):
        def __init__(self, stream, data):
            sent.append(data)
            super().__init__(stream, data)

    monkeypatch.setattr(git_read.process.windows, "_StreamWriter", RecordingWriter)
    git_read.reads._VERSION_CACHE.clear()
    for form in sorted(git_read._HOOK_INDEX_READS):
        result = git_read.read_hook_index(str(repo), form, index_file=str(locator))
        assert (result.state, result.returncode) == ("completed", 0), result.reason
        assert result.stdout == _HOOK_INDEX_EXPECTED[form]
    # The worker gets exactly the checked bytes of the startup helper and each package file.
    files = {member: (HELPER_DIR / member).read_bytes() for member in git_read.PACKAGE_FILES}
    assert sent
    for raw in sent:
        request = json.loads(raw)
        assert base64.b64decode(request["startup"]) == _STARTUP.read_bytes()
        assert {name: base64.b64decode(data) for name, data in request["files"].items()} == files
        assert request["pins"] == {name: hashlib.sha256(data).hexdigest()
                                   for name, data in files.items()}


# Declared exception (internal hook): Hook: replaces the seams inside the real windows_worker_run (job, off-target and snapshot checks, working folder, child launch) and _git_version with a tripwire; a Windows run cannot be inspected from outside the worker.
def test_the_worker_hook_index_branch_never_probes_the_git_version(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(git_read.worker, "_worker_job", lambda: None)
    monkeypatch.setattr(git_read.paths, "assert_off_target", lambda *args, **kwargs: None)
    monkeypatch.setattr(git_read.paths, "snapshot_still_matches", lambda snapshot: True)
    monkeypatch.setattr(git_read.hook_index, "hook_snapshot_matches", lambda snapshot: True)
    monkeypatch.setattr(git_read.reads, "neutral_cwd", lambda *args, **kwargs: str(tmp_path))
    stub_result = git_read.ReadResult("completed", 0, b"x")
    launches: list[tuple[list[str], dict[str, str]]] = []

    def child(argv, env, cwd, timeout, stdout_limit, stderr_limit, input_data):
        launches.append((list(argv), dict(env)))
        return stub_result

    probes: list[str] = []

    def version(snapshot, target):
        probes.append(target)
        raise AssertionError("the worker must not probe the Git version")

    monkeypatch.setattr(git_read.worker, "_capture_windows_child", child)
    monkeypatch.setattr(git_read.reads, "_git_version", version)
    for form in sorted(git_read._HOOK_INDEX_READS):
        launches.clear()
        request = _worker_request(
            tmp_path, operation="hook-index", startup="", startup_pin="", files={}, pins={}, args=list(form),
            hook_index_snapshot=["l", "r", [1, 2], 3, 4, 5, 6, "0" * 64])
        result = git_read.worker.windows_worker_run(request)
        assert result == stub_result, result.reason
        assert probes == []
        argv, env = launches[0]
        inserted = ["--no-ext-diff", "--no-textconv"] if form[0] == "diff" else []
        assert argv[argv.index(form[0]):] == [form[0], *inserted, *form[1:]]
        assert env["GIT_INDEX_FILE"] == "l"


# Declared exception (internal hook): Hook: same seams as the test above, to hand the real windows_worker_run hostile hook-index requests; the worker's refusals cannot be reached through the public reader, which builds only valid requests.
def test_the_worker_refuses_hook_index_requests_that_widen_or_unlock_the_read(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(git_read.worker, "_worker_job", lambda: None)
    monkeypatch.setattr(git_read.paths, "assert_off_target", lambda *args, **kwargs: None)
    monkeypatch.setattr(git_read.paths, "snapshot_still_matches", lambda snapshot: True)
    monkeypatch.setattr(git_read.hook_index, "hook_snapshot_matches", lambda snapshot: True)
    monkeypatch.setattr(git_read.reads, "neutral_cwd", lambda *args, **kwargs: str(tmp_path))
    launches: list[list[str]] = []

    def child(argv, env, cwd, timeout, stdout_limit, stderr_limit, input_data):
        launches.append(list(argv))
        return git_read.ReadResult("completed", 0, b"x")

    probes: list[str] = []

    def version(snapshot, target):
        probes.append(target)
        raise AssertionError("the worker must not probe the Git version")

    monkeypatch.setattr(git_read.worker, "_capture_windows_child", child)
    monkeypatch.setattr(git_read.reads, "_git_version", version)
    form = ("diff", "--cached", "--name-only", "-z")
    cases = {
        "the finished command line": {"args": [
            "diff", "--no-ext-diff", "--no-textconv", "--cached", "--name-only", "-z"]},
        "an allowed form plus an option": {"args": [*form, "--ext-diff"]},
        "an allowed form reordered": {"args": [
            "diff", "--name-only", "--cached", "-z"]},
        "args that are not a list": {"args": form},
        "one extra request key": {"args": list(form), "skip_version_probe": True},
    }
    for name, extra in cases.items():
        request = _worker_request(
            tmp_path, operation="hook-index", startup="", startup_pin="", files={}, pins={},
            hook_index_snapshot=["l", "r", [1, 2], 3, 4, 5, 6, "0" * 64], **extra)
        refused = git_read.worker.windows_worker_run(request)
        assert refused == git_read.ReadResult(
            "failed", None, b"", "worker-request-invalid"), name
    assert launches == [] and probes == []


# Declared exception (internal hook): Hook: calls the private argv with _git_version replaced, and reads the helper's syntax tree; only the worker's one hook-index call may skip the probe, and no public route reaches that argument.
def test_only_the_worker_hook_index_call_may_skip_the_version_probe(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    snap = git_read.Snapshot("g", "g", (1, 2), 3, 4, 5, 6, "0" * 64)
    probes: list[str] = []

    def tripwire(snapshot, target):
        probes.append(target)
        raise AssertionError("the probe must be skipped")

    for form in sorted(git_read._HOOK_INDEX_READS):
        monkeypatch.setattr(git_read.reads, "_git_version", lambda snapshot, target: (2, 44, 0))
        if form[0] == "diff":  # the index listing is one of the reviewed old-Git forms
            with pytest.raises(git_read.GitReadError) as below:
                git_read.reads.argv(snap, str(tmp_path), form)
            assert str(below.value) == "git-version-below-read-floor"
        monkeypatch.setattr(git_read.reads, "_git_version", lambda snapshot, target: None)
        with pytest.raises(git_read.GitReadError) as unavailable:
            git_read.reads.argv(snap, str(tmp_path), form)
        assert str(unavailable.value) == "git-version-unavailable"
        monkeypatch.setattr(git_read.reads, "_git_version", tripwire)
        argv = git_read.reads.argv(snap, str(tmp_path), form, skip_version_probe=True)
        assert probes == []
        assert isinstance(argv, list)
        inserted = ["--no-ext-diff", "--no-textconv"] if form[0] == "diff" else []
        assert argv[argv.index(form[0]):] == [form[0], *inserted, *form[1:]]

    trees = [ast.parse((HELPER_DIR / member).read_text(encoding="utf-8"))
             for member in git_read.PACKAGE_FILES]
    tree = ast.Module(body=[node for each in trees for node in each.body], type_ignores=[])
    functions = {node.name: node for node in tree.body
                 if isinstance(node, ast.FunctionDef)}

    def argv_calls(scope: ast.AST) -> list[ast.Call]:
        return [node for node in ast.walk(scope)
                if isinstance(node, ast.Call)
                and ((isinstance(node.func, ast.Name) and node.func.id == "argv")
                     or (isinstance(node.func, ast.Attribute) and node.func.attr == "argv"))]

    # The worker's two fixed operations that rebuild a Git command (hook-index and
    # blob-batch) skip the probe: the parent probed before it built either request.
    # The parent's two calls (run_once and _blob_call) never skip it.
    assert len(argv_calls(tree)) == 4
    worker_calls = argv_calls(functions["windows_worker_run"])
    assert len(worker_calls) == 2
    for call in worker_calls:
        keywords = call.keywords
        assert len(keywords) == 1 and keywords[0].arg == "skip_version_probe"
        assert (isinstance(keywords[0].value, ast.Constant)
                and keywords[0].value.value is True)
    for parent in ("run_once", "_blob_call"):
        parent_calls = argv_calls(functions[parent])
        assert len(parent_calls) == 1
        assert all(keyword.arg != "skip_version_probe" for keyword in parent_calls[0].keywords)
    arguments = functions["argv"].args
    names = [argument.arg for argument in arguments.kwonlyargs]
    assert "skip_version_probe" in names
    default = arguments.kw_defaults[names.index("skip_version_probe")]
    assert isinstance(default, ast.Constant) and default.value is False


def _real_git(repo: Path, *args: str, data: bytes | None = None) -> bytes:
    environment = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull,
                   "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
                   "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                   "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(["git", "-c", "commit.gpgsign=false", "-C", str(repo), *args],
                          input=data, capture_output=True, check=True, env=environment).stdout


def _blob_repo(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    """A repository whose HEAD holds small files and nine 1 MiB files, with a replace ref and a promisor setting."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _real_git(repo, "init", "-q")
    (repo / "tests").mkdir()
    (repo / "tests" / "small.py").write_text("ORIGINAL = 1\n")
    (repo / "tests" / "empty.py").write_bytes(b"")
    for number in range(9):
        (repo / "tests" / f"big{number}.bin").write_bytes(bytes([number + 1]) * (1024 * 1024))
    _real_git(repo, "add", ".")
    _real_git(repo, "commit", "-qm", "one")
    ids = {}
    for line in _real_git(repo, "ls-tree", "-r", "HEAD").decode().splitlines():
        meta, name = line.split("\t")
        ids[name] = meta.split()[2]
    other = _real_git(repo, "hash-object", "-w", "--stdin", data=b"REPLACED = 2\n").decode().strip()
    _real_git(repo, "replace", ids["tests/small.py"], other)
    _real_git(repo, "config", "remote.origin.url", str(tmp_path / "nowhere"))
    _real_git(repo, "config", "remote.origin.promisor", "true")
    return repo, ids


def _git_at_least(repo: Path, version: tuple[int, int, int]) -> bool:
    parsed = git_read.read_version(repo)
    return (parsed.state == "completed"
            and git_read.reads._parse_version(parsed.stdout) >= version)


@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
@pytest.mark.native("posix")
def test_read_blobs_returns_each_checked_blob_ignoring_replace_refs_and_promisor_settings(
        tmp_path: Path) -> None:
    repo, ids = _blob_repo(tmp_path)
    if not _git_at_least(repo, (2, 45, 0)):
        pytest.skip("object reads need Git 2.45")
    missing = "0" * 40
    wanted = [*ids.values(), missing]
    # The nine files total 9 MiB: more than one 8 MiB output group.
    blobs = git_read.read_blobs(repo, wanted, limit=2 * 1024 * 1024)
    assert blobs[ids["tests/small.py"]] == b"ORIGINAL = 1\n"
    assert blobs[ids["tests/empty.py"]] == b""
    assert blobs[missing] is None
    for number in range(9):
        assert blobs[ids[f"tests/big{number}.bin"]] == bytes([number + 1]) * (1024 * 1024)
    # A blob over the limit is None, unread.
    small = git_read.read_blobs(repo, wanted, limit=1024)
    assert small[ids["tests/small.py"]] == b"ORIGINAL = 1\n"
    assert small[ids["tests/big0.bin"]] is None
    # A tree id is not a blob.
    tree = _real_git(repo, "rev-parse", "HEAD^{tree}").decode().strip()
    assert git_read.read_blobs(repo, [tree], limit=1024) == {tree: None}
    assert git_read.read_blobs(repo, [], limit=1024) == {}


# Declared exception (internal hook): Hook: wraps git_read.reads._blob_call, the seam between the validated ids and the Git reply; a tampered object database cannot be made to answer with a wrong body from outside.
@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
@pytest.mark.native("posix")
def test_read_blobs_refuses_invalid_input_a_failed_batch_and_a_tampered_reply(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, ids = _blob_repo(tmp_path)
    if not _git_at_least(repo, (2, 45, 0)):
        pytest.skip("object reads need Git 2.45")
    good = ids["tests/small.py"]
    for bad in ("HEAD", good.upper(), good[:39], good + "0", "-" + good[1:], good + "\nHEAD"):
        with pytest.raises(git_read.GitReadError) as invalid:
            git_read.read_blobs(repo, [good, bad], limit=1024)
        assert str(invalid.value) == "invalid-blob-id"
    with pytest.raises(git_read.GitReadError):
        git_read.read_blobs(repo, good, limit=1024)
    for limit in (-1, git_read.BLOB_LIMIT_MAX_BYTES + 1, True, "1"):
        with pytest.raises(git_read.GitReadError) as budget:
            git_read.read_blobs(repo, [good], limit=limit)
        assert str(budget.value) == "invalid-read-budget"
    with pytest.raises(git_read.GitReadError):  # not a repository: the batch fails, never all None
        git_read.read_blobs(tmp_path, [good], limit=1024)
    real = git_read.reads._blob_call

    def tampered(snapshot, target, mode, chunk, **kwargs):
        data = real(snapshot, target, mode, chunk, **kwargs)
        return data.replace(b"ORIGINAL", b"FORGED_!") if mode == "--batch" else data

    monkeypatch.setattr(git_read.reads, "_blob_call", tampered)
    with pytest.raises(git_read.GitReadError) as digest:
        git_read.read_blobs(repo, [good], limit=1024)
    assert str(digest.value) == "blob-digest-mismatch"

    def short(snapshot, target, mode, chunk, **kwargs):
        data = real(snapshot, target, mode, chunk, **kwargs)
        return data[:-3] if mode == "--batch" else data

    monkeypatch.setattr(git_read.reads, "_blob_call", short)
    with pytest.raises(git_read.GitReadError) as framing:
        git_read.read_blobs(repo, [good], limit=1024)
    assert str(framing.value) == "blob-batch-reply-invalid"


@pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")
def test_ls_files_reads_a_root_written_as_a_literal_pathspec_as_a_name(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _real_git(repo, "init", "-q")
    (repo / "a.py").write_text("x = 1\n")
    _real_git(repo, "add", ".")
    form = ("ls-files", "-z", "--", "*.py")
    assert git_read.run_git(repo, form).stdout == b"a.py\0"
    literal = git_read.run_git(repo, ("ls-files", "-z", "--", ":(literal)*.py"))
    assert (literal.state, literal.returncode, literal.stdout) == ("completed", 0, b"")


@pytest.mark.parametrize("state, returncode, expected", [
    ("completed", 0, True), ("completed", 1, False), ("completed", 128, False),
    ("failed", None, False), ("failed", 0, False), ("timeout", None, False),
])
def test_read_result_ok_is_true_only_for_a_completed_read_with_return_code_zero(
        state: str, returncode: int | None, expected: bool) -> None:
    assert git_read.ReadResult(state, returncode, b"").ok is expected


def test_the_output_option_is_refused_in_every_form(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    for form in (("diff-tree", "--output=/tmp/x", "a", "b"), ("log", "--output", "x"),
                 ("show", "--output=x", "HEAD"), ("diff", "--output=x")):
        refused = git_read.run_git(repo, form)
        assert (refused.state, refused.reason) == ("failed", "forbidden-read-option"), form


def test_the_hooks_path_form_is_refused_by_run_git_and_answered_by_read_hooks_path(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    git = shutil.which("git")
    if git is None:
        pytest.skip("no Git on this host")
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run([git, "init", "-q", str(repo)], check=True)
    refused = git_read.run_git(repo, ("rev-parse", "--git-path", "hooks"))
    assert (refused.state, refused.reason) == ("failed", "forbidden-read-option")
    home = tmp_path / "home"
    home.mkdir()
    (home / ".gitconfig").write_text("[core]\n\thooksPath = %s\n" % (tmp_path / "global-hooks").as_posix(),
                                     encoding="utf-8")
    monkeypatch.setenv("PATH", str(Path(git).parent))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / "xdg"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)  # a GIT_* variable from the caller is not passed
    assert Path(git_read.read_hooks_path(repo)) == tmp_path / "global-hooks"
    subprocess.run([git, "-C", str(repo), "config", "--local", "core.hooksPath", "local-hooks"], check=True)
    assert git_read.read_hooks_path(repo) == "local-hooks"
    monkeypatch.setenv("PATH", "")
    assert git_read.read_hooks_path(repo) is None


# Declared exception (internal hook): Hook: replaces the seams inside the real windows_worker_run (job, off-target and snapshot checks, working folder, child launch) and _git_version with a tripwire; a Windows run cannot be inspected from outside the worker.
def test_the_worker_runs_only_fixed_blob_batch_commands(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(git_read.worker, "_worker_job", lambda: None)
    monkeypatch.setattr(git_read.paths, "assert_off_target", lambda *args, **kwargs: None)
    monkeypatch.setattr(git_read.paths, "snapshot_still_matches", lambda snapshot: True)
    monkeypatch.setattr(git_read.reads, "neutral_cwd", lambda *args, **kwargs: str(tmp_path))
    launches: list[tuple[list[str], bytes | None]] = []

    def child(argv, env, cwd, timeout, stdout_limit, stderr_limit, input_data):
        launches.append((list(argv), input_data))
        return git_read.ReadResult("completed", 0, b"x")

    def version(snapshot, target):
        raise AssertionError("the worker must not probe the Git version")

    monkeypatch.setattr(git_read.worker, "_capture_windows_child", child)
    monkeypatch.setattr(git_read.reads, "_git_version", version)
    ids = ("a" * 40 + "\n" + "b" * 40 + "\n").encode("ascii")

    def request(operation, **extra):
        return _worker_request(tmp_path, operation=operation, startup="", startup_pin="", files={}, pins={}, **extra)

    encoded = base64.b64encode(ids).decode("ascii")
    for mode, flag in (("batch", "--batch"), ("check", "--batch-check")):
        launches.clear()
        done = git_read.worker.windows_worker_run(
            request("blob-batch", batch=mode, input_data=encoded))
        assert done.state == "completed"
        argv, sent = launches[0]
        assert argv[argv.index("cat-file"):] == ["cat-file", flag] and sent == ids
    launches.clear()
    forged = base64.b64encode(b"HEAD\n").decode("ascii")
    many = base64.b64encode(("c" * 40 + "\n").encode("ascii") * (git_read.BLOB_BATCH_MAX_IDS + 1))
    cases = {
        "a non-hex line": request("blob-batch", batch="batch", input_data=forged),
        "a missing final newline": request(
            "blob-batch", batch="batch", input_data=base64.b64encode(b"a" * 40).decode("ascii")),
        "an option as a line": request(
            "blob-batch", batch="batch", input_data=base64.b64encode(b"--all\n").decode("ascii")),
        "too many ids": request("blob-batch", batch="batch", input_data=many.decode("ascii")),
        "another mode": request("blob-batch", batch="all", input_data=encoded),
        "one extra key": request("blob-batch", batch="batch", input_data=encoded, argv=["x"]),
        "the removed user-config operation": request("user-config"),
    }
    for name, bad in cases.items():
        refused = git_read.worker.windows_worker_run(bad)
        assert refused.state == "failed", name
        assert refused.reason in ("worker-request-invalid", "blob-batch-input-invalid"), name
    assert launches == []

@pytest.mark.parametrize("damage", ["changed", "missing"])
def test_worker_refuses_damaged_embedded_service(damage):
    request = json.loads(_worker_payload(b"raise SystemExit(42)"))
    members = request["services"]["files"]
    if damage == "changed":
        members["checked.py"] = base64.b64encode(b"raise SystemExit(42)").decode("ascii")
    else:
        del members["checked.py"]
    done = _run_worker_bootstrap(json.dumps(request).encode("ascii"))
    assert json.loads(done.stdout)["reason"] == "worker-source-mismatch"


@pytest.mark.parametrize("args", [
    ("hash-object", "-w", "--stdin"), ("archive", "--remote=origin", "HEAD"),
    ("archive", "--format=zip", "--prefix=cairn-tag/", "a" * 40, "--", "../secret"),
    ("cat-file", "--batch"),
])
def test_release_rejects_other_forms_before_launch(tmp_path, args, monkeypatch):
    monkeypatch.setenv("PATH", "")
    result = git_read.read_release(tmp_path, args)
    assert result.reason == "unsupported-read-form" and result.stdout == b""


def test_release_batch_reads_sha256_blob(tmp_path):
    _real_git(tmp_path, "init", "--object-format=sha256", "-q")
    data = b"data"
    oid = _real_git(tmp_path, "hash-object", "-w", "--stdin", data=data).strip()
    result = git_read.read_release(tmp_path, ("cat-file", "--batch"), input_data=oid + b"\n")
    assert len(oid) == 64 and result.returncode == 0
    assert result.stdout == oid + b" blob 4\ndata\n"
