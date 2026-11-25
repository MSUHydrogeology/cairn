# Plan: Pilot one optional Consumer rule trial in Cairn

**Source proposal**: dev/proposals/archive/2026-11-25-codex-consumer-rule-trials.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/planning-board.md, dev/rules/working-agreements.md
**In brief**: Try one small paired agent task and record what Cairn learns about the comparison method.

## Build summary

Two fresh agents make the same small edit to a sample Cairn plan closeout.
One follows an extra checklist instruction. An independent reader compares
the results. The trial records how the method worked and what one pair
can tell us.

## Source proposal

The accepted Consumer evidence proposal makes paired trials optional. Its
Decision asks for one bounded pilot in Cairn. The release guide addition
becomes ready once the Consumer procedure has an existing evidence step
to update.

## Scope

Run one pair through the existing agent coordinator. Use GPT-6.2 Luna at
low effort for both, with identical public synthetic input and tool
availability. Work from text in the briefs. Keep all applicable project
and harness instructions in both sessions. The only trial instruction
added to one session asks for a short draft checklist before writing the
revision. Each agent first names its effective instruction sources and
task-specific workflow guidance. Proceed only if the briefs and those
reports establish the intended difference. If they cannot establish it,
record the pilot as inconclusive and retain the instruction under study.

Both agents receive this sample:

> # Plan closeout
>
> Put all follow-ups on the roadmap.
> Check that each follow-up is recorded before archiving.
> Keep the review record in the plan.

Ask both to revise the first two sentences so brief follow-ups go on the
roadmap, detailed follow-ups go in an issue, and an unresolved follow-up
without a destination stops archiving. Preserve the heading and the last
sentence. Both return the revised excerpt. Score those three outcomes and
preservation before interpreting results. Count observable work replies
and report comparable token or elapsed-time data only if available. An
independent reader scores both outputs and checks the conclusion using the
same criteria. Show that a case with a missing comparison output leaves
the rule in place. Record the result concisely in this plan.

**Reuse.** Use the existing sub-agent coordinator and the plan's review
and closeout records. N/A: no code added.

### Documentation / doctrine surface

This plan records the local pilot. The accepted change to the optional
procedure stays on the roadmap with its prerequisite. Actual Cairn rules
are outside the trial.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Check instruction sources, run a single matched pair, and record independent scoring and the missing-output case | Completed plan review | A short pilot result in this plan |

## Acceptance criteria

**C1.** A reader can see the instruction difference, how each output met
the four criteria, the measured effort where comparable, and the limits.
Unverified separation or a missing output yields an inconclusive result
that keeps the rule. No second pair is needed to finish this pilot.

## Scope delta

The pilot carries out the accepted example and the Maintainer's instruction
to test here. The procedure update stays queued on the Step 3 board until
the Consumer evidence step exists. It remains part of the accepted outcome.

## Verification

Use independent review of the two excerpts and the missing-output case.
Use the existing claim and link checks on the plan and board, and the board
view for the changed row.
