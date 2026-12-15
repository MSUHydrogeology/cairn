# Plan: Check the shared readers' version in the graph's fact cache and remove Code Map's link ceiling

**Source proposal**: dev/proposals/archive/2026-12-14-claude-reader-version-and-review-links.md
**Status**: awaiting-code-review
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: plan usual cd1ee8b05 (Claude (independent Plan Reviewer, claude-opus-5-5), 2026-12-14)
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

`tests/unit/test_test_graph_select.py` is claimed by Codex for a graph test reorganization. The one assertion this plan adds waits for that claim to clear, or is agreed with Codex first.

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

## Plan change -- Maintainer -- 2026-12-14

The Maintainer's words, verbatim:

> "Are you sure they must be thrown away? They don't need to be thrown away unless the version increments..."

> "Throwing away perfectly good facts is not something we want. How much time is wasted isn't as important as the waste itself. Building sloppy code makes it hard to maintain and difficult to use--not to mention inefficient!."

> "Rewrite the plan as needed"

## Code review -- Claude (Reviewer, claude-opus-5-5) -- 2026-12-14

I read `c837b334b` and checked a `git archive` copy of it with Cairn Python 3.13.13. I ran no permanent test file.

- A probe of `FactCache`: `to_bytes` writes `format` 8 and `readers` 7. `from_data` keeps the entry only when both match; a `readers` of 8, `None`, `True`, `"7"` or none at all gives an empty cache, and so does `format` 7.
- `python -I dev/tools/architecture.py map --root . --recommend` exited 0 in 15.7 s with status `complete`: 36,556 callers (16,108 from `tests/`, including `tests/test_interpreted_rows.py:181`), 1,699 exports, no link-limit gap, 11.8 MB of output.
- The four twins have their sources' blobs, and the four lock hashes match the commit's bytes. The shared `facts.json` header reads format 8, readers 7, gen 2, so a second run reloaded the new file.

1. **The planned assertion is missing.** Shown working adds one assertion to `test_each_cached_reader_call_gives_what_the_reader_gives_cold_remembered_and_from_disk`; it waits on Codex's active claim (`codex-4eae75e9-20261214T222332-798796`). Until then no permanent test fails if the `readers` check is dropped. Fix, once the claim clears or Codex agrees: `assert not languages.FactCache.from_data({**json.loads(cache.to_bytes()), "readers": -1}, python_version=languages.interpreter_version()).entries`.
2. **The raise rule sits only in the graph.** Raising the shared `FACTS_FORMAT` (`_source_analysis/__init__.py:14`) now discards both tools' saved facts, but that line has no comment, and `docs/`, `dev/modules/` and `dev/rules/` never name it. Someone editing a shared reader opens that file, not `_test_graph/languages/__init__.py:225`. Fix: above it, `# Raise when a reader changes what it stores for an unchanged file; Code Map and the test graph discard saved facts on a mismatch.`, with its twin and lock hash.
3. **A figure not measured on the commit.** The commit body gives 36,905 callers; the commit's bytes give 36,556. Fix: the closeout cites the commit's figure.

Uncertain: the worker's memory now grows with the number of links. Only the command time limit bounds it; `stdout_limit` is `None` (`_bounded/process/__init__.py:118`), as before. I did not try a project larger than Cairn.

**Foundations**:

1. **What already exists?** Planned symbols checked: none; none were added, and `_direct_users` stays module-private.
2. **Is the arc complete?** Each changed public function's `Promises:` block is updated. `core/guards.py:485` uses the non-detailed path, which is unchanged. Consumer discovery reads callers as before. No other document names the link ceiling; `docs/code-map.md:63` limits definitions. Finding 2 is the gap.
3. **Is there a simpler set of changes, including fewer tests?** I found none.
