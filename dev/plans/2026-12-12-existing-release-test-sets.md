# Plan 3: Place the existing release tests together

**Source proposal**: [2026-12-12 release and development test sets](../proposals/archive/2026-12-12-claude-release-and-development-test-sets.md)
**Status**: implementing
**Plan review**: required(Internal)
**Proposal costs**: omit
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

## Build summary

Move the nine existing release files into the release folder, keep focused checks in development, and finish the roster rule.

## What exists

The release roster already matches these nine stems. Their original files have 218 test definitions before parametrization. Most run only on the Mac. The strict security check also runs on Windows, and the portable sweep runs on all three hosts. The reference verifier runs its existing full workflow on the Mac with local runtime conditions for optional translations.

| Existing certification hosts | Release files by stem |
| --- | --- |
| Mac | `test_reference_model_graph`, `test_quality_gate_cli`, `test_quality_gate_order_independence`, `test_quality_gate_redundancy`, `test_quality_gate_neutrality`, `test_check_release_publication`, `test_release_members_contract` |
| Mac and Windows | `test_security_check` |
| Mac, Linux and Windows | `test_portable_security_sweeps` |

`tests/security_manifest.py` lists the required security families by basename. `dev/release/check_release_test_members.py` turns those names into exact required paths. The checker and `tests/test_security_marker.py` provide an independent membership check alongside the graph and the reviewed release policy. Keep that independent check and move its two expected locations by identity.

**Planned symbols.**

| Symbol | Job |
| --- | --- |
| `release_only_problems` | Extend the existing roster rule. When a project uses the release folder, flag a release-only test outside it. A project without the folder can keep its current roster layout. |
| `required_files` | Keep the existing manifest and explicit configuration routes. Update the exact paths of the two relocated security files. Promise that the default route uses the existing independent family and resolves the required files by their exact locations. |
| `_RELOCATED_SECURITY_FILES` | Private mapping from the two existing independent family names to their new exact paths. The manifest's basename grammar stays the same. |

## The work

1. **Read and place each case.** Record all 218 dispositions, including any parameter split, in the closeout. Move single-leg quality-gate checks into `tests/test_quality_gate_components.py` through the existing public `main`. Retain the real pytest and report workflow, the live redundancy callback workflow and the neutrality check against the actual installation manifest. Reuse `tests/contract/test_verification_boundaries.py` where it already checks the same public promise. Keep the reference run as a whole. The owner lookup found six reference paths with only a release guard. Add precise guards in `tests/test_interpreted_rows.py` for the four runner behaviors it already checks. In `tests/test_reference_graph_components.py`, check the reference verifier with a small Python fixture and exercise the MATLAB driver on a single temporary case with MATLAB. Keep this file on the Mac, where the release reference run already needs MATLAB.
2. **Keep the release evidence whole.** Retain the process and native oracles for publication and the two security-family files. Move the existing exact keep-list check and the isolated publication command checks into `tests/test_release_tool_components.py`. Keep the real tagged ZIP-to-publication handoff in release. Use an existing focused redundancy case to guard the whitelist only if its fixture exercises the whitelist itself. A source read or in-process route can replace a child only when it keeps every existing protected assertion and the same native reach. Keep the security tier and independent triggers. Move release membership cases that already use built report input into `tests/test_release_members_components.py`, reusing the checker or its existing public entries. Keep the real pytest-to-XML runs, missing-required cases and approved native skip evidence in the release file. Exercise the two new exact paths through one real report. Preserve the result when a required file is absent.
3. **Apply the exact path edits together.** Move the nine originals into `tests/release/` after the grouped development proof. Keep the release roster stems, hosts and reasons. In the Mac must-pass list and the independent checker, change `test_security_check.py` and `test_portable_security_sweeps.py` to their release folder paths. In the approved Windows skip for `test_generated_git_shim_uses_bound_log_and_no_contact_url_forms`, change only the file location. Preserve host, predicate, node and reason. Use the reviewed policy diff before updating its digest in `tests/test_security_marker.py`. Repoint current release, safety and live plan references. Keep dated release evidence at its recorded locations.
4. **Finish the folder rule.** Add the reverse placement refusal in `dev/tools/_test_graph/core/roster.py`, its byte-identical twin under `templates/modules/default-on/_test_graph/core/`, and the matching entry in `dev/.cairn/cairn-lock.yml`. Keep the existing positive and the refusal for an unlisted file in the release folder. Test the external placement through the public roster command, with a listed in-folder file as the positive and with an adopter that has no release folder. Update the placement rule in `tests/README.md`.
5. **Keep the cut checks in place.** Recheck both portable security policies for moved current-tree paths. Preserve the history entries. Run the portable sweep at its existing trigger if any affected path appears in current-tree policy. If a protected host, assertion or trigger would be cut, stop for reassessment under the protected-surface rule.

**Doctrine surface.** The folder rule and live documentation paths. Doc tiers are maintainer-only test guidance and developer release guidance.

## Scope check

This is the last portion of the accepted Step 11 proposal. The release roster has 32 files after all three plans. Keep every original host and protected check. The two exact independent paths follow their existing files. A change in what an independent security check accepts goes back to the Maintainer.

## Shown working

- Run the committed development files in the grouped Step 11 run before moving their originals. Record one ordinary planted fault per rewritten subject group and the check that detected it. Keep the file-count limit and apply the Maintainer's scope as in Plan 2.
- Run `roster check` with the three folder controls. List the 32 release files on the Mac and compare Linux and Windows host reach to the original case inventory. Inspect the exact policy diff and use the existing membership guard and actual XML evidence to check the relocation.
- Use `coverage --current` and owner lookup to check that every source file guarded by a release file also has a development guard. Run `coverage BASE HEAD` at the Step 11 handoff. Use `select` for a committed fixture edit to a shipped template to show its focused tests are selected and release files are omitted.
- Run the 32 named release files once on the Mac across all three plans. Record the Python interpreter, the roster, the outcome and the measured development and release times. Use the existing release-only paths and keep independent security triggers.

## Grouped development run

The Maintainer wrote, "You may run those 12 tests, and I have modified the goal to allow for as many as are needed." The active goal authorizes more than ten files when selection warrants it and asks for runs grouped by Step. The Step 11 development batch uses these 16 committed files on Mac with Cairn Python 3.13.13. The named preview found that all 16 need a run and added no environment check. The roster contract joins verification after the folder changes so its final form gets one run.

- `tests/test_installer_advisory_checks.py`
- `tests/test_installer_macos_checks.py`
- `tests/test_installer_state_checks.py`
- `tests/test_interpreted_rows.py`
- `tests/test_inventory_digest_contract.py`
- `tests/test_quality_gate_components.py`
- `tests/test_reference_graph_components.py`
- `tests/test_release_members_components.py`
- `tests/test_release_tool_components.py`
- `tests/test_scaffold_loader_checks.py`
- `tests/test_test_graph_git_reads.py`
- `tests/test_test_graph_store.py`
- `tests/unit/test_install_components.py`
- `tests/unit/test_test_graph_select.py`
- `tests/unit/test_upgrade_components.py`
- `tests/unit/test_upgrade_layout_and_modules.py`

The Mac graph recorded all 16 files green at `11f7e4e060`. Python 3.13.13 reported 916 passed and one skipped in 762.64 seconds. The release files moved after that result.

## Mac release-set verification

The final named batch uses the same Maintainer authorization and interpreter. It contains all 32 Mac release files, the roster and security membership checks, and three development files the path changes made stale. The preview selected the 37 files below and no environment check. The Linux and Windows roster checks confirmed 19 and 20 applicable release paths respectively. This run covers the named Mac files.

- `tests/contract/test_test_graph_roster.py`
- `tests/release/test_check_release_publication.py`
- `tests/release/test_finalize_retired_living_state.py`
- `tests/release/test_first_session_report.py`
- `tests/release/test_forge_label_tool.py`
- `tests/release/test_gitattributes_install.py`
- `tests/release/test_install_time_onboarding.py`
- `tests/release/test_portable_security_sweeps.py`
- `tests/release/test_presets.py`
- `tests/release/test_profiles_smoke.py`
- `tests/release/test_quality_gate_cli.py`
- `tests/release/test_quality_gate_neutrality.py`
- `tests/release/test_quality_gate_order_independence.py`
- `tests/release/test_quality_gate_redundancy.py`
- `tests/release/test_quickstart_sequence.py`
- `tests/release/test_reference_model_graph.py`
- `tests/release/test_release_members_contract.py`
- `tests/release/test_retire_wrapper.py`
- `tests/release/test_scaffold.py`
- `tests/release/test_scaffold_substrate.py`
- `tests/release/test_scientific_starter.py`
- `tests/release/test_security_check.py`
- `tests/release/test_skills_upgrade.py`
- `tests/release/test_test_graph_port.py`
- `tests/release/test_upgrade.py`
- `tests/release/test_upgrade_added_slots.py`
- `tests/release/test_upgrade_inventory_digests.py`
- `tests/release/test_upgrade_layout_migration.py`
- `tests/release/test_upgrade_lists_old_paths.py`
- `tests/release/test_upgrade_module_additions.py`
- `tests/release/test_upgrade_record_move_architecture.py`
- `tests/release/test_upgrade_removes_retired_files.py`
- `tests/release/test_upgrade_side_door_parity.py`
- `tests/test_release_members_components.py`
- `tests/test_security_marker.py`
- `tests/test_test_graph_git_reads.py`
- `tests/unit/test_upgrade_layout_and_modules.py`

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (independent Reviewer) -- 2026-12-12

**Findings:** None.

I reviewed plan commit `3ea6dcf53e7b5fb69cc8634026763087e1637021`, the accepted proposal and Response, the source inventory, the owner-coverage projection, the policy, the independent manifest and resolver, and the named existing quality-gate and roster checks. The plan retains the original hosts, protected assertions and independent triggers, and groups development graph runs across Step 11. It does not call for a full graph update. The proposed exact policy diff is:

```diff
- mac must_pass: tests/test_portable_security_sweeps.py
+ mac must_pass: tests/release/test_portable_security_sweeps.py
- mac must_pass: tests/test_security_check.py
+ mac must_pass: tests/release/test_security_check.py
- windows approved_skip node: tests/test_portable_security_sweeps.py::test_generated_git_shim_uses_bound_log_and_no_contact_url_forms
+ windows approved_skip node: tests/release/test_portable_security_sweeps.py::test_generated_git_shim_uses_bound_log_and_no_contact_url_forms
```

The Windows skip retains predicate `os.name != 'posix'` and reason `the POSIX Git shim; Windows reaches Git through a compiled relay`. These substitutions preserve the two file identities and the same skip. I judge this diff adequate for the reviewed policy digest, provided the implementation contains exactly these policy changes. The manifest keeps its independently reviewed basename set; the proposed explicit mapping must continue through `_file` and its existing missing, outside-project, malformed and duplicate identity refusals. The actual XML and membership guard are still required. A change to what the independent check accepts returns to the Maintainer under the plan's scope fence.

I repeated the plan's reuse search for quality-gate checks and searched for existing roster placement and policy checks; `tests/contract/test_verification_boundaries.py` and `release_only_problems` were known positives. The plan reuses both. I read the projection as planning evidence, not as a run or proof that the new guards work. I did not run tests, the graph, the security checks, or any host workflow. The implementation must establish the actual dispositions, grouped test results, host reach and coverage at handoff.

**Foundations:**

1. **What already exists?** The independent manifest, `required_files`, policy digest, quality-gate contract checks and roster command already own the relevant checks.
2. **Is the arc complete?** The plan covers placement, compatibility without a release folder, the exact policy paths, the independent report check, retained hosts and protected checks, and the Step 11 coverage and release evidence.
3. **Is there a simpler set of changes, including fewer tests?** Reuse the named public checks and existing guards, as the plan directs; preserve process and native oracles where they establish protected behavior.

## Response -- Codex (Implementation) -- 2026-12-12

The independent review found no actionable gap. I compared the parsed release policies before and after the three reviewed path replacements. The must-pass paths and approved skip path are the only differences. I will carry the exact policy comparison into the move commit. The new reference check has a named Mac-only home. The two reference cases cover code that had no development guard, and four other reference runner guards reuse tests that already exercise them.
