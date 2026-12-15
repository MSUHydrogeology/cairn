# Plan: Resolve direct callers across source files in ten languages

**Source proposal**: [Direct caller parity](../proposals/archive/2026-12-15-codex-direct-caller-parity.md)
**Status**: ready-to-implement
**Plan review**: required(Internal)
**Opened**: 2026-12-15
**Reviews**: plan usual 28b6060db (Codex, 2026-12-15)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

## Build summary

Give tests guarding a function the same one-call protection when that function calls code in another file.

## What exists

The [scanner](../tools/_test_graph/core/scan.py) asks for per-definition references on source files but path candidates only on tests. The [index](../tools/_test_graph/core/index.py) uses the five snapshot readers to finish test links and resolves paths for tests. [Code Map](../tools/_architecture/code_map/analysis.py) already passes a source scope to those readers. Its file-level evidence cannot identify a calling function. Reuse the same reader interface and the [shared resolver](../tools/_source_analysis/resolver.py). Selection and result keys already share the reverse map through `declared_guards` and `users`.

**Planned symbols**

| Symbol | Job |
|---|---|
| `_source_links` | New private index helper to complete source links on copies and separate reader metadata from test imports. |
| `_source_inputs` | New private graph helper to pass required dependencies and partial or unavailable status to tests guarding the source. |
| `_bindings_used` | Extend the resolver’s existing matching of names to visible targets for named and unqualified calls. |
| `_direct_users` | Extend the current per-definition matching of references to candidate bindings, retaining the detailed Code Map route. |
| `source_bindings` | New optional reader hook for scoped bindings that file-level imports cannot describe. Promises: Return visible targets by enclosing function from supplied source and completed links, without executing code or opening files. |

## The work

1. **Graph inputs.** In the graph scanner, collect source path references alongside their owners. Advance the graph facts version in [languages](../tools/_test_graph/languages/__init__.py) when stored summaries change. In the index, use reader ownership to request ordinary source callers and keep existing test and setup behavior. Use `complete_snapshot` for readers needing other files and `resolve_references` for candidate paths. Preserve all eligible bindings and the test-specific defaults. Use only admitted inputs from the respective side. Leave cached summaries untouched. In the [C](../tools/_test_graph/languages/c/reader.py) and [C++](../tools/_test_graph/languages/cpp/reader.py) graph adapters pass the existing configured include roots to source reads too.
2. **Function ownership.** In the resolver and [source readers](../tools/_source_analysis/languages/), bind only uses in the enclosing definition. Keep Python aliases, re-exports and literal loads. Support named JavaScript imports, R source and Julia include, Rust and Fortran use, class-qualified Java static calls, and MATLAB visible functions including private-folder restrictions. Follow C and C++ include order and same-directory, same-stem source pairing. Keep all possible visible definitions. Exclude unrelated namesakes. Supply missing facts within the existing reader where needed. Keep language rules out of the graph. Advance the [shared facts version](../tools/_source_analysis/__init__.py) if persisted reader facts change. Retain function-local imports with their owning definition. Where file bindings are insufficient, use the optional source reader hook to supply the exact caller and target pairs to the resolver. Keep that information separate from the file-level alternatives.
3. **Selection and saved inputs.** Use the common direct users for each changed or removed Promise. Preserve added-block behavior, direct guards, glob and file routes and file-wide MATLAB `% Calls:` even when links overlap. In the graph index and [keys](../tools/_test_graph/core/keys.py), bind reader metadata to the affected tests. Required missing or unreadable inputs prevent reuse. Partial answers flag tests while keeping known links and eligibility. Resolving a callee alone must never key its body. Keep the result format and unrelated passes. For source callers, separate required metadata hashes from source needed only to resolve names. Retain missing or unreadable required-source refusals even when its readable body contributes no hash.
4. **Delivery.** Keep installed Python twins and integrity records aligned. Update [testing rules](../rules/testing.md), [graph guide](../modules/test-graph.md), shipped counterparts, [Testing](../../docs/testing.md) and Unreleased. Show when authors need explicit guards or MATLAB declarations. Check the public symbol Promises and narrow test guards. No doctrine or installation change.

## Scope check

One standard plan covers the shared caller route and its ten language examples in one delivery. No persistent graph, additional parser, runtime lookup, new dependency or change to the one-call limit. This work implements #114 without changing protected test expectations, runner policy or scientific calculations.

## Shown working

Use temporary copies of [reference model](../../reference-model/) inputs and the [sweep examples](../release/evidence/v0.11.1-sweeps-2026-12-14.md#direct-callers-in-114). For each automatic cross-file call, an existing Promise edit selects the function’s guard and its immediate caller’s guard. A body edit selects only the function’s guard. Neither reaches the unrelated sibling or the next caller. Compare saved key changes with those expectations. Preserve same-file outcomes and the existing broader MATLAB declaration.

Check removed Promises, moved targets, namesakes, missing or changed metadata, partial answers, overlapping calls and the explicit Python-to-MATLAB guard where they distinguish different decisions. Compare cold and reused facts and measure selection time on the same examples. Exercise Code Map’s shared route. Keep probes disposable. Run coverage and only selector-chosen development files through the graph, preserving [the protected Calls test](../../tests/test_test_graph_matlab_reader.py#L287). Check prose, installed pairs and integrity.

Give two Fortran procedures separate imports under the same spelling. Each Promise edit must reach just its own caller. In C and C++ use two configured include roots with the same header name and check that only the earlier header’s paired source supplies the call. Contrast an included Julia body edit with an unreadable required input. In one caller example add the target’s first Promise. Its caller must stay out of selection while its saved key changes.

## Review outcomes

1. Taken. Step 2 preserves the enclosing definition for local bindings. The two Fortran imports check the distinction.
2. Taken. Step 3 separates metadata from readable source and keeps the refusal when a required input cannot be read.
3. Taken. Step 1 changes both compiler adapters. The two-root check exercises their lookup order.
4. Taken. The added-block check compares selection and saved inputs separately.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
