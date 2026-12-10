# Plan: Windows runner fixtures

**Source proposal**: [Finish the remaining Windows test graph checks](../../proposals/archive/2026-12-10-codex-finish-windows-graph-checks.md), Decision 1
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-10
**Rules that apply**: [testing](../../rules/testing.md), [protected surfaces](../../rules/protected-surfaces.md), [certifying runs](../../rules/certifying-runs.md)

## Build summary

Make the existing runner tests exercise portable launcher behavior on Windows and retain POSIX-only checks on a supported POSIX host.

## What exists

The shared `place_program` fixture in `tests/_windows_programs.py` makes a native executable on Windows and a script on POSIX. The launcher sees its own executable at `sys.argv[0]`. `run_child` already exercises Windows process cleanup and refusal of the POSIX inherited report descriptor in the [Windows runner plan](2026-12-09-shared-windows-runner.md). The committed `native` mark tells both pytest and the graph which cases require a host. Both affected files belong to the unit tier and remain applicable on Windows.

## The work

Edit only `tests/test_interpreted_rows.py` and `tests/test_native_runners.py`, reusing `tests/_windows_programs.py` without changing it. No doctrine surface changes. Decision 2 and its receipt test are outside this plan.

- Use `place_program` for the launcher and JavaScript version probes, including the `stub_repo` version probe. Keep `test_a_row_verify_refusal_stops_the_run_before_any_child_starts` on Windows: the refusal precedes report-descriptor use. Keep the Python cases using that fixture portable. Read the launcher hash from `sys.argv[0]`; preserve arguments, scrubbed environment, exit status and each refusal, including the assertion that a refused launcher saves no result. For `plain-file`, use an invalid executable on Windows and the existing missing execute permission on POSIX. Use the existing symlink helper where Windows privilege matters.
- Preserve the changed-launcher and timeout checks on Windows if the fixture can supply equivalent evidence. If executable mutation or process-existence checks cannot express the same promise, mark only `test_a_launcher_that_changes_while_it_runs_gives_no_pass` or `test_a_timed_out_launcher_leaves_no_process` as POSIX, respectively, and cite the shared runner's corresponding Windows coverage by promise. Do not claim the existing Windows cleanup check proves executable mutation.
- Mark the following six `stub_repo` cases `native("posix")`: `test_each_file_gets_its_own_child_and_scratch_folder`, `test_a_one_child_row_runs_every_file_in_one_child`, `test_parallel_files_overlap_and_a_failing_file_fails_the_run`, `test_progress_reports_each_file_after_its_own_checks_and_only_for_the_approved_runtime`, `test_nothing_of_a_file_is_reported_before_its_after_check_passes`, and `test_a_row_filter_hands_its_removed_lines_to_the_after_check`. Their child writes to an inherited POSIX report descriptor, which Windows deliberately refuses.
- Inspect each of the six native-runner failures. The following candidates use the POSIX package-folder contract, which rejects colon-separated paths and therefore Windows drive paths: `test_host_folder`, `test_r_project_library_is_checked_and_an_unset_setting_uses_r_library`, and `test_rust_host_folder_holds_no_cargo_configuration`. Mark only cases whose assertions cannot be expressed portably; preserve their portable assertions on Windows where possible. Keep `test_r_records_the_loaded_packages_and_refuses_an_outside_source`, `test_r_packages_load_only_from_the_place_packages_csv_names`, and `test_r_allows_tracked_startup_and_test_folder_files_and_keeps_vanilla` on Windows when the fixture can express their operations, including use of the symlink helper where appropriate. List every case actually excluded and its host requirement in this plan before code review.

Before adding any mark, check the candidate against release documents, `install/SAFETY.md`, shipped guard references and the protected-surface rule. Both files are unit-tier, not security-family files; a named protected guard must remain on Windows. If excluding one needs Security Review, stop and bring a separate decision rather than weakening it here. No roster or production change is authorized.

## Scope check

This is Decision 1 at the Maintainer's accepted standard tier, limited to existing tests. Decision 2 is accepted separately and is outside this plan.

**Scope delta — Maintainer, 2026-12-10:** “Go ahead with the windows issues,” in response to the request to fix the shared launcher and shipped copy so a startup refusal names the launcher, and rerun the checks. The underlying process failure remains in the error.

## Shown working

### Implementation evidence — 2026-12-10

Test edits are commit `6148b79c`. On macOS with Python 3.13.13, `/Users/kendal30/conda_envs/cairn/bin/python -B dev/tools/test_graph.py run --cross-platform --files tests/test_interpreted_rows.py tests/test_native_runners.py` collected and passed 150 cases, with no skips; both files were saved green. This ran from a clean linked checkout of that commit. The committed comparison `python -B dev/tools/test_graph.py coverage 02d01b6185936ba830f68f1c22a0e7e7ac5d9ab2 6148b79c4a0802a5992eae6bf8d67a125d4646ce` exited 0 with advisory inventory output.

The following cases require POSIX: `test_each_file_gets_its_own_child_and_scratch_folder`, `test_a_one_child_row_runs_every_file_in_one_child`, `test_parallel_files_overlap_and_a_failing_file_fails_the_run`, `test_progress_reports_each_file_after_its_own_checks_and_only_for_the_approved_runtime`, `test_nothing_of_a_file_is_reported_before_its_after_check_passes`, and `test_a_row_filter_hands_its_removed_lines_to_the_after_check` use an inherited report descriptor that Windows refuses. `test_r_project_library_is_checked_and_an_unset_setting_uses_r_library` and `test_rust_host_folder_holds_no_cargo_configuration` need an accepted host folder; the existing colon refusal rejects Windows drive paths. The host-folder refusal case remains applicable on Windows.

`test_a_launcher_that_changes_while_it_runs_gives_no_pass` needs POSIX because the Windows executable in this fixture cannot be rewritten while running. `test_a_timed_out_launcher_leaves_no_process` needs POSIX for its process-existence check. The [shared Windows runner evidence](2026-12-09-shared-windows-runner.md) separately exercised timeout and forced descendant cleanup; it did not establish executable mutation.

Commit `76c97b8a` corrected R report paths to use the slash-rooted spelling on Windows and verifies that the spelling resolves to the same scratch path. On macOS the same graph command reran `tests/test_native_runners.py`: 81 passed, no skips, and its result was saved; it reused the earlier interpreted-runner pass. `python -B dev/tools/test_graph.py coverage 76c97b8a^ 76c97b8a` exited 0. A wider comparison from `6148b79c` to `76c97b8a` included intervening unrelated commits and exited 1; each fixture commit's immediate-parent comparison exited 0.

On Windows, Python 3.13.17, the configured `cairn-remote-windows` launcher ran both files at `76c97b8a`: 137 passed, 11 skipped and 2 failed. The graph saved the native-runner file as passing and the interpreted-runner file as failed. The failures were an extra `PROCESSOR_ARCHITECTURE` environment variable and the invalid executable refusal `a native program could not start`, which did not name the launcher as the existing assertion requires.

The authorized launcher fix is commit `8b2025b82`; it prefixes a failed identity launch with the launcher name and preserves the underlying error. Both launcher copies match. The installed lock has no existing launcher entry. `python -B dev/tools/test_graph.py coverage 8b2025b82^ 8b2025b82` exited 0. With Mac Python 3.13.13, the same two-file graph command reran the interpreted file: 69 passed and no skips; the native file reused its saved pass. With Windows Python 3.13.17, `CAIRN_LAUNCHER_CAIRN_REMOTE_WINDOWS=/Users/kendal30/Modeling/Cairn/launchers/cairn-remote-windows /Users/kendal30/conda_envs/cairn/bin/python -B dev/tools/test_graph.py run --launcher cairn-remote-windows --retry --files tests/test_interpreted_rows.py tests/test_native_runners.py` reran the interpreted file: 61 passed and 8 skipped; the graph saved it green and reused the native file's pass. The eight interpreted skips match the eight POSIX marks listed above, so the preflight refusal and every launcher refusal, including the no-result assertion, ran. The earlier native run's three skips correspond to its two POSIX marks and `test_javascript_driver_keeps_a_failure_behind_a_repeated_name`, which skips when Node is absent. Collection order was checked against the native file's Windows progress. The three portable R cases ran and passed on Windows.

After committing the test edits, use the existing cases to check the repaired behavior. Run the two affected files as the next Windows graph batch using the configured launcher and the Windows `cairn` Python; confirm both files remain applicable, the preflight refusal and portable assertions run, and a refused launcher leaves no result. On a supported POSIX host, run the same affected files and confirm each marked case actually runs. Record commands, interpreter versions, results and every exclusion in this plan. Use the existing graph host selection and inspect collection/roster evidence so a skip cannot masquerade as a pass. If equivalent Windows evidence for either launcher case is absent, record that limitation and the precise existing Windows promise that remains covered.

Run `python -B dev/tools/test_graph.py coverage BASE HEAD` for the committed implementation and resolve incomplete comparisons. Follow the standing prose gates for this plan and run `python dev/tools/claim_check.py` on it before committing. Graph refreshes use committed inputs and follow the testing rule.

## Author response — Codex (Implementation) — 2026-12-10

Accepted the review finding and updated the Decision 2 status; its work remains outside this plan.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 14055 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 1 | 26330.8 | none | unknown |
| closeout | gpt-6.2-sol | high | 2 | 54030 | none | unknown |
| code review | gpt-6.2-sol | high | 5 | 139024.8 | none | unknown |
| implementation | gpt-6.1-terra | medium | 264 | 1575971.2 | 188.5 s | unknown |
| record host run outcomes on the planning board | gpt-6.2-sol | high | 6 | 487105.6 | none | unknown |
| record host run outcomes on the planning board | gpt-6.2-astra | frontier | 5 | 442363.2 | none | unknown |
| implementation | gpt-6.2-astra | frontier | 60 | 3545990.4 | 188.5 s | unknown |
| plan-authoring | gpt-6.2-astra | frontier | 87 | 7170913.6 | none | unknown |
| disposition | gpt-6.1-terra | medium | 19 | 98505.8 | none | unknown |
| plan-review | gpt-6.1-terra | medium | 5 | 20819.2 | none | unknown |
| plan | gpt-6.1-terra | medium | 34 | 150915.2 | none | unknown |

Commits: 12 before the archive commit (changed the plan or name it).

## Plan review -- Codex (Reviewer) -- 2026-12-10

The plan covers Decision 1, with one stale status to correct. I found no other plan finding.

1. **Correct the Decision 2 status.** The scope check says Decision 2 awaits a decision, but the proposal now records the Maintainer's acceptance. Update that sentence while keeping Decision 2 outside this plan. [Proposal Decision 2](../../proposals/archive/2026-12-10-codex-finish-windows-graph-checks.md)

I reviewed plan commit `2d9241f74`, the accepted proposal, the affected test cases, the shared executable and symlink fixtures, and the testing and protected-surface rules. I searched for existing uses of the fixtures and checked named cases against the release and safety references. I ran no tests or Windows checks. The fixture's behavior on the affected cases and the final exclusions remain unverified until the planned host runs.

**Foundations**

1. **What already exists?** `place_program`, `make_symlink` and the `native` mark provide the existing mechanisms; the shared runner already covers Windows cleanup and descriptor refusal.
2. **Is the arc complete?** The plan preserves the portable preflight case, checks protected guards before exclusions, and requires committed graph evidence on Windows and a POSIX host.
3. **Is there a simpler set of changes, including fewer tests?** Reusing the existing cases and fixtures is the smaller route identified; the actual host exclusions depend on implementation evidence.

## Code review -- Codex (GPT-6.2 Sol, Reviewer) -- 2026-12-10

I found no open issue in the fixtures or the launcher fix. The invalid Windows executable now fails during the identity check and names the launcher. The original startup error remains in that message. The identity and hash checks still run on the successful path. The test continues to require no command record for every refused launcher.

**Foundations**

1. **What already exists?** The fixtures use the existing executable and symlink helpers. The launcher adds context to the failure from the existing child runner.
2. **Is the arc complete?** The ten new POSIX marks remove those cases from Windows and preserve them on Mac. The plan names each exclusion and links Windows evidence for timeout and descendant cleanup. It identifies executable mutation as a POSIX-only check. Windows still exercises the refusal before child start, all launcher refusals and the portable R checks.
3. **Is there a simpler set of changes?** The changes preserve the existing cases. On Windows a successful scrubbed environment may now include the observed `PROCESSOR_ARCHITECTURE` entry. The assertion still rejects other unexpected names. The R fixtures assert that the reported spelling resolves to the scratch path before using it.

I read the fixture changes from `6148b79c4^` through `8b2025b82`, compared the launcher twins, and checked the changed cases against the protected guard references. I read the Mac and Windows graph evidence committed in `9f947fce`. I did not repeat those runs. The Windows runs establish behavior on the configured VM. They give no Windows evidence for changing a launcher executable while it is running. Planned symbols checked. There are no new public symbols.
