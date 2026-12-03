# Shorten the upgrade guide and check the install materials

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Rewrite the upgrade and bootstrap guides around the steps adopters actually take, then check that every install and onboarding file has a current purpose.

## Context

`install/UPGRADE.md` is 10,378 words in this checkout. It still carries the 0.7-to-0.8 migration alongside the active workflow. `install/BOOTSTRAP.md` mixes commands, profile choices, safety rules and terminology drawn from earlier development. [v0.10 roadmap](../PLANNING.md#v010)

## Proposal

Keep direct upgrade instructions for the 0.8 and 0.9 minor series in the v0.10 guide, using the supported patch tags and exact starting conditions from the release instructions. Route an older adopter to the tagged guide for the next supported hop. Keep one reference section for staging, collision recovery, verification and rollback. Replace internal labels in the bootstrap guide with the action and why it matters. Check every tracked file in `install/` and `templates/onboarding/` against a current caller, install mapping or reader. Fold safe copy edits into the same work. Name any necessary relocation, file retirement or behavior change separately before seeking authority for it.

## Rationale

Adopters need a short path through the process. The targeted inventory catches stale instructions and unused material without using a page count as a reason to remove a live contract.

## Alternatives considered

Keeping all old instructions on the current page makes every adopter read around them. A separate migration tool would add maintenance without solving navigation.

## Documentation / doctrine surface

Edit `install/UPGRADE.md`, `install/BOOTSTRAP.md` and confirmed stale prose in the assessed trees. The installer, supported upgrade policy, stops and security gates keep their current behavior. Use the existing prose checks and the current Cairn Plain Language standard.

## Evidence / verification plan

Trace the fresh install and both supported upgrade routes through their published examples, including a regular-file collision and recovery. Check each named file’s current consumer or reason for keeping it. Run scoped links, claims and command-snippet checks. Use existing upgrade smoke cases only if a command or operational instruction needs that evidence.

## Signals the change is wrong

A supported adopter cannot find a complete procedure, a required stop disappears, or the inventory marks an active dependency as unused.

## Scope delta

**Scope delta**: preserved.
