# Offer release guidance to projects that publish software

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Offer an optional release module when a project shows it publishes versions, reusing Cairn’s explicit keep-list approach and existing release checks.

## Context

The roadmap links issues #82 and #83. The grown-project strategy records release guidance in LHM and modflow_tools. Cairn’s own ZIP plan already demonstrates a keep list and a release boundary that leaves the development tree out. [v0.10 roadmap](../PLANNING.md#v010)

[Adopter release requirements](../strategy/archive/2026-11-16-claude-guidance-for-grown-projects.md), [Cairn release ZIP plan](../plans/archive/2026-11-26-release-zip.md).

## Proposal

Provide short release guidance and a project-owned starter keep list through the existing module machinery. Offer it when a local version tag or released changelog entry shows recurring release work and no release rule is already present. On acceptance, help the project spell out what readers receive, how to verify the archive, and when to review open plans and easy leftovers. Keep signing, pushing and publication with the Maintainer. Reuse the own-repo ZIP pattern and installed link and manifest checks where applicable. Keep the first module useful without shipping a publisher or GitHub integration.

## Rationale

A project can make a reproducible release with its own content and rules while keeping developer materials and private evidence out.

## Alternatives considered

Copy Cairn’s entire ceremony or prescribe only a generic checklist. The existing keep list makes a smaller module actionable without Cairn-specific signing and pinning.

## Documentation / doctrine surface

Add a shipped optional module and install mapping, a project-owned keep-list starter and guidance in the existing offer home. The plan records exact proposed paths and ownership. Security Review covers the installation and archive boundary.

## Evidence / verification plan

Use an adopter tree with its own release rule and one without. Verify a new offer occurs only for the appropriate tree, installed guidance and starter are usable, existing choices remain untouched and a proposed archive omitting unrelated development files retains the intended release inputs.

## Signals the change is wrong

A project unexpectedly receives a publishing action, loses its current release rule, or ships files outside its stated keep list.

## Scope delta

**Scope delta**: preserved.
