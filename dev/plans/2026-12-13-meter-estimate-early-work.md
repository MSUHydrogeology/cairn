# Plan: Estimate the step for early delegated replies

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-estimate-early-work.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Meter consent](../measurement/README.md#meter-consent)

## Build summary

Meter will count early replies under the parent's step at launch when the helper later confirms the same plan or proposal.

## What exists

In `dev/tools/_meter/stages.py`, `assign_reply` gives priority to a run's own declaration. For paired launches it leaves earlier replies unassigned even when the document agrees. The existing `_launch_step` already checks the launch and returns the step. The daily totals, retained ledger reports and recent recovery in `dev/tools/_meter/ledger.py` use that one decision. The archive reads the note from `plan_costs` and matches test runs by the exact step name.

**Planned symbols.** None. Extend the existing functions. The sorted stage index already rejects duplicate timestamps. The archive also uses Python's standard binary search on its own records. Reuse the standard library here without coupling the two tools.

## The work

1. In `stages.py`, change the promise of `assign_reply` for paired launches. After direct and conflict checks, resolve the existing launch once. For a reply before a known first declaration, accept the launch step only if the launch succeeds and that first entry starts work on the identical project-relative document in this helper's scope. Otherwise keep the existing unassigned reason. Never skip to another declaration. Use the helper's own step from its timestamp onward. Preserve older links and the case with no declarations.
2. Use `bisect_right` on the timestamp of each sorted entry in `_stage_at` and `_launch_step`. Locate the last declaration at or before launch. Check for any parent change after launch through the call finish inclusive, even if the reply came earlier. For ordinary parent switches and ends inspect only entries after launch through the reply inclusive. Keep nested time bounds, the one-intermediary limit, source checks and explicit ends. Keep all checks on ownership and conflicts. No new data source or persistent estimate.
3. In `dev/tools/_meter/scan.py`, update the promise of `plan_costs` and add the accepted two sentences to its shared fresh and saved report note. Leave table keys, test times and formats intact. Mirror both Python files in `templates/skills/_lib/_meter/`. Explain timing, estimation and remaining exclusions in `docs/measuring-costs.md`, `dev/measurement/README.md` and `templates/core/dev/measurement/README.md`. Refresh just the affected rows of `dev/.cairn/cairn-lock.yml`. Update the existing Unreleased entry and planning board at closeout.

## Scope check

Same as the accepted proposal. No doctrine surface. Consent, reader limits, existing daily totals and past archives stay unchanged. The proposal's 824 replies describe one sample. The ledger changes over time. A new count measures coverage and cannot establish step accuracy.

## Shown working

* Compare the old and new rules on the same retained ledger in memory. Count gains by provider and document type. Check every change against the first declaration and launch, with no losses or reassigned work. Check usage and existing daily totals. Keep all private material out of the record.
* In a disposable example exercise both paired launch forms, the 10:03 reply before verification, direct precedence at 10:50, disagreement on the document, a first end, an intervening parent end and a switch during the call. Include matching step and differing step examples. Confirm each reply contributes once through daily aggregation.
* Exercise fresh and saved notes through the archive table in isolation. Compare recorded test time and step keys. Check both Python pairs and both agent guides, the changed lock rows and the standing prose gates.
* With Cairn Python on Mac run `python -B dev/tools/test_graph.py run --files tests/test_meter_stages.py tests/test_meter.py` on the committed change and inspect `coverage BASE HEAD`. Existing guards cover the public assignment and workflow. Use disposable probes for the narrow timing cases. No new permanent tests or scientific results.

## Plan review -- Codex (Reviewer) -- 2026-12-13

1. The new early-reply promise has no lasting guard. The plan rules out permanent tests, while `tests/test_meter_stages.py::test_a_verified_launch_keeps_its_step_until_an_explicit_end` uses an older unpaired link and no child declaration. I found no `paired=True` or `before_declaration` case in `tests/`. A later regression that leaves every paired early reply unassigned can therefore pass the named existing test, and the disposable example will be gone. `dev/rules/testing.md` says a fixed bug usually exposes a missing public promise that needs a test. Allow a permanent public-entry test that exercises a paired early reply with a matching document and a differing step, alongside a refusal for a different document or an end. The implementer can reuse the existing workflow fixture and avoid duplicating existing guards.

I read the accepted proposal, assignment path, named tests, archive lookup and applicable testing and protected-surface rules. I searched for existing paired cases and binary-search reuse, including known positives in `stages.py` and `archive.py`. I did not run permanent tests or inspect the private ledger. The proposed replay and disposable timing checks still need implementation evidence; they cannot establish the accuracy of the estimated step.
