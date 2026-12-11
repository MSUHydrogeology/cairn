# Plan 1: Linear linking and command-wide memoization (#130)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-graph-link-speed.md](../../proposals/archive/2026-12-11-claude-graph-link-speed.md)
**Status**: archived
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

`python3.13 -I dev/tools/code_map.py --planned dev/plans/archive/2026-12-11-graph-linear-linking-and-command-memo.md` exited `0` (`19,213` symbols scanned, `0` diagnostics). Top leads for the new `languages/__init__.py::summarize` and `_reader_config_key` point to `source_fact`, `coverage.report`, `select.load_config`, and `python/runner.py::plugin_module`; no existing helper already memoizes reader `summarize` calls with frozen config keys or replaces the three `complete_snapshot` implementations.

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

Implements repairs 1 and 2 of accepted [2026-12-11-claude-graph-link-speed.md](../../proposals/archive/2026-12-11-claude-graph-link-speed.md) as answered in its Response. Repair 3 (persisted `facts.json` cache) follows in Plan 2 (`**Proposal costs**: omit`).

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

Role: Reviewer. Verdict: REVISE (three small fixes before implementation). The plan matches repairs 1 and 2 of the accepted proposal ([2026-12-11-claude-graph-link-speed.md](../../proposals/archive/2026-12-11-claude-graph-link-speed.md)), all seven self-hosted/template twin pairs exist and are listed in `dev/.cairn/cairn-lock.yml`, and the MATLAB, Java, Julia, and `_guards` designs match the code at `b7146157b`. I read the plan, the archived proposal, `dev/tools/_test_graph/{languages/__init__.py,languages/scan.py,languages/matlab/reader.py,languages/java/reader.py,languages/julia/reader.py,languages/python/reader.py,core/select.py,core/coverage.py,core/coupling.py,core/cli.py,core/store.py}`, `dev/.cairn/cairn-lock.yml`, `tests/test_test_graph_matlab_reader.py`, `tests/test_test_graph_store.py`, `tests/test_test_graph_coupling.py`, and `tests/test_test_graph_port.py`. I ran `claim_check.py`, `code_map.py --planned`, and `diff -rq` across the package twins; I ran no tests or benchmarks.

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

## Implementation evidence -- Antigravity -- 2026-12-11

- **Implementation commit**: `4060a7f4e` (17 claimed files: 7 twin pairs under `templates/modules/default-on/_test_graph/` and `dev/tools/_test_graph/`, `dev/.cairn/cairn-lock.yml`, `tests/test_test_graph_matlab_reader.py`, `tests/test_test_graph_port.py`).
- **Equivalence, timing, and peak memory** (temporary benchmark `bench_step2_plan1.py`, `step2_plan1_before.json` vs `step2_plan1_after.json` under Python 3.13):
  - Snapshot equivalence: `0` diffs across all 10 benchmarked trees (`ref_matlab`, `ref_java`, `ref_julia`, `fix_matlab`, `fix_julia`, `fix_java_with_unreadable`, `fix_java_clean`, `lhm_matlab`, `scaled_java`, `scaled_julia`).
  - `lhm_matlab` (`866` `.m` files, `243` tests): `116.7992s` -> `4.6266s` (`25.2x` speedup); `tracemalloc` peak `43.728 MiB` (`45,852,246` B) -> `43.877 MiB` (`46,008,515` B).
  - `scaled_java` (`210` files, `60` tests): `26.7388s` -> `2.4175s` (`11.1x` speedup); `tracemalloc` peak `1.851 MiB` (`1,941,316` B) -> `1.782 MiB` (`1,868,502` B).
  - `scaled_julia` (`210` files, `60` tests): `13.553s` -> `13.0674s`; `tracemalloc` peak `0.469 MiB` (`491,437` B) -> `0.477 MiB` (`500,165` B) (remaining Julia runtime is tree-sitter parsing, targeted by Plan 2 `facts.json`).
  - Reference models and fixtures: `ref_matlab` `0.0304s` -> `0.032s` (`0.364` -> `0.362 MiB`); `ref_java` `0.105s` -> `0.0813s` (`0.197` -> `0.196 MiB`); `ref_julia` `0.1312s` -> `0.1264s` (`0.288` -> `0.288 MiB`); fixtures `0.0026s`–`0.007s` after (`<= 0.079 MiB`).
  - Cairn CLI on this checkout: `status` `18.366s` -> `14.441s` (`rc 0`); `certify` `21.8126s` -> `15.2793s` (`rc 1`); `select HEAD` `1.9158s` (clean baseline) -> `12.4008s` (`rc 0` on 7 modified `_test_graph` files before Plan 2 `facts.json`).
- **Twin parity & lockfile**: `diff -u` empty across all 7 template/tool twin pairs; `install/scaffold.py upgrade --target . --finalize --force` scoped to the 7 `dev/tools/_test_graph/` paths; `install/verify_integrity.py --target .` exited `0` (`157` recorded file(s) match).
- **Targeted pytest during editing**: `/Users/kendal30/conda_envs/cairn/bin/python3.13 -B -m pytest -q -rfsE tests/test_test_graph_matlab_reader.py tests/test_test_graph_port.py -k "test_guards_memo_isolates_sets_and_resets_when_added_changes or test_languages_summarize_memo_keys_and_command_lifetime or test_command_wide_summarize_memo"` -> `3 passed, 197 deselected in 5.32s`.
- **Post-commit graph verification**: `/Users/kendal30/conda_envs/cairn/bin/python3.13 -B dev/tools/test_graph.py run -n 2 --files tests/test_test_graph_matlab_reader.py tests/test_test_graph_coupling.py tests/test_test_graph_port.py` -> `217 passed in 712.45s (0:11:52)`, `ran 3 test file(s): 3 passed, 0 skipped, 0 failed`; `/Users/kendal30/conda_envs/cairn/bin/python3.13 -B dev/tools/test_graph.py coverage 0ab21de2 HEAD` exited `0` (`0` unguarded code changes).

## Code review -- Neon (Reviewer, medium tier) -- 2026-12-11

**Verdict**: ACCEPT. Commit `4060a7f4e` implements Plan 1 cleanly with twin parity, lockfile integrity, and no blocking defect found.

I read `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/{testing,protected-surfaces}.md`, `dev/plans/_template.md`, the archived proposal ([2026-12-11-claude-graph-link-speed.md](../../proposals/archive/2026-12-11-claude-graph-link-speed.md)), this plan at `f0f3a710a`, and the committed implementation diff (`4060a7f4e`; all other commits in `0ab21de2..HEAD` are unrelated branch items) across `dev/tools/test_graph.py`, `dev/tools/_test_graph/{languages/__init__.py,languages/scan.py,languages/python/reader.py,languages/matlab/reader.py,languages/java/reader.py,languages/julia/reader.py,core/select.py,core/coverage.py,core/coupling.py,core/cli.py}`, their `templates/modules/default-on/_test_graph/` twins, `dev/.cairn/cairn-lock.yml`, `tests/test_test_graph_matlab_reader.py`, and `tests/test_test_graph_port.py`.

I checked (Python `3.13`, macOS): `diff -rq -x __pycache__ dev/tools/_test_graph templates/modules/default-on/_test_graph` is empty; `install/verify_integrity.py --target .` passes (`157` recorded file(s) match `dev/.cairn/cairn-lock.yml`); `dev/tools/claim_check.py`, `tests/check_cairn.py`, and `dev/tools/link_check.py` exit `0`; targeted `pytest` on the three new tests passes (`3 passed, 197 deselected in 4.98s`); `dev/tools/test_graph.py status` shows `tests/test_test_graph_matlab_reader.py`, `tests/test_test_graph_coupling.py`, and `tests/test_test_graph_port.py` green (`13` other `tests/` files, `2` `tests/contract/` files, and `1` `tests/unit/` file are stale pending batch refresh); `dev/tools/test_graph.py coverage 0ab21de2 HEAD` exits `0` with no unguarded code change; `dev/tools/code_map.py --planned` (`19,237` symbols, `0` diagnostics) and `dev/tools/code_map.py --recommend` (`996,820` comparisons) find no duplicate helper; and an old-vs-new `complete_snapshot` probe (`4060a7f4e^` vs `4060a7f4e`) shows `0` diffs across `reference-model/matlab` (`8` test files), `reference-model/java` (`5` test files), `reference-model/julia` (`6` test files), and synthetic adversarial MATLAB (`6` test files) and Java (`5` test files) trees. I did not re-run the full `217`-test graph batch, the `16` stale test files outside this batch, the `LHM`-sized (`866`-file) benchmark (`bench_step2_plan1.py`), or anything on Windows or with native MATLAB/Java/Julia compilers.

- **Promises and privacy.** `dev/tools/_test_graph/languages/__init__.py::summarize` carries a `Promises:` block and updates the module `Promises:` list; modified public functions `complete_snapshot` (`matlab/reader.py`, `java/reader.py`, `julia/reader.py`) and `cli.py::main` carry `Promises:` blocks matching their behavior. No newly added cross-module symbol is named private (`languages.summarize` is public; `_freeze_config_value` and `_reader_config_key` are called only within `languages/__init__.py`). Pre-existing private helper `core/select.py::_guards` (modified here) remains called from sibling `core/coverage.py` (lines `244`, `256`, `362`), alongside other pre-existing `select._*` helpers (`_summarize`, `_is_code_path`, `_dotted_name`, `_module_guards`).
- **Planned and unplanned symbols.**
  planned symbols checked: `dev/tools/_test_graph/languages/__init__.py::summarize`, `dev/tools/_test_graph/languages/__init__.py::_freeze_config_value`, `dev/tools/_test_graph/languages/__init__.py::_reader_config_key`, `dev/tools/_test_graph/languages/matlab/reader.py::complete_snapshot`, `dev/tools/_test_graph/languages/java/reader.py::complete_snapshot`, `dev/tools/_test_graph/languages/julia/reader.py::complete_snapshot`, `dev/tools/_test_graph/core/select.py::_guards`, `dev/tools/_test_graph/core/cli.py::main`.
  Unplanned symbols (constants named in `The work`, modified existing functions, test cases, and twins): `_READER_CONFIG_KEYS` (`languages/__init__.py`); `_WORD_CHARS`, `_NO_DOT_CALL`, `_ANY_PREFIX_CALL` (`matlab/reader.py`); modified callers `_summarize`, `build_index`, `_plugin_calls`, `select_tests`, `result_keys` (`core/select.py`), `_read_outside_declarations` (`core/coverage.py`), `_selector_command`, `_store_command` (`core/cli.py`); tests `test_guards_memo_isolates_sets_and_resets_when_added_changes`, `test_languages_summarize_memo_keys_and_command_lifetime` (`tests/test_test_graph_matlab_reader.py`), `test_command_wide_summarize_memo` (`tests/test_test_graph_port.py`); and the byte-identical twins under `templates/modules/default-on/_test_graph/`. `code_map.py --recommend` shows no existing duplicate to reuse.
- **Correctness and edge cases.** `languages.summarize` freezes all `config` keys that any reader's `summarize` accesses (`_READER_CONFIG_KEYS`, verified across all 11 readers and `scan.py`), freezes `needles` via `frozenset(needles)`, keeps `None` hits distinct via `if key in bucket`, and leaves every caller non-mutating (`build_index` copies before adding completed links/owners; `_plugin_calls` and `coverage` only read keys). `_guards` uses `index.setdefault('guardMemo', {})`, returns fresh `set(...)` copies, and resets `index['guardMemo'] = {}` in both `select_tests` and `result_keys` whenever `index['added']` is assigned. Two non-blocking observations: (1) in `matlab/reader.py::complete_snapshot`, when `private_other` is non-empty, `links` emits `private_by_name` matches before `private_other` matches instead of interleaving them in `parsed` insertion order (valid MATLAB identifiers are ASCII `[A-Za-z0-9_]+` and `select.py` consumes `links` by unique bound name and target set); (2) `test_guards_memo_isolates_sets_and_resets_when_added_changes` exercises `index['added']` with a new test file rather than a newly added code module guarded by an existing test's bare `Guards:` entry, though both `index['added']` assignments unconditionally reset `index['guardMemo']`.

**Briefing for the Maintainer.** Commit `4060a7f4e` delivers Plan 1's linear linking and command-wide memoization with verified twin parity, lockfile integrity, and green graph results on the three directly guarding test suites (`tests/test_test_graph_matlab_reader.py`, `tests/test_test_graph_coupling.py`, `tests/test_test_graph_port.py`). No finding or Maintainer decision is open; the remaining `16` stale test files can refresh in a batch under `dev/rules/testing.md`, and Plan 2 (`facts.json`) can proceed next as scheduled.

## Implementation closeout -- Antigravity -- 2026-12-11

- Implementation commit `4060a7f4e` received `ACCEPT` from independent Code Reviewer (`Neon`, `flash`, medium tier) at `7e9118eff` with 0 blocking findings.
- Disposition of the two non-blocking observations:
  1. `matlab/reader.py::complete_snapshot` interleaving when `private_other` is non-empty — accepted without change (`select.py` consumes `links` by unique bound name and target set, and valid MATLAB identifiers match `[A-Za-z0-9_]+`).
  2. `tests/test_test_graph_matlab_reader.py::test_guards_memo_isolates_sets_and_resets_when_added_changes` coverage of `index['added']` — accepted without change (both `select_tests` and `result_keys` unconditionally reset `index['guardMemo'] = {}` whenever `index['added']` is assigned).
- Status set to `ready-to-archive`; Plan 2 (`facts.json` persisted cache) opens next for [#130](https://github.com/MSUHydrogeology/cairn/issues/130).

## Plan costs

Overall coverage is unknown. Refresh reported partial coverage (catching_up). Recent attribution recovery was partial. 17200 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gemini-4-hydrogen-high | low | 1 | unknown | none | unknown |
| code-review | gemini-4-hydrogen-high | low | 6 | unknown | none | unknown |
| code-review | gemini-4-neon-high | medium | 23 | unknown | none | unknown |
| code-review | gemini-4-hydrogen-tiered-high | low | 59 | unknown | none | unknown |
| implement | gemini-4-hydrogen-high | low | 39 | unknown | 738.4 s | unknown |
| implement | gemini-4-neon-high | medium | 2 | unknown | 738.4 s | unknown |
| revise-plan | gemini-4-hydrogen-high | low | 3 | unknown | none | unknown |
| plan-review | gemini-4-hydrogen-high | low | 4 | unknown | none | unknown |
| plan-review | gemini-4-hydrogen-tiered-high | low | 28 | unknown | none | unknown |
| plan | gemini-4-hydrogen-high | low | 12 | unknown | none | unknown |
| dev&#47;proposals&#47;2026-12-11-claude-graph-link-speed.md&#58; proposal review | claude-opus-5-5 | high | 18 | 1370223.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-11-claude-graph-link-speed.md&#58; proposal | claude-opus-5-5 | high | 73 | 3902770.8 | none | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
