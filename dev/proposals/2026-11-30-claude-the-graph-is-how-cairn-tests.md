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

## Review -- Claude Sonnet 5.5 -- 2026-11-30

```
Reviewed commit: f670eca01413a3e2ab41aec1f28dbb0e052d99d4
```

**Tier**: usual

**Steelman.** One written way to check a change, with the dead alternative removed, is cheaper than two. Claims 1, 2 and 5 hold: `dev/rules/testing.md` opens "Run the fewest checks" and calls the graph run "optional pytest-xdist workers", the named run sits in "Refresh graph evidence before archive"; `agent_collaboration.md` line 419 still says "at most five test files that can see it"; the board's step 2 rows are done.

**Findings**

1. **Blocking. C is not specific enough to plan, and it reaches protected code.** The proposal names "the verb and its parser entry". In `tests/tier_inventory.py`, `for` is `tests_for_paths`, `_resolve_reviewed_range`, `drop_unrelated_release_only` and `_requested_paths`; the verified `git_read` loader (lines 98-202) is used only there (lines 598, 703). `tests/test_security_marker.py:202` calls `tests_for_paths`, and `tests/security_manifest.py:480` lists `test_tiers_governing_diff_refuses_target_local_path_git_route` as a native-only security test. The `git_read` pin also appears in `release/security_check.py:140` and `tests/test_security_stack.py:2261`. Closing words: "C removes `tests_for_paths`, its helpers, the `git_read` loader and `hosts.release_paths`, or keeps each named item and says why; it names the security tests (`test_tiers_governing_diff_refuses_...`, 17 `test_for_*` functions, `test_release_exclusions_select_each_file_from_its_subject`) it removes or rewrites, and the Security Review pass owns that cut."
2. **Blocking. D misses two live copies.** `templates/core/dev/agent_collaboration.md:434` (shipped; a test pins it) and `docs/methodology/plans.md:372` carry the same "five test files that can see it" wording. Adopters have no graph. Closing words: "The shipped template and `docs/methodology/plans.md` keep that sentence, because adopters do not receive the graph; the Maintainer's Decision confirms."
3. **Non-blocking. D has no stopping point.** Closing words: "One pass of `git grep -n -i` for `can see it`, `at most five`, `optional`, `release-only` and `tier_inventory.py for` over the listed files, with the hits listed in the plan; no further search."
4. **Non-blocking. The cause is one explanation, not shown.** Measured: `board-darwin.json` has 28 `files` records, modified 2026-11-25 08:31, and 141 `certification` rows. Of 101 plans archived since 11-25, none mention `test_graph_run`, and most are prose or rule plans that run no test file, which would also leave the store unwritten. Say "consistent with" rather than "because".
5. **Non-blocking. Choice 2's line is soft.** Define "developmental" as "a test deleted before archive"; "iterating on any test" is open-ended. Only the code reviewer can enforce the closing run; the existing "Refresh graph evidence before archive" already asks for it, so say what changes.

**Verdict**: REVISE (findings 1 and 2).

**Foundations.** (1) Yes, as framed: the old selector and "five files" rule compete with the graph (`testing.md`, `agent_collaboration.md:419`). (2) Best alternative: A, B and D now; C after the signing (choice 1b), because C touches a pinned tool, a security test and a pin. (3) Wrong if a plan still passes review with an unwritten store, or if removing `for` leaves `git_read` dead under a live pin.

**Checked myself**: items 1-6 above by reading and `git grep`; `check`, `cert-files` and `release-only` do not call `for`'s functions, and neither `RELEASE_PROCESS.md` nor `certifying-runs.md` names `tier_inventory`. `tests/gauge.py` and `tests/test_security_stack.py` do not call `for`; the latter lists the file in its binding set. Gate manifest: `frozen_files` pins the tool, and the 26 `for` test IDs sit in `collection`.

**Not covered**: no test was run; `RULES.md` does not exist here (`dev/rules/README.md` is the index); the Windows and Linux stores; whether the 28 records' contents are right. This pass is over 300 words because it checks six claims.

Elapsed: unknown. Tokens: unknown.
