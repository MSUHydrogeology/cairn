# Plan: ship the test graph, a working meter and the intent tool to adopters

**Source proposal**: [dev/proposals/archive/2026-12-01-claude-ship-graph-meter-intents.md](../proposals/archive/2026-12-01-claude-ship-graph-meter-intents.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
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

1. **`test-graph` module** (`templates/modules/default-on/test-graph.md`, mapping in `config.py`): installs the seven tools from new templates (`templates/modules/default-on/test_graph*.py`, the current files moved there; `dev/tools/` copies become twins) and `test_coupling.py` from `testing-discipline`. Applicable when the profile's language includes Python; its page and the testing rules (item 4) install for every profile.
2. **Graph changes for adopters**: `test_graph.py init` writes a complete `[tool.test_graph]` table with working defaults (roots from the project's package and `tests/` folders, one canary folder), prints it, and refuses if a table exists; an optional `pythonpath` key in the table, used by the runner instead of the root alone; the shipped commands no longer reach `graph_release` or `tests/security_manifest.py` (Cairn keeps them, behind a check for their presence).
3. **Meter and intents**: a built-in default weights table in `meter.py` (both copies) from `dev/.cairn/meter-models.json` at `152f6de0`, used when the account file is absent, and the report names which source it used; in `_intent/identity.py` (both copies) the subagent-log read runs only when the meter's consent file is enabled, otherwise `stage` records the session and says so.
4. **Rules**: a shipped testing rules page `templates/core/dev/rules/testing.md`, trimmed from Cairn's (promise blocks, narrow `Guards:` lists, close each plan with a graph run of the tests its edits select, approval for runs over ten files then `--maintainer-approved`, a green graph certifies); in `templates/core/dev/agent_collaboration.md`, the claim rules (claim before editing by explicit path, commit with paths on the commit line, release stale claims, `stage` when starting a plan step) and archiving with `archive.py` from the main checkout. `testing-discipline.md`'s guidance folds into the testing page.
5. **Intents default-on**: a new default-on `work-intents` module mapping the existing `templates/modules/team-gated/` intent files (`intent.py`, `_intent/*`, `prune_intents.py`, `intent-README.md`) to the same destinations, so no lock record changes; the Tier 2 guidance moves into item 4's rules; Tier 3 is dropped.
6. **Ship `archive.py`**, trimmed, in the `claim-check` module (`templates/modules/default-on/archive.py`, twin): Status header check, plan cost table, `git mv`, repoint the archived path in tracked files and allowlist keys (new); it loads the Git reader by path. Drop the Decision re-check and the race-guard code.
7. **Retire `coordination-tiers` and `testing-discipline`**: add them to `retired_modules`; an install that has them gets `work-intents` and `test-graph` on upgrade with its files kept. Update every reader the proposal's Response lists (`upgrade.py:1994`, `config.py` seeds and gates, `install/_scaffold/install.py:300`, `:1877`, `session.py` warnings, `install/BOOTSTRAP.md`, `install/fidelity-check.md`, `layout_catalog.py`, `dual-language-tests.md:13`, `templates/core/dev/method-background.md`, `docs/methodology/coordination.md`, the README module list).
8. **Cairn-only list**: `tests/check_cairn.py` keeps `graph_release.py`, `consumer.py`, `vm.py`; repair `test_own_only_dev_scripts_are_not_shipped` (`tests/test_notice_install.py`) to list them.
9. **Lock and changelog**: finalize changed installed copies; one changelog entry for adopters.

Doctrine surface: `docs/methodology/coordination.md`.

## Scope check

The same as the accepted proposal with the Maintainer's addition (the rules ship).

## Shown working

- A fresh install of a Python profile into a scratch Git project with a `src/` package and `tests/`: `init`, then `select` and `run` reach green (temporary check, recorded in the closeout).
- In that project, `archive.py` on a finished plan writes a cost table using the built-in weights.
- `stage` with no consent records the session and reads no agent log (a small test).
- An upgrade of an install that had `coordination-tiers` and `testing-discipline` keeps every file and gains the two new modules (a test beside the existing retired-module upgrade tests).
- New small tests for `archive.py` (status refusal, cost table, link repointing) and for `init`.
- The graph run these edits select on Mac, Linux and Windows, with the Maintainer's approval for runs over ten files.

## Plan review -- <reviewer> -- <YYYY-MM-DD>
