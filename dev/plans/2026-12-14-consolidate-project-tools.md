# Plan: Install the consolidated tools and check model choices in Session

**Source proposal**: dev/proposals/archive/2026-12-14-codex-consolidate-project-tools.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

## Build summary

Install the prose commands a project selects and let an agent check the model mapping explicitly through Session.

## What exists

[Session](../tools/session.py) dispatches named handlers through its parser and loads its own package through the shared startup helper. The mapping checker reads the file relative to the caller and defers its optional YAML import. Preserve both behaviors. The installer already asks for the mapping and checks placeholders in its own first-install flow. It needs no dependency on an installed Session.

The [installer catalog](../../install/_scaffold/config.py) already gives Architecture the Markdown parser without all the documentation checks. It also derives the claim command from the first verbatim file in a module. That shortcut would now run an implementation file. Use the public entry instead. The lock already records selected modules and command tokens. Reuse those fields.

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

Proposed paths:
- `dev/tools/_session/model_selection.py`
- `templates/skills/_lib/_session/model_selection.py`

## The work

1. **Session.** Move the checker into `dev/tools/_session/model_selection.py` and `templates/skills/_lib/_session/model_selection.py`. In Session and its shipped copy register `check-models [--mapping PATH] [--quiet]`. Reuse the loaded package for the explicit command. Retire the checker's standalone parser and both old scripts. Ship the checker with Session, like the environment checker. Only the model-selection choice supplies a mapping, prompts and instructions. Keep an empty installation usable without the mapping or YAML.
2. **Registration.** In the scaffold configuration install the launcher, package initializer, comparison and replacement with required content. Install claims with claim-check, links and snippets with doc-drift-prevention, and the parser with that choice or Architecture. Register the shared tracked-file helper wherever needed. All new code rows are verbatim. The prose plan owns the runtime and direct callers. Set the stock token to `python dev/tools/prose.py claims` and keep an explicit project command. Use the same value in rendered guidance and the lock. The upgrade plan owns the transition for existing locks.
3. **Labels.** In the installer configuration and CLI remove both label script rows and the advice to install them. Retire the two old source and installed copies once the label command exists. Keep forge selection for issue forms, labels and onboarding. Install and upgrade never run a host client. The label plan owns the standalone installer command and host tests. Keep historical layout records readable.
4. **Callers and doctrine.** Update the developer and shipped collaboration instructions, rules, plan templates, module guides, onboarding, examples, release instructions and human docs by exact edits. Keep the duties, their triggers, custom check and read-only modes explicit. Explain invoking label setup from the Cairn release. Keep archived citations historical. Update Cairn's own lock with the existing scoped tools, keeping unrelated settings intact. Check installed copies and the release inventory. Switch direct callers with the new commands before deleting old tools. Use the replacement commands for the same standing gates after the switch.

## Scope check

The four linked plans together implement the accepted proposal. This one owns installation, Session, guidance and integrated verification. The others own prose behavior, label clients and migration. No added session-start task, dependency, implicit network request or release operation. No scientific check applies.

## Shown working

Use the existing Mac graph files for model selection, reference scripts, install components, the default security stance, installer state, notices and selected module behavior. Coordinate the siblings' checks in the same named batch. Compare empty, Architecture-only, claim-only, documentation-only and combined installs against manifest, lock and executable behavior. Check a failing custom checker and prove that the combined check reports it without running it. Check missing, placeholder, malformed and filled mappings and an ordinary Session invocation without YAML. Check a clean upgrade and a locally edited copy with the upgrade plan. Inspect the graph's missing Promises and guard report. Verify shipped copies, installer integrity, layout, Bandit targets and the prose gates. Use disposable clients only.

## Review outcomes

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (Security Review) -- 2026-12-14

Findings on `73dde000f`. I read the proposed Session and install changes against the standalone checker, the package loader and the Consumer guard. A disposable run of the committed standalone checker exited 2 and echoed the raw newline in a missing mapping filename.

1. **Moving the parser leaves a required Consumer control missing.** `dev/tools/_architecture/consumer/checks.py:22–29` names `dev/tools/markdown_links.py` as an exact protected path. `_controls` refuses a path absent from the starting tree (`checks.py:171–179`). The new parser location therefore breaks subsequent Consumer runs and leaves the replacement outside that list. Closes it: move the exact protected path in both copies of the Consumer guard under the protection rules. Include an Architecture-only adoption whose installed Consumer guard recognizes the moved parser, and check that a changed parser is still refused.
2. **Read-only Session diagnostics must escape project text.** The old checker interpolates the mapping path and raw PyYAML exception (`dev/tools/check_model_selection.py:218–224`, `253–259`). Session promises to escape display-unsafe characters and has a shared encoder. Closes it: keep the exit status and actionable diagnostic, using the Session encoder for each project-derived value. Check the public command with a newline in a missing path and a malformed mapping that reaches the YAML diagnostic.
3. **The existing package initializer imports its leaves eagerly.** `dev/tools/_session/__init__.py:17–30` runs for every Session command and exports each leaf's names. Adding the model checker to that list widens ordinary startup's code imports even if it never parses YAML. Closes it: import the checker from the loaded private package only inside `check-models`. An ordinary Session command should still run when the new leaf is absent. This also covers the interval before the upgrade publishes the new file.

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I compared this plan with the accepted proposal, the installer catalog, the model checker and its tests at `73dde000f`. I checked the Architecture parser selection and the companion plans. I did not run tests or create an installation.

1. **The moved model check can lose its existing evidence.** `tests/test_model_selection_stub.py` loads `templates/modules/team-gated/check_model_selection.py`, and `_load_checker` skips if that source is absent. The plan removes that source but says only to use the existing model-selection graph file; several checks, including its no-PyYAML fallback and YAML sentinel cases, could skip rather than exercise the moved code. Retarget the existing applicable cases to the new checker and exercise the public `session.py check-models` entry with and without PyYAML, including the existing exit and diagnostic behavior. Preserve the existing distinct refusal cases.
