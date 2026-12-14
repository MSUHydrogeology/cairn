# Show how many recorded replies Meter assigned

**Author**: Codex
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: proposal usual b8fa7d5a8 (Codex, 2026-12-14)
**Rules that apply**: dev/rules/conventions.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Show how many recorded project replies Meter assigned to a plan or proposal during the period shown. Stop warning about incomplete historical attribution. Keep warnings about actual collection failures.

## Context

I found that a single old unassigned daily total can mark a recovery partial. The next ordinary refresh carries that reason forward. It says nothing about the day or plan being displayed. Even work after a step ended can be intentionally unassigned.

## Proposal

Calculate the assigned count divided by all recorded replies for the same project and period. Include every tool and unassigned reply. Show the counts alongside the percentage. Use the latest recorded UTC day for the day report and handoff. Show the latest day and the full retained period separately in the full report. Never turn an empty denominator into a percentage.

For each new archive table, use only the UTC days on which that table’s plan or eligible proposal recorded work. Count project replies assigned to any plan or proposal on those days. Label the scope explicitly. A batch shares one read, each plan gets its own days. When no dated activity matches, omit the percentage. Do not rewrite past records.

Treat incomplete attribution as diagnostic information. Retain the reason in the ledger. It alone should no longer yield a partial collection status or a warning. Keep real interruptions, failed refreshes and refusal paths visible. The change needs no new collection, configuration, stored data, consent or pruning behavior. Light fits because the distinction affects reporting only. The receipt vocabulary and validation stay in place.

Distinguish a replay stopped by a changed log during this refresh from incomplete historical evidence before combining ledger reasons. Keep the existing partial receipt for an interrupted replay and warn in that refresh’s report. Check the public recovery command with an updated source. A subsequent daily display should use its own recorded replies.

## Rationale

A person can tell whether the recorded work is useful for comparing costs. An assignment rate cannot say how many replies were never collected.

## Alternatives considered

Keeping the warning repeats old gaps. Counting only the replies already assigned to the plan gives 100% by construction. A project lifetime percentage alone hides recent changes.

## Documentation / doctrine surface

Update [the user guide](../../../docs/measuring-costs.md) and [the agent guide](../../measurement/README.md) with its shipped copy. Keep the shipped Meter and archiver aligned with their local copies. No doctrine or security rule changes.

## Evidence / verification plan

Update the existing report, command and archive checks through the graph. Use disposable comparisons with different days, overlapping plans, missing data and a real collection interruption. Check the saved report, installed hashes, matching source copies and prose gates.

## Signals the change is wrong

A different day changes the daily figure. A project-wide rate appears as one plan’s completeness. An unassigned reply hides a collection failure.

## Scope delta

None.

## Review outcomes

1. Taken. The proposal separates a current replay interruption from missing historical evidence and checks it at the command line.

## Decision -- Maintainer -- 2026-12-14

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Go ahead and remove the partial warning and replace it with the attribution percentage. Keep warnings for actual collection failures. Also, the attribution percentage should be meaningful, like within the duration of time examined, or the plans, or whatever."

## Implementation verification -- Codex -- 2026-12-14

I ran `python -B dev/tools/test_graph.py run --files tests/test_meter_report.py tests/test_meter.py tests/test_archive.py` on Mac with Cairn Python 3.13.13. All 95 checks passed. Two archive tables from one batch reported 60% and 75% for their different active days. The coverage comparison from `e16a19ffb` to `0e8efa369` returned 0 with no new or incomplete findings.

The saved ledger still held an old recovery flag. The daily report showed 3,805 of 4,695 replies assigned (81.0%) and the full report also showed 73,250 of 92,593 (79.1%). Neither printed that flag. In a disposable project an empty ledger produced no rate. I changed a source between reads. The recovery command warned, its receipt reported the interruption and the next daily report showed only the assignment rate. The 194 installed records matched. The prose gates passed and I found no new instruction or change of authority in the guides.

I did not run the full suite or another host. Existing archive notes remain historical snapshots.
