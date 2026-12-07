"""Tests for the lifecycle CLI's safety layer.

Covers the load-bearing safety properties:

* **Layer-2 fail-safe.**  `session-end` defaults to
  reflection-only; `--handoff` without the designation marker refuses
  non-interactively (exits non-zero, never blocks on input); with the marker it
  proceeds.
* **Non-destructive handoff preparation.** The real `tools/session.py` command
  surfaces a changed intent log, previews pruning, and
  preserves both targets until the user-run guarded command.
* **`--handoff --dry-run` mutation manifest.**  Emits the manifest, mutates
  nothing, needs no marker.
* **The concurrent-handoff lock.**  A second handoff fails closed while a
  live holder holds the lock *even past the lease interval*; the lock is removed
  on an ordinary exception; a hard-killed (provably-dead) holder with an
  expired lease is reclaimable -- but an age-only-stale lock is **not** stolen.
* **Resolve-don't-bake: absent degrades, present-but-wrong refuses.**
  The interpreter is resolved from per-worktree Git administration and reported;
  a structurally-valid-but-absent path degrades to the current interpreter
  with a warning naming the stale path and the substitute, exactly once per
  process; every other tampered shape (relative, parent-traversal, wrong
  schema, present-but-non-executable, present-directory, symlinked leaf or
  parent, uninspectable) still refuses before running anything; with no
  config the runtime-resolver fallback is used and surfaced.

Guards:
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

Whole-file guard reasons:
templates/skills/_lib/session.py -- the tests load the module and drive `main` through session end, the handoff lock, interpreter resolution and the stale-binding path, which spans the file.
templates/skills/_lib/git_read.py -- `session.py` reads Git state through it for the binding and interpreter checks.
dev/tools/session.py, dev/tools/git_read.py, dev/tools/intent.py and the seven `dev/tools/_intent/` modules -- the real-command test copies them into a scratch repository and runs `session-end` and the intent `claim` and `release` commands as subprocesses; the package is imported as one unit.

Checks:
- Session end is reflection-only by default, and a handoff without its
  marker refuses without writing.
- A live handoff lock blocks a second handoff, and a dead holder's expired
  lease is reclaimed.
- The interpreter comes from the local environment file, and a tampered or
  stale file refuses or degrades with guidance.
- A full handoff surfaces intents and prunes only released pairs.
- Session start never rewrites a stale binding.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_lifecycle_failsafe.py
"""
from __future__ import annotations

import importlib.util
import inspect
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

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


def _install_synthetic_meter(root: Path) -> None:
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "meter.py").write_text(
        "print('{\"schema\":\"cairn-meter-refresh/1\","
        "\"status\":\"ok\",\"reason\":\"none\","
        "\"coverage\":\"unknown\"}')\n",
        encoding="utf-8",
    )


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


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(root), check=True,
                   capture_output=True, text=True)


def _binding_path(root: Path) -> Path:
    path = lifecycle._git_binding_path(root)
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch) -> Path:
    root = tmp_path.resolve()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@e.com")
    _git(root, "config", "user.name", "T")
    _git(root, "config", "commit.gpgsign", "false")
    (root / "f.txt").write_text("x", encoding="utf-8")
    _git(root, "add", "f.txt")
    _git(root, "commit", "-q", "-m", "init")
    monkeypatch.delenv("CAIRN_HANDOFF_OWNER", raising=False)
    monkeypatch.setenv("CAIRN_AGENT", "owner")
    monkeypatch.chdir(root)
    return root


# --- Layer-2 fail-safe -------------------------------------------------------


def test_session_end_default_is_reflection_only(repo, capsys):
    # No flag: writes a reflection, runs no destructive/handoff step.
    rc = lifecycle.main(["session-end"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "reflection-only goodnight complete" in out
    assert "mutation manifest" not in out


def test_handoff_without_marker_refuses_nonblocking(repo, capsys):
    rc = lifecycle.main(["session-end", "--handoff"])
    assert rc == 1  # refuses, does not block on input
    assert "no maintainer-designation marker" in capsys.readouterr().err


def test_handoff_dry_run_emits_manifest_no_marker_no_writes(repo, capsys):
    # A stale reflection that *would* be pruned by a real handoff.
    refl = repo / "dev" / "reflections"
    refl.mkdir(parents=True)
    old = refl / "2000-01-01-someone.md"
    old.write_text("old", encoding="utf-8")

    rc = lifecycle.main(["session-end", "--handoff", "--dry-run"])

    out = capsys.readouterr().out
    assert rc == 0
    assert "mutation manifest" in out
    assert "would prune 1 reflection" in out
    assert old.exists()  # dry-run mutated nothing


def test_handoff_with_marker_runs_and_prunes(repo, monkeypatch, capsys):
    refl = repo / "dev" / "reflections"
    refl.mkdir(parents=True)
    old = refl / "2000-01-01-someone.md"
    old.write_text("old", encoding="utf-8")
    _install_synthetic_meter(repo)
    monkeypatch.setenv("CAIRN_HANDOFF_OWNER", "1")

    rc = lifecycle.main(["session-end", "--handoff"])

    out = capsys.readouterr().out
    assert rc == 0
    assert "pruned 1 reflection" in out
    assert not old.exists()  # the stale reflection was pruned
    assert not (lifecycle._state_dir(repo) / "handoff.lock").exists()  # released


def test_real_cli_preparation_preserves_targets_and_user_command_prunes(
    repo,
):
    """Exercise preparation, a changed intent log, then the guarded user path."""
    old_reflection = repo / "dev" / "reflections" / "2000-01-01-old.md"
    old_reflection.parent.mkdir(parents=True)
    old_reflection.write_bytes(b"old reflection\n")
    intent_log = repo / "dev" / "intents.jsonl"
    session_cli = CAIRN_ROOT / "dev" / "tools" / "session.py"
    intent_cli = CAIRN_ROOT / "dev" / "tools" / "intent.py"
    git_read_cli = CAIRN_ROOT / "dev" / "tools" / "git_read.py"
    # Install real sibling tools into this disposable repository so their
    # file-relative ledgers are confined here rather than to Cairn's checkout.
    tools = repo / "tools"
    tools.mkdir()
    shutil.copy2(session_cli, tools / "session.py")
    shutil.copy2(CAIRN_ROOT / "dev" / "tools" / "evolution_infer.py", tools)
    from datetime import date, timedelta
    today = date.today()
    tracker_dir = repo / "dev" / "measurement"
    tracker_dir.mkdir()
    (tracker_dir / "probe.md").write_text(
        "**Rolling window**: 14 days\n\n## Incidents\n"
        "| Date | Event Class | Impact |\n|---|---|---|\n"
        f"| {today - timedelta(days=1)} | c1-recurrence | occurred |\n"
        f"| {today - timedelta(days=2)} | c1-recurrence | occurred |\n",
        encoding="utf-8",
    )
    shutil.copy2(intent_cli, tools / "intent.py")
    shutil.copy2(git_read_cli, tools / "git_read.py")
    shutil.copytree(CAIRN_ROOT / "dev" / "tools" / "_intent", tools / "_intent")
    _install_synthetic_meter(repo)
    session_cli = tools / "session.py"
    intent_cli = tools / "intent.py"
    env = os.environ.copy()
    env["CAIRN_AGENT"] = "test-owner"
    env["CAIRN_SESSION"] = "handoff-prep"
    env.pop("CAIRN_HANDOFF_OWNER", None)

    before = subprocess.run(
        [sys.executable, str(session_cli), "session-end", "--prepare-handoff"],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert before.returncode == 0, before.stderr
    assert "event-class 'c1-recurrence' has 2 'occurred'" in before.stdout
    assert "filing upstream?" not in before.stdout + before.stderr
    assert "would prune 1 reflection" in before.stdout
    assert "active work-intents" in before.stdout
    assert "rate-limit gate + fold-up backlog" in before.stdout
    assert "cannot prove that no session is appending" in before.stdout
    assert old_reflection.read_bytes() == b"old reflection\n"
    assert not intent_log.exists()
    assert list(
        (repo / "dev" / "reflections").glob("*-test-owner-handoff-prep.md")
    )

    # A claim appended after preparation appears in the next read; no readiness
    # state was saved, and preparation leaves the changed log byte-for-byte.
    claimed = subprocess.run(
        [sys.executable, str(intent_cli), "claim", "--files", "late.py",
         "--action", "claim after preparation", "--agent", "late-session"],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert claimed.returncode == 0, claimed.stderr
    claim_id = claimed.stdout.strip().splitlines()[-1]
    changed_log = intent_log.read_bytes()
    after = subprocess.run(
        [sys.executable, str(session_cli), "session-end", "--prepare-handoff"],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert after.returncode == 0, after.stderr
    assert "late.py" in after.stdout
    assert intent_log.read_bytes() == changed_log
    assert old_reflection.read_bytes() == b"old reflection\n"

    released = subprocess.run(
        [sys.executable, str(intent_cli), "release", claim_id],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert released.returncode == 0, released.stderr
    env["CAIRN_HANDOFF_OWNER"] = "1"
    user_run = subprocess.run(
        [sys.executable, str(session_cli), "session-end", "--handoff"],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert user_run.returncode == 0, user_run.stderr
    assert "event-class 'c1-recurrence' has 2 'occurred'" in user_run.stdout
    assert "filing upstream?" not in user_run.stdout + user_run.stderr
    assert "pruned 1 reflection" in user_run.stdout
    assert "does not fill in the reflection" in user_run.stdout
    assert not old_reflection.exists()
    assert not (repo / "dev" / ".cairn" / "handoff.lock").exists()


def test_handoff_marker_via_state_file(repo, capsys):
    (lifecycle._state_dir(repo)).mkdir(parents=True)
    (lifecycle._state_dir(repo) / "handoff-owner").write_text("", encoding="utf-8")
    _install_synthetic_meter(repo)
    rc = lifecycle.main(["session-end", "--handoff"])
    assert rc == 0
    assert "guarded pruning complete" in capsys.readouterr().out


# --- the concurrent-handoff lock ---------------------------------------------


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


# Windows liveness is asked of kernel32, not of ``os.kill``.  These tests give
# the helper a scripted kernel32, so they run on every host and need no real
# Windows process; the two lock tests above cover the real call on Windows.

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


# --- resolve-don't-bake: absent degrades, present-but-wrong refuses ---------


def test_interpreter_resolved_from_local_env_and_reported(repo, capsys):
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    # A real, absolute, non-symlinked executable: the running interpreter,
    # resolved to defeat any /var -> /private/var symlink on the leaf path.
    interp = str(Path(sys.executable).resolve())
    _binding_path(repo).write_text(
        json.dumps({"interpreter": interp}), encoding="utf-8")

    rc = lifecycle.main(["session-start"])

    out = capsys.readouterr().out
    assert rc == 0
    assert f"interpreter: {Path(interp).as_posix()}  (from local-env.json)" in out


def test_absent_local_env_uses_fallback_with_guidance(repo, capsys):
    rc = lifecycle.main(["session-start"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "(from fallback)" in captured.out
    assert "no per-worktree Git interpreter binding" in captured.err


def _make_exe(path: Path, body: str = "#!/bin/sh\nexit 0\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


# The two absent-path values
# (`/usr/bin/python --foo`, `/no/such/python`) that used to live in this
# parametrize now DEGRADE, not refuse (see test_stale_interpreter_path_
# degrades_with_guidance below) -- replaced with a present-non-executable
# file and a present directory, materialized in the body via a
# non-id-representable sentinel dict (module-level parametrize values cannot
# use the `repo` fixture, and `_make_exe` is defined above but the file it
# writes needs a per-test tmp path). `ids=` pinned explicitly: an
# all-dict-except-one-string parametrize list silently drops a node from
# collection, verified empirically this session's plan-review.
@pytest.mark.parametrize("bad", [
    {"interpreter": "relative/python"},          # not absolute
    pytest.param({"kind": "present-nonexec"}, marks=pytest.mark.skipif(
        os.name != "posix", reason="present non-executable case is POSIX-only")),
    {"kind": "present-dir"},                      # present, a directory
    {"nope": "/usr/bin/python"},                  # wrong schema (no interpreter key)
    {"kind": "extra-key"},                        # a valid interpreter plus one more key
    {"kind": "linked-parent-absent-leaf"},        # symlinked parent, leaf does not exist
], ids=["bad0", "bad1", "bad2", "bad3", "extra-key", "linked-parent-absent-leaf"])
def test_tampered_local_env_refuses(repo, bad):
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    if bad.get("kind") == "present-nonexec":
        nonexec = repo / "nonexec"
        nonexec.write_text("not executable", encoding="utf-8")
        bad = {"interpreter": str(nonexec)}
    elif bad.get("kind") == "present-dir":
        adir = repo / "adir"
        adir.mkdir()
        bad = {"interpreter": str(adir)}
    elif bad.get("kind") == "extra-key":
        bad = {"interpreter": str(_make_exe(repo / "bin" / "python")),
               "evil": "x"}
    elif bad.get("kind") == "linked-parent-absent-leaf":
        real_dir = repo / "realdir"
        real_dir.mkdir()
        link_dir = repo / "linkdir"
        try:
            make_symlink(link_dir, real_dir)
        except (OSError, NotImplementedError):
            pytest.skip("host refused to create a symlink")
        bad = {"interpreter": str(link_dir / "python")}
    _binding_path(repo).write_text(json.dumps(bad), encoding="utf-8")
    # Refuses before running anything: session-start resolves eagerly.
    rc = lifecycle.main(["session-start"])
    assert rc == 1


# Materialized from the test's resolved `repo` path, not hardcoded
# POSIX literals -- `/usr/bin/python --foo` / `/no/such/python` are not
# absolute under PureWindowsPath, so on Windows they would hit the
# "must be an absolute path" fatal branch instead of the accepted
# absent-path degrade.
@pytest.mark.parametrize("stale_kind", ["plain-absent", "appended-argument"],
                          ids=["plain-absent", "appended-argument"])
def test_stale_interpreter_path_degrades_with_guidance(repo, stale_kind, capsys):
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    if stale_kind == "plain-absent":
        stale = str(repo / "no" / "such" / "python")
    else:
        stale = f"{repo / 'python'} --foo"
    _binding_path(repo).write_text(
        json.dumps({"interpreter": stale}), encoding="utf-8")

    rc = lifecycle.main(["session-start"])

    out, err = capsys.readouterr()
    assert rc == 0
    assert "(from fallback-stale)" in out
    assert lifecycle._REBIND_REMEDY in err
    # The Decision's binding condition requires both the stale value and
    # the substituted interpreter named in the warning, not merely a generic
    # remedy string.
    # The warning prints a path with `/` on Windows so it can be pasted back.
    assert stale.replace(os.sep, "/") in err
    assert sys.executable.replace(os.sep, "/") in err


def test_stale_binding_is_not_rewritten(repo):
    """The resolver contains no write path against `local-env.json`
    today -- this is a forward regression guard against the explicitly-
    rejected auto-rebind alternative, not a guard against a mechanism that
    presently exists."""
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    cfg = _binding_path(repo)
    stale = str(repo / "no" / "such" / "python")
    payload = json.dumps({"interpreter": stale})
    cfg.write_text(payload, encoding="utf-8")
    before = cfg.read_bytes()

    lifecycle.main(["session-start"])

    assert cfg.read_bytes() == before


@pytest.mark.skipif(os.name != "posix" or os.geteuid() == 0,
                     reason="EACCES-parent case needs a non-root POSIX host")
def test_uninspectable_interpreter_path_refuses(repo):
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    blocked = repo / "blocked"
    blocked.mkdir()
    inner = blocked / "python"
    _binding_path(repo).write_text(
        json.dumps({"interpreter": str(inner)}), encoding="utf-8")
    os.chmod(blocked, 0o000)
    try:
        with pytest.raises(lifecycle.LifecycleError) as exc:
            lifecycle._resolve_interpreter(repo)
        assert "could not be inspected" in str(exc.value)
    finally:
        os.chmod(blocked, 0o755)


def test_full_handoff_surfaces_intents(repo, tmp_path, monkeypatch, capsys):
    # Finding 2: the real (non-dry-run) handoff actually runs the active-intent
    # read its manifest promises -- not just session-start.
    fake_intent = _make_exe(
        tmp_path / "fake_intent.py",
        body="import sys; print('INTENT-LIST-RAN', ' '.join(sys.argv[1:]))\n",
    )
    monkeypatch.setattr(
        lifecycle, "_sibling_tool",
        lambda name: fake_intent if name == "intent.py" else None,
    )
    _install_synthetic_meter(repo)
    monkeypatch.setenv("CAIRN_HANDOFF_OWNER", "1")

    rc = lifecycle.main(["session-end", "--handoff"])

    out = capsys.readouterr().out
    assert rc == 0
    assert "INTENT-LIST-RAN list" in out  # invoked as [interp, intent, "list"]
