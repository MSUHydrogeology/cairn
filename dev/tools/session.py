#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Cairn session kernel -- the mechanizable half of the two session routines.

`session-start` gathers orientation state and performs an idempotent receipt-owned
skills-copy refresh; `session-end` scaffolds a reflection, offers a
non-destructive handoff preparation path, and runs the destructive prune only
behind an explicit marker and a fail-closed lock. The skills' `SKILL.md` bodies
carry the judgment steps; the mechanical ones live here, because a deterministic
tool beats a prose checklist an agent can misread or skip.

Two safety properties are load-bearing and are not negotiable defaults:

* **No network.** The surface is local git state, the reflections / handoff
  files, and the intents log. Preparation only reads these surfaces; the
  guarded full handoff runs the opted-in Meter refresh before either prune, then
  prunes released pairs from the intents log (`_prune_intents`).
* **Reflection-only by default.**  `session-end` performs only non-destructive
  work; the destructive full-handoff path is gated behind `--handoff` plus a
  maintainer-designation marker and a concurrent-handoff lock.  So even if a
  harness auto-fires `session-end`, the worst case is a stray reflection file,
  never a roadmap scrub.

**Every write is contained.**  A checkout is data the operator did not write -- a
link, a folder, a row in the vendor table -- so no write this module makes may
follow a link or leave the project, whatever those say.  The destination is
checked first (`_assert_not_linked`), and the write itself cannot follow a link
(`_write_replacing`, `_create_text_exclusive`), so a link that appears after the
check is replaced, not followed.  The writes, listed from the tree: receipt-owned skill copies and their receipt,
the reflection scaffold and prune, and the handoff lock. Session-start never
edits `.gitignore` or creates links.
A race between the check and a write that needs a parent folder swapped for a
link (only a process already on the machine can do that) is the one gap left.
Where the platform has no `O_NOFOLLOW` (Windows), `_read_regular_bytes` compares
the file it opened with the one it checked, by device and inode, instead of
relying on the flag; that platform has not been run.

**This module is a trust root, and that is why it is separate.**
`_resolve_interpreter` reads a per-worktree Git-administration binding and the
caller then *executes* the path it returns. It is a strict
shape validator -- absoluteness, schema, symlink-freedom, the executable bit --
and deliberately not an authenticator: it establishes nothing about Python
identity or provenance. Git supplies the binding location through a scrubbed
environment, and linked or reparse-point paths are refused. The named
interpreter is still refused when git tracks it (see `_binding_untrusted`).
Changes to its schema,
validation order, fallback disposition, warning visibility, or subprocess use
take a Security Review.

It also owns `encode_display`, the single terminal encoder for externally
sourced values.  There is no second escape table in this tree; a fallback would
be a weaker path that engages exactly when something is already wrong.

`session-end` honors `--dry-run`: it prints the planned writes and exits
writing nothing. `session-start` has no `--dry-run` -- it performs a guarded
receipt-owned copy refresh and has no preview mode.

Standard-library only, vendor-neutral.  Usage:

    python tools/session.py session-start
    python tools/session.py session-end \
        [--prepare-handoff | --handoff] [--dry-run]

Promises:
- Refuses an unreadable interpreter binding with a plain message, never a
  traceback.
- Stops trusting an interpreter inside the project once a checkout replaces
  it, and falls back audibly.
- Refuses to write a reflection through a linked folder.
- Prunes only regular reflection files whose names match the reflection
  grammar, never a link.
- Gives a new reflection a “How Cairn worked” section for observations about
  the project's use of Cairn.
- Refuses a handoff that lacks the designation marker, without waiting for
  input.
- Refuses a second handoff while a live holder keeps the handoff lock, even
  past the lease time.
- Prints project-supplied text with display-unsafe characters escaped.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import sys
import types
from pathlib import Path
from typing import List, Optional

# Raw origin names the launcher the caller used; only the resolved origin
# selects code.
_RAW_LAUNCHER_PATH = Path(__file__).absolute()
_LAUNCHER_PATH = _RAW_LAUNCHER_PATH.resolve()
_PACKAGE_NAME = "_cairn_session_" + hashlib.sha256(
    str(_LAUNCHER_PATH).encode("utf-8", "surrogateescape")).hexdigest()[:12]


def _read_tool_folder(tool_dir: Path):
    """Return (tool folder, its place under the root) as repo_root.py names them."""
    helper = tool_dir / "repo_root.py"
    if helper.is_symlink() or not helper.is_file():
        raise RuntimeError(
            f"repo_root.py not found beside session.py at {helper} -- "
            f"refusing to run (it must be a regular file in the tool folder)")
    spec = importlib.util.spec_from_file_location(
        "_cairn_session_repo_root", helper)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not build an import spec for {helper}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        folder = module.tool_dir()
        root = module.repo_root()
    except FileNotFoundError as exc:
        raise RuntimeError(f"session.py is not in a known Cairn place: {exc}")
    if folder.resolve() != tool_dir:
        raise RuntimeError(
            f"repo_root.py names {folder} as the tool folder, not {tool_dir} "
            f"-- refusing to run")
    return folder, folder.relative_to(root).as_posix()


def _load_package():
    """Load ``_session/`` once, from this file's own folder, and return it."""
    tool_dir = _LAUNCHER_PATH.parent
    package_dir = tool_dir / "_session"
    package_init = package_dir / "__init__.py"
    if not package_init.is_file():
        raise RuntimeError(
            f"session package not found at {package_dir} -- refusing to run "
            f"(the _session/ folder must be installed beside session.py)")
    if (package_dir.is_symlink() or package_init.is_symlink()
            or package_dir.resolve().parent != tool_dir.resolve()):
        raise RuntimeError(
            f"session package at {package_dir} is a link or resolves outside "
            f"{tool_dir} -- refusing to load")
    cached = sys.modules.get(_PACKAGE_NAME)
    if cached is not None and getattr(cached, "__cairn_loaded__", False):
        return cached
    folder, rel = _read_tool_folder(tool_dir)
    spec = importlib.util.spec_from_file_location(
        _PACKAGE_NAME, package_init,
        submodule_search_locations=[str(package_dir)])
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not build an import spec for {package_init}")
    package = importlib.util.module_from_spec(spec)
    package.__cairn_tool_dir__ = folder
    package.__cairn_tool_rel__ = rel
    sys.modules[_PACKAGE_NAME] = package
    try:
        spec.loader.exec_module(package)
    except BaseException:
        for name in [n for n in sys.modules
                     if n == _PACKAGE_NAME or n.startswith(_PACKAGE_NAME + ".")]:
            sys.modules.pop(name, None)
        raise
    package.__cairn_loaded__ = True
    return package


try:
    _package = _load_package()
except RuntimeError as _refusal:
    if __name__ == "__main__":
        print(f"lifecycle: ERROR: {_refusal}", file=sys.stderr)
        raise SystemExit(1)
    raise

# Re-export every name the package gathers, so callers and tests that read or
# patch a name on this module keep working.
globals().update({k: v for k, v in vars(_package).items() if not k.startswith("__")})


def _package_modules():
    """The package plus every loaded component module."""
    prefix = _PACKAGE_NAME + "."
    return [m for name, m in list(sys.modules.items())
            if m is not None and (name == _PACKAGE_NAME or name.startswith(prefix))]


class _SessionFacade(types.ModuleType):
    """Module type that forwards attribute writes and deletes to the package.

    Code that moved into the package looks names up in its own module, so a
    patch made on this launcher would not reach it. Forwarding each write to
    every package module that already binds the name keeps the single-module
    patching the tests rely on.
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

    ``board.py`` and most tests load this file by path without a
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
    _self.__class__ = _SessionFacade


# --- argument parsing --------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="session",
        description=(
            "Deterministic backend for Cairn's session-start / session-end "
            "skills.  Orientation gather (plus one idempotent skills-fan-out "
            "self-heal write) and reflection-only goodnight; no network."
        ),
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_start = sub.add_parser(
        "session-start",
        help="Orientation gather (commits, tree state, threads, intents) "
             "plus one idempotent skills-fan-out self-heal write.",
    )
    p_start.add_argument(
        "--handoff-marker",
        default="Handoff",
        help="Commit-subject prefix marking the last handoff. "
             "Default: 'Handoff'.",
    )
    p_start.add_argument(
        "--fallback-commits",
        type=int,
        default=15,
        help="How many recent commits to show when no handoff marker exists "
             "in history (EP4 graceful fallback). Default: 15.",
    )
    p_start.set_defaults(func=cmd_session_start)

    p_end = sub.add_parser(
        "session-end",
        help="Goodnight.  Reflection-only by default; the full handoff is "
             "prepared non-destructively with --prepare-handoff; pruning "
             "requires --handoff + designation marker + concurrent-handoff "
             "lock.",
    )
    handoff_mode = p_end.add_mutually_exclusive_group()
    handoff_mode.add_argument(
        "--prepare-handoff",
        action="store_true",
        help="Scaffold and survey, surface intents, and preview pruning without "
             "deleting records. A snapshot does not establish future quiet.",
    )
    handoff_mode.add_argument(
        "--handoff",
        action="store_true",
        help="Run the guarded user-prune path after the designated owner "
             "finishes judgment steps: emits a mutation manifest, then -- "
             "with the designation marker and concurrent-handoff lock -- "
             "refreshes Meter before pruning eligible records. Missing or "
             "unavailable Meter skips both prune steps; a partial refresh "
             "continues with a warning. Refuses non-interactively "
             "without the marker.",
    )
    p_end.add_argument(
        "--reflection-grace-days",
        type=int,
        default=_REFLECTION_GRACE_DAYS,
        help=f"Full-handoff prune horizon for reflections. "
             f"Default: {_REFLECTION_GRACE_DAYS}.",
    )
    p_end.add_argument(
        "--intent-grace-days",
        type=int,
        default=_INTENT_GRACE_DAYS,
        help=f"Full-handoff prune horizon for RELEASED work-intent pairs. Never "
             f"applies to an unreleased claim. Default: {_INTENT_GRACE_DAYS}.",
    )
    p_end.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned writes or a handoff manifest and exit without "
             "writing or pruning.",
    )
    p_end.set_defaults(func=cmd_session_end)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except LifecycleError as exc:
        print(f"{_PREFIX} ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
