# Plan: Compact the test graph store

**Source proposal**: dev/proposals/archive/2026-12-07-codex-compact-graph-store.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../rules/testing.md), [certifying runs](../rules/certifying-runs.md) and [working agreements](../rules/working-agreements.md)

## Build summary

Store complete per-file input keys in less space and refuse writes that would make the graph unreadable.

## What exists

The graph runner reads strict JSON up to 16 MiB and locks around reading and replacing the saved graph. Ordinary results and release receipts use dictionaries of input names and digests in memory. Status and receipt verdicts already compare those complete dictionaries. The writer also manages earlier filenames and snapshot blobs. [Runner](../tools/test_graph_run.py) · [Receipt comparison](../tools/graph_release.py#L678)

## The work

- In the runner and its installed twin, write format 12 with one top-level table of unique `[name, digest]` pairs. Each ordinary result and each receipt that carries a key writes zero-based references into that table. Decode to the existing in-memory dictionaries before verdicts or comparisons. Bound the table, each key and total reference expansion. Refuse invalid references and two entries with the same name in one key. Use the existing semantic checks on decoded results.
- Check serialized bytes against the read limit before publication. Under the existing lock, refuse to replace a file already over the limit, an old-format result, or a newer format. Keep publication ordering and the last saved bytes on refusal.
- Retire old readers, folder moves, filename fallback, snapshot conversion and blob pruning. Recognize a real legacy file only to explain how to recover. An exact format-99 pointer stays inert. When a current canonical file exists it is authoritative. Leave legacy files and blobs for adopters to handle.
- Add the rebuild and independent translation instructions to the module guide and its installed twin. Include the format-11 ordinary and receipt key mapping. Record the upgrade effect in the Unreleased changelog.

## Scope check

Keep graph selection, verdicts, keys, per-file commits, receipt replay, test history, and environment identity decisions as they are. No new converter, plugin interface or doctrine surface.

## Shown working

- Compare complete keys, status including changed-input reasons, and receipt verdicts before and after a round trip. Use focused existing guards of the reader and writer where they cover these promises. Adapt their current-format fixtures and remove cases that only guard the retired formats.
- In a disposable store, check that both an over-limit candidate and an already oversized file leave the last bytes in place. Exercise malformed references including repeated names, old-format recovery, an inert pointer on rebuild and reopen, and a valid independently translated file. Measure written bytes from a copy of the supplied Mac graph. Use the prose gates and a committed coverage comparison at handoff.
