# Plan: Keep applicable results when a checkout changes during graph runs

**Source proposal**: dev/proposals/archive/2026-12-03-codex-retain-graph-results-during-edits.md
**Status**: archived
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
- Keep the named route, approval limit, environment checks and store format. Keep release admission separate unless the native writer can reuse a comparison without changing its proof. Change `dev/tools/test_graph_run.py` and its byte-identical installed counterpart at `templates/modules/default-on/test_graph_run.py` together. Update the focused runner tests, local testing guidance, affected promises and their guards.

## Scope check

Preserves the accepted proposal.

## Shown working

Use the existing graph fixture with two test files and two worktrees. Change and restore a guarded input in the editing checkout during the run. Verify the child reads the acquired input. Check an unrelated pass survives a lasting guarded edit, a promise-preserving implementation edit retains its eligible results, and a concurrent newer failure still wins. Confirm the rerun list names the one affected file. Verify that a changed test, disturbed or unavailable acquisition, or changed environment cannot publish affected green results. Check installed-runner parity. Time clean-checkout setup on one named run and compare it with the rerun time it avoids. Exercise the native release route only if touched and use the smallest relevant checks for changed cross-platform behavior.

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

## Code review -- Codex (Reviewer) -- 2026-12-04

The implementation needs an authorized scope decision and recorded verification before closeout. I read implementation `771a57166`, its changed tests, the accepted proposal and the plan. I did not run tests or time a checkout; the coordinator is handling verification and graph refreshes.

1. **Account for the archive-rule change.** The accepted proposal changes the runner and local testing guidance while retaining release criteria. It does not authorize removing the requirement to refresh each plan's affected graph results before archive. `dev/agent_collaboration.md` and `dev/rules/testing.md` now permit archiving before that refresh and grouping it later. Restore the prior requirement, or record this as a scope delta and obtain the Maintainer's explicit allowance. Evidence: the proposal's Documentation / doctrine surface and the two changed rules in `771a57166`.
2. **Record the required checks and cost comparison.** The plan requires a concurrent newer-failure check, disturbed or unavailable acquisition refusal, installed-runner parity and a measured checkout setup time compared with the rerun time avoided. No implementation verification or timing is recorded in the plan or implementation commit. Record the commands, interpreter, results and measured comparison, or identify any unmet check; the coordinator's pending verification can provide that evidence. Evidence: this plan's Shown working and commit `771a57166`.

**Foundations**:

1. **What already exists?** The implementation reuses the selector, writer lock, failure cutoff and shared Git store; the fixture exercises private acquisition across several caller edits.
2. **Is the arc complete?** The runner and installed twin are changed together. The rule scope and required evidence above remain open; I did not independently establish cross-platform behavior.
3. **Is there a simpler set of changes?** Reusing the existing selector and writer keeps the change within the chosen design. I found no smaller way to prove an edit and revert did not alter the worker's inputs.

## Closeout -- Codex -- 2026-12-04

**Scope delta authorized by the Maintainer:**

> Do not wait to archive plans based on test graph runs. Their own tests indicate the tests are complete. Test graph runs should still happen in logical batches.

Cairn's local collaboration and testing rules now follow that direction. This addresses the first review finding.

Focused `python -B -m pytest -q tests/test_test_graph_port.py -k …` runs covered 25 cases on macOS Python 3.13.13. Two fixture corrections passed their focused retries. The checks exercised caller edits and reverts, a private input change, dirty-input and environment refusals, a newer failure, worker loss, resume, and named approval. The lasting-edit case passed natively on Linux and Windows. The installed runner matches the local one byte for byte. Native release admission was outside this change.

On Mac the private checkout took 0.75 seconds to set up and verify on a real named run. The graph had recorded 9.05 seconds for the archive file alone, so preserving even that one result avoids more time than this setup adds. This addresses the second review finding.

## Plan costs

Saved Meter report age 2116 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 6 before the archive commit (changed the plan or name it).
