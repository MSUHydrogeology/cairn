# Plan: Remove the old pytest shuffle exception

**Source proposal**: [Retire the quality gate’s exception to the pytest rule](../proposals/2026-12-16-codex-retire-pytest-shuffle-bypass.md)
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual c71c53c8a (Terra, 2026-12-16), plan security a9bbfb419 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md)

## Build summary

Keep the graph’s shuffle and remove the quality gate’s way around the plain pytest refusal.

## What exists

The graph plugin supplies its own shuffle and results options. The quality gate’s old subprocess sets a broad-run override, passes a separate seed, and records no result. The protected [pytest controls](../../tests/conftest.py) accept that seed as permission to run. The [scratch helper](../../tests/_graph_started.py) registers a results option only in temporary suites. These serve different purposes.

**Planned symbols.** The protected change adds none. The companion move reuses the gate’s existing public entries and private scan helpers. It uses the shared checkout resolver.

| Symbol | Job |
|---|---|
| Finding | Move. Describe the check, severity, source location, and message for one finding. |
| GateReport | Move. Collect findings for the requested checks. |
| GateReport.add | Move. Append the supplied findings. |
| GateReport.failed | Move. Report whether any finding failed a check. |
| GateReport.by_sub | Move. Group the findings by check. |
| run_gates | Move. Return structured findings from the requested static checks. Report document overlaps and omit listed callback names from unused definitions. |
| main | Move. Run both static checks by default. Return 2 for a bad root, 1 for a failing finding, and 0 otherwise. Keep one row per finding in machine output. |

## The work

1. **Static checks first.** Move the gate to `dev/release/` and the dated findings to `dev/measurement/`. Keep the checklists and their index entry in the published methodology. No rule changes there. Keep neutrality and redundancy by default and by name. Remove the pytest subprocess, seed and test directory options, and the unused similarity tuning options. Keep the comparison defaults. Convert the Python exception table to JSON beside the tool. Retain live callbacks and explain their use. Replace the old program and table guards. Drop the dedicated shuffle suite and its release-only entry. Keep command selection, report formatting, and failure checks on static inputs.
2. **Protected controls.** In `tests/conftest.py` drop the option registration and the old shuffle code. Keep the native marker call in the same collection wrapper before its yield. In `_refuse_plain_run` allow only the existing graph results option or collection only. Keep the existing hook ownership checks, release outcome checks, graph scope limits, and host rules. Update the affected promises and `tests/README.md`.
3. **Existing checks.** In `tests/test_broad_run_guard.py` keep the two-hook shadow test. Replace its obsolete option hook with `pytest_configure` and retain `pytest_sessionfinish`. Check both names and the refusal. Preserve the separate decorated collision and plain-run cases. In `tests/release/test_release_members_contract.py` drop the temporary option and its command argument together. Keep every omission, failure, and success assertion.
4. **Verify and close.** Perform the checks below, take one code review, resolve its findings, and archive. Keep the release paused.

## Scope check

Same as the accepted proposal. The heavy review covers the protected controls and test edits. No adopter change, scientific calculation, graph change, spot check, release run, tag, or publication.

## Shown working

Run the existing static commands on Cairn and on a disposable project with a planted neutrality failure and a live callback beside an unused definition. Check that the retired options are rejected. Check the Markdown changes with the prose tools and `check_cairn.py`.

Use a temporary suite with the real pytest controls and a test that leaves a marker. Collection alone must succeed. Adding the retired flag must produce an unrecognized argument error. A plain run must reach the graph-only refusal. None may leave a marker. Use the existing graph helper for a positive control on the temporary suite only. Check the separate graph shuffle by reading its runner and plugin. Inspect the XML fixture change against its assertions.

Run the graph selector and coverage report on the committed implementation. Use the selected ordinary files that directly check the changed controls and tool, including `test_broad_run_guard.py` and `test_native_marks_collection.py` where applicable. Rely on the normal graph launch for the positive run. A common setup change may make unrelated passes stale. Leave those and release-only files to the next authorized refresh.

### Evidence at c07a4f61b

I ran `python -B dev/tools/test_graph.py select 951b69ef7 c07a4f61b` and the matching `coverage` comparison. The selector listed 89 ordinary files. Coverage exited 1 for two new uncovered documents, the checklist and the decision log. The prose tools check them. Neither has a behavior to test by pinning its words. There were no incomplete comparisons or new unresolved code guards.

On Mac with Cairn Python 3.13.13, `python -B dev/tools/test_graph.py run --cross-platform -n 2 --files` on `test_verification_boundaries.py`, `test_broad_run_guard.py`, `test_native_marks_collection.py`, and `test_quality_gate_components.py` recorded four passes, 57 cases, no skips. The shared setup changed. The graph reports 132 stale files outside that run. The Maintainer stopped the cut. I ran no release-only check, spot check, or remote suite.

In a disposable directory I copied the real conftest and used one marker-writing test. With `python -B -m pytest tests -q -p no:cacheprovider`, `--collect-only` exited 0. Adding `--quality-gate-shuffle-seed=7` to collection exited 4 for an unrecognized option. The plain command exited 4 with the graph instruction. Only the scratch graph option helper allowed the body to run. The graph runner and plugin still use their own `--graph-shuffle-seed`.

The static command caught both planted problems and exempted the live callback. All six retired options and the old check name failed argument parsing. The static checks passed on Cairn, as did the 166-file roster, installer integrity, and prose checks. I compared all 19 dated rows with their originals. The public guide retains both checklists.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review outcomes

1. Usual review found no change needed.
2. Security review taken. Compare collection with and without the old flag, then check the plain-run refusal separately.

## Plan change -- Maintainer -- 2026-12-16

> Some of that consolidation_review.md was docs

> And strip the various unneeded flags

Keep the checklists in the guide. Drop the two comparison settings that only their own tests invoke, preserving the default comparison.

## Code review -- Sol -- 2026-12-16

Reviewed implementation `c07a4f61b` and the evidence at `e34d26e4a`.

1. The public [consolidation checklist](../../docs/methodology/consolidation-review.md) loses decision rules during the move. The parent revision limits use of the capability review in point releases and classifies an undemonstrated capability as a Layer 5 candidate rather than a Layer 3 promise. The new text says only to use the decisions for the next major release and to treat untried capabilities as candidates. The overlap checklist also loses the explicit recording category and destination for accepted repetition. The [moved log](../measurement/consolidation-review.md) still asks for dated rows, but the checklist tells a reviewer only to record a reason. Preserve the release scope and classification in the public checklist and keep the specific accepted overlap disposition in Cairn's log instructions.

Planned symbols checked: `Finding`, `GateReport`, `GateReport.add`, `GateReport.failed`, `GateReport.by_sub`, `run_gates`, `main`. Each carries its promises. The gate uses `tool_startup.repo_root` and retains the existing static scan entry points. No new public callable or cross-module private call appeared on the changed production path. The removed case-study-marker branch followed an earlier unconditional return for that directory, so the move retains that exemption and the misplaced-marker refusal.

I compared the two replaced hooks exercised by the broad-run test and checked that the separate decorated collision remains covered. The release member fixture drops its option and argument together and still generates the report for the same assertions. The recorded graph passes cover ordinary tests, including native host marks and the plain-execution refusal. The release-only fixtures were inspected by reading. I ran no permanent tests or release checks.
