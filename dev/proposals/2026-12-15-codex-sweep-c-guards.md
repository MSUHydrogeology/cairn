# Connect the remaining Sweep C Promises to their tests

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md)

## Decision summary

Add seven function guards to existing tests and let Cairn select its two build infrastructure tests when their inputs change. Each reference model keeps its own test graph.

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

Add `reference-model` as a `listed` root in [Cairn’s graph table](../../pyproject.toml). The selector compares tracked file identities for the existing explicit guards. Update the outside-root comments in [build](../../tests/test_reference_build.py) and [CLI](../../tests/test_reference_cli.py). Retain their computed-load guards. Cairn already checks the build specifications as data. No model suite joins Cairn’s roster. Changing the roots changes the environment fingerprint, so the graph checks the canary.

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

## Review -- Codex (GPT-6) -- 2026-12-15

**Tier**: usual

The useful boundary is that a build instruction selects Cairn’s infrastructure checks and an edit to a model stays with that model.

1. **Check the order promised by `Spec.link`.** [The CLI](../../reference-model/reference_cli.py#L550) passes those arguments to the linker. The [expansion check](../../tests/test_reference_cli.py#L165) accepts any nonempty list of resolved strings. If the property reversed the two arguments from [the C specification](../../reference-model/c/build.json), that check would still pass. In [the existing real-spec loop](../../tests/test_reference_build.py#L130), keep the loaded spec and compare its `link` with the declared list, or an empty list when omitted. That checks order and the default without pinning a compiler flag.
2. **Check the negative control across Cairn’s tests.** A [listed root](../tools/_test_graph/core/guards.py#L643) can select a test that lists the folder without an explicit guard. At `ecaa6cf42` I checked all 167 Cairn test files with the Python reader’s listing detector on a disposable export. None listed this root. Use the full test inventory for the proposed selection and key comparison on a model source and a model test. No model execution is needed.

**Foundations**

1. **Should this happen as framed?** The seven links follow real outputs once the proposed observation and fingerprint assertions are in place.
2. **How does it fit the project?** All ten model configurations already name their own test roots. Cairn’s [test scope](../tools/_test_graph/core/paths.py) stays under `tests/`.
3. **Best alternative.** Keeping the engine outside the roots preserves stale-result detection but leaves the reported selection miss.
4. **What would show it wrong.** A changed model file selects any Cairn test or changes its saved key.

I read the committed sources and used Cairn Python 3.13.13 on Mac. I ran no permanent test and did not exercise the proposed configuration. No rule weakens or disappears.
