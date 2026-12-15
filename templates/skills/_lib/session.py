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
  prunes released pairs from the intents log (`prune_intents`).
* **Reflection-only by default.**  `session-end` performs only non-destructive
  work; the destructive full-handoff path is gated behind `--handoff` plus a
  maintainer-designation marker and a concurrent-handoff lock.  So even if a
  harness auto-fires `session-end`, the worst case is a stray reflection file,
  never a roadmap scrub.

**Every write is contained.**  No write this module makes may follow a link or
leave the project, whatever a checkout says; the guards and the promises about
them are described in `_session/contained.py`.

**The trust root.** `resolve_interpreter`, in `_session/interpreter.py`, reads a
per-worktree Git-administration binding whose result the tool then executes;
its limits and promises are described there. Changes to its schema,
validation order, fallback disposition, warning visibility, or subprocess use
take a Security Review.

It also owns `encode_display`, the single terminal encoder for externally
sourced values, in `_session/encoder.py`.

`session-end` honors `--dry-run`: it prints the planned writes and exits
writing nothing. `session-start` has no `--dry-run` -- it performs a guarded
receipt-owned copy refresh and has no preview mode.

Standard-library only, vendor-neutral.  Usage:

    python dev/tools/session.py check-models [--mapping PATH] [--quiet]
    python dev/tools/session.py session-start
    python dev/tools/session.py session-end \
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
import json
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


def _load_package():
    """Load ``_session/`` once, from this file's own folder, and return it."""
    tool_dir = _LAUNCHER_PATH.parent
    helper = tool_dir / "tool_startup.py"
    if helper.is_symlink() or not helper.is_file():
        raise RuntimeError(
            f"tool_startup.py not found beside session.py at {helper} -- "
            f"refusing to run (it must be a regular file in the tool folder)")
    spec = importlib.util.spec_from_file_location("_cairn_session_repo_root", helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_package(tool_dir, "_session", _PACKAGE_NAME)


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

_ENVIRONMENT_VALUE_HINT = (
    'Supply one JSON value. Write Windows paths with forward slashes, such as '
    '{"path": "F:/tools/env/python.exe", "version": "Python 3.13.13"}. '
    'Some shells may remove backslashes before Cairn sees them.'
)


def build_parser() -> argparse.ArgumentParser:
    """Build the session command's argument parser.

    Promises:
    - Register the session, environment and check-models commands with their handlers.
    """
    parser = argparse.ArgumentParser(
        prog="session",
        description=(
            "Deterministic backend for Cairn's session-start / session-end "
            "skills.  Orientation gather (plus one idempotent skills-fan-out "
            "self-heal write) and reflection-only goodnight; no network."
        ),
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    models = sub.add_parser("check-models", help="Check the tier-to-model mapping.")
    models.add_argument("--mapping", type=Path,
                        default=Path("dev/.cairn/model-selection-mapping.yml"),
                        help="Mapping path relative to the current directory.")
    models.add_argument("--quiet", action="store_true", help="Suppress diagnostics.")
    models.set_defaults(func=cmd_check_models)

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

    p_environment = sub.add_parser(
        "environment", help="Record a confirmed environment entry.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""From the worktree root, preview the binding with the project's Python.
  python dev/tools/session.py environment init
After the person confirms the Python and destination, run the printed command.
  python dev/tools/session.py environment init --confirm
Compare the report with the setup instructions in AGENTS.md project conventions.
  python dev/tools/session.py environment check
If the instructions require DATA_DIR for input tests, ask about each missing entry.
Record the declaration and the actual input folder only after each is confirmed.
  python dev/tools/session.py environment set declarations DATA_DIR '{"kind":"path","description":"Input folder for tests"}'
  python dev/tools/session.py environment set settings DATA_DIR '"/data/inputs"'
Check that settings.DATA_DIR is settled before running those tests.""")
    environment_sub = p_environment.add_subparsers(dest="environment_action", required=True)
    p_init = environment_sub.add_parser("init", help="Preview or write this worktree's Python binding.")
    p_init.add_argument("--confirm", action="store_true", help="Write the binding after previewing it.")
    p_init.add_argument("--replace", action="store_true", help="Change the interpreter in an existing record.")
    p_init.set_defaults(func=cmd_environment_init)
    p_set = environment_sub.add_parser("set", help="Record a confirmed declaration or value in this worktree's environment record.")
    p_set.add_argument("section")
    p_set.add_argument("name")
    p_set.add_argument("value", help=_ENVIRONMENT_VALUE_HINT)
    p_set.add_argument("--replace", action="store_true")
    p_set.set_defaults(func=cmd_environment_set)
    p_check = environment_sub.add_parser("check", help="Report environment state.")
    p_check.add_argument("--versions", action="store_true", help="Run bounded version queries.")
    p_check.set_defaults(func=cmd_environment_check)
    p_host = environment_sub.add_parser("set-host", help="Set an SSH host.",
        description="Set an SSH host; configure WSL hosts in the remote host file.")
    p_host.add_argument("name")
    p_host.add_argument("--ssh", required=True)
    p_host.add_argument("--os", required=True)
    p_host.add_argument("--checkout", required=True)
    p_host.add_argument("--transfer", required=True)
    p_host.add_argument("--python", required=True)
    p_host.add_argument("--path-prefix")
    p_host.add_argument("--launcher", action="store_true")
    p_host.add_argument("--replace", action="store_true")
    p_host.add_argument("--confirm", action="store_true")
    p_host.set_defaults(func=cmd_environment_set_host)
    return parser


def cmd_check_models(args: argparse.Namespace) -> int:
    """Check the selected model mapping on request.

    Promises:
    - Load the checker only for check-models. Pass through the mapping path,
      quiet flag and checker exit status.
    """
    checker = importlib.import_module(".model_selection", _PACKAGE_NAME)
    return checker.check_mapping(args.mapping, quiet=args.quiet)


def cmd_environment_init(args: argparse.Namespace) -> int:
    """Preview or write the interpreter binding at the current worktree root.

    Promises:
    - Require the current folder to be the exact worktree root and confirmation
      before writing. Return 3 for a folder outside the worktree root.
    """
    return init_environment(Path.cwd(), confirm=args.confirm, replace=args.replace)


def cmd_environment_set_host(args: argparse.Namespace) -> int:
    """Preview or save a confirmed SSH host.

    Promises:
    - Send the host to the validated remote host writer, never local-env.json.
    """
    host = {key: getattr(args, key) for key in ('ssh', 'os', 'checkout', 'transfer', 'python')}
    if args.path_prefix is not None:
        host['path_prefix'] = args.path_prefix
    if args.launcher:
        host['launcher'] = True
    set_host(_repo_root(), _LAUNCHER_PATH.parent / 'remote.py', args.name, host,
             confirm=args.confirm, replace=args.replace)
    return 0


def cmd_environment_check(args: argparse.Namespace) -> int:
    """Report environment state without modifying the record.

    Promises:
    - Report environment status and return success, including when entries are stale.
    """
    check_environment(_repo_root(), versions=args.versions)
    return 0


def cmd_environment_set(args: argparse.Namespace) -> int:
    """Record a JSON entry supplied to the environment command.

    Promises:
    - Refuse invalid JSON and delegate validated updates to the environment writer.
    """
    try:
        value = json.loads(args.value, object_pairs_hook=environment_pairs)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, json.JSONDecodeError):
            reason = f"{exc.msg} at line {exc.lineno}, column {exc.colno}"
        else:
            reason = str(exc)
        reason = encode_display(reason)[:200]
        raise LifecycleError(
            f"Environment value is not valid JSON ({reason}). {_ENVIRONMENT_VALUE_HINT}"
        ) from exc
    set_environment(_repo_root(), args.section, args.name, value, replace=args.replace)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """Run a Session command.

    Promises:
    - Parse the supplied arguments or command line and return the chosen
      command's status. Report a lifecycle refusal on stderr and return 1.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except LifecycleError as exc:
        print(f"{_PREFIX} ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
