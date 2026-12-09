# Plan: Organize the session.py tests by component

**Source proposal**: dev/proposals/archive/2026-12-07-claude-split-session-tests.md
**Status**: archived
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

Doctrine surface: none (no rule text changes). Routing per [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md).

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

## Maintainer decisions

- 2026-12-08, after step 1 found about half the tests name no component: "Go ahead with that shape" (a launcher file holding about half the tests plus the six component files). Recorded verbatim.
- Tier rule (review finding 1), applied by the existing roster rules: a new file takes the `security` tier only if every test in it came from a `security`-tier file. Component files `interpreter`, `handoff`, `lock`, `contained`, `skill_copies` and the whole-command file `launcher_security` are listed in `security`; `encoder` and `launcher` fall under `test_session_*` (integration). `tests/test_session_start_drain_rules.py` (contract tier) is untouched.

## Shape as built

Measured with `ast` before and after (record kept outside the repo). Collected test ids for the six old files and their new homes are identical (188 of 188).

- New files: `test_session_interpreter` (38 tests), `test_session_launcher_security` (19), `test_session_launcher` (18), `test_session_handoff` (10), `test_session_lock` (9), `test_session_encoder` (7), `test_session_contained` (6), `test_session_skill_copies` (1), plus `tests/session_support.py` (the `repo` fixture, `_git` and the stand-in helpers that `lock`, `contained` and `launcher_security` share). Emptied and deleted: `test_session_binding_gate_and_printing_hold.py`, `test_session_binding_untracked.py`, `test_session_failsafe.py`, `test_session_writes_contained.py`, `test_session_routines.py`.
- Left where they are, each already one subject: `test_session_split.py` (launcher and package loading, claimed by the split plan), `test_session_first_session.py`, `test_session_start_drain_rules.py`, `tests/security/test_git_interpreter_binding_portable.py` and the ten `test_session_start*` tests in `tests/test_skills_self_heal.py`. `test_session_kernel.py` keeps the twin byte comparison and the git route test; its three encoder classes moved to `test_session_encoder.py`, and its guards and reasons follow.
- Two kinds of text changes in moved code, nothing else: a skip for Windows that the old binding files set for the whole module is now a decorator on the eight tests that came from the gate file (the other tests in their new files never had it); and the files that merge tests from several old files carry one `_load` (and one `pytestmark`) taken from the first source, where the old copies differed only in a module-name string or a reason text. Two helpers of the same name (`_git` in the gate and untracked files, `_fresh_warning_state` in both) kept one copy or took a suffix (`_fresh_warning_state_gate`); the unused `lm_repo` fixture of the routines file was dropped.
- The first moves missed autouse fixtures (no test names them); the commit "carry the autouse fixtures" adds them.
- `tests/graph_accepted.txt`: the two `win32` rows became one row for `test_session_interpreter.py`. The gate tests in `test_session_handoff.py` and `test_session_launcher_security.py` skip on Windows by decorator and carry `native` marks; no row was added for those files.
- Review finding 2: the comments in `_session/shared.py` and `_session/encoder.py`, in the template folder and the `dev/tools/_session/` twin, now name `tests/test_session_encoder.py` (twin bytes still match). Finding 3: baseline saved before the first move; `coverage --current` shows no new missing guard row, and the `dev/tools/_session/` files for `encoder`, `lock`, `contained`, `handoff` and `skill_copies` now have a file-level guard where they had none.
- Step 5(b) done: a one-line edit in each of the ten `_session/` component files selects that component's test file (where it has one) plus `test_session_launcher.py` and `test_session_launcher_security.py`, never every file.
- Not run, by order: every test file. Step 5(d) waits for the step 5(e) report (review finding 4). Files for the batch run: the eight new files, `tests/test_session_kernel.py`, and `tests/session_support.py` through them.

## Code review -- Claude (Code reviewer) -- 2026-12-08

I ran no test file. I did not use the implementer's saved record; I re-parsed the old files at `f9dc0c872^` and the new files at `3b7dd6584` with `ast` (functions, methods and fixtures, source text compared after `ast.unparse`). Findings (two, neither blocks the batch run):

1. **Moved tests are equal, except for one deliberate change.** 177 named units before, 177 after; every `test_*` body and decorator list is identical except eight tests from the old gate file, which gain `@pytest.mark.skipif(os.name == 'nt', ...)` as the plan's "Shape as built" says (five in `test_session_handoff.py`, three in `test_session_launcher_security.py`). The per-test `native` marks are unchanged. Helpers that were merged (`_load`, `_git`, `_bind`, `_repo`, `_binding_path`, `_fresh_warning_state`) differ only in the ways the plan states, plus `_binding_path` in `test_session_launcher_security.py` now being the failsafe version while the kernel's copy (unused after the encoder move) was dropped. `lm_repo` dropped as stated. What could now pass that failed before: nothing found; the skips match the old module-level skip for exactly those tests.
2. **Windows skips of the eight gate-origin tests have no `graph_accepted.txt` row, and nothing here shows whether they need one.** The old `win32` rows covered whole files; the new row covers only `test_session_interpreter.py`. The eight tests now skip on `win32` inside `test_session_handoff.py` and `test_session_launcher_security.py`, with `native("posix")` marks. If the release's accepted-skip check reads `graph_accepted.txt` rather than the `native` mark, those two files report an unaccepted skip on Windows. Closes it: the Windows certification run, or `check_release_test_members.py` after Step 5(e), which I did not run; if it complains, add one row per file.

Checked and fine: tiers (every `security`-listed new file's tests came only from old `security`-tier files; `launcher` and `encoder` came only from integration-tier files; `test_session_start_drain_rules` untouched); `pyproject.toml` patterns name the six security files and drop the old names; no live reference to a deleted file remains outside dated history and archived plans; `pyflakes` shows no undefined name in the nine files or `session_support.py` (unused-import notes are fixture imports and carried over); the Guards lists name the component file and its `dev/tools/_session/` twin where the test reads it, and the twin comparison stays in `test_session_kernel.py`; the `shared.py`/`encoder.py` comment edits are in both copies.

Not run: any test, `test_graph.py select` or `coverage --current` (I trust the implementer's report for 5(b) and 5(c)), `check_release_test_members.py`. Remaining uncertainty is runtime: fixture lookup after the `session_support` import and the autouse carry-over only show in the batch run.

## Implementation closeout -- Claude (Implementer) -- 2026-12-08

Code review findings: (1) no change: the reviewer's own re-parse confirms the moved tests are equal except the eight Windows-skip decorators the plan names. (2) no change now, kept by design: a `graph_accepted.txt` row for `test_session_handoff.py` or `test_session_launcher_security.py` would accept every failure in those files on Windows, far more than the eight skips; the eight tests carry `native("posix")` marks. If the Windows certification run or `check_release_test_members.py` reports an unaccepted skip for either file, add the row then.

`tests/check_cairn.py` flagged citations of deleted test files in two dated records: the certification-evidence README (a 2026-11-22 run row) and the split plan (a test id at `d6be0ce61`). Both describe what existed then, so they stay as written, each with a file-level `claim-check-allow` line for that one path. The live citations in `dev/measurement/architecture_review.md` were repointed earlier.

No test file was run (Maintainer order, 2026-12-08).

Remaining: run `tests/test_session_interpreter.py`, `test_session_launcher_security.py`, `test_session_launcher.py`, `test_session_handoff.py`, `test_session_lock.py`, `test_session_encoder.py`, `test_session_contained.py`, `test_session_skill_copies.py` and `test_session_kernel.py` through the graph runner, then `check_release_test_members.py` on that report. Home: the test batch run after Step 3 of the split plan (Maintainer order, 2026-12-08).

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. This closes every Remaining line above that waits on the batch run; no test was run for the archive.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 10885 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | claude-opus-5-5 | high | 9 | 407257.6 | none | unknown |
| 1 | claude-sonnet-5-5 | medium | 98 | 2946660.3 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 14 | 315375.5 | none | unknown |
| code review | claude-opus-5-5 | high | 5 | 247023 | none | unknown |
| implement | claude-opus-5-5 | high | 2 | 78835.2 | none | unknown |
| implementation | claude-opus-5-5 | high | 3 | 262393.4 | none | unknown |
| implementation | claude-sonnet-5-5 | medium | 3 | 90093.2 | none | unknown |
| plan-review | claude-sonnet-5-5 | medium | 5 | 84461.4 | none | unknown |
| plan review | claude-opus-5-5 | high | 3 | 264918.6 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 10 | 209344.4 | none | unknown |
| plan authoring | claude-sonnet-5-5 | medium | 11 | 209919.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-split-session-tests.md&#58; plan authoring | claude-opus-5-5 | high | 3 | 250338.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-split-session-tests.md&#58; plan authoring | claude-sonnet-5-5 | medium | 8 | 220757.5 | none | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
