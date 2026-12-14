# Plan: Make Architecture reviews visible at planning time

**Source proposal**: [Architecture review cycle](../proposals/archive/2026-12-14-codex-architecture-review-cycle.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Planning board](../rules/planning-board.md), [Conventions](../rules/conventions.md)

## Build summary

Give an agent a place to find a due Architecture review and a way to schedule the next one.

## What exists

The [installer](../../install/_scaffold/install.py) renders the existing four fields of each module task for onboarding and inventory. The Architecture task in [config](../../install/_scaffold/config.py) promises no additional obligation. The [module](../../templates/modules/team-gated/architecture-review.md) repeats that assurance. The [assessment](../../templates/modules/team-gated/architecture_review_template.md) already holds the five lenses and project evidence. Step 33's [guidance](../proposals/2026-12-14-codex-architecture-guidance.md) supplies the review method. Keep that change separate.

**Planned symbols.** None. Reuse the existing discovery row, onboarding task, editable board, assessment and developer entry. The board reader does not determine whether a review is due.

## The work

1. Change only the purpose, first action and expected result strings for Architecture in `_MODULE_DISCOVERY`. Point the agent from the existing assessment entry to the guide. Keep the module key, entry path, four-field shape, task markers, merge logic and permissions unchanged. No new interpolation or shell text. An old onboarding task can survive an upgrade. Make the current guide authoritative for timing and preserve the project's records.
2. Put the procedure in the existing guide beside the method. The agent planning work schedules one first review on adoption or at the first end-to-end workflow. A project already using the module takes up its last assessment. A project without it has no duty. The agent checks the one outstanding row at planning and milestone close. Explain when to bring it forward, how to use a matching release assessment once and how to replace a missed trigger. A date is checked at the next working session. Preserve the Maintainer's authority over changes, tests and removals.
3. In Developer entry in [local collaboration](../agent_collaboration.md) and [its installed source](../../templates/core/dev/agent_collaboration.md), route an agent choosing work or closing a milestone to the row and guide. Use the installed path for adopters and the source guide here. Keep orientation read-only. Point from the assessment setup to this procedure. Connect Cairn's release sweep to the existing assessment, leave publication independent and record one next review for Cairn. Keep the plan and proposal templates unchanged.
4. Update only affected install records, Unreleased and the existing board. Keep the guide and its references consistent with the companion light change. No automatic enrollment or new ceremony in core.

## Scope check

Same as the accepted proposal. The installer rule requires plan-stage Security Review for the task text. No new refusal, file mapping, command, authorization or protected test change. No live Consumer pass.

## Shown working

- Inspect the Python syntax tree before and after. Require no change beyond the three Architecture strings. Use an existing disposable install with and without Architecture. Check the rendered first task, inventory, assessment link and project-owned text. Mark an assessment and onboarding task locally, upgrade from the old source, and confirm both edits survive or are explicitly preserved for reconciliation.
- Walk an empty project, the second station trigger, an elapsed date, an early review and a coincident release. Confirm one active row and no work triggered by orientation alone. Check the absent-module route. Run the scoped claim, link, snippet, content, neutrality, board, whitespace and integrity checks. Use the real rendered installation to check the copy. No new permanent tests or scientific runs.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (Reviewer) -- 2026-12-14

I found one gap in the first-review timing. I compared the plan with the accepted proposal, the existing module guide, assessment frame, installer configuration and Cairn's assessment and board. I ran no test file and did not perform an installation or upgrade.

1. **A project with code has no explicit first-review trigger.** The accepted proposal's “At adoption” requires a project with working code to review it at the first planning opportunity. Plan step 2 instead says to schedule a first review “on adoption or at the first end-to-end workflow,” and its walkthrough covers an empty project but not a newly adopting project with working code. The guide could therefore defer that project's review until another workflow arrives, leaving the accepted outcome unmet. Add the first planning opportunity for working code to step 2, and walk that case from onboarding to the board and assessment in “Shown working.” This also makes the empty-project exception distinguishable.
