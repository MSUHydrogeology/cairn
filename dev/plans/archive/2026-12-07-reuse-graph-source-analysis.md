# Plan: Reuse source analysis within a test graph command

**Source proposal**: dev/proposals/archive/2026-12-07-codex-reuse-graph-source-analysis.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../../rules/testing.md) and [working agreements](../../rules/working-agreements.md)

## Build summary

Reuse Python parsing and analysis inside one graph command so `select` and `status` return the same results sooner.

## What exists

In the measured run at `f0fd47687`, Python parsing repeated across result-key and index construction. The current selector also parses normalized and comment-stripped source for different purposes. Some transforms edit the syntax tree in place. Relative imports and candidate data names depend on the file path and the tree being analyzed. The status command already shares one result-key calculation inside its report. [Source parsing](../../tools/test_graph.py#L2644) · [Result keys](../../tools/test_graph.py#L2963) · [Status report](../../tools/test_graph_run.py#L1453)

## The work

- In the graph selector, share command-local parsing by exact parser input and options. Verified Git blobs and worktree content both supply those inputs. Keep shared facts immutable and isolate the existing in-place transforms. Use the shared analysis across both sides of `select` and the work that computes keys. Share derived summaries or indexes only when their path, tree and data-name context match. Keep the unchanged comparison’s early exit.
- Give `status` the same command-local reuse through the existing report and key calculation. Keep the stdlib-only implementation and the installed selector and runner copies byte-identical to their Cairn twins. Update the module guide and its installed copy if the change warrants an explanation of command costs.

## Scope check

Follow the [accepted source-analysis proposal](../../proposals/archive/2026-12-07-codex-reuse-graph-source-analysis.md). Preserve selection, diagnostics, dependency and result-key rules, and applicability of existing saved results. The cache lasts for one invocation. The compact-store proposal and release certification remain separate. This plan changes no doctrine surface or native plugin interface.

## Shown working

- Run the existing ordinary Python selection guard. Use its fixture for one bounded comparison where a test blob stays identical and the named data file is tracked on only one side. Check that the two sides resolve the correct inputs. Exercise a mutable syntax transform in the same invocation and check that it leaves the original analysis available to later callers. [Existing selection fixture](../../../tests/test_test_graph_port.py#L2672)
- Fix the input for timing before edits. Use Mac Python 3.13 in the Cairn environment. Inspect the same pre-cache checkout in a scratch clone, with an unchanged copy of its existing Mac graph. Run each tool version from its own directory and pass the same scratch checkout as the command’s start location, so tools never replace tracked inputs in the measured tree. Confirm the loaded module origins. Use the immediate pre-implementation commit for the baseline, `select 9b340b81^ 9b340b81` for the committed change, `select HEAD HEAD` for the fast path, and `status` against the same saved graph. Use three fresh processes per timing case and compare medians and parser call counts. Capture the compared revision IDs, interpreter and saved-graph checksum.
- Before timing, confirm the baseline status report finds at least one applicable saved result and the parser count is nonzero. Compare applicability on that same saved graph after the change without recording new results.
- Agree on a worthwhile improvement before assessing the results. Use a median wall-time reduction of at least 20% on both changed selection and status as the working success criterion. Report the unchanged fast-path measurement and investigate any meaningful added overhead. Compare selected paths, diagnostics and result-key applicability on the same evidence. This is a one-time measurement for this change. Use the existing prose gates and one committed coverage comparison at handoff.

## Plan review -- Codex (Internal Plan Reviewer) -- 2026-12-07

The plan keeps the graph decisions and format within the accepted scope. Confirm that the timing fixture reaches the saved-result comparison. I traced parsing, selection, status, and the existing Python guard at `3891d9e34`. The nominated revisions resolve, and I found a Mac graph file in the shared Git directory. I did not run graph commands or time them.

**Foundations**

1. **What already exists?** Status already shares today's key calculation across its report. Reuse the fixture for `test_select_picks_only_files_whose_key_changes[data-in-text]` for the context probe by leaving the named data file absent on one side. Its existing case edits a file present on both sides. [Status report](../../tools/test_graph_run.py#L1490) · [Existing guard](../../../tests/test_test_graph_port.py#L2672)
2. **Is the arc complete?** Both public commands accept an explicit `start` path for a shared workload. The plan covers installed twins and saved keys. [Selector](../../tools/test_graph.py#L3807) · [Runner](../../tools/test_graph_run.py#L4572)
3. **Is there a simpler set of changes?** Start by sharing parses and keep the existing report cache. Share derived summaries only where timing justifies it and their inputs match. [Source parsing](../../tools/test_graph.py#L2644) · [Status report](../../tools/test_graph_run.py#L1490)

**[R1] Check that the status timing reaches the saved-result comparison.** If the copied graph reads as empty, `status` returns success before reading source or comparing keys. Two matching reports can then exercise neither promise. Before timing, require a populated baseline status report with an applicable saved result and a nonzero parser count. Compare applicability on that same graph after the change, without recording a new result. [Status branch](../../tools/test_graph_run.py#L4741)

**Briefing for the Maintainer.** The check keeps this a read-only comparison of the same saved evidence. The before-and-after timing will show whether the proposed reuse clears the plan's speed target.

## Plan review resolution -- Codex (Implementation) -- 2026-12-07

R1 is addressed in the benchmark setup. The context probe will reuse the existing Python selection fixture.

## Implementation evidence -- Codex (Implementation) -- 2026-12-07

I measured implementation `01c625716` against the pinned baseline `a38d9892b` on macOS arm64 with Cairn Python 3.13.13. The intervening commits before implementation edited only planning prose. I ran both tool versions from exported directories against the same scratch checkout and verified their module paths. The copied format-11 Mac graph's SHA-256 stayed `dcbdf4ea6a2e531edf0cce1ae764f52ff0978b99ea801e87faaacf953819b03b`. Status found one applicable green result and 106 stale files in both versions.

| Case | Baseline median | Implementation median | Parser calls per process |
|---|---:|---:|---:|
| `select 9b340b81^ 9b340b81` | 19.25 s | 8.44 s | 3,146 to 356 |
| `status` | 32.46 s | 14.42 s | 5,199 to 366 |
| `select HEAD HEAD` | 0.94 s | 1.09 s | 52 to 52 |

Each median uses three fresh command processes. Exit status, selected paths, report and diagnostics matched for every comparison. The unchanged case added about 0.15 seconds. The scope review and committed coverage comparison remain due before closeout.

The existing `data-in-text` case in `tests/test_test_graph_port.py` passed with the same interpreter. I reused its fixture in a temporary probe with the named JSON data file present on only one side. The unchanged test blob lost exactly that data input when the file was absent. Promise inputs from the original syntax survived hashing in the same analysis. Selection and complete keys matched the baseline. Both installed tool copies matched their development sources. I did not run a whole graph or certification.

## Code review -- Codex (Independent Internal Code Reviewer) -- 2026-12-07

I reviewed implementation commit `01c625716` and confirmed both installed twins match. I read the focused selection, key comparison and timing evidence in this plan. I ran one replay probe with six committed changes on Mac Python 3.13.13. I did not repeat the timings or run the graph suite.

**Foundations**

1. **What already exists?** The nested scopes in selection and key calculation allow a caller to share work while still permitting an isolated comparison. [Analysis scope](../../tools/test_graph.py#L112) · [Selection](../../tools/test_graph.py#L2373)
2. **Is the arc complete?** The selector caches exact parser bytes and source-only facts. Path-dependent summaries still read the current tree, and the docstring transform copies each branch it changes. The status entry shares those facts with prior-commit comparisons. [Docstring transform](../../tools/test_graph.py#L278) · [Path-dependent summary](../../tools/test_graph.py#L1419)
3. **Is there a simpler set of changes?** Open the outer selector scope only for `select`. Each replay comparison already opens a local scope. [CLI dispatch](../../tools/test_graph.py#L3855) · [Replay loop](../../tools/test_graph.py#L3993)

**[R1] Release source analysis between replay comparisons.** The CLI opens an analysis scope before dispatching `replay`, so a revision list keeps every parsed version and its derived facts until the command finishes. In the isolated probe, the number of live syntax trees for one edited source file grew from two after the first comparison to seven after the sixth. All were released at exit. Keep the outer scope off replay and show that the same probe releases each comparison’s trees while replay continues. The existing selection and status checks still cover result equivalence. [CLI dispatch](../../tools/test_graph.py#L3855) · [Replay loop](../../tools/test_graph.py#L3993)

## Revised implementation and closeout -- Codex (Implementation) -- 2026-12-07

Commit `158b14d4e` opens the outer selector scope only for a changed selection. I reran the reviewer’s isolated replay probe against the committed tools. No syntax tree from the edited fixture remained alive after any of its six comparisons. The public `result_keys` promise now states which inputs the key describes and how their hashes stay independent of Python's syntax tree dump format. The existing `select_tests` promises and guards cover the selection behavior.

I reran the three timed cases on the final tool version with the pinned checkout and the same Mac Python 3.13.13. All output and diagnostic comparisons and the saved graph checksum still matched.

| Case | Baseline median | Final median | Parser calls per process |
|---|---:|---:|---:|
| Changed selection | 19.25 s | 8.39 s | 3,146 to 356 |
| Status | 32.46 s | 14.54 s | 5,199 to 366 |
| Unchanged selection | 1.01 s | 1.05 s | 52 to 52 |

Changed selection took 56% less time and status 55% less. For the unchanged case I alternated baseline and revised commands in the same measurement window. The medians differed by 0.04 seconds and the commands parsed the same number of inputs.

The committed comparison `coverage d7e196c2c 158b14d4` exited 0. It listed 11 candidate files including the graph guard used above. I did not run those as a batch or certify the release. The graph's commands and settings are unchanged, so the module guide needs no instruction changes.

**Loop-fidelity sign-off.** The accepted proposal is delivered by `01c625716` and `158b14d4e`, with the focused selection and key evidence above and the final comparison in this section.

Dispositions: R1 addressed by the scope correction and verified with the focused replay probe. No follow-up from this plan remains open.

## Plan costs

The worktree report had no matching rows at archive. Backfilled from this repository's verified main-checkout Meter evidence through archive commit `4231ce3a2`. Meter reported partial coverage. Test time and agent turnaround are unknown.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| open-plan | gpt-6.2-sol | high | 8 | 322858.4 | unknown | unknown |
| internal-plan-review | gpt-6.2-sol | high | 12 | 103500.4 | unknown | unknown |
| resolve-plan-review | gpt-6.2-sol | high | 9 | 113954 | unknown | unknown |
| archive | gpt-6.2-sol | high | 5 | 134951.6 | unknown | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
