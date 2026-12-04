# Plan: Retire provider-log timing from Meter

**Source proposal**: [Bound Meter timing retention](../proposals/archive/2026-12-04-codex-bound-meter-wait-ledger.md)
**Status**: archived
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

## Plan Security Review -- Codex Sol (Security Reviewer) -- 2026-12-04

Keep the existing ledger refusal and apply the timing-source decision when Pulse reads saved aggregates. I reviewed the Maintainer's scope decision and the Meter and Pulse paths at `4cb8a371`. I ran one standalone Pulse probe against a synthetic report in a disposable folder using Python 3.12. I did not open the live ledger or run project tests.

1. **Validate before dropping old timing.** `dev/tools/meter.py` currently bounds, reads and validates the saved ledger before scanning provider sources, then validates the replacement before renaming it (lines 1446–1454 and 4686–4694). Preserve that order and the existing legacy validation, including the records being retired. An invalid saved ledger must still refuse even with valid consent and new input ready to refresh. Use one public `refresh --json` case with an invalid saved usage record or checkpoint and assert a closed refusal, no provider-log read, and byte-for-byte preservation of the ledger and prior project export. Reuse the no-consent check for the separate consent boundary.
2. **Apply the retirement to saved aggregates Pulse can still read.** `dev/tools/pulse.py` accepts older sanitized aggregates through `--meter-aggregate` and displays their numeric waits (lines 1126–1134 and 1380–1405). I ran the committed `pulse.py` with `--meter-aggregate meter.json --json` and a synthetic version-4 report containing one 123 ms wait. The command exited 0 and reported that wait. Fresh Meter exports alone leave this route available. Preserve validation and usage from older aggregates but make Pulse show provider wait observations as unknown in JSON and text. Check this through the standalone entry with a valid old aggregate containing both usage and a measured wait. Preserve explicitly supplied test and artifact reports.

**Foundations**

1. **What already exists?** Meter already has a bounded ledger loader and an atomic writer. Both Pulse output forms use the same report reader.
2. **Is the arc complete?** Cover the malformed-ledger refusal and standalone reads of saved aggregates alongside the ordinary review's fresh migration check.
3. **Is there a simpler set of changes?** Reuse the existing ledger validation order and normalize the retired fields at Pulse's shared read boundary.


## Plan review response

Validate saved usage, cursors and legacy waits before reading provider
sources. Exercise a valid legacy ledger containing a measured wait and a
malformed ledger with pending provider input. On refusal, check that no
provider source is opened and both saved files preserve their bytes.
Normalize saved provider timing at Pulse's shared aggregate reader. Verify
unknown timing and preserved usage through standalone Pulse in JSON and text,
and verify fresh Pulse after the ledger migration. Replace the mapped-command
test's retired expectation.

## Implementation checks

Five named Meter cases passed. The migration kept usage, stages and
checkpoints, and both Pulse forms showed legacy timing as unknown. A malformed
saved cursor refused before provider enumeration and preserved the ledger and
export. No-consent, three-provider attribution, and repeat-refresh checks
passed. The two shipped mirrors and the prose gates passed.

## Code review -- Codex (Reviewer) -- 2026-12-04

Recent usage recovery is broken by a remaining reference to a removed loop variable. I read implementation `25ac1d40`, the migration and Pulse paths, and the recorded focused results. I did not rerun tests or open the live ledger.

1. **Restore recent usage recovery.** `dev/tools/meter.py::_recover_retained` now loops over `prior[name]`, but the enclosing loop that defined `name` was removed with wait recovery. A `refresh --recover-recent` that reaches this function raises `NameError` instead of recovering retained usage. Iterate over the retained events explicitly in both Meter copies, and exercise the public recovery route with retained usage and stage attribution. The five recorded cases cover ordinary refresh but do not establish this route. Evidence: `_recover_retained` and its caller `_refresh_ledger` in `dev/tools/meter.py`.

**Foundations**:

1. **What already exists?** The ledger loader validates old waits before the atomic replacement, and Pulse validates older aggregates before hiding their retired timing.
2. **Is the arc complete?** The migration, mirrors and focused refusal checks are present; recent usage recovery remains broken until the finding is closed. The planned live refresh remains outstanding.
3. **Is there a simpler set of changes?** Keep the existing event-recovery path and remove only the retired wait branch; no replacement collector is needed.

## Code review response

Fixed the retained-usage loop to read the event list directly. The focused
migration test now also runs public recent recovery and compares intention
attribution and usage after recovery. That check passed.


## Implementation closeout

The live refresh used the existing consent and saved a 47.8 MiB ledger and
fresh project summaries with no provider timing. It recovered attributed
usage for all three Step 2 plans. Coverage remains partial with
`source_too_large`: the active Codex transcript measured 526.8 MiB against
the existing 512 MiB per-log limit.

## Plan costs

Saved Meter report age 14 min. Overall coverage is unknown. Recent attribution recovery was partial. 8533 project replies have no plan assignment.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| security-plan-review | gpt-6.2-sol | high | 30 | 580794.8 | none | unknown |
| code-review | gpt-6.1-terra | medium | 10 | 341257.8 | none | 87.105 s (1 run) |
| archive | gpt-6.2-sol | high | 17 | 1693884.6 | none | unknown |
| verification | gpt-6.2-sol | high | 6 | 523514.2 | none | unknown |
| code-review | gpt-6.2-sol | high | 9 | 759815.6 | none | unknown |
| plan-review | gpt-6.1-terra | medium | 18 | 326194.8 | none | unknown |
| implement | gpt-6.2-sol | high | 11 | 951712 | none | unknown |
| plan | gpt-6.2-sol | high | 20 | 1614113.4 | none | unknown |

Commits: 9 before the archive commit (changed the plan or name it).
