# Plan 2: Install and upgrade tests for development and release

**Source proposal**: [2026-12-12 release and development test sets](../proposals/archive/2026-12-12-claude-release-and-development-test-sets.md)
**Status**: ready-to-implement
**Plan review**: required(Internal)
**Proposal costs**: omit
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

## Build summary

Keep full install and upgrade workflows in the release set and check their individual steps during ordinary development.

Proposed paths:
- `tests/release/`
- `tests/unit/test_install_components.py`
- `tests/unit/test_upgrade_components.py`
- `tests/test_inventory_digest_contract.py`
- `tests/test_scaffold_loader_checks.py`
- `tests/test_installer_advisory_checks.py`
- `tests/test_installer_state_checks.py`
- `tests/test_installer_macos_checks.py`
- `tests/_upgrade_fixture.py`

## What exists

Plan 1 owns the release folder and its first roster check. The selector and ordinary runner now use the same release-only roster. Plan 3 moves the nine existing release-only files and adds the reverse check. All three serve board Step 11. Run the development checks together before moving their originals, then check the named release set.

At `3be5aea2e`, matching `pyproject.toml` tier patterns in order and reading the first matching tier produces the 22 source stems below, all directly under `tests/`. Parsing their source counts 489 test definitions before parametrization. The last recorded passes in the Mac graph total 1,904.5 seconds, including 1,031.8 seconds for `test_upgrade.py`. These are historical wall times. The development files' cost is measured after the split.

| Existing certification hosts | Exact release roster patterns |
|---|---|
| Mac, Linux and Windows (17, by recorded Mac cost) | `test_upgrade`, `test_upgrade_module_additions`, `test_upgrade_removes_retired_files`, `test_upgrade_layout_migration`, `test_upgrade_lists_old_paths`, `test_install_time_onboarding`, `test_upgrade_added_slots`, `test_upgrade_record_move_architecture`, `test_scaffold`, `test_forge_label_tool`, `test_upgrade_side_door_parity`, `test_gitattributes_install`, `test_skills_upgrade`, `test_scientific_starter`, `test_quickstart_sequence`, `test_finalize_retired_living_state`, `test_scaffold_substrate` |
| Mac only (5) | `test_first_session_report`, `test_presets`, `test_profiles_smoke`, `test_retire_wrapper`, `test_upgrade_inventory_digests` |

Expand the all-host release-only group from Plan 1 to cover both products, and add one Mac-only group. Remove the five old Mac patterns from `system_independent` in the same commit that adds them to `release_only`. Use exact stem patterns. Use the existing contract pattern for the digest checks and add exact tier patterns for genuinely new files. Preserve the current skip rules for the relocated protected workflow checks. Some use non-native skips and moving them into the no-skip security tier would change certification. Give separated checks the same applicable hosts as their originals, including native variants, and list the new Mac-only digest contract in `system_independent`. If one new file combines tests with different host sets, use separate homes or keep all the originally applicable hosts without reducing any case's coverage.

**Reusable setup.** Keep `tests/_repo_root.py` for lookup from either directory, `tests/_release_tags.py` for tagged inventory data, and `tests/_windows_programs.py` for portable link setup. `tests/test_upgrade_lockfile_path_containment.py` already shares its isolated project and lock helpers with `tests/test_upgrade_refuses_hostile_project_data.py`. Reuse that setup where the protection needs a complete staged tree. For focused non-security cases build only the lock records, template files, profile or Git state the entry needs. `tests/unit/test_merge_module.py`, `tests/test_profile_grammar.py` and `tests/test_verify_integrity.py` are existing homes for the relevant parser, merge and verification checks.

Put remaining focused install and upgrade checks in `tests/unit/test_install_components.py` and `tests/unit/test_upgrade_components.py`. Keep tagged inventory in `tests/test_inventory_digest_contract.py` and the isolated loader checks in `tests/test_scaffold_loader_checks.py`. Group the other protected single-step checks by subject in `tests/test_installer_advisory_checks.py` and `tests/test_installer_state_checks.py`. Keep focused first-session, preset and retired-wrapper checks on the Mac in `tests/test_installer_macos_checks.py`.

**Planned symbols.** No new product symbol or entry point.

| Symbol | Job |
|---|---|
| `tests/_upgrade_fixture.py` | Test-only home for existing helpers genuinely needed in two files. Candidates are `_install_from_tag`, `_pinned_checkout`, `_apply_layout_migration`, `_upgrade`, `_lock_payload` and `_commit_all` from `test_upgrade.py`. Keep each helper with its sole caller when sharing is unnecessary, and do not import a release test module from development. |

## The work

1. **Read and record.** Start with `test_upgrade.py`, then the other files over a minute in roster order, then the rest. Record every source node in the closeout grouped by source file, with its release destination or development destination and the outward assertion carried over. Keep true workflows through the normal public command, such as a tagged upgrade preserving a local slot and a stage followed by apply checking the result and its lock. Move single-step checks to the step's existing public entry in process, such as `read_lockfile`, `classify_verbatim`, `load_config`, `expand_preset`, the merge entry points or `cmd_upgrade` with minimal state for one verb. Use the existing public command in process when a step has no narrower public route. Retain a subprocess when import isolation, actual CLI dispatch, encoding or a native check is the behavior. Keep every protected assertion and any needed process boundary. Cite the applicable Verification clause for any proposed removal and obtain the required review before cutting a protected check.

2. **Keep the exact roster without padding it.** `test_upgrade_inventory_digests.py` currently has three direct checks and no installer workflow. Move all three together to the Mac-only development contract file and repoint the explicit tagged comparison in `dev/release/RELEASE_PROCESS.md` to that file. Rehouse the existing `test_upgrade_from_0101_refreshes_only_shipped_inventory_entries` workflow from `test_upgrade.py` in the old inventory stem under `tests/release/`. Share the existing tagged-install setup only if both files call it. Keep the full subprocess smoke for the shipped profile examples in `test_profiles_smoke.py`; direct preset and output-format assertions belong with development config tests. If the read leaves another stem with zero release workflows, bring that discrepancy to the Maintainer for a scope decision before adding a roster entry.

3. **Keep protected checks active in development.** The security-tier files `test_upgrade_refuses_hostile_project_data`, `test_upgrade_lockfile_path_containment` and `test_upgrade_edit_check_runs_no_project_programs` stay where they are, as do independent security membership, triggers and skip rules. Keep the loader and scan-target checks from `test_scaffold_substrate.py` in the development loader-check file, with the unrelated-working-directory install left in release. Keep the guarded old-path read in development and repoint its named guard in `install/_scaffold/SECURITY_MUTATIONS.md`; keep the full CLI advisory across release targets in the release file. In `test_upgrade.py` and `test_upgrade_removes_retired_files.py`, preserve protected refusal, no-write, cleanup and recovery assertions, and every applicable `native` decorator and variant, in the development installer-check file when focused. Apply the same check to the skill-copy, starter, wrapper, profile and install cases. Check `install/SAFETY.md`, `SECURITY_MUTATIONS.md`, release docs and shipped guard references before moving. A proposed reduction in a protected check, its host reach or its independent trigger needs the Security Review required by `protected-surfaces.md`. Stop for reassessment if the split needs such a cut. No production change is in this plan.

4. **Mark after proof.** Commit the development checks and record their grouped pass before moving the original files and deleting the relocated originals. In the move commit update `pyproject.toml`, the two named standing references, current invocation examples in the moved modules and affected active plans. Coordinate the old-path update with Step 13 (test-selection audit) and the `test_scaffold.py` Code Map reference with its active plan owner. Preserve historical records. Neither current portable secret-scan policy names a Plan 2 source file at the inspected snapshot. Recheck both policies before the move and run the portable sweep if the change moves or shortens a file its working-tree policy names.

**Doctrine surface.** Exact replacement of paths in the release procedure and the installer security inventory preserves their current requirements. Plan 1 owns the test-set rule. Doc tiers are `dev/` and the installer safety reference.

## Scope check

This is the installer portion of the accepted Step 11 proposal. The two host sets and previously required security coverage carry over. The outside-folder refusal and the nine previously release-only files remain with Plan 3. The protected checks move or stay with their assertions and triggers intact. A change to those checks or an absent required check returns to the Maintainer.

## Shown working

- Use `python -B dev/tools/test_graph.py run --preview --files <paths>`, then run the committed development files as one named Step 11 batch before marking their former files. Include the existing homes changed by the read. Save the paths, host, interpreter, results and test times. Include environment admission files the preview requires. The Maintainer requested grouped runs by step and allows justified counts above ten. Record the exact selected paths and host before launch and apply the named-run limit with `--maintainer-approved N` when it applies. Keep independent native security work on its standing hosts and use the cross-platform graph where needed. Avoid separate permanent runs for each edit or file.
- In a disposable worktree, demonstrate one plausible fault per development rewrite chunk, as required by the accepted Response. For example, stop applying a normal preset override or lose local slot text in a merge. Record which moved check fails, which assertion fails and the focused temporary command. The committed graph run supplies the passing result. Discard the fault and its temporary check.
- `roster check`, `roster release-only --host mac|linux|windows` and `roster cert-files --host mac|linux|windows` show the exact membership. Check the five removals from `system_independent` and their Mac-only replacement membership. Compare native decorators and protected-case host reach against the source nodes.
- Run `coverage BASE HEAD` at handoff and resolve incomplete comparisons. Run `coverage --current` for the inventory, then use `lookup <owner>` to name an explicit development guard for each release-guarded source file. Exclude all release-only paths as well as the originals about to move. The current inventory counts guards from both sets. Close any missing development guard before marking. Use `select` against real, isolated edits to a guarded installer definition and a shipped template to show routine selection finds the development protection and yields no release-only file.
- Group the explicitly named Mac release tests with the Step 11 release-set proof. Include the surviving tagged inventory workflow and separately record that the development digest check actually compared the tagged history. Confirm the approved full Step 11 Mac release-set demonstration in the final plan. Native cut certification still checks the release set on all listed hosts. The final 32 Mac release paths fit within the existing release launch limit of 40 files. Run the standing prose checks for the changed references and report historical versus new development timing.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- GPT-6.1 Terra (independent Reviewer) -- 2026-12-12

I found no actionable gap in the plan. It retains the original host reach and protected assertions, places focused checks in development before moving their originals, and reserves whole-product checks for the release set. The grouped Step 11 runs and named release proof do not call for a full graph update.

I read plan commit `b5595862d80078344b1d5075cb0bc3078da51774`, the accepted proposal, the roster, applicable testing and protected-surface rules, and examples from the upgrade and protected test files. I checked the preparation inventories as proposals, not as proof that the rewritten tests work. I repeated the plan's search for shared lock and merge fixtures and searched the shared test helpers: the containment file has reusable lock helpers, and `test_merge_module.py` has merge checks but is Mac-only. The plan preserves the wider host reach when choosing a home. I did not run the rewritten tests: they do not exist yet. Their assertions, native variants, selected guards and actual timings remain to be verified during implementation.

**Foundations:**

1. **What exists?** The containment and merge tests supply reusable fixtures and checks; the current roster assigns different hosts to some potential homes.
2. **Is the arc complete?** The plan records each source case, preserves security triggers, checks development guards, and measures the grouped development and release runs. The case-by-case equivalence still needs implementation evidence.
3. **Is there a simpler set of changes, including fewer tests?** Reuse existing homes where their host coverage permits, and retain only shared helpers needed by multiple files, as the plan directs.

## Response -- Codex (Implementation) -- 2026-12-12

The review found no actionable gap. I confirmed the existing merge test's Mac-only placement and kept the proposed all-host merge checks in their own development file. I named one Mac-only location for the focused first-session, preset and retired-wrapper checks. The grouped development run and case-by-case comparison will supply the evidence the reviewer identified.
