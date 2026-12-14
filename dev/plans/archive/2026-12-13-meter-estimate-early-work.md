# Plan: Estimate the step for early delegated replies

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-estimate-early-work.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: plan usual 05147cb82 (GPT-6.1 Terra, 2026-12-13); plan security 6d74c39a9 (GPT-6.2 Sol, 2026-12-13); code usual ea6ca8ce1 (GPT-6.1 Terra, 2026-12-13)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Meter consent](../../measurement/README.md#meter-consent)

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

### Implementation evidence

I used Cairn Python 3.13.13 on Mac. The code and guides are in `43ce91f27`. The three lock records are in `12291f154`. Installer integrity matched 171 files. Both Python pairs matched byte for byte. The agent guides have the same new guidance. Claim, link, snippet and neutrality checks passed.

I compared the two versions of `assign_reply` on the same 45,030 retained events in memory. The only changes were 971 new Codex assignments (909 to plans, 62 to proposals). Claude and Antigravity each gained zero. All 1,643 existing daily rows and the full report's per-tier usage and weighted totals across 90,076 replies stayed unchanged. In the proposal's December 11–13 Detroit sample the count rose from 21,164 to 21,988 of 26,684. Of the 824 gains, 711 had different step names. I cannot verify the early step independently.

My temporary public assignment checks passed for call and nested links, direct declarations, matched and differing steps, ends and the intermediary. The 10:05 switch blocked the 10:03 reply and a switch one microsecond later allowed it. The same filename under another path stayed unassigned with or without a matching declaration in another project. I corrected my first probe, which put an intended later end inside the call. The code correctly refused that case. In a disposable project the launch step survived the child's later declaration, both report notes appeared above the table with the same recorded 7 seconds, and daily folding counted the reply once.

The graph command above passed both files (75 cases). The sandbox blocked the first private checkout before any test ran. The permitted retry recorded both results. `coverage b71e95979 12291f154` exited 0. The two local guide pages have no behavioral guard and use the prose checks. I left the other graph results alone.

## Review outcomes

Plan review `05147cb82`

1. Not taken. The prior rule deliberately excluded early replies. This changes that rule. The existing public guard stays in place and the disposable cases directly check the new choice, as the accepted proposal specifies. No permanent case will catch loss of that choice on its own.

Plan Security Review `6d74c39a9`

1. Taken. Shown working includes the switch at the exact call finish and just after it.
2. Taken. Shown working separates matching filenames from matching document paths and checks another project's declaration.

## Code review -- Codex (independent Reviewer) -- 2026-12-13

I found no actionable defect in the implementation. I read the accepted proposal, the implementation diff and the assignment path through `ledger.py`. The child's declaration takes precedence; the first later declaration must match the inherited document, and the call-finish check includes its endpoint. The sorted index rejects duplicate timestamps before the new binary search. The two installed Python copies match their development counterparts byte for byte.

The implementer reports the required graph run, retained-ledger comparison, disposable boundary checks, archive notes and standing checks above. I did not rerun permanent tests or inspect the private ledger. The reported comparison establishes that assignments changed only in the intended direction on that snapshot; it cannot establish the correct step for early work. The accepted plan deliberately leaves the new attribution choice without a permanent regression test, so the disposable evidence will not detect a later regression by itself.

**Foundations**

1. **What already exists?** `assign_reply` and `_launch_step` own the decision, and `archive.py` already uses `bisect_right`. My search for those names and `bisect_right` found no additional Meter caller of the changed private lookup.
2. **Is the arc complete?** The shared report note covers fresh and saved reads; the three guides describe the estimate. I checked the source and installed Python pairs and read the documentation diff. No test, skip, limit or refusal was changed.
3. **Is there a simpler set of changes?** I found none that preserves the accepted launch, end and project boundaries. The changed public functions have `Promises:` blocks; the changed private functions are used inside their module.

**Planned symbols checked:** none. No symbols were added.

## Implementation closeout -- Codex -- 2026-12-13

Meter now estimates early steps for helpers that confirm their launch document. It keeps direct assignments and recorded test times intact. The independent code review found no actionable defects. The comparison measures additional assignments and leaves the true early step unknown. All accepted work is complete.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 10 | 706395.2 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 2 | 134769.6 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 8 | 580305.6 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 10 | 54391.4 | none | 54.54 s (1 run) | none |
| verification | gpt-6.3-astra | frontier | 14 | 885518.4 | 31 s | unknown | 2 |
| install | gpt-6.3-astra | frontier | 3 | 182529.6 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 10 | 644060.8 | none | unknown | none |
| plan-revision | gpt-6.3-astra | frontier | 4 | 239361.6 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 21 | 1271273.6 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 22 | 315988.4 | none | 144.22 s (1 run) | none |
| plan-review | gpt-6.1-terra | medium | 19 | 77409.6 | none | 62.481 s (1 run) | none |
| plan | gpt-6.3-astra | frontier | 7 | 442894.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-estimate-early-work.md&#58; decision | gpt-6.3-astra | frontier | 3 | 155315.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-estimate-early-work.md&#58; proposal-revision | gpt-6.3-astra | frontier | 5 | 240857.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-estimate-early-work.md&#58; proposal-review | gpt-6.3-astra | frontier | 10 | 378158.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-estimate-early-work.md&#58; proposal-review | gpt-6.1-terra | medium | 17 | 85723 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-estimate-early-work.md&#58; proposal | gpt-6.3-astra | frontier | 18 | 1652043.2 | none | unknown | none |

Commits: 11 before the archive commit (changed the plan or name it).
