#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run an installed Cairn prose check, comparison or explicit edit."""

from __future__ import annotations

import argparse
import json
import os
import re
import runpy
import sys
from pathlib import Path
from uuid import uuid4


_TOOL_DIR = Path(os.path.abspath(__file__)).parent
_SOURCE_LIMIT = 1024 * 1024
_LOCK_LIMIT = 16 * 1024 * 1024
_CLAIMS_COMMAND = "python dev/tools/prose.py claims"
# Reserve the exact opening keyword, including an attempt missing its colon.
_COUNT_MARKER = re.compile(r"<!--\s*verify(?=-->|[^\w-]|\Z)")
_COMMAND_FILES = {
    "claims": ("claims",),
    "counts": ("measurements", "counts"),
    "links": ("tracked", "markdown", "links"),
    "snippets": ("tracked", "snippets"),
    "diff": ("diff",),
    "replace": ("diff", "replace"),
}
_BIND_ERRORS = (ImportError, OSError, RuntimeError, SyntaxError, ValueError)


def _runtime():
    """Bind the established startup and Session helpers for this delivery."""
    kernel_dir = _TOOL_DIR
    if _TOOL_DIR.parts[-3:] == ("templates", "modules", "team-gated"):
        kernel_dir = Path(os.path.abspath(_TOOL_DIR / "../../skills/_lib"))
    helper = kernel_dir / "tool_startup.py"
    if not helper.is_file() or helper.resolve() != helper:
        raise OSError("installed tool_startup.py is missing or redirected")
    startup = runpy.run_path(str(helper))
    session = startup["load_package"](kernel_dir, "_session", "_cairn_prose_session_" + uuid4().hex)
    return startup, session


def _load_command(command, startup, session):
    """Capture the selected files, then pass their loaded dependencies directly."""
    folder = _TOOL_DIR / "_prose"
    members = _COMMAND_FILES[command]
    sources = {}
    for name in ("__init__", *members):
        path = folder / (name + ".py")
        try:
            source = startup["read_source"](path, _SOURCE_LIMIT, root=_TOOL_DIR)
        except OSError as exc:
            raise OSError(f"{path.name}: {exc}") from exc
        if name != "__init__":
            sources[name] = source
    repo_root = startup["repo_root"]()
    attrs = {"_REPO_ROOT": repo_root, "_ROOT": os.fspath(repo_root),
             "_TOOL_DIR": _TOOL_DIR, "_SESSION": session,
             "_FILES": session.bounded_service("files")}
    if "counts" in members:
        attrs["_COUNT_MARKER"] = _COUNT_MARKER
    if "tracked" in members or "measurements" in members:
        try:
            reader = session.load_git_read_helper()
        except RuntimeError as exc:
            raise RuntimeError("git-read-binding-failed") from exc
        attrs.update(_GIT_READ=reader, git_reader=reader)

    # Components have no importable package namespace. Dependencies come from
    # this captured set, so sibling lookups cannot fall through to files on disk.
    prefix = "_cairn_prose_" + uuid4().hex
    loaded = {}
    try:
        for name, source in sources.items():
            module = startup["load_source"](
                prefix + "_" + name, folder / (name + ".py"), source, register=True,
                attrs={**attrs, **loaded},
            )
            loaded[name] = module
    except BaseException:
        for name in loaded:
            del sys.modules[prefix + "_" + name]
        raise
    return loaded[command]


def load_command(command: str):
    """Bind one built-in command for an existing Python caller.

    Promises:
    - Bind only the selected command and its fixed source dependencies from
      the tool's delivery. Refuse an unknown command or unavailable source.
    - Capture the selected source files before running them. Do not import
      unrelated prose components or search for siblings on the import path.
    """
    if command not in _COMMAND_FILES:
        raise ValueError("unknown prose command")
    return _load_command(command, *_runtime())


def _unique_keys(pairs):
    """Refuse ambiguous JSON objects during the install-lock parse."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key in the install lock")
        result[key] = value
    return result


def _check_selection(root, session):
    """Read the recorded modules and claim command without running lock text."""
    lock_path = root / "dev/.cairn/cairn-lock.yml"
    raw = session.read_regular_bytes(lock_path, _LOCK_LIMIT, root=root)
    body = "\n".join(line for line in raw.decode("utf-8").splitlines()
                     if not line.lstrip().startswith("#"))
    lock = json.loads(body, object_pairs_hook=_unique_keys)
    if not isinstance(lock, dict):
        raise ValueError("the install lock must contain an object")
    modules = lock.get("modules")
    if (not isinstance(modules, list)
            or any(not isinstance(name, str) or not name.strip() for name in modules)
            or len(set(modules)) != len(modules)):
        raise ValueError("invalid module selections in the install lock")
    tokens = lock.get("tokens", {})
    if not isinstance(tokens, dict):
        raise ValueError("invalid command tokens in the install lock")
    claims = tokens.get("claim_check_command", _CLAIMS_COMMAND)
    if not isinstance(claims, str) or not claims.strip():
        raise ValueError("invalid claim command in the install lock")
    return modules, claims


def _check(argv):
    """Run the installed checks for one document with a fixed read-only call."""
    parser = argparse.ArgumentParser(prog="prose.py check")
    parser.add_argument("file", help="Markdown file to check")
    args = parser.parse_args(argv)
    try:
        startup, session = _runtime()
        root = startup["repo_root"]()
        modules, claims = _check_selection(root, session)
    except _BIND_ERRORS as exc:
        print(f"prose check: INCOMPLETE: cannot read installed checks ({str(exc)!a})", file=sys.stderr)
        return 2

    checks = (("claims", "claim-check"), ("links", "doc-drift-prevention"),
              ("snippets", "doc-drift-prevention"))
    check_args = ["--root", os.fspath(root), "--", args.file]
    try:
        text = session.read_regular_bytes(Path(args.file).absolute(), 16 * 1024 * 1024, root=root).decode("utf-8", errors="replace")
    except (OSError, ValueError) as exc:
        print(f"prose check: INCOMPLETE: cannot read file ({str(exc)!a})", file=sys.stderr)
        return 2
    if _COUNT_MARKER.search(text):
        checks += (("counts", "claim-check"),)
    ran = False
    status = 0
    for command, module_name in checks:
        if module_name not in modules:
            print(f"prose check: {command} disabled ({module_name} is not selected)")
            if command == "counts":
                status = 2
            continue
        if command == "claims" and claims != _CLAIMS_COMMAND:
            print(f"prose check: claims INCOMPLETE: run separately: {session.encode_display(claims)}",
                  file=sys.stderr)
            status = 2
            continue
        try:
            handler = _load_command(command, startup, session)
        except _BIND_ERRORS as exc:
            print(f"prose check: {command} unavailable ({str(exc)!a})", file=sys.stderr)
            status = 2
            continue
        ran = True
        print(f"prose check: running {command}", flush=True)
        try:
            result = handler.main(["--", args.file] if command == "counts" else check_args)
            if result in (1, 2):
                status = 2 if result == 2 or status == 2 else 1
            elif result == 3 and status == 0:
                status = 3
        except _BIND_ERRORS as exc:
            print(f"prose check: {command} INCOMPLETE ({str(exc)!a})", file=sys.stderr)
            status = 2
    if not ran:
        print("prose check: INCOMPLETE: no bundled check could run", file=sys.stderr)
        return 2
    return status


def main(argv: list[str] | None = None) -> int:
    """Dispatch a named prose command and return its exit status.

    Promises:
    - Check one file using every selected built-in check, continuing after
      a failure. Combined checks neither sync snippets nor probe external links.
    - Report disabled and unavailable checks. Exit nonzero if a selected check
      fails or is unavailable, a custom checker must run separately, the
      installed selection is unreadable or ambiguous, or no check can run.
    - Pass a direct command its arguments unchanged. A direct command needs
      only its own dependencies and reports an installation problem on refusal.
    """
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in {"--help", "-h"}:
        print("usage: prose.py {check,claims,counts,links,snippets,diff,replace} ...")
        return 0 if args else 2
    command, *tail = args
    if command == "check":
        return _check(tail)
    try:
        handler = load_command(command)
    except _BIND_ERRORS as exc:
        if command == "replace":
            print(f"Refused without write: {str(exc)!a}")
        else:
            scope = "release-boundary" if command == "links" and any(
                arg == "--release-boundary" or arg.startswith("--release-boundary=") for arg in tail
            ) else "prose"
            print(f"{scope}: INCOMPLETE: {str(exc)!a}", file=sys.stderr)
        return 2
    return handler.main(tail)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    raise SystemExit(main())
