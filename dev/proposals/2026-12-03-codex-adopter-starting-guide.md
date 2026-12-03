# Give prospective adopters one clear starting page

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: N/A (light)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Publish one page that explains what Cairn adds, what a project receives today, and how to try it on new or existing scientific code.

## Context

The adopter documentation strategy calls for a concrete explanation of Cairn’s role and examples. The adoption-level strategy suggests named starting points. Today the shipped profiles and install manifest describe what can actually be installed. [v0.10 roadmap](../PLANNING.md#v010)

[Adoption levels](../strategy/2026-12-02-claude-adoption-levels.md), [adopter documentation findings](../strategy/2026-11-27-codex-adopter-architecture-and-documentation.md#adopter-documentation).

## Proposal

Use a single public starting page linked from the README. Give a scientist a short example of the problem Cairn solves, show files and practices gained from a small install, then link to one runnable example and separate routes for new and existing code. Use the current install manifest to source the file examples. Describe the proposed adoption levels as guidance only until their implementation is accepted and available. Add no generator until a stable shared input exists to generate from.

## Rationale

A prospective adopter can judge Cairn by seeing what it would change in a real project before learning the whole methodology.

## Alternatives considered

Expand the README with the full doctrine, or wait for every level to ship. Both delay a straightforward public explanation.

## Documentation / doctrine surface

Update the public docs and README pointer. Keep install behavior and existing quickstart commands. If a new page is needed, use the proposed path below.

Proposed paths: `docs/adopting-cairn.md`

## Evidence / verification plan

Ask a fresh reader to explain what Cairn adds, pick the correct starting route and reach a runnable example. Check links and claims and compare the listed files with the manifest. This is prose and does not require a new test.

## Signals the change is wrong

The reader mistakes proposed levels for available installs, or still cannot tell what will appear in their project.

## Scope delta

**Scope delta**: preserved.
