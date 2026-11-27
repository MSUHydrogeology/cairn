# Plan: Bring the latest test graph controls into Cairn

**Source proposal**: dev/proposals/archive/2026-11-27-codex-sync-test-graph-updates.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Build summary

Add preview, resume, and promise coverage to Cairn's test graph. Verify named launches and workers more precisely while respecting the saved evidence and the existing release path.

## Source proposal

The [accepted proposal](../proposals/archive/2026-11-27-codex-sync-test-graph-updates.md) brings over the missing modflow_tools behavior for Cairn's development checkout. Complete it before the accepted Meter work.

## Scope

Use the committed modflow_tools graph at `74606320` as the source, including its earlier coverage, environment and receipt changes cited in the proposal. Edit the local selector, runner, plug-in, configuration, tests and testing guide. Preserve release roster, native candidate validation, the shared certifier and exact receipts. Keep the existing format-9 store and format-8 reader. Keep the current promise-only rule and template handling. Adopter shipment remains separate.

Proposed paths:
- `dev/tools/test_graph_coverage.py` for the source coverage inspection helper
- `dev/tools/test_graph_environment.py` for the source installed-package probe

**Reuse.** Compare source functions with `dev/tools/test_graph.py`, `dev/tools/test_graph_run.py`, and `dev/tools/test_graph_plugin.py` before porting. Keep inspection in `dev/tools/test_graph_coverage.py` and installed-package measurement in `dev/tools/test_graph_environment.py`. Extend the ordinary workflow with upstream preparation, pending recipe and publication checks. Preserve Cairn's native driver and branch at the existing command entry. Reuse safe path, board read, selection, graph applicability and writer lock helpers. Watch only installed packages exercised by Cairn's own tests.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Port coverage and lookup, confirm selector behavior, and update handoff guidance | Bounded read-only checks | Cairn graph and local guide |
| C2 | Port ordinary preparation, resume, exact pytest launch, environment admission and locked publication | One implementation round and focused cross-platform verification | Cairn runner, plug-in and CLI |

## Acceptance criteria

- C1. Committed and current coverage and owner lookup read only. Distinguish explicit guards from candidates, report incomplete or ambiguous comparisons, and identify named setup checks at handoff. Changes to test evidence inputs and explicit promises select affected tests. Unchanged implementation or readable template wording alone preserves passes. An unreadable or malformed declaration cannot clear a failure, including on recovery.
- C2. Preview and execution use the same ordinary preparation. Preview creates no store and launches nothing. Require invocation-specific approval for whole-graph ordinary launches, including conditional fallback and resume. Named resume requires the original canonical set and a valid saved binding to current applicable inputs. Earlier compatible boards and ordinary recipes remain readable.
- C2. Named launches check the complete applicable canary and exact tracked files, Python arguments and local workers before setup runs. Suppress out-of-scope launches on every path. A reported environment that disagrees with the controller or worker measurement cannot publish trusted evidence. Admission checks are driven by Cairn's watched packages and retain eligible earlier passes.
- C2. The locked ordinary merge preserves newer applicable failures, unrelated verdicts and existing release evidence. An ordinary pass creates no release receipt or base. A newer ordinary failure still shows a release gap until eligible evidence resolves it. The native adapter keeps its existing candidate, exact-case, collection, environment and host checks.

## Scope delta

**Scope delta**: preserved.

## Verification

Update the source-owned promises for the selector, runner and guide. Run focused public CLI controls in `tests/test_test_graph_port.py` for the changed promises, including preview, approval, resume, exact collection, workers, environment, writer conflict and a retained release receipt. Reuse the relevant existing certification fixtures for the release boundary. Use one small named check per supported host and one read-only live preview. Use focused positive fixtures for promise change, unchanged wording, malformed template recovery and unclear setup lookup. Record checks in the plan. Run scoped prose gates. No whole-suite run.
