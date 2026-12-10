#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Work with the project checkout on remote hosts: sync it, run a command, and be the launcher that runs the graph there.

The hosts are the user's own, so they live in ``~/.cairn/remotes.json`` (or the file
``CAIRN_REMOTES`` names), one entry per host, named as you like (here ``linux`` and ``windows``)::

    {"linux": {"ssh": "linux-dev", "os": "posix",
               "checkout": "/home/user/Code/project", "transfer": "/home/user/Transfer",
               "python": "/home/user/miniconda3/envs/project/bin/python3.13"},
     "windows": {"ssh": "windows-dev", "os": "windows",
                 "checkout": "C:\\\\Users\\\\user\\\\Code\\\\project",
                 "transfer": "C:\\\\Users\\\\user\\\\Transfer",
                 "python": "C:\\\\ProgramData\\\\miniconda3\\\\envs\\\\project\\\\python.exe",
                 "path_prefix": "C:\\\\Program Files\\\\Git\\\\usr\\\\bin"}}

The optional key ``"launcher": true`` marks the host this tool sends ``test_graph.py run --launcher`` commands to; without
it the only host is used, and several hosts are refused.

The graph runs on a host one way: ``test_graph.py run --launcher cairn-remote ...``. The host setting
``CAIRN_LAUNCHER_CAIRN_REMOTE`` names a copy of this one file kept outside the checkout (``[tool.test_graph] launchers``
lists the name); the graph hashes that copy before its first run and after each run. The copy needs nothing beside it.
The remote half runs from the host's own checkout (``dev/tools/remote.py _run_here``), so run ``sync`` before the first launcher
run, and refresh the outside copy after each edit of this file (its SHA-256 is the launcher's identity). The preview
(``--preview``), the approved file count (``--maintainer-approved``), ``-n`` and ``--retry`` are the graph's own ``run``
arguments, and the launcher forwards them unchanged.

Usage::

    python dev/tools/remote.py sync linux
    python dev/tools/remote.py run windows -- {python} -m pytest -q tests/test_example.py
    python dev/tools/remote.py check windows

Commands the core sends to the copy::

    remote.py identity                          # one JSON line: name, host, SHA-256 of this file
    remote.py run COMMIT -- ARGUMENT ...        # the graph's ``run`` arguments, run on the host at COMMIT

Promises:
- ``sync`` bundles the branch (default: the checkout's current one) with its tags, copies it to the host's transfer
  folder, refuses when the SHA-256 differs on the two ends or the host's checkout has
  changes, fast-forwards the checkout, keeps only that newest bundle of the project in the
  transfer folder (other projects' files stay), and binds the checkout to the
  configured Python when it is not bound.
- ``run`` runs one command in the host's checkout; ``{python}`` stands for the
  configured interpreter; on Windows the configured folder goes first on
  ``PATH`` for that command only. Each command gets its own default scratch
  folder. Direct configured Python pytest launches require an
  explicit owned pytest base. Cleanup touches only that invocation's folder.
  Importing this file only defines names (pytest loads it as a plugin on a host).
- ``identity`` answers the launcher's name, its host and the SHA-256 of this file, so the core can refuse a wrapper
  whose target changes.
- ``run COMMIT -- ARGUMENT ...`` (a hex commit, not a host name) sends COMMIT to the host in a bundle and runs the graph's
  ``run`` arguments there, in a private worktree whose ``HEAD`` equals COMMIT with no change before and after;
  otherwise the remote half exits 3 and the run gives no pass. A closed standard input, or the time limit, ends the
  command's whole process group. No argument reaches a shell: the request travels as a base64 payload.
- The pytest guard (below) refuses a second ``--basetemp``, an ``addopts`` override and a worker with another base.
- ``check`` reports the checkout commit, visible test process count and last
  graph-run summary without changing the host. It never displays process arguments.
- ``clean`` reports checkout changes and leaves temporary folders alone.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

try:
    import pytest
except ImportError:  # the local half and the commands run without pytest
    pytest = None

SSH_OPTIONS = ("-o", "ConnectTimeout=30", "-o", "ServerAliveInterval=60")
KEYS = ("ssh", "os", "checkout", "transfer", "python")
NAME = "cairn-remote"
_COMMIT = re.compile(r"[a-f0-9]{40,64}\Z")  # a commit or a SHA-256 in hex
_BASETEMP = "CAIRN_REMOTE_PYTEST_BASETEMP"
_SECONDS = 24 * 3600  # the whole graph on a host: no real run takes a day
_hookimpl = pytest.hookimpl if pytest is not None else (lambda **_: (lambda function: function))


def _repo_root() -> Path:
    """The checkout this tool is in; read only when a command needs it, so a copy kept elsewhere imports cleanly."""
    import runpy  # noqa: PLC0415 (only the sync commands need the checkout)
    helper = Path(__file__).resolve().parent / "repo_root.py"
    if not helper.is_file():  # a template copy: the shared helper in templates/skills/_lib
        helper = next(p for p in Path(__file__).resolve().parents if p.name == "templates").parent / "templates" / "skills" / "_lib" / "repo_root.py"
    return Path(runpy.run_path(str(helper))["repo_root"]())


def load_hosts(path: Path | None = None) -> dict:
    """Read and check the host file; raise ValueError with a plain reason."""
    path = path or Path(os.environ.get("CAIRN_REMOTES") or Path.home() / ".cairn" / "remotes.json")
    try:
        hosts = json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        raise ValueError(f"no host file at {path}; see this tool's docstring") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not JSON: {exc}") from None
    if not isinstance(hosts, dict) or not hosts:
        raise ValueError(f"{path} names no hosts")
    for name, host in hosts.items():
        missing = [key for key in KEYS if not isinstance(host, dict) or not isinstance(host.get(key), str)]
        if missing:
            raise ValueError(f"host {name!r} lacks {', '.join(missing)}")
        if host["os"] not in ("posix", "windows"):
            raise ValueError(f"host {name!r}: os must be posix or windows")
    return hosts


def _quote(host: dict, word: str) -> str:
    if host["os"] == "posix":
        return shlex.quote(word)
    return f'"{word}"' if re.search(r'[\s&|<>^()]', word) else word


def remote_command(host: dict, words: list[str]) -> str:
    """The one string ssh runs in the checkout, with ``{python}`` filled in."""
    words = [host["python"] if word == "{python}" else word for word in words]
    line = " ".join(_quote(host, word) for word in words)
    if host["os"] == "posix":
        return f"cd {shlex.quote(host['checkout'])} && {line}"
    prefix = host.get("path_prefix")
    path = f'set "PATH={prefix};%PATH%" && ' if prefix else ""
    return f'cd /d "{host["checkout"]}" && {path}{line}'


def _ssh(host: dict, command: str, *, capture: bool = False) -> subprocess.CompletedProcess:
    for attempt in (1, 2):  # one retry: hosts sometimes time out during the banner exchange
        result = subprocess.run(["ssh", *SSH_OPTIONS, host["ssh"], command],
                                capture_output=capture, text=True, check=False)
        if result.returncode != 255 or attempt == 2:
            return result
    return result


def _remote_path(host: dict, name: str) -> str:
    sep = "\\" if host["os"] == "windows" else "/"
    return host["transfer"].rstrip("\\/") + sep + name


def _scp_target(host: dict, name: str) -> str:
    return f"{host['ssh']}:{_remote_path(host, name).replace(chr(92), '/')}"


def current_branch() -> str:
    """The branch this checkout is on; refuses a detached HEAD."""
    name = subprocess.run(["git", "-C", str(_repo_root()), "branch", "--show-current"],
                          capture_output=True, text=True, check=True).stdout.strip()
    if not name:
        raise SystemExit("remote: the checkout is on a detached HEAD; pass --branch")
    return name


def sync(host: dict, branch: str) -> int:
    root = _repo_root()
    short = subprocess.run(["git", "-C", str(root), "rev-parse", "--short=8", branch],
                           capture_output=True, text=True, check=True).stdout.strip()
    name = f"cairn-{short}.bundle"
    with tempfile.TemporaryDirectory() as folder:
        bundle = Path(folder) / name
        subprocess.run(["git", "-C", str(root), "bundle", "create", str(bundle), branch, "--tags"],
                       check=True, capture_output=True)
        digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
        if subprocess.run(["scp", "-q", *SSH_OPTIONS, str(bundle), _scp_target(host, name)]).returncode:
            print("sync: copy to the host failed", file=sys.stderr)
            return 1
    remote = _remote_path(host, name)
    there = _ssh(host, remote_command(host, ["sha256sum", remote]), capture=True)
    if there.returncode or digest not in there.stdout.replace("\\", ""):
        print(f"sync: SHA-256 differs on the host (local {digest})", file=sys.stderr)
        return 1
    dirty = _ssh(host, remote_command(host, ["git", "status", "--porcelain"]), capture=True)
    if dirty.returncode or dirty.stdout.strip():
        print("sync: the host's checkout has changes; nothing merged:\n" + dirty.stdout, file=sys.stderr)
        return 1
    steps = [["git", "fetch", "-q", remote, branch, "refs/tags/*:refs/tags/*"],
             ["git", "merge", "-q", "--ff-only", "FETCH_HEAD"],
             ["git", "log", "--oneline", "-1"]]
    for words in steps:
        done = _ssh(host, remote_command(host, words))
        if done.returncode:
            print(f"sync: {' '.join(words[:2])} failed on the host", file=sys.stderr)
            return 1
    prune = ("import sys; from pathlib import Path; keep = sys.argv[2]; "
             "[q.unlink() for q in Path(sys.argv[1]).glob('cairn-*.bundle') if q.name != keep]")
    _ssh(host, remote_command(host, ["{python}", "-c", prune, host["transfer"], name]))
    binding = ("import sys; sys.path.insert(0, '.'); from pathlib import Path; "
               "from install._scaffold.install import write_local_env; "
               "print('binding', write_local_env(Path('.').resolve())[-1])")
    return _ssh(host, remote_command(host, ["{python}", "-c", binding])).returncode


def clean(host: dict) -> int:
    """Report checkout changes; leave all temporary folders alone."""
    status = _ssh(host, remote_command(host, ["git", "--no-optional-locks", "status", "--porcelain"]),
                  capture=True)
    if status.stdout.strip():
        print("clean: the host's checkout differs from Git (left in place):\n" + status.stdout.rstrip())
        return 1
    if status.returncode:
        print("clean: checkout status unavailable", file=sys.stderr)
    return status.returncode


def _visible_test_count() -> int | None:
    if os.name == "nt":
        command = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                   '(Get-CimInstance Win32_Process -Filter "Name LIKE \'python%.exe\' OR Name = \'pytest.exe\'").CommandLine']
    else:
        command = ["ps", "-eo", "comm=,args="]
    try:
        processes = subprocess.run(command, capture_output=True, text=True, errors="replace",
                                   timeout=10, check=True).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        return None
    if os.name != "nt":
        processes = [line for line in processes if re.match(r"\s*(python[\d.]*|pytest)\s", line)]
    return sum(bool(re.search(r"""(?:^|[\s\\/"'])pytest(?:\.exe)?(?=$|[\s"'])"""
                              r"""|test_graph\.py["']?\s+run(?:\s|$)""", line, re.I))
               for line in processes)


def _last_graph_run(common: Path) -> str:
    path = common / "test-graph" / "runs.jsonl"
    if any(part.is_symlink() or part.is_junction() for part in (path, path.parent)) or not path.is_file():
        return "unavailable"
    try:
        with path.open("rb") as handle:
            size = handle.seek(0, os.SEEK_END)
            handle.seek(max(size - 16384, 0))
            lines = handle.read(16384).splitlines()
    except OSError:
        return "unavailable"
    for line in reversed(lines):
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if not isinstance(row, dict) or type(row.get("status")) is not int:
            continue
        count = row.get("files")
        files = f"{count} test files" if type(count) is int and count >= 0 else "file count unavailable"
        return f"{files}, exit {row['status']}"
    return "unavailable"


def _check_here() -> int:
    try:
        result = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir", "HEAD"],
                                capture_output=True, text=True, timeout=10, check=True)
        common, commit = result.stdout.splitlines()
        if not Path(common).is_absolute() or not re.fullmatch("[a-f0-9]{40,64}", commit):
            raise ValueError
    except (OSError, subprocess.SubprocessError, ValueError):
        print("Checkout commit: unavailable")
        summary = "unavailable"
    else:
        print(f"Checkout commit: {commit}")
        summary = _last_graph_run(Path(common))
    count = _visible_test_count()
    visible = count if count is not None else "unavailable"
    print(f"Visible test processes: {visible}")
    print(f"Last graph run: {summary}")
    return 0


def check(host: dict) -> int:
    """Report selected status fields with no cleanup, sync, or test launch."""
    return _ssh(host, remote_command(host, ["{python}", "-B", "dev/tools/remote.py", "_check_here"])).returncode


def _directory_identity(path: Path) -> tuple[int, int]:
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or path.is_junction() or path.resolve(strict=True) != path:
        raise ValueError("temporary directory was redirected")
    return info.st_dev, info.st_ino


def _remove_run_folder(root: Path, identity: tuple[int, int], parent_identity: tuple[int, int]) -> None:
    """Claim the original directory for deletion away from the path visible to the command."""
    quarantine = None
    pending = root
    try:
        if (_directory_identity(root.parent) != parent_identity
                or _directory_identity(root) != identity):
            raise ValueError("temporary directory was replaced")
        quarantine = Path(tempfile.mkdtemp(prefix="cairn-cleanup-", dir=root.parent))
        moved = quarantine / "run"
        root.rename(moved)
        pending = moved
        if _directory_identity(moved) != identity:
            raise ValueError("temporary directory changed during cleanup")
        # Permission recovery by pathname could reach another job through a
        # replacement or redirect. Leave those paths for inspection.
        for folder, dirs, files in os.walk(moved, followlinks=False, onerror=_raise_walk_error):
            for name in (*dirs, *files):
                item = Path(folder) / name
                info = item.lstat()
                if stat.S_ISLNK(info.st_mode) or item.is_junction():
                    # rmtree removes the entry itself. The ownership scan must
                    # not enter it either, including Windows junctions.
                    if name in dirs:
                        dirs.remove(name)
                elif info.st_dev != identity[0]:
                    raise ValueError("temporary directory contains a mounted path")
        if _directory_identity(moved) != identity:
            raise ValueError("temporary directory changed during cleanup")
        shutil.rmtree(moved)
    except (OSError, ValueError) as error:
        print(f"remote: left temporary folder at {pending} ({type(error).__name__})", file=sys.stderr)
    finally:
        if quarantine is not None:
            try:
                quarantine.rmdir()
            except OSError:
                pass


def _raise_walk_error(error):
    raise error


# ---------------------------------------------------------------------------
# The pytest guard (direct pytest on a host)
# ---------------------------------------------------------------------------


def check_basetemp(options, args):
    """Refuse a run that does not use the one private base named by ``CAIRN_REMOTE_PYTEST_BASETEMP``."""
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
        raise pytest.UsageError("managed pytest requires its single private temporary base")


class DirectTempGuard:
    @_hookimpl(wrapper=True, tryfirst=True)
    def pytest_load_initial_conftests(self, early_config, args):
        check_basetemp(early_config.known_args_namespace, args)
        if not early_config.pluginmanager.hasplugin(__name__):
            raise pytest.UsageError("managed pytest requires the temporary-base plugin")
        return (yield)


def managed_pytest_main():
    """Start direct managed pytest with a guard that a plugin-name option cannot remove."""
    if not os.environ.get(_BASETEMP):
        raise SystemExit("managed pytest has no temporary base")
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
            raise pytest.UsageError("managed pytest worker has a different temporary base")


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
               if not key.startswith("CAIRN_REMOTE_")}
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


def _configured_pytest(words: list[str]) -> int | None:
    """Find a direct '-m pytest' invocation through the configured interpreter."""
    executable = shutil.which(words[0])
    if executable is None or Path(executable).resolve() != Path(sys.executable).resolve():
        return None
    index = 1
    while index < len(words) and words[index] in ("-B", "-u", "-s", "-E"):
        index += 1
    return index if words[index:index + 2] == ["-m", "pytest"] else None


def _run_here(payload: str) -> int:
    try:
        request = json.loads(base64.b64decode(payload, altchars=b"-_", validate=True))
        if not isinstance(request, list) or len(request) != 2:
            raise ValueError("invalid remote run request")
        route, words = request
        if route not in ("run", "launch") or not isinstance(words, list) or not words:
            raise ValueError("invalid remote run request")
        if not all(isinstance(word, str) and "\0" not in word for word in words):
            raise ValueError("invalid remote command arguments")
        parent = Path(tempfile.gettempdir()).resolve(strict=True)
        if parent.is_relative_to(Path.cwd().resolve()):
            raise ValueError("the host's temporary directory must be outside the checkout")
        parent_identity = _directory_identity(parent)
        root = Path(tempfile.mkdtemp(prefix="cairn-remote-", dir=parent))
        identity = _directory_identity(root)
    except (OSError, ValueError) as error:
        print(f"remote: cannot prepare a temporary folder: {error}", file=sys.stderr)
        return 2
    try:
        env = dict(os.environ, TMPDIR=str(root), TEMP=str(root), TMP=str(root))
        for key in ("CAIRN_REMOTE_PYTEST_BASETEMP", "CAIRN_GRAPH_LAUNCH_REQUEST",
                    "CAIRN_APPROVED_TEST_FILES", "CAIRN_FULL_SUITE", "CAIRN_RELEASE_GATE_ACTIVE"):
            env.pop(key, None)
        direct = _configured_pytest(words) if route == "run" else None
        if route == "launch":
            return launch_here(words, root, env=env)
        if direct is not None:
            base = str(root / "pytest")
            env["CAIRN_REMOTE_PYTEST_BASETEMP"] = base
            plugin = "dev.tools.remote"
            words = [*words[:direct], "-c", f"from {plugin} import managed_pytest_main; managed_pytest_main()",
                     "-p", plugin, "--basetemp", base, *words[direct + 2:]]
        elif route == "run":
            print("remote: private default scratch only. For enforced pytest isolation "
                  "run the configured Python directly with -m pytest.", file=sys.stderr, flush=True)
        return subprocess.run(words, env=env, check=False).returncode
    except OSError as error:
        print(f"remote: could not start command: {error}", file=sys.stderr)
        return 2
    finally:
        _remove_run_folder(root, identity, parent_identity)


def _run_remote(host: dict, words: list[str], route: str) -> int:
    command = [host["python"] if word == "{python}" else word for word in words]
    payload = base64.urlsafe_b64encode(json.dumps([route, command]).encode("ascii")).decode("ascii")
    return _ssh(host, remote_command(host, ["{python}", "dev/tools/remote.py", "_run_here", payload])).returncode


# ---------------------------------------------------------------------------
# The local half: what the core runs
# ---------------------------------------------------------------------------


def _launcher_host(hosts):
    chosen = [host for host in hosts.values() if host.get("launcher") is True] or (
        list(hosts.values()) if len(hosts) == 1 else [])
    if len(chosen) != 1:
        raise ValueError('name one host with "launcher": true in the host file')
    return chosen[0]


def identity():
    """Return the answer to ``identity``: name, host and the SHA-256 of this file."""
    host = _launcher_host(load_hosts())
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


def launch(commit, arguments):
    """Send COMMIT to the host and run the graph's ``run`` arguments there; return the exit status."""
    host = _launcher_host(load_hosts())
    with tempfile.TemporaryDirectory(prefix="cairn-launch-") as folder:
        bundle = _bundle(commit, folder)
        digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
        if subprocess.run(["scp", "-q", *SSH_OPTIONS, str(bundle), _scp_target(host, bundle.name)]).returncode:
            print("launch: copy to the host failed", file=sys.stderr)
            return 1
    remote = _remote_path(host, bundle.name)
    command = ["{python}", "dev/tools/test_graph.py", "run", *arguments]
    words = [remote, commit, digest, "--", *[host["python"] if word == "{python}" else word for word in command]]
    payload = base64.urlsafe_b64encode(json.dumps(["launch", words]).encode("ascii")).decode("ascii")
    line = remote_command(host, ["{python}", "dev/tools/remote.py", "_run_here", payload])
    child = subprocess.Popen(["ssh", *SSH_OPTIONS, host["ssh"], line], stdin=subprocess.PIPE)
    try:  # the pipe stays open while we run: when it closes, the host ends the command
        return child.wait()
    finally:
        child.stdin.close()


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["_check_here"]:
        return _check_here()
    if len(argv) == 2 and argv[0] == "_run_here":
        return _run_here(argv[1])
    try:  # the commands the core sends to the launcher copy
        if argv == ["identity"]:
            print(json.dumps(identity()))
            return 0
        if len(argv) >= 3 and argv[0] == "run" and argv[2] == "--" and _COMMIT.fullmatch(argv[1]):
            return launch(argv[1], argv[3:])
    except (OSError, ValueError) as error:
        print(f"launcher: {error}", file=sys.stderr)
        return 2
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("sync", "run", "clean", "check"):
        p = sub.add_parser(name)
        p.add_argument("host")
        if name == "sync":
            p.add_argument("--branch", default=None, help="default: the checkout's current branch")
        if name == "run":
            p.add_argument("words", nargs=argparse.REMAINDER, help="-- then the command")
    args = parser.parse_args(argv)
    try:
        hosts = load_hosts()
    except ValueError as exc:
        print(f"remote: {exc}", file=sys.stderr)
        return 2
    if args.host not in hosts:
        print(f"remote: unknown host {args.host!r}; known: {', '.join(sorted(hosts))}", file=sys.stderr)
        return 2
    host = hosts[args.host]
    if args.command == "sync":
        return sync(host, args.branch or current_branch())
    if args.command == "check":
        return check(host)
    if args.command == "clean":
        return clean(host)
    words = args.words[1:] if args.words[:1] == ["--"] else args.words
    if not words:
        print("remote: run needs a command after --", file=sys.stderr)
        return 2
    return _run_remote(host, words, "run")


if __name__ == "__main__":
    sys.exit(main())
