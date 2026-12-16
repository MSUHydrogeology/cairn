# Plan: Remove the old pytest shuffle exception

**Source proposal**: [Retire the quality gate’s exception to the pytest rule](../proposals/2026-12-16-codex-retire-pytest-shuffle-bypass.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: none yet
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

1. **Static checks first.** Finish the requested move of the quality gate to `dev/release/` and its review log to `dev/measurement/`. Retain neutrality and redundancy by default and by name. Drop the pytest subprocess, seed options, and test directory option. Convert the Python exception table to JSON beside the tool. Retain live callbacks and explain their use. Replace the old program and table guards. Drop only the dedicated shuffle suite and its release-only entry. Keep command selection, report formatting, and failure checks on static inputs. No rule in the methodology changes. The internal log and its index entry leave the published docs.
2. **Protected controls.** In `tests/conftest.py` drop the option registration and the old shuffle code. Keep the native marker call in the same collection wrapper before its yield. In `_refuse_plain_run` allow only the existing graph results option or collection only. Keep the existing hook ownership checks, release outcome checks, graph scope limits, and host rules. Update the affected promises and `tests/README.md`.
3. **Existing checks.** In `tests/test_broad_run_guard.py` keep the two-hook shadow test. Replace its obsolete option hook with `pytest_configure` and retain `pytest_sessionfinish`. Check both names and the refusal. Preserve the separate decorated collision and plain-run cases. In `tests/release/test_release_members_contract.py` drop the temporary option and its command argument together. Keep every omission, failure, and success assertion.
4. **Verify and close.** Perform the checks below, take one code review, resolve its findings, and archive. Keep the release paused.

## Scope check

Same as the accepted proposal. The heavy review covers the protected controls and test edits. No adopter change, scientific calculation, graph change, spot check, release run, tag, or publication.

## Shown working

Run the existing static commands on Cairn and on a disposable project with a planted neutrality failure and a live callback beside an unused definition. Check that the retired options are rejected. Check the Markdown changes with the prose tools and `check_cairn.py`.

Use a temporary suite with the real pytest controls and a test that leaves a marker. The old option and an ordinary plain run must not execute it. Collection alone must succeed without a marker. Use the existing graph helper for temporary positive controls only. Check the separate graph shuffle by reading its runner and plugin. Inspect the XML fixture change against its assertions.

Run the graph selector and coverage report on the committed implementation. Use the selected ordinary files that directly check the changed controls and tool, including `test_broad_run_guard.py` and `test_native_marks_collection.py` where applicable. Rely on the normal graph launch for the positive run. A common setup change may make unrelated passes stale. Leave those and release-only files to the next authorized refresh.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Terra (Reviewer) -- 2026-12-16

I found no plan finding. The accepted proposal requires removal of the launcher and exception, preservation of native marks, collision checks and release fixture assertions; the work and verification sections account for those outcomes. I checked the current `tests/conftest.py` option and refusal, the release fixture's option and argument, and the graph runner and plugin's separate shuffle path. The temporary marker check would expose execution through the retired option or an ordinary plain run. The plan keeps the release stopped.

I read the plan against the accepted proposal and inspected the named paths. I searched the quality gate, shuffle, control and fixture references; historical release evidence also contains old commands and is not a current instruction. I did not run permanent tests or a release check. I did not independently verify the static move's in-progress changes, and the separate Security Review addresses the protected control.

## Plan review -- Sol (Security Review) -- 2026-12-16

The disposable-suite evidence should distinguish removing the old flag from tightening the plain-run guard. I read the committed plan and controls at `05c226dff`, traced both seed options to their uses, and compared the proposed hook and fixture edits with the existing checks. Runtime behavior remains to be checked on the implementation. I ran no permanent tests or release checks.

**Foundations**

1. **What already exists?** The graph runner supplies its own seed and the graph plugin uses it to shuffle collection. The conftest wrapper already applies native marks before yielding. Neither duty needs another helper.
2. **Is the arc complete?** The old launcher, parser registration, collection shuffle, and guard exception are separate removal points. The release-members contract uses a fixture-local flag registration and a matching argument, so those fixtures can lose both while retaining their real XML assertions.
3. **Is there a simpler set of changes?** Keep the existing multi-hook and decorated-collision checks. The early `pytest_addhooks` check reads recorded hook identities, so the two-hook case can target `pytest_configure` and `pytest_sessionfinish` without changing the check itself. The scratch results option is sufficient for a positive fixture, while the real graph launch supplies the evidence for result handling.

**Finding**

1. In “Shown working,” both denied runs can leave no marker even if the obsolete option is still registered. With only the exception removed, the retained `pytest_configure` guard would reject either plain invocation. Use the existing collection-only positive control as the comparison for the old option. It should collect successfully by itself, then report an unrecognized argument and leave no marker with the retired flag added. Check the plain run separately for the guard’s specific refusal as well as the absent marker. Record the commands and results from the real conftest in the disposable suite.
