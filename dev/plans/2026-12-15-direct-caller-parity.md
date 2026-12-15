# Plan: Resolve direct callers across source files in ten languages

**Source proposal**: [Direct caller parity](../proposals/archive/2026-12-15-codex-direct-caller-parity.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-15
**Reviews**: none yet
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

## The work

1. **Graph inputs.** In the graph scanner, collect source path references alongside their owners. Advance the graph facts version in [languages](../tools/_test_graph/languages/__init__.py) when stored summaries change. In the index, use reader ownership to request ordinary source callers and keep existing test and setup behavior. Use `complete_snapshot` for readers needing other files and `resolve_references` for candidate paths. Preserve all eligible bindings and the test-specific defaults. Use only admitted inputs from the respective side. Leave cached summaries untouched.
2. **Function ownership.** In the resolver and [source readers](../tools/_source_analysis/languages/), bind only uses in the enclosing definition. Keep Python aliases, re-exports and literal loads. Support named JavaScript imports, R source and Julia include, Rust and Fortran use, class-qualified Java static calls, and MATLAB visible functions including private-folder restrictions. Follow C and C++ include order and same-directory, same-stem source pairing. Keep all possible visible definitions. Exclude unrelated namesakes. Supply missing facts within the existing reader where needed. Keep language rules out of the graph. Advance the [shared facts version](../tools/_source_analysis/__init__.py) if persisted reader facts change.
3. **Selection and saved inputs.** Use the common direct users for each changed or removed Promise. Preserve added-block behavior, direct guards, glob and file routes and file-wide MATLAB `% Calls:` even when links overlap. In the graph index and [keys](../tools/_test_graph/core/keys.py), bind reader metadata to the affected tests. Required missing or unreadable inputs prevent reuse. Partial answers flag tests while keeping known links and eligibility. Resolving a callee alone must never key its body. Keep the result format and unrelated passes.
4. **Delivery.** Keep installed Python twins and integrity records aligned. Update [testing rules](../rules/testing.md), [graph guide](../modules/test-graph.md), shipped counterparts, [Testing](../../docs/testing.md) and Unreleased. Show when authors need explicit guards or MATLAB declarations. Check the public symbol Promises and narrow test guards. No doctrine or installation change.

## Scope check

One standard plan covers the shared caller route and its ten language examples in one delivery. No persistent graph, additional parser, runtime lookup, new dependency or change to the one-call limit. This work implements #114 without changing protected test expectations, runner policy or scientific calculations.

## Shown working

Use temporary copies of [reference model](../../reference-model/) inputs and the [sweep examples](../release/evidence/v0.11.1-sweeps-2026-12-14.md#direct-callers-in-114). For each automatic cross-file call, an existing Promise edit selects the function’s guard and its immediate caller’s guard. A body edit selects only the function’s guard. Neither reaches the unrelated sibling or the next caller. Compare saved key changes with those expectations. Preserve same-file outcomes and the existing broader MATLAB declaration.

Check removed Promises, moved targets, namesakes, missing or changed metadata, partial answers, overlapping calls and the explicit Python-to-MATLAB guard where they distinguish different decisions. Compare cold and reused facts and measure selection time on the same examples. Exercise Code Map’s shared route. Keep probes disposable. Run coverage and only selector-chosen development files through the graph, preserving [the protected Calls test](../../tests/test_test_graph_matlab_reader.py#L287). Check prose, installed pairs and integrity.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (independent Reviewer) -- 2026-12-15

1. **What already exists?** I traced `select_tests` and `result_keys` to `declared_guards` and `direct_users`. The reader calls and path lookup described in the plan already exist. I also found that the test graph's [C](../tools/_test_graph/languages/c/reader.py#L37) and [C++](../tools/_test_graph/languages/cpp/reader.py#L19) adapters supply configured include roots only for tests.
2. **Is the arc complete?** The shared facts need to carry where each binding applies and distinguish required metadata from source used to resolve a call. The installed twins and coverage report consume those facts too.
3. **Is there a simpler set of changes, including fewer tests?** Reuse the existing selection and key routes. Add the discriminating cases below to the disposable examples already planned.

**Findings**

1. **Keep each binding in scope.** [Fortran completion](../tools/_source_analysis/languages/fortran.py#L413) emits file-level tuples. Two subroutines can each import `leaf` from a different module. Matching both tuples against each subroutine’s references would attach both callees to both callers. Specify how reader facts retain binding scope. In one disposable example, give two callers the same local spelling and verify their selected tests and saved keys distinguish the two targets.
2. **Distinguish metadata from callee content.** [Julia completion](../tools/_source_analysis/languages/julia.py#L423) adds paths to included source as dependencies. [Result keys](../tools/_test_graph/core/keys.py#L402) hash dependency blobs. Specify how ordinary source links retain required-input refusals while withholding the callee’s body from the caller’s key. Cover a readable callee’s body edit and a missing or unreadable required input.
3. **Exercise configured header lookup.** Name both C adapters in step 1. For each, put an earlier matching header in a configured root and a same-named header in a later root. Verify the earlier header’s paired implementation supplies the Promise link.
4. **Check the first Promise separately.** Use one existing caller example to show that adding the callee’s first Promise leaves the caller out of [selection](../tools/_test_graph/core/select.py#L437) and changes its [saved key](../tools/_test_graph/core/keys.py#L282).

I read the accepted proposal, sweep evidence, shared readers, graph routes and Code Map adapter. I ran no graph or permanent tests for this review.
