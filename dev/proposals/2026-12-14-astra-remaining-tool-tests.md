# Trim repeated work in the remaining tool tests

**Author**: Astra and Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

I recommend combining checks that use the same result or setup and removing repeated cases. Across 41 files I count 83 fewer functions and 136 fewer cases if every proposed cut clears its review. Keep every test file, guard, host rule and independent control.

Start with the exact duplicates. For example, the scanner already checks the full set of findings on 38 inputs that other cases check again. For protected tests the table identifies candidates for Security Review. This proposal alone cannot authorize those cuts.

## Context

The five shared-tool plans moved code and updated tests. I looked for repeats elsewhere. I checked the inventory at `82fe5ea69`. The tests match `00fc06f63`. Of 165 tracked Python test modules under tests/, the plans name 16, including names without paths. Of the other 149, 79 explicitly guard tools or their template copies. I counted both dotted names and paths. I excluded the work of the five plans within mixed files too.

Three agents read the 1,510 test functions and methods in those 79 modules, including the parameter tables, in source or Python syntax-tree form. Their groups had 351, 540 and 619 functions. I checked the inventory, names and destination lines with Cairn Python 3.13.13. We read helpers and comments selectively. Some long setup strings were shortened in the syntax-tree view. I also checked the three broad template folder guards below. I could miss a connection a test never declares.

The bounded exclusions were tests/release/ (test_check_release_publication.py, test_portable_security_sweeps.py, test_security_check.py), tests/security/ (test_code_map.py, test_git_read.py, test_git_read_routes.py, test_prose_tools.py) and tests/ (test_doc_drift_tools.py, test_native_runners.py, test_security_leaf.py, test_security_stack.py, test_security_verification.py, test_session_contained.py, test_session_environment.py, test_session_handoff.py, test_session_lock.py). I also excluded the named support script tests/measurements.py.

## Proposal

Use the existing destinations at `82fe5ea69`. Move the stated checks intact. A destination may already exercise the path without checking every result. Keep separate commands when they test distinct behavior. An earlier failure in a merged test can hide a second failure until the first is fixed.

### Board, citations and repeated calls · 8 fewer cases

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

### Scanner and model selection · 50 fewer cases

| Source | Action and promise | Surviving check | Bug that could hide | Cases saved |
|---|---|---|---|---:|
| `tests/test_content_scan.py::TestHomoglyphConfusabilityAware::test_scientific_notation_does_not_flag` | Remove ten repetitions of SC-1 through SC-10. Each still requires no findings. | `tests/test_content_scan.py:1070` | A later corpus edit could silently drop a scientific symbol. | 10 |
| `tests/test_content_scan.py::TestHomoglyphConfusabilityAware::test_whole_script_greek_flags` | Remove the three Greek spellings repeated in WS-1 through WS-3. | `tests/test_content_scan.py:1070` | Keep all three, including symbol kappa and lunate sigma. Losing one could hide a missed lookalike. | 1 |
| `tests/test_content_scan.py::TestHomoglyphConfusabilityAware::test_whole_script_fullwidth_flags_above_the_floor` | Use WS-4 and WS-5 for both sides of the length rule. | `tests/test_content_scan.py:1070` | Losing the short control would hide overflagging. | 1 |
| `tests/test_content_scan.py::TestHomoglyphConfusabilityAware::test_spoofs_still_flag` | Drop only the first five inputs repeated in MX-1 through MX-5. Keep gamma and nu here. | `tests/test_content_scan.py:1070` | Those two substitutions could escape if the whole function went. | 5 |
| `tests/test_content_scan.py::TestNoLatinMultiScript::test_no_latin_multi_script_flags` | Use NL-1 through NL-12 and RX-3 with their original sources recorded. | `tests/test_content_scan.py:1070` | Losing RX-3 drops an outside reviewer’s example. | 13 |
| `tests/test_content_scan.py::TestHomoglyphDeclaredResiduals::test_declared_residuals_stay_open` | Move the Maintainer’s rationale and decision requirement to RS-1 through RS-4. Keep the four empty results. | `tests/test_content_scan.py:1070` | The reason for accepting these limits could be forgotten. | 4 |
| `tests/test_content_scan.py::TestUnicodeIgnorable::test_clean_prose_yields_neither_new_id` | Use IG-15. The same sentence must produce an empty set. | `tests/test_content_scan.py:1070` | Both unwanted findings still fail. A later change to that sentence loses the duplicate control. | 1 |
| `tests/test_content_scan.py::TestUnicodeIgnorable::test_variation_selector_flags_ignorable` | Keep exact singleton findings at U+FE0F in the table scan. | `tests/test_content_scan.py:664` | A membership check could hide an extra tag. | 1 |
| `tests/test_content_scan.py::TestUnicodeIgnorable::test_supplementary_variation_selector_is_ignorable_not_tag` | Require only the ignorable finding at U+E0100 in the same table. | `tests/test_content_scan.py:664` | A false tag could otherwise pass. | 1 |
| `tests/test_content_scan.py::TestUnicodeIgnorable::test_noncharacter_flags_ignorable` | Keep the exact finding and reserved-name placeholder at U+FDD0. | `tests/test_content_scan.py:678` | A missing diagnostic could otherwise pass. | 1 |
| `tests/test_model_selection_stub.py::TestParsedValuesAreScannedWhenYamlIsPresent::test_parsed_value_carrying_fill_me_fails` | Use the seven identical YAML rejection rows at line 552. Keep the escaped mapping key here. | `tests/test_model_selection_stub.py:725` | Parser state from the preceding plain read could hide a first-read fault. | 7 |
| `tests/test_model_selection_stub.py::TestInstallPath::test_stub_installed_on_scaffold` | Remove the repeated file check on the same fresh install. | `tests/test_model_selection_stub.py:131` | Missing stub still fails before the gate runs. | 1 |
| `tests/test_model_selection_stub.py::TestInstallPath::test_checker_installed_on_scaffold` | Move checker presence and byte comparison ahead of the gate. | `tests/test_model_selection_stub.py:131` | A stale checker could reject the stub for the right reason. | 1 |
| `tests/test_model_selection_stub.py::TestInteractiveCapture::test_full_noninteractive_scaffold_keeps_stub` | Move the explicit FILL ME assertion to the fresh install. | `tests/test_model_selection_stub.py:131` | An unrelated rejection could mask a missing placeholder. | 1 |
| `tests/test_model_selection_stub.py::TestNoticeOnEveryInstallPath::test_noninteractive_install_prints_notice` | Check the install notice in the captured output before upgrading. | `tests/test_model_selection_stub.py:907` | An upgrade notice could mask silence at install if output were pooled. | 1 |
| `tests/test_model_selection_stub.py::TestInteractiveCapture::test_interactive_install_fills_the_stub_without_overwriting_or_writing_through_a_link[fresh]` | Check the fresh session in the filled row before reinstalling. Keep the later check and byte comparison. | `tests/test_model_selection_stub.py:838` | Reinstall could repair a broken first result. | 1 |

### Board, prose, Meter and session · 28 fewer cases

| Source | Action and promise | Surviving check | Bug that could hide | Cases saved |
|---|---|---|---|---:|
| `tests/integration/test_link_check_exclusions.py::test_file_scheme_target_is_skipped` | Use the mixed document’s exact single relative finding. It already excludes the file URI. | `tests/integration/test_link_check_exclusions.py:406` | A fault confined to a document containing only a file URI could escape. | 1 |
| `tests/test_archive.py::test_an_archived_file_citing_the_moved_plan_stays_byte_for_byte` | Add the same frozen citation before committing the fixture. Check bytes and absence from the list of changed paths. | `tests/test_archive.py:367` | A rewrite of old records might otherwise go unnoticed. | 1 |
| `tests/test_archive.py::test_without_meter_costs_the_table_says_unknown` | Check the same archive without a Meter report for an unknown total and warning. | `tests/test_archive.py:367` | A silent zero could pass a move check. | 1 |
| `tests/test_board.py::test_next_keeps_heavy_work_without_plan_stopped` | Check the missing review obligation before adding it, with its own command and decision. | `tests/test_board.py:257` | An earlier failure can mask the transition to ready. | 1 |
| `tests/test_board.py::test_next_stops_heavy_source_with_conflicting_plan_review_obligation` | Replace the valid header with the conflicting one and keep the exact stop reason. | `tests/test_board.py:257` | A generic stop could otherwise conceal the wrong reason. | 1 |
| `tests/test_claim_check_module.py::TestLifecycleArchiveResolution::test_line_bounds_checked_against_archived_file_in_bounds` | Check lines five and six separately against the same five-line archive. | `tests/test_claim_check_module.py:533` | A failure on the valid line can mask the boundary refusal. | 1 |
| `tests/test_claim_check_module.py::test_bare_directory_path_is_still_accepted` | Keep separate scans for the bare directory and rejected node in one tree. | `tests/test_claim_check_module.py:388` | A first-call fault could escape on the second scan. This saves only a temporary directory. | 1 |
| `tests/test_documentation_plan_module.py::TestInstallPath::test_default_install_includes_module` | Move both file checks to the identical default install. | `tests/test_documentation_plan_module.py:108` | Reading the headings alone could miss a missing module. | 1 |
| `tests/test_intents.py::test_a_claim_on_a_file_not_yet_created_still_records` | Check the exact new path and success before releasing the claim on an uncreated file. | `tests/test_intents.py:180` | Release alone could clear a malformed claim. | 1 |
| `tests/test_intents.py::test_a_claim_stops_counting_as_active_after_seven_days` | Check present and absent entries from one listing. | `tests/test_intents.py:786` | A difference between consecutive listings could escape. | 0 |
| `tests/test_loop_fidelity_gate.py::TestDanglingRefGate::test_file_level_allow_marker_exempts` | Use the same file marker in the two-document check that flags only the other document. | `tests/test_loop_fidelity_gate.py:97` | A fault specific to the discarded reason text could escape. Keep inline and prefix cases. | 1 |
| `tests/test_meter_split.py::test_the_status_line_is_closed_when_the_package_is_missing` | Run the status command on the same missing package. Keep exit, collection and traceback checks. | `tests/test_meter_split.py:100` | Another command’s failure could mask the status result. | 1 |
| `tests/test_meter_split.py::test_a_launcher_imported_without_its_package_raises_instead_of_loading_nothing` | Import last from the same broken copy and require RuntimeError. Keep both command checks in fresh processes. | `tests/test_meter_split.py:100` | An earlier import could mask a missing package. | 1 |
| `tests/test_meter_split.py::test_plan_costs_is_a_public_call_of_the_launcher` | Check that plan_costs is callable on the launcher already loaded for comparison. | `tests/test_meter_split.py:93` | Package identity alone could hide a missing export. | 1 |
| `tests/test_meter.py::test_a_child_reply_is_tied_to_the_parent_step_when_both_carry_the_mapped_label` | Remove the repeated parent and child refreshes. The same label and step are already checked before retirement. | `tests/test_meter.py:574` | No new result passes. Keep the unmatched parent at line 566. | 1 |
| `tests/test_meter.py::test_a_repeat_refresh_does_not_count_the_same_log_twice` | Repeat the refresh after the Claude price comparison. Retain the one-event check. | `tests/test_meter.py:94` | Checking only the first export would miss double counting. | 1 |
| `tests/test_repo_root.py::test_dev_tools_place_returns_its_root` | Check the repository root as well as the tool directory on the installed path row. | `tests/test_repo_root.py:133` | A correct directory could mask a wrong parent. | 1 |
| `tests/test_repo_root.py::test_template_place_returns_its_root` | Check the repository root on the template path row too. | `tests/test_repo_root.py:133` | The deeper template path could resolve one level too high. | 1 |
| `tests/test_repo_root.py::test_tool_dir_follows_a_symlinked_tool_folder_to_the_real_place` | Check the resolved tool directory through the same linked folder. | `tests/test_repo_root.py:122` | Using the real path directly could hide a link error. | 1 |
| `tests/test_repo_root.py::test_tool_dir_refuses_an_unknown_place_and_a_root_without_agents` | Keep separate tool directory refusals for the unknown folder here and missing AGENTS at line 103. Keep the path diagnostic. | `tests/test_repo_root.py:112` | One exception could hide a missing second refusal if grouped. | 1 |
| `tests/test_session_launcher_security.py::test_stale_binding_is_not_rewritten` | Compare the original and final binding bytes in the plain-absent row using the same path and command. | `tests/test_session_launcher_security.py:488` | Correct fallback guidance alone could conceal a write. | 1 |
| `tests/test_session_launcher.py::test_session_start_ep4_fallback_without_handoff` | Use the same five-commit window, initial commit and warning checks in the false-marker case. | `tests/test_session_launcher.py:164` | A fault specific to a one-commit fallback with this window could escape. | 1 |
| `tests/test_session_launcher.py::test_session_start_skips_absent_intent_tool` | Check success and the absence of an intent error when listing proposals without the tool. | `tests/test_session_launcher.py:180` | An empty-tree-only warning could escape. | 1 |
| `tests/test_session_split.py::test_a_launcher_at_another_path_gets_its_own_package` | Keep both distinct package and lock objects before checking their folders on the two loaded launchers. | `tests/test_session_split.py:146` | Distinct paths alone could mask shared state. | 1 |
| `tests/test_skills_install.py::test_lockfile_records_skills_with_correct_cache_policy` | Check every verbatim command, Git reader and editable skill cache on the same fresh install. | `tests/test_skills_install.py:98` | File presence alone misses a bad cache policy. | 1 |
| `tests/test_skills_install.py::test_install_does_not_create_meter_consent_or_ledger` | Check all three absences on the install used for binding and ignore checks. | `tests/test_skills_install.py:131` | Correct ignore rules could hide unintended collection. | 1 |
| `tests/test_skills_self_heal.py::test_session_start_creates_regular_copy_and_leaves_ignore_bytes` | Check initial success, message, regular files, receipt schema and digest, copied content and ignore bytes before updating the source. | `tests/test_skills_self_heal.py:172` | Refresh could repair an incorrect initial copy. | 1 |
| `tests/test_status_vocabulary_advisory.py::TestTheBoardFlagsStatusesOutsideTheVocabulary::test_a_status_belonging_to_the_other_kind_is_unknown` | Put the two wrong-kind entries on the same board. Keep all five classifications and exact row and advisory counts. | `tests/test_status_vocabulary_advisory.py:116` | An error limited to a board with only wrong-kind entries could escape. | 1 |
| `tests/test_verify_counts.py::TestSnapshot::test_snapshot_is_not_remeasured` | Keep the measurement spy and zero calls on the successful dated snapshot. | `tests/test_verify_counts.py:555` | An error specific to the unparenthesized date could escape. | 1 |

### Graph, reference runs and release · 15 fewer cases

| Source | Action and promise | Surviving check | Bug that could hide | Cases saved |
|---|---|---|---|---:|
| `tests/contract/test_test_graph_roster.py::test_the_release_check_refuses_a_foreign_module_anywhere_in_the_graph_package` | Share the candidate mapping and valid load. Isolate each substitution. Keep roster, selector, foreign runner and uncommitted module refusals. | `tests/contract/test_test_graph_roster.py:503` | A substitution left active might cause a later refusal. The list form of the fixture goes away. | 1 |
| `tests/contract/test_test_graph_roster.py::test_every_cairn_test_file_is_in_exactly_one_tier` | Count the discovered files before classifying them and reuse that count. | `tests/contract/test_test_graph_roster.py:88` | A difference between two directory walks would escape. | 0 |
| `tests/release/test_test_graph_port.py::test_fresh_repository_creates_only_the_new_store` | Move all three store assertions immediately after the identical first run in a fresh repository. | `tests/release/test_test_graph_port.py:865` | A later run could repair storage and conceal the first result. | 1 |
| `tests/test_interpreted_rows.py::test_a_request_that_is_not_a_bundle_a_commit_a_hash_and_a_command_is_refused` | Run both malformed requests before the mismatched bundle in the same untouched repository. Keep exits 2, 2 and 3. | `tests/test_interpreted_rows.py:929` | A generic failure could mask a wrong refusal if exit checks were pooled. | 1 |
| `tests/test_release_members_components.py::test_comparator_refuses_stale_report` | Use the stale row and keep the stdout check. Preserve the stale empty report as a separate call in that row and retain malformed input. | `tests/test_release_members_components.py:127` | An empty report can fail for its contents. Keep the specific stale reason on valid XML. | 1 |
| `tests/test_release_members_components.py::test_file_field_naming_another_file_is_refused` | Check status 1 for the file disagreement. Keep both slash spellings on Windows in that row, once elsewhere. | `tests/test_release_members_components.py:127` | Dropping the Windows spelling could hide a path mismatch. | 1 |
| `tests/test_remote_tool.py::test_check_still_reports_the_last_run_after_a_1000_name_run` | Keep the truncated tail check. Then exercise the large log via the same command. Retain the size floor, zero exit and count of 1,000. | `tests/test_remote_tool.py:332` | Tail parsing alone misses a wrong command result. | 1 |
| `tests/test_test_graph_coupling.py::test_matlab_subclass_source_access` | Rely on the same report and path checks in the shared assertion at line 138. Keep shadow checks. | `tests/test_test_graph_coupling.py:327` | A later weakening of the shared assertion would lose both checks. | 0 |
| `tests/test_test_graph_coupling.py::test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot` | Drop the repeated check at line 695 already made at line 138. Keep language-specific messages. | `tests/test_test_graph_coupling.py:696` | A future helper edit could remove that check. | 0 |
| `tests/test_test_graph_matlab_reader.py::test_the_scanner_keeps_code_and_drops_only_comments` | Compute the original digest once. Keep both changed inputs and the independent blob comparison in each row. | `tests/test_test_graph_matlab_reader.py:183` | Repeated digest instability could escape. | 0 |
| `tests/test_test_graph_matlab_reader.py::test_guards_memo_isolates_sets_and_resets_when_added_changes` | Drop only the private dictionary layout checks at lines 384 and 385. Keep isolation, both modes, selection and keys through line 391. | `tests/test_test_graph_matlab_reader.py:373` | Unnecessary recomputation could escape. Incorrect results still fail. | 0 |
| `tests/test_test_graph_project_trust.py::test_result_key_contains_each_committed_program_sha256` | Use the returned second row for both comparisons after changing the IDs. | `tests/test_test_graph_project_trust.py:171` | An unstable repeat build could escape. Keep both digest checks. | 0 |
| `tests/unit/test_test_graph_select.py::test_select_picks_only_files_whose_key_changes[no-second-level]` | Drop the second wording of the same promise edit at line 839. Keep promise-edit here and its exact one-hop expectation at line 955. | `tests/unit/test_test_graph_select.py:900` | An error specific to the alternate wording could escape. The caller boundary still has an exact check. | 1 |
| `tests/unit/test_test_graph_select.py::test_select_picks_only_files_whose_key_changes` | Share one result for each of the eight overlapping edits. Keep all three key assertions and the exact route expectation. Preserve every other key case and the MATLAB input. | `tests/unit/test_test_graph_select.py:955` | Dropping an edit from either table must leave the other assertion active. Share only their intersection. | 8 |
| `tests/unit/test_test_graph_select.py::test_comment_and_blank_line_edits_leave_a_python_key_unchanged` | Reuse the unchanged broken input’s result at line 1049. | `tests/unit/test_test_graph_select.py:1045` | A nondeterministic second read could escape. | 0 |

### Installation, upgrades and network checks · 35 fewer cases

| Source | Action and promise | Surviving check | Bug that could hide | Cases saved |
|---|---|---|---|---:|
| `tests/test_api_access_security.py::test_c5_local_evidence_says_it_is_not_deployed_evidence` | Keep the local-only warning in both the human and child output already collected. | `tests/test_api_access_security.py:500` | One channel could still imply a deployed check. | 1 |
| `tests/test_api_access_security.py::test_a10_a_complete_engine_does_not_report_engine_incomplete` | Check absence of the incomplete warning on the same success. | `tests/test_api_access_security.py:349` | Exit zero alone misses a false warning. | 1 |
| `tests/test_api_access_security.py::test_b3_a_non_default_loopback_port_is_accepted` | Use the identical successful high-port control and keep its rationale. | `tests/test_api_access_security.py:349` | One fewer randomly assigned port could miss a port-specific fault. | 1 |
| `tests/test_check_cairn_content.py::TestContentComposition::test_no_content_scan_switch_disables` | Check disabled first, then enabled on the same injected text. Keep both calls. | `tests/test_check_cairn_content.py:255` | A prior finding could otherwise mask a disabled scanner. | 1 |
| `tests/test_generated_output_scan.py::TestGeneratedOutputScan::test_adversarial_injection_reaches_generated_agents_md` | Check AGENTS presence, verbatim text and direct scan before inspecting the tree from the same input. | `tests/test_generated_output_scan.py:103` | A different file could cause the tree finding. | 1 |
| `tests/test_installer_state_checks.py::TestLivingStatePartition::test_install_flags_living_state_records` | Retain every inclusion, exclusion and subset check on the fresh install before editing it. | `tests/test_installer_state_checks.py:3208` | Later writes could obscure an initially wrong flag. | 1 |
| `tests/test_installer_state_checks.py::TestDirtyTreeGuard::test_stage_advises_but_completes_on_dirty` | Check staged file and advisory immediately after staging. Drain output before applying. | `tests/test_installer_state_checks.py:3301` | An apply refusal could mask a missing stage warning. | 1 |
| `tests/test_lockfile_provenance.py::test_install_records_only_the_licenses_under_license_not_the_keywords` | Check raw JSON for MIT before the parsed read on the fresh install. | `tests/test_lockfile_provenance.py:118` | The parser could silently accept the wrong field. | 1 |
| `tests/test_lockfile_provenance.py::test_fresh_install_lockfile_carries_provenance` | Move fresh provenance checks before staging and compare both states. | `tests/test_lockfile_provenance.py:118` | Staging could repair a bad original record. | 1 |
| `tests/test_manifest.py::TestInstallManifest::test_manifest_sources_all_exist` | Check each source file on the same all-module manifest. Keep both paths in diagnostics. | `tests/test_manifest.py:62` | A complete destination list could hide a missing source. | 1 |
| `tests/test_onboarding_seed_roster.py::test_live_install_writes_a_clean_lockfile_under_agent_team_single` | Check lock presence, parsing and records on the same single-agent team install. | `tests/test_onboarding_seed_roster.py:371` | A correct slot could hide an empty lock. | 1 |
| `tests/test_onboarding_seed_roster.py::test_live_install_writes_a_clean_lockfile_under_concurrent_single_type` | Read the lock on the same concurrent single-type install. | `tests/test_onboarding_seed_roster.py:386` | A good board can hide malformed records. | 1 |
| `tests/test_onboarding_seed_roster.py::test_unconditional_collaborative_team_renders_every_seed` | Move all routes and negative markers to the collaborative team row. | `tests/test_onboarding_seed_roster.py:336` | A mapping wait alone misses leaked gated tasks. | 1 |
| `tests/test_onboarding_seed_roster.py::test_unselected_modules_have_no_tasks_or_inventory_rows` | Check both slot and inventory on the reflections-only install before board edits. | `tests/test_onboarding_seed_roster.py:154` | Later edits could hide leaked modules. | 1 |
| `tests/test_reference_scripts.py::TestMultiScriptModules::test_multi_script_module_installs_all_scripts` | Check all six fresh installs before deleting records in the matching upgrade rows. Keep the independent path table, bytes and lock checks. | `tests/test_reference_scripts.py:289` | An upgrade could conceal a broken original install. | 6 |
| `tests/test_reference_scripts.py::TestInstallPath::test_script_installed_verbatim` | Check module presence, script path and bytes before parsing the same installed checker. | `tests/test_reference_scripts.py:622` | A different valid script could pass the dependency check. | 1 |
| `tests/test_reference_scripts.py::TestExternalPathAllowance::test_genuine_broken_path_still_flags_under_allowance` | Run the ordinary broken-path check before creating the exempt case study on the same install. | `tests/test_reference_scripts.py:575` | Cached allowance state could affect the second call. Keep separate results. | 1 |
| `tests/test_security_capability_install.py::test_an_exact_modules_list_installs_both_capabilities` | Move both file checks into the matching two-module row. | `tests/test_security_capability_install.py:307` | Verification alone can miss omitted files. | 1 |
| `tests/test_security_capability_install.py::test_api_access_security_alone_installs_a_complete_group` | Keep each file and exact expected check list on the API-only row. | `tests/test_security_capability_install.py:307` | Unexpected hosting activation could escape. | 1 |
| `tests/test_security_capability_install.py::test_web_hosting_security_alone_installs_a_complete_group` | Keep each file and exact expected check list on the hosting-only row. | `tests/test_security_capability_install.py:307` | Unexpected API activation could escape. | 1 |
| `tests/test_security_capability_install.py::test_f5a_the_lockfile_record_key_set_is_exact_per_destination` | Keep exact per-record keys, literal policy membership and opt-outs on the same two-module lock. | `tests/test_security_capability_install.py:592` | A mapping alone misses a renamed policy. | 1 |
| `tests/test_security_net.py::test_live_transport_over_real_tls` | Use the trusted local connection. Keep observed and reported peer, literal loopback address, TLS, status and body. | `tests/test_security_net.py:1119` | A payload-specific fault could escape. Keep the observed peer to catch a fixed response. | 1 |
| `tests/test_security_net.py::test_a5_a_post_is_not_turned_into_a_get_by_a_redirect` | Remove the separate GET absence check when the exact list is POST only. | `tests/test_security_net.py:758` | No other method can pass that equality. | 0 |
| `tests/test_security_net.py::test_a2_every_declared_policy_refusal_fires_with_its_own_reason` | Use the same rows for count and reason checks. | `tests/test_security_net.py:1643` | An inconsistent second enumeration could escape. | 0 |
| `tests/test_web_hosting_security.py::test_a_fully_conformant_local_target_is_clean` | Keep human status, CLEAN and empty observations before the child request. | `tests/test_web_hosting_security.py:441` | The child could succeed despite false human findings. | 1 |
| `tests/unit/test_install_components.py::TestCreateDevTree::test_default_install_scaffolds_strategy_dirs` | Check both strategy directories on the same fresh tree. | `tests/unit/test_install_components.py:291` | One absent directory could hide behind a generic parent check. | 1 |
| `tests/unit/test_install_components.py::test_the_published_manifest_lists_no_activation_helper` | Reuse one default manifest. Retain nonempty, source and destination exclusions, GitHub comparison and trusted mapping. | `tests/unit/test_install_components.py:672` | An unstable repeat could escape. Checking destinations alone misses a source. | 1 |
| `tests/unit/test_install_components.py::test_onboarding_seeds_the_pinned_number_of_tasks` | Keep the exact count excluding module tasks on all three matching preset rows after seeding. Exempt only the unnamed preset. | `tests/unit/test_install_components.py:790` | A correct lock could hide extra tasks. | 3 |
| `tests/unit/test_upgrade_layout_and_modules.py::test_heal_layout_second_run_has_nothing_to_heal` | Repeat after checking token, contents and both hashes. Drain the first output beforehand. | `tests/unit/test_upgrade_layout_and_modules.py:216` | Earlier output could conceal a second unnecessary repair. | 1 |
| `tests/unit/test_upgrade_layout_and_modules.py::TestAdoptModule::test_adopt_required_token_absent_entirely_refuses_closed` | Check no audit file and unchanged parsed lock immediately after the same refusal, before the remedy. | `tests/unit/test_upgrade_layout_and_modules.py:1523` | A successful retry could erase a partial write. | 1 |

## Rationale

I count 101 recommendations. Of those, 88 reduce case count. The other 13 remove repeated work or an assertion only. In the first table every row saves one case except the default board calls, link opt-ins and single archive assertion. Of the 88 reductions, 83 absorb or remove whole functions and five trim parameter rows. Counts come from source, before host skips. I did not collect cases or measure elapsed time.

The largest exact overlap is in the scanner. We matched the text, newline, disabled URL option and expected findings for 38 scans across 35 cases against the 74-row table at `tests/test_content_scan.py:930`. Preserve that entire table, including provenance and overlapping rows. Separate copies of literals would no longer catch accidental edits to the table. Keep checks that exercise URL scanning. In the installed scripts, six fresh installs already precede the six simulated upgrades at `tests/test_reference_scripts.py:289`. Checking the original files there saves six more installations.

## Alternatives considered

Leaving everything keeps independent failure names. Broader cuts lose evidence. The session copy helper checks quiet absence, while `tests/test_skills_self_heal.py:159` discards both output streams. A false refusal could pass. The moved launcher checks at `tests/test_session_split.py:136` and `tests/test_meter_split.py:169` can detect broken patch forwarding across different packages. The encoder table check has a shipped reference in `templates/skills/_lib/_session/encoder.py:45`. Keep those checks. Keep the archive commit explanation too. A correct number with a misleading counting rule could pass a shorter wording check.

The three installed line checks still exercise installation. The direct check at `tests/test_claim_check_module.py:361` loads the source and checks dispatch around node citations. Keep both routes. The retired runner at `tests/test_installer_state_checks.py:2391` still tests preservation of local edits. The apparent duplicates at `tests/test_claim_check_module.py:99` share the short-prefix refusal at `dev/tools/_prose/claims.py:1189`, but dropping a row would cut a template refusal control. Keep all rows. Likewise, the non-array variants at `tests/integration/test_link_check_exclusions.py:236` distinguish false values that might be treated as missing configuration.

Graph preview at `tests/test_test_graph_store.py:764` reports the extra canary. The run at `tests/release/test_test_graph_port.py:1023` proves failure actually stops the target. Keep both. Selection at `tests/unit/test_test_graph_select.py:955` checks the exact files and line 900 checks which saved results have stale keys. Keep those two independent expectations even when they share the result of a calculation.

### Keep as is

Read each name as `test_<name>.py` under tests/ or its stated subfolder. I recommend no changes to these 38 of the 79 files.

* **contract/** — board_closeout_warning.
* **integration/** — claim_check_allow_config, deleted_tracked_markdown.
* **release/** — release_members_contract, scientific_starter, skills_upgrade, upgrade_module_additions, upgrade_side_door_parity.
* **security/** — git_interpreter_binding_portable.
* **unit/** — environment_canary.
* **Top level** — code_map_outline, compiled_runners, consumer, facade_loader_cleanup, fork_advisory, meter_config, meter_ledger, meter_readers, meter_report, meter_stages, native_marks_collection, package_loader, reference_cli, reference_graph_components, replacement_tools, security_audit_threshold, security_finding_confidentiality, security_marker, session_encoder, session_first_session, session_interpreter, session_kernel, session_skill_copies, skills_fanout, skills_security, test_graph_git_reads, test_graph_ignored_worktree, test_graph_store.

I kept the duplicate simulated failures at `tests/test_session_interpreter.py:390`, line 536 and line 572 because changing the named host variants would change the protected roster. Keep the separate digest, disclosure and scan results in skills_security so one failure cannot hide another. The three broader folder checks also stay. These are contract/test_cairn_prefix_links and the top-level module_roster and security_lint. They check Markdown, advertised modules and scan coverage respectively.

### Files outside the detailed read

I did not audit the 16 exclusions above, standalone verification scripts, or the following 67 modules beyond screening their guards. They do not directly name a tool or its Python twin. I use the same filename convention here.

* **contract/** — scientific_check_guidance_ships, stewardship_rules_ship, verification_boundaries, writing_rules_ship.
* **integration/** — check_cairn_counts.
* **release/** — first_session_report, forge_label_tool, gitattributes_install, install_time_onboarding, presets, profiles_smoke, quality_gate_cli, quality_gate_neutrality, quality_gate_order_independence, quality_gate_redundancy, quickstart_sequence, reference_model_graph, retire_wrapper, scaffold, scaffold_substrate, upgrade, upgrade_added_slots, upgrade_inventory_digests, upgrade_layout_migration, upgrade_lists_old_paths, upgrade_record_move_architecture, upgrade_removes_retired_files.
* **unit/** — merge_module, upgrade_components.
* **Top level** — broad_run_guard, config_module, core_dev_folders, default_security_stance, drift_surfacing, engine_copy_fallback_contained, hardening, install_report_slots, installer_advisory_checks, installer_macos_checks, inventory_digest_contract, issue_capture_bootstrap, module_board_offers, module_merge, module_merge_lockfile, notice_install, onboarding_slot_substitution, practice_modules, profile_grammar, python_floor, quality_gate_components, reference_build, release_tool_components, review_stance_in_shipped_files, review_sweep_ships, roster_finalization, rules_folder_offer, scaffold_loader_checks, scope_reduction_trap, session_start_drain_rules, skill_contract, skills_matrix, skills_onboarding, upgrade_edit_check_runs_no_project_programs, upgrade_lockfile_path_containment, upgrade_refuses_hostile_project_data, verify_integrity, verify_ref.

## Documentation / doctrine surface

The light proposal concerns tests only. No tool behavior, graph selection, storage, result acceptance, host mark, guard declaration or rule changes. The [protected surfaces rule](../rules/protected-surfaces.md) requires Security Review before a protected cut. This includes the scanner, installer, interpreter binding and security family. Keep protected rows unchanged unless that review covers them. The review of the five earlier plans covered their own changes only.

## Evidence / verification plan

I ran no tests for this audit. After a decision, compare the surviving inputs, assertions, named controls and guard lists with the originals. Respect any independently named check. After committing, use the test graph for affected files under the normal run limits and inspect its coverage report. Add no tests.

## Signals the change is wrong

Keep the original if a merge loses an input, route, refusal, negative control, scientific or data invariant, or if a consumer needs independent invocations.

## Review -- Claude (independent Proposal Reviewer, claude-opus-5-5) -- 2026-12-14

**Tier**: usual

The proposal's aim is right: the testing rule says not to keep separate input variations on one code branch, and most rows apply that rule. I checked three claims against `f8e4124b6`. First, `tests/test_archive.py:108` holds the whole substring that line 106 checks. Second, `tests/test_content_scan.py:930` is a 74-row table that `:1070` checks by exact set equality. Third, the scanner tests guard `_security/content/__init__.py`. All three hold. I ran no tests.

**Findings**

1. **Most of the saving needs a review that a light tier does not include.** `dev/rules/protected-surfaces.md:15` allows cuts to tests of the `_security/` package, the installer, the lockfile, the manifests and the security-family files (`tests/security_manifest.py:17`) only through a Security Review. A light tier has none, and only the Maintainer authorizes one (`dev/agent_collaboration.md:101`). By my count, at least 73 of the 136 cases are protected: the 38 scanner cases and all 35 in the installation section. The table marks none of them, so acceptance alone delivers about 63 cases. **Fix:** move the protected rows into a section of their own with their case count. Then state in the Decision summary the Decision you need: authorize one Security Review over those rows, or drop them.
2. **Thirteen rows reduce no test count.** Each one edits a test and accepts that one failure can now hide another, but no time saving is measured (Rationale: "I did not collect cases or measure elapsed time"). **Fix:** drop the rows whose "Cases saved" is 0, or name what each one saves.
3. **One row edits a test the rules name.** The shared-result row couples the key-case table (`tests/unit/test_test_graph_select.py:900`) to `test_each_selection_route_selects_exactly_its_tests` (`:955`), which `protected-surfaces.md:9` names. The expected selections stay the same, so no rule is broken. **Fix:** say so in the row, so the Decision covers it knowingly.
4. **Length.** The proposal runs 4,696 words, against about 1,000 in `dev/proposals/_template.md:7`. The tables are the implementation record and belong there. **Fix:** cut the Context, Alternatives and keep-as-is prose to what a reader needs to decide.

**Foundations**

1. **Should this happen as framed?** Yes, for the unprotected rows.
2. **How does it fit the project?** It applies `dev/agent_collaboration.md:151`. It leaves alone the five service plans' files.
3. **Best alternative.** Take only the unprotected rows now, and bring the protected rows to a separate Security Review.
4. **What would show it wrong.** A merged row that loses an input or control that the original test checked.
