# Plan: Share source analysis between Architecture and the test graph

**Source proposal**: dev/proposals/archive/2026-12-14-codex-shared-source-analysis.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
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
| caller_evidence | New Code Map projection. Give discovery and outline callers resolved and possible uses, locations and gaps alongside existing evidence. |
| _path_choices | Move the existing ordered path search into the shared resolver. |
| _load_target | Move literal target lookup from guards to the resolver. |
| _load_holders | Move the association between loaded files and their holders. |

## The work

1. **Separate the readers.** Start with Python and Markdown. Split source facts from graph `core/facts.py`, `languages/scan.py` and each `languages/*/reader.py` into `dev/tools/_source_analysis/`. Ship identical files from `templates/modules/default-on/_source_analysis/`. Keep syntax and visibility in plugins. Pass C and C++ the ordered setup, project and harness roots from the graph. Preserve each language's snapshot hooks. Keep `TestFiles`, marks, skips, guard interpretation, test hashes and runners in the graph. Keep all files behind `RUNNER_FILE_KEYS` byte-identical.
2. **Connect uses.** Feed the shared resolver the selected summaries, paths, search roots, aliases and plugin settings. Return all visible candidates, distinguish inferred dispatch from known calls and report unresolved uses separately. Keep graph exclusions, dispatch and re-export policy in `core/index.py` and `core/guards.py`. Preserve one-call selection, keys and per-file results.
3. **Use the readers independently.** In both launchers and Code Map workers load the sibling from the trusted tool directory through [tool startup](../tools/tool_startup.py). Bind the package name to the resolved installation. Check cached module origins before reuse, including a second installation in one process. Keep source inspection inside the existing bounded workers. Feed Code Map's Python analysis from the same parse. Use its scan and outline results to supply caller evidence to [Consumer](../tools/_architecture/consumer/discovery.py). Keep fresh reads, exact matches, indirect uses, omissions and human removal decisions. Keep disk caches separate. Version derived facts when their meaning changes. Never reuse an outline as graph evidence.
4. **Ship and upgrade.** Extend [module_specs](../../install/_scaffold/config.py) using the shared Markdown parser pattern. Emit one set of destinations for either selection, none for neither. Follow that rule through manifest, installation, adoption, upgrade and lock creation. In the layout catalog move only intact files. Split mixed files in place. Retire obsolete shipped copies only after replacement. Preserve local edits and identify inactive ones. Update [lock_report](../tools/_test_graph/core/release.py) for shared module origins and locked bytes, including submodules. Update both source trees, release inventory, protected paths and copy fixtures together.
5. **Finish.** Update installed and local Architecture, Consumer and graph guides, installer and upgrade instructions, human tool docs and changelog. Write symbol Promises as code lands. Repoint existing Guards to the behavior's new owner. Run the planned-symbol comparison and check actual additions at code review.

## Scope check

The Maintainer accepted the [proposal](../proposals/archive/2026-12-14-codex-shared-source-analysis.md) at heavy tier in `abea14990`. No doctrine change, new module choice, command, shared database or graph policy change. Stop for a Maintainer Decision if selection changes. Investigate any lost pass before proceeding.

## Shown working

- Compare the old and new readers on identical inputs from all ten reference models and a prose example. Compare cold and warm selections, result keys, runner identities and saved status in the same format, separately from conversion losses. Check a known caller, ambiguous and unresolved calls, an unreadable required file and a source side effect that must never run. Repeat the proposal's LHM alias and MATLAB checks, modflow_tools dispatch and export, and Assai search roots on temporary copies.
- In disposable projects try each tool alone, both and neither. Adopt in both orders. Compare files, manifest and lock, including local edits during upgrade. Run Architecture outlines without graph, Meter or language runtimes and graph commands without Architecture. At plan Security Review probe the current release check with a planted foreign module under the proposed shared prefix. Record the gap and the required refusal. Demonstrate refusal with the implemented release check before closeout.
- Through the graph run the three protected selection cases named in the proposal in `tests/unit/test_test_graph_select.py` and `tests/test_test_graph_matlab_reader.py`. Use affected existing Code Map, Consumer, installer, upgrade and release checks for the remaining promises. Record commands, host, interpreter and results. Check shipped copies, installer integrity, handoff coverage and the standing prose gates. Keep the graph run scoped.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review -- Codex (Reviewer, plan, usual) -- 2026-12-14

1. **Architecture has no specified way to use dispatch and export facts.** The accepted proposal's “Resolve uses within the supplied files” requires Architecture to accept the same project facts as the graph without importing it. The plan's second step keeps dispatch and re-export policy in `core/index.py` and `core/guards.py`, and its third step sends Code Map's results to Consumer, but neither gives Architecture those facts or a way to apply them. Today `index.resolve_member` reads `reexport_module` and `guards.users` reads `dispatch_file` and `dispatch_prefix`; both live in the graph. In an Architecture-only project, a public export or dispatcher can therefore lose the possible caller evidence the proposal requires. Specify how Architecture supplies and applies these facts without the graph, and check the modflow_tools dispatch and export example through Architecture as well as the graph.

I read the plan at `c916958e8`, the accepted proposal, the current graph resolver and Consumer discovery, and the installer selection entry. I searched for existing resolution and dispatch handling; the graph's `resolve_member` and `users` were known positive results. I did not run the reference models, installer, or tests. I did not assess the shared package's security boundary; that is the separate Security Review.

## Plan Security Review -- Codex (Security Reviewer) -- 2026-12-14

1. **Validate every shared module before it runs.** Step 3 should name the check for newly loaded submodules as well as cached ones. `tool_startup.py` lines 103–139 check the package folder and its initializer, then allow Python to load submodules from disk. A redirected reader could run code outside the trusted installation. Reuse Architecture's checked-source loading in `architecture.py` lines 151–177. Use a fixed set of regular files under the resolved tool directory and check the whole namespace before cache reuse. Verify that the loader refuses a redirected child before executing it and binds each of two installations to its own readers.
2. **Make release verification follow the loader's namespace.** `release.py` lines 66–111 check `_test_graph` names and skip other module names. Step 4 should use the actual namespace from step 3, check every loaded shared module against its committed path and check the bytes executed against the installed lock. Where the lock exists, require a row for each loaded shared module. In the implemented release command, the clean candidate should reach the verification stop marker and the foreign shared submodule should be refused during candidate verification.
3. **Keep the shared readers inside the Consumer safeguards.** Name `consumer/checks.py` and its shipped twin in step 4. `_PROTECTED_PACKAGES` at line 29 only protects the existing package paths. Add the shared package there so moving a reader preserves the check that refuses changes to its code during a Consumer pass.

I read `c916958e8` and ran `test_graph.main(["run", "--release"])` from a disposable checkout under `python3.13 -I -B` on macOS 27.2.1 arm64 with Python 3.13.13. I replaced the test runner after candidate verification with an exit-0 marker. An inert module object reported a nonexistent path outside the checkout. The clean and `_source_analysis` cases reached the marker with exit 0. The `_test_graph` control refused with exit 2. My first attempt started release-only tests in a disposable checkout. I interrupted it at exit 130 and used none of its test results. I ran no adopter or reference-model workflows.
