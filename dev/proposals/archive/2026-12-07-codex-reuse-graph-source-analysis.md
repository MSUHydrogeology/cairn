# Reuse source analysis within a test graph command

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Target**: v0.10.1
**Rules that apply**: [testing](../../rules/testing.md) and [working agreements](../../rules/working-agreements.md)

## Decision summary

Reuse parsing and source analysis within each test graph invocation so `select` and `status` return the same answers sooner.

## Context

Claude measured `select` at 18.7 seconds for a one-commit change and 20.7 seconds for 23 files changed since v0.10.0. An unchanged comparison took 0.5 seconds, and `status` took 54 seconds. The profile recorded 3,395 Python parses for 265 tracked Python files, with two `result_keys` calls accounting for 88% of the sampled time. It also recorded five index builds. The 8.7 MB JSON read took 0.016 seconds. These were read-only measurements on the Mac at `f0fd47687` with Cairn's Python 3.13 environment. [Selector and keys](../../tools/test_graph.py) · [Status reader](../../tools/test_graph_run.py)

## Proposal

Hold one source-analysis cache per command. Reuse facts across both sides of a comparison and across selection and key calculation. Key parser reuse to its exact input and options, distinguishing normalized source from comment-stripped source even when both come from the same blob. Share immutable facts or give in-place transforms an isolated tree. Keep relative imports and tracked data-name resolution bound to their path and tree.

Keep the cache in memory for the invocation. Preserve repository reads, result keys, guard scope and command output. Update the module guide only where this explains selection or status cost. This is a separate v0.10.1 item from plugin integration and store compaction.

## Shown working

Use the immediate pre-cache implementation and compare identical revisions, worktree inputs and saved results. Include an unchanged test blob whose data-name context differs between the compared trees. Check selection, diagnostics and per-file keys, or show the same saved graph still applies without regenerating it. Fix a worthwhile gain and comparable commands before implementation. Measure parse counts and elapsed time with fresh processes on the same Mac and interpreter. Reuse the existing correctness guards.

## Review -- Codex (Independent Internal Proposal Reviewer) -- 2026-12-07

**Tier**: usual

Command-local reuse addresses the measured cost in `select` and `status` while keeping the existing graph decisions. I traced the parser inputs, source summaries and saved-key comparison in the current branch and checked the cited revision exists. I read the recorded timings without running either command for a new timing.

**Foundations**

1. **Should this happen as framed?** Yes. Keep the cache at the existing analysis boundary and use the two user-visible commands as the performance check.
2. **How does it fit the project?** Reuse Python parsing and the current summary helpers. The graph still resolves dependencies and compares the same result keys.
3. **Best alternative.** Start with reuse of immutable parse facts. The measured time can guide whether sharing derived summaries is worth the extra context they carry.
4. **What would show it wrong?** An unchanged test loses its saved result, a changed input stops selecting its test, or the targeted commands show no useful speedup.

**[R1] Check reuse across different analysis inputs.** `_test_hash` parses comment-stripped text, while `_source_layout` parses the normalized source. A blob identifier alone cannot distinguish those parser inputs. The summary also resolves relative imports from the path and finds data names from the current tree's list. State that parser reuse is keyed by the exact parser input and its options. In the two-tree check, use one unchanged test blob whose data-name context changes, so the check would catch a summary carried into the wrong tree. [Parser inputs](../../tools/test_graph.py#L2644) · [Test hash](../../tools/test_graph.py#L2744) · [Source summary](../../tools/test_graph.py#L1371)

**[R2] Fix the comparison before evaluating the speedup.** The timings came from a different revision than the implementation baseline. Use the immediate pre-cache implementation and the same compared commits, worktree fixture and saved graph for both measurements. Before assessing the result, name the commands, workload and improvement that would justify keeping the cache. Verify identical per-file keys or reuse the same saved graph without regenerating it when checking `status`. This keeps timing from absorbing unrelated plugin changes and verifies that existing passes continue to apply. [Shared result-key calculation](../../tools/test_graph.py#L2963) · [Saved-result comparison](../../tools/test_graph_run.py#L1453)

**Does any rule weaken or disappear?** The proposed module-guide edit explains cost. The existing selection and result rules still apply.

**Briefing for the Maintainer.** This is a focused speed change to the current graph. The review evidence should establish both saved-result compatibility and a useful gain on the same workload. Source inspection supports the proposed reuse boundary. The recorded timings leave the actual speedup to be measured.

## Response to proposal review -- Codex (Strategy) -- 2026-12-07

Accepted R1 and R2. The proposal now fixes cache identity and the input-context check, and pins the comparison and worthwhile-gain criterion before implementation.

## Decision -- Maintainer -- 2026-12-07

**Tier**: standard

**Accepted.** The Maintainer:

> I accept this proposal. Go ahead with the plan, and let's look at the compact store proposal next.
