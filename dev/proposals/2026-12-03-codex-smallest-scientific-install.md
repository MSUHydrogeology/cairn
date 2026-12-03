# Build a minimal starting install for one scientific project

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Give a single scientist a small Cairn installation with light decisions and one known-result check, keeping fuller workflows available as their project grows.

## Context

The adoption-level strategy starts with a notebook-scale project. Existing installer profiles and defaults are geared toward projects already using more of the lifecycle. A minimal profile needs a reviewed inventory and a complete upgrade path to a fuller level. [v0.10 roadmap](../PLANNING.md#v010)

[Adoption levels and the recommended sequence](../strategy/2026-12-02-claude-adoption-levels.md#recommendation).

## Proposal

Add one deliberately chosen starter roster with operative agent instructions, basic rules and conventions, session routines, light proposals, secrets hygiene and a documented known-result check. Choose its exact file list before coding by comparing the current install manifest with a notebook and a small Python workflow. Use the existing profile, module, onboarding and lockfile mechanisms. Preserve project-owned files and make fuller practices addable through the existing install and upgrade routes. For a notebook without pytest, ask for a named reference result and a reproducible way to compare it, using the project’s existing reader or command. Keep default selection and other profiles until their separate adoption proposal.

## Rationale

The smallest usable installation should help a scientist answer a real question and grow without first teaching the team a large governance system.

## Alternatives considered

Document a manual minimal setup, or make the full install the only choice. A manual setup can drift from the supported upgrade and ownership behavior.

## Documentation / doctrine surface

Use existing scaffold, manifest, gate and onboarding homes, with the short starter guidance beside current profiles. A reviewed file inventory and Security Review belong to the plan because it changes the install contract.

## Evidence / verification plan

Show one clean notebook-scale install and one transition to a fuller existing profile while retaining owned files. Compare a small independent expected result with a deliberately wrong result. Check a collision refusal and the existing lockfile read through the normal public routes.

## Signals the change is wrong

The initial install needs a full plan workflow to make a small choice, leaves no way to check a result, or strands a project when it grows.

## Scope delta

**Scope delta**: preserved.
