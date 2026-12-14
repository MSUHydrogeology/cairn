# Plan: Audit test selection

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-test-selection-audit.md](../../proposals/archive/2026-12-11-claude-test-selection-audit.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`

## Build summary

Narrow, drop or explain every whole-file guard in the 154 roster test files, and show the effect with the same edits to each covered file before and after.

## What exists

- The selector reads each test's `Guards:` list. A whole-file guard keys on the whole file's code. An owner guard (`file::name`) keys only on that definition's own lines (`owner_hash` in `languages/scan.py`). So an edit to a helper the list does not name reruns nothing, as the review's probe showed.
- `test_graph.py select BASE HEAD` names the selected test files and starts no test. `coverage --current` lists guarded owners, and `lookup <owner>` lists the tests of one owner.
- `dev/rules/testing.md` > "Link the check to what it guards" holds the guard rule, the `Whole-file guard reasons:` section and the promise block a whole-guarded file carries.
- `tests/security_manifest.py` (`SECURITY_FAMILY`), `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` and `dev/rules/protected-surfaces.md` name the protected tests.
- The proposal's baseline at `0feed7ea8`: a median of 4 selected test files per edit, the largest 34. Its edit script is in my session scratch, not the tree.

**Planned symbols.** none. The work edits test docstrings and adds docstring promise blocks to existing owners.

## The work

Declare each step with `python dev/tools/intent.py stage --plan dev/plans/archive/2026-12-11-test-selection-audit.md --step <n>`. Claim each batch's exact files before editing.

1. **Fix S and re-check the protected set.** Record the start commit S's hash under "Protected set" before any guard changes. Rebuild the list there at S by the same rule and record any file that joins or leaves it.
2. **Baseline at S.** Rebuild the 329-file covered set by the proposal's rule: files a roster guard names, plus files `coverage --current` lists as guarded. Make the throwaway edits with Git plumbing only: a temporary `GIT_INDEX_FILE`, `read-tree S`, `hash-object -w`, `update-index --cacheinfo`, `write-tree` and `commit-tree -p S`. This runs no hook and touches no checkout.
   - *Edit A:* `_audit_edit = 0` as the first statement after the docstring of the first public top-level function, so no promise text changes. If there is none, use the first function, then the first method, then the module's end. Markdown gets one added sentence; any other file gets one added newline.
   - *Edit B, Python only:* the same statement in the last top-level function.
   - Run `python -B dev/tools/test_graph.py select S <edit>`, eight at a time, and count the test paths it prints.
   - Record here, for each edit kind, the median, the mean, the count at three or fewer, the 15 largest selections, and the guard counts (owner, whole-file, folder, and whole-file guards without a reason).
3. **Batches**, about ten test files each. Order them by the largest selections first, then the remaining test files with unexplained whole-file guards. One commit per batch. Decide each whole-file guard:
   - *Narrow* to the public entry plus each helper the test's assertions pass through: anything whose edit could change the result. If that set is most of the file, keep the guard whole. For each narrowed guard, walk the in-file references from the listed owners with a scratch `ast` walk; no test runs. The walk follows calls and also `self.`/`cls.` methods, functions passed as values or held in a module table, decorators and base classes. On an unprotected test, record each definition reached as listed, or as unable to change the assertions with a one-line reason; a definition that could change them is added. On a protected test there is no such exclusion: every in-file definition reached is listed, or the guard stays whole. As a check that the list is written correctly, a throwaway commit with edit A's statement (after the docstring) in one listed helper must make `select` name the test. Record the walk and the check in the batch section.
   - *Drop* a guard only with the evidence: a search of the test and its fixtures for the path and for the code that builds it. On a protected test, the evidence must also rule out copying a parent folder (`copytree`, or a `copy={...}` of a folder), a glob, and installing from a source tree.
   - *The named case.* In `tests/security/test_git_read_routes.py`, keep the guard on `templates/skills/_lib/tool_startup.py`. `_cairn_source` (lines 847 to 850) copies the whole `templates` tree, and the install and upgrade routes run the installed helper. Add `dev/tools/tool_startup.py`, which lines 291 to 293 and 1016 copy and run. Both stay whole, each with its reason.
   - *Keep whole* with a reason that names what the test depends on, under `Whole-file guard reasons:`. If the file has no promise block, add one stating what the guarding tests check.
   - For each of the 32 guards `select` reports as "not analyzed", name the route that reruns the test, or keep the guard with that reason.
4. **Fences.**
   - No assertion, fixture or test body changes. Do not edit `tests/conftest.py` or `tests/security_manifest.py`.
   - On a protected test, keep each guard on a file whose code the refusal, containment or integrity assertions pass through. Narrow it only when the listed owners cover every function those assertions reach.
   - A promise block in a protected or shipped file is docstring text only. It states behaviour a guarding test already asserts. Its byte-identical twin and its `dev/.cairn/cairn-lock.yml` row change in the same commit, and `python install/verify_integrity.py --target .` must report OK. Before each such commit, run `intent.py list` on the lock.
   - In a module that prints its docstring (`git grep __doc__`: `install/_scaffold/cli.py`, `install/_scaffold/__init__.py`, the graph's `core/` modules and others), put the block in a function docstring.
   - Any other edit to a protected file stops for the Maintainer.
5. **Refresh.** Run `select S F` at the final commit F to list the stale test files. With the hours from the saved Mac timings, ask the Maintainer for the file count; the Decision reserves that approval. Then run `python -B dev/tools/test_graph.py run --files <list>` on the Mac. Linux and Windows refresh at certification through the [batch rule](../../rules/testing.md#refresh-graph-evidence-in-batches). At handoff run `coverage S F`.
6. **Closing measurement.** Repeat step 2 at F on the files of S's covered set that still exist. Record both medians against S, the 15 largest selections with the guards behind each, the before and after guard counts, and the planted-edit checks that failed and were fixed. If the median of edit A is above three, write "target not met" and why.

**Doctrine surface.** None. The edits are test docstrings and docstring promise blocks. Doc tier: `dev/`.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Protected set

Read at `4317205a3` from committed bytes, with a scratch `ast` parse. A roster test file is in the set if it meets any of these:

- *family*: it is a `SECURITY_FAMILY` member in `tests/security_manifest.py`.
- *named*: `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md`, a `dev/release/` document or a shipped file under `install/` or `templates/` names it, by path or by stem.
- *surface*: its `Guards:` list names a high-risk file in `dev/rules/protected-surfaces.md`, whether as a path, a dotted name or `file::name`. Those files are `install/scaffold.py`, `install/_scaffold/`, `tests/conftest.py`, `tests/security_manifest.py`, `install/fidelity-check.md`, a Python file under `templates/`, `templates/core/gitattributes.txt`, `docs/methodology/`, the interpreter-binding readers (`session.py` and `_session/`, both copies), and the portable sweep and its policy.

The set holds 119 of the 154 roster files, and they carry 573 of the 686 whole-file guards. The first reading found 90 files and 504 guards. The Security Review's rule added the 29 files listed last below, read at `4e9faf9ef`. The proposal's 294 was an underestimate, because Python templates are protected. `native` marks are protected as marks: this audit adds, moves and removes none.

S: `e63dc66ddb8c245550ea84237ef2e7323e8e1dd9`, after Step 12 archived. No guard change had been made for this plan.
The original protected inventory below records the earlier review snapshot.

> - *family+named+surface* (7): `tests/test_portable_security_sweeps.py`, `tests/test_security_capability_install.py`, `tests/test_security_check.py`, `tests/test_security_finding_confidentiality.py`, `tests/test_security_leaf.py`, `tests/test_security_lint.py`, `tests/test_security_net.py`
> - *family+surface* (6): `tests/test_api_access_security.py`, `tests/test_default_security_stance.py`, `tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_skills_security.py`, `tests/test_web_hosting_security.py`
> - *named* (4): `tests/test_meter.py`, `tests/release/test_test_graph_port.py`, `tests/test_upgrade_inventory_digests.py`, `tests/test_upgrade_lists_old_paths.py`
> - *named+surface* (8): `tests/security/test_code_map.py`, `tests/security/test_git_read.py`, `tests/test_engine_copy_fallback_contained.py`, `tests/test_quickstart_sequence.py`, `tests/test_security_marker.py`, `tests/test_upgrade_lockfile_path_containment.py`, `tests/test_upgrade_refuses_hostile_project_data.py`, `tests/test_upgrade_removes_retired_files.py`
> - *surface* (65): `tests/contract/test_board_closeout_warning.py`, `tests/contract/test_release_members_contract.py`, `tests/integration/test_deleted_tracked_markdown.py`, `tests/integration/test_link_check_exclusions.py`, `tests/security/test_git_interpreter_binding_portable.py`, `tests/security/test_git_read_routes.py`, `tests/security/test_prose_tools.py`, `tests/test_board.py`, `tests/test_broad_run_guard.py`, `tests/test_check_cairn_content.py`, `tests/test_claim_check_module.py`, `tests/test_content_scan.py`, `tests/test_doc_drift_tools.py`, `tests/test_documentation_plan_module.py`, `tests/test_drift_surfacing.py`, `tests/test_facade_loader_cleanup.py`, `tests/test_fork_advisory.py`, `tests/test_generated_output_scan.py`, `tests/test_gitattributes_install.py`, `tests/test_hardening.py`, `tests/test_issue_capture_bootstrap.py`, `tests/test_lockfile_provenance.py`, `tests/test_manifest.py`, `tests/test_meter_split.py`, `tests/test_model_selection_stub.py`, `tests/test_native_marks_collection.py`, `tests/test_native_runners.py`, `tests/test_next_session_local_note.py`, `tests/test_presets.py`, `tests/test_profile_grammar.py`, `tests/test_profiles_smoke.py`, `tests/test_python_floor.py`, `tests/test_reference_scripts.py`, `tests/test_repo_root.py`, `tests/test_review_stance_in_shipped_files.py`, `tests/test_rules_folder_offer.py`, `tests/test_scaffold.py`, `tests/test_scaffold_substrate.py`, `tests/test_security_audit_threshold.py`, `tests/test_session_contained.py`, `tests/test_session_encoder.py`, `tests/test_session_environment.py`, `tests/test_session_handoff.py`, `tests/test_session_interpreter.py`, `tests/test_session_kernel.py`, `tests/test_session_launcher.py`, `tests/test_session_launcher_security.py`, `tests/test_session_lock.py`, `tests/test_session_skill_copies.py`, `tests/test_session_split.py`, `tests/test_skills_fanout.py`, `tests/test_skills_install.py`, `tests/test_skills_self_heal.py`, `tests/test_skills_upgrade.py`, `tests/test_status_vocabulary_advisory.py`, `tests/test_upgrade.py`, `tests/test_upgrade_added_slots.py`, `tests/test_upgrade_edit_check_runs_no_project_programs.py`, `tests/test_upgrade_layout_migration.py`, `tests/test_upgrade_module_additions.py`, `tests/test_upgrade_record_move_architecture.py`, `tests/test_upgrade_side_door_parity.py`, `tests/test_verify_counts.py`, `tests/unit/test_environment_canary.py`, `tests/unit/test_merge_module.py`
> - *added at the Security Review* (29; `test_module_roster.py` and `test_verify_ref.py` are *named*, `test_verify_integrity.py` is *named+surface*, and the rest are *surface* through dotted or `file::name` guards): `tests/contract/test_scientific_check_guidance_ships.py`, `tests/contract/test_stewardship_rules_ship.py`, `tests/contract/test_writing_rules_ship.py`, `tests/test_agreement_retired.py`, `tests/test_config_module.py`, `tests/test_core_dev_folders.py`, `tests/test_finalize_retired_living_state.py`, `tests/test_first_session_report.py`, `tests/test_forge_label_tool.py`, `tests/test_install_report_slots.py`, `tests/test_install_time_onboarding.py`, `tests/test_module_board_offers.py`, `tests/test_module_merge.py`, `tests/test_module_merge_lockfile.py`, `tests/test_module_roster.py`, `tests/test_notice_install.py`, `tests/test_onboarding_seed_roster.py`, `tests/test_onboarding_slot_substitution.py`, `tests/test_practice_modules.py`, `tests/test_quality_gate_neutrality.py`, `tests/test_retire_wrapper.py`, `tests/test_review_sweep_ships.py`, `tests/test_scientific_starter.py`, `tests/test_scope_reduction_trap.py`, `tests/test_session_first_session.py`, `tests/test_skills_matrix.py`, `tests/test_skills_onboarding.py`, `tests/test_verify_integrity.py`, `tests/test_verify_ref.py`

For the live audit after Step 11, the retained install and upgrade workflows use their existing stems under `tests/release/`. The tagged inventory comparison runs in `tests/test_inventory_digest_contract.py`, and the guarded old-path read runs in `tests/test_installer_advisory_checks.py`. Follow the Step 11 case dispositions for the focused checks from the split files, including the protected retirement and recovery checks in `tests/test_installer_state_checks.py`.

The current security-gate and portable-sweep workflows are `tests/release/test_security_check.py` and `tests/release/test_portable_security_sweeps.py`. The retained membership and neutrality workflows are `tests/release/test_release_members_contract.py` and `tests/release/test_quality_gate_neutrality.py`. Their focused checks are in `tests/test_release_members_components.py` and `tests/test_quality_gate_components.py`.

### Protected set at S

The reviewed rules mark 129 of 167 test files protected at S. All 26 missing old paths have a same-stem replacement in `tests/release/`.
Ten focused test files also meet at least one protected-set rule. The earlier inventory marked 119 files.
I checked the security family list and named files and verified known file, dotted and qualified guards.
The Step 11 plan inventories record the individual cases split across the release and development sets.

The same-stem path moves are:

```tsv
previous path	path at S
tests/contract/test_release_members_contract.py	tests/release/test_release_members_contract.py
tests/test_finalize_retired_living_state.py	tests/release/test_finalize_retired_living_state.py
tests/test_first_session_report.py	tests/release/test_first_session_report.py
tests/test_forge_label_tool.py	tests/release/test_forge_label_tool.py
tests/test_gitattributes_install.py	tests/release/test_gitattributes_install.py
tests/test_install_time_onboarding.py	tests/release/test_install_time_onboarding.py
tests/test_portable_security_sweeps.py	tests/release/test_portable_security_sweeps.py
tests/test_presets.py	tests/release/test_presets.py
tests/test_profiles_smoke.py	tests/release/test_profiles_smoke.py
tests/test_quality_gate_neutrality.py	tests/release/test_quality_gate_neutrality.py
tests/test_quickstart_sequence.py	tests/release/test_quickstart_sequence.py
tests/test_retire_wrapper.py	tests/release/test_retire_wrapper.py
tests/test_scaffold.py	tests/release/test_scaffold.py
tests/test_scaffold_substrate.py	tests/release/test_scaffold_substrate.py
tests/test_scientific_starter.py	tests/release/test_scientific_starter.py
tests/test_security_check.py	tests/release/test_security_check.py
tests/test_skills_upgrade.py	tests/release/test_skills_upgrade.py
tests/test_upgrade.py	tests/release/test_upgrade.py
tests/test_upgrade_added_slots.py	tests/release/test_upgrade_added_slots.py
tests/test_upgrade_inventory_digests.py	tests/release/test_upgrade_inventory_digests.py
tests/test_upgrade_layout_migration.py	tests/release/test_upgrade_layout_migration.py
tests/test_upgrade_lists_old_paths.py	tests/release/test_upgrade_lists_old_paths.py
tests/test_upgrade_module_additions.py	tests/release/test_upgrade_module_additions.py
tests/test_upgrade_record_move_architecture.py	tests/release/test_upgrade_record_move_architecture.py
tests/test_upgrade_removes_retired_files.py	tests/release/test_upgrade_removes_retired_files.py
tests/test_upgrade_side_door_parity.py	tests/release/test_upgrade_side_door_parity.py
```

The ten added protected paths are:

- `tests/test_installer_advisory_checks.py`
- `tests/test_installer_macos_checks.py`
- `tests/test_installer_state_checks.py`
- `tests/test_inventory_digest_contract.py`
- `tests/test_quality_gate_components.py`
- `tests/test_release_members_components.py`
- `tests/test_scaffold_loader_checks.py`
- `tests/unit/test_install_components.py`
- `tests/unit/test_upgrade_components.py`
- `tests/unit/test_upgrade_layout_and_modules.py`

All 129 protected paths at S, with the rules that include them:

```tsv
test path	rules
tests/contract/test_board_closeout_warning.py	surface
tests/contract/test_scientific_check_guidance_ships.py	surface
tests/contract/test_stewardship_rules_ship.py	surface
tests/contract/test_writing_rules_ship.py	surface
tests/integration/test_deleted_tracked_markdown.py	surface
tests/integration/test_link_check_exclusions.py	surface
tests/release/test_finalize_retired_living_state.py	surface
tests/release/test_first_session_report.py	surface
tests/release/test_forge_label_tool.py	surface
tests/release/test_gitattributes_install.py	surface
tests/release/test_install_time_onboarding.py	surface
tests/release/test_portable_security_sweeps.py	family, named, surface
tests/release/test_presets.py	surface
tests/release/test_profiles_smoke.py	surface
tests/release/test_quality_gate_neutrality.py	surface
tests/release/test_quickstart_sequence.py	named, surface
tests/release/test_release_members_contract.py	surface
tests/release/test_retire_wrapper.py	surface
tests/release/test_scaffold.py	surface
tests/release/test_scaffold_substrate.py	surface
tests/release/test_scientific_starter.py	surface
tests/release/test_security_check.py	family, named, surface
tests/release/test_skills_upgrade.py	surface
tests/release/test_test_graph_port.py	named
tests/release/test_upgrade.py	surface
tests/release/test_upgrade_added_slots.py	surface
tests/release/test_upgrade_inventory_digests.py	surface
tests/release/test_upgrade_layout_migration.py	surface
tests/release/test_upgrade_lists_old_paths.py	surface
tests/release/test_upgrade_module_additions.py	surface
tests/release/test_upgrade_record_move_architecture.py	surface
tests/release/test_upgrade_removes_retired_files.py	named, surface
tests/release/test_upgrade_side_door_parity.py	surface
tests/security/test_code_map.py	named, surface
tests/security/test_git_interpreter_binding_portable.py	surface
tests/security/test_git_read.py	named, surface
tests/security/test_git_read_routes.py	surface
tests/security/test_prose_tools.py	surface
tests/test_agreement_retired.py	surface
tests/test_api_access_security.py	family, surface
tests/test_board.py	named, surface
tests/test_broad_run_guard.py	surface
tests/test_check_cairn_content.py	surface
tests/test_claim_check_module.py	surface
tests/test_config_module.py	surface
tests/test_content_scan.py	surface
tests/test_core_dev_folders.py	surface
tests/test_default_security_stance.py	family, surface
tests/test_doc_drift_tools.py	surface
tests/test_documentation_plan_module.py	surface
tests/test_drift_surfacing.py	surface
tests/test_engine_copy_fallback_contained.py	named, surface
tests/test_facade_loader_cleanup.py	surface
tests/test_fork_advisory.py	surface
tests/test_generated_output_scan.py	surface
tests/test_hardening.py	surface
tests/test_install_report_slots.py	surface
tests/test_installer_advisory_checks.py	Step 11, named, surface
tests/test_installer_macos_checks.py	surface
tests/test_installer_state_checks.py	Step 11, surface
tests/test_inventory_digest_contract.py	Step 11, named, surface
tests/test_issue_capture_bootstrap.py	surface
tests/test_lockfile_provenance.py	surface
tests/test_manifest.py	surface
tests/test_meter.py	named
tests/test_meter_split.py	surface
tests/test_model_selection_stub.py	surface
tests/test_module_board_offers.py	surface
tests/test_module_merge.py	surface
tests/test_module_merge_lockfile.py	surface
tests/test_module_roster.py	named
tests/test_native_marks_collection.py	surface
tests/test_native_runners.py	named, surface
tests/test_next_session_local_note.py	surface
tests/test_notice_install.py	surface
tests/test_onboarding_seed_roster.py	surface
tests/test_onboarding_slot_substitution.py	surface
tests/test_practice_modules.py	surface
tests/test_profile_grammar.py	named, surface
tests/test_python_floor.py	named, surface
tests/test_quality_gate_components.py	Step 11
tests/test_reference_scripts.py	surface
tests/test_release_members_components.py	Step 11
tests/test_repo_root.py	surface
tests/test_review_stance_in_shipped_files.py	surface
tests/test_review_sweep_ships.py	surface
tests/test_rules_folder_offer.py	surface
tests/test_scaffold_loader_checks.py	surface
tests/test_scope_reduction_trap.py	surface
tests/test_security_audit_threshold.py	surface
tests/test_security_capability_install.py	family, named, surface
tests/test_security_finding_confidentiality.py	family, named, surface
tests/test_security_leaf.py	family, named, surface
tests/test_security_lint.py	family, named, surface
tests/test_security_marker.py	named, surface
tests/test_security_net.py	family, named, surface
tests/test_security_stack.py	family, surface
tests/test_security_verification.py	family, surface
tests/test_session_contained.py	surface
tests/test_session_encoder.py	named, surface
tests/test_session_environment.py	surface
tests/test_session_first_session.py	surface
tests/test_session_handoff.py	surface
tests/test_session_interpreter.py	surface
tests/test_session_kernel.py	surface
tests/test_session_launcher.py	surface
tests/test_session_launcher_security.py	surface
tests/test_session_lock.py	surface
tests/test_session_skill_copies.py	surface
tests/test_session_split.py	surface
tests/test_skills_fanout.py	surface
tests/test_skills_install.py	surface
tests/test_skills_matrix.py	surface
tests/test_skills_onboarding.py	surface
tests/test_skills_security.py	family, named, surface
tests/test_skills_self_heal.py	surface
tests/test_status_vocabulary_advisory.py	surface
tests/test_upgrade_edit_check_runs_no_project_programs.py	surface
tests/test_upgrade_lockfile_path_containment.py	named, surface
tests/test_upgrade_refuses_hostile_project_data.py	named, surface
tests/test_verify_counts.py	surface
tests/test_verify_integrity.py	named, surface
tests/test_verify_ref.py	named
tests/test_web_hosting_security.py	family, surface
tests/unit/test_environment_canary.py	named, surface
tests/unit/test_install_components.py	surface
tests/unit/test_merge_module.py	surface
tests/unit/test_upgrade_components.py	surface
tests/unit/test_upgrade_layout_and_modules.py	surface
```

## Baseline measurement at S

The covered set at S contains 333 tracked files. It is the union of roster guard paths and files with a guard in the coverage inventory.
I ran 521 read-only selector comparisons on the Mac with Cairn Python 3.13.13. Each used a throwaway one-file commit.
All 521 commands exited 0 in 873 seconds. They selected paths without launching tests.
Edit B applies to 188 of the 198 covered Python files. Ten lack a top-level function.
The early shell-Python 3.12 trial was discarded. All figures below come from the recorded Cairn environment.

| Edit | Files | Median selected | Mean selected | Three or fewer | Outside analysis |
|---|---:|---:|---:|---:|---:|
| A | 333 | 4 | 4.18 | 130 | 20 |
| B | 188 | 5 | 4.78 | 72 | 2 |

The guard inventory for 167 tests counted 1,061 owner declarations, 772 whole-file declarations and 15 folder declarations.
I checked shared wording in the reasons sections and found 103 whole-file test/path rows without a named or shared reason.
Among 34 declarations outside the selector roots, 33 supply tracked contents to the saved-pass key.
Those inputs can make a pass stale even when a standalone selection reports that it cannot analyze the file.
The `.gitignore` declaration in `tests/test_next_session_local_note.py` is outside the accepted guard syntax.
I found no automatic rerun route for that declaration.

The 15 largest selections for each edit are:

| Rank | Edit A path | Selected | Edit B path | Selected |
|---:|---|---:|---|---:|
| 1 | `templates/skills/_lib/session.py` | 24 | `install/_scaffold/cli.py` | 45 |
| 2 | `install/_scaffold/install.py` | 23 | `install/_scaffold/install.py` | 36 |
| 3 | `install/_scaffold/upgrade.py` | 23 | `templates/skills/_lib/session.py` | 25 |
| 4 | `templates/skills/_lib/git_read.py` | 23 | `templates/skills/_lib/git_read.py` | 23 |
| 5 | `install/_scaffold/lockfile.py` | 22 | `install/_scaffold/upgrade.py` | 14 |
| 6 | `install/_scaffold/config.py` | 18 | `dev/tools/git_read.py` | 13 |
| 7 | `dev/tools/git_read.py` | 13 | `install/_scaffold/security.py` | 11 |
| 8 | `templates/core/AGENTS.md` | 13 | `install/verify_integrity.py` | 11 |
| 9 | `install/_scaffold/security.py` | 12 | `templates/skills/_lib/_session/skill_copies.py` | 11 |
| 10 | `install/verify_integrity.py` | 12 | `dev/tools/session.py` | 10 |
| 11 | `dev/tools/session.py` | 11 | `install/scaffold.py` | 10 |
| 12 | `templates/core/dev/PLANNING.md` | 11 | `templates/modules/team-gated/content_scan.py` | 10 |
| 13 | `templates/skills/_lib/_session/skill_copies.py` | 11 | `templates/modules/team-gated/exact_replace.py` | 10 |
| 14 | `templates/skills/session-start/SKILL.md` | 11 | `templates/modules/team-gated/link_check.py` | 10 |
| 15 | `install/scaffold.py` | 10 | `templates/modules/team-gated/prose_diff.py` | 10 |

## Guard dispositions

### Batch 1

I audited the first ten test files from the measured order. Their 46 existing whole-file and folder declarations retain their applicable reasons. The protected binding cases run the development and shipped launchers and check binding selection and refusal. Their temporary project helper copies both startup and Git readers before the command runs. The legacy binding case reads the bytes of all 12 Python files in the development session package and asserts exactly one match. The shipped package additions follow session-start, preparation, binding writes and the prelaunch refusal. These test-specific reads are why the binding declarations now name both helper copies and the session components.

The content-scanner install cases compare the scanner roots, residual list and allowlist to the shipped bytes. Those three files now have guards and stated reasons.

JSON and live configuration data stay byte-identical. The existing readers own those contracts. The claim checker owns the exemption input, the content scanner owns its lists and fixture, and the skill-copy reader owns the vendor destinations. A promise cannot be inserted into the raw fixture or JSON data without changing the data. The guarded behavior and test bodies stay as reviewed.

### Batch 2

The lockfile provenance test loads the audit module through its shipped startup helper. It then calls `load_lockfile` and `required_apparatus_dsts`. A local reference walk found one more reached definition, the `AuditDegraded` refusal class. The three named guards cover that route. The startup helper has its own whole-file guard because loading the audit source executes it. A disposable edit to the refusal class selected the provenance test. No other in-file definition was omitted from the walk.

The remaining full reads cover loaded installer and lock state, the shipped scripts the tests run or compare, and records that the tests read in full. The development README template now states the existing project-name substitution that its installed-output tests exercise. The installed local README has its own filled text.

### Batch 3

The reference-script checks call `scan_targets` to confirm the installed Python sources appear in the release scan set. The complete local walk found no other definitions in that file reachable from `scan_targets`. It reads the installer manifest and layout mapping imported from their owning modules. Both named dependency guards resolve through lookup. A small disposable edit in `scan_targets` selected the reference-script checks. The function now records the existing scan-set promise in its docstring.

The other whole-file declarations in the measured group retain their documented reason. The notice file guard stays in place. The existing exception for the notice test's wider licensing and byte-copy check is awaiting the Maintainer's decision. The data-file promises stay in their readers because the guarded data is the test input.

### Batch 4

The contained-file, handoff, lock and skill-copy tests load the session source from `templates/skills/_lib/session.py`. Its loader opens the startup helper in the same folder. Their fixture and imports reach template components and temporary project paths. They do not invoke the scaffold command, read a scaffold manifest, or copy `install/`. A source search for the installer and its entry points found the expected calls in the scope-reduction test. It found none in the four component tests or in their Git, fixture and repository-root helpers.

The launcher-security test separately uses `tests/_session_tree.py` to copy the development session launcher, its startup and Git helpers, and its session package into the throwaway project. The real subprocess then runs session-end. That test also reads the installed launcher in its identical-bytes assertion. Its fixture copies the work-intent package. None of these routes runs the scaffold installer.

The five session files have now dropped the obsolete installer declarations and named their actual startup helper. In the four component files, I removed the claimed development twins that their fixtures never read. The lock cases use the template lock helpers and ordinary Python child processes. They contain no subprocess call to work-intent commands, so I removed the copied-launcher test's stale work-intent declarations from that file. The real launcher-security test keeps its development and work-intent guards. Loading the bootstrap modules, as the scaffold loader tests do, still needs whole-file guards for the files whose import it verifies.

I retained the whole profile and plan template guards for the scope-reduction cases, which install both profiles and compare the full template bytes. I retained the whole onboarding seed and planning templates where the onboarding test counts the rendered setup pointer. The skills-install and protected edit-check files retain their active install and refusal paths. The five test edits change module docstrings only. Parsing each edited file and removing its first docstring gave the same syntax tree as the original.

### Batch 5

The public Git routes copy and run the development startup helper and separately copy the shipped templates. Both startup helpers keep whole guards with reasons. These routes never read the release security checker. Their fixtures copy templates, installer inputs and selected local packages. No copy or command uses the release checker, so that whole guard was dropped.

The prose command fixtures copy the shipped replacer and report sources. They also exercise installed public commands from a scratch project's own copies. They do not copy the corresponding development scripts from this checkout, so those two whole guards were dropped. The source Git reader and prose-root file now have guards for the actual reads.

The API capability suite copies its facade and network engine directly, including the policy reader and default stub. It does not invoke the installer or load its layout table. The declarations now follow the actual input and refusal paths. The code-map fixture's startup path and the generated scanner allowlist have guard reasons. The code-map stress case also reads a catalog of Python files. That wider set remains open for disposition.

### Batch 6

The six protected test files with retained reasons still exercise their public installers, component engines, source inspections and independent refusal paths. No protected narrowing or drop was needed. The leaf-routing test parses every Python file in the scaffold and session source packages to check which path guards the file's writes use. The first pass named the 20 previously unlisted files it parses, and a disposable session start edit selected that test. During code review I used a folder guard for the shipped session package, where every tracked file is inspected. A new Python file in that package selected the test. The scaffold directory includes the mutation document, which the test does not read. I kept its exact Python declarations, which cover files present at S.

The verification control installs and executes the two capability facades and their shared helpers. Its new file guards name the actual engine, existing policy stubs and installed guide it checks. The skill-security test now names the scanner it loads to check skill output.

The Bandit test also scans the dynamic executable inventory. The full safe-release command runs the independent scan from the release checker at the existing cut trigger. The guard audit leaves that dynamic scan and its independent trigger in place. It does not infer that a green result reruns whenever a scanned file changes.

### Batch 7

The Git-reader cases load the shipped helper and use the compiled native fixture. I removed five other whole-file declarations after checking the actual imports, fixture roots, subprocess commands and copies. None uses those files. I also dropped the mutation document guard from the lockfile containment test. Its only reference is an unused path constant, and the test does not read the document through the installer.

The session-kernel comparison reads the names and bytes of every existing Python file in both packages. The first pass named the 24 files present at S. During code review I replaced those exact declarations with two folder guards, because the test checks every tracked file in each of these Python packages. An added development component selected the test with the folder guard. It selected nothing with the original exact declarations. An edit to the shipped shared component also selected the test. The launcher cases now name the copied helper and Git reader sources that the assertions actually use.

The three previously unexplained Git and upgrade checks now have whole-file reasons tied to their exercised writes, reads and refusals. The remaining full-module and exact-byte read reasons still match their test roots. I compared the parsed test bodies before and after the changes.

### Batch 8

The Meter split test uses the installation roster returned by `installed_skills`. Its local call path reaches `offers_meter`, and the registry table is another input. The new declarations name both functions and `_SKILLS_MAPPINGS`. A disposable edit to the helper selected the test. A table edit also selected it once I included the explicit table declaration. The fixture copies and loads the session package, so its current copied Python inputs and startup helper now have guards.

I rejected a candidate narrowing of the separate replacement-tools guard. The listed helper edit selected the consumer test, but changing its imported mutation table did not. The original whole guard stays. The model-selection twins now state their existing text-copy promise, and their digests agree with the lock.

### Batch 9

The link exclusion test creates its own configuration or gets one by installing the template seed. Its fixture does not copy the repository's local scanner configuration. The guard now names the seed and the check it actually imports. A disposable edit to the seed selected the test.

The facade-loader, installed-document, installation-report and security tests now name their direct loaders, sources and policy inputs. A disposable edit to the copied intent-engine helper selected the facade test. The remaining whole-file declarations cover the documented command and file-value checks. The policy JSON stays unchanged and its existing reader owns the contract.

### Batch 10

The ledger-lock case calls the lock, renewal and release functions, the Meter kernel resolver and the refusal class. It also depends on the lease table, renewal interval, lock name and takeover interval. The guard now names those functions and values. A helper-only candidate failed to select the test when I changed the renewal interval. After adding the exact value guards, disposable edits to the lease table, renewal interval, release helper, kernel resolver and lock name all selected the test.

The compiled-runner checks retain the build component guard because they exercise its report parsing, input discovery and language rows. The security audit threshold test now also names the startup helper it executes when loading the audit module. The remaining whole guards cover their existing install, launcher, native execution and full-file assertions.

### Batch 11

The Meter reader test reaches four functions in the ledger module: the checkpoint deduplication entry, its empty-run helper, sequence comparison and sequence identity. The local walk found only those definitions, parameters and locals. A disposable edit to the sequence identity helper selected the test after replacing the whole ledger guard. The stage, configuration and pricing guards remain whole because their exercised paths use shared constants that the candidate helper-only guards did not establish.

The other retained declarations cover the installed launchers, report components and reference verification workflows as recorded by their tests. The guard changes leave all test bodies intact.

### Batch 12

The broad-run check starts pytest in a temporary project with a copy of the conftest. It never calls or copies the graph command or quality gate, so those whole-file declarations were dropped. The store tests run graph commands through `cli.main`. Their persisted facts cache uses `graph_code_digest`, which reads every Python file in the graph core and language directories. I restored the guard on `core/runner.py` that this batch first dropped.

In the native-mark reader, `native_marks` and `native_host` reach `_mark_reader`. The mark reader and `native_marks` can raise `CheckError`, whose initializer calls the built-in superclass. The guard declarations include both public functions, the reader, the exception class and its initializer. In the MATLAB runner, `_shape` calls `_rows`. Both are listed. The remaining names are module constants, built-ins or an external JSON helper. Disposable edits to the mark reader and report rows selected their tests. The security manifest retains its whole guard and now names its actual role in the test.

The release-policy check still reads `pyproject.toml`. The standalone selector reports this input outside its analysis roots. The saved-pass key uses the tracked file contents, so certification can report it stale after a change.

### Batch 13

I reviewed 27 whole-file declarations. Three named paths had no working route. The security-check fixture builds its own release policy and neither imports nor copies the security manifest. The publication check imports the ZIP builder and its publication checker. Neither imports the security check. I dropped those three declarations.

The release-cut fixture now names the templates, lock and tooling it actually reads or runs. The Code Map fixtures now name the copied helper and session files they run. I corrected three reasons that said a test called the integrity verifier or patched the Git reader when the current tests never do.

### Batch 14

I kept 45 existing whole-file declarations after tracing the release fixtures to their command, profile, policy and template inputs. The portable sweep tests now also name five inputs they use. The runner fixture copies and runs the startup and Git helpers. The twin checks compare the development runner and policy directly to their shipped copies. The lock check reads the recorded digest for each installed file.

The release-membership test copies the security manifest as the checker's actual policy. The quickstart test extracts and runs the first three steps from the page. Both retain their broad declarations.

### Promises for retained whole-file guards

The graph release tests require failed, stale, inadmissible and missing results to produce gaps. The worker contract checks reject measurements or import origins that cannot be verified. I recorded those tested promises in their function docstrings, kept the shipped graph copies identical and refreshed the two installed hashes.

The admitted-artifact test compares the release ledger against the shipped artifact list. The ledger now records that promise in a Markdown comment. The three shipped measurement tools now state the results their existing installer tests check. They have no identical tracked copies or installed lock rows here. The token estimator prints its module docstring, so its promise is in `main`.

### Batch 15

I audited 84 whole-file declarations in ten release tests. Two names belonged to tests that moved out of the scaffold substrate file. Its one remaining case runs the public installer from another directory. Neither fixture imports or copies the integrity verifier or release security command, so I removed those guards. The scaffold's original reason for guarding the Code Map template described a byte comparison that moved. I kept the existing guard because the remaining test installs and plans from the template tree, and I could not rule out a read through that route.

The graph port still reads all its core and language sources to identify the persisted facts cache. I corrected the reasons for its shared runner declarations. I also updated the skill upgrade and slot-upgrade descriptions to match the cases they still execute.

The scientific starter test passes the real profile to each initial install. I added its file guard. A disposable profile edit changed the saved-pass data and file keys only with that declaration. Three release upgrade tests already respond to edits in their shared fixture through the saved support keys. I checked edits to `_apply_layout_migration`, `_commit` and `_make_pre_split`. All three keys changed with the original declarations, so I left the fixture guards as they were.

### Batch 16 and owner-only census

I audited the four remaining tests with whole-file declarations, then inventoried the 13 tests that began with owner or folder declarations alone. The retirement workflow no longer reads the upgrade guide. It installs from the templates, copies that installed project and uses the retired records and their saved historical blobs. I removed the stale guide declaration. The side-door test keeps all four guarded paths under the protected test rule.

The two reference tests keep their tracked inputs outside the selector roots. Those files feed the saved-pass key. The reference CLI test now also names the build engine its command executes. In five protected tests from the owner-only group, I added the public scaffold and session launchers they use and the specific vendor, forge and upgrade template inputs they read.

I named the already-shared whole-file reasons for the session launcher’s seven intent components and the security stack’s five template inputs. The protected policy test plans against a copy of the entire source tree. I kept its existing documentation tool declarations because I could not rule out that route.

The shipped changelog and documentation plan carry their tested outcomes in Markdown promise comments. The current installed pages contain different text, so their recorded hashes still refer to those pages. The dual-review tests assert adoption and its refusal paths. The installer owns those promises.

## Closing measurement at F

F is `40a72a60662c15f1dfe3c14a6989b0aaecd3cb3a`.
I ran the same 521 disposable selector comparisons on the Mac with Cairn Python 3.13.13.
All exited 0. The comparison took 942.45 seconds while the named graph run was also active. It started no tests.
The 333 files from S and the 188 Python last-function edits all remained in the comparison.

| Edit | Files | Median at S | Median at F | Mean at S | Mean at F | At most three at S | At most three at F | Outside analysis |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 333 | 4 | 4 | 4.18 | 4.42 | 130 | 136 | 20 |
| B | 188 | 5 | 5 | 4.78 | 5.14 | 72 | 78 | 2 |

**Target not met.** The median for edit A stayed at four. Removing obsolete session and installer guards and using owner guards where the fixtures exercise a narrow path reduced the count on 24 edits A and 22 edits B. Adding confirmed inputs for the test of the session twins, interpreter binding, write containment and other installed workflows raised the count on 48 edits A and 40 edits B. The remaining 261 edits A and 126 edits B selected the same number.

| Guard declarations | S | F |
|---|---:|---:|
| Owner | 1,061 | 1,082 |
| Whole-file | 772 | 855 |
| Folder | 15 | 18 |
| Whole-file without a reason | 103 | 0 |

The audit added 135 whole-file declarations and removed 52.
The three new folder declarations cover Python package inventories the tests read in full.
The largest first-edit selection went from 24 to 25. The largest last-function selection fell from 45 to 42.

### Largest selections at F

Here `whole` means a direct file declaration, `owner` names the changed function and `folder` names an enclosing directory. Each selected test counts once. I assigned its most specific matching declaration, or recorded the other route where the test does not name the edited element.

| Edit and rank | Edited file | Definition | Tests | Guard routes |
|---|---|---|---:|---|
| A1 | `templates/skills/_lib/git_read.py` | `worktree_exclusions` | 25 | 22 whole, 3 folder |
| A2 | `install/_scaffold/upgrade.py` | `cmd_upgrade` | 24 | 13 owner, 11 whole |
| A3 | `templates/skills/_lib/session.py` | `build_parser` | 24 | 22 whole, 2 folder |
| A4 | `install/_scaffold/lockfile.py` | `read_lockfile` | 23 | 17 owner, 6 whole |
| A5 | `templates/skills/_lib/tool_startup.py` | `repo_root` | 19 | 16 whole, 3 folder |
| A6 | `install/_scaffold/config.py` | `load_config` | 18 | 10 owner, 8 whole |
| A7 | `install/_scaffold/install.py` | `module_merge_directives` | 17 | 2 owner, 15 whole |
| A8 | `templates/skills/_lib/_session/skill_copies.py` | `reconcile_skill_copies` | 15 | 8 whole, 7 folder |
| A9 | `dev/tools/git_read.py` | `worktree_exclusions` | 13 | 13 whole |
| A10 | `templates/core/AGENTS.md` | `end` | 13 | 9 whole, 4 folder |
| A11 | `install/_scaffold/security.py` | `_read_regular_bytes` | 12 | 3 owner, 9 whole |
| A12 | `install/verify_integrity.py` | `verify` | 12 | 4 owner, 7 whole, 1 other route |
| A13 | `templates/skills/_lib/_session/encoder.py` | `encode_display` | 12 | 1 owner, 4 whole, 7 folder |
| A14 | `install/scaffold.py` | `_verify_within_root` | 11 | 11 whole |
| A15 | `templates/core/dev/PLANNING.md` | `end` | 11 | 7 whole, 4 folder |
| B1 | `install/_scaffold/cli.py` | `main` | 42 | 37 owner, 5 whole |
| B2 | `install/_scaffold/install.py` | `write_install_lockfile` | 30 | 15 owner, 15 whole |
| B3 | `templates/skills/_lib/git_read.py` | `read_origin_from_config` | 25 | 22 whole, 3 folder |
| B4 | `templates/skills/_lib/session.py` | `main` | 25 | 1 owner, 22 whole, 2 folder |
| B5 | `templates/skills/_lib/tool_startup.py` | `load_source` | 19 | 16 whole, 3 folder |
| B6 | `install/_scaffold/upgrade.py` | `_cmd_upgrade` | 15 | 4 owner, 11 whole |
| B7 | `templates/skills/_lib/_session/skill_copies.py` | `_heal_skills_fanout` | 15 | 8 whole, 7 folder |
| B8 | `dev/tools/git_read.py` | `read_origin_from_config` | 13 | 13 whole |
| B9 | `install/_scaffold/security.py` | `_remove_unchanged_file` | 11 | 2 owner, 9 whole |
| B10 | `install/scaffold.py` | `_load_engine` | 11 | 11 whole |
| B11 | `install/verify_integrity.py` | `main` | 11 | 10 whole, 1 other route |
| B12 | `templates/modules/team-gated/content_scan.py` | `main` | 11 | 7 whole, 4 folder |
| B13 | `templates/skills/_lib/_session/encoder.py` | `_encode_child_output` | 11 | 4 whole, 7 folder |
| B14 | `templates/skills/_lib/_session/interpreter.py` | `_read_git_pointer` | 11 | 4 whole, 7 folder |
| B15 | `dev/tools/tool_startup.py` | `load_source` | 10 | 10 whole |

The other route in A12 and B11 is the dynamic import of the integrity verifier in `tests/test_security_verification.py`. The tests of the session, startup and installer routes explain the other largest selections. The test-specific reasons remain beside their guards.

### Coverage and installed files

`coverage` against S exited 1. Three entries came from removing the stale guard on the development exact-replace file and two of its public promises. The test copies the shipped tool into both layouts and the real scaffold installs from that same source. It never reads the development tool. The separate licensing test still compares these two copies when it runs. The installed integrity check covers the development file's locked bytes. Both copies still match, and `install/verify_integrity.py --target .` verified 160 recorded files at F.

The fourth entry was for the new reference CLI guard on its build engine outside the selector's roots. A disposable change to that input changed the saved result key `guard:reference-model/build_engine.py`. The coverage report flags the unresolved edge. The changed input still makes the saved test result stale.

I compared the parsed bodies of the 71 changed Python files at S and F. With docstrings removed, they match, including the 62 test modules. The claim, link, snippet and full prose checks passed. The prose check reported 231 Markdown files, an existing review-ID warning and an unused link exception.

## Named Mac verification

On Cairn Python 3.13.13, the named 63-file run at `40a72a606` took 1,553.43 seconds with two pytest workers. The graph recorded 60 files green and three red. Pytest reported 2,263 passing cases, 31 skips, three failed cases and one collection error.

- The lockfile provenance test imported an old module path removed by Step 11. Commit `533eb4a3` moves the same two helpers into the existing shared test support file. The release workflow and the development provenance test now call that shared implementation. Their assertions and guards are unchanged.
- The selector test rejected eight obsolete exceptions. The files have the required promise blocks now, and `702acfdc9` removed those eight entries. The inventory check found that the remaining nine exceptions still match.
- The two session kernel cases stop before the guard exercise because their fixture still locates the Git call in the old function. The same call is now in `_binding_index_hit` in both copies. Step 4 excludes fixture changes. I asked the Maintainer to approve updating that one fixture reference and rerunning the file.

The three-file Mac rerun at `533eb4a3` recorded `tests/test_lockfile_provenance.py`, `tests/release/test_upgrade.py` and `tests/unit/test_test_graph_select.py` green. All 115 cases passed in 349.07 seconds. A preview limited to the original files and the additional release workflow found one other file to refresh after the helper move, `tests/unit/test_upgrade_layout_and_modules.py`. That one-file run recorded all 156 cases green in 153.04 seconds. The final preview of the same 64 named paths showed zero files to refresh and one standing failure, the two cases in the session kernel file. I ran this batch on Mac. The plan leaves Linux and Windows refresh to release certification.

The shared helper module was the only path touched by the two corrections that appears in S's covered file set. A supplemental probe at `533eb4a3` selected the same single test for edit A. Edit B selected the provenance test in addition to the earlier test. The full measurement above describes F, the commit containing the guard changes.

The licensing inventory checks SPDX headers and compares installed tools with their shipped copies. I counted 113 distinct Python manifest sources and 102 self-hosted copies. The 215 paths use the test's documented exception. I asked the Maintainer whether to keep it.

In a disposable copy of `b4c03ec39`, I gave the inventory test an exact whole-file guard on `templates/modules/team-gated/exact_replace.py`. Removing its SPDX header left the test unselected and its saved input key unchanged. Adding a Python assignment to the same file selected the test and changed its key. This measured what the guard can detect without changing any test or source in the main checkout.

<details>
<summary>Original 63 named Mac paths</summary>

```text
tests/contract/test_cairn_prefix_links.py
tests/integration/test_link_check_exclusions.py
tests/release/test_check_release_publication.py
tests/release/test_first_session_report.py
tests/release/test_forge_label_tool.py
tests/release/test_gitattributes_install.py
tests/release/test_portable_security_sweeps.py
tests/release/test_quality_gate_neutrality.py
tests/release/test_scaffold.py
tests/release/test_scaffold_substrate.py
tests/release/test_scientific_starter.py
tests/release/test_security_check.py
tests/release/test_test_graph_port.py
tests/release/test_upgrade_lists_old_paths.py
tests/release/test_upgrade_removes_retired_files.py
tests/security/test_code_map.py
tests/security/test_git_interpreter_binding_portable.py
tests/security/test_git_read.py
tests/security/test_git_read_routes.py
tests/security/test_prose_tools.py
tests/test_api_access_security.py
tests/test_broad_run_guard.py
tests/test_claim_check_module.py
tests/test_code_map_outline.py
tests/test_content_scan.py
tests/test_documentation_plan_module.py
tests/test_facade_loader_cleanup.py
tests/test_generated_output_scan.py
tests/test_install_report_slots.py
tests/test_installer_advisory_checks.py
tests/test_lockfile_provenance.py
tests/test_meter_ledger.py
tests/test_meter_readers.py
tests/test_meter_split.py
tests/test_module_roster.py
tests/test_native_marks_collection.py
tests/test_reference_cli.py
tests/test_reference_scripts.py
tests/test_review_stance_in_shipped_files.py
tests/test_scaffold_loader_checks.py
tests/test_security_audit_threshold.py
tests/test_security_finding_confidentiality.py
tests/test_security_leaf.py
tests/test_security_lint.py
tests/test_security_net.py
tests/test_security_stack.py
tests/test_security_verification.py
tests/test_session_contained.py
tests/test_session_first_session.py
tests/test_session_handoff.py
tests/test_session_kernel.py
tests/test_session_launcher_security.py
tests/test_session_lock.py
tests/test_session_skill_copies.py
tests/test_skills_security.py
tests/test_test_graph_project_trust.py
tests/test_test_graph_store.py
tests/test_upgrade_lockfile_path_containment.py
tests/test_verify_counts.py
tests/test_web_hosting_security.py
tests/unit/test_install_components.py
tests/unit/test_test_graph_select.py
tests/unit/test_upgrade_layout_and_modules.py
```

</details>

## Security Review inputs

- The protected set above.
- The narrowing rule, the reference walk with no exclusions on protected tests, the drop evidence and the fences in steps 3 and 4.
- The named `tool_startup.py` case.
- Missing guards: when a protected test reads a file it does not guard, the batch adds that guard, with the reading line as evidence (the Maintainer, below).

## Scope check

The same as the proposal and its Response. The Maintainer: "Yes, I accept the test-selection proposal", at heavy tier, with the rerun count approved separately at implementation.

## Shown working

- The closing measurement against the baseline.
- The planted-edit check for each narrowed guard.
- The graph refresh green on the Mac for every stale file.
- `claim_check`, `link_check` and `tests/check_cairn.py` on this plan.

No permanent test is added. No scientific result is touched.

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-11

Read at `6c7fdd5fa` (the plan is unchanged since). I read the plan, its accepted proposal with the Response, the `Guards:` rule in `dev/rules/testing.md`, the selector header in `dev/tools/_test_graph/core/select.py`, and `tests/security/test_git_read_routes.py` lines 13 and 288 to 293. I confirmed the 154 test files, the `tool_startup.py` line numbers (291 to 293, 1016) and that `intent.py` has `claim` and `stage`. I did not re-run the 329-file measurement. This is the Internal review only; the Internal Security Review is separate and not done here.

**[P1] The Security Review has no protected set to read.** "Security Review inputs" lists "the protected set from step 1", but step 1 is implementation work that comes after plan review, and heavy tier puts the Security Review at the plan stage. Proposal Response R5 asked for a fixed, committed list "so that the Security Review reads a fixed set". Today the reviewer would read a promise to build the list. Fix: build the list now (from `SECURITY_FAMILY`, `install/SAFETY.md`, `SECURITY_MUTATIONS.md`, `protected-surfaces.md`), commit it in this plan, and let step 1 only re-check it at S; or say the Security Review reads it at step 1.

**[P2] The planted-edit check cannot find the failure it exists for.** Step 3 plants `_audit_edit = 0` in "the deepest listed helper" and requires `select` to name the test. A listed owner always selects its test, because an owner guard keys on that definition's own lines. The check therefore passes whatever is missing from the list. The failure Response R1 named is an unlisted helper, and `select.py` says an implementation edit to an unlisted helper selects nothing. Fix: for each narrowed guard, walk the calls from the listed owners (an `ast` walk of in-repo callees, no test run) and record each callee as listed, or as not able to change the assertions, with the reason. Keep the planted edit only as a check that the list was written correctly.

**[P3] Edit A is ambiguous for functions with a docstring.** "First statement" placed before a docstring turns the docstring into an ordinary expression and removes that function's `Promises:` text. `select.py` selects guards and callers on a changed promise, so the baseline and the closing figure could count promise changes, not guard hits, and the two measurements might not match. Fix: say the statement goes after the docstring, in step 2 and for the planted check.

**[P4] The `tool_startup.py` case is left open.** Lines 291 to 293 copy the bytes of `dev/tools/tool_startup.py` into the fixture, and line 1016 runs from it. If the test executes that file, any code edit could change the result and the right answer is a whole-file guard on `dev/tools/tool_startup.py` with a reason. The plan says "or owners in it". Fix: state that the grep evidence decides between those two, and that the guard on the templates path is dropped only if nothing reads that path.

**[P5] S is never fixed.** "The start commit S" has no hash. Steps 2 and 6 compare against it, and 11 commits moved the proposal's own baseline. Fix: record S's hash in the Protected set section at step 1.

**Foundations**

1. **What already exists?** No new symbols. `select`, `coverage` and `lookup` cover the measurement. The call walk in P2 is a few lines of `ast`; if `coverage` already gives callees, use it.
2. **Is the arc complete?** Mostly. Promise blocks added to widely called owners change their callers' selections (promise change reaches guards and direct callers), which step 6 measures but step 5's file count may understate. Take the refresh count from `select S F`, as written, not from the guard edits alone.
3. **Is there a simpler set of changes, including fewer tests?** No test is added, and that is right. The batch commits could be fewer by taking only the 15 largest selections first, but the proposal fixed the order.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-11

All five findings are accepted and folded into the plan above.

- **P1.** The protected set is now built and committed in the new "Protected set" section, read at `4317205a3`. It has 90 of 154 roster files, carrying 504 of the 686 whole-file guards, so most of the audit lies inside the Security Review. The proposal's 294 was low because Python templates are a protected surface. Step 1 now only fixes S and re-checks the list.
- **P2.** You are right: a listed owner always selects its test. Step 3 now walks the in-file calls from the listed owners, with no test run, and records each callee as listed or as unable to change the assertions, with a reason. The planted edit stays only as a check that the list is written correctly.
- **P3.** Edit A and the planted check now say "after the docstring". My baseline script already put the statement there, so the proposal's figures count guard hits, not promise changes.
- **P4.** The search decides the case. The expected result is a whole-file guard on `dev/tools/tool_startup.py` with its reason. The template-path guard is dropped only if nothing reads that path.
- **P5.** S's hash is recorded at step 1, before any guard changes.
- **Foundation 2.** Kept as written: the refresh count comes from `select S F`, which includes callers reached by new promise blocks.

## Security Review -- Claude Opus 5.5 (Security Reviewer, plan stage, heavy tier) -- 2026-12-11

```
Reviewed at: e4911aa0a
```

**Tier**: heavy (proposal Decision); this is the one plan-stage Security Review, and code review gets none.
**Findings**: raised

Conclusion first: the fences are the right shape, but the protected set misses about 28 roster files, and the named `tool_startup.py` case points toward dropping a guard the test does use. Both are fixable in the plan now.

**Threat.** No outside attacker. The risk is a security regression that no run catches: a guard is too narrow, someone edits an unlisted helper on a refusal path, `select` reruns nothing, and because "implementation-only edits keep saved passes current" (`select.py` promises), `certify` accepts the old green result. Only the 10% release spot check could catch it. The call walk is therefore the only control, and code review is the last reader of it.

**What I did.** I read the plan, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`, the `select.py` header and `_unit_guards`, `_layout_from_source` and `_module_units` in `languages/python/reader.py`, and `tests/security/test_git_read_routes.py` (guards; lines 284 to 293, 674 to 694, 845 to 850, 1005 to 1020). I compared the 154 files carrying `Guards:` against the set with scratch scripts, then discarded them. Module-level names and other module statements are already handled by the selector (`_unit_guards` reaches public users or falls back to every guard of the module), so the walk only needs to cover definitions.

**Findings**

1. **The protected set is incomplete.** (a) `tests/test_verify_ref.py` and `tests/test_verify_integrity.py` are named in `dev/release/evidence/certification-evidence/README.md` (by stem, the plan's own *named* rule), and `install/PROVENANCE.md` names `test_verify_ref.py` as the test that pins the bootstrap verification. protected-surfaces.md counts "a shipped file names as a guard". (b) The *surface* rule read only path-form guards. 27 roster files guard owners in `install/_scaffold/` or `templates/skills/_lib/_session/` by dotted name. One example is `test_verify_integrity.py`, with whole-file `install/verify_integrity.py`. Together these files carry about 68 whole-file guards, which the plan would now narrow without the fence. Fix: rebuild the set at S, counting dotted and `file::name` guards on surface files, test stems named in `dev/release/` documents, and shipped files that name a test. Record the additions.
2. **The `tool_startup.py` expectation is wrong.** `_cairn_source` (lines 847 to 850) copies the whole `ROOT/templates` tree. The install and upgrade routes then install `templates/skills/_lib/tool_startup.py` into the target and run it under hostile Git configuration. A search for the literal path misses this. Fix: keep the template-path guard, and add `dev/tools/tool_startup.py`, which lines 291 to 293 and 1016 read. For any drop on a protected test, the evidence must also rule out copying a parent folder (`copytree`, `copy={...}` of a folder), a glob, and installing from a source tree.
3. **No judgment exclusions on protected tests.** Step 3 lets a callee be recorded as "unable to change the assertions". On a protected test, that judgment would never get a Security Review. Fix: on a protected test, list every in-file definition reachable from the listed owners. Keep the exclusion for unprotected tests only. Make the walk follow references as well as calls: `self.`/`cls.` methods, functions passed as values or held in a module table, decorators and base classes. A handler reached through `TABLE[key](../...)` is otherwise unlisted.

**Observation.** `test_git_read_routes.py` reads `_session/*.py` (an interpreter-binding surface) and the source-layout `intent.py` and `_intent/`, but guards none of them. The audit fences give no route to add a missing guard. If the Maintainer wants the audit to record such gaps when it finds them, the plan should say so.

**Not a finding.** The Git plumbing writes only objects that no ref points to and runs no hook. `select` reads through `git_read` and never runs source. The promise-block fence (twin, lock row, `verify_integrity`, a function docstring where `__doc__` is printed) is enough.

**Foundations**

1. **What already exists?** `coverage --current` and `lookup` give guarded owners, and `_unit_guards` already covers module constants.
2. **Is the arc complete?** Yes, after findings 1 and 2.
3. **Is there a simpler set of changes?** Keeping every guard on protected tests whole would be simpler, but it would leave most of the audit's 504 guards untouched. Finding 3 is the cheaper control.

**Not checked:** the 329-file baseline, the 32 "not analyzed" guards one by one, `_reaching_publics` when a narrowed list holds only private owners, and Linux or Windows.

## Response to the Security Review -- Claude Opus 5.5 (plan author) -- 2026-12-11

All three findings are accepted and folded into the plan above. The observation stays open with the Maintainer.

1. **Protected set.** I rebuilt it at `4e9faf9ef` from committed bytes. The *surface* rule now reads path, dotted and `file::name` guards. The *named* rule now matches by path or stem in `install/SAFETY.md`, `SECURITY_MUTATIONS.md`, `dev/release/` documents and shipped files under `install/` and `templates/`. That adds 29 files carrying 69 whole-file guards, your estimate of 28 and 68. The set is now 119 of 154 files, with 573 of 686 whole-file guards, and the additions are listed in "Protected set". Step 1 re-checks it at S by this rule.
2. **`tool_startup.py`.** You are right: `_cairn_source` copies the whole `templates` tree, so the template-path guard is used. Step 3 now keeps it and adds `dev/tools/tool_startup.py`, both whole with reasons. On protected tests, drop evidence must also rule out a copied parent folder, a glob and an install from a source tree.
3. **No exclusions on protected tests.** Step 3 now lists every in-file definition reached on a protected test, or keeps the guard whole. The walk follows `self.`/`cls.` methods, values, module tables, decorators and base classes, as well as calls. The judgment exclusion remains only on unprotected tests.

**Observation (open).** The audit's fences have no route to add a guard the review finds missing, such as `_session/*.py`, `intent.py` and `_intent/` for `test_git_read_routes.py`. That question is with the Maintainer. This plan adds no guard until they answer.

## Maintainer addition -- 2026-12-11

Claude asked: "Should the test-selection audit add the missing guards it finds on security tests?" The Maintainer wrote:

> "Yes, add the missing guards"

## Maintainer fixture decision -- 2026-12-12

I asked: "May I make that one-line repair and rerun the Mac test file?" The Maintainer answered:

> Yes

**Scope delta.** Change the tracked-interpreter fixture's function name in `tests/test_session_kernel.py` to `_binding_index_hit`. This one reference is an exception to step 4's fixture fence. Rerun the existing Mac test file, including the two cases and their controls.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 2 | 171297.6 | none | unknown | none |
| 5 | gpt-6.2-sol | high | 105 | 5625840.2 | 2185.6 s | unknown | 64 |
| code-review | gpt-6.2-sol | high | 9 | 620344.4 | none | unknown | none |
| 5 | gpt-6.1-terra | medium | 163 | 1449769.8 | 2185.6 s | unknown | 64 |
| 6 | gpt-6.2-sol | high | 78 | 2224717.2 | none | unknown | none |
| 3 | gpt-6.2-sol | high | 174 | 10713806.4 | none | unknown | none |
| 2 | gpt-6.2-sol | high | 66 | 5803984.8 | none | unknown | none |
| 1 | gpt-6.2-sol | high | 21 | 1498983.4 | none | unknown | none |
| Security Review | claude-opus-5-5 | high | 96 | 6359615.4 | none | unknown | none |
| plan | claude-opus-5-5 | high | 34 | 2618395 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 5 | 377826 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-test-selection-audit.md&#58; proposal | claude-opus-5-5 | high | 93 | 6013484.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-test-selection-audit.md&#58; proposal review | claude-opus-5-5 | high | 11 | 816532.2 | none | unknown | none |
| archive | gpt-6.2-sol | high | 1 | 83870.8 | none | unknown | none |
| 1 | gpt-6.1-terra | medium | 825 | 12285189 | none | unknown | none |
| Security Review | claude-sonnet-5-5 | medium | 24 | 690819.7 | none | unknown | none |
| plan review | claude-sonnet-5-5 | medium | 12 | 311465.5 | none | unknown | none |

Commits: 38 before the archive commit (changed the plan or name it).

## Code review -- GPT-6.1 Terra (Reviewer) -- 2026-12-12

**Planned symbols checked:** none.

**Finding: Two required session route cases remain red.** `tests/test_session_kernel.py` names `_binding_untrusted` as the owner of the tracked-interpreter Git call. Its instrumentation searches only inside that function. Both session interpreter copies now call `_binding_index_hit`, which owns the `ls-files` call. The named Mac run failed both tracked-interpreter cases. The plan requires the stale files to pass. Once the Maintainer decides the fixture change, point the route at the actual call and rerun the affected file, including its positive and negative controls. The plan's fixture fence remains in force until that decision.

I reviewed committed audit changes from `e63dc66dd` through `40a72a606`, the exception-list correction `702acfdc9`, the shared fixture repair `533eb4a3`, and the evidence recorded at `39d2044b9`. The first audit candidate listed only existing session package files; its replacement folder guards selected the twin and write-routing checks for a new session file in the implementer's probes. The scaffold write-routing check still lists existing Python files because its folder also contains a document it does not read. Its scan discovers new Python files, but those declarations do not select it for a new path. I did not establish another selection route for that case.

The implementer reported 521 selector comparisons at `40a72a606`: edit A's median stayed at four selected files, so the target of three was not met; its mean rose from 4.18 to 4.42. The original 63-file Mac run had 60 green files and three red files: 2,263 cases passed, 31 skipped, three failed, and one collection error. The subsequent three-file run passed 115 cases, including the corrected exception-list check and the shared upgrade fixture consumers. A further affected file passed 156 cases. These runs used Cairn Python 3.13.13. The session file remains red. I ran no tests or selector probes myself, and did not check Linux or Windows.

The coverage comparison reported three newly uncovered declarations for the development exact replacer after its stale guard was removed. I read the prose test's fixture and fresh-install routes: they use the shipped template. The NOTICE twin check compares both copies when run, but does not automatically rerun on every twin edit. The separate 215-file licensing inventory exception remains with the Maintainer. The implementer also reported that a disposable build-engine edit changed the reference CLI test's saved input key, despite that file being outside the coverage analysis roots.

**Foundations**

1. **What already exists?** The selector and its existing folder and owner guards support the audit; the shared upgrade fixture now supplies the two relocated helpers to both callers.
2. **Is the arc complete?** No. The required session cases and the licensing inventory decision remain open. The measured target was not met, and the plan records the increased selection counts and their reasons.
3. **Is there a simpler set of changes?** The two session folder guards replace 24 exact declarations and cover new package files. The scaffold folder needs a separate judgment because the test does not read every file there.

## Implementation closeout -- Codex (Implementation) -- 2026-12-12

The Maintainer decided: "Sure, keep the licensing exception". The licensing inventory keeps its existing test and guard treatment. The disposable probe shows why an exact guard would miss the header edit that the inventory checks.

The review finding on the session fixture is resolved by `d9e050863`. The Mac graph reran `tests/test_session_kernel.py` with Cairn Python 3.13.13 and recorded all 15 cases green in 35.23 seconds. The final preview of all 64 named files showed zero to refresh and no failures in that group. The protected checks keep their existing host and release triggers.

The median target was not met. The first-edit median stayed at four. The audit removed 52 whole-file declarations and added 135 where tests read those inputs. The final coverage notes record the existing limits on selection.
