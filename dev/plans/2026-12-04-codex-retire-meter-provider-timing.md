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
