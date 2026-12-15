#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded Code Map and Consumer commands for the optional architecture module.

The collector never imports or executes inspected files. Language readers load
only from the tool's own installation, not from the inspected root. It uses descriptor-
relative no-follow traversal on POSIX and a handle-relative backend for local
NTFS roots on 64-bit Windows; unsupported systems receive an explicit
incomplete result. The installed package owns traversal, analysis and saved file facts.
"""
from __future__ import annotations

import sys

if not sys.flags.isolated:
    sys.stderr.write("architecture: run with the trusted Python runtime in -I mode\n")
    raise SystemExit(2)

sys.dont_write_bytecode = True

import argparse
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
_PYTHON_FACTS_VERSION = 2
_READER_FACTS_VERSION = 2
_PROJECT_SETTINGS_LIMIT = 64 * 1024
_READER_CONFIG = {"plugins": {name: {} for name in (
    "matlab", "javascript", "julia", "rust", "r", "c", "cpp", "fortran", "java")},
    "testsPrefix": "tests/", "rootFiles": [], "packagePrefix": "",
    "packageName": "", "kinds": {}, "pythonpath": [], "includeRoots": ["include"]}
_WORKER_SCAN = "--_scan-worker"
_WORKER_DISCOVER = "--_discover-worker"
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
_MEMBERS = ("filesystem", "facts", "analysis", "scan", "cli")


@functools.cache
def _load(members: tuple[str, ...] = _MEMBERS, *, consumer: str | None = None):
    """Read the fixed components before running their checked source bytes."""
    kernel_dir = _TOOL_DIR
    if _TOOL_DIR.parts[-3:] == ("templates", "modules", "team-gated"):
        kernel_dir = Path(os.path.abspath(_TOOL_DIR / "../../skills/_lib"))
    helper = kernel_dir / "tool_startup.py"
    if not helper.is_file() or helper.resolve() != helper:
        raise OSError("installed startup helper is missing or redirected")

    startup = runpy.run_path(str(helper))
    suffix = hashlib.sha256(os.fsencode(_TOOL_DIR)).hexdigest()[:12]
    prefix = "_cairn_architecture_" + suffix
    section = consumer or ("map" if members == _MEMBERS else "analysis")
    namespace = prefix + "_" + section
    session = startup["load_package"](kernel_dir, "_session", prefix + "_session")
    folder = _TOOL_DIR / "_architecture"
    packages = {"": folder / "__init__.py"}
    sections = {}
    if members:
        packages[".code_map"] = folder / "code_map" / "__init__.py"
        sections.update((f".code_map.{name}", folder / "code_map" / (name + ".py"))
                        for name in members)
    if consumer:
        packages[".consumer"] = folder / "consumer" / "__init__.py"
        sections[f".consumer.{consumer}"] = folder / "consumer" / (consumer + ".py")
    components = {**packages, **sections}
    sources = {name: startup["read_source"](path, MAX_SOURCE, root=_TOOL_DIR)
               for name, path in components.items()}
    load_source = startup["load_source"]
    files = session.bounded_service("files")
    check_attrs = {"files": files}
    if consumer == "checks":
        check_attrs["git_read"] = session.load_git_read_helper()
        path = _TOOL_DIR / "_prose" / "markdown.py"
        source = startup["read_source"](path, MAX_SOURCE, root=_TOOL_DIR)
        check_attrs["markdown_links"] = load_source(namespace + "_markdown_links", path, source)
    attrs = {
        ".code_map": {"launcher": sys.modules[__name__], "session": session, "startup": startup, "files": files},
        ".consumer.checks": check_attrs,
    }
    try:
        for name, path in components.items():
            loaded = load_source(
                namespace + name, path, sources[name], register=True,
                attrs=attrs.get(name),
            )
            if name in packages:
                loaded.__path__.clear()
            if name:
                parent, _, member = (namespace + name).rpartition(".")
                setattr(sys.modules[parent], member, loaded)
    except BaseException:
        for name in components:
            sys.modules.pop(namespace + name, None)
        raise
    return sys.modules[namespace]


def _startup_failure(argv: list[str], mode: str = "filesystem") -> int:
    root = "."
    for index, value in enumerate(argv):
        if value == "--root" and index + 1 < len(argv):
            root = argv[index + 1]
        elif value.startswith("--root="):
            root = value.partition("=")[2]
    result = empty_result(os.path.abspath(root), mode)
    result["diagnostics"].append(diagnostic(
        "secure-traversal-unavailable", "",
        "an installed Architecture component is unavailable",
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
    - Run Consumer discovery on freshly read bounded Python facts. Report
      direct caller evidence and candidates for inspection.
    - Run the Consumer check with checked installed readers and refuse missing
      or redirected components.
    """
    argv = sys.argv[1:] if argv is None else argv
    command = argv[0] if argv else None
    if command == "consumer":
        return _consumer(argv[1:])
    if command not in {"map", _WORKER_SCAN, _WORKER_DISCOVER, _WORKER_PARSE, _WORKER_READERS}:
        parser = argparse.ArgumentParser(prog="architecture", description="Code Map and Consumer.")
        parser.add_argument("command", choices=("map", "consumer"))
        parser.parse_args(argv)
    analysis_only = command in {_WORKER_PARSE, _WORKER_READERS}
    discovery = command == _WORKER_DISCOVER
    try:
        package = _load(("analysis",) if analysis_only else _MEMBERS,
                        consumer="discovery" if discovery else None)
    except Exception:
        return _startup_failure(argv, "discover" if discovery else "filesystem")
    code_map = package.code_map
    if command == _WORKER_PARSE:
        return code_map.analysis.parse_source_worker()
    if command == _WORKER_READERS:
        return code_map.analysis.reader_worker()
    if command == _WORKER_DISCOVER:
        return code_map.scan.scan_worker(discovery=package.consumer.discovery)
    if command == _WORKER_SCAN:
        return code_map.scan.scan_worker()
    return code_map.cli.main(argv[1:])


def _consumer(argv: list[str]) -> int:
    if argv[:1] == ["check"]:
        try:
            checks = _load((), consumer="checks").consumer.checks
        except Exception:
            sys.stderr.write(
                "Consumer check is incomplete. Repair the installed Architecture components.\n")
            return 2
        return checks.main(argv[1:])
    parser = argparse.ArgumentParser(prog="architecture consumer")
    commands = parser.add_subparsers(dest="command", required=True)
    discover = commands.add_parser("discover", help="find private Python definitions for inspection")
    discover.add_argument("--root", default=".", help="filesystem root to inspect")
    commands.add_parser("check", help="check a committed Consumer comparison")
    args = parser.parse_args(argv)
    try:
        code_map = _load(consumer="discovery").code_map
    except Exception:
        return _startup_failure(argv, "discover")
    return code_map.cli.run_discovery(args.root)


if __name__ == "__main__":
    raise SystemExit(main())
