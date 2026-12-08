# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The ``session-end`` command: a reflection scaffold and the choice of handoff.

By default writes a reflection scaffold and lists the open threads; the
handoff steps run only on request. ``--dry-run`` prints the planned writes and
writes nothing. Moved whole from ``session.py``; nothing here changes what a
command does.

Promises:
- Do only non-destructive work unless a handoff flag is given.
- Refuse to write a reflection through a linked folder.
- Give a new reflection a "How Cairn worked" section.
- Write nothing under ``--dry-run``.
"""

from __future__ import annotations

import argparse
from pathlib import Path


_REFLECTION_SKELETON = """\
# Session reflection -- {agent} -- {date} (session {session})

<!-- Per-agent, ephemeral, pruned. Migrate durable observations into the
     project's governing files or roadmap before pruning. See AGENTS.md for
     the local session-start and goodnight duties. -->

## What shipped

## What went well

## What went wrong -- and the lesson

## How Cairn worked

What in Cairn's rules, skills or tools helped, cost time or was missing?

## Open threads / handoffs
"""


def _reflections_dir(root: Path) -> Path:
    return root / "dev" / "reflections"


def _do_reflection(root: Path, dry_run: bool) -> None:
    """Scaffold the per-session reflection file (non-destructive; both modes)."""
    refl_dir = _reflections_dir(root)
    agent = _resolve_agent(root)
    session = _resolve_session(root)
    # <date>-<agent>-<session>.md (#46/#50): the <session> segment keeps
    # concurrent same-agent sessions from clobbering one reflection; the
    # goodnight reader globs <date>-*.md to gather every session.
    target = refl_dir / f"{_today()}-{agent}-{session}.md"
    _assert_not_linked(target, root)  # no link on the way, none at the file
    _assert_within(target, refl_dir)  # never write outside dev/reflections/

    _emit_section("reflection scaffold")
    if target.exists():
        _emit(
            f"reflection already exists: {target.relative_to(root)} "
            "-- leaving it untouched; edit it directly."
        )
    elif dry_run:
        _emit(f"[dry-run] would create reflection scaffold: "
              f"{target.relative_to(root)}")
    else:
        if not refl_dir.is_dir():
            # The reflections dir is normally seeded at scaffold time; create it
            # defensively rather than failing the goodnight on a missing dir.
            refl_dir.mkdir(parents=True, exist_ok=True)
            _warn(f"created missing reflections directory: "
                  f"{refl_dir.relative_to(root)}")
        try:
            _create_text_exclusive(
                target,
                _REFLECTION_SKELETON.format(
                    agent=agent, date=_today(), session=session),
            )
        except FileExistsError:
            _emit(
                f"reflection already exists: {target.relative_to(root)} "
                "-- leaving it untouched; edit it directly."
            )
            return
        _emit(f"wrote reflection scaffold: {target.relative_to(root)} "
              "-- fill in what you shipped and learned.")


def _do_thread_survey(root: Path) -> None:
    _emit_section("open threads to note in your reflection")
    threads = _in_flight(root)
    if threads:
        for line in threads:
            print(f"{_PREFIX}   {line}")
    else:
        print(f"{_PREFIX} (no open proposals or plans)")


def cmd_session_end(args: argparse.Namespace) -> int:
    """Goodnight.  Reflection-only by default; full handoff under `--handoff`.

    Reflection-only (the safe default, the portable Layer-2 guarantee): scaffold
    the reflection + survey open threads -- both non-destructive, so even if a
    harness ignores `disable-model-invocation` and auto-fires this,
    the worst case is a stray reflection file, never a roadmap scrub.

    Handoff preparation (`--prepare-handoff`) gathers evidence and previews
    pruning. Full handoff (`--handoff`): the
    mechanizable steps (prune reflections and released intents, surface active
    intents, run metrics) run **only** behind (1) a mutation manifest, (2) the
    maintainer-designation marker, and (3) the fail-closed concurrent-handoff
    lock. The roadmap scrub, next-session note, custom steps and handoff commit
    are the owner's judgment steps before the user runs the prune.

    Promises:
    - Defaults to reflection and thread survey; handoff preparation does not
      prune; ``--handoff`` writes no reflection scaffold.
    - Runs destructive handoff work only after explicit ``--handoff``, owner
      designation, mutation manifest and lock checks; ``--dry-run`` writes
      nothing.
    """
    root = _repo_root()

    # The guarded full handoff goes straight to the mutation manifest: the
    # owner fills in their reflection from the no-argument or --prepare-handoff
    # run, so --handoff writes no scaffold and prints no thread survey.
    if args.handoff and not args.prepare_handoff:
        return _do_full_handoff(root, args)

    # Reflection work runs in the no-argument and --prepare-handoff modes.
    _do_reflection(root, args.dry_run)
    _do_thread_survey(root)

    if args.prepare_handoff:
        return _do_handoff_preparation(root, args)

    _emit(
        "reflection-only goodnight complete. The designated owner can use "
        "--prepare-handoff to gather full-handoff evidence and preview pruning. "
        "Only the guarded --handoff path prunes."
    )
    return 0


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .contained import (  # noqa: E402
    _assert_not_linked,
    _assert_within,
    _create_text_exclusive,
)
from .git_state import _in_flight  # noqa: E402
from .handoff import _do_full_handoff, _do_handoff_preparation  # noqa: E402
from .shared import (  # noqa: E402
    _PREFIX,
    _emit,
    _emit_section,
    _repo_root,
    _resolve_agent,
    _resolve_session,
    _today,
    _warn,
)
