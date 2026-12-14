# Plan: Share source analysis between Architecture and the test graph

**Source proposal**: dev/proposals/archive/2026-12-14-codex-shared-source-analysis.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual dd933588a (Codex Terra, 2026-12-14); plan security 14db4cedd (Codex Sol, 2026-12-14)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

## Build summary

Give either tool all ten source readers and direct caller lookup without installing the other tool.

Proposed paths:
- `dev/tools/_source_analysis/`
- `templates/modules/default-on/_source_analysis/`

## What exists

The [graph registry](../tools/_test_graph/languages/__init__.py) combines reader selection, parse reuse, stored facts and runners. Its [scanner](../tools/_test_graph/languages/scan.py) combines syntax with test marks and hashes. [Code Map](../tools/_architecture/code_map/analysis.py) parses Python separately and loads the graph for other outlines. Its workers already bound time, bytes, nodes, symbols and output. Keep those limits.

[Direct users](../tools/_test_graph/core/guards.py) follows imports, literal loads and aliases but filters out tests and setup files. [The index](../tools/_test_graph/core/index.py) already handles ordered paths, missing inputs and alternative definitions. Extract those operations once. Code Map's similarity scores cannot resolve a name.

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
3. **Use the readers independently.** Use [tool startup](../tools/tool_startup.py) as [Session’s Git reader](../tools/_session/shared.py) does. Both tools pass bounded, root-checked `read_regular_bytes` results to `load_source_package`. List the scanner, resolver, facts and one file per plugin in the flat `PACKAGE_FILES` tuple. Load each package once per installation in its own namespace. Resolve the template copy in `default-on` even for Architecture in `team-gated`. Never search project imports. Keep the isolated per-file Python worker light by using `load_source` on just the same checked, self-contained Python syntax file. Keep source inspection inside the existing bounded workers. Feed Code Map's Python analysis from the same parse. Use its scan and outline results to supply caller evidence to [Consumer](../tools/_architecture/consumer/discovery.py). Keep fresh reads, exact matches, indirect uses, omissions and human removal decisions. Keep disk caches separate. Version derived facts when their meaning changes. Never reuse an outline as graph evidence.
4. **Ship and upgrade.** Extend [module_specs](../../install/_scaffold/config.py) using the shared Markdown parser pattern. Emit one set of destinations for either selection, none for neither. Follow that rule through manifest, installation, adoption, upgrade and lock creation. In the layout catalog move only intact files. Split mixed files in place. Retire obsolete shipped copies only after replacement. Preserve local edits and identify inactive ones. Give [lock_report](../tools/_test_graph/core/release.py) the actual loaded package. Use its runtime name and checked member list to verify package and child identities, exact committed origins and loaded bytes against committed sources and applicable lock rows at preflight and recheck. Require a lock row per shared file when installing or upgrading. Keep the release command’s existing absent-lock and missing-row reports. Add the shared directory to `_PROTECTED_PACKAGES` in both copies of `_architecture/consumer/checks.py`. Update both source trees, release inventory, protected paths and copy fixtures together.
5. **Finish.** Update installed and local Architecture, Consumer and graph guides, installer and upgrade instructions, human tool docs and changelog. Write symbol Promises as code lands. Repoint existing Guards to the behavior's new owner. Compare planned symbols before building and check actual additions at code review.

## Scope check

The Maintainer accepted the [proposal](../proposals/archive/2026-12-14-codex-shared-source-analysis.md) at heavy tier in `abea14990`. No doctrine change, new module choice, command, shared database or graph policy change. Stop for a Maintainer Decision if selection changes. Investigate any lost pass before proceeding.

## Shown working

- Compare the old and new readers on identical inputs from all ten reference models and a prose example. Compare cold and warm selections, result keys, runner identities and saved status in the same format, separately from conversion losses. Check a known caller, ambiguous and unresolved calls, an unreadable required file and a source side effect that must never run. Repeat the proposal's LHM alias and MATLAB checks and Assai search roots on temporary copies. Through both graph-only and Architecture-only installs, check modflow_tools links `dispatch_load` to `load_model` as inferred and follows the public `Model` export. Remove the mappings and confirm the earlier links do not survive from cache.
- In disposable projects try each tool alone, both and neither. Adopt in both orders. Compare files, manifest and lock, including local edits during upgrade. Run Architecture outlines without graph, Meter or language runtimes and graph commands without Architecture. Check a redirected child refuses before it executes and two installations use their own readers. In the release probe replace the downstream runner with a stop marker before invoking the command. A clean install must reach it. Substituting a foreign child under the actual loaded name or changing its locked bytes must refuse before that marker. Confirm Consumer refuses a shared reader edit.
- Through the graph run the three protected selection cases named in the proposal in `tests/unit/test_test_graph_select.py` and `tests/test_test_graph_matlab_reader.py`. Use affected existing Code Map, Consumer, installer, upgrade and release checks for the remaining promises. Record commands, host, interpreter and results. Check shipped copies, installer integrity, handoff coverage and the standing prose gates. Keep the graph run scoped.

## Review outcomes

1. Taken, ordinary review. Step 2 gives Architecture the optional project mappings independently. The modflow_tools check exercises both tools separately.
2. Taken, Security Review. Step 3 loads only checked source bytes, including children. A disposable Python 3.13.13 probe of `load_source_package` kept two same-name packages and their relative imports independent.
3. Taken, Security Review. Step 4 follows the actual package namespace and requires complete installed lock rows. The current release probe refused a foreign graph child but ignored the proposed sibling. Preserve the existing release policy for missing records. The reviewer interrupted an initial test batch in a disposable copy and used no test results. Only the repeat with a stop marker supplied probe evidence.
4. Taken, Security Review. Step 4 protects the shared directory in Consumer and its shipped twin.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
