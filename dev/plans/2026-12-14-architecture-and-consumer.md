# Plan: Ship Architecture with Code Map and the Consumer

**Source proposal**: [Architecture and Consumer](../proposals/archive/2026-12-14-codex-architecture-and-consumer.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Build summary

Install one Architecture command with the optional architecture module and give the Consumer a read-only discovery command and a portable removal check.

Proposed paths:
- `dev/tools/architecture.py`
- `dev/tools/_architecture/`
- `dev/tools/markdown_links.py`
- `templates/modules/team-gated/architecture.py`
- `templates/modules/team-gated/_architecture/`
- `templates/modules/team-gated/markdown_links.py`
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

1. **Map and discovery.** Move Code Map under `dev/tools/_architecture/` in `code_map/`. Use the `map` command in `dev/tools/architecture.py` with all existing flags. Dispatch internal workers as before. Load only fixed components from the tool installation through the existing startup and session readers, including for `consumer discover --root PATH` and `consumer check --base START --head CANDIDATE --evidence FILE`. Keep map results and cache keys stable. Pass bounded discovery facts to sibling `consumer/discovery.py`. Keep these separate from older cache rows. Include private top-level definitions, names, attributes and imports. Flag indirect use for human inspection. Report omissions, unavailable languages and limits without concluding an item is unused. No graph or Meter import for discovery.
2. **Check.** Move the Git checker to `consumer/checks.py`. Use the independent reviewer's evidence bound to the base commit for test roots, protected files, policy sources and coverage gaps. Validate literal repository paths against the starting tree. Preserve host and recipe matching, changed-test coverage, parameter identities and nonblank rule comparisons. Accept project inventories with path and test identity. Require direct review for unknown marker conventions, implicit controls and unsupported references. Return incomplete with reasons on gaps, never clean. Require the guide, launcher, package and shared parser unchanged from the start, including membership and modes. Preserve Cairn's manifest and security tier checks whenever the starting tree has the manifest. A candidate cannot reconfigure protection. Use bounded Git and file reads and no project code.
3. **Install.** Move the shared heading and link parsing from the link checker to `dev/tools/markdown_links.py` and `templates/modules/team-gated/markdown_links.py`. Use one owner in the resolved module set across manifest, install, integrity and upgrade. Update installer config, layout and upgrade handling, lock, ownership check, notices and retirement of known unedited released files. Preserve edited files and report conflicts. Register `templates/modules/team-gated/architecture.py`, `templates/modules/team-gated/_architecture/` and `templates/modules/team-gated/consumer.md`. Keep tool twins identical.
4. **Guides and integrations.** Preserve the four checks, age, restore and approval rules, independent verification and checkout hand-back in the portable guide. Include an empty record, discovery limits and one example of an obsolete helper and an obsolete instruction. Keep Cairn-specific protections and graph requirements in local guidance. Update the architecture guide, [human guide](../../docs/code-map.md), planning and review instructions, release sweep, live callers and changelog. No new doctrine. Adjust narrow Guards, public Promises and the fixtures with each move.

## Scope check

All Step 31 outcomes apply. No test selection change, automatic removal, live Consumer pass, shared language extraction or new permanent test suite.

## Shown working

- Use the existing Code Map security and outline tests, Consumer cases, install component, reference script, notice and layout upgrade checks through the Cairn graph. Compare map outputs and cache reuse. Check all twins, installed ownership, links, claims, snippets, neutrality and prose integrity.
- In disposable installations exercise Architecture alone, both modules, link checking alone and neither. Compare Python discovery with and without graph readers, an unsupported language, a known unused helper and a registered callback. Check an upgrade from the released layout and a conflicting edited file.
- Use matched disposable commits with tests outside the default folder. Demonstrate an accounted removal, an unrecorded cut, an implicit protection and refusal of a changed protected file. Use the existing negative cases where they answer these questions. No scientific output changes.

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

Reviewed plan at `d4bff4b84`. I found one conflict with the accepted read-only discovery promise and one missing check of an accepted map outcome.

1. **Discovery can write the cache.** Step 1 reuses the common Git cache, while the accepted proposal says discovery is read-only. The current map CLI selects and creates a default cache (`dev/tools/_code_map/cli.py:116`), and the scanner publishes facts (`dev/tools/_code_map/scan.py:333`). A discovery built on that path can change the Git common directory even when the source tree stays unchanged. Specify that discovery never creates or writes cache data, including on a cold cache, and check a disposable checkout's common directory before and after discovery. Reading an existing valid cache is compatible with that promise if it contains the needed discovery facts.
2. **The graph-present outline is not checked explicitly.** The proposal's verification requires the same non-Python outline with the graph installed. Step 1 preserves map results, but the disposable checks only compare Python discovery with and without graph readers. `dev/tools/_code_map/scan.py:330` calls the optional readers for outlines; moving the package can break their loading while Python discovery still passes. Add a public `map --outline` comparison on a non-Python fixture with the graph installed, against the prior output.

**Coverage and limits.** I read the accepted proposal and Decision, the plan, the scanner, cache dispatch, Python parse and link-checker references, and the applicable development and testing rules. I repeated the plan's reuse search in `tests/quality_gate.py` and searched `dev/tools` for Python AST reference collectors; the graph reader has related parsing but discovery must work without it. I did not run permanent tests, an installation, an upgrade, or a Security Review. I did not independently check every installer path or checker refusal.

## Plan Security Review -- Codex (independent Security Reviewer) -- 2026-12-14

Reviewed plan at `d4bff4b84`. The checker needs an explicit trusted execution procedure and evidence that covers every applicable collection.

1. **The starting checkout is part of the protection.** Step 2 compares committed tool entries, while the launcher executes files on disk. Fixed paths and isolated Python give no assurance about the bytes there. The current [checker procedure](../modules/consumer.md#run-the-checker-for-checks-2-and-3) requires a clean checkout of the approved starting revision. Carry this instruction into the portable guide explicitly, including the local readers. Name the startup helper, session package and Git reader among the controls to protect across the comparison. The current launcher runs the sibling startup helper before loading package members, and the checker relies on the Git reader for both trees. Add a disposable case that changes only one such dependency in the candidate and checks for refusal from the approved starting checkout.
2. **Matching supplied collections can miss a whole required collection.** The existing `_collections` in `dev/tools/consumer.py` accepts at least one host and checks changed files against the union of supplied IDs. A host or recipe can be absent while those same files remain covered elsewhere. Have the reviewer fix the required host-and-recipe pairs from the start, record how the inventories were obtained, and make a missing required pair or unresolved coverage gap yield incomplete. Show this with a missing pair where the remaining collection still covers the changed file. The [existing procedure](../modules/consumer.md#run-the-checker-for-checks-2-and-3) assigns completeness and provenance to the reviewer.

**Coverage and limits.** I read the accepted decision, the existing Consumer procedure and checker, Code Map's startup path, and the installer deletion constraints. The existing retirement catalog and unchanged-file checks fit the planned migration. I ran no checker, upgrade, or permanent tests during this plan review.
