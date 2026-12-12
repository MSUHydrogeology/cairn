#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Work with the project checkout on remote hosts: sync it, run a command, and be the launcher that runs the graph there.

The host file has one entry per host (here ``linux`` and ``windows``). Graph
launchers use ``~/.cairn/remotes.json``. When running the tool directly,
``CAIRN_REMOTES`` can name a different file::

    {"linux": {"ssh": "linux-dev", "os": "posix",
               "checkout": "/home/user/Code/project", "transfer": "/home/user/Transfer",
               "python": "/home/user/miniconda3/envs/project/bin/python3.13",
               "env": {"LANG": "en_US.UTF-8"}},
     "windows": {"ssh": "windows-dev", "os": "windows",
                 "checkout": "C:\\\\Users\\\\user\\\\Code\\\\project",
                 "transfer": "C:\\\\Users\\\\user\\\\Transfer",
                 "python": "C:\\\\ProgramData\\\\miniconda3\\\\envs\\\\project\\\\python.exe",
                 "path_prefix": "C:\\\\Program Files\\\\Git\\\\usr\\\\bin"}}

For a copy named ``cairn-remote-<host>``, the suffix selects that exact host. For ``cairn-remote``, the optional key
``"launcher": true`` marks the host; without it the only host is used, and several hosts are refused.
Projects sharing the file use distinct host names such as ``project-linux`` and only host-specific launcher copies,
with no ``launcher`` mark. One invalid entry prevents the tool from using the file.
On Windows, a WSL host uses ``wsl`` (the distribution name) instead of ``ssh``, ``os: posix``, and
``transfer_windows`` (the Windows path to the same folder as the Linux ``transfer`` path).

For example, ``test_graph.py run --launcher cairn-remote-linux ...`` uses a copy named ``cairn-remote-linux``.
``CAIRN_LAUNCHER_CAIRN_REMOTE_LINUX`` names that copy outside the checkout (``[tool.test_graph] launchers`` lists the
name); the graph hashes that copy before its first run and after each run. The copy needs nothing beside it.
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
  configured Python when the installer is present and it is not bound. Otherwise
  it reports that the user must arrange the binding.
- ``run`` runs one command in the host's checkout; ``{python}`` stands for the
  configured interpreter. The host's ``env`` sets variables and ``path_prefix``
  adds folders first on ``PATH``. Each command gets its own default scratch
  folder. Cleanup touches only that invocation's folder.
  Importing this file only defines names.
- ``identity`` answers the launcher name, its selected SSH host or WSL distribution and the SHA-256 of this file; it refuses an unknown
  host or a conflicting launcher mark, so the core can refuse a wrapper whose target changes.
- ``run COMMIT -- ARGUMENT ...`` (a hex commit, not a host name) sends COMMIT to the host in a bundle and runs the graph's
  ``run`` arguments there with the host's settings. The private worktree must stay at COMMIT without changes before
  and after the run, as checked by Git calls that ignore inherited ``GIT_`` variables. Otherwise the remote half
  exits 3 and the run gives no pass. A closed standard input, or the time limit, ends the
  command's whole process group. No argument reaches a shell: the request travels as a base64 payload.
- ``check`` reports the checkout commit, visible test process count, last graph-run summary, and whether Git can
  resolve an author and a committer identity. It displays neither identities nor process arguments and changes
  nothing on the host.
- ``clean`` reports checkout changes and leaves temporary folders alone.
"""
from __future__ import annotations

import argparse
import base64
from contextlib import ExitStack, contextmanager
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

SSH_OPTIONS = ("-o", "ConnectTimeout=30", "-o", "ServerAliveInterval=60")
KEYS = ("os", "checkout", "transfer", "python")
NAME = "cairn-remote"
_COMMIT = re.compile(r"[a-f0-9]{40,64}\Z")  # a commit or a SHA-256 in hex
_SECONDS = 24 * 3600  # the whole graph on a host: no real run takes a day
_SETTING_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_UNSAFE_SETTING_VALUE = re.compile(r'["%\x00-\x1f\x7f-\x9f\ud800-\udfff]')
_HOST_UNREACHABLE = ("could not reach the host (exit 255). Check that ssh <alias> works, "
                     "or for a WSL host that the distribution starts.")


def _repo_root() -> Path:
    """The checkout this tool is in; read only when a command needs it, so a copy kept elsewhere imports cleanly."""
    import runpy  # noqa: PLC0415 (only the sync commands need the checkout)
    helper = Path(__file__).resolve().parent / "tool_startup.py"
    if not helper.is_file():  # a template copy: the shared helper in templates/skills/_lib
        helper = next(p for p in Path(__file__).resolve().parents if p.name == "templates").parent / "templates" / "skills" / "_lib" / "tool_startup.py"
    return Path(runpy.run_path(str(helper))["repo_root"]())


def _check_settings(name: str, host: dict) -> None:
    """Validate command settings without printing their values."""
    where = f"host {name!r}"
    env = host.get("env", {})
    if not isinstance(env, dict):
        raise ValueError(f"{where}: env must map variable names to text. Use a JSON object.")
    for key, value in env.items():
        entry = f"{where} env {key!r}"
        if not _SETTING_NAME.fullmatch(key):
            raise ValueError(f"{entry}: use letters, digits and underscores, starting with a letter or underscore.")
        upper = key.upper()
        if upper == "PATH":
            raise ValueError(f"{entry}: PATH is reserved. Use path_prefix to add folders to PATH.")
        if upper in ("TMPDIR", "TEMP", "TMP"):
            raise ValueError(f"{entry}: Cairn sets this name for private scratch. Remove it from env.")
        if upper.startswith(("PYTEST_", "PYTHON", "CAIRN_")):
            raise ValueError(f"{entry}: the graph manages this name. Remove it from env.")
        if not isinstance(value, str) or not value or _UNSAFE_SETTING_VALUE.search(value):
            raise ValueError(f"{entry}: use nonempty UTF-8 text without double quotes, percent signs or control characters.")

    prefix = host.get("path_prefix")
    if prefix is None or isinstance(prefix, str):
        return
    if not isinstance(prefix, list):
        raise ValueError(f"{where}: path_prefix has an unsupported type. Use text, a list of folder strings or null.")
    separator = ";" if host["os"] == "windows" else ":"
    for position, folder in enumerate(prefix, 1):
        entry = f"{where} path_prefix entry {position}"
        if not isinstance(folder, str) or not folder or _UNSAFE_SETTING_VALUE.search(folder):
            raise ValueError(f"{entry}: use nonempty UTF-8 text without double quotes, percent signs or control characters.")
        if separator in folder:
            raise ValueError(f"{entry}: {separator!r} separates PATH folders on this host. Use one folder per entry.")


def load_hosts(path: Path | None = None) -> dict:
    """Read and check the host file.

    Promises:
    - Validate every host before returning its configuration. Raise ValueError for invalid host settings.
    """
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
        if ("ssh" in host) == ("wsl" in host):
            raise ValueError(f"host {name!r}: specify exactly one of ssh or wsl")
        transport = "wsl" if "wsl" in host else "ssh"
        if not isinstance(host[transport], str) or not host[transport]:
            raise ValueError(f"host {name!r}: {transport} must be a nonempty string")
        if transport == "wsl":
            if not isinstance(host.get("transfer_windows"), str) or not host["transfer_windows"]:
                raise ValueError(f"host {name!r}: wsl requires transfer_windows")
            if host["os"] != "posix":
                raise ValueError(f"host {name!r}: wsl requires posix os")
        elif "transfer_windows" in host:
            raise ValueError(f"host {name!r}: transfer_windows is only for wsl")
        if host["os"] not in ("posix", "windows"):
            raise ValueError(f"host {name!r}: os must be posix or windows")
        _check_settings(name, host)
    return hosts


def _quote(host: dict, word: str) -> str:
    if host["os"] == "posix":
        return shlex.quote(word)
    return f'"{word}"' if re.search(r'[\s&|<>^()]', word) else word


def remote_command(host: dict, words: list[str]) -> str:
    """Build the shell command from a validated host and its command words.

    Promises:
    - Change to the checkout, apply the host's environment and PATH prefix, then run the command.
    - Replace each ``{python}`` word with the configured interpreter and quote for the host's shell.
    """
    windows = host["os"] == "windows"
    checkout = host["checkout"]
    steps = [f'cd /d "{checkout}"' if windows else f"cd {shlex.quote(checkout)}"]
    for name, value in host.get("env", {}).items():
        steps.append(f'set "{name}={value}"' if windows else f"export {name}={shlex.quote(value)}")
    prefix = host.get("path_prefix")
    if isinstance(prefix, list):
        prefix = (";" if windows else ":").join(prefix)
    if prefix:
        steps.append(f'set "PATH={prefix};%PATH%"' if windows else f'export PATH={shlex.quote(prefix)}:"$PATH"')
    words = [host["python"] if word == "{python}" else word for word in words]
    steps.append(" ".join(_quote(host, word) for word in words))
    return " && ".join(steps)


def _ssh(host: dict, command: str, *, capture: bool = False) -> subprocess.CompletedProcess:
    if "wsl" in host:
        return subprocess.run(["wsl.exe", "-d", host["wsl"], "--exec", "sh", "-c", command],
                              capture_output=capture, text=True, check=False)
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


def _copy_bundle(host: dict, bundle: Path) -> bool:
    if "wsl" in host:
        try:
            shutil.copyfile(bundle, Path(host["transfer_windows"]) / bundle.name)
            return True
        except OSError as error:
            print(f"remote: could not copy bundle: {error}", file=sys.stderr)
            return False
    return subprocess.run(["scp", "-q", *SSH_OPTIONS, str(bundle), _scp_target(host, bundle.name)]).returncode == 0


def current_branch() -> str:
    """The branch this checkout is on; refuses a detached HEAD."""
    name = subprocess.run(["git", "-C", str(_repo_root()), "branch", "--show-current"],
                          capture_output=True, text=True, check=True).stdout.strip()
    if not name:
        raise SystemExit("remote: the checkout is on a detached HEAD; pass --branch")
    return name


def sync(host: dict, branch: str) -> int:
    """Sync a branch to a host.

    Promises:
    - Refuse branch names outside letters, digits, dot, underscore, slash and hyphen before copying.
    - Distinguish a transport failure, an unavailable SHA-256, and a digest mismatch.
    - After fast-forwarding, run the host's environment init with its configured
      Python and pass through the output. Exit successfully if the record is
      written or kept, or if the checkout is not the worktree root.
    """
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", branch):
        print("sync: branch must use only letters, digits, dot, underscore, slash or hyphen", file=sys.stderr)
        return 2
    root = _repo_root()
    short = subprocess.run(["git", "-C", str(root), "rev-parse", "--short=8", branch],
                           capture_output=True, text=True, check=True).stdout.strip()
    name = f"cairn-{short}.bundle"
    with tempfile.TemporaryDirectory() as folder:
        bundle = Path(folder) / name
        subprocess.run(["git", "-C", str(root), "bundle", "create", str(bundle), branch, "--tags"],
                       check=True, capture_output=True)
        digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
        if not _copy_bundle(host, bundle):
            print("sync: copy to the host failed", file=sys.stderr)
            return 1
    remote = _remote_path(host, name)
    there = _ssh(host, remote_command(host, ["sha256sum", remote]), capture=True)
    if there.returncode == 255:
        print(f"sync: {_HOST_UNREACHABLE}", file=sys.stderr)
        return 1
    # sha256sum prefixes the digest with a backslash when it escapes the file name.
    reported = re.match(r"\\?([0-9a-fA-F]{64})(?=\s|$)", there.stdout)
    if there.returncode or reported is None:
        if host["os"] == "windows":
            hint = r"Add the folder holding sha256sum.exe, such as Git's usr\bin, to path_prefix in the host file."
        else:
            hint = "Make sha256sum available on the PATH the host gives this command."
        print(f"sync: could not compute the bundle's SHA-256 on the host (sha256sum exited {there.returncode}). {hint}",
              file=sys.stderr)
        return 1
    if reported[1] != digest:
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
    binding = ["{python}", "dev/tools/session.py", "environment", "init", "--confirm"]
    status = _ssh(host, remote_command(host, binding)).returncode
    return 0 if status in (0, 3) else status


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


# One run line holds at most 64 KiB of file names and 12 KiB of compiler notes (store.py), so a 128 KiB tail
# always holds the last whole line.
_RUN_LOG_WINDOW = 128 * 1024


def _last_graph_run(common: Path) -> str:
    path = common / "test-graph" / "runs.jsonl"
    if any(part.is_symlink() or part.is_junction() for part in (path, path.parent)) or not path.is_file():
        return "unavailable"
    try:
        with path.open("rb") as handle:
            size = handle.seek(0, os.SEEK_END)
            handle.seek(max(size - _RUN_LOG_WINDOW, 0))
            lines = handle.read(_RUN_LOG_WINDOW).splitlines()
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


def _git_identity(variable: str) -> str:
    """Report whether Git resolves the identity without exposing its output."""
    try:
        result = subprocess.run(["git", "var", variable], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
    return "ready" if result.returncode == 0 else "not resolvable (a commit on this host would fail)"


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
    print(f"Git author identity: {_git_identity('GIT_AUTHOR_IDENT')}")
    print(f"Git committer identity: {_git_identity('GIT_COMMITTER_IDENT')}")
    return 0


def check(host: dict) -> int:
    """Report selected status fields with no cleanup, sync, or test launch.

    Promises:
    - Stream host output and return its exit status. On failure, report a
      transport error or tell the user to sync first if the host has never been synced.
    """
    status = _ssh(host, remote_command(host, ["{python}", "-B", "dev/tools/remote.py", "_check_here"])).returncode
    if status == 255:
        print(f"check: {_HOST_UNREACHABLE}", file=sys.stderr)
    elif status:
        print(f"check: the host could not run dev/tools/remote.py (exit {status}). "
              "If this host has not been synced yet, run python dev/tools/remote.py sync <host> first.",
              file=sys.stderr)
    return status


def _directory_identity(path: Path) -> tuple[int, int]:
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or path.is_junction() or path.resolve(strict=True) != path:
        raise ValueError("temporary directory was redirected")
    return info.st_dev, info.st_ino


def _unlink_windows_readonly(anchor, moved, identity, parent_identity, quarantine_identity, candidates):
    """Unlink read-only disk entries through pinned parents, without changing attributes."""
    import ctypes as C
    from ctypes import wintypes as W

    class UnicodeName(C.Structure):
        _fields_ = [("length", W.USHORT), ("capacity", W.USHORT), ("text", C.c_void_p)]

    class ObjectAttributes(C.Structure):
        _fields_ = [("length", W.ULONG), ("parent", W.HANDLE), ("name", C.POINTER(UnicodeName)),
                    ("flags", W.ULONG), ("security", C.c_void_p), ("quality", C.c_void_p)]

    class IoStatus(C.Structure):
        _fields_ = [("status_or_pointer", C.c_void_p), ("information", C.c_size_t)]

    class FileId(C.Structure):
        _fields_ = [("volume", C.c_uint64), ("number", C.c_ubyte * 16)]

    class AttributeTag(C.Structure):
        _fields_ = [("attributes", W.DWORD), ("tag", W.DWORD)]

    try:
        nt = C.WinDLL("ntdll.dll", winmode=0x800)
        kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
        nt.NtCreateFile.argtypes = [C.POINTER(W.HANDLE), W.ULONG, C.POINTER(ObjectAttributes),
                                   C.POINTER(IoStatus), C.c_void_p, W.ULONG, W.ULONG, W.ULONG,
                                   W.ULONG, C.c_void_p, W.ULONG]
        nt.NtCreateFile.restype = C.c_int32
        kernel.CloseHandle.argtypes, kernel.CloseHandle.restype = [W.HANDLE], W.BOOL
        kernel.GetFileType.argtypes, kernel.GetFileType.restype = [W.HANDLE], W.DWORD
        information_args = [W.HANDLE, C.c_int, C.c_void_p, W.DWORD]
        kernel.GetFileInformationByHandleEx.argtypes = information_args
        kernel.GetFileInformationByHandleEx.restype = W.BOOL
        kernel.SetFileInformationByHandle.argtypes = information_args
        kernel.SetFileInformationByHandle.restype = W.BOOL
    except AttributeError as error:
        raise OSError("Windows handle cleanup APIs are unavailable") from error

    @contextmanager
    def opened(name, parent=None, *, directory, expected=None):
        if parent is not None and (not name or name in {".", ".."} or any(c in name for c in "\\/:\0")):
            raise ValueError("temporary entry is not one name")
        # Windows names use UTF-16 code units, which can include isolated surrogates.
        encoded = name.encode("utf-16-le", errors="surrogatepass")
        if len(encoded) > (65532 if parent is None else 510):
            raise ValueError("temporary entry name is too long")
        buffer = C.create_string_buffer(encoded + b"\0\0")
        text = UnicodeName(len(encoded), len(encoded) + 2, C.cast(buffer, C.c_void_p))
        attributes = ObjectAttributes(C.sizeof(ObjectAttributes), parent, C.pointer(text), 0, None, None)
        handle = W.HANDLE()
        status = IoStatus()
        access = 0x80 | 0x100000  # FILE_READ_ATTRIBUTES | SYNCHRONIZE
        access |= 1 if directory else 0x10000 | 0x100  # list, or DELETE | FILE_WRITE_ATTRIBUTES
        options = 0x00200000 | 0x20  # FILE_OPEN_REPARSE_POINT | FILE_SYNCHRONOUS_IO_NONALERT
        options |= 1 if directory else 0x40  # FILE_DIRECTORY_FILE or FILE_NON_DIRECTORY_FILE
        # FILE_SHARE_READ only: the open handles pin the checked names against rename.
        result = nt.NtCreateFile(C.byref(handle), access, C.byref(attributes), C.byref(status),
                                 None, 0, 1, 1, options, None, 0)
        if result != 0:
            raise OSError(f"temporary entry open failed (NTSTATUS 0x{result & 0xffffffff:08x})")
        try:
            tag, file_id = AttributeTag(), FileId()
            if (kernel.GetFileType(handle) != 1  # FILE_TYPE_DISK
                    or not kernel.GetFileInformationByHandleEx(handle, 9, C.byref(tag), C.sizeof(tag))
                    or not kernel.GetFileInformationByHandleEx(handle, 18, C.byref(file_id), C.sizeof(file_id))):
                raise OSError("temporary entry identity could not be verified")
            found = file_id.volume, int.from_bytes(file_id.number, "little")
            if (tag.attributes & (0x400 | 0x40)  # reparse point or device
                    or bool(tag.attributes & 0x10) != directory
                    or not found[1] or found[0] != identity[0] or (expected is not None and found != expected)):
                raise ValueError("temporary entry was redirected or replaced")
            if not directory and not tag.attributes & stat.FILE_ATTRIBUTE_READONLY:
                raise ValueError("temporary entry is no longer read-only")
            yield handle
        finally:
            if not kernel.CloseHandle(handle):
                raise C.WinError(C.get_last_error())

    if not re.fullmatch(r"[A-Za-z]:", anchor.drive):
        raise ValueError("read-only cleanup requires a local drive")
    with ExitStack() as roots:
        parent = roots.enter_context(opened("\\??\\" + str(anchor), directory=True, expected=parent_identity))
        quarantine = roots.enter_context(opened(moved.parent.name, parent, directory=True,
                                                expected=quarantine_identity))
        root = roots.enter_context(opened(moved.name, quarantine, directory=True, expected=identity))
        for parts, expected in candidates:
            with ExitStack() as pinned:
                parent = root
                for part in parts[:-1]:
                    parent = pinned.enter_context(opened(part, parent, directory=True))
                leaf = pinned.enter_context(opened(parts[-1], parent, directory=False, expected=expected))
                flags = W.DWORD(0x01 | 0x10)  # DELETE | IGNORE_READONLY_ATTRIBUTE
                if not kernel.SetFileInformationByHandle(leaf, 21, C.byref(flags), C.sizeof(flags)):
                    raise C.WinError(C.get_last_error())


def _remove_run_folder(root: Path, identity: tuple[int, int], parent_identity: tuple[int, int]) -> None:
    """Claim the original directory for deletion away from the path visible to the command."""
    quarantine = None
    pending = root
    run_parent = root.parent
    try:
        if (_directory_identity(run_parent) != parent_identity
                or _directory_identity(root) != identity):
            raise ValueError("temporary directory was replaced")
        quarantine = Path(tempfile.mkdtemp(prefix="cairn-cleanup-", dir=run_parent))
        quarantine_identity = _directory_identity(quarantine) if os.name == "nt" else None
        moved = quarantine / "run"
        root.rename(moved)
        pending = moved
        if _directory_identity(moved) != identity:
            raise ValueError("temporary directory changed during cleanup")
        # Permission recovery by pathname could reach another job through a
        # replacement or redirect. Leave those paths for inspection.
        readonly = []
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
                elif (os.name == "nt" and stat.S_ISREG(info.st_mode)
                      and info.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY):
                    readonly.append((item.relative_to(moved).parts, (info.st_dev, info.st_ino)))
        if readonly:
            _unlink_windows_readonly(run_parent, moved, identity, parent_identity, quarantine_identity, readonly)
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
# The remote half: one command in a private worktree of one commit
# ---------------------------------------------------------------------------


def _git(folder, *args):
    env = {name: value for name, value in os.environ.items() if not name.upper().startswith("GIT_")}
    return subprocess.run(["git", "-c", f"core.hooksPath={os.devnull}", "-C", str(folder), *args],
                          capture_output=True, text=True, check=False, env=env)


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
                # A blocking buffered read can hold stdin's lock during Python shutdown.
                fd = sys.stdin.fileno()
                while os.read(fd, 4096):
                    pass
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
        for key in ("CAIRN_GRAPH_LAUNCH_REQUEST",
                    "CAIRN_APPROVED_TEST_FILES", "CAIRN_FULL_SUITE", "CAIRN_RELEASE_GATE_ACTIVE"):
            env.pop(key, None)
        if route == "launch":
            return launch_here(words, root, env=env)
        print("remote: private default scratch only.", file=sys.stderr, flush=True)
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


def _launcher_name():
    name = Path(__file__).name
    if name == "remote.py":
        return NAME
    if name == NAME or (len(name) <= 40 and re.fullmatch(r"cairn-remote-[A-Za-z0-9-]+", name)):
        return name
    raise ValueError("launcher file must be named cairn-remote or cairn-remote-<host>")


def _launcher_host(hosts):
    name = _launcher_name()
    marked = [key for key, host in hosts.items() if host.get("launcher") is True]
    if name != NAME:
        key = name[len(NAME) + 1:]
        if key not in hosts:
            raise ValueError(f"launcher host {key!r} is not in the host file")
        if any(mark != key for mark in marked):
            raise ValueError(f"launcher host {key!r} contradicts the marked host")
        return hosts[key]
    chosen = [hosts[key] for key in marked] or (list(hosts.values()) if len(hosts) == 1 else [])
    if len(chosen) != 1:
        raise ValueError('name one host with "launcher": true in the host file')
    return chosen[0]


def identity():
    """Return the answer to ``identity``: name, host and the SHA-256 of this file."""
    host = _launcher_host(load_hosts())
    return {"name": _launcher_name(), "host": host.get("ssh", host.get("wsl")), "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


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
        if not _copy_bundle(host, bundle):
            print("launch: copy to the host failed", file=sys.stderr)
            return 1
    remote = _remote_path(host, bundle.name)
    command = ["{python}", "dev/tools/test_graph.py", "run", *arguments]
    words = [remote, commit, digest, "--", *[host["python"] if word == "{python}" else word for word in command]]
    payload = base64.urlsafe_b64encode(json.dumps(["launch", words]).encode("ascii")).decode("ascii")
    line = remote_command(host, ["{python}", "dev/tools/remote.py", "_run_here", payload])
    transport = (["wsl.exe", "-d", host["wsl"], "--exec", "sh", "-c", line] if "wsl" in host
                 else ["ssh", *SSH_OPTIONS, host["ssh"], line])
    child = subprocess.Popen(transport, stdin=subprocess.PIPE)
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
