# Trim repeated work in the remaining tool tests

**Author**: Astra (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

Merge eight test functions into existing cases across the tool suite and remove repeated calls and one redundant archive assertion. Keep every test file and guard.

## Context

I used commit `00fc06f63`. I excluded the five December 14 bounded plans' work and the 16 test modules they name, including names given without paths. I parsed the remaining 149 tracked Python test modules under tests/ with Python's syntax tree reader. I found 79 with explicit Guards entries for dev/tools/ or template copies, counting dotted and path forms. I compared repeated setup statements and screened private accesses. A command in a docstring alone does not count as a guard.

I read the proposed cases and their destinations in detail. I also traced selected bodies in the keep list marked †, including parameter rows and cross-file overlaps. I screened the other files by source analysis only. I did not read every body in any large file or audit standalone verification scripts. I found no unexamined file in the explicit guard inventory. Undeclared dependencies could be missing.

The bounded exclusions were tests/release/ (test_check_release_publication.py, test_portable_security_sweeps.py, test_security_check.py), tests/security/ (test_code_map.py, test_git_read.py, test_git_read_routes.py, test_prose_tools.py) and tests/ (test_doc_drift_tools.py, test_native_runners.py, test_security_leaf.py, test_security_stack.py, test_security_verification.py, test_session_contained.py, test_session_environment.py, test_session_handoff.py, test_session_lock.py). I also excluded the named support script tests/measurements.py.

## Proposal

Each destination is an existing test at the cited revision. For a merge, move the stated assertions intact. The destination alone does not yet check those facts.

| Source | Action and promise | Surviving check | Bug that could hide |
|---|---|---|---|
| `tests/test_board.py::test_the_summary_sentence_is_in_the_data_form` | Merge both ID-to-summary comparisons into the default JSON schema test. | `tests/test_board.py:324` uses the same tree and command. | Swapped summaries pass a keys-only check. Keep both exact fixture values. |
| `tests/test_board.py::test_archived_artifacts_are_listed_only_when_asked` | Merge only the two default calls. Move both excluded IDs to plain output and the no-archived-row check to JSON. Keep both explicit archive calls here. | `tests/test_board.py:91` and `tests/test_board.py:324` | A correct row count can mask an archived substitution. Retain the ID and flag checks independently. |
| `tests/test_board.py::test_release_rows_are_read_only_even_for_an_accepted_unclaimed_plan` | Merge the item assertions into release JSON and the single not-drain count into plain output. Both destinations use the identical v0.8 section. | `tests/test_board.py:532` and `tests/test_board.py:458` | The right schema could still offer a move. Retain eligibility, reason, role, move, full path and absence of claim_check. |
| `tests/test_claim_check_module.py::TestClaimCheckAllowDirective::test_no_directive_behaviour_unchanged` | Move count and path-kind assertions to the missing lockfile check. Both pass the same unexempted token to check_text. | `tests/test_claim_check_module.py:312` checks the token. The scanner extracts it at `dev/tools/_prose/claims.py:1339`. | A different flag kind would otherwise pass. A bug specific to the introductory word “see” could escape. Neither prefix is a directive. |
| `tests/test_claim_check_module.py::TestClaimCheckAllowDirective::test_default_exempt_runtime_path_does_not_hard_flag` | Merge the absent intents log citation and its absence assertion into the other exact machine-state paths on the same synthetic tree. | `tests/test_claim_check_module.py:283` | A missing exemption would still flag. A fault affecting only a lone citation could escape. Keep both backup suffix controls at line 304. |
| `tests/test_reference_scripts.py::TestLineBoundsChecking::test_out_of_bounds_line_citation_flags` | Run the same line-100 check on the installed three-line sample after the valid line-2 check, rewriting the document and keeping separate results. | `tests/test_reference_scripts.py:540` | A prior read could mask a first-call fault. Keep the specific line-bounds flag check. |
| `tests/test_reference_scripts.py::TestLineBoundsChecking::test_missing_file_line_citation_flags` | Use the same installation for the missing target. Keep its separate document read and line-bounds check before creating the sample. | `tests/test_reference_scripts.py:540` | A stale failure could mask the other error. Put the valid result between the two failures so reuse of the previous result fails. |
| `tests/test_meter.py::test_a_project_with_a_price_file_is_weighted_by_it` | Merge the project ratio version comparison into the Claude case of the single-provider test, using its first export. | `tests/test_meter.py:94` with the Claude inputs at `tests/test_meter.py:85` | Correct event counts can hide the wrong price version. Keep the comparison against the source file, before any repeat refresh. |
| `tests/integration/test_link_check_exclusions.py::test_root_anchored_does_not_over_exclude_nested_modules` | Merge all three inclusion assertions into the default exclusion test using its existing result. | `tests/integration/test_link_check_exclusions.py:365` | A filter dropping everything would satisfy exclusions. Keep the nested modules, docs and root files as positive controls. |
| `tests/integration/test_link_check_exclusions.py::test_include_opt_ins_re_include` | Share the modules-only result between the inclusion and isolation assertions. Keep the separate Cairn opt-in. | `tests/integration/test_link_check_exclusions.py:382` with the check at line 385 | One option might enable both folders. Preserve the negative check on that same result. |
| `tests/test_archive.py::test_a_ready_plan_is_moved_marked_archived_and_gets_its_cost_table` | Remove only line 106, the isolated turnaround label check. | `tests/test_archive.py:108` contains the entire same substring in the required header. | No additional output can pass. A missing or moved label still fails. |

## Rationale

I count eight fewer functions and eight fewer cases by source inspection. Each absorbed function is unparameterized. The board loses two, claims two, installed scripts two, Meter one and links one. I did not run collection or measure time. Host skips still apply.

Separately, the table saves five board processes and two Git fixtures (`tests/test_board.py:71`, `tests/test_board.py:81`), two claims scans, two installations (`tests/test_reference_scripts.py:536`), two Meter refreshes (`tests/test_meter.py:337`, `tests/meter_support.py:173`) and four filter calls (`tests/integration/test_link_check_exclusions.py:361`). Installed check_file reads the document anew at `dev/tools/_prose/claims.py:1630`. Merging can hide a second failure until the first is fixed.

## Alternatives considered

Leaving everything keeps independent failure names. Broader cuts lose evidence. The session copy helper checks quiet absence, while `tests/test_skills_self_heal.py:159` discards both output streams. A false refusal could pass. The moved launcher checks at `tests/test_session_split.py:136` and `tests/test_meter_split.py:169` can detect broken patch forwarding across different packages. The encoder table check has a shipped reference in `templates/skills/_lib/_session/encoder.py:45`. Keep those checks. Keep the archive commit explanation too. A correct number with a misleading counting rule could pass a shorter wording check.

The three installed line checks still exercise installation. The direct check at `tests/test_claim_check_module.py:361` loads the source and checks dispatch around node citations. Keep both routes. The retired runner at `tests/test_installer_state_checks.py:2391` still tests preservation of local edits. The apparent duplicates at `tests/test_claim_check_module.py:99` share the short-prefix refusal at `dev/tools/_prose/claims.py:1189`, but dropping a row would cut a template refusal control. Keep all rows. Likewise, the non-array variants at `tests/integration/test_link_check_exclusions.py:236` distinguish false values that might be treated as missing configuration.

Graph preview at `tests/test_test_graph_store.py:764` reports the extra canary separately. The run at `tests/release/test_test_graph_port.py:1023` proves failure actually stops the target. The same edits at `tests/unit/test_test_graph_select.py:900` and `tests/unit/test_test_graph_select.py:955` check different things. A saved result could become stale without changing selection, or both could agree on the wrong files. Keep both.

### Keep as is

Read each name as `test_<name>.py` under tests/ or its stated subfolder. This includes mixed files where bounded work remains outside this proposal.

* **contract/** — board_closeout_warning†, test_graph_roster. Preserve bounded warnings and host membership.
* **integration/** — claim_check_allow_config, deleted_tracked_markdown. Preserve configured exceptions and deleted input handling.
* **release/** — release_members_contract, scientific_starter, skills_upgrade, test_graph_port†, upgrade_module_additions, upgrade_side_door_parity. Installed workflows and release evidence can fail independently.
* **security/** — git_interpreter_binding_portable. Preserve interpreter trust controls.
* **unit/** — environment_canary, install_components, test_graph_select†, upgrade_layout_and_modules†. Preserve environment, selection and both module adoption orders.
* **Top level, graph and reference results** — compiled_runners, interpreted_rows†, native_marks_collection, reference_cli, reference_graph_components, release_members_components, test_graph_coupling, test_graph_git_reads, test_graph_ignored_worktree, test_graph_matlab_reader, test_graph_project_trust, test_graph_store†. Preserve language, host, selection and evidence boundaries.
* **Top level, protected checks** — api_access_security, check_cairn_content†, consumer, content_scan, generated_output_scan, installer_state_checks†, lockfile_provenance, manifest, security_audit_threshold, security_capability_install, security_finding_confidentiality, security_marker, security_net†, web_hosting_security. Preserve trust, refusal and disclosure checks.
* **Top level, Meter** — meter_config, meter_ledger†, meter_readers†, meter_report†, meter_split†, meter_stages†. Preserve provider attribution, lock, reporting and launch contracts.
* **Top level, session and skills** — facade_loader_cleanup†, model_selection_stub†, package_loader, repo_root†, session_encoder†, session_first_session, session_interpreter, session_kernel, session_launcher, session_launcher_security, session_skill_copies†, session_split†, skills_fanout†, skills_install, skills_security, skills_self_heal†. Keep distinct loading, installation, copy ownership and startup behavior.
* **Top level, other tools** — code_map_outline†, documentation_plan_module, fork_advisory, intents, loop_fidelity_gate, onboarding_seed_roster, remote_tool†, replacement_tools†, status_vocabulary_advisory†, verify_counts†. Preserve independent command modes, diagnostics and measurement controls. For example, the table comparison at `tests/test_replacement_tools.py:83` checks empty fields and templates absent from the board subprocess fixture.

## Documentation / doctrine surface

Only this deliberation record and, if accepted, the six named test files. No rule, shipped source, file selection, saving, approval, acceptance, host mark or guard changes. Light fits because each protected check keeps its substantive inputs and assertions.

## Evidence / verification plan

I ran no permanent tests. After acceptance, compare the moved assertions and unchanged guard lists against the table. Check the six committed files once through the test graph and inspect the handoff coverage report. No new tests.

## Signals the change is wrong

Keep the original if a merge loses an input, route, refusal, negative control, scientific or data invariant, or if a consumer needs independent invocations.
