# Plan: split the graph core's two largest files by job

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

`store.py` keeps only the saved graph and `select.py` keeps only selection; every other job they hold moves, unchanged, to a file named for it, with no two core files importing each other.

## What exists

Measured at `0e078f3d4` with Python's parser (function spans), and `git grep` for callers.

- **`core/store.py`, 3,476 lines, 131 top-level definitions.** The saved graph (finding the store, validation, `read_board`, `write_board`, the writer lock, packing, merging, saved facts and the format 11 to 13 conversion) is about 1,000 lines. The rest is the `run` command (`run_command`, `_prepare_run`, `_execute_ordinary`, `_save_run`, resume records, scope approval, preview, checkout binding, the run log: about 1,450), environment and canaries (`environment_fingerprint`, `canary_parts`, identities, `environment_gate`: about 330), the status report (`classify_file`, `board_report`, `find_misses`: about 290) and the release check (`read_accepted`, `_release_verdict`, `_run_release`, the spot check: about 250).
- **`core/select.py`, 3,949 lines, 138 definitions.** Selection itself (`select_tests` and guard resolution: about 1,200) and revision reading, failure spread and printing (about 230). The rest: settings (`load_config`, `_validate_table`, `read_pyproject`, `settings_hash`, `entry_setting`: about 480), Git listings and file trees (`git_reader`, `git_snapshot`, `verify_revision`, `list_revision`, `list_worktree`, `read_worktree`, `build_trees`: about 650), shared path checks (`repo_root_api`, `session_kernel`, `code_reader`, `is_test_file`, `display`: about 240), the code index (`build_index` and import resolution: about 385), result keys (`result_keys`, `_guarded_content`, `_support_entries`, `key_mismatch`: about 400) and `init` with `init --convert` (about 270).
- **`select.py` is the core's shared toolbox.** Other core modules call `select.display` 80 times, `session_kernel` 19, the Git readers about 20, `is_test_file` 9 and `load_config` 8. `roster.py` and `release.py` import `select` only for these. Guard lookups are used outside `select.py` only by `coverage.py` (8 calls).
- **`core/plugins.py`, 52 lines,** answers which language plugin owns a path (`test_plugin`, `source_plugin`, `in_support_folder`). `select.py` wraps two of these in `test_plugin` and `_source_plugin`: one question answered in two files.
- **Callers outside the core:** `dev/tools/test_graph.py`, `templates/modules/default-on/test_graph.py`, `dev/release/check_release_test_members.py` and `reference-model/reference_cli.py`.
- **Tests:** 78 `Guards:` lines in 11 test files name 62 functions in `core.store`, `core.select` or `core.plugins`. 13 test files import these modules. 3 patch their functions: `tests/test_test_graph_git_reads.py` (5), `tests/test_test_graph_project_trust.py` (11) and `tests/test_test_graph_store.py` (1). `tests/test_test_graph_store.py` also guards three functions that `d553f908c` removed (`_excluded_on_platform`, `_platform_companions`, `release_project_python_stamp`).
- **Shipped copy:** `templates/modules/default-on/_test_graph/core/` mirrors every core file byte for byte, with a lock row each in `dev/.cairn/cairn-lock.yml`.
- **Reuse to check:** `dev/tools/git_read.py` is Cairn's shared Git reader. Where it already does what a function in the trees group does, the core calls it instead of moving its own copy.

**Planned symbols.** No new function or class. Each moved function keeps its name, body and docstring. The eight new modules each get a top-of-file promise block naming their one job; `store.py`, `select.py`, `status.py` and `release.py` reword theirs to match what they keep.

## The work

1. **Import map first.** Before anything moves, map every core function to the functions it calls and the module each will land in, with a short script that is deleted afterwards. The target is one direction only: `process`, `formats`, `facts`, `paths`, `config`, `trees`, `index`, `keys`, `select`, `store`, `environment`, then `status`, `release`, `run`, `initialize`, `coverage`, `coupling`, `launcher` and `cli`. Where a helper is needed by a lower file and a higher one, it moves down to the lowest file that needs it. Record the map's result, and every helper placed differently from the grouping above, under Shown working.
2. **`select.py` moves:** settings to `config.py`; Git listings and trees to `trees.py`; shared path checks and `display` to `paths.py`; the index to `index.py`; result keys to `keys.py`; `init` and `init --convert` to `initialize.py`. Guard resolution, `select_tests`, revision reading, failure spread, replay and printing stay.
3. **`plugins.py` merges into `paths.py`.** The two wrappers in `select.py` are removed and their callers call the moved functions.
4. **`store.py` moves:** the run command and run log to `run.py`; environment and canaries to `environment.py`; the status report to `status.py`; release code to `release.py`. The saved graph and the old-format conversion stay.
5. **Callers.** Every core module, the four outside callers and the shipped `test_graph.py` import from the new homes. No module re-exports a moved name.
6. **Tests.** Every `Guards:` line naming a moved function names its new module. Every test import and every patched name points at the new module; a patch left on the old module would patch nothing, so each of the 17 patch sites is read. The three dead guard names in `tests/test_test_graph_store.py` are removed, or repointed where a replacement exists. No test changes what it checks.
7. **Shipped copy and lock.** The shipped core mirrors the new layout byte for byte; `plugins.py` leaves both trees; lock rows are refreshed, added and removed.
8. **Descriptive docs.** `dev/modules/test-graph.md` and `templates/modules/default-on/test-graph.md` name the modules where they describe the layout. No doctrine surface changes.

**Flat, not sub-folders.** `core/` will hold about 20 files of 50 to 1,400 lines, each named for one job. Sub-folders would lengthen every import and guard name and commit to groupings the import map may not support. Revisit if `core/` passes about 30 files.

**Sequencing.** After the plain-pytest refusal and before plan 3, so plan 3 edits files that each do one job. Plan 1's open code review may edit these files; its fixes land first.

## Scope check

The source proposal did not include this split. The Maintainer added it in chat on 2026-12-13: "store.py to me seems like it should be about the store itself. Status report definitely seems like it belongs in status.py (easy one). Splitting out run orchestration is a huge win. I say make an environment.py. Move release code into release.py. Do check the two-way imports, and look for opportunities to move or relocate shared helpers to avoid those. This will be part of a new intermediate plan to do now." Then: "Okay, I like the splits for the select.py." Then: "Yes, write the plan with that scope. Be sure that you update test functions as needed with this restructure."

The format 11 to 13 conversion stays in `store.py`: it is the store's own file version, and `formats.py` holds what runners hand the core, which every runner loads. `init` moves to `initialize.py`, not `init.py`, to keep it apart from `__init__.py`.

## Shown working

- **No behaviour change.** `test_graph.py select`, `status` and `coverage --current` give identical output at the base commit and at the plan's last commit, on the same three commit ranges. This is a direct check, recorded with the command and both outputs' hashes.
- **Selection unchanged.** `test_each_selection_route_selects_exactly_its_tests` in `tests/unit/test_test_graph_select.py` passes with its expected selections untouched (protected surface).
- **One-way imports.** The import map, rerun at the last commit, finds no cycle among core modules.
- **Nothing left behind.** A search for each moved name as `select.<name>`, `store.<name>` or `plugins.<name>` finds no caller, tested first against a known caller at the base commit.
- **Tests.** The test files whose guards or imports changed run once through the graph after commit; the file count goes to the Maintainer first if it exceeds 10. Plain `pytest` is never run on them.
- **Shipped copy.** `verify_integrity` passes and every shipped core file matches its source.

## Plan review -- Claude (Reviewer) -- 2026-12-13

I read the plan against the core at `86a95d198` (unchanged from `0e078f3d4`) and ran no tests. The counts hold: 3,476 and 3,949 lines, 131 and 138 definitions, 17 patch sites, and the three dead guard names in `tests/test_test_graph_store.py` lines 26, 34 and 35.

**Foundations.** (1) `git_read.py` and the existing `status.py` (194 lines) and `release.py` (534) are named; fine. (2) The arc is not complete: see findings 1 and 2. (3) No simpler set found.

1. **The status-and-release cycle is already in the plan's own grouping.** `status.status_command` calls `store.read_accepted` (`status.py:115`), which step 4 moves to `release.py`. The release verdict calls `status.project` and `status.green` through `_status_core` (`store.py:1664`, 3239). Placed as planned, `status` and `release` import each other, and the order in step 1 puts `status` first. Closes it: step 1 names where `read_accepted` lands (the saved-facts side of `store.py`, or below `status`), and the order says why.
2. **The caller list misses the language plugins.** They sit under `dev/tools/_test_graph/languages` and import the moved names: `launch.py` (`select` at line 47, `plugins` at 607, `classify_file` at 733), `interpreted.py:350` (`store.binding`), `python/runner.py:30-32` (`store` and seven names), `python/marks.py:24-25`, and `build.py` and `interpreted.py` through `shared.select.<name>` (`shared` is `launch`). Step 5 lists four outside callers, and the "Nothing left behind" search for `select.<name>` would not find the `from ... import <name>` lines. Closes it: add the languages folder and its shipped copy to step 5, and widen the search to `import` and `shared.` forms, tested on `launch.py:733`.
3. **Private names cross files after the split.** `status.py` calls `store._print_unguarded`, `_board_file_reason`, `_with_skip_mark_leftout` and `_on_host`; `cli.py:315` calls `store._run_release`; `store.py:1222` calls `select._kind`. "Each moved function keeps its name" leaves leading-underscore names imported across modules. Closes it: one sentence on whether these become public, or move beside their only user.
4. **The "no behaviour change" check needs a boundary.** State that the three commit ranges do not include the split commits, since moved functions change their guard keys and would select differently there. Add `roster.py` to the import order in step 1; it is missing.
