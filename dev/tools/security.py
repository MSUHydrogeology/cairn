#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Select one installed Cairn security command."""

from __future__ import annotations

import hashlib
import json
import os
import runpy
import stat
import sys
import tempfile
from pathlib import Path

def _tool_dir():
    """Resolve the checkout root while keeping tool paths below it lexical."""
    location = Path(os.path.abspath(__file__)).parent
    for suffix in (("dev", "tools"), ("templates", "modules", "team-gated")):
        if location.parts[-len(suffix):] == suffix:
            root = Path(*location.parts[:-len(suffix)]).resolve()
            return root.joinpath(*suffix)
    return location


_TOOL_DIR = _tool_dir()
_CORE = ("__init__.py", "loading.py")
_SOURCE_LIMIT = 1024 * 1024
_LOCK_LIMIT = 16 * 1024 * 1024
_COMMANDS = {
    "content": "_security/content/__init__.py",
    "sweep": "_security/sweep/__init__.py",
    "audit": "_security/audit/__init__.py",
    "api": "_security/network/api.py",
    "web": "_security/network/web.py",
    "verify": "_security/verify/__init__.py",
}


def _read_bootstrap(path, limit=_SOURCE_LIMIT):
    """Read the fixed bootstrap path before startup's helpers are available."""
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_size > limit
            or path.resolve(strict=True) != path):
        raise OSError("security input is missing, redirected or too large")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags | getattr(os, "O_BINARY", 0)), "rb") as source:
        opened = os.fstat(source.fileno())
        if not os.path.samestat(before, opened):
            raise OSError("security input changed during startup")
        data = source.read(limit + 1)
        after_read = os.fstat(source.fileno())
    after = path.lstat()
    # Windows reports creation time through the path and change time
    # through the open handle. Compare each clock with itself.
    if (len(data) != before.st_size
            or before.st_ctime_ns != after.st_ctime_ns
            or opened.st_ctime_ns != after_read.st_ctime_ns
            or path.resolve(strict=True) != path
            or any(not os.path.samestat(before, current)
                   or current.st_size != before.st_size
                   or current.st_mtime_ns != before.st_mtime_ns
                   or (os.name != "nt" and current.st_ctime_ns != before.st_ctime_ns)
                   or (os.name == "nt" and getattr(current, "st_birthtime_ns", None)
                       != getattr(before, "st_birthtime_ns", None))
                   for current in (opened, after_read, after))):
        raise OSError("security input changed during startup")
    return data


def _audit_records(root):
    """Read the audit's installed authority before loading its code."""
    raw = _read_bootstrap(root / "dev/.cairn/cairn-lock.yml", _LOCK_LIMIT)
    brace = raw.find(b"{")
    if brace < 0:
        raise ValueError("invalid audit lock")
    records = {}
    for entry in json.loads(raw[brace:])["files"]:
        name = entry["dst"]
        records[name] = None if name in records else entry.get("hash")
    return records


def _startup(command):
    """Load the startup helper and command core from the selected source authority."""
    verified = globals().get("__cairn_security_sources__")
    kernel_dir = _TOOL_DIR
    template = _TOOL_DIR.parts[-3:] == ("templates", "modules", "team-gated")
    if template:
        kernel_dir = Path(os.path.abspath(_TOOL_DIR / "../../skills/_lib"))
    startup_path = kernel_dir / "tool_startup.py"
    core_dir = _TOOL_DIR / "_security/core"
    audit_records = None
    if verified is not None:
        startup_source = verified["dev/tools/tool_startup.py"]
        core_sources = {name: verified["dev/tools/_security/core/" + name] for name in _CORE}
    else:
        startup_source = _read_bootstrap(startup_path)
        if command == "audit" and not template:
            # Audit checks its dependencies before import, then performs its
            # usual full installed-apparatus check before scanning.
            root = Path(os.path.abspath(_TOOL_DIR / "../.."))
            audit_records = _audit_records(root)
            for path, data in ((startup_path, startup_source),
                               (_TOOL_DIR / "security.py", _read_bootstrap(_TOOL_DIR / "security.py"))):
                name = path.relative_to(root).as_posix()
                if audit_records.get(name) != "sha256:" + hashlib.sha256(data).hexdigest():
                    raise ValueError("changed audit bootstrap")
    # Bootstrap the shared byte loader from a private copy of the captured
    # helper. Resolve project paths from its original, checked location.
    with tempfile.TemporaryDirectory(prefix="cairn-security-startup-") as folder:
        helper = Path(folder) / "tool_startup.py"
        helper.write_bytes(startup_source)
        startup = runpy.run_path(
            str(helper), init_globals={"__cairn_startup_file__": str(startup_path)})
    if verified is None:
        core_sources = {}
        for name in _CORE:
            path = core_dir / name
            data = startup["read_source"](path, _SOURCE_LIMIT)
            if audit_records is not None:
                rel = path.relative_to(root).as_posix()
                if audit_records.get(rel) != "sha256:" + hashlib.sha256(data).hexdigest():
                    raise ValueError("changed audit bootstrap")
            core_sources[name] = data
    core = startup["load_source_package"](
        "_cairn_security_core", core_dir, core_sources, startup_source=startup_source,
        attrs={"__cairn_startup_api__": startup})
    return core, verified, audit_records, startup_source


def main(argv: list[str] | None = None) -> int:
    """Promises:
    - List installed commands without executing them.
    - Pass the unchanged argument tail to the one selected command and
      return its status. Refuse an incomplete installation.
    """
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in {"-h", "--help"}:
        names = [name for name, path in _COMMANDS.items() if (_TOOL_DIR / path).is_file()]
        print("usage: security.py {" + ",".join(names) + "} ...")
        return 0 if args else 2
    command, *tail = args
    if command not in _COMMANDS:
        print("security.py: unknown command. Run security.py --help.", file=sys.stderr)
        return 2
    try:
        core, verified, audit_records, startup_source = _startup(command)
        return core.dispatch(command, tail, _TOOL_DIR, verified, audit_records, startup_source)
    except (KeyError, OSError, RuntimeError, TypeError, ValueError, SyntaxError, ImportError):
        if command in {"api", "web"}:
            print("cairn-security-result: DEGRADED\n  engine_incomplete:member_absent")
        elif command == "verify":
            # Prepare the same failure receipt even when the verifier cannot load.
            detail = "required verification sources were missing, redirected or changed"
            print("DEGRADED: 1 capability leg(s) evaluated")
            print(f"  [DEGRADED] None: {detail}")
            print(json.dumps({
                "schema": "cairn.security_verification.dispatcher/v1",
                "status": "evaluated", "ok": False, "aggregate": "DEGRADED",
                "evidence_count": 1, "reason": "",
                "legs": [{"module_id": None, "aggregate": 20, "aggregate_label": "DEGRADED",
                          "detail": detail, "evidence_mode": None, "child_launched": False,
                          "runner_digest": None, "policy": None}],
            }, sort_keys=True))
        elif command == "audit":
            print("[preflight] DEGRADED -- security command sources did not pass verification",
                  file=sys.stderr)
            print("preflight: DEGRADED (fail-closed; no passes ran)")
        else:
            print("security.py: required command files were missing, changed or could not load.",
                  file=sys.stderr)
        return 20


if __name__ == "__main__":
    raise SystemExit(main())
