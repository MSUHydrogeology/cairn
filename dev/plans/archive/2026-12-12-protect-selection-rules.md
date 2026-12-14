# Plan: Protect the selection rules from quiet change

**Source proposal**: dev/proposals/archive/2026-12-12-claude-protect-selection-rules.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

A route test checks exactly which tests each selection route picks, a rule in `protected-surfaces.md` makes changing those picks need a proposal and a Maintainer Decision, and `coverage --current` prints two drift rows in every language.

<!-- claim-check-allow: dev/component.py, dev/loader.py, dev/caller.py, tests/test_loader.py, tests/testG.m -->

The paths `dev/component.py`, `dev/loader.py`, `dev/caller.py`, `src/lib.m`, `src/g.m` and the `tests/test_*.py` and `tests/testG.m` names below are files of the selector tests' fixtures, not of this repository.

## What exists

Read at `7d0481b90`; plugin and lock facts at `0a4c97f69`. `dev/tools/_test_graph/core/coverage.py` has a byte-identical copy under `templates/modules/default-on/_test_graph/core/`; edit the dev copy, copy it over, compare. It also has a lock row in `dev/.cairn/cairn-lock.yml` whose hash matches the committed file.

- **The parity fixture.** `tests/unit/test_test_graph_select.py` builds an in-memory tree in `_key_files()` and lists edits in `_KEY_CASES` (36 cases). `_key_stale(graph, config, edits)` returns what `select_tests` picks and which saved keys change. `test_select_picks_only_files_whose_key_changes` checks only that the two agree, so a change that narrows both passes.
- **Exact-selection tests that already exist.** `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` (same file) and `test_a_calls_edit_changes_its_promise_key` in `tests/test_test_graph_matlab_reader.py`.
- **Promise reach.** `select._declared_guards(index, path, name, status)` gives a function block's tests: its own guards, plus `_spread_guards` (direct callers' guards, counting their file and folder guards) unless `status` is `'added'`. So "selected only through a direct caller" is the `'changed'` set minus the `'added'` set. `_declared_guards` reads only Python modules.
- **Plugin callers.** A plugin-language caller (MATLAB today) names its callees in a `% Calls:` list. `select._plugin_calls` returns `{caller: callees}`; `select._add_plugin_keys` gives every test that guards the caller file or one of its definitions a `plugin:promise:<callee>` key, so a callee's promise change reaches them. `coverage.report` already builds the inverse, `{callee: callers}`, in `inspect_side`.
- **Coverage inventory.** `coverage._inventory` prints the `--current` rows to `out`. `_index_guards` returns `edges`: `{(path, name): tests}`, where name `''` is a whole-file or folder guard. The `--current` check is `test_coverage_inspection_separates_guards_from_imports_without_a_store`.
- **Rule placement.** `dev/rules/protected-surfaces.md` opens with "Doctrine or scaffold-engine changes need a proposal." It has no shipped copy and no lock row.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `coverage._drift_rows(index, declarations, edges, calls)` | Private, new. Returns the two drift rows as lines; `report` prints them after `_inventory`. New because no helper counts across all promises; it reuses `select._declared_guards`, `edges` and the callee-to-callers map. |
| `test_each_selection_route_selects_exactly_its_tests` | New test, parametrized over `_ROUTES`. Reuses `_KEY_CASES` and `_key_stale`. |

## The work

Declare each step (`intent.py stage --plan dev/plans/archive/2026-12-12-protect-selection-rules.md --step <n>`) and claim its files first.

1. **Route test** (`tests/unit/test_test_graph_select.py`).
   - Add to `_key_files()`: `dev/loader.py`, whose `load()` calls `importlib.util.spec_from_file_location("component", "component.py")`, runs the module and returns `module.result()`; and `tests/test_loader.py`, `_guarded("dev/loader.py")`.
   - Add two cases to `_KEY_CASES`. `private-body`: kind `body`, edit `_sub("dev/component.py", "return result() + 1", "return result() + 2")`, no extra stale tests, `mustSelect` False. `promise-added-caller`: kind `promise`, edit `_sub("dev/caller.py", "def read():\n", 'def read():\n    """Read.\n\n    Promises:\n    - Return one.\n    """\n')`, extra stale `{"tests/test_outer.py"}` (a new block makes its callers' guards stale without selecting them), `mustSelect` True.
   - Add `_ROUTES = {case: expected selected paths}` and one parametrized test asserting `selected == expected`:

     | Case | Route | Expected |
     |---|---|---|
     | `owner-body` | code edit: guards naming the function or file | `test_target`, `test_facade` |
     | `private-body` | edit to an unguarded private helper | none |
     | `promise-edit` | promise change, one call deep, a literal-path caller and a caller's whole-file guard counting | `test_target`, `test_caller`, `test_facade`, `test_loader` |
     | `promise-added` | added block: own guards and tests with no list that reach it | `test_plain`, `test_importer` |
     | `promise-added-caller` | added block leaves its callers' guards out | `test_caller` |
     | `module-block` | top-of-file block | `test_whole` |
     | `markdown-prose` | document edit | `test_prose` |

     All but `test_loader` and `promise-added-caller` were measured at `6b68eac7f`; the Proposal Reviewer measured `test_loader`, and the Plan Reviewer measured the rest on an exported copy (no parity stale set changed). If a parity case's expected stale set changes, record it in the commit.
2. **Proposal rule** (`dev/rules/protected-surfaces.md`). Add a paragraph of its own after the first paragraph (the one that opens "Doctrine or scaffold-engine changes need a proposal."), so the engine sentences stay together:
   > A change to which tests a change selects needs a proposal and a Maintainer Decision. So does a change to an expected selection in `test_each_selection_route_selects_exactly_its_tests` or `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` (`tests/unit/test_test_graph_select.py`), or `test_a_calls_edit_changes_its_promise_key` (`tests/test_test_graph_matlab_reader.py`). Test tooling stays off the high-risk list. A cheap defect fix that restores a selection an existing promise states is not such a change.
3. **Drift rows** (`core/coverage.py`, its twin and its lock row). `_drift_rows` returns, and `report` prints after the inventory rows:
   - `promise-caller-reach\t<n>`: the number of test files in the union of two routes. Python: over every function promise unit in `declarations`, `_declared_guards(..., 'changed')` minus `_declared_guards(..., 'added')`. Plugin languages: over every callee in the callee-to-callers map, the tests on any `edges` key of a caller file minus the tests on any `edges` key of the callee file, as `_add_plugin_keys` reaches them.
   - `most-guarded\t<owner>\t<n>`, up to 15 rows: keys of `edges` ranked by their own test count (a file key counts whole-file and folder guards; a function key counts guards that name it), ties by owner. Using `_explicit` would rank every function of a whole-guarded file equally, so it is not used.
   Add one line to `report`'s `Promises:` block naming the two rows as advisory. After committing the code, refresh the lock row with `python install/scaffold.py upgrade --target . --finalize dev/tools/_test_graph/core/coverage.py`, starting from the lock file's latest committed state, and commit the row.
4. **Coverage check.** In `test_coverage_inspection_separates_guards_from_imports_without_a_store`, change the fixture `dev/tools/_test_graph/core/select.py` so `load_config` imports and calls `dev.component.result`. Its folder guard (`test_broad_guard`, `dev/tools/`) then reaches `result` only through a caller. Assert `promise-caller-reach\t1` (the Plan Reviewer measured 1) and the `most-guarded` row for `dev/component.py`. For the plugin route, add one test to `tests/test_test_graph_matlab_reader.py` on the fixture of `test_a_calls_edit_changes_its_promise_key` (`src/lib.m`; `src/g.m` with `% Calls: src/lib.m`; `tests/testG.m` guarding `src/g.m`). It builds `index` and `edges` as `test_a_path_name_guard_resolves_and_a_missing_name_is_reported` does, inverts `select._plugin_calls`, and asserts `_drift_rows` gives `promise-caller-reach\t1`. That count is assumed, not measured.
5. **Close.** Add a `CHANGELOG.md` line, then hand off with `test_graph.py coverage B F`.

Doctrine surface: `dev/rules/protected-surfaces.md` only. No `AGENTS.md`, testing rule or module page change.

## Scope check

Same as the proposal, plus `CHANGELOG.md`, the lock row and the two coverage checks in item 4, which the new `report` promise needs. Counting the plugin route follows the Maintainer's rule that every language is at parity: "All languages should be in parity." One reading for review: the testing rule and module page list the `--current` rows only as "guard coverage" in general terms; I read the two rows as part of that and change neither, as the proposal says.

## Shown working

- **Route test, permanent.** `test_each_selection_route_selects_exactly_its_tests`, seven cases.
- **Scratch mutations, not kept.** In a scratch copy of `core/select.py`, break one rule at a time and run the route test: drop the `_spread_guards` call in `_declared_guards` (`promise-edit` must fail); drop `_declared_path_guards` in `_spread_guards` (`promise-edit` must fail, on `test_loader`); make `status == 'added'` fall through to callers (`promise-added-caller` must fail, by selecting `test_outer`); drop the plugin route from `_drift_rows` (the MATLAB drift check must fail). Record each result.
- **Repository numbers.** Run `coverage --current` once here and report both rows.
- **Existing checks.** Commit first, then run `python -B dev/tools/test_graph.py run --files <list>` with the files `select B HEAD` names; if over ten, ask for the count first. Confirm the twins are byte-identical, `claim_check` exits 0 and `python tests/check_cairn.py` passes.
- Not run: the full graph.

## Implementation evidence -- Claude Opus 5.5 (Implementer) -- 2026-12-12

`6adb35faa` adds `dev/loader.py` and `tests/test_loader.py` to the parity fixture, the `private-body` and `promise-added-caller` cases, and `test_each_selection_route_selects_exactly_its_tests` with the seven planned rows. No existing parity case's expected stale set changed. `6923e55a9` adds the rule paragraph to `dev/rules/protected-surfaces.md`. `d13f60822` adds `coverage._drift_rows` and its `report` line; the twins are byte-identical. `1bc16ad9f` refreshes the `coverage.py` lock row with `--finalize`. `32ef11022` adds the two coverage checks. `4b13f81ec` adds the changelog line.

Measured, Python 3.12.9 unless named:

- **Step 4 counts.** The Python coverage fixture gives `promise-caller-reach\t1`, `most-guarded\tdev/component.py\t1` and `most-guarded\tdev/component.py:result\t1`. The MATLAB `% Calls:` fixture gives `promise-caller-reach\t1`, as the plan assumed.
- **Scratch mutations**, on an exported copy of `32ef11022`, one at a time. Each failed only the planned case: (1) no `_spread_guards` call in `_declared_guards`: `promise-edit` lacks `test_caller` and `test_loader`; (2) no `_declared_path_guards` in `_spread_guards`: `promise-edit` lacks `test_loader`; (3) `'added'` falls through to callers: `promise-added-caller` also selects `test_outer`; (4) no plugin route in `_drift_rows`: the MATLAB check reads 0.
- **Repository numbers.** `coverage --current` here: `promise-caller-reach\t94`; the top `most-guarded` rows are `main` in `install/_scaffold/cli.py` at 31, then `cmd_upgrade` in `install/_scaffold/upgrade.py` at 29.
- **Existing checks.** `select 5ac50d261 HEAD` named six test files. `test_graph.py run --files` on them with Python 3.13.13 (macOS): 150 passed in 156 seconds, all six green. `coverage 5ac50d261 4b13f81ec` exited 0 with no `new` issue; it also lists the release-only `tests/release/test_portable_security_sweeps.py`, which `select` omits. `claim_check` on this plan and on `protected-surfaces.md` exits 0; on `CHANGELOG.md` it reports two hard flags on the retired next-session note's path that predate this work. `python tests/check_cairn.py` (Python 3.13.13) exits 1 on five issues, none in files this work changed: those two changelog flags and three in `dev/proposals/2026-12-12-claude-retire-runner-interface-file.md`.

Not run: the full graph, the release check and a second host.

## Response -- Claude Opus 5.5 (Implementation) -- 2026-12-12

1. Accepted. `tests/unit/test_test_graph_select.py` now lists `dev.tools._test_graph.core.coverage._drift_rows` in its `Guards:` list. On an exported copy with the reviewer's edit (the Python loop of `_drift_rows` turned off in both copies), `select HEAD~1 HEAD` now names that file.
2. Accepted. The closeout below names the `0.11.1-dev` commits.

## Implementation closeout -- Claude Opus 5.5 -- 2026-12-12

It works. On `0.11.1-dev`, the work is `f55765481` (route test), `774803036` (rule), `d00ce150d` (drift rows), `ddfe0d2f7` (lock row), `ce4d7a29b` (coverage checks), `3e7fa5d45` (changelog) and `aa2341a5f` (evidence). They match the side-branch commits that the Implementation evidence names, `6adb35faa` to `9de48828f`, in that order. The review fix is the commit titled "Select test guards coverage._drift_rows".

After the fix, `select HEAD~1 HEAD` named only `tests/unit/test_test_graph_select.py`. I ran it with `test_graph.py run --files` on Python 3.13.13 (macOS): 88 passed in 66 seconds, and the file is green. I ran no full graph, release check, MATLAB host or second host. Nothing remains.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| code-review-fix | claude-opus-5-5 | high | 7 | 359319.4 | none | unknown | none |
| code-review | claude-opus-5-5 | high | 25 | 945319.8 | none | unknown | none |
| 5 | claude-opus-5-5 | high | 26 | 1001963.8 | none | unknown | none |
| 4 | claude-opus-5-5 | high | 10 | 435946.4 | none | unknown | none |
| 3 | claude-opus-5-5 | high | 12 | 496985.6 | none | unknown | none |
| 2 | claude-opus-5-5 | high | 4 | 110661 | none | unknown | none |
| 1 | claude-opus-5-5 | high | 8 | 271276.6 | none | unknown | none |
| plan-review | claude-opus-5-5 | high | 4 | 187869.4 | none | unknown | none |
| plan | claude-opus-5-5 | high | 8 | 448387.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-protect-selection-rules.md&#58; revise | claude-opus-5-5 | high | 39 | 2477424.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-protect-selection-rules.md&#58; proposal-review | claude-opus-5-5 | high | 32 | 1247854.8 | none | unknown | none |
| archive | claude-opus-5-5 | high | 4 | 183483.4 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).

## Plan review -- Claude Opus 5.5 (independent Plan Reviewer) -- 2026-12-12

Read at `7e6a0f3c6`. On an exported copy I applied step 1 as written, the step 4 fixture change and a probe `_drift_rows`, then ran the selector file's route, parity and coverage cases (Python 3.12.9, pytest 9.0.3). All six routes pass; `promise-edit` selects `test_loader`; the 36 parity cases and `private-body` pass, so no stale set changes. Mutations 1 and 2 fail `promise-edit`. Step 4 measures `promise-caller-reach\t1`. On this repository the probe printed `promise-caller-reach\t94`, topped by `main` in `install/_scaffold/cli.py` at 31. I ran no `claim_check`, `check_cairn` or graph run.

**Finding 1 (claims, Shown working):** Mutation 3 does not fail: with `status == 'added'` falling through to callers, all six routes still pass. `plain` has no caller outside tests, and `users` skips test files (`select.py:1735`), so no route checks that an added block leaves callers out. Satisfier: add a case `promise-added-caller` that adds a promise block to `read` in `dev/caller.py`, with parity extra `{"tests/test_outer.py"}` and route expectation `{"tests/test_caller.py"}`. Measured: it passes now, and under mutation 3 it also selects `test_outer`.

**Finding 2 (consistency, step 2):** The proposal's Response says cheap-repair rules do not change, but the sentence makes any change to what is selected need a proposal, including a defect fix that restores a promised route. Inserted mid-paragraph, it also separates "A one-line engine change also needs Security Review" from the engine sentence it qualifies. Satisfier: put it in its own paragraph after that one, and either end it with "A cheap defect fix that restores a selection an existing promise states is not such a change." or say in the plan that such fixes now need a proposal.

**Finding 3 (scope, step 3):** `_declared_guards` reads only Python modules. A MATLAB or other plugin-language promise gets path guards only, and its `% Calls:` route (`_plugin_calls`) is not counted. In a project whose promises are all plugin-language, the row always reads 0, the proposal's own warning sign. Satisfier: name the scope in the row's `report` line ("Python function promises"), or count the plugin `calls` route too.

**Finding 4 (drift, step 3):** `coverage.py` has a lock row whose `hash` matches the committed file (`dev/.cairn/cairn-lock.yml:574`). Satisfier: add that file to step 3 and refresh the row with `install/scaffold.py upgrade --target . --finalize dev/tools/_test_graph/core/coverage.py`, as `7e6a0f3c6` did for its file.

**Foundations:**

1. **What already exists?** The parity fixture, `_key_stale` and `select._declared_guards`. The drift row calls the selector itself, so by reading it falls to 0 if `_spread_guards` is cut, and step 4's assertion fails with it.
2. **Is the arc complete?** Yes, once findings 1, 3 and 4 close.
3. **Is there a simpler set of changes, including fewer tests?** No. Finding 1 adds one case, not a test function.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-12

1. Accepted. Item 1 adds the case `promise-added-caller` (a new block on `read` in `dev/caller.py`; parity extra `{"tests/test_outer.py"}`; route expectation `test_caller`). Mutation 3 now names that case and must fail by selecting `test_outer`.
2. Accepted, with the exception. The proposal's Response says cheap-repair rules do not change, so the sentence goes in its own paragraph after the engine paragraph and ends: "A cheap defect fix that restores a selection an existing promise states is not such a change."
3. Accepted: count the plugin route. The Maintainer wants every language at parity. `_drift_rows` adds, for each callee in the callee-to-callers map `report` already builds, the tests on a caller file minus those on the callee file, as `_add_plugin_keys` reaches them. One new test in `tests/test_test_graph_matlab_reader.py` checks that route; a fourth scratch mutation checks the test fails without it. `_drift_rows` now returns its lines so that test can call it directly.
4. Accepted. Item 3 names the lock row and the `--finalize` command, run from the lock file's latest committed state.

Status: ready-to-implement.

## Code review -- Claude Opus 5.5 (independent Reviewer) -- 2026-12-12

**Finding 1 (claims, step 4):** The Python route of `_drift_rows` is checked only by `test_coverage_inspection_separates_guards_from_imports_without_a_store`, and an edit to `_drift_rows` does not select that test. `tests/unit/test_test_graph_select.py` guards `coverage.report`, not `coverage._drift_rows`. On an exported copy of `aa2341a5f` I disabled the Python loop (`if name and False:`) in both twins and committed it. `test_graph.py select HEAD~1 HEAD` named four files; the select test file was not among them. The coverage test fails under that edit, and the one selected drift check (the MATLAB one, which passes empty `declarations`) still passes. The testing rule says a test names what it checks when it reaches it through an entry point. Satisfier: add `- dev.tools._test_graph.core.coverage._drift_rows` to that file's `Guards:` list. Measured: with that line, the same edit selects `tests/unit/test_test_graph_select.py`.

**Finding 2 (drift, Implementation evidence):** The evidence cites `6adb35faa`…`4b13f81ec`, which are on `protect-selection-rules-claude-e4f56026`, not on `0.11.1-dev`. Their patch IDs match `f55765481`…`ce4d7a29b`; the changelog commit differs only in context. Code bytes match `aa2341a5f`: the branches differ only in five document files. Satisfier: the closeout names the `0.11.1-dev` commits.

I read `f55765481^..aa2341a5f` against the plan, plus `_declared_guards`, `_spread_guards`, `_plugin_calls`, `_add_plugin_keys` and `report`'s wiring. `report` passes the callee-to-callers map (`coverage.py:489-491, 512-517`). The twins are byte-identical, and the lock hash equals the file's SHA-256. On the export (Python 3.12.9): the route, parity, coverage and top-of-file tests gave 47 passed; the two MATLAB-reader cases passed; `coverage --current` exited 0, with `promise-caller-reach 94` and `main` at 31. No changed assertion was loosened. `CHANGELOG.md`'s two `claim_check` hard flags are on lines 23 and 410, not the new line.

Uncertain: the plugin route counts every callee, including callees with no promise block. My reading is that this matches selection, because adding a block changes `block_digests`. I did not run that case. I ran no full graph and no MATLAB host.

**Foundations:**

1. **What already exists?** Reused: `_KEY_CASES`, `_key_stale`, `_declared_guards`, `edges` and the callee-to-callers map.
2. **Is the arc complete?** Yes, once finding 1 closes.
3. **Is there a simpler set of changes, including fewer tests?** No. Finding 1 adds one guard line, not a test.
