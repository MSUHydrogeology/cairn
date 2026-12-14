# Show how many recorded replies Meter assigned

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: dev/rules/conventions.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Show how many recorded project replies Meter assigned to a plan or proposal during the period shown. Stop warning about incomplete historical attribution. Keep warnings about actual collection failures.

## Context

I found that a single old unassigned daily total can mark a recovery partial. The next ordinary refresh carries that reason forward. It says nothing about the day or plan being displayed. Even work after a step ended can be intentionally unassigned.

## Proposal

Calculate the assigned count divided by all recorded replies for the same project and period. Include every tool and unassigned reply. Show the counts alongside the percentage. Use the latest recorded UTC day for the day report and handoff. Show the latest day and the full retained period separately in the full report. Never turn an empty denominator into a percentage.

For each new archive table, use only the UTC days on which that table’s plan or eligible proposal recorded work. Count project replies assigned to any plan or proposal on those days. Label the scope explicitly. A batch shares one read, each plan gets its own days. When no dated activity matches, omit the percentage. Do not rewrite past records.

Treat incomplete attribution as diagnostic information. Retain the reason in the ledger. It alone should no longer yield a partial collection status or a warning. Keep real interruptions, failed refreshes and refusal paths visible. The change needs no new collection, configuration, stored data, consent or pruning behavior. Light fits because the distinction affects reporting only. The receipt vocabulary and validation stay in place.

## Rationale

A person can tell whether the recorded work is useful for comparing costs. An assignment rate cannot say how many replies were never collected.

## Alternatives considered

Keeping the warning repeats old gaps. Counting only the replies already assigned to the plan gives 100% by construction. A project lifetime percentage alone hides recent changes.

## Documentation / doctrine surface

Update [the user guide](../../docs/measuring-costs.md) and [the agent guide](../measurement/README.md) with its shipped copy. Keep the shipped Meter and archiver aligned with their local copies. No doctrine or security rule changes.

## Evidence / verification plan

Update the existing report, command and archive checks through the graph. Use disposable comparisons with different days, overlapping plans, missing data and a real collection interruption. Check the saved report, installed hashes, matching source copies and prose gates.

## Signals the change is wrong

A different day changes the daily figure. A project-wide rate appears as one plan’s completeness. An unassigned reply hides a collection failure.

## Scope delta

None.

## Proposal review — Codex (Reviewer) — 2026-12-14

1. **Preserve a warning for an interrupted recovery.** The proposal says incomplete attribution alone should not produce a partial status or warning, while real interruptions remain visible. The existing `retained_recovery_partial` reason combines an unassigned daily total (`dev/tools/_meter/core/ledger.py`, `recover_retained`) with a changed source or rejected replay during recovery (`dev/tools/_meter/core/scan.py`, `_scan_approved_sources`). Suppressing that reason wholesale would hide a recovery that did not complete. Specify how the current recovery distinguishes these cases without treating an inherited reason as a fresh failure, and check a changed source or rejected replay through the public recovery command. Preserve the existing receipt vocabulary as proposed.

I read the proposal at `e0b64f5a0`, the report and recovery paths, and the archive entry point. I did not run the Meter or its tests. The proposed ratios describe assignment among recorded replies; they cannot establish collection completeness. I found no other issue that needs a change before the Maintainer decides.
