#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Cairn's launcher for the test graph: run the whole graph on a test VM, and guard direct pytest there.

``test_graph.py run --launcher cairn-vm ...`` hands the whole command and the exact commit it was run at to this file
(the host setting ``CAIRN_LAUNCHER_CAIRN_VM`` names it; ``[tool.test_graph] launchers`` lists the name). The graph then
runs on the VM as ``vm.py graph`` does, with that host's own store, roster, refusals and certification; this machine
saves nothing from it. The hosts are the ones ``vm.py`` reads (``~/.cairn/vms.json``): the host that has
``"launcher": true``, or the only host.

Commands the core sends::

    vm_launcher.py identity                          # one JSON line: name, host, SHA-256 of this file
    vm_launcher.py run COMMIT -- ARGUMENT ...        # the graph's ``run`` arguments, run on the host at COMMIT

The remote half runs through ``vm.py``'s base64 payload route, so no argument reaches a shell; it checks the bundle's SHA-256, fetches
COMMIT from it, places COMMIT in a private worktree, and fails unless that worktree's ``HEAD`` is COMMIT with no change, before
and after the command. When the local side ends, the remote command's process group ends too.

The pytest guard below is the part of Cairn's graph that only a test VM needs: with ``CAIRN_VM_PYTEST_BASETEMP`` set,
direct pytest must use that one private temporary base, and each worker a child of it (``vm.py run`` sets it).

Promises:
- ``identity`` answers the launcher's name, its host and the SHA-256 of this file, so the core can refuse a wrapper
  whose target changes.
- ``launch_here`` runs the command only in a worktree whose ``HEAD`` equals the requested commit with no change
  before and after; otherwise it exits 3 and the run gives no pass.
- A closed standard input, or the time limit, ends the command's whole process group.
- The pytest guard refuses a second ``--basetemp``, an ``addopts`` override and a worker with another base.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

try:
    import pytest
except ImportError:  # the local half runs without pytest
    pytest = None

NAME = "cairn-vm"
_COMMIT = re.compile(r"[a-f0-9]{40,64}\Z")  # a commit or a SHA-256 in hex
_BASETEMP = "CAIRN_VM_PYTEST_BASETEMP"
_SECONDS = 24 * 3600  # the whole graph on a VM: no real run takes a day
_hookimpl = pytest.hookimpl if pytest is not None else (lambda **_: (lambda function: function))


def _vm():
    try:
        from . import vm
    except ImportError:
        import vm
    return vm


# ---------------------------------------------------------------------------
# The pytest guard (direct pytest on a VM)
# ---------------------------------------------------------------------------


def check_basetemp(options, args):
    """Refuse a run that does not use the one private base named by ``CAIRN_VM_PYTEST_BASETEMP``."""
    expected = os.environ.get(_BASETEMP)
    if expected is None:
        return
    path = Path(expected)
    flags = args[:args.index("--")] if "--" in args else args
    bases = sum(arg == "--basetemp" or arg.startswith("--basetemp=") for arg in flags)
    overrides = getattr(options, "override_ini", None) or ()
    if (bases != 1 or any(item.partition("=")[0].strip() == "addopts" for item in overrides)
            or not path.is_absolute() or path.resolve() != path
            or not options.basetemp or Path(options.basetemp) != path
            or getattr(options, "tx", None) or getattr(options, "px", None)):
        raise pytest.UsageError("managed VM pytest requires its single private temporary base")


class DirectTempGuard:
    @_hookimpl(wrapper=True, tryfirst=True)
    def pytest_load_initial_conftests(self, early_config, args):
        check_basetemp(early_config.known_args_namespace, args)
        if not early_config.pluginmanager.hasplugin(__name__):
            raise pytest.UsageError("managed VM pytest requires the temporary-base plugin")
        return (yield)


def managed_pytest_main():
    """Start direct managed pytest with a guard that a plugin-name option cannot remove."""
    if not os.environ.get(_BASETEMP):
        raise SystemExit("managed VM pytest has no temporary base")
    raise SystemExit(pytest.main(sys.argv[1:], plugins=[DirectTempGuard(), sys.modules[__name__]]))


@_hookimpl(wrapper=True, tryfirst=True)
def pytest_load_initial_conftests(early_config, args):
    check_basetemp(early_config.known_args_namespace, args)
    return (yield)


def pytest_configure(config):
    """Each local worker uses its own child of the base."""
    expected = os.environ.get(_BASETEMP)
    if expected is not None and hasattr(config, "workerinput"):
        worker = Path(expected) / ("popen-" + config.workerinput["workerid"])
        if not config.option.basetemp or Path(config.option.basetemp) != worker:
            raise pytest.UsageError("managed VM pytest worker has a different temporary base")


# ---------------------------------------------------------------------------
# The remote half: one command in a private worktree of one commit
# ---------------------------------------------------------------------------


def _git(folder, *args):
    return subprocess.run(["git", "-c", f"core.hooksPath={os.devnull}", "-C", str(folder), *args],
                          capture_output=True, text=True, check=False)


def _unchanged(work, commit):
    """True when ``work``'s ``HEAD`` is ``commit`` and nothing differs from it."""
    head = _git(work, "rev-parse", "HEAD")
    status = _git(work, "status", "--porcelain", "--ignored=no")
    return head.returncode == 0 and head.stdout.strip() == commit and status.returncode == 0 and not status.stdout.strip()


def _stop(process):
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
    except (ProcessLookupError, PermissionError, OSError):
        pass


def launch_here(words, root, *, env=None, seconds=_SECONDS):
    """Run ``words[4:]`` (after ``--``) in a private worktree of the bundle's commit; return the exit status.

    ``words`` is ``[bundle, commit, bundle SHA-256, '--', command ...]``. The checkout the command is run from (the
    current folder) supplies the objects; ``root`` is the invocation's private folder, where the worktree is made and
    removed. A bundle whose hash differs from the one sent is refused.
    """
    if len(words) < 5 or words[3] != "--" or not _COMMIT.fullmatch(words[1]) or not _COMMIT.fullmatch(words[2]):
        print("launch: the request is not a bundle, a commit, a hash and a command", file=sys.stderr)
        return 2
    bundle, commit, command = words[0], words[1], words[4:]
    try:
        found = hashlib.sha256(Path(bundle).read_bytes()).hexdigest()
    except OSError:
        found = ""
    if found != words[2]:
        print("launch: the bundle on the host is not the one sent (SHA-256 differs)", file=sys.stderr)
        return 3
    fetched = _git(".", "fetch", "-q", bundle, f"refs/cairn-launch/{commit}")
    work = Path(root) / "work"
    if fetched.returncode or _git(".", "worktree", "add", "--detach", "-q", str(work), commit).returncode:
        print("launch: the commit could not be placed in a private worktree", file=sys.stderr)
        return 3
    try:
        if not _unchanged(work, commit):
            print("launch: the private worktree is not the requested commit", file=sys.stderr)
            return 3
        env = {key: value for key, value in (os.environ if env is None else env).items()
               if not key.startswith("CAIRN_VM_")}
        process = subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.PIPE,
                                   start_new_session=os.name == "posix")
        process.stdin.close()
        gone = threading.Event()

        def watch_input():  # the local side holds our standard input open for as long as it runs
            try:
                sys.stdin.buffer.read()
            except (OSError, ValueError):
                pass
            if not gone.is_set():
                _stop(process)

        threading.Thread(target=watch_input, daemon=True).start()
        deadline = time.monotonic() + seconds
        try:
            while process.poll() is None:
                if time.monotonic() > deadline:
                    _stop(process)
                    print("launch: the command ran past its time limit", file=sys.stderr)
                    break
                time.sleep(0.05)
        finally:
            gone.set()
            _stop(process)
            process.wait()
        if not _unchanged(work, commit):
            print("launch: the private worktree changed during the command; no pass", file=sys.stderr)
            return 3
        return process.returncode
    finally:
        _git(".", "worktree", "remove", "--force", str(work))
        _git(".", "worktree", "prune")


# ---------------------------------------------------------------------------
# The local half: what the core runs
# ---------------------------------------------------------------------------


def _host(hosts):
    chosen = [host for host in hosts.values() if host.get("launcher") is True] or (
        list(hosts.values()) if len(hosts) == 1 else [])
    if len(chosen) != 1:
        raise ValueError('name one host with "launcher": true in the host file')
    return chosen[0]


def identity():
    """Return the answer to ``identity``: name, host and the SHA-256 of this file."""
    host = _host(_vm().load_hosts())
    return {"name": NAME, "host": host["ssh"], "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def _bundle(commit, folder):
    ref = f"refs/cairn-launch/{commit}"
    if _git(".", "update-ref", ref, commit).returncode:
        raise ValueError("the commit is not in this checkout")
    try:
        path = Path(folder) / f"cairn-launch-{commit[:12]}.bundle"
        done = _git(".", "bundle", "create", str(path), ref)
        if done.returncode:
            raise ValueError("git could not bundle the commit")
        return path
    finally:
        _git(".", "update-ref", "-d", ref)


def run(commit, arguments):
    """Send COMMIT to the host and run the graph's ``run`` arguments there; return the exit status."""
    vm = _vm()
    host = _host(vm.load_hosts())
    with tempfile.TemporaryDirectory(prefix="cairn-launch-") as folder:
        bundle = _bundle(commit, folder)
        digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
        if subprocess.run(["scp", "-q", *vm.SSH_OPTIONS, str(bundle), vm._scp_target(host, bundle.name)]).returncode:
            print("launch: copy to the host failed", file=sys.stderr)
            return 1
    remote = vm._remote_path(host, bundle.name)
    command = ["{python}", "dev/tools/test_graph.py", "run", *arguments]
    words = [remote, commit, digest, "--", *[host["python"] if word == "{python}" else word for word in command]]
    payload = base64.urlsafe_b64encode(json.dumps(["launch", words]).encode("ascii")).decode("ascii")
    line = vm.remote_command(host, ["{python}", "dev/tools/vm.py", "_run_here", payload])
    child = subprocess.Popen(["ssh", *vm.SSH_OPTIONS, host["ssh"], line], stdin=subprocess.PIPE)
    try:  # the pipe stays open while we run: when it closes, the host ends the command
        return child.wait()
    finally:
        child.stdin.close()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        if argv == ["identity"]:
            print(json.dumps(identity()))
            return 0
        if len(argv) >= 3 and argv[0] == "run" and argv[2] == "--" and _COMMIT.fullmatch(argv[1]):
            return run(argv[1], argv[3:])
    except (OSError, ValueError) as error:
        print(f"launcher: {error}", file=sys.stderr)
        return 2
    print("usage: vm_launcher.py identity | run COMMIT -- ARGUMENT ...", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
