#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Meter launcher -- reader, ledger and explicit refresh/rebuild entry points.

Internal bounded readers accept only explicitly supplied paths and bytes, and
refresh tests use synthetic roots/files and a synthetic account home. The bare
CLI status remains config-only; explicit refresh/rebuild commands use fixed OS
consent and closed receipts. Normalized global coverage remains unknown.

Promises:
- Sets a usage ledger of schema 6 to 8 aside under a new name, owner-only,
  never reads it again, and builds a new one from the logs on disk.
- Refuses a usage ledger of an older schema, and keeps it as it was.
- Refuses a hand-edited usage ledger as invalid.
- Refuses a configuration with unknown policy, wrong types or bad bindings.
- Counts usage that appears in two copies of a transcript once, and marks
  conflicting copies unknown.
- Resumes ordinary transcripts from a checked bookmark using bounded context
  and counts only appended usage.
- Keeps verified subagent links across refreshes while replies are retained,
  and leaves conflicting links untied.
- Leaves replies after a run's archive stage ends untied until it declares
  another stage, including replies that could otherwise inherit a parent stage.
- Refreshes usage from a valid ledger with older provider timing, drops that
  timing, and preserves usage and its attribution.
- Installs byte for byte as shipped, creating no consent file and no usage
  ledger.
- Answers `unavailable` (closed receipt, exit 5, never `partial`) when its
  `_meter/` or `_session/` folder is missing, linked or outside the tool folder.

The components live in `_meter/`, loaded by path from this file's own folder.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import types
from pathlib import Path

# Only the resolved origin selects code.
_LAUNCHER_PATH = Path(__file__).absolute().resolve()
_PACKAGE_NAME = "_cairn_meter_" + hashlib.sha256(
    str(_LAUNCHER_PATH).encode("utf-8", "surrogateescape")).hexdigest()[:12]


def _load_package():
    """Load ``_meter/`` once, from this file's own folder, and return it."""
    tool_dir = _LAUNCHER_PATH.parent
    helper = tool_dir / "tool_startup.py"
    if helper.is_symlink() or not helper.is_file():
        raise RuntimeError(
            f"tool_startup.py beside meter.py at {helper} is missing or a link -- "
            f"refusing to run")
    spec = importlib.util.spec_from_file_location("_cairn_meter_repo_root", helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    session = module.load_package(tool_dir, "_session", _PACKAGE_NAME + "_session")
    return module.load_package(tool_dir, "_meter", _PACKAGE_NAME,
                               attrs={"__cairn_session__": session})


def _closed_unavailable() -> int:
    """The closed `unavailable` answer for a launcher that cannot load its parts."""
    argv = sys.argv[1:]
    as_json = "--json" in argv
    if any(argument in {"refresh", "rebuild"} for argument in argv):
        if as_json:
            print(json.dumps({"schema": "cairn-meter-refresh/1", "status": "unavailable",
                              "reason": "unavailable", "coverage": "unknown"},
                             sort_keys=True, separators=(",", ":")))
        else:
            print("meter unavailable: unavailable")
    elif as_json:
        print(json.dumps({"schema": "cairn-meter-foundation/1", "collection": "unavailable",
                          "usage": {tool: "unknown" for tool in
                                    ("codex", "claude", "antigravity")}},  # vendor-ok: source adapters
                         sort_keys=True))
    else:
        print("meter: unavailable; usage remains unknown for all supported tools")
    return 5


try:
    _package = _load_package()
except Exception:
    if __name__ == "__main__":
        raise SystemExit(_closed_unavailable())
    raise

# Re-export every name the package gathers, so callers and tests that read or
# patch a name on this module keep working.
_exported = {k: v for k, v in vars(_package).items() if not k.startswith("__")}
globals().update(_exported)


def _package_modules():
    """The package plus every loaded component module."""
    prefix = _PACKAGE_NAME + "."
    return [m for name, m in list(sys.modules.items())
            if m is not None and (name == _PACKAGE_NAME or name.startswith(prefix))]


class _MeterFacade(types.ModuleType):
    """Module type that forwards attribute writes and deletes to the package.

    Code that moved into the package looks names up in its own module, so a
    patch made on this launcher would not reach it. Forwarding each write to
    every package module that already binds the name keeps the single-module
    patching callers rely on.
    """

    def __setattr__(self, name, value):
        super().__setattr__(name, value)
        if name.startswith("__"):
            return
        for mod in _package_modules():
            if hasattr(mod, name):
                setattr(mod, name, value)

    def __delattr__(self, name):
        super().__delattr__(name)
        if name.startswith("__"):
            return
        for mod in _package_modules():
            if hasattr(mod, name):
                delattr(mod, name)


def _own_module():
    """This module's object, even when the loader did not register it.

    ``archive.py`` and most tests load this file by path without a
    ``sys.modules`` entry, so the lookup by name can miss.
    """
    here = sys.modules.get(__name__)
    if here is not None and vars(here) is globals():
        return here
    import gc
    for ref in gc.get_referrers(globals()):
        if isinstance(ref, types.ModuleType) and vars(ref) is globals():
            return ref
    return None


_self = _own_module()
if _self is not None:
    _self.__class__ = _MeterFacade


def _forward_patches() -> None:
    """Pass a name changed in this module's namespace on to the package.

    A caller that loads this file by path can set a name (the clock, the account
    home, a limit) straight in the namespace dictionary, where the facade does not
    see it. This is the one place that carries such a change to the moved code.
    """
    for name, original in list(_exported.items()):
        current = globals().get(name, original)
        if current is original or getattr(current, "__globals__", None) is globals():
            continue
        for mod in _package_modules():
            if hasattr(mod, name):
                setattr(mod, name, current)
        _exported[name] = current


def main():
    """Run one command; see `_meter/scan.py` for the closed answers."""
    _forward_patches()
    return _package.main()


if __name__ == "__main__":
    raise SystemExit(main())
