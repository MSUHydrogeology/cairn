# Whole-graph runs need approval only above the routine file limit

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: required(Internal)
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
