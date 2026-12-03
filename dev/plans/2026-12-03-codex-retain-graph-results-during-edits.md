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

## Plan review -- Codex (Reviewer) -- 2026-12-03

**REVISE.** I read the accepted proposal, plan, testing and certification rules,
the ordinary runner's acquisition and refusal paths, and the graph fixture. I
compared the shipped and local runner bytes. I did not run tests or measure a run.

1. **The shipped runner is missing from the work.** The local runner and
   `templates/modules/default-on/test_graph_run.py` are currently byte-identical
   (`cmp -s`); adopters receive the latter. The plan names only the local runner.
   Name the shipped twin and preserve its parity, with an applicable check.
2. **The accepted proof and cost checks are incomplete.** The proposal's
   Response requires the public fixture to prove the child reads the acquired
   input during an edit and revert, and that a disturbed or unavailable
   acquisition never goes green. It also requires timing one named run's clean
   checkout setup and rejecting recurring machinery that costs more than the
   reruns saved. The plan's edit-and-revert and doubtful-input language does not
   specify those observations or the timing. Add them to Shown working, including
   a changed-environment refusal from the proposal's verification plan.

**Foundations**:

1. **What already exists?** `run_command` and `_run_binding_refusal` in
   `dev/tools/test_graph_run.py` capture and recheck inputs; the graph fixture in
   `tests/test_test_graph_port.py` exercises a changed checkout and partial saves.
2. **Is the arc complete?** Not yet: the shipped runner and the accepted proof
   and cost checks above need explicit homes. The release route stays separately
   admitted, as the plan says.
3. **Is there a simpler set of changes?** Reuse the existing selector, writer
   and fixture as planned; I found no simpler alternative that also proves what
   the worker read during a temporary edit.

I did not verify cross-platform checkout behavior, interrupted cleanup, or the
new comparison's implementation; those remain open until implementation.
