# Plan: Reuse upgrade test projects and exercise profile recovery

**Source proposal**: dev/proposals/archive/2026-12-14-codex-upgrade-test-setup.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: plan usual 346a9e97b (Codex, 2026-12-14); code usual 94440b2c7 (Codex, 2026-12-14)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Prepare matching installations once per test worker and require eight profile checks to complete a real upgrade.

## What exists

At 6a06152c8 the edit checks copy a committed installation, retirement checks copy a clean project and adoption checks already share an empty module roster. The two profile tests change the lock and call apply without preparing a stage. A missing stage can stop apply before recovery, leaving the profile absent for the wrong reason.

The proposal estimated 112 installation attempts on one Mac worker at fb8f562bf, assuming Git 2.45 or newer, working links and no retries. Commit 92f7b02c3 already combined two installer state cases and two layout cases. Credit the estimated three saved attempts to those merges once. The proposal's target of about 18 total remains an estimate.

**Planned symbols.** All are private test helpers. Keep setup local unless two files need identical inputs.

| Symbol | Job |
|---|---|
| `_copy_project` | Extract the edit suite's copy logic into `tests/_upgrade_fixture.py` to isolate writes and rebind copied Git administration for the destination. |
| `_edited_seed` | Reuse `pristine_install` and the edit and stage operations once for cases with the same starting edit. |
| `_state_seeds` | New worker fixture to call existing installer builders once per distinct configuration and history on demand. |
| `_recorded_release` | Extract the shared real Git history from `TestVerbatimEqualToRecordedRelease` to avoid repeated template commits. |
| `_work_intents_seed` | Reuse `_install` for the common module roster, separate from `empty_adoption_seed`. |
| `_metadata_projects` | New worker fixture to retain one verified review area per field and discard any unchecked or changed copy. |
| `_apply_profile_stage` | Reuse `_plant_stage` and the real upgrade command to require successful installation of the staged note. |

## The work

1. In `tests/_upgrade_fixture.py` copy into fresh temporary paths with links and modes preserved. Never hardlink writable files to the source. Keep logs, caches, host settings and edits local to each case. Rebind any copied Git administration before use.
2. In `tests/test_upgrade_edit_check_runs_no_project_programs.py` share the committed installation, local edit and real stage across the six failure cases, twelve other variants and working control identified in the proposal. Prepare the stage before installing case-specific Git substitutes. Use the control to show the relocated stage updates its own copy and leaves the original untouched. If relocation changes behavior, stage each copy separately. Keep actual Git failures, timeouts, native force checks, linked worktrees and per-case Git version reset.
3. In `tests/test_installer_state_checks.py` group solo, skills, old-helper, architecture and retirement projects by installation inputs and recorded state. Apply each local edit independently. Install fresh over existing files, for refused lock writes and for starter promotion. Share one committed template history with the relevant verbatim file and matching record. Keep the working tree change, stale base hash, independent lock variations and no-write checks. Track only the two required files for literal filename matching. Aim for about ten installations.
4. In `tests/unit/test_upgrade_layout_and_modules.py` copy the work-intents project where inputs match. Keep empty, plain solo, scientific and explicit-module configurations separate. Use `_minimal_discovery_project` only where the board, inventory and lock suffice. Keep a real install over the pre-existing hardlink, first and repeat adoption, and all fourteen damaged baselines. Aim for about six installations.
5. In `tests/test_upgrade_refuses_hostile_project_data.py` keep all six fields by eight names as independent command calls. Take the project out of the cache before changing it. Restore pristine metadata, apply one variation, snapshot the full project and check refusal, output and unchanged state. Return the project only after every check succeeds. Keep separate copies for successful writes, link changes and audited reads.
6. In that file start each of the three line-break and five invalid-value cases without a profile. Write the changed lock before calling `_plant_stage` from `tests/test_upgrade_lockfile_path_containment.py` so the stage matches the lock. Require zero exit, the exact staged notes and continued profile absence. Retain traceback and injected-line checks. Pair one case with an otherwise identical clean lock and require a readable profile matching the original project name, preset and size. Keep the existing present-profile control.

## Scope check

Same as the accepted standard proposal. No doctrine surface changes. Keep every distinct input, public operation under test, assertion, native mark, tier, host and independent security trigger. Update fixture descriptions and Guards for the promises exercised. No further protected reductions or changes to shipped behavior.

## Shown working

Compare the four files against the post-merge baseline. Trace each input and assertion to its surviving case. In the selected checks demonstrate that omitting the stage breaks the repaired success assertion, the clean control creates the profile and a failed metadata case cannot contaminate the next one. Reject reuse that changes the refusal, depends on order or costs more than it saves.

After committing implementation run graph coverage once and run the selector's set unchanged. Record installations, copies and command counts separately from elapsed times. Compare only successful file runs on the same host and interpreter. The proposal's failed Windows runs for edit checks and hostile data provide no timing baseline. No tests or graph runs during drafting.

## Implementation closeout — Codex, 2026-12-14

I compared the four suites with `92f7b02c3`. Each still has its distinct install and upgrade operations, native cases, 14 damaged baselines and 48 metadata refusals. Eight missing-profile cases now require a successful apply and the staged note. The clean control must recover all three profile fields. I traced the missing-stage refusal in `install/_scaffold/upgrade.py` through the CLI to a nonzero exit, which fails the new assertion. The metadata fixture removes the project before mutation. A failure exits before reinsertion, so the next case builds a new project. The relocated-stage control checks the untouched original as well as the edited copy.

Counting fixture paths once per worker, edit checks, installer, layout and hostile data need about 1, 10, 6 and 1 installations respectively. The earlier estimate was 1, 42, 68 and 1, including three already saved by the light proposal. Edit setup trades 18 stage operations for one extra copy (32 to 33) and a real apply. Hostile setup trades 158 copies for 117 and adds one command (249 to 250). Layout uses 86 copies, including 20 empty and seven collision cases. Installer adds 29 project and five single-template copies. These are source counts. Parallel workers can repeat setup.

The first Mac run exposed a one-file fixture with a full module list and a missing authentication fixture constant. Commit `459ba18dc` corrected both. Coverage found no new unresolved guards. I combined the seven selected files and the correction's three with the other test changes. All 24 files that needed a run passed on Mac with Cairn Python 3.13.13 (1,297 passed and two skipped). I did not run these changes on Windows or Linux.

The Mac graph's last successful file times before and after, in the same order as above, were 211 to 223, 349 to 380, 309 to 270 and 111 to 91 seconds. I kept the simpler shared setup because it eliminates repeated installs and stages while preserving the checks. Concurrent work and worker placement differ. The times do not establish a speedup.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 65.0% (1,993 of 3,066 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.3-astra | frontier | 1 | 64548.8 | none | unknown | none |
| revise | gpt-6.3-astra | frontier | 23 | 1702777.2 | 5.1 s | unknown | 24 |
| revise | gpt-6.1-terra | medium | 4 | 30188 | 5.1 s | unknown | 24 |
| code-review | gpt-6.3-astra | frontier | 25 | 1723331.6 | 11.2 s | unknown | 6 |
| code-review | gpt-6.1-terra | medium | 17 | 112737.95 | 11.2 s | unknown | 6 |
| verify | gpt-6.3-astra | frontier | 10 | 619080 | none | unknown | none |
| 3 | gpt-6.3-astra | frontier | 21 | 967810.8 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 29 | 1388808 | none | unknown | none |
| 4 | gpt-6.3-astra | frontier | 10 | 579414.4 | none | unknown | none |
| review-response | gpt-6.3-astra | frontier | 5 | 184653.2 | none | unknown | none |
| Plan review | gpt-6.1-terra | medium | 10 | 49452.65 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 11 | 401031.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-upgrade-test-setup.md&#58; disposition | gpt-6.3-astra | frontier | 4 | 330579.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-upgrade-test-setup.md&#58; proposal | gpt-6.3-astra | frontier | 23 | 1812756 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-upgrade-test-setup.md&#58; proposal | gpt-6.1-terra | medium | 1 | 1961 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).

## Plan review -- Codex (Reviewer) -- 2026-12-14

I found no plan finding. I read the accepted proposal and the plan at `bc7e4468f`, the profile and hostile-metadata cases, the stage builder, and the named fixture patterns. The eight profile cases currently check absence without requiring apply to succeed. `_plant_stage` binds its metadata to the current lock; planting after the lock edit and checking the installed note addresses the early-exit gap. The clean control is needed to distinguish a refused recovery from recovery that never runs.

I checked the planned reuse against the existing `pristine_install`, `empty_adoption_seed`, `collision_seed`, `_minimal_discovery_project` and `_plant_stage` helpers. I also searched for project-copy and Git-administration helpers; the edit suite's `project` and `_copy_of` use `copytree`, while the linked-worktree helper creates a real Git worktree. I found no general rebinding helper in that search. The plan conditions stage relocation on a control and requires isolated copies and Git rebinding. The metadata cache must discard a failed or changed project before reuse; the plan explicitly requires that and a check of failed-case isolation.

I did not run tests, the graph, or time the proposed setup. I did not prove that a stage is relocatable or that copying saves time on either host. The plan requires those implementation checks and preserves the original cases and security triggers.

**Foundations**:

1. **What already exists?** Session-scoped installations and adoption seeds, project copies, a minimal discovery builder and a stage builder already provide the pieces named above.
2. **Is the arc complete?** The four test files, shared fixture, fixture descriptions and Guards are in scope; the plan requires comparison with the post-merge baseline and graph-selected checks after implementation.
3. **Is there a simpler set of changes, including fewer tests?** Reuse the existing builders and keep setup local where inputs differ, as planned. Removing distinct cases would not preserve the accepted scope.

## Code review -- Codex (independent Reviewer) -- 2026-12-14

**Findings:** none.

I compared the changes at `2a23405e8` and `4ec98485a` with `92f7b02c3` and the accepted plan. I traced the changed setup, assertions and marks, including the real fresh-install and hardlink cases, the fourteen damaged baselines, the Git failure matrix, and the eight profile inputs. The profile cases now require apply to succeed and install the staged note; the clean control reads the recovered values. The relocated-stage control checks the copied project and the original. The metadata cache removes a project before changing it and returns it only after the refusal, output and unchanged-state assertions pass. I found no concrete lost outcome in the paths I traced.

Planned symbols checked: `_copy_project`, `_edited_seed`, `_state_seeds`, `_recorded_release`, `_work_intents_seed`, `_metadata_projects`, and `_apply_profile_stage`. I searched for project-copy, seed and profile-stage helpers, including the existing `world`, `empty_adoption_seed` and `_plant_stage` helpers. The new local fixtures use the existing builders for distinct inputs; I found no suitable general copy and Git-rebinding helper to reuse. The added functions are test helpers or fixtures; no new production public function needs a `Promises:` block.

I read the selector output in `/private/tmp/cairn-test-edit.aut5ELdo/upgrade`; it names seven files. The coverage report and selected run had not completed at this review. I did not run permanent tests, independently check every assertion, measure installation or copy counts, or run on Windows. The plan still requires completed graph evidence, the comparison and counts, and demonstrations of the missing-stage and failed-cache paths before closeout.
