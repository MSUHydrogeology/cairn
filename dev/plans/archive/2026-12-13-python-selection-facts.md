# Plan: Python's selection facts leave the graph core

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Reviews**: plan usual a2b666d4d (Claude (independent Reviewer), 2026-12-13); code usual 56dabd53d (Claude (Reviewer), 2026-12-14)
**Proposal costs**: omit
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

The graph core reads folder setup files, setup modules and requested setup names as reader facts with framework-free names, `init` asks each language for its defaults, `replay` reads saved seconds instead of a JUnit file, and the core's last pytest names and Python plugin names go.

Plan 3 of five. Plan 4 adds skips and platform-only tests in every language; plan 5 brings the docs up to date. Paths are under `dev/tools/_test_graph/` unless written out.

## What exists

Line numbers are at `5bd8c26bf`, after the split (`dev/plans/archive/2026-12-13-split-store-and-select.md`).

- **Search 1** (`git grep -i -E "pytest|xdist|conftest|junit"` over `core/`) finds 62 lines. Setup facts: 32 (`index.py` 16, `guards.py` 6, `select.py` 6, `keys.py` 2, `paths.py` 2). `replay --junit`: 10 (`select.py` 7, `cli.py` 3). `init`: 13 (`initialize.py`). The format-13 translation: 7 (`store.py` 44 and 419 to 433). Searches 2 and 3 find 0. `git grep -i fixture` over `core/` finds 28 lines.
- **Setup facts are already reader calls, with pytest names.** The core calls `reader.is_support`, `plugin_candidates` and `fixture_kinds` and reads the summary fields `fixtureArgs`, `plugins` and `fixtureNames`; `scan.Reader` answers them neutrally for the other nine languages. Two names clash: `index['plugins']` (setup modules) beside `config['plugins']` (languages), and "support" for both `conftest.py` and `TestFiles.support_prefixes`. `select.py` line 408 names the unit `'@pytest_plugins'`; `keys.py` line 77 names the kind `'fixture'`.
- **`replay --junit`** (`select._junit_seconds`) maps pytest's class names to `.py` paths. No test or document uses it. Every runner already saves each file's `seconds` (`store.py` line 59).
- **`init`** (`core/initialize.py`) reads pytest's `testpaths`, finds Python packages, picks or writes a Python canary test and writes `pytest_config`; `convert_table` lists six old keys (line 266), the same set as Python's `program_keys` (`languages/python/runner.py` line 659).
- **Python plugin names in the core** (`'python'` as a language, not the tools' interpreter): `config.py` 77 (`python_input`) and 347 (`guard_marker`, handed over by plan 2); `keys.py` 351; `initialize.py` 123, 258, 276, 277; `roster.py` 188 and 202 (a Python fallback, reached only when `pyproject.toml` has no graph table, as in the fixtures of `tests/contract/test_test_graph_roster.py`); `release.py` 243; `store.py` 411.
- **Only Python's project input selects.** `select._edited_owner_tests` compares `input:` keys only for Python's tracked interpreter (line 254). MATLAB's tracked `python` program, a `project_inputs` path, makes saved passes stale but selects nothing there.

**Python capabilities this plan moves, and who could use them.**

| Capability | Carried by | Could use it later |
|---|---|---|
| `conftest.py` sets up the tests below it | reader `is_folder_setup` | R's `setup-*.R` and `helper-*.R` (the proposal's example) |
| `pytest_plugins` registers setup modules | `setup_module_candidates`, `SETUP_REGISTRATION_UNIT`, `setupModules` | none known |
| Fixtures a test asks for by name | `setupRequests`, `requestedNames`, `setup_kinds` | Rust's `rstest` fixtures (expected, not checked) |
| A tracked interpreter as a result input | existing `project_inputs` | every runner that names inputs (MATLAB's and the compiled rows' already select, through their plugin guards) |
| The guard mark's name | runner set `marker_keys` | any `applies_marks` runner |
| `init` defaults and old-table conversion | `init_defaults`; the existing `program_keys` | Julia's `Project.toml`, R's `DESCRIPTION` |
| Seconds per file in `replay` | the saved graph | every language now |

**Planned symbols.**

| Symbol | Job |
|---|---|
| Reader `is_folder_setup(path, config)` | Renamed from `is_support`. Promises: True for a file that sets up every test in its folder and below. |
| Reader `setup_module_candidates(folder, name)` | Renamed from `plugin_candidates`: the paths one registration could name, in order. |
| Reader constant `SETUP_REGISTRATION_UNIT` | New, default None: the file-level unit whose change alters what a folder setup file registers (Python: `'@pytest_plugins'`). |
| Reader `setup_kinds(layout)` | Renamed from `fixture_kinds`. Values `'by_name'` (reaches the tests that ask for it) and `'all_below'` (every test below; was `'autouse'` and `'hook'`). |
| Summary and index names | `setupRequests` (was `fixtureArgs`), `setupModules` (was `plugins`), `requestedNames` (was `fixtureNames`); index `folderSetups` (was `conftests`), `setupModules` (was `plugins`), `setupProviders` (was `fixtureModules`, `index.py` line 369). `FACTS_FORMAT` goes from 6 to 7, which also discards Code Map's saved facts once (`templates/modules/team-gated/_code_map/analysis.py` line 184 reads it). |
| `paths.is_folder_setup`, `guards.setup_closure` | Renamed from `is_conftest` and `fixture_closure`; bodies unchanged. |
| Runner flag `inputs_select` | Not added. Every runner with `project_inputs` selects on an edit to one (see The work item 2), so a flag would be set by all of them and carry nothing. |
| Python runner `project_inputs(entry)` | Reuses the existing hook: returns the tracked `python_interpreter`. Replaces `config.python_input`. |
| Runner set `marker_keys` | New, like `root_file_keys`: entry keys whose value is a mark name the table's other markers must differ from (Python: `guard_marker`). |
| Runner hook `init_defaults(root, parsed, *, tests, required)` | New. Promises: return `{'tests', 'roots', 'pythonpath', 'entry', 'canary'}` (folder name; `(path, kind)` pairs; folder list; entry keys; `(relative path, text)` or None), or None when the language has no tests there; with `required`, refuse with its own fixed text instead of None. It writes nothing. |
| `dev/tools/_test_graph/languages/python/initialize.py` | New: Python's `init` defaults, moved from `core/initialize.py`. |
| Registry `FORMAT_13_NAMES` | New, in `languages/__init__.py`: the runner names and fingerprint part a format-13 graph used. It relocates those strings to the registry, which names every language; it goes with the format-13 conversion under the `_CONVERTED_FROM` rule (`store.py` line 47). |
| `cli._saved_seconds(root, config)` | New private helper: each test file's seconds from its newest `pass` record; a file with none is left out. |
| `select.replay(root, pathCommits, seconds, out, err, config)` | Extended: takes seconds instead of a JUnit path. |

## The work

1. **Setup facts.** Rename the reader calls, summary fields and index keys in `languages/scan.py`, `languages/python/reader.py`, `core/paths.py`, `core/index.py`, `core/guards.py`, `core/keys.py`, `core/select.py` and `core/coverage.py`. `select.py` line 408 compares with the reader's `SETUP_REGISTRATION_UNIT`. `coverage`'s handoff reason `fixture-request` becomes `setup-request`. Raise `FACTS_FORMAT`. Reword the docstrings that say conftest, fixture or plug-in (`core/facts.py`, `core/select.py`, `core/guards.py`, `core/coupling.py`). Result-key names, such as `support:`, stay, so saved results stay current.
2. **Tracked program inputs select.** Python's runner gains `project_inputs`. `config.python_input` and its uses in `config.py`, `keys.py` and `select.py` go; `_edited_owner_tests` compares every runner's `input:` entries. MATLAB's and the compiled rows' tests already selected on an edit to their `project_inputs`: `guards.plugin_test_guards` gives every native test its setup file and its runner's inputs as file guards. The Plan changes are met with no flag.
3. **Guard marker.** `config.py` gathers the mark names from every enabled entry's `marker_keys`; the refusal texts stay.
4. **`init`.** `core/initialize.py` keeps the table text, validation, atomic write and the `--plugin` entry. It asks each runner offering `init_defaults` in registry order. Without `--plugin`, `required` is set only when one runner offers the hook (Python, today); with several, all are asked without it and none answering is a core refusal naming `--plugin`. Answers combine: roots and `pythonpath` are joined, and two different tests folders are refused. The core keeps writing each canary file inside `write_replacing`'s `before_replace` and removing it if the write fails, as lines 224 to 250 do now. `_init_testpaths`, package finding, the canary choice and its test text, and `pytest_config` move to `languages/python/initialize.py`. `convert_table` builds each language's entry from its runner's `program_keys`, turns `canary` into `canaries` and keeps `canary_folders` (both keys any entry may hold), and checks for tests with that language's test-file rule. No new conversion hook is needed. `cli.py` help and messages stop naming Python.
5. **`replay`.** Remove `--junit` and `_junit_seconds`. `cli` passes `_saved_seconds`. `seconds X of Y` then means: X, the saved pass seconds of the selected files; Y, their sum over every file with a saved pass. An absent graph prints one stderr line, `no saved graph: no seconds`, and no seconds lines; a graph that cannot be read refuses with status 2, as a bad JUnit file does now. Update the usage lines in `core/cli.py`, `core/select.py`, `dev/tools/test_graph.py` and its shipped twin.
6. **Format-13 translation.** `store._runner_names_of_old_graph` takes its names from `FORMAT_13_NAMES`; line 44 is reworded. It drops and renames exactly what it does now. Search 1 reaches 0 here by relocation, not deletion.
7. **Roster.** `roster.py` line 188 tests whether a language names its files by suffix (`name_test is None`). Line 202 uses only enabled languages, and a `pyproject.toml` with no graph table, or one enabling no language, is refused with fixed text instead of finding no tests. The `_config` fixture of `tests/contract/test_test_graph_roster.py` adds a Python entry, so its tests check what they checked before.
8. **Shipped copies.** Mirror every change under `templates/modules/default-on/_test_graph/`, add `templates/modules/default-on/_test_graph/languages/python/initialize.py` with an `InstallSpec` in `install/_scaffold/config.py`, update `tests/quality_gate_unused_def_whitelist.py` if a name it lists changes, refresh lock rows, and repoint any `Guards:` line naming a renamed or moved function.

Doctrine surface: none. Plan 5 updates the docs.

**Left in the core, by reason.** `store.py` line 411 drops Python's unnamed skips from an older graph; plan 4 gives every language named skips, so the rule becomes general there. `release.py` line 243 reads Python's version for the roster policy's `release_python`, a project policy key that names Python by design (`dev/plans/archive/2026-12-10-green-graph-release.md`). Making it neutral would rename an adopter's policy key, which no plan of this proposal lists.


## Scope check

Plan 3 as the proposal lists it, plus three items in the proposal's scope that earlier plans left: plan 2's `guard_marker` handoff, the other Python plugin names above (change 1, "names no language"), and the 7 format-13 lines, since the proposal says each boundary search "must find nothing after the change". Two exceptions are named above with reasons. The Plan change adds one selection change: MATLAB's tracked program input selects its tests, as Python's does.

`replay` uses a lighter mechanism than a hook: saved seconds give each selection's seconds for every language, with no parser. It differs from `--junit` in two ways: Y covers only files with a saved pass, not one whole run, and seconds come from each file's latest pass, not from one run.

## Shown working

- **Selection unchanged.** `test_each_selection_route_selects_exactly_its_tests` (including its four `conftest` routes and its `plugin-registration` route) and `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` (`tests/unit/test_test_graph_select.py`), and `test_a_calls_edit_changes_its_promise_key` (`tests/test_test_graph_matlab_reader.py`), pass with their existing expected selections unedited.
- **Direct check.** `select` on `0e078f3d4~1 0e078f3d4` and `29cb2f600~1 29cb2f600` (both edit `tests/conftest.py`) prints the same output with base and final code, on one checkout frozen at `5bd8c26bf`. The closeout records both outputs' hashes.
- **Interpreter input.** A temporary planted check, deleted before commit: in a project with a tracked relative `python_interpreter`, an edit to that file selects the Python tests, with base and final code.
- **MATLAB's program input.** `test_each_selection_route_selects_exactly_its_tests` gains one route case, `matlab-program-input`: a project with a MATLAB entry whose `python` program is a tracked relative file and one MATLAB test; an edit to that program selects that test, and an unchanged tree selects nothing. No other case's expected selection changes; if the shared fixture cannot take a MATLAB entry without that, the case builds its own project. The Plan change authorizes this edit to a protected test.
- **`init`.** `test_init_and_the_table_refuse_unsafe_or_incomplete_setups`, `test_init_reads_the_one_testpaths_folder_and_refuses_others` and `test_init_convert_moves_an_older_python_table_and_refuses_a_commented_multiline_key` (`tests/unit/test_test_graph_select.py`) pass unedited. After the commit, `test_init_writes_a_table_with_which_a_src_layout_selects_and_runs_green` and `test_a_package_imported_under_another_name_records_from_its_own_folder`, which run `init` through the command line, are the `init` cases of `tests/release/test_test_graph_port.py` that run (the Maintainer's rule for that file, recorded in plan 2: run the port tests that touch changed paths).
- **Saved results survive.** `test_init_convert_converts_a_format_13_graph_keeping_file_records_and_python_results` and `test_format_11_graph_converts_on_write_and_keeps_its_results` (`tests/test_test_graph_store.py`) pass unedited.
- **`replay`.** `test_named_runs_reuse_passes_and_leave_gaps_not_green` (`tests/release/test_test_graph_port.py`), the one test that runs `replay` over a saved graph, passes; the replay call in `tests/test_test_graph_git_reads.py` runs it with no saved graph and passes. A direct run over two commits with Cairn's saved graph prints seconds lines, and one X is compared with a sum computed by hand from the saved records.
- **Roster.** `tests/contract/test_test_graph_roster.py` passes with only its fixture changed; a project with no graph table gets the refusal once, by a scratch probe.
- **Checks no weaker.** A scratch table probes the guard-marker refusal once; the code review answers what could now pass that failed before.
- **The boundary.** At the last commit, search 1 finds 0 core lines (62 at `5bd8c26bf`), searches 2 and 3 stay 0, `git grep -i fixture` finds 0 (28), and the Python plugin names fall from 11 lines to the 2 named above.
- **Graph run.** The selected test files and the three port cases join plans 1 and 2's graph run, which the coordinator batches into the end-of-board run (`dev/rules/testing.md` "Refresh graph evidence in batches"). Plain `pytest` is never run on them.
- **Copies and prose.** Shipped copies match byte for byte; `install/verify_integrity.py`, `claim_check` and `tests/check_cairn.py` pass.

## Review outcomes

Plan review `a2b666d4d` (Claude (independent Reviewer), 2026-12-13):

1. Taken: `_saved_seconds` takes the newest pass record; The work item 5 says what X and Y cover, prints a stderr line for an absent graph and refuses an unreadable one with status 2; Scope check states both differences; Shown working compares one X with a hand-computed sum.
2. Taken: a project with no graph table, or no enabled language, is refused with fixed text instead of finding no tests (The work item 7), and the roster fixture adds a Python entry; Shown working probes the refusal once.
3. Taken: the `init_defaults` row lists its fields and says it writes nothing; The work item 4 keeps canary writing and rollback in the core and states the `required` and combining rules.
4. Taken: `convert_table` uses the runner's existing `program_keys`; `entry_from_moved` is dropped.
5. Taken: the `FORMAT_13_NAMES` row and The work item 6 say search 1 reaches 0 there by relocation, and tie its removal to the `_CONVERTED_FROM` rule.
6. Taken: the summary and index row names the Code Map reader of `FACTS_FORMAT` and maps `setupProviders` to `index['fixtureModules']`.

Code review `56dabd53d` (Claude (Reviewer), 2026-12-14):

1. Taken: Shown working's `init` bullet adds `test_a_package_imported_under_another_name_records_from_its_own_folder`, its `replay` bullet names `test_named_runs_reuse_passes_and_leave_gaps_not_green` in the port file, and the closeout's run list carries both. The `tests/test_test_graph_git_reads.py` file does call `replay` (line 180), with no saved graph; the bullet now says so.
2. Taken: the closeout records `accept` for the three `new uncovered` rows, with the reason.

## Plan change -- Maintainer -- 2026-12-13

Relayed by the coordinating session, about the parity gap (an edit to MATLAB's tracked program input makes saved passes stale but selects no tests, where Python's selects), the Maintainer wrote: "No need for a proposal, it's completely fine. Make the change in Plan 3"

Read as: MATLAB's runner sets `inputs_select` in this plan (The work item 2), and the protected selection-route test gains the `matlab-program-input` case (Shown working).

## Plan change -- Maintainer -- 2026-12-14

Relayed by the coordinating session in the Implementer's brief (not the Maintainer's own words): "the parity rule in dev/modules/test-graph.md ("The test selector is language-neutral") also covers the compiled languages, so give C, C++, Fortran and Java's tracked program inputs the same inputs_select treatment as MATLAB's".

Read as: the parity rule in `dev/modules/test-graph.md` ("selection follows the same rules in every language") reaches the compiled rows, so an edit to a file `languages/build.py`'s `project_inputs` names for C, C++, Fortran or Java selects that language's tests, as Python's interpreter and MATLAB's `python` program do (The work item 2). This replaces "Not changed: the compiled rows' program inputs".

## Implementation closeout -- Claude (Implementer) -- 2026-12-14

Items 1 to 8 landed in `346a5d0bb`, with lock rows in `2ba58c061`. One finding changes the plan's premise: at `5bd8c26bf` and at the base `03f7832f6`, an edit to MATLAB's tracked `python` program, or to a C or Java `project_inputs` path, already selected that language's tests, through `guards.plugin_test_guards`. A temporary probe (Mac, Python 3.12) gave the same selections at base and final code for Python's interpreter, MATLAB's `python`, C's `cc` and Java's `javac`; an unchanged tree selected nothing. So `inputs_select` was not added, and the new `matlab-program-input` route case passes at the base code too, unlike "Shown working" first said. One edge is new for the native rows: an input over 2 MiB, or one Git cannot read, keys as `unverified:`, so `select` now picks that language's tests on every run. Its saved passes were already never current; Python's interpreter behaved this way before.

Checks, all by temporary scripts deleted after use: the 39 key cases of `tests/unit/test_test_graph_select.py` gave identical selections and stale sets at base and final code; `select` on `0e078f3d4` and `29cb2f600` in a clone frozen at `5bd8c26bf` printed identical output with both (stdout SHA-256 `6996b6b222fc9d00...` and `8baf175d728ccb23...`); `init` wrote the same table for a `src/` and a flat layout, refused a project with no package and removed its canary when the write failed; `init --convert` and the guard-marker refusals matched base. `replay` over `921cbe57b` and `c825a7f1a` printed `seconds 1704.3 of 9813.4`; the same sums computed from the raw saved graph gave 1704.3 and 9813.4. An absent graph printed `no saved graph: no seconds`; an unreadable one exited 2. The roster refused a project with no graph table. Search 1 and `git grep -i fixture` find 0 core lines; search 2 finds no import beyond the registry; the Python plugin names left are `release.py` line 244 and `store.py` line 447. `verify_integrity` passes for 194 files; shipped copies match byte for byte.

Two test edits beyond the plan: the roster fixture also needed `test_a_missing_roster_table_refuses_the_release_roster` to write its table before listing tests, since a project with no table is now refused; Guards lines move to `setup_closure`, `is_folder_setup`, both runners' `project_inputs` and `init_defaults`. `coverage 4eea2d221 2ba58c061` exits 1 on three rows: the reworded top-of-file promise blocks of `core/guards.py`, `core/initialize.py` and `core/select.py` have no guarding test. Disposition: `accept`. The `guards.py` and `select.py` blocks change wording only (setup names, and `replay` without `--junit`); the `initialize.py` block restates `init_table`'s own `Promises:` list. Each behavior the blocks name is guarded on its function: `init_table` and `guards.tests_below`, `setup_closure` and `plugin_test_guards` by `tests/unit/test_test_graph_select.py`, `select.replay` by `tests/test_test_graph_git_reads.py`.

Not run: every permanent test file. `select 4eea2d221 2ba58c061` names 31 files, plus three cases of `tests/release/test_test_graph_port.py`: `test_init_writes_a_table_with_which_a_src_layout_selects_and_runs_green`, `test_a_package_imported_under_another_name_records_from_its_own_folder` and `test_named_runs_reuse_passes_and_leave_gaps_not_green`. No run over ten files was launched here.

Remaining: the graph run of those files. Home: the coordinator's end-of-board run (`dev/rules/testing.md` "Refresh graph evidence in batches"), which refreshes the saved results for every file plans 1 to 3 changed; this archive does not wait for it.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19342 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | claude-opus-5-5 | high | 1 | 27564.2 | none | unknown | none |
| revise | claude-opus-5-5 | high | 10 | 358994.4 | none | unknown | none |
| code review | claude-opus-5-5 | high | 47 | 2482668.2 | none | unknown | none |
| implement | claude-opus-5-5 | high | 167 | 12000784.6 | none | unknown | none |
| plan | claude-opus-5-5 | high | 66 | 4254080.4 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 2 | 51946.9 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).
