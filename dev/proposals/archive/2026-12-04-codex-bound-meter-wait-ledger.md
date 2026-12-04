# Keep Meter refreshing when command history grows

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Restore Meter refresh by compacting command timing evidence and keeping usage totals and plan attribution intact. Keep verified timing in Pulse and report it as unknown for any period whose evidence can no longer support it. Keep the 64 MiB ceiling and open the current ledger in place.

## Context

A read-only refresh built a 66.7 MiB ledger and stopped at the 64 MiB write limit. Individual wait entries occupied 18.9 MiB of the proposed ledger. All 17,490 wait entries in the last saved ledger were unclassified, so none contributed to its wait report. `refresh --recover-recent` can improve attribution but requires the same timing and classification. It cannot turn one of these records into a measured wait.

## Proposal

- Keep the existing usage fold, source checkpoints, and plan-stage matching. For commands with unusable timing or classification, keep only what is needed to recognize conflicts and show that coverage is incomplete. Never promote a conflicted or copied command to a verified measurement. Use the existing retention window to settle timing only when later evidence cannot change the result. Retain enough identity and time information during that window to join retries and duplicates.
- Bound measured timing too. Settle completed days into the existing Pulse totals, preserving execution count, total execution time, and elapsed time with overlapping runs counted once. Keep recent records for attribution recovery. Where a late or incomplete observation cannot be reconciled after the cutoff, leave timing coverage unknown and keep usage accounting independent.
- Read the current ledger, validate the compacted result and replace it through Meter's existing atomic write. Keep the current ceiling, consent file, source paths, and report privacy. A refusal identifies the failing limit without including log contents or private paths.

## Rationale

Usage and wait measurements serve different questions. Unsupported command records should neither exhaust space needed for usage nor be treated as measurements. Reusing the existing refresh and retention path keeps this out of archival and avoids another scan.

## Alternatives considered

A higher byte limit gives temporary space without addressing recurring growth. Resetting the ledger would discard previously counted usage and attribution. Both keep the underlying problem.

## Documentation / doctrine surface

Update `dev/tools/meter.py` and its shipped twin `templates/skills/_lib/meter.py`, and describe retention at the existing Meter documentation home. No doctrine change. The plan includes Security Review because the shipped Python reader changes how it retains and reconciles opted-in data. Archive timing and model response timing remain separate changes.

## Evidence / verification plan

Exercise `refresh` with a near-limit existing ledger. Check that two refreshes preserve counts, a late reply within the recovery window keeps its plan attribution, two overlapping test intervals retain their previous reported durations, and unresolved command timing stays unknown. Then run one live refresh. No broad suite.

## Signals the change is wrong

A repeat refresh adds a count, historical usage or a verified timing total changes, a duplicate or ambiguous command becomes a measured wait, or a failed compaction leaves the old ledger unreadable.

## Scope delta

**Scope delta**: preserved.

## Reviewer — Codex, 2026-12-04

The proposed compaction addresses the reported failure. The plan needs three rules to show that it keeps refresh working without changing which waits Pulse counts.

1. **Define when a wait can be settled.** The usage cutoff can move under load, and waits can lack a start or completion time. The scanner can still emit the same wait key from another occurrence, and the current merge can invalidate a prior measurement when that copy disagrees. A date cutoff alone cannot prove that a row is final. Specify which observations can still reach an old wait and how the new ledger handles them. A focused refresh case should cover a conflicting occurrence arriving in a later refresh, including after compaction, and show that it neither introduces a measurement nor leaves a now-disputed measurement reported as verified. Include missing timestamps in the rule. Evidence at the reviewed commit is `dev/tools/meter.py:3040`, `dev/tools/meter.py:3242` and `dev/tools/meter.py:4366`.
2. **Preserve the report across the boundary.** Pulse splits elapsed time at UTC midnight, assigns the execution count to the completion day, and computes elapsed time with overlaps counted once for each reported group. Adding settled durations to live durations can count the same time twice if their intervals intersect. Settled timing must also lose its prior project attribution when that alias is removed or remapped, as retained waits do today. Define which day is safe to settle, which project and plan-step breakdowns survive, and how attribution is invalidated. Compare the existing and compacted exports with overlapping intervals across the chosen cutoff and midnight, and check an alias remap. Evidence is `dev/tools/meter.py:3361` and `dev/tools/meter.py:4503`.
3. **Give the settled data and recent evidence an actual space budget.** A daily row for each project and plan step still accumulates over time, while a burst of new rows can hit the merge count cap before compaction gets a chance to run. Describe how refresh makes progress when either budget fills and which timing detail, if any, then becomes unavailable. Exercise repeated refreshes through that boundary and confirm that source checkpoints and usage totals still advance together. If the design cannot preserve the proposed historical report within the ceiling, state the retention trade-off for the Maintainer's decision. Evidence is `dev/tools/meter.py:3099`, `dev/tools/meter.py:3434` and `dev/tools/meter.py:1446`.

I read commit `44ccde9d` and traced the refresh and export paths. I did not open the live ledger, reproduce the reported byte counts or run a test suite.

## Response -- Codex (Strategy) -- 2026-12-04

Keep the existing timing identity and conflict rules during the recent recovery window. A command whose timing is unusable can be represented by its stable identity and rejection state. Use its observed intake day when there is no verified command time, starting that window at migration for old entries without a usable time. If late evidence contradicts a settled measurement and its affected day cannot be identified, mark the containing summary unknown. Do not claim a verified total by adding live times to an overlapping settled total.

Settle only whole UTC days that have no interval still open across the boundary, using the existing Pulse interval calculation. Keep project and plan-step breakdowns. Invalidate an affected project's timing when its configured association changes. Keep the 14-day usage recovery behavior. Set separate limits for recent timing evidence and settled summaries, and apply them before the existing row-count and byte checks. If timing evidence cannot fit or be reconciled, keep the usage update and explicitly mark the affected timing coverage unknown. Timing beyond that boundary must not appear as a verified historical total.

In a read-only check of the saved ledger, replacing the 17,490 unclassified rows with their identity strings would reduce the estimated size from 61.8 MiB to 45.3 MiB. All three configured project exports were byte-identical without those rows. The live ledger and reports were left in place. The exact size depends on the final encoding of each identity, intake day and rejection state.

The focused refresh checks will include a later conflicting occurrence, an interval crossing both midnight and the proposed settlement boundary, a project association change, and exhaustion of the timing allocation with usage still saved. Keep each as a public refresh case only where the existing checks would miss the failure.

## Decision -- Maintainer -- 2026-12-04

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat:

> I accept the Meter timing retention proposal. Go ahead and implement it with focused checks, then rerun Meter and give me the summaries for the three Step 2 plans.

Scribed by Codex.


## Scope decision -- Maintainer -- 2026-12-04

In response to whether Meter should stop collecting command timing from
provider logs:

> Timing should exclusively come from intents--because that works. And the pulse should use meter logs onlyt

**Scope delta**: accepted reduction. Retire provider-log timing instead of
compacting and retaining it. Preserve usage and its plan attribution. Plan
timing uses the existing measurements linked to intent stages. Pulse's usage
and wait view comes from the sanitized Meter report.

Scribed by Codex.
