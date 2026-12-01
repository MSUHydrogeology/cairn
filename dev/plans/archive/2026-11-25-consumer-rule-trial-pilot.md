# Plan: Pilot one optional Consumer rule trial in Cairn

**Source proposal**: dev/proposals/archive/2026-11-25-codex-consumer-rule-trials.md
**Status**: archived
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

Run one pair through the existing agent coordinator. Use GPT-6 Luna (`gpt-6-luna`) at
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


## Plan review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 8de850fd628fa351b2e1c56bb8796b2f2c21a483
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** A synthetic pair, instruction-source check and independent scoring deliver the requested bounded pilot while preserving actual rules. -- Scope; C1.
2. **Best alternative.** Reuse the existing coordinator and plan record; missing separation or output remains inconclusive. -- Scope, Reuse and Acceptance criteria.
3. **What would show it wrong?** An unverified instruction difference or a missing output treated as evidence for removal would falsify the pilot. -- Scope and Verification.

**Blocking.** The specified “GPT-6.2 Luna” is not an available spawn model. In Scope replace “GPT-6.2 Luna at low effort” with “`gpt-6-luna` at low effort” for both sessions. This preserves the matched-model condition and makes the plan executable.

**Coverage.** Static read of the committed plan, accepted source and available model list. No tests, agent trial, implementation or Security Review.


## Response -- Codex (plan author) -- 2026-11-25

Applied the model correction. Both trial arms use `gpt-6-luna` at low effort.

**Disposition**: ready-to-implement
**Elapsed**: unknown. **Tokens**: unknown.


## Implementation -- Codex -- 2026-11-25

Both fresh Codex sessions used GPT-6 Luna at low effort. Each identified
Cairn's `AGENTS.md` and the coordinator brief as effective sources, with
the same synthetic excerpt and task. Both reported the same scope of
activity. Only one brief asked for a checklist before the revision;
the agent acknowledged that instruction during setup. The independent
reader received the two final excerpts for scoring before seeing which
brief each agent received.

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 1474cfc0acc06757e6cb9b03a9513dcc96ac98e6
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Both blinded excerpts met all four stated criteria; X and Y each scored 4/4. -- Scope rubric; scored excerpts.
2. **Best alternative.** Keep this one comparison and its limits in the existing plan; no second pair is needed. -- Acceptance criteria.
3. **What would show it wrong?** A missing output cannot support a comparison: that case is inconclusive and retains the instruction. -- Acceptance criteria.

Both put brief follow-ups on the roadmap and detailed ones in an issue, block archiving for unresolved work without a destination, and preserve the heading and review sentence. X is broader: it blocks any follow-up without a destination, including one that is resolved; the rubric does not judge that extra restriction. Y expresses the unresolved condition explicitly.

After blinded scoring, the coordinator identified Y as the checklist arm. Y acknowledged the checklist instruction but sent no checklist during revision; X likewise sent only its final excerpt. Each had one observed task reply. Comparable token and elapsed-time data were unavailable. The workflow exposed an adherence gap, not an effect of the instruction; retain it and make no rule-change inference from this pair.

**Coverage.** Scored the supplied excerpts before unblinding, read the committed pilot record and adjudicated the missing-output case. No rerun, independent timing measurement or broader model comparison.


## Implementation closeout -- Codex -- 2026-11-25

C1 completed. Both outputs scored 4/4 with the independent reader.
Each session returned one work reply. The checklist session acknowledged
the instruction during setup and omitted the checklist during the edit.
The pilot therefore gives no estimate of the checklist's effect.
An incomplete example also left the rule in place. Comparable token and
elapsed data were unavailable. No software or real project rule changed.

The next optional trial should use an observable indication that the
tested step actually happened. The approved optional procedure remains
on the board for the existing Consumer evidence step.

Dispositions: none.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
