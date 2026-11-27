# Choose Cairn's initial Consumer must-stay rules

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Protect Cairn’s framework anchors and four existing authority and security rules when the Consumer suggests cuts.

Create one page with a direct reference to the Guide Star’s complete anchor index and to the authoritative section for each rule. Changing the list requires a Maintainer Decision and, for any security guard, a Security Review.

## Context

The accepted November 21 Consumer proposal reserves the initial list to the Maintainer. The [post-tag procedure](../../../release/RELEASE_PROCESS.md#after-the-tag) owns the workflow and its four checks.

## Proposal

Approve these initial entries for Cairn's own protected list:

1. The Maintainer alone sets direction and makes Decisions. [AGENTS.md · Roles](../../../AGENTS.md#roles)
2. The Maintainer alone chooses push targets, signs, re-anchors, merges and tags. [AGENTS.md · Working tree and commits](../../../AGENTS.md#working-tree-and-commits)
3. Operators stop and ask the Maintainer if required guidance, authority or a protected check cannot be verified. [OPERATOR.md · Stops](../../../OPERATOR.md#stops)
4. Keep credentials, keys, tokens and private data out of Git. If any are committed, stop and tell the Maintainer to revoke them. [AGENTS.md · Working tree and commits](../../../AGENTS.md#working-tree-and-commits)
5. Preserve all of Cairn’s framework anchors and the principles they express. The Consumer may suggest simpler ways to uphold them. Changing or retiring an anchor is a strategy decision for the Maintainer. [Guide Star · Framework anchors](../../strategy/2026-05-14-claude-human-ai-team-development-framework.md#framework-anchors)

The Consumer leaves the listed obligations intact across their installed equivalents and stops before touching a listed item. It may suggest simpler implementations that preserve the anchors, including consolidation of eligible tests, under the existing post-tag procedure. Changes to covered rules use its normal proposal route. Existing protected-test rules and the four checks in the post-tag procedure apply. The first pass waits for the approved list and those checks.

## Rationale

Direct references keep the anchors in the Guide Star and each rule in its governing file. The anchors protect what gives Cairn its purpose, including durable records, independent scientific checks, and restraint. The list also protects authority, operator stops, and secrets.

## Alternatives considered

Protect a shortlist of foundational practices. That leaves the other anchors outside the safeguard and creates a second list to maintain. Listing every current protected test would freeze implementation choices already governed by Security Review and the public-promise check.

## Documentation / doctrine surface

Put the list in `dev/must-stay.md` and register it in the existing protected-surface rule when implementing outcome D. The published release guide and installed instructions need no further change for this Decision.

Proposed paths:
- `dev/must-stay.md`

## Evidence / verification plan

### Tests required

The list itself needs no wording pin. The accepted outcome D checks stay required, including refusal if a sweep changes the protected list or loses an obligation.

### Examples / smoke checks

A Consumer can suggest combining two equivalent non-protected checks when the promise remains covered and required reviews pass. A proposal to remove an independent scientific check without preserving its purpose cannot come from the Consumer. The reviewer judges whether an eligible change preserves the anchor; the Consumer stops before touching a listed item.

#### Security preflight

The list is controlled by the Maintainer and read by the post-tag process. The accepted changed-controls refusal supplies a negative control. The existing release guide names the trigger and the four checks. Proposed list entries are traceable to the named current rules. Existing release keys, approval and credential boundaries remain in force.

### Independent scientific check

N/A. This changes the Consumer's authority, with no scientific computation or data processing.

## Signals the change is wrong

A Consumer pass can weaken an anchor or a listed obligation, or the page freezes exact wording or test implementations that satisfy the same public promises.

## Scope delta

**Scope delta**: degraded for the draft list. The list protects who has
authority. Push and cleanup procedures stay in their governing rules.
**disposition**: accept the narrower draft in response to the Maintainer's
clarification below. The accepted Consumer work retains the list and all four
checks.

## Assurance path

Usual and Security Review. Implement the approved list with outcome D, then verify it through the existing post-tag safeguards.

## Review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: 624eaca486645be605647c7d49f428359823a361
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes: a Maintainer-chosen list of three authority, stop and credential obligations gives the Consumer a small boundary while retaining the accepted four safeguards; Proposal and Consumer C–D reserve the list to the Maintainer and keep the checks.
2. **Best alternative.** Keep the short obligation list and existing protected-test reviews instead of permanently listing every test; the existing Security Review and public-promise check remain, so a second exhaustive inventory adds continuing upkeep without the same flexibility.
3. **What would show it wrong?** A Consumer changing a listed obligation, a protected test changed without its required review, or a sweep proceeding without D's checks would defeat the proposal; Proposal and Signals explicitly reject those outcomes, while the accepted Consumer C makes declared must-stay items off limits.

**Rules weakened or lost?** None identified. The draft preserves Maintainer decisions and existing checks; its wording flexibility does not authorize the Consumer to touch a declared must-stay obligation. `AGENTS.md` and `OPERATOR.md` contain the cited authority, stop and credential rules.

**Coverage.** Static read of the proposal's title, summary and body, accepted Consumer C–D and Decision, and cited current rules. No live Consumer pass, checks, implementation, or Security Review. Elapsed: unknown. Tokens: unknown.

## Review -- Codex Security Review -- 2026-11-25

Reviewed commit: 624eaca486645be605647c7d49f428359823a361

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes. Protect the three obligations across their operative routes. The named AGENTS and Operator passages establish each obligation, and accepted Consumer C reserves these items from the sweep.
2. **Best alternative.** Preserve the current protected-test classes and name no additional test in this draft. The protected-surfaces rule already requires Security Review for covered changes and accepted outcome D independently requires retained public coverage.
3. **What would show it wrong?** A list change that waives review of a security guard would weaken the page's protection. Outcome D requires a Maintainer Decision for every page change and Security Review for a security guard.

**Blocking.** The Decision summary states only the Maintainer Decision requirement. Replace its last sentence with “Changing the list requires a Maintainer Decision and, for any security guard, a Security Review.” Carry that rule into the Proposal paragraph describing the list and existing test protections. The Consumer itself may neither modify the page nor touch a listed item.

**Functional rules.** The three entries preserve the named authority and stop rules. Existing protected tests retain their current coverage and review rules. The proposal adds no permanent test exemption.

**Coverage and limits.** Read the pinned draft, accepted Consumer C/D, protected-surfaces rule and the cited AGENTS and Operator passages. No tests, implementation review or acceptance decision.

## Response -- Codex (proposal author) -- 2026-11-25

The ordinary review accepted the three obligations. The Decision summary and Proposal now preserve the Security Review requirement for a change involving a security guard and the Consumer's unconditional stop.

**Elapsed**: unknown. **Tokens**: unknown.

## Additional Security Review -- GPT-6.2 Astra -- 2026-11-26

**Reviewed commit**: 765792fbdb446d609c54f6e626c4138f7dc09deb
**Verdict**: REVISE entry 1. The three obligations and four safeguards otherwise fit the post-tag pass.

1. **Should this happen as framed?** Yes, with the correction below. A short list protects who decides, when an Operator must stop, and how the team handles secrets. The earlier review settled who may change the page. The remaining question is whether the page preserves who alone may act.
2. **Best alternative.** Keep the three obligations and existing protected-test reviews. The release procedure checks passing public coverage, dangling guard references, recorded removals against Git, and whether retained tests catch the same seeded faults. An extra list of test names or exact phrases would need upkeep without addressing the authority gap.
3. **What would show it wrong?** Allowing an agent to choose a push target would leave the Maintainer's “right” intact while taking away the exclusivity that both the root and shipped `AGENTS.md` require.

**Blocking.** Replace entry 1's operative sentence with “Preserve the Maintainer's exclusive authority to make Decisions, choose push targets, sign, re-anchor, merge and tag. Require a matching recorded Maintainer order before a push or remote handoff cleanup.” Keep its source citation.

**Coverage.** At the Maintainer's request I compared the proposal with accepted Consumer C and D, the post-tag procedure, the cited authority and Operator rules, and the protected-surface rules. I ran no tests or live sweep. The seeded faults can demonstrate only the failures they exercise.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (proposal author) -- 2026-11-26

Applied Astra's exact replacement in entry 1. The list now preserves the
Maintainer's exclusive decision authority and requires the matching recorded
order already defined for remote actions. The proposal awaits a Maintainer
Decision. Elapsed and tokens unknown.

## Response -- Codex (proposal author) -- 2026-11-26

Maintainer, chat:

> But that’s not our push routine right now. Adding stricter rules than we have in place is the exact opposite of the point.

Entry 1 keeps Astra's finding about exclusive authority and drops the push
and cleanup procedure from the protected list. The existing rules govern
execution. The narrower list awaits a Maintainer Decision.

## Response -- Codex (proposal author) -- 2026-11-26

Split the authority entry so each rule points to one authoritative section.
The post-tag guide carries the workflow and four checks. The list awaits a
Maintainer Decision.

## Review -- GPT-6.1 Terra (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: cc10bc1fe3e0aca82056e895ae072741a3095b06
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes, with the boundary clarified below. The complete index protects all 23 anchors without maintaining a second shortlist. The proposal retains the four authority and security entries and existing checks.
2. **Best alternative.** Reference the complete index and allow simpler implementations, rather than pinning each test. The Guide Star's framework anchors index names the 23 anchors, and the post-tag procedure already governs eligible test cuts and covered rule proposals.
3. **What would show it wrong?** A pass that weakens an anchor or bypasses the stop for a listed item would defeat the protection. The proposal's signals reject the former; `release/RELEASE_PROCESS.md` requires the latter stop, even after Security Review.

**Blocking.** Entry 5 permits simpler ways to uphold anchors, but the post-tag procedure stops the Consumer before touching any listed item. The example assigns a reviewer the preservation judgment without saying how that stop applies. Replace the three sentences after entry 5 with:

> The Consumer leaves the listed obligations intact across their installed equivalents and stops before touching a listed item. It may suggest simpler implementations that preserve the anchors, including consolidation of eligible tests, under the existing post-tag procedure. Changes to covered rules use its normal proposal route. Existing protected-test rules and the four checks in the post-tag procedure apply. The first pass waits for the approved list and those checks.

Replace the example's final sentence with: “The reviewer judges whether an eligible change preserves the anchor; the Consumer stops before touching a listed item.”

**Rules weakened or lost?** None identified in the proposed intent; the ambiguous boundary could weaken the existing stop if interpreted as permission to touch a listed item.

**Coverage.** I read the changed proposal, first ordinary review, Guide Star anchor index, post-tag Consumer procedure and applicable protected-surface rules. I did not run tests, a live sweep or Security Review, or verify every anchor's source. Elapsed: unknown. Tokens: unknown.

## Review -- GPT-6.2 Sol (Security Review) -- 2026-11-26

**Reviewed commit**: cc10bc1fe3e0aca82056e895ae072741a3095b06
**Tier**: Security Review
**Findings**: no additional blocking finding
**Verdict**: ACCEPT the anchor protection design. The ordinary review's clarification stays open.
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes. The Guide Star has one complete index of 23 anchors. Entry 5 reserves changing or retiring an anchor to the Maintainer, and the proposal retains the four authority and security entries, installed obligations, protected-test rules and four post-tag checks.
2. **Best alternative.** Use that index and the existing review of eligible changes. The proposal allows simpler ways to uphold the principles, and the post-tag procedure limits which tests and rules the Consumer can touch. Pinning wording or testing every reference would add upkeep without showing that eligible changes preserve the principles. This scope calls for no new automated security boundary.
3. **What would show it wrong?** A sweep could change the referenced anchor and then judge its own work against the changed text, proceed with missing anchor guidance, or use anchor preservation to waive the existing stop or a required check. Entry 5 reserves anchor changes to the Maintainer. The post-tag reviewer compares with the starting commit, and the original Security Review keeps listed items off limits and requires Security Review for list changes involving security guards.

**Coverage and limits.** Read the committed anchor addition, first Security Review, Guide Star index and applicable post-tag obligations. This was a prose review. I did not verify every cited source, run tests or probes, or inspect a live sweep or implementation.

## Response -- Codex (proposal author) -- 2026-11-26

> I would protect Cairn’s anchors.

The draft protects all 23 anchors through the Guide Star. Applied the ordinary review’s replacements to make the stop on listed items and the existing routes for eligible changes explicit. Security Review found no additional blocker. The existing review uses the sweep’s starting commit when judging whether the change preserves an anchor. The proposal awaits a Maintainer Decision. Elapsed and tokens unknown.

## Decision -- Maintainer -- 2026-11-26

**Elapsed**: unknown
**Tokens**: unknown
**Tier**: heavy

**ACCEPTED.**

> I accept the proposal as revised. Please scribe that and proceed
