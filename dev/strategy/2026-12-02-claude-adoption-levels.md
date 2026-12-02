# Adoption levels: what a project needs at each size

**Author**: Claude Opus 5.5 (Strategy)
**Model**: Claude Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-02
**Status**: draft
**Type**: product-strategy
**Surfaces this would feed**: v0.10 rows in [`dev/PLANNING.md`](../PLANNING.md) ("Clarify what Cairn adds, what it installs, and how to try it", "Offers when something passes its budget", the code-architecture strategy note, the layout page); the installer's presets; a later proposal on a lighter shipped guide

## Summary

Cairn should describe adoption as five levels, from a notebook with an `AGENTS.md` up to a hosted service. Each level is a starting set of modules. Each module is also offered on its own when the event that makes it useful happens. Two things run through every level and are not left to the upper ones: checking that results are right, and keeping secrets and private data out of Git. Today the smallest install already sits near level 3, so the main work is a real level 1. Moving between levels must be cheap both ways, which means the `dev/` folder has to tolerate change. This note is direction for v0.10; it authorizes no work.

## The question

The Maintainer, 2026-12-02, proposed five levels: (1) very light, an `AGENTS.md`, some conventions and light proposals only, for projects that start as scripts or notebooks; (2) the same with the full lifecycle; (3) intents, metering and testing; (4) security and architecture review; (5) web access, hosting security and higher-assurance software. "Remember, this is for scientific software, not commercial aircraft control systems or anything."

After discussion: "I think doc-drift-prevention seems to me like a Level 4 (large code). security-verification might need elements at level 1 as you indicate." And on moving between levels: "it needs to be cheap, and the structure of the dev/ folder needs to be flexible enough to change without breaking everything."

## Method

Measured at `6ffafdcb`. I read the installer's default-on list and presets in [`install/_scaffold/config.py`](../../install/_scaffold/config.py) (`_DEFAULT_ON_MODULES`, `_PRESETS`), listed `templates/modules/`, and counted words with `wc -w`. I read the module files for security verification and doc-drift prevention in `dev/modules/`, and two earlier notes: [guidance for grown projects](2026-11-16-claude-guidance-for-grown-projects.md) and [adopter architecture and documentation](2026-11-27-codex-adopter-architecture-and-documentation.md). Not done: no install was run at any level, no adopter tree was read, and no install was measured for size or setup time. What would falsify the direction: adopters who start small and never need more, or projects whose needs do not follow events a tool can see.

## Findings

**1. Today's smallest install is already about level 3.** Every install gets eight modules: reflections, claim check, incident trackers, documentation plan, content security, security verification, work intents and the test graph. The last two became default-on on 2026-12-01. The shipped development guide, `templates/core/dev/agent_collaboration.md`, is 4,842 words and describes the full lifecycle. A notebook project gets all of it.

**2. The installer already has a sizing model, but it is not the one adopters need.** It has three presets (`solo-greenfield`, `collaborative-team`, `high-rigor-legacy`) placed on six axes: age, size, complexity, language count, human team and agent team. Two things the levels depend on are missing from the axes. A trust boundary (credentials, private data, network) is assumed inside one preset rather than asked. What a wrong result would cost is not modeled at all.

**3. One proposed level mixes needs with unrelated triggers.** In level 3, intents matter once two agents work at once. Testing matters once someone depends on the results. The meter matters once someone asks what the agents cost. Level 4 has the same problem: architecture review follows code size, and Security Review follows a trust boundary.

**4. The costly part of moving is the folder, not the modules.** The v0.9.1 upgrade defects ([#107](https://github.com/MSUHydrogeology/cairn/issues/107), [#108](https://github.com/MSUHydrogeology/cairn/issues/108)) come from renamed modules, a moved documentation plan, retired modules left in the inventory and an old skills link. Two open v0.10 items point the same way: find the repository root by a marker ([#90](https://github.com/MSUHydrogeology/cairn/issues/90)) and repoint links when files move ([#91](https://github.com/MSUHydrogeology/cairn/issues/91)).

## The levels

Each level is a starting set. The "Offered when" column is the event that makes a module worth offering at any level.

| Level | Starts with | Offered when |
|---|---|---|
| 1 Notebook | `AGENTS.md`, rules, conventions, session routines, light proposals only (no plans), the secrets rule, one check that a known result still comes out right | — |
| 2 Project | the full lifecycle (plans; standard and heavy tiers; independent review), claim check, documentation plan | a second contributor, or code others reuse |
| 3 Team | work intents, test graph, model selection, meter | two agents at once; a slow test suite; a question about cost |
| 4a Large code | architecture review, code map, layout page, doc-drift prevention | the code passes a size or module count |
| 4b Trust boundary | Security Review, Python and content security, portable security sweeps | credentials, private data or network access |
| 5 Service | API-access security; pointers to outside standards | the project hosts something others call |

**Three things hold at every level.**

- **A result check.** A wrong number is the main risk in science, so level 1 keeps at least one recorded known-good result and checks it after a change. The test graph adds scale at level 3; it does not start result checking.
- **Secrets and private data.** The rule against committing them is already in shipped `AGENTS.md`. Level 1 should also carry whatever part of security verification is cheap and useful for a notebook. Which part is an open question (below).
- **What a wrong result costs.** Exploratory analysis, a published figure and a model that informs a management decision need different assurance at the same code size. This sets how heavy a change's review is (the existing light, standard and heavy tiers), not the level.

**Names.** "Light" already names a tier for one change, so the levels need other names. This note uses Notebook, Project, Team, Large code, Trust boundary and Service.

**Level 5 stays small.** Few science projects host a service, so Cairn builds nothing new for it.

## Moving between levels

Moving up or down must be cheap, or the ladder is only a starting choice. Direction for a later proposal:

- **A module owns its files.** It declares what it installs and where. Adding or removing it touches only those files and one inventory line, never the core.
- **A level is only a module list.** Changing level adds or retires modules through the same install and upgrade paths. There is no separate per-level migration.
- **Paths are found, not assumed.** Tools find the root by a marker (#90) and modules by their declared paths. A move updates live links (#91), so renaming a folder is not a breaking change.
- **Stepping down is supported.** Retiring a module leaves the project working and keeps its records readable.

## Options

1. **Levels as the adopter-facing story, mapped onto presets, with triggers.** (Recommended.)
2. **Keep the six-axis presets and only document them better.** Cheaper now, but the axes miss trust boundary and the result check, and the smallest preset still installs level 3.
3. **Triggers only, no named levels.** Flexible, but adopters lose a simple answer to "where do I start?"
4. **Do nothing.** Notebook projects keep receiving the full apparatus.

## Recommendation

Take option 1 in v0.10, in this order:

1. **One adopter-facing page** naming the levels, what each installs and what moves a project up. This is the board's "what a project needs at each size" item.
2. **A real level 1.** The smallest install and a short guide for light proposals only. This is the most work and the most value; it needs its own proposal.
3. **Presets become levels.** The six axes become questions that place a project on a level and turn on add-ons; trust boundary becomes a question rather than an assumption.
4. **Triggers**, through the existing "offers when something passes its budget" item, one at a time.
5. **Folder flexibility**, with #90 and #91, before any change that moves files.

For the v0.10 architecture work, level 4a also needs a cheap form for smaller projects. The layout page may be that form, and the layout-page trial should test it.

Residual risk: the levels drift from the modules unless the page is generated from the module list.

## Open questions

- Which parts of security verification belong at level 1: the secrets rule alone, an on-demand secrets scan, or content security's standing text?
- Where the meter sits: level 3, or offered at any level when cost questions start.
- Whether the test graph should stay default-on, since it needs Python and pytest and a notebook project may have neither.
- How a level 1 project records a result check without the test graph.
- Whether the earlier [guidance for grown projects](2026-11-16-claude-guidance-for-grown-projects.md) note should be folded into this one and archived.

## Fold-up note

N/A: this note is about Cairn's own adoption design.
