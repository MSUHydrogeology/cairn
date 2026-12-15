# Plan: Check the shared readers' version in the graph's fact cache and remove Code Map's link ceiling

**Source proposal**: dev/proposals/archive/2026-12-14-claude-reader-version-and-review-links.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: plan usual cd1ee8b05 (Claude (independent Plan Reviewer, claude-opus-5-5), 2026-12-14); code usual 902881a91 (Claude (independent Code Reviewer, claude-opus-5-5), 2026-12-14)
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Build summary

The graph rebuilds its saved reader facts when the shared readers' version is raised, and Code Map follows every caller and export link in every run.

Two Maintainer words shape this plan. The Decision changed part 2: "Drop the restriction altogether", so no option is added and the link ceiling goes in every run. The Plan change below changed part 1: saved facts are rebuilt only when a version is raised, never on any edit to reader code.

## What exists

**Shared readers.** `dev/tools/_source_analysis/` declares `FACTS_FORMAT = 7` (`_source_analysis/__init__.py:14`). It is raised when a shared reader's stored answer changes. Code Map already checks it (`dev/tools/_architecture/code_map/analysis.py:318-328`, `:455-497`), so Code Map needs no change for part 1.

**Graph fact cache.** `FactCache` in `dev/tools/_test_graph/languages/__init__.py` saves reader facts in `facts.json`, in the common Git directory every worktree shares (`dev/tools/_test_graph/core/store.py:125`). `from_data` (`:352`) discards the file when `format` differs from the graph's own `FACTS_FORMAT` (`:228`). `to_bytes` (`:425`) writes it. The graph's own number covers its adapters too: `languages/python/reader.py`, with `core/facts.py` and `core/scan.py`, also produce stored facts. Nothing in the file records the shared readers' version, so a raise there is missed. Test result keys do not depend on either number: `entry_key` (`:392`) hashes the interpreter, settings, call, reader, path, bytes and arguments only. The version goes in the file header.

**Link ceiling.** `caller_evidence` passes `limit=launcher.MAX_SYMBOLS` to `resolver.direct_users` and records a `caller-link-limit` gap (`analysis.py:280-283`). The export loop stops at the same number with an `export-link-limit` gap (`:288-301`). The parent refuses a worker answer with more than `MAX_SYMBOLS` callers or exports (`code_map/facts.py:181`). The resolver's `limit` parameter (`_source_analysis/resolver.py:210`, `:248`, `:316`) has no other caller; the graph's call at `dev/tools/_test_graph/core/guards.py:485` passes none. `MAX_SYMBOLS` also limits definitions (`code_map/scan.py:316`, `:322`, `:361`; `facts.py:162`, `:235`; `architecture.py:103`), and that use stays.

Consumer discovery reads the same caller evidence and gaps (`dev/tools/_architecture/consumer/discovery.py:26-39`) inside the same scan (`code_map/scan.py:425`). It loses the `caller-link-limit` gap, because the links are now complete. On a project past the command time limit, the whole command fails with exit 1 and a `command-time-limit` diagnostic (`code_map/cli.py:36-43`), so discovery returns no result rather than a partial one. The Maintainer chose that trade with the Decision. No document needs a change for it.

**Planned symbols.** None. Part 1 reuses the shared package's existing `FACTS_FORMAT`; part 2 only removes code.

## The work

Each `dev/tools/` file has a byte-identical copy under `templates/`: `_source_analysis/` and `_test_graph/` under `templates/modules/default-on/`, `_architecture/` under `templates/modules/team-gated/`. Every edit lands in both, and each changed file's hash is updated in `dev/.cairn/cairn-lock.yml`.

1. **`_test_graph/languages/__init__.py`.** `to_bytes` writes the shared readers' version as `'readers': source_package().FACTS_FORMAT`. `from_data` returns an empty cache when the saved `readers` is missing or differs. Raise the graph's own `FACTS_FORMAT` from 7 to 8, because the file's format changes: otherwise an older worktree sharing `facts.json` would ignore the new field and reuse facts from different reader code. This discards the saved facts once. Update the docstring and comment lines:
   - `:86`, `:225` and `:338`: raise the shared `FACTS_FORMAT` when a shared reader's stored answer changes; raise the graph's own when a graph adapter, `core/facts.py` or `core/scan.py` changes a stored fact, or when the cache file's format changes.
   - `:89` and `:337`: add a shared-version mismatch to the list of discards; an edit to graph code alone still discards nothing.
2. **`_architecture/code_map/analysis.py`.** Remove the `limit` argument and the `caller-link-limit` gap at `:280-283`, and the export cap and `export-link-limit` gap at `:288-301`.
3. **`_architecture/code_map/facts.py:181`.** `valid_caller_evidence` keeps its row-shape checks and the gap cap, and drops the caller and export count caps.
4. **`_source_analysis/resolver.py`.** Remove the `limit` parameter and the `limited` flag from `direct_users` and `_direct_users`; with `path` None, `direct_users` returns the users map alone. Update its promise. This changes no stored answer, so the shared `FACTS_FORMAT` stays at 7.
5. **`docs/code-map.md:33`.** Drop the `caller-link-limit` advice; say caller and export links are not capped, and that the command time limit still bounds the run and returns no map when reached. The definitions row at `:63` stays.

Doctrine surface: none. `docs/code-map.md` is descriptive.

## Scope check

The same as the proposal, except two changes in the Maintainer's words. Part 2: no `--all-links` option and no ceiling in any run (Decision: "Drop the restriction altogether"). Part 1: no readers digest; the graph checks the shared version number (Plan change below). The proposal's `architecture-review.md` change falls away, because the review needs no option.

## Shown working

- `tests/unit/test_test_graph_select.py::test_each_cached_reader_call_gives_what_the_reader_gives_cold_remembered_and_from_disk`: add one assertion that saved data read back with a different `readers` value gives an empty cache. No existing test checks a version mismatch, and it is the promise this plan adds.
- `tests/test_code_map_outline.py` runs Code Map end to end, with caller evidence (`test_outline_finds_relative_module_attribute`).
- A direct check, not kept: `map --root . --recommend` on Cairn reports calls from `tests/`, including `tests/test_interpreted_rows.py:181`, with no `caller-link-limit` gap, and finishes inside the command time limit.
- A direct check, not kept: run the graph's status twice on Cairn. The first run rebuilds facts under format 8, and the second reuses them.

Run both test files through the test graph, never plain pytest. Run `prose.py claims` on this plan and `python tests/check_cairn.py` for the doc edit.

## Review outcomes

1. Taken: step 1 keeps the rule for graph adapters, `core/facts.py` and `core/scan.py` in the rewritten lines.
2. Taken: step 1 adds the shared-version mismatch to the discard lists at `:89` and `:337`.
3. Taken: step 1 raises the graph's `FACTS_FORMAT` to 8, with the reason.
4. Not taken: Code Map is no longer edited for part 1. The Plan change keeps the shared version number, which Code Map already checks as a whole number.
5. Taken: What exists names Consumer discovery and what it loses.
6. Taken: What exists says the version goes in the file header and not in `entry_key`.
7. Taken, code review 1: `46e6bc934` adds the assertion that saved data with a different `readers` value loads as an empty cache; a graph run of `tests/unit/test_test_graph_select.py` at that commit is green.
8. Taken, code review 2: `631948ff6` adds the comment above the shared `FACTS_FORMAT` in both copies, with its lock hash.
9. Taken, code review 3: the closeout cites 36,556 callers, measured on the bytes of `c837b334b`.

## Plan change -- Maintainer -- 2026-12-14

The Maintainer's words, verbatim:

> "Are you sure they must be thrown away? They don't need to be thrown away unless the version increments..."

> "Throwing away perfectly good facts is not something we want. How much time is wasted isn't as important as the waste itself. Building sloppy code makes it hard to maintain and difficult to use--not to mention inefficient!."

> "Rewrite the plan as needed"

## Implementation closeout -- Claude (Implementer) -- 2026-12-15

It works. Steps 1 to 5 landed in `c837b334b`. Code review fixes landed in `631948ff6` (the raise rule beside the shared `FACTS_FORMAT`) and `46e6bc934` (the version-mismatch assertion). The changelog line came with the archive.

The build matches the text above. `LifecycleError` now subclasses `RuntimeError`, so `store.py:916` treats a failure to load the shared readers like any other unreadable cache.

Evidence, Mac, Cairn Python 3.13.13:

- Graph run at `c837b334b`: `tests/test_code_map_outline.py` and `tests/unit/test_test_graph_select.py`, 93 passed; the graph withheld the select file's result because Codex changed its inputs during the run.
- Graph run after it: `tests/security/test_code_map.py` and `tests/unit/test_test_graph_select.py`, 122 passed and 4 skipped (host skips); both recorded green.
- Graph run at `46e6bc934`: `tests/unit/test_test_graph_select.py`, green, with the new assertion.
- `map --root . --recommend` on the bytes of `c837b334b` (code reviewer): exit 0 in 15.7 s, status `complete`, 36,556 callers (16,108 from `tests/`, including `tests/test_interpreted_rows.py:181`), 1,699 exports, no link-limit gap, 11.8 MB of output.
- The shared `facts.json` header after two graph runs: format 8, readers 7, generation 2, 5,100 entries, so the second run reloaded facts saved under format 8.
- `verify_integrity.py --target .`: OK, 239 files, at `631948ff6`. `tests/check_cairn.py`: OK, 225 Markdown files. `prose.py claims` on this plan: 0.

Not run: Linux and Windows graph runs; the graph's other stale files, which the release check covers. No plain `pytest` was used.

Uncertain: Code Map's worker memory now grows with the number of links, bounded only by the command time limit. Nobody has run it on a project larger than Cairn.

## Plan costs

Project attribution on 2026-12-15 UTC was 64.1% (2,021 of 3,155 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| code-review-fold | claude-opus-5-5 | high | 19 | 934734.8 | 175.1 s | unknown | 1 |
| code-review | claude-opus-5-5 | high | 55 | 3241888 | none | unknown | none |
| implement | claude-opus-5-5 | high | 31 | 2294675.4 | 369.4 s | unknown | 3 |
| plan-review | claude-opus-5-5 | high | 50 | 2654629.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-claude-reader-version-and-review-links.md&#58; proposal-review | claude-opus-5-5 | high | 84 | 4808779 | none | unknown | none |

Commits: 11 before the archive commit (changed the plan or name it).
