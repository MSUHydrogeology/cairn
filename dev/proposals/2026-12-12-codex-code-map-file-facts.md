# Save Code Map's per-file analysis

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md)

## Decision summary

Let Code Map reuse saved per-file analysis when the source is unchanged, so a second full scan can skip parsing those files. The caller supplies a local cache file outside the scanned tree. Code Map continues to work on its own.

## Context

Code Map starts its analysis fresh on each command. Its Python parser shares work for byte-identical files within one scan. The test graph already saves the answers its readers compute. Code Map also needs facts specific to its reuse suggestions, such as words used inside each function and counts of syntax features. See the [previous Code Map work](../plans/archive/2026-12-11-code-map-ranking-and-display.md) and the [test graph facts cache](../plans/archive/2026-12-11-graph-persisted-facts-cache.md).

I reproduced the [Step 14 timeout](../PLANNING.md#v0111) on the Mac with Cairn Python 3.13.13. On an archive of commit `709aa05af`, `--outline` took 32.4 seconds and parsed 277 of 443 Python files. `--recommend` took 36.0 seconds and parsed 259 of 443. Both returned `incomplete` after hitting the 30-second parsing budget. The original revision, `7097786ba`, also timed out during `--outline`. The current runs started at one-minute load averages of 13.8 and 13.5. I added no load and measured no speedup.

## Proposal

1. Save the existing per-file Python parse results and the existing language-reader summaries. Reuse a result when the source bytes, analysis mode or reader settings, interpreter, and facts format match. Use one lookup pattern for these results. Reuse standalone cache helpers where they fit. Code Map should still work without the test graph installed.
2. Take the cache path from the caller. Keep the scanned tree read-only and preserve the current behavior for calls without a cache path. Keep the cache size bounded, use the established file replacement helper where it fits, and ignore a cache that is missing, unreadable, linked, or invalid. A timeout still produces an incomplete scan. Code Map can save validated file results from that scan for a later run.
3. Keep the outline, ranking, parsing limits, and test graph store and selection rules as they are. Leave the common reader and facts design to the existing v0.12 board item. The cold run still pays the cost of parsing.

Use heavy tier because the installed tool gains a file it reads and writes across commands. The plan-stage Security Review should look at how Code Map chooses that file, checks the saved data, and keeps writes outside the scanned tree.

## Rationale

Plan authors often run Code Map again after changing only a plan or one source file. The tool can still walk the tree and check file bytes while avoiding repeated work on every unchanged source file.

## Alternatives considered

- Keep the existing scan. This leaves the repeated work and the reproduced timeout.
- Increase the time limit. That would give the cold scan more time and leave repeat scans doing the same work.
- Share the test graph's stored facts now. Its cache lacks some fields Code Map needs, and using it directly would make the optional tool depend on the test graph. The [v0.12 shared-core item](../PLANNING.md#v012) is the place to settle the common format and ownership.

## Documentation / doctrine surface

Explain the cache option and the read-only scan boundary in the [shipped architecture guide](../../templates/modules/team-gated/architecture-review.md). Keep Cairn's tool and its shipped copy aligned, and refresh the corresponding install records. This changes tool behavior and its guide. No governing rule changes.

## Evidence / verification plan

On one Cairn snapshot, compare a cold and a warm scan. Record wall time and how many files each parsed. On a small disposable tree, compare the outline and suggestions with the cache disabled, then edit one source file and confirm it alone needs new analysis. Use the existing Code Map checks where they cover the changed behavior. Show once that a planted linked or invalid cache is ignored. The plan can use disposable probes for the new behavior.

## Signals the change is wrong

A warm run still parses unchanged files, an edit can leave a stale result, or cached and uncached runs on the same complete inputs give different advice. A cache failure must leave Code Map able to scan, and Code Map must never write into the inspected tree.

## Scope delta

None. This is the initial proposal.
