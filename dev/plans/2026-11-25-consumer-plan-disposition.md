# Plan: Give each plan follow-up a permanent home

**Source proposal**: dev/proposals/archive/2026-11-20-claude-consumer-removal-pass.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/planning-board.md, dev/rules/working-agreements.md, dev/rules/protected-surfaces.md
**In brief**: Make finished plans fix, reject, queue or file each follow-up before the plan is archived.

## Build summary

Cairn and its adopters get the same four choices for finishing a follow-up.
A plan can retire once any lasting work has a home and useful lessons have
reached the session handoff. Existing board and archive checks continue to
read the same record format.

## Source proposal

Implement outcome A and its Maintainer amendment in the accepted Consumer
proposal. Plan disposition deals with follow-ups. The session handoff
handles lessons. This prepares the archive for the separately authorized
retirement and recurring Consumer pass.

## Scope

Update the disposition passage in the local and shipped plan templates.
Map fixed and rejected outcomes to the existing record fields. Document
when a brief roadmap line suffices and when an issue carries the detail.
Keep the current rule for accepted scope, required checks and protected
work. Record lessons in session reflections and fold useful lessons into
the existing handoff. Update active documentation that gives a different
instruction; preserve history in the artifacts that recorded it.

**Reuse.** Use the existing `Remaining:` and `Dispositions:` fields,
the board's closeout checker and the session handoff. Searches for both
fields and closeout rules found those existing routes in the templates,
board and methodology. The reader needs a change only if an accepted
outcome cannot be represented in the existing format.

### Documentation / doctrine surface

Cairn's plan template and its installed copy own the record fields.
Update their closeout text and any conflicting lifecycle or methodology
instructions governing that closeout. The planning-board rule owns short
follow-up rows. Keep the proposal as the decision record.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Map the four outcomes to the current fields and handoff | Completed plan reviews | Local and shipped template changes, and any needed active guide fixes |
| C2 | Check the four outcomes and their destination rules | C1 | Focused board and delivery checks, and a concise closeout record |

## Acceptance criteria

**C1.** A reader of either template can fix a follow-up, reject it with a
reason, put a one- or two-line item on the roadmap, or file an issue for
detail. Accepted commitments and required checks retain their approval
and archive rules. A lesson reaches the session handoff. A live reference
that needs the decision can reach the accepted proposal after the move.

**C2.** Exercise the four outcomes through a small temporary plan record.
Show that an unresolved follow-up or a missing destination still blocks
closeout. The installed template follows the same rule and permits safe
upgrade through the existing template handling.

## Scope delta

Outcome A is the first plan. The accepted proposal explicitly makes A a
prerequisite of B. Outcomes B through E remain on the Step 3 Consumer row
for their own plans and triggers. The separate model-rule trial remains
on its existing row for scope review.

## Verification

Run the prose checks on the edited files and the existing board
closeout-warning check and template-delivery check wherever their public
outputs change. Use the four-outcome temporary record as the targeted
example. Add permanent coverage only if an existing public check cannot
observe a changed promise. Release certification and archive retirement
follow their own triggers.

## Plan Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `9e7162106cbc2ee106e02a58ee86e0ad550e96b0`
**Obligation**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. Accepted Consumer outcome A reserves dropping accepted scope to the Maintainer, and the plan preserves those rules and required checks.
2. **Best alternative.** Reuse the existing `Remaining:` and `Dispositions:` fields and session handoff. The current template reserves approval for deferring accepted work or required checks.
3. **What would show it wrong?** An issue or roadmap row that silently deferred accepted work, or either template permitting a missing destination, would fail the existing closeout boundary.

Authority rules stay in force. Release certification and archive retirement retain separate triggers.

**Coverage.** Static read of the exact plan, accepted Consumer A decision, and plan template closeout rules. No tests, implementation, or release activity.

## Plan review -- GPT-6.2 Sol (Security Review filing) -- 2026-11-25

```
Reviewed commit: 9e7162106cbc2ee106e02a58ee86e0ad550e96b0
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

This entry files the immediately preceding “Plan Security Review” section
under the heading the board reads. That section is the single substantive
review and records the findings, evidence and coverage.
