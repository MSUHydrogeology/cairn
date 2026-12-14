# Plan: split the graph core's two largest files by job

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Reviews**: plan usual 43307c10e (Claude (Reviewer), 2026-12-13); code usual 56b838141 (Claude (independent Reviewer), 2026-12-13)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

`store.py` keeps only the saved graph and `select.py` keeps only selection; every other job they hold moves, unchanged, to a file named for it, with no two core files importing each other.

## What exists

Measured at `0e078f3d4` with Python's parser (function spans), and `git grep` for callers.

- **`core/store.py`, 3,476 lines, 131 top-level definitions.** The saved graph (finding the store, validation, `read_board`, `write_board`, the writer lock, packing, merging, saved facts and the format 11 to 13 conversion) is about 1,000 lines. The rest is the `run` command (`run_command`, `_prepare_run`, `_execute_ordinary`, `_save_run`, resume records, scope approval, preview, checkout binding, the run log: about 1,450), environment and canaries (`environment_fingerprint`, `canary_parts`, identities, `environment_gate`: about 330), the status report (`classify_file`, `board_report`, `find_misses`: about 290) and the release check (`read_accepted`, `_release_verdict`, `_run_release`, the spot check: about 250).
- **`core/select.py`, 3,949 lines, 138 definitions.** Selection itself (`select_tests` and guard resolution: about 1,200) and revision reading, failure spread and printing (about 230). The rest: settings (`load_config`, `_validate_table`, `read_pyproject`, `settings_hash`, `entry_setting`: about 480), Git listings and file trees (`git_reader`, `git_snapshot`, `verify_revision`, `list_revision`, `list_worktree`, `read_worktree`, `build_trees`: about 650), shared path checks (`repo_root_api`, `session_kernel`, `code_reader`, `is_test_file`, `display`: about 240), the code index (`build_index` and import resolution: about 385), result keys (`result_keys`, `_guarded_content`, `_support_entries`, `key_mismatch`: about 400) and `init` with `init --convert` (about 270).
- **`select.py` is the core's shared toolbox.** Other core modules call `select.display` 80 times, `session_kernel` 19, the Git readers about 20, `is_test_file` 9 and `load_config` 8. `roster.py` and `release.py` import `select` only for these. Guard lookups are used outside `select.py` only by `coverage.py` (8 calls).
- **`core/plugins.py`, 52 lines,** answers which language plugin owns a path (`test_plugin`, `source_plugin`, `in_support_folder`). `select.py` wraps two of these in `test_plugin` and `_source_plugin`: one question answered in two files.
- **Callers outside the core:** `dev/tools/test_graph.py`, `templates/modules/default-on/test_graph.py`, `dev/release/check_release_test_members.py` and `reference-model/reference_cli.py`. In the language layer, `languages/launch.py` imports `select`, `plugins` and `classify_file`; `languages/interpreted.py` imports `store.binding`; `languages/python/runner.py` imports `store` and seven names from it; `languages/python/marks.py` imports from `select` and `release`; `languages/build.py` and `languages/interpreted.py` reach `select` as `shared.select.<name>`.
- **Private names used across files:** `status.py` calls `store._print_unguarded`, `_board_file_reason`, `_with_skip_mark_leftout` and `_on_host`; `cli.py` calls `store._run_release`; `store.py` calls `select._kind`.
- **Tests:** 78 `Guards:` lines in 11 test files name 62 functions in `core.store`, `core.select` or `core.plugins`. 13 test files import these modules. 3 patch their functions: `tests/test_test_graph_git_reads.py` (5), `tests/test_test_graph_project_trust.py` (11) and `tests/test_test_graph_store.py` (1). `tests/test_test_graph_store.py` also guards three functions that `d553f908c` removed (`_excluded_on_platform`, `_platform_companions`, `release_project_python_stamp`).
- **Shipped copy:** `templates/modules/default-on/_test_graph/core/` mirrors every core file byte for byte, with a lock row each in `dev/.cairn/cairn-lock.yml`.
- **Reuse to check:** `dev/tools/git_read.py` is Cairn's shared Git reader. Where it already does what a function in the trees group does, the core calls it instead of moving its own copy.

**Planned symbols.** No new function or class. Each moved function keeps its name, body and docstring. The eight new modules each get a top-of-file promise block naming their one job; `store.py`, `select.py`, `status.py` and `release.py` reword theirs to match what they keep.

## The work

1. **Import map first.** Before anything moves, map every core function to the functions it calls and the module each will land in, with a short script that is deleted afterwards. The target is one direction only: `process`, `formats`, `facts`, `paths`, `config`, `roster`, `trees`, `index`, `keys`, `select`, `store`, `environment`, then `status`, `release`, `run`, `initialize`, `coverage`, `coupling`, `launcher` and `cli`. Where a helper is needed by a lower file and a higher one, it moves down to the lowest file that needs it. Record the map's result, and every helper placed differently from the grouping above, under Shown working. `read_accepted`, which reads the accepted-failures file `graph_accepted.txt`, goes to `status.py`, which already calls it; `release.py` imports `status`, never the reverse. A private helper that another file calls moves beside its one caller; one that several files call loses its underscore and lives in the lowest file that needs it, and guards naming it follow.
2. **`select.py` moves:** settings to `config.py`; Git listings and trees to `trees.py`; shared path checks and `display` to `paths.py`; the index to `index.py`; result keys to `keys.py`; `init` and `init --convert` to `initialize.py`. Guard resolution, `select_tests`, revision reading, failure spread, replay and printing stay.
3. **`plugins.py` merges into `paths.py`.** The two wrappers in `select.py` are removed and their callers call the moved functions.
4. **`store.py` moves:** the run command and run log to `run.py`; environment and canaries to `environment.py`; the status report to `status.py`; release code to `release.py`. The saved graph and the old-format conversion stay.
5. **Callers.** Every core module, the four outside callers, the language-layer files listed under What exists and the shipped `test_graph.py` import from the new homes. No module re-exports a moved name.
6. **Tests.** Every `Guards:` line naming a moved function names its new module. Every test import and every patched name points at the new module; a patch left on the old module would patch nothing, so each of the 17 patch sites is read. The three dead guard names in `tests/test_test_graph_store.py` are removed, or repointed where a replacement exists. No test changes what it checks.
7. **Shipped copy and lock.** The shipped core mirrors the new layout byte for byte; `plugins.py` leaves both trees; lock rows are refreshed, added and removed.
8. **Descriptive docs.** `dev/modules/test-graph.md` and `templates/modules/default-on/test-graph.md` name the modules where they describe the layout. No doctrine surface changes.

**Flat, not sub-folders.** `core/` will hold about 20 files of 50 to 1,400 lines, each named for one job. Sub-folders would lengthen every import and guard name and commit to groupings the import map may not support. Revisit if `core/` passes about 30 files.

**Sequencing.** After the plain-pytest refusal and before plan 3, so plan 3 edits files that each do one job. Plan 1's open code review may edit these files; its fixes land first.

## Scope check

The source proposal did not include this split. The Maintainer added it in chat on 2026-12-13: "store.py to me seems like it should be about the store itself. Status report definitely seems like it belongs in status.py (easy one). Splitting out run orchestration is a huge win. I say make an environment.py. Move release code into release.py. Do check the two-way imports, and look for opportunities to move or relocate shared helpers to avoid those. This will be part of a new intermediate plan to do now." Then: "Okay, I like the splits for the select.py." Then: "Yes, write the plan with that scope. Be sure that you update test functions as needed with this restructure."

The format 11 to 13 conversion stays in `store.py`: it is the store's own file version, and `formats.py` holds what runners hand the core, which every runner loads. `init` moves to `initialize.py`, not `init.py`, to keep it apart from `__init__.py`.

## Shown working

- **No behaviour change.** `test_graph.py select`, `status` and `coverage --current` give identical output when run with the base commit's code and with the plan's last commit's code, on the same three commit ranges, each ending at or before the base commit (a range that includes the split itself selects differently, because moved functions change their keys). This is a direct check, recorded with the command and both outputs' hashes.
- **Selection unchanged.** `test_each_selection_route_selects_exactly_its_tests` in `tests/unit/test_test_graph_select.py` passes with its expected selections untouched (protected surface).
- **One-way imports.** The import map, rerun at the last commit, finds no cycle among core modules.
- **Nothing left behind.** A search for each moved name in every form (`select.<name>`, `store.<name>`, `plugins.<name>`, `shared.select.<name>` and `from ... import <name>`) over `dev/`, `templates/`, `tests/` and `reference-model/` finds no old-home caller. It is tested first against a known caller at the base commit, such as `languages/launch.py` line 733.
- **Tests.** The test files whose guards or imports changed run once through the graph after commit; the file count goes to the Maintainer first if it exceeds 10. Plain `pytest` is never run on them.
- **Shipped copy.** `verify_integrity` passes and every shipped core file matches its source.

## Review outcomes

Plan review `43307c10e` (Claude (Reviewer), 2026-12-13):

1. Taken: `read_accepted` goes to `status.py`, and `release.py` imports `status` (The work, step 1).
2. Taken: the language-layer callers are listed under What exists and in step 5, and the leftover search covers every import form with a known positive (Shown working).
3. Taken: step 1 says where a private helper called across files goes, and that guards naming it follow.
4. Taken: the direct check's ranges end at or before the base commit, and `roster` is in the import order.

Code review `56b838141` (Claude (independent Reviewer), 2026-12-13):

1. Taken: `dev/tools/test_graph.py` and its shipped copy call `cli.paths.session_kernel()`. From this checkout, `_bound_interpreter()` again returns the bound conda `cairn` Python 3.13.
2. Taken: `release.open_candidate` imports `roster` inside the function, as the base did, so importing `core.cli` no longer loads `roster.py`.
3. Taken: `config.read_pyproject_bytes` is the one checked bytes reader. `config.read_pyproject`, `initialize.init_table` and `initialize.convert_table` call it, and `initialize._read_pyproject_bytes` is gone.
4. Taken: the graph run follows this revision, approved under the Maintainer's delegation in `dev/release/evidence/v0.11.1-overnight-2026-12-13.md`. Its result is recorded in the Implementation closeout.
5. Not taken: the note that the newly public helpers need no `Promises:` list. The Maintainer's second Plan change gives each one a list and a guard.

## Plan change -- Maintainer -- 2026-12-13

Relayed to the Implementer by the coordinating session, the Maintainer wrote: "Please add items 1 an 2". The two items:

1. The direct file reads in the core (about eight: the `pyproject.toml` read in `select.py` near line 3418, `pytest.ini` near 3579, the `init` and `init --convert` targets near 3633 and 3777, the saved-graph read in `store.py` near 525, and any like them) use the session kernel's checked reader (`read_regular_bytes` or `open_regular`) where they lack its link and size checks. The writer lock and the backup writes stay as they are. Each read is read before it changes; the plan says which changed and why any did not.
2. The session kernel's `_load_git_read_helper`, which the graph calls across packages, becomes public (no underscore) in `dev/tools/_session/` and its shipped copy, with every caller, guard and lock row following.

The Maintainer also said the planned core `environment.py` name stays as it is.

## Implementation closeout -- Claude (Implementer) -- 2026-12-13

The split works: `store.py` keeps the saved graph and its format conversion, `select.py` keeps selection, replay and failure spread, and every other job sits in a file named for it. The code landed in `1d1bb4843` (the split), `cee694671` (Plan change item 2) and `01c8e10e3` (Plan change item 1). The code review fixes, the second Plan change and the port test fix landed in `921cbe57b` and `3a064fc46`. Every check the plan names has run; the results are under Shown working above and below.

**Import map (step 1).** The final layout, lowest first: `formats`, `facts`, `paths`, `process`, `config`, `trees`, `roster`, `index`, `guards`, `keys`, `select`, `store`, `environment`, `status`, `run`, `release`, `initialize`, `coverage`, `coupling`, `launcher`, `cli`. At `01c8e10e3` a parse of every import statement, function-level ones included, finds 21 modules, 81 edges and no cycle. The same check finds 3 cycles at the base `60a1a8e8b` (select and coverage, release and store, store and status), so it can see one. Placed differently from the plan's grouping:

- `paths` sits below `process`, which calls `paths.session_kernel`, and `roster` sits after `trees`, because its test listing uses the Git reader.
- A ninth new file, `guards.py`, holds guard resolution (about 830 lines). `keys.result_keys` uses the guard rules and `select.select_tests` uses `result_keys`, so the shared rules sit below both. `coverage.py`'s `_index_guards`, `_owner_names`, `_explicit`, `_member` and `_resolve` moved there too, without the underscore.
- `run` comes before `release`, so `run_release` and the spot check stay in `release.py`. `_release_config` and `_release_fingerprint` moved down to `run.py` as `release_config` and `release_fingerprint`.
- `plugins.py`'s `source_plugin` and `test_plugin` merged with `select.py`'s two wrappers into one function each that takes the configuration, so callers pass `config` (behaviour unchanged).
- 109 private names called from more than one file lost their underscore. `store._roster` became `run.roster_module`, because `roster` is already a local and a module name. Its import stays lazy, so a project with no roster never loads `roster.py`. The lazy accessors `_status_core` and `_coverage_module` were removed; callers import the module.

**No behaviour change.** Base code (`60a1a8e8b`) and final code (`01c8e10e3`) were each run through `cli.main` against one checkout frozen at `60a1a8e8b`, sharing the saved graph:

| Command | Exit code (base, final) | stdout SHA-256, first 16 hex (base = final unless shown) | stderr SHA-256, first 16 hex |
|---|---|---|---|
| `select d553f908c~1 d553f908c` | 0, 0 | `3910a281ff8f33e3` (36 lines) | `1608b5d4825b5994` |
| `select 14649b74b~1 14649b74b` | 0, 0 | `269a71e9e7b32fd3` (35 lines) | `8c8b601e6bb5d37d` |
| `select 0e078f3d4~3 0e078f3d4` | 0, 0 | `6996b6b222fc9d00` (4 lines) | `a063b72dfe507a7f` |
| `coverage --current` | 0, 0 | `f8cded9fed7e06bd` (3,125 lines) | `e8dc6615f36b1a38` |
| `status` | 1, 1 | base `0190a6b2fa2e98bf`, final `387e702f3cfecf21` (390 lines each) | empty |

`status` differs in two lines only. The base says "environment: accepted by the graph" and the final code says it is not, with the same change on the summary line. The cause is the Python runner's identity, not the split's logic. `python/runner.py` `_identity` hashes the bytes of `languages/interpreted.py` and `languages/python/runner.py`, and the split edited both files' imports. So the graph's promise that a runner-code edit needs a new acceptance applies, and the next `run` re-accepts the environment. The other 388 lines match. `coverage 14649b74b~1 14649b74b` and the other two ranges were also identical in an earlier run against the live checkout.

**Selection unchanged.** The body and decorators of `test_each_selection_route_selects_exactly_its_tests` are identical at base and HEAD (compared by Python's parser). Only the module names in the file's imports changed. Its graph run is part of Remaining.

**Nothing left behind.** A search for every moved or renamed name in every form (`select.`, `store.`, `plugins.` and their aliases, `from ... import`, and `core.<module>.<name>` and `core/<module>.py::<name>` guard forms), over `dev/`, `templates/`, `tests/` and `reference-model/`, finds 1,075 hits at the base. One of them is the known caller `languages/launch.py:733`. At `01c8e10e3` it finds none. That search skipped names reached through another module, such as `cli.select.session_kernel` (code review finding 1). Rerun with those chains, it finds only those two lines, and none once they were fixed.

**Shipped copy.** `diff -r` of `dev/tools/_test_graph/` against `templates/modules/default-on/_test_graph/` shows no difference. `install/verify_integrity.py --target .` reports OK for 193 files at `01c8e10e3`. `core/plugins.py` has a retired-install row with its v0.11.0 digest that points at `core/paths.py`.

**Tests (step 6).** 15 test files changed their imports, guards or patch sites. The three dead guards in `tests/test_test_graph_store.py`: `_excluded_on_platform` and `_platform_companions` now name `languages/python/marks.py`, and `release_project_python_stamp`, which has no replacement, was removed. `tests/verify_reference_graph.py`'s embedded script and the whitelist comment in `tests/quality_gate_unused_def_whitelist.py` follow the moves too. No test changes what it checks: only call sites, guard names, labels and patch targets follow the moved names. In `tests/test_native_runners.py`, the `test_plugin` calls now pass a configuration.

**Plan change item 1 (checked reads).** Each read was read before it changed. Changed to the kernel's `read_regular_bytes`:

- `config.read_pyproject` reads `pyproject.toml` (64 KiB). An lstat check followed by a plain `open` could follow a link swapped in between.
- `initialize._init_testpaths` reads `pytest.ini` (64 KiB). It had only a size check and followed a link.
- `initialize.init_table` and `convert_table` reread `pyproject.toml` with a plain `open` after `read_pyproject` had checked it. After the code review, one reader, `config.read_pyproject_bytes`, serves these two and `read_pyproject`, and keeps the `ValueError` text `cli` prints. It and `config.PYPROJECT_PROBLEM`, its refusal text, are the only new names.
- `store._convert_format` reads the original graph's bytes (16 MiB) for the backup. It used `read_bytes` after a checked read.

A scratch probe, not kept, confirmed that a missing `pyproject.toml` still gives None and a plain one parses. A linked or oversized `pyproject.toml`, and a linked `pytest.ini`, are refused with the old fixed text. `init` on a plain project still writes its table.

Not changed, by reason:

- `trees.py`'s data-file reads: its walk already refuses links at every level, and data files are hashed at any size.
- `select.py`'s `replay --commits` and `--junit` files: the person names those files on the command line.
- `roster.py`'s line counts: they only feed a report.
- `formats.py`'s progress reader and `process.py`'s temporary files: these are the graph's own private files.
- The writer lock and the backup write: the Maintainer kept them as they are.

**Plan change item 2.** `_load_git_read_helper` is now `load_git_read_helper` in `dev/tools/_session/{shared,interpreter,skill_copies}.py` and their shipped copies, with `core/trees.py` and `tests/test_session_interpreter.py` following. Its lock rows went in with `5b66289a6`, another session's commit that took the shared lock file, and `cee694671` brought the files in line.

**Plan change 2 (promises and guards for the newly public helpers).** Every function or class that lost its underscore in the split now has a `Promises:` list: 88 new lists, plus the three that already had one (`with_rechecked_identities`, `run_release`, `is_admitted`). Each list says what callers rely on, taken from the code and its docstring, with no change to the code. Each is named in the `Guards:` list of an existing test file that reaches it through a public entry:

- `tests/unit/test_test_graph_select.py` names 52: configuration, guard resolution, index, keys, paths, selection printing and tree values.
- `tests/test_test_graph_store.py` names 24: canaries, status, the saved graph and environment acceptance.
- `tests/release/test_test_graph_port.py` names 10: run, roster and release.
- `tests/test_test_graph_git_reads.py` names 1: `replay`.
- `config.validate_table`, `release.run_release_spot_check` and `trees.read_local_blob` were already guarded.

`coverage --current` now reports `explicit-guard` for all 92 of these functions and classes, the new `read_pyproject_bytes` included, and no unresolved guard in these files. The 18 module constants that lost their underscore are data, not callables, so they have no `Promises:` list. All four guard files are among the 16 below, so the test run's file count stays the same.

**Graph runs.** Plain `pytest` was never run.

- The coordinating session ran the 16 changed test files at `c960e6146`, on darwin with `--new-environment -n 2` from a clean worktree: 650 passed and 5 failed (`/private/tmp/claude-501/s/527265470736/scratchpad/split-run.log`). The split caused one failure. Four predate it:
  - `tests/release/test_test_graph_port.py::test_a_release_required_file_the_mark_leaves_out_is_still_a_gap`: caused by the split. The script embedded in the test patched `run_command`, `_release_verdict` and `_run_release_spot_check` on `store` by name strings. The split moved them, so the child failed before printing. Fixed in `3a064fc46`: each name is now patched in its new module. A search for every moved name written as a string in `tests/`, `dev/tools/` and `templates/` found no other.
  - `tests/release/test_test_graph_port.py::test_a_passing_pytest_file_cannot_publish_with_an_unreadable_whole_file_guard`: predates the split. Its first assertion requires a table with no languages enabled. Since `d553f908c` (Python enabled like any other language) the fixture's table enables `python`.
  - `tests/release/test_test_graph_port.py::test_strict_release_refuses_parallel_start_before_collection[workers]`: predates the split. Its plain `python -m pytest -n 2` child now meets the plain-pytest refusal in `tests/conftest.py` (`0e078f3d4`) before the xdist check it asserts.
  - `tests/test_native_runners.py::test_python_identity_hashes_its_runner_and_the_layer`: predates the split. Since `d553f908c` the Python identity also holds `settings`, `pytest` and `stamp`, which the test's expected key set lacks. The split changed none of these lines.
  - `tests/test_native_runners.py::test_a_test_file_is_named_by_its_path_and_settings_without_reading_it`: predates the split. Its configuration enables only MATLAB. Since `d553f908c`, a `.py` file is a test file only when `python` is enabled. `paths.test_plugin` behaves exactly as the base's `plugins.test_plugin` behind `select.test_plugin` did.
- The Implementer reran the two failing files at `3a064fc46`, on darwin with the conda `cairn` Python 3.13, from a clean detached worktree: `run --files tests/release/test_test_graph_port.py tests/test_native_runners.py --new-environment --retry -n 2`. It started at 00:14:30 and ended at 00:26:28 EST on 2026-12-14, with 169 passed and 4 failed (pytest time 688.6 s), exit 1. The split's failure now passes. The four that remain are the four that predate the split, listed above.

Remaining: none from this plan. The four failures that predate the split come from `d553f908c` and `0e078f3d4`. The coordinating session routed them on 2026-12-14 to plan 2's Implementer, who fixes the three from `d553f908c` and the defect behind the plain-pytest refusal. Home: [plan 2](../2026-12-13-pytest-out-of-the-graph-core.md).

## Plan change -- Maintainer -- 2026-12-13

Relayed to the Implementer by the coordinating session, the Maintainer wrote: "All of those new private helpers need promises, and therefore guards" and then "public helpers, sorry". Each helper that lost its underscore in the split gets a `Promises:` list and a test that guards it. This overrides the code review's note that they need none.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19252 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | claude-opus-5-5 | high | 1 | 72260.2 | none | unknown | none |
| closeout | claude-opus-5-5 | high | 3 | 259542.6 | none | unknown | none |
| revise-code | claude-opus-5-5 | high | 67 | 6277826 | none | unknown | none |
| code-review | claude-opus-5-5 | high | 81 | 4135007.4 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 3 | 271643.2 | none | unknown | none |
| implement | claude-opus-5-5 | high | 230 | 15504435 | none | unknown | none |
| revise | claude-opus-5-5 | high | 49 | 3456798.8 | none | unknown | none |
| review | claude-sonnet-5-5 | medium | 3 | 45555.3 | none | unknown | none |
| plan | claude-opus-5-5 | high | 1 | 101871 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; archive | claude-opus-5-5 | high | 9 | 789819.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; archive | claude-sonnet-5-5 | medium | 9 | 262871 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; amendment-decision | claude-opus-5-5 | high | 16 | 1243891.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; amendment-decision | claude-sonnet-5-5 | medium | 12 | 375544.5 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; amendment | claude-opus-5-5 | high | 11 | 847621 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; decision | claude-opus-5-5 | high | 3 | 257478.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; response | claude-opus-5-5 | high | 15 | 1184597.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; proposal | claude-opus-5-5 | high | 20 | 1676582.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-test-graph-plugin-boundary.md&#58; proposal-review | claude-opus-5-5 | high | 18 | 610406.4 | none | unknown | none |

Commits: 15 before the archive commit (changed the plan or name it).
