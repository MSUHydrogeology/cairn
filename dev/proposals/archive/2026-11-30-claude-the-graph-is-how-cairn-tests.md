# The graph is how Cairn tests

**Author**: Claude Sonnet 5.5 (`claude-sonnet-5-5`), Implementation
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: standard — it rewrites the testing rules and removes a verb from a tool the gate manifest pins, so its edit joins the step 2 signing.
**Plan review**: required(Internal)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md
**In brief**: The test graph is already built and qualified, but the rules still present it as an option and keep the older selector beside it; this makes the graph the one way to check a change.

## Decision summary

**The problem.** Cairn ported the test graph, qualified parallel runs on each platform and synced it with modflow_tools; the planning board marks all of that done. The rules never caught up. `dev/rules/testing.md` opens with "run the fewest checks" and mentions the graph run only as "optional pytest-xdist workers"; the instruction to verify a change with the named graph run sits in its second section. `dev/agent_collaboration.md` > "Verification" still says "at most five test files that can see it", the older selector's way of choosing. The older selector, `python tests/tier_inventory.py for`, still exists. Measured on 2026-11-30: the Mac's graph store held records for 28 files and had not been written since 11-25, consistent with plans since then being verified with plain `pytest`, which records nothing (many were prose plans that run no test file).

**The change.**

- **A.** `dev/rules/testing.md` opens with how to check a change: the exact graph command, the ten-file approval, the canary, and the `cairn` environment. The "Refresh graph evidence before archive" rules follow it directly.
- **B.** The testing lines in `dev/agent_collaboration.md` > "Verification", `tests/README.md` and the rules index (`dev/rules/README.md`) become one pointer to that opening. Only the clause "the tests written for it, and at most five test files that can see it" is replaced, by exact replacement, with a pointer to `dev/rules/testing.md`, the home of Cairn's project testing guidance; the fewest-tests principle and the sentence that it does not override the security modules and the protected-surfaces rule stay.
- **C.** `tier_inventory.py for` is removed together with what only it uses: `tests_for_paths`, `_resolve_reviewed_range`, `drop_unrelated_release_only` and `_requested_paths`, the verified `git_read` loader in `tier_inventory.py` and `hosts.release_paths`, plus the verb's help line, tests and README mention. `check`, `cert-files` and `release-only` stay; the release rosters and the release graph use them. The cut is one change, with these parts together: the loader's `B102` allowlist entry in `release/security_check.py` (the check refuses an entry that suppresses nothing); the native-only row and the `_FIRST_BINDING_MEMBERS` row for `tests/tier_inventory.py`; the removed tests, which include `test_tiers_governing_diff_refuses_target_local_path_git_route` (its subject goes with the code), the 17 `test_for_*` tests, two `test_security_check.py` ids and six `test_security_stack.py` ids. `test_release_exclusions_select_each_file_from_its_subject` stays under its ID and asserts directly that each excluded file's source names its subject's repository path, with no selector. The step 2 signing lists `tests/tier_inventory.py`, `tests/security_manifest.py`, `release/security_check.py`, `tests/test_security_stack.py` and `tests/test_security_marker.py` and every removed collection id; the Security Review owns that cut.
- **D.** Wording that makes the graph sound optional or release-only is rewritten, by one pass of `git grep -n -i` for `can see it`, `at most five`, `optional`, `release-only` and `tier_inventory.py for` over `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/` and `tests/README.md`, with the hits listed in the plan; no further search. The hits named so far are the heading "Optional parallel graph runs" in `dev/rules/development-environment.md` and a line in `dev/rules/planning-board.md`. The adopter-shipped `templates/core/dev/agent_collaboration.md` and `docs/methodology/plans.md` carry the same "five test files" sentence; it is replaced there too (choice 3), with the principle and the pointer to `dev/rules/`, and no mention of the graph, which adopters do not receive.

**Choices.**

1. **When to remove `for`.** (a) In this change, signed with step 2 (recommended). (b) Rules first, removal after the signing.
2. **Plain `pytest`.** (a) Plain `pytest` for developmental checks (a test deleted before the plan archives) and while iterating on a test; each plan then closes with a graph run, so every permanent test it touched is run through `test_graph_run.py run --files` on each required host, because only a graph run records a result (recommended). The graph runner's own tests also use plain `pytest`, since a change to the runner cannot be checked through the runner: a plan that changes `dev/tools/test_graph*.py` records its plain `pytest` command and result, and those test files still need release graph verdicts. A plan that skips its closing graph run leaves a gap, not a false pass; the rule already exists under "Refresh graph evidence before archive", and what changes is that it is written first and the older selector is gone. (b) Forbid plain `pytest`.

3. **The adopter-shipped copy.** Settled 2026-11-30 as (b): `templates/core/dev/agent_collaboration.md` and `docs/methodology/plans.md` drop the "five test files that can see it" sentence and say instead that the fewest tests that show the change is right run once, and that a project's own test guidance lives in `dev/rules/`. Cairn's own `dev/agent_collaboration.md` says the same and points to `dev/rules/testing.md`. (a) keeping the sentence, because adopters have no graph, was the alternative.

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

Edited in plans: `dev/rules/testing.md`, `dev/agent_collaboration.md`, `templates/core/dev/agent_collaboration.md`, `docs/methodology/plans.md`, `tests/README.md`, `tests/tier_inventory.py` and its tests; the gate manifest changes at the step 2 signing; with C also `release/security_check.py`, `tests/security_manifest.py`, `tests/test_security_stack.py`, `tests/test_security_marker.py` and `tests/test_security_check.py`.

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

## Security Review -- Claude Opus 5.5 -- 2026-11-30

```
Reviewed commit: 87547b03b9b4ab20499828207d76571b29cce0b8
```

**Tier**: Security Review

**Findings**

1. **Blocking. The cut reaches four frozen files, and one fails closed if missed.** `_GIT_READ` (`tests/tier_inventory.py:202`) runs `exec` at import, including inside the release reader `dev/tools/graph_release.py:296`; after C it has no caller. Removing it is safer, but `release/security_check.py` refuses an allowlist entry that suppresses nothing (lines 1030-1042), so the `("tests/tier_inventory.py", "B102")` entry at line 140 must go in the same commit. Dropping the native-only row at `tests/security_manifest.py:480` also removes two `test_security_check.py` parametrized IDs (gate manifest lines 4299, 7276); dropping `tests/tier_inventory.py` from `_FIRST_BINDING_MEMBERS` removes six `test_security_stack.py` IDs. Closing words: "C removes the `git_read` loader, its B102 allowlist entry, its `_FIRST_BINDING_MEMBERS` row and the native-only row together; the step 2 signing lists `tests/tier_inventory.py`, `tests/security_manifest.py`, `release/security_check.py`, `tests/test_security_stack.py` and `tests/test_security_marker.py`, and every removed collection ID." With that, this review accepts cutting `test_tiers_governing_diff_refuses_target_local_path_git_route`: its subject, `_resolve_reviewed_range`, is removed with it.
2. **Blocking. One release check would be lost, not moved.** `test_release_exclusions_select_each_file_from_its_subject` (`tests/test_security_marker.py:193`, release-required) is the only check that each `RELEASE_EXCLUDED_TESTS` row's test file is about its stated subject; `release_excluded_files()` checks shape only. Closing words: "The test keeps its ID and asserts that each excluded file's source names each subject's repository path, with no selector."
3. **Non-blocking. Keep the override sentence.** `dev/agent_collaboration.md:419` ends with the list that the protected-surfaces rule and security runs rely on ("It does not override the security modules, the protected-surfaces rule, ..."). Closing words: "B replaces only 'the tests written for it, and at most five test files that can see it', by exact replacement."
4. **Non-blocking. Choice 2 does not weaken certification, but the runner carve-out needs a record.** A plan that skips its closing graph run leaves a gap, not a false pass; `dev/rules/certifying-runs.md` treats a missing receipt as unpassed. Closing words: "A plan that changes `dev/tools/test_graph*.py` records its plain `pytest` command and result in the plan; the runner's test files still need release graph verdicts."

**Verdict**: REVISE (findings 1 and 2).

**Foundations.** (1) Yes: one checking method, and less executed code in a release reader. (2) Best alternative: choice 1b, removing `for` after the signing, if the Maintainer wants a smaller signing. (3) Wrong if `security_check.py` fails at the cut on a stale entry, or an exclusion row's subject drifts unchecked.

**Checked myself**: by reading and `git grep`, not by running anything: the loader and `for` code; `graph_release.py` and `test_graph_run.py:1859` use only `cert-files`, `release-only`, `classify` and `certification_files`; the git_read SHA-256 pin in `gate_manifest.json` is git_read's own row and is unaffected; frozen status of the files named above; no test, tool or security file quotes the `testing.md` opening.

**Not covered**: no test or `security_check.py` run; the graph store's own trust (receipt verification in `graph_release.py`); the Windows and Linux stores. I read the ordinary review after drafting; finding 1 adds to its finding 1.

Elapsed: unknown. Tokens: unknown.

## Response -- Claude Sonnet 5.5 -- 2026-11-30

Both reviews said revise, each with two blocking findings, and every one is accepted and folded into the text above; nothing is declined.

- **Ordinary 1 and Security 1, what C removes:** C now names the four functions, the loader, `hosts.release_paths`, the allowlist entry, the two roster rows, the removed test ids and the five frozen files the signing lists. The Security Review owns the cut of `test_tiers_governing_diff_refuses_target_local_path_git_route`, and accepted it because its subject is removed.
- **Security 2, a check lost:** `test_release_exclusions_select_each_file_from_its_subject` stays under its ID and asserts directly, without a selector.
- **Ordinary 2, two live copies:** the shipped template and `docs/methodology/plans.md` keep their sentence; choice 3 asks the Maintainer to confirm.
- **Ordinary 3 and 4, 5; Security 3 and 4:** D has a stopping point and named hits; the store finding says "consistent with"; "developmental" means a test deleted before archive; B replaces only the clause and keeps the override sentence; the runner's tests record their command and result.
- **A correction to the ordinary review:** its phrase "a test pins it" for the shipped sentence is inaccurate. No test asserts that sentence. Two tests read the shipped file for structure (a heading, roster slot markers, copy parity), and the install lock records its hash, so editing it costs a lock update, not a pinned text.
- **`RULES.md` does not exist in Cairn;** B now names `dev/rules/README.md`.

The proposal is ready for the Maintainer's Decision.

**Elapsed**: unknown. **Tokens**: unknown.

## Decision -- Maintainer (scribed by Claude Sonnet 5.5) -- 2026-11-30

**Tier**: standard

**ACCEPTED.** Asked whether to accept the proposal and its three choices, the Maintainer wrote (chat, 2026-11-30):

> "Accept this proposal as revised, then send it for planning and implementation."

He named no pick for the three choices. They are recorded as the recommended ones, taken from "as revised"; he may correct any of them:

- **Choice 1: (a).** `tier_inventory.py for` and what only it uses are removed in this change, signed with step 2.
- **Choice 2: (a).** Plain `pytest` for developmental checks and while building a test; each plan closes with a graph run of its permanent tests; the graph runner's own tests stay on plain `pytest`, with their command and result recorded.
- **Choice 3: (a).** The adopter-shipped `templates/core/dev/agent_collaboration.md` and `docs/methodology/plans.md` keep the "five test files" sentence.

He also asked, in the same message, for a separate proposal to retire `tests/tier_inventory.py` and fold its roster into the graph's config; that work is not part of this one.

**Elapsed**: unknown. **Tokens**: unknown.

## Decision -- Maintainer (amendment, scribed by Claude Sonnet 5.5) -- 2026-11-30

Choice 3 is changed from (a) to (b). Asked whether the adopter-shipped copy should keep its "five test files" sentence, the Maintainer wrote (chat, 2026-11-30):

> "Reword the shipped copy, and make it clear that project test guidance should live in the dev/rules/ folder. Our own agent_collaboration file should reflect that as well."

He named the shipped copy and Cairn's own file. I applied it also to `docs/methodology/plans.md`, which carries the same sentence and mirrors the shipped one; he may withdraw that part. Choices 1 and 2 stand.

**Elapsed**: unknown. **Tokens**: unknown.
