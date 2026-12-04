# Plan: Preserve Meter delegation across refreshes

**Source proposal**: dev/proposals/archive/2026-12-04-antigravity-meter-antigravity-resume-delegation.md
**Status**: archived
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

## Plan review -- Codex (Reviewer) -- 2026-12-04

The project-attribution boundary needs a negative parity check. I read the accepted revised proposal and Maintainer Decision, this plan, the current Meter delegation and project-attribution paths, and the existing Meter tests at `c69583c67`. I did not run tests or read live logs.

1. **Show that a child's project is independently established.** The accepted proposal and this plan forbid inheriting project ownership from an Antigravity parent, but the named parity and non-inversion cases do not say they cover a child whose own conversation does not name an approved project. The existing appended-child test supplies a project-naming note. Add or identify a public refresh case with a known parent and an unnamed child, and verify that the child's usage does not acquire the parent's project or stage. Evidence: the revised proposal's Antigravity boundary, `dev/tools/meter.py::read_records`, and `tests/test_meter.py::test_antigravity_append_uses_parent_from_the_checked_header`.

**Foundations**:

1. **What already exists?** The bounded checked reread, delegation merge and retained event fields already support the chosen no-schema-change route.
2. **Is the arc complete?** The plan names both provider cases, conflict handling and mirror parity. The independent child-project boundary above needs a named check.
3. **Is there a simpler set of changes?** Reuse the bounded reader and existing delegation checks; model seeding remains outside the accepted scope.

## Plan review response

Show through public refresh that a child without its own Antigravity project
evidence inherits neither the parent's project nor its stage. A matching
parent with an active stage serves as the positive control.

## Implementation

Antigravity preserves its bookmark when the source is replaced or the opening
line cannot be verified. Claude compares new proof with existing links for
the same approved source, child and project. Replies after the result can
still inherit the verified parent stage, and a conflicting result clears
that attribution.

Ten focused macOS cases passed with Python 3.13. They cover incremental and
full-read parity, independent project evidence, a child message in its parent
log, invalid opening lines and file identity, later Claude replies, and
contradictory links. The shipped reader matches the local reader.

## Code review -- Codex (Reviewer) -- 2026-12-04

I found no actionable issue in `83bed9f4`. I read the committed Meter and test changes against the accepted plan and assessed the ten reported focused macOS cases. I did not rerun them or read live provider logs.

The changed checks cover Antigravity parity and parent non-inversion, an unnamed child that cannot inherit the parent's project or stage, and replaced, linked, unreadable or oversized source refusals. The Claude check covers a retained reply, a later reply, comparison with a full read and a contradictory link. The implementation keeps the existing ledger fields and reports that the shipped reader matches the local reader. The checks establish these synthetic cases; they do not establish provider formats beyond the fixtures or behavior of folded events, which remain outside scope.

**Foundations**:

1. **What already exists?** The checked stream, bounded metadata reread and retained delegation fields provide the existing proof and merge path.
2. **Is the arc complete?** The implementation covers both providers, the independent child-project boundary and the accepted no-schema-change scope. The reported checks are focused, not a live-provider verification.
3. **Is there a simpler set of changes?** Reusing the current reader and delegation merge keeps the fix within the accepted route without a new ledger field.

## Closeout

The live Meter refresh completed and still reports overall coverage unknown.
The focused cases and ordinary review are complete. Graph results can refresh
with the next batch.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| implement | gpt-6.2-sol | high | 10 | 230874.4 | none | unknown |
| code-review | gpt-6.1-terra | medium | 2 | 98541.2 | none | unknown |
| plan-review | gpt-6.1-terra | medium | 9 | 345053.7 | none | unknown |
| plan | gpt-6.2-sol | high | 7 | 126331.6 | none | unknown |

Commits: 6 before the archive commit (changed the plan or name it).
