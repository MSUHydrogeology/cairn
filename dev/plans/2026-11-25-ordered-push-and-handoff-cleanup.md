# Plan: State who can carry out an ordered push or handoff cleanup

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/working-agreements.md, dev/rules/protected-surfaces.md, dev/rules/planning-board.md
**In brief**: Give an agent a clear way to verify a specific push or cleanup order and tell which actions still belong to the Maintainer.

## Build summary

Cairn and its adopters get one place to read the limits of a Maintainer's
order. Short pointers replace conflicting push wording. An authorized
order covers one named actor, operation, and exact target.

## Source proposal

Deliver authority guidance in item 4 and the Maintainer's recorded
delegation limits in the accepted Step 3 working-guidance proposal.

## Scope

Put the operating rule in the local and shipped collaboration guide.
Update the current entry, Cairn's root rule and its board rules to point
to that rule where they now describe authority. Keep adopter-owned
rules and their precedence. An expressly recorded order may allow a
named agent to perform a push the Maintainer has selected or a specific
remote handoff cleanup. The order names the actor, action, exact remote
and ref or exact artifact, and limits. Preserve applicable checks.
The agent confirms that the instruction matches the operation before
acting. The Maintainer retains Decisions, signing, re-anchoring,
merging and tagging. The procedure delegates no authority to choose a
target and creates no new tool or record.

Preserve the narrower stop in drain mode and the existing rule that
goodnight supplies no push authority. Update active explanatory wording
where it conflicts. This plan tests the guidance on examples with no
real remote operation or signing.

**Reuse.** Use the existing collaboration guides and the current
authorization and handoff records. Searches found the universal entry,
`RULES.md`, the local planning-board rule and session-start limits.

### Documentation / doctrine surface

The applicable universal rule stays in each entry file. Detailed
execution guidance belongs in the existing agent collaboration guide.
Carry the local and shipped guidance together; reuse existing install
routes.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | State the exact delegation and remove conflicting live wording | Completed ordinary and Security plan reviews | Local and shipped authority guidance |

## Acceptance criteria

**C1.** A reader can identify a specific authorized actor, operation,
target and limit. A matching scenario follows existing gates. A
missing instruction, another ref, cleanup of another artifact, signing,
re-anchoring, merge, tag or Decision remains outside the order. Drain
and goodnight impose their existing restrictions. Fresh install and
existing upgrade guidance lead to the same rule.

## Scope delta

Item 4 implements the exact accepted delegation. The entry migration,
installer and role routes follow their separately planned work.

## Verification

Walk one positive and one refused authorization scenario with no actual
push, cleanup or signing. Read the installed and local routes for parity,
and use the narrow existing install guidance check only if its output
changes. Check the changed prose, links and claims. No release operation
or broad suite.
