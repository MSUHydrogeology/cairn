# Save Code Map's per-file analysis

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Conventions](../../rules/conventions.md)

## Decision summary

Let Code Map reuse saved per-file analysis when the source is unchanged, so a second full scan can skip parsing those files. In a Git repository, the cache belongs in a `code-map` directory beside `test-graph` in the shared Git directory. The caller opts in by supplying the private cache directory, and Code Map scans normally if it cannot verify that directory.

## Context

Code Map starts its analysis fresh on each command. Its Python parser shares work for byte-identical files within one scan. The test graph already saves the answers its readers compute. Code Map also needs facts specific to its reuse suggestions, such as words used inside each function and counts of syntax features. See the [previous Code Map work](../../plans/archive/2026-12-11-code-map-ranking-and-display.md) and the [test graph facts cache](../../plans/archive/2026-12-11-graph-persisted-facts-cache.md).

I reproduced the [Step 14 timeout](../../PLANNING.md#v0111) on the Mac with Cairn Python 3.13.13. On an archive of commit `709aa05af`, `--outline` took 32.4 seconds and parsed 277 of 443 Python files. `--recommend` took 36.0 seconds and parsed 259 of 443. Both returned `incomplete` after hitting the 30-second parsing budget. The original revision, `7097786ba`, also timed out during `--outline`. The current runs started at one-minute load averages of 13.8 and 13.5. I added no load and measured no speedup.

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
- Share the test graph's stored facts now. Its cache lacks some fields Code Map needs, and using it directly would make the optional tool depend on the test graph. The [v0.12 shared-core item](../../PLANNING.md#v012) is the place to settle the common format and ownership.

## Documentation / doctrine surface

Explain the cache option and the read-only scan boundary in the [shipped architecture guide](../../../templates/modules/team-gated/architecture-review.md). Keep Cairn's tool and its shipped copy aligned, and refresh the corresponding install records. This changes tool behavior and its guide. No governing rule changes.

## Evidence / verification plan

On one Cairn snapshot, compare a cold and a warm scan. Record wall time and how many files each parsed. On a small disposable tree, compare the outline and suggestions with the cache disabled, then edit one source file and confirm it alone needs new analysis. Use the existing Code Map checks where they cover the changed behavior. Show once that a planted linked or invalid cache is ignored. The plan can use disposable probes for the new behavior.

## Signals the change is wrong

A warm run still parses unchanged files, an edit can leave a stale result, or cached and uncached runs on the same complete inputs give different advice. A cache failure must leave Code Map able to scan, and Code Map must never write into the inspected tree.

## Scope delta

None. This is the initial proposal.

## Review -- Codex (independent Proposal Reviewer, GPT-6.2 Sol) -- 2026-12-12

**Tier**: usual

The proposal lets a repeat scan reuse work while still reading current source bytes and reporting analysis that hits its limits. I read commit `6a0e9b080`, including both analysis paths, the test graph cache precedent, and the protected-surface rule. I ran no Code Map command, tests, or timing measurements.

**Finding 1. Specify who can write the cache.** Outside the scan root alone leaves an outside input: a selected file can supply facts to the currently read-only tool (`dev/tools/code_map.py:3-18`). That is heavy as written under the Proposals rule in `dev/agent_collaboration.md`. Ordinary cache code and routine install-record refreshes do not themselves trigger heavy review under `dev/rules/protected-surfaces.md`. Standard fits if the caller opts into a private directory outside the admitted root, with one fixed, tool-owned cache name and no writers from the scanned tree or other users. Use bounded reads and safe replacement in the verified directory. Skip caching if that boundary cannot be established. The Maintainer sets the tier.

**Finding 2. Define what a hit preserves.** The reader receives the relative path, and both analysis paths charge symbol budgets (`dev/tools/code_map.py:739-753`, `dev/tools/code_map.py:1233-1274`). Use one versioned JSON store for successful results, keyed by source digest, installed analysis identity, interpreter, and mode or settings, with relative path for reader facts. Charge hits against the existing limits in scan order. Check that renaming one reader input or upgrading a reader cannot return stale facts.

**Foundations**

1. **Should this happen as framed?** Keep both kinds of per-file result under the private-cache contract in Finding 1.
2. **How does it fit the project?** Reuse the bounded read and replacement primitives in `dev/tools/_session/contained.py`. Code Map keeps its own cache format and runs without the graph store.
3. **Best alternative.** Keep the current scan and narrow the root when the full scan times out. Repeat scans would still parse the same files.
4. **What would show it wrong?** A warm complete scan changes the advice, exceeds the budgets, or writes inside the admitted root.

The guide change can keep every governing rule and state where the cache writes.

## Response -- Codex (author) -- 2026-12-12

**Finding 1 accepted.** The revised interface takes an existing private directory controlled by the caller. The directory is outside the scanned tree and must exclude writes by other users. Code Map owns one fixed cache filename there. Use bounded reads and the existing safe replacement helper. If Code Map cannot verify the directory or its cache, it skips persistence and runs the current scan. This replaces the caller-selected cache file in the initial draft. I recommend standard tier for this design. The Maintainer sets the tier in the Decision.

**Finding 2 accepted.** Keep successful Python parse results and reader summaries in one versioned JSON cache. Key them by source digest, installed analysis identity, interpreter and analysis mode or reader settings. Include the relative path for reader summaries, since a reader can use it to build names. Cache hits count toward the existing scan limits in scan order. Time limits still use time actually spent. Add a small disposable check that a reader-relative rename and an analysis version change each cause a cache miss.

### Cache location

Use `code-map/facts.json` under the verified Git common directory for Git repositories. The test graph uses `test-graph/facts.json` under the same parent, which linked worktrees share. In a regular checkout the two directories sit side by side under `.git`. The caller opts in with the private Code Map directory. Each tool owns its own file, and Code Map can use its cache without a test graph store. The cache directory is outside the files admitted by the scan.

## Decision -- Maintainer -- 2026-12-12

**Tier**: standard

**ACCEPTED.** The Maintainer wrote:

> Okay, I accept the Code Map cache proposal at standard tier. Go ahead with the plan and review.
