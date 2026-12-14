<!-- The proposal template. Copy everything below the rule into
     `dev/proposals/<YYYY-MM-DD>-<author>-<slug>.md` and replace each prompt. -->

# Proposal template

<!-- promises: Gives authors one Decision summary and the fields needed to record the proposed change, choices and material costs. -->
Written in [Cairn Plain Language 1.1](../agent_collaboration.md).

Someone, an agent or a scientist, proposes something. The author says what
should change and why, and considers its feasibility, checking only enough to
show it can work; how to build it belongs in the plan. A reviewer gives feedback in a section of its own, and the author's revision folds it in.
Sometimes the Maintainer adds things, which sometimes
need review; then the Maintainer decides. A proposal is about 1,000 words.
`_example.md` beside this template is a real one, with its plan in
`dev/plans/_example.md`.

<!-- cairn:slot triage-extra-triggers -->
(Adopter-specific triage triggers beyond the general triggers in this template — e.g.
a domain assumption class the project guards, or a protected-contract
registry. Fill with your project's extra "open a proposal when…"
bullets, or replace with `N/A: no project-specific triggers`. An
unfilled slot is a review finding.)
<!-- cairn:end triage-extra-triggers -->

Statuses:

```
awaiting-review <-> revising -> awaiting-decision
                             -> accepted / rejected / superseded
```

A light proposal gets no plan, so its `**Plan review**` line writes the third
value, in the `not required(<rationale>)` form that plans use.

**The summary.** Begin `Decision summary` with one plain sentence; the board
shows it. List a path that does not exist yet under a literal `Proposed paths:`
line.

---

# {{proposal title}}

**Author**: {{agent or human}}
**Status**: awaiting-review
**Proposed tier**: {{light | standard | heavy}}
**Plan review**: {{required(Internal) | required(Internal + Internal Security Review) | not required(no plan: light tier)}}
**Opened**: {{YYYY-MM-DD}}
**Reviews**: {{none yet | proposal usual <commit> (<reviewer>, <YYYY-MM-DD>)}}
**Rules that apply**: {{rule file paths listed in dev/rules/README.md | bright lines only}}

## Decision summary

What changes, in a sentence or two. The header and this summary are rewritten whenever the proposal changes, so the top always states the current proposal. A review is appended, then removed by the revision that answers it; a Decision and a Maintainer addition are appended and kept.

## Context

What prompted this, and what exists today.

## Proposal

What should change, specific enough that a reviewer can disagree with it. Then
how it fits the project and what it would affect: what it touches that already
exists, what it would take to build, what could go wrong, and what it costs to
keep.

## Rationale

Why this change.

## Alternatives considered

What else was considered, doing nothing included.

## Documentation / doctrine surface

Which rules, documents or shipped files change with this.

<!-- cairn:slot documentation-tier-home -->
(Filled from the `documentation-plan` default-on module when installed
— paste content from `dev/modules/documentation-plan.md` > "Merged
into" > Block 2: dev/proposals/_template.md. The merged content names
the per-layer routing rule for doc + doctrine changes, pointing at
`dev/DOCUMENTATION_PLAN.md`. If documentation-plan is not installed,
replace with `N/A: documentation-plan not installed`. An unfilled
slot is a review finding.)
<!-- cairn:end documentation-tier-home -->

## Evidence / verification plan

What was measured, with the numbers and where they came from. How the change
will be shown working: the tests or command, temporary or permanent. If it
touches a scientific result, one check that compares a quantity with an
expected value the code did not compute, and the plausible error (a reversed
sign, a unit slip) it would catch.

<!-- cairn:slot tests-tier-home -->
(Name the project's test homes. Speed alone does not establish affected coverage. Name uncertainty; never claim unknown dependencies covered, and keep known unmet checks or criteria open. A whole-tree run cannot replace a missing check.
 Fill from the project's test plan, or replace with
`N/A: no test layout` plus the project's scoped test procedure.)
<!-- cairn:end tests-tier-home -->
<!-- cairn:slot examples-smoke-home -->
(Adopter-specific examples / smoke-check surfaces — the gallery, CLI
sanity commands, notebook smokes the change can exercise end-to-end.
Fill with the project's runnable checks, or replace with `N/A: no
end-to-end exercisable surface`.)
<!-- cairn:end examples-smoke-home -->
<!-- cairn:slot assurance-path-triggers -->
(Adopter-specific high-assurance triggers beyond the mandatory triggers in the Cairn rules —
the project's own protected surfaces, its scientific-assumption or
unit/CRS-convention classes, its release or trust ceremonies. Fill with your
project's bullets, or replace with `N/A: no project-specific high-assurance
triggers`. An unfilled slot is a review finding.)
<!-- cairn:end assurance-path-triggers -->

## Signals the change is wrong

What would show it was a mistake.

## Scope delta

If a revision drops anything the proposal opened with, say so here:
`**Scope delta**: preserved | degraded | lost`, one line per removed unit, each
with its `**disposition**: <accept | guard | wontfix | defer>`.

## Review -- <reviewer> -- <YYYY-MM-DD>

This section is appended and committed on its own. The next revision removes it.

**Tier**: {{usual | Security Review}}

Lead with the strongest version of what the proposal is trying to do. Then say
what you did, what did not work, and what would fix it. The review is its
findings and gives no verdict; the author answers each finding, and the
Maintainer decides. A review is about 300 words of the reviewer's own text.

**Foundations** (one line each):

1. **Should this happen as framed?** {{should this exist as framed, and is there a better design, doing nothing included}}
2. **How does it fit the project?** {{what already exists that it overlaps or builds on, and what else it would change}}
3. **Best alternative.** {{the strongest, doing nothing included}}
4. **What would show it wrong.** {{what would make the author withdraw}}

When the change edits functional prose, also answer: **Does any rule weaken or disappear?**

## Review outcomes

Written by the revision that removes a review, one line per finding, and never edited afterwards. Name the review's commit on the `**Reviews**:` header line.

1. Taken: {{what changed and where}}.
2. Not taken: {{why}}.

## Maintainer addition -- <YYYY-MM-DD>

The Maintainer's words, verbatim; reviewed again only if they ask.

## Decision -- <Maintainer> -- <YYYY-MM-DD>

**Tier**: {{light | standard | heavy}}

**{{ACCEPTED | REJECTED | SUPERSEDED}}.** The Maintainer's words, verbatim:

> "{{the authorizing words}}"

**Delegated** (only when the Maintainer delegated this Decision; see `dev/agent_collaboration.md` "Delegated Decision"): delegate {{agent and tier}}, the Maintainer's delegating words quoted verbatim above, questions decided and reasons, and the line added to `dev/scratch/delegated-decisions.md`.

## Implementation verification -- <agent> -- <YYYY-MM-DD>

Light work only, which has no plan: what was checked directly, and what was not.
