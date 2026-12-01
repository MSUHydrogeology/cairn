# Ship the test graph, a working meter and the intent tool to adopters in v0.9

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `install/SAFETY.md`, `release/RELEASE_PROCESS.md`

## Decision summary

Every Cairn install gets three things it lacks today: the test graph that runs promise-based testing (selector, runner, pytest plug-in, certifier, coverage, environment and roster tools, with the promise and `Guards:` guidance and a one-command default setup); a meter that ties cost to plans out of the box (shipped default model weights, and `archive.py` to write each plan's cost table); and the intent tool for every team, so claims prevent overlapping work and `stage` ties meter costs to plan steps. The `coordination-tiers` module is retired: its claim guidance moves into the default collaboration rules, and its unimplemented typed-event tier is dropped. Release certification (`graph_release.py`), the Consumer and the VM tool stay Cairn-only.

Proposed paths: `templates/skills/_data/meter-models.json`, `templates/modules/default-on/test-graph.md`

## Context

The Maintainer, chat 2026-12-01: *"Honestly we are likely to ship the test graph runner with v0.9--I've worked so hard on it and want to use it."*, *"Same with the meter if we can get it working."*, *"We also need to ship archive.py right?"*, *"I don't think we are going to retire claims. Before I designed it and we built it there were a lot of unecessary conflicts and wasted effort"*, *"Ship it to everyone, and write the proposal"*. On 2026-11-23 the Maintainer had put adopter packaging of the graph in v0.10 ([faster-testing proposal](archive/2026-11-23-claude-faster-testing.md)); this moves it to v0.9.

What exists, at `152f6de0`:

- **The graph** is seven Cairn-only tools, `dev/tools/test_graph*.py`, 8,901 lines, listed as Cairn-only in `tests/check_cairn.py`. `load_config` (`dev/tools/test_graph.py:3106`) refuses to run without a `[tool.test_graph]` table in the root `pyproject.toml`, on purpose. Adopters already get the promise guidance only through the `testing-discipline` module (team-gated, `templates/modules/team-gated/testing-discipline.md`).
- **The meter** already ships (`templates/skills/_lib/meter.py`, `pulse.py`; the goodnight report since v0.8). It reads model weights only from the account file `~/.cairn/meter-models.json` and refuses one inside a project (`load_models_config`, `dev/tools/meter.py:647`); no install creates it, so an adopter's costs are unknown. Of 63 plans archived since 2026-11-20 in Cairn itself, 15 carry real numbers.
- **`archive.py`** (320 lines) is Cairn-only; it appends the cost table at archive. Its readiness check refuses valid Decisions by wording, and about 100 of its lines guard the move against races (discussed 2026-12-01).
- **The intent tool** (`intent.py`, `_intent/`, `prune_intents.py`) ships only with `coordination-tiers`, which installs only when the profile says agents work concurrently. Without it the meter's `stage` is missing and plan costs stay untied. The module's remaining text is the Tier 2 scope rule and a Tier 3 typed-event log that no tool implements.

## Proposal

1. **A `test-graph` module, selected by default when the project uses Python.** It installs the seven tools as verbatim templates with `dev/tools/` twins, and folds in `testing-discipline`'s guidance (promise blocks, `Guards:` lists and the narrowest-guard rule from `dev/rules/testing.md`) and its coupling report. `testing-discipline` is retired into it. A new `test_graph.py init` writes a minimal `[tool.test_graph]` table into `pyproject.toml` once, shows the change, and refuses if a table exists; the graph keeps refusing to run without one. The module page gives a short start for a project with no promises yet.
2. **A meter that works on install.** Ship the reviewed weights as a default (`templates/skills/_data/meter-models.json`); the meter uses the account file when present and the shipped default otherwise, and its report names which one it used. Keep the account file's precedence, since prices change.
3. **Ship `archive.py`, trimmed**, default-on beside `claim_check.py`: read the Status header, append the plan's cost table, `git mv`, and repoint the archived path in tracked files and allowlist keys. The Decision-wording re-check and the race-guard code go. It loads the Git reader directly (after the helper-pin change) instead of through `link_check`.
4. **The intent tool for everyone.** `intent.py`, `_intent/`, `prune_intents.py` and `intent-README.md` move to default-on. The Tier 2 claim guidance moves into the coordination section of `templates/core/dev/agent_collaboration.md`, worded for any project where agents overlap. `coordination-tiers` is retired with an upgrade step that keeps an adopter's installed files; Tier 3 is dropped.
5. **Cairn-only stays Cairn-only:** `graph_release.py` (with the v0.10 release module), `consumer.py`, `vm.py`.
6. **Repair `test_own_only_dev_scripts_are_not_shipped`** (`tests/test_notice_install.py`), which lists `scripts/` paths that no longer exist and so cannot fail; it lists the real Cairn-only tools after this change.

What it touches: the installer's module table and profiles (`install/_scaffold/config.py`), templates, the graph tools' self-location (they must run from an adopter's `dev/tools/`), upgrade for the retired modules, the shipped docs. What it costs to keep: the graph and meter become adopter-facing, so their behaviour changes need upgrade notes.

What could go wrong: the graph's defaults suit Cairn's layout and misjudge another project's; `init` gives a table the adopter must tune. An adopter running non-Python tests gets the module's guidance but not the tools.

## Rationale

The graph is what makes Cairn's promise-based testing work; shipping the guidance without the tool leaves adopters with comments. The meter and claims both exist to save effort, and both are half-installed today.

## Alternatives considered

- **Keep the v0.10 date for the graph.** Adopters wait another release for the part of Cairn that most distinguishes it.
- **Meter tie-ins only for concurrent teams.** Rejected by the Maintainer: "Ship it to everyone".
- **Write the graph table during install.** Editing an adopter's `pyproject.toml` unasked is too invasive; `init` makes it one deliberate step.

## Documentation / doctrine surface

`templates/core/dev/agent_collaboration.md` (coordination section), the new module page, `install/BOOTSTRAP.md` and `install/UPGRADE.md` (retired modules), `docs/methodology/coordination.md` if it names `coordination-tiers`, the README's module list.

## Evidence / verification plan

Measured: the line counts and the archived-plan cost coverage above, from `wc` and the archived plans at `152f6de0`. Shown working by: a fresh install of the Python profile into a scratch project, then `init`, a graph `select` and `run` there; an archive in that project producing a cost table with the shipped weights; an upgrade of an install that had `coordination-tiers` keeping its files; the graph run its edits select on Mac, Linux and Windows. modflow_tools, which already runs a graph, is the natural first real adopter; that step is the Maintainer's.

## Signals the change is wrong

A fresh Python install cannot reach a green graph without hand-editing beyond `init`; or the shipped weights are applied silently where the account file was meant to win.

## Scope delta

**Scope delta**: preserved
