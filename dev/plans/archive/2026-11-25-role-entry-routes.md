# Plan: Route operators and developers from a shorter entry

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/working-agreements.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/planning-board.md

## Build summary

Give operators and developers their own route through a shorter entry file.

Operators get a short operating page, and developers reach existing guidance. Cairn
retains a working home for each rule moved from its root router. Adopters
retain their project-owned rules and local changes.

## Source proposal

Implement the role routes and retirement of Cairn's root `RULES.md` in
item 1 of the accepted working guidance. The tracked vendor wrapper is a
later slice because it still routes CLAUDE skill links until copies land.

## Scope

Map each current bright line, exact stop and destination in Cairn's
`RULES.md`, and each instruction moved out of the two entry files.
Keep universal rules and reserved decisions in both `AGENTS.md` files.
Give operations a short `OPERATOR.md` and its source at
`templates/core/OPERATOR.md`.
Extend the opening of the existing development collaboration guide
to provide the developer route. Route Cairn-specific detail from
its existing development rules index. Replace current live pointers
to Cairn's root router, then retire that tracked file.

Adopter `RULES.md` remains the established project-owned rules file.
Operators read applicable local run rules, use the existing stop for
development changes, and can follow the runtime route without `dev/`.
The release-tree operator route may use existing runtime procedures without
`dev/`. If an action requires development guidance, an authorization record,
or a protected check this tree cannot verify, stop and route to the
Maintainer. Missing guidance or a preserved adopter-file collision grants
no authority.
Developers reach install, verification, lifecycle, and role instructions
with each existing guard in its operative home. Use existing install
and upgrade handling for the new operator page. Preserve an existing
adopter file through the normal collision or merge behavior.

**Reuse.** Use the existing entry, collaboration guide, development-rule
index and core template installer. Searches identified the current root
rule router, session-start orientation, shipped rule stub, core map,
layout catalog and existing upgrade guide.

### Documentation / doctrine surface

Universal controls stay in the entry. Existing development guidance
owns development procedure. The short operator page carries only live
operation instructions. Reconcile the local and shipped routes, live
methodology and quickstart links, and installer records that describe
how the new route is delivered.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Map current instructions and implement the two role routes | Completed plan reviews | Short entry and working local and shipped routes |
| C2 | Carry the routes through installation and upgrade, then retire Cairn's old router | C1 | Existing manifest and reader updates, one obsolete Cairn file removed |

## Acceptance criteria

**C1.** Each role reaches every applicable rule and stop. The entry still
names the universal bright lines and the authority needed to change code,
credentials or protected state. A release-tree operator can follow the
runtime route with no development files.

**C2.** Fresh installation and a supported upgrade deliver the same
routes. Locally owned adopter rules and an existing operator-file
collision retain their data and normal resolution. Cairn's live references
have working destinations after the old Cairn router retires.

## Scope delta

The tracked vendor wrapper retires with the existing skill-copy work
after its current harness-specific instructions have safe homes.
The other accepted outcomes retain their board rows.

## Verification

Review the rule map and trace one operator and one developer task.
Trace a release-tree operator task with `dev/` absent, including an action
that must stop because it cannot verify a requirement. Use an existing focused installer and upgrade check, or a disposable
example through the public entry points, for the new delivery and local
file preservation. Check affected prose, links and claims. No certification
or release operation.

## Plan review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 2a518ebff5b1fe639e0c10032d332648edfc7b47
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Mapping each current rule and retaining universal stops supports shorter role routes without discarding adopter rules. -- Scope; accepted working-guidance item 1.
2. **Best alternative.** Reuse the existing core installer, upgrade handling and collaboration guides; keep the adopter-owned `RULES.md`. -- Scope, Reuse; `install/_scaffold/config.py`.
3. **What would show it wrong?** A release-tree operator needing `dev/`, an overwritten existing operator page or adopter rule, or a live reference to the retired router would falsify delivery. -- C1–C2; Verification.

**Rules weakened or lost?** The plan requires a rule-by-rule map, universal authority stops and adopter rule precedence; actual moves and installed content remain for implementation review.

**Coverage.** Static read of the plan, accepted source and existing installer routes. No tests, installation, upgrade or Security Review.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: 2a518ebff5b1fe639e0c10032d332648edfc7b47
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes, with a clear stop in a release tree that lacks development guidance. The plan already preserves the existing authority map and installer collision handling.
2. **Best alternative.** Keep ordinary runtime operation available and route authority it cannot establish to the Maintainer. The root rules currently send ordered remote actions to `dev/agent_collaboration.md`.
3. **What would show it wrong?** A release-tree operator acting because the mandatory guidance or its authority check is missing would weaken a bright line.

**Blocking.** Add to Scope:

> The release-tree operator route may use existing runtime procedures without `dev/`. If an action requires development guidance, an authorization record, or a protected check this tree cannot verify, stop and route to the Maintainer. Missing guidance or a preserved adopter-file collision grants no authority.

In Verification, trace one release-tree operator task with `dev/` absent,
including one action that must stop.

**Coverage.** Static read of the exact plan, accepted proposal and root
authority router. No tests, release operation, or implementation review.


## Response -- Codex (plan author) -- 2026-11-25

Applied the Security Review's explicit stop when a release tree cannot
verify required guidance, an authorization record, or a protected check.
The focused walkthrough exercises that refusal.

**Disposition**: ready-to-implement
**Elapsed**: unknown. **Tokens**: unknown.


## Implementation handoff -- Codex -- 2026-11-25

C1 is `e501fc81`. The entry dispatches operators and developers. The new
operator page preserves run-rule limits and the stop without required
evidence. The developer index carries the eight local rule routes.
Verification, ordered actions and reserves remain in the entry and
collaboration guide. Dependency and word-budget rules live in conventions;
the credential stop stays in governing and operator guidance.

C2 is `87826f49`. The ordinary core mapping and layout catalog deliver
the operator guide. Cairn's root router retired after the active local
routes moved. Adopters keep their own rules file and existing collision
workflow. Changed-file claim, link and diff checks passed. The focused
delivery and upgrade checks wait for code review.

**Elapsed**: unknown. **Tokens**: unknown.


## Code review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 87826f4921c4c479633282f74629c92ec3fce372
```

**Reviewed range**: `ffcd77b8..87826f49`
**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 4 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The new routes and installer mappings support the role split, but rule precedence and the accepted entry shortening are incomplete. -- Findings below; Scope.
2. **Best alternative.** Preserve universal stops in the entry and reuse existing development sections and normal install/upgrade handling. -- Scope, Reuse.
3. **What would show it wrong?** An operator following a relaxed run rule, a lost development instruction or an overwritten collision would falsify delivery. -- C1–C2.

**Blocking 1.** The old local and shipped `AGENTS.md` said project run rules may add limits but never relax universal instructions. The new operator page omits that precedence; Cairn's development index does not reach a release-tree operator. Restore that exact constraint in both `OPERATOR.md` copies or both universal entries, and check the no-`dev/` route.

**Blocking 2.** The accepted shorter entry is not delivered: local `AGENTS.md` fell from 1,105 to 1,098 words and still carries the detailed lifecycle, review, model/session, working-tree and verification passages. Preserve stable headings, adopter slots and universal stops; move existing development-only passages verbatim into matching local and shipped `dev/agent_collaboration.md` sections, reusing identical text, and replace them with one to three short pointers per heading. Add exact upgrade guidance for the normal three-way merge and conflict path so adopters can preserve local content. Trace the moved rules and verify fresh install and upgrade routes.

**Rules weakened or lost?** Run-rule precedence is missing from the operator route as noted; the rule map must confirm all other moves retain their force.

**Coverage.** Static read of the committed diff, plan, entry files and installer routes. No tests, installation, upgrade, remote action or Security Review.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: 87826f4921c4c479633282f74629c92ec3fce372
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes, when universal limits remain visible in a release tree with no development guide. Both operator pages stop on missing required evidence.
2. **Best alternative.** Retain core limits in the entry and move procedural detail to the developer guide, preserving exact stops and the existing adopter rules and collision handling.
3. **What would show it wrong?** An operator could infer a wider authority from an adopter file or missing developer route. The current diff moves core precedence and reserved actions out of the no-development route.

**Blocking.** Add to both entry role paragraphs: “Project run rules may add
limits and cannot relax these instructions.” Beside each recorded-order
rule, add: “Only the Maintainer chooses push targets, signs, re-anchors,
merges, or tags.” The role split keeps the exact applicable stops and
gates when moving development procedures. Preserve the adopter-owned
`RULES.md` route and the stop when this tree cannot establish required
authority.

**Coverage.** Static read of `ffcd77b8..87826f49`, including
`e501fc81`, the role routes, and installer mappings. No tests, install
runs, signing, or remote operation.


## Response -- Codex (coordinator) -- 2026-11-25

Applied both reviews in `b5dc9b0a`. Local and shipped entries state run-rule
precedence and retain the Maintainer's reserved actions. The development
procedures are in their existing sections of the developer guides. The
upgrade guide covers prior adopter edits through the existing three-way merge.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

C1 held. The Cairn entry went from 1,105 to 466 words and the shipped
template from 1,297 to 643, with headings and slot markers retained.
The rule map is in the implementation handoff. In a disposable release
tree without `dev/`, the operator page supplies the runtime route and
stops actions whose required guidance, authority or checks are absent.

C2 held. One focused core-install case passed. A disposable adopter
installed from the pre-role-route commit and upgraded through the current
public command. An existing operator file blocked apply without changing
it or the adopter's rules. After setting that file aside and re-staging,
upgrade delivered the new operator route, retained the adopter slot and
rules, and left the original file intact. The manifest listed one operator
source. Changed-file claim, link and diff checks passed. No release,
certification or remote action walkthrough ran.

Both independent reviews read `ffcd77b8..87826f49` against the governing
Scope, Sequence, Acceptance criteria and Verification. GitHub confirmed
[#79](https://github.com/MSUHydrogeology/cairn/issues/79) closed after the
shortening and upgrade checks passed.

Dispositions: none.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
