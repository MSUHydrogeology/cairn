"""The handoff lock: who holds it, how a dead holder is reclaimed, and how liveness is read.

Guards:
- templates/skills/_lib/_session/lock.py
- dev/tools/_session/lock.py
- templates/skills/_lib/session.py
- templates/skills/_lib/git_read.py
- dev/tools/session.py
- dev/tools/git_read.py
- dev/tools/intent.py
- dev/tools/_intent/__init__.py
- dev/tools/_intent/cli.py
- dev/tools/_intent/conflict.py
- dev/tools/_intent/hooks.py
- dev/tools/_intent/identity.py
- dev/tools/_intent/record_io.py
- dev/tools/_intent/shared.py
- install/_scaffold/install.py
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.cli.main

Whole-file guard reasons:
templates/skills/_lib/_session/lock.py — the tests drive this component through the real command and read its refusals and output.
dev/tools/_session/lock.py — the installed twin of the component; the tests read it beside the template copy.
templates/skills/_lib/session.py -- the tests load the module and drive `main` through session end, the handoff lock, interpreter resolution and the stale-binding path, which spans the file.
templates/skills/_lib/git_read.py -- `session.py` reads Git state through it for the binding and interpreter checks.
dev/tools/session.py, dev/tools/git_read.py, dev/tools/intent.py and the seven `dev/tools/_intent/` modules -- the real-command test copies them into a scratch repository and runs `session-end` and the intent `claim` and `release` commands as subprocesses; the package is imported as one unit.
dev/tools/session.py — the test asserts this copy is byte for byte the template copy it loads.
install/_scaffold/install.py — the test installs the tool through the installer and runs the installed copy, so the bytes the installer writes matter.

Checks:
- A live holder blocks a second handoff even past the lease; a dead holder with an expired lease is reclaimed; a fresh lease is not stolen.
- Windows liveness follows the process call and its exit code.
- The lock and its heartbeat are written only through checked entries.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root
from tests.session_support import _STAND_IN_TEXT, _stand_in, repo


CAIRN_ROOT = repository_root(Path(__file__))


MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"


pytestmark = pytest.mark.skipif(
    not MODULE_PATH.exists(), reason="session kernel template not available"
)


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cairn_lifecycle_fs", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lifecycle = _load()


@pytest.fixture(autouse=True)
def _tools_sit_where_an_adopter_has_them(monkeypatch):
    """The kernel is loaded from the template folder; say its tools sit under
    ``dev/tools``, as in an adopter, so scratch projects can hold stand-ins."""
    monkeypatch.setattr(lifecycle, "_tool_rel", lambda: "dev/tools")


@pytest.fixture(autouse=True)
def _reset_stale_warned_sentinel():
    """The module-level ``_STALE_WARNED`` sentinel persists across
    test *nodes* (the module loads once per session via `_load()` above), so
    without this reset the first stale-path test to run would trip the
    sentinel and every subsequent node would silently observe zero warnings.
    Reset before AND after, so a test's own leftover state never leaks either
    direction."""
    lifecycle._STALE_WARNED = False
    lifecycle._MISSING_BINDING_WARNED = False
    yield
    lifecycle._STALE_WARNED = False
    lifecycle._MISSING_BINDING_WARNED = False


def test_live_holder_blocks_even_past_lease(repo, monkeypatch):
    # A lock held by a LIVE pid (our own) blocks a second handoff regardless of
    # how old the lease is -- the age-only-stale path must never steal it.
    lock_path = lifecycle._state_dir(repo)
    lock_path.mkdir(parents=True)
    import socket
    (lock_path / "handoff.lock").write_text(json.dumps({
        "pid": __import__("os").getpid(),  # alive (this process)
        "host": socket.gethostname(),
        "agent": "other",
        "acquired_at": 0.0,
        "heartbeat_at": 0.0,  # lease long expired
    }), encoding="utf-8")
    monkeypatch.setenv("CAIRN_HANDOFF_OWNER", "1")

    lock = lifecycle.HandoffLock(repo, "owner")
    with pytest.raises(lifecycle.LifecycleError) as exc:
        lock.acquire()
    assert "already in progress" in str(exc.value)


def _dead_pid() -> int:
    """A pid that is reliably dead: spawn a trivial process and reap it."""
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


def test_dead_holder_with_expired_lease_is_reclaimed(repo, capsys):
    import socket
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    (sd / "handoff.lock").write_text(json.dumps({
        "pid": _dead_pid(),            # a reaped pid -> provably dead
        "host": socket.gethostname(),  # same host, so the pid check is valid
        "agent": "crashed",
        "acquired_at": 0.0,
        "heartbeat_at": 0.0,          # lease expired
    }), encoding="utf-8")

    lock = lifecycle.HandoffLock(repo, "owner")
    lock.acquire()  # should reclaim, not raise
    try:
        assert (sd / "handoff.lock").exists()
        assert "reclaiming a stale handoff lock" in capsys.readouterr().err
    finally:
        lock.release()


def test_dead_holder_but_fresh_lease_not_stolen(repo):
    # Proof-of-death alone is not enough: a fresh lease fails closed (no steal).
    import socket
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    (sd / "handoff.lock").write_text(json.dumps({
        "pid": _dead_pid(),
        "host": socket.gethostname(),
        "agent": "x",
        "acquired_at": time.time(),
        "heartbeat_at": time.time(),  # fresh lease
    }), encoding="utf-8")

    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.HandoffLock(repo, "owner").acquire()


class _Fn:
    """A callable that, like a ctypes function, also accepts ``argtypes``."""

    def __init__(self, impl):
        self.impl = impl

    def __call__(self, *args):
        return self.impl(*args)


def _fake_kernel32(monkeypatch, *, handle, last_error=0, exit_code=0, exit_ok=True):
    import ctypes
    import types

    calls = types.SimpleNamespace(opened=[], closed=[])

    def open_process(access, inherit, pid):
        calls.opened.append((access, inherit, pid))
        return handle

    def get_exit_code(opened, out):
        out.contents.value = exit_code
        return 1 if exit_ok else 0

    def close_handle(opened):
        calls.closed.append(opened)
        return 1

    kernel = types.SimpleNamespace(
        OpenProcess=_Fn(open_process),
        GetExitCodeProcess=_Fn(get_exit_code),
        CloseHandle=_Fn(close_handle),
    )
    monkeypatch.setattr(ctypes, "WinDLL", lambda *a, **k: kernel, raising=False)
    monkeypatch.setattr(ctypes, "get_last_error", lambda: last_error, raising=False)
    return calls


@pytest.mark.parametrize("handle, last_error, exit_code, exit_ok, alive, closed", [
    pytest.param(None, 87, 0, True, False, [], id="no-such-process"),
    pytest.param(None, 5, 0, True, True, [], id="access-denied-means-it-exists"),
    pytest.param(None, 1, 0, True, True, [], id="any-other-error-reads-alive"),
    pytest.param(4242, 0, 259, True, True, [4242], id="still-active"),
    pytest.param(4242, 0, 0, True, False, [4242], id="exited"),
    pytest.param(4242, 0, 1, True, False, [4242], id="exited-with-an-error-code"),
    pytest.param(4242, 0, 0, False, True, [4242], id="exit-code-unreadable"),
])
def test_windows_liveness_follows_openprocess_and_the_exit_code(
        monkeypatch, handle, last_error, exit_code, exit_ok, alive, closed):
    calls = _fake_kernel32(monkeypatch, handle=handle, last_error=last_error,
                           exit_code=exit_code, exit_ok=exit_ok)
    assert lifecycle._windows_pid_alive(777) is alive
    # asks for PROCESS_QUERY_LIMITED_INFORMATION, no inheritance, for this pid
    assert calls.opened == [(0x1000, False, 777)]
    assert calls.closed == closed  # a handle it opened is always closed


@pytest.mark.parametrize("pid, kernel32_loads", [
    pytest.param(0, True, id="zero"),
    pytest.param(-1, True, id="negative"),
    pytest.param(2 ** 32, True, id="too-large"),
    pytest.param(777, False, id="kernel32-unavailable"),
])
def test_windows_liveness_reads_alive_when_it_cannot_ask(monkeypatch, pid, kernel32_loads):
    import ctypes

    calls = _fake_kernel32(monkeypatch, handle=None, last_error=87)
    if not kernel32_loads:
        def unavailable(*args, **kwargs):
            raise OSError("no kernel32")
        monkeypatch.setattr(ctypes, "WinDLL", unavailable, raising=False)
    assert lifecycle._windows_pid_alive(pid) is True
    assert calls.opened == []


def test_pid_alive_asks_windows_only_on_windows(monkeypatch):
    import types

    # No ``kill`` on the stand-in: the POSIX probe would raise AttributeError.
    monkeypatch.setattr(lifecycle, "os", types.SimpleNamespace(name="nt"))
    monkeypatch.setattr(lifecycle, "_windows_pid_alive", lambda pid: pid == 1)
    assert lifecycle._pid_alive(1) is True
    assert lifecycle._pid_alive(2) is False


sys.path.insert(0, str(CAIRN_ROOT))


def test_the_handoff_lock_is_not_created_through_a_linked_folder(tmp_path):
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    elsewhere = tmp_path.resolve() / "elsewhere"
    elsewhere.mkdir()
    os.symlink(elsewhere, root / "dev")
    with pytest.raises(lifecycle.LifecycleError, match="link"):
        lifecycle.HandoffLock(root, "owner").acquire()
    assert list(elsewhere.iterdir()) == []


@pytest.mark.native("posix")
def test_the_handoff_heartbeat_writes_the_file_it_holds_open(tmp_path):
    """The heartbeat refreshes the lease through the descriptor the lock opened
    exclusively, so replacing the file by a link afterwards cannot redirect it."""
    if os.name == "nt":
        pytest.skip("Windows will not remove a file while the lock holds it open, "
                    "so nothing can be put in its place")
    root = tmp_path.resolve() / "proj"
    (root / "dev" / ".cairn").mkdir(parents=True)
    stand_in = _stand_in(tmp_path)
    lock = lifecycle.HandoffLock(root, "owner")
    lock.acquire()
    try:
        lock_file = root / "dev" / ".cairn" / "handoff.lock"
        lock_file.unlink()
        os.symlink(stand_in, lock_file)
        lock.heartbeat()
    finally:
        lock.release()
    assert stand_in.read_text(encoding="utf-8") == _STAND_IN_TEXT


def test_the_heartbeat_leaves_a_whole_current_payload_each_time(tmp_path):
    root = tmp_path.resolve() / "proj"
    (root / "dev" / ".cairn").mkdir(parents=True)
    lock = lifecycle.HandoffLock(root, "an-agent-name-that-is-fairly-long-indeed")
    lock.acquire()
    try:
        lock_file = root / "dev" / ".cairn" / "handoff.lock"
        first = json.loads(lock_file.read_text(encoding="utf-8"))
        lock.agent = "short"
        lock.heartbeat()
        second = json.loads(lock_file.read_text(encoding="utf-8"))
    finally:
        lock.release()
    assert second["agent"] == "short" and second["pid"] == first["pid"]
    assert second["heartbeat_at"] >= first["heartbeat_at"]


# --- the options the Meter's ledger lock uses ---------------------------------


def _held(path, **fields):
    import socket
    body = {"pid": os.getpid(), "host": socket.gethostname(), "agent": "other",
            "acquired_at": 0.0, "heartbeat_at": 0.0}
    body.update(fields)
    path.write_text(json.dumps(body), encoding="utf-8")


@pytest.mark.skipif(os.name == "nt", reason="file modes")
def test_a_lock_at_a_named_path_has_the_named_mode_and_is_released(tmp_path):
    path = tmp_path / "ledger.lock"
    lock = lifecycle.HandoffLock(tmp_path, "meter", path=path, mode=0o600).acquire()
    assert (path.stat().st_mode & 0o777) == 0o600
    lock.release()
    assert not path.exists()


def test_a_lock_from_another_host_is_reclaimed_only_past_foreign_after(tmp_path, capsys):
    path = tmp_path / "ledger.lock"
    _held(path, host="some-other-host", heartbeat_at=time.time() - 1000)
    with pytest.raises(lifecycle.LockHeld):  # no bound named: another host's lock is never reclaimed
        lifecycle.HandoffLock(tmp_path, "meter", path=path).acquire()
    with pytest.raises(lifecycle.LockHeld):  # lease younger than the bound
        lifecycle.HandoffLock(tmp_path, "meter", path=path, foreign_after=2000).acquire()
    lock = lifecycle.HandoffLock(tmp_path, "meter", path=path, foreign_after=900).acquire()
    assert "reclaiming a stale" in capsys.readouterr().err
    lock.release()


def test_a_live_holder_on_this_host_is_never_taken_over_whatever_foreign_after_says(tmp_path):
    path = tmp_path / "ledger.lock"
    _held(path)  # this process: alive, lease long expired
    with pytest.raises(lifecycle.LockHeld):
        lifecycle.HandoffLock(tmp_path, "meter", path=path, foreign_after=1).acquire()


def test_a_killed_holder_with_an_expired_lease_is_reclaimed(tmp_path):
    path = tmp_path / "ledger.lock"
    _held(path, pid=_dead_pid())
    lock = lifecycle.HandoffLock(tmp_path, "meter", path=path, foreign_after=900).acquire()
    lock.release()


def test_a_reclaimed_holder_does_not_remove_the_new_holders_lock(tmp_path):
    path = tmp_path / "ledger.lock"
    first = lifecycle.HandoffLock(tmp_path, "meter", path=path).acquire()
    if os.name == "nt":
        try:
            with pytest.raises(PermissionError) as blocked:
                path.unlink()
            assert blocked.value.winerror == 32
            with pytest.raises(lifecycle.LockHeld):
                lifecycle.HandoffLock(tmp_path, "meter", path=path).acquire()
        finally:
            first.release()
        assert not path.exists()
        return
    path.unlink()  # the lock is reclaimed and a second holder makes its own
    second = lifecycle.HandoffLock(tmp_path, "meter", path=path).acquire()
    first.release()
    assert path.exists()
    second.release()
    assert not path.exists()


def test_a_failed_first_write_closes_the_descriptor_and_leaves_no_empty_lock(tmp_path, monkeypatch):
    path = tmp_path / "ledger.lock"
    lock = lifecycle.HandoffLock(tmp_path, "meter", path=path, mode=0o600)

    def refuse(fd, data):
        raise OSError("planted: disk full")

    monkeypatch.setattr(os, "write", refuse)
    with pytest.raises(OSError, match="planted"):
        lock.acquire()
    monkeypatch.undo()
    assert lock._fd is None and not path.exists()
