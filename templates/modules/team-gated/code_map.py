#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded, read-only filesystem map for the optional architecture module.

The collector never imports or executes inspected files. Language readers load
only from the tool's own installation, not from the inspected root. It uses descriptor-
relative no-follow traversal on POSIX and a handle-relative backend for local
NTFS roots on 64-bit Windows; unsupported systems receive an explicit
incomplete result. Git revisions and HTML rendering are intentionally outside
this filesystem-only first stage.
"""
from __future__ import annotations

import sys

if not sys.flags.isolated:
    sys.stderr.write("code_map: run with the trusted Python runtime in -I mode\n")
    raise SystemExit(2)

import argparse
import ast
import base64
import collections
import contextlib
import functools
import hashlib
import io
import itertools
import json
import math
import os
import re
import runpy
import signal
import stat
import struct
import subprocess
import time
import tokenize
from pathlib import Path, PurePosixPath
from typing import Any


MAX_ENTRIES = 10_000
MAX_TOTAL_READ = 128 * 1024 * 1024
MAX_SOURCE = 1024 * 1024
MAX_AST_NODES = 2_000_000
MAX_SYMBOLS = 20_000
MAX_COMPARISONS = 1_000_000
PER_FILE_SECONDS = 5.0
PARSER_SECONDS = 30.0
COMMAND_SECONDS = 60.0
CACHE_EXTRA_SECONDS = 30.0
_EXCLUDED_DIRECTORIES = (".git", "__pycache__", ".pytest_cache")
_CACHE_NAME = "facts.json"
_CACHE_FORMAT = 1
_CACHE_MAX_BYTES = 32 * 1024 * 1024
_CACHE_MAX_ENTRIES = 20_000
# Raise these when the respective producer can change its facts for identical inputs.
_PYTHON_FACTS_VERSION = 1
_READER_FACTS_VERSION = 1
_READER_CONFIG = {"plugins": {name: {} for name in (
    "matlab", "javascript", "julia", "rust", "r", "c", "cpp", "fortran", "java")},
    "testsPrefix": "tests/", "rootFiles": [], "packagePrefix": "",
    "packageName": "", "kinds": {}, "pythonpath": []}
_READER_SETTINGS = {"config": _READER_CONFIG, "declarations": True}
_WORKER_SCAN = "--_scan-worker"
_WORKER_PARSE = "--_parse-worker"
_WORKER_READERS = "--_readers-worker"


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("ascii")


def _write_result(result: dict[str, Any], exit_code: int = 0) -> int:
    sys.stdout.buffer.write(_json_bytes(result))
    sys.stdout.buffer.flush()
    return exit_code


def _diagnostic(code: str, path: str, message: str, remedy: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message, "remedy": remedy}


def _empty_result(root: str, mode: str, *, cache_requested: bool = False) -> dict[str, Any]:
    return {
        "schema": "cairn-code-map-v1",
        "status": "incomplete",
        "mode": mode,
        "root": root,
        "revision": None,
        "revision_note": "not read: filesystem mode performs no Git inspection",
        "budgets": {
            "entries_limit": MAX_ENTRIES,
            "entries_seen": 0,
            "bytes_limit": MAX_TOTAL_READ,
            "bytes_read": 0,
            "source_limit": MAX_SOURCE,
            "ast_nodes_limit": MAX_AST_NODES,
            "ast_nodes": 0,
            "symbols_limit": MAX_SYMBOLS,
            "symbols": 0,
            "comparisons_limit": MAX_COMPARISONS,
            "comparisons": 0,
            "parser_seconds_limit": PARSER_SECONDS,
            "parser_seconds": 0.0,
            "command_seconds_limit": COMMAND_SECONDS + (CACHE_EXTRA_SECONDS if cache_requested else 0),
            "command_seconds": 0.0,
        },
        "components": [],
        "files": [],
        "scope": {"excluded_directory_names": list(_EXCLUDED_DIRECTORIES),
                  "separate_trees": "skipped"},
        "omissions": [],
        "neighbors": [],
        "sampling": None,
        "diagnostics": [],
    }


def _kernel():
    """The session kernel (``_session/``): beside this tool, or the shared copy beside ``tool_startup.py``."""
    here = os.path.dirname(os.path.abspath(__file__))
    helper = os.path.join(here, "tool_startup.py")
    if not os.path.isfile(helper):  # a team-gated source copy: the shared helper in templates/skills/_lib
        helper = os.path.join(next(p for p in PurePosixPath(here).parents if p.name == "templates"),
                              "skills", "_lib", "tool_startup.py")
    folder = here if os.path.exists(os.path.join(here, "_session")) else os.path.dirname(helper)
    return runpy.run_path(helper)["load_package"](folder, "_session", "_cairn_code_map_session")


def _default_cache_directory(root: Path) -> Path | None:
    """Locate the shared Code Map cache for a Git checkout."""
    try:
        if not any((folder / ".git").exists() for folder in (root, *root.parents)):
            return None
        kernel = _kernel()
        tools = kernel.tool_folder()
        path = tools / "git_read.py"
        loader = runpy.run_path(str(tools / "tool_startup.py"))["load_source"]
        git = loader("_cairn_code_map_git_read", str(path), kernel.read_regular_bytes(path, MAX_SOURCE))
        result = git.run_git(root, ("rev-parse", "--path-format=absolute", "--git-common-dir"),
                             timeout=3.0, output_limit=16_384)
        lines = result.stdout.decode("utf-8").splitlines() if result.ok else []
        if len(lines) == 1:
            common = Path(lines[0])
            if common.is_absolute() and (common / "HEAD").is_file() and (common / "objects").is_dir():
                return common / "code-map"
    except (OSError, RuntimeError, ValueError, AttributeError, ImportError, KeyError):
        pass
    return None


def _cache_directory(value: str | Path, source: os.stat_result
                     ) -> tuple[Path, os.stat_result] | None:
    """Locate an ordinary cache directory outside the source walk."""
    try:
        kernel = _kernel()
        path = Path(value).absolute()
        if kernel.path_has_link(path):
            return None
        path = Path(os.path.abspath(path))
        chain = (*reversed(path.parents), path)
        for index, current in enumerate(chain):
            info = current.lstat()
            if not stat.S_ISDIR(info.st_mode) or kernel.linked(info):
                return None
            if os.path.samestat(info, source):
                name = chain[index + 1].name if index + 1 < len(chain) else ""
                if name not in _EXCLUDED_DIRECTORIES:
                    return None
                # Match the name seen by the scan, including on case-insensitive volumes.
                with os.scandir(current) as entries:
                    if not any(entry.name == name for entry in itertools.islice(entries, MAX_ENTRIES)):
                        return None
        return path, info
    except (OSError, RuntimeError, ValueError, AttributeError):
        return None


@contextlib.contextmanager
def _open_cache_directory(directory: tuple[Path, os.stat_result],
                          filesystem: _PosixFilesystem | _WindowsFilesystem):
    """Hold the admitted cache folder open during the cache operation."""
    path, admitted = directory
    with contextlib.ExitStack() as opened:
        if isinstance(filesystem, _WindowsFilesystem):
            # These handles disallow deletion and rename while path-based I/O runs.
            handles, _ = filesystem.api.admit_root(str(path))
            for handle in handles:
                opened.callback(filesystem.api.close, handle)
            current = path.stat()
            fd = None
        else:
            fd = opened.enter_context(_kernel().open_directory(path))
            current = os.fstat(fd)
        if not os.path.samestat(admitted, current):
            raise OSError("cache directory changed")
        yield fd


def _cache_file(directory: Path, dir_fd: int | None) -> str | Path:
    """Return a cache name, refusing existing links and special files."""
    path = directory / _CACHE_NAME
    _kernel().assert_not_linked(path, Path(path.anchor))
    name = path if dir_fd is None else _CACHE_NAME
    try:
        info = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return name
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise OSError("cache file is not an ordinary file with one name")
    return name


def _cache_aliases_plan(directory: Path, planned: str | None) -> bool:
    """Keep the fixed cache file separate from the caller's plan input."""
    if planned is None:
        return False
    plan = Path(planned)
    try:
        return plan.samefile(directory / _CACHE_NAME)
    except FileNotFoundError:
        # The cache might not exist yet, including on a case-insensitive volume.
        try:
            return plan.name.casefold() == _CACHE_NAME and plan.parent.samefile(directory)
        except (FileNotFoundError, NotADirectoryError):
            return False
        except (OSError, ValueError):
            return True
    except NotADirectoryError:
        return False
    except (OSError, ValueError):
        return True


def _recheck_cache_directory(directory: tuple[Path, os.stat_result], source: os.stat_result) -> None:
    """Refuse to use an open cache directory if its path or admission changed."""
    path, admitted = directory
    checked = _cache_directory(path, source)
    if checked is None or not os.path.samestat(checked[1], admitted):
        raise OSError("cache directory changed")


def _file_fact_key(kind: str, digest: str, producer: Any, settings: Any = None,
                   path: str | None = None) -> str:
    """Key a fact by source contents, its producer and the analysis inputs."""
    identity = [_CACHE_FORMAT, kind, digest, producer, sys.implementation.name,
                sys.version, settings, path]
    return f"{kind}:{hashlib.sha256(_json_bytes(identity)).hexdigest()}"


def _valid_reader_row(row: Any) -> bool:
    """Check a successful reader response before it can supply outline facts."""
    return (isinstance(row, dict) and row.keys() == {"path", "kinds", "public", "declarations"}
            and isinstance(row["path"], str)
            and isinstance(row["kinds"], dict) and len(row["kinds"]) <= MAX_SYMBOLS
            and all(isinstance(k, str) and isinstance(v, str) for k, v in row["kinds"].items())
            and isinstance(row["public"], list) and len(row["public"]) <= len(row["kinds"])
            and all(isinstance(name, str) and name in row["kinds"] for name in row["public"])
            and isinstance(row["declarations"], dict)
            and all(isinstance(k, str) and isinstance(v, list)
                    and all(isinstance(line, str) for line in v)
                    for k, v in row["declarations"].items()))


def _valid_python_symbol(symbol: Any, nodes: int, outline: bool) -> bool:
    """Check the fields the parser returns for one definition."""
    fields = {"name", "qualified_name", "kind", "public", "line", "summary", "shape", "names"}
    if outline:
        fields.update(("first_line", "promise"))
    if not isinstance(symbol, dict) or symbol.keys() != fields:
        return False
    strings = ("name", "qualified_name", "summary", "first_line", "promise") if outline else (
        "name", "qualified_name", "summary")
    return (all(isinstance(symbol[field], str) for field in strings)
            and symbol["kind"] in ("class", "function") and type(symbol["public"]) is bool
            and type(symbol["line"]) is int and symbol["line"] > 0
            and len(symbol["summary"]) <= 240
            and isinstance(symbol["shape"], dict) and bool(symbol["shape"])
            and all(isinstance(k, str) and type(v) is int and 0 < v <= nodes
                    for k, v in symbol["shape"].items())
            and sum(symbol["shape"].values()) <= nodes
            and isinstance(symbol["names"], list) and all(isinstance(name, str) for name in symbol["names"]))


def _valid_file_fact(kind: str, row: Any) -> bool:
    """Check that a saved success has the shape and bounds of a worker result."""
    if kind == "reader":
        return _valid_reader_row(row)
    if (kind not in ("python", "python-outline") or not isinstance(row, dict)
            or row.keys() != {"ok", "nodes", "links", "definitions", "symbols"} or row["ok"] is not True):
        return False
    nodes = row["nodes"]
    outline = kind == "python-outline"
    return (type(nodes) is int and 0 < nodes <= MAX_AST_NODES
            and type(row["definitions"]) is int and 0 <= row["definitions"] <= min(MAX_SYMBOLS, nodes)
            and isinstance(row["symbols"], list) and len(row["symbols"]) == row["definitions"]
            and all(_valid_python_symbol(symbol, nodes, outline) for symbol in row["symbols"])
            and isinstance(row["links"], list) and (outline or not row["links"])
            and all(isinstance(link, list) and len(link) == 2
                    and all(isinstance(field, str) for field in link) for link in row["links"]))


def _read_file_facts(directory: tuple[Path, os.stat_result], source: os.stat_result,
                     filesystem: _PosixFilesystem | _WindowsFilesystem
                     ) -> dict[str, dict[str, Any]]:
    """Read bounded, checksummed file facts, skipping unusable cache data."""
    path, _ = directory
    kernel = _kernel()
    try:
        with _open_cache_directory(directory, filesystem) as fd:
            name = _cache_file(path, fd)
            raw = kernel.read_regular_bytes(name, _CACHE_MAX_BYTES, dir_fd=fd, one_link=True)
            _recheck_cache_directory(directory, source)
            _cache_file(path, fd)
        data = json.loads(raw)
        if (not isinstance(data, dict) or data.keys() != {"format", "entries", "checksum"}
                or type(data["format"]) is not int or data["format"] != _CACHE_FORMAT
                or not isinstance(data["entries"], list) or len(data["entries"]) > _CACHE_MAX_ENTRIES
                or data["checksum"] != hashlib.sha256(_json_bytes(data["entries"])).hexdigest()):
            return {}
        facts: dict[str, dict[str, Any]] = {}
        for entry in data["entries"]:
            if not isinstance(entry, list) or len(entry) != 2 or not isinstance(entry[0], str):
                continue
            key, row = entry
            kind, _, digest = key.partition(":")
            if re.fullmatch(r"[0-9a-f]{64}", digest) and _valid_file_fact(kind, row):
                facts[key] = row
        return facts
    except (OSError, RuntimeError, ValueError, AttributeError, _WindowsUnavailable):
        return {}


def _write_file_facts(directory: tuple[Path, os.stat_result], source: os.stat_result,
                      filesystem: _PosixFilesystem | _WindowsFilesystem,
                      facts: dict[str, dict[str, Any]], planned: str | None) -> None:
    """Trim successful facts to the cache cap and publish with one replacement."""
    entries = []
    envelope: dict[str, Any] = {"format": _CACHE_FORMAT, "entries": entries, "checksum": "0" * 64}
    remaining = _CACHE_MAX_BYTES - len(_json_bytes(envelope))
    for key in reversed(facts):
        entry = [key, facts[key]]
        size = len(_json_bytes(entry))  # Includes a byte for the separator.
        if size <= remaining:
            entries.append(entry)
            remaining -= size
            if len(entries) == _CACHE_MAX_ENTRIES:
                break
    if not entries:
        return
    entries.reverse()
    envelope["checksum"] = hashlib.sha256(_json_bytes(entries)).hexdigest()
    payload = _json_bytes(envelope)
    path, _ = directory
    kernel = _kernel()
    try:
        with _open_cache_directory(directory, filesystem) as fd:
            def recheck():
                _recheck_cache_directory(directory, source)
                name = _cache_file(path, fd)
                if _cache_aliases_plan(path, planned):
                    raise OSError("cache file aliases plan input")
                return name

            kernel.write_replacing(recheck(), payload, dir_fd=fd,
                                   before_replace=recheck)
    except (OSError, RuntimeError, ValueError, AttributeError, _WindowsUnavailable):
        pass


class _WindowsUnavailable(Exception):
    pass


class _WindowsLimit(Exception):
    pass


class _WindowsAPI:
    """Lazily bind the small, fixed set of Windows system APIs we need."""

    def __init__(self) -> None:
        import ctypes as C
        from ctypes import wintypes as W

        if C.sizeof(C.c_void_p) != 8:
            raise _WindowsUnavailable("unsupported-pointer-layout")
        try:
            nt = C.WinDLL("ntdll.dll", winmode=0x800, use_last_error=True)
            kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
        except (AttributeError, OSError):
            raise _WindowsUnavailable("system-api-unavailable") from None

        HANDLE = C.c_void_p
        ULONG_PTR = C.c_size_t
        NTSTATUS = C.c_int32

        class UNICODE_STRING(C.Structure):
            _fields_ = [("Length", W.USHORT), ("MaximumLength", W.USHORT),
                        ("Buffer", C.c_void_p)]

        class OBJECT_ATTRIBUTES(C.Structure):
            _fields_ = [("Length", W.ULONG), ("RootDirectory", HANDLE),
                        ("ObjectName", C.POINTER(UNICODE_STRING)),
                        ("Attributes", W.ULONG), ("SecurityDescriptor", C.c_void_p),
                        ("SecurityQualityOfService", C.c_void_p)]

        class IO_STATUS_UNION(C.Union):
            _fields_ = [("Status", NTSTATUS), ("Pointer", C.c_void_p)]

        class IO_STATUS_BLOCK(C.Structure):
            _fields_ = [("u", IO_STATUS_UNION), ("Information", ULONG_PTR)]

        class BY_HANDLE_INFO(C.Structure):
            _fields_ = [("attributes", W.DWORD), ("created", W.FILETIME),
                        ("accessed", W.FILETIME), ("written", W.FILETIME),
                        ("volume", W.DWORD), ("size_high", W.DWORD),
                        ("size_low", W.DWORD), ("links", W.DWORD),
                        ("id_high", W.DWORD), ("id_low", W.DWORD)]

        class BASIC_LIMIT(C.Structure):
            _fields_ = [("process_time", C.c_int64), ("job_time", C.c_int64),
                        ("flags", W.DWORD), ("minimum", C.c_size_t),
                        ("maximum", C.c_size_t), ("processes", W.DWORD),
                        ("affinity", C.c_size_t), ("priority", W.DWORD),
                        ("scheduling", W.DWORD)]

        class IO_COUNTERS(C.Structure):
            _fields_ = [(name, C.c_uint64) for name in
                        ("read_ops", "write_ops", "other_ops", "read_bytes",
                         "write_bytes", "other_bytes")]

        class EXTENDED_LIMIT(C.Structure):
            _fields_ = [("basic", BASIC_LIMIT), ("io", IO_COUNTERS),
                        ("process_memory", C.c_size_t), ("job_memory", C.c_size_t),
                        ("peak_process_memory", C.c_size_t),
                        ("peak_job_memory", C.c_size_t)]

        sizes = (C.sizeof(UNICODE_STRING), C.sizeof(OBJECT_ATTRIBUTES),
                 C.sizeof(IO_STATUS_BLOCK), C.sizeof(BY_HANDLE_INFO),
                 struct.calcsize("<II6qIIIbx24s2xq"), C.sizeof(BASIC_LIMIT),
                 C.sizeof(EXTENDED_LIMIT))
        if sizes != (16, 48, 16, 52, 104, 64, 144):
            raise _WindowsUnavailable("unsupported-windows-abi-layout")

        try:
            nt.NtCreateFile.argtypes = [C.POINTER(HANDLE), W.ULONG,
                C.POINTER(OBJECT_ATTRIBUTES), C.POINTER(IO_STATUS_BLOCK), C.c_void_p,
                W.ULONG, W.ULONG, W.ULONG, W.ULONG, C.c_void_p, W.ULONG]
            nt.NtCreateFile.restype = NTSTATUS
            kernel.QueryDosDeviceW.argtypes = [W.LPCWSTR, W.LPWSTR, W.DWORD]
            kernel.QueryDosDeviceW.restype = W.DWORD
            kernel.GetFileType.argtypes = [HANDLE]
            kernel.GetFileType.restype = W.DWORD
            kernel.GetFileInformationByHandle.argtypes = [HANDLE, C.POINTER(BY_HANDLE_INFO)]
            kernel.GetFileInformationByHandle.restype = W.BOOL
            kernel.GetFileInformationByHandleEx.argtypes = [HANDLE, C.c_int, C.c_void_p, W.DWORD]
            kernel.GetFileInformationByHandleEx.restype = W.BOOL
            kernel.GetVolumeInformationByHandleW.argtypes = [HANDLE, W.LPWSTR, W.DWORD,
                C.POINTER(W.DWORD), C.POINTER(W.DWORD), C.POINTER(W.DWORD), W.LPWSTR, W.DWORD]
            kernel.GetVolumeInformationByHandleW.restype = W.BOOL
            kernel.ReadFile.argtypes = [HANDLE, C.c_void_p, W.DWORD,
                C.POINTER(W.DWORD), C.c_void_p]
            kernel.ReadFile.restype = W.BOOL
            kernel.CloseHandle.argtypes = [HANDLE]
            kernel.CloseHandle.restype = W.BOOL
            kernel.CreateJobObjectW.argtypes = [C.c_void_p, W.LPCWSTR]
            kernel.CreateJobObjectW.restype = HANDLE
            kernel.SetInformationJobObject.argtypes = [HANDLE, C.c_int, C.c_void_p, W.DWORD]
            kernel.SetInformationJobObject.restype = W.BOOL
            kernel.GetCurrentProcess.argtypes = []
            kernel.GetCurrentProcess.restype = HANDLE
            kernel.AssignProcessToJobObject.argtypes = [HANDLE, HANDLE]
            kernel.AssignProcessToJobObject.restype = W.BOOL
        except (AttributeError, OSError):
            raise _WindowsUnavailable("system-api-unavailable") from None

        self.C = C
        self.W = W
        self.nt = nt
        self.kernel = kernel
        self.HANDLE = HANDLE
        self.UNICODE_STRING = UNICODE_STRING
        self.OBJECT_ATTRIBUTES = OBJECT_ATTRIBUTES
        self.IO_STATUS_BLOCK = IO_STATUS_BLOCK
        self.BY_HANDLE_INFO = BY_HANDLE_INFO
        self.EXTENDED_LIMIT = EXTENDED_LIMIT

    def close(self, handle: int | None) -> None:
        if handle:
            self.kernel.CloseHandle(self.HANDLE(handle))

    def open(self, name: str, parent: int | None = None, *, file_read: bool = False) -> int:
        C, W = self.C, self.W
        if parent is not None and (not name or name in {".", ".."}
                                   or any(char in name for char in "\\/:\x00")
                                   or len(name.encode("utf-16-le")) > 510):
            raise _WindowsUnavailable("not-one-component")
        text = C.create_unicode_buffer(name)
        byte_length = len(name.encode("utf-16-le"))
        unicode_name = self.UNICODE_STRING(byte_length, byte_length + 2,
                                            C.cast(text, C.c_void_p))
        attributes = self.OBJECT_ATTRIBUTES(
            C.sizeof(self.OBJECT_ATTRIBUTES), parent, C.pointer(unicode_name), 0, None, None)
        io_status = self.IO_STATUS_BLOCK()
        handle = self.HANDLE()
        status = self.nt.NtCreateFile(
            C.byref(handle), 1 | 0x80 | 0x100000, C.byref(attributes),
            C.byref(io_status), None, 0, 1 if file_read else 3, 1,
            0x00200000 | 0x20, None, 0)
        if status != 0:
            self.close(handle.value)
            raise _WindowsUnavailable(f"open-status-0x{status & 0xffffffff:08X}")
        return int(handle.value)

    def info(self, handle: int) -> dict[str, Any]:
        C, W = self.C, self.W
        value = self.BY_HANDLE_INFO()
        if (self.kernel.GetFileType(handle) != 1
                or not self.kernel.GetFileInformationByHandle(handle, C.byref(value))):
            raise _WindowsUnavailable("not-verifiable-disk-object")
        attributes = int(value.attributes)
        if attributes & (0x400 | 0x40):
            raise _WindowsUnavailable("reparse-or-device")
        return {
            "identity": (int(value.volume), (int(value.id_high) << 32) | int(value.id_low)),
            "size": (int(value.size_high) << 32) | int(value.size_low),
            "directory": bool(attributes & 0x10),
            "written": (int(value.written.dwHighDateTime) << 32)
                       | int(value.written.dwLowDateTime),
        }

    def admit_root(self, path: str) -> tuple[list[int], str]:
        import ntpath
        import re

        if not isinstance(path, str) or path.startswith("\\\\"):
            raise _WindowsUnavailable("unsupported-root-form")
        drive, tail = ntpath.splitdrive(path)
        if not re.fullmatch(r"[A-Za-z]:", drive) or not tail.startswith("\\"):
            raise _WindowsUnavailable("unsupported-root-form")
        parts = tail[1:].split("\\")
        if parts == [""]:
            parts = []
        for part in parts:
            if (not part or part in {".", ".."} or any(c in part for c in "/:\x00")
                    or len(part.encode("utf-16-le")) > 510):
                raise _WindowsUnavailable("unsupported-root-component")
        targets = self.C.create_unicode_buffer(32768)
        if not self.kernel.QueryDosDeviceW(drive, targets, len(targets)):
            raise _WindowsUnavailable("drive-map-unavailable")
        target = targets.value
        if not re.fullmatch(r"\\Device\\HarddiskVolume[0-9]+", target):
            raise _WindowsUnavailable("unsupported-drive-alias")
        handles: list[int] = []
        try:
            volume = self.open(target + "\\")
            handles.append(volume)
            if not self.info(volume)["directory"]:
                raise _WindowsUnavailable("volume-not-directory")
            fs_name = self.C.create_unicode_buffer(64)
            serial, name_limit, flags = self.W.DWORD(), self.W.DWORD(), self.W.DWORD()
            if not self.kernel.GetVolumeInformationByHandleW(
                    volume, None, 0, self.C.byref(serial), self.C.byref(name_limit),
                    self.C.byref(flags), fs_name, len(fs_name)):
                raise _WindowsUnavailable("volume-info-unavailable")
            if fs_name.value != "NTFS":
                raise _WindowsUnavailable("unsupported-volume")
            for part in parts:
                child = self.open_child(handles[-1], part)
                handles.append(child)
                if not self.info(child)["directory"]:
                    raise _WindowsUnavailable("root-component-not-directory")
            return handles, fs_name.value
        except BaseException:
            for handle in reversed(handles):
                self.close(handle)
            raise

    def open_child(self, parent: int, entry: dict[str, Any] | str,
                   *, file_read: bool = False) -> int:
        name = entry if isinstance(entry, str) else entry["name"]
        before = self.info(parent)
        if not before["directory"]:
            raise _WindowsUnavailable("parent-not-directory")
        handle = self.open(name, parent, file_read=file_read)
        try:
            child = self.info(handle)
            after = self.info(parent)
            if after["identity"] != before["identity"]:
                raise _WindowsUnavailable("parent-changed")
            if child["identity"][0] != before["identity"][0]:
                raise _WindowsUnavailable("volume-changed")
            # A directory's size is not one number on NTFS: the listing gives 0
            # and the open handle gives 4096 or more, so only a file's size is
            # compared; a directory is checked by its identity and its type.
            if isinstance(entry, dict) and (
                    child["identity"][1] != entry["file_id"]
                    or child["directory"] != entry["directory"]
                    or (not entry["directory"] and child["size"] != entry["size"])):
                raise _WindowsUnavailable("enumerated-identity-or-type-changed")
            return handle
        except BaseException:
            self.close(handle)
            raise

    def enumerate(self, parent: int, remaining: int) -> list[dict[str, Any]]:
        if not self.info(parent)["directory"]:
            raise _WindowsUnavailable("not-directory")
        C = self.C
        buffer_size = 64 * 1024
        buffer = (C.c_uint64 * (buffer_size // 8))()
        first = True
        calls = 0
        seen: set[str] = set()
        rows: list[dict[str, Any]] = []
        while True:
            calls += 1
            if calls > remaining + 2:
                raise _WindowsLimit("enumeration-call-limit")
            C.memset(C.addressof(buffer), 0, buffer_size)
            ok = self.kernel.GetFileInformationByHandleEx(
                parent, 11 if first else 10, buffer, buffer_size)
            first = False
            if not ok:
                error = C.get_last_error()
                if error == 18:
                    break
                raise _WindowsUnavailable(f"enumeration-error-{error}")
            batch = _decode_windows_entries(C.string_at(buffer, buffer_size))
            for row in batch:
                if row["name"] in {".", ".."}:
                    continue
                if row["name"] in seen:
                    raise _WindowsUnavailable("duplicate-live-enumeration-name")
                seen.add(row["name"])
                rows.append(row)
                if len(rows) > remaining:
                    return sorted(rows, key=lambda item: item["name"])
        self.info(parent)
        return sorted(rows, key=lambda row: row["name"])

    def read(self, handle: int, allowance: int, counted: list[int]) -> bytes:
        before = self.info(handle)
        if before["directory"]:
            raise _WindowsUnavailable("source-not-file")
        if before["size"] > MAX_SOURCE:
            raise _WindowsLimit("per-file source limit")
        if before["size"] > allowance:
            raise _WindowsLimit("total read budget would be exceeded")
        chunks: list[bytes] = []
        remaining = min(MAX_SOURCE + 1, allowance)
        while remaining:
            buffer = self.C.create_string_buffer(min(65536, remaining))
            count = self.W.DWORD()
            ok = self.kernel.ReadFile(handle, buffer, len(buffer), self.C.byref(count), None)
            counted[0] += int(count.value)
            if not ok:
                raise _WindowsUnavailable("read-failed")
            if count.value > len(buffer):
                raise _WindowsUnavailable("invalid-read-count")
            if not count.value:
                break
            chunks.append(buffer.raw[:count.value])
            remaining -= count.value
        after = self.info(handle)
        if after != before:
            raise _WindowsUnavailable("source-changed")
        data = b"".join(chunks)
        if len(data) != before["size"]:
            raise _WindowsUnavailable("source-size-changed")
        if len(data) > MAX_SOURCE:
            raise _WindowsLimit("per-file source limit")
        if len(data) > allowance:
            raise _WindowsLimit("total read budget would be exceeded")
        return data

    def install_worker_job(self) -> int:
        job = self.kernel.CreateJobObjectW(None, None)
        if not job:
            raise _WindowsUnavailable("job-create")
        limits = self.EXTENDED_LIMIT()
        limits.basic.flags = 0x2000
        if (not self.kernel.SetInformationJobObject(
                job, 9, self.C.byref(limits), self.C.sizeof(limits))
                or not self.kernel.AssignProcessToJobObject(
                    job, self.kernel.GetCurrentProcess())):
            self.close(job)
            raise _WindowsUnavailable("job-install")
        return int(job)


def _decode_windows_entries(raw: bytes) -> list[dict[str, Any]]:
    """Decode bounded FILE_ID_BOTH_DIR_INFO bytes using the fixed NTFS layout."""
    header = struct.Struct("<II6qIIIbx24s2xq")
    rows: list[dict[str, Any]] = []
    offset = 0
    while True:
        if len(raw) - offset < header.size:
            raise _WindowsUnavailable("truncated-directory-header")
        row = header.unpack_from(raw, offset)
        name_bytes = row[9]
        end = offset + header.size + name_bytes
        if not name_bytes or name_bytes % 2 or name_bytes > 510 or end > len(raw):
            raise _WindowsUnavailable("invalid-directory-name-length")
        try:
            name = raw[offset + header.size:end].decode("utf-16-le")
        except UnicodeError:
            raise _WindowsUnavailable("invalid-directory-name") from None
        if name not in {".", ".."}:
            if (not name or any(c in name for c in "\\/:\x00")
                    or len(name.encode("utf-16-le")) > 510):
                raise _WindowsUnavailable("not-one-component")
            if row[6] < 0:
                raise _WindowsUnavailable("negative-directory-size")
            rows.append({"name": name, "file_id": row[13] & ((1 << 64) - 1),
                         "size": row[6], "directory": bool(row[8] & 0x10),
                         "reparse": bool(row[8] & 0x400),
                         "device": bool(row[8] & 0x40)})
        step = row[0]
        if step == 0:
            return rows
        if step % 8 or step < header.size + name_bytes or offset + step >= len(raw):
            raise _WindowsUnavailable("invalid-directory-next-offset")
        offset += step


class _PosixFilesystem:
    """Descriptor-relative adapter used by the shared collector algorithm."""

    def enumerate(self, folder_fd: int, remaining: int) -> list[str]:
        names: list[str] = []
        scan = os.scandir(folder_fd)
        try:
            for item in scan:
                names.append(item.name)
                if len(names) > remaining:
                    break
        finally:
            scan.close()
        return sorted(names)

    def describe(self, folder_fd: int, name: str) -> dict[str, Any]:
        before = os.stat(name, dir_fd=folder_fd, follow_symlinks=False)
        return {"name": name, "stat": before,
                "reparse": stat.S_ISLNK(before.st_mode),
                "directory": stat.S_ISDIR(before.st_mode),
                "regular": stat.S_ISREG(before.st_mode),
                "size": before.st_size}

    def open_directory(self, folder_fd: int, entry: dict[str, Any]) -> int:
        return os.open(entry["name"], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                       dir_fd=folder_fd)

    def verify_directory(self, before: dict[str, Any], opened: int) -> bool:
        after = os.fstat(opened)
        original = before["stat"]
        return (after.st_dev, after.st_ino) == (original.st_dev, original.st_ino)

    def read_file(self, folder_fd: int, entry: dict[str, Any], allowance: int,
                  counted: list[int]) -> bytes:
        kernel = _kernel()
        limit = min(allowance, MAX_SOURCE)
        try:
            data = kernel.read_regular_bytes(entry["name"], limit, dir_fd=folder_fd)
        except kernel.RegularFileTooLarge:
            if os.stat(entry["name"], dir_fd=folder_fd, follow_symlinks=False).st_size > MAX_SOURCE:
                raise OverflowError("source grew beyond the per-file limit") from None
            raise OverflowError("total read budget would be exceeded") from None
        except BaseException:
            counted[0] += min(entry["stat"].st_size, limit)  # a failed read still spends its budget
            raise
        counted[0] += len(data)
        return data

    @staticmethod
    def close(handle: int) -> None:
        os.close(handle)


class _WindowsFilesystem:
    def __init__(self, api: _WindowsAPI) -> None:
        self.api = api

    def enumerate(self, folder: int, remaining: int) -> list[dict[str, Any]]:
        return self.api.enumerate(folder, remaining)

    @staticmethod
    def describe(_folder: int, entry: dict[str, Any]) -> dict[str, Any]:
        return entry

    def open_directory(self, folder: int, entry: dict[str, Any]) -> int:
        return self.api.open_child(folder, entry)

    def verify_directory(self, _before: dict[str, Any], _opened: int) -> bool:
        return True

    def read_file(self, folder: int, entry: dict[str, Any], allowance: int,
                  counted: list[int]) -> bytes:
        handle = self.api.open_child(folder, entry, file_read=True)
        try:
            return self.api.read(handle, allowance, counted)
        finally:
            self.api.close(handle)

    def close(self, handle: int) -> None:
        self.api.close(handle)


_WINDOWS_WORKER_JOB: int | None = None


def _tokens(name: str) -> list[str]:
    parts = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name).split("_")
    return [piece.lower() for part in parts for piece in part.split()
            if piece and not piece.isdigit()]


def _summary(text: str | None) -> str:
    if not text:
        return ""
    return " ".join(text.split())[:240]


def _parse_source_worker() -> int:
    request = json.loads(sys.argv[2])
    source = sys.stdin.buffer.read(MAX_SOURCE + 1)
    if len(source) > MAX_SOURCE:
        return _write_result({"ok": False, "error": "source-limit"}, 2)
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(source).readline)
        text = source.decode(encoding)
        tree = ast.parse(text)
    except (SyntaxError, UnicodeError, LookupError, RecursionError) as exc:
        return _write_result({"ok": False, "error": "parse-error",
                              "message": str(exc)[:500]}, 0)

    node_limit = int(request["node_limit"])
    stack = [tree]
    node_count = 0
    while stack:
        node = stack.pop()
        node_count += 1
        if node_count > node_limit:
            return _write_result({"ok": False, "error": "ast-node-limit",
                                  "nodes": node_count}, 0)
        stack.extend(ast.iter_child_nodes(node))

    definitions: list[tuple[ast.AST, str, bool]] = []
    pending = [(tree, "", True)]
    while pending:
        node, parent, visible = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            qualified = f"{parent}.{node.name}" if parent else node.name
            public = visible and not node.name.startswith("_")
            definitions.append((node, qualified, public))
            if len(definitions) > int(request["symbol_limit"]):
                return _write_result({"ok": False, "error": "symbol-limit",
                                      "definitions": len(definitions), "nodes": node_count}, 0)
            parent = qualified
            if not isinstance(node, ast.ClassDef):
                parent += ".<locals>"
                public = False
            visible = public
        pending.extend((child, parent, visible)
                       for child in reversed(list(ast.iter_child_nodes(node))))
    symbols: list[dict[str, Any]] = []
    symbol_limit = int(request["symbol_limit"])
    for node, qualified, public in definitions:
        name = node.name
        stack2 = [node]
        shape: collections.Counter[str] = collections.Counter()
        identifiers: set[str] = set()
        while stack2:
            child = stack2.pop()
            shape[type(child).__name__] += 1
            if isinstance(child, ast.Name):
                identifiers.update(_tokens(child.id))
            elif isinstance(child, ast.arg):
                identifiers.update(_tokens(child.arg))
            elif isinstance(child, ast.Attribute):
                identifiers.update(_tokens(child.attr))
            stack2.extend(ast.iter_child_nodes(child))
        symbols.append({
            "name": name,
            "qualified_name": qualified,
            "kind": ("class" if isinstance(node, ast.ClassDef) else "function"),
            "public": public,
            "line": int(getattr(node, "lineno", 0)),
            "summary": _summary(ast.get_docstring(node, clean=False)),
            "shape": dict(shape),
            "names": sorted(identifiers | set(_tokens(name))),
        })
        if len(symbols) > symbol_limit:
            return _write_result({"ok": False, "error": "symbol-limit",
                                  "symbols": symbol_limit, "nodes": node_count}, 0)
    links = []
    if request.get("outline"):
        for (node, _, _), symbol in zip(definitions, symbols):
            doc = ast.get_docstring(node, clean=True) or ""
            symbol["first_line"] = doc.split("\n", 1)[0]
            promise = re.search(r"(?im)^\s*promises:\s*\n\s*-\s*(.+)$", doc)
            symbol["promise"] = promise.group(1) if promise else ""
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                prefix = "." * node.level + (node.module or "")
                if node.module:
                    links.extend([prefix, alias.name] for alias in node.names)
                if node.level:
                    aliases = {alias.asname or alias.name: prefix + ("." if node.module else "") + alias.name
                               for alias in node.names}
                    for item in ast.walk(tree):
                        if isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name):
                            if item.value.id in aliases:
                                links.append([aliases[item.value.id], item.attr])
            elif isinstance(node, ast.Import):
                aliases = {alias.asname or alias.name.split('.')[0]: alias.name for alias in node.names}
                for item in ast.walk(tree):
                    if isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name):
                        if item.value.id in aliases:
                            links.append([aliases[item.value.id], item.attr])
    return _write_result({"ok": True, "nodes": node_count, "links": links,
                          "definitions": len(definitions),
                          "symbols": symbols}, 0)


def _parse_file(data: bytes, node_limit: int, symbol_limit: int,
                timeout: float, outline: bool = False) -> tuple[dict[str, Any], float]:
    request = json.dumps({"node_limit": node_limit,
                          "symbol_limit": symbol_limit, "outline": outline}, separators=(",", ":"))
    command = [sys.executable, "-I", os.path.abspath(__file__),
               _WORKER_PARSE, request]
    started = time.monotonic()
    completed = subprocess.run(
        command, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=timeout, check=False, env={
            "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
        },
    )
    elapsed = time.monotonic() - started
    try:
        result = json.loads(completed.stdout.decode("ascii"))
    except (UnicodeError, json.JSONDecodeError):
        result = {"ok": False, "error": "parser-worker-failed",
                  "message": completed.stderr.decode("ascii", "backslashreplace")[:500]}
    return result, elapsed


def _reader_languages():
    """Load the optional language readers from the tool's own installation."""
    import importlib

    here = os.path.dirname(os.path.abspath(__file__))
    loader = runpy.run_path(os.path.join(here, "tool_startup.py"))["load_package"]
    package = loader(here, "_test_graph", "_cairn_code_map_graph")
    return importlib.import_module(package.__name__ + ".languages")


def _reader_worker() -> int:
    """Read sources or reuse their supplied facts within the same batch limits."""
    request = json.load(sys.stdin)
    try:
        languages = _reader_languages()
    except (OSError, RuntimeError, ImportError) as exc:
        return _write_result({"error": str(exc), "files": []})
    version = getattr(languages, "FACTS_FORMAT", None)
    if type(version) is not int:
        version = None
    if request.get("version_only"):
        return _write_result({"facts_version": version, "files": []})
    expected = request.get("facts_version")
    if expected is not None and expected != version:
        return _write_result({"retry_without_facts": True, "files": []})
    deadline = time.monotonic() + request["seconds"]
    rows = []
    remaining_symbols = request["symbol_limit"]

    def timed_out(_signum, _frame):
        raise TimeoutError("reader time limit")

    if os.name == "posix":
        signal.signal(signal.SIGALRM, timed_out)
    for item in request["files"]:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            rows.append({"path": item["path"], "error": "reader batch time limit"})
            continue
        try:
            if os.name == "posix":
                signal.setitimer(signal.ITIMER_REAL, min(PER_FILE_SECONDS, remaining))
            reader = languages.reader_for(item["path"])
            if reader is None or getattr(reader, "ROLE", None) != "code":
                rows.append({"path": item["path"], "error": "no code reader"})
                continue
            saved = item.get("fact")
            if saved is None:
                raw = base64.b64decode(item["data"], validate=True)
                facts = reader.summarize(item["path"], raw, **_READER_SETTINGS)
                if facts is None:
                    raise ValueError("reader refused source")
            else:
                facts = saved
            kinds = facts["kinds"]
            if len(kinds) > remaining_symbols:
                raise ValueError("symbol limit reached")
            remaining_symbols -= len(kinds)
            if saved is None:
                saved = {"path": item["path"], "kinds": kinds,
                         "public": sorted(facts["public"] & kinds.keys()),
                         "declarations": facts.get("declarations", {})}
            rows.append(saved)
        except Exception as exc:
            rows.append({"path": item["path"], "error": str(exc)[:200]})
        finally:
            if os.name == "posix":
                signal.setitimer(signal.ITIMER_REAL, 0)
    return _write_result({"facts_version": version, "files": rows})


def _run_reader_batch(files: list[dict[str, Any]], seconds: float, symbol_limit: int,
                      version: int | None, *, version_only: bool = False) -> dict[str, Any]:
    """Run the isolated reader worker and check its ordered JSON results."""
    request = {"seconds": max(0.0, seconds - 0.1), "symbol_limit": symbol_limit,
               "files": files, "facts_version": version, "version_only": version_only}
    try:
        process = subprocess.run(
            [sys.executable, "-I", os.path.abspath(__file__), _WORKER_READERS],
            input=_json_bytes(request), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=max(0.01, seconds), check=False,
            env={"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        result = json.loads(process.stdout.decode("ascii"))
        if (not isinstance(result, dict) or not isinstance(result.get("files"), list)
                or len(result["files"]) > len(files)
                or (len(result["files"]) != len(files)
                    and not (result.get("error") or result.get("retry_without_facts")))
                or any(not isinstance(row, dict) or row.get("path") != item["path"]
                       or ("error" in row and not isinstance(row["error"], str))
                       or ("error" not in row and not _valid_reader_row(row))
                       for row, item in zip(result["files"], files))):
            raise ValueError("invalid reader result")
        return result
    except (subprocess.TimeoutExpired, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        return {"error": str(exc)[:200], "files": []}


def _reader_lines(files: list[tuple[str, bytes, str]], seconds: float, symbol_limit: int,
                  file_facts: dict[str, dict[str, Any]] | None) -> dict[str, Any]:
    """Put reader cache hits in source order and save successful batch results."""
    started = time.monotonic()
    version = None
    if files and file_facts and any(key.startswith("reader:") for key in file_facts):
        discovery = _run_reader_batch([], seconds, 0, None, version_only=True)
        if discovery.get("error"):
            return discovery
        installed = discovery.get("facts_version")
        if type(installed) is int:
            version = installed

    def source_item(path: str, data: bytes) -> dict[str, str]:
        return {"path": path, "data": base64.b64encode(data).decode("ascii")}

    items: list[dict[str, Any]] = []
    for path, data, digest in files:
        if version is not None:
            key = _file_fact_key("reader", digest, [_READER_FACTS_VERSION, version],
                                 _READER_SETTINGS, path)
            saved = file_facts.get(key)
            if saved is not None and saved["path"] == path:
                items.append({"path": path, "fact": saved})
                continue
        items.append(source_item(path, data))
    remaining = seconds - (time.monotonic() - started) if file_facts is not None else seconds
    result = _run_reader_batch(items, remaining, symbol_limit, version)
    if result.get("retry_without_facts"):
        items = [source_item(path, data) for path, data, _ in files]
        result = _run_reader_batch(items, seconds - (time.monotonic() - started), symbol_limit, None)
    version = result.get("facts_version")
    if file_facts is not None and type(version) is int:
        for row, (path, _, digest) in zip(result["files"], files):
            if "error" not in row:
                key = _file_fact_key("reader", digest, [_READER_FACTS_VERSION, version],
                                     _READER_SETTINGS, path)
                file_facts.setdefault(key, row)
    return result


def _file_record(relative: str, info: os.stat_result | int) -> dict[str, Any]:
    size = info.st_size if isinstance(info, os.stat_result) else info
    suffix = os.path.splitext(relative)[1].lower()
    language = "Python" if suffix == ".py" else (suffix[1:] or "unknown")
    return {
        "path": relative,
        "component": relative.split("/", 1)[0] if "/" in relative else ".",
        "language": language,
        "analysis": "pending" if language == "Python" else "unsupported",
        "bytes": size,
        "public": [],
    }


@functools.lru_cache(maxsize=1)
def _display_encoder():
    import importlib
    return importlib.import_module(_kernel().__name__ + ".encoder").encode_display


def _escape_field(value: str) -> str:
    return _display_encoder()(value[:200])


def _help_line(raw: bytes) -> str:
    lines = raw.decode("utf-8", "replace").splitlines()
    for index, line in enumerate(lines):
        if re.match(r"\s*function\b", line, re.IGNORECASE):
            for following in lines[index + 1:]:
                stripped = following.strip()
                if stripped.startswith("%"):
                    text = stripped[1:].strip()
                    if text:
                        return text
                elif stripped:
                    break
            break
    return ""


def _outline_entries(sources: dict[str, dict[str, Any]], readers: dict[str, Any],
                     diagnostics: list[dict[str, str]]) -> dict[str, Any]:
    by_path = {row["path"]: row for row in readers["files"]}
    if readers.get("error"):
        diagnostics.append(_diagnostic("readers-unavailable", "", "Language readers unavailable; Python only.",
                                       "Install the test graph beside the code map."))
    entries, private = [], []
    seen: set[str] = set()
    for path, source in sources.items():
        if path.startswith("tests/") or "/tests/" in path or os.path.basename(path).startswith("test_"):
            continue
        if source["digest"] in seen:
            continue
        seen.add(source["digest"])
        row = by_path.get(path, {})
        if row.get("error"):
            diagnostics.append(_diagnostic("reader-failed", path,
                                           "Reader could not summarize this file.", "Inspect the source directly."))
        declarations = row.get("declarations", {})
        if path.endswith(".py"):
            definitions = source["symbols"]
        else:
            definitions = []
            text = source["bytes"].decode("utf-8", "replace")
            for name in row.get("public", []):
                if "." in name:
                    continue
                match = re.search(r"(?m)^.*\b" + re.escape(name) + r"\b", text)
                definitions.append({"name": name, "qualified_name": name, "kind": row["kinds"][name],
                                    "public": True, "line": text.count("\n", 0, match.start()) + 1 if match else 0})
        for symbol in definitions:
            name = symbol["qualified_name"]
            if "." in name:
                continue
            if not symbol["public"]:
                if symbol["kind"] == "function":
                    private.append((path, symbol))
                continue
            promises = declarations.get(name + "#promises", [])
            if not path.endswith(".py"):
                promises = promises or declarations.get("@__promises__", [])
            summary = (symbol.get("promise") or (promises[0].lstrip("- ") if promises else "")
                       or symbol.get("first_line", ""))
            if not summary and path.lower().endswith(".m"):
                summary = _help_line(source["bytes"])
            entries.append({"path": path, "name": name,
                            "kind": symbol["kind"], "line": symbol["line"],
                            "summary": summary or "(no summary)"})
    shared = []
    for path, symbol in private:
        module = path[:-3].replace("/", ".")
        for other, source in sources.items():
            if other == path:
                continue
            def matches(target, name):
                if name != symbol["name"]:
                    return False
                if target.startswith("."):
                    level = len(target) - len(target.lstrip("."))
                    package = other.split("/")[:-1]
                    if level > len(package):
                        return False
                    target = ".".join(package[:len(package) - level + 1] + [target[level:]])
                    return module == target
                return module == target or module.endswith("." + target)
            if any(matches(target, name) for target, name in source["links"]):
                shared.append({"path": path, "name": symbol["name"],
                               "line": symbol["line"]})
                break
    return {"outline": entries, "shared_but_private": shared}


def _planned_lines(path: str) -> tuple[list[dict[str, str]], str | None]:
    import importlib
    contained = importlib.import_module(_kernel().__name__ + ".contained")
    try:
        raw = contained.read_regular_bytes(os.path.abspath(path), MAX_SOURCE)
        lines = raw.decode("utf-8").splitlines()
    except (OSError, ValueError, UnicodeError, RuntimeError) as exc:
        return [], "Plan file could not be read safely: " + str(exc)
    inside = False
    for index, line in enumerate(lines):
        heading = re.fullmatch(r"#{1,6}\s+planned symbols[.:]?(?:\s+#+)?",
                               line.strip(), re.IGNORECASE)
        label = re.match(r"^\s*\*\*planned symbols[.:]?\*\*[.:]?(?:\s|$)",
                         line, re.IGNORECASE)
        if heading or label:
            inside = True
            continue
        if inside and re.match(r"^#{1,3}\s", line):
            break
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells != ["Symbol", "Job"]:
            continue
        result = []
        for row in lines[index + 2:]:
            if not row.strip().startswith("|"):
                break
            if len(row) > 400 or len(result) >= 200:
                return [], "Planned symbols table exceeds its row or line limit."
            cells = [cell.strip().strip("`") for cell in row.strip().strip("|").split("|")]
            if len(cells) != 2:
                return [], "Planned symbols table must have two columns."
            if cells[0].lower() == "none":
                return [], None
            result.append({"symbol": cells[0], "job": cells[1]})
        return result, None
    return [], None


def _lead_words(value: str) -> set[str]:
    common = {"a", "an", "and", "as", "at", "be", "by", "for", "from", "in", "is", "of", "on", "or", "the", "to", "with"}
    return set(re.findall(r"[a-z0-9]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", value).lower())) - common


def _word_lead(text: str, outline: list[dict[str, Any]]) -> list[dict[str, Any]]:
    wanted = _lead_words(text)
    ranked = [(len(wanted & _lead_words(item["name"] + " " + item["summary"])), item) for item in outline]
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["path"], pair[1]["line"]))
    return [{"score": score, **item} for score, item in ranked[:5] if score]


def _rarity_index(targets: list[dict[str, Any]],
                  by_key: dict[tuple[str, str], dict[str, Any]]) -> tuple[dict[str, list[tuple[int, float]]], dict[str, list[tuple[int, float]]]]:
    text_postings: dict[str, list[int]] = collections.defaultdict(list)
    code_postings: dict[str, list[int]] = collections.defaultdict(list)
    for position, target in enumerate(targets):
        for word in _lead_words(target["name"] + " " + target["summary"]):
            text_postings[word].append(position)
        source = by_key.get((target["path"], target["name"]))
        if source:
            for word in set(source["names"]):
                code_postings[word].append(position)
    count = len(targets)
    text_index = {word: [(pos, math.log((count + 1) / (len(rows) + 1))) for pos in rows]
                  for word, rows in text_postings.items()}
    code_index = {word: [(pos, math.log((count + 1) / (len(rows) + 1))) for pos in rows]
                  for word, rows in code_postings.items() if len(rows) <= count * 0.05}
    return text_index, code_index


def _rarity_leads(item: dict[str, Any], targets: list[dict[str, Any]],
                  text_index: dict[str, list[tuple[int, float]]],
                  code_index: dict[str, list[tuple[int, float]]],
                  digests: dict[str, str]) -> list[dict[str, Any]]:
    scores: collections.Counter[int] = collections.Counter()
    for word in sorted(_lead_words(item["name"] + " " + item["summary"])):
        for position, weight in text_index.get(word, ()):
            scores[position] += weight
    for word in sorted(set(item["names"])):
        for position, weight in code_index.get(word, ()):
            scores[position] += weight * 0.5
    own_digest = digests.get(item["path"])
    ordered = sorted((position for position in scores
                      if targets[position]["path"] != item["path"]
                      and (own_digest is None or digests.get(targets[position]["path"]) != own_digest)),
                     key=lambda pos: (-scores[pos], targets[pos]["path"], targets[pos]["line"]))
    return [{"score": scores[pos], **targets[pos]} for pos in ordered[:20]]


def _recommendations(symbols: list[dict[str, Any]], outline: list[dict[str, Any]],
                     shared: list[dict[str, Any]], digests: dict[str, str],
                     deadline: float, diagnostics: list[dict[str, str]]) -> dict[str, Any]:
    by_key = {(item["path"], item["qualified_name"]): item for item in symbols}
    targets = list(outline)
    for item in shared:
        source = by_key.get((item["path"], item["name"]))
        if source:
            targets.append({**item, "kind": source["kind"], "summary": source["summary"]})
    private = [item for item in symbols if not item["public"]]
    groups: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
    text_index, code_index = _rarity_index(targets, by_key)
    comparisons = 0
    for ranked_count, item in enumerate(private):
        if time.monotonic() >= deadline:
            diagnostics.append(_diagnostic(
                "recommend-time-limit", "", f"ranking stopped after {ranked_count} private functions",
                "Narrow the filesystem root to rank the remaining functions."))
            break
        folder = os.path.dirname(item["path"]) or "."
        group = groups.setdefault(folder, {})
        choices = _rarity_leads(item, targets, text_index, code_index, digests)
        words = choices[:5]
        candidates = [by_key[(choice["path"], choice["name"])] for choice in choices
                      if (choice["path"], choice["name"]) in by_key]
        shape, sampling = _neighbors(candidates + [item], [item], False)
        comparisons += sampling["compared"]
        shape_leads = shape[0]["neighbors"] if shape else []
        for kind, leads in (("word", words), ("shape", shape_leads)):
            for lead in leads:
                name = lead.get("name", lead.get("qualified_name"))
                key = (lead["path"], name)
                record = group.setdefault(key, {"path": key[0], "name": key[1], "word": 0, "shape": 0})
                record[kind] += 1
    return {"private_functions": len(private), "comparisons": comparisons,
            "sampling": "rarity-weighted text and code words; shape compares up to 20 word candidates",
            "folders": [{"folder": folder, "leads": sorted(rows.values(),
                         key=lambda row: (-(row["word"] + row["shape"]), row["path"], row["name"]))}
                        for folder, rows in sorted(groups.items())]}


def _walk(root_fd: int, root_name: str, args: dict[str, Any],
          filesystem: _PosixFilesystem | _WindowsFilesystem | None = None
          ) -> dict[str, Any]:
    filesystem = filesystem or _PosixFilesystem()
    result = _empty_result(root_name, "recommend" if args.get("recommend") else "planned" if args.get("planned") else "outline" if args.get("outline") else "release" if args["release"] else
                           "changed" if args["changed"] else "map",
                           cache_requested=bool(args.get("cache_dir")))
    diagnostics = result["diagnostics"]
    records: list[dict[str, Any]] = []
    symbol_rows: list[dict[str, Any]] = []
    outline_mode = bool(args.get("outline") or args.get("planned") or args.get("recommend"))
    fact_kind = "python-outline" if outline_mode else "python"
    source_batch: list[tuple[str, bytes, str]] = []
    sources: dict[str, dict[str, Any]] = {}
    parsed_sources: dict[str, dict[str, Any]] = {}
    dirs_seen: set[str] = set()
    total_bytes = 0
    total_nodes = 0
    total_definitions = 0
    parser_time = 0.0
    entries = 0
    parsing_open = True
    cache_source = cache_dir = None
    if requested_cache := args.get("cache_dir"):
        with contextlib.suppress(OSError):
            cache_source = os.stat(root_name) if isinstance(filesystem, _WindowsFilesystem) else os.fstat(root_fd)
            if args.get("create_cache_dir") and _cache_directory(Path(requested_cache).parent, cache_source):
                Path(requested_cache).mkdir(exist_ok=True)
            cache_dir = _cache_directory(requested_cache, cache_source)
    if cache_dir is not None and _cache_aliases_plan(cache_dir[0], args.get("planned")):
        cache_dir = None
    file_facts = _read_file_facts(cache_dir, cache_source, filesystem) if cache_dir is not None else None
    saved_count = len(file_facts) if file_facts is not None else 0
    parser_seconds = PARSER_SECONDS + (CACHE_EXTRA_SECONDS if cache_dir is not None else 0)
    result["budgets"]["parser_seconds_limit"] = parser_seconds
    deadline = time.monotonic() + parser_seconds
    wanted = set(args["changed"])
    found_wanted: set[str] = set()

    def visit(folder_fd: int, prefix: str) -> None:
        nonlocal entries, total_bytes, total_nodes, total_definitions
        nonlocal parser_time, parsing_open
        if entries >= MAX_ENTRIES:
            diagnostics.append(_diagnostic(
                "entry-limit", prefix, f"entry limit {MAX_ENTRIES} reached",
                "Narrow the filesystem root; the limit is fixed for this scan."))
            parsing_open = False
            return
        try:
            names = filesystem.enumerate(folder_fd, MAX_ENTRIES - entries)
        except _WindowsLimit as exc:
            diagnostics.append(_diagnostic(
                "entry-limit", prefix, str(exc),
                "Narrow the filesystem root; the limit is fixed for this scan."))
            parsing_open = False
            return
        except _WindowsUnavailable as exc:
            diagnostics.append(_diagnostic(
                "directory-read", prefix, str(exc),
                "Retry after the directory stops changing or use a supported NTFS volume."))
            return
        except OSError as exc:
            diagnostics.append(_diagnostic(
                "directory-read", prefix, str(exc),
                "Grant read access or scan a stable, readable directory."))
            return
        if prefix and any((item if isinstance(item, str) else item["name"])
                          in (".git", "pyvenv.cfg") for item in names):
            # A folder that is its own tree is skipped; the scan root is exempt.
            result["omissions"].append({
                "path": prefix,
                "reason": "separate tree (nested repository, worktree or virtual "
                          "environment); name it as --root to scan it",
            })
            return
        for item in names:
            name = item if isinstance(item, str) else item["name"]
            if entries >= MAX_ENTRIES:
                diagnostics.append(_diagnostic(
                    "entry-limit", prefix, f"entry limit {MAX_ENTRIES} reached",
                    "Narrow the filesystem root; the limit is fixed for this scan."))
                parsing_open = False
                return
            relative = f"{prefix}/{name}" if prefix else name
            entries += 1
            try:
                before = filesystem.describe(folder_fd, item)
            except _WindowsUnavailable as exc:
                diagnostics.append(_diagnostic(
                    "entry-stat", relative, str(exc),
                    "Retry after the directory stops changing."))
                continue
            except OSError as exc:
                diagnostics.append(_diagnostic(
                    "entry-stat", relative, str(exc),
                    "Retry after the directory stops changing."))
                continue
            if before["reparse"]:
                diagnostics.append(_diagnostic(
                    "linked-entry", relative, "entry is a symbolic link or reparse point",
                    "Replace links/reparse points with contained real files or directories."))
                continue
            if before.get("device", False) or not before.get("directory", False) and not before.get("regular", True):
                diagnostics.append(_diagnostic(
                    "special-file", relative, "entry is not a regular file or directory",
                    "Replace it with a regular file or remove it from the scan root."))
                continue
            if before["directory"]:
                if name in result["scope"]["excluded_directory_names"]:
                    result["omissions"].append({
                        "path": relative,
                        "reason": "metadata directory excluded from default scope",
                    })
                    continue
                dirs_seen.add(relative.split("/", 1)[0])
                try:
                    child_fd = filesystem.open_directory(folder_fd, before)
                except _WindowsUnavailable as exc:
                    diagnostics.append(_diagnostic(
                        "directory-changed-or-linked", relative, str(exc),
                        "Replace links/reparse points with contained real directories."))
                    continue
                except OSError as exc:
                    diagnostics.append(_diagnostic(
                        "directory-changed-or-linked", relative, str(exc),
                        "Replace links/reparse points with contained real directories."))
                    continue
                try:
                    if not filesystem.verify_directory(before, child_fd):
                        diagnostics.append(_diagnostic(
                            "directory-race", relative,
                            "directory changed between inspection and open",
                            "Retry against a stable tree."))
                        continue
                    visit(child_fd, relative)
                finally:
                    filesystem.close(child_fd)
                continue
            if not before.get("regular", True):
                diagnostics.append(_diagnostic(
                    "special-file", relative, "entry is not a regular file or directory",
                    "Replace it with a regular file or remove it from the scan root."))
                continue
            record = _file_record(relative, before["size"])
            records.append(record)
            if relative in wanted:
                found_wanted.add(relative)
            suffix = os.path.splitext(relative)[1]
            reader_suffixes = {".py", ".m", ".js", ".jl", ".rs", ".R", ".c", ".cpp", ".f90", ".java"}
            if record["language"] != "Python" and not (outline_mode and suffix in reader_suffixes):
                continue
            if not parsing_open:
                record["analysis"] = "incomplete"
                diagnostics.append(_diagnostic(
                    "analysis-stopped", relative,
                    "Python analysis stopped after an earlier limit",
                    "Narrow the scan and address the earlier diagnostic."))
                continue
            if before["size"] > MAX_SOURCE:
                record["analysis"] = "incomplete"
                diagnostics.append(_diagnostic(
                    "source-limit", relative,
                    f"source is {before['size']} bytes; limit is {MAX_SOURCE}",
                    "Split the source or inspect a narrower set of files."))
                continue
            if total_bytes + before["size"] > MAX_TOTAL_READ:
                record["analysis"] = "incomplete"
                diagnostics.append(_diagnostic(
                    "total-read-limit", relative,
                    f"reading this file would exceed {MAX_TOTAL_READ} bytes",
                    "Narrow the filesystem root; the limit is fixed for this scan."))
                parsing_open = False
                continue
            remaining_time = deadline - time.monotonic()
            if remaining_time <= 0:
                record["analysis"] = "incomplete"
                diagnostics.append(_diagnostic(
                    "parser-total-time-limit", relative,
                    f"parser time limit {parser_seconds:g} seconds reached",
                    "Narrow the filesystem root or reduce the Python source set."))
                parsing_open = False
                continue
            read_count = [0]
            try:
                data = filesystem.read_file(
                    folder_fd, before, MAX_TOTAL_READ - total_bytes, read_count)
            except (OverflowError, _WindowsLimit) as exc:
                record["analysis"] = "incomplete"
                code = "source-limit" if "per-file" in str(exc) else "total-read-limit"
                diagnostics.append(_diagnostic(
                    code, relative, str(exc),
                    "Narrow the filesystem root; the limit is fixed for this scan."))
                parsing_open = False
                continue
            except (OSError, _WindowsUnavailable) as exc:
                record["analysis"] = "incomplete"
                diagnostics.append(_diagnostic(
                    "file-read-or-race", relative, str(exc),
                    "Retry against a stable tree containing only regular files."))
                continue
            finally:
                total_bytes += read_count[0]
            digest = hashlib.sha256(data).hexdigest() if outline_mode or file_facts is not None else ""
            if outline_mode:
                source_batch.append((relative, data, digest))
                sources[relative] = {"digest": digest,
                                     "bytes": data, "symbols": [], "links": []}
            if record["language"] != "Python":
                continue
            timeout = min(PER_FILE_SECONDS, remaining_time)
            source = sources.get(relative)
            memory = parsed_sources.get(digest) if source else None
            cached = memory if memory is not None and data == memory["bytes"] else None
            key = None
            if file_facts is not None:
                key = _file_fact_key(fact_kind, digest, _PYTHON_FACTS_VERSION)
                if cached is None:
                    cached = file_facts.get(key)
            if (cached is not None and cached["nodes"] <= MAX_AST_NODES - total_nodes
                    and cached["definitions"] <= MAX_SYMBOLS - total_definitions):
                parsed, elapsed = cached, 0.0
            else:
                try:
                    parsed, elapsed = _parse_file(
                        data, MAX_AST_NODES - total_nodes,
                        MAX_SYMBOLS - total_definitions, timeout, outline_mode)
                except subprocess.TimeoutExpired:
                    elapsed = timeout
                    parsed = {"ok": False, "error": "parser-file-time-limit"}
                if key is not None and _valid_file_fact(fact_kind, parsed):
                    file_facts.setdefault(key, parsed)
            parser_time += elapsed
            result["budgets"]["parser_seconds"] = round(parser_time, 3)
            result["budgets"]["bytes_read"] = total_bytes
            if not parsed.get("ok"):
                code = parsed.get("error", "parser-worker-failed")
                if code == "ast-node-limit":
                    total_nodes += int(parsed.get("nodes", 0))
                if code == "symbol-limit":
                    total_definitions += int(parsed.get("definitions", 0))
                    total_nodes += int(parsed.get("nodes", 0))
                record["analysis"] = "incomplete"
                diagnostics.append(_diagnostic(
                    code, relative, parsed.get("message", code),
                    "Correct the source or narrow the scan; do not treat missing analysis as clean."))
                if code in ("parser-file-time-limit", "ast-node-limit",
                            "symbol-limit"):
                    parsing_open = code != "parser-file-time-limit"
                    if code in ("ast-node-limit", "symbol-limit"):
                        parsing_open = False
                continue
            nodes = int(parsed["nodes"])
            if source is not None:
                source.update(ok=True, symbols=parsed["symbols"], links=parsed.get("links", []),
                              nodes=nodes, definitions=parsed["definitions"])
                if memory is None:
                    parsed_sources[source["digest"]] = source
            total_nodes += nodes
            total_definitions += int(parsed["definitions"])
            result["budgets"]["ast_nodes"] = total_nodes
            for symbol in parsed["symbols"]:
                if symbol["kind"] == "function":
                    symbol_rows.append({**symbol, "path": relative})
            record["analysis"] = "parsed"
            record["public"] = [
                {key: symbol[key] for key in
                 ("name", "qualified_name", "kind", "line", "summary")}
                for symbol in parsed["symbols"]
                if symbol["public"]
            ]
    visit(root_fd, "")
    result["budgets"].update({
        "entries_seen": entries,
        "bytes_read": total_bytes,
        "ast_nodes": total_nodes,
        "symbols": total_definitions,
        "parser_seconds": round(parser_time, 3),
    })
    result["components"] = sorted(dirs_seen)
    result["files"] = records
    if outline_mode:
        remaining = max(0.0, deadline - time.monotonic())
        started = time.monotonic()
        readers = _reader_lines(source_batch, remaining, MAX_SYMBOLS - total_definitions, file_facts)
        result["budgets"]["parser_seconds"] = round(parser_time + time.monotonic() - started, 3)
        result["budgets"]["symbols"] += sum(len(row.get("kinds", {})) for row in readers["files"])
    if cache_dir is not None and len(file_facts) > saved_count:
        _write_file_facts(cache_dir, cache_source, filesystem, file_facts, args.get("planned"))
    if outline_mode:
        result.update(_outline_entries(sources, readers, diagnostics))
        if args.get("recommend"):
            result["recommendations"] = _recommendations(
                symbol_rows, result["outline"], result["shared_but_private"],
                {path: source["digest"] for path, source in sources.items()},
                args["command_started"] + result["budgets"]["command_seconds_limit"] - 5, diagnostics)
            result["budgets"]["comparisons"] = result["recommendations"]["comparisons"]
        if args.get("planned"):
            planned, error = _planned_lines(args["planned"])
            if error:
                diagnostics.append(_diagnostic("plan-read", args["planned"], error,
                                               "Use a readable regular plan file without linked path parts."))
            elif not planned:
                diagnostics.append(_diagnostic("planned-symbols-missing", args["planned"],
                                               "No planned symbols table was found.",
                                               "Add a Planned symbols table with Symbol and Job columns."))
            result["planned"] = [{**row, "leads": _word_lead(row["symbol"] + " " + row["job"], result["outline"])}
                                 for row in planned]
    result["diagnostics"].extend(
        _diagnostic("changed-path-missing", path,
                    "requested changed path was not found as a contained regular file",
                    "Pass a root-relative regular file path present in the scanned tree; "
                    "a file under an omitted separate tree (see omissions) is scanned only "
                    "when that tree is named as --root.")
        for path in sorted(wanted - found_wanted)
    )
    if args["release"] or wanted:
        focal = [row for row in symbol_rows
                 if args["release"] or row["path"] in wanted]
        result["neighbors"], result["sampling"] = _neighbors(
            symbol_rows, focal, args["release"])
        result["budgets"]["comparisons"] = result["sampling"]["compared"]
    result["status"] = "incomplete" if any(d["code"] != "planned-symbols-missing" for d in result["diagnostics"]) else "complete"
    def escape(value):
        if isinstance(value, str):
            return _escape_field(value)
        if isinstance(value, list):
            return [escape(item) for item in value]
        if isinstance(value, dict):
            return {key: escape(item) for key, item in value.items()}
        return value
    result = escape(result)
    return result


def _counter_similarity(left: dict[str, int], right: dict[str, int]) -> float:
    keys = left.keys() | right.keys()
    denom = sum(max(left.get(key, 0), right.get(key, 0)) for key in keys)
    if not denom:
        return 1.0
    return sum(min(left.get(key, 0), right.get(key, 0)) for key in keys) / denom


def _name_similarity(left: list[str], right: list[str]) -> float:
    a, b = set(left), set(right)
    union = a | b
    return len(a & b) / len(union) if union else 1.0


def _similarity(left: dict[str, Any], right: dict[str, Any]) -> float:
    shape = _counter_similarity(left["shape"], right["shape"])
    names = _name_similarity(left["names"], right["names"])
    return 0.7 * shape + 0.3 * names


def _neighbors(all_symbols: list[dict[str, Any]], focal: list[dict[str, Any]],
               release: bool) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows = sorted(all_symbols, key=lambda row: (row["path"], row["line"], row["name"]))
    positions = {id(row): index for index, row in enumerate(rows)}
    focal = sorted(focal, key=lambda row: (row["path"], row["line"], row["name"]))
    candidate_count = max(0, len(rows) - 1)
    total = (len(rows) * (len(rows) - 1) // 2 if release else
             len(focal) * candidate_count)
    budget = min(total, MAX_COMPARISONS)
    ranked: dict[int, list[tuple[float, dict[str, Any]]]] = collections.defaultdict(list)

    def keep(index: int, score: float, other: dict[str, Any]) -> None:
        choices = ranked[index]
        choices.append((score, other))
        choices.sort(key=lambda pair: (
            -pair[0], pair[1]["path"], pair[1]["line"], pair[1]["name"]))
        del choices[5:]

    comparisons = 0
    if release:
        # Evenly sample the lexicographically ordered unordered-pair population.
        total_pairs = total
        if budget:
            for sample in range(budget):
                pair_index = (sample * (total_pairs - 1) // (budget - 1)
                              if budget > 1 else 0)
                low, high = 0, len(rows) - 1
                while low < high:
                    mid = (low + high + 1) // 2
                    prefix = mid * (2 * len(rows) - mid - 1) // 2
                    if prefix <= pair_index:
                        low = mid
                    else:
                        high = mid - 1
                i = low
                prefix = i * (2 * len(rows) - i - 1) // 2
                j = i + 1 + (pair_index - prefix)
                score = _similarity(rows[i], rows[j])
                keep(i, score, rows[j])
                keep(j, score, rows[i])
                comparisons += 1
    elif focal:
        per_focus = budget // len(focal)
        extra = budget % len(focal)
        for focus_index, item in enumerate(focal):
            i = positions[id(item)]
            quota = min(candidate_count, per_focus + (focus_index < extra))
            if not quota:
                continue
            for sample in range(quota):
                candidate_index = (sample * (candidate_count - 1) // (quota - 1)
                                   if quota > 1 else 0)
                other_index = candidate_index if candidate_index < i else candidate_index + 1
                other = rows[other_index]
                score = _similarity(item, other)
                keep(i, score, other)
                comparisons += 1
    neighbor_rows: list[dict[str, Any]] = []
    focus_rows = rows if release else focal
    for item in focus_rows:
        index = positions[id(item)]
        ranked_items = sorted(
            ranked.get(index, []),
            key=lambda pair: (-pair[0], pair[1]["path"], pair[1]["line"], pair[1]["name"]),
        )[:5]
        neighbor_rows.append({
            "function": {key: item[key] for key in
                         ("path", "line", "qualified_name", "kind")},
            "neighbors": [
                {"score": round(score, 4), "path": other["path"],
                 "line": other["line"], "qualified_name": other["qualified_name"],
                 "kind": other["kind"]}
                for score, other in ranked_items
            ],
        })
    return neighbor_rows, {
        "algorithm": "evenly spaced deterministic sampling over sorted pair population; "
                     "score=0.7 multiset Jaccard of AST-node types + 0.3 Jaccard of lowercase "
                     "snake/camel identifier tokens",
        "population": total,
        "compared": comparisons,
        "unsampled": max(0, total - comparisons),
        "truncated": total > comparisons,
    }


def scan_worker() -> int:
    """Promises:
    - Walk the root named in the JSON argument without writing to scanned source
      paths, and emit one JSON document.
    - Report incomplete analysis when the source walk cannot finish within its
      limits, and return 0 only for a complete scan.
    - Return a nonzero status, with a diagnostic in the result and no walk, when
      secure traversal is unavailable or the root cannot be opened.
    """
    args = json.loads(sys.argv[2])
    root_name = os.path.abspath(args["root"])
    result = _empty_result(root_name, "filesystem", cache_requested=bool(args.get("cache_dir")))
    try:
        kernel = _kernel()
    except RuntimeError as exc:  # the session kernel folder is missing or linked
        result["diagnostics"].append(_diagnostic(
            "secure-traversal-unavailable", root_name, str(exc),
            "Run from a Cairn tools folder that holds a real _session/ folder."))
        return _write_result(result, 1)
    if os.name == "nt":
        global _WINDOWS_WORKER_JOB
        try:
            api = _WindowsAPI()
            _WINDOWS_WORKER_JOB = api.install_worker_job()
        except _WindowsUnavailable as exc:
            result["diagnostics"].append(_diagnostic(
                "secure-traversal-unavailable", root_name, str(exc),
                "Use 64-bit Python on a local NTFS volume with the required system APIs."))
            return _write_result(result, 1)
        try:
            root_handles, _filesystem = api.admit_root(root_name)
        except _WindowsUnavailable as exc:
            result["diagnostics"].append(_diagnostic(
                "root-open", root_name, str(exc),
                "Use an existing local NTFS directory reached through a plain drive path."))
            return _write_result(result, 2)
        try:
            result = _walk(root_handles[-1], root_name, args,
                           _WindowsFilesystem(api))
        finally:
            for handle in reversed(root_handles):
                api.close(handle)
        return _write_result(result, 1 if result["status"] == "incomplete" else 0)
    if not kernel.DIR_FD_WALK:
        result["diagnostics"].append(_diagnostic(
            "secure-traversal-unavailable", root_name,
            "this platform lacks descriptor-relative no-follow directory traversal",
            "Run on a platform with openat-style O_NOFOLLOW traversal; no weaker fallback is used."))
        return _write_result(result, 1)
    opened = contextlib.ExitStack()
    try:
        root_fd = opened.enter_context(kernel.open_directory(root_name))
    except OSError as exc:
        result["diagnostics"].append(_diagnostic(
            "root-open", root_name, str(exc),
            "Use an existing directory whose path contains no links or reparse points."))
        return _write_result(result, 2)
    with opened:
        result = _walk(root_fd, root_name, args)
    return _write_result(result, 1 if result["status"] == "incomplete" else 0)


def _supervise_scan(args: dict[str, Any]) -> int:
    started = time.monotonic()
    failure = _empty_result(os.path.abspath(args["root"]), "filesystem",
                            cache_requested=bool(args.get("cache_dir")))
    if args.get("create_cache_dir"):
        failure["revision_note"] = "not read: Git was used only to locate the cache"
    command_seconds = failure["budgets"]["command_seconds_limit"]
    args = {**args, "command_started": started}
    command = [sys.executable, "-I", os.path.abspath(__file__),
               _WORKER_SCAN, json.dumps(args, ensure_ascii=True)]
    kwargs: dict[str, Any] = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "env": {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
    }
    if os.name == "posix":
        kwargs["start_new_session"] = True
    process = subprocess.Popen(command, **kwargs)
    try:
        stdout, stderr = process.communicate(timeout=command_seconds)
    except subprocess.TimeoutExpired:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
        process.communicate()
        failure["budgets"]["command_seconds"] = round(
            time.monotonic() - started, 3)
        failure["diagnostics"].append(_diagnostic(
            "command-time-limit", failure["root"],
            f"complete command exceeded {command_seconds:g} seconds",
            "Narrow the filesystem root; the limit is fixed for this scan."))
        return _write_result(failure, 1)
    if stdout:
        elapsed = time.monotonic() - started
        try:
            result = json.loads(stdout.decode("ascii"))
        except (UnicodeError, json.JSONDecodeError):
            failure["diagnostics"].append(_diagnostic(
                "collector-worker-failed", failure["root"],
                "worker returned invalid JSON",
                "Retry with the canonical Python interpreter and a readable root."))
            return _write_result(failure, 2)
        result["budgets"]["command_seconds"] = round(elapsed, 3)
        result["revision_note"] = failure["revision_note"]
        return _write_result(result, process.returncode or 0)
    failure["diagnostics"].append(_diagnostic(
        "collector-worker-failed", failure["root"],
        stderr.decode("ascii", "backslashreplace")[:500],
        "Retry with the canonical Python interpreter and a readable root."))
    return _write_result(failure, 2)


def _changed_paths(paths: list[str]) -> tuple[list[str], list[str]]:
    accepted: list[str] = []
    rejected: list[str] = []
    for raw in paths:
        path = PurePosixPath(raw)
        if (path.is_absolute() or not path.parts
                or any(part in ("", ".", "..") for part in path.parts)
                or "\\" in raw):
            rejected.append(raw)
        else:
            accepted.append(path.as_posix())
    return accepted, rejected


def main(argv: list[str] | None = None) -> int:
    """Promises:
    - Under isolated Python, emit bounded JSON with source analysis and any
      requested reuse leads, without importing or executing scanned files.
    - Load language readers only from the tool's own installation.
    - Save and reuse matching valid per-file facts in the Git common directory
      by default or in the caller's directory with ``--cache-dir``. Keep the
      cache outside the source walk and scan normally if it is unusable.
    - Allow 60 seconds of parsing when the cache directory is admitted, and
      up to 90 seconds for a command with a cache location. Without a cache
      location, allow 30 seconds of parsing and 60 for the command.
    - Preserve the plan input named by ``--planned``, including when it points
      to the same file as the cache.
    - Report unsafe or unsupported traversal and analysis limits as incomplete.
    """
    if len(sys.argv) > 1 and sys.argv[1] == _WORKER_PARSE:
        return _parse_source_worker()
    if len(sys.argv) > 1 and sys.argv[1] == _WORKER_SCAN:
        return scan_worker()
    if len(sys.argv) > 1 and sys.argv[1] == _WORKER_READERS:
        return _reader_worker()
    parser = argparse.ArgumentParser(
        prog="code_map", description="Bounded filesystem map and reuse leads.")
    parser.add_argument("--root", default=".", help="filesystem root to inspect")
    parser.add_argument("--cache-dir", metavar="DIR",
                        help="override the shared Git cache with an existing directory outside scanned sources")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--changed", action="append", default=[], metavar="PATH",
                      help="root-relative changed Python file; repeat as needed")
    mode.add_argument("--release", action="store_true",
                      help="compare the whole tree using the bounded pair sample")
    mode.add_argument("--outline", action="store_true", help="list public definitions")
    mode.add_argument("--planned", metavar="PLAN", help="compare a plan's symbol table")
    mode.add_argument("--recommend", action="store_true", help="group reuse leads by folder")
    args = parser.parse_args(argv)
    changed, rejected = _changed_paths(args.changed)
    root = os.path.abspath(args.root)
    if rejected:
        result = _empty_result(root, "changed")
        result["diagnostics"].extend(
            _diagnostic("invalid-changed-path", path,
                        "changed paths must be root-relative and contain no parent traversal",
                        "Pass a regular file path relative to --root.")
            for path in rejected
        )
        return _write_result(result, 2)
    default_cache = _default_cache_directory(Path(root)) if args.cache_dir is None else None
    packed = {"root": root, "changed": changed, "release": bool(args.release),
              "outline": bool(args.outline), "planned": os.path.abspath(args.planned) if args.planned else None,
              "recommend": bool(args.recommend),
              "cache_dir": str(default_cache) if default_cache is not None else args.cache_dir,
              "create_cache_dir": default_cache is not None}
    return _supervise_scan(packed)


if __name__ == "__main__":
    raise SystemExit(main())
