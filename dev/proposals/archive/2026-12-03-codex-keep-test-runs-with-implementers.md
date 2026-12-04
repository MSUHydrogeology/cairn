# Keep existing test runs with the implementer

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/working-agreements.md

## Decision summary

Have reviewers assess the test evidence already available and send missing checks back to the implementer.

## Context

[Issue #111](https://github.com/MSUHydrogeology/cairn/issues/111) reports a reviewer rerunning 11 test files in an adopting project. The adopter added a local rule in response. Cairn already says to run the fewest tests that show a change is right, once. The review sweep says evidence may come from what the reviewer has read, run or checked. Read together, the two passages leave the assignment of existing test runs unclear.

## Proposal

Clarify the division of work under “The review sweep” in the collaboration guide and its installed copy. Implementers run the existing tests and report the result. Reviewers read the report or applicable graph evidence, check whether it covers the claim, and write a finding if evidence is missing or inadequate. The implementer closes that finding. A reviewer may exercise the changed behavior directly or write a focused new probe when it answers a separate question. Record what the probe established in the review and discard it unless the finding warrants a permanent public-promise test.

Retain existing independent security checks and the existing provisions for a Security Review's named run or planted case. No new template field, runner restriction or review stage.

## Rationale

Reusing applicable results saves time. Reviewers still independently judge whether the evidence proves what the change promises.

## Alternatives considered

Keep the adopter's local clarification only. That leaves the same ambiguity in Cairn's installed guidance. A tool that blocks reviewers from running pytest would add role tracking and could block a required independent check.

## Documentation / doctrine surface

Make the focused clarification in `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`, where each already explains review evidence. This applies the existing test-once rule to the review role. The issue documents one observed incident. If review finds a new doctrine obligation here, apply [the existing evidence gate](../../../docs/methodology/rationale.md#how-the-doctrine-evolves-under-evidence) before adoption.

## Evidence / verification plan

Walk through three short cases in review: a passing existing check, a missing check, and a reviewer-written probe. Confirm that the installed guidance assigns each correctly and keeps the security exceptions. Use the existing prose checks. No wording test.

## Signals the change is wrong

Ordinary reviews repeat the developer's tests, or an existing independent check loses its trigger.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal keeps an independent judgment of evidence while assigning existing test runs to the implementer. I read the committed proposal and both collaboration guides, the testing and working agreements rules, and the proposal template. I did not run tests or inspect the issue itself.

**Finding:** The evidence plan asks review to confirm that the installed guidance assigns three cases correctly, but the guidance does not yet contain the proposed clarification (`templates/core/dev/agent_collaboration.md`, “The review sweep”). A proposal review can assess the intended assignment, but cannot confirm the eventual text. Close this by assigning the three-case walkthrough and security-exception check to implementation verification against both changed guides; the proposal review can evaluate the cases in principle.

**Foundations**:

1. **Should this happen as framed?** Yes: a passing applicable check can be assessed from its report, a missing check becomes a finding for the implementer, and a separate reviewer probe can investigate a different question.
2. **How does it fit the project?** It clarifies the test-once rule in `dev/rules/testing.md` and preserves the existing independent security provisions in `dev/agent_collaboration.md`.
3. **Best alternative.** Leave the guidance as it is and rely on reviewer judgment; that avoids another instruction but leaves the reported ambiguity.
4. **What would show it wrong.** An independent check loses its trigger or reviewers cannot investigate a distinct concern without repeating an existing run.

**Does any rule weaken or disappear?** The proposed division restricts ordinary reviewers' use of existing tests; it explicitly retains independent security checks and allows distinct probes. The final wording remains to be checked after implementation.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted the finding. The proposal review checked the division of work in principle. After the edit, the implementer walks the three cases through both the Cairn and installed guides, checks that each assigns the right owner, and verifies that the existing independent security exceptions still apply. Use the prose checks and keep the light tier. This clarifies the existing test-once rule. If implementation would add a doctrine obligation beyond that clarification, bring it back under the existing evidence gate.

## Decision -- Maintainer -- 2026-12-03

**Tier**: light

**ACCEPTED.** Maintainer, in chat responding to the seven-proposal decision list:

> I accept these proposals as well.

Scribed by Codex.
