# Remove expired plan references from shipped files and tests

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Replace proposal names and plan-stage labels in shipped files and tests with the behavior or rule a reader needs today.

## Context

`dev/rules/conventions.md` puts lifecycle details in development records. The roadmap estimates affected citations in roughly 60 shipped files and 45 test files. A current file that depends on an old plan name makes plan retirement harder. [v0.10 roadmap](../../PLANNING.md#v010)

## Proposal

Inventory the tracked shipped sources and tests using the existing install and release mappings. Replace citations by exact patch: a test names its public promise and a guide points to the live rule or procedure. Remove historical labels that convey no meaning. Retain meaningful version labels, decisions in archive records and real release provenance. Make source/twin changes together where both exist. Put a short disposition in the plan for a citation that still serves an active purpose.

## Rationale

Cairn should remain understandable to an adopter who has none of its development history. Removing stale dependencies also unlocks safe folder moves.

## Alternatives considered

A blanket word replacement is fast but can erase real meaning. Keeping all references preserves backstory at the cost of usable standalone guidance.

## Documentation / doctrine surface

This work changes prose and comments in the named inventory. It leaves executable behavior and document promises intact. Change a machine-read marker only under its own explicit scope and checks.

## Evidence / verification plan

Run a known-positive search before auditing the inventory, then a residual search. Use scoped claim, link and snippet checks. For touched test Python, compare behavior-bearing syntax before and after. Run named cases only if a test’s executable expectation actually changes.

## Signals the change is wrong

An old plan is still needed to follow a shipped instruction, or a replacement loses a required check, condition or promise.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra -- 2026-12-03

**Tier**: usual

**ACCEPT.** Replacing expired development references with current rules makes
shipped guidance usable without Cairn's development records. I read the
proposal and `dev/rules/conventions.md` at `55cec6b22`; I found no material
objection to the proposed inventory and exceptions. I did not inventory every
file or run the proposed searches or checks.

**Foundations**:

1. **Should this happen as framed?** Yes, with exact patches and preservation of active provenance and machine-read contracts.
2. **How does it fit the project?** The conventions already say shipped files and tests must not cite plans, proposals or strategies.
3. **Best alternative.** Keep references that still serve a documented purpose and otherwise leave existing text alone.
4. **What would show it wrong.** Losing a rule, condition, check or meaningful provenance in the replacement.

No rule text is proposed for deletion. The actual replacements need their
normal review; their effect on instructions cannot be judged before they exist.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted the review. The draft addresses stale references in prose or comments, with a check against dropping active rules or test promises. A machine-read marker or necessary historical reference stays in place unless separately scoped.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the Step 1 and Step 2 decision batch:

> Each of those proposals seems in order. I accept each of them according to your recommendations.

Scribed by Codex.
