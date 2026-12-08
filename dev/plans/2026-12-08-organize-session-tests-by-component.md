# Plan: Organize the session.py tests by component

**Source proposal**: dev/proposals/archive/2026-12-07-claude-split-session-tests.md
**Status**: ready-to-implement
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Build summary

The tests that exercise `session.py` are regrouped into one test file per component of `_session/` (plus a launcher file), moved unchanged, with their `Guards:` lists and every other path that names them repointed.

## What exists

Measured 2026-12-08 at `29bc00b0f` with `ast` and `grep`; nothing run. Counts are rough (a test counts for a component when its source names one of that component's top-level names); step 1 replaces them with a call-based table.

- **The proposal's counts are stale.** It counted 535 tests in 28 files that mention `session.py`. Today 38 files mention it, but most only load or name it (`test_board.py`, `test_security_stack.py`, `test_test_graph_port.py` and similar: no test in them names a component). The files that are about the session tool are the nine `tests/test_session_*.py` files (about 131 tests, including the new `test_session_split.py`), `tests/security/test_git_interpreter_binding_portable.py` (11) and the ten `test_session_start_*` tests in `tests/test_skills_self_heal.py`. That is the scope; step 1 fixes the list and the count.
- **Many tests go through the command, not a component.** For example 16 of 18 tests in `test_session_routines.py` name no component. These are whole-command tests and belong in `test_session_launcher.py`. The proposal's signal (over 10 percent of the tests in the launcher file) will probably fire. Step 1 reports the share and stops there for the Maintainer if it does, since it may mean the component boundary is fine and the signal's number was a guess.
- **The manifest audit changed the premise.** `tests/security_manifest.py` now holds only `SECURITY_FAMILY`, file by file; platform-only tests carry a `native` mark in their own source. No test ids are pinned, so no id rewrite is needed. What can lose a protection in a move: a test leaving a `SECURITY_FAMILY` file (`test_security_leaf.py`, `test_skills_security.py`, `test_security_check.py` and `test_security_lint.py` mention session), and a `native` mark dropped or changed (`test_session_failsafe.py` and `test_session_binding_gate_and_printing_hold.py` carry them).
- **Other places name the files.** `pyproject.toml` lists `test_session_start_drain_rules`, `test_session_writes_contained`, `test_session_binding_*`, `test_session_failsafe` and `test_session_*` in lists step 1 reads before touching. `tests/graph_accepted.txt` keeps two `win32` rows keyed by file name. `tests/test_session_kernel.py` is cited by name in `_session/shared.py` and in `dev/release/consumer.md` (dated history rows, left as written).
- **A helper already exists.** `tests/_session_tree.py` builds the scratch project that session tests use; `tests/conftest.py` holds the shared fixtures. A shared support file is only added if two new files need a fixture that lives in an old test file.
- **Existing known failure.** `test_session_routines.py::test_handoff_prunes_the_intent_surface` was recorded as failing at `d6be0ce61`. It moves unchanged and is not fixed here.

## The work

Every step is its own commit by explicit path. Test bodies, decorators, parametrization and fixtures are cut and pasted; no rewrite.

1. **Sort, move nothing.** With `ast`, list every test function and fixture in the scope files, with file, name, source text, decorators and fixtures named, and save that record outside the repo. Assign each test to a component by the functions it calls through the launcher (a call graph, not a name match). Table columns: old file and name, new file and name, reason, and a mark for "in a `SECURITY_FAMILY` file" and "carries a `native` mark". Tests in a `SECURITY_FAMILY` file stay in it and only get new `Guards:`; a test carrying a `native` mark moves with the mark. Count the new files and the launcher's share. Read `pyproject.toml`'s `test_session_*` lists and say what each does.
2. **Move, one commit per new file** (a fixture two new files share goes to `tests/session_support.py`) named `test_session_<component>.py` (and `test_session_launcher.py`), emptied old files deleted. `tests/graph_accepted.txt` rows and the `pyproject.toml` names follow the same commit that moves the file they name.
3. **Repoint guards, same commits.** Each new file's `Guards:` names its component file in `_session/` (a function before its file), plus the installed twin under `dev/tools/_session/` where the test reads it, and installer files the test still runs. `session.py` stays only where the test loads the launcher. `Whole-file guard reasons:` follow. Files that only mention `session.py` get a guard edit only. The twin byte comparison stays in one file.
4. **Docs.** `tests/README.md` and `dev/modules/` pages that name a moved file, found by search with a known-positive check first. `_session/shared.py`'s comment naming `test_session_kernel.py` is a code comment in a protected folder: edit it by exact replacement in its template copy and copy to `dev/tools/_session/` in the same commit, or leave it and say so.
5. **Checks, once.** (a) After the last move, the `ast` record maps through the table: same number of tests and fixtures, none dropped or duplicated, each function's source text (decorators included) equal. A changed `native` mark, host or `variants` would show here and is a cut that stops the plan for a Security Review. (b) `python -B dev/tools/test_graph.py select`, read-only, for an edit in each component file: it names that component's test file and not all of them. (c) `test_graph.py coverage --current` shows no new missing guard reason. (d) `python dev/release/check_release_test_members.py` read-only, if it reads source marks without running tests; otherwise skip it and say so. (e) One recorded run of the new files through the graph runner with `/Users/kendal30/conda_envs/cairn/bin/python`. It is more than ten files, so show the Maintainer host, file count and time first, and fold it into the one batch run that already waits on Step 3 (the split plan's archive run) rather than a second run.

Proposed paths:
- `tests/session_support.py`

Doctrine surface: none (no rule text changes). Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Scope check

The same as the accepted proposal and its Decision (standard tier, full regroup). Differences, none dropping scope: the scope list comes from today's tree, not the stale 535; the manifest edit is gone because the audit removed the pinned ids, replaced by the `native` mark and `SECURITY_FAMILY` checks; two paths the proposal did not name (`graph_accepted.txt`, `pyproject.toml`) are repointed. The Meter's tests are not here.

## Shown working

- Step 5(a): the before and after record of tests and fixtures matches, source text equal.
- Step 5(b): a component edit selects its own test file.
- Step 5(c): no new missing-guard row.
- Step 5(e): the moved files pass in the recorded run, or fail only where `test_handoff_prunes_the_intent_surface` already did.
- Prose gates on edited Markdown: `python dev/tools/claim_check.py`, `python dev/tools/link_check.py`, `python tests/check_cairn.py`.

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

Scope matches the accepted proposal (standard tier, full regroup), and the scope list is right. I re-measured: the nine `tests/test_session_*.py` files hold 131 tests (20, 24, 19, 3, 9, 18, 17, 1, 20), `test_git_interpreter_binding_portable.py` holds 11, `test_skills_self_heal.py` has 10 `test_session_start*` tests, `_session/` has ten component files, `tests/session_support.py` does not exist, and `native` marks sit in the two files the plan names. I ran no tests. Findings (four, none changes scope):

1. **The `pyproject.toml` roster tiers can lose a protection, and the plan does not say so.** The `security` tier lists `test_session_writes_contained`, `test_session_binding_*` and `test_session_failsafe` by name (lines 102 to 108); `test_session_start_drain_rules` sits in the `contract` tier (line 71); `test_session_*` is in the `integration` tier (line 186). A new `test_session_<component>.py` that holds tests from a security-tier file but is not listed in `security` silently runs as integration. Step 2 says only that the names "follow". Fix: add a tier column to the step 1 table; a new file takes a tier only if all its tests came from files of that one tier (otherwise split it, or record the Maintainer's call); step 5(a) also checks that each moved test's tier is the one it had.
2. **Step 4 misses a second citation and gives the wrong copy folder.** `test_session_kernel.py` is cited in `templates/skills/_lib/_session/shared.py:66` (its comment already names a stale old test path) and in `_session/encoder.py:45`, in both the template and `dev/tools/_session/` copies. The template copy is under `templates/skills/_lib/_session/`, not `team-gated`. Fix: name both files and both copies in step 4, edited by exact replacement in one commit, with the twin byte comparison still passing.
3. **Step 5(c) has no baseline.** `test_graph.py coverage --current` already prints rows today (for example `guard-coverage templates/skills/_lib/session.py:main broader-folder-guard`), so "no new missing guard reason" cannot be judged at the end alone. Fix: step 1 saves this output outside the repo, and 5(c) compares against it.
4. **Step 5(d) can be answered now.** `dev/release/check_release_test_members.py` reads `native` marks by `ast` and never runs tests, but it compares them with a fresh pytest JUnit report, which only the step 5(e) run produces. Fix: run it after 5(e) on that report, or skip it and say so. Also name the one file that keeps the twin byte comparison (step 3 says only "one file").

**Foundations** (one line each):

1. **What already exists?** The plan reuses `tests/_session_tree.py`, `conftest.py`, the `SECURITY_FAMILY` list and `native` marks; a new `session_support.py` is added only on a measured shared need, which is the right test.
2. **Is the arc complete?** Guards, `graph_accepted.txt`, `pyproject.toml` names, docs and code comments are named; the roster tiers (finding 1) and the `encoder.py` citation (finding 2) are the gaps.
3. **Is there a simpler set of changes?** No; the one-commit-per-file move with an `ast` before-and-after match is already the cheapest way to prove nothing changed.

Not run: any test, `test_graph.py select`, or the release member check; these are the plan's own checks.

Disposition: findings 1 to 4 are for the plan author to fold in; the plan goes to `revising-plan`.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
