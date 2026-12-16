# Plan: Remove the old pytest shuffle exception

**Source proposal**: [Retire the quality gate’s exception to the pytest rule](../../proposals/archive/2026-12-16-codex-retire-pytest-shuffle-bypass.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual c71c53c8a (Terra, 2026-12-16), plan security a9bbfb419 (Sol, 2026-12-16), code usual 8dfb8ce85 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Conventions](../../rules/conventions.md)

## Build summary

Keep the graph’s shuffle and remove the quality gate’s way around the plain pytest refusal.

## What exists

The graph plugin supplies its own shuffle and results options. The quality gate’s old subprocess sets a broad-run override, passes a separate seed, and records no result. The protected [pytest controls](../../../tests/conftest.py) accept that seed as permission to run. The [scratch helper](../../../tests/_graph_started.py) registers a results option only in temporary suites. These serve different purposes.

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

Project attribution on 2026-12-16 UTC was 55.0% (1,610 of 2,926 recorded replies assigned to a plan or proposal). Meter collection incomplete (source_too_large). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 54106.4 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 6 | 365038.4 | none | unknown | none |
| revising-code | gpt-6.3-astra | frontier | 15 | 1804588.4 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 5 | 41909.3 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 2 | 214164.4 | none | unknown | none |
| 4 | gpt-6.3-astra | frontier | 25 | 2563260.8 | 48.3 s | unknown | 4 |
| 3 | gpt-6.3-astra | frontier | 1 | 138438.4 | none | unknown | none |
| 2 | gpt-6.3-astra | frontier | 1 | 129868.4 | none | unknown | none |
| 1 | gpt-6.3-astra | frontier | 10 | 1112844 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 21 | 1745251.6 | none | unknown | none |
| plan-security-review | gpt-6.2-sol | high | 6 | 40553.7 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 12 | 101620.7 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 9 | 40815.6 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 5 | 430838.4 | none | unknown | none |

Commits: 11 before the archive commit (changed the plan or name it).

## Review outcomes

1. Usual review found no change needed.
2. Security review taken. Compare collection with and without the old flag, then check the plain-run refusal separately.
3. Code review taken. Preserve the scope of the capability review and its distinction between a candidate and a demonstrated promise. Explain how to record accepted repetition in the internal log.

## Plan change -- Maintainer -- 2026-12-16

> Some of that consolidation_review.md was docs

> And strip the various unneeded flags

Keep the checklists in the guide. Drop the two comparison settings that only their own tests invoke, preserving the default comparison.

## Implementation closeout -- Codex -- 2026-12-16

I restored the checklist’s original capability categories and point-release scope and clarified the internal recording instructions in `60fe1a12b`. Claims, links, snippets, and neutrality passed. On Mac with Python 3.13.13 the whole-tree document check passed on 230 Markdown files. It reported one temporary review ID and one unused link exception. It did not probe external links. The correction changed prose only.

All implementation and review work is complete. The release remains paused by the Maintainer. The graph refresh belongs to the cut.
