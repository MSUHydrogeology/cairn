# Plan: Consumer procedure after the tag

**Source proposal**: dev/proposals/archive/2026-11-20-claude-consumer-removal-pass.md
**Status**: awaiting-plan-review (ordinary and Security reviewers)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md

## Build summary

Describe how an agent can remove redundant tests and guidance after a release once the safeguards are in place.

The release guide will give the agent the boundaries, evidence checks, independent review, and an optional way to compare agent performance with and without a rule.

## Source proposal

Deliver outcome C of the accepted Consumer proposal and the evidence-stage procedure in the accepted optional trial proposal, `dev/proposals/archive/2026-11-25-codex-consumer-rule-trials.md`.

## Scope

Add an "After the tag" section in `release/RELEASE_PROCESS.md` using the accepted Consumer rules. Require a clean committed tree, preserve open-plan files and protected guards, and retain approval by proposal for rule removals on the listed surfaces. Keep one dated line per removal or restoration, naming evidence and what would disprove the call. An independent reviewer compares Git and the record. Preserve Security Review for protected tests and any existing review trigger.

State the four checks from outcome D as prerequisites for the first live pass. Until the approved protected list and required checks exist, the procedure cannot run. Moving a test to another stage waits for the approved test ladder. Keep the existing pre-cut sweep while the Consumer is unavailable and preserve the sweep's other jobs. The board retains the separate protected-list decision, checks, archive retirement and live pass.

The optional comparison applies only when ordinary evidence is inconclusive. Use the same task, starting state and model, verify which instructions and checks the agents actually applied, compare useful output and effort, and record when the comparison supports no inference. Reuse the pilot's lessons. No live pruning is authorized here.

**Reuse.** No code added. Use the release guide, the approved trial and Consumer proposals, and the existing archived pilot.

### Documentation / doctrine surface

Release-side procedure only. No change to installed instructions, graph, gates, review floors, archive retention or release authority. Update the release guide's source-owned promises for the new procedure.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Write the post-tag procedure, its start conditions and optional evidence comparison | Plan reviews | Release guide |
| C2 | Review, verify by reading and archive the procedure | Ordinary and Security Code Reviews | Focused prose evidence and board disposition |

## Acceptance criteria

- C1. An agent can identify an eligible change, distinguish an eligible removal from one needing a proposal or Security Review, record and restore a removal, and stop on a failing test, a protected item, work in an open plan, or missing start conditions. A reader can tell why an optional comparison is inconclusive.
- C2. The publication change leaves existing release checks in effect. A reader can trace the post-tag authority and evidence prerequisites to the accepted decisions, distinguish a permissible step from a prohibited one, and locate outstanding safeguards on the board.

## Verification

Run the relevant prose claim and link checks. Use static walk-throughs of an eligible redundant check, a failing test and a change blocked by a protected rule or missing start prerequisites. Reuse the prior pilot for the optional comparison. No test suites, changes to test membership or release commands are needed for this prose slice.
