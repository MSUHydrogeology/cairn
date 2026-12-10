# Adoption levels: what a project needs at each size

**Author**: Claude Opus 5.5 (Strategy)
**Model**: Claude Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-02
**Status**: draft
**Type**: product-strategy
**Surfaces this would feed**: v0.10 rows in [`dev/PLANNING.md`](../PLANNING.md) ("Clarify what Cairn adds, what it installs, and how to try it", "Offers when something passes its budget", the release module, the code-architecture strategy note, the layout page); the installer's presets and default-on list

## Summary

Cairn should describe adoption as five levels, from a notebook with an `AGENTS.md` to a hosted service. A level is a starting set of modules; each module is also offered on its own when the event that makes it useful happens. Result checks and keeping secrets out of Git hold at every level. A project Cairn joins late is placed by what is already in it, not started at level 1. Today the smallest install sits near level 3, so the main work is a real level 1. Moving between levels must be cheap both ways. This note folds in and replaces the 2026-11-16 note on grown projects. It is direction for v0.10 and authorizes no work.

## The question

The Maintainer, 2026-12-02, proposed five levels: (1) an `AGENTS.md`, some conventions and light proposals only, for scripts or notebooks; (2) the same with the full lifecycle; (3) intents, metering and testing; (4) security and architecture review; (5) web access, hosting security and higher-assurance software. "Remember, this is for scientific software, not commercial aircraft control systems or anything."

Later the same day: doc-drift prevention is "a Level 4 (large code)"; "security-verification might need elements at level 1"; moving "needs to be cheap, and the structure of the dev/ folder needs to be flexible enough to change without breaking everything"; "The meter should sit by default at Level 3"; "The test graph should not stay on by default--though we need a trigger that detects when it should be"; and "let's not forget about legacy projects that Cairn joins."

## Method

Measured at `6ffafdcb`: the installer's `_DEFAULT_ON_MODULES` and `_PRESETS` in [`install/_scaffold/config.py`](../../install/_scaffold/config.py), the module list in `templates/modules/`, the legacy-agent and rules-folder offer text, and word counts by `wc -w`. The grown-projects findings (LHM and modflow_tools, 2026-11-16) are carried from that note, now [archived](archive/2026-11-16-claude-guidance-for-grown-projects.md). Not done: no install run at any level, no adopter tree re-read. The direction is wrong if projects that start small rarely grow, or if their needs do not follow events a tool can see.

## Findings

1. **The smallest install is about level 3.** Every install gets eight modules, including work intents and the test graph (default-on since 2026-12-01), and a 4,842-word development guide describing the full lifecycle.
2. **The presets miss what matters most for placement.** Three presets sit on six axes: age, size, complexity, language count, human team, agent team. A trust boundary is assumed inside one preset, not asked. What a wrong result costs is not modeled.
3. **Grown projects built what Cairn lacked.** In November LHM's rules folder grew to 10,523 words in 13 files; both adopters wrote their own testing-by-part rules and their own release rules ([#82](https://github.com/MSUHydrogeology/cairn/issues/82), [#83](https://github.com/MSUHydrogeology/cairn/issues/83)).
4. **One trigger already ships.** Session start offers rules-folder guidance once `dev/rules/` passes 5,000 words.
5. **Moving is costly because of the folder.** The v0.9.1 upgrade defects ([#107](https://github.com/MSUHydrogeology/cairn/issues/107), [#108](https://github.com/MSUHydrogeology/cairn/issues/108)) come from renamed modules, a moved documentation plan, retired modules left listed and an old skills link.

## The levels

| Level | Starts with | Offered when |
|---|---|---|
| 1 Notebook | `AGENTS.md`, rules, conventions, session routines, light proposals only, the secrets rule, available host secret scanning, one result check | — |
| 2 Project | the full lifecycle (plans; standard and heavy tiers; independent review), claim check, documentation plan | a second contributor, or code others reuse |
| 3 Team | work intents, the meter, the test graph, model selection | two agents work at once, or the test graph's trigger (below) |
| 4a Large code | architecture review, code map, layout page, doc-drift prevention | the code passes a size or module count |
| 4b Trust boundary | Security Review, Python and content security, security sweeps | credentials, private data or network access |
| 5 Service | API-access security | the project hosts something others call |

Offered below its level by its own trigger:

- **Test graph** (level 3): a Python test suite exists and its run passes a stated time. It leaves the default-on list, so levels 1 and 2 get it only by this trigger.
- **Release guidance:** a version tag or released changelog section exists and the project has no release rule.
- **Rules-folder guidance:** already shipped, at 5,000 words.

**At every level.** A result check: a wrong number is science's main risk, so level 1 keeps at least one recorded known-good result and re-checks it after a change. Secrets and private data stay out of Git: the rule is already in shipped `AGENTS.md`, and the cheap parts of security verification join it at level 1. What a wrong result costs sets the review tier of each change (light, standard, heavy), not the level.

"Light" already names a change tier, so levels use names, not "light" or "heavy".

## Projects Cairn joins late

A legacy project arrives with code, history, tests and habits. Three differences:

- **Placed by evidence.** At install, the same triggers read the existing tree (code size, test suite and run time, version tags, contributors in history) and propose a level plus add-ons; the person confirms. A one-person legacy model can be level 1 with the large-code add-on.
- **The current result is the reference.** Before an agent changes anything, record what the code produces today. Without a known-good answer, today's output is the baseline a change is checked against. The existing legacy-agent module ("ready means more than has a test") is the add-on for load-bearing code nobody fully understands.
- **Fit, don't rearrange.** Cairn adds `AGENTS.md` and `dev/`, merges any existing agent instructions, and turns existing conventions into rules. It never moves the project's code, tests or documentation. Its history is scanned once for committed secrets, a level-1 security element.

## How offers work

Carried from the grown-projects note:

- A trigger is read from the project's own files, cheaply, with no network.
- Cairn offers in plain words, with what the module does and costs; the person decides. Nothing installs itself, and a decline is remembered.
- Generalize only what two adopters converged on.
- Add one trigger at a time and record whether its offer was taken. A noisy offer costs trust.

## Moving between levels

- **A module owns its files** and declares them; adding or removing it touches only those files and one inventory line.
- **A level is only a module list.** Changing level uses the ordinary install and upgrade paths; there is no per-level migration.
- **Paths are found, not assumed:** the root by a marker ([#90](https://github.com/MSUHydrogeology/cairn/issues/90)), modules by declared paths, live links repointed on a move ([#91](https://github.com/MSUHydrogeology/cairn/issues/91)).
- **Stepping down works:** a retired module leaves the project working and its records readable.

## Recommendation

For v0.10, in order:

1. One adopter-facing page: the levels, what each installs, what moves a project up. Generate it from the module list so it cannot drift.
2. A real level 1: the smallest install and a short guide for light proposals only. The most work and the most value; its own proposal.
3. Presets become levels; the axes become placement questions, with trust boundary asked, and legacy placement by evidence.
4. Triggers, one at a time: the test graph's first, as it leaves the default-on list.
5. Folder flexibility (#90, #91) before any change that moves files.

For the architecture work, level 4a needs a cheap form for smaller code; the layout-page trial should test whether the layout page is it.

Not chosen: keeping the presets and only documenting them (they miss trust boundary and the result check), and triggers without named levels (adopters lose a simple starting answer).

## Open questions

- Which parts of security verification sit at level 1 beyond the secrets rule and the one-time history scan.
- How a project without pytest records its result check.
- The test graph's time threshold, and whether it also counts test files.
- Whether level 2's trigger can be read from Git history alone.

## Fold-up note

N/A: this note is about Cairn's own adoption design.
