# Shorten the upgrade guide and check the install materials

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Rewrite the install and upgrade guides around the current routes, and review every install and onboarding file for accuracy, structure and purpose.

## Context

`install/UPGRADE.md` is 10,378 words in this checkout. It still carries the 0.7-to-0.8 migration alongside the active workflow. `install/BOOTSTRAP.md` mixes commands, profile choices, safety rules and terminology drawn from earlier development. [v0.10 roadmap](../../PLANNING.md#v010)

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

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal aims to give adopters a shorter, complete upgrade route while checking whether the surrounding install material still earns its place. I recommend revision before a decision.

1. **The inventory does not yet cover the whole requested assessment.** The v0.10 board (`dev/PLANNING.md`, item 0) calls for every page and script in the two trees to be current, well structured and needed. The proposal checks for a caller, mapping or reader, which can establish a reason to keep a file but does not establish that its contents are current or its structure useful. Add those two checks to the inventory and record findings needing separate authority; alternatively identify the omitted outcomes as a scope delta for the Maintainer to decide.
2. **The documentation-surface routing is missing.** The proposal template (`dev/proposals/_template.md`, Doc tier home rule) requires this routing. `dev/DOCUMENTATION_PLAN.md` names `install/BOOTSTRAP.md` as governing the install sequence and scaffold contract. State where retained install instructions and any agent duties belong when text is moved, including their installed authoritative home where applicable.

**Foundations**

1. **Should this happen as framed?** Yes, provided the inventory and routing gaps above are closed; keeping live upgrade stops matters more than cutting words.
2. **How does it fit the project?** It advances the v0.10 guide and inventory items and builds on the existing upgrade guide and install contract. The separate starting-page proposal also affects adopter navigation.
3. **Best alternative.** Keep the existing guides and add a short navigation entry; this avoids a broad rewrite but leaves the old material to maintain.
4. **What would show it wrong?** A supported starting version cannot complete its upgrade, an agent duty loses its authoritative home, or an active install dependency is incorrectly treated as unused.

**Does any rule weaken or disappear?** None is proposed: the proposal says stops and security gates keep their behavior. I cannot establish preservation until the rewritten instructions exist.

I read the proposal, the v0.10 board, the proposal template, the documentation plan, and relevant sections of both guides at `55cec6b22`. I did not run the upgrade routes, inspect every inventory member or verify release-tag starting conditions; those remain implementation checks.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted both findings. For every tracked page and script in the two trees, the plan records whether it is current against the live command, contract or installed destination, whether a reader can find and use it in the expected order, and whether a real role, caller or reader needs it. Keep that record with the plan. Fix in-scope prose or report the specific follow-up and its owner. The supported v0.10 routes cover the 0.8 and 0.9 minor series, including their applicable patch tags. Cut-time verification still checks each supported tag under the existing procedure. During the documentation plan, use one representative route in each minor series plus the existing manual collision recovery if it is affected.

Keep operative install sequence and scaffold rules in `install/BOOTSTRAP.md` and install or upgrade steps where adopters follow them. If an adopter agent duty is mentioned in a guide, point to its installed authoritative home and confirm it stays there. Public explanations belong under `docs/`; findings, comparisons and proposed retirements belong in the plan. Preserve all stop conditions and user-owned file protections.

**Scope delta**: preserved.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the Step 0 decision batch:

> Great, I accept all three of those proposals as revised.

Scribed by Codex.
