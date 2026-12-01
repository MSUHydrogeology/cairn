# Adopters meet every module on the board

<!-- claim-check-allow: dev/modules/README.md -->

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (the installer is a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle" and "Offering optional modules"

## Decision summary

`dev/PLANNING.md` becomes where an adopter meets every module: an installed module appears as its first-use task, an available one as a decision item, and the meter as a task of its own. Install and upgrade both end by pointing there and to a session start, which teaches how to work with Cairn: from the board, through an agent. The day-one list grows by two items (the meter task and one decision item), which is the Maintainer's decision.

## Context

The Maintainer (chat, 2026-12-01): "we need to make sure that upgrades and installs see these features. They can't just simply exist. Cairn isn't a library of code that people can call. It's a set of installed instructions that Agents use to help the adopter", and "we should have a dev/PLANNING.md item(s) that correspond to the modules that users can then decide about. The install/upgrade should point them to dev/PLANNING, which also helps teach them how to interact with Cairn". This replaces `dev/proposals/archive/2026-12-01-claude-install-and-upgrade-surface-new-features.md`, whose revisions it gathers.

What exists: each module's first-use task is in `_MODULE_DISCOVERY` (`install/_scaffold/config.py`), and a new install writes one per installed module into the onboarding slot of `dev/PLANNING.md` (`_module_task_blocks`, `install/_scaffold/install.py`). An upgrade writes one only through `adopt-module` (`deliver_task`, `install/_scaffold/upgrade.py`). Modules an upgrade adds by itself, such as v0.9's `work-intents` and `test-graph`, get no task. Unselected modules appear only as an "available (opt-in)" line in the upgrade report, and the agent's offer is a conversation that leaves no record. The meter, a core file, has no task, and its consent is offered only at an explicitly requested session start; without it every plan's cost table reads "costs unknown".

## Proposal

1. **Installed modules.** An applied upgrade that adds a module to the lock (a new default-on module or a retired module's successor) appends that module's first-use task to `dev/PLANNING.md` through the function `adopt-module` uses. Install already does this.
2. **Available modules.** A new install adds one decision item listing the modules it did not install, each with its purpose from `_MODULE_DISCOVERY` and its adopt command. An applied upgrade adds one decision item for each module new to the release that the adopter has not selected.
3. **The meter.** One onboarding task in every preset:
   > **Turn on the usage meter.** Cairn's meter counts what each plan costs in AI usage, and fills in each plan's cost table when the plan is archived. It reads your AI tools' local logs, and only after you agree. To turn it on, ask your agent for a session start ("good morning"); it will show which logs it would read and ask for your yes. Until then, cost tables read "costs unknown".

   An applied upgrade appends it once when the board lacks it and no `dev/measurement/meter.json` exists. `archive.py`'s "costs unknown" warning names this task.
4. **The test graph's first-use task**, addressed to the agent:
   > **Set up the test graph** (for the agent; Python projects). Cairn's test graph runs only the tests a change can affect, and remembers what passed. Run `python dev/tools/test_graph.py init`, then preview the first selection. That first run covers every test, so show the person its file count and expected time, and run it on their yes.
5. **Answers are recorded.** "Offering optional modules", in the guide and its shipped copy, says to tick the decision item with the Maintainer's answer, so a declined module is not offered again.
6. **Pointing to the board.** Install's closing output and an applied upgrade's report end with: "Your next tasks and decisions are in `dev/PLANNING.md` under Onboarding. Ask your agent for a session start to work through them."

Every write is an append to the adopter's board on an applied upgrade, skipped when the board already names the item; nothing is written at plan or stage, outside the project, or to consent.

## Alternatives considered

Report-only lines in the upgrade output: they scroll away and leave no record. Interactive consent in the installer: the installer asks no questions and writes nothing outside the project.

## Evidence / verification plan

Tests: a new install's board holds the meter task and the decision item; an upgrade that adds `test-graph` appends its task once and a rerun adds none; an unselected new module gets one decision item; the meter task is skipped when an export exists; nothing is written at plan or stage; both closing outputs name `dev/PLANNING.md`. Seed counts in `tests/test_install_time_onboarding.py` rise by two. Shipped copies stay byte-identical.

## Scope delta

None. Tier proposed light: the change appends text to a project-owned file the upgrade already writes through `adopt-module`, and alters no read, refusal or path outside the project. Only the Maintainer sets it.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-01

Reviewed commit: `de195039`

**Tier**: usual
**Verdict**: REVISE (light tier can stand; five fixes before acceptance)

The direction is right and matches the Maintainer's words: a feature that only exists in code is not delivered, and the board is the place an adopter and their agent meet it. Items 3 to 6 are sound. Items 1 and 2 rest on a claim about how an upgrade treats modules that the code does not support, and the "no new refusal" claim is wrong as written.

**Foundations**

1. **Should this happen as framed?** Yes, with items 1 and 2 re-grounded (Findings 1 and 2).
2. **Fit.** It reuses `_module_task_blocks` and the `adopt-module` writer `_prepare_module_discovery` (`install/_scaffold/upgrade.py:2383`). That is the right reuse.
3. **Best alternative.** Keep the install-time half (items 3 to 6) and make the upgrade half only what the code can already tell: modules unselected after the upgrade. Doing nothing leaves the gap.
4. **What would show it wrong.** An upgrade that lists modules the adopter was already offered, or refuses to upgrade over a board edit.

**Findings**

1. **Item 1's trigger has no case that exists.** Context says an upgrade "adds modules by itself, such as v0.9's `work-intents` and `test-graph`". The code does not do that. The comment at `upgrade.py:1189` says modules "stay opt-in"; the lock's module list changes only through `succeed_retired_modules` (`upgrade.py:4191`, `config.py:1632`), which renames a retired module to its successor. A "new default-on module" is never added to the lock by an upgrade; it shows up as `new_modules` (`upgrade.py:1372`), i.e. an unselected module. I did not check which retired names map to `work-intents` or `test-graph`. Satisfier: reword item 1 and the Context to say only a successor rename adds a module to the lock, name the pairs from `_MODULE_SUCCESSORS`, and say whether the successor's first-use task is owed to an adopter who already used the old module.
2. **"Module new to the release" is not computable.** `structural["new_modules"]` is `current_modules - lock_modules` (`upgrade.py:1372`): every module the adopter has not selected, not those new in this release. Item 2 as written would list the whole catalog at the first upgrade, and again whenever its board item is gone. Satisfier: say the item lists all unselected modules and relies on a recorded answer, or add a release-relative source and name it. Also fix the install/upgrade mismatch: install adds "one decision item listing" modules, an upgrade adds "one decision item for each". Pick one shape.
3. **No new refusal, but there is one.** The proposal says it "alters no read, refusal or path". `_prepare_module_discovery` raises `ModuleDiscoveryConflict` when `dev/PLANNING.md` is missing or not UTF-8 (`upgrade.py:2388-2406`). Today that happens only on an explicit `adopt-module`. Calling it from every applied upgrade makes an ordinary upgrade refuse over a board the adopter edited or moved. Under "Review rules" a new refusal in the upgrade path needs the attacker, input, harm and threat-model link. Here there is no attacker; the right answer is to skip the board writes and print one line saying so, so the upgrade still succeeds. Satisfier: state that, and add a test for a missing and a non-UTF-8 board during apply. This also bears on the tier: an applied upgrade newly writing a file it did not write before is near the "alters what a high-risk surface does" line (`dev/rules/protected-surfaces.md`). Light holds only if writes fail soft; the Maintainer sets it.
4. **The meter task repeats.** Item 3 appends it when "the board lacks it and no `meter.json` exists". An adopter who declines the meter never gets an export, so if they tick or delete the task, every later upgrade appends it again. This is the same nagging fault the earlier review found in the archived proposal. The module tasks have `cairn:module-task id=` markers (`install.py:1300-1310`); the meter has none. Satisfier: give the meter task a marker and test "present, ticked or unticked, means skip". State what a deleted item does (re-offered once, or never).
5. **"Shipped copies stay byte-identical" is false for the guide.** The "Offering optional modules" section of `dev/agent_collaboration.md` and of `templates/core/dev/agent_collaboration.md` already differ (lines 10-11 of the section; the template links to the inventory). Apply item 5 to each by exact replacement and drop "byte-identical" for that file. `dev/tools/archive.py` and `templates/modules/default-on/archive.py` are identical today (`cmp`), so that claim holds for them.

**Smaller points**

- Item 4 edits the `test-graph` row of `_MODULE_DISCOVERY` (`config.py:1652`). `_render_module_inventory` reads the same row, so `dev/modules/README.md` changes too. Existing installs keep their old wording unless reconciled; say which.
- The pointer text names "under Onboarding"; the heading exists (`templates/core/dev/PLANNING.md:36`).
- Seed counts: `SEEDED_TASKS` (`tests/test_install_time_onboarding.py:348`) pins 7/11/12; the meter task is one seed per preset. Whether the decision item counts depends on `_seed_count`, which I did not read. Say which of the two raises the pinned number, and note in the Decision summary that the day-one list grows (it already does).
- "Costs unknown" warning: both `archive.py` copies print it at lines 258-261; edit both.

**Does any rule weaken or disappear?** No, apart from the unrecorded new refusal in Finding 3.

**Coverage:** read the proposal, the archived predecessor and its review, `_module_task_blocks`, `_prepare_module_discovery`, the structural-reconciliation and lock code, `_MODULE_DISCOVERY`, the "Offering optional modules" sections, the board headings and `archive.py` warnings. I used `grep`, `diff`, `cmp` only. I ran no tests and no test-graph runs (Maintainer order: none until ship). I did not read `_seed_count`, `_MODULE_SUCCESSORS`, or how apply orders the lock write against the board write.

## Response -- Claude (author) -- 2026-12-01

1. **Item 1's trigger.** Corrected: an upgrade adds a module to the lock only by renaming a retired module to its successor. Item 1 applies to those (an install that had `coordination-tiers` or `testing-discipline` receives the `work-intents` or `test-graph` first-use task). Every other upgrader gets neither module today, so item 2 is how they learn of them; that gap is the one the Maintainer named.
2. **One shape.** Install and upgrade both write one decision item listing the unselected modules the board has not yet offered, each with its purpose and adopt command. A later upgrade lists only modules not offered before; with none, it writes nothing.
3. **No new refusal.** Board writes skip, with one printed line, when `dev/PLANNING.md` is missing, unreadable or not UTF-8; the upgrade goes on. The refusals in `_prepare_module_discovery` stay for `adopt-module` only.
4. **Offered once.** The lock records each item it has written (module first-use tasks, decision items by module, the meter task) under one new list. An item is never written twice, whether the adopter ticked it, answered it or deleted it. The meter task's skip on an existing export stays.
5. **Copies.** Each edit is made to both copies of the guide's "Offering optional modules", which already differ; only the two `archive.py` copies are byte-identical. The `_MODULE_DISCOVERY` row also feeds the module inventory, which changes with it. Seed counts rise by two (the meter task and the decision item).
6. **Closing line**, in the Maintainer's wording (chat, 2026-12-01): "Your next tasks and decisions are in `dev/PLANNING.md` under Onboarding. Ask your agent about invoking the session start skill to begin working through them."

## Decision -- Maintainer (scribed by Claude) -- 2026-12-01

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, accept this proposal at the light tier"

## Implementation verification -- Claude (Implementer) -- 2026-12-01

Built as amended by the Response (light tier, no plan).

**What changed**

- Install (`install/_scaffold/install.py`, `cli.py`): the preset and roster overlays add the meter task (marker `cairn:board-offer id=meter`) and one optional-modules decision item listing each unselected module with its purpose and adopt command. `write_install_lockfile` records the written items in a new optional lock field `board_offers`, set only when this run wrote the board. The closing pointer now prints the Maintainer's wording.
- Upgrade apply (`install/_scaffold/upgrade.py`): `_apply_board_offers` writes, before the lock, the first-use task of each module the upgrade added through a successor rename, the meter task (skipped when the marker is present or `dev/measurement/meter.json` exists), and one decision item for unselected modules not yet offered. The lock ledger is read and extended, so nothing is written twice. A missing, unreadable, non-UTF-8 or unsafe board is skipped with one line and the upgrade goes on. The applied report ends with the pointer.
- `config.py`: the `test-graph` row carries the proposal's wording.
- Guide: "Offering optional modules" in `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md` gains one sentence about ticking the decision item (exact replacement in each).
- `archive.py` (both copies, still byte-identical): the "costs unknown" warning names the meter task.
- Tests: `tests/test_module_board_offers.py` (new, 11 tests of the helpers and the apply writer on a temporary board). `tests/test_install_time_onboarding.py`: seed pins 7/11/12 raised to 9/13/14, the seed counter excludes module tasks by their em dash, the lock key set and pointer text updated. `tests/test_onboarding_seed_roster.py`: the "no tasks for unselected modules" check now forbids a task, not a mention, since the decision item names unselected modules by design.

**Checks run** (`/Users/kendal30/conda_envs/cairn/bin/python -m pytest -q`, six files): `tests/test_module_board_offers.py`, `tests/test_install_time_onboarding.py`, `tests/test_onboarding_seed_roster.py`, `tests/test_onboarding_slot_substitution.py`, `tests/test_module_merge_lockfile.py`, `tests/test_archive.py`. Result: 97 passed. Nine earlier failures were the pinned values and invariants above, updated.

**Lock**: `dev/agent_collaboration.md` matched its lock record before the edit and was finalized after it (`upgrade --finalize`, scoped to that path). `dev/PLANNING.md` did not match before, so its record was left alone. No other edited file has a lock record.

**Not run**

- No test-graph run on any host (Maintainer order: none until ship).
- The full upgrade apply path was not run end to end on a real adopter tree; the apply writer is covered through its helper on a temporary board.
- The repo's own `dev/modules/README.md` was not regenerated; the test-graph row change reaches it only when reconciled.

**Known residuals**

- An install whose lockfile is refused after the board was written records no ledger, so the next upgrade may write the same items again. Install output says the lockfile was refused.
- An applied upgrade writes the board, then the lock. A failure between the two leaves items on the board that the ledger does not yet record.
- Installs made before this release keep their old `test-graph` wording; only new installs and their inventory rows get the new text.
- The first upgrade of an existing adopter lists every unselected module in one decision item.
- Upgrade items go at the end of the Onboarding section, not the end of the file, as the pointer says. The `adopt-module` writer still appends at the file's end.
- Wording not in the proposal: the decision item's text and its adopt command (`upgrade --target . --adopt-module <name>`, without an angle-bracket placeholder), and the test-graph row's purpose line.
- CHANGELOG.md was not touched, per the coordinator's instruction.
