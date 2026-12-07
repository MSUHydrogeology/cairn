# Reuse source analysis within a test graph command

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Target**: v0.10.1
**Rules that apply**: [testing](../rules/testing.md) and [working agreements](../rules/working-agreements.md)

## Decision summary

Reuse parsing and source analysis within each test graph invocation so `select` and `status` return the same answers sooner.

## Context

Claude measured `select` at 18.7 seconds for a one-commit change and 20.7 seconds for 23 files changed since v0.10.0. An unchanged comparison took 0.5 seconds, and `status` took 54 seconds. The profile recorded 3,395 Python parses for 265 tracked Python files, with two `result_keys` calls accounting for 88% of the sampled time. It also recorded five index builds. The 8.7 MB JSON read took 0.016 seconds. These were read-only measurements on the Mac at `f0fd47687` with Cairn's Python 3.13 environment. [Selector and keys](../tools/test_graph.py) · [Status reader](../tools/test_graph_run.py)

## Proposal

Hold one source-analysis cache per command. Reuse the facts derived from each file version across both sides of a comparison and across selection and key calculation. Identify committed content by its verified Git blob ID and worktree bytes by their content digest. Include any parser options required for the facts to agree. Keep path- and tree-dependent resolution bound to its own context. The current docstring-removal pass edits its syntax tree in place, so share immutable facts or give that pass an isolated tree.

Keep the cache in memory for the invocation. Preserve repository reads, result keys, guard scope and command output. Update the module guide only where this explains selection or status cost. This is a separate v0.10.1 item from plugin integration and store compaction.

## Shown working

Compare the selected files, diagnostics and saved-result states on the same representative inputs, including distinct revisions, a worktree edit and an unchanged comparison. On the same Mac and interpreter, record parse counts and elapsed times for the measured commands with cold processes. Retain existing correctness guards and add a targeted check only if they miss a cache-identity failure. The plan can set a performance target after the first implementation measurement.
