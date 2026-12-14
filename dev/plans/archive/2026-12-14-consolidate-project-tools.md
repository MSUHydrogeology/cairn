# Plan: Install the consolidated tools and check model choices in Session

**Source proposal**: dev/proposals/archive/2026-12-14-codex-consolidate-project-tools.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan security 3b20e89b2 (Codex, 2026-12-14); plan usual c6021788c (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Install the prose commands a project selects and let an agent check the model mapping explicitly through Session.

## What exists

[Session](../../tools/session.py) dispatches named handlers through its parser and loads its own package through the shared startup helper. The mapping checker reads the file relative to the caller and defers its optional YAML import. Preserve both behaviors. The installer already asks for the mapping and checks placeholders in its own first-install flow. It needs no dependency on an installed Session.

The [installer catalog](../../../install/_scaffold/config.py) already gives Architecture the Markdown parser without all the documentation checks. It also derives the claim command from the first verbatim file in a module. That shortcut would now run an implementation file. Use the public entry instead. The lock already records selected modules and command tokens. Reuse those fields.

**Planned symbols.**

| Symbol | Job |
|---|---|
| Session build_parser, main | Extend the parser to dispatch check-models and preserve the other commands and return codes. |
| Session cmd_check_models | New handler. Run the explicit mapping check with the requested path and quiet flag, returning the checker status. Ordinary session startup never runs this check. |
| model_selection.check_mapping | Move. Return 0 for a filled map, 1 for unfilled or absent rows, 2 for a missing file and 3 for malformed data with YAML available. Keep the existing optional dependency and diagnostic rules. |
| _non_comment_lines, _value_contains_fill_me | Move. Identify candidate text and placeholder values. |
| _print_fill_me_failure, _print_no_rows_failure, _structural_validate | Move. Keep the two remedies and structural validation, including the nested YAML loader. |
| config.module_specs | Extend the existing rule to yield the shared parser once for Architecture or documentation checks. Preserve detection of competing destinations. |
| config.reference_script_token_defaults | Extend the claim default to name the launcher and subcommand. Supply no default when unselected. |
| install.model_selection_notice_lines, capture_model_selection_mapping | Reuse notice and capture logic with the new command in guidance and generated comments. |
| install.install_modules, install_manifest, write_install_lockfile | Reuse the common mappings to agree on the files installed, previewed and recorded. Keep the selected issue forms and label definitions. |

## The work

1. **Session.** Move the checker into `dev/tools/_session/model_selection.py` and `templates/skills/_lib/_session/model_selection.py`. In Session and its shipped copy register `check-models [--mapping PATH] [--quiet]`. Import the checker from the loaded package only inside this command. Use Session’s display encoder for each project-derived filename and diagnostic. Retire the checker's standalone parser and both old scripts. Ship the checker with Session, like the environment checker. Only the model-selection choice supplies a mapping, prompts and instructions. Keep an empty installation usable without the mapping or YAML.
2. **Registration.** In the scaffold configuration install the launcher, package initializer, comparison and replacement with required content. Install claims with claim-check, links and snippets with doc-drift-prevention, and the parser with that choice or Architecture. Register the shared tracked-file helper wherever needed. All new code rows are verbatim. The prose plan owns the runtime and direct callers. Set the stock token to `python dev/tools/prose.py claims` and keep an explicit project command. Use the same value in rendered guidance and the lock. The upgrade plan owns the transition for existing locks.
3. **Labels.** In the installer configuration and CLI remove both label script rows and the advice to install them. Retire the two old source and installed copies once the label command exists. Keep forge selection for issue forms, labels and onboarding. Install and upgrade never run a host client. The label plan owns the standalone installer command and host tests. Keep historical layout records readable.
4. **Callers and doctrine.** Update the developer and shipped collaboration instructions, rules, plan templates, module guides, onboarding, examples, release instructions and human docs by exact edits. Keep the duties, their triggers, custom check and read-only modes explicit. Explain invoking label setup from the Cairn release. Keep archived citations historical. Update Cairn's own lock with the existing scoped tools, keeping unrelated settings intact. Check installed copies and the release inventory. Switch direct callers with the new commands before deleting old tools. Use the replacement commands for the same standing gates after the switch.

## Scope check

The four linked plans together implement the accepted proposal. This one owns installation, Session, guidance and integrated verification. The others own prose behavior, label clients and migration. No added session-start task, dependency, implicit network request or release operation. No scientific check applies.

### Approved Mac batch

The Maintainer wrote “Approve up to 37 on Mac” on 2026-12-14. I estimated 26 minutes of summed prior times in the Mac graph before parallel execution. Reuse current passes. Run only affected files from this list across the four plans.

`tests/contract/test_cairn_prefix_links.py`, `tests/integration/test_check_cairn_counts.py`, `tests/integration/test_claim_check_allow_config.py`, `tests/integration/test_deleted_tracked_markdown.py`, `tests/integration/test_link_check_exclusions.py`, `tests/release/test_forge_label_tool.py`, `tests/release/test_quickstart_sequence.py`, `tests/release/test_security_check.py`, `tests/release/test_upgrade_module_additions.py`, `tests/security/test_git_read_routes.py`, `tests/security/test_prose_tools.py`, `tests/test_board.py`, `tests/test_check_cairn_content.py`, `tests/test_claim_check_module.py`, `tests/test_consumer.py`, `tests/test_content_scan.py`, `tests/test_default_security_stance.py`, `tests/test_doc_drift_tools.py`, `tests/test_installer_state_checks.py`, `tests/test_issue_capture_bootstrap.py`, `tests/test_loop_fidelity_gate.py`, `tests/test_model_selection_stub.py`, `tests/test_notice_install.py`, `tests/test_package_loader.py`, `tests/test_practice_modules.py`, `tests/test_reference_scripts.py`, `tests/test_repo_root.py`, `tests/test_security_lint.py`, `tests/test_security_verification.py`, `tests/test_verify_counts.py`, `tests/unit/test_install_components.py`, `tests/unit/test_upgrade_components.py`, `tests/unit/test_upgrade_layout_and_modules.py`, `tests/test_release_tool_components.py`, `tests/release/test_upgrade_lists_old_paths.py`, `tests/release/test_upgrade_removes_retired_files.py`, `tests/test_session_split.py`.

## Shown working

Use the existing Mac graph files for model selection, reference scripts, install components, the default security stance, installer state, notices and selected module behavior. Coordinate the siblings' checks in the same named batch. Compare empty, Architecture-only, claim-only, documentation-only and combined installs against manifest, lock and executable behavior. Check a failing custom checker and prove that the combined check reports it without running it. Retarget `tests/test_model_selection_stub.py` to the new checker without skipping a missing source. Check the public command on missing, placeholder, malformed and filled mappings, including a newline in a path and an unsafe YAML diagnostic. Check ordinary Session startup without the checker or YAML. In an Architecture-only install, exercise the Consumer guard against the moved parser and a changed copy. Check a clean upgrade and a locally edited copy with the upgrade plan. Inspect the graph's missing Promises and guard report. Verify shipped copies, installer integrity, layout, Bandit targets and the prose gates. Use disposable clients only.

## Implementation handoff -- Codex -- 2026-12-14

I compared the implementation with aa9085625. The two Session copies agree. I got exits 0, 1, 2 and 3 for filled, placeholder, missing and malformed mappings. The display escaped line breaks. Startup still worked without the checker or YAML. I checked six disposable installs against the manifest, files and lock, including each separate selection. The combined check reported a custom command without running it. Running that command separately returned 9. The Architecture-only Consumer accepted the installed parser and refused a changed copy.

With Cairn Python 3.13.13 on Mac I ran `python -B dev/tools/test_graph.py run --retry -n 5 --maintainer-approved 34 --files` on the list above except test_board, test_verify_counts and test_cairn_prefix_links. At 452e49abd, 28 files passed and six failed, including one changed during the run. I corrected the Session layout row, the check of installed versus release-side replacements and the adopter guide’s reference to an absent release policy. The upgrade plan owns the other three files. I repeated those six with `run --retry -n 5 --files` after c657b17eb. All installer and Session cases passed. The retirement scenario reached an ancestor check and remains with the upgrade plan.

`python -B dev/tools/test_graph.py coverage aa9085625 452e49abd` found no new missing Promises, incomplete comparisons or unresolved guards. Its 24 new uncovered rows are installed prose copies. The shipped owners carry the behavior checks. The notice test checked the copies. Installer integrity passed for 216 files, and layout, Bandit and the changed prose checks passed.

## Review outcomes

1. Taken. Security 1. The prose plan moves both protected parser paths. Shown working exercises the installed guard.
2. Taken. Security 2. Step 1 escapes project text and the command checks cover the diagnostics.
3. Taken. Security 3. Step 1 loads the checker only on request.
4. Taken. Usual 1. Shown working moves the existing mapping cases and requires the installed command.

## Implementation closeout -- Codex -- 2026-12-14

The selected tools install together or separately, and Session checks models only on request. The installer and Session checks passed. The final retirement rerun at 7999eec04 brought the Mac batch to 34 passing files across the three runs with Cairn Python 3.13.13. The independent review found no issue. I did not run other hosts or a whole graph. After the guide and layout corrections, I refreshed the two affected security files with the same graph command. Both passed, covering 128 cases. The Step 34 prose plan owns the separate release ZIP check.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 79.4% (8,243 of 10,379 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 2 | 120990 | none | unknown | none |
| verify-corrected-guide | gpt-6.3-astra | frontier | 1 | 62905.2 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 20 | 1240956 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 10 | 43817.15 | none | unknown | none |
| handoff | gpt-6.1-terra | medium | 9 | 67946.4 | none | unknown | none |
| handoff | gpt-6.3-astra | frontier | 8 | 451689.6 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 60 | 5157844.8 | 1105.3 s | unknown | 33 |
| fix-installer | gpt-6.3-astra | frontier | 25 | 1251968 | 349.9 s | unknown | 6 |
| cutover | gpt-6.3-astra | frontier | 33 | 3264763.2 | none | unknown | none |
| verify-architecture-only | gpt-6.2-sol | high | 5 | 144912 | none | unknown | none |
| 4 | gpt-6.3-astra | frontier | 34 | 3192886.4 | none | unknown | none |
| 2 | gpt-6.3-astra | frontier | 18 | 1328979.6 | none | unknown | none |
| 1 | gpt-6.3-astra | frontier | 25 | 1417215.6 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 3 | 124479.6 | none | unknown | none |
| plan-revision | gpt-6.3-astra | frontier | 16 | 1201734 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 9 | 44203.05 | none | unknown | none |
| plan-security | gpt-6.2-sol | high | 15 | 198774.4 | none | unknown | none |
| planning | gpt-6.3-astra | frontier | 53 | 4968940.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-consolidate-project-tools.md&#58; decision | gpt-6.3-astra | frontier | 5 | 393092.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-consolidate-project-tools.md&#58; revision | gpt-6.3-astra | frontier | 7 | 657734.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-consolidate-project-tools.md&#58; proposal | gpt-6.3-astra | frontier | 3 | 308964.8 | none | unknown | none |

Commits: 16 before the archive commit (changed the plan or name it).

## Code review -- Codex (independent Reviewer) -- 2026-12-14

**Findings:** none.

**Foundations**

1. **What already exists?** I read the Session move and installer registration at `9b6fa92bd`. Session reuses its package loader and display encoder, and the installer reuses its module mappings and model-capture logic. I searched for the planned mapping functions and separately for model and mapping functions in the tools and installer; the existing installer checker serves capture, while Session owns the explicit check.
2. **Is the arc complete?** I checked the plan against the Session and catalog changes, the retargeted model tests, and the implementation handoff. The checker remains optional at startup and the catalog supplies one parser for Architecture or documentation checks. The handoff records the installation combinations, public command cases, Consumer guard and Mac graph batch. Upgrade retirement remains with the sibling plan.
3. **Is there a simpler set of changes?** The move retains the existing checker and its optional YAML behavior. The catalog shares the parser through its existing selection mechanism. I found no smaller change that supplies the selected commands and preserves the separate choices.

**Symbols and promises.** I checked `build_parser`, `cmd_check_models`, `check_mapping`, the moved validation helpers, `module_specs`, and `reference_script_token_defaults` against the plan. I compared the model-selection test changes with the old tests: the old standalone entry becomes Session's public entry, the missing-source skip is removed, and the existing merge-key and hostile-value cases remain. The historical paths in the catalog are retirement records, not active installs.

**Coverage and limits.** I read the handoff's graph coverage and guard summary and the changed model and installer tests. I did not run permanent tests, repeat the disposable installation probes, or independently verify the saved graph results. I stopped my read-only coverage report before it completed; my coverage assessment therefore relies on the recorded handoff. I did not check Windows behavior or a live forge.
