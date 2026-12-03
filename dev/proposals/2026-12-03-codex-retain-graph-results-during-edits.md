# Keep valid graph results when work changes during a run

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md

## Decision summary

Save each test result that still applies when files change during a graph run, and show which results need another run.

## Context

The v0.10 board records three all-or-nothing losses during the v0.9.1 cut. `dev/tools/test_graph_run.py` can already save partial work, but its run binding can refuse publication after any watched input changes. [v0.10 roadmap](../PLANNING.md#v010)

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
