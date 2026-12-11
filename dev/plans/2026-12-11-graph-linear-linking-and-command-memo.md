# Plan 1: Linear linking and command-wide memoization (#130)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-graph-link-speed.md](../proposals/archive/2026-12-11-claude-graph-link-speed.md)
**Status**: awaiting-plan-review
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
| `dev/tools/_test_graph/languages/__init__.py::summarize` | New public function with `Promises:` block: memoize `reader.summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)` inside the active `reuse_source_analysis` scope keyed by reader, path, raw bytes, reader config key, needles, declarations, and `isTest`. |
| `dev/tools/_test_graph/languages/__init__.py::_reader_config_key` | New private helper: freeze reader-relevant `config` fields (`hash`, `testsPrefix`, `rootFiles`, `kinds`, `packagePrefix`, `packageName`, `plugins`) into a hashable key for `summarize` memoization. |
| `dev/tools/_test_graph/languages/matlab/reader.py::complete_snapshot` | Modify existing function: prebuild snapshot name/member tables and scan each test once into call and reference sets while preserving exact link order and every `unavailable` rule. |
| `dev/tools/_test_graph/languages/java/reader.py::complete_snapshot` | Modify existing function: prebuild snapshot package/type maps and scan each test body once for word tokens, running the three type-use regexes only for project type names that appear in the test body. |
| `dev/tools/_test_graph/languages/julia/reader.py::complete_snapshot` | Modify existing function: build a snapshot-wide `summaries_by_path` lookup before looping instead of rescanning `modules.values()`. |
| `dev/tools/_test_graph/core/select.py::_guards` | Modify existing helper: memoize per index under `index['guardMemo']` keyed by `(path, qualName, bool(promises))` storing a `frozenset` copy, and reset `index['guardMemo']` when `index['added']` is assigned. |
| `dev/tools/_test_graph/core/cli.py::main` | Modify existing entry point: open one command-wide `languages.reuse_source_analysis()` scope around command dispatch; the memo holds one answer per file and argument set for the life of the command. |

### `code_map.py --planned` leads

`python3.13 -I dev/tools/code_map.py --planned dev/plans/2026-12-11-graph-linear-linking-and-command-memo.md` exited `0` (`19,213` symbols scanned, `0` diagnostics). Top leads for the new `languages/__init__.py::summarize` and `_reader_config_key` point to `source_fact`, `coverage.report`, `select.load_config`, and `python/runner.py::plugin_module`; no existing helper already memoizes reader `summarize` calls with frozen config keys or replaces the three `complete_snapshot` implementations.

## The work

- **`templates/modules/default-on/_test_graph/languages/__init__.py`** (and **`dev/tools/_test_graph/languages/__init__.py`**): add `_READER_CONFIG_KEYS`, `_freeze_config_value`, `_reader_config_key`, and public `summarize(reader, path, raw, config, needles=(), *, declarations=False, isTest=False)` (updating module `Promises:` and carrying its own `Promises:` block). Wait — also keep inner memo results safe by returning a shallow copy or keeping callers non-mutating (`build_index` copies summaries before completing owners/links).
- **`templates/modules/default-on/_test_graph/core/select.py`** (and **`dev/tools/_test_graph/core/select.py`**): route `_summarize` and `_plugin_calls` through `languages.summarize(...)`; initialize `index['guardMemo'] = {}` in `build_index`; memoize `_guards` under `index['guardMemo']` keyed by `(path, qualName, bool(promises))`; reset `index['guardMemo'] = {}` whenever `index['added']` is set (`select.py:2093`, `:2467`).
- **`templates/modules/default-on/_test_graph/core/coverage.py`** (and **`dev/tools/_test_graph/core/coverage.py`**): route `_read_outside_declarations` through `languages.summarize(...)`.
- **`templates/modules/default-on/_test_graph/core/cli.py`** (and **`dev/tools/_test_graph/core/cli.py`**): wrap dispatch in `with languages.reuse_source_analysis():`.
- **`templates/modules/default-on/_test_graph/languages/matlab/reader.py`** (and twin): rewrite `complete_snapshot` linearly using prebuilt lookup maps and single-pass regex word/call extraction.
- **`templates/modules/default-on/_test_graph/languages/java/reader.py`** (and twin): rewrite `complete_snapshot` linearly using prebuilt `test_paths`, `all_type_names`, `all_packages`, `static_prefixes`, and word-token prefiltering before the three existing regex checks.
- **`templates/modules/default-on/_test_graph/languages/julia/reader.py`** (and twin): prebuild `summaries_by_path` once in `complete_snapshot`.
- **`dev/.cairn/cairn-lock.yml`**: update the SHA-256 digests for all 7 self-hosted files via scoped `--finalize`.
- **`tests/test_test_graph_matlab_reader.py`**: add focused tests for `_guards` memo (`promises=False` then `True`, plus `index['added']`) and command-wide `reuse_source_analysis` + `languages.summarize` deduplication across repeated `build_index`/`result_keys` calls.
- **Doctrine surface**: none (Plan 2 adds the `facts.json` sentence to `dev/modules/test-graph.md` and `templates/modules/default-on/test-graph.md`; `CHANGELOG.md` and `dev/PLANNING.md` update at archive).

## Scope check

Implements repairs 1 and 2 of accepted [2026-12-11-claude-graph-link-speed.md](../proposals/archive/2026-12-11-claude-graph-link-speed.md) as answered in its Response. Repair 3 (persisted `facts.json` cache) follows in Plan 2 (`**Proposal costs**: omit`).

## Shown working

- **Equivalence, timing, and peak memory (temporary benchmark script, recorded here)**:
  1. Reference models (`reference-model/matlab`, `reference-model/java`, `reference-model/julia`): old vs new `complete_snapshot` output must match on every file (`0` diffs).
  2. Hand-built `unavailable`-rule fixtures covering every branch where old `complete_snapshot` sets `unavailable` in MATLAB, Java, and Julia: old vs new `(links, dependencies, unavailable)` must match on every case (`0` diffs).
  3. Generated LHM-sized tree (scaled from reference-model files under varied names: `866` `.m` files / `243` tests, plus scaled Java and Julia trees): verify `0` output diffs and record before-vs-after `complete_snapshot` wall time and `tracemalloc` peak memory, plus before-vs-after Cairn `status`, `select HEAD`, and `certify` wall time.
- **Permanent tests**: `tests/test_test_graph_matlab_reader.py` (`_guards` memo + `index['added']` + command-wide `languages.summarize` call counter), checked targeted while editing and via `test_graph.py run -n 2 --files tests/test_test_graph_matlab_reader.py tests/test_test_graph_coupling.py tests/test_test_graph_store.py` after committing.
- **Twin parity, lockfile integrity, and coverage**: `diff -u` empty across all 7 twin pairs; scoped `install/scaffold.py upgrade --target . --finalize` on the 7 self-hosted files; `install/verify_integrity.py --target .` exits `0`; `test_graph.py coverage <base> HEAD` exits `0`.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on prose/board updates and `test_graph.py run -n 2 --files ...` on committed code/test changes.
<!-- cairn:end verification-commands -->
