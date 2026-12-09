# Plan: Install the label tool only for the configured forge

**Source proposal**: dev/proposals/archive/2026-12-08-claude-install-label-tool-for-configured-forge.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Build summary

An adopter whose profile says `forge: github` or `forge: gitlab` receives only that forge's label tool, and the install and upgrade guides tell the agent to set `forge:` first.

## What exists

Read 2026-12-08 at `97fdb1e10`; nothing run. Cited by name because the session.py split is editing `install/_scaffold/config.py` and `layout_catalog.py`.

- **The rows.** `_MODULE_MAPPINGS["issue-capture"]` in `install/_scaffold/config.py` holds the two `InstallSpec` rows (`verbatim=True`). `InstallSpec` is a three-field `NamedTuple` (`src`, `dst`, `verbatim`).
- **Every reader of those rows** (grep of `_MODULE_MAPPINGS`, closed in step 1: `duplicate_destinations` / `_assert_mapping_ownership` stay unfiltered on purpose, and `install.py`'s module loop is `_lock_file_list`, filtered; review finding 2): `install_modules` and `install_manifest` in `install/_scaffold/install.py`; `_lock_file_list` (the lockfile's file set, built from `install_manifest`); `_assert_mapping_ownership`, the adopted-module "new files" loop (comment "already-adopted modules"), the `--init-lock` classification and the module-adoption loop (`spec_dsts`) in `install/_scaffold/upgrade.py`; the static reader in `install/_scaffold/layout_migration.py`, which parses `InstallSpec(...)` calls with `ast` and ignores keywords it does not know; `reference_script_token_defaults` in `config.py` (first verbatim row per module; `issue-capture` has no token, so it is unaffected).
- **The forge is read once, late.** `install/_scaffold/cli.py` reads `cfg.get("forge")`, lowercases it, and warns on an unknown value (`_FORGE_REFERENCE_DIRS`), after the module files are already installed. The upgrade planner does not read it today.
- **The published catalog must stay whole.** `trusted_upstream` builds its source map from `install_manifest(None)` and its docstring forbids narrowing it by anything the target says. So the filter applies only when a module list is given.
- **The catalog twin rows.** `layout_catalog.py` carries one row per file (six fields, no forge column). They name both tools as the full catalog and are the "twin" rows the proposal keeps.
- **Cairn's own tree.** `dev/.cairn/profile.yml` says `forge: github`, and Cairn keeps both `dev/tools/bootstrap_*_labels.py` as source-of-truth twins.

## The work

Start after the split plan's steps that edit `config.py` and `layout_catalog.py` are committed. Claim each file, read `git log` for it first, and use exact replacement.

1. **Measure, no code.** Print the list of every `_MODULE_MAPPINGS` reader (with `ast`, tested against a known positive such as `install_modules`), and record `scaffold.py --dry-run --manifest` output for the four cases (github, gitlab, no forge, unknown forge) as the "before". Read how `--init-lock` and module adoption treat a row whose file is absent. Confirm `verify_integrity.py` and the fidelity check read the lockfile and not the catalog. **Stop rule:** if the lockfile record, the published manifest shape or the `layout_catalog.py` row shape must gain a field to make this work, stop and return to the Maintainer as heavy (proposal, Decision).
2. **The field and one filter.** Add `forge: str | None = None` as the fourth `InstallSpec` field, set `forge="gitlab"` and `forge="github"` on the two rows, and add one function in `config.py`, `spec_applies(spec, forge)`: true when `spec.forge is None` or `spec.forge == forge`. Compare only with the literals `github` and `gitlab`; never build a path from the value. Add the new names to `install/_scaffold/__init__.py` and `tests/test_config_module.py` (review finding 3). Add `forge` handling to the `layout_migration.py` reader only if step 1 shows it must tell the rows apart (it already tolerates the keyword).
3. **Install.** Move the forge read in `cli.py` before the module install into one helper that returns `github`, `gitlab` or `None` and keeps the existing unknown-forge warning. `install_modules`, `install_manifest` and `_lock_file_list` take that forge and skip a row for which `spec_applies` is false, only when a module list is given (`modules=None` stays the whole catalog). The `forge` argument defaults to `ANY_FORGE` ("do not filter"), so `--init-lock` (`_lock_file_list(list(_MODULE_MAPPINGS), [])`) records what is on disk; only the install and manifest paths pass the profile's forge, with `None` meaning none configured (review finding 1). `write_install_lockfile` and `format_manifest` pass it, so lockfile, `--manifest` and files written agree. When `issue-capture` installs with no usable forge, print one warning naming the missing `forge:` setting and the two tools not installed; the run stays non-fatal.
4. **Upgrade.** `upgrade.py` reads `forge` from the profile with the same helper, absent profile or key meaning `None`. In the adopted-module new-files loop and the module-adoption loop, skip a row that fails `spec_applies`. A row already in the lockfile keeps updating as today, so a tree that holds both keeps both and nothing is deleted. Setting `forge:` later installs the matching tool if it is not in the lock. `_assert_mapping_ownership` and `--init-lock` follow what step 1 finds: they must neither report a skipped tool as missing nor re-add it.
5. **Guides.** `install/BOOTSTRAP.md`, step II-2 (Scaffold): before the scaffold command, ask the Maintainer which forge hosts the project, or read it from `git remote` and confirm it, and write `forge:` into the profile; if unknown, stop and ask. `install/UPGRADE.md`, under "The workflow": for an existing tree, check `forge:` in `dev/.cairn/profile.yml` and set it before upgrading; explain that a tree with both tools keeps both. Edit by exact replacement.
6. **Module pages.** `dev/modules/issue-capture.md` and `templates/modules/team-gated/issue-capture.md` ("For the matching forge, ..."): say only the configured forge's tool installs, and with no forge the adopter copies the tool for their forge by hand from the Cairn release (as for the issue templates). `docs/templates.md` names neither tool (grep), so it does not change. `CHANGELOG.md`: one entry at the finishing commit.
7. **Tests.** Update `tests/test_issue_capture_bootstrap.py` (`TestInstallPaths`: one installs github only, one gitlab only) and `tests/test_reference_scripts.py` (the install-both pair becomes a per-forge pair). New tests: no forge and unknown forge install neither and warn, exit 0; the lockfile lists only what installed; `install_manifest(None)` still lists both and `trusted_upstream` is unchanged; an upgrade of a tree installed under each case does not re-add the other tool or report it missing; `forge:` set later and then upgraded installs the matching tool; a tree locked with both keeps both; a forge value such as `github/../x` is treated as unknown. Run only these files, with `/Users/kendal30/conda_envs/cairn/bin/python`.
8. **Evidence and Cairn's own tree.** Run the dry-run manifest again for the four cases and compare file lists with step 1; run `install/verify_integrity.py` and the fidelity check (`install/fidelity-check.md`) on a github, a gitlab and a no-forge install; run the twin check with both Cairn copies kept. Record results in commit bodies. Not run: any live GitHub or GitLab label call.

**Doctrine surface:** the install contract and scaffold (`protected-surfaces.md`); no doctrine under `docs/methodology/`.

## Scope check

Same as the proposal (standard tier, no Security Review). The proposal's note that `layout_catalog.py` rows "become forge-conditional" is read as: the catalog keeps both rows, because it is the full published catalog. If step 1 shows otherwise the stop rule applies.

## Shown working

`tests/test_issue_capture_bootstrap.py` and `tests/test_reference_scripts.py` (updated) and the new tests in step 7, named in the commit that adds each. Prose checks: `python tests/check_cairn.py` for the guide and module-page edits.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — the guides and module pages are the descriptive layer; no governing or deliberation change.
<!-- cairn:end documentation-tier-home -->

## Implementation closeout -- Claude (Implementer) -- 2026-12-08

Code review findings: (1) fixed: dropped the weak plan-text assertion from `test_upgrade_does_not_readd_the_other_tool_or_report_it_missing`; the on-disk and lockfile equality checks after apply stay as the guard. (2) no change: adoption skipping the other forge's untracked file, silently, is the plan's "not adopted, not reported"; the Maintainer can ask for a report. (3) no change: upgrade stays quiet about a missing `forge:` by design; `UPGRADE.md` tells the agent to set it first.

The code works in every scripted flow named in the commit body. No test file was run (Maintainer order, 2026-12-08).

Remaining: run `tests/test_forge_label_tool.py`, `tests/test_issue_capture_bootstrap.py`, `tests/test_reference_scripts.py`, `tests/test_config_module.py` and `python tests/check_cairn.py`. Home: the test batch run after Step 3 (Maintainer order, 2026-12-08).

Batch-run fixes (2026-12-08): the fixtures of three test files named no forge, so the install correctly wrote neither label tool. `tests/test_issue_capture_bootstrap.py` now puts `forge:` in its profile (gitlab for `glab`, github for `gh`); `tests/test_manifest.py` sets `forge: github` and asks `install_manifest(..., forge="github")`; `tests/test_reference_scripts.py::test_upgrade_adds_missing_files_for_selected_module` copies the profile to `dev/.cairn/profile.yml`, where the upgrade reads the forge. No change to the install code. The new test file's roster tier is recorded with the tiers commit.

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. This closes every Remaining line above that waits on the batch run; no test was run for the archive.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 10885 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | claude-opus-5-5 | high | 9 | 357311.6 | none | unknown |
| commit | claude-sonnet-5-5 | medium | 9 | 222903.2 | none | unknown |
| code-review | claude-sonnet-5-5 | medium | 4 | 74534.8 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 3 | 124627.1 | none | unknown |
| code review | claude-opus-5-5 | high | 2 | 69128.2 | none | unknown |
| 2 field and filter | claude-sonnet-5-5 | medium | 45 | 969034.7 | none | unknown |
| 1 measure | claude-sonnet-5-5 | medium | 10 | 189309.2 | none | unknown |
| implementation | claude-opus-5-5 | high | 8 | 649002.8 | none | unknown |
| implementation | claude-sonnet-5-5 | medium | 3 | 89065.4 | none | unknown |
| plan review | claude-opus-5-5 | high | 6 | 512530.2 | none | unknown |
| plan-review | claude-sonnet-5-5 | medium | 2 | 25443.5 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 11 | 231815.8 | none | unknown |
| plan-authoring | claude-sonnet-5-5 | medium | 6 | 106861.9 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-install-label-tool-for-configured-forge.md&#58; plan authoring | claude-opus-5-5 | high | 8 | 593240.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-install-label-tool-for-configured-forge.md&#58; plan authoring | claude-sonnet-5-5 | medium | 14 | 386306.3 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-install-label-tool-for-configured-forge.md&#58; Decision | claude-opus-5-5 | high | 4 | 234150.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-install-label-tool-for-configured-forge.md&#58; author response | claude-opus-5-5 | high | 7 | 358736.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-install-label-tool-for-configured-forge.md&#58; proposal review | claude-opus-5-5 | high | 3 | 148035.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-install-label-tool-for-configured-forge.md&#58; proposal review | claude-sonnet-5-5 | medium | 7 | 166003.1 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-install-label-tool-for-configured-forge.md&#58; proposal authoring | claude-opus-5-5 | high | 11 | 602296.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-install-label-tool-for-configured-forge.md&#58; proposal authoring | claude-sonnet-5-5 | medium | 14 | 283869 | none | unknown |

Commits: 7 before the archive commit (changed the plan or name it).

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

Scope matches the accepted proposal and the standard tier. I re-read these in the tree at `ddbf9c11d`: the two verbatim rows in `_MODULE_MAPPINGS["issue-capture"]` (`config.py` line 1420), the forge read in `cli.py` (line 584, after the module install), the two catalog twin rows (`layout_catalog.py` lines 82-83), and the `layout_migration.py` reader, which ignores unknown keywords. I ran no tests. Findings (three, none blocks):

1. **`--init-lock` has a default the plan leaves open.** `upgrade.py` line 2317 calls `_lock_file_list(list(_MODULE_MAPPINGS), [])`: a module list is given, no forge. Under step 3's rule (filter whenever a list is given) that call would drop both tools, so `--init-lock` on an existing tree that holds a tool would fail to record it. Fix: step 3 sets the `forge` argument's default so that "no forge passed" means "do not filter", and only the install and manifest paths pass the profile's forge (`None` meaning none configured). Step 7 adds a test: `--init-lock` on a tree holding one or both tools records exactly the files on disk.
2. **The reader list in step 1 is short two places.** Also read: `duplicate_destinations` (`upgrade.py` line 790, over the whole catalog, which is correct and should stay unfiltered) and the module loop at `install.py` line 1816 (`_lock_file_list`). Step 1 should name them as "unfiltered on purpose" or "filtered", so the list is closed rather than a grep.
3. **A new public name needs its re-exports.** `spec_applies` and the `InstallSpec` field show up in `install/_scaffold/__init__.py`'s re-export list and in the name list at `tests/test_config_module.py` line 35. Step 2 should say to update both, or the config-module test fails for a reason unrelated to the change.

**Foundations** (one line each):

1. **What already exists?** The forge read, `_FORGE_REFERENCE_DIRS` and the keyword-tolerant `layout_migration.py` reader are reused; no new mechanism is built.
2. **Is the arc complete?** Install, manifest, lockfile, upgrade, guides, module pages, tests and Cairn's own twins are named; findings 1 and 2 are the gaps.
3. **Is there a simpler set of changes?** No; one field and one predicate is the smallest set that keeps the catalog whole.

Not run: any test, dry-run manifest or fidelity check; these are the plan's own steps.

Disposition: findings 1 to 3 are for the implementer to fold in; none changes scope or the stop rule.

## Code review -- Claude (Code reviewer) -- 2026-12-08

Read commit `f68ebbad7` (code, guides, module pages, CHANGELOG and the tests). I ran no test file, as ordered, and no live forge call. Plan review findings 1 to 3 are folded in (`ANY_FORGE` default, both extra readers named, re-exports in `__init__.py` and `test_config_module.py`). I tried to break these and could not: a forge value of `github/../x` (it resolves to `None` before any comparison, and the value never builds a path); `install_manifest(None, forge="github")` (forces `ANY_FORGE`, so `trusted_upstream` stays whole); `--init-lock` (line 2339 passes no forge, so it records what is on disk); a tree locked with both tools (the new-files loop only decides what is new, tracked rows update as before). The `layout_migration.py` reader reads only the `verbatim` keyword, so the new `forge=` keyword is ignored there as the plan said. Findings (three, none blocks):

1. **Weak assertion in `test_upgrade_does_not_readd_the_other_tool_or_report_it_missing`** (`tests/test_forge_label_tool.py`). `assert "bootstrap_" not in plan or "missing" not in plan` passes when the plan text merely lacks either word, so it would also pass if the plan did report a tool as missing under different wording. The on-disk and lockfile equality checks after apply carry the real guard; either make the plan check name the exact failure text the upgrade prints for a missing tracked file, or drop the line.
2. **`--adopt-module issue-capture` skips the other forge's tool even when its file is on disk and untracked** (`_cmd_adopt_module`, the `spec_applies` skip at upgrade.py line 3025). That tool stays untracked with no message, so a hand-placed file for the non-configured forge is neither adopted nor mentioned. This matches the plan ("not adopted, not reported") and is probably right; I note it only because `--init-lock` takes the opposite choice (records what is on disk). No change asked unless the Maintainer wants adoption to report it.
3. **Upgrade is silent about a missing or unknown `forge:`** (`_profile_forge` passes `warn=False`). The commit says "the install warns", and `UPGRADE.md` tells the agent to set `forge:` first, so this is a documented choice; the cost is that an upgrade of an old tree with no `forge:` adds no label tool and says nothing. Fine for now.

**Uncertain, not checked:** the four named test files have not been run (batch after Step 3), `tests/check_cairn.py` was not run on the guide and module-page edits, and the dry-run manifest counts in the commit body (109/109/108/108 against 110) are the implementer's figures; I did not repeat them.

Disposition: findings 1 to 3 are for the implementer or Maintainer; none changes scope or the stop rule.
