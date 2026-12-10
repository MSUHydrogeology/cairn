# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The ``session-start`` command: gather orientation state at the start of a session.

Prints the refreshed skill copies, the commits since the last handoff, the
working-tree state, the open threads and the active work-intents, then names
the interpreter the project resolved. Moved whole from ``session.py``; nothing
here changes what the command does.

Promises:
- Print the orientation state without a network call.
- Change nothing but the receipt-owned skill copies and their receipt.
- Stop with a plain message when git state is unavailable.
"""

from __future__ import annotations

import argparse


def cmd_session_start(args: argparse.Namespace) -> int:
    """Orientation gather plus receipt-owned skill-copy refresh.

    The gather is purely informational -- commits, tree state, threads,
    intents, resolved interpreter. The skill-copy refresh updates only absent
    destinations or unchanged copies named by the receipt. It preserves edits,
    unowned files and historical links. It never edits ``.gitignore``.

    Promises:
    - Reports orientation state and refreshes only receipt-owned copies at the
      in-use ``.claude/skills`` read-path.
    - Leaves role and thread decisions to the agent and Maintainer.
    """
    root = _repo_root()
    marker = args.handoff_marker
    fallback_n = args.fallback_commits

    # Refresh receipt-owned regular copies before reporting the working tree.
    # This route never edits .gitignore and preserves paths without ownership.
    _emit_section("skills copy refresh")
    try:
        healed = _heal_skills_fanout(root)
    except LifecycleError as exc:
        _warn(f"skills copy refresh refused: {encode_display(str(exc))}")
        healed = None
    if healed is None:
        pass  # the refusal above is the whole story; "nothing to fan out" would contradict it
    elif not healed:
        _emit("no in-use copy target here (nothing to refresh).")
    elif all(st == "all receipted copies current" for _n, _t, st in healed):
        _emit("receipt-owned skill copies already current (no change).")
    else:
        for name, tier, st in healed:
            line = f"{_safe_field(name)}: {tier} -> {st}"
            if any(word in st for word in (
                "preserved", "unresolved", "unrecorded", "unreadable",
                "retired", "refused", "could not be verified", "receipt unchanged",
            )):
                _warn(line)
            else:
                _emit(line)

    _emit_section(f"commits since last '{marker}' handoff")
    last_handoff = _git(
        ["log", "--regexp-ignore-case", f"--grep=^{marker}", "--format=%H", "-n", "1"], root
    ).strip()
    if last_handoff:
        rng = f"{last_handoff}..HEAD"
        log = _git(["log", rng, "--format=%h %an  %s"], root).strip()
        _emit(f"range {rng}")
    else:
        # A freshly-bootstrapped repo has no handoff commit yet -- fall
        # back to a sensible window rather than crashing on an empty range.
        log = _git(["log", f"-n{fallback_n}", "--format=%h %an  %s"], root).strip()
        _warn(
            f"no '{marker}' commit found in history (any letter case); showing the last "
            f"{fallback_n} commits instead. To use another marker, pass --handoff-marker."
        )
    print(log if log else f"{_PREFIX} (no commits in range)")

    _emit_section("working-tree state (git status --short)")
    status = _git(["-c", "core.quotePath=false", "status", "--short"], root).strip()
    print(status if status else f"{_PREFIX} (clean working tree)")

    _emit_section("in-flight threads (open proposals / plans)")
    threads = _in_flight(root)
    if threads:
        for line in threads:
            print(f"{_PREFIX}   {line}")
        advisory = _in_flight_status_advisory(root)
        if advisory:
            print(f"{_PREFIX} {advisory}")
    else:
        print(f"{_PREFIX} (no open proposals or plans)")

    # Resolve the project interpreter (resolve-don't-bake); a tampered
    # Git administration binding refuses here, before any sub-tool runs.
    interpreter, interp_source = resolve_interpreter(root)

    _surface_intents(root, interpreter)

    # Make the (otherwise hidden) interpreter trust root visible.
    _emit_section("resolved project interpreter")
    _emit(f"interpreter: {encode_display_path(interpreter)}  (from {interp_source})")
    try:
        _emit(environment_summary(root))
    except LifecycleError as exc:
        _warn("environment summary unavailable: " + encode_display(str(exc)))
    _emit("session-start gather complete.")
    return 0


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .encoder import encode_display, encode_display_path  # noqa: E402
from .environment import environment_summary  # noqa: E402
from .git_state import _in_flight, _in_flight_status_advisory  # noqa: E402
from .handoff import _surface_intents  # noqa: E402
from .interpreter import resolve_interpreter  # noqa: E402
from .shared import (  # noqa: E402
    LifecycleError,
    _PREFIX,
    _emit,
    _emit_section,
    _git,
    _repo_root,
    _safe_field,
    _warn,
)
from .skill_copies import _heal_skills_fanout  # noqa: E402
