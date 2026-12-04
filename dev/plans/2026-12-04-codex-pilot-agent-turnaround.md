# Plan: Pilot agent turnaround

**Source proposal**: [Agent turnaround](../proposals/archive/2026-12-04-codex-pilot-agent-turnaround.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Build summary

Measure a coordinator-launched agent run and carry its elapsed time into the plan's cost table.

## What exists

`intent stage --json` emits the current plan-step record. The archive joins usage and test timings independently of the agent runtime and already renders a cost table.

## The work

- Before dispatch, the coordinator captures the exact intent stage, requested model, tier, a fresh 32-hex-digit dispatch ID and an operating-system monotonic timestamp. On a returned result or failure, it calculates integer milliseconds and passes one completion record through standard input to `archive.py --record-turnaround`. An interrupted run with no return has no record.
- The command validates the JSON fields and the exact stage in the bounded local intent log. It appends one short record to `agent-turnaround.jsonl` in the existing measurement directory. Require a regular directory and a regular, single-link file. Refuse linked paths, overlarge input and unknown stage declarations. The archive reads this file with its bounded checked reader, deduplicates identical dispatch IDs, and ignores conflicting IDs. Timing cannot grant lifecycle authority. There is no effect on usage collection or Meter consent.
- Add **Agent turnaround** to the existing archive table and to `dev/plans/_template.md` and its installed copy. Join on step, requested model and tier, retaining unmatched rows. Keep any already-written usage rows when Meter is unavailable. Sum matched durations and show the run count. Update the existing measurement guide and ship the same archive code. No doctrine change.

## Scope check

The pilot covers coordinator-observed dispatches, preserves the existing timing and usage sources, and leaves runtime-wide instrumentation and the separate Meter retention repair open.

## Shown working

Time a real independent review in this plan. In `tests/test_archive.py`, exercise a completed dispatch using a stage captured before a later declaration, one identical retry, one refused unsafe input and the archive of a plan with saved usage and a different timing model. Also show a timing-only archive when Meter data is absent. Run the affected archive file and scoped prose gates. Skip a full tree run.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The plan needs two corrections before implementation. I read the committed plan and accepted proposal, the archive and intent entry points, the measurement guide, and the archive tests at `53767c5eb`. I did not run tests or a timed dispatch.

1. **Explain the table's evidence.** The accepted proposal's review requires a note beside the table that matching labels group timing and usage without proving they came from the same runs. The plan requires a join but omits that note, so readers could infer a run-level match. Add the note and check it in the archive output. Evidence: the proposal's Reviewer and Response sections and `dev/tools/archive.py`'s `_cost_table`.
2. **Check distinct concurrent dispatches.** The accepted proposal's review calls for two dispatches under one declaration to remain distinct when the stage changes before either returns. The plan checks one dispatch and an identical retry, which cannot detect collapsing separate dispatches or misattributing the second completion. Add that case to the named archive checks. Evidence: the proposal's Reviewer and Response sections and `dev/tools/_intent/cli.py`'s `_cmd_stage`.

**Foundations**:

1. **What already exists?** The archive already reads saved Meter usage and renders a cost table; `intent stage --json` supplies a declaration. The plan reuses both.
2. **Is the arc complete?** The plan names the shipped archive and template, the guide, and the public recording path. The two findings above leave the evidence explanation and attribution check incomplete.
3. **Is there a simpler set of changes?** I found no smaller change that preserves the accepted pilot. I searched the archive, templates and archive tests for existing turnaround and cost-table handling; the existing table can be extended.
