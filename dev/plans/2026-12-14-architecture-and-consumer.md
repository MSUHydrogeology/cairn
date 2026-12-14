# Plan: Ship Architecture with Code Map and the Consumer

**Source proposal**: [Architecture and Consumer](../proposals/archive/2026-12-14-codex-architecture-and-consumer.md)
**Status**: implementing
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual dba0e750c (Codex, 2026-12-14), plan security f7758674c (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Build summary

Install one Architecture command with the optional architecture module and give the Consumer a read-only discovery command and a portable removal check.

Proposed paths:
- `templates/modules/team-gated/consumer.md`

## What exists

The [package plan](archive/2026-12-12-code-map-package.md) already separated scan, analysis, storage and dispatch. Reuse Code Map's checked byte loader, isolated workers, bounds and common Git cache. The unused-definition scan in [quality_gate](../../tests/quality_gate.py) compares Python names across files. Adapt that idea during the existing parse. Its test-only roots, whitelist and unbounded reads do not suit an installed tool. Reuse the Consumer's Git comparisons, duplicate checks, fault comparisons and removal accounting. The [link checker](../tools/link_check.py) owns Markdown parsing.

**Planned symbols.** Keep existing promises on moved owners. New and extended entries follow.

| Symbol | Job |
|---|---|
| `architecture.main` | Extend map dispatch. Under isolated Python route map, discover or check to fixed installed components. Refuse missing or redirected inputs. |
| `analysis.parse_source_worker` | Extend the existing parser to return exact reference names for discovery without executing source. |
| `discovery.discover` | New. Report private Python definitions with no apparent use, locations, reasons and missing evidence. |
| `checks.check` | Extend the existing checker. Verify protected inputs, stale references and the removal ledger for matched committed inventories. Report incomplete coverage explicitly. |
| `_controls` | New. Validate the independent reviewer's baseline and compare protected entries against both Git trees. |
| `_inventory` | Extend existing collection validation to use project roots and keep complete case identities. |
| `markdown_links.file_anchors` | Reuse heading recognition and duplicate handling for the checker and link tool. |
| `module_specs` | Extend installer mapping lookup to include one shared parser when either module needs it. |

## The work

1. **Map and discovery.** Move Code Map under `dev/tools/_architecture/` in `code_map/`. Use the `map` command in `dev/tools/architecture.py` with all existing flags. Dispatch internal workers as before. Load only fixed components from the tool installation through the existing startup and session readers, including for `consumer discover --root PATH` and `consumer check --base START --head CANDIDATE --evidence FILE`. Keep map results and cache keys stable. Pass bounded discovery facts to sibling `consumer/discovery.py`. Discovery bypasses cache lookup, creation and publication entirely, including in workers. Keep ordinary map caching. The launcher supplies the checked Git reader and shared Markdown parser to the checker and calls `checks.main(argv)` with arguments after `consumer check`. Include private top-level definitions, names, attributes and imports. Flag indirect use for human inspection. Report omissions, unavailable languages and limits without concluding an item is unused. No graph or Meter import for discovery.
2. **Check.** Move the Git checker to `consumer/checks.py`. Use the independent reviewer's evidence bound to the base commit, listing required host and recipe pairs and how they were collected. Require every pair even if another covers the same files. Use that evidence for test roots, protected files, policy sources and coverage gaps. Validate literal repository paths against the starting tree. Preserve host and recipe matching, changed-test coverage, parameter identities and nonblank rule comparisons. Accept project inventories with path and test identity. Require direct review for unknown marker conventions, implicit controls and unsupported references. Return incomplete with reasons on gaps, never clean. Require the guide, launcher, package, startup helper, session package, Git reader and shared parser unchanged from the start, including membership and modes. Preserve Cairn's manifest and security tier checks whenever the starting tree has the manifest. A candidate cannot reconfigure protection. Use bounded Git and file reads and no project code.
3. **Install.** Move the shared heading and link parsing from the link checker to `dev/tools/markdown_links.py` and `templates/modules/team-gated/markdown_links.py`. Use one owner in the resolved module set across manifest, install, integrity and upgrade. Update installer config, layout and upgrade handling, lock, ownership check, notices and retirement of known unedited released files. Preserve edited files and report conflicts. Register `templates/modules/team-gated/architecture.py`, `templates/modules/team-gated/_architecture/` and `templates/modules/team-gated/consumer.md`. Keep tool twins identical.
4. **Guides and integrations.** Preserve the four checks, age, restore and approval rules, independent verification and checkout hand-back in the portable guide. Run the checker and all its readers only from a clean checkout of the approved start commit. Include an empty record, discovery limits and one example of an obsolete helper and an obsolete instruction. Keep Cairn-specific protections and graph requirements in local guidance. Update the architecture guide, [human guide](../../docs/code-map.md), planning and review instructions, release sweep, live callers and changelog. No new doctrine. Adjust narrow Guards, public Promises and the fixtures with each move.

## Scope check

All Step 31 outcomes apply. No test selection change, automatic removal, live Consumer pass, shared language extraction or new permanent test suite.

## Shown working

- Use the existing Code Map security and outline tests, Consumer cases, install component, reference script, notice and layout upgrade checks through the Cairn graph. Compare map outputs and cache reuse. Check the cold Git directory for writes after discovery. Compare map --outline for a MATLAB and Python fixture with the graph installed against the captured pre-move output. Check all twins, installed ownership, links, claims, snippets, neutrality and prose integrity.
- In disposable installations exercise Architecture alone, both modules, link checking alone and neither. Compare Python discovery with and without graph readers, an unsupported language, a known unused helper and a registered callback. Check an upgrade from the released layout and a conflicting edited file.
- Use matched disposable commits with tests outside the default folder. Demonstrate an accounted removal, an unrecorded cut, an implicit protection and refusal of a changed protected file. Try changing only a reader in the candidate. Omit a required host and recipe while still covering its files elsewhere. Require refusal or explicit incomplete coverage. Use the existing negative cases where they answer these questions. No scientific output changes.

## Review outcomes

1. Usual 1 taken. Step 1 excludes discovery from the cache and verification inspects a cold common Git directory.
2. Usual 2 taken. Compare the graph-present mixed-language outline before and after the move.
3. Security 1 taken. Steps 2 and 4 bind tool dependencies to the approved starting checkout. The negative case changes one dependency.
4. Security 2 taken. Step 2 checks the starting inventory of required host and recipe pairs. The negative case omits one.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
