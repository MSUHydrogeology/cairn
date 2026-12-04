# Keep Meter refreshing when command history grows

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Restore Meter refresh by compacting command timing evidence while preserving usage totals, plan attribution, and verified timing in Pulse. Keep the current 64 MiB storage ceiling and open the current ledger in place.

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
