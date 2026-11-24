# Plan: Put testing promises with their owners

<!-- claim-check-allow: dev/rules/testing.md -->

**Source proposal**: dev/proposals/archive/2026-11-23-claude-faster-testing.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Define how Cairn records source-owned promises and make the existing test-cut report work during the migration.

## Build summary

Cairn gets one guide to source promises and test guard declarations. Its own test-coupling tool, its installed twin and their tests become the first group to use them. The existing advisory report can recognize either declaration during migration.

## Source proposal

The [Step 2 Decision](../proposals/archive/2026-11-23-claude-faster-testing.md) approved the full promise inventory, selective testing and the complete graph for certification. This plan delivers the promise convention and first cohort. Remaining Step 2 groups stay on the board under the same Decision.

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
