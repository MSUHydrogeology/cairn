# Connect the remaining Sweep C Promises to their tests

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: proposal usual b629d5bd0 (Codex GPT-6, 2026-12-15)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md)

## Decision summary

Add seven function guards to existing tests and let Cairn select its two build infrastructure tests for changes to top-level infrastructure in `reference-model/`. Each reference model keeps its own test graph.

## Context

The Maintainer asked for [Sweep C](../release/evidence/v0.11.1-sweeps-2026-12-14.md#c--promises-guards-and-outcomes) Promises and Guards. Of the 19 symbols checked, ten already have explicit guards. Seven have none or only an import. Two are in [the build engine](../../reference-model/build_engine.py). Both reference tests name that file, but a change to `Spec.link` in a disposable comparison changed both saved keys and selected neither file. The engine sits outside Cairn’s configured roots.

## Proposal

Add these symbols to the existing Guards lists. Keep each test in its current suite.

| Test | Symbol and check |
|---|---|
| [Selector](../../tests/unit/test_test_graph_select.py) | `config.read_pyproject` parses the project table and refuses invalid input. |
| [Run](../../tests/test_test_graph_run.py) | `status.render_board` lists failed and stale files. |
| [Compiled runners](../../tests/test_compiled_runners.py) | `launch.tool_file` locates the files whose digests identify the build tools. |
| [Interpreted runners](../../tests/test_interpreted_rows.py) | `launch.folder` determines the Julia load path. |
| [Native runners](../../tests/test_native_runners.py) | `launch.join` locates the committed R package list at the repository root. |
| [Store](../../tests/test_test_graph_store.py) | In the existing watched-distribution check, verify `environment.observe` reports the installed version and loaded module location. Check that `environment.identity` ignores mapping order and distinguishes different measurements. Guard both. |

Add `reference-model` as a `listed` root in [Cairn’s graph table](../../pyproject.toml). Exclude all its subfolders with `unread_folders`, including shared cases and the case reader. Keep the explicit guards for build inputs the [build](../../tests/test_reference_build.py) and [CLI](../../tests/test_reference_cli.py) tests read. Update their comments to distinguish top-level selection from existing saved input checks on nested build specifications. No model suite joins Cairn’s roster. Changing the roots changes the environment fingerprint, so the graph checks the canary.

In the existing loop over real build specifications, compare the loaded `Spec.link` with the linker arguments in the JSON file, in order. Expect an empty list when the file omits them.

## Rationale

An edit to a guarded function should select the test that checks it. Two functions in the store test need actual assertions to earn guards. No new test case, guard removal, plugin or graph algorithm change is needed. The module guides already have template inventory and link checks. Apply prose gates to the installed pages. Do not attach unrelated tests to those copies.

## Alternatives considered

Leaving the current guards alone misses edits. Reading every language under the reference directory as source would duplicate analysis the individual models already do.

## Documentation / doctrine surface

Only Cairn’s own configuration and tests change here. The Promise declarations describe existing behavior separately. No change to the shipped graph rules, release roster or installer.

## Evidence / verification plan

With Cairn Python 3.13.13 on Mac, a disposable comparison with the listed root selected both infrastructure tests for a build engine edit and neither for a model source edit. Check both selection and saved keys for edits to each of the seven functions, the engine and an unrelated model file. Check that the model tests stay outside Cairn’s roster. Use graph coverage and the selector for the committed changes. Run only selected development files through the graph, observing the host approval limit.

## Signals the change is wrong

A relevant edit misses its test. A model source or model test edit starts a Cairn test. A guard points only at setup.

## Scope delta

None. Keep existing tests and all their assertions.

## Review outcomes

1. Taken. The build test will check the order and default of the linker arguments without fixing their values in the test.
2. Taken. Compare the selected tests and saved keys across the full Cairn test inventory for model source edits and edits to the models’ own tests. Neither should affect any Cairn test. Run no model suite in Cairn.

## Maintainer addition -- 2026-12-15

“Make sure with reference-model/ that the models themselves are tested by their own tests. But the infrastructure is fine to test with our main Cairn tests”

## Decision -- Maintainer -- 2026-12-15

**Tier**: light

**ACCEPTED.** The Maintainer’s words, verbatim:

> Accept at light tier, but do not select the language-specific reference models as data, just the main folder
