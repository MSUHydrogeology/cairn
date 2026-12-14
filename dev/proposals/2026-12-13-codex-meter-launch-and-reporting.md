# Attribute delegated work and simplify Meter's readers and reports

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: proposal usual 0c081a369 (GPT-6.1 Terra (independent Proposal Reviewer), 2026-12-13)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Meter consent](../measurement/README.md#meter-consent)

## Decision summary

Recognize Codex launches and nested Claude launches when provider records connect a specific call to its child, separate launch parsing from assignment and validate saved reports once. In the December 11–13 replay, 2,322 Codex replies could gain assignments, raising the share assigned from 70.4% to 79.5% if all qualify. The 695 Claude replies lack an independent link to the call and would stay unassigned. Accuracy for the new assignments remains unmeasured. I propose heavy review because the shipped reader would accept new provider evidence.

## Context

I [traced 25,555 retained replies](../strategy/archive/2026-12-13-codex-meter-launch-evidence.md). Meter already counted the usage. It could not connect some replies to a plan. In Codex the parent recorded the launch in a different format. In Claude an agent launched ten children of its own. Meter skips launches inside child transcripts and expects a separate structured child ID that these results lacked.

The current [reader](../tools/_meter/readers.py) handles three providers in one 758-line function. The [scanner](../tools/_meter/scan.py) combines their read decisions in another 428 lines. Adding more cases there would make it harder to see what evidence each assignment requires.

## Proposal

1. **Recognize the Codex call and result.** Pair a native `spawn_agent` call with its successful structured result by call ID in a verified parent thread and project. Require the child's recorded parent, an exact match between the returned `task_name` and child `agent_path`, and the creation time inside the child header to fall within the call. Reject ambiguous reuse, conflicting records or a step change during launch. Keep the existing native launch route.
2. **Follow one more Claude generation with a verified link.** Pair a nested Agent request and successful result by tool call ID and source message ID in the launching agent's transcript. Require the provider's structured result for that call to name the child in `toolUseResult.agentId`. Match that ID to one independently counted child in the same approved source, session and project, with its work inside the call. Reject duplicate identifiers, conflicting launchers and ambiguous matches. Ignore closing blocks in reply text even if they name a real child whose timing fits. Never add the summary's tokens.
3. **Keep one assignment rule.** The child's own declaration wins. For new evidence, leave replies before a known first declaration unassigned. Otherwise require an active step at launch. A nested child may inherit through one verified intermediate agent. Honor explicit ends at each contributing level and reject cycles. Preserve existing verified assignments across ordinary parent switches. Never fill a gap from time alone or restart inheritance after an end.
4. **Make refresh order irrelevant when evidence is available.** Join evidence in either arrival order, including when a retained child still lacks its launch. Reuse bounded context reads and recent recovery. Leave unverifiable work unassigned and report partial recovery where applicable. Keep existing consent, read limits, retention, daily totals and archive selection. Save no raw IDs, task names, log text or new side files. No automatic rewrite of archives.
5. **Separate the code by responsibility.** Move both providers' launch decoding into `dev/tools/_meter/launches.py` with no filesystem access. Keep matching in [delegation.py](../tools/_meter/delegation.py) and plan decisions in [stages.py](../tools/_meter/stages.py). Extract provider reads from the scan loop while keeping budgets and bookmarks under one owner. Give [summary.py](../tools/_meter/summary.py) a path for already validated input so saved day and archive reads avoid encoding and validating the ledger twice. Preserve public input validation, remote checks and output limits.

Proposed paths:
- `dev/tools/_meter/launches.py`
- `templates/skills/_lib/_meter/launches.py`

## Rationale

The Codex replay covered one parent session. Of the replies before a child's first declaration, 283 would land on a different plan from that declaration. In a separate check, I hid 1,541 direct assignments. A parent end excluded 1,155. Of the 386 remaining, 228 matched the plan and step, 148 matched only the plan and 10 disagreed on the plan. This check explains why direct declarations take precedence.

All ten nested Claude results in the sample named children only in a text field. Time alone allowed 45 wrong pairings. If the actual launcher of a different child falls outside the read, Meter cannot detect the mistake from that child's reply and the closing block. I found no independent plan labels for either the 2,322 Codex candidates or the 695 Claude replies.

In one saved report read with Cairn Python 3.13.13, the second validation took 1.16 of 3.65 seconds. Removing that duplication has a measurable target. Provider format changes remain a maintenance cost.

## Alternatives considered

Earlier declarations alone help future dispatches but miss children that cannot identify themselves. Larger reads cannot create a missing field. Accepting a task name or a line of text alone could charge the wrong plan. Keeping today's behavior avoids new parsing at the cost of losing these links.

## Documentation / doctrine surface

Update the [human guide](../../docs/measuring-costs.md), [agent instructions](../measurement/README.md) and [installed instructions](../../templates/core/dev/measurement/README.md). Explain earlier declarations, supported launches and remaining gaps. Keep shipped and local Python identical. Register `templates/skills/_lib/_meter/launches.py` in [installer mappings](../../install/_scaffold/config.py) and the [layout catalog](../../install/_scaffold/layout_catalog.py), update the install lock and preserve the existing module selection. No new agent ceremony or doctrine change.

## Evidence / verification plan

Run the existing Meter, stage, report and package tests through the graph. Exercise both formats through refresh with disposable records split across reads. Include a successful nested call with a structured child ID. Then omit that field and forge a closing block naming a different, independently counted child in the same project and session whose timing fits. Keep its true launcher outside the read. The child must remain unassigned. Check a reused path and an ended ancestor too. Compare saved and fresh assignments, archive rows, reply counts and weighted totals. Confirm the installed package loads and the scientific starter still omits Meter.

Replay available retained evidence read-only. Report new assignments, changed prior assignments and unresolved causes separately. For each provider give the number of replies with independent plan and step labels, exact matches, step disagreements and plan disagreements. Include zero counts. Where no comparable labels exist, say accuracy is unmeasured. Time the same saved report and check it still refuses malformed data.

## Signals the change is wrong

A suggested match displaces a direct assignment, an ended step gains work, a quoted result alone assigns a reply, refresh order changes a complete match, or a saved report accepts input previously refused.

## Scope delta

**Scope delta**: degraded for the Claude text fallback. Proposed **disposition**: accept. Require a structured link even though this leaves all 695 observed nested replies unassigned. The Maintainer decides this tradeoff.

## Review outcomes

Review `0c081a369` (GPT-6.1 Terra (independent Proposal Reviewer), 2026-12-13)

1. Taken. Require an independent call-to-child link and exercise a false closing block naming a real child with an unseen launcher.
2. Taken. Report comparable replies and disagreements for each provider, including zero, and state when accuracy is unmeasured.

## Decision -- Maintainer -- 2026-12-13

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> "I agree with B. I accept the Meter proposal at heavy tier with that change. Go ahead with the plan and reviews, then implement through archival."

Option B accepts the standardized Claude closing block when the actual child transcript, session, project, launch request, successful result and timing corroborate it. Reject ambiguous assignments. The Maintainer accepts the residual possibility of an incorrect cost attribution when the real launcher lies outside the read.
