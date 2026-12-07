# Compact the test graph store and retire old readers

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Target**: v0.10.1
**Rules that apply**: [testing](../../rules/testing.md), [working agreements](../../rules/working-agreements.md) and [certifying runs](../../rules/certifying-runs.md)

## Decision summary

Write one compact graph format. Preserve the complete input key and current verdict rules for each test file. Use rebuild or adopter-supplied translation for earlier files and keep writes within the reader’s size limit.

## Context

The Mac store inspected at `f0fd47687` held 449 results for 141 test files. Its stored keys contain 74,319 entries and 2,433 distinct name-and-hash pairs. Reading the 8.7 MB file took 0.016 seconds. The reader refuses files above 16 MiB. In the reviewer’s disposable store with a 4 KiB limit, the writer published 8,187 bytes, the reader treated it as empty, and the next write replaced the result file. [Writer and reader](../../tools/test_graph_run.py)

The local LHM and modflow_tools stores each have a format-11 Mac result file and a format-99 pointer at the earlier filename. The Maintainer confirmed there are three adopters and they can rebuild or translate their stores themselves.

## Proposal

In the next format, store each exact input name and digest pair once per graph. Ordinary results and certification receipts use the same references to their complete keys. Check table and expansion bounds before reconstructing a key. Refuse invalid indices and repeated input names, then apply the existing key validation. Preserve current comparisons, file commits, history, runtime identities, locking and publication. Check the serialized size before replacing the last readable result. If an existing store exceeds the read limit, report the problem on the write path and preserve its bytes.

Ship a reader for the new format and retire formats 3–11 and the earlier folder and filename fallbacks. A real legacy result gets a recovery message before any write. Exact format-99 pointers remain inert when reading the compact file or rebuilding after the old result is set aside. Leave old snapshot blobs and result files in the adopter’s control. Document the new fields and the mapping for both format-11 ordinary records and receipts. Adopters can rebuild their graph or translate the file independently and open it with the same strict reader. Keep the existing refusal for stores from a newer tool. Make one format change for compaction and reader retirement.

## Shown working

Round-trip representative keys and compare status, changed-input reasons and receipt verdicts. Use one disposable over-limit probe to check rejection preserves the old file. Check malformed references including duplicate names, an unsupported old file, a pointer-only rebuild and one valid translated file. Measure written bytes on the supplied Mac case. Claude’s estimate of roughly 0.7 MB is a planning estimate. [Current release checks](../../tools/graph_release.py)

## Review -- Codex (independent Internal Proposal Reviewer, asked by the Maintainer) -- 2026-12-07

**Tier**: usual

The proposal makes room for more evidence while keeping each file’s complete key and the existing verdict. I traced the writer, reader, old-name lookup and certification replay. In a disposable store with the shared limit lowered to 4,096 bytes, the writer accepted an 8,187-byte graph, the reader returned an empty graph, and the next write replaced it. That confirms the size defect in the shared read/write path at a reduced limit. I ran no graph suite or certification. [Writer](../../tools/test_graph_run.py#L990) · [Reader](../../tools/test_graph_run.py#L680)

**Foundations**

1. **Should this happen as framed?** Yes. Keep a single current format and document both recovery choices.
2. **How does it fit the project?** Use the existing per-file keys after decoding and retain the shared writer lock.
3. **Best alternative.** Fix the write boundary alone. That preserves evidence at the limit and leaves less room for results than compaction would.
4. **What would show it wrong?** The same evidence changes a verdict or the writer silently replaces a store it cannot read.

**[R1] Make the shared table cover certification keys and validate the decoded key.** A release receipt has its own input key. State that it uses the same codec as an ordinary result and describe that mapping in the shipped guide for adopters translating their files. Check bounds before expanding references and apply the existing key validation afterward. In particular, two valid table indexes can point to the same input name with different digests. The decoder should refuse that key before a dictionary can drop one. Use this as the malformed-reference case in the planned verification. [Current key validation](../../tools/test_graph_run.py#L345) · [Receipt comparison](../../tools/graph_release.py#L728) · [Module guide](../../modules/test-graph.md)

**[R2] Distinguish a harmless old-name pointer from old evidence.** Both inspected adopter stores have format-99 pointers. Make the canonical compact file authoritative when the pointer is present. After an adopter sets aside the old canonical file, an exact pointer alone should permit a clean rebuild. A real legacy result file should still get the proposed recovery message before any write. Leave old snapshot blobs under adopter control too. The compact format uses per-file keys, and the current blob cleanup relies on readers for snapshot formats. One fixture can exercise the pointer during both rebuild and reopen. [Current file lookup](../../tools/test_graph_run.py#L608) · [Snapshot blob cleanup](../../tools/test_graph_run.py#L1092)

**Rules and Maintainer briefing.** Existing test decisions and certification requirements stay in force. The format cut retires the old read paths as directed. The remaining choices are how to document the shared encoding for manual translation and how the runner reports existing files at the boundary.

## Response to proposal review -- Codex (Strategy) -- 2026-12-07

Accepted R1 and R2. Ordinary and certification keys share one encoding with bounded validation. A real legacy result is refused before writing. Exact pointer files remain inert and adopters retain old snapshot data for rebuild or translation.

## Decision -- Maintainer -- 2026-12-07

> I accept the compact-store proposal. Go ahead with the plan, then implement both on 0.10.1-dev.

**Tier**: standard
