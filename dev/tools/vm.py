#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Work with Cairn's checkout on the test VMs: sync it, run a command, run the graph.

The hosts are this machine's, so they live in ``~/.cairn/vms.json`` (or the file
``CAIRN_VMS`` names), one entry per host::

    {"linux": {"ssh": "linux-dev", "os": "posix",
               "checkout": "/home/cairn/Code/cairn", "transfer": "/home/cairn/Transfer",
               "python": "/home/cairn/miniconda3/envs/cairn/bin/python3.13", "workers": 2},
     "windows": {"ssh": "cairn-windows", "os": "windows",
                 "checkout": "C:\\\\Users\\\\cairn\\\\Code\\\\cairn",
                 "transfer": "C:\\\\Users\\\\cairn\\\\Transfer",
                 "python": "C:\\\\ProgramData\\\\miniconda3\\\\envs\\\\cairn\\\\python.exe",
                 "path_prefix": "C:\\\\Program Files\\\\Git\\\\usr\\\\bin", "workers": 2}}

The optional key ``"launcher": true`` marks the host ``vm_launcher.py`` sends ``test_graph.py run --launcher`` commands
to; without it that tool uses the only host and refuses when there are several.

Usage::

    python dev/tools/vm.py sync linux
    python dev/tools/vm.py run windows -- {python} -m pytest -q tests/security/test_git_read.py
    python dev/tools/vm.py check windows
    python dev/tools/vm.py graph linux                          # preview: files and time
    python dev/tools/vm.py graph linux --maintainer-approved N  # run the N files the preview selected

Promises:
- ``sync`` bundles the branch (default: the checkout's current one) with its tags, copies it to the host's transfer
  folder, refuses when the SHA-256 differs on the two ends or the VM checkout has
  changes, fast-forwards the checkout, keeps only that newest Cairn bundle in the
  transfer folder (other projects' files stay), and binds the checkout to the
  configured Python when it is not bound.
- ``run`` runs one command in the VM checkout; ``{python}`` stands for the
  configured interpreter; on Windows the configured folder goes first on
  ``PATH`` for that command only. Each command gets its own default scratch
  folder. Direct configured Python pytest and graph launches require an
  explicit owned pytest base. Cleanup touches only that invocation's folder.
- ``graph`` previews the VM's graph and prints the selected files; it runs them
  only with ``--maintainer-approved N``, where N is the number of files the
  Maintainer approved, refuses when N differs from the selection, and passes N
  on to the graph runner, which checks it again.
- ``check`` reports the checkout commit, visible test process count and last
  graph-run summary without changing the VM. It never displays process arguments.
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
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
import runpy
_ROOT_HELPER = Path(__file__).resolve().parent / "repo_root.py"
if not _ROOT_HELPER.is_file():  # a template copy: the shared helper in templates/skills/_lib
    _ROOT_HELPER = next(p for p in Path(__file__).resolve().parents if p.name == "templates").parent / "templates" / "skills" / "_lib" / "repo_root.py"
_REPO_ROOT = Path(runpy.run_path(str(_ROOT_HELPER))["repo_root"]())

SSH_OPTIONS = ("-o", "ConnectTimeout=30", "-o", "ServerAliveInterval=60")
KEYS = ("ssh", "os", "checkout", "transfer", "python")


def load_hosts(path: Path | None = None) -> dict:
    """Read and check the host file; raise ValueError with a plain reason."""
    path = path or Path(os.environ.get("CAIRN_VMS") or Path.home() / ".cairn" / "vms.json")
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
    for attempt in (1, 2):  # one retry: the VMs sometimes time out during the banner exchange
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
    name = subprocess.run(["git", "-C", str(_REPO_ROOT), "branch", "--show-current"],
                          capture_output=True, text=True, check=True).stdout.strip()
    if not name:
        raise SystemExit("vm: the checkout is on a detached HEAD; pass --branch")
    return name


def sync(host: dict, branch: str) -> int:
    root = _REPO_ROOT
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
        print("sync: the VM checkout has changes; nothing merged:\n" + dirty.stdout, file=sys.stderr)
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
        print("clean: the VM checkout differs from Git (left in place):\n" + status.stdout.rstrip())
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
    print(f"Visible VM test processes: {visible}")
    print(f"Last graph run: {summary}")
    return 0


def check(host: dict) -> int:
    """Report selected status fields with no cleanup, sync, or test launch."""
    return _ssh(host, remote_command(host, ["{python}", "-B", "dev/tools/vm.py", "_check_here"])).returncode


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
        print(f"vm: left temporary folder at {pending} ({type(error).__name__})", file=sys.stderr)
    finally:
        if quarantine is not None:
            try:
                quarantine.rmdir()
            except OSError:
                pass


def _raise_walk_error(error):
    raise error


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
            raise ValueError("invalid VM run request")
        route, words = request
        if route not in ("run", "graph", "launch") or not isinstance(words, list) or not words:
            raise ValueError("invalid VM run request")
        if not all(isinstance(word, str) and "\0" not in word for word in words):
            raise ValueError("invalid VM command arguments")
        parent = Path(tempfile.gettempdir()).resolve(strict=True)
        if parent.is_relative_to(Path.cwd().resolve()):
            raise ValueError("the VM temporary directory must be outside the checkout")
        parent_identity = _directory_identity(parent)
        root = Path(tempfile.mkdtemp(prefix="cairn-vm-", dir=parent))
        identity = _directory_identity(root)
    except (OSError, ValueError) as error:
        print(f"vm: cannot prepare a temporary folder: {error}", file=sys.stderr)
        return 2
    try:
        env = dict(os.environ, TMPDIR=str(root), TEMP=str(root), TMP=str(root))
        for key in ("CAIRN_VM_PYTEST_BASETEMP", "CAIRN_GRAPH_LAUNCH_REQUEST",
                    "CAIRN_APPROVED_TEST_FILES", "CAIRN_FULL_SUITE", "CAIRN_RELEASE_GATE_ACTIVE"):
            env.pop(key, None)
        direct = _configured_pytest(words) if route == "run" else None
        if route == "launch":
            try:
                from . import vm_launcher
            except ImportError:  # run as a script: this file's folder is the first path entry
                import vm_launcher
            return vm_launcher.launch_here(words, root, env=env)
        if direct is not None:
            base = str(root / "pytest")
            env["CAIRN_VM_PYTEST_BASETEMP"] = base
            plugin = "dev.tools.vm_launcher"
            words = [*words[:direct], "-c", f"from {plugin} import managed_pytest_main; managed_pytest_main()",
                     "-p", plugin, "--basetemp", base, *words[direct + 2:]]
        elif route == "run":
            print("vm: private default scratch only. For enforced pytest isolation use graph "
                  "or run the configured Python directly with -m pytest.", file=sys.stderr, flush=True)
        return subprocess.run(words, env=env, check=False).returncode
    except OSError as error:
        print(f"vm: could not start command: {error}", file=sys.stderr)
        return 2
    finally:
        _remove_run_folder(root, identity, parent_identity)


def _run_remote(host: dict, words: list[str], route: str) -> int:
    command = [host["python"] if word == "{python}" else word for word in words]
    payload = base64.urlsafe_b64encode(json.dumps([route, command]).encode("ascii")).decode("ascii")
    return _ssh(host, remote_command(host, ["{python}", "dev/tools/vm.py", "_run_here", payload])).returncode


def selected_files(preview_text: str) -> list[str]:
    """The test files a graph preview lists for launch."""
    return sorted(set(re.findall(r"(?m)^    (tests/\S+)", preview_text)))


def graph(host: dict, approved: int | None, retry: bool) -> int:
    runner = ["{python}", "dev/tools/test_graph.py", "run"]
    preview = _ssh(host, remote_command(host, runner + ["--preview"]), capture=True)
    text = preview.stdout + preview.stderr
    files = selected_files(text)
    for line in text.splitlines():
        if not line.startswith("    tests/"):
            print(line)
    print(f"selected {len(files)} file(s)")
    if not files or approved is None:
        return preview.returncode
    if approved != len(files):
        print(f"graph: --maintainer-approved {approved} does not match the {len(files)} selected file(s); "
              "nothing run", file=sys.stderr)
        return 2
    words = runner + ["--maintainer-approved", str(approved), "-n", str(host.get("workers", 2))]
    words += (["--retry"] if retry else []) + ["--files", *files]
    return _run_remote(host, words, "graph")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["_check_here"]:
        return _check_here()
    if len(argv) == 2 and argv[0] == "_run_here":
        return _run_here(argv[1])
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("sync", "run", "graph", "clean", "check"):
        p = sub.add_parser(name)
        p.add_argument("host")
        if name == "sync":
            p.add_argument("--branch", default=None, help="default: the checkout's current branch")
        if name == "run":
            p.add_argument("words", nargs=argparse.REMAINDER, help="-- then the command")
        if name == "graph":
            p.add_argument("--maintainer-approved", type=int, default=None, metavar="N",
                           help="the number of files in the Maintainer's approval of this host's selection")
            p.add_argument("--retry", action="store_true")
    args = parser.parse_args(argv)
    try:
        hosts = load_hosts()
    except ValueError as exc:
        print(f"vm: {exc}", file=sys.stderr)
        return 2
    if args.host not in hosts:
        print(f"vm: unknown host {args.host!r}; known: {', '.join(sorted(hosts))}", file=sys.stderr)
        return 2
    host = hosts[args.host]
    if args.command == "sync":
        return sync(host, args.branch or current_branch())
    if args.command == "graph":
        return graph(host, args.maintainer_approved, args.retry)
    if args.command == "check":
        return check(host)
    if args.command == "clean":
        return clean(host)
    words = args.words[1:] if args.words[:1] == ["--"] else args.words
    if not words:
        print("vm: run needs a command after --", file=sys.stderr)
        return 2
    return _run_remote(host, words, "run")


if __name__ == "__main__":
    sys.exit(main())
