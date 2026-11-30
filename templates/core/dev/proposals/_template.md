<!-- The proposal template. Copy everything below the rule into
     `dev/proposals/<YYYY-MM-DD>-<author>-<slug>.md` and replace each prompt. -->

# Proposal template

<!-- promises: Gives authors one Decision summary and the fields needed to record the proposed change, choices and material costs. -->
Written in [Cairn Plain Language 1.0](../agent_collaboration.md).

Someone, an agent or a scientist, proposes something. The author considers its
feasibility and implementation from several angles; a reviewer gives feedback
and the author revises. Sometimes the Maintainer adds things, which sometimes
need review; then the Maintainer decides. A proposal is about 1,000 words.

<!-- cairn:slot triage-extra-triggers -->
(Adopter-specific triage triggers beyond the general list above — e.g.
a domain assumption class the project guards, or a protected-contract
registry. Fill with your project's extra "open a proposal when…"
bullets, or replace with `N/A: no project-specific triggers`. An
unfilled slot is a review finding.)
<!-- cairn:end triage-extra-triggers -->

**The summary.** Begin `Decision summary` with one plain sentence; the board
shows it. List a path that does not exist yet under a literal `Proposed paths:`
line.

---

# {{proposal title}}

**Author**: {{agent or human}}
**Status**: awaiting-review
**Review**: {{usual | usual + Security Review}}
**Proposed tier**: {{light | standard | heavy}}
**Plan review**: {{required(Internal) | required(Internal + Internal Security Review)}}
**Opened**: {{YYYY-MM-DD}}
**Rules that apply**: {{rule file paths from the RULES.md routing table | bright lines only}}

## Decision summary

What changes, in a sentence or two. The header and this summary are rewritten whenever the proposal changes, so the top always states the current proposal. Everything below is appended.

## Context

## Proposal

What it would take to build, what it touches that already exists, what could go
wrong, and what it costs to keep.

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
<!-- cairn:slot assurance-path-triggers -->
(Adopter-specific high-assurance triggers beyond the mandatory list above —
the project's own protected surfaces, its scientific-assumption or
unit/CRS-convention classes, its release or trust ceremonies. Fill with your
project's bullets, or replace with `N/A: no project-specific high-assurance
triggers`. An unfilled slot is a review finding.)
<!-- cairn:end assurance-path-triggers -->

## Rationale and alternatives

## Signals the change is wrong

## Review -- <reviewer> -- <YYYY-MM-DD>

**Tier**: {{usual | Security Review}}

Lead with the strongest version of what the proposal is trying to do. Then say
what you did, what did not work, and what would fix it.

**Foundations** (one line each):

1. **What can be cut?** {{what here can go and still deliver the outcome}}
2. **Should this happen as framed?** {{should this exist as framed, and is there a better design, doing nothing included}}
3. **Best alternative.** {{the strongest, doing nothing included}}
4. **What would show it wrong.** {{what would make the author withdraw}}

When the change edits functional prose, also answer: **Does any rule weaken or disappear?**

## Response -- <author> -- <YYYY-MM-DD>

## Maintainer addition -- <YYYY-MM-DD>

The Maintainer's words, verbatim; reviewed again only if they ask.

## Decision -- <Maintainer> -- <YYYY-MM-DD>

**Tier**: {{light | standard | heavy}}

**{{ACCEPTED | REJECTED | SUPERSEDED}}.** The Maintainer's words, verbatim:

> "{{the authorizing words}}"

## Implementation verification -- <agent> -- <YYYY-MM-DD>

The tests or command that show it works; for a change with a scientific result,
one check whose expected value the code did not compute.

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
