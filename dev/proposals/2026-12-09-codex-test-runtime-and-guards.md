# Audit slow tests and broad guards

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Use saved test-graph timings to find repeated costs, shorten the slowest test paths, and narrow guards where a function name covers the promise.

## Context

The [v0.11 board](../PLANNING.md) calls for an audit after the test reorganization. I read saved timings for 170 files in Cairn's macOS test-graph store. At `d3d863a02`, `tests/test_test_graph_port.py` recorded 1,288.6 seconds and failed. `tests/test_upgrade.py` recorded 935.9 seconds and passed. `tests/test_upgrade_module_additions.py` recorded 248.0 seconds and passed. I did not rerun those files. A failed run and a passing run time different work, so the figures rank candidates but cannot establish an improvement.

`tests/test_test_graph_port.py` contains cases that start the graph in a fresh Python process and cases that call the graph API directly. A process start is part of the promise when a case exercises interpreter relaunch, environment isolation or command-line behavior. A process start that merely reaches the same graph API can add setup cost without strengthening the assertion. The board also records that few guards name an exact symbol. Those counts alone cannot tell which guards should change.

## Proposal

1. Inventory the current test files and match them to existing timings. Record the commit and outcome with each timing and identify files whose timing is missing or stale. Fill meaningful gaps in batches under the existing test-run rules.
2. Start with the graph-port and upgrade files. Trace a few slow cases to separate fixture creation, Git commands, interpreter startup and the code each case is meant to exercise. Reuse a fixture or switch to an existing public in-process entry only where the same promise and failure remain observable. Preserve a real process or installation wherever that boundary is part of the promise.
3. Inspect guards first in the files being streamlined. Replace a broad guard with a symbol guard when the test's outcome is owned by that symbol. Keep the appropriate file or folder guard where a test exercises several owners or their integration, and state why. Compare the graph's affected test lists for representative changes before and after narrowing.
4. Record the changes that measurably reduced time and any remaining costs worth a later change. Keep existing protected checks and approvals. A proposal to remove or weaken a protected case follows its own review process.

## Rationale

Shared fixture costs can often be reduced while retaining the same public assertion. Combining the runtime and guard audit on the same files lets the implementer inspect each promise once. It also gives reviewers a concrete check against accidentally dropping the only test that exercises a boundary.

## Alternatives considered

Timing every file again before investigating would require another wide run and would repeat evidence already saved. Renaming every guard to a function could omit needed setup and integration coverage. Leaving the suite as it is preserves that coverage but leaves repeatable development costs unexplained.

## Documentation / doctrine surface

The plan will record the measurements and keep accurate `Guards:` declarations in the edited test files. The existing testing and protected-surface rules govern the audit.

## Evidence / verification plan

Use saved baseline timings when the cases, interpreter and conditions match. Measure before and after on the affected cases when a comparable baseline is missing. Record test outcomes, elapsed time and whether startup or fixture work still occurs. Compare the affected-file lists using the existing graph tools, including one source edit each narrowed guard should still select. Keep each existing protected check. Report unresolved timing or coverage gaps explicitly and use the existing release-certification process for whole-suite evidence.
