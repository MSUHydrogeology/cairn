# SPDX-License-Identifier: MIT
"""Code Map command and worker dispatch."""
from __future__ import annotations

import sys
import argparse
import json
import os
import time
from pathlib import Path, PurePosixPath
from typing import Any

from . import facts, launcher, session


def _supervise_scan(args: dict[str, Any], *, discover: bool = False) -> int:
    started = time.monotonic()
    failure = launcher.empty_result(os.path.abspath(args["root"]), "discover" if discover else "filesystem",
                            cache_requested=bool(args.get("cache_dir")))
    if args.get("create_cache_dir"):
        failure["revision_note"] = "not read: Git was used only to locate the cache"
    command_seconds = failure["budgets"]["command_seconds_limit"]
    args = {**args, "command_started": started}
    worker = launcher._WORKER_DISCOVER if discover else launcher._WORKER_SCAN
    command = [sys.executable, "-I", launcher._LAUNCHER, worker,
               json.dumps(args, ensure_ascii=True)]
    try:
        process = session.bounded_service("process").run(
            command, {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}, None,
            command_seconds)
    except (OSError, RuntimeError) as exc:
        failure["diagnostics"].append(launcher.diagnostic(
            "secure-traversal-unavailable", failure["root"], str(exc),
            "Use a supported Python interpreter with process supervision."))
        return launcher.write_result(failure, 1)
    if process.reason == "timeout":
        failure["budgets"]["command_seconds"] = round(
            time.monotonic() - started, 3)
        failure["diagnostics"].append(launcher.diagnostic(
            "command-time-limit", failure["root"],
            f"complete command exceeded {command_seconds:g} seconds",
            "Narrow the filesystem root; the limit is fixed for this scan."))
        return launcher.write_result(failure, 1)
    stdout, stderr = process.stdout, process.stderr
    if process.state != "completed":
        stdout = b""
        stderr = str(process.reason).encode("ascii", "replace")
    if stdout:
        elapsed = time.monotonic() - started
        try:
            result = json.loads(stdout.decode("ascii"))
        except (UnicodeError, json.JSONDecodeError):
            failure["diagnostics"].append(launcher.diagnostic(
                "collector-worker-failed", failure["root"],
                "worker returned invalid JSON",
                "Retry with the canonical Python interpreter and a readable root."))
            return launcher.write_result(failure, 2)
        result["budgets"]["command_seconds"] = round(elapsed, 3)
        result["revision_note"] = failure["revision_note"]
        return launcher.write_result(result, process.returncode or 0)
    failure["diagnostics"].append(launcher.diagnostic(
        "collector-worker-failed", failure["root"],
        stderr.decode("ascii", "backslashreplace")[:500],
        "Retry with the canonical Python interpreter and a readable root."))
    return launcher.write_result(failure, 2)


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
    - Run a bounded map of the named root in the requested mode.
    - Refuse changed paths starting with a slash or containing a parent step (`..`).
    """
    parser = argparse.ArgumentParser(
        prog="architecture map", description="Bounded filesystem map and reuse leads.")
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
        result = launcher.empty_result(root, "changed")
        result["diagnostics"].extend(
            launcher.diagnostic("invalid-changed-path", path,
                        "changed paths must be root-relative and contain no parent traversal",
                        "Pass a regular file path relative to --root.")
            for path in rejected
        )
        return launcher.write_result(result, 2)
    default_cache = facts.default_cache_directory(Path(root)) if args.cache_dir is None else None
    packed = {"root": root, "changed": changed, "release": bool(args.release),
              "outline": bool(args.outline), "planned": os.path.abspath(args.planned) if args.planned else None,
              "recommend": bool(args.recommend),
              "cache_dir": str(default_cache) if default_cache is not None else args.cache_dir,
              "create_cache_dir": default_cache is not None}
    return _supervise_scan(packed)


def run_discovery(root: str) -> int:
    """Promises:
    - Run the bounded discovery worker without locating or opening a cache.
    """
    return _supervise_scan({"root": os.path.abspath(root), "changed": [], "release": False},
                           discover=True)
