# How Meter can recognize more delegated work

**Author**: Codex / Strategy
**Model**: GPT-6.3 Astra (selected model in this session's Meter records)
**Date**: 2026-12-13
**Status**: promoted (→ [Meter proposal](../../proposals/2026-12-13-codex-meter-launch-and-reporting.md))
**Type**: design-exploration
**Surfaces this would feed**: Meter launch evidence, stage declarations and saved reports

<!-- promises: Separates measured assignment gaps from a trial of additional launch evidence and identifies where the Meter could handle it. -->

## Summary

I would teach Meter to recognize two more launch records. I found 2,322 candidate replies from Codex children and 695 from Claude agents launched by another agent. If both sets qualify, the share assigned to any declared work rises from 70.4% to 82.2% in this sample. That is an estimate from one parent session per tool. The logs establish who launched the child more readily than which plan the child served.

## What I measured

I used Cairn Python 3.13.13 and the December 13 saved ledger. I selected 25,555 individually retained Cairn replies dated December 11–13 in Detroit time with known time, verified local project and proven ownership. I applied [assign_reply](../../tools/_meter/stages.py) to each. This excludes folded days and says nothing about replies Meter never collected.

| Assignment or gap | Replies |
|---|---:|
| Plan path | 12,673 |
| Proposal path | 4,383 |
| Other declared work, including maintenance | 937 |
| No verified launch or declaration | 3,439 |
| Parent had no active step at launch | 1,473 |
| Before the child's first declaration | 1,184 |
| Own step or parent's step ended | 1,466 |

The first three rows total 17,993. The remaining 7,562 include work outside plans. The project count printed above an archived plan covers all recorded days, so it cannot measure that plan's completeness.

## A second way to verify a launch

The [reader](../../tools/_meter/readers.py) looks for `collab_agent_spawn_end`. I found none in the matching parent log. Using Meter's bounded reader on approved sources, I paired structured `spawn_agent` calls and results by call ID in the parent. I compared the returned `task_name` with the child's `session_meta` field `agent_path` under that parent. I used no prompt or task description. I saved no raw identifiers or log extracts.

Each of the 70 children in the sample matched one call and result. In all 70, the creation time inside the child header fell between the call and its result. The timestamp on the outer log record fell inside that interval only three times. A reader using the outer timestamp would miss 67.

I supplied the candidate parent and call time to the existing assignment function in memory. I left direct declarations and explicit ends in force.

| Codex replies | What the replay found |
|---|---|
| 2,744 without a launch or declaration | 2,322 could inherit. A parent end excluded 406. Another 16 lacked an active launch step. |
| 1,184 before a declaration | 97 agreed with the first later plan and step. Another 711 agreed only on the plan, 283 differed on the plan and 93 followed a parent end. |

I also hid direct declarations temporarily as a check. Of 1,541 directly assigned child replies, 1,155 would have hit a parent end. Of the remaining 386, only 228 matched both plan and step, 148 matched just the plan and 10 disagreed on the plan. The 2,322 candidates have no comparable independent label. A higher count alone cannot show that they were assigned correctly.

## What the Codex replay still leaves unassigned

After the 2,322 candidate assignments, 5,240 replies remain (20.5% of the original sample). I counted each reply once. I grouped 406 plus 93 replies from the replay with the 1,466 already excluded by an explicit end. I grouped the 16 missing launch steps with the 1,473 already in that category.

| Why the reply stays unassigned | Replies |
|---|---:|
| The run or its parent explicitly ended the step | 1,965 |
| The parent had no active step at launch | 1,489 |
| The reply preceded the child's own declaration, with no intervening parent end | 1,091 |
| The remaining Claude children had no declaration or verified launch | 695 |

The records show why Meter stopped. They cannot tell us how much work outside active steps belonged to a plan. Assigning it all would overstate what we know.

## Where the 695 Claude replies came from

I read the approved parent log in 11 bounded pieces and compared the 216 child transcripts in this sample with the saved ledger. The reader reproduced all 206 ordinary links and all 10,425 of their assignment decisions. Keeping request evidence across the pieces found no further ordinary links. The parent log was about 575 MiB and lacked a saved recovery anchor. Increasing a read limit would not supply the missing relationship.

One of the 206 children made ten more Agent calls. The [Claude reader](../../tools/_meter/readers.py) skips records marked `isSidechain` when looking for launches. Each nested call had a successful result with matching call ID and source message ID. None supplied the usual structured `toolUseResult.agentId`. Each ended with one child ID and a usage block containing `subagent_tokens`, `tool_uses` and `duration_ms`. I examined just the final 512 characters for that pattern. It shared a text field with the reply. None of the 206 ordinary links supplied this comparison in the same form.

All ten IDs matched distinct child transcripts in the same session and project. The recorded starts spanned 58 milliseconds. Each child's replies fit inside its matched call, but 45 other pairings would also fit by time alone. The usage duration differed from the interval between the child's first record and the result by 4–20 milliseconds. I would use that as a cross-check, never as an identity or a tolerance inferred from one batch.

The intermediate agent had inherited one verified step. I checked its assignment at each nested call and again at each reply. All 695 replies fell within that same assignment. There was no independent child declaration to confirm the intended work. A closing block copied into prose could mislead a text search. Require the native call, result and independently counted child together. Ignore summary usage as a source of counts.

The combined estimate is 21,010 of 25,555 replies, leaving 4,545 unassigned. I did not change any ledger or archive.

## Options and recommendation

1. **Keep the current reader and declare earlier.** The 1,473 replies that lacked a parent step came from 40 Claude children. The parent had ended its previous step before launching them. For plan work, declare the next step before dispatch. A child with its own ID can declare its own work immediately. Leave unrelated discussion unassigned. This helps future work and requires no new log fields.
2. **Recognize the second launch format.** I recommend this alongside earlier declarations. Require one approved source and project, verified parent and child identities, one call/result pair, an exact path match within the parent and a creation time inside the call interval. Reject conflicting evidence, ambiguous reuse, missing context and a step change during launch. Keep raw names in memory only. A name or nearby time alone cannot establish a link.
3. **Assign everything before the first declaration to the parent.** I would decline this. The 283 disagreements show where that would put replies on a different plan. Keep early work separate when the evidence disagrees. Check how later declarations affect tentative matches before saving them or combining a day.

For a proposal, compare the candidate matches with independently declared assignments in another session. Distinguish a launch split across refreshes from an absent launch. A contradiction, duplicate name or reused agent must not silently carry work to the wrong step. Keep the existing consent, byte limits, project checks and archive behavior.

## Where the code could get simpler

I counted function spans with Python's syntax tree at `1d771e59`. Two functions are the first places I would change.

* [read_records](../../tools/_meter/readers.py) spans 758 lines. Move Codex launch decoding to a sibling module that emits normalized evidence for both formats. Keep the cross-record comparison in [delegation.py](../../tools/_meter/delegation.py) and the single assignment rule in [stages.py](../../tools/_meter/stages.py). The decoder should have no file access or plan logic.
* [\_scan\_approved\_sources](../../tools/_meter/scan.py) spans 428 lines. Keep consent, budgets and bookmark decisions together. Separate the provider-specific reads as those paths change. Today the search for a missing parent skips any child already retained, including one still missing a launch. Check that case before adding another retry path.

A smaller independent improvement is to validate a saved ledger once. I timed one saved [plan_costs](../../tools/_meter/scan.py) read of 43,885 events. It took 3.65 seconds, including 1.11 seconds to load and validate, then 1.16 seconds for [summary.py](../../tools/_meter/summary.py) to load and validate again after encoding the same data. Keep validation at the public entry and use an internal summary function on its checked result. Preserve the project remote check and output limit. I did not measure a speedup or change the reader, ledger or assignment policy.
