# Assign early replies to a plan and estimate the step

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Meter consent](../measurement/README.md#meter-consent)

## Decision summary

When a verified launch and the helper's first declaration name the same plan or proposal, use the parent's step at launch as the estimate for earlier replies. This would assign 824 more replies in the sample, raising attribution from 79.3% to 82.4%.

## Context

Meter can assign work to a parent’s step when a helper never declares one. When Meter pairs a launch request with its result, a later declaration by the helper can leave all its earlier replies unassigned. This happens even when the declaration confirms the plan.

[The previous timing study](../plans/archive/2026-12-13-meter-launch-and-reporting.md#timing-evidence-for-a-future-decision) found 820 such replies from 17 helpers. I repeated the comparison on a later snapshot of the same three days. I found 824 from 18 helpers. These counts describe overlapping samples.

## Proposal

Suppose a parent working on implementation launches a helper at 10:00. The helper replies at 10:03 and declares verification on the same plan at 10:50. Charge the early reply to implementation. Use verification from 10:50 onward.

Change the promise of [`assign_reply`](../tools/_meter/stages.py) for replies before a helper's first declaration on a paired launch.

1. Apply the existing launch check once at the reply time. Require a verified link, an active step at launch and no intervening end through the reply. Keep the existing checks for changes during launch, later switches and the single allowed intermediary.
2. Compare the full project-relative document path at launch with the first declaration for that helper in that project. If they agree, use the launch step even when the two steps differ.
3. Leave the reply unassigned if the first entry ends work, names another document or the evidence conflicts. Never search ahead for a better match. A helper's own declaration takes precedence from its timestamp.

Keep existing behavior for older links and helpers without declarations. Recompute from retained evidence as Meter does today. A later declaration on another plan can still withdraw an earlier inherited assignment. Leave combined daily totals and archived tables alone. No new log reads, consent, storage fields or time limit are needed.

## Rationale

The launch step records the work the parent delegated. The helper's first declaration may describe a later task. Keeping the step name intact also lets [archive](../tools/archive.py) match costs to recorded test time. The risk is overstating one step's cost and understating another's.

Of the 824 replies, the steps agreed for 113 and differed for 711. Two helpers accounted for 660 disagreements. I have no independent labels for the early work. As a check, I hid the declared step for 130 comparable replies from just two helpers. Both clues matched the declared step for 78. Where they disagreed, the launch step matched 11 of 52 and the later step matched none. Treat step totals as estimates even when the plan is clear.

## Alternatives considered

* Keeping the current rule loses all 824 assignments. Requiring identical steps recovers only 113.
* Guessing from nearby commits risks mixing work on concurrent plans. In the earlier study, a single document changing status within ten minutes matched 1,558 of 1,970 known replies and could place only 83 gaps.
* A ten-minute cutoff would miss at least half this group. The median wait from reply to declaration was about 48 minutes.

## Documentation / doctrine surface

Explain estimated steps in [the cost guide](../../docs/measuring-costs.md), [agent instructions](../measurement/README.md) and [installed instructions](../../templates/core/dev/measurement/README.md). Keep the decision here in `dev/`. Governing rules and doctrine stay unchanged. Changing the [shipped Python copy](../../templates/skills/_lib/_meter/stages.py) warrants heavy review. Keep both copies identical and refresh the affected lock entries.

## Evidence / verification plan

I used Cairn Python 3.13.13 on Mac to replay the local ledger read-only for December 11–13, 2026, Detroit time. I included 26,684 replies with known times and verified Cairn ownership. Meter assigned 21,164. Of 1,200 early replies with paired links, 93 followed a parent end and 283 pointed to different documents. The remaining 775 plan replies and 49 proposal replies would bring the total to 21,988. All 824 came from Codex. I have no corresponding estimate for Claude.

Simplify the lookup in `stages.py`. Use Python's `bisect_right` to locate the active step in the existing sorted declarations. Inspect only the interval after launch through the reply or call finish, honoring each check's own endpoint. This avoids scanning the whole history twice. In a temporary comparison, all 17,036 lookups agreed. Median time over three runs fell from 33.6 to 4.1 milliseconds for the lookups alone. I did not time the full report.

At implementation, use the graph for `tests/test_meter_stages.py` and `tests/test_meter.py`. Replay retained replies and compare assignments before and after. In a disposable report, check the example, a different plan, an explicit end and a switch during launch. Verify unchanged overall usage and one charge per reply through daily aggregation.

## Signals the change is wrong

A direct declaration loses priority, a reply crosses an end or a project boundary, an unrelated assignment changes, or total usage changes. Revisit the step estimate if independent examples show a consistent distortion of step costs.

## Scope delta

None in this initial proposal.

## Review -- Codex (Reviewer) -- 2026-12-13

**Tier**: usual

The proposal seeks to recover a plan and a useful step estimate for replies that a verified launch and a later declaration connect to the same document. I read the proposal, the prior timing study, the committed assignment code, the cost guide and the archive cost-table path. I did not replay the private ledger or run tests.

1. **The step estimate is not distinguishable in the cost table.** `assign_reply` in `dev/tools/_meter/stages.py` returns the same tied status and step for a direct declaration and an inherited assignment. `_cost_table` in `dev/tools/archive.py` groups those rows by step, model and tier, and joins test time using that step. The proposal preserves the step name and asks for prose explaining estimates, but specifies no way for a reader of an archived table to see how much was estimated. The 711 differing-step replies include 660 from two helpers, and the proposal says there are no independent labels for the early work. A wrong step can therefore be presented beside unrelated test time without a visible qualification. Specify how the report and archived table expose the estimated portion, or retain an unknown step for this case; explain the tradeoff if the Maintainer chooses otherwise.

2. **The comparison does not establish which step describes the early work.** The 130-reply check hides the declared step and scores clues against that declaration, which the proposal itself says may describe a later task. It is a check of prediction of the later declaration, not an independent validation of the earlier replies. The prior study in `dev/plans/archive/2026-12-13-meter-launch-and-reporting.md` likewise says its seven-child plan control is too small to establish accuracy. State this limitation beside the 11-of-52 result and avoid using that result as evidence that launch is the more accurate early step; alternatively provide independently labeled early-work examples and their selection method.

**Foundations**

1. **Should this happen as framed?** Recovering the document can improve coverage; assigning a specific step needs the qualification above.
2. **How does it fit the project?** It extends verified launch inheritance and affects current reports and future archive cost tables.
3. **Best alternative.** Recover the document with an unknown step where the two step names differ.
4. **What would show it wrong.** Independent early-work labels showing material misassignment, or changed totals, direct declarations or end handling.
