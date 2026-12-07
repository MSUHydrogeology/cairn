# Plan: Reuse source analysis within a test graph command

**Source proposal**: dev/proposals/archive/2026-12-07-codex-reuse-graph-source-analysis.md
**Status**: awaiting-plan-review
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

- Reuse the existing guard for an ordinary Python selection. Use one bounded comparison where a test blob stays identical while a tracked data filename comes into or goes out of its tree. Check that the two sides resolve the correct inputs. Exercise a mutable syntax transform in the same invocation and check that it leaves the original analysis available to later callers.
- Fix the input for timing before edits. Use Mac Python 3.13 in the Cairn environment. Inspect the same pre-cache checkout in a scratch clone, with an unchanged copy of its existing Mac graph. Run each tool version from its own directory and pass the same scratch checkout as the command’s start location, so tools never replace tracked inputs in the measured tree. Confirm the loaded module origins. Use the immediate pre-implementation commit for the baseline, `select 9b340b81^ 9b340b81` for the committed change, `select HEAD HEAD` for the fast path, and `status` against the same saved graph. Use three fresh processes per timing case and compare medians and parser call counts. Capture the compared revision IDs, interpreter and saved-graph checksum.
- Agree on a worthwhile improvement before assessing the results. Use a median wall-time reduction of at least 20% on both changed selection and status as the working success criterion. Report the unchanged fast-path measurement and investigate any meaningful added overhead. Compare selected paths, diagnostics and result-key applicability on the same evidence. This is a one-time measurement for this change. Use the existing prose gates and one committed coverage comparison at handoff.
