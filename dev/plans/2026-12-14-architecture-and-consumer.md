# Plan: Ship Architecture with Code Map and the Consumer

**Source proposal**: [Architecture and Consumer](../proposals/archive/2026-12-14-codex-architecture-and-consumer.md)
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual dba0e750c (Codex, 2026-12-14), plan security f7758674c (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Build summary

Install one Architecture command with the optional architecture module and give the Consumer a read-only discovery command and a portable removal check.

## What exists

The [package plan](archive/2026-12-12-code-map-package.md) already separated scan, analysis, storage and dispatch. Reuse Code Map's checked byte loader, isolated workers, bounds and common Git cache. The unused-definition scan in [quality_gate](../../tests/quality_gate.py) compares Python names across files. Adapt that idea during the existing parse. Its test-only roots, whitelist and unbounded reads do not suit an installed tool. Reuse the Consumer's Git comparisons, duplicate checks, fault comparisons and removal accounting. The [link checker](../tools/link_check.py) and Consumer now use [one Markdown parser](../tools/markdown_links.py).

**Planned symbols.** Keep existing promises on moved owners. New and extended entries follow.

| Symbol | Job |
|---|---|
| `architecture.main` | Extend map dispatch. Under isolated Python route map, discover or check to fixed installed components. Refuse missing or redirected inputs. |
| `analysis.parse_source_worker` | Extend the existing parser to return exact reference names for discovery without executing source. |
| `_consumer` | New. Dispatch only the two named Consumer operations. |
| `_discovery_facts` | New. Gather private definitions and exact and possible indirect references in one parsed Python file. |
| `cli.run_discovery` | New. Run the bounded discovery worker without locating or opening a cache. |
| `discovery.discover` | New. Identify private Python functions and classes without a name, attribute or import match. Flag possible indirect use, report missing references by path and mark incomplete coverage. |
| `checks.check` | Extend the existing checker. Verify protected inputs, stale references and the removal ledger for matched committed inventories. Report incomplete coverage explicitly. |
| `_controls` | New. Validate the independent reviewer's baseline and compare protected entries against both Git trees. |
| `_literal_path` | New. Check the form of project paths in evidence. |
| `_strings` | New. Require distinct nonblank labels or IDs. |
| `_paths` | New. Check listed paths against the starting tree. |
| `_test_path` | New. Extract the source path without shortening the recorded test ID. |
| `_pair_key` | New. Match a host and recipe without merging different collections. |
| `_inventory` | Extend existing collection validation to use project roots and keep complete case identities. |
| `markdown_links.targets` | New. Return inline destinations and the optional reference destination from one line for both callers. |
| `markdown_links.file_anchors` | Reuse heading recognition and duplicate handling for the checker and link tool. |
| `markdown_links.github_slug` | Reuse the link checker's normalization of repeated hyphens and heading text. |
| `module_specs` | New. Yield one parser row from the existing mapping when either module needs it. Keep other destination collisions visible. |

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

**Named Mac run.** The Maintainer wrote “Approve these 14 on Mac” on 2026-12-14. Run `python -B dev/tools/test_graph.py run --new-environment -n 2 --maintainer-approved 14 --files tests/security/test_code_map.py tests/test_code_map_outline.py tests/test_consumer.py tests/unit/test_install_components.py tests/unit/test_upgrade_layout_and_modules.py tests/test_reference_scripts.py tests/test_notice_install.py tests/test_doc_drift_tools.py tests/test_check_cairn_content.py tests/security/test_git_read_routes.py tests/unit/test_environment_canary.py tests/unit/test_merge_module.py tests/unit/test_test_graph_select.py tests/unit/test_upgrade_components.py`. The Python runner changed in the concurrent project settings work. Four of these files are additional required environment checks.

**Implementation evidence.** The installer and removal notices landed in `8619c56d8` and `87ca3a97f`, the map and discovery in `6825d2e04`, the shared parser in `107f76761` and the guides in `d7286e30b` and `cd39f0654`. The concurrent project settings commit `e5eb2bbb6` picked up the checker move and fixture. I verified the four paths. The other session removed a duplicate settings mapping in `0c7d2d3d6`.

- With Cairn Python 3.13.13, the mixed MATLAB and Python outline matched the old command apart from timings. A separate Python 3.12.9 probe reused the old map cache. Discovery left the cold Git directory untouched, matched with and without graph readers, flagged indirect use and reported the unsupported language. Redirected components failed before execution.
- Four installation combinations verified. Adopting either module second recorded one Markdown reader. Disposable released installations kept edited files and retired matching originals. An occupied reader destination blocked apply and preserved the file.
- On disposable commits the checker accounted for a rule and a parameterized case outside the default test folder. It refused an unrecorded cut, changed controls, changed reader or mode, package additions, an unresolved implicit control, a missing recipe, a surviving reference and a dirty or incorrect checkout. The content checker rejected a planted reference to an unavailable installed document.
- Code Map completed the planned-symbol comparison. The graph comparison from `247453315` to `8c7252d3d` listed callers and advisory gaps. The initial canaries passed 454 cases and failed one. Two internal record types had public names without Promises. We made them private, moved Markdown target handling to a promised function and used Session's public reader. The graph reader found Promises on all 58 public declarations across 12 Architecture and Markdown files. Each matched its shipped copy. No tests or controls were removed.
- The next 455 environment checks passed but the graph inputs changed. I ran the ten named files again with `--new-environment -n 3` and the four required checks on Mac with Cairn Python 3.13.13. The two groups passed 455 and 228 cases with six skips. The concurrent change to `tests/unit/test_test_graph_select.py` in `3301d2850` changed an environment check. The runner correctly saved no passes for this run. These are results from the committed checkout, not a green graph claim.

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

## Code review -- Codex GPT-6 (Independent Code Reviewer) -- 2026-12-14

Reviewed `ceb9fce40` and exercised both Consumer commands on a disposable copy with Cairn Python 3.13.13. Two ordinary project inputs prevent the commands from completing.

1. **Discovery treats documentation as unavailable code.** A single Python file containing an unreferenced private function returned exit 0. Adding an empty README returned exit 1 with a gap for Markdown, just as adding a MATLAB source file did. Scanning an adopter root with the required agent guide produces the same gap. Limit unsupported-language gaps to source that could contribute references. Keep the same Python lead when a README is present and the explicit gap when a MATLAB file is present. [Discovery gap classification](../tools/_architecture/consumer/discovery.py#L23-L28).
2. **The portable checker requires a collected test ID for fixture data.** With identical matched inventories under an adopter's test root, a candidate that added a zero-cut ledger returned 0. A descendant that also changed a CSV fixture returned 2, reporting that the CSV lacked a collection. Use the approved project's test-source scope to distinguish collected sources from supporting files. Demonstrate that a fixture change can complete the comparison while a changed test source missing from an applicable collection still stops it. [Changed-file coverage check](../tools/_architecture/consumer/checks.py#L250-L257).

planned symbols checked: `architecture.main`, `analysis.parse_source_worker`, `_consumer`, `_discovery_facts`, `cli.run_discovery`, `discovery.discover`, `checks.check`, `_controls`, `_literal_path`, `_strings`, `_paths`, `_test_path`, `_pair_key`, `_inventory`, `markdown_links.targets`, `markdown_links.file_anchors`, `markdown_links.github_slug`, `module_specs`. Compared the moves and shared owners with the diff and the completed `--planned` and `--recommend` scans. The Architecture and Markdown callable inventory had Promise blocks. The changed security cases retain their prior assertions and native marks. I ran no permanent test files.
