"""Contained reads and writes: the session tool reads regular files only and replaces files without leaving partial ones.

Guards:
- templates/skills/_lib/_session/contained.py
- dev/tools/_session/contained.py
- templates/skills/_lib/session.py
- dev/tools/session.py
- install/_scaffold/install.py
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.cli.main

Whole-file guard reasons:
templates/skills/_lib/_session/contained.py — the tests drive this component through the real command and read its refusals and output.
dev/tools/_session/contained.py — the installed twin of the component; the tests read it beside the template copy.
templates/skills/_lib/session.py — the test loads the whole module and drives its write and refusal paths.
dev/tools/session.py — the test asserts this copy is byte for byte the template copy it loads.
install/_scaffold/install.py — the test installs the tool through the installer and runs the installed copy, so the bytes the installer writes matter.

Checks:
- A link or named pipe is refused without being followed or waited on.
- A failed write leaves no temporary file and keeps the original; the temporary file's mode is set on the open descriptor.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root
from tests.session_support import _STAND_IN_TEXT, _stand_in


CAIRN_ROOT = repository_root(Path(__file__))


MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"


sys.path.insert(0, str(CAIRN_ROOT))


pytestmark = pytest.mark.skipif(
    not MODULE_PATH.exists(), reason="session.py template not available"
)


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cairn_session_contained", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lifecycle = _load()


def test_read_regular_bytes_reads_the_checked_existing_file(tmp_path):
    root = tmp_path.resolve()
    target = root / "receipt.json"
    target.write_bytes(b'{"schema":"cairn-skill-copy-receipts/1"}\n')
    assert lifecycle._read_regular_bytes(target, root=root) == target.read_bytes()


def test_read_regular_bytes_refuses_a_link_without_reading_its_target(tmp_path):
    target = _stand_in(tmp_path)
    root = tmp_path.resolve()
    link = root / "receipt.json"
    os.symlink(target, link)
    with pytest.raises((OSError, lifecycle.LifecycleError)):
        lifecycle._read_regular_bytes(link, root=root)
    assert target.read_text(encoding="utf-8") == _STAND_IN_TEXT


def _call_with_timeout(function, *args, seconds: float = 5.0):
    import threading

    box = {}

    def runner():
        try:
            function(*args)
            box["raised"] = None
        except BaseException as exc:
            box["raised"] = exc

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    thread.join(seconds)
    if thread.is_alive():
        thread.join(1)
        pytest.fail(f"{function.__name__} was still waiting after {seconds} s")
    return box["raised"]


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes here")
@pytest.mark.native("posix")
def test_read_regular_bytes_refuses_a_named_pipe_without_waiting(tmp_path):
    root = tmp_path.resolve()
    pipe = root / "receipt.json"
    os.mkfifo(pipe)
    result = _call_with_timeout(lambda: lifecycle._read_regular_bytes(pipe, root=root))
    assert isinstance(result, (OSError, lifecycle.LifecycleError))


def test_a_refusal_names_the_link_and_escape_encodes_untrusted_path_text(tmp_path):
    root = tmp_path.resolve()
    (root / "dev").mkdir()
    outside = tmp_path.resolve() / "outside-reflections"
    outside.mkdir()
    unsafe = "\x1b" if os.name != "nt" else "\u202e"
    escaped = "\\x1b" if os.name != "nt" else "\\u202e"
    link_name = "reflections-" + unsafe + "[31m"
    os.symlink(outside, root / "dev" / link_name)
    with pytest.raises(lifecycle.LifecycleError) as caught:
        lifecycle._assert_not_linked(root / "dev" / link_name / "note.md", root)
    message = str(caught.value)
    assert f"dev/{link_name}" not in message
    assert "dev/reflections-" + escaped + "[31m" in message
    assert "replace it with a real folder" in message
    assert unsafe not in message


def test_a_failed_write_leaves_no_temporary_file_and_keeps_the_old_bytes(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    target = root / "target"
    target.write_bytes(b"old\n")

    def refuse(src, dst):
        raise OSError("replace refused")

    monkeypatch.setattr(lifecycle.os, "replace", refuse)
    with pytest.raises(OSError, match="replace refused"):
        lifecycle._write_replacing(target, b"new\n")
    monkeypatch.undo()
    assert target.read_bytes() == b"old\n"
    assert [path.name for path in root.iterdir()] == ["target"]


@pytest.mark.skipif(os.name != "posix" or not hasattr(os, "fchmod"), reason="descriptor mode setting is POSIX-only")
@pytest.mark.native("posix")
def test_the_temporary_file_mode_is_set_on_the_open_descriptor_not_by_name(tmp_path, monkeypatch):
    target = tmp_path.resolve() / "target"
    target.write_bytes(b"old\n")
    target.chmod(0o640)

    def forbidden(*args, **kwargs):
        raise AssertionError("the mode was set by name, which follows a link")

    monkeypatch.setattr(lifecycle.os, "chmod", forbidden)
    lifecycle._write_replacing(target, b"new\n")
    assert target.read_bytes() == b"new\n"
    assert (target.stat().st_mode & 0o777) == 0o640


# --- the read options the Meter and the graph use ----------------------------


def _make_link(path, target):
    from tests._windows_programs import make_symlink
    make_symlink(path, target)


def test_one_link_refuses_a_file_with_another_hard_link(tmp_path):
    root = tmp_path.resolve()
    first = root / "a.json"
    first.write_bytes(b"{}")
    assert lifecycle._read_regular_bytes(first, root=root, one_link=True) == b"{}"
    os.link(first, root / "b.json")
    assert lifecycle._read_regular_bytes(first, root=root) == b"{}"
    with pytest.raises(OSError):
        lifecycle._read_regular_bytes(first, root=root, one_link=True)


def test_trusted_root_skips_the_folders_above_root_but_not_those_below(tmp_path):
    real = tmp_path / "real"
    (real / "account" / "inner").mkdir(parents=True)
    (real / "account" / "file.json").write_bytes(b"1")
    (real / "account" / "inner" / "file.json").write_bytes(b"2")
    above = tmp_path / "above"
    _make_link(above, real)
    root = above / "account"
    target = root / "file.json"
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle._read_regular_bytes(target, root=root)
    assert lifecycle._read_regular_bytes(target, root=root, trusted_root=True) == b"1"
    # a link below the root is refused even with the option
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "file.json").write_bytes(b"3")
    _make_link(real / "account" / "linked", outside)
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle._read_regular_bytes(root / "linked" / "file.json", root=root, trusted_root=True)


def test_follow_links_reads_through_a_link_to_a_regular_file_and_never_opens_a_pipe(tmp_path):
    root = tmp_path.resolve()
    (root / "real.toml").write_bytes(b"x = 1\n")
    _make_link(root / "link.toml", root / "real.toml")
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle._read_regular_bytes(root / "link.toml", root=root, trusted_root=True)
    assert lifecycle._read_regular_bytes(
        root / "link.toml", root=root, trusted_root=True, follow_links=True) == b"x = 1\n"
    if hasattr(os, "mkfifo"):
        os.mkfifo(root / "pipe")
        _make_link(root / "pipelink", root / "pipe")
        with pytest.raises(lifecycle.LifecycleError):  # refused unopened: a blocking open would hang here
            lifecycle._read_regular_bytes(root / "pipelink", root=root, trusted_root=True, follow_links=True)


def test_an_oversize_regular_file_raises_the_named_too_large_error(tmp_path):
    root = tmp_path.resolve()
    (root / "big").write_bytes(b"x" * 11)
    with pytest.raises(lifecycle.RegularFileTooLarge):
        lifecycle._read_regular_bytes(root / "big", 10, root=root)


def test_open_regular_streams_a_checked_file_and_raises_on_exit_if_it_changed(tmp_path):
    root = tmp_path.resolve()
    target = root / "data.bin"
    target.write_bytes(b"abc" * 1000)
    with lifecycle.open_regular(target, root=root) as handle:
        assert handle.read(3) == b"abc" and handle.read() == b"abc" * 999
    with pytest.raises(OSError):
        with lifecycle.open_regular(target, root=root) as handle:
            handle.read(3)
            with open(target, "ab") as writer:
                writer.write(b"more")
    # an error inside the block is the one the caller sees, not the re-check's
    with pytest.raises(ZeroDivisionError):
        with lifecycle.open_regular(target, root=root):
            target.write_bytes(b"changed in a different way")
            1 / 0
    assert lifecycle._read_regular_bytes(target, root=root) == b"changed in a different way"
    with pytest.raises(FileNotFoundError):
        with lifecycle.open_regular(root / "absent", root=root):
            pass


def test_open_regular_with_one_link_refuses_a_hard_link_made_during_the_read(tmp_path):
    root = tmp_path.resolve()
    target = root / "a.json"
    target.write_bytes(b"{}")
    with pytest.raises(OSError):
        with lifecycle.open_regular(target, root=root, one_link=True) as handle:
            handle.read()
            os.link(target, root / "b.json")


def test_trusted_root_below_checks_what_is_under_the_root_but_not_the_root(tmp_path):
    real = tmp_path / "real"
    (real / "inner").mkdir(parents=True)
    (real / "inner" / "file.json").write_bytes(b"1")
    root = tmp_path / "root"
    _make_link(root, real)
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle._read_regular_bytes(root / "inner" / "file.json", root=root, trusted_root=True)
    assert lifecycle._read_regular_bytes(root / "inner" / "file.json", root=root, trusted_root="below") == b"1"
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "file.json").write_bytes(b"3")
    _make_link(real / "linked", outside)
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle._read_regular_bytes(root / "linked" / "file.json", root=root, trusted_root="below")


# --- the write options the Meter and the graph use ----------------------------


def test_a_hook_that_raises_leaves_the_old_file_and_no_temporary_file(tmp_path):
    target = tmp_path / "board.json"
    target.write_bytes(b"old")

    def refuse():
        raise OSError("planted refusal")

    with pytest.raises(OSError, match="planted"):
        lifecycle._write_replacing(target, b"new", before_replace=refuse)
    assert target.read_bytes() == b"old"
    assert [p.name for p in tmp_path.iterdir()] == ["board.json"]


def test_a_replace_refused_once_succeeds_with_a_retry_and_fails_without_one(tmp_path, monkeypatch):
    target = tmp_path / "board.json"
    real = os.replace
    calls = []

    def flaky(src, dst):
        calls.append(src)
        if len(calls) == 1:
            raise PermissionError("in use")
        real(src, dst)

    monkeypatch.setattr(os, "replace", flaky)
    lifecycle._write_replacing(target, b"one", retries=1, pause=0)
    assert target.read_bytes() == b"one" and len(calls) == 2
    calls.clear()
    with pytest.raises(PermissionError):
        lifecycle._write_replacing(target, b"two")
    assert target.read_bytes() == b"one"
    assert [p.name for p in tmp_path.iterdir()] == ["board.json"]


@pytest.mark.skipif(os.name == "nt", reason="file modes")
def test_mode_is_set_on_the_new_file_over_the_kept_mode_and_sync_flushes_to_disk(tmp_path, monkeypatch):
    target = tmp_path / "ledger.json"
    target.write_bytes(b"old")
    target.chmod(0o644)
    synced = []
    real_fsync = os.fsync
    monkeypatch.setattr(os, "fsync", lambda fd: (synced.append(fd), real_fsync(fd))[1])
    lifecycle._write_replacing(target, b"new", mode=0o600, sync=True)
    assert (target.stat().st_mode & 0o777) == 0o600 and synced
    lifecycle._write_replacing(target, b"newer")
    assert (target.stat().st_mode & 0o777) == 0o600
