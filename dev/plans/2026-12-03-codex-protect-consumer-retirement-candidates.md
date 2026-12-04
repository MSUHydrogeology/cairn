# Plan: Check live references and protect recent work during Consumer passes

**Source proposal**: dev/proposals/archive/2026-12-03-codex-protect-consumer-retirement-candidates.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/planning-board.md, dev/rules/testing.md

## Build summary

Make the Consumer check all live references to archived plans and verify the age of other cuts.

## What exists

The local Consumer module already defines the post-tag sequence, plan retirement, protected safeguards and independent closeout. Its current Git search lists only the board and deliberation notes, despite the v0.9.1 record identifying live matches in other maintained files.

## The work

- In `dev/modules/consumer.md`, keep the tag eligibility and full file or folder entry names. Use the existing fixed-name Git search over live tracked text at the starting commit. Include source, tests, allow lists and release policy. Distinguish live references from historical records handled by the existing tag pointer. Keep candidates with a live reference, an unclassified reference, unreadable required source or a missing usable pointer.
- After pointer edits, repeat the search on the committed parent immediately before any deletion. Recheck if the parent changes. Confirm against the final candidate at closeout and restore a unit if a live reference survives. Keep the searches read-only and retain the existing independent review.
- Record the tag that bounds the last two minor lines for each Consumer pass. For v0.9.1 it is v0.8.0. Check when each feature, test or rule was added, including moves. Keep items introduced after the cutoff and items with uncertain age. The age bar does not apply to archived plans. Preserve the existing approved scope and safeguards. Update the module's promise. No new tool or governing rule.

## Scope check

Preserves the accepted proposal and its review response.

## Shown working

Run the proposed search on disposable committed inputs with a known positive in an allow list or maintained source, an unreferenced eligible unit, an archive-only pointer, and a live reference introduced after the start. Exercise the cutoff with a recent item, an older item, an uncertain item, and a recent archived plan. Use scoped claim, link and snippet checks, with no actual retirements in this plan.
