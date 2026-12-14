# Plan: Share source analysis between Architecture and the test graph

**Source proposal**: dev/proposals/archive/2026-12-14-codex-shared-source-analysis.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual dd933588a (Codex Terra, 2026-12-14); plan security 14db4cedd (Codex Sol, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Give either tool all ten source readers and direct caller lookup without installing the other tool.

## What exists

The [graph registry](../../tools/_test_graph/languages/__init__.py) combines reader selection, parse reuse, stored facts and runners. Its [scanner](../../tools/_test_graph/languages/scan.py) combines syntax with test marks and hashes. [Code Map](../../tools/_architecture/code_map/analysis.py) parses Python separately and loads the graph for other outlines. Its workers already bound time, bytes, nodes, symbols and output. Keep those limits.

[Direct users](../../tools/_test_graph/core/guards.py) follows imports, literal loads and aliases but filters out tests and setup files. [The index](../../tools/_test_graph/core/index.py) already handles ordered paths, missing inputs and alternative definitions. Extract those operations once. Code Map's similarity scores cannot resolve a name.

**Planned symbols.** Each job gives the promise for the shared entry. Move intact source modules with their existing names and promises. Leave test operations in the graph.

| Symbol | Job |
|---|---|
| source_package | Reuse Session’s checked Git reader pattern in the graph and Code Map. Return this installation’s loaded source package, refusing missing, linked or unreadable members. |
| reader_for | Reuse registry lookup. Return the matching source plugin by path or none, without loading test runners. |
| reuse_source_analysis | Move the command context. Limit reused parses to the active operation. |
| source_fact | Move the memo decorator. Reuse a parse only for matching inputs. |
| Definition | Move the scanner record. Keep names, kinds and source spans. |
| Parsed | Move the scanner result. Preserve language details and incomplete reads. |
| Language | Split the scanner table. Describe syntax and visibility without test rules. |
| Reader | Split the current reader. Supply source summaries without test discovery or result hashing. |
| table_parser | Reuse the existing parser for languages described by tables. Preserve their search order. |
| summarize | Reuse each plugin's source pass. Return requested definitions, declarations, uses, imports and available locations or signal refusal. |
| parse_source | Expose the Python reader's existing parse to both clients. Return the read-only tree for the supplied source or report invalid input. |
| read_document | Move Markdown and notebook declaration reading. Preserve malformed-input refusals without executing cells. |
| matlab_declarations | Reuse the MATLAB declaration parser. Keep the graph runner's import working. |
| include_candidates | Adapt the C and C++ lookup to supplied include roots. Return ordered candidates without opening paths. |
| complete_snapshot | Reuse each supporting plugin's second pass. Resolve visibility only within supplied inputs. |
| bindings | Move index lookup. Preserve alternative bindings for the same name. |
| resolve_member | Move index resolution. Return possible targets through aliases, stopping at cycles. |
| resolve_references | Extract index._per_file_reach. Distinguish absent imports, ambiguous choices and unavailable required files while keeping known links. |
| direct_users | Extract guards.users. Return direct callers and inferred links within the caller's scope, including literal loads. |
| resolution_settings | Extract Python mapping from validated root and search names. Return only source lookup facts, identifying unusable mappings without opening any paths. |
| caller_evidence | New Code Map projection. Give discovery and outline callers resolved and possible uses, locations and gaps alongside existing evidence. |
| _path_choices | Move the existing ordered path search into the shared resolver. |
| _load_target | Move literal target lookup from guards to the resolver. |
| _load_holders | Move the association between loaded files and their holders. |

## The work

1. **Separate the readers.** Start with Python and Markdown. Split source facts from graph `core/facts.py`, `languages/scan.py` and each `languages/*/reader.py` into `dev/tools/_source_analysis/`. Ship identical files from `templates/modules/default-on/_source_analysis/`. Keep syntax and visibility in plugins. Pass C and C++ the ordered setup, project and harness roots from the graph. Preserve each language's snapshot hooks. Keep `TestFiles`, marks, skips, guard interpretation, test hashes and runners in the graph. Keep all files behind `RUNNER_FILE_KEYS` byte-identical.
2. **Connect uses.** Feed the shared resolver the selected summaries, paths, search roots, aliases and plugin settings. Return all visible candidates, distinguish inferred dispatch from known calls and report unresolved uses separately. The graph supplies its validated configuration and keeps test exclusions and selection policy in `core/index.py` and `core/guards.py`. Preserve one-call selection, keys and per-file results.
   - **Architecture without the graph.** Use Code Map’s bounded root reader for the optional `pyproject.toml` (64 KiB, strict UTF-8 and `tomllib`, matching `core/config.py`). Pass only the package mapping in `roots`, `pythonpath`, `dispatch_file`, `dispatch_prefix` and `reexport_module` from `[tool.test_graph]` to the Python plugin. Treat these as names within the scan. Never extend the scan or execute project settings. With no table, use ordinary import evidence. Report invalid settings or missing targets as gaps and keep known links. Both tools use the same plugin lookup for package aliases, exports and inferred dispatch. Include these settings in affected cache keys.
3. **Use the readers independently.** Use [tool startup](../../tools/tool_startup.py) as [Session’s Git reader](../../tools/_session/shared.py) does. Both tools pass bounded, root-checked `read_regular_bytes` results to `load_source_package`. List the scanner, resolver, facts and one file per plugin in the flat `PACKAGE_FILES` tuple. Load each package once per installation in its own namespace. Resolve the template copy in `default-on` even for Architecture in `team-gated`. Never search project imports. Keep the isolated per-file Python worker light by using `load_source` on just the same checked, self-contained Python syntax file. Keep source inspection inside the existing bounded workers. Feed Code Map's Python analysis from the same parse. Use its scan and outline results to supply caller evidence to [Consumer](../../tools/_architecture/consumer/discovery.py). Keep fresh reads, exact matches, indirect uses, omissions and human removal decisions. Keep disk caches separate. Version derived facts when their meaning changes. Never reuse an outline as graph evidence.
4. **Ship and upgrade.** Extend [module_specs](../../../install/_scaffold/config.py) using the shared Markdown parser pattern. Emit one set of destinations for either selection, none for neither. Follow that rule through manifest, installation, adoption, upgrade and lock creation. In the layout catalog move only intact files. Split mixed files in place. Retire obsolete shipped copies only after replacement. Preserve local edits and identify inactive ones. Give [lock_report](../../tools/_test_graph/core/release.py) the actual loaded package. Use its runtime name and checked member list to verify package and child identities, exact committed origins and loaded bytes against committed sources and applicable lock rows at preflight and recheck. Require a lock row per shared file when installing or upgrading. Keep the release command’s existing absent-lock and missing-row reports. Add the shared directory to `_PROTECTED_PACKAGES` in both copies of `_architecture/consumer/checks.py`. Update both source trees, release inventory, protected paths and copy fixtures together.
5. **Finish.** Update installed and local Architecture, Consumer and graph guides, installer and upgrade instructions, human tool docs and changelog. Write symbol Promises as code lands. Repoint existing Guards to the behavior's new owner. Compare planned symbols before building and check actual additions at code review.

## Scope check

The Maintainer accepted the [proposal](../../proposals/archive/2026-12-14-codex-shared-source-analysis.md) at heavy tier in `abea14990`. No doctrine change, new module choice, command, shared database or graph policy change. Stop for a Maintainer Decision if selection changes. Investigate any lost pass before proceeding.

## Shown working

- Compare the old and new readers on identical inputs from all ten reference models and a prose example. Compare cold and warm selections, result keys, runner identities and saved status in the same format, separately from conversion losses. Check a known caller, ambiguous and unresolved calls, an unreadable required file and a source side effect that must never run. Repeat the proposal's LHM alias and MATLAB checks and Assai search roots on temporary copies. Through both graph-only and Architecture-only installs, check modflow_tools links `dispatch_load` to `load_model` as inferred and follows the public `Model` export. Remove the mappings and confirm the earlier links do not survive from cache.
- In disposable projects try each tool alone, both and neither. Adopt in both orders. Compare files, manifest and lock, including local edits during upgrade. Run Architecture outlines without graph, Meter or language runtimes and graph commands without Architecture. Check a redirected child refuses before it executes and two installations use their own readers. In the release probe replace the downstream runner with a stop marker before invoking the command. A clean install must reach it. Substituting a foreign child under the actual loaded name or changing its locked bytes must refuse before that marker. Confirm Consumer refuses a shared reader edit.
- Through the graph run the three protected selection cases named in the proposal in `tests/unit/test_test_graph_select.py` and `tests/test_test_graph_matlab_reader.py`. Use affected existing Code Map, Consumer, installer, upgrade and release checks for the remaining promises. Record commands, host, interpreter and results. Check shipped copies, installer integrity, handoff coverage and the standing prose gates. Keep the graph run scoped.

## Implementation handoff -- Codex -- 2026-12-14

I checked the implementation on macOS arm64 with Cairn Python 3.13.13. The comparison starts at `6b0746f76`. I worked on disposable copies for the project and release checks.

- I compared reader facts and digests on 124 reference source and prose files. For all ten projects I checked the selected tests after removing each of three inputs, result keys and saved file status before and after moving the readers. Cold and repeated reads agreed. All 51 green files in the converted copies stayed green. Markdown declarations matched. No runner, harness or driver bytes changed.
- Both versions found four LHM callers under the configured package alias and none under the folder name. The same 242 MATLAB tests included 90 that call `size`. All 148 partial cases retained their known links. In Assai, removing the search root dropped the same 339 links from 28 tests to 223 definitions in both versions.
- With either tool installed alone, cold and warm reads of modflow_tools found the inferred `dispatch_load` link to `load_model` and the public `Model` export. Clearing the settings removed both links with the same cache. Architecture alone produced outlines for all ten languages. A conditional import kept both targets. Missing external and unreadable local inputs gave distinct gaps. The source's planted write never ran. An arbitrary attribute name computed at runtime can still hide a caller.
- I checked fresh installs, manifests, initial locks and upgrades with neither tool, each alone and both. They gave 0, 16, 16 and 16 shared records. Adoption in either order kept a local reader edit. Upgrade flagged and preserved an edited Rust adapter. A missing template and a missing staged record stopped writes. Two installations used distinct readers. Both loaders refused a redirected syntax file before it ran. Consumer refused a shared source edit.
- I replaced the downstream runner with a stop marker before calling `test_graph.main(["run", "--release"])`. The clean candidate reached it. A substituted reader initially caused a parser traceback. I moved the identity check ahead of parser setup. Substitution at startup and at recheck, and a mismatched lock hash, then stopped the command with status 2. I ran no release-only suites.
- `python -IB dev/tools/architecture.py map --recommend` over the committed source copy listed 1,193 outline entries in 13 seconds. It reached the 20,000 caller limit and reported that gap. I checked the installed twins and ran `python install/verify_integrity.py --target .` on 232 files. All matched.
- `python -B dev/tools/test_graph.py coverage 6b0746f76 abe62d965` reported no missing Promises or incomplete comparison after the corrections. Its status 1 reports 90 newly uncovered names, including moved definitions. None of the new findings was an unresolved guard. I kept the direct checks and the narrow Guards above. I did not try to give every reader helper a test.
- Added beyond the symbol table were Session’s syntax-only loader and location helper for the Python worker, the graph’s checked package accessor and cases table, Code Map’s batch and cache validation helpers and the fixture copier. I used the existing checked loader, bounded parser and session fixture. No source reader imports a graph runner or Architecture.
- With `python -B dev/tools/test_graph.py run --cross-platform --retry -n 5 --maintainer-approved 15 --files` I ran the 15 approved Mac files. Twelve passed at `18fc8c3f2`. One sparse fixture omitted the new readers, eight adapters needed Promises and two compiler cases reported environment changes. I corrected the fixture and declarations in `abe62d965`. The unmodified compiler checks passed in isolation (22 cases). With `--retry -n 4` the graph ran the eight remaining affected files (543 passed, four skips). All 15 files passed across the runs, including the three protected selection checks. I did not identify the cause of the transient environment changes. I ran no full graph or other host.
- Claims, links, snippets, content and neutrality checks passed on all nine changed guides. I did not probe six external links.

## Review outcomes

1. Taken, ordinary review. Step 2 gives Architecture the optional project mappings independently. The modflow_tools check exercises both tools separately.
2. Taken, Security Review. Step 3 loads only checked source bytes, including children. A disposable Python 3.13.13 probe of `load_source_package` kept two same-name packages and their relative imports independent.
3. Taken, Security Review. Step 4 follows the actual package namespace and requires complete installed lock rows. The current release probe refused a foreign graph child but ignored the proposed sibling. Preserve the existing release policy for missing records. The reviewer interrupted an initial test batch in a disposable copy and used no test results. Only the repeat with a stop marker supplied probe evidence.
4. Taken, Security Review. Step 4 protects the shared directory in Consumer and its shipped twin.

## Implementation closeout -- Codex -- 2026-12-14

Architecture and the graph use one source parser per language. Each keeps its own cache. The ordinary code review found no changes to make. I left the review below with its symbol comparison. The final Mac preview selected zero of the 15 approved files. This closes the shared reader work. The separate Architecture review on the board is now due.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 80.5% (9,014 of 11,195 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 84042.8 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 2 | 180461.6 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 17 | 1505918.4 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 22 | 159655.25 | none | 143.404 s (1 run) | none |
| implementation | gpt-6.3-astra | frontier | 221 | 17402479.6 | 646.1 s | unknown | 15 |
| 1 | gpt-6.2-sol | high | 71 | 1693823.1 | none | unknown | none |
| implementation | gpt-6.2-sol | high | 136 | 2593374.5 | 646.1 s | 2315.1 s (3 runs) | 15 |
| Use the readers independently | gpt-6.2-sol | high | 54 | 1034677.9 | none | unknown | none |
| Connect uses | gpt-6.2-sol | high | 16 | 247716.1 | none | unknown | none |
| revising-plan | gpt-6.3-astra | frontier | 6 | 510117.2 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 42 | 3011984 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 42 | 585881 | none | 167.605 s (1 run) | none |
| plan-review | gpt-6.1-terra | medium | 16 | 83959.25 | none | 79.183 s (1 run) | none |
| planning | gpt-6.3-astra | frontier | 13 | 1084767.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-shared-source-analysis.md&#58; decision | gpt-6.3-astra | frontier | 4 | 249130 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-shared-source-analysis.md&#58; assai-comparison | gpt-6.3-astra | frontier | 8 | 749960.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-shared-source-analysis.md&#58; proposal | gpt-6.3-astra | frontier | 10 | 1122350.4 | none | unknown | none |

Commits: 17 before the archive commit (changed the plan or name it).

## Code review -- Codex (Reviewer) -- 2026-12-14

I found no actionable defect in the reviewed change `6b0746f76..e87f747fb`. The checked source package supplies both clients, and the Code Map and graph keep their own disk facts. Code Map keys reader facts by source, reader version, settings and path, and recomputes caller evidence from the current scan (`code_map/analysis.py`, `code_map/facts.py`). The graph passes its configuration and test exclusions to the shared resolver (`core/index.py`, `core/guards.py`). The separate Python worker loads the same syntax file; graph-specific mark parsing remains separate. Searches for the plan's reader and resolver names and for Python parse and path-resolution implementations found the shared implementations and client adapters, rather than a second source reader.

I read the source loader and release identity changes, installer selection and upgrade changes, caller projection, settings validation, and changed protected-test diffs. The changed protected tests I inspected retain their assertions; fixture changes supply the new package. The two source-package trees match byte for byte. The implementation handoff records the required reference comparisons, independent installations, cache invalidation, release stop-marker probe, protected selections and scoped graph runs. Its coverage report records no missing promises or incomplete comparisons; its 90 uncovered names remain advisory, and I did not independently verify every one. The transient compiler environment changes remain unexplained, although the handoff reports the affected checks passed on retry.

I did not run permanent tests, a release run, another host, or the reference-model comparisons. The handoff's recorded results are the evidence for those paths. Dynamic attribute names can still hide callers, as the handoff states; callers and omissions remain evidence for a human decision, not proof of absence.

**planned symbols checked:** `source_package`, `reader_for`, `reuse_source_analysis`, `source_fact`, `Definition`, `Parsed`, `Language`, `Reader`, `table_parser`, `summarize`, `parse_source`, `read_document`, `matlab_declarations`, `include_candidates`, `complete_snapshot`, `bindings`, `resolve_member`, `resolve_references`, `direct_users`, `resolution_settings`, `caller_evidence`, `_path_choices`, `_load_target`, and `_load_holders` are present. The moved reader helpers retain their existing jobs. Added beyond the table: `_source_location` and `source_syntax` use the existing checked loader; the graph's `source_package` adapts it, `Cases` separates test rules from `Language`, and `include_roots` retains graph-specific roots. `_python_facts` and `_reader_batch` project and batch the shared parse; `valid_caller_evidence` validates the worker result; `install_graph_readers` supplies fixture copies. The Python `parsed_source`, `summarize_tree` and `span` expose the common tree and locations; resolver helpers `_bindings_used` and `_direct_users` split caller lookup. Shared-word searches and the recorded `--recommend` output lead to the existing loader, scanner, snapshot and cache helpers; these additions reuse or adapt those jobs rather than duplicate them. The recommendation output includes `read_file_facts`, `valid_file_fact`, `header_lines`, `table_parser` and `complete_snapshot`; these address cache validation or shared scanning, not the new projections. The recommendation scan reached its caller-link limit, so it is a lead search, not proof that every possible reuse was found.
