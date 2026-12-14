# Plan: Estimate the step for early delegated replies

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-estimate-early-work.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: plan usual 05147cb82 (GPT-6.1 Terra, 2026-12-13); plan security 6d74c39a9 (GPT-6.2 Sol, 2026-12-13)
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
* For the paired call, move a parent switch from exactly 10:05 (call finish, after the 10:03 reply) to just after 10:05. The first must block attribution and the second must allow it. Compare different paths with the same filename. Adding a matching declaration only in another project must change neither the result nor the count.
* With Cairn Python on Mac run `python -B dev/tools/test_graph.py run --files tests/test_meter_stages.py tests/test_meter.py` on the committed change and inspect `coverage BASE HEAD`. The first file guards `assign_reply` and the second exercises a paired launch. Neither checks the later confirmation. Use the disposable example and ledger comparison for that decision. No new permanent tests or scientific results.

## Review outcomes

Plan review `05147cb82`

1. Not taken. The prior rule deliberately excluded early replies. This changes that rule. The existing public guard stays in place and the disposable cases directly check the new choice, as the accepted proposal specifies. No permanent case will catch loss of that choice on its own.

Plan Security Review `6d74c39a9`

1. Taken. Shown working includes the switch at the exact call finish and just after it.
2. Taken. Shown working separates matching filenames from matching document paths and checks another project's declaration.
