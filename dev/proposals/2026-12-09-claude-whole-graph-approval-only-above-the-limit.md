# Whole-graph runs need approval only above the routine file limit

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

A test-graph run that covers every test file needs the Maintainer's approval only when it has more files than the routine limit (`ROUTINE_RUN_FILE_THRESHOLD`, 10 by default), the same limit a named run already uses. A small project, such as a five-file reference copy, then runs its whole graph without `--maintainer-approved`. One variable governs both cases, so changing it to 20 changes both.

## Context

The Maintainer's words, verbatim: "Please modify the test graph to only require approval about the 10 (use the same variable so we could change it to 20 or something later)".

Today `_needs_approval` and `_scope_refusal` in `dev/tools/_graph/core/store.py` (lines 2711 to 2735) ask for approval in two cases: the run has more files than the limit, or the run covers every applicable file (`_whole_graph`). The second case ignores size. A five-file reference copy therefore needs `--maintainer-approved 5` for every full test. The limit itself is read once, at store.py line 3113, from `ROUTINE_RUN_FILE_THRESHOLD` (default 10). `templates/modules/default-on/_graph/core/store.py` is a byte twin.

## Proposal

In `store.py` and its `templates/modules/default-on/_graph/core/store.py` twin:

1. `_needs_approval` returns `len(launches) > limit`, with no whole-graph term.
2. `_scope_refusal` drops the `whole_graph and approved is None` refusal. The remaining refusal (`count > limit` without an approval) still stands. Its exemption keeps working: an approved run over the limit may be a named run or a whole-graph run.
3. A stated `--maintainer-approved N` must still equal the run's count whenever it is given (unchanged). Giving one on a small whole-graph run stays allowed.

Checked and left alone:

* **`--full`.** It goes through the same two functions, so it follows the new rule. Its other behaviour (no pass record used, no canary) does not change.
* **Certification.** `graph_release.py` line 428 reads `BROAD_RUN_FILE_THRESHOLD`, a separate variable for broad release runs. It does not call `_needs_approval`, so it is untouched.
* **Resume and spread batches.** A later batch is checked with `_needs_approval` against the approved count. With the new rule a small whole-graph run has no approval and no count to outgrow, and the batch stays within the limit or is refused as a named run is.

What could go wrong: the Maintainer's check on a whole-graph run disappears for projects at or under the limit. That is the requested outcome; the cost of such a run is bounded by the limit the Maintainer sets. The limit is also a project-set variable, so raising it raises the unapproved size for named and whole-graph runs together.

Cost to keep: lower, since two special cases become one.

## Rationale

The whole-graph rule exists to stop a large, slow run starting unasked. File count is the measure the routine limit already uses for named runs. Using one variable for both removes a second rule that has no size behind it.

## Alternatives considered

* **Keep the rule.** Every full test in a small project needs approval, which is the burden the Maintainer is removing.
* **A separate whole-graph limit.** The Maintainer asked for one variable.

## Documentation / doctrine surface

Descriptive and rule prose that states the whole-graph rule, each edited by exact replacement:

* `docs/testing.md` line 88 ("The first run, which covers every test, is one of these").
* `dev/rules/testing.md` line 9 and its twin `templates/core/dev/rules/testing.md` lines 33 to 35.
* `dev/modules/test-graph.md` lines 55 to 56 and its twin `templates/modules/default-on/test-graph.md`; the section at line 218 ("Running the whole graph on another host") is read for the same wording.
* `tests/README.md`, "approve a larger run", read for the same wording.

Routing follows `dev/DOCUMENTATION_PLAN.md`: rules in `dev/rules/`, description in `docs/` and the module page. The doctrine under `docs/methodology/` is not touched. The graph engine is a protected surface (`dev/rules/protected-surfaces.md`), so the plan carries Internal plan review.

## Evidence / verification plan

Not yet measured; this is a design. The plan will name:

* Tests that assert the old rule, to be changed to the new one in `tests/test_test_graph_port.py`: `test_preview_is_read_only_and_whole_graph_requires_current_approval` (a five-file whole run now needs no approval, so it needs a case above the limit or a lowered limit) and the `--full` test near line 2659 (a two-file graph, `requires --maintainer-approved 2`).
* New cases: a whole-graph run at the limit starts without approval; one above the limit is refused without approval and accepted with the exact count; changing `ROUTINE_RUN_FILE_THRESHOLD` moves both the named and the whole-graph boundary.
* Scoped graph runs of those tests only. The full suite and certification are not run here.
* No scientific result is touched.

## Signals the change is wrong

A whole-graph run above the limit starts without approval. A named run's behaviour changes. A change to `BROAD_RUN_FILE_THRESHOLD` alters run approval, or a change to `ROUTINE_RUN_FILE_THRESHOLD` fails to move the whole-graph boundary.

## Scope delta

None. Nothing the proposal opened with is dropped.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-09

**Verdict: ACCEPT at light, with two small wording items (F1, F2) to fold into the implementation.** The change is sound: it matches the Maintainer's words, uses the one existing variable, and removes a special case instead of adding one. I read `store.py` at `cf25d428c`; I ran nothing (no code changed yet, and the proposal says so).

What I checked:

* **Claims 1-3 hold against the code.** `_needs_approval` (store.py 2711) and `_scope_refusal` (2715-2735) are as described. `limit` comes from `ROUTINE_RUN_FILE_THRESHOLD` at 3113 and is passed to every caller (2755, 3127, 3203). Dropping `_whole_graph(...)` from `_needs_approval` and the `whole_graph and approved is None` branch leaves `count > limit` as the only refusal. The twin `templates/modules/default-on/_graph/core/store.py` is byte-identical (`cmp` exit 0), so one edit applied to both keeps them identical.
* **Certification is separate.** The proposal's `graph_release.py` claim is a design-level claim; the plan or code review should confirm it with one grep, since I did not open that file.
* **The `--full` test is correctly named.** `tests/test_test_graph_port.py` line 2659 asserts the old message for a two-file graph; it must change. The `--maintainer-approved 3` mismatch case just below it still holds (exact-count check is untouched).

Findings:

* **F1 (consistency; wrong message for a whole-graph run above the limit).** After the change, a whole-graph run of 12 files without approval falls to the `count > limit` message, which ends "...then use --maintainer-approved 12 with the named --files". A whole-graph run has no `--files`, so the advice is wrong for it (the old whole-graph message avoided this). Satisfier: in the implementation, make the `with the named --files` suffix apply only when `plan.named` is set; for a whole-graph run end at `--maintainer-approved {count}`. Add one assertion for the whole-graph-above-limit wording to the new test.
* **F2 (drift; hard-coded "ten").** Four of the listed prose sites say "More than ten ... or a whole-graph run" (`docs/testing.md` 88, `dev/rules/testing.md` 9, the twin at `templates/core/dev/rules/testing.md` 33-35, `dev/modules/test-graph.md` 55-56 and twin). The proposal's whole point is that the limit is a variable, so say "more than the routine limit (`ROUTINE_RUN_FILE_THRESHOLD`, 10 by default)" while removing the whole-graph clause. Satisfier: that exact wording in each of the five places. Also check `tests/README.md` lines 19 and 27 and `docs/testing.md` 89 ("The first run, which covers every test, is one of these"), which the proposal already lists for reading.
* **F3 (observation, no change needed).** `store.py` 3294 still calls `_whole_graph` to choose the resume hint ("after whole-graph approval"). That use stays correct, because it is reached only when a batch is refused, which now means the run is over the limit. Mention it in the plan's list of checked sites so the implementer does not delete `_whole_graph` as dead code; it is still used at 3294 and in the `_scope_refusal` exemption.

Not a finding, said for the record: dropping the whole-graph check lowers a Maintainer gate. That is the requested outcome and the proposal states the cost plainly. It adds no new refusal and takes in no outside input, so the light tier is right and the test graph is not a high-risk surface by `Review rules`.

Open questions for the Maintainer: none.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-09

**Tier**: light

**ACCEPTED** as written at `cf25d428c`, with the review's two wording items (`ddd676b46`, F1 and F2) made during implementation; this proposal is the implementation record. (Scribe's correction: the Plan review line first read `required(Internal)`; a light proposal has no plan, so it now reads `not required(no plan: light tier)`.) The Maintainer's words, verbatim:

> "Yes, accept it as written"

## Implementation verification -- Claude Sonnet 5.5 -- 2026-12-09

Implemented in `26271196c` and `6661c07f4`.

* **Code.** `_needs_approval` is now `len(launches) > limit`; the whole-graph refusal is gone from `_scope_refusal`; the "with the named --files" suffix shows only for named runs (F1). `store.py` and its `templates/` twin were edited alike. `_whole_graph` stays: the resume hint and the approved-run exemption still use it (F3).
* **Docs (F2).** `docs/testing.md`, `dev/rules/testing.md` and its twin, `dev/modules/test-graph.md` and its twin, and `tests/README.md` now name `ROUTINE_RUN_FILE_THRESHOLD` (10 by default) and drop the whole-graph clause. `claim_check.py` returned 0 on each.
* **Tests** (`tests/test_test_graph_port.py`). The preview test now covers a whole graph at the limit (no approval), over the limit (refused, no "named --files"), and a moved limit (10, 5 and 4); a named run still shows "named --files". The `--full` test now expects the routine-limit message. The named-resume test sets a one-file limit, since its five-file run no longer needs approval by itself.
* **Run.** `test_graph.py run --files tests/test_test_graph_port.py` with the `cairn` environment: 166 passed. An earlier run had one failure (the resume test above), fixed in `6661c07f4`.
* **Certification untouched.** `git grep` for `_needs_approval`, `_whole_graph` and `_scope_refusal` in `dev/tools/graph_release.py` finds nothing, and the file is unchanged since the Decision.
* **Not run.** Other test files, the full suite and certification. The graph reported `dev/modules/test-graph.md`, `dev/rules/testing.md`, `docs/testing.md` and `tests/README.md` as unguarded by any test (prose only).
