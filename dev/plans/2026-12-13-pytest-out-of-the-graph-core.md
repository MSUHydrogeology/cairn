# Plan: pytest leaves the graph core

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: ready-to-archive
**Waiting on Maintainer**: graph run after all plans
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Reviews**: code usual cbe0f1880 (Claude (Reviewer), 2026-12-13)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

Every pytest-specific job leaves the test graph's core for the Python plugin through framework-free hooks, Python is enabled like any other language, and the run-file limits become graph settings.

Plan 2 of five. Plan 3 takes Python's selection facts (`conftest.py`, `pytest_plugins`, fixtures), `init`'s settings defaults and the replay tool. Paths are under `dev/tools/_test_graph/` unless written out.

## What exists

Line numbers are at `d9d1d6565`, after plan 1's code.

- **The boundary searches.** Search 1 (`pytest|xdist|conftest|junit`) finds 239 core lines; by my count 54 are in plan 3's functions. Search 2 finds 4 plugin imports: store lines 93, 94 and 2283, release line 246.
- **Python is the default language.** `store._uses_pytest` (line 2400) treats a table with no `plugins` as Python, and `core/plugins.test_plugin` tests Python's name rule before any scope (line 33). Eight Python-only keys sit at the table's top level: `pytest_config`, `python_interpreter`, `watched_distributions`, `skip_plugin`, `guard_marker`, `host_marker`, `canary` and `canary_folders` (`core/select.py` lines 3059 to 3065). The backend is named `pytest`; the other nine are named by language.
- **The graph file.** `pytestIni` is a top-level key (display only, store line 864) and a fingerprint part. The fingerprint stores the project-Python observation whole under `@runner:pytest` and marks Python-free runs with `@runner:no-pytest`.
- **pytest in the store.** Startup and xdist checks (`_startup_refusal`, `_refuse_missing_xdist`, `_prepare_run` lines 2560 to 2615); project-Python and watched-distribution helpers (lines 2280 to 2380), also read by `core/status.py` line 141 and `release.open_candidate`; Python mark parsing (`_is_guarded`, `_excluded_on_platform`, `_platform_companions`, lines 1007 to 1175); and Python canaries (`_python_canaries`, `_is_pytest_canary`).
- **pytest in the release check.** `accepts_skip`, `read_native_marks` and `_declared_skip` parse Python. Only `python/runner.py` line 332 calls `execution_environment`. `Candidate.origin` adds the pytest version (line 176), and `roster.find_test_files` globs `test_*.py`.
- **Run-file limits.** Store line 3188 and release line 299 read them from `tests/conftest.py` through `python_reader.test_file_limit`.

**Planned symbols.**

| Symbol | Job |
|---|---|
| Backend `python` | Renamed from `pytest` in the registry, tables, fingerprint key and tests. No alias. |
| Python runner `identity` | Extended, not new (the Correction). It now covers the settings-file hash (was `pytestIni`), the tools' installed pytest version (was in `Candidate.origin`), and the project Python with its watched distributions. The settings and watched-distribution parts enter as SHA-256 hashes; only the project-Python stamp is kept whole. It keeps the hashes of the runner files, read where the graph code runs. |
| Runner flag `keeps_identity`; hook `recheck_identity(root, record, *, config)` | New, optional. The core stores such an identity's stamp whole, and the 4,096-byte cap stays on the whole `programs` field across all runners (store lines 315 and 2118). Promises: recheck a saved identity without starting a program; return it, or None. Used by preview, `status` and release. Julia's manifest or R's packages could use it later. |
| Hook `launch_refusal(root, *, config, workers)` | New, optional. Promises: return `''` or one reason. An ordinary run asks before it converts or reads the store; a preview, which writes nothing, asks after reading the saved identities. |
| Runner set `root_file_keys` | New, optional. The entry keys that name a settings file in the root (Python: `pytest_config`); the core checks such a file exists and keeps it apart from `root_files` and setup files. |
| `store.convert_saved_graph(root, *, config, err)` | New (the Plan change). Promises: convert an older saved graph through the run's own conversion, backup kept and no test started; raise `ValueError` when refused. |
| Reader hook `file_marks(path, raw, *, config)` | New, optional. Promises: from source alone, say whether this host leaves the file out, whether it carries the guard mark, and each case's host (`nt` or `posix`). Plan 4 fills it for other languages. |
| Reader hook `declared_skip(raw, node, reason, phase, observed, *, config)` | New, optional. Promises: return the conditions under which the source declares this skip, or None. Without it a language has no approved skips, as today. |
| Runner flag `applies_marks` | New. The runner honors `mark`, so its canaries may split by program marker. |
| `languages/python/marks.py` | New. The moved Python mark readers and pytest-settings parsing. |
| `select.convert_table(start)`; `init --convert` | New. Promises: rewrite an old-shape table in place, or write nothing and print the section to add. |

## The work

1. **Python is enabled like any other language.**
   - Rename the backend. `core/plugins.test_plugin` checks only enabled entries.
   - `_validate_plugins`: each entry needs `tests` and `canaries`, `canary_folders` or both, so any language may name canary folders. Only a language with a declaration extension needs `setup`. Scopes may overlap only when suffixes differ, so no file matches two rules. Python's `TestFiles` gains `suffix='.py'`, keeping its name test and an empty `declaration_extension`.
   - Python's validator takes the eight top-level keys under `[tool.test_graph.plugins.python]`, with `canary` becoming `canaries`. An unknown top-level key that a registered runner accepts gets a refusal naming its entry and `init --convert`, and so does a table that enables no language.
   - `init --convert` converts once (Cairn's upgrade never edits `pyproject.toml`): it removes each moved key's lines and appends the entry, writing only if the re-parsed table matches the intended one. After a written table it converts an older saved graph through `convert_saved_graph`, the same conversion a run makes (the Plan change). Without Python test files it removes the keys, lists them and adds no entry. A fresh `init` writes a Python entry when it finds Python tests.
   - Convert Cairn's `pyproject.toml`, the ten reference-model tables and the test fixtures that write tables.
   - Python's source reader stays ungated, like Markdown's, so no selection changes.
2. **Graph format 14.** `FORMAT` becomes 14, and `_CONVERTED_FROM` gains 13. A preview converts nothing; it reports that the next run converts the graph, as a preview with a project Python already did. The conversion expands format 13's key table, drops `pytestIni` everywhere, renames `@runner:pytest` to `@runner:python`, drops `@runner:no-pytest` and keeps every file record. No saved environment matches Python's wider identity, so the first run shows the usual environment-change notice; `--new-environment` then runs the canaries. `read_board` and `write_board` lose `pytestHash`. The fingerprint's `python` and `config` parts always mean the tools' Python and the settings hash, so `_environment_scope` stops rewriting them.
3. **One canary and admission path.** For each enabled runner whose scoped environment is not admitted, `_canary_plan` gives the `canary_parts` result: marker parts for an `applies_marks` runner, otherwise that runner's canary files and folders. `_is_admitted` loses its `pytest` parameter. Delete `_python_canaries`, `_is_pytest_canary`, `_uses_pytest` and both special fingerprint keys.
4. **Pre-launch check and package check.** `_prepare_run` calls each selected runner's `launch_refusal`, before the store step on an ordinary run. Startup settings and xdist move to `python/runner.py`, project-Python helpers to `python/environment.py`, and mark readers to `python/marks.py`. `status.py` and `open_candidate` call `recheck_identity`. The store's three plugin imports go.
5. **Marks and skips.** `_with_skip_mark_leftout`, `find_misses` and the release check reach `file_marks` and `declared_skip` through `reader_for`. `release.py` drops its Python reader import. The reader's `summarize` still opens no file.
6. **Release names.** `execution_environment` moves to `python/runner.py`. `Candidate.origin` drops its own pytest-version entry: the same tools' version now reaches `origin` through Python's identity in the release fingerprint, which `origin` hashes as `environment`. Its `Promises:` line is reworded to say so. `roster.find_test_files` keeps its two routes but chooses them by each enabled language's name rule.
7. **Run-file limits.** Add `routine_run_file_threshold` and `broad_run_file_threshold` as clerical keys: positive integers, 10 when unset. The two core reads use them, and `test_file_limit` leaves the Python reader. Cairn sets the broad limit to 40. `tests/conftest.py` lines 86, 87 and 343 read both with `tomllib`. Update the five test lines the Response lists.
8. **Wording and interface.** Reword the rest of this plan's core text that names pytest. The `languages/__init__.py` docstring lists each new hook and flag, who implements it and which languages could.
9. **Shipped copies.** Mirror everything under `templates/modules/default-on/_test_graph/`, add an `InstallSpec` for `marks.py`, update `tests/quality_gate_unused_def_whitelist.py`, and refresh the lock rows.

Doctrine surface: rule text. The limit's name changes in `dev/rules/testing.md` line 9 and its twin, `tests/README.md` line 23, the module page line 77 and its twin, and `docs/testing.md` line 88; the commit body carries `prose_diff.py` output. Plan 5 handles the other docs. This plan's archive adds a `CHANGELOG.md` line for the table change.

## Scope check

Plan 2's scope as the proposal lists it. The backend rename and key move deliver a core that "names no language or test framework". Carrying the settings hash in `identity` is the Correction's lighter mechanism. Nothing is cut.

## Shown working

- **Selection unchanged.** `tests/unit/test_test_graph_select.py::test_each_selection_route_selects_exactly_its_tests`, `tests/unit/test_test_graph_select.py::test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` and `tests/test_test_graph_matlab_reader.py::test_a_calls_edit_changes_its_promise_key` pass with their expected selections unedited.
- **Scopes.** `test_init_and_the_table_refuse_unsafe_or_incomplete_setups` (`tests/unit/test_test_graph_select.py`) gains one case: two plugin scopes that overlap on the same suffix are refused.
- **Release origin.** A store test changes the tools' reported pytest version and finds that `origin` changes.
- **Results survive.** `test_init_convert_converts_a_format_13_graph_keeping_file_records_and_python_results` (`tests/test_test_graph_store.py`) converts a compact format-13 graph through `init --convert` and keeps its file records, Python result keys and named skips. A copy of Cairn's own store converts with all 223 file records unchanged (`6c39202e5`); the real store then converted on the first run, original kept as `graph-darwin.format-13.json`.
- **Tables convert.** `init --convert` converts copies of Cairn's and the Python reference model's tables; a multi-line key with a comment leaves the file unchanged. An unconverted table gets the one-line fix.
- **Checks no weaker.** Every refusal case in `tests/test_test_graph_store.py`, `tests/release/test_test_graph_port.py` and `tests/test_test_graph_project_trust.py` stays; only its call path changes. The code review answers what could now pass that failed before.
- **Release-only port file.** `tests/release/test_test_graph_port.py` builds its fixtures from committed files, so it checks the work only after the commit. The Implementer runs the fast tests before the commit and only the port tests that touch changed paths after it, never the whole file (the Maintainer, 2026-12-13).
- **Every plugin still runs.** This joins plan 1's deferred graph run ("wait until the plans are done"), adding `tests/test_interpreted_rows.py` and `tests/release/test_portable_security_sweeps.py`. The count goes to the Maintainer first.
- **The boundary.** Search 1 falls from 239 to 62 core lines at `6c39202e5`: 55 in plan 3's functions (conftest, `pytest_plugins` and fixture reading and `init`'s settings reading in `select.py`, `replay --junit` in `cli.py` and `select.py`, and `init --convert`'s list of the old keys) and 7 that translate format-13 files and must name the old keys. Search 2 falls from 4 to 0, and search 3 stays 0. `select.entry_setting(table, 'python', 'guard_marker', '')` still names Python but matches no search; plan 3 takes it.
- **Prose and copies.** Run `claim_check`, `tests/check_cairn.py`, `prose_diff.py` on the rule file and byte equality of each shipped copy.

## Plan review -- Claude (Reviewer) -- 2026-12-13

**Finding 1 (size of the Python identity).** Step 3's `identity` covers the settings hash, the pytest version, the project Python and its watched distributions, "stored whole (4,096-byte cap, as today's stamp)". The cap is on the whole `programs` field, shared by every runner (`core/store.py` lines 315 and 2118), not per identity. Today the watched distributions enter as a hash in `config` and only the stamp enters `programs`. Satisfier: add words saying that the settings hash and watched-distribution identity enter as hashes, and only the stamp is stored whole. The plan should also say the cap is checked across all runners.

**Finding 2 (a promise leaves `Candidate.origin`).** Step 6 drops the pytest version from `origin`, whose `Promises:` block (`core/release.py` lines 165 to 173) says the tools' installed pytest version is compared. The plan says Python's identity now carries it, but not that this is the tools' version rather than the project Python's, nor that it reaches `origin` through `fingerprint`. Satisfier: name the version recorded, and keep one check that a changed pytest version still changes `origin` (or approve the loss in words).

**Finding 3 (evidence named loosely).** "The three protected selection tests" and the `_validate_plugins` overlap rule have no named tests. Satisfier: list the three tests by path and node, and add one refusal case for two scopes that overlap on the same suffix.

**Finding 4 (size).** Format 14, the table converter, the canary rewrite, five hooks and the limit settings are a lot for one read. Satisfier: either accept as is, or move step 7 (limits, independent of the rest) to plan 3. I leave this to the Maintainer.

**Checked and holding:** the boundary searches (239 core lines; the four imports at `store.py` 93, 94 and 2283 and `release.py` 246); `_uses_pytest` at line 2400 (the plan says 2401); the default-Python rule at `core/plugins.py` line 33; the eight Python keys at `core/select.py` 3059 to 3065; the limit reads at `store.py` 3188 and `release.py` 299. I did not check the "about 54" lines in plan 3's functions. I ran no tests and no code.

**Foundations:**

1. **What already exists?** Reuse of Julia's and R's identity channel matches the accepted Correction. `languages/python/runner.py` line 650 already delegates `identity` to `interpreted`.
2. **Is the arc complete?** Yes against the accepted proposal and Amendment, apart from Findings 1 and 2.
3. **Simpler set of changes?** No hook looks removable; the new hooks are optional and each has a current caller.

## Response -- Claude (Implementer) -- 2026-12-13

Findings 1 to 3 taken; finding 4 not taken. I checked each against `22f21cb7d`.

1. **Identity size.** Correct: the 4,096-byte check covers the whole `programs` field (store lines 315 and 2118). The `identity` and `keeps_identity` rows now say the settings and watched-distribution parts enter as hashes, only the project-Python stamp is kept whole, and the cap stays on `programs` across all runners.
2. **Origin.** The version kept is the tools' installed pytest, the one `origin` records today (`metadata.version('pytest')`, release line 176). `_release_config` scopes the release to the runners its files use, and `environment_fingerprint` binds each one's identity. So when the release holds Python files, the version reaches `origin` through `environment`. Item 6 says this and rewords the `Promises:` line. Shown working adds a store test that a changed version changes `origin`; no test checks it today.
3. **Evidence.** Shown working names the three protected tests by path and node, and adds an overlapping-scope case to the existing parameterized refusal test.
4. **Size.** The plan stays one plan. Moving item 7 would shift its words to plan 3 without shrinking the total, and the proposal places the limits here. The Maintainer may still direct a split.

Line 2401 now reads 2400.

## Review outcomes

1. Taken, code review finding 1: `store.canary_parts` runs the general canary when the runner's own identity changed, beside any marked part; `test_a_changed_runner_identity_runs_the_general_canary_even_beside_a_marked_part` (`6c39202e5`).
2. Taken, code review finding 2: the four runner-file hashes are back in Python's identity and the `tests/test_interpreted_rows.py` assertion lists them. Building on `interpreted.identity(ROW, root, ...)` (`6c39202e5`) failed six store and select fixture tests, whose projects hold no tool files, so `_identity` reads the same four files through `launch.source_hashes` in the tool folder that holds the running code (`8cfe78db9`).
3. Taken, code review finding 3: an ordinary run asks `launch_refusal` before it converts or reads the store; the `languages/__init__.py` promise and the `launch_refusal` row say when a preview and a resumed run ask. Item 2 says a preview converts nothing (`6c39202e5`).
4. Taken, code review boundary note: the 27 core lines this plan owned are gone (`root_file_keys` replaces `select.py`'s own `pytest_config` checks); `entry_setting(..., 'python', 'guard_marker')` goes to plan 3 (Shown working, The boundary).

## Plan change -- Maintainer -- 2026-12-13

Asked whether `init --convert` should also convert the saved graph file, with a backup and no tests run, the Maintainer wrote (relayed to the Implementer by the coordinating session): "I mean, init --convert should just use the existing upgrade path, it shouldn't be anything other than that"

Read as: after a written table, `init --convert` converts an older saved graph through the conversion a run already makes (`_translate_stored_graph`, backup kept, no test started), with no new conversion code. Item 1 and `convert_saved_graph` carry it.

## Implementation closeout -- Claude (Implementer) -- 2026-12-13

The review findings, the format-13 conversion of Cairn's own store and the Plan change landed in `6c39202e5`, `4f3399ae2` and `8cfe78db9`. Mac, Python 3.13.13: the first run converted `.git/test-graph/graph-darwin.json` to format 14 (original kept as `graph-darwin.format-13.json`) and stopped at the expected environment-change notice. `test_graph.py run --new-environment -n 4 --files` over 9 files at `8cfe78db9` (the four graph test files `tests/test_test_graph_store.py`, `tests/test_interpreted_rows.py`, `tests/unit/test_test_graph_select.py`, `tests/test_test_graph_project_trust.py`, plus the five other general-canary files) passed 599 cases and accepted the environment. The same run at `b9b887a04` had failed six fixture tests, which `8cfe78db9` fixed. `coverage 680ebf17f 8cfe78db9` exits 1 on one row: the top-of-file promise block of `core/store.py`, reworded here, has no guarding test. `verify_integrity` passes for this plan's rows; shipped copies match byte for byte.

Not run: `tests/release/test_test_graph_port.py` (release-only; its one case that renames `pytest_config` checks only the settings hash) and the other development files `select` names for these commits. Plan 1's deferred graph run covers them.

Remaining: the graph run over every plugin, count to the Maintainer first. Home: the Maintainer's quoted word in "Every plugin still runs".
Remaining: `select.entry_setting(table, 'python', 'guard_marker', '')` still names Python in the core. Home: plan 3 of `dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md`.
