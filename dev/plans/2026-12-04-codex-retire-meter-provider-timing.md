# Plan: Retire provider-log timing from Meter

**Source proposal**: [Bound Meter timing retention](../proposals/archive/2026-12-04-codex-bound-meter-wait-ledger.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Restore Meter refresh by removing provider command timing while retaining its usage counts and plan assignments.

## What exists

Meter's private ledger keeps normalized provider command timings separately from usage. A local read-only refresh prepared a 66.1 MiB ledger against its 64 MiB limit. The timing records alone used 18.4 MiB. Coordinator turnaround and Cairn test durations already use their own measurements tied to intent stages. Pulse gets Meter's usage and wait fields from the sanitized project report.

## The work

- In Meter and its byte-identical shipped twin, retire provider command extraction, attachment, recovery and reporting. Keep provider timestamps where they identify and attribute usage. Keep existing consent, log bounds, usage deduplication, source checkpoints and plan attribution.
- Read and validate the existing ledger before replacing it atomically. Keep the compatible `waits` field empty on new writes, and leave the sanitized report's wait coverage unknown. This unblocks usage refresh without an in-place ledger edit, reset, extra scan or new file. Pulse continues to read Meter's sanitized aggregate for this view. Its explicitly supplied test and artifact reports remain available.
- Update the measurement guide. The existing coordinator and test-run measurements linked by intents remain the timing sources for plan costs. This work makes no doctrine or timing-recorder change.

## Scope check

The Maintainer's timing-source decision in the source proposal authorizes retiring provider timing in place of compacting it. Intent-linked timing remains in its current home.

## Shown working

Exercise Meter's public refresh with a mapped provider command and usage reply. Confirm the command supplies no timing, its reply retains the intent-stage assignment, and a repeated refresh preserves the count. Verify the current ledger opens without reset, old provider timing leaves the saved ledger, and Pulse reads the current sanitized usage. Use a focused no-consent or invalid-input case to guard the read boundary. Run the live Meter refresh after review and read the three Step 2 plan totals. Check the shipped twin and changed guidance. No broad test run.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The migration needs an explicit check of the retired report and its existing tests. I read the accepted proposal and Maintainer's scope decision, the plan, the Meter ledger and Pulse report readers, and the measurement guide at `4cb8a371`. I did not open the live ledger or run tests.

1. **Check the old measured-wait transition end to end.** The plan says old timing leaves the ledger and Pulse reads usage, but does not require showing that a previously measured wait is no longer reported as an observation. `tests/test_meter.py::test_a_test_command_wait_counts_only_under_a_mapped_label` currently asserts the behavior being retired, and `dev/tools/pulse.py` renders a nonempty `wait.observed` as measured executions and durations. Update the affected existing expectations and exercise a valid old ledger containing a measured wait through refresh and Pulse: usage and stage assignment survive, the stored waits are empty, and Pulse says observed timing is unknown rather than zero or an old measurement.

**Foundations**:

1. **What already exists?** Meter's validated ledger and atomic writer, sanitized report and Pulse reader provide the migration path; coordinator and test-run timing already have separate intent-linked sources.
2. **Is the arc complete?** The plan names both Meter copies, the guide, attribution and the live refresh. The report transition and existing expectation above need explicit verification.
3. **Is there a simpler set of changes?** Retire the provider timing at its existing collection and report path and reuse the compatible report shape; no new ledger or collector is needed.
