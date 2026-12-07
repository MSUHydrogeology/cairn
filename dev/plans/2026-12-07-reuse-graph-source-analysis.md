# Plan: Reuse source analysis within a test graph command

**Source proposal**: dev/proposals/archive/2026-12-07-codex-reuse-graph-source-analysis.md
**Status**: ready-to-implement
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../rules/testing.md) and [working agreements](../rules/working-agreements.md)

## Build summary

Reuse Python parsing and analysis inside one graph command so `select` and `status` return the same results sooner.

## What exists

In the measured run at `f0fd47687`, Python parsing repeated across result-key and index construction. The current selector also parses normalized and comment-stripped source for different purposes. Some transforms edit the syntax tree in place. Relative imports and candidate data names depend on the file path and the tree being analyzed. The status command already shares one result-key calculation inside its report. [Source parsing](../tools/test_graph.py#L2644) · [Result keys](../tools/test_graph.py#L2963) · [Status report](../tools/test_graph_run.py#L1453)

## The work

- In the graph selector, share command-local parsing by exact parser input and options. Verified Git blobs and worktree content both supply those inputs. Keep shared facts immutable and isolate the existing in-place transforms. Use the shared analysis across both sides of `select` and the work that computes keys. Share derived summaries or indexes only when their path, tree and data-name context match. Keep the unchanged comparison’s early exit.
- Give `status` the same command-local reuse through the existing report and key calculation. Keep the stdlib-only implementation and the installed selector and runner copies byte-identical to their Cairn twins. Update the module guide and its installed copy if the change warrants an explanation of command costs.

## Scope check

Follow the [accepted source-analysis proposal](../proposals/archive/2026-12-07-codex-reuse-graph-source-analysis.md). Preserve selection, diagnostics, dependency and result-key rules, and applicability of existing saved results. The cache lasts for one invocation. The compact-store proposal and release certification remain separate. This plan changes no doctrine surface or native plugin interface.

## Shown working

- Run the existing ordinary Python selection guard. Use its fixture for one bounded comparison where a test blob stays identical and the named data file is tracked on only one side. Check that the two sides resolve the correct inputs. Exercise a mutable syntax transform in the same invocation and check that it leaves the original analysis available to later callers. [Existing selection fixture](../../tests/test_test_graph_port.py#L2672)
- Fix the input for timing before edits. Use Mac Python 3.13 in the Cairn environment. Inspect the same pre-cache checkout in a scratch clone, with an unchanged copy of its existing Mac graph. Run each tool version from its own directory and pass the same scratch checkout as the command’s start location, so tools never replace tracked inputs in the measured tree. Confirm the loaded module origins. Use the immediate pre-implementation commit for the baseline, `select 9b340b81^ 9b340b81` for the committed change, `select HEAD HEAD` for the fast path, and `status` against the same saved graph. Use three fresh processes per timing case and compare medians and parser call counts. Capture the compared revision IDs, interpreter and saved-graph checksum.
- Before timing, confirm the baseline status report finds at least one applicable saved result and the parser count is nonzero. Compare applicability on that same saved graph after the change without recording new results.
- Agree on a worthwhile improvement before assessing the results. Use a median wall-time reduction of at least 20% on both changed selection and status as the working success criterion. Report the unchanged fast-path measurement and investigate any meaningful added overhead. Compare selected paths, diagnostics and result-key applicability on the same evidence. This is a one-time measurement for this change. Use the existing prose gates and one committed coverage comparison at handoff.

## Plan review -- Codex (Internal Plan Reviewer) -- 2026-12-07

The plan keeps the graph decisions and format within the accepted scope. Confirm that the timing fixture reaches the saved-result comparison. I traced parsing, selection, status, and the existing Python guard at `3891d9e34`. The nominated revisions resolve, and I found a Mac graph file in the shared Git directory. I did not run graph commands or time them.

**Foundations**

1. **What already exists?** Status already shares today's key calculation across its report. Reuse the fixture for `test_select_picks_only_files_whose_key_changes[data-in-text]` for the context probe by leaving the named data file absent on one side. Its existing case edits a file present on both sides. [Status report](../tools/test_graph_run.py#L1490) · [Existing guard](../../tests/test_test_graph_port.py#L2672)
2. **Is the arc complete?** Both public commands accept an explicit `start` path for a shared workload. The plan covers installed twins and saved keys. [Selector](../tools/test_graph.py#L3807) · [Runner](../tools/test_graph_run.py#L4572)
3. **Is there a simpler set of changes?** Start by sharing parses and keep the existing report cache. Share derived summaries only where timing justifies it and their inputs match. [Source parsing](../tools/test_graph.py#L2644) · [Status report](../tools/test_graph_run.py#L1490)

**[R1] Check that the status timing reaches the saved-result comparison.** If the copied graph reads as empty, `status` returns success before reading source or comparing keys. Two matching reports can then exercise neither promise. Before timing, require a populated baseline status report with an applicable saved result and a nonzero parser count. Compare applicability on that same graph after the change, without recording a new result. [Status branch](../tools/test_graph_run.py#L4741)

**Briefing for the Maintainer.** The check keeps this a read-only comparison of the same saved evidence. The before-and-after timing will show whether the proposed reuse clears the plan's speed target.

## Plan review resolution -- Codex (Implementation) -- 2026-12-07

R1 is addressed in the benchmark setup. The context probe will reuse the existing Python selection fixture.
