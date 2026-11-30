<!-- The proposal template. Copy everything below the rule into
     `dev/proposals/<YYYY-MM-DD>-<author>-<slug>.md`, replace each prompt with
     your answer (or `N/A`), and re-read this file before writing. -->

# Proposal template

<!-- promises: Gives authors one Decision summary and the fields needed to record the proposed change, choices and material costs. -->
Written in [Cairn Plain Language 1.0](../agent_collaboration.md).

A proposal is about 1,000 words; longer explanation belongs in docs or rules.
It is the lasting record of why a change was made, so it says what changes,
why, what else was considered, and what would show it was a mistake. A change
that is not substantive (no new abstraction, cross-cutting refactor or contract
change) needs no proposal; make it and say so in the commit. Statuses, reviews
and decisions follow `dev/agent_collaboration.md`. Write in Cairn Plain Language
(`dev/agent_collaboration.md`).

Additional triggers this project treats as non-trivial:

<!-- cairn:slot triage-extra-triggers -->
(Adopter-specific triage triggers beyond the general list above — e.g.
a domain assumption class the project guards, or a protected-contract
registry. Fill with your project's extra "open a proposal when…"
bullets, or replace with `N/A: no project-specific triggers`. An
unfilled slot is a review finding.)
<!-- cairn:end triage-extra-triggers -->

**The summary.** Begin `Decision summary` with one plain sentence on its own
line; the board displays it. A path that does not exist yet trips
`claim_check`: list it under a literal `Proposed paths:` line, one bullet per
line, and drop it once it exists.

---

# {{proposal title}}

**Author**: {{agent or human}}
**Status**: awaiting-review
**Review**: {{usual | usual + Security Review}}
**Proposed tier**: {{light | standard | heavy}}
**Plan review**: {{required(Internal) | required(Internal + Internal Security Review)}} (light: `not required(no plan: light tier)`)
**Opened**: {{YYYY-MM-DD}}
**Rules that apply**: {{rule file paths from the RULES.md routing table | bright lines only}}

## Decision summary

What changes, in a sentence or two, in plain words.

## Context

The situation, and what already exists that this touches or resembles.

## Proposal

What should change, specific enough that a reviewer can disagree with it. If a
revision drops anything the proposal opened with, say so here as
`**Scope delta**: preserved | degraded | lost`, one line per removed unit with
its `**disposition**: <accept | guard | wontfix | defer>`.

<!-- cairn:slot documentation-tier-home -->
(Filled from the `documentation-plan` default-on module when installed
— paste content from `dev/modules/documentation-plan.md` > "Merged
into" > Block 2: dev/proposals/_template.md. The merged content names
the per-layer routing rule for doc + doctrine changes, pointing at
`dev/DOCUMENTATION_PLAN.md`. If documentation-plan is not installed,
replace with `N/A: documentation-plan not installed`. An unfilled
slot is a review finding.)
<!-- cairn:end documentation-tier-home -->

## Rationale and alternatives

Why this and not the alternatives, doing nothing included, and what each
cost or gave up.

## Signals the change is wrong

What would show it was a mistake.

## Shown working

The names of the tests, or the command, that show it does what it should,
temporary or permanent.

<!-- cairn:slot tests-tier-home -->
(Name the project's test homes. Speed alone does not establish affected coverage. Name uncertainty; never claim unknown dependencies covered, and keep known unmet checks or criteria open. Certification cannot replace a missing check.
 Fill from the project's test plan, or replace with
`N/A: no test layout` plus the project's scoped test procedure.)
<!-- cairn:end tests-tier-home -->

<!-- cairn:slot examples-smoke-home -->
(Adopter-specific examples / smoke-check surfaces — the gallery, CLI
sanity commands, notebook smokes the change can exercise end-to-end.
Fill with the project's runnable checks, or replace with `N/A: no
end-to-end exercisable surface`.)
<!-- cairn:end examples-smoke-home -->

**Independent scientific check.** Only when the change touches a scientific
assumption or a result the project acts on; otherwise write `N/A`. Name one
check whose expected value neither the proposed code nor a test written from
the same understanding computes (an analytical solution, a conservation law, a
trusted observation, an independent implementation, or an expert's written
expectation), the quantity compared and its tolerance, and the plausible error
(a reversed sign, a unit slip) under which it would fail.

## Assurance path

**Assurance path**: {{standard | high-assurance}}. High-assurance is for a
change touching a security surface, a trust root, the install contract or
anything an adopter executes; when unsure, choose it.

<!-- cairn:slot assurance-path-triggers -->
(Adopter-specific high-assurance triggers beyond the mandatory list above —
the project's own protected surfaces, its scientific-assumption or
unit/CRS-convention classes, its release or trust ceremonies. Fill with your
project's bullets, or replace with `N/A: no project-specific high-assurance
triggers`. An unfilled slot is a review finding.)
<!-- cairn:end assurance-path-triggers -->

<!-- Later-stage sections: append each only when that step occurs. -->

## Review -- <reviewer> -- <YYYY-MM-DD>

**Tier**: {{usual | Security Review}}

One review. Answer four questions, first *what here can be cut and still
deliver the outcome?*, then *should this happen as framed?*, *what is the best
alternative?* and *what would show it wrong?* Say what you did, what did not
work, and what would fix it.

## Response -- <author> -- <YYYY-MM-DD>

What was changed for each finding, and what was not and why.

## Decision -- <Maintainer> -- <YYYY-MM-DD>

**Tier**: {{light | standard | heavy}}

Light is the default and needs no plan. Heavy is for a change that alters what
a high-risk surface does or accepts, or adds a place where outside input meets
the system. When in doubt, take the lighter lane and say why.

**{{ACCEPTED | REJECTED | SUPERSEDED}}.** The Maintainer's words, verbatim:

> "{{the authorizing words}}"

## Implementation verification -- <agent> -- <YYYY-MM-DD>

Light work only, which has no plan: what was checked directly, the commands run
and their results, and what was not checked.
