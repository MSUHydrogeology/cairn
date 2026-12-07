# Plan: Compact the test graph store

**Source proposal**: dev/proposals/archive/2026-12-07-codex-compact-graph-store.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../../rules/testing.md), [certifying runs](../../rules/certifying-runs.md) and [working agreements](../../rules/working-agreements.md)

## Build summary

Store complete per-file input keys in less space and refuse writes that would make the graph unreadable.

## What exists

The graph runner reads strict JSON up to 16 MiB and locks around reading and replacing the saved graph. Ordinary results and release receipts use dictionaries of input names and digests in memory. Status and receipt verdicts already compare those complete dictionaries. The writer also manages earlier filenames and snapshot blobs. [Runner](../../tools/test_graph_run.py) · [Receipt comparison](../../tools/graph_release.py#L678)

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

1. **What already exists?** Keep the strict JSON reader and the checks for the decoded graph. The writer already checks and serializes the changed graph under its lock. [Reader](../../tools/test_graph_run.py#L557) · [Writer](../../tools/test_graph_run.py#L1037)
2. **Is the arc complete?** Old files need the recovery message at run preparation and at publication. An existing guard checks both boundaries for a newer format and gives a place to verify the same preservation when the file is oversized. [Run preparation](../../tools/test_graph_run.py#L3383) · [Preservation guard](../../../tests/test_test_graph_port.py#L1909)
3. **Is there a simpler set of changes?** Keep complete keys in memory and share one conversion for the results and receipts. The status and release comparisons can stay as written. [Status comparison](../../tools/test_graph_run.py#L1453) · [Release comparison](../../tools/graph_release.py#L728)

**[R1] Keep a collection record that has no result key.** The collection-only path writes `key=keys.get(path)` before running any cases. A missing or null key remains a receipt gap in the current verdict. State explicitly that it stays missing or null on disk and does not invalidate ordinary saved results. Include it alongside a keyed receipt in the round trip. [Collection write](../../tools/test_graph_run.py#L2757) · [Receipt gap](../../tools/graph_release.py#L728)

**[R2] Apply the read limits before publication.** A file under 16 MiB can still exceed the table or expansion bounds. Require matching limits on writer and reader before the writer calls `prepare` or replaces the old graph. Include a small-byte candidate that fails the expansion bound in the same disposable size check. [Publication boundary](../../tools/test_graph_run.py#L1041)

**Briefing for the Maintainer.** Both findings preserve existing evidence and verdicts. The Mac comparison will measure the savings and show whether independently translated records reopen.

## Plan review resolution -- Codex (Implementation) -- 2026-12-07

R1 preserves collection-only receipts and checks their gap alongside a keyed receipt. R2 applies identical read and write bounds before any publication step and checks both limits.

## Implementation evidence

The runner writes format 12 and reads it back as complete per-file keys. `read_board` and `write_board` own the changed promises. The focused checks guard those two symbols. Legacy conversion, moves and blob pruning were removed with their tests. The guide documents rebuild and translation. The source and installed copies match. Implementation `df2e0593b` and `46c0376f`. [Reader and writer checks](../../../tests/test_test_graph_store.py) · [Module guide](../../modules/test-graph.md#upgrading-saved-results)

- On Mac Python 3.13.13, six direct store checks and eleven selected existing runner checks passed. The existing release fixture replayed saved receipts, including a newer failure at the same key. The store checks covered a null receipt key, independent format-12 input, malformed references, exact pointer files, preservation of earlier evidence and both limits before replacement.
- A copy of the Mac graph shrank from 8,667,992 to 607,797 bytes. Its 141 files, 449 records and complete decoded data matched format 11 apart from the version number. The format-11 input SHA-256 was `dcbdf4ea6a2e531edf0cce1ae764f52ff0978b99ea801e87faaacf953819b03b`. On the same pinned read-only tree the rendered report, states and changed-input reasons matched. The report showed one green and 129 stale files.
- Claim, link, snippet, neutrality and diff checks passed. Committed coverage from `df2e0593b^` to `46c0376f` exited 0 and resolved the direct store guard. It nominated 125 test files. No whole suite or release certification ran.

## Code review -- Codex (Independent Internal Code Reviewer) -- 2026-12-07

I reviewed `df2e0593b` and `46c0376f` against the implementation evidence and confirmed the installed runner matches the source. On Mac Python 3.13.13, I ran one disposable store probe from committed bytes. A collection-only receipt with an omitted key survived a round trip, a valid canonical graph won over the earlier filename, and an oversized file that appeared after preparation remained byte-for-byte intact. The publication callback did not run. I did not rerun the implementation tests or certify the release.

**Foundations**

1. **What already exists?** The codec restores ordinary and receipt dictionaries before verdicts. A missing or null receipt key stays a receipt gap. [Codec](../../tools/test_graph_run.py#L494) · [Receipt verdict](../../tools/graph_release.py#L728)
2. **Is the arc complete?** Both candidate limits run before preparation. Under the writer lock, the final check sees an oversized or incompatible graph that appeared after preparation. The existing test evidence covers changing inputs and replaying stored receipts. [Writer](../../tools/test_graph_run.py#L699) · [Store checks](../../../tests/test_test_graph_store.py)
3. **Is there a simpler set of changes?** Keep the format-11 mapping in the guide. Give earlier and unidentified formats the rebuild instructions, with no extra reader or converter. [Upgrade guide](../../modules/test-graph.md#upgrading-saved-results)

**[R1] Give a recovery instruction that fits the saved format.** The probe put a format-3 graph at the canonical path. The writer preserved it but told the adopter to use the new guide to translate it directly. The guide describes only format 11, whose result and receipt keys already have the required shape. Say to set the file aside and rebuild for every older graph, and offer the documented translation only for format 11. Where the version is unknown, say explicitly that the translation instructions apply only to format 11. A direct check of the two messages suffices. [Recovery message](../../tools/test_graph_run.py#L445) · [Upgrade guide](../../modules/test-graph.md#upgrading-saved-results)

## Revised after code review -- Codex (Implementation) -- 2026-12-07

R1 addressed. The archived recovery guide documents translation from format 11. All old formats get rebuild guidance, and an unknown old filename is told which format the translation covers. The direct writer check exercises formats 3 and 11 and the old locations.

The review covered `df2e0593b` and `46c0376f`. This revision resolves its only finding. No follow-ups remain.

## Plan costs

The worktree report had no matching rows at archive. Backfilled from this repository's verified main-checkout Meter evidence through archive commit `b58d7ca8f`. Meter reported partial coverage. Test time and agent turnaround are unknown.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| open-plan | gpt-6.2-sol | high | 7 | 109626 | unknown | unknown |
| internal-plan-review | gpt-6.2-sol | high | 14 | 236141.2 | unknown | unknown |
| resolve-plan-review | gpt-6.2-sol | high | 4 | 65237.6 | unknown | unknown |
| implement-compact-store | gpt-6.2-sol | high | 73 | 1766352 | unknown | unknown |
| handoff-code-review | gpt-6.2-sol | high | 18 | 492259.6 | unknown | unknown |
| internal-code-review | gpt-6.2-sol | high | 6 | 171940 | unknown | unknown |
| resolve-code-review | gpt-6.2-sol | high | 3 | 90596 | unknown | unknown |
| archive | gpt-6.2-sol | high | 5 | 140657.6 | unknown | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
