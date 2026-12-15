# Give all ten languages the same direct-caller behavior across files

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-15
**Reviews**: proposal usual 4a8a7c582 (Claude Opus 5.5, 2026-12-15)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md)

## Decision summary

Make a change to an existing function Promise reach tests guarding its direct callers across files in all ten languages.

For [#114](https://github.com/MSUHydrogeology/cairn/issues/114), ship all ten together in this release. Separate plans may cover the shared route and the language readers. Keep the one-call limit. A body edit alone leaves the caller’s test green when its own inputs stay the same. If several definitions could supply the call, changing any of their Promises selects that test. Keep explicit declarations for calls the source cannot settle.

## Context

Suppose `report` calls `balance`, which calls `recharge` in another file. Changing the units promised by `recharge` should select the tests guarding `recharge` and `balance`. Improving the calculation alone should select only the tests guarding `recharge`. Neither edit should reach `report` through those calls.

In the [December 15 comparison](../../release/evidence/v0.11.1-sweeps-2026-12-14.md#direct-callers-in-114), we tried two edits in each of 21 disposable examples with Cairn Python 3.13.13. All ten same-file examples found the caller. Across files only the Python import worked automatically. A MATLAB file with an explicit `% Calls:` also worked, binding the target file's Promises as a group. The saved results followed the same choices on all 42 edits, including the misses.

## Proposal

**Identify the calling function and the definition it uses.** Support these forms without a separate call declaration.

| Language | How the caller finds the function |
|---|---|
| Python | Imported function, retaining current aliases and re-exports |
| JavaScript | Named import from a relative module |
| MATLAB | Direct call to a visible function in another file |
| Julia, R | A function brought in by a literal `include` or `source`, respectively |
| Rust, Fortran | A module member brought into scope by `use` |
| Java | A class-qualified static method call |
| C, C++ | A call through a project header paired with its source by directory and filename stem |

**Share the work.** The graph’s [scanner](../../tools/_test_graph/core/scan.py) and [index](../../tools/_test_graph/core/index.py) restrict some cross-file links to tests. [Code Map](../../tools/_architecture/code_map/analysis.py) already asks readers about ordinary source files, but its module links alone cannot identify the calling function.

Keep language rules in the [source readers](../../tools/_source_analysis/languages). Use their candidate paths and, where needed, `complete_snapshot(callers=…)` to resolve names across files. Feed the calling function and its targets through [the shared resolver](../../tools/_source_analysis/resolver.py) and its existing `direct_users` route. Keep Code Map optional. Add no language branches in the core, second parser, persistent call graph or runtime discovery.

**Keep the result narrow.** Resolve each side of a change from its own tracked inputs. Use the same direct links for selection and per-test result keys. A changed or removed Promise must reach its former callers. Keep the [existing rule for a first Promise](../../tools/_test_graph/core/keys.py). Adding it leaves the caller’s guard out of selection but can make that caller’s saved pass stale. Preserve same-file behavior, file guards, explicit calls and the default links of tests without guards.

**Resolve ambiguity within the language’s rules.** An import alone does not make every function a caller. Keep every candidate the call could reach. In [MATLAB](../../tools/_source_analysis/languages/matlab.py), keep all matching visible entries and respect private-folder scope. In [C](../../tools/_source_analysis/languages/c.py) and [C++](../../tools/_source_analysis/languages/cpp.py), follow the configured include search order. Pair `flow.h` with `flow.c` or `flow.cpp` beside it. If the implementation lives elsewhere, guard it explicitly.

**Carry reader results to the guarding tests.** Include the caller’s required reader inputs, such as a module manifest, in the [saved keys](../../tools/_test_graph/core/keys.py) of tests guarding its functions. A missing or unreadable required input prevents reuse. A partial answer keeps known links, flags the affected tests as partial and still allows saved results. Resolving a call alone must not add the called function’s whole body to the caller’s key.

**Keep explicit declarations.** When MATLAB computes a name at runtime but the author knows the possible files, list them in the caller’s opening `% Calls:` block. Even where automatic links overlap, every guard on that caller file or its definitions still depends on all Promises in each listed file. Preserve [the existing selection and key check](../../../tests/test_test_graph_matlab_reader.py#L287). For a Python test driving MATLAB through its engine, the direct guard `src/leaf.m::leaf` caught both body and Promise edits in the sweep.

## Rationale

Moving a function into its own file should leave callers protected. Resolving names can add work and newly found links can make affected passes stale on upgrade. Reuse compatible cached facts, refresh incompatible ones and preserve unrelated passes and the result format. Measure selection time on the same inputs. I have no timing estimate yet.

## Alternatives considered

Manual call lists alone repeat imports. Whole-file dependencies rerun unrelated tests. Consuming Code Map’s report would require an optional tool and lose function-level precision.

## Documentation / doctrine surface

Clarify automatic links and retain the `% Calls:` rule in the [testing rules](../../rules/testing.md), [graph guide](../../modules/test-graph.md) and shipped copies. Update [Testing](../../../docs/testing.md) and Unreleased. Align shipped code under `templates/modules/default-on/` and integrity records with local owners. No change to doctrine, installation choices or release checks.

## Evidence / verification plan

Use disposable [reference models](../../../reference-model) and the sweep examples. Predict selections and stale results for both edits in each language, including an unrelated function in the caller file and a caller two calls away. Compare cached and fresh reads. Where they distinguish different decisions, check a removed Promise, a moved target, visible and hidden namesakes, a changed or unreadable manifest, a partial answer, overlapping `% Calls:` and the Python-to-MATLAB guard.

Keep language examples with the models. Write public symbol Promises and narrow guards. Run only selected graph checks. Check coverage, prose, shipped copies and integrity. I read the code and sweep results and ran no permanent tests.

## Signals the change is wrong

A supported caller stays green after a changed Promise. A body-only edit reaches a caller through the new link. A name outside the reader’s candidate set attracts tests. A missing required input allows reuse. Any missing language leaves parity incomplete.

## Scope delta

Preserved. All ten languages are in scope.

## Review outcomes

1. Taken. Carry reader dependencies, refusals and partial answers to the guarding tests.
2. Taken. Specify MATLAB visibility and C and C++ header pairing. Limit the namesake check to excluded candidates.
3. Taken. Preserve the file-wide MATLAB declaration and `test_a_calls_edit_changes_its_promise_key`, including overlap with automatic links.
4. Taken. Allow separate plans while requiring one release for all ten languages.

## Decision -- Maintainer -- 2026-12-15

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "Okay, I accept the proposal as revised. Go ahead with implementation"
