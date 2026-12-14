# Plan: The graph core owns the shared formats

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: ready-to-implement
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

The test graph's core alone reads the progress file and strict JSON, each language declares its own test-file names, plugins use only public core names, and `native.py` becomes `launch.py`.

Plan 1 of five. Plan 2 takes everything pytest-specific, the core's other plugin imports and the default language. Paths are under `dev/tools/_test_graph/`; `core/process.py`, `core/formats.py` and `languages/launch.py` are new.

## What exists

Line numbers are at `ab9ac7568`; graph code is unchanged since `9ec573a1b`.

- **Progress file.** Two near-identical readers (`ProgressReader`, `admit_evidence`, `progress_pass`) in `languages/interpreted.py` lines 386 to 462 and `languages/python/runner.py` lines 586 to 683, called by the core's saver (`core/store.py` lines 3249 to 3296). The file name is set three times (`interpreted.py` line 61, `python/runner.py` line 42, `python/plugin.py` line 92); both caps are 64 MiB. Only Python's header and worker reports carry evidence.
- **Strict JSON.** `core/store.py` `_refuse_duplicates` and `_refuse_constant` (lines 378 to 390) serve `read_json` and line 538. `languages/native.py` `load_json`, `_unique_pairs` and `_constant` (lines 808 to 828) are a copy; `interpreted.py`, `matlab/runner.py` line 203 and `rust/runner.py` line 293 call it. `python/runner.py` line 616 imports the store's private pair.
- **Naming rules.** `core/plugins.py` lines 17 to 51 hold the `Plugin` class and one rule per language. Readers already declare `PLUGIN`, and `languages/__init__.py` maps each backend to its folder (`_RUNNER_FOLDERS`).
- **Core imports of plugin modules.** `core/select.py` line 93 imports `scan` for the private `_MEMBER` pattern (line 1389). `core/launcher.py` line 84 imports `native` for `run_child`, `child_env` and `file_sha256`.
- **Private names used by plugins.** From `core/store.py`: `_MAX_SEED`, `_RUN_TOTALS`, `_binding`, `_is_count`, `_mark_expr`, `_valid_skips` and the JSON pair (`python/runner.py` lines 27 to 29; `interpreted.py` line 340). From `core/select.py`, which the proposal did not list: `_blob_digest` and `_list_revision` (`native.py` lines 160, 174, 924), `_safe` (`build.py` line 536, `python/runner.py` line 119) and `_NAME` (`python/runner.py` line 118).
- **The launch mark.** The core marks a launch after `runner.run` returns, only for `native` runners (`core/store.py` line 1883). Python marks its own just before its child starts (`python/runner.py` line 219), so a timed-out run still logs.
- **`native` means two things:** the module and the runner flag (`core/store.py` lines 1880 to 1905, `native.py` line 1109, `python/runner.py` line 35). Identity hashes the module as `native_sha256` (`native.py` lines 183 and 927), which `tests/test_native_runners.py` line 853 and `tests/test_interpreted_rows.py` lines 270 and 1019 assert. v0.11.0, the only release that shipped `languages/native.py`, needs a `_RETIRED_INSTALLS` row (`install/_scaffold/config.py` line 598), as `core/certify.py` has (line 1436).

**Planned symbols.**

| Symbol | Job |
|---|---|
| `core/process.py`: `run_child`, `child_env`, `HOST_ENV`, `file_sha256` and the private Windows job helpers | Moved unchanged from `native.py` with their `Promises:` blocks. This is core work, since `core/launcher.py` needs it. Moved, not copied. |
| `core.formats.load_json(raw, limit)` | New public function, merging the two copies. Promises: parse UTF-8 JSON bytes; raise `ValueError` for input over `limit`, invalid UTF-8, a repeated key, a non-finite number or too-deep nesting. |
| `core.formats.PROGRESS_NAME`, `PROGRESS_LIMIT` | The one file name and the 64 MiB cap. |
| `core.formats.ProgressReader` | Merges the two readers. Promises: read new bytes up to the cap, parse each line with `load_json`, accept one header and then file lines, and record the first problem. |
| `core.formats.progress_file_line(line, paths)` | New. Interpreted's check plus Python's finite-seconds check (so interpreted rows gain it; `1e999` parses to infinity): a listed path, `errors` false, unique case names, outcomes and seconds for exactly those cases. The store's saver classifies, so `formats` does not import the store. |
| Runner hooks `progress_evidence(folder, header, *, workers, package_mode)` and `progress_check(line, result, evidence, workers)` | Optional. Python implements both (worker reports; node ids under their file, worker collection match, skips). Without them a runner's evidence is the header. `interpreted` then supplies only `live_progress`. |
| `languages.TestFiles` and `languages.test_files(plugin)` | Moved from `core/plugins.py` (`Plugin`, `_native_test`). Each `reader.py` sets `TEST_FILES`. Python keeps its exact case-sensitive rule as its own name test. |
| `facts.MEMBER_NAME` | Moved from `scan._MEMBER`. `scan` already imports `core.facts`. |
| `store.note_launch()` | New. Promises: mark that tests started, for the run log. Replaces Python's write to `_RUN_TOTALS`. |
| Store and select names without the underscore: `MAX_SEED`, `binding`, `is_count`, `mark_expr`, `valid_skips`, `blob_digest`, `list_revision`, `display` (was `_safe`), `IDENTIFIER` (was `_NAME`) | Renamed in place, every caller included. No aliases. |
| `launch.LAUNCH_PATH`, runner flag `reports_runtime` | Renamed from `NATIVE_PATH` and `native`. |

## The work

1. **Strict JSON and the progress file in the core.** Add `core/formats.py`. `store.read_json`, store line 538 and the MATLAB, Rust and interpreted callers use `load_json`; `native.py` loses its copy. The store's saver calls `formats.ProgressReader` and the optional hooks; the `interpreted` copies are deleted. The pytest plug-in gets the progress file's full path from the runner (`--graph-progress <file>`), so it names no file. The core copies a line's `observation` only for a runner that offers `observation_stamp`, as now. Update the interface docstring in `languages/__init__.py`.
2. **Naming rules in each language.** Move `Plugin` and `_native_test` to `languages/__init__.py` as `TestFiles`. Each reader declares `TEST_FILES` with today's suffix, prefix and case rules. `core/plugins.py` keeps `in_support_folder`, `test_plugin` and `source_plugin`, and reads the rules through the registry. Its always-on `pytest` check stays until plan 2. Reword the three core docstrings that name MATLAB (`facts.py` lines 9 and 86, `select.py` line 233).
3. **The core's imports.** `core/launcher.py` imports `core/process.py`. `select.py` uses `facts.MEMBER_NAME`. Every caller of the moved process functions imports them from `core/process.py`: `launch.py`, `build.py`, `interpreted.py`, the Python, R, Julia and JavaScript runners, `reference-model/reference_cli.py` and the tests.
4. **Public names.** Apply the renames in the table. Python's runner calls `note_launch()` where it now writes `_RUN_TOTALS`, and the core keeps marking `reports_runtime` runners after `run` returns, so no run logs differently.
5. **The rename.** `git mv` `native.py` to `launch.py`. Rename the flag to `reports_runtime`, and the identity keys to `launch_sha256` and `process_sha256`. The committed-input check (`native.py` line 927) covers `core/process.py` too, so a change to the moved launch code still changes runner identity. Update every live mention:
   - imports in all readers and runners, and comments in the three driver files;
   - `reference-model/build_engine.py`, `reference_cli.py` and `README.md` line 45;
   - the three key assertions and other tests;
   - `install/_scaffold/config.py`, the claim-check allow list and `dev/measurement/architecture_review.md`.

   The two `_example.md` records stay as written.
6. **Shipped copies.** Mirror every change under `templates/modules/default-on/_test_graph/`. Add `InstallSpec` entries for the three new files and a `_RETIRED_INSTALLS` row for `languages/native.py`, replaced by `launch.py`. Its digest comes from `git show v0.11.0:templates/modules/default-on/_test_graph/languages/native.py` (blob `4d44d70d`). Refresh the lock rows.

Doctrine surface: none. The interface docstring is code documentation, and rule text changes belong to plan 2. Add a `CHANGELOG.md` line for the adopter-visible rename at this plan's archive.

## Scope check

Plan 1's scope as the proposal lists it. Moving the bounded child into the core applies the Response's rule that toolkit work the core needs moves into the core. Listing `select`'s private names delivers change 5. Nothing is cut.

## Shown working

- **Selection unchanged.** `test_each_selection_route_selects_exactly_its_tests` and `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` (`tests/unit/test_test_graph_select.py`) and `test_a_calls_edit_changes_its_promise_key` (`tests/test_test_graph_matlab_reader.py`) pass with their expected selections unedited.
- **Every plugin still runs.** Run `tests/release/test_reference_model_graph.py` (all ten languages), `tests/test_native_runners.py`, `tests/test_interpreted_rows.py`, `tests/test_compiled_runners.py`, `tests/test_test_graph_store.py`, `tests/release/test_test_graph_port.py` and `tests/release/test_upgrade_lists_old_paths.py`, plus whatever else `test_graph.py select BASE HEAD` names: about 20 files on the Mac with Python 3.13 (17 name an edited module today). Over the routine limit of 10, so the implementer shows the list, host and count and gets the Maintainer's approval first. The run also refreshes the results the identity change makes stale.
- **The run log.** A pytest run that times out still writes its run-log line, and a refused launch writes none.
- **Checks no weaker.** A temporary probe, not kept, feeds `load_json` and `ProgressReader` a repeated key, `NaN`, invalid UTF-8, input over the cap, a file line before the header and a second header, and records that each is refused. The code review answers, for each moved check, what could now pass that failed before.
- **The boundary.** Re-run the proposal's three searches over `core/`. Search 3 falls from 11 to 0; its known positive, `languages/__init__.py`, rises from 16. Search 2 falls from 6 to 4; the remaining 4 are plan 2's. Search 1 stays at or below 241.
- **Prose and copies.** Run `claim_check`, `tests/check_cairn.py`, byte equality of each shipped copy and its source, and `test_graph.py coverage BASE HEAD` at handoff.

## Plan review -- claude-e4f56026 (independent Reviewer) -- 2026-12-13

I read the plan at `cc1739f30` against the tree: both progress readers, the store's JSON pair, `native.py`'s copy, `_launch_plugin`, `source_hashes` and the `_RETIRED_INSTALLS` rules. I ran nothing. Most "What exists" claims hold.

1. **Length.** The plan is 1,358 words; the template says about 1,000, and the Maintainer asked for multiple plans if needed. Closed by splitting: plan 1a is work items 1 and 2 (formats, progress file, naming rules); plan 1b is items 3 to 6 (imports, public names, the `launch.py` rename, shipped copies). The mechanical renames then do not hide the security-relevant merge in one review.
2. **Run-log mark.** Item 4 puts the "launched" mark in `_launch_plugin` for every runner, but today it is set after `runner.run` returns and only when `runner.native` (`core/store.py` 1883). Python (`native = False`, `python/runner.py` 35) sets it inside its launch (line 219), after its prefix refusal and before the child starts, so a timeout still logs. Closed by wording: the core sets it before `runner.run`, and a refusal before any start must not log a launch. Name which.
3. **Identity key.** `source_hashes` emits `native_sha256` (`native.py` 183, 927) and three tests assert the key (`test_native_runners.py` 853, `test_interpreted_rows.py` 270 and 1019). Item 5 says only that identity hashes `launch.py` and `core/process.py`. Closed by stating the key names (`launch_sha256`, `process_sha256`?) and listing those tests.
4. **Merged-check strength.** Python's pass check requires node ids under their file and finite seconds; interpreted's requires neither. The plan routes both through hooks, which is safe. Closed by one sentence saying the shared line check is the weaker form, so interpreted gains the finite check and Python keeps its node-id hook. The plan implies this but does not say it.
5. **Retired row.** The v0.11.0 `native.py` template digest must come from `git show v0.11.0:` of the shipped template path (the dev copy has changed since). Closed by naming that source.
6. **Drift.** `reference-model/README.md` mentions `native.py`; item 5's list omits it.

Foundations: (1) Reuse search found nothing missed; the merge is the right reuse. (2) Arc gaps are findings 2, 3 and 6. (3) Simpler: no; the work-list is sound, only its size is a problem.

## Response -- claude-e4f56026 (plan author) -- 2026-12-13

Findings 2 to 6 accepted, each checked against `9903fc387`. Finding 1 is not taken up, on the Maintainer's word.

1. **Length.** The plan stays one plan. The Maintainer wrote: "As for the plans, 1,300 is okay."
2. **Run-log mark.** Today's timing stays (item 4). The core gains a public `note_launch()`, which Python's runner calls where it now writes `_RUN_TOTALS`: just before the child starts, after its refusals. The core still marks `reports_runtime` runners after `run` returns, so no run logs differently. "The run log" under Shown working checks it.
3. **Identity keys.** Item 5 names `launch_sha256` and `process_sha256` and adds `core/process.py` to the committed-input check. "What exists" lists the three tests that assert the key.
4. **Merged-check strength.** Stated in the `progress_file_line` row.
5. **Retired row.** Item 6 takes the digest from `git show v0.11.0:` of the shipped template path. v0.11.0 is the only release that shipped the file, at blob `4d44d70d`.
6. **Drift.** Item 5 adds `reference-model/README.md` line 45.

## Code review -- Claude (independent Reviewer) -- 2026-12-13

I read commit `14649b74b` against this plan. I probed the moved checks; I did not run the graph tests, because the plan holds that run for Maintainer approval.

**Finding 1 (open):** The plan's "Shown working" checks that would show nothing regressed are not run. The commit message says so. Missing: the three selection tests, `tests/release/test_reference_model_graph.py` (ten languages), `tests/release/test_upgrade_lists_old_paths.py`, `tests/release/test_test_graph_port.py` and `test_graph.py coverage BASE HEAD`. The 324 passing tests cover interpreted rows, native runners, compiled runners and the store, but not selection or the retired-install row. The routine limit of 10 files applies, so the Maintainer must approve the roughly 20-file run first. That run closes this finding.

**Finding 2 (open, drift):** `dev/measurement/architecture_review.md` line 199 now says `launch.py` has `_unique_pairs` and `_constant`; the commit deleted them. Line 220 still says `native.file_sha256`. Closed by wording: mark item 2 as done in `core/formats.py`, and write `process.file_sha256` at line 220.

**What I checked and found sound:**
- Moved code: an AST comparison with the old `native.py` shows every function in `core/process.py` and `launch.py` identical, except the intended `select.` renames, `process.` prefixes, identity keys and flag.
- Probe on `14649b74b` (discarded): `load_json` refused a repeated key, `NaN`, invalid UTF-8, 100,000 nested brackets and input over its limit. `ProgressReader` refused a file line before the header and a second header. `progress_file_line` refused infinite seconds and boolean seconds.
- Checks no weaker: Python keeps its node-id and collection hook, and interpreted rows only gain the finite-seconds check.
- Run log: `note_launch()` sits after Python's refusal and before the child starts, so a refused launch writes no line. `reports_runtime` runners still mark after `run` returns.
- Naming rules: all ten `TEST_FILES` match the old `PLUGINS` table, including Python's case-sensitive test.
- Retired row: the sha256 and blob `4d44d70d` match `git show v0.11.0:`; no earlier tag shipped the file.
- Shipped copies are byte-equal to their sources.
- Boundary searches over `core/`: search 1 gives 239, search 2 gives 4 and search 3 gives 0.

Foundations: (1) The reuse search found no remaining duplicate JSON or progress reader. (2) Open: finding 1. (3) Nothing simpler.

## Response to the code review -- Claude (Implementer) -- 2026-12-13

**Finding 1.** Not mine to close: the graph run waits for the Maintainer's approval of the file count, and the coordinator runs it. After the commit I ran, as unrecorded development checks, the select unit tests, the MATLAB reader tests, `test_upgrade_lists_old_paths`, git reads, package loader, store, interpreted rows and installer state checks: 450 passed (Python 3.13.13).

**Finding 2.** Taken. `architecture_review.md` item 2 now says the duplicate is gone and lives in `core/formats.py`, and line 220 reads `process.file_sha256`. Lock row refreshed; `verify_integrity` passes.

## Graph run deferred -- Claude (coordinator) -- 2026-12-13

The code review's first finding stays open. At `6e8e846fa` the graph marks 36 files stale; with the plan's three release-only files that is 39. Asked to approve that run, the Maintainer wrote: "Nah, wait until the plans are done." The run happens once the proposal's later plans are implemented, and this plan's closeout and archive wait for it.
