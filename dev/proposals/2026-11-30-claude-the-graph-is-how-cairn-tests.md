# The graph is how Cairn tests

**Author**: Claude Sonnet 5.5 (`claude-sonnet-5-5`), Implementation
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: standard — it rewrites the testing rules and removes a verb from a tool the gate manifest pins, so its edit joins the step 2 signing.
**Plan review**: required(Internal)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md
**In brief**: The test graph is already built and qualified, but the rules still present it as an option and keep the older selector beside it; this makes the graph the one way to check a change.

## Decision summary

**The problem.** Cairn ported the test graph, qualified parallel runs on each platform and synced it with modflow_tools; the planning board marks all of that done. The rules never caught up. `dev/rules/testing.md` opens with "run the fewest checks" and mentions the graph run only as "optional pytest-xdist workers"; the instruction to verify a change with the named graph run sits in its second section. `dev/agent_collaboration.md` > "Verification" still says "at most five test files that can see it", the older selector's way of choosing. The older selector, `python tests/tier_inventory.py for`, still exists. The result, measured on 2026-11-30: the Mac's graph store held records for 28 files and had not been written since 11-25, because the plans since then were verified with plain `pytest`, which records nothing.

**The change.**

- **A.** `dev/rules/testing.md` opens with how to check a change: the exact graph command, the ten-file approval, the canary, and the `cairn` environment. The "Refresh graph evidence before archive" rules follow it directly.
- **B.** The testing lines in `dev/agent_collaboration.md` > "Verification", `tests/README.md` and the routing table become one pointer to that opening. The fewest-tests principle stays; the "five files that can see it" selection goes.
- **C.** `tier_inventory.py for`, its help line, its tests and its README mention are removed. `check`, `cert-files` and `release-only` stay; the release rosters use them.
- **D.** Any wording that makes the graph sound optional or release-only is rewritten.

**Choices.**

1. **When to remove `for`.** (a) In this change, signed with step 2 (recommended). (b) Rules first, removal after the signing.
2. **Plain `pytest`.** (a) Plain `pytest` for developmental checks (scratch tests, deleted before the plan archives) and for iterating on any test; each plan then closes with a graph run, so every permanent test it touched is run through `test_graph_run.py run --files` on each required host, because only a graph run records a result (recommended). The graph runner's own tests also use plain `pytest`, since a change to the runner cannot be checked through the runner. (b) Forbid plain `pytest`.

## Context

Plans reach "green" only for files run through `test_graph_run.py run`, which writes to the store shared by every worktree of a repository. A plan verified with plain `pytest` leaves the store as it was.

## Proposal

**A and B** are text. The opening of `testing.md` is short: the command (`python -B dev/tools/test_graph_run.py run --files <paths>`), what it records, when more than ten files needs approval, and choice 2's rule: plain `pytest` while building, a graph run to close the plan. Everything else in the file keeps its place under it.

**C** removes the verb and its parser entry from `tests/tier_inventory.py`, the lines that document it, and the tests that exercise it. A search for `tier_inventory.py for` finds nothing afterward.

**D** is a search of `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/` and `tests/README.md` for the same ideas in other words ("optional", "release-only graph", "can see it").

## Rationale

A graph that the rules treat as optional will not be used, and a store that is not written cannot show what is green. One method, written first, with the old method gone, is the cheapest fix.

## Alternatives considered

- **Reword only.** Leaves the older selector one command away.
- **Enforce by tool.** A check that refuses plain `pytest` was rejected as more mechanism; the Maintainer asked for less.

## Documentation / doctrine surface

Edited in plans: `dev/rules/testing.md`, `dev/agent_collaboration.md`, `tests/README.md`, `tests/tier_inventory.py` and its tests; the gate manifest changes at the step 2 signing.

## Evidence / verification plan

### Tests required

After the removal, `tier_inventory.py check`, `cert-files` and `release-only` still pass their tests, and a search finds no reference to the removed verb. The rewritten opening is checked by the prose gates.

#### Security preflight

The removal narrows a pinned tool and adds no input. Review reads that no release roster depended on `for`.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Agents still verify with plain `pytest`. The Cairn graph store stays near-empty after a plan archives. Someone needs `for` to find tests and the graph's own selection cannot answer.

## Scope delta

**Scope delta**: none. New work, carrying v0.9 step 2.

## Assurance path

**Assurance path**: normal. It edits rules and removes one verb of a pinned tool.
