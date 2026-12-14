# Assign early replies to a plan and estimate the step

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: proposal usual a9350d863 (Codex Reviewer, 2026-12-13)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Meter consent](../../measurement/README.md#meter-consent)

## Decision summary

When a verified launch and the helper's first declaration name the same plan or proposal, use the parent's step at launch as the estimate for earlier replies. This would raise attribution from 79.3% to 82.4% in the sample, with a note above the cost table explaining that step totals can include estimates.

## Context

Meter can assign work to a parent’s step when a helper never declares one. When Meter pairs a launch request with its result, a later declaration by the helper can leave all its earlier replies unassigned. This happens even when the declaration confirms the plan.

[The previous timing study](../../plans/archive/2026-12-13-meter-launch-and-reporting.md#timing-evidence-for-a-future-decision) found 820 such replies from 17 helpers. I repeated the comparison on a later snapshot of the same three days. I found 824 from 18 helpers. These counts describe overlapping samples.

## Proposal

Suppose a parent working on implementation launches a helper at 10:00. The helper replies at 10:03 and declares verification on the same plan at 10:50. Charge the early reply to implementation. Use verification from 10:50 onward.

Change the promise of [`assign_reply`](../../tools/_meter/stages.py) for replies before a helper's first declaration on a paired launch.

1. Apply the existing launch check once at the reply time. Require a verified link, an active step at launch and no intervening end through the reply. Keep the existing checks for changes during launch, later switches and the single allowed intermediary.
2. Compare the full project-relative document path at launch with the first declaration for that helper in that project. If they agree, use the launch step even when the two steps differ.
3. Leave the reply unassigned if the first entry ends work, names another document or the evidence conflicts. Never search ahead for a better match. A helper's own declaration takes precedence from its timestamp.

Keep existing behavior for older links and helpers without declarations. Recompute from retained evidence as Meter does today. A later declaration on another plan can still withdraw an earlier inherited assignment. Leave combined daily totals and archived tables alone. No new log reads, consent, storage fields or time limit are needed.

## Rationale

Use the launch step because Meter already uses it for helpers that never declare a step. That keeps the same cost under the same step when a helper later confirms the plan. A wrong estimate can overstate one step's cost and understate another's.

Of the 824 replies, the steps agreed for 113 and differed for 711. Two helpers accounted for 660 disagreements. I have no independent labels for the early work.

Separately, I checked 130 replies from two helpers that already had an active declaration. I compared the launch step and the helper's next declaration with the step in force at each reply. Both matched for 78. Where they disagreed, the launch step matched 11 of 52 and the next declaration matched none. This measures agreement with a recorded step during declared work. It cannot tell us which estimate is more accurate before the first declaration.

## Alternatives considered

* Keeping the current rule loses all 824 assignments. Requiring identical steps recovers only 113.
* An unknown step would keep the plan totals but separate 711 replies from the steps that prompted the delegation. Counting estimated replies separately would require preserving that distinction through daily aggregation. I recommend a visible qualification and a single total per step. Readers would have no count of the estimated portion.
* Guessing from nearby commits risks mixing work on concurrent plans. In the earlier study, a single document changing status within ten minutes matched 1,558 of 1,970 known replies and could place only 83 gaps.
* A ten-minute cutoff would miss at least half this group. The median wait from reply to declaration was about 48 minutes.

## Documentation / doctrine surface

For fresh and saved reports, extend the note that [`plan_costs`](../../tools/_meter/scan.py) supplies and [archive](../../tools/archive.py) prints above the cost table.

> Step costs can include estimates for delegated replies. Test time comes from recorded runs.

Keep step names intact so recorded test times still match. Leave the report format and plan-only summaries unchanged.

Explain the estimate in [the cost guide](../../../docs/measuring-costs.md), [agent instructions](../../measurement/README.md) and [installed instructions](../../../templates/core/dev/measurement/README.md). Keep the decision here in `dev/`. Governing rules and doctrine stay unchanged. Changes to [installed assignment](../../../templates/skills/_lib/_meter/stages.py) and [report notes](../../../templates/skills/_lib/_meter/scan.py) warrant heavy review. Keep each copy identical to Cairn's and refresh affected lock entries.

## Evidence / verification plan

I used Cairn Python 3.13.13 on Mac to replay the local ledger read-only for December 11–13, 2026, Detroit time. I included 26,684 replies with known times and verified Cairn ownership. Meter assigned 21,164. Of 1,200 early replies with paired links, 93 followed a parent end and 283 pointed to different documents. The remaining 775 plan replies and 49 proposal replies would bring the total to 21,988. All 824 came from Codex. I have no corresponding estimate for Claude.

Simplify the lookup in `stages.py`. Use Python's `bisect_right` to locate the active step in the existing sorted declarations. Inspect only the interval after launch through the reply or call finish, honoring each check's own endpoint. This avoids scanning the whole history twice. In a temporary comparison, all 17,036 lookups agreed. Median time over three runs fell from 33.6 to 4.1 milliseconds for the lookups alone. I did not time the full report.

At implementation, use the graph for `tests/test_meter_stages.py` and `tests/test_meter.py`. Replay retained replies and compare assignments before and after. In a disposable report, check the example, a different plan, an explicit end and a switch during launch. Verify unchanged overall usage and one charge per reply through daily aggregation. Check the note appears above the table for fresh and saved reports and that recorded test times stay unchanged.

## Signals the change is wrong

A direct declaration loses priority, a reply crosses an end or a project boundary, an unrelated assignment changes, or total usage changes. Revisit the step estimate if independent examples show a consistent distortion of step costs.

## Scope delta

None. The revision adds a qualification to the existing cost note.

## Review outcomes

Review `a9350d863` (Codex Reviewer, 2026-12-13)

1. Taken in part. The cost note flags estimates. Alternatives considered explains why the proposal keeps one step total without a separate count of estimated replies.
2. Taken. Rationale identifies the active declaration used for comparison and limits the result to work with a recorded step.

## Decision -- Maintainer -- 2026-12-13

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> I accept the Meter attribution proposal at heavy tier. Go ahead with the plan and reviews, then implement through archival.
