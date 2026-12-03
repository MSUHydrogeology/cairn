# Make daily session end easier and promote lasting lessons

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Make an explicit end-of-day reflection quick and give a useful lesson a clear route into the project’s shared rules.

## Context

The learning-from-use note records gaps between reflections and shows that some lessons live only in a harness’s private memory. Cairn already has a lightweight session end and a separate full handoff. [v0.10 roadmap](../PLANNING.md#v010)

[Learning-from-use findings](../strategy/2026-12-02-claude-learning-from-use.md).

## Proposal

When a person clearly says they are done for the day, offer the existing reflection-only action once. Keep execution explicit. Make the reflection record the outcome, one useful lesson if any, and a next task. A Maintainer correction of lasting scope goes to its current shared rule or to a proposal through the existing decision path. An observation about Cairn itself can become a short issue draft with private facts removed. For start and Dashboard, derive any reflection gap from existing records, with missing records shown as unknown. Use the roadmap’s five watched patterns as prompts when one recurs; do not build a separate recurrence tracker.

## Rationale

The team can learn from ordinary work without creating a second handoff process or tying a rule to one agent’s vendor-specific memory.

## Alternatives considered

Automatically run a daily handoff, or leave learning entirely to private notes. Explicit lightweight prompts preserve control and still make useful lessons easier to recover.

## Documentation / doctrine surface

Update the relevant skills, shipped copies and session methodology or shared guidance as needed. Keep full handoff, optional Meter failure handling, consent and maintainer-only approvals explicit. The proposal creates no calendar automation or new telemetry store.

## Evidence / verification plan

Walk through an ordinary pause, an explicit reflection-only end, a full handoff request and an unattended session. Show a private note remains local and a shared lesson follows the current approval route. Use scoped prose checks for guidance and a targeted skill test only if machine-run behavior changes.

## Signals the change is wrong

A casual goodbye starts work without direction, a repeat problem still has no shared home, or a reflection exposes private source material.

## Scope delta

**Scope delta**: preserved.
