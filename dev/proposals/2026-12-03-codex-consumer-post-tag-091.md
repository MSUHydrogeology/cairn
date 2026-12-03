# Run Cairn’s post-tag Consumer pass for v0.9.1

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: N/A (light)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Use the existing post-tag procedure to remove eligible excess and retire archived plans that no live document needs.

## Context

The `v0.9.1` tag exists locally, and `dev/modules/consumer.md` already defines the procedure and archive-retirement scope. Work needs a clean starting commit and the module’s safeguards and checks. [v0.10 roadmap](../PLANNING.md#v010)

[Consumer procedure](../modules/consumer.md).

## Proposal

Use the approved module procedure, with `v0.9.1` as the archive reference. Review only eligible tests and records. Keep the archived plan at its live path if a live reader refers to it, and preserve access through the release tag for retired records. Keep the change in a reversible local commit sequence. If a check or required source is missing, leave that candidate untouched. Any governing rule removal still needs its own Maintainer Decision.

## Rationale

The first post-tag pass can show genuine weight reduction while leaving the release and its decision record readable.

## Alternatives considered

Wait another release and keep the extra files, or take on a new retirement mechanism now. The existing procedure already specifies the unit, reference check and closeout.

## Documentation / doctrine surface

Use `dev/modules/consumer.md` as the source and `dev/release/consumer.md` for the record. Update only links that the approved retirement changes. Existing required Security Review for protected changes still applies.

## Evidence / verification plan

Use the four existing closeout checks. Check one known live reference and one eligible candidate against the tag and current tree before any retirements. Reuse passing graph evidence and run only affected checks. The proposal verifies an existing routine, with no new tools or permanent tests.

## Signals the change is wrong

A live link breaks, a removed artifact cannot be found at the tag, or a surviving public promise loses its passing check.

## Scope delta

**Scope delta**: preserved.
