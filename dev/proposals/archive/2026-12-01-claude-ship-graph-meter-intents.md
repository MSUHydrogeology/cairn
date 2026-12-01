# Ship the test graph, a working meter and the intent tool to adopters in v0.9

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `install/SAFETY.md`, `release/RELEASE_PROCESS.md`

## Decision summary

Every Cairn install gets three things it lacks today. **The test graph**: the promise and `Guards:` guidance goes to every project with tests; the selector, runner, pytest plug-in, certifier, coverage, environment and roster tools go to Python projects, with `test_graph.py init` writing a complete default table, a configurable `pythonpath` for `src/` layouts, and the Cairn-only release and roster paths cut from shipped commands. **A meter that ties cost to plans**: default model weights built into `meter.py` (the account file still wins), and `archive.py` to write each plan's cost table; reading provider logs still needs the adopter's consent. **The intent tool for every team**: claims and `stage` ship default-on, its read of Claude's agent logs runs only under the meter's consent, and its commit hooks stay an opt-in step. **The rules that make agents use them** ship with them, in the shipped collaboration rules and a shipped testing rules page. The `coordination-tiers` and `testing-discipline` modules are retired, with an upgrade step that keeps installed files. Release certification, the Consumer and the VM tool stay Cairn-only.

Proposed paths: `templates/modules/default-on/test-graph.md`; `templates/skills/_data/meter-models.json` (first draft only, superseded by the built-in default; see the Response)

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

## Review -- Claude (Reviewer, fresh) -- 2026-12-01

**Tier**: Security Review

The proposal sets out to give every adopter the graph, a priced meter and claims. The direction is taken as given. This review checks how the packaging carries it out. I read the code at `4084c827`. I also copied the graph tools into a scratch git project with `src/pkg` and `tests/`. The only real run was `select` and `run --files` there, and I did not run `certify`. I ran no test suite. Not covered: Windows, the upgrade code paths (read, not run), the pulse and goodnight reports.

**Findings** (each: evidence, then the fix)

1. **`init` as described will not produce a working table.** `_CONFIG_KEYS` (`dev/tools/test_graph.py:2883`) lists 17 required keys, and `_validate_table` refuses a table missing any. In the scratch project, `[tool.test_graph]` with only `roots` gave "refused: root_files: the key is absent". After I added the other required keys, it gave "refused: canary_folders: at least one folder" (checked at `test_graph.py:2992`). `[tool.test_graph]` also needs a `tests` root and a package or code root (`test_graph.py:3001`). Fix: have `init` detect the tests folder and the package or `src/` folders, write every required key with a comment on each, and refuse when it cannot detect a tests folder. Better still, make the empty and zero-length keys optional in `_validate_table` so the written table is short. Also say what `init` does when no `pyproject.toml` exists (a non-Python-packaging project): it creates one holding only that table. A shipped default file would not fix this, since the roots differ per project.

2. **A `src/` layout cannot import its own package.** The runner sets `PYTHONPATH` to the checkout root (`test_graph_run.py:1833`) and refuses any pytest `pythonpath` setting other than the root (`:2734`). In the scratch project, `from pkg import f` with the code in `src/pkg` failed at collection with ModuleNotFoundError. Only an editable install would work. Fix: either allow `pythonpath` entries under the root, or have `init` and the module page say plainly that `src/` layouts need `pip install -e .` first.

3. **The first run needs a flag named for the Maintainer.** `run --files` refused with "the whole graph requires --maintainer-approved" (`test_graph_run.py:2986`, `:3014`). An adopter's first command fails for a reason their own docs do not explain. Fix: name the flag's meaning in the module page's start section, or default it for adopters. The tool also prints "the board is empty", a term adopters have not met.

4. **`addopts` with xdist is refused, and no-xdist is fine.** Without xdist, the runner only adds `-n` when the user asks (`test_graph_run.py:1809`), so the missing-xdist case works. But the plugin refuses "unrequested worker modes" (`test_graph_plugin.py:118`), so an adopter whose own pytest settings carry `-n auto` is refused. The settings check also refuses `-o` and `--override-ini` in `addopts` (`:2736`). Fix: list these two limits on the module page, and have `init` warn when it sees `-n` in `addopts`.

5. **Cairn-only code is still reached from shipped tools.** `graph_release` is imported at `test_graph_run.py:1989` and used on the `certify` path (`:2190`, `:3583`) and when `certificate` is set (`:1826`). A shipped tree without it would raise ModuleNotFoundError there. I did not run that path with a populated board (an empty one refused earlier). `test_graph_roster.py` reads `tests/security_manifest.py` (`:165`) and the Cairn-specific `release_only` groups. The scratch project showed the roster is not loaded unless the table exists ("this check requires Cairn's test roster"). Fix: ship the roster only if an adopter needs a roster; otherwise leave `test_graph_roster.py` Cairn-only and make the `roster` and `certify` verbs refuse with one plain sentence when the module is absent. List exactly which of the seven tools ship, and say why `certify` is in the shipped set. Add the missing `tests/check_cairn.py:904` list change to the file list.

6. **The shipped weights file must not go through the project-containment rule.** `load_models_config` (`dev/tools/meter.py:647-660`) refuses any weights file inside a configured project or source root. A default at `templates/skills/_data/meter-models.json` installs to `.agents/skills/_data/` (`install/_scaffold/config.py:949` pattern), which is inside the adopter's project. So the fallback either trips the refusal or has to bypass it. Bypassing it means project-editable data sets prices, the very thing the rule prevents. Fix: embed the default in `meter.py` as a constant (it is already installed byte for byte, hash-locked and identical in `templates/skills/_lib/meter.py`), validate it through `validate_models_config_bytes` (`:453`), and keep the account file winning. Add the price date to the report's "used default weights" line, since the prices are dated 2026-12-01 and age.

7. **"Works on install" overstates the meter.** Reading provider logs still needs the consent file `~/.cairn/meter.json` (`load_config`, `meter.py:425`; a missing file means disabled, and `archive.py:135-138` returns "Meter collection is disabled"). Default weights do not change that, and the proposal creates no consent file (it says the meter "installs byte for byte, creating no consent file", `meter.py:16`). Fix: say in the module page and summary that an adopter must write the consent file first, and have the start text give the one command. Also state what the first report shows with default weights and no consent (cost unknown, not zero).

8. **Intent tool: it reads provider session logs with no consent step.** `_intent/identity.py:188` and `:208` read `~/.claude/projects/*/<session>/subagents/agent-*.jsonl`. `_own_claude_agent_id` reads the last 256 KB of those transcripts (`:210-213`) and is called from `:274-275` with no check of `~/.cairn/meter.json`. It also reads `~/.cairn/agent.json` (`:109-117`). Today that code runs only in teams that chose `coordination-tiers`. As default-on, it runs on every adopter's `claim`, including accounts that never agreed to the meter. Fix: gate the transcript read behind the same consent (or behind an explicit `agent.json` setting), and fall back to an environment-only identity without it. Put one planted case in the plan (a session folder present, consent absent, no file read).

9. **Hooks: the proposal does not say whether they install by default.** The scaffold's promise is that it "never mutates .git/hooks" (`install/_scaffold/cli.py:778-790`); `install-hook` and `install-precommit` are a Day-1 step the adopter runs (`_intent/hooks.py:157-166`). "Default-on" can mean tools only or tools plus hooks. Hooks that run `python dev/tools/intent.py` on every commit execute whatever is in that file at commit time. So a pulled change to `dev/tools/` runs code on the next commit. That is the same trust as the install lock, but it should be stated. Fix: say tools-only default-on, hooks stay an adopter command, and the recommendation text moves from the `coordination-tiers` branch (`cli.py:778`) to a default branch. Say whether claims without the post-commit hook leave stale claims (the pruning guidance should cover it).

10. **Archive: the "trim" adds work, and the loader matters.** `archive.py` imports `link_check` (`:24`), which is team-gated (`config.py:1271`). Use of `link_check._GIT_READ` gives a hash-verified load (`link_check.py:104-119`). A plain `import git_read` would lose that check. Fix: load `dev/tools/git_read.py` by path with the same verification. The cost table also needs `import meter` (`archive.py:132`), which already installs at `dev/tools/meter.py` (`config.py:946`). Also, archive has no code that repoints paths in tracked files or allowlist keys (`grep` for repoint, rename, allowlist: none), so item 3 of the proposal adds new behavior, not a trim. Either say it is new and give it a test home, or drop it. The `dev/plans`, `dev/proposals` and `dev/strategy` folders it hard-codes (`:49-55`) are installed (`config.py:572-576`).

11. **Retiring two modules touches more than the proposal lists.** Beyond `install/_scaffold/upgrade.py` and `config.py`:
    - `upgrade.py:517` and `:595`: add both names to `retired_modules`, or the upgrade reports them as removed modules (`:1367`) and retires their files. Add `_RETIRED_INSTALLS` rows (`:53`) only for the files that should go; `intent.py`, `_intent/` and `prune_intents.py` must stay.
    - `upgrade.py:1994`: `init-lock` infers `concurrent-single-type` from `dev/modules/coordination-tiers.md`. Without the file every adopter infers `single`.
    - `config.py:1170-1203`, `:1253`, `:1467` (the `.gitignore` seed for `dev/intents.jsonl`), `:1568`, `:1572`, `:1713-1730`, `:1765-1785` (profiles), `install/_scaffold/install.py:300` and `:1877` (the `coordination-additions` slot supplier, which would then mark the slot "N/A"), `install/_scaffold/layout_catalog.py:42-114`, `templates/skills/_lib/session.py:2036` and `:2070` (the "not installed" warnings), `incident-trackers.md:59-69`, `claim-check.md:228`, `install/BOOTSTRAP.md:160`, `:196`, `:503`, `:849`, `install/fidelity-check.md:159`, `:369`, `install/profiles/*.yml`, `install/dimensions/README.md:91-111`.
    - Lost with `testing-discipline`: `test_coupling.py` (stays only if folded in), the tier scheme, contract-test and mutation guidance (`testing-discipline.md` lines 7-80), the module's link from `dual-language-tests.md:13`, and `templates/core/dev/method-background.md:7`, `:37`, `:51`. Say which of these survive.
    - The gate changes meaning: `testing-discipline` applied to any project with tests at moderate or higher complexity. The new module applies only to Python projects. A non-Python scientific project (R, Fortran) loses the guidance (promise blocks, tiers) it has today, even though the tools cannot help it. Fix: split the guidance (every project with tests) from the tools (Python only).

12. **Missing from the file list:** `tests/check_cairn.py:904-910` (the Cairn-only list; the proposal names only the install test), `install/fidelity-check.md`, `install/dimensions/README.md`, `install/phase-0/README.md:50`, `install/on-ramp/README.md:80`, `templates/core/dev/method-background.md`, the module-count gate in `tests/check_cairn.py` if it counts modules, and `dev/tools/` twins for the three new templates. Say who owns the lock repin for the newly hash-pinned Python templates.

**Security summary.** The graph widens nothing past what the adopter's pytest already runs, and it refuses unrequested workers and pytest redirection (`test_graph_run.py:2727-2740`). The two real widenings are finding 8 (transcript reads without consent) and finding 6 (weights data read from inside the project). Finding 9 is a statement to add. No new refusal is proposed, so the attacker-and-input check is not triggered. I did not run a planted bad input.

**Foundations** (one line each):

1. **Should this happen as framed?** Yes, with the splits above: guidance for every project, tools for Python, hooks left as an adopter step.
2. **How does it fit the project?** It reuses the install and upgrade machinery for retired modules (`upgrade.py:517`), but touches more files than listed (findings 11 and 12).
3. **Best alternative.** Ship the graph with an `init` that detects the layout and fewer required keys, and ship the weights inside `meter.py`.
4. **What would show it wrong.** A fresh Python install that needs more than `init` plus an editable install to reach green (finding 1, 2), or a claim in a project that never agreed to the meter reading its session logs (finding 8).

Does any rule weaken or disappear? Yes, one: the claim guidance is rewritten in the default collaboration rules and the typed-event tier is dropped, which the proposal says. The rule I cannot confirm is preserved is the scaffold's "never mutates `.git/hooks`" promise (finding 9).

## Response -- Claude (Developer) -- 2026-12-01

All five findings are right; the Decision summary is rewritten to match.

1. *Graph in an adopter project.* `init` writes all required keys (`dev/tools/test_graph.py:2883`) with working defaults, including one canary folder; the runner takes a configured `pythonpath` so a `src/` layout imports (`dev/tools/test_graph_run.py:2734`); the shipped commands stop reaching `graph_release` (`:1989`) and the roster's read of `tests/security_manifest.py` (`dev/tools/test_graph_roster.py:165`), which stay Cairn-only. The first run needs `--maintainer-approved` like any run over ten files, which is the approval rule working; the module page says so, and that `-n` belongs on the command line, not in `addopts`.
2. *Weights.* Built into `meter.py` as its default table; `~/.cairn/meter-models.json` still wins when present; a weights file inside a project stays refused (`dev/tools/meter.py:647`). "Works on install" is corrected: the consent file `~/.cairn/meter.json` is still required, offered at an attended session start as today.
3. *Privacy and hooks.* The intent tool's read of `~/.claude/projects/*/subagents/*.jsonl` to name a delegated agent (`dev/tools/_intent/identity.py:188-275`) runs only when the meter's consent file is enabled; without it `stage` records the session and says so. Installing the commit hooks stays an adopter step.
4. *Archive.* It loads the Git reader by path like every tool after the helper-pin change, and imports nothing from a team-gated module. Link and allowlist repointing is new behaviour, named as such in the plan.
5. *Retirement and coverage.* The plan lists every reader of the two modules the reviewer found (`install/_scaffold/upgrade.py:517`, `:1994`, `install/_scaffold/config.py` seeds and gates, `install/_scaffold/install.py:300`, `:1877`, `session.py` warnings, `install/BOOTSTRAP.md`, `install/fidelity-check.md`, `install/_scaffold/layout_catalog.py`, `templates/modules/team-gated/dual-language-tests.md:13`, `templates/core/dev/method-background.md`, `tests/check_cairn.py:904`). Guidance goes to every project with tests; only the tools are limited to Python.

## Maintainer addition -- 2026-12-01

> "Rules to use these tools also need to ship. Is that in the proposal?"

It was only partly. Added as item 7: the working rules ship with the tools, worded for adopters, in `templates/core/dev/agent_collaboration.md` and a shipped testing rules page beside it. Testing: write promise blocks and narrow `Guards:` lists; close each plan with a graph run of the tests its edits select; a run over ten test files needs the Maintainer's approval of the host and file list, then `--maintainer-approved`; a green graph certifies. Intents: claim before editing, by explicit path; commit with the paths on the commit line; release stale claims; run `stage` when starting a plan step. Archiving: archive finished plans and proposals with `archive.py` from the main checkout, so the cost table is written. The source is Cairn's own `dev/rules/testing.md` and `dev/agent_collaboration.md`, trimmed to what an adopter needs.

## Decision -- Maintainer -- 2026-12-01

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim (chosen in chat from the options offered):

> "Accept (Recommended)"

The option read: accept as revised with the rules; a plan with one plan review, then implementation and the closing graph runs.

Scribed by Claude (Developer), 2026-12-01.
