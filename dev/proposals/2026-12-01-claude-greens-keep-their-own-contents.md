# A green result keeps the contents it passed against

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Each test result in the graph's store keeps its own record of the files it depends on, as they were when it was recorded, so a green result stays green until one of those files changes, however many runs pass in between. The shared, size-capped "snapshots" no longer decide whether a test is green.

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
