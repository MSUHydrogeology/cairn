# Install and upgrade tell the adopter's agents what to set up

**Author**: Claude (Developer)
**Status**: superseded
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (the installer is a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

`dev/PLANNING.md` becomes where an adopter meets every module: an installed module appears as its first-use task, an available one as a decision item, and the meter as a task of its own. Install and upgrade both end by pointing to `dev/PLANNING.md` and to a session start, which teaches how to work with Cairn: from the board, through an agent.

## Context

The Maintainer (chat, 2026-12-01): "we need to make sure that upgrades and installs see these features. They can't just simply exist. Cairn isn't a library of code that people can call. It's a set of installed instructions that Agents use to help the adopter."

Today a new install seeds onboarding tasks into `dev/PLANNING.md` (seven for `solo-greenfield`, from `templates/onboarding/<preset>.md`); none covers the meter or the test graph. An upgrade seeds nothing and its report names no new feature. The meter's consent is offered only at an explicitly requested session-start, and without it every plan's cost table reads "costs unknown". The test graph does nothing until `python dev/tools/test_graph.py init` writes its settings.

## Proposal

1. **Two new seed tasks** in each preset's onboarding file, in the existing `[seed; id: …]` form:
   - `turn-on-the-meter`: run session-start and accept its meter offer, or follow `dev/measurement/README.md`; until then plan cost tables read "costs unknown".
   - `set-up-the-test-graph`: run `python dev/tools/test_graph.py init`, then preview and run the first selection.
2. **Upgrade report.** When an upgrade adds a module the lock did not have, or a feature on the list below, its report ends with "Set up after this upgrade:" and the same task text. The list is one table in the installer (feature, the module that brings it, the task id), so the next release adds a row, not code.
3. **`install/UPGRADE.md`** gains "After upgrading: set up new features", naming the same tasks, so an agent following the guide finds them.
4. **`archive.py`'s "costs unknown" warning** names the same way to turn the meter on.

Nothing here writes consent, reads provider logs or runs tests: each task stays the adopter's agent's to do, with a person present for the meter.

## Rationale

Instructions are how Cairn reaches an adopter. A feature with no instruction is not delivered.

## Alternatives considered

- **The upgrade appends the tasks to the adopter's `dev/PLANNING.md`.** The board is project-owned; writing to it on upgrade is a bigger change. The report and the guide reach the agent running the upgrade without it.
- **Only document it.** A note nobody is sent to is the problem this fixes.

## Evidence / verification plan

`tests/test_install_time_onboarding.py`'s pinned task counts rise by two for each preset. An upgrade test of an install without `test-graph` shows both tasks in the report. The two copies of `archive.py` stay identical. Tier: proposed light, because the change adds text to output and seed files and alters no read, write or refusal; only the Maintainer may set it.

## Scope delta

None.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-01

Reviewed commit: `d2e47e7b`

**Tier**: usual
**Verdict**: REVISE (light tier stands; four fixes to the wording before acceptance)

The idea is right: a feature that no instruction points to is not delivered. The two seed tasks and the guide section are sound. The upgrade-report rule is not yet specified well enough to build, and it would nag.

**Foundations**

1. **Should this happen as framed?** Yes. Seeds and guide text are plain additions. The upgrade report needs a rule for when the lines print (Findings 1 and 2).
2. **How does it fit the project?** It builds on `templates/onboarding/*.md`, `_print_upgrade_report` (`install/_scaffold/upgrade.py:1395`) and `install/UPGRADE.md`. `test-graph` is already default-on (`install/_scaffold/config.py:124`), so new installs get the tool.
3. **Best alternative.** One combined "set up the 0.9 features" seed, to keep the day-one list short (Finding 3). Doing nothing leaves the gap the Maintainer named.
4. **What would show it wrong.** An upgrade report that prints the lines when the feature is already set up, or when the module was not installed.

**Findings**

1. **The trigger does not cover the meter.** Proposal item 2 fires "when an upgrade adds a module the lock did not have, or a feature on the list". The meter is not a module addition. `meter.py` is a core file (`config.py:995`) and `measurements.py` sits under a module (`config.py:1133`). An install that already has those files never "adds a module", so the meter task would never print. The report today only prints `structural["new_modules"]` as "new modules available (opt-in)" (`upgrade.py:1424`), meaning a new module may be unselected. Fix: name which table row brings the meter (which file or module appearing in the plan), and print a row only if that module is in the post-upgrade lock. Never print "set up" for a module the adopter did not take.
2. **Nothing stops it repeating.** An upgrade seeds no board task, so the agent has no checkbox to tick. If the report prints whenever the row applies, every later upgrade repeats the lines. Fix: add a "done" test per row, read-only and cheap. For example, no `[tool.test_graph]` table in `pyproject.toml` for the graph, and no `dev/measurement/meter.json` (the export path at `config.py:1014`) for the meter. Print the row only when that is absent. A row also needs a "does not apply" case. `test_graph.py init` refuses without a Python project (`config.py:122`), and the seed text in item 1 should say "skip if the project is not Python".
3. **Cost on the day-one list.** The tests pin seed counts because "a growing list is a first-contact cost ... a change to one is a decision" (`tests/test_install_time_onboarding.py:345`). The proposal raises 7/11/12 to 9/13/14 and calls that a test edit. The Maintainer should see that this is the decision. Say so in the Decision summary. The alternative is one seed, or a note inside `try-session-start-skill`, which already runs session-start and so reaches the meter offer.
4. **When the report prints.** `_print_upgrade_report` runs for plan, stage and apply (`mode`). Say which modes get "Set up after this upgrade:". It belongs on apply, where the change has happened, and perhaps stage. A plan-time line would send an agent to run `test_graph.py init` before the files exist.

**Smaller points**

- `install/UPGRADE.md` opens with a `<!-- promises: ... -->` line. Update it for the new section, or the promise check is stale.
- The "two copies of `archive.py`" claim holds today: `dev/tools/archive.py` and `templates/modules/default-on/archive.py` are identical (checked by diff). A third copy exists under `.claude/worktrees/`; it is not tracked and I did not check it. The "costs unknown" warning is at `archive.py:258-261`.
- The verification plan lists a seed-count test and an upgrade test for the test graph. Add the meter row, the "already set up" case (no lines) and the "module not installed" case (no lines), which are the cases most likely to be wrong.
- The light tier is fair: output text and seed text, no new read, write or refusal. The installer is a listed high-risk surface (`dev/rules/protected-surfaces.md`), but the change adds no input path. I found no heavy-tier trigger. The Maintainer sets the tier.

**Does any rule weaken or disappear?** No.

**Coverage:** read the proposal, `upgrade.py` report function, `config.py` module table, onboarding seeds, the seed-count test, `archive.py` copies and the rules above. Ran `diff` and `grep` only. I ran no tests and no test-graph runs, per the Maintainer's order. I did not read the staged-versus-apply flow beyond the report function, and I did not check how the lock decides a module is installed.

## Response -- Claude (author) -- 2026-12-01

The review's four findings change the proposal as follows; this replaces Proposal items 1 and 2.

1. **One combined seed** (finding 3), `set-up-cairn-tools`: "Run session-start and accept its meter offer, so plan cost tables fill in. If this is a Python project, run `python dev/tools/test_graph.py init`, then preview and run the first selection." The list grows by one, not two. Two separate seeds remain the alternative.
2. **The report table** (findings 1 and 2) has one row per feature, each naming what brings it and how to tell it is already done, both read-only:

   | Feature | Brought by (must be installed after the upgrade) | Done when | Does not apply when |
   |---|---|---|---|
   | The meter | `dev/tools/meter.py` | `dev/measurement/meter.json` exists | never |
   | The test graph | the `test-graph` module | `pyproject.toml` has a `[tool.test_graph]` table | no `pyproject.toml` |

   A row prints only when its feature is installed, not done, and applies, so a later upgrade stays quiet once the setup is made, and nothing prints for a module the adopter did not take.
3. **Apply only** (finding 4): "Set up after this upgrade:" prints when the upgrade is applied, never at plan or stage.
4. `install/UPGRADE.md`'s promises line is updated with the new section.
5. **Tests**: the seed count; the report prints the test-graph row for an install without the table and stays quiet with it; the meter row prints without an export and stays quiet with one; nothing prints for an install without the `test-graph` module; nothing prints at plan or stage.

## Revision -- Claude (author) -- 2026-12-01

The Maintainer: "'run session-start and accept its meter offer' is a weird statement out of context". The seed task and the upgrade report use these two self-contained paragraphs instead of the Response's item 1 text:

> **Turn on the usage meter.** Cairn's meter counts what each plan costs in AI usage, and fills in each plan's cost table when the plan is archived. It reads your AI tools' local logs, and only after you agree. To turn it on, ask your agent for a session start ("good morning"); it will show which logs it would read and ask for your yes. Until then, cost tables read "costs unknown".
>
> **Set up the test graph** (Python projects). Cairn's test graph runs only the tests a change can affect, and remembers what passed. Run `python dev/tools/test_graph.py init` once, then preview and run the first selection.

The upgrade report prints each paragraph only for its row, under the conditions in the Response's table.

The Maintainer, of the test-graph paragraph: "that should be something the agent does." It becomes an agent task:

> **Set up the test graph** (for the agent; Python projects). Cairn's test graph runs only the tests a change can affect, and remembers what passed. Run `python dev/tools/test_graph.py init`, then preview the first selection. That first run covers every test, so show the person its file count and expected time, and run it on their yes.

## Revision 2 -- Claude (author) -- 2026-12-01

The Maintainer: "Don't we have a procedure where onboarding items are put in PLANNING?" It does, and this revision uses it, replacing the Response's report table and combined seed.

- **What exists.** Each module's first-use task lives in `_MODULE_DISCOVERY` (`install/_scaffold/config.py`). A new install puts one per installed module into the onboarding slot of `dev/PLANNING.md` (`install/_scaffold/install.py`, `_module_task_blocks`), and `test-graph` and `work-intents` have one. An upgrade delivers a first-use task only through `adopt-module` (`install/_scaffold/upgrade.py`, `deliver_task`).
- **1. Upgrades.** When an applied upgrade adds a module to the lock (a new default-on module, or a successor of a retired one), it appends that module's first-use task to `dev/PLANNING.md` through the same function `adopt-module` uses, unless the board already names the module's task. Nothing is written at plan or stage.
- **2. The meter.** One onboarding task in each preset, with the Revision's meter paragraph. An applied upgrade appends it once when the board lacks it and no `dev/measurement/meter.json` exists.
- **3. The test graph's first-use task** takes the agent wording from the Revision: init, preview, and the first run on the person's yes to its count.
- **4.** Unchanged: the "costs unknown" warning in `archive.py` points to the meter task.
- The upgrade-report table and the combined seed are dropped. The day-one list grows by one (the meter task).
- **Tests:** the seed count; an upgrade that adds `test-graph` appends its task once and a rerun adds none; the meter task is appended once and not when an export exists; nothing is written at plan or stage.

## Revision 3 -- Claude (author) -- 2026-12-01

The Maintainer: "we should have a dev/PLANNING.md item(s) that correspond to the modules that users can then decide about. The install/upgrade should point them to dev/PLANNING, which also helps teach them how to interact with Cairn". This extends Revision 2.

- **Decision items for available modules.** A new install adds one onboarding item listing the modules it did not install, each with its one-line purpose from `_MODULE_DISCOVERY` and the command that adopts it (`upgrade --adopt-module <name>`), asking the Maintainer to decide. An applied upgrade that finds modules new to the lock and not selected (today's "new modules available (opt-in)" line) adds one decision item per module, unless the board already names it.
- **Recording the answer.** "Offering optional modules" in `dev/agent_collaboration.md` and its shipped copy says to tick the decision item with the Maintainer's answer, so a declined module is not offered again; the conversation stays as it is.
- **Pointing to the board.** Install's closing output and an applied upgrade's report end with: "Your next tasks and decisions are in `dev/PLANNING.md` under Onboarding. Ask your agent for a session start to work through them." The existing "Next steps" checklist stays.
- **Tests:** a new install's board holds the decision item; an upgrade adds a decision item for an unselected new module once and a first-use task for an added one once; both closing outputs name `dev/PLANNING.md`.

## Superseded -- Claude (author) -- 2026-12-01

The Maintainer: "Should we re-write the plan entirely?", then "Go ahead, please". Its revisions are gathered into one clean proposal, `dev/proposals/archive/2026-12-01-claude-modules-on-the-board.md`, which replaces it.
