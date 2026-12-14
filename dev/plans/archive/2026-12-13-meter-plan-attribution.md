# Plan: Meter plan attribution and complete archive rows

**Source proposal**: [Meter plan assignments](../../proposals/archive/2026-12-13-codex-meter-plan-attribution.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Meter consent](../../measurement/README.md)

## Build summary

Give archives all matching rows and explain which replies Meter could assign to a verified launch step and which it could not.

## What exists

`archive.py` already validates proposal paths, honors omitted costs and preserves saved rows. The project export groups all plan steps, then drops detail after 200. Meter already verifies launches, joins retained evidence and checks for explicit ends. Today's report gives most unassigned replies one explanation. Keep existing provider readers, ledger validation, daily folding and cost arithmetic.

### Planned symbols

| Symbol | Job |
|---|---|
| attach_delegations | Move the readers join. Promises: join only agreeing parent and child evidence in an approved source and project. Retain conflicts across refreshes. |
| assign_reply | Extend the stage decision. Promises: return one assignment or reason per reply, prefer direct declarations, preserve a verified launch step across switches and stop at explicit ends. |
| project_export_bytes | Move and extend the export. Promises: return bounded, checked project totals or complete exact archive detail, refusing oversize output. |
| plan_costs | Extend the saved and fresh reader with optional archive paths. Promises: apply the same exact selection in both modes under existing consent. |
| _plan_rows | Extract the existing plan and step grouping for both views so only display rolls up overflow. |

## The work

1. In `_meter/delegation.py` move the proof join out of `readers.py`. Preserve the provider, time, project and ownership checks. Refuse ambiguous child reuse and conflicting launch evidence, including retained evidence across refreshes. In `stages.py` let the verified child inherit the step open at launch across later parent switches. A parent end after launch or the child's own end bars further inheritance, even if the parent restarts. A direct child assignment wins. Keep existing legacy behavior without widening proof. Return a fixed reason with the decision. Update folding and recovery callers in `ledger.py` without changing stored fields or reviving folded evidence.
2. Move projection, session and grouping helpers from `ledger.py` to `summary.py`. Pass counts of untied causes to `report.py` without exposing identifiers, changing pricing groups or inventing reasons for old daily totals. Keep usage before run tracking distinct. Use the existing checked read in `scan.py`. Pass the union of exact paths from `archive.py` through fresh, saved and linked-checkout fallback paths. One batch uses one projection per successful read. Take all matching rows before the 200-row display limit. Keep byte limits, warnings and saved evidence on failure. Leave past archives alone.
3. Update package imports and launcher exports, shipped twins under `templates/skills/_lib/` and `templates/modules/default-on/archive.py`, both measurement READMEs and the two mappings in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`. Refresh only relevant installation records in `dev/.cairn/cairn-lock.yml`. Keep the scientific starter exclusion. Coordinate exact paths with concurrent graph work. No doctrine change. Record the release and board entry at closeout.

## Review response

I accept all three findings. Exercise fresh and saved reads and the registered main checkout fallback using the same oversized fixture. Check a retained link against all new parent claims for its child, including a later contradictory header with no new usage. Persist that conflict and verify it survives another refresh. Extend across switches only for a single corroborated launch. A child opening message alone retains the old rule on both sides of a switch. Pass the approved source mapping to the same decision in reporting, folding and recovery. Code Map's leads included unrelated reader validation and model loading. Use Meter's own join and projection as above.

## Scope check

Matches the accepted heavy proposal and its review response. Keep existing consent, read budgets, retention, project boundaries, CLI, pricing and duties for staging agents. No new provider reads for diagnosis. No scientific result changes.

## Shown working

- Update the existing stage-switch check to exercise the public assignment and end rules. Adjust report expectations, archive doubles and guards for the moved owners. Run the scoped graph on `tests/test_meter.py`, `tests/test_meter_stages.py`, `tests/test_meter_report.py`, `tests/test_meter_split.py` and `tests/test_archive.py` with Cairn Python. Keep the existing conflict, child end, project mismatch and refresh-order checks.
- Use disposable evidence with 201 requested rows for one plan, a second plan, proposal rows and unrelated usage. Check archive rows and totals, display overflow and refusals. Compare old and new assignments on one approved retained ledger in memory, including established ties and folded totals. Show an ambiguous launch cannot inherit. Record counts only.
- Compare `dev/tools/_meter/delegation.py` with `templates/skills/_lib/_meter/delegation.py` and `dev/tools/_meter/summary.py` with `templates/skills/_lib/_meter/summary.py` along with the other twins. Check the installer and starter mapping, use the prose gates and run scoped graph coverage. No whole-suite run.

## Implementation evidence -- Codex -- 2026-12-13

I committed the implementation at `ad590ae7b`. I also made three existing ledger helpers public with their promises. `aggregate_events` now serves both daily folding and project summaries so the two cannot calculate different prices or assignments. `load_ledger` and `recover_retained` keep their validation and recovery roles.

- Mac, Cairn Python 3.13.13. In a temporary linked checkout of that commit I ran `python -B dev/tools/test_graph.py run -n 2 --files tests/test_meter.py tests/test_meter_stages.py tests/test_meter_report.py tests/test_meter_split.py tests/test_archive.py`. All 114 tests passed and the shared graph recorded five green files. The main checkout had an unrelated change to the graph format. Coverage compared `4c298e1c4` to `ad590ae7b` with advisories and no reported incomplete comparison. Layout, twins and the prose checks passed.
- I compared the old and new stage decisions against the same saved ledger. Of 24,692 known-time project replies on December 11–13 local time, assignments rose from 15,313 to 17,368. All 26,919 prior assignments across the retained history matched. Unassigned causes summed to the unassigned count. The four replies after a parent end stayed unassigned. Overall usage coverage is unknown.
- A temporary two-plan Git fixture archived 201 rows plus an eligible proposal and a second plan, excluding an unrelated row. I checked fresh and saved views, including the fallback from a second checkout with its stage-log paths supplied. The display retained 200 plus overflow. An oversize view failed visibly. Folding preserved totals and left missing detail unclassified. An initial probe set only the scanner clock into the future and the ledger rejected the future date. It passed with both clocks aligned.
- Through public refresh with synthetic logs I verified that a contradictory child header revoked a retained link and the conflict survived another refresh. The child opening message alone tied only the reply before a switch. I ran no other host, full suite or release check.

## Plan review -- GPT-6.1 Terra (independent Reviewer) -- 2026-12-13

**Finding:** The archive check does not say which Meter read paths receive the 201-row selection. `archive.py:690-702` can use a fresh read, retry a saved read after failure, or select the registered main checkout for a linked worktree. `scan.py:1428-1453` builds fresh and saved reports separately. The existing batch test in `tests/test_archive.py:239-300` substitutes a Meter report, so it cannot show that the selection reaches either real projection. An implementation could pass the named 201-row check in one mode while another still returns the capped display. Exercise the same oversized requested selection through the public archive and Meter path for fresh and saved reads, including the linked-checkout fallback, or show an equivalent focused check of selection propagation for each path.

I reviewed plan commit `90984d954`, the accepted proposal and response, the assignment and delegation join, archive selection and fallback, the projection and its output limit, and the named stage and archive checks. I searched for the existing projection, assignment and delegation owners and callers. I did not run the tests, refresh provider data, or inspect the retained ledger. The 201-row fixture and retained comparison remain implementation evidence to collect.

**Foundations:**

1. **What already exists?** The ledger groups plan rows once before its 200-row display rollup; archive consumes those rows and already checks exact plan and proposal paths. The stage code already requires launch evidence and stops at changes or ends.
2. **Is the arc complete?** The plan preserves consent, existing totals, folded evidence and installation copies. The read-path evidence gap above leaves complete archive rows unproved in some supported modes.
3. **Is there a simpler set of changes, including fewer tests?** Reuse the existing grouping and one disposable oversized fixture across read modes; the existing archive double can still cover its saved-row merge and warnings.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-12-13

**Obligation**: Internal Security Review

**Important. A contradictory child record can leave a retained launch in force.** Meter reads child headers from approved provider logs. `dev/tools/_meter/readers.py:626-638` and `dev/tools/_meter/readers.py:678-689` show that a retained parent is used as a fallback when fresh claims are empty. A child header naming a different parent can disagree with the retained launch without marking a conflict. The old link then survives, so the proposed rule could assign replies to the old parent's plan after a switch. Treat disagreement between retained and newly checked child evidence as a conflict within the same approved source. Cover a public refresh that first stores a verified link, then sees only the contradictory child header. The retained replies should lose inherited attribution, and a further refresh should preserve the refusal.

**Important. Specify which provider evidence qualifies for the extension.** The Antigravity reader derives a link from the child's opening message content and timestamp (`dev/tools/_meter/readers.py:850-860` and `dev/tools/_meter/readers.py:932-947`). The checked file and independent project match establish where the reply came from. The opening message alone supplies no corroborating parent launch. Specify that this evidence keeps its existing assignment rule and cannot extend inheritance across a switch on its own. Exercise a child with only that opening record on both sides of a parent switch.

I read plan `90984d954`, the approved-source join, stage decision and archive read paths. On a clean copy, Cairn Python 3.13.13 ran `tests/test_meter.py::test_codex_delegation_refusals[contradicting_proof]` with one pass. That fixture tests two parent-side launch claims. I used no private ledger or live provider logs.

**Foundations**

1. The checked ledger and exact archive paths already bound what the archive can select.
2. The extension needs an explicit evidence rule for retained contradictions and opening-message links.
3. Keep the existing join and assignment entry points and extend their focused refresh fixtures.

## Code review -- GPT-6.1 Terra (independent Reviewer) -- 2026-12-13

I found no actionable defect in the code I inspected. The archive passes exact plan and proposal paths through the fresh, saved and linked-checkout paths, and the summary selects rows before applying the display rollup (`archive.py:684-705`, `summary.py:137-203`). Oversize output is refused rather than truncated (`summary.py:315-329`). Assignment gives a child's own declaration precedence, stops at a parent end, and extends a launch across a switch only for the corroborating provider readers (`stages.py:225-283`). The delegation join retains conflicts for later refreshes (`delegation.py:33-138`).

I reviewed commit `00aedde48` against the accepted proposal and plan, the changed assignment, join, folding, reporting, archive and installation paths, and the changed tests. I repeated the searches for the existing join and projection and searched their callers, with their definitions as known positives. The old stage-switch test now permits the intended verified switch and still checks an end; the report test changes its expectation for unclassified old detail. I saw no removed security refusal in the changed tests. The implementer reports 114 scoped tests passing on macOS with Cairn Python 3.13.13, the 201-row archive checks, the retained-ledger comparison and conflict probes. The coordinator reports an installer check on the implementation commit: 11 matching Meter files in the solo starter and none in the scientific starter. I did not run these checks, inspect the retained ledger, refresh provider logs, or run another host or the release check. Those results remain reported evidence, and I cannot establish coverage outside the retained sample.

**planned symbols checked:** `attach_delegations`, `assign_reply`, `project_export_bytes`, `plan_costs`, `_plan_rows`. The unplanned public `load_ledger`, `aggregate_events` and `recover_retained` are the existing ledger functions renamed for cross-module callers. I searched their shared words and ran Code Map `--recommend` on a copy of the reviewed commit. The whole-tree result was incomplete after a parser time limit; a narrower Meter-only run completed. Its leads include `read_records`, `project_export_bytes` and `load_config`: these parse provider records, build a project view and load consent, respectively, rather than validate a ledger, aggregate events or recover retained records. The existing ledger functions are the reuse here; I found no substitute among those leads.

**Foundations:**

1. **What already exists?** The checked ledger, stage log and archive selection provide the inputs; the change reuses the aggregation for folding and reporting.
2. **Is the arc complete?** The recorded checks cover the requested large selection, saved and fresh reads, fallback, launch conflicts and ends. Historical folded detail remains unclassified, as planned.
3. **Is there a simpler set of changes, including fewer tests?** The shared projection and existing public checks avoid a second price calculation; the disposable probes address the cases that the archive double cannot establish.

## Implementation closeout -- Codex -- 2026-12-13

The review found no code defect. I verified the committed installer in two disposable projects. The solo profile installed all 11 Meter package files byte for byte and its launcher started. The scientific starter installed none. The current guard inventory confirmed explicit guards for the new join and export. The reviewer completed the reuse check within Meter after the whole-tree parser timed out.

I requested the 36 plan paths from the original audit on the saved ledger. All 378 detailed rows reached the archive view and their 11,933 replies matched the totals for those paths. That check excludes proposal rows. I left earlier archived documents intact. Consent and retention still limit coverage. No accepted work remains open.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 7 | 738462.4 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 5 | 514771.2 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 23 | 2309323.2 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 26 | 2484048 | 63.1 s | unknown | 5 |
| implementation | gpt-6.3-astra | frontier | 31 | 3038464 | none | unknown | none |
| review-response | gpt-6.3-astra | frontier | 5 | 393748.8 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 28 | 2057425.6 | none | unknown | none |
| security-review | gpt-6.2-sol | high | 7 | 93996.8 | none | unknown | none |
| planning | gpt-6.3-astra | frontier | 16 | 1106764.8 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 19 | 103247.4 | none | 102.095 s (1 run) | none |
| plan-review | gpt-6.2-sol | high | 17 | 306428.8 | none | 168.306 s (1 run) | none |
| code-review | gpt-6.1-terra | medium | 41 | 238527.6 | none | 100.943 s (1 run) | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-plan-attribution.md&#58; decision | gpt-6.3-astra | frontier | 3 | 199491.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-plan-attribution.md&#58; proposal-response | gpt-6.3-astra | frontier | 8 | 376888 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-plan-attribution.md&#58; proposal-review | gpt-6.3-astra | frontier | 15 | 720976 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-plan-attribution.md&#58; proposal | gpt-6.2-sol | high | 7 | 548843.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-plan-attribution.md&#58; proposal-review | gpt-6.1-terra | medium | 25 | 119865 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).
