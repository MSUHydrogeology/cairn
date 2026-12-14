# Plan: Ship Architecture with Code Map and the Consumer

**Source proposal**: [Architecture and Consumer](../../proposals/archive/2026-12-14-codex-architecture-and-consumer.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual dba0e750c (Codex, 2026-12-14), plan security f7758674c (Codex, 2026-12-14); code usual 77442ae5f (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md)

## Build summary

Install one Architecture command with the optional architecture module and give the Consumer a read-only discovery command and a portable removal check.

## What exists

The [package plan](2026-12-12-code-map-package.md) already separated scan, analysis, storage and dispatch. Reuse Code Map's checked byte loader, isolated workers, bounds and common Git cache. The unused-definition scan in [quality_gate](../../../tests/quality_gate.py) compares Python names across files. Adapt that idea during the existing parse. Its test-only roots, whitelist and unbounded reads do not suit an installed tool. Reuse the Consumer's Git comparisons, duplicate checks, fault comparisons and removal accounting. The link checker (`git show b83e3a2f8:dev/tools/link_check.py`) and Consumer now use one Markdown parser (`git show b83e3a2f8:dev/tools/markdown_links.py`).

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

1. **Map and discovery.** Move Code Map under `dev/tools/_architecture/` in `code_map/`. Use the `map` command in `dev/tools/architecture.py` with all existing flags. Dispatch internal workers as before. Load only fixed components from the tool installation through the existing startup and session readers, including for `consumer discover --root PATH` and `consumer check --base START --head CANDIDATE --evidence FILE`. Keep map results and cache keys stable. Pass bounded discovery facts to sibling `consumer/discovery.py`. Discovery bypasses cache lookup, creation and publication entirely, including in workers. Keep ordinary map caching. The launcher supplies the checked Git reader and shared Markdown parser to the checker and calls `checks.main(argv)` with arguments after `consumer check`. Include private top-level definitions, names, attributes and imports. Flag indirect use for human inspection. Report omissions, unavailable languages and limits without concluding an item is unused. Keep documentation visible in the inventory without treating it as unavailable source. No graph or Meter import for discovery.
2. **Check.** Move the Git checker to `consumer/checks.py`. Use the independent reviewer's evidence bound to the base commit, listing required host and recipe pairs and how they were collected. Require every pair even if another covers the same files. Use that evidence for test roots, protected files, policy sources and coverage gaps. Validate literal repository paths against the starting tree. Let the independent reviewer identify fixture data by exact starting path. Never exempt collected tests or weaken Cairn's test scope. Preserve host and recipe matching, changed-test coverage, parameter identities and nonblank rule comparisons. Accept project inventories with path and test identity. Require direct review for unknown marker conventions, implicit controls and unsupported references. Return incomplete with reasons on gaps, never clean. Require the guide, launcher, package, startup helper, session package, Git reader and shared parser unchanged from the start, including membership and modes. Preserve Cairn's manifest and security tier checks whenever the starting tree has the manifest. A candidate cannot reconfigure protection. Use bounded Git and file reads and no project code.
3. **Install.** Move the shared heading and link parsing from the link checker to `git show b83e3a2f8:dev/tools/markdown_links.py` and `git show b83e3a2f8:templates/modules/team-gated/markdown_links.py`. Use one owner in the resolved module set across manifest, install, integrity and upgrade. Update installer config, layout and upgrade handling, lock, ownership check, notices and retirement of known unedited released files. Preserve edited files and report conflicts. Register `templates/modules/team-gated/architecture.py`, `templates/modules/team-gated/_architecture/` and `templates/modules/team-gated/consumer.md`. Keep tool twins identical.
4. **Guides and integrations.** Preserve the four checks, age, restore and approval rules, independent verification and checkout hand-back in the portable guide. Run the checker and all its readers only from a clean checkout of the approved start commit. Include an empty record, discovery limits and one example of an obsolete helper and an obsolete instruction. Keep Cairn-specific protections and graph requirements in local guidance. Update the architecture guide, [human guide](../../../docs/code-map.md), planning and review instructions, release sweep, live callers and changelog. No new doctrine. Adjust narrow Guards, public Promises and the fixtures with each move.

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
5. Code 1 taken. Step 1 distinguishes ordinary documentation from unsupported source in discovery.
6. Code 2 taken. Step 2 uses the independent starting inventory to distinguish fixture data from changed test sources.

## Implementation closeout -- Codex -- 2026-12-14

Architecture now ships Code Map and the Consumer. In disposable public command checks after `7590bd5ba`, a README left the Python lead intact and MATLAB still produced an explicit gap. A changed CSV identified by the reviewer passed. An uncollected changed source and an attempted exemption of a collected test both stopped the comparison.

I ran `python -B dev/tools/test_graph.py run --new-environment -n 3 --files tests/test_inventory_digest_contract.py tests/test_consumer.py tests/security/test_code_map.py` with Cairn Python 3.13.13 on Mac. The graph ran 456 environment cases, then 59 passed and four skipped. It declined to store results when another environment input changed. The comparison through `7590bd5ba` reported no missing Promises or incomplete inspection. Two package markers have existing shipped-copy checks. I added narrow Guards for heading conversion to the two tests already checking anchors in `f57021494`. Only declarations changed. The [batch refresh rule](../../rules/testing.md#refresh-graph-evidence-in-batches) covers saving results. I did not run a live Consumer pass or other hosts.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 80.2% (5,574 of 6,954 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| implementation | gpt-6.3-astra | frontier | 214 | 16828536 | 925 s | unknown | 6 |
| Code review | gpt-6.2-sol | high | 23 | 292095.6 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 2 | 94164.8 | none | unknown | none |
| implementation | gpt-6.2-sol | high | 182 | 2704011.2 | 925 s | unknown | 6 |
| revise-plan | gpt-6.3-astra | frontier | 7 | 741169.6 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 24 | 2356481.6 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 24 | 246686.8 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 14 | 109924 | none | unknown | none |
| planning | gpt-6.3-astra | frontier | 20 | 1896017.6 | none | unknown | none |

Commits: 15 before the archive commit (changed the plan or name it).
