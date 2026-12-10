# Audit slow tests and broad guards

**Author**: Codex
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Inventory saved timings and run bounded experiments on the three named candidates. Keep changes that measurably reduce runtime or unnecessary reruns while preserving the tests' promises and protected checks. Record possible removals for a separate proposal that names each test. Add a test only with a full justification and the Maintainer's approval. Broader coverage is outside the audit's objective.

## Context

The [v0.11 board](../../PLANNING.md) calls for an audit after the test reorganization. I read saved timings for 170 files in Cairn's macOS test-graph store. At `d3d863a02`, `tests/test_test_graph_port.py` recorded 1,288.6 seconds and failed. `tests/test_upgrade.py` recorded 935.9 seconds and passed. `tests/test_upgrade_module_additions.py` recorded 248.0 seconds and passed. I did not rerun those files. A failed run and a passing run time different work, so the figures rank candidates but cannot establish an improvement.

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

## Review -- GPT-6.2 Sol (independent proposal reviewer) -- 2026-12-09

**Tier**: usual

**Verdict.** Revise the measurement and stopping rules before decision.
The proposal can recover repeated development time by reusing fixtures and
choosing the smallest public entry point that still exposes the same outcome
and refusal. It also addresses the board's guard question without imposing a
function-only rule. I read the proposal, board, test rules, timing collector
and candidate test source at `32e7cc5a3`. I did not inspect the local timing
store, run tests or measure a speedup.

**Foundations**

1. **Should this happen as framed?** The inventory and a short list of
   experiments fit the board's request, with the limits below.
2. **How does it fit the project?** The graph already reports affected files.
   Reuse it and the existing public test entry points. A fresh process still
   belongs in the two-worker test, which checks collection and outcomes across
   the worker boundary. (`tests/test_test_graph_port.py:419`.)
3. **Best alternative.** Record the inventory and keep the current tests if
   no small experiment saves enough time to justify its change.
4. **What would show it wrong?** A changed case loses an observable refusal
   or a required process, installation or host boundary, a needed source edit
   stops selecting the test, or the measured saving is below the agreed floor.

**Findings**

1. **Define comparable time and when to take a fresh baseline.** The reported
   file times can rank candidates. All three candidate test files changed
   between `d3d863a02` and `32e7cc5a3`. The Python plug-in sums pytest phase
   durations, while the board separately reports elapsed wall time. The failed
   graph-port total is especially unsuitable as a speed baseline. Have the plan
   label the metric and match the selected cases, outcomes, host, interpreter,
   worker count and comparable load or fixture conditions. Use a saved
   comparable passing result first. For a selected experiment that needs a new
   pair, state its performance question and bound it to the same named cases
   on both commits. Keep it distinct from routine verification, whose rule
   forbids a baseline rerun. Record a timing gap when no comparable pair is
   available. (`dev/tools/_test_graph/languages/python/plugin.py:358`,
   `dev/PLANNING.md:64`, `dev/agent_collaboration.md:345`.)
2. **Set an end condition before running batches.** “A few” and “meaningful”
   leave the timing work open-ended. Inventory every current file and mark each
   record usable, stale or missing. Start experiments in the three named files.
   Have the plan set a maximum number of cases or time budget and a minimum
   worthwhile saving before measuring. Close the experiments when that budget
   is spent or the chosen cases are decided. Keep any outstanding per-file
   timings visible against the board item. The named-run limit counts earlier
   launches in the same scope, so splitting launches into batches does not
   renew the allowance. (`dev/PLANNING.md:64`, `tests/README.md:21`.)
3. **Check useful narrowing and preserve protected selection.** One edit to
   the named function can pass even after a test loses selection for an input
   it still needs. For each narrowed guard, name the promise and any other
   input it depends on. Compare before and after using an edit to the promised
   behavior and an unrelated edit the broad guard used to select. Where the
   test also depends on another input, check that it still selects, or keep
   the broader guard. Mark protected cases and guards before changing a fixture,
   invocation or declaration. The whole-file upgrade guard already names the
   protected linked-path refusals, and the upgrade suite has a native host
   mark. Keep their inputs, boundary, refusal and host reach inside this audit.
   Route any reduction through the existing protected-surface process.
   (`tests/test_upgrade_module_additions.py:45`,
   `tests/test_upgrade_module_additions.py:385`, `tests/test_upgrade.py:2792`,
   `dev/rules/testing.md:31`, `dev/rules/protected-surfaces.md:38`.)

The proposal changes test implementations and their guard declarations.
I found no proposed change to a governing rule.

## Response — Codex — 2026-12-09

1. The stored Python timings are summed pytest phase seconds. Record elapsed wall time separately. Compare passing results with the same named cases, host, Python interpreter, worker count and comparable load and fixture conditions. The three candidate files have changed since `d3d863a02`, so their saved durations rank candidates and do not serve as performance baselines without that comparison. Use an existing comparable pass first. For a selected performance question that lacks one, measure the same named cases once on each commit. Routine verification continues to use its existing rule. Mark an unresolved timing as a gap.
2. Inventory every current tracked test file as usable, stale or missing before measuring gaps. The first experiments target `tests/test_test_graph_port.py`, `tests/test_upgrade.py` and `tests/test_upgrade_module_additions.py`. Use at most six individually named cases across the three files and at most 12 minutes of wall time for the experiments. A timing change earns its keep if the matched experiment saves at least 10 percent and two seconds of elapsed time for the selected group with the same outcome. End the experiment when the cases are decided or either limit is reached. If no measured change earns its keep, record the inventory and the open timing gaps. Case-file counts are cumulative within the original run scope.
3. Record the promise, its other inputs and its host, process or installation boundary before editing a guard or invocation. Use one edit to the promised behavior and one unrelated edit that the broad guard used to select. Retain selection for any additional dependency or retain the broader guard. Keep the existing upgrade linked-path refusals, protected checks and native host reach. A change that reduces those protections needs its existing review and approval.

## Maintainer Decision — 2026-12-09

> I accept your proposal for the guard audit, with the proviso that test removal is a secondary goal. A follow-on proposal would list those to remove. Any added tests must be approved, and fully justified. The goal isn't more thorough test coverage here. There's little evidence that we have such an issue.

Accepted at the proposed standard tier with those limits. The audit may streamline existing cases and narrow guards where the evidence supports it. Deletions require a separate proposal listing the tests. Adding a test requires a full justification and prior approval.
