# Compact the test graph store and retire old readers

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Target**: v0.10.1
**Rules that apply**: [testing](../rules/testing.md), [working agreements](../rules/working-agreements.md) and [certifying runs](../rules/certifying-runs.md)

## Decision summary

Write one compact graph format. Preserve the complete input key and current verdict rules for each test file. Use rebuild or adopter-supplied translation for earlier files and keep writes within the reader’s size limit.

## Context

The Mac store inspected at `f0fd47687` held 449 results for 141 test files. Its stored keys contain 74,319 entries and 2,433 distinct name-and-hash pairs. Reading the 8.7 MB file took 0.016 seconds. The reader refuses files above 16 MiB and can return an empty graph. Inspection of the writer found no matching size check before replacement. We have yet to reproduce the write boundary in a disposable store. [Writer and reader](../tools/test_graph_run.py)

The local LHM and modflow_tools stores each have a format-11 Mac result file and a format-99 pointer at the earlier filename. The Maintainer confirmed there are three adopters and they can rebuild or translate their stores themselves.

## Proposal

In the next format, store each exact input name and digest pair once per graph. A test result stores references to its complete input key. On read, resolve those references so the existing comparisons and changed-input explanations see the same values. Keep file commits, outcome history, runtime identities, locking and atomic publication under their current rules. Check the serialized size before replacing the last readable result. If an existing store exceeds the read limit, report the problem on the write path and preserve its bytes.

Ship a reader for the new format and retire formats 3–11 and the earlier folder and filename fallbacks. When the runner finds an old store, give a clear recovery message before any write. Leave the old file and pointers in the adopter’s control. Document the new fields and how to map format-11 input keys to the shared table. Adopters can set aside the old file and run their graph again, or translate it independently and feed the new file through the same strict reader. Keep the existing refusal for stores from a newer tool. Make one format change for compaction and reader retirement.

## Shown working

Round-trip representative records and compare their exact input keys, statuses, changed-input reasons and receipt verdicts. Use one disposable over-limit probe to check that rejection preserves the old file. Check malformed references, an unsupported old file, the newer-format refusal and one example of a valid translated file. Measure written bytes on the supplied Mac case. Claude’s estimate of roughly 0.7 MB is a planning estimate. [Current release checks](../tools/graph_release.py)
