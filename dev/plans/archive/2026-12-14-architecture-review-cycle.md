# Plan: Make Architecture reviews visible at planning time

**Source proposal**: [Architecture review cycle](../../proposals/archive/2026-12-14-codex-architecture-review-cycle.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 70a5de8d9 (Codex, 2026-12-14); plan security d90944058 (Codex, 2026-12-14); code usual a049adae7 (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Planning board](../../rules/planning-board.md), [Conventions](../../rules/conventions.md)

## Build summary

Give an agent a place to find a due Architecture review and a way to schedule the next one.

## What exists

The [installer](../../../install/_scaffold/install.py) renders the existing four fields of each module task for onboarding and inventory. Before this work the Architecture task in [config](../../../install/_scaffold/config.py) and the [module](../../../templates/modules/team-gated/architecture-review.md) promised no recurring work. The [assessment](../../../templates/modules/team-gated/architecture_review_template.md) already holds the five lenses and project evidence. Step 33's [guidance](../../proposals/archive/2026-12-14-codex-architecture-guidance.md) supplies the review method. Keep that change separate.

**Planned symbols.** None. Reuse the existing discovery row, onboarding task, editable board, assessment and developer entry. The board reader does not determine whether a review is due.

## The work

1. Change only the purpose, first action and expected result strings for Architecture in `_MODULE_DISCOVERY`. Use a descriptive purpose in the optional offer. Put scheduling in the selected module's first action. Point from the assessment to the guide. Append only the new rendered entry's digest to `_RELEASED_INVENTORY_DIGESTS`. Retain all previous digests and exact matching. Keep the module key, entry path, four-field shape, task markers, merge logic and permissions unchanged. No new interpolation or shell text. An old onboarding task can survive an upgrade. Make the current guide authoritative for timing and preserve the project's records.
2. Put the procedure in the existing guide beside the method. On adoption, the agent schedules a review for the first planning opportunity with working code. An empty project uses its first end-to-end workflow. A project already using the module takes up its last assessment. A project without it has no duty. The agent checks the one outstanding row at planning and milestone close. Explain when to bring it forward, how to use a matching release assessment once and how to replace a missed trigger. A date is checked at the next working session. Preserve the Maintainer's authority over changes, tests and removals.
3. In Developer entry in [local collaboration](../../agent_collaboration.md) and [its installed source](../../../templates/core/dev/agent_collaboration.md), route an agent choosing work or closing a milestone to the row and guide. Use the installed path for adopters and the source guide here. Keep orientation read-only. Point from the assessment setup to this procedure. Connect Cairn's release sweep to the existing assessment, leave publication independent and record one next review for Cairn. Keep the plan and proposal templates unchanged.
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
4. Code 1 taken. The adopter release guide now credits a matching assessment already underway. A scheduled review adds no prerequisite.
5. Code 2 taken on evidence. The recorded command ran `tests/unit/test_test_graph_select.py` automatically in the 456 passing environment cases. The Python configuration in [pyproject.toml](../../../pyproject.toml) names the entire unit folder. The [runner](../../tools/_test_graph/core/environment.py) includes that folder before named files. The later independent revision `e66960205` belongs to the Promise-reporting work.

## Implementation closeout -- Codex -- 2026-12-14

An adopting project now sees one next review during planning. No new plan or proposal field, release condition or background job was added. The changed inventory passed on Mac. I did not run other hosts or refresh unrelated graph results. The [batch refresh rule](../../rules/testing.md#refresh-graph-evidence-in-batches) covers saving results after concurrent changes.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 80.2% (5,580 of 6,961 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| implementation | gpt-6.3-astra | frontier | 58 | 4630977.6 | 506.3 s | unknown | 6 |
| code-review | gpt-6.1-terra | medium | 21 | 101513.6 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 3 | 216769.6 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 21 | 4149601.6 | none | unknown | none |
| plan-security-review | gpt-6.2-sol | high | 6 | 58648 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 10 | 184457.6 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 10 | 60939.6 | none | unknown | none |
| planning | gpt-6.3-astra | frontier | 4 | 458174.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-architecture-review-cycle.md&#58; decision | gpt-6.3-astra | frontier | 2 | 201763.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-architecture-review-cycle.md&#58; revision | gpt-6.3-astra | frontier | 2 | 209969.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-architecture-review-cycle.md&#58; review | gpt-6.1-terra | medium | 11 | 66755.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-architecture-review-cycle.md&#58; review | gpt-6.3-astra | frontier | 2 | 192891.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-architecture-review-cycle.md&#58; proposal | gpt-6.3-astra | frontier | 7 | 716920 | none | unknown | none |

Commits: 9 before the archive commit (changed the plan or name it).
