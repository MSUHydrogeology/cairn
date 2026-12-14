# Plan: Make Architecture reviews visible at planning time

**Source proposal**: [Architecture review cycle](../proposals/archive/2026-12-14-codex-architecture-review-cycle.md)
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 70a5de8d9 (Codex, 2026-12-14); plan security d90944058 (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Planning board](../rules/planning-board.md), [Conventions](../rules/conventions.md)

## Build summary

Give an agent a place to find a due Architecture review and a way to schedule the next one.

## What exists

The [installer](../../install/_scaffold/install.py) renders the existing four fields of each module task for onboarding and inventory. Before this work the Architecture task in [config](../../install/_scaffold/config.py) and the [module](../../templates/modules/team-gated/architecture-review.md) promised no recurring work. The [assessment](../../templates/modules/team-gated/architecture_review_template.md) already holds the five lenses and project evidence. Step 33's [guidance](../proposals/archive/2026-12-14-codex-architecture-guidance.md) supplies the review method. Keep that change separate.

**Planned symbols.** None. Reuse the existing discovery row, onboarding task, editable board, assessment and developer entry. The board reader does not determine whether a review is due.

## The work

1. Change only the purpose, first action and expected result strings for Architecture in `_MODULE_DISCOVERY`. Use a descriptive purpose in the optional offer. Put scheduling in the selected module's first action. Point from the assessment to the guide. Append only the new rendered entry's digest to `_RELEASED_INVENTORY_DIGESTS`. Retain all previous digests and exact matching. Keep the module key, entry path, four-field shape, task markers, merge logic and permissions unchanged. No new interpolation or shell text. An old onboarding task can survive an upgrade. Make the current guide authoritative for timing and preserve the project's records.
2. Put the procedure in the existing guide beside the method. On adoption, the agent schedules a review for the first planning opportunity with working code. An empty project uses its first end-to-end workflow. A project already using the module takes up its last assessment. A project without it has no duty. The agent checks the one outstanding row at planning and milestone close. Explain when to bring it forward, how to use a matching release assessment once and how to replace a missed trigger. A date is checked at the next working session. Preserve the Maintainer's authority over changes, tests and removals.
3. In Developer entry in [local collaboration](../agent_collaboration.md) and [its installed source](../../templates/core/dev/agent_collaboration.md), route an agent choosing work or closing a milestone to the row and guide. Use the installed path for adopters and the source guide here. Keep orientation read-only. Point from the assessment setup to this procedure. Connect Cairn's release sweep to the existing assessment, leave publication independent and record one next review for Cairn. Keep the plan and proposal templates unchanged.
4. Update only affected install records, Unreleased and the existing board. Keep the guide and its references consistent with the companion light change. No automatic enrollment or new ceremony in core.

## Scope check

Same as the accepted proposal. The installer rule requires plan-stage Security Review for the task text. No new refusal, file mapping, command, authorization or protected test change. No live Consumer pass.

## Shown working

- Inspect the Python syntax tree before and after. Require no change beyond the three Architecture strings and one appended digest of the rendered entry. Run `tests/test_inventory_digest_contract.py` through the graph. Use an existing disposable install with and without Architecture. Check the rendered first task, inventory, assessment link and project-owned text. Mark an assessment and onboarding task locally, upgrade from the old source, and confirm both edits survive or are explicitly preserved for reconciliation.
- Walk a working project from onboarding to its first planning session and assessment, an empty project, the second station trigger, an elapsed date, an early review and a coincident release. Confirm one active row and no work triggered by orientation alone. Read a rendered offer without Architecture and check for scheduling duties. Verify that even a changed board link or instruction grants no authority. Run the scoped claim, link, snippet, content, neutrality, board, whitespace and integrity checks. Use the real rendered installation to check the copy. No new permanent tests or scientific runs.

**Implementation evidence.** I compared the Python syntax trees around `d4fd82998`. Only three text fields and one digest changed. I calculated the digest from the rendered UTF-8 entry and checked that both earlier values remained. No symbol was added.

- With Cairn Python 3.13.13 on Mac I installed the solo greenfield preset without Architecture and with it added. The offer described the module. Only the selected installation scheduled work in its first-use instruction. Both passed installer integrity. I upgraded two copies from `13f399ba6`. The known entry refreshed. In the second project the edited assessment, onboarding task and inventory retained their own text.
- I followed the selected task through planning. An existing workflow comes up at the first opportunity. A new project waits for an end-to-end result. A second station can trigger review sooner if changes repeatedly touch unrelated code. An elapsed date comes up when work resumes. A matching release assessment moves the same row forward once. The guide and developer entry leave an edited row or link without authority. I read the instructions for these cases. No calendar process runs.
- The board lists one review after the shared readers land. Claim, link, snippet, content, neutrality, board, whitespace and installer integrity checks passed. The comparison from `247453315` to `7590bd5ba` found no missing Promise or incomplete comparison. It reported unrelated uncovered declarations and three in Step 31.
- The inventory run stopped at an environment check. A concurrent Promise-reporting test added a documented fixture function without a Guard. That correctly reported a new uncovered declaration. In `9934979e1` I guarded the synthetic declarations across the move, preserving every assertion and the graph behavior.
- With Cairn Python 3.13.13 on Mac I reran `python -B dev/tools/test_graph.py run --new-environment -n 3 --files tests/test_inventory_digest_contract.py tests/test_consumer.py tests/security/test_code_map.py`. All 456 environment cases passed. The three named files passed 59 cases and skipped four. The graph saved no passes because an environment input changed during the run. No new permanent test or scientific run.

## Review outcomes

1. Usual 1 taken. Step 2 and the walkthrough distinguish working code at adoption from an empty project.
2. Security 1 taken. Step 1 allows the exact new inventory digest. Verification checks the syntax tree and existing digest guard.
3. Security 2 taken. Step 1 separates the descriptive offer from the first action. Verification includes a project without Architecture and an edited board row.

## Code review -- Codex (independent Reviewer) -- 2026-12-14

1. **Release preparation adds a whole-project prerequisite.** `templates/modules/team-gated/adopter-release.md:9` tells every adopter with Architecture installed to assess the whole project while preparing a candidate. The accepted proposal says a matching release assessment can count once and that release never waits for the scheduled review. The existing guide already required a release map and assessment, but the added whole-project method is broader. The new mandatory instruction can delay publication even when the scheduled review is not due. Make the reuse conditional on an assessment already being done, while retaining the existing release checks and updating the row when it matches.
2. **The changed permanent test has no recorded run.** Commit `9934979e1` changes `tests/unit/test_test_graph_select.py`, but the implementation evidence lists only the inventory, Consumer and Code Map files. `dev/rules/testing.md` requires committing and running changed permanent tests through the graph, with command and result recorded. Run the changed test file through the graph and record the result; resolve any failure before closeout.

**Foundations.** I read the accepted proposal, the implementation diff and the recorded graph evidence at `e98ca4603`. The existing installer task, board and assessment supply the intended homes. I searched the review and release paths for the next review and found the existing release assessment; no new symbol was needed. I compared the changed test with its prior version: the assertions remain, while fixture Guards suppress unrelated uncovered declarations. I did not run permanent tests or repeat the disposable install. The graph run reported passing cases but saved no passes because inputs changed, so its evidence does not establish a reusable saved result. Planned symbols checked: none. No public function changed in this plan.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
