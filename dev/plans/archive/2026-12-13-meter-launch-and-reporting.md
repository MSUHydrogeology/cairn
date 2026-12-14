# Plan: Attribute delegated work and simplify Meter reporting

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-launch-and-reporting.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: plan usual 04814b0df (GPT-6.1 Terra (independent Reviewer), 2026-12-13); plan security 963846918 (GPT-6.2 Sol (independent Security Reviewer), 2026-12-13); code usual 6b0146811 (GPT-6.1 Terra (independent Reviewer), 2026-12-13)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Meter consent](../../measurement/README.md#meter-consent)

## Build summary

Meter assigns more already counted replies to plans and reads a saved report with one validation.

## What exists

In `dev/tools/_meter/`, `readers.py` recognizes direct launches. `delegation.py` joins evidence from the same approved source. `stages.py` chooses a step at the launch time and honors explicit ends. The scanner can already reread a missing parent under a shared byte limit. The summary validates a ledger even when the scanner just validated it.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `claude_delegation` | Extend the existing decoder. Promises: Pair a launch only with its successful result in the same session, agent and project. |
| `codex_delegation` | Move the existing decoder. Promises: Accept a typed launch only from the verified parent turn. |
| `_closing_child` | New. Recognize only the provider's final result block when no structured ID exists. |
| `spawn_call` | New. Promises: Pair a structured result with one matching call in the same parent context. |
| `child_header` | New. Promises: Return only a hashed, unambiguous path and the creation time inside the child header. |
| `_match_calls` | New. Match calls to unique child headers by parent, project, path and creation time. |
| `_launch_step` | Extract the step lookup from assign_reply so one intermediary can use it too. |
| `_read_codex_piece`, `_read_increment` | Extract the two read branches alongside the existing conversation reader. |
| `_validated_export` | Extract the report builder behind the existing public validation boundary. |

## The work

1. Move launch decoding into `dev/tools/_meter/launches.py`. In `readers.py`, pass only validated owner and project context to decoding. Keep the existing typed launch. For Codex pair a native spawn call and successful result by unique call ID in the same verified turn. Ignore arguments. Parse a bounded structured result with the existing duplicate-key rejection. In `delegation.py` require the exact returned task path, child's parent and header creation time inside the call. Check path and creation time across repeated headers. Reject disputed identities, reused paths and a step change during the call.
2. For one nested Claude launch, pair the request and successful result in the same intermediate transcript by session, agent, project, tool call and source message. Prefer the structured child ID. Under option B also recognize a bounded terminal agent ID and usage block. Require independent child usage in the same session, source, project and time interval. Reject conflicts, duplicates and cycles. Ignore summary tokens. Preserve direct launches.
3. Extend `scan.py` context reads in both directions for retained unlinked children and later results. Reuse the resume window and recent recovery. Compare each reopened file with its cursor before taking evidence. Bind new links to their proving source. Never extend a chain across roots or from a merged legacy link of uncertain origin. Keep budgets and cursor advancement in one loop. Context reads supply evidence only. Preserve partial reporting on shortages. In `ledger.py` validate optional normalized link fields (hashed scopes, kind and times) alongside existing links. Save no text, task paths or raw identifiers. Propagate disputes on merge.
4. Use one assignment rule in `stages.py` for daily, saved, recovery and archive reports. Prefer direct declarations. For new links leave time before a known first declaration untied. Otherwise follow the active step at launch, through at most one verified intermediary. Preserve ordinary later switches. Stop at any contributing end. Keep consent, retention and usage totals unchanged.
5. Share the validated builder in `summary.py` with saved day and archive reads in `scan.py`. Keep config, remote and public ledger validation. Route both saved reports through the same bounded serializer. Mirror changed files under `templates/skills/_lib/_meter/`. Register `templates/skills/_lib/_meter/launches.py` in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`. Refresh the affected install lock rows. Explain early declarations, supported launch forms, the one-intermediary limit, the closing block uncertainty and remaining gaps in `docs/measuring-costs.md`, `dev/measurement/README.md` and `templates/core/dev/measurement/README.md`. No doctrine change.



## Scope check

Same as accepted. A real child with an unseen launcher could fit a misleading closing block. The Maintainer accepts that cost estimation error. No assignment by time alone or automatic archive rewrite.

## Shown working

I used Cairn Python 3.13.13 on Mac. The code and guides are in `275348f12` and `5c1b58893`.

I ran `python -B dev/tools/test_graph.py run --files tests/test_meter.py tests/test_meter_stages.py tests/test_meter_report.py tests/test_meter_split.py`. The shared format 13 conversion stopped before collection. In a local clone at `275348f12` I included the six required environment files. All 93 Meter checks and 454 environment checks passed. The split checks exercised the installed package and scientific starter omission. The conversion work belongs to the separate graph plan.

The initial coverage comparison reported two new unguarded public promises and no incomplete comparisons. At `f52587271` I used the paired task format in the existing same-refresh case and added both exact guards. The other two orders, the direct same-refresh check and negative controls still use the typed launch. Coverage (`5c1b58893` to `f52587271`) reported no new Meter gaps or incomplete comparisons. Its only new advisory is the graph store in the parallel graph plan. The clone needed a new environment check after that runner changed. The environment check failed in `tests/unit/test_test_graph_select.py` because the new runner looked for native inputs under a fixture without tools. The graph author addressed that in `8cfe78db9`. I verified the final Meter files separately with the previously accepted runner. The disposable clone at `6f7931d51` had the same Meter package and workflow test as `f52587271`. Its `python -B dev/tools/test_graph.py run --files tests/test_meter.py` recorded all 72 cases passing. These records are in the clone. I did not replace the shared graph. I also checked both providers with request and result split across refreshes.

I adjusted explicit recovery after a disposable replay spent the remaining allowance looking for parents it had already read. It now reads unlinked children and their parents first, including earlier context from a growing parent. With the new links removed in memory from a later 26,492-reply sample, the production scan recovered 2,358 Codex and 695 Claude assignments within the existing 1 GiB. It still reported partial coverage for other records. I made no live ledger edits during these replays.

I used disposable logs through `meter.py refresh --json` with both arrival orders and both nested result forms. Saved and fresh archive rows agreed. The probe rejected an uncorroborated footer, disputed launcher, split-source chain, reused path, changed file during reopen, conflicting headers, a step switch during the call and an ended ancestor. A matching real child with its actual launcher outside the read received the estimated assignment, as accepted. Saved day and archive refused a malformed ledger, a wrong remote and an output cap set to one byte.

I replayed 25,555 retained replies from December 11–13 in Detroit time through the new readers, join and assignment rule in memory. Of the 17,993 prior assignments, zero changed. Another 2,322 Codex and 695 Claude replies gained assignments (21,010 total, 82.2%). The whole saved project report kept identical per-tier usage and weighted totals across 88,947 replies. Of the 4,545 still unassigned, 1,872 followed an end, 1,489 lacked a step at launch and 1,184 preceded a first declaration.

| Tool | Newly assigned | Independent comparisons among those | Exact | Different step | Different plan |
|---|---:|---:|---:|---:|---:|
| Codex | 2,322 | 0 | 0 | 0 | 0 |
| Claude | 695 | 0 | 0 | 0 | 0 |
| Antigravity | 0 | 0 | 0 | 0 | 0 |

Accuracy for the gains is unknown. As a separate control I hid direct Codex declarations. Of 386 comparable inherited replies, 228 matched exactly, 148 differed only on step and 10 differed on plan. For both other tools I had zero comparable new-format controls and zero matches or differences. One saved archive read on the same 43,885 retained events took 2.33 seconds against the proposal's 3.65 seconds. I did not measure variability.

I also compared surrounding Git commits. One plan or proposal file changed within ten minutes either side of 1,086 still unassigned replies. Of those, 595 preceded a first declaration and 439 followed an end. Only 52 lacked a launch step. Of 3,275 plan or proposal assignments with one nearby file, 2,610 matched that file. This counts file changes, including edits between status changes. I did not add time-only inference.

## Timing evidence for a future decision

I checked 452 plan or proposal status changes against the later December 11–13 sample. I excluded explicit ends, including a parent end before launch. For known directly declared work I hid the active label and compared the prediction to it. Within ten minutes either side, a single document changing status matched 1,558 of 1,970 comparable replies (79%) and could place 83 gaps. Looking ten minutes ahead, the parent's next declaration matched 870 of 1,377 (63%) and could place 580. The child's next declaration matched 651 of 688 (95%) and could place 267. The three comparisons cover different replies.

Within those three days, the parent plan at launch and the child's first later plan agreed for 820 unassigned replies from 17 children. Both named the same step for 109. For the other 711 I would show the plan and mark the step unknown. In the separate control, those two clues agreed on the correct plan for 626 replies from only seven children. That is too few independent runs to establish accuracy. This study changes no assignment rule.

## Review outcomes

Plan usual `04814b0df`

1. Taken. Both guides and the installed copy will explain supported launches, the depth limit, the uncertain estimate and the remaining gaps.

Plan security `963846918`

1. Taken. Bind each new link to one source and check a copied reply across two roots.
2. Taken. Check reopened file identity and refuse conflicting child creation or path evidence.
3. Taken. Both saved routes keep the bounded serializer and an over-limit refusal check.

Code usual `6b0146811`

1. Taken. The final workflow passed all 72 cases through the graph. Shown working records the clone revision, the runner failure and its separate fix.

## Implementation closeout -- Codex -- 2026-12-13

The new launch routes recover already counted work. The saved routes validate once and preserve the output cap. I verified both installation mappings, byte-identical Python copies and Meter lock rows. I ran no second host. Recovery can still be partial, and the approved estimate can assign a real child to the wrong plan. No automatic archive rewrite or inference from commit times.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 6 | 603840 | none | unknown | none |
| closing | gpt-6.3-astra | frontier | 15 | 1519715.2 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 13 | 1181427.2 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 12 | 98044.6 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 88 | 7341880 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 40 | 3288595.2 | none | unknown | none |
| guides | gpt-6.3-astra | frontier | 14 | 1026499.2 | none | unknown | none |
| revision | gpt-6.3-astra | frontier | 10 | 537739.2 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 25 | 369540 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 31 | 1685092.8 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 16 | 81622.2 | none | unknown | none |
| planning | gpt-6.3-astra | frontier | 18 | 725625.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-launch-and-reporting.md&#58; decision | gpt-6.3-astra | frontier | 8 | 1029635.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-launch-and-reporting.md&#58; proposal-revision | gpt-6.3-astra | frontier | 4 | 457576 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-launch-and-reporting.md&#58; proposal-review | gpt-6.3-astra | frontier | 16 | 1607705.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-launch-and-reporting.md&#58; proposal-review | gpt-6.1-terra | medium | 20 | 90687.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-launch-and-reporting.md&#58; proposal | gpt-6.3-astra | frontier | 46 | 4487254.4 | none | unknown | none |

Commits: 14 before the archive commit (changed the plan or name it).
