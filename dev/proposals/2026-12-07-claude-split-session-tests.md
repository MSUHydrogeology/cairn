# Organize the session.py tests by component, after the split

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

After the `session.py` split is built and archived, Cairn regroups the tests that exercise `session.py` so each test file covers one of the split's ten components, moving tests unchanged (no rewrites), and repoints each file's `Guards:` list at the new component files. It is a second plan, queued behind the split and behind the audit of `tests/security_manifest.py`; the Meter's tests get the same treatment after the Meter rebuild, not here.

Proposed paths: `tests/session_support.py`, `tests/test_session_launcher.py`.

## Context

The Maintainer, 2026-12-07: "This would be a good time to take a look at the tests and make sure they are well organized as well"; "Those that call session.py. Reorganizing the tests could be a second proposal if you think it's warranted."; "I think a second proposal is a good idea. We'll do a similar thing for meter too."; "Write a proposal for the test split." Their constraint: the split needs its tests to stay still as evidence, so this follows it. The [split proposal](2026-12-07-claude-split-session-py.md) is accepted and gives the ten components (`encoder`, `shared`, `contained`, `interpreter`, `git_state`, `skill_copies`, `start`, `lock`, `handoff`, `end`).

Measured today, with `ast` and a text search, nothing run:

* 28 test files other than the manifest name `session.py` (29 with `tests/security_manifest.py`): 16,419 lines, 535 test functions. A parametrized test counts once here.
* Five files are named for it (`test_session_*.py`); the rest test other things that load it, such as `test_board.py` and the `test_skills_*.py` files.
* Components named per file (a function or class name appearing in the file: a rough reading, not a call trace): `test_session_binding_gate_and_printing_hold.py` 7, `test_session_writes_contained.py` 6, `test_session_first_session.py` 5; the rest one to three.
* `tests/security_manifest.py` pins 339 test ids in all, by `file::name`; 145 of them sit in nine of these files, 111 in the five `test_session_*` files.
* The graph keys a pass to the test file and re-selects it when a path in its `Guards:` list changes (`dev/rules/testing.md`). Today the session files guard the whole of `session.py`; once it is a launcher, those guards are wrong.

Assumed, not shown: the wide files sort cleanly by component; step 1 checks it.

## Proposal

One plan, after the split archives, in three kinds of step.

1. **Sort first, move nothing.** With `ast`, list every test function in the 12 files that are about `session.py` itself plus the five skill-copy tests, and assign each to a component by what it calls. The output is a table: old file and name, new file and name, reason. Tests that fit no single component (whole-command tests, or one that loads the launcher the way `board.py` does) go to `test_session_launcher.py`, a real eleventh home.
2. **Move by cut and paste.** One new test file per component, named `test_session_<component>.py`, one commit per file. Bodies, fixtures and parametrization are unchanged; a fixture two new files need moves to one `tests/session_support.py`. Emptied files are deleted. The files that only mention `session.py` stay; only their `Guards:` entries change.
3. **Repoint guards.** Each new file's `Guards:` list names its component file in `_session/` (a function before its file) and drops `session.py` unless the test loads the launcher; `Whole-file guard reasons:` follow. The installed-twin byte comparison stays in one file.

**Evidence the move lost nothing.** Before the first move, record the sorted list of test ids from `pytest --collect-only` per file. After the last move, the union of ids, mapped through the table, equals the record: same count (535, adjusted by any counted differently), no test dropped, none duplicated. This runs no test. The plan's graph runs go through the runner; about 17 new files each need a first recorded pass, so it asks the Maintainer before a run over ten files.

**The manifest.** Each moved test changes its `file::name` id, and `tests/security_manifest.py` pins ids by that name. The plan edits those ids from the same table, in the same commit as the move, and records old to new. It changes no list's meaning and no classification and proposes nothing about the manifest's design; that is the audit's job.

**How the audit changes the cost.** If the design stays, a mechanical rewrite of about 145 ids across nine files, in a protected file with its own review step. If the audit moves the pins to something a move does not change (by file or marker, say), the rewrite shrinks to near zero; if it removes pins, fewer ids move. The audit comes first and the plan is written after its result. If it is unfinished when the split archives, this work waits.

**Size.** About 17 test files created, up to 17 deleted or shrunk, 535 tests moved unedited, one manifest pass, no source change. **Risks:** a test silently uncollected (the collection record catches it); a guard naming the wrong file so a test never reselects (one read-only `test_graph.py select` check per component); a missing guard reason (`test_graph.py coverage --current`). **Cost to keep:** one test file per component.

## Rationale

Tests that follow the code's layout let a reviewer find a component's checks, let the graph select only what an edit touches, and point a failure at the part that broke. Doing it right after the split is cheaper than later, and gives the Meter a worked example.

## Alternatives considered

* **Do nothing.** The guards still need repointing after the split, so this is not free.
* **Repoint guards only, move no tests.** Cheapest and fixes selection, but the wide files stay wide. The fallback if the Maintainer wants less.
* **Move tests inside the split plan.** Rejected by the Maintainer's constraint.
* **Rewrite tests while moving.** Rejected: moves unchanged, as for the code.

## Documentation / doctrine surface

`tests/security_manifest.py` (ids only, via the audit's outcome); `Guards:` lists and promise blocks in the moved files; `tests/README.md` if it names a moved file; `dev/modules/` pages that cite a session test file, found by search in the plan. No rule changes. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured above; nothing run. The plan checks: (a) the collection record matches before and after; (b) per component, editing a function in that component file selects its test file (`select`, read-only); (c) the manifest's ids all resolve to a collected test (the manifest's own check, through the graph runner, after the Maintainer's yes on file count); (d) one run of the moved files through the graph, recorded. A test that exercises a result (none here: these are lifecycle tests) would need an independent expected value; this plan touches no scientific result.

## Signals the change is wrong

* The collection record differs after the moves.
* A component edit selects none of the new test files, or all of them.
* The audit changes the manifest's design in a way that makes the id table useless; the plan is rewritten against the audit's result.
* More than a handful of tests cannot be assigned to one component, which would mean the split's components, not the tests, are drawn wrong.

## Scope delta

**Scope delta**: preserved.

## Review -- Claude Sonnet 5.5 (Internal Proposal Reviewer, Medium) -- 2026-12-07

Reviewed commit: `f685534a7`. Read the whole body and checked its counts against the tree with `ls`, `grep` and a read of `dev/rules/protected-surfaces.md`; nothing was run.

1. **File counts disagree with the tree and with each other.** The text says "Five files are named for it (`test_session_*.py`)"; `ls tests/test_session_*.py` shows eight. Five of them carry manifest pins (55, 37, 2, 14 and 3 ids, 111 in all, which matches the proposal's 111), so "five" is the pinned files, not the named ones. Separately, ten components plus the launcher is eleven new files, yet Size says "About 17 test files created" and the Maintainer-yes sentence says "about 17 new files". Satisfier: state one count of named files (eight), and either derive 17 from the sort table or say it is an estimate that step 1 replaces with a count.
2. **The manifest edit is a protected-surface change with no review named.** `dev/rules/protected-surfaces.md` lists `security_manifest.py` as protected control machinery, and line 40 sends cuts to security-family files and native-only ids through a Security Review. The proposal is standard tier and says only "a protected file with its own review step" without naming it. A rename is not a cut, but the plan will rewrite about 145 ids across nine files, some of them security-family. Satisfier: add one sentence saying whether the rewrite needs a Security Review (the split it follows is heavy) or why a rename of an id, with the same test body, does not, and have the plan's step 1 table mark which moved tests are security-family.
3. **"Moved unchanged" is not checked beyond collection.** The evidence is that test ids match before and after. A cut-and-paste can still change a body or a fixture's scope and keep the id. Satisfier: add a check that each moved function's source text (from `ast`) is equal before and after, or say that this is not checked and rely on the diff review.
4. **The "whole-command tests" home is open ended.** The launcher file is named a real eleventh home, but the last "Signals" line says more than "a handful" unassigned means the components are wrong. A handful is not a number, and the launcher is a stated sink. Satisfier: give the threshold (for example, over 10 percent of the 535) so the signal can fire.
5. **Wording.** "Guards ... drops `session.py`" should say the installed twins and installer guards in the current lists (for example `install/_scaffold/install.py` in `test_session_writes_contained.py`) stay where the test still exercises them; the proposal says only component files change, and the twin comparison is the one exception it names.

No objection to scope, order or the tier. Items 1 and 2 should be closed before the plan is written; 3 to 5 are wording.
