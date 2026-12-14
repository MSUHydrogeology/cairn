# Plan: Guards name only what a test uses directly

**Source proposal**: dev/proposals/archive/2026-12-12-claude-direct-use-guards.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

Every whole-file guard in `tests/` is either one of five labelled cases or is removed, and function guards replace file guards where a test calls the functions directly.

## What exists

Read at `420d30c31`.

- **Guards.** `tests/` has 188 tracked Python files. 157 carry a `Whole-file guard reasons:` section in the module docstring, a free-text line per guarded file. The proposal counted 850 whole-file guard lines at `ed7858d1d`; the first step recounts at the plan's base commit.
- **No code reads the reasons.** A search of `dev/`, `templates/`, `install/` and `docs/` finds `Whole-file guard reasons` only in prose: `tests/README.md` ("Explain whole-file guards"), `dev/release/RELEASE_PROCESS.md` (Sweep C item 2), `dev/rules/testing.md` and its source `templates/core/dev/rules/testing.md`, the lock base copy `dev/.cairn/base/dev/rules/testing.md`, and the tests' own docstrings. The selector reads only the `Guards:` list, so the label change is prose and removals change which tests rerun.
- **Order.** This plan follows the [promise graph plan](2026-12-12-promise-graph-selection.md). Start only after that plan's step 9 is committed, so tests that reach code indirectly already reach it by promise. Start each step from the latest committed state; that plan also edits `tests/unit/test_test_graph_select.py`, both rule files and the lock.
- **Protected set.** `dev/rules/protected-surfaces.md` exempts from the promise-only cut: tests of high-risk surfaces, security-family files and `native` marks, and tests that a release document, `install/SAFETY.md` or `install/_scaffold/SECURITY_MUTATIONS.md` names as a guard.

**Planned symbols.** None. No code is added; this is guard text, rule prose and the lock.

## The work

Declare each step (`intent.py stage --plan dev/plans/archive/2026-12-12-direct-use-guards.md --step <n>`) and claim its files first.

1. **Check the order, then count and list, before any edit.** Confirm with `git log` that the promise graph plan's step 9 is committed; stop if it is not. Parse every `tests/` docstring (`ast.get_docstring`) at the base commit. Record, in scratch: whole-file and folder guards by test file and by guarded path, split by Python, Markdown, data and folder; the number of function guards; the protected batch; and the 521-edit comparison inputs. The scripts stay in scratch.
   - **Protected list.** A test is protected if any base-commit guard, by path, folder, dotted name or `file::name`, names a high-risk surface, or if it is a security-family file, carries a `native` mark, or is named as a guard by a release document, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` or a shipped file. Commit the list, with its file and guard counts, into this plan before step 3.
   - **Direct-call list.** For each test, an AST list of the repository functions it imports, names or calls, with a name imported through `install/scaffold.py` mapped to the function the engine package defines (for example `scaffold.main` to `install/_scaffold/cli.py` `main`). Run it after each batch against the new guard set; a listed function with no guard is fixed by one guard out and one in. Before step 3, check on a throwaway commit that `select` resolves a guard on such a defining function.
   - **Label check.** Also check every remaining whole-file or folder line against the label form of step 2.
2. **Rule words.** Replace the free-text instruction with the five labels, keeping the `Whole-file guard reasons:` heading and giving each line the form `<path> — <label>`, in: `dev/rules/testing.md` > "Link the check to what it guards", `templates/core/dev/rules/testing.md` > "Link the test to what it guards", `tests/README.md` > "Explain whole-file guards" (retitle to the labels), and `dev/release/RELEASE_PROCESS.md` Sweep C item 2. State the direct-use definition (imports, loads by path, runs as a program, reads as data or a document), function guards first, the four file cases and the `folder` label, and remove "a file guarded whole also carries its own promise block". Exact replacement, not regeneration. Refresh the rows in `dev/.cairn/cairn-lock.yml` and the base copy; `python install/verify_integrity.py --target .` must say OK. Doctrine surface: the testing rule; no `AGENTS.md` change.
3. **The pass over `tests/`, one implementer.** For each file guard in each test file, in this order: (a) if the test's own code calls functions of the file directly, replace the file guard with those function guards; (b) else if one of the four cases fits, keep the guard and replace its reason line with the label (`document`, `program`, `copy`, `computed-load`) and, for folders, `folder`; (c) otherwise remove it. `program` guards only the entry file (`dev/tools/intent.py`, not `dev/tools/_intent/`). Add no guard on a file the test did not already guard, and no test case; change no assertion, fixture or test body. Where a test guards a file and a function in it, the function guard stands and the file guard goes unless a case applies.
   - **Order of the cases.** A test that reads a file's text or parses its source (including Python read as text or with `ast`) keeps that file as `document`, or the folder as `folder` when it reads every file there, before rule (a) applies. A name imported through `install/scaffold.py` counts as a call into the engine function that defines it, so (a) guards that defining function.
   - Edit by exact replacement or patch, a file at a time. Ordinary tests first, in batches that each commit alone.
   - **Protected batch.** The files in the protected set form one separate commit, so one Security Review reads exactly those removals. Count its files and guards in the commit message. A removal that would leave a high-risk file (the surfaces in `protected-surfaces.md`) with no guard stays out of the commit; the commit message names the file and its last guarders, and it goes to the Maintainer.
4. **Lists without fixing.** A test whose list would end empty is left empty (it becomes unlinked, which the graph shows as stale), unless it is protected, when it keeps its most direct file guard. Run `status` after the pass and report the count of newly unlinked tests; each is listed with `Remaining:` and the Maintainer's call to delete it, so none is left to rerun silently. Write in the plan's closeout: tests left with no guard on anything they call; tests whose direct subject has no `Promises:` block; functions guarded by more than ten test files; source files that some test guarded before the pass and none guards after. Each carries one `Remaining:` line with its home.
5. **Close.** `CHANGELOG.md` entry, then hand off with `test_graph.py coverage B F`.

## Scope check

The same as the proposal, with one reading for review: "reads it as data or as a document" includes a test that opens a Markdown, YAML, JSON or text file by path to check its content, and includes Python source read as text or parsed, and excludes reading a file only to copy it into a scratch repository (that is `copy` only when the test compares copies or checks a digest code verifies). Files outside `tests/` that hold guards, if any, are listed in step 1 and covered by the same rules.

## Shown working

- **Counts.** Before and after, by kind, from the step 1 script. The number of guards added on a file the test did not already guard is zero: for every test, the set of files its new guards sit in (a function guard counts as its file) is a subset of the files it guarded before.
- **Labels.** Every remaining whole-file or folder guard carries exactly one of the five labels, and no `Whole-file guard reasons:` free text remains.
- **Bodies unchanged.** `git diff` of `tests/` shows changes only inside module docstrings' `Guards:` and label sections; an AST comparison of each file with its docstring removed is identical before and after.
- **Selection.** Run the 521-edit comparison before and after (step 13's recipe, starting no tests): record median, mean, counts at three or fewer and above ten, and the 15 largest selections with their guards. The check that the selection falls and that no edit to a function a test calls directly selects fewer tests than before.
- **Existing checks.** `python tests/check_cairn.py`, `python dev/tools/claim_check.py` and `link_check.py` on the changed prose, the byte comparison of rule copies, and `test_graph.py select <base> HEAD` to name the tests the pass's own changes select. If it names more than ten files, ask for the count first. Run the named files with `test_graph.py run --files <list>`.
- **Security Review.** The plan-stage Security Review reads this plan; a second one reads the protected batch commit, as the rule requires, and step 1 records that batch's size first. A new negative control is not needed because no check is added or widened.

## Order change -- 2026-12-12

The Maintainer, asked whether this plan must wait for promise-graph selection to land: "It doesn't need to wait, right?" So implementation starts now, with these changes to the order above:

- The worktree is based on `b3e126e27`, the promise-graph implementation still in progress. The `0.11.1-dev` branch is not touched; the coordinator lands these commits.
- Step 1's `git log` check of promise-graph step 9 is skipped.
- Step 2, the rule wording, waits until promise-graph lands. The tests carry the five labels before the rule files say so; the rule files, `tests/README.md`, Sweep C item 2 and the lock rows are not changed here.
- `tests/unit/test_test_graph_select.py` is not edited, because the promise-graph plan is still editing it. Its one whole-file guard (`dev/tools/_test_graph/core/facts.py`, a direct import of `MODULE_PROMISE_UNIT`) is left as it is.
- A test run over ten files needs the Maintainer's approval of the count. No test was run for this pass.

## Step 1 record -- Claude Sonnet 5.5 (Implementer) -- 2026-12-12

Measured at `b3e126e27` with scratch scripts (kept outside the repository), on Cairn Python 3.13 on the Mac.

- **Counts at the base.** 188 tracked Python files in `tests/`; 165 carry a `Guards:` list. They hold 867 whole-file or folder guard lines (600 Python, 151 Markdown, 98 data, 18 folder) and 1,035 function guards (954 dotted names, 81 `path::name`). 107 files carry a `Whole-file guard reasons:` section at the end of the pass; 157 did at the base. Outside `tests/`, 8 Python files (`examples/` and `reference-model/python/tests/`) and 45 non-Python reference-model tests carry the same section; this pass does not touch them (see Remaining below).
- **Protected set.** 128 of the 165 files are protected by the rule: 13 security-family files, 5 under `tests/security/`, 36 with a `native` mark, 14 named by a release document, `install/SAFETY.md` or `SECURITY_MUTATIONS.md`, 9 named by another shipped Markdown file, and the rest by guarding a high-risk surface (`install/scaffold.py`, `install/_scaffold/`, `install/verify_integrity.py`, the session reader and writer, `portable_security_sweeps.py` and its policy, Python files under `templates/`, the lock). Counts overlap. 125 of them change in this pass: 743 whole-file or folder guard lines at the base. The 32 ordinary files that change hold 119 lines. The protected batch is its own commit.
- **Direct-call list.** For each test, an AST list of the repository functions it imports or names, with names imported through `install/scaffold.py` mapped to the engine function that defines them, compared with the guards after the pass: no function of a previously guarded file is left without a guard. 131 removed file guards were replaced by function guards.
- **Selector.** On a throwaway commit, `select` resolves a dotted guard on an engine function (`install._scaffold.cli.main` in a test that previously guarded only the file), a `path::name` guard (`templates/modules/team-gated/intent.py::_load_engine`) and a folder guard on a Python edit (`install/_scaffold/_guard.py` selects `test_python_floor.py`).
- **Selection at the base (starting no tests).** 274 covered files (the files the base guards name; step 13's covered set also took roster paths). Edit A: median 2, mean 3.86, 160 at three or fewer, 18 above ten. Edit B (161 files with a function): median 3, mean 5.09, 84 at three or fewer, 13 above ten. The largest: `templates/skills/_lib/git_read.py` (25), `install/_scaffold/upgrade.py` (23), `templates/skills/_lib/session.py` (23); edit B `install/_scaffold/cli.py` (41).

Protected list (the 128 files at the base):

```text
tests/contract/test_board_closeout_warning.py
tests/contract/test_scientific_check_guidance_ships.py
tests/contract/test_stewardship_rules_ship.py
tests/contract/test_writing_rules_ship.py
tests/integration/test_deleted_tracked_markdown.py
tests/integration/test_link_check_exclusions.py
tests/release/test_first_session_report.py
tests/release/test_forge_label_tool.py
tests/release/test_gitattributes_install.py
tests/release/test_install_time_onboarding.py
tests/release/test_portable_security_sweeps.py
tests/release/test_presets.py
tests/release/test_profiles_smoke.py
tests/release/test_quality_gate_neutrality.py
tests/release/test_quickstart_sequence.py
tests/release/test_release_members_contract.py
tests/release/test_retire_wrapper.py
tests/release/test_scaffold.py
tests/release/test_scaffold_substrate.py
tests/release/test_scientific_starter.py
tests/release/test_security_check.py
tests/release/test_skills_upgrade.py
tests/release/test_test_graph_port.py
tests/release/test_upgrade.py
tests/release/test_upgrade_added_slots.py
tests/release/test_upgrade_inventory_digests.py
tests/release/test_upgrade_layout_migration.py
tests/release/test_upgrade_lists_old_paths.py
tests/release/test_upgrade_module_additions.py
tests/release/test_upgrade_record_move_architecture.py
tests/release/test_upgrade_removes_retired_files.py
tests/release/test_upgrade_side_door_parity.py
tests/security/test_code_map.py
tests/security/test_git_interpreter_binding_portable.py
tests/security/test_git_read.py
tests/security/test_git_read_routes.py
tests/security/test_prose_tools.py
tests/test_api_access_security.py
tests/test_board.py
tests/test_broad_run_guard.py
tests/test_check_cairn_content.py
tests/test_claim_check_module.py
tests/test_code_map_outline.py
tests/test_config_module.py
tests/test_content_scan.py
tests/test_core_dev_folders.py
tests/test_default_security_stance.py
tests/test_doc_drift_tools.py
tests/test_documentation_plan_module.py
tests/test_drift_surfacing.py
tests/test_engine_copy_fallback_contained.py
tests/test_facade_loader_cleanup.py
tests/test_fork_advisory.py
tests/test_generated_output_scan.py
tests/test_hardening.py
tests/test_install_report_slots.py
tests/test_installer_advisory_checks.py
tests/test_installer_macos_checks.py
tests/test_installer_state_checks.py
tests/test_interpreted_rows.py
tests/test_inventory_digest_contract.py
tests/test_issue_capture_bootstrap.py
tests/test_lockfile_provenance.py
tests/test_manifest.py
tests/test_meter_split.py
tests/test_model_selection_stub.py
tests/test_module_board_offers.py
tests/test_module_merge.py
tests/test_module_merge_lockfile.py
tests/test_native_marks_collection.py
tests/test_native_runners.py
tests/test_notice_install.py
tests/test_onboarding_seed_roster.py
tests/test_onboarding_slot_substitution.py
tests/test_practice_modules.py
tests/test_profile_grammar.py
tests/test_python_floor.py
tests/test_reference_scripts.py
tests/test_release_members_components.py
tests/test_replacement_tools.py
tests/test_repo_root.py
tests/test_review_stance_in_shipped_files.py
tests/test_review_sweep_ships.py
tests/test_roster_finalization.py
tests/test_rules_folder_offer.py
tests/test_scaffold_loader_checks.py
tests/test_scope_reduction_trap.py
tests/test_security_audit_threshold.py
tests/test_security_capability_install.py
tests/test_security_finding_confidentiality.py
tests/test_security_leaf.py
tests/test_security_lint.py
tests/test_security_marker.py
tests/test_security_net.py
tests/test_security_stack.py
tests/test_security_verification.py
tests/test_session_contained.py
tests/test_session_encoder.py
tests/test_session_environment.py
tests/test_session_first_session.py
tests/test_session_handoff.py
tests/test_session_interpreter.py
tests/test_session_kernel.py
tests/test_session_launcher.py
tests/test_session_launcher_security.py
tests/test_session_lock.py
tests/test_session_skill_copies.py
tests/test_session_split.py
tests/test_skills_fanout.py
tests/test_skills_install.py
tests/test_skills_matrix.py
tests/test_skills_onboarding.py
tests/test_skills_security.py
tests/test_skills_self_heal.py
tests/test_status_vocabulary_advisory.py
tests/test_test_graph_project_trust.py
tests/test_upgrade_edit_check_runs_no_project_programs.py
tests/test_upgrade_lockfile_path_containment.py
tests/test_upgrade_refuses_hostile_project_data.py
tests/test_verify_counts.py
tests/test_verify_integrity.py
tests/test_verify_ref.py
tests/test_web_hosting_security.py
tests/unit/test_environment_canary.py
tests/unit/test_install_components.py
tests/unit/test_merge_module.py
tests/unit/test_upgrade_components.py
tests/unit/test_upgrade_layout_and_modules.py
```

## Implementation record -- Claude Sonnet 5.5 (Implementer) -- 2026-12-12

Commits on `claude-e4f56026-direct-use-guards` (base `b3e126e27`): the order change above, two ordinary-test commits (32 files) and one protected-test commit (125 files, 743 whole-file or folder lines at the base). Measured with scratch scripts on Python 3.12.9 on the Mac; no test was run. The base-to-final `git diff` of every changed file differs only inside the module docstring's `Guards:` and `Whole-file guard reasons:` text, and an AST comparison of each file without its docstring is identical.

- **Counts, before to after.** Whole-file or folder guard lines 867 to 314: Python 600 to 179, Markdown 151 to 58, data 98 to 68, folder 18 to 9. Function guards 1,035 to 1,458 (dotted names 954 to 1,292, `path::name` 81 to 166). 313 of the 314 remaining lines carry exactly one label (document 123, program 85, copy 81, computed-load 15, folder 9) in the form `<path> — <label>`; the 314th is the unedited `tests/unit/test_test_graph_select.py`. No `Whole-file guard reasons:` free text remains outside it. Guards added on a file the test did not already guard: 0.
- **Direct-call list.** After the pass, no function a test imports or names from a previously guarded file lacks a guard on it or its file (AST list, facade names mapped to the engine function).
- **Labels that stand in for a function guard.** `path::name` cannot name a constant or a file outside the code roots (the coverage report shows `unresolved-guard`). Where a test uses such names, the file keeps a `computed-load` guard: the 15 `computed-load` lines are those files plus `templates/modules/team-gated/_intent/__init__.py`. The coverage report's unresolved-guard rows are the same set as at the base, less one.
- **Selection (521-edit recipe, starting no tests; 274 covered files, 435 edits).** Edit A: median 2 to 1, mean 3.86 to 2.29, three or fewer 160 to 197, above ten 18 to 5. Edit B: median 3 to 2, mean 5.09 to 3.01, three or fewer 84 to 102, above ten 13 to 4. 273 edits select fewer tests, 0 select more, 162 select the same number. No edit to a function a test imports or names selects fewer tests than before (0 of 273 drops). The largest after: edit A `install/_scaffold/lockfile.py` 17 (was 21), `install/_scaffold/upgrade.py` 16 (23), `templates/skills/_lib/session.py` 13 (23), `install/_scaffold/config.py` 12 (18); edit B `install/_scaffold/cli.py` 40 (41), `install/_scaffold/install.py` 16 (29), `templates/skills/_lib/session.py` 15 (24).
- **High-risk surfaces.** No file on the protected-surfaces list is left with no guard; 141 of 148 such files have fewer guarding tests than before. Nothing was held out of the protected commit.
- **Newly unlinked tests.** 0: every test keeps at least one guard. This worktree has no saved graph results, so `status` shows every test stale both before and after (112); it does not distinguish the pass's effect.
- **Tests the pass's own changes select.** `test_graph.py select b3e126e27 HEAD` names 103 test files (each edited docstring reselects its own test). That is over ten, so no test was run; the Maintainer's approval of the count is needed first.
- **Not done in this run.** Step 2 (rule wording, Sweep C, `tests/README.md`, lock rows) waits for promise-graph, as the order change says; step 5 (`CHANGELOG.md`, `coverage B F` handoff) waits with it, because the changelog is edited at the commit that finishes the work (`coverage b3e126e27 HEAD` was run once: its new `unresolved-guard` rows were the `path::name` constants above, now fixed). `tests/unit/test_test_graph_select.py` is unedited. The 8 Python and 45 non-Python tests outside `tests/` (`examples/`, `reference-model/`) and `docs/testing.md` are listed in step 1 but not changed: the other-language headers use a different guard comment form and the reasons there are not the module-docstring text this pass edits.

Remaining: `tests/unit/test_test_graph_select.py` guards `dev/tools/_test_graph/core/facts.py` whole with free text. Home: the promise-graph plan's step that edits the file, then this plan's step 3 rules.
Remaining: the guards in `reference-model/*/tests/`, `examples/` and `docs/testing.md` still use free-text reasons. Home: the Maintainer, whether this plan's rules reach them.
Remaining: tests left with no guard on anything they call: none.
Remaining: `tests/test_test_graph_store.py` guards the functions `green` in `dev/tools/_test_graph/core/status.py` and `observe` in `dev/tools/_test_graph/languages/python/environment.py`, which have no `Promises:` block. Home: the promise-graph plan's coverage work.
Remaining: `tests/quality_gate_unused_def_whitelist.py` was guarded by 2 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/python/reader.py` was guarded by 3 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/core/runner.py` was guarded by 2 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_intent/__init__.py` was guarded by 3 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_intent/cli.py` was guarded by 3 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_intent/conflict.py` was guarded by 3 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_intent/hooks.py` was guarded by 3 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_intent/identity.py` was guarded by 3 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_intent/record_io.py` was guarded by 3 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_intent/shared.py` was guarded by 3 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `CITATION.cff` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_meter/report.py` was guarded by 2 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_meter/scan.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_meter/pricing.py` was guarded by 2 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_meter/linereader.py` was guarded by 2 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `tests/audit_report.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/core/coupling.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/c/reader.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/cpp/reader.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/javascript/reader.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/r/reader.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/rust/reader.py` was guarded by 2 test files before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/java/reader.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/fortran/reader.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `dev/tools/_test_graph/languages/julia/reader.py` was guarded by 1 test file before and by none now; it is reached through promises. Home: the Maintainer, to accept it or name the test that uses it directly.
Remaining: `install._scaffold.cli.main` is guarded by 56 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.install.install_core` is guarded by 33 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.install._install_one` is guarded by 33 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.install.install_modules` is guarded by 26 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.config._MODULE_MAPPINGS` is guarded by 26 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.lockfile.read_lockfile` is guarded by 24 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.lockfile._emit_lock_yaml` is guarded by 24 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.upgrade.cmd_upgrade` is guarded by 22 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.install.install_manifest` is guarded by 20 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.install.write_install_lockfile` is guarded by 20 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.config._CORE_MAPPINGS` is guarded by 16 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.config.expand_preset` is guarded by 15 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.config._SKILLS_MAPPINGS` is guarded by 14 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.config.load_config` is guarded by 14 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install.verify_integrity.verify` is guarded by 13 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.security._assert_safe_write` is guarded by 13 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.
Remaining: `install._scaffold.install.install_onboarding` is guarded by 12 test files. Home: the Maintainer; these are the installer entry points the installer tests call directly.

## Plan review -- Claude Sonnet 5.5 (Internal Reviewer) -- 2026-12-12

I read the plan at `14c5227ef`, its accepted proposal and review, the testing rule, the protected-surfaces rule, `tests/README.md`, Sweep C, and the promise-graph plan's items 1 to 9. A docstring parse of `tests/*.py` found 165 files with a `Guards:` list and 855 file-shaped guard lines; 56 of those files guard only files, no function. A search of `dev/`, `install/` and `templates/` found no code that reads `Whole-file guard reasons`, so the plan's claim holds. I ran no selector, test or comparison.

**Findings**

1. **A test left with no guards becomes permanently stale.** Promise-graph item 5 gives a test whose list names nothing the entry `unlinked:<path>` = `unresolved`, so its saved pass never matches and `status` reports it stale. Step 3(c) can empty a list, and step 4 expects such tests ("left with no guard on anything they call"). The plan does not say what the pass does with them, so it could turn many tests red in `status`. Satisfier: add to step 3 either "a test whose list would end empty keeps its single most direct file guard, labelled" or "it is listed in step 4 and `status` is run to show the count of newly unlinked tests". Pick one in the plan.
2. **The label form is unspecified.** Step 3 says "replace its reason line with the label", but not the heading or line shape. "No `Whole-file guard reasons:` free text remains" can be read as dropping the heading. Satisfier: state the exact form, for example the heading kept and each line `<path> — <label>`, in step 2's rule text and step 3, and have step 1's script also check each line against that form for the Labels check.
3. **The direct-call check has no method.** "No edit to a function a test calls directly selects fewer tests than before" and the proposal's signal "a direct call is left unguarded" need a definition of "calls directly". Step 3(a) otherwise rests on one implementer's judgment across 165 files. Satisfier: in step 1 name the method (for example, an AST list of the repo functions each test imports or names, compared with its new guard set) and run it after each batch.
4. **Two Security Reviews are not told apart.** The header requires an Internal Security Review at the plan stage; "Shown working" adds one on the protected-batch commit. The protected-surfaces rule asks for the latter, but the plan does not say so, and the batch size is unknown until step 1. Satisfier: one sentence saying the plan-stage review reads this plan and the later one reads the batch commit, and that step 1 records the batch's file and guard counts first.
5. **Ordering with the other plan is a convention only.** The plan says to start after promise-graph step 9, but no step checks it. If step 3 ran first, a removed whole-file guard would still lose its import reach. Satisfier: add to step 1 "confirm promise-graph step 9 is committed (`git log`)", and stop if it is not.

**Not findings.** The scope check's reading of "reads as data" is consistent with the proposal. Rule copies are covered by step 2's lock refresh and integrity check.

## Security Review -- Claude Opus 5.5 (Security Reviewer, plan stage) -- 2026-12-12

```
Reviewed at: 14c5227ef (plan body unchanged at b7b9c159a)
```

**Tier**: standard, with one Security Review (proposal Decision). This is the plan-stage review the header names; Internal finding 4 covers whether a second one reads the batch commit.
**Findings**: raised

Conclusion first: as written, step 3 would strip engine guards from security-family tests, and nothing stops a high-risk file from losing every guard. All four findings close in the plan text.

**Threat.** No outside attacker. After the promise-graph plan, a code edit reruns only tests whose guards name the changed function or file (its step 7), and the release check "gives the verdict from the graph's saved results; a saved result from an earlier run counts" (`dev/modules/test-graph.md` line 450). A guard removed from a protected test lets its old pass survive an edit to that file through release; only the 10% spot check could catch it.

**What I did.** Read the plan, the proposal with review and Response, `protected-surfaces.md`, the promise-graph plan, `install/scaffold.py`, `tests/security_manifest.py`, and the guards and imports of the tests that guard `install/_scaffold/security.py`. Scratch greps only; nothing run or kept.

**Findings**

1. **Calls through the scaffold facade lose their engine guards.** `install/scaffold.py` replaces itself with the engine package (line 151), so `main` and `read_lockfile` are defined in `install/_scaffold/cli.py` and `lockfile.py`. `tests/test_skills_security.py` (`SECURITY_FAMILY`) imports them that way (line 67) but guards `install/_scaffold/install.py` and `security.py`. Step 3 forbids the new files, and (c) removes the old ones, so edits to the installer's writes and containment no longer rerun it. 66 test files import through the facade. Satisfier, in step 3: "A name imported through `install/scaffold.py` counts as a call into the engine file that defines it. On a protected test, keep each existing `install/_scaffold/` file guard as `computed-load`: the facade loads the engine by a computed path (`_load_engine`, line 120)." If the Maintainer prefers guards on the defining functions, that widens the proposal's fence and is their call.
2. **Step 3's order narrows a source scan.** `tests/test_security_leaf.py` (`SECURITY_FAMILY`) parses every `install/_scaffold/*.py` with `ast` (lines 204–206) to prove each write routes through containment (`SECURITY_MUTATIONS.md` line 32), and also calls functions in `security.py` and `install.py`. (a) runs first, so those become function guards, and the Scope check's `document` reading names only Markdown, YAML, JSON and text. A new unguarded writer in `install.py` would rerun nothing. Satisfier: check (b) before (a) for whole-file reads — "A test that reads a file's text or parses its source keeps the file guard as `document`, or the folder as `folder` when it reads every file there" — and add "Python source read as text or parsed with `ast`" to the Scope check.
3. **A high-risk file left unguarded is only listed.** Step 4 records "source files ... none guards after" as `Remaining:`. On a protected surface that is fail-open. Satisfier, in the protected batch: "A removal that would leave a file on the protected-surfaces list with no guard stays out of the commit; the commit message names the file and its last guarders." Step 1 computes that list first.
4. **The protected set is narrower than the rule.** Line 20 drops "a shipped file names as a guard" (`protected-surfaces.md` line 38), and step 1 does not say how "tests of high-risk surfaces" is decided; the 2026-12-11 audit's Security Review found 29 files missed through dotted and `file::name` guards. Satisfier: restore the clause, and in step 1: "A test is protected if any base-commit guard, by path, folder, dotted name or `file::name`, names a high-risk surface, or a document the rule names lists it. Commit the list in the plan before step 3."

**Not a finding.** The pass edits docstrings only; selector code, `native` marks and `SECURITY_FAMILY` stay, and the AST-identity check catches a body change.

**Not checked:** guard counts, protected tests beyond those guarding `security.py`, and the 521-edit comparison.

## Response -- Claude Sonnet 5.5 (author) -- 2026-12-12

Internal review:

1. Empty lists: accepted. The pass leaves them empty and lists each with the count from `status`, for the Maintainer to delete; protected tests keep their most direct guard (step 4).
2. Label form: accepted. Heading kept, lines `<path> — <label>` (step 2); the label check in step 1 tests it.
3. Direct-call method: accepted. The AST list in step 1 runs after each batch.
4. Two reviews: accepted. The Shown working line now tells them apart.
5. Order: accepted. Step 1 starts by checking the promise graph plan's step 9.

Security Review:

1. Facade calls: accepted in the form the proposal already gives. A name imported through `scaffold` is a direct call into the function the engine defines, so the guard moves to that function and widens nothing; the other engine files that function reaches follow by promise, as the proposal intends. Step 1 checks that `select` resolves such a guard. Whether the other engine files stay guarded is item 3: a removal that would leave one with no guard stays out of the commit. I did not adopt `computed-load` for them, because the proposal limits that case to loads the reader cannot resolve.
2. Source scans: accepted. Step 3 reads (b) before (a) for a test that reads or parses a file; the Scope check names Python source.
3. Unguarded high-risk file: accepted (step 3, protected batch).
4. Protected set: accepted. The clause is restored and the step 1 rule is as the reviewer wrote it.

## Security Review -- Claude Opus 5.5 (Security Reviewer, protected batch) -- 2026-12-12

```
Reviewed at: 835f49eb2 (plan text at ce502f757)
```

**Findings**: raised

Conclusion first: the batch follows step 3 as written and keeps every high-risk file guarded, but several refusal tests now rerun on almost no edit to the code that refuses. Finding 1 needs the Maintainer; 2 to 4 close inside the plan.

**What I did.** Scratch `ast` scripts over `835f49eb2^` and `835f49eb2`, kept outside the repository; no test run. Bodies: all 125 files are identical without their docstrings. High-risk files (my pattern from `protected-surfaces.md`): 149, 147 guarded before, none left unguarded, 140 with fewer guarding tests.

**Findings**

1. **Refusal tests that run the installer as a program lose their engine reach.** `test_upgrade_refuses_hostile_project_data.py` and `test_upgrade_lockfile_path_containment.py` guarded `upgrade.py`, `lockfile.py` and `security.py` whole; now one engine function, an exception class and `install/scaffold.py — program`. `tests/security/test_git_read_routes.py` drops both `git_read.py` and both `tool_startup.py` (the 2026-12-11 audit's named case), `install.py` and `upgrade.py`. Tests that rerun when `_assert_safe_write` changes: 24 to 15; `_atomic_write`: 11 to 2. 30 removed lines carried "(protected: ... stays whole)". The release check counts old passes, so a containment regression can ship on them. The per-file floor does not cover a refusal class. Satisfier, the Maintainer's call because the Response declined it: keep the engine files such a test guarded before as `computed-load` (the launcher loads the engine by a computed path, `install/scaffold.py` line 120), or accept the cut in writing.
2. **The loader test lost whole-package reach.** `test_scaffold_loader_checks.py` dropped 12 engine guards. `test_importing_trust_anchors_writes_nothing` checks that loading the whole engine writes nothing; a module-level write is a file-level change that only file guards select. Satisfier: `install/_scaffold/ — computed-load` there.
3. **A security-family test reaches no installer code.** `test_skills_security.py` imports `main` and `read_lockfile` through the facade (line 62), but guarded `install.py` and `security.py`, not `cli.py` or `lockfile.py`. The no-new-file rule blocked the mapping, so the direct-call check passed vacuously. Satisfier: add `install._scaffold.cli.main` and `install._scaffold.lockfile.read_lockfile`.
4. **Stale reasons describe removed guards.** 10 protected files keep 44 old `path -- reason` lines below the new labels; `tests/release/test_upgrade.py` still says it guards `security.py` for refusals. Satisfier: delete them.

**Not checked:** the selection comparison, the throwaway `select` checks, and the 32 ordinary-test files.

## Code review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-12

**Finding 1: the closeout says no high-risk file lost every guard, and ten did.** `protected-surfaces.md` names the Meter (`templates/skills/_lib/_meter/`) and the session reader (`templates/skills/_lib/_session/`). At `b3e126e27`, `tests/test_meter_split.py` guarded `_meter/__init__.py`, `config.py`, `ledger.py`, `linereader.py`, `pricing.py`, `readers.py`, `report.py`, `stages.py`, and `tests/security/test_git_interpreter_binding_portable.py` guarded `_session/__init__.py` and `end.py`. At HEAD no test names those ten files (`git grep` on both commits, plus an `ast` count over every `Guards:` list). Step 3 says such a removal "stays out of the commit" and goes to the Maintainer. Close it by restoring one guard on each of the ten files, or by listing them as a `Remaining:` line for the Maintainer's Decision and correcting the "no high-risk file" sentence.

**Finding 2: old free-text reasons remain.** The record says no free text remains outside `test_test_graph_select.py`. An `ast` scan finds 82 lines in 19 files, such as `tests/release/test_upgrade.py` lines 27 to 38, that still read `<path> -- <reason>` below the label section. Most describe guards that are gone. The Labels check in "Shown working" fails as written. Close it by deleting those lines, file by file, by exact replacement.

**Finding 3: 174 promise declarations lost every explicit guard, and the record does not say so.** `test_graph.py coverage b3e126e27 HEAD` prints 174 new `uncovered` rows in 58 files, for example `dev/release/security_check.py`, `dev/release/check_release_publication.py`, `dev/tools/_intent/conflict.py::precommit_check_impl` and `dev/tools/_meter/report.py::build_report`. The record cites one earlier coverage run and mentions only the `unresolved-guard` rows. Step 4's `Remaining:` lines list 29 files, not these. Close it with a count and a `Remaining:` line naming the 58 files and the Maintainer's call.

**What holds.** I ran no test. For all 157 changed test files, the `ast` dump without the docstring is identical, and the docstring differences are only guard and reason lines. No new guard sits in a file the test did not already guard (0 violations in a path-mapping script; it does not model `folder` guards beyond a path prefix). Counts match: 314 whole-file lines, 313 with one label (123 document, 85 program, 81 copy, 15 computed-load, 9 folder), and `tests/unit/test_test_graph_select.py` is unedited. The 85 `program` targets are entry files. The 11 dotted constant guards resolve to real names (my first script missed annotated assignments).

**Not checked:** the 521-edit selection numbers, the other 18 `document` labels where the test text never names the file, and whether `computed-load` guards were used where `copy` fits. A direct read settles each. The rule files, README, Sweep C and `CHANGELOG.md` are untouched by the Maintainer's order change.

## Response -- Claude Sonnet 5.5 (Implementer) -- 2026-12-12

Answers to the Security Review of `835f49eb2` and the code review, in commit `877508eb4` (docstring text only; the AST of every file without its docstring is unchanged; no test was run).

Security Review:

1. Accepted, with the Maintainer's "Yes, guard the refusing functions." The refusal tests (engine copy fallback, skills fanout, skills install, skills security, hostile project data, lockfile path containment, hardening, skills upgrade and self-heal, the six upgrade refusal files, the Git read routes, the session kernel, replacement tools) now also guard the functions that do the refusing (`security.py` containment and safe-write functions, `upgrade.py` refusal and containment functions, `lockfile.py` `read_lockfile` and `_refuse_secret_tokens`, `install.py` link and skill-path checks, `skill_copies.py` `_safe_rel` and `_read_lock_binding`, `git_read.py` `_assert_off_target`, `select_git`, `run_git`, `read_version`). No whole-file engine guard was restored. `_atomic_write` does not exist in the engine; the names are the ones the files define. I chose the functions by name pattern within files the test already guarded; the Maintainer or reviewer may add a function I missed.
2. Accepted: `tests/test_scaffold_loader_checks.py` guards `install/_scaffold/` as `folder`.
3. Accepted: `tests/test_skills_security.py` guards `install._scaffold.cli.main` and `install._scaffold.lockfile.read_lockfile` (the mandated exception to the no-new-file rule, as is the folder above).
4. Accepted: the leftover free-text reason lines are deleted (82 lines in 18 files; the unedited select test keeps its one).

Code review:

1. The sentence "no high-risk file is left without a guard" was true for my pattern, which did not name the Meter, and for the `_session` files only through folder guards. Corrected: the eight `templates/skills/_lib/_meter/` files had no guard; each is restored as `computed-load` in `tests/test_meter_split.py`, which loads the package through the launcher. No test compares the shipped `_meter/` with its `dev/tools/_meter/` twin, so there is no twin `copy` guard; listed below. `_session/__init__.py` and `end.py` are covered by the `folder` guards in `tests/test_session_kernel.py`, the twin check that compares every file name and byte of both packages. With the Meter included, 0 high-risk files are unguarded and 136 of 157 have fewer guarding tests than before.
2. Done, as Security 4. The Labels check now passes: 322 of 323 whole-file lines carry one label (document 123, program 85, copy 81, computed-load 23, folder 10).
3. Counted. `coverage b3e126e27 HEAD` now prints 164 new `uncovered` rows in 58 files (174 before this commit). I sorted them by whether any test text names the symbol or file: 120 are named by some test (candidates for a subject guard; I did not verify each is that test's subject, and I added none beyond the next paragraph because a name match is noisy), 44 are named by no test (untested, listed below, the Meter first). The entry-file rule below covers part of the 120.

Maintainer's entry-file rule: a test that runs an entry file also guards the package functions that implement what it checks. Nine program-only tests gained subject guards: `test_meter`, `test_meter_config`, `test_meter_report`, `test_meter_stages` (functions under `dev/tools/_meter/`), `test_intents`, `test_session_launcher`, `test_session_launcher_security` (under the `_intent/` engines), `test_git_read_routes` (`install_core`, `cmd_upgrade`) and `test_scaffold_substrate` (`cli.main`, `_guard.install`). `test_meter_ledger` and `test_meter_split` already had subject guards. Four were held back because the implementing functions sit in files the test did not guard before; the next Response gives them subject guards. The five tests naming `dev/tools/meter.py` are `test_meter`, `_config`, `_ledger`, `_report`, `_stages`; the first, second, fourth and fifth gained guards.

Remaining: the eight `templates/skills/_lib/_meter/` files have no twin-identity test; their only guard is the `computed-load` line in `tests/test_meter_split.py`. Home: the Maintainer, whether a byte-identity check should exist.
Remaining: untested, no test names `read_account_json` in `dev/tools/_meter/config.py`. Home: the Maintainer; high risk (the Meter).
Remaining: untested, no test names `ApprovedLineStream, enumerate_antigravity` in `dev/tools/_meter/linereader.py`. Home: the Maintainer; high risk (the Meter).
Remaining: untested, no test names `_staged_content_refusal, lock_row_warnings` in `dev/tools/_intent/conflict.py`. Home: the Maintainer.
Remaining: untested, no test names `append_record` in `dev/tools/_intent/record_io.py`. Home: the Maintainer.
Remaining: untested, no test names `shared_intents_path` in `dev/tools/_intent/shared.py`. Home: the Maintainer.
Remaining: untested, no test names `in_support_folder` in `dev/tools/_test_graph/core/plugins.py`. Home: the Maintainer.
Remaining: untested, no test names `ExactTree, NativeMarkError, execution_environment, skip_gap` in `dev/tools/_test_graph/core/release.py`. Home: the Maintainer.
Remaining: untested, no test names `build_trees, git_snapshot, list_revision_strict, resolve_member, test_import_entities` in `dev/tools/_test_graph/core/select.py`. Home: the Maintainer.
Remaining: untested, no test names `_convert_format, _run_release, _writer_lock, read_json, release_project_python_stamp, test_paths` in `dev/tools/_test_graph/core/store.py`. Home: the Maintainer.
Remaining: untested, no test names `FactCache, attach_fact_cache, guard_declaration, test_hash` in `dev/tools/_test_graph/languages/__init__.py`. Home: the Maintainer.
Remaining: untested, no test names `project_facts, run_unit, scratch_env` in `dev/tools/_test_graph/languages/interpreted.py`. Home: the Maintainer.
Remaining: untested, no test names `case_outcomes, check_after, plain_file, recorded_program` in `dev/tools/_test_graph/languages/native.py`. Home: the Maintainer.
Remaining: untested, no test names `measure_roots` in `dev/tools/_test_graph/languages/python/environment.py`. Home: the Maintainer.
Remaining: untested, no test names `observe_project_python` in `dev/tools/_test_graph/languages/python/runner.py`. Home: the Maintainer.
Remaining: untested, no test names `library_folder, package_checksum` in `dev/tools/_test_graph/languages/r/runner.py`. Home: the Maintainer.

## Response -- Claude Sonnet 5.5 (Implementer), subject guards and the uncovered promises -- 2026-12-12

The Maintainer's reading: the no-new-file rule limits whole-file guards, not subject guards; a test guards the functions it checks wherever they live. Docstring text only; the AST of every file without its docstring is unchanged; no test was run.

Subject guards added (12 test files):

- `test_session_split`: `session.py` `_load_package`; `_session/shared.py` `_today`, `tool_folder`, `_tool_rel`; `_session/end.py` `_do_reflection`; `lockfile._facade_engine_dir`.
- `test_skills_security`: `session.py` `main`; `_session/start.py` `cmd_session_start`; `_session/end.py` `cmd_session_end`, `_do_reflection`.
- `test_status_vocabulary_advisory`: `_session/git_state.py` `_status_problem`, `_status_advisory`, `_in_flight_status_advisory`; `start.cmd_session_start`; `board.py` `main`, `_render`.
- `unit/test_environment_canary`: `install._scaffold.cli.main`.
- `test_git_read_routes` (the earlier block that left out `_intent`): `_intent/hooks.py` `cmd_install_hook`, `_intent/cli.py` `main`, `install._scaffold.cli.main`.
- Found by reading the tests for the named rows, each calls the function directly or through the entry it checks: `test_meter` (`ledger._session_block`), `test_test_graph_project_trust` (`build.interface` and its `project_inputs`, `project_settings`, `validate_settings`), `test_native_runners` (`native.failed`, `fold`, `read`, `child_env`; `matlab/runner.facts`; `r/runner.check_loaded`), `test_compiled_runners` (`native.source_hashes`), `test_interpreted_rows` (`native.acquisition`, `interpreted.identity`, `interpreted.run`), `test_replacement_tools` (`tests/audit_report.py` `main`).
- A gap the Maintainer's point about lost guards predicted: `test_native_runners` loads eight language readers by a computed name and `test_test_graph_coupling` runs ten language readers over fixture projects, yet neither guarded one. Each now guards the reader files as `computed-load` (8 and 10 lines). These two tests exercise the readers end to end; I did not read every reader hook (`snapshot_sources`, `complete_snapshot`) in the coupling fixtures, so those six rows are closed by the file guard and not individually verified.

The 164 new `uncovered` rows, sorted after reading the tests (text matches that only mention a name were not counted as tests):

- 42 tested and now guarded (36 of the 120 named rows, 6 of the 44 unnamed hooks closed by the reader file guards).
- 42 are a file's own row where tests do guard that file's functions. The file row itself has no direct guard, by the direct-use rule, so it stays `uncovered`. These are not counted as untested (the `_intent`, `_meter`, `_test_graph` and `dev/release` files above all have guarding tests).
- 8 are tested only through the byte-identical shipped copy: seven `dev/tools/content_scan.py` functions (the tests load `templates/modules/team-gated/content_scan.py`) and `_intent/record_io.py` `prune_released_pairs` (guarded on its `templates/modules/team-gated/_intent/` twin).
- 72 untested: 30 named only in a comment, a mock, a setup call or a different object, 4 file rows no test guards (`_intent/shared.py`, `core/coupling.py`, `core/runner.py`, `tests/quality_gate_unused_def_whitelist.py`), and 38 named by no test. Two named rows are tested only by `unit/test_test_graph_select.py`, which I was told not to edit: `select.is_test_file` and `languages.interpreter_version` (the second is monkeypatched there, so it counts here).

42 + 42 + 8 + 72 = 164.

Untested and high risk:

- Meter (a protected surface): `_meter/config.py` `read_account_json`; `_meter/linereader.py` `ApprovedLineStream`, `enumerate_antigravity`; `_meter/scan.py` `_main` (`test_meter_split` only monkeypatches it).
- Work-intent engine: `_intent/conflict.py` `_staged_content_refusal`, `lock_row_warnings`; `_intent/record_io.py` `append_record`; `_intent/shared.py` `shared_intents_path` and its file row.
- The graph's own trust code, not on the protected list: `core/release.py` `ExactTree`, `ExactTree.verify`, `Candidate`, `Candidate.origin`, `Candidate.verify`, `NativeMarkError`, `skip_gap`, `execution_environment`, `open_candidate`; `languages/native.py` `committed_file`, `head_tracked`, `check_after`, `recorded_program`, `begin`; `core/select.py` `git_snapshot`, `list_revision_strict`, `resolve_member`; `core/store.py` `_writer_lock`, `_run_release`; `python/runner.py` `observe_project_python`, `launch_pytest`; `r/runner.py` `package_checksum`, `library_folder`, `validate_settings`.

Not checked: the 42 file rows were counted by whether any test guards a function in the file, not by reading each file's top promise against the tests; and the 30 named-only rows I judged from the lines that name them, not from running anything.

## Steps 2 and 5 record -- Claude Sonnet 5.5 (Implementer) -- 2026-12-12

The pass was rebuilt on `0.11.1-dev` (tip `9d5948dae`) by cherry-picking the earlier commits in order. One conflict, in `tests/test_test_graph_coupling.py`: the landed promise-graph work had written free-text reasons for its whole-file guards there. I kept the landed test code and replaced those lines with the ten reader guards labelled `computed-load` and the function guards. The AST of all 157 changed test files, less their docstrings, equals `0.11.1-dev`'s.

Step 2: the rule wording is in `dev/rules/testing.md`, `templates/core/dev/rules/testing.md`, `tests/README.md` (retitled "Label whole-file guards") and `dev/release/RELEASE_PROCESS.md` Sweep C item 2: the direct-use definition, function guards first, the four file labels and `folder`, and the "carries its own promise block" sentence removed. The lock row of `dev/rules/testing.md` is refreshed and `python install/verify_integrity.py --target .` says OK. The stale base copy `dev/.cairn/base/dev/rules/testing.md` is not the installed text (it differs from both the shipped and the live rule) and has no recorded hash, so I left it. `tests/unit/test_test_graph_select.py` now labels its one whole-file guard (`core/facts.py`) `computed-load`. Step 5: the `CHANGELOG.md` entry is added.

Checked: `claim_check` on the five changed prose files gives no flag from the new text (the two hard flags in `CHANGELOG.md` are older lines citing a retired next-session note). Not checked: any test; `coverage B F`, which the coordinator runs on landing.

## Implementation closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-12

Conclusion first: the work is landed on `0.11.1-dev` (through `8d23286de`) and no test file was run. Every remaining whole-file or folder guard in `tests/` carries one of the five labels; function guards replace file guards where a test uses the functions directly; the rule words, `tests/README.md`, Sweep C item 2, the lock row and the `CHANGELOG.md` entry are in. The Maintainer's word on running the 103 test files that the pass's own changes select is still pending, so they are recorded as not run. The reason is that no test code changed: the AST of each of the 157 changed test files, less its docstring, equals `0.11.1-dev`'s, and the pass edited only `Guards:` and label text. A test run would show whether a guard list now selects fewer tests, not whether any test result changed.

**Answers to the reviews.** Each finding of the plan review, the plan-stage and protected-batch Security Reviews and the code review is answered in the three Responses above. Dispositions: the refusing-function guards (Security 1), the loader folder guard (Security 2), the `test_skills_security` guards (Security 3), the free-text removal (Security 4) and the guard restore and counts (code review 1 to 3) are `guard`; the plan's wording corrections are `accept`. None is `wontfix`; the items below are `defer`, with the Maintainer as home.

**One late correction.** Rebuilding on the landed promise-graph work dropped the whole-file guard on `core/coupling.py` from `tests/test_test_graph_coupling.py`, the file that test exists to check. It now guards `coupling.report` and `coupling.scan`. Code is unchanged.

**Closeout lists (step 4), measured on the landed tree.**

- Tests left with no guard: none; no test list ended empty.
- Tests whose direct subject has no `Promises:` block: not measured.
- Functions guarded by more than ten test files: 19, led by `install._scaffold.cli.main` (60 files), `install._scaffold.install.install_core` (34) and `install._scaffold.install._install_one` (33).
- Source files some test guarded before the pass and none guards after: 5 (`tests/quality_gate_unused_def_whitelist.py`, `dev/tools/_test_graph/core/runner.py`, `dev/tools/_intent/shared.py`, `CITATION.cff`, `dev/tools/_test_graph/core/coupling.py`; the last still has its two functions guarded).
- Guards outside `tests/` (8 Python files in `examples/` and `reference-model/python/tests/`, 45 non-Python reference-model tests, `docs/testing.md`): not changed.

Remaining: the 103 test files the pass's changes select are not run, awaiting the Maintainer's word on the count. Home: the Maintainer.
Remaining: five source files above have no guarding test. Home: the Maintainer, to guard or accept.
Remaining: 72 of the 164 new `uncovered` rows are untested (the Meter's `read_account_json`, `ApprovedLineStream`, `enumerate_antigravity` and `scan._main` first; the list is in the last Response). Home: the Maintainer.
Remaining: no test compares the shipped `_meter/` with its `dev/tools/_meter/` twin. Home: the Maintainer.
Remaining: guards outside `tests/` (listed above) and the stale base copy `dev/.cairn/base/dev/rules/testing.md`. Home: the Maintainer.
Remaining: `coverage <base> <head>` handoff is for the coordinator at landing. Home: the coordinator.

**Not run:** any test; `tests/check_cairn.py`; `test_graph.py status`. Run: `claim_check` on the five changed prose files (no flag from the new text) and `install/verify_integrity.py --target .` (OK, 160 files), at `8d23286de`'s predecessor.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | claude-opus-5-5 | high | 8 | 500322.6 | none | unknown | none |
| archive | claude-sonnet-5-5 | medium | 9 | 269719.9 | none | unknown | none |
| closeout | claude-sonnet-5-5 | medium | 1 | 27602.3 | none | unknown | none |
| 2 | claude-sonnet-5-5 | medium | 12 | 898278 | none | unknown | none |
| 3 | claude-sonnet-5-5 | medium | 156 | 6278326.4 | none | unknown | none |
| code-review | claude-sonnet-5-5 | medium | 2 | 49373.1 | none | unknown | none |
| security-review-protected-batch | claude-opus-5-5 | high | 41 | 1883039.4 | none | unknown | none |
| 1 | claude-sonnet-5-5 | medium | 61 | 2217401.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-direct-use-guards.md&#58; proposal-review | claude-opus-5-5 | high | 35 | 2211578.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-direct-use-guards.md&#58; response | claude-sonnet-5-5 | medium | 5 | 75092.1 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-direct-use-guards.md&#58; proposal-review | claude-sonnet-5-5 | medium | 16 | 303229.5 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-direct-use-guards.md&#58; review | claude-opus-5-5 | high | 33 | 1334420.2 | none | unknown | none |

Commits: 17 before the archive commit (changed the plan or name it).
