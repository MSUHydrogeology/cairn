# Attribute delegated work and simplify Meter's readers and reports

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Meter consent](../measurement/README.md#meter-consent)

## Decision summary

Recognize two more ways agents launch other agents, separate launch parsing from assignment and validate saved reports once. I found 3,017 candidate replies in the December 11–13 sample. If all qualify, the share assigned to declared work rises from 70.4% to 82.2%. That is an estimate from one parent session per tool. I propose heavy review because the shipped reader would accept new evidence from provider logs, including a closing block in a text field.

## Context

I [traced 25,555 retained replies](../strategy/archive/2026-12-13-codex-meter-launch-evidence.md). Meter already counted the usage. It could not connect some replies to a plan. In Codex the parent recorded the launch in a different format. In Claude an agent launched ten children of its own. Meter skips launches inside child transcripts and expects a separate structured child ID that these results lacked.

The current [reader](../tools/_meter/readers.py) handles three providers in one 758-line function. The [scanner](../tools/_meter/scan.py) combines their read decisions in another 428 lines. Adding more cases there would make it harder to see what evidence each assignment requires.

## Proposal

1. **Recognize the Codex call and result.** Pair a native `spawn_agent` call with its successful structured result by call ID in a verified parent thread and project. Require the child's recorded parent, an exact match between the returned `task_name` and child `agent_path`, and the creation time inside the child header to fall within the call. Reject ambiguous reuse, conflicting records or a step change during launch. Keep the existing native launch route.
2. **Follow one more Claude generation.** Pair a nested Agent request and successful result by tool call ID and source message ID in the launching agent's transcript. Prefer a structured child ID. For the observed fallback, recognize only a single terminal `agentId` line followed by the complete usage block in the last result item. Require a matching independently counted child in the same approved source, session and project, with its work inside the call. The block shares a text field with the reply. Treat it as a clue only. If overlapping calls could put the reply on different steps, leave it unassigned. Reject duplicate identifiers, conflicting launchers and ambiguous matches. Ignore imitations in ordinary messages. Never add the summary's tokens.
3. **Keep one assignment rule.** The child's own declaration wins. For new evidence, leave replies before a known first declaration unassigned. Otherwise require an active step at launch. A nested child may inherit through one verified intermediate agent. Honor explicit ends at each contributing level and reject cycles. Preserve existing verified assignments across ordinary parent switches. Never fill a gap from time alone or restart inheritance after an end.
4. **Make refresh order irrelevant when evidence is available.** Join evidence in either arrival order, including when a retained child still lacks its launch. Reuse bounded context reads and recent recovery. Leave unverifiable work unassigned and report partial recovery where applicable. Keep existing consent, read limits, retention, daily totals and archive selection. Save no raw IDs, task names, log text or new side files. No automatic rewrite of archives.
5. **Separate the code by responsibility.** Move both providers' launch decoding into `dev/tools/_meter/launches.py` with no filesystem access. Keep matching in [delegation.py](../tools/_meter/delegation.py) and plan decisions in [stages.py](../tools/_meter/stages.py). Extract provider reads from the scan loop while keeping budgets and bookmarks under one owner. Give [summary.py](../tools/_meter/summary.py) a path for already validated input so saved day and archive reads avoid encoding and validating the ledger twice. Preserve public input validation, remote checks and output limits.

Proposed paths:
- `dev/tools/_meter/launches.py`
- `templates/skills/_lib/_meter/launches.py`

## Rationale

The Codex replay found 2,322 candidates. Of the replies before a child's first declaration, 283 would land on a different plan from that declaration. The ten nested Claude calls account for 695 more candidates. All shared one verified step. Time alone allowed 45 wrong pairings. I could not independently confirm intended work from child declarations for either group.

In one saved report read with Cairn Python 3.13.13, the second validation took 1.16 of 3.65 seconds. Removing that duplication has a measurable target. Provider format changes remain a maintenance cost.

## Alternatives considered

Earlier declarations alone help future dispatches but miss children that cannot identify themselves. Larger reads cannot create a missing field. Accepting a task name or a line of text alone could charge the wrong plan. Keeping today's behavior avoids new parsing at the cost of losing these links.

## Documentation / doctrine surface

Update the [human guide](../../docs/measuring-costs.md), [agent instructions](../measurement/README.md) and [installed instructions](../../templates/core/dev/measurement/README.md). Explain earlier declarations, supported launches and remaining gaps. Keep shipped and local Python identical. Register `templates/skills/_lib/_meter/launches.py` in [installer mappings](../../install/_scaffold/config.py) and the [layout catalog](../../install/_scaffold/layout_catalog.py), update the install lock and preserve the existing module selection. No new agent ceremony or doctrine change.

## Evidence / verification plan

Use the existing Meter, stage, report and package tests through the graph. Exercise both formats through refresh with disposable records split across reads. Compare saved and fresh assignments, archive rows, reply counts and weighted totals. Check that a forged closing block without independent evidence, a reused path and an ended ancestor leave work unassigned. Confirm the installed package loads and the scientific starter still omits Meter.

Replay available retained evidence read-only. Report new assignments, changed prior assignments and unresolved causes separately. Compare directly declared cases where available. Time the same saved report and check it still refuses malformed data. No percentage or timing target overrides correct attribution.

## Signals the change is wrong

A suggested match displaces a direct assignment, an ended step gains work, a quoted result alone assigns a reply, refresh order changes a complete match, or a saved report accepts input previously refused.

## Scope delta

None proposed.

## Review -- GPT-6.1 Terra (independent Proposal Reviewer) -- 2026-12-13

**Tier**: usual

The proposal would recover more delegated work while retaining conservative assignment rules and existing collection limits. I read commit `d553f908c`, the archived launch evidence, and the current `readers.py`, `delegation.py` and `stages.py` matching paths. I did not replay the private logs or run tests. The evidence is one parent session per provider; it establishes candidate links, not the intended plan for the newly assigned replies.

**Finding 1:** The Claude fallback treats a terminal line in the reply as a child ID, but a matching counted child in the same session and project does not independently prove that this call launched it. The evidence note records 45 other time-compatible pairings among ten overlapping calls. A reply could contain another real child's ID, while that child's actual launch is unavailable to the bounded read; the stated duplicate and conflicting-launcher checks cannot detect evidence they did not see. The proposed test covers a forged block without independent evidence, not this case. Specify what independent evidence excludes a wrong real child, or leave such links unassigned when it cannot; add a refresh test with a forged block naming a different independently counted, time-compatible child whose true launcher is outside the read. An explicit Maintainer disposition of the residual misattribution risk is an alternative.

**Finding 2:** The verification plan compares directly declared cases only "where available," but the evidence note says neither candidate group has independent declarations confirming its intended work. A larger assigned total can therefore look like success without measuring misattribution. Require reporting the number of independently comparable cases and disagreements for each provider, including zero; if no independent labels are available, state that accuracy remains unmeasured rather than treating the candidate percentage as observed correctness. This preserves the proposal's estimate and its uncertainty.

**Foundations:**

1. **Should this happen as framed?** Better coverage is useful if the evidence supports each assignment; the text fallback needs the distinction above.
2. **How does it fit the project?** The existing join and assignment functions already separate corroboration from stage decisions; the proposal preserves that boundary and the public validation and consent limits.
3. **Best alternative.** Keep current matching and encourage earlier declarations. It avoids accepting the new evidence but leaves existing gaps.
4. **What would show it wrong?** A direct declaration loses, an ended ancestor gains work, a false child link assigns work, or refresh order or saved-report validation changes the promised result.
