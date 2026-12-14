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

## Plan Security Review -- Codex (Security Reviewer) -- 2026-12-13

1. **Exercise the exact end of the launch call.** Item 2 keeps checking parent changes through the call finish, even after the reply. The planned example says only “a switch during the call.” An implementation might search through the reply or exclude an entry exactly at the finish. In the disposable paired-call example, put the reply at 10:03, the first matching child declaration at 10:50 and a parent switch at the call finish, 10:05. The reply must remain unassigned. Move the switch just past 10:05 and the early reply must use the launch step. I used Cairn Python 3.13.13 on Mac with `python -B -` and called `assign_reply` with synthetic records and no child declaration. The current code tied the reply with the parent step at launch, refused it with a switch at the finish, and tied it again with the switch after the finish. [Current launch check](../tools/_meter/stages.py#L279)
2. **Exercise the path and project boundaries of the new comparison.** A plant with two unrelated filenames cannot distinguish full-path equality from a basename comparison. The existing different-project test verifies that Meter rejects a launch across projects. The new decision checks a child's declaration after the link has already been verified. In the disposable example, give the child a different path with the same basename and confirm the early reply remains unassigned. Put an otherwise matching declaration in a second approved project and compare the result with the same example without that declaration. The other project must have no effect, including on the count. [Stage index](../tools/_meter/stages.py#L201) and [existing refusal test](../../tests/test_meter.py#L1241)

I read the accepted Decision, the plan, the stage and launch checks, and the ledger's ownership and aggregation checks. I did not open provider logs or the private ledger or run permanent tests.
