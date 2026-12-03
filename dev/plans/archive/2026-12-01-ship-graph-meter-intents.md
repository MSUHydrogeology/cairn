# Plan: ship the test graph, a working meter and the intent tool to adopters

<!-- claim-check-allow: dev/modules/coordination-tiers.md, dev/modules/testing-discipline.md, tests/canary/ -->

**Source proposal**: [dev/proposals/archive/2026-12-01-claude-ship-graph-meter-intents.md](../proposals/archive/2026-12-01-claude-ship-graph-meter-intents.md)
**Status**: archived
**Plan review**: required(Internal); done `8c9b5284`
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `install/SAFETY.md`, `dev/agent_collaboration.md` > "Working tree and commits"

## Build summary

A fresh Python install can reach a green test graph after one `init`, archive a plan with a real cost table, and coordinate agents with claims, following shipped rules that say how.

Proposed paths: `templates/modules/default-on/test-graph.md`, `templates/core/dev/rules/testing.md`, `templates/modules/default-on/archive.py`

## What exists

- **Module machinery** in `install/_scaffold/config.py`: `_DEFAULT_ON_MODULES` (`:91`), `_MODULE_MAPPINGS` (`:1062`), the `coordination-tiers` and `testing-discipline` mappings (`:1170`, `:1253`), profiles (`:1760` on). Retiring a module has a precedent: `fold-back-ledger` and `lifecycle-metrics` in `retired_modules` (`install/_scaffold/upgrade.py:517`), with `--remove-retired` (`:2870`) left to the adopter.
- **The graph**: seven `dev/tools/test_graph*.py` tools, Cairn-only (`tests/check_cairn.py:897`); `load_config` refuses without a complete table (`dev/tools/test_graph.py:3106`, 17 required keys at `:2883`); the runner fixes `pythonpath` to the root (`dev/tools/test_graph_run.py:2734`); `graph_release` (`:1989`) and the roster's read of `tests/security_manifest.py` (`dev/tools/test_graph_roster.py:165`) are Cairn-only.
- **The meter** ships already (`templates/skills/_lib/meter.py`); weights come only from `~/.cairn/meter-models.json` (`load_models_config`, `:647`). The intent tool's Claude agent lookup reads subagent logs with no consent check (`dev/tools/_intent/identity.py:188-275`).
- **`archive.py`** is Cairn-only (320 lines). Its tests went with the board contract tests cut today, so it has none.
- **Rules to reuse**: `dev/rules/testing.md` (promise blocks, `Guards:`, the narrowest-guard rule, ten-file approval), `dev/agent_collaboration.md` (claims, path-limited commits, archive).

## The work

1. **`test-graph` module, every profile** (`templates/modules/default-on/test-graph.md`, mapping in `install/_scaffold/config.py`): installs the seven tools from new templates `templates/modules/default-on/test_graph*.py` (the current files moved there; `dev/tools/` copies become twins; one edit covers both) and `test_coupling.py` from `testing-discipline`. Profiles have no Python key (`config.py:1673`), so it installs everywhere; the tools need Python and pytest to run, and the page says so, including that a project's own top-level `dev` package clashes with the plug-in's dotted path (`test_graph_run.py:1743`).
2. **Graph changes for adopters**: `test_graph.py init` appends a complete `[tool.test_graph]` table (all required keys, `test_graph.py:2883`; roots from the package and `tests/` folders; one canary folder; `pytest_config` set to `pyproject.toml`) as text, with one atomic write and the bounded `read_pyproject` read, refusing a link, a non-file, an existing table, or no Python test folder. An optional `pythonpath` key: a validator beside the others (relative, inside the root, no `..`, no links, at most 32), in the settings hash, added to the child's `PYTHONPATH` (`test_graph_run.py:1833`) and admitted by `_startup_refusal` (`:2734`). The Cairn-only paths refuse with one plain line when their files are absent: `_release_support()` (`:1987`, reached at `:1826`, `:2190`, `:3583`, `:3756`) and `load_release_excluded` (`test_graph_roster.py:162`); the roster tool ships.
3. **Meter and intents**: the built-in weights are the JSON text of `dev/.cairn/meter-models.json` at `152f6de0`, embedded in `meter.py` (both copies) and passed through `validate_models_config_bytes` (`meter.py:453`); a test checks the embedded bytes equal the file; the account file wins; the report names the source. `_intent/identity.py` (both copies) reads the Claude subagent logs only after its own small read of `~/.cairn/meter.json` finds it enabled; a missing, unreadable, invalid or disabled file means no read, and `stage` records the session and says so (the one branch at `:274`).
4. **Rules**: `templates/core/dev/rules/testing.md` (new), trimmed from `dev/rules/testing.md`, with `testing-discipline.md`'s guidance folded in; in `templates/core/dev/agent_collaboration.md` the claim rules and archiving with `archive.py`. That file installs merged, so an adopter who edited it gets a merge on upgrade; the changelog says so.
5. **Intents default-on**: a new default-on `work-intents` module maps the existing `templates/modules/team-gated/` intent files to the same destinations (moving them would hit `new-module-lockconflict`, `upgrade.py:1327`); it seeds `dev/intents.jsonl` as `coordination-tiers` does (`config.py:1470`). Tier 2's guidance moves into item 4; Tier 3 is dropped.
6. **Ship `archive.py`**, trimmed, in `claim-check` (`templates/modules/default-on/archive.py`, twin): Status check, cost table, `git mv`, and repointing the archived path in tracked files and allowlist keys (new behaviour). It loads the Git reader by path and stops importing `link_check` (`archive.py:24`, `:29`), which ships only with the team-gated `doc-drift-prevention`. Its cost table needs the meter's consent and a saved refresh (`_saved_costs`, `:130`); without them it writes "costs unknown", as today.
7. **Retire `coordination-tiers` and `testing-discipline`**: add both to `retired_modules` (`upgrade.py:517`); upgrade rewrites `lock["modules"]` and `dev/.cairn/profile.yml` in one write, replacing each with its successor, keeping every existing record and adding only new files (files are carried only for modules in `lock["modules"]`, `upgrade.py:1260`); add `_RETIRED_INSTALLS` rows with digests of every released version of the two module pages (`config.py:610`), so `--remove-retired` can remove them. Readers to update: `install/_scaffold/cli.py:41`, `:778`, `:798`; `config.py:1568-1572`, `:1713-1730`; `install/_scaffold/install.py:1877` (`_LEGACY_SEED_MODULES` to `work-intents`), `:300`; `upgrade.py:1994`; `install/profiles/collaborative-team.yml`, `high-rigor-legacy.yml`; `install/phase-0/README.md`, `install/dimensions/README.md`, `install/on-ramp/README.md`, `install/BOOTSTRAP.md`, `install/fidelity-check.md`; `layout_catalog.py`; `templates/modules/team-gated/dual-language-tests.md:13`; `templates/core/dev/method-background.md`; `docs/methodology/coordination.md`; the README's module list; text in the twinned `session.py` (`:2036`, `:2070`), `_intent/cli.py:540`, `_intent/conflict.py:105`, `prune_intents.py:23`, `test_graph_roster.py:6`; and the tests that name either module (`tests/test_presets.py`, `test_scaffold.py`, `test_upgrade.py`, `test_upgrade_module_additions.py`, `test_onboarding_seed_roster.py`, `test_practice_modules.py`, `test_install_report_slots.py`, and the others `git grep` finds), updated to the successor names.
8. **Cairn-only list**: `tests/check_cairn.py` keeps `graph_release.py`, `consumer.py`, `vm.py`; repair `test_own_only_dev_scripts_are_not_shipped` (`tests/test_notice_install.py`) to list them.
9. **Cairn's own tree and records**: Cairn's lock, `dev/.cairn/profile.yml:21` and `dev/modules/*.md` name both modules; update them with the installer's own upgrade step and finalize changed installed copies; changelog entries for adopters (the merge note from item 4; the meter's recomputed ratios from item 3).

Doctrine surface: `docs/methodology/coordination.md`.

## Scope check

The same as the accepted proposal with the Maintainer's addition (the rules ship).

## Shown working

- A fresh install of a Python profile into a scratch Git project with a `src/` package and `tests/`: `init`, then `select` and `run` reach green (temporary check, recorded in the closeout).
- In that project, after writing the meter consent file and one refresh, `archive.py` on a finished plan writes a cost table using the built-in weights.
- `stage` with no consent records the session and reads no agent log (a small test).
- An upgrade of an install that had `coordination-tiers` and `testing-discipline` keeps every file and gains the two new modules (a test beside the existing retired-module upgrade tests).
- New small tests for `archive.py` (status refusal, cost table, link repointing) and for `init`.
- The graph run these edits select on Mac, Linux and Windows, with the Maintainer's approval for runs over ten files.

## Plan review -- Claude (Plan Reviewer) -- 2026-12-01

Read against the tree at `a5525335`. Findings only. I ran nothing.

**Answers to the three questions**

- *Graph tools in `templates/modules/default-on/`, `dev/tools/` twins:* works. The graph finds its root by walking up to `.git` from the tool's folder (`dev/tools/test_graph.py:3106-3147`) and takes `toolFolder` from where it sits, so an adopter's `dev/tools/` is fine. The twin check pairs files by destination, not by template folder (`tests/test_notice_install.py:61-73`), so any template path passes. Two things break it; see F1 and F2.
- *Intent files kept at `team-gated/` paths under a new default-on module:* keep them there. The manifest check (`tests/check_cairn.py:870-895`) and the twin check care only that the source exists and is listed, not which folder holds it. Moving them is the harmful choice: an old lock record has the old `src`, and the same `dst` under a new `src` becomes `new-module-lockconflict`, a hard block (`install/_scaffold/upgrade.py:1327-1333`). Item 5 is right; say in it that the `src` strings must not change.
- *Upgrade for `coordination-tiers` / `testing-discipline`:* more than item 7 says; see F3 to F5.

**Findings**

**F1. The `pythonpath` key cannot work as written (item 2).** The runner refuses any pytest `pythonpath` that is not the root (`dev/tools/test_graph_run.py:2734-2735`), and puts only the root on `PYTHONPATH` (`:1833-1834`). A `src/` layout needs both changed: add the configured entries to `PYTHONPATH` and let `_startup_refusal` admit exactly those entries. The key also needs a validator beside the others (`test_graph.py:2883`, `_OPTIONAL_CONFIG_KEYS`): relative, inside the root, no `..`, no links, at most 32 entries. It must be in the settings hash. Fix: name these three edits in item 2 and add one refusal check for a bad `pythonpath`; this is a new place where config meets the filesystem.

**F2. "Applicable when the profile's language includes Python" has no key to read (item 1).** The profile's `language` axis is only `single` or `multi` (`install/_scaffold/config.py:1673`). No place records "Python". Fix: pick a real signal and write it in the plan (for example `pyproject.toml` present at install, or a `python_package` / test-command token), or install `test-graph` for every profile and let `init` refuse without Python. State how the `modules_remove` opt-out and a later Python add work. Also `init` must handle a project with no pytest settings file: `pytest_config` is a required key (`:2883`) and is read by `_startup_refusal` (`:2728`).

**F3. Upgrade only carries files for modules already in `lock["modules"]`** (`upgrade.py:1260-1298`). A new default-on module is not in an old lock, so "gets `work-intents` and `test-graph` on upgrade" will add nothing unless upgrade rewrites `lock["modules"]` and the profile's `modules` list. Fix: item 7 names the step. Replace `coordination-tiers` with `work-intents` and `testing-discipline` with `test-graph` in the lock and in `dev/.cairn/profile.yml` in one write. Keep every old record unchanged (same `src`, same `dst`, so `canonical_src in lock_srcs` skips them). Add only the new files (the seven graph tools) as `new-module`. A test with both retired modules in one lock, as listed in "Shown working", should also assert the rewritten roster.

**F4. Each dropped file needs a `_RETIRED_INSTALLS` row.** `config.py:610-615` says a file retired later needs a row, with digests of every shipped version, in the same change. Item 7 lists only `retired_modules` (`upgrade.py:517`), which covers module names, not files. Without rows, the pages `dev/modules/coordination-tiers.md` and `dev/modules/testing-discipline.md` become `removed-upstream` (`upgrade.py:1006`) and `--remove-retired` will not remove them (`:781-830`; the `:3715` retired set reads the same table). Fix: add a row per page (digests from every released commit), or keep the page files as stub pages. The `.md` rows must be non-verbatim with a cached base.

**F5. Seeds and other readers the work list misses (item 7).** Found by grep for both names:
- `install/_scaffold/cli.py:778` gates on `"coordination-tiers" in modules` (and `:41`, `:798`), so the intent seeds stop for new installs unless this changes.
- `config.py:1470` seeds `dev/intents.jsonl` for `coordination-tiers`; the new module needs the same seed. `config.py:1713-1730` (`_TEAM_STAFFING_GATED`) and `:1568-1572` (`_MODULE_DISCOVERY` rows) name both modules.
- `install.py:1877` `_LEGACY_SEED_MODULES` maps old seed ids to `coordination-tiers`; map them to `work-intents`.
- `install/profiles/collaborative-team.yml:18-28`, `high-rigor-legacy.yml:19-21`, `install/phase-0/README.md:50`, `install/dimensions/README.md:91-111`, `install/on-ramp/README.md:80`.
- Shipped, byte-twinned files that name the module in text: `dev/tools/session.py:2036` and `:2070` (also `templates/skills/_lib/session.py`), `_intent/cli.py:540`, `_intent/conflict.py:105`, `prune_intents.py:23`, `test_graph_roster.py:6`. Each is a twin edit on both sides, by exact replacement.
- Twelve test files name the modules (`tests/test_presets.py`, `test_scaffold.py`, `test_upgrade.py`, `test_upgrade_module_additions.py`, `test_onboarding_seed_roster.py`, `test_practice_modules.py`, `test_install_report_slots.py`, and others). The plan has no step for them; its closing graph run will go red on them. Say which are updated.

**F6. Every graph edit is now a double edit, and Cairn's copy is the shipped copy.** With twins, Cairn cannot carry Cairn-only code in `dev/tools/test_graph*.py` (item 2: "Cairn keeps them, behind a check for their presence"). `_release_support()` (`test_graph_run.py:1987-1992`) is reached on `--release`, `--certification` and the certificate path (`:1826`, `:2190`, `:3583`, `:3756`) and does a bare import; for an adopter that is a traceback. `load_release_excluded` (`test_graph_roster.py:162-168`) raises if `tests/security_manifest.py` is absent. Fix: write in the plan that these paths refuse with one fixed sentence when `graph_release.py` / `security_manifest.py` is absent, and decide whether the roster ships at all: `_roster()` (`:2020-2035`) loads it only when the table has `test_graph_roster`, so an adopter never uses it. Shipping seven tools where six suffice adds a Cairn-only file to every install. Also name `tests/check_cairn.py:897-911`: the seven entries come out of the exception list, and `archive.py` too.

**F7. `identity.py` consent gate needs a named reader (item 3).** Both functions are reached only from the branch at `_intent/identity.py:274-275`, so one gate there is enough. But "the meter's consent file is enabled" means reading `~/.cairn/meter.json`; `meter.load_config` is a 6,000-line module's validator. Fix: say whether `identity.py` imports `meter` (installed always, `config.py:946`) or does a small own read, and that any failure (missing, unreadable, invalid, disabled) means no log read. This changes what a high-risk input path accepts: it narrows it, but still needs the one refusal check recorded (planted file with `enabled` false, no `subagents` read).

**F8. Built-in weights (item 3).** Embed the JSON text and pass it through `validate_models_config_bytes` (`meter.py:453`), so the built-in table cannot differ in shape from the file. The ledger stores `ratio_version`; today `None` when no file (`:2838`). First run after upgrade will recompute old events under the new version, which is fine, but say so in the changelog entry. Keep a one-line check that the built-in table's bytes equal `dev/.cairn/meter-models.json` at `152f6de0`, or Cairn's copy and the default will drift. Both `meter.py` copies are one edit (twin).

**F9. The archive check in "Shown working" will not pass as written.** `_saved_costs` (`archive.py:130-158`) needs `~/.cairn/meter.json` enabled, the checkout configured in it, and a saved `dev/measurement/meter.json` from a refresh. Built-in weights alone give `Meter collection is disabled`. Fix: the scratch check must first write the consent file and run a refresh, or the wording must say a cost table needs consent plus a refresh. Also `archive.py` imports `link_check` (`:24,29`), which only the team-gated `doc-drift-prevention` ships. Item 6 says it loads the Git reader by path; the plan should also say `link_check` is no longer imported, and what does the repointing of links use. Last, the trimmed file becomes Cairn's own copy (twin): the dropped race guard and Decision re-check leave Cairn's multi-agent archive too. Say that this is intended.

**F10. Smaller.**
- Item 4: the `agent_collaboration.md` text lands in `templates/core/dev/agent_collaboration.md`, which installs substituted and 3-way merged on upgrade; an adopter who edited it gets a merge, not an overwrite. Say so in the changelog.
- Item 2: `init` writes `pyproject.toml`. Use one atomic write, bounded read (`read_pyproject`, 64 KiB), refuse a link or non-file, and keep other tables' text unchanged (append the table; do not re-serialize TOML).
- The runner builds a dotted plugin path `dev.tools.test_graph_plugin` (`test_graph_run.py:1743`); an adopter with its own top-level `dev` package would clash. One sentence in the module page.
- Item 9: Cairn's own lock, `dev/.cairn/profile.yml:21` and `dev/modules/*.md` also name both modules; "finalize changed installed copies" should list them, since Cairn runs these tools on itself.

**Not checked:** I did not run the installer, upgrade or any test, did not read the full text of `meter.py` beyond the cited lines, and did not check the `docs/methodology/coordination.md` or README edits.

## Implementation closeout -- Claude (Opus 5.5, implementer) -- 2026-12-01

**Works, by plain pytest only.** All nine items are in (commits `53b13fc3`, `27a1bb6a`, `3bb55319`, `34aa1c57`). No graph run was made on any host, as the Maintainer ordered; plain `pytest` in the `cairn` environment (Python 3.13.13) only:
- `tests/test_meter.py` 13 passed; `tests/test_intents.py` 8 passed (new: built-in weights equal `dev/.cairn/meter-models.json` and are named; no consent reads no agent log, consent as the known positive).
- `tests/test_test_graph_port.py` and `tests/contract/test_test_graph_roster.py`: 148 passed after placing `test_archive` in the roster. New: `init` on a `src/` project, then `select` and a two-file `run` reach green in a temporary repository; one parameterized refusal test (existing table, linked `pyproject.toml`, no `tests/`, bad `pythonpath`).
- `tests/test_archive.py` (new): 4 passed (status refusal, cost table, "unknown" without meter costs, path, link and allowlist-key repointing).
- Ten installer test files: 462 passed, 7 failed. Two seed-roster assertions were fixed; four `--to <ref>` tests compare the committed renderer with the running one and passed after the commit (4 passed); one self-heal test passed on rerun. The new retired-module upgrade test passed. `test_presets`, `test_practice_modules`, `test_install_report_slots`: 29 passed.
- `tests/check_cairn.py`: changed pages OK; layout OK.

**Differed from the plan.**
- `init` sets `pytest_config` to `pytest.ini` when that file exists, else `pyproject.toml`: running pytest with `-c pyproject.toml` would drop a project's `pytest.ini` settings.
- The runner refuses a first run without the canary, so `init` writes a canary test under `tests/` (it imports the project) when no `tests/` subfolder holds tests.
- `pythonpath` also strips its folder from the selector's dotted module names and maps each package under it as a code root, so imports in a `src/` layout select tests.
- The meter names the built-in table with a new benign coverage reason, `models_config_builtin` (`pulse.py`, both copies).
- A retired name in a profile or lock reads as its successor everywhere (`succeed_retired_modules`); upgrade's apply also rewrites the lock roster and module list items in `dev/.cairn/profile.yml`.
- `archive.py` checks a proposal's Status only (the Decision-wording check and race guards are gone, as the proposal says, for Cairn's own copy too).
- Item 9: no full self-upgrade. Cairn's lock is at 0.3.0 and the report owes 29 review-only merges, 2 conflicts and 9 fork adoptions unrelated to this plan. Instead the two old pages were removed (records cleared by a scoped `--finalize`) and the two new pages copied in.

**Not checked.**
- The shown-working scratch install (fresh `scaffold.py` install, `init`, `select`, `run`) was refused as a graph run under the Maintainer's order; the port test covers `init` and a run, not a fresh install.
- `archive.py` with real meter consent and a refresh was not run: it would write the account's own `~/.cairn/meter.json`. The cost-table test supplies the saved report.
- Linux and Windows; the doctrine and prose edits had prose gates only.
- `test_graph.py select 03391f65 HEAD` picks 103 test files; about 16 were run by plain pytest.

Remaining: the plan's closing graph run of the 103 selected files on Mac, Linux and Windows, with the Maintainer's approval of each host's count, once the Maintainer says ready to ship. Home: this plan, before archive.
Remaining: Cairn's lock `modules` list still names `coordination-tiers` and `testing-discipline` (read as their successors); a later full self-upgrade rewrites it. Home: the board.
Remaining: `dev/modules/test-graph.md` and `dev/modules/work-intents.md` are new pages that no test guards (`coverage` reports them; their promises are prose). Home: the code review.

## Code review -- Claude (Reviewer) -- 2026-12-01

Read against `886870be`. Ran only focused tests, no graph run: `tests/test_archive.py`, `test_intents.py`, `test_meter.py` (25 passed) and `tests/test_test_graph_port.py -k "init or refus"` (25 passed), in the `cairn` environment. Verdict: ACCEPT with the findings below; none blocks closing the plan.

**Checked and sound**
- The consent gate (`_intent/identity.py:187-205`, `:296-308`): a missing, linked, oversized, unreadable or invalid file means no agent-log read, and the `stage` line says so. It reads the same `~/.cairn/meter.json` path the meter reads. Both copies are byte-identical.
- `init` (`test_graph.py:3270-3361`): appends text only, one atomic write, bounded read, refuses a link, non-file, existing table, no `tests/` or no package. `pythonpath` has a validator, enters the child's `PYTHONPATH` (`test_graph_run.py:1891`) and `_startup_refusal` admits only the root and the table's folders (`:2809-2811`). This closes plan-review F1 and F2.
- Cairn-only paths refuse in one line when `graph_release.py` or `security_manifest.py` is absent (`_release_support`, `load_release_excluded`). All seven tool copies match their templates.
- Upgrade rewrites the lock roster and `profile.yml` list items by line, leaving other text alone; the old records keep their `src` and `dst`. `_RETIRED_INSTALLS` has rows for both pages (F3, F4 closed).

**Findings**
1. `archive.py` `_repoint` (`:214-250`) does a plain substring replace of the moved path in every tracked text file. It will also rewrite append-only history (a proposal's earlier sections, changelog and review text) and any path that merely contains the moved one as a suffix (`x/dev/plans/a.md`). The plan says "tracked files and allowlist keys", so this is as designed, but nothing limits it to live references. Suggested: match only on a path boundary (not preceded by a path character) and print the files changed, as it does, so the committer reads them. The write is also not atomic (`write_bytes`, `:249`) and runs after `git mv`; a failure midway leaves a moved file with partly repointed links. Low risk; say so in the page or fix.
2. `init` creates `tests/canary/` and its test before the `pyproject.toml` write (`:3342-3359`). If the write then fails, a stray canary folder remains and a rerun refuses ("tests/canary exists but holds no tests" no longer applies, but the folder is present). Write `pyproject.toml` first, or remove the folder on failure.
3. The closeout leaves `dev/modules/test-graph.md` and `work-intents.md` unguarded by any test. Acceptable for module pages (prose), but the page's claim that `init` plus `run` reach green rests only on the port test, not on a fresh install; the scratch-install check in "Shown working" was not made (refused under the Maintainer's order) and stays owed with the ship-time graph run.
4. I did not verify that each `_RETIRED_INSTALLS` digest covers every released version of the two pages (the git history of the pages shows a rename I could not follow cheaply), nor read the changelog, doctrine or README prose, nor run the 103 selected files. All remain with the ship-time run.

**Not run:** any graph run, Linux or Windows, the installer on a fresh project, `archive.py` with real meter consent.

## Review fold -- Claude (Implementation) -- 2026-12-01

Folded the code review's findings 1 and 2, and the `docs/quickstart.md:242` count drift that `check_cairn` reported. No graph run on any host; the Maintainer's order holds.

- **Finding 1 (archive repoint):** `_repoint_text` now matches whole paths only: not inside a longer path, not before a longer file name. `_repoint` writes each changed file beside it and renames over it, keeping the file mode. Across files it is still not one transaction: a failure partway leaves earlier files repointed. History text is still rewritten as designed. Regression case added to `tests/test_archive.py`.
- **Finding 2 (init canary):** `init` writes the canary folder inside the same try as the temp file, before the commit point (`os.replace`). A failure before the commit removes the folder and leaves `pyproject.toml` unchanged. Checked in a scratch project with the commit forced to fail: no folder, no table, no temp file; a rerun succeeds.
- **Drift:** `docs/quickstart.md` now says 8 modules and lists `work-intents` and `test-graph`. The count rose because this plan made both default-on; the invariant `solo_greenfield_module_count` measures the preview output.
- **Twins:** `dev/tools/archive.py` and `dev/tools/test_graph.py` are byte-identical to their `templates/modules/default-on/` copies.
- **Plan path warning:** the reviewer's text cites `tests/canary/`, which exists only in a project after `init`. I added it to this plan's `claim-check-allow` line and did not edit the review text.

Checks run: plain pytest in the `cairn` environment, `tests/test_archive.py` and the `init`/refusal cases of `tests/test_test_graph_port.py` (29 passed); a scratch rollback check; `python tests/check_cairn.py` (OK, 213 files). Not run: the test graph, the other meter/intent tests, Linux and Windows.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| implementation | claude-opus-5-5 | high | 239 | 17186901 | unknown |

Commits: 13 before the archive commit (changed the plan or name it).
