# Use adoption levels to recommend a starting profile

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Turn the project’s answers into a recommended adoption level and optional add-ons, while keeping installs and upgrades on the existing profile route.

## Context

The adoption strategy proposes levels for notebook, project and team use, with separate add-ons for large code, trust boundaries and services. Current presets use a set of axes. Start after the public guide and working minimal install. [v0.10 roadmap](../PLANNING.md#v010)

[Adoption levels and the recommended sequence](../strategy/2026-12-02-claude-adoption-levels.md#recommendation).

## Proposal

Define levels as reviewed module lists in the existing profile catalog. Keep the axis answers that still help placement and ask about trust boundaries separately from project size. Show which answer or local fact led to the recommendation, let the adopter choose, and use ordinary manifest and upgrade behavior for that choice. For a legacy project, suggest a starting point using its current code and working conventions without moving those files. Inventory any previously supported profile name and choose a documented compatibility or migration route explicitly before changing it. Surface the guide’s roster from that same catalog when a stable read path exists.

## Rationale

Scientists get a direct starting choice. Small high-risk work can still use the safeguards it needs, and large source trees can grow without changing their ownership.

## Alternatives considered

Keep independent presets and levels forever, or infer changes and apply them automatically. Parallel catalogs drift and silent changes undermine project control.

## Documentation / doctrine surface

Update the existing catalog, profile guidance, manifest and upgrade instructions. Keep risk-based review decisions separate from project placement. Automatic module offers are a separate proposal.

## Evidence / verification plan

Use existing fresh install, manifest and upgrade checks for one minimal, one team and one small high-risk case. Verify the chosen files, preserved existing files and a refusal for an unsupported selection.

## Signals the change is wrong

A suggested level silently changes an existing project, loses a needed safeguard, or gives a different roster from the one the adopter confirmed.

## Scope delta

**Scope delta**: preserved.
