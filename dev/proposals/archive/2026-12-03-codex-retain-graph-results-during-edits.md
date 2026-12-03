# Keep valid graph results when work changes during a run

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md

## Decision summary

Run finished-code checks from a stable checkout so the graph can keep passing results that still apply while another checkout changes.

## Context

The v0.10 board records three all-or-nothing losses during the v0.9.1 cut. `dev/tools/test_graph_run.py` can already save partial work, but its run binding can refuse publication after any watched input changes. [v0.10 roadmap](../../PLANNING.md#v010)

## Proposal

Keep the existing acquisition snapshot and its worker and environment checks. Compare the tree seen by the test with the tree at publication using the existing promise and guard selector. Keep the exact result for each file whose executable test and affected inputs can be verified; withhold results with a changed or unreadable input, changed collection, or doubtful acquisition. A temporary edit that was reverted while a test ran cannot be treated as proof of what it saw. Retain locked publication, the newer-failure cutoff and existing release receipt admission. Reuse the native release writer where it can prove exact acquisition and current applicability; a development pass cannot acquire release authority by this change.

## Rationale

A long run can deliver useful evidence for unchanged promises while development continues. Saving that evidence avoids paying twice for the same run.

## Alternatives considered

Keeping the current refusal is simpler for the writer but wastes valid passes. Locking the whole checkout while tests run would slow unrelated work and still would not establish what uncooperative writers did.

## Documentation / doctrine surface

Update the graph runner and local testing guidance. No new store format, public launch route, weaker release criterion or change to the file-count limit is proposed.

## Evidence / verification plan

Use the existing public graph fixture with two test files, one guarded input edit, and a concurrent later failure. A body-only change with unchanged promises should keep eligible results. A changed test, an uncertain read or a changed environment must withhold its result. Exercise the native route if the implementation changes it. Compare the rerun list with the expected single affected file.

## Signals the change is wrong

A valid unrelated pass is lost, an ambiguous run turns green, or an older result overwrites an applicable newer failure.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra -- 2026-12-03

**Tier**: usual

**REVISE.** Retaining results whose actual inputs remain applicable would save
work without relaxing certification. I read the proposal, the testing and
certification rules, and the ordinary writer and launch checks at
`dev/tools/test_graph_run.py:3377`, `:3471`, and `:3835` at commit `55cec6b22`.
I did not run tests or reproduce a concurrent edit.

**Finding:** The proposed comparison cannot by itself establish what a test
read. An input can change after acquisition, be read by the test, and be
restored before publication; the two snapshots then agree. The proposal says
not to accept that case, but does not say how it will detect it or establish
an equivalent stable acquisition. Specify a feasible way to establish the
test's inputs throughout its run, or define a conservative refusal when that
cannot be established. Add a public-route check that changes and restores a
guarded input while the test is running and shows that its result is withheld.
Without this, the stated benefit and the refusal cannot both be assessed.

**Foundations**:

1. **Should this happen as framed?** Yes, if the actual test inputs can be established; otherwise retain the refusal for uncertain results.
2. **How does it fit the project?** It builds on the existing partial writer and selector while preserving the certification and environment checks.
3. **Best alternative.** Keep the present refusal; it loses work but has a simpler publication boundary.
4. **What would show it wrong.** An ambiguous result becoming green, a newer applicable failure being displaced, or the added machinery costing more than the runs it saves.

The proposed guidance update has no rule text yet, so I cannot assess whether
any existing rule weakens or disappears. The release route and cross-platform
behavior remain unverified by this review.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted the finding. The launch and publication snapshots alone do not prove what an active test read. Run a committed candidate in one separate, run-owned checkout per invocation. Reuse the existing clean worktree path and shared Git graph store. Capture the candidate and collected inputs at launch. Keep separate checkout contents stable for the duration of the tests, and withhold evidence if their files, tracking, collection or environment cannot be verified. An ordinary run from an editing checkout may keep evidence already recorded before a discovered change, but cannot publish later passes as proven from two equal observations alone. A run must never silently substitute committed content for edits the operator asked to test.

When reporting against the updated checkout, compare the documented test and guarded inputs from the run with the current ones. Keep the results that still apply, including on the existing native release route, under its independently verified acquisition and current writer rules. Use the public graph fixture to change and restore a guarded input in the working checkout while its stable acquisition runs. Verify the child reads the acquired input, a lasting input edit leaves only its affected file due, and a disturbed or unavailable acquisition never goes green. Time the extra clean-checkout setup on one named run; the plan should reject recurring machinery that costs more than the reruns it saves.

**Scope delta**: preserved.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the Step 0 decision batch:

> Great, I accept all three of those proposals as revised.

Scribed by Codex.
