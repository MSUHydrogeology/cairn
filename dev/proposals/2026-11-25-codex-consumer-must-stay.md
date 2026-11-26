# Choose Cairn's initial Consumer must-stay rules

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Protect three obligations when the Consumer looks for redundant rules and tests after a release.

Create one short protected page for Maintainer authority, operator stops, and keeping secrets out of Git. The list gives the Consumer a clear boundary while leaving other candidates available for review. Changing the list requires a Maintainer Decision and, for any security guard, a Security Review.

## Context

The accepted November 21 Consumer proposal reserves the initial must-stay list to the Maintainer. The post-tag procedure is ready. The first live pass still needs that list and the four accepted safeguards.

## Proposal

Approve these initial entries for Cairn's own protected list:

1. Preserve the Maintainer's exclusive authority to make Decisions, choose push targets, sign, re-anchor, merge and tag. The existing working rules govern how those actions are carried out. Source: `AGENTS.md`, “Roles” and “Working tree and commits.”
2. Preserve the Operator stop when required guidance, authority or a protected check cannot be established. Source: `OPERATOR.md`, “Stops.”
3. Preserve the rule against committing credentials, keys, tokens or private data, and the requirement to stop and alert the Maintainer for revocation if that happens. Source: `AGENTS.md`, “Working tree and commits.”

The list protects the stated obligations across their current routes and installed equivalents. Changing the list requires a Maintainer Decision and, for a security guard, Security Review. The Consumer cannot change the list or touch any item on it. It does not protect specific wording. Designate no additional test as permanently exempt on day one. Existing protected tests still require their current Security Review before any allowed change, and every promise still needs a passing public check. Maintain the accepted protected-page and four-check implementation scope; no live pruning is part of this Decision.

The four safeguards already approved for a live pass still apply:

1. Keep a passing public test for every promise and the decision sentence for every decision.
2. Check that nothing still names a removed test or rule as a guard.
3. Account for every removed test case and rule in Git's comparison with the starting commit. Refuse changes to the protected list, security manifest, security test tier, gate manifest or AST baseline that records protected code structure.
4. Compare the old and retained tests on a small set of deliberately introduced faults. The retained tests must still catch the faults the old tests caught.

The first post-tag pass waits for the approved list and all four safeguards. A missing or failed check stops closeout.

## Rationale

These three obligations preserve the boundaries the Consumer is least able to judge from a comparison of speed or quality on a small task. The short list leaves routine wording, evidence and workflow improvements available.

## Alternatives considered

Start with an empty list and rely on ordinary Security Review. That gives the Consumer more discretion over authority and credential rules. Listing every current protected test would freeze implementation choices already governed by Security Review and the public-promise check.

## Documentation / doctrine surface

Put the list in `dev/must-stay.md` and register it in the existing protected-surface rule when implementing outcome D. The published release guide and installed instructions need no further change for this Decision.

Proposed paths:
- `dev/must-stay.md`

## Evidence / verification plan

### Tests required

The list itself needs no wording pin. The accepted outcome D checks stay required, including refusal if a sweep changes the protected list or loses an obligation.

### Examples / smoke checks

A Consumer can suggest combining two equivalent non-protected checks when the promise remains covered and required reviews pass. A proposal to remove the stop for missing authority cannot come from the Consumer.

#### Security preflight

The list is controlled by the Maintainer and read by the post-tag process. The accepted changed-controls refusal supplies a negative control. The existing release guide names the trigger and the four checks. Proposed list entries are traceable to the named current rules. Existing release keys, approval and credential boundaries remain in force.

### Independent scientific check

N/A. This changes the Consumer's authority, with no scientific computation or data processing.

## Signals the change is wrong

A Consumer pass can change a listed obligation, or the page freezes exact wording or test implementations that satisfy the same public promises.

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
