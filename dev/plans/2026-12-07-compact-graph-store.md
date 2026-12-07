# Plan: Compact the test graph store

**Source proposal**: dev/proposals/archive/2026-12-07-codex-compact-graph-store.md
**Status**: ready-to-implement
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../rules/testing.md), [certifying runs](../rules/certifying-runs.md) and [working agreements](../rules/working-agreements.md)

## Build summary

Store complete per-file input keys in less space and refuse writes that would make the graph unreadable.

## What exists

The graph runner reads strict JSON up to 16 MiB and locks around reading and replacing the saved graph. Ordinary results and release receipts use dictionaries of input names and digests in memory. Status and receipt verdicts already compare those complete dictionaries. The writer also manages earlier filenames and snapshot blobs. [Runner](../tools/test_graph_run.py) · [Receipt comparison](../tools/graph_release.py#L678)

## The work

- In the runner and its installed twin, write format 12 with one top-level table of unique `[name, digest]` pairs. Each ordinary result and each receipt that carries a key writes zero-based references into that table. A missing or null collection-only receipt key stays as it is and remains a receipt gap. Decode to the existing in-memory dictionaries before verdicts or comparisons. Bound the table, each key and total reference expansion. Refuse invalid references and two entries with the same name in one key. Use the existing semantic checks on decoded results.
- Apply the decoder's table and expansion limits and check serialized bytes against the read limit before preparing or publishing a replacement. Under the existing lock, refuse to replace a file already over the limit, an old-format result, or a newer format. Keep publication ordering and the last saved bytes on refusal.
- Retire old readers, folder moves, filename fallback, snapshot conversion and blob pruning. Recognize a real legacy file only to explain how to recover. An exact format-99 pointer stays inert. When a current canonical file exists it is authoritative. Leave legacy files and blobs for adopters to handle.
- Add the rebuild and independent translation instructions to the module guide and its installed twin. Include the format-11 ordinary and receipt key mapping. Record the upgrade effect in the Unreleased changelog.

## Scope check

Keep graph selection, verdicts, keys, per-file commits, receipt replay, test history, and environment identity decisions as they are. No new converter, plugin interface or doctrine surface.

## Shown working

- Compare complete keys, status including changed-input reasons, and receipt verdicts before and after a round trip. Use focused existing guards of the reader and writer where they cover these promises. Adapt their current-format fixtures and remove cases that only guard the retired formats.
- In a disposable store, check that a candidate over the byte or expansion limit and an already oversized file leave the last bytes in place. Include a collection-only receipt with no key alongside a keyed receipt. Exercise malformed references including repeated names, old-format recovery, an inert pointer on rebuild and reopen, and a valid independently translated file. Measure written bytes from a copy of the supplied Mac graph. Use the prose gates and a committed coverage comparison at handoff.

## Plan review -- Codex (Internal Plan Reviewer) -- 2026-12-07

The format change fits at the graph file boundary. I traced the writer, status, release collection and receipt verdict at `a38d9892b`. I ran no graph commands or size measurements.

**Foundations**

1. **What already exists?** Keep the strict JSON reader and the checks for the decoded graph. The writer already checks and serializes the changed graph under its lock. [Reader](../tools/test_graph_run.py#L557) · [Writer](../tools/test_graph_run.py#L1037)
2. **Is the arc complete?** Old files need the recovery message at run preparation and at publication. An existing guard checks both boundaries for a newer format and gives a place to verify the same preservation when the file is oversized. [Run preparation](../tools/test_graph_run.py#L3383) · [Preservation guard](../../tests/test_test_graph_port.py#L1909)
3. **Is there a simpler set of changes?** Keep complete keys in memory and share one conversion for the results and receipts. The status and release comparisons can stay as written. [Status comparison](../tools/test_graph_run.py#L1453) · [Release comparison](../tools/graph_release.py#L728)

**[R1] Keep a collection record that has no result key.** The collection-only path writes `key=keys.get(path)` before running any cases. A missing or null key remains a receipt gap in the current verdict. State explicitly that it stays missing or null on disk and does not invalidate ordinary saved results. Include it alongside a keyed receipt in the round trip. [Collection write](../tools/test_graph_run.py#L2757) · [Receipt gap](../tools/graph_release.py#L728)

**[R2] Apply the read limits before publication.** A file under 16 MiB can still exceed the table or expansion bounds. Require matching limits on writer and reader before the writer calls `prepare` or replaces the old graph. Include a small-byte candidate that fails the expansion bound in the same disposable size check. [Publication boundary](../tools/test_graph_run.py#L1041)

**Briefing for the Maintainer.** Both findings preserve existing evidence and verdicts. The Mac comparison will measure the savings and show whether independently translated records reopen.

## Plan review resolution -- Codex (Implementation) -- 2026-12-07

R1 preserves collection-only receipts and checks their gap alongside a keyed receipt. R2 applies identical read and write bounds before any publication step and checks both limits.
