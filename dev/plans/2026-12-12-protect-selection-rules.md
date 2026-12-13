# Plan: Protect the selection rules from quiet change

**Source proposal**: dev/proposals/archive/2026-12-12-claude-protect-selection-rules.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

A route test checks exactly which tests each selection route picks, a rule in `protected-surfaces.md` makes changing those picks need a proposal and a Maintainer Decision, and `coverage --current` prints two drift rows.

<!-- claim-check-allow: dev/component.py, dev/loader.py, dev/caller.py, tests/test_loader.py -->

The paths `dev/component.py`, `dev/loader.py`, `dev/caller.py` and the `tests/test_*.py` names below are files of the selector tests' fixtures, not of this repository.

## What exists

Read at `7d0481b90`. `dev/tools/_test_graph/core/coverage.py` has a byte-identical copy under `templates/modules/default-on/_test_graph/core/`; edit the dev copy, copy it over, compare.

- **The parity fixture.** `tests/unit/test_test_graph_select.py` builds an in-memory tree in `_key_files()` and lists edits in `_KEY_CASES` (36 cases). `_key_stale(graph, config, edits)` returns what `select_tests` picks and which saved keys change. `test_select_picks_only_files_whose_key_changes` checks only that the two agree, so a change that narrows both passes.
- **Exact-selection tests that already exist.** `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` (same file) and `test_a_calls_edit_changes_its_promise_key` in `tests/test_test_graph_matlab_reader.py`.
- **Promise reach.** `select._declared_guards(index, path, name, status)` gives a function block's tests: its own guards, plus `_spread_guards` (direct callers' guards, counting their file and folder guards) unless `status` is `'added'`. So "selected only through a direct caller" is the `'changed'` set minus the `'added'` set.
- **Coverage inventory.** `coverage._inventory` prints the `--current` rows to `out`. `_index_guards` returns `edges`: `{(path, name): tests}`, where name `''` is a whole-file or folder guard. The `--current` check is `test_coverage_inspection_separates_guards_from_imports_without_a_store`.
- **Rule placement.** `dev/rules/protected-surfaces.md` opens with "Doctrine or scaffold-engine changes need a proposal." It has no shipped copy and no lock row.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `coverage._drift_rows(index, declarations, edges, out)` | Private, new. Prints the two drift rows; called once from `_inventory`. New because no helper counts across all promises; it reuses `select._declared_guards` and `edges`. |
| `test_each_selection_route_selects_exactly_its_tests` | New test, parametrized over `_ROUTES`. Reuses `_KEY_CASES` and `_key_stale`. |

## The work

Declare each step (`intent.py stage --plan dev/plans/2026-12-12-protect-selection-rules.md --step <n>`) and claim its files first.

1. **Route test** (`tests/unit/test_test_graph_select.py`).
   - Add to `_key_files()`: `dev/loader.py`, whose `load()` calls `importlib.util.spec_from_file_location("component", "component.py")`, runs the module and returns `module.result()`; and `tests/test_loader.py`, `_guarded("dev/loader.py")`.
   - Add the case `private-body` to `_KEY_CASES`: kind `body`, edit `_sub("dev/component.py", "return result() + 1", "return result() + 2")`, no extra stale tests, `mustSelect` False.
   - Add `_ROUTES = {case: expected selected paths}` and one parametrized test asserting `selected == expected`:

     | Case | Route | Expected |
     |---|---|---|
     | `owner-body` | code edit: guards naming the function or file | `test_target`, `test_facade` |
     | `private-body` | edit to an unguarded private helper | none |
     | `promise-edit` | promise change, one call deep, a literal-path caller and a caller's whole-file guard counting | `test_target`, `test_caller`, `test_facade`, `test_loader` |
     | `promise-added` | added block: own guards and tests with no list that reach it | `test_plain`, `test_importer` |
     | `module-block` | top-of-file block | `test_whole` |
     | `markdown-prose` | document edit | `test_prose` |

     All but `test_loader` were measured at `6b68eac7f`; the Proposal Reviewer measured `test_loader`. If adding the loader files changes another parity case's expected stale set, record it in the commit.
2. **Proposal rule** (`dev/rules/protected-surfaces.md`). After "Doctrine or scaffold-engine changes need a proposal.", insert:
   > A change to which tests a change selects needs a proposal and a Maintainer Decision. So does a change to an expected selection in `test_each_selection_route_selects_exactly_its_tests` or `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` (`tests/unit/test_test_graph_select.py`), or `test_a_calls_edit_changes_its_promise_key` (`tests/test_test_graph_matlab_reader.py`). Test tooling stays off the high-risk list.
3. **Drift rows** (`core/coverage.py` and its twin). `_drift_rows` prints, after the inventory rows:
   - `promise-caller-reach\t<n>`: the number of test files in the union, over every function promise unit in `declarations`, of `_declared_guards(..., 'changed')` minus `_declared_guards(..., 'added')`.
   - `most-guarded\t<owner>\t<n>`, up to 15 rows: keys of `edges` ranked by their own test count (a file key counts whole-file and folder guards; a function key counts guards that name it), ties by owner. Using `_explicit` would rank every function of a whole-guarded file equally, so it is not used.
   Add one line to `report`'s `Promises:` block naming the two rows as advisory.
4. **Coverage check.** In `test_coverage_inspection_separates_guards_from_imports_without_a_store`, change the fixture `dev/tools/_test_graph/core/select.py` so `load_config` imports and calls `dev.component.result`. Its folder guard (`test_broad_guard`, `dev/tools/`) then reaches `result` only through a caller. Assert `promise-caller-reach\t1` and the `most-guarded` row for `dev/component.py`. The count of 1 is assumed, not measured; record the measured value. No new test function.
5. **Close.** Add a `CHANGELOG.md` line, then hand off with `test_graph.py coverage B F`.

Doctrine surface: `dev/rules/protected-surfaces.md` only. No `AGENTS.md`, testing rule or module page change.

## Scope check

Same as the proposal, plus `CHANGELOG.md` and the coverage check in item 4, which the new `report` promise needs. One reading for review: the testing rule and module page list the `--current` rows only as "guard coverage" in general terms; I read the two rows as part of that and change neither, as the proposal says.

## Shown working

- **Route test, permanent.** `test_each_selection_route_selects_exactly_its_tests`, six cases.
- **Scratch mutations, not kept.** In a scratch copy of `core/select.py`, break one rule at a time and run the route test: drop the `_spread_guards` call in `_declared_guards` (`promise-edit` must fail); drop `_declared_path_guards` in `_spread_guards` (`promise-edit` must fail, on `test_loader`); make `status == 'added'` fall through to callers (`promise-added` must fail). Record each result.
- **Repository numbers.** Run `coverage --current` once here and report both rows.
- **Existing checks.** Commit first, then run `python -B dev/tools/test_graph.py run --files <list>` with the files `select B HEAD` names; if over ten, ask for the count first. Confirm the twins are byte-identical, `claim_check` exits 0 and `python tests/check_cairn.py` passes.
- Not run: the full graph.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
