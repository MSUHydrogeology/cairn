# Plan: Keep applicable results when a checkout changes during graph runs

**Source proposal**: dev/proposals/archive/2026-12-03-codex-retain-graph-results-during-edits.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md

## Build summary

Keep graph results for unchanged promises and test inputs when another checkout changes during a run.

## What exists

The ordinary runner already captures an acquisition snapshot and uses a writer lock. Its binding can refuse publication when watched inputs change. The graph selector already compares promises and tracked test inputs, and the native release path has its own receipt admission.

## The work

- Give each committed ordinary invocation one clean checkout, owned by the run and attached to the same Git store. Use the same inputs for worker execution, collection proof and acquisition. Refuse publication from an uncommitted or uncertain acquisition rather than silently substituting a clean commit. Clean only the checkout this invocation created.
- Under the existing writer lock, compare acquisition with the checkout receiving the results through the existing promise and guard selector. Keep a receipt only when the test, collection, environment and applicable inputs can be verified. Keep the existing newer-failure cutoff and evidence merge. An edit and revert in the active checkout must never masquerade as proof of what a worker read.
- Keep the named route, approval limit, environment checks and store format. Keep release admission separate unless the native writer can reuse a comparison without changing its proof. Update `dev/tools/test_graph_run.py`, its existing tests and the local testing guidance with the rules for acquisition and reuse. Update affected promises and their guards.

## Scope check

Preserves the accepted proposal.

## Shown working

Use the existing graph fixture with two test files and two worktrees. Check an unrelated pass survives a guarded edit, a promise-preserving implementation edit retains its eligible results, a changed test or doubtful input withholds only the affected receipt, and a concurrent newer failure still wins. Include an edit and revert during the run. Confirm the rerun list names the one affected file, and exercise the native release route only if touched. Use the smallest relevant cases for changed cross-platform behavior.
