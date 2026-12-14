# Share source analysis between Architecture and the test graph in v0.12

**Author**: Codex (Strategy)
**Model**: GPT-6 (Codex)
**Date**: 2026-12-14
**Status**: settled
**Type**: design-exploration
**Surfaces this would feed**: [v0.12 Step 2](../../PLANNING.md#v012), the shared reader proposal, Architecture and the test graph

## Summary

Give Architecture and the test graph one internal Python package, `_source_analysis/`, for reading source and connecting definitions to uses. Install it once with either tool. Keep Code Map and the Consumer in Architecture, and test selection and execution in the test graph. This note guides a future proposal. It authorizes no implementation.

Proposed paths: `dev/tools/_source_analysis/`

## The question / felt gap

Can an adopter ask which functions still use an old helper without installing test tools? Can adding one language reader teach both tools about that language? The Maintainer wants the Consumer to rely on Code Map alone for code analysis. A scientist should be able to use the test graph without installing Architecture, too.

## Method

I read the [reader interface plan](../../plans/archive/2026-12-09-one-reader-interface.md), [graph facts](../../tools/_test_graph/core/facts.py), [index](../../tools/_test_graph/core/index.py), language registry, Python and C readers, Code Map workers and [installer registry](../../../install/_scaffold/config.py) at `67f612c44`. I traced imports and compared the facts the tools keep. I did not run an installation or time a prototype. The design fails if either tool still needs the other's installed files or a move changes the graph's decisions.

## Findings

- Code Map parses Python itself. Its outline worker loads the graph's language package for other languages and retains declarations, visibility and kinds. Its Python name fragments help compare functions. They cannot establish who calls a function.
- The graph already resolves imports and names. Its index also assigns tests to guarded inputs. Moving the whole index would put test policy into every Architecture install.
- The [language registry](../../tools/_test_graph/languages/__init__.py) handles both readers and runners. Even the [C reader](../../tools/_test_graph/languages/c/reader.py) asks build and launch helpers for test harness paths. Moving the reader files alone leaves a dependency on execution.
- The [installer](../../../install/_scaffold/config.py) lists files by module. Two independent lists of the same destinations would leave upgrades with two owners.

## Options

1. Keep today's arrangement. An Architecture-only project gets Python outlines and would need the graph for the other readers.
2. Give each tool its own readers. This keeps installation independent at the cost of maintaining every language fix twice.
3. Share reading and name resolution. Each tool supplies its own inputs and interprets the evidence. This requires separating today's mixed responsibilities once.

## Recommendation

Choose the third option. Keep the package private, with no command, adoption question, service or new database.

| Owner | Responsibility |
|---|---|
| `_source_analysis/languages/` | One plugin per language, including Python. Read source bytes and return definitions, imports, uses and declarations with locations. Keep the Markdown reader for prose declarations. |
| `_source_analysis/` | Choose readers through one registry. Resolve direct relationships across a supplied set of files. Preserve ambiguous references, unsupported files and gaps. |
| `_architecture/code_map/` | Choose the scan scope, build outlines, rank reuse opportunities and expose the evidence the Consumer needs. |
| `_architecture/consumer/` | Find work that may have lost its purpose. Let the agent check the evidence against real workflows and commitments. |
| `_test_graph/` | Choose test roots, interpret Guards and Promises, apply selection rules, manage keys and saved results, and run tests through language plugins. |

**Follow a single use.** Suppose a module imports a function under a shorter name. The reader records the alias and the call site. The shared resolver connects that use to the definition when the source allows it. Code Map can show the caller. The graph decides what that means for a guarded test. If the caller switches to another helper, the Consumer can ask why the original remains. A dynamically registered callback may still have a user even when no direct call resolves.

**Keep dependencies one way.** Both tools call the shared package. It imports neither tool and never runs inspected code. The graph supplies harness paths and test settings where needed. Keep language syntax inside plugins. Leave the graph's one-call rule, per-test-file green results, environment checks and release behavior intact. No Meter dependency.

**Share facts before sharing storage.** Reuse a reader's output for identical inputs within a run. Start with each tool's existing storage. Compare actual input bytes, paths, reader versions, settings and omitted information before considering common persistent entries. A partial outline cannot stand in for complete graph inputs. Measure repeat work first. Keep pass records private to the graph.

**Install by need.** One installer entry owns the shared files whenever either module needs them. Check fresh installs with each tool alone, both together and neither. Upgrade in both orders. Keep the package while any installed tool needs it and preserve local edits under ordinary upgrade rules.

**Show the split worked.** Use the existing ten-language reference models and a prose example. Compare resolved uses, omissions, graph selections and results on equivalent inputs. Check a known caller and an unresolved reference. Run Architecture with the graph and Meter absent and the graph with Architecture absent. Keep any missing evidence explicit. Investigate a changed selection or unexplained loss of green before proceeding.

## Open questions

Which dependencies in the readers serve only test discovery? Which facts need language-specific detail to keep their meaning? Use the existing reader work, including #133, to answer those questions before fixing the interface. Decide whether a shared disk cache earns its upkeep separately.

## Fold-up note

This is a Cairn tool layout decision. It creates no new methodology rule for adopters.
