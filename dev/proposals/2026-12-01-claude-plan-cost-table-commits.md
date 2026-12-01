# Plan cost table: count commits, drop the empty Wait column

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

`archive.py` stops writing a Wait column that is always "unknown" and adds one line under each plan's cost table: the number of commits that changed the plan file or name its file name in their message.

## Context

The Maintainer (chat, 2026-12-01): "the meter table at the end reports 'unknown' for the wait. Why? Let's add commits to this too". The meter records test waits only from Codex logs, and only for a bare `pytest` or `python -m pytest`. A Claude session never yields one, and a call through a full interpreter path does not count, so every Wait cell today is "unknown".

## Proposal

In `dev/tools/archive.py` and its shipped copy `templates/modules/default-on/archive.py`:

1. The table loses its Wait column: `| Step | Model | Tier | Replies | Weighted tokens |`. The meter keeps recording waits where it can; only the table stops showing an empty column.
2. Below the table, one line: `Commits: N (changed the plan file or name it in their message).` N is the number of distinct commits from `git log --follow -- <plan>` and `git log -F --grep=<plan file name>`, counted at archive. Implementation commits rarely touch the plan file but do name it, so the second search is what finds them.
3. `tests/test_archive.py` checks the new header and the commit line on a scratch repository.

Today's archived plans would read 11 to 14 commits each (measured 2026-12-01 with the two searches above).

## Rationale

A commit count is the signal the Maintainer asked for in place of event targets: it shows when a plan grew too big. A column that is always "unknown" says nothing.

## Alternatives considered

Teach the meter to read Claude's shell calls as test waits. That is real work in a 6,000-line module, for a number nobody has asked for.

## Evidence / verification plan

The changed test passes in the `cairn` environment; both copies of `archive.py` stay byte-identical; archiving a plan shows the new header and commit line.

## Scope delta

None.
