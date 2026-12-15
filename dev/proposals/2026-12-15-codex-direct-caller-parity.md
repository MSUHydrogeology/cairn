# Give all ten languages the same direct-caller behavior across files

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

## Decision summary

Make a change to an existing function Promise reach tests guarding its direct callers across files in all ten languages.

Approve the additional selections for [#114](https://github.com/MSUHydrogeology/cairn/issues/114) in this release. Keep the one-call limit. A body edit alone must leave a caller's result green when none of its own inputs changed. Deliver all ten together. Keep explicit guards for calls the source cannot settle, including calls through another language's runtime.

## Context

Suppose `balance` calls `recharge` in another file. A test guards `balance`. Changing the units promised by `recharge` should select that test. Improving the calculation without changing its Promise should select only the tests guarding the changed calculation. A test guarding `report`, which calls only `balance`, stays green in both cases.

In the [December 15 comparison](../release/evidence/v0.11.1-sweeps-2026-12-14.md#direct-callers-in-114), we tried two edits in each of 21 disposable examples with Cairn Python 3.13.13. All ten same-file examples found the caller. Across files only the Python import worked automatically. A MATLAB file with an explicit `% Calls:` also worked, binding the target file's Promises as a group. The saved results followed the same choices on all 42 edits, including the misses.

## Proposal

**Identify the calling function and the definition it uses.** Require these ordinary forms to work across files, even when the author supplied no separate call declaration.

| Language | How the caller finds the function |
|---|---|
| Python | Imported function, retaining current aliases and re-exports |
| JavaScript | Named import from a relative module |
| MATLAB | Direct call to a visible function in another file |
| Julia, R | A function brought in by a literal `include` or `source`, respectively |
| Rust, Fortran | A module member brought into scope by `use` |
| Java | A class-qualified static method call |
| C, C++ | A call declared through a project header with a corresponding source definition |

**Share the work.** I traced two routes. The graph's [scanner](../tools/_test_graph/core/scan.py) asks the table readers for links on tests. Its [index](../tools/_test_graph/core/index.py) limits cross-file completion and reference resolution to tests. [Code Map](../tools/_architecture/code_map/analysis.py) already asks the same readers about source files. Some of its links describe a whole module. Those alone cannot tell which function called `recharge`.

Use the existing [source readers](../tools/_source_analysis/languages/) for language rules and the [shared resolver](../tools/_source_analysis/resolver.py) to connect each use to its definition. Reuse both the readers that supply candidate paths directly and those that need other files to settle a name. Give the graph one common answer. Keep Code Map optional. Add no language branches in the graph core, second parser, persistent call graph or runtime discovery.

**Keep the result narrow.** Resolve each side of a change from its own tracked inputs. Use the same direct links for selection and per-test result keys. A changed or removed Promise must reach its former callers. Keep the [existing rule for a first Promise](../tools/_test_graph/core/keys.py). Adding it leaves the caller’s guard out of selection but can make that caller’s saved pass stale. Preserve same-file behavior, file guards, explicit calls and the default links of tests without guards.

An import alone does not make every function in the importing file a caller. Respect scope and visibility. Preserve known links and existing handling of ambiguous, partial and unreadable inputs. Never guess from a matching name elsewhere in the project. For the mixed-language example in #114, guarding `src/leaf.m::leaf` directly in the Python test caught both edits to the MATLAB function. Keep that option and explain when it is needed.

## Rationale

Moving a function to its own file should leave its callers protected. The work lies in preserving which function used each name, especially across headers and modules. New links can make affected passes stale once on upgrade. Preserve unrelated passes and the result format. Reuse cached source facts and refresh incompatible ones. Measure the added selection time on the same inputs. I have no timing estimate yet.

## Alternatives considered

Requiring authors to list every call duplicates information the readers can recover. Treating an entire imported file as a dependency would rerun unrelated tests. Using Code Map's report directly would require an optional tool and could turn a possible match into a definite call.

## Documentation / doctrine surface

Update the [testing rules](../rules/testing.md), [graph guide](../modules/test-graph.md), their shipped copies, [Testing](../../docs/testing.md) and Unreleased. Explain automatic calls and explicit guards with the example above. Keep source and graph copies under `templates/modules/default-on/` aligned with their local owners and integrity records. No change to governing doctrine, installation choices or release checks.

## Evidence / verification plan

Use disposable copies of the [reference models](../../reference-model/) and the sweep examples. For each edit in each language, name the expected tests first. Compare that list with selection and the saved results that go stale. Include an unrelated function in the caller file and a caller two calls away. Check a removed Promise, a moved target, a duplicate name and the explicit Python-to-MATLAB guard where each distinguishes a different decision. Confirm cached and fresh reads agree.

Use existing graph checks selected for the changes. Keep language examples with the reference models. Write Promises on public symbols and keep test guards on the behavior they check. Check coverage, prose, shipped copies and integrity. I read the source and sweep results for this proposal. I ran no permanent tests.

## Signals the change is wrong

A supported caller stays green after a changed Promise. A body edit reaches a caller solely through the new link. An unrelated function with the same name attracts tests. A caller’s saved pass stays green despite a changed Promise that selected its test. Any missing language leaves parity incomplete.

## Scope delta

Preserved. All ten languages are in scope.

## Review -- Claude Opus 5.5 (Reviewer) -- 2026-12-15

**Tier**: usual

The proposal aims to feed function-level cross-file links into the one existing route that both selection and saved results already share. I read the proposal at `1b83ccfd0` and checked its claims in the code. Cross-file completion and reference resolution run only for tests (`dev/tools/_test_graph/core/index.py:290`, `:333`). Code Map attaches completed links to `<module>` (`dev/tools/_architecture/code_map/analysis.py:268-271`), so its links name no calling function. Selection and keys share `declared_guards` and `users` (`dev/tools/_test_graph/core/keys.py:281`, `dev/tools/_test_graph/core/guards.py:685`). The first-Promise rule is `keys.py:208`. The evidence summary matches the sweep record. I ran no tests.

**Foundations**:

1. **Should this happen as framed?** Yes. The gap lies in the links, not the one-call rule, and the proposal targets the links.
2. **How does it fit the project?** It uses `resolver.direct_users` and the readers' existing `complete_snapshot(callers=)`, which Code Map already calls.
3. **Best alternative.** A per-language `Calls:` list like MATLAB's. It is cheaper but asks every author to repeat the imports.
4. **What would show it wrong.** A table reader, such as C or Fortran, that cannot attribute a use to its enclosing function without a second parser.

**Does any rule weaken or disappear?** No. `dev/rules/testing.md:47` grows, provided its `% Calls:` sentence stays.

**Findings**:

1. **Source-side failures have no home.** Reader dependencies, unreadable answers and partial answers are recorded only for test files (`index.py:288-310`). Add: "A caller file's reader dependencies and unreadable or partial answers reach the keys of the tests that guard its functions, as a test file's own do."
2. **"Never guess from a matching name" clashes with two readers.** MATLAB links every file with the called name (`dev/tools/_source_analysis/languages/matlab.py:716`). C and C++ pair a header with its source by file stem (`c.py:80`, `cpp.py:34`). State the rule for each case. For example: "Where the language could bind several definitions, link them all. A definition outside the source paired with its header needs an explicit guard." Align Signals with that rule.
3. **`% Calls:` overlaps the new links.** `% Calls:` keys whole files (`keys.py:180-196`), and `dev/rules/protected-surfaces.md:9` protects `test_a_calls_edit_changes_its_promise_key`. Say that `% Calls:` and that expectation stay unchanged, and say when an author still needs `% Calls:`.
4. **"Deliver all ten together" may forbid splitting the plan.** `dev/agent_collaboration.md` > "Plans" asks for plans a reviewer can hold in one read. Write: "Release all ten together. The plan may separate the shared route from the language readers."
