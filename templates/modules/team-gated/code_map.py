#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded, read-only filesystem map for the optional architecture module.

The collector never imports or executes inspected files. Language readers load
only from the tool's own installation, not from the inspected root. It uses descriptor-
relative no-follow traversal on POSIX and a handle-relative backend for local
NTFS roots on 64-bit Windows; unsupported systems receive an explicit
incomplete result. The installed package owns traversal, analysis and saved file facts.
"""
from __future__ import annotations

import sys

if not sys.flags.isolated:
    sys.stderr.write("code_map: run with the trusted Python runtime in -I mode\n")
    raise SystemExit(2)

import functools
import hashlib
import json
import os
import runpy
from pathlib import Path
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


def json_bytes(value: Any) -> bytes:
    """Promises:
    - Encode one deterministic ASCII JSON record followed by a newline.
    """
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("ascii")


def write_result(result: dict[str, Any], exit_code: int = 0) -> int:
    """Promises:
    - Write one ASCII JSON result to stdout and return its requested exit status.
    """
    sys.stdout.buffer.write(json_bytes(result))
    sys.stdout.buffer.flush()
    return exit_code


def diagnostic(code: str, path: str, message: str, remedy: str) -> dict[str, str]:
    """Promises:
    - Return the diagnostic fields consumed by the CLI and workers.
    """
    return {"code": code, "path": path, "message": message, "remedy": remedy}


def empty_result(root: str, mode: str, *, cache_requested: bool = False) -> dict[str, Any]:
    """Promises:
    - Create the bounded CLI result envelope for a scan or a startup refusal.
    """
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


_LAUNCHER = os.path.abspath(__file__)
_TOOL_DIR = Path(_LAUNCHER).parent
_MEMBERS = ("__init__", "filesystem", "facts", "analysis", "scan", "cli")


@functools.cache
def _load(members: tuple[str, ...] = _MEMBERS):
    """Read and execute just the named modules from this installation."""
    helper = _TOOL_DIR / "tool_startup.py"
    kernel_dir = _TOOL_DIR
    if not helper.is_file():
        templates = next((parent for parent in _TOOL_DIR.parents if parent.name == "templates"), None)
        if templates is None:
            raise OSError("installed startup helper is missing")
        kernel_dir = templates / "skills" / "_lib"
        helper = kernel_dir / "tool_startup.py"
    if not helper.is_file() or helper.is_symlink():
        raise OSError("installed startup helper is missing or redirected")

    startup = runpy.run_path(str(helper))
    suffix = hashlib.sha256(os.fsencode(_TOOL_DIR)).hexdigest()[:12]
    session = startup["load_package"](kernel_dir, "_session", "_cairn_code_map_session_" + suffix)
    package_name = "_cairn_code_map_" + suffix
    folder = _TOOL_DIR / "_code_map"
    paths = {member: folder / (member + ".py") for member in members}
    sources = {member: session.read_regular_bytes(path, MAX_SOURCE, root=_TOOL_DIR)
               for member, path in paths.items()}
    load_source = startup["load_source"]
    try:
        package = load_source(
            package_name, paths["__init__"], sources["__init__"], register=True,
            attrs={"launcher": sys.modules[__name__], "session": session, "startup": startup},
        )
        package.__path__.clear()
        for member in members[1:]:
            loaded = load_source(f"{package_name}.{member}", paths[member], sources[member], register=True)
            setattr(package, member, loaded)
    except BaseException:
        sys.modules.pop(package_name, None)
        for member in members[1:]:
            sys.modules.pop(f"{package_name}.{member}", None)
        raise
    return package


def _startup_failure(argv: list[str]) -> int:
    root = "."
    for index, value in enumerate(argv):
        if value == "--root" and index + 1 < len(argv):
            root = argv[index + 1]
        elif value.startswith("--root="):
            root = value.partition("=")[2]
    result = empty_result(os.path.abspath(root), "filesystem")
    result["diagnostics"].append(diagnostic(
        "secure-traversal-unavailable", "",
        "an installed Code Map component is unavailable",
        "Repair the architecture-review module and its installed tools."))
    return write_result(result, 1)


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
    worker = sys.argv[1] if len(sys.argv) > 1 else None
    analysis_only = worker in {_WORKER_PARSE, _WORKER_READERS}
    try:
        package = _load(("__init__", "analysis") if analysis_only else _MEMBERS)
    except Exception:
        return _startup_failure(sys.argv[1:] if argv is None else argv)
    if worker == _WORKER_PARSE:
        return package.analysis.parse_source_worker()
    if worker == _WORKER_READERS:
        return package.analysis.reader_worker()
    return package.cli.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
