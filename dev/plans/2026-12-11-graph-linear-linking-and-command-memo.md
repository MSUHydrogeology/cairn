# Plan 1: Linear linking and command-wide memoization (#130)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-graph-link-speed.md](../proposals/archive/2026-12-11-claude-graph-link-speed.md)
**Status**: ready-to-implement
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md`

## Build summary

Rewrite MATLAB, Java, and Julia cross-file linking to linear name-set lookups, memoize `_guards` per index, and share one command-wide `summarize` and source-fact memo scope from `cli.main`.

## What exists

The language readers and core index live under `templates/modules/default-on/_test_graph/` and its byte-identical self-hosted copy `dev/tools/_test_graph/`:

- `languages/matlab/reader.py::complete_snapshot` currently scans every test's whole body with newly built regexes for every private file and every public/member name in the project (`O(tests * names)`).
- `languages/java/reader.py::complete_snapshot` currently loops over `modules.values()` (`O(files^2)`), searches each test with three regexes for every project type name (`O(tests * types)`), and checks every `(pkg, name)` against wildcard imports.
- `languages/julia/reader.py::complete_snapshot` currently searches `modules.values()` linearly for every module of every `.jl` file.
- `core/select.py::_guards` re-computes guarding tests for each definition across every reaching block inside `build_index` and `result_keys`, while `select.py:2093` and `:2467` assign `index['added']` after `build_index` returns.
- `languages/__init__.py::reuse_source_analysis` currently opens separate memo scopes in `select_tests`, `result_keys`, `coupling.py:146`, `cli.py:161`, and `cli.py:309`, and has no `summarize` memo helper because `config` is a dictionary containing command-runtime keys.

### Planned symbols

| Symbol | Job |
|---|---|
| `dev/tools/_test_graph/languages/__init__.py::summarize` | New public function with `Promises:` block: memoize `reader.summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)` inside the active `reuse_source_analysis` scope keyed by reader, path, raw bytes, reader config key, `frozenset(needles)`, `bool(declarations)`, and `bool(isTest)`. |
| `dev/tools/_test_graph/languages/__init__.py::_freeze_config_value` | New private helper: recursively freeze dicts, lists, sets, and tuples inside reader config entries into hashable tuples/scalars. |
| `dev/tools/_test_graph/languages/__init__.py::_reader_config_key` | New private helper: freeze reader-relevant `config` fields (`hash`, `testsPrefix`, `rootFiles`, `kinds`, `packagePrefix`, `packageName`, `plugins`) via `_freeze_config_value` for `summarize` memoization. |
| `dev/tools/_test_graph/languages/matlab/reader.py::complete_snapshot` | Modify existing function: prebuild snapshot name/member tables and scan each test once into call and reference sets while preserving exact link order and every `unavailable` rule. |
| `dev/tools/_test_graph/languages/java/reader.py::complete_snapshot` | Modify existing function: prebuild snapshot package/type maps and scan each test body once for word tokens, running the three type-use regexes only for project type names that appear in the test body. |
| `dev/tools/_test_graph/languages/julia/reader.py::complete_snapshot` | Modify existing function: build a snapshot-wide `summaries_by_path` lookup before looping instead of rescanning `modules.values()`. |
| `dev/tools/_test_graph/core/select.py::_guards` | Modify existing helper: memoize per index under `index['guardMemo']` keyed by `(path, qualName, bool(promises))` storing a `frozenset` copy, and reset `index['guardMemo']` when `index['added']` is assigned. |
| `dev/tools/_test_graph/core/cli.py::main` | Modify existing entry point: open one command-wide `languages.reuse_source_analysis()` scope around command dispatch; the memo holds one answer per file and argument set for the life of the command. |

### `code_map.py --planned` leads

`python3.13 -I dev/tools/code_map.py --planned dev/plans/2026-12-11-graph-linear-linking-and-command-memo.md` exited `0` (`19,213` symbols scanned, `0` diagnostics). Top leads for the new `languages/__init__.py::summarize` and `_reader_config_key` point to `source_fact`, `coverage.report`, `select.load_config`, and `python/runner.py::plugin_module`; no existing helper already memoizes reader `summarize` calls with frozen config keys or replaces the three `complete_snapshot` implementations.

## The work

- **`templates/modules/default-on/_test_graph/languages/__init__.py`** (and **`dev/tools/_test_graph/languages/__init__.py`**): add `_READER_CONFIG_KEYS`, `_freeze_config_value`, `_reader_config_key`, and public `summarize(reader, path, raw, config, needles=(), *, declarations=False, isTest=False)` (updating module `Promises:` and carrying its own `Promises:` block), freezing `needles` with `frozenset(needles)` before memo lookup. Keep callers non-mutating (`build_index` copies and replaces mutated fields, and `_plugin_calls` / `coverage` read keys only).
- **`templates/modules/default-on/_test_graph/core/select.py`** (and **`dev/tools/_test_graph/core/select.py`**): route `_summarize` and `_plugin_calls` through `languages.summarize(...)`; initialize `index['guardMemo'] = {}` in `build_index`; memoize `_guards` under `index['guardMemo']` keyed by `(path, qualName, bool(promises))`; reset `index['guardMemo'] = {}` whenever `index['added']` is set (`select.py:2093`, `:2467`).
- **`templates/modules/default-on/_test_graph/core/coverage.py`** (and **`dev/tools/_test_graph/core/coverage.py`**): route `_read_outside_declarations` through `languages.summarize(...)`.
- **`templates/modules/default-on/_test_graph/core/cli.py`** (and **`dev/tools/_test_graph/core/cli.py`**): wrap dispatch in `with languages.reuse_source_analysis():`.
- **`templates/modules/default-on/_test_graph/languages/matlab/reader.py`** (and twin): rewrite `complete_snapshot` linearly using prebuilt lookup maps and single-pass regex word/call extraction.
- **`templates/modules/default-on/_test_graph/languages/java/reader.py`** (and twin): rewrite `complete_snapshot` linearly using prebuilt `test_paths`, `all_type_names`, `all_packages`, `static_prefixes`, and word-token prefiltering before the three existing regex checks.
- **`templates/modules/default-on/_test_graph/languages/julia/reader.py`** (and twin): prebuild `summaries_by_path` once in `complete_snapshot`.
- **`dev/.cairn/cairn-lock.yml`**: update the SHA-256 digests for all 7 self-hosted files via scoped `--finalize`.
- **`tests/test_test_graph_matlab_reader.py`**: add focused tests for `_guards` memo (`promises=False` then `True`, plus `index['added']`) and `languages.summarize` memoization (`frozenset(needles)`, `_reader_config_key`, `declarations`, `isTest`).
- **`tests/test_test_graph_port.py`** (guards `cli.py`, `select.py`, `coverage.py`, `languages/__init__.py`, `matlab/reader.py`): add a test verifying command-wide `cli.main` `reuse_source_analysis` deduplicates repeated reader `summarize` calls across a graph command.
- **Doctrine surface**: none (Plan 2 adds the `facts.json` sentence to `dev/modules/test-graph.md` and `templates/modules/default-on/test-graph.md`; `CHANGELOG.md` and `dev/PLANNING.md` update at archive).

## Scope check

Implements repairs 1 and 2 of accepted [2026-12-11-claude-graph-link-speed.md](../proposals/archive/2026-12-11-claude-graph-link-speed.md) as answered in its Response. Repair 3 (persisted `facts.json` cache) follows in Plan 2 (`**Proposal costs**: omit`).

## Shown working

- **Equivalence, timing, and peak memory (temporary benchmark script, recorded here)**:
  1. Reference models (`reference-model/matlab`, `reference-model/java`, `reference-model/julia`): old vs new `complete_snapshot` output must match on every file (`0` diffs).
  2. Hand-built `unavailable`-rule fixtures covering every branch where old `complete_snapshot` sets `unavailable` in MATLAB, Java, and Julia: old vs new `(links, dependencies, unavailable)` must match on every case (`0` diffs).
  3. Generated LHM-sized tree (scaled from reference-model files under varied names: `866` `.m` files / `243` tests, plus scaled Java and Julia trees): verify `0` output diffs and record before-vs-after `complete_snapshot` wall time and `tracemalloc` peak memory, plus before-vs-after Cairn `status`, `select HEAD`, and `certify` wall time.
- **Permanent tests**: `tests/test_test_graph_matlab_reader.py` (`_guards` memo + `index['added']` + `languages.summarize` memo keys) and `tests/test_test_graph_port.py` (`cli.main` command-wide `summarize` call counter), checked targeted while editing and via `test_graph.py run -n 2 --files tests/test_test_graph_matlab_reader.py tests/test_test_graph_coupling.py tests/test_test_graph_port.py` after committing.
- **Twin parity, lockfile integrity, and coverage**: `diff -u` empty across all 7 twin pairs; scoped `install/scaffold.py upgrade --target . --finalize` on the 7 self-hosted files; `install/verify_integrity.py --target .` exits `0`; `test_graph.py coverage <base> HEAD` exits `0`.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on prose/board updates and `test_graph.py run -n 2 --files ...` on committed code/test changes.
<!-- cairn:end verification-commands -->

## Plan review -- Neon (Reviewer, medium tier) -- 2026-12-11

Role: Reviewer. Verdict: REVISE (three small fixes before implementation). The plan matches repairs 1 and 2 of the accepted proposal ([2026-12-11-claude-graph-link-speed.md](../proposals/archive/2026-12-11-claude-graph-link-speed.md)), all seven self-hosted/template twin pairs exist and are listed in `dev/.cairn/cairn-lock.yml`, and the MATLAB, Java, Julia, and `_guards` designs match the code at `b7146157b`. I read the plan, the archived proposal, `dev/tools/_test_graph/{languages/__init__.py,languages/scan.py,languages/matlab/reader.py,languages/java/reader.py,languages/julia/reader.py,languages/python/reader.py,core/select.py,core/coverage.py,core/coupling.py,core/cli.py,core/store.py}`, `dev/.cairn/cairn-lock.yml`, `tests/test_test_graph_matlab_reader.py`, `tests/test_test_graph_store.py`, `tests/test_test_graph_coupling.py`, and `tests/test_test_graph_port.py`. I ran `claim_check.py`, `code_map.py --planned`, and `diff -rq` across the package twins; I ran no tests or benchmarks.

**Foundations**

1. **What already exists?** `languages/__init__.py` has `reuse_source_analysis` and `source_fact`, and `coverage.py:428-437` caches `declarations=True` summaries inside `report()`, but no shared helper memoizes `reader.summarize` with a frozen config key; `_freeze_config_value` is a new private helper named in `The work` (line 41) that is missing from `Planned symbols` (lines 25-33).
2. **Is the arc complete?** Almost: all three core `reader.summarize` callers (`select.py:1001`, `select.py:1932`, `coverage.py:59`), all seven twin pairs, and `cairn-lock.yml` are covered, with two gaps in `languages.summarize` (`needles` is an unhashable `set` at callers, and line 41 leaves an undecided `"Wait — ... or ..."` choice) and a missing `Guards:` entry for `core/cli.py` if the command-wide memo test stays in `tests/test_test_graph_matlab_reader.py`.
3. **Is there a simpler set of changes, including fewer tests?** Yes for the permanent test command in `Shown working` (line 62): `tests/test_test_graph_store.py` guards only `store.read_board` and `store.write_board` (untouched here), whereas `tests/test_test_graph_port.py` guards `cli.py`, `select.py`, `coverage.py`, `languages/__init__.py`, and `matlab/reader.py`.

**Findings** (evidence, then satisfier)

1. **`languages.summarize` receives `needles` as an unhashable `set`.** `select_tests` (`dev/tools/_test_graph/core/select.py:2053`) and `result_keys` (`dev/tools/_test_graph/core/select.py:2465`) pass `needles` as a `set` of tuples. `Planned symbols` (line 27) specifies keying `languages.summarize` by `reader, path, raw bytes, reader config key, needles, declarations, and isTest` without freezing `needles`; passing a `set` to `functools.cache` or a dict key raises `TypeError`. Satisfier: state in `Planned symbols` and `The work` that `languages.summarize` freezes `needles` (for example `frozenset(needles)`) before memo lookup.
2. **`_freeze_config_value` is omitted from `Planned symbols`, and `The work` leaves a `"Wait — ..."` choice open.** Line 41 names `_freeze_config_value` as a new helper absent from `Planned symbols` (so `code_map.py --planned` did not scan for it), and reads `"Wait — also keep inner memo results safe by returning a shallow copy or keeping callers non-mutating (build_index copies summaries before completing owners/links)."` A shallow copy still shares nested `kinds`, `public`, `refs`, `allImports`, and `imports` containers, whereas `build_index` (`select.py:1170-1174`, `:1186-1192`) already copies and replaces mutated fields, and `select.py:1932` and `coverage.py:59` only read keys. Satisfier: add `_freeze_config_value` to `Planned symbols`, re-run `code_map.py --planned`, and replace the `"Wait — ..."` sentence with the single choice to keep callers non-mutating.
3. **Command-wide memo test placement and `Shown working` test list.** `The work` (line 49) puts the command-wide `reuse_source_analysis` test in `tests/test_test_graph_matlab_reader.py`, whose `Guards:` (`lines 3-14`) omit `dev/tools/_test_graph/core/cli.py`, so edits to `cli.main` would not select it. Meanwhile, `Shown working` (line 62) lists `tests/test_test_graph_store.py` (which guards only `store.read_board` and `store.write_board`) and omits `tests/test_test_graph_port.py`. Satisfier: add `dev/tools/_test_graph/core/cli.py::main` to `Guards:` in `tests/test_test_graph_matlab_reader.py` (or move the `cli.main` / `result_keys` memo test to a core test file that already guards `cli.py`), and update `Shown working` to run the tests `test_graph.py select` picks (`tests/test_test_graph_matlab_reader.py`, `tests/test_test_graph_coupling.py`, and `tests/test_test_graph_port.py`).

Two implementation notes (no plan finding): wrapping dispatch in `cli.py::main` makes the inner scopes at `cli.py:161` and `:309` (and `nullcontext` at `:31`) redundant, and keeps `reuse_source_analysis()` open across all commits in `select._replay` (`select.py:3468-3482`); in `_guards`, `index.setdefault('guardMemo', {})` and returning `set(cached)` keeps hand-built test indexes and any mutating callers safe.

**Briefing for the Maintainer.** The plan follows your 2026-12-11 Decision and the accepted proposal's repairs 1 and 2. Once the author folds the three small fixes above (freezing `needles`, adding `_freeze_config_value` to `Planned symbols` and resolving the line-41 phrasing, and fixing the `cli.py` guard / test list), the plan is ready to implement; no Maintainer Decision is pending unless scope changes.

### Plan review disposition -- Antigravity -- 2026-12-11

All three findings and both implementation notes folded (`Status: ready-to-implement`):
1. `languages.summarize` freezes `needles` with `frozenset(needles)` before memo lookup.
2. `_freeze_config_value` added to `Planned symbols` (re-scanned with `code_map.py --planned`); resolved line-41 phrasing to keep callers non-mutating.
3. Placed the command-wide `cli.main` memo test in `tests/test_test_graph_port.py` (which already guards `cli.py`) and updated `Shown working` to run `tests/test_test_graph_matlab_reader.py`, `tests/test_test_graph_coupling.py`, and `tests/test_test_graph_port.py`. Also noted `cli.py:161`/`:309` inner scopes become redundant once `cli.py::main` opens the scope, and `_guards` uses `index.setdefault('guardMemo', {})` and returns `set(cached)`.
