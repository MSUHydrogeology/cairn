# Plan: Preserve Meter delegation across refreshes

**Source proposal**: dev/proposals/archive/2026-12-04-antigravity-meter-antigravity-resume-delegation.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/planning-board.md, dev/rules/testing.md

## Build summary

Keep Antigravity and Claude subagent usage tied to the right parent when Meter reads their logs in stages.

## What exists

The [bounded resume repair](archive/2026-12-04-codex-meter-bounded-resume.md) reads Antigravity's opening line and nearby Claude launch lines through the same checked handle. It also links retained Claude child replies when a matching result arrives. Its Antigravity replacement path still restarts from byte zero. A later Claude result can conflict with an existing link, and a new reply can arrive after the last parent proof was read.

## The work

- In `dev/tools/meter.py`, keep the Antigravity bookmark intact on changed file identity or an unavailable opening line. Use the verified opening line alone for delegation. Keep each conversation's project check independent and leave model-less records without a resumed model fallback.
- Reuse Claude's bounded launch/result matching and current delegation fields. Compare current proofs with links already verified on retained replies of the same approved source, child and project. A contradictory proof clears the affected links. A later reply can reuse an agreeing retained proof when its own parent, project and time agree. If no trustworthy proof is available, leave the reply untied.
- Keep the byte-identical shipped copy in `templates/skills/_lib/meter.py`. No schema or doctrine change.

## Scope check

The Maintainer accepted bounded rereads at standard tier and dropped Antigravity model seeding. The plan reuses the existing bounded implementation. Folded events stay outside attribution recovery.

## Shown working

Use public refresh checks in `tests/test_meter.py`. Compare retained subagent classification and inherited stages with one read of the same Antigravity and Claude records. Exercise an Antigravity parent receiving a child message mid-file and a resumed source whose opening line or file identity cannot be verified. Exercise Claude launch and result in separate refreshes, replies before and after the result, and a contradictory later pair. Reuse prior evidence where it covers the exact promise. Check the shipped copy with `cmp`. No new issue is linked.
