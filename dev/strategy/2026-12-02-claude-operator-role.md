<!-- claim-check-allow: dev/rules/run_rules.md, dev/rules/model_runs_for_plans.md, dev/rules/code_and_design.md -->
<!-- Those three paths are in LHM's tree, not Cairn's. -->
# A stronger Operator: running and validating scientific software

**Author**: Claude Opus 5.5 (Strategy)
**Model**: Claude Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-02
**Status**: draft
**Type**: product-strategy
**Surfaces this would feed**: v0.10 step 5 in [`dev/PLANNING.md`](../PLANNING.md) (scientific-software dimensions, [#19](https://github.com/MSUHydrogeology/cairn/issues/19)); the [adoption levels](2026-12-02-claude-adoption-levels.md) triggers; `OPERATOR.md`, the role roster and the optional run rules in the shipped templates

## Summary

Cairn defines the Operator mostly by what it may not do. Both adopters have meanwhile built the Operator's real working surface: a command-line interface (CLI) that can do everything the notebooks can, run rules, and commands that compare runs and score the model against observations. They reached the same design independently. Cairn should harvest it: give the Operator a positive definition of its work and authority, ship guidance for a project's CLI and run records, and treat comparison and evaluation commands as where scientific validation happens. This is guidance first, with no new Cairn tool until a second need appears. It authorizes no work.

## The question

The Maintainer, 2026-12-02: "Another big focus of my development has been creating command line interfaces in the Operator role. I want to strengthen that role significantly. This goes along with the scientific validation components."

## Method

In Cairn at `b77ef3e1`, I read `templates/core/OPERATOR.md`, the role roster in `templates/core/dev/agent_collaboration.md`, the optional run rules in `templates/core/dev/rules/README.md`, and [#19](https://github.com/MSUHydrogeology/cairn/issues/19). In LHM at `0a2f60742` I read `RULES.md`, `dev/rules/run_rules.md`, `dev/rules/model_runs_for_plans.md`, `dev/rules/code_and_design.md` and the Decision summaries of five CLI and evaluation proposals. In modflow_tools at `d0d67724` I read `modflow_tools/cli.py`'s command list, the archived CLI parity plan and `_workflow_contract.py`. Not done: I did not run either CLI, read the user guides, or read modflow_tools' rules in depth. The direction is wrong if a third project's Operator work looks nothing like these two.

## Findings

**1. Cairn's Operator is a list of stops.** `OPERATOR.md` is 170 words. It says Operators run existing software under run rules, edit no tracked file, and stop before development. The roster gives the role three lines and calls it optional. No module installs or offers it. Nothing says what an Operator is for, what it produces or how it reports.

**2. Both adopters made the CLI the Operator's interface.**

- **LHM.** A standing rule: "Every notebook capability also gets a CLI path … so that an agent can run LHM end to end unattended" (`dev/rules/code_and_design.md`). On how options are split, the Maintainer, 2026-11-21: "Given that agents should be doing the equivalent of custom scripting (which a CLI call is) the config file should contain all options other than control options that determine which functions are run". One-time choices go in an override file stacked on the region's config, which is never edited.
- **modflow_tools.** A 1,973-line CLI with 14 commands, and a catalog of workflows. Each workflow reaches a `contracted` stage once its notebook and CLI forms agree; seven are contracted.

**3. LHM's run rules are the Operator's working agreement.** `RULES.md` carries them as bright lines (382 words); `dev/rules/run_rules.md` gives their reasons (1,229 words). The rules:
- Use the right environment.
- Put temporary files in one agreed place.
- A run is a new named config, never an edit.
- Never overwrite an input or another run's files.
- Rebuild only what changed, and say why each input was rebuilt or reused.
- Never put a short timeout on a long run.
- Move files aside, never delete them.
- Stop only processes you started.
- Keep each region's values private.

Little of this is specific to hydrology.

**4. Scientific validation is done through Operator commands.** LHM's `postprocess --compare` compares two runs. `postprocess --snow` scores modeled snow against station depth, SNODAS and MODIS. LHM's rules for plan runs: a run answers a question and is not a test; evidence comes from a checkout at a fixed commit; inputs are held tight; outputs get named allowances. An unexplained difference is a finding, never something to relax away. #19's "domain-validity lens" and "result → commit + inputs + config chain" describe the same thing from above.

**5. A missing CLI option is how the CLI grows.** LHM's option-parity proposal began when, in the Cedar rebuild, "the Operator called the function directly" because the command lacked an option. The fix was to the CLI, not a standing exception.

## Options

1. **Do nothing.** Each project keeps inventing the Operator; the third adopter starts from 170 words.
2. **Guidance only (recommended first).** An Operator module: a positive role definition, a run-rules starter, CLI guidance, and a run record. No Cairn code.
3. **Guidance plus small tools:** a run-record writer, or a check that notebook and CLI options match. Worth it only once two projects want the same tool.
4. **Ship a CLI framework.** Rejected: each project owns its CLI and its choice of library.

## Recommendation

Take option 2 in v0.10 step 5, with #19, since this is the working half of that issue.

**An Operator module**, offered when a project has a CLI entry point or run rules in `RULES.md`, at any adoption level. A notebook project's analyst is an Operator too. It holds four parts.

1. **The role, stated positively.**
   - **Its work:** run the software through its supported interface, produce results and evidence, and report what it ran.
   - **Its authority:** any supported command under the run rules, writing only to run, output and scratch folders. A run a reviewed plan names needs no further permission; an unplanned run is asked for.
   - **Its duty when the interface falls short:** file the gap as a defect or request. It does not reach around the interface: no direct function calls, and no edits to tracked configs.
   - **Its stops:** keep today's.
2. **A run-rules starter.** The generic core of LHM's rules (finding 3) as a fill-in `RULES.md` section, with each project adding its own domain rules.
3. **CLI guidance.**
   - Every notebook capability gets a command.
   - The command line carries control options only; parameters live in config.
   - One-time choices are override files stacked on a base that is never edited.
   - Commands write only new files and refuse to overwrite.
   - Comparison and evaluation against observations are commands, not hand scripts.
4. **A run record.** Each run, or each brief that reports one, states the commit, the config stack, each input rebuilt or reused and why, the result, and for a comparison the Base it was read against and any allowances. This gives #19 its provenance chain without a new tool.

**Order.** The role and run-rules starter first, since they are text. Then the CLI guidance and run record, harvested from both adopters with a check that each item appears in both. Tools only when a second project asks.

**Residual risk.** Guidance about another project's CLI can drift into design advice Cairn cannot check. Keep it to the five rules above. The run record must not leak private region values into tracked files.

## Open questions

- Whether "Operator" still fits a scientist's analyst agent, or the role needs a plainer name.
- Whether an Operator may write untracked analysis scripts. LHM's rules already expect "an analysis script you write".
- Where run records live: in the private run folder (LHM's `Config/cli_results`), in `dev/measurement/`, or both, with only non-private fields tracked.
- How the CLI-parity state is recorded: modflow_tools' workflow catalog, or LHM's rule alone.
- What the Operator's trigger reads when a project has no packaged entry point, only notebooks.

## Fold-up note

N/A: this note is about Cairn's own design; its sources are two adopters.
