# Offer the next Cairn practice when a project reaches its own budget

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Use the existing module-offer mechanism to suggest the test graph after a measured run crosses the project’s stated time budget.

## Context

The rules-folder offer already has a way to record a decision. The adoption and budget strategy notes call for trialing test time first, then rule text read for one task and review commits for one plan. [v0.10 roadmap](../PLANNING.md#v010)

[Offer strategy](../strategy/2026-12-02-claude-adoption-levels.md).

## Proposal

Start with observed test time from an existing project measurement and a budget the project already states. With no reliable measurement or stated budget, stay quiet. Make one plain offer using the existing decision record, point to the affected practice and remember the reply. Report acceptances and declines in the existing record. Use the same pattern to evaluate the two later signals in order after observing the first offer. Turn a later signal into a shipped offer only after it can show a meaningful recommendation without a new recurring report. A future change to default install contents needs the profile plan’s installer review.

## Rationale

An offer can help when the project sees a real cost. Recording the outcome shows whether the recommendation earned the interruption.

## Alternatives considered

Ship all three prompts with global defaults, or keep recommendations only in a guide. Global defaults guess at project size and make it hard to learn which offer was useful.

## Documentation / doctrine surface

Update the existing offer rule and test-time guidance. The proposal adds no private log source, automatic installs, periodic prompts or new ledger.

## Evidence / verification plan

Use one complete example above budget, one below it and one with missing evidence. Confirm an answered offer stays quiet and an unanswered offer names the measured cost and next action. Record findings from the two later signals if they become measurable.

## Signals the change is wrong

The prompt appears without evidence, repeats after a reply or costs more to maintain than the work it saves.

## Scope delta

**Scope delta**: preserved.
