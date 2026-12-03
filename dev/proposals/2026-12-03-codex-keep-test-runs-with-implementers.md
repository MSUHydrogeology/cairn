# Keep existing test runs with the implementer

**Author**: Codex (Strategy)
**Status**: awaiting-review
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

Make the focused clarification in `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`, where each already explains review evidence. This applies the existing test-once rule to the review role. The issue documents one observed incident. If review finds a new doctrine obligation here, apply [the existing evidence gate](../../docs/methodology/rationale.md#how-the-doctrine-evolves-under-evidence) before adoption.

## Evidence / verification plan

Walk through three short cases in review: a passing existing check, a missing check, and a reviewer-written probe. Confirm that the installed guidance assigns each correctly and keeps the security exceptions. Use the existing prose checks. No wording test.

## Signals the change is wrong

Ordinary reviews repeat the developer's tests, or an existing independent check loses its trigger.

## Scope delta

**Scope delta**: preserved.
