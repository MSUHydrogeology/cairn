# Reuse identical results in the remaining tool tests

**Author**: Astra (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

Reuse the same board, Meter and link filter results for related assertions and remove one redundant archive assertion. Keep every test file and guard.

## Context

I used commit `00fc06f63`. I excluded the five December 14 bounded plans' work and the 16 test modules they name, including names given without paths. I parsed the remaining 149 tracked Python test modules under tests/ with Python's syntax tree reader. I found 79 with explicit Guards entries for dev/tools/ or template copies, counting dotted and path forms. I compared repeated setup statements and screened private accesses. A command in a docstring alone does not count as a guard.

I read the candidate bodies and compared their inputs, assertions and callers. I did not read every body in the keep list below. That list records the files screened without a full manual read. I did not audit standalone verification scripts or infer coverage from undeclared dependencies.

## Proposal

Each destination is an existing test at the cited revision. For a merge, move the stated assertions intact. The destination alone does not yet check those facts.

| Source | Action and promise | Surviving check | Bug that could hide |
|---|---|---|---|
| `tests/test_board.py::test_the_summary_sentence_is_in_the_data_form` | Merge both ID-to-summary comparisons into the default JSON schema test. | `tests/test_board.py:324` uses the same tree and command. | Swapped summaries pass a keys-only check. Keep both exact fixture values. |
| `tests/test_board.py::test_archived_artifacts_are_listed_only_when_asked` | Merge only the two default calls. Move both excluded IDs to plain output and the no-archived-row check to JSON. Keep both explicit archive calls here. | `tests/test_board.py:91` and `tests/test_board.py:324` | A correct row count can mask an archived substitution. Retain the ID and flag checks independently. |
| `tests/test_meter.py::test_a_project_with_a_price_file_is_weighted_by_it` | Merge the project ratio version comparison into the Claude case of the single-provider test, using its first export. | `tests/test_meter.py:94` with the Claude inputs at `tests/test_meter.py:85` | Correct event counts can hide the wrong price version. Keep the comparison against the source file, before any repeat refresh. |
| `tests/integration/test_link_check_exclusions.py::test_root_anchored_does_not_over_exclude_nested_modules` | Merge all three inclusion assertions into the default exclusion test using its existing result. | `tests/integration/test_link_check_exclusions.py:365` | A filter dropping everything would satisfy exclusions. Keep the nested modules, docs and root files as positive controls. |
| `tests/integration/test_link_check_exclusions.py::test_include_opt_ins_re_include` | Share the modules-only result between the inclusion and isolation assertions. Keep the separate Cairn opt-in. | `tests/integration/test_link_check_exclusions.py:382` with the check at line 385 | One option might enable both folders. Preserve the negative check on that same result. |
| `tests/test_archive.py::test_a_ready_plan_is_moved_marked_archived_and_gets_its_cost_table` | Remove only line 106, the isolated turnaround label check. | `tests/test_archive.py:108` contains the entire same substring in the required header. | No additional output can pass. A missing or moved label still fails. |

## Rationale

The board fixture initializes and commits a Git tree per test and starts a process per call (`tests/test_board.py:71`, `tests/test_board.py:81`). The first two rows avoid one fixture and three processes for the same output. Meter's pricing helper at `tests/test_meter.py:337` stages the same session and step and performs the same two refreshes (`tests/meter_support.py:173`). I did not measure elapsed time. Merging can hide a second failure until the first is fixed. Keep separate assertions so the failing fact remains visible.

## Alternatives considered

Leaving everything keeps independent failure names. Broader cuts lose evidence. The session copy helper checks quiet absence, while `tests/test_skills_self_heal.py:159` discards both output streams. A false refusal could pass. The moved launcher checks at `tests/test_session_split.py:136` and `tests/test_meter_split.py:169` can detect broken patch forwarding across different packages. The encoder table check has a shipped reference in `templates/skills/_lib/_session/encoder.py:45`. Keep those checks. Keep the archive commit explanation too. A correct number with a misleading counting rule could pass a shorter wording check.

### Keep as is

Read each name as `test_<name>.py` under tests/ or its stated subfolder. This includes mixed files where bounded work remains outside this proposal.

* **contract/** — board_closeout_warning, test_graph_roster.
* **integration/** — claim_check_allow_config, deleted_tracked_markdown.
* **release/** — release_members_contract, scientific_starter, skills_upgrade, test_graph_port, upgrade_module_additions, upgrade_side_door_parity.
* **security/** — git_interpreter_binding_portable.
* **unit/** — environment_canary, install_components, test_graph_select, upgrade_layout_and_modules.
* **Top level** — api_access_security, check_cairn_content, claim_check_module, code_map_outline, compiled_runners, consumer, content_scan, documentation_plan_module, facade_loader_cleanup, fork_advisory, generated_output_scan, installer_state_checks, intents, interpreted_rows, lockfile_provenance, loop_fidelity_gate, manifest, meter_config, meter_ledger, meter_readers, meter_report, meter_split, meter_stages, model_selection_stub, native_marks_collection, onboarding_seed_roster, package_loader, reference_cli, reference_graph_components, reference_scripts, release_members_components, remote_tool, replacement_tools, repo_root, security_audit_threshold, security_capability_install, security_finding_confidentiality, security_marker, security_net, session_encoder, session_first_session, session_interpreter, session_kernel, session_launcher, session_launcher_security, session_skill_copies, session_split, skills_fanout, skills_install, skills_security, skills_self_heal, status_vocabulary_advisory, test_graph_coupling, test_graph_git_reads, test_graph_ignored_worktree, test_graph_matlab_reader, test_graph_project_trust, test_graph_store, verify_counts, web_hosting_security.

## Documentation / doctrine surface

Only this deliberation record and, if accepted, the four named test files. No rule, shipped source, test selection, saving, approval, acceptance, host mark or guard changes. Light fits because every protected check keeps its inputs and assertions.

## Evidence / verification plan

I ran no permanent tests. After acceptance, compare the moved assertions and unchanged guard lists against the table. Check the four committed files once through the test graph and inspect the handoff coverage report. No new tests.

## Signals the change is wrong

Keep the original if a merge loses an input, route, refusal, negative control, scientific or data invariant, or if a consumer needs independent invocations.
