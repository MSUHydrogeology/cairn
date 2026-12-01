# Adopters meet every module on the board

**Author**: Claude (Developer)
**Status**: awaiting-review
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
