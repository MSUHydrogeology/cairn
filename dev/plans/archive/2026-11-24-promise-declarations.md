# Plan: Put testing promises with their owners

**Source proposal**: dev/proposals/archive/2026-11-23-claude-faster-testing.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Define how Cairn records source-owned promises and make the existing test-cut report work during the migration.

## Build summary

Cairn gets one guide to source promises and test guard declarations. Its own test-coupling tool, its installed twin and their tests become the first group to use them. The existing advisory report can recognize either declaration during migration.

## Source proposal

The [Step 2 Decision](../../proposals/archive/2026-11-23-claude-faster-testing.md) approved the full promise inventory, selective testing and the complete graph for certification. This plan delivers the promise convention and first cohort. Remaining Step 2 groups stay on the board under the same Decision.

## Scope

Add `dev/rules/testing.md` and route to it from `RULES.md`. Explain ownership by callable behavior, grouping of private helpers and generated copies, Markdown contracts, and exact `Guards:` relationships. Include the existing promise-only test and protected-check rules. Existing execution and release rules apply until the graph's certification cutover.

Add source promises to `dev/tools/test_coupling.py` and its identical installed twin. Map its helper functions to the behavior they support, and migrate the test module's header. Make the report recognize a nonempty `Guards:` list and retain its recognition of existing `Promises:` lists, report shape, advisory scope, and parse-only behavior. Use the existing fixtures to show both formats and missing declarations.

**Reuse.** The twin files match and `scan` already reads each test's module docstring. Extend this check in place. The report has no role in selection, test execution or certification.

### Documentation / doctrine surface

Cairn's testing rule and router, the tool docstrings and a descriptive changelog entry. The graph's adopter packaging stays in v0.10.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Write the declaration and ownership rules and route them | None | `dev/rules/testing.md`, `RULES.md` |
| C2 | Use the rules on the coupling tool and test, and keep mixed declarations readable | C1 | Existing tool and twin, `tests/test_test_coupling.py`, `CHANGELOG.md` |

## Acceptance criteria

The guide gives callable, helper, Markdown and test owners a clear place to put each promise or guard, and separates a test from review or prose evidence. The migrated tool states what callers can rely on. Its installed CLI recognizes new and old declarations, keeps detecting missing ones and has byte-identical twins. The current execution rules remain in effect while the graph is built.

## Scope delta

**Scope delta**: preserved across Step 2. The rest of the inventory and graph work remain explicit on the board.

## Verification

Use the existing coupling CLI checks that demonstrate declarations, parse-only private reach and installed behavior. Run the selected cases once, compare both twins, and run the prose gates. Use scoped finalization for the installed tool if its recorded bytes change. Diagnose any expected pinned surface changes for Step 2 signing and leave that authority operation separate.

## Plan review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commit**: 04db2122b07a71ccdd44139420eb0c9b6f0554c9
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

The plan establishes a source-owned promise convention with one small, independently finishable migration, while leaving the existing report useful throughout the transition.

1. **Should this happen as framed?** Yes. Proposal D calls for callable promises, helper ownership, Markdown contracts and exact test guards; C1 defines their homes and C2 applies them to the tool and its tests. The plan preserves current execution and release rules until graph cutover, and the remaining inventory stays on the board.
2. **Best alternative.** Extend the existing scanner in place: `dev/tools/test_coupling.py` reads module docstrings in `scan`, and the installed twin contains the same check. This avoids a second declaration reader and preserves the report's advisory role. The guide addresses agents at the point of authoring; the router gives it an authoritative home.
3. **What would show it wrong?** A new guard declaration that is missed, an old promise declaration that stops being recognized, a missing declaration that passes, or a scan that executes project code would violate the plan. `tests/test_test_coupling.py` already drives the installed CLI with declared and missing fixtures and checks that project code did not run; extending these fixtures covers the transition. The plan calls for twin comparison and scoped finalization.

**Coverage and gaps.** Static review of the committed plan, accepted proposal D and E, scanner and existing tests. Searches for `Promises:`, `Guards:` and `test_coupling` found the existing reader and test fixtures, with the old declaration as a positive control; no separate guard reader appeared in the searched tools, module templates and test file. No tests, implementation, certification, full inventory or Security Review were performed. The guide's actual wording and the selected test cases remain to be reviewed as implementation.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: 04db2122b07a71ccdd44139420eb0c9b6f0554c9
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: about 1 minute
**Tokens**: unknown

The first migration gives tests a way to name what they guard while keeping
today's release evidence requirements in force.

1. **Should this happen as framed?** Yes. C1 keeps the protected-test rules and
   delays changes to execution and release rules until graph cutover. C2 gives
   declarations advisory value only (`Scope`, `Acceptance criteria`).
2. **Best alternative.** Extend only the declaration check after
   `ast.get_docstring`. The existing scanner resolves project paths and parses
   test source as text. The self-hosted and installed sources have the same
   Git blob (`dev/tools/test_coupling.py`, lines 191–249, and
   `templates/modules/team-gated/test_coupling.py`).
3. **What would show it wrong?** A valid legacy list stops counting, an empty
   `Guards:` block counts because another section has a bullet, or the report
   runs project code. The legacy check scans every later line. The installed
   CLI fixture already covers private reach and non-execution
   (`dev/tools/test_coupling.py`, lines 207–213, and
   `tests/test_test_coupling.py`, lines 58–101).

**Does any rule weaken or disappear?** No. The current three-platform
certification rules, protected cuts and signed prior-anchor collection stay
in their existing homes (`dev/rules/certifying-runs.md`, lines 5–41,
`dev/rules/protected-surfaces.md`, line 43, and
`release/REANCHOR_RUNBOOK.md`, lines 149–164).

**Coverage and gaps.** Static read of C1/C2, the accepted proposal, the existing
reporter, installer mapping and test fixtures. The board keeps the three
upstream tools license-blocked and adopter packaging in v0.10
(`dev/PLANNING.md`, lines 36–38 and 79). No tests, reproduction,
implementation, licensing assessment or certification were performed.

## Implementation verification -- Codex -- 2026-11-24

Implementation `8e642b31` and installed hash `22bb0d1e`. The two selected coupling CLI cases passed once on Python 3.13.13 in 33.80 seconds. They cover a nonempty `Guards:` list, an empty list before an unrelated bullet, the existing legacy declaration, and parse-only behavior through the installed copy. The twins match, 75 recorded files passed installed integrity, and claim, link, snippet and neutrality checks passed. The changed fingerprints for both copies and the existing test remain with Step 2 signing. Certification and signing were outside this run. Elapsed and tokens unknown.

**Benefit versus cost**: worth it -- Cairn can move promises to their owners while the existing reporter understands both test forms. The two cases took 33.80 seconds and no test case was added. Revisit the legacy syntax after the remaining migration.

## Code review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commits**: 8e642b31c88f959e0b9e8ee74feb25ab5f92c844, 22bb0d1eda12eeb6610c9f033dc8454524399495
**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Blocking finding.** `scan` checks legacy `Promises:` only when there is no `Guards:` header. A test docstring with an empty `Guards:` section followed by a valid `Promises:` list is therefore reported missing a declaration, although the previous scanner recognized it and the plan and module contract say either declaration counts. Check both forms independently, while still rejecting an empty guard followed by an unrelated bullet. The selected fixtures cover each form separately, not this combination.

**Evidence and limits.** Read both implementation diffs, the guide, scanner, changed fixtures and plan acceptance and verification. The new guard fixture exercises the installed CLI and parse-only behavior; the recorded verification reports the two selected cases, twin comparison and prose and integrity checks passed. The rules retain current execution and protected-test requirements. No tests were rerun, and this pass did not independently verify installed integrity, certification, signing or conduct Security Review.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

**Reviewed commits**: 8e642b31c88f959e0b9e8ee74feb25ab5f92c844, 22bb0d1eda12eeb6610c9f033dc8454524399495
**Obligation**: Internal Security Review
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The declaration convention lets authors migrate tests while the same advisory
report reads their docstrings as text.

**Foundations**

1. **Should this happen as framed?** Yes, once both formats can coexist. `scan` parses test source without importing it and returns an advisory finding (`dev/tools/test_coupling.py`, lines 215–249 and 270–283).
2. **Best alternative.** Keep the next-nonblank-line check for `Guards:` and fall back to the existing legacy check whenever there is no valid guard list (`dev/rules/testing.md`, lines 27–31).
3. **What would show it wrong?** An empty `Guards:` section followed by a valid `Promises:` list sets `missing_promises`, because the header alone skips legacy detection (`dev/tools/test_coupling.py`, lines 227–249).

**Blocking findings.** Accept either declaration independently. Also assert the
exact `test_unit.py` report row in the empty-guard case. Its existing
first-row and strict-exit assertions can pass from the missing declaration in
`test_helper.py` alone (`tests/test_test_coupling.py`, lines 115–128, and
`dev/tools/test_coupling.py`, lines 250 and 281).

**Does any rule weaken or disappear?** The guide routes to the existing release
and test-cut rules. The changed files leave certification, protected rosters
and signed prior-anchor collection in force.

**Evidence and limits.** Traced the installed CLI to the parser and checked the
committed twins share a blob whose SHA-256 matches the lock entry. The test's
execution markers are relative to the inherited working directory, while its
assertions look under the fixture root. The parse-only conclusion comes from
the source trace. This pass ran no tests, reproduction, full installed-integrity
check, certification or signing.

## Implementation closeout -- Codex -- 2026-11-24

The routed guide describes callable, helper and Markdown ownership and test guard links. `cbc91a7c` closed both reviews' parser and test findings. The existing fixtures now verify either declaration form, report an empty guard on the exact file, and run the installed tool from the fixture root so execution markers would be detected. Two wording assertions were removed. Both focused cases passed in 31.46 seconds. The twins match, and scoped finalization in `c6546e7f` left 75 recorded files matching. No whole suite, certification or signing ran.

Remaining: Record the changed fingerprints at Step 2 signing. Home: `dev/PLANNING.md`, Step 2 signing.

The local Meter export has no per-plan measurements for these steps. Elapsed and tokens unknown outside the recorded test durations.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Close reviewed promise cohort | gpt-6.2-sol | high | 10 | 150361.6 | unknown |
| C2 | gpt-6.2-sol | high | 60 | 5180386.4 | unknown |
| C1 | gpt-6.2-sol | high | 4 | 378826.2 | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
