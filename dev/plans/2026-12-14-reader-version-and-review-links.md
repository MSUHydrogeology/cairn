# Plan: Key saved reader facts on the readers' bytes and remove Code Map's link ceiling

**Source proposal**: dev/proposals/archive/2026-12-14-claude-reader-version-and-review-links.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Build summary

Both tools rebuild their saved reader facts whenever a shared reader's code changes, and Code Map follows every caller and export link in every run.

The Decision changed part 2 from the proposal's `--all-links` option: "Drop the restriction altogether." So no option is added, and the link ceiling goes in every run.

## What exists

**Shared readers.** `dev/tools/_source_analysis/` is loaded by Session's `source_package` (`dev/tools/_session/shared.py:192`) through `load_source_package` in `dev/tools/tool_startup.py`. The loader reads every package file before running any of them, and records the bytes on the package as `__cairn_sources__` (`tool_startup.py:269-271`, `:349`). The package declares `FACTS_FORMAT = 7` (`_source_analysis/__init__.py:14`), which only Code Map reads.

**Graph fact cache.** `FactCache` in `dev/tools/_test_graph/languages/__init__.py` saves reader facts in `facts.json`. `from_data` (`:352`) discards the file when `format` differs from the graph's own `FACTS_FORMAT` (`:228`); `to_bytes` (`:425`) writes it. Nothing ties the file to the readers' code. The graph reaches the readers through `source_package()` (`:158`).

**Code Map fact cache.** The reader worker reports `getattr(languages, "FACTS_FORMAT")` as `facts_version` (`dev/tools/_architecture/code_map/analysis.py:318-328`). The parent asks for it before reusing saved rows and puts it in each reader key (`analysis.py:445-497`); it accepts only an `int` (`:460`, `:487`).

**Link ceiling.** `caller_evidence` passes `limit=launcher.MAX_SYMBOLS` to `resolver.direct_users` and records a `caller-link-limit` gap (`analysis.py:280-283`). The export loop stops at the same number with an `export-link-limit` gap (`:288-301`). The parent refuses a worker answer with more than `MAX_SYMBOLS` callers or exports (`code_map/facts.py:181`). The resolver's `limit` parameter (`_source_analysis/resolver.py:210`, `:248`, `:316`) has no other caller; the graph's call at `dev/tools/_test_graph/core/guards.py:485` passes none. `MAX_SYMBOLS` also limits definitions (`code_map/scan.py:316`, `:322`, `:361`; `facts.py:162`, `:235`; `architecture.py:103`), and that use stays.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_source_analysis.readers_digest` | New. Promises: return one SHA-256 digest over every file this package was loaded from, by name and bytes; return None when the package carries no loaded sources. New because both tools need the same answer and only the package knows its own files. The graph and Code Map call it directly; neither gets a wrapper. |

## The work

Each `dev/tools/` file has a byte-identical copy under `templates/`: `_source_analysis/` under `templates/modules/default-on/`, `_test_graph/` under `templates/modules/default-on/`, `_architecture/` and `architecture.py` under `templates/modules/team-gated/`. Every edit lands in both, and each changed file's hash is updated in `dev/.cairn/cairn-lock.yml`.

1. **`_source_analysis/__init__.py`.** Add `readers_digest()`, reading the package's own `__cairn_sources__` global, sorted by file name. Remove `FACTS_FORMAT`.
2. **`_test_graph/languages/__init__.py`.** `to_bytes` writes `'readers': source_package().readers_digest()`. `from_data` returns an empty cache when the saved `readers` is missing, None, or differs from the current digest. Keep the graph's own `FACTS_FORMAT` for its stored format. Rewrite the docstring lines at `:86` and `:338`, and the comment at `:225`, to say that a reader code change rebuilds facts by itself, and that `FACTS_FORMAT` is raised only when the cache's own format changes. Keep `:89` and `:337`: an edit to graph code still discards nothing.
3. **`_architecture/code_map/analysis.py`.** The worker reports `languages.readers_digest()` as `facts_version`. The parent accepts a `str` at `:460` and `:487`, and the type hints at `:412` follow. Remove the `limit` argument and the `caller-link-limit` gap at `:280-283`, and the export cap and `export-link-limit` gap at `:288-301`.
4. **`_architecture/code_map/facts.py:181`.** `valid_caller_evidence` keeps its row-shape checks and the gap cap, and drops the caller and export count caps.
5. **`_source_analysis/resolver.py`.** Remove the `limit` parameter and the `limited` flag from `direct_users` and `_direct_users`; with `path` None, `direct_users` returns the users map alone. Update its promise.
6. **`docs/code-map.md:33`.** Drop the `caller-link-limit` advice; say caller and export links are not capped, and that the command time limit still bounds the run and returns no map when reached. The definitions row at `:63` stays.

Doctrine surface: none. `docs/code-map.md` is descriptive.

## Scope check

The same as the proposal, except part 2: no `--all-links` option and no ceiling in any run, per the Decision quoted above. The proposal's `architecture-review.md` change falls away, because the review needs no option.

## Shown working

- `tests/unit/test_test_graph_select.py` near `:1427`, the fact cache round trip: add one assertion that the saved data read back under a different `readers` value gives an empty cache. No existing test checks this, and it is the promise the plan adds.
- `tests/test_code_map_outline.py` runs Code Map end to end through `--outline`, with caller evidence (`:132-145`), and exercises the changed handshake.
- A direct check, not kept: `map --root . --recommend` on Cairn reports calls from `tests/`, including `tests/test_interpreted_rows.py:181`, with no `caller-link-limit` gap, and finishes inside the command time limit.

Run both test files through the test graph, never plain pytest. Run `prose.py claims` on this plan and `python tests/check_cairn.py` for the doc edit.
