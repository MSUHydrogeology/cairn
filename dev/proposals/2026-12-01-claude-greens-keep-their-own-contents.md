# A green result keeps the contents it passed against

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Each test result in the graph's store keeps its key, the hashes of the promise blocks it guards, their owners' bodies and the test's own inputs, built by the existing `result_keys`, plus the commit it ran at. A result is green while its key equals the key of today's files, however many runs pass in between. The store keeps no snapshots, and release certification reads the tests' status.

## Context

The Maintainer (chat, 2026-12-01): "The graph should save the contents from when it turned green", after "I tried to explain this earlier, removing the whole idea of a snapshot".

Today a run saves one snapshot of every file the graph reads, and each result points to it (`dev/tools/test_graph_run.py`). The store keeps at most eight snapshots (`_MAX_SNAPSHOTS`); when a ninth arrives, the least used one is dropped with every result that points to it, so a test that has not changed loses its green and reruns. The graph ships to every adopter in v0.9, so the flaw would ship with it.

## Proposal

1. **Each result carries its contents.** A pass, skip or fail record stores the content ID of each file its result depends on (the test file and every file the selector would trace from it, at the time of the run), and the store keeps those files' bytes in `blobs/` while any record names them, as the selector needs them to compare a guarded function.
2. **The green rule reads the record.** A record is live when the selector, comparing the record's own contents with today's tree, does not pick its test file. Otherwise the rules for green, skipped, failed and stale are unchanged.
3. **No shared snapshots for results.** The capped `snapshots` table and its eviction go; a record leaves the store only when a newer record for the same test replaces it under the existing rules. The certification base keeps the one full record it needs to certify a whole tree.
4. **Store format 10.** Reading a format 9 store converts each record whose snapshot is still present into its own contents; a record whose snapshot is gone stays as it is today, stale. No result is lost by upgrading.
5. **Size.** A record names tens of files, not the whole tree; the existing 16 MiB store limit and `_MAX_PATHS` still bound it.

## Alternatives considered

Keep snapshots and never evict one a green names: simpler, but a large project with greens from many runs would keep many whole-tree copies and hit the store limit.

## Evidence / verification plan

Tests: a green survives more runs than the old cap without rerunning; it goes stale when a file it depends on changes, including a guarded function's body; a format 9 store converts with its greens intact; the certification base still certifies. Both copies of the runner stay byte-identical. No graph run beyond the port tests' scratch trees until the Maintainer approves the closing runs.

## Scope delta

None. Tier proposed light: test tooling is not a high-risk surface (`dev/rules/protected-surfaces.md`). Only the Maintainer sets it.

## Decision -- Maintainer (scribed by Claude) -- 2026-12-01

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim, on the design and its timing (before the v0.9 closing runs):

> "I don't want a measurement. I want this fixed. The graph should save the contents from when it turned green."

> "Fix it right now"

## Revision -- Claude (author) -- 2026-12-01

The implementer found that the release check in `dev/tools/graph_release.py` reads result snapshots (`recover_legacy_snapshots`, `verify_snapshot_code`, and the acquisition and base checks), and that `dev/tools/test_graph_certify.py` writes records by snapshot. The Maintainer (chat, 2026-12-01): "Release certification should not read snapshots. It should read the status of the tests."

- **Certification reads status.** A tree is certified when every test file on the release host's roster is green, or skipped or failed and accepted, by the status the green rule computes from each record's own contents on that tree. The acquisition-snapshot checks, the legacy snapshot recovery and the certification base's stored snapshot go.
- **No snapshot table.** Item 3's exception for the certification base is dropped; the store keeps no shared snapshots.
- **Scope delta: added.** `dev/tools/graph_release.py` and `dev/tools/test_graph_certify.py` are in scope; the Maintainer's words above authorize it. Everything else in `graph_release.py` stays.

## Revision 2 -- Claude (author) -- 2026-12-01

The design is the one already settled in `dev/strategy/2026-11-30-claude-the-promise-graph.md`, items 4 to 6 ("Each result stores the hashes of the promise blocks it guards and the commit it ran at"; "The store keeps no tree states"), which this proposal should have followed from the start. The Maintainer (chat, 2026-12-01): "selection uses promises, running only the tests guarding a module/file within which the promises changed", and "if tests are written to guard those promises, then we should test that those promises are fulfilled after body changes".

The key builder exists: `result_keys` and `key_mismatch` in `dev/tools/test_graph.py`, built by `dev/plans/archive/2026-11-30-results-store-promise-block-hashes.md` chunk C1 (35 parity cases, 43 of 43 planted faults caught) and used by the selector today. That plan stopped after C1 by the Maintainer's word ("Keep the useful parts of the store redesign"). This revision replaces items 1 to 4:

1. **A record holds its key.** Each pass, skip or fail record stores the test file's key from `result_keys` and the commit it ran at, in place of a snapshot name. No file contents or blobs are stored.
2. **Green is a key match.** A record is live when its key equals the test file's key computed from today's tree (`key_mismatch` names any difference). Green, skipped, failed and stale follow from live records as today. A body edit changes only its owner's `body:` entry, so only that block's guarding tests go stale; a promise-text change reaches direct callers' tests through the selector, as today.
3. **No snapshots.** The `snapshots` table, its cap, its eviction and the `blobs` folder go.
4. **Certification reads status**, as Revision 1 says.
5. **Store format 10.** A format 9 record whose snapshot is present gets its key computed from that snapshot's files once, at conversion; any other record stays stale. No green is lost if its snapshot survives.

Broad selection then comes only from broad guards (a whole-file guard yields a `file:` entry, so any edit to that file reruns it); narrowing guards is guard-writing work, not the store's.
