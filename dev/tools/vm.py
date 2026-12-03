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

Usage::

    python dev/tools/vm.py sync linux
    python dev/tools/vm.py run windows -- {python} -m pytest -q tests/security/test_git_read.py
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
  ``PATH`` for that command only.
- ``graph`` previews the VM's graph and prints the selected files; it runs them
  only with ``--maintainer-approved N``, where N is the number of files the
  Maintainer approved, refuses when N differs from the selection, and passes N
  on to the graph runner, which checks it again.
- After ``run`` and ``graph``, and on ``clean``, it deletes pytest's temporary
  folder for the VM user and reports, without deleting, any file in the checkout
  that differs from Git.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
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


# Git marks object files read-only, and Windows will not delete a read-only file; a
# failed delete on Linux can also leave a folder unreadable. Before deleting, give the
# owner read, write and search on folders and write on files, never following a link.
_CLEAN = ("import getpass, os, shutil, stat, tempfile; from pathlib import Path; "
          "p = Path(tempfile.gettempdir()) / ('pytest-of-' + getpass.getuser()); "
          "fix = lambda q: None if os.path.islink(q) or not os.path.lexists(q) else "
          "os.chmod(q, stat.S_IRWXU if os.path.isdir(q) else os.lstat(q).st_mode | stat.S_IWRITE); "
          "retry = lambda f, q, e: (fix(q), None if Path(q) == p else fix(Path(q).parent), "
          "None if f is os.open else f(q)); "
          "p.exists() and (fix(p), [[fix(os.path.join(r, n)) for n in ds + fs] for r, ds, fs in os.walk(p)]); "
          "shutil.rmtree(p, onexc=retry) if p.exists() else None; "
          "print('removed' if not p.exists() else 'left', p)")


def clean(host: dict) -> int:
    """Delete pytest's temporary folder on the host; report a changed checkout."""
    removed = _ssh(host, remote_command(host, ["{python}", "-c", _CLEAN]), capture=True)
    print(f"clean: {removed.stdout.strip() or removed.stderr.strip()}")
    status = _ssh(host, remote_command(host, ["git", "status", "--porcelain"]), capture=True)
    if status.stdout.strip():
        print("clean: the VM checkout differs from Git (left in place):\n" + status.stdout.rstrip())
        return 1
    return removed.returncode


def selected_files(preview_text: str) -> list[str]:
    """The test files a graph preview lists for launch."""
    return sorted(set(re.findall(r"(?m)^    (tests/\S+)", preview_text)))


def graph(host: dict, approved: int | None, retry: bool) -> int:
    runner = ["{python}", "dev/tools/test_graph_run.py", "run"]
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
    done = _ssh(host, remote_command(host, words)).returncode
    clean(host)
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("sync", "run", "graph", "clean"):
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
    if args.command == "clean":
        return clean(host)
    words = args.words[1:] if args.words[:1] == ["--"] else args.words
    if not words:
        print("vm: run needs a command after --", file=sys.stderr)
        return 2
    done = _ssh(host, remote_command(host, words)).returncode
    clean(host)
    return done


if __name__ == "__main__":
    sys.exit(main())
