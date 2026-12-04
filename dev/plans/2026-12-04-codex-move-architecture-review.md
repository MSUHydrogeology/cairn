# Plan: Move the architecture review into measurements

**Source proposal**: dev/proposals/archive/2026-12-01-claude-move-architecture-review-to-measurement.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Put new architecture rubrics in measurements and let existing adopters move and record their own edited copy without creating a duplicate.

## What exists

The documentation-plan recorder already checks both paths and writes the lock last. Selected-module upgrades add missing upstream sources. The historical layout catalog and upgrade use a separate path for the 0.8 folder migration.

## The work

- In the installer, use a fixed table with the documentation plan and architecture review as its two entries. Keep the documentation command as an alias with its existing output and cache behavior. Offer `upgrade --record-move architecture-review` to a selected module with one matching old record. Keep the architecture rubric out of the automatic layout-move writer. The owner moves the file; the recorder checks both fixed destinations and writes only the lock and, when present, a verified copy of the saved ancestor under the new cache path. Refuse bad identity, path or collision states before writes. Leave the old cache readable until the lock is safely advanced; an absent cache remains absent. Retire entries once no directly supported release needs them. The architecture entry expires in v0.12 under the current support policy.
- Retarget the install spec, two-path layout entry and discovery. Keep both hand-created files eligible for the existing adoption advice. An opted-out project has no move to record. Preview and staging must not offer the new rubric beside an old rubric or old lock entry. Use the existing opt-in adoption path for an unregistered file. If the old hand-created file exists, direct its owner to move it before explicit adoption so it cannot create a duplicate.
- Update live readers, the shipped module and rubric, upgrade instructions, release link, Consumer record routing and claim allowances. Move Cairn's own review byte-for-byte, record it through the command, and check the lock with the integrity verifier. Treat the internal links whose relative depth changes as a separate owner documentation correction after the move check. Preserve historical records.

## Scope check

Preserves the accepted relocation, the documentation-plan alias and existing path protections. No doctrine change. The [comparison](../strategy/2026-12-04-codex-architecture-views.md#action-card-for-inherited-upgrade-code) supplies the two preservation checks.

## Shown working

Check the actual install and upgrade entry points for fresh opt-in, opt-out, edited old review with its saved ancestor, both unregistered paths, and an occupied destination. Verify owner relocation, byte and cache preservation, no duplicate before or after recording, a valid next preview, and the existing alias. Reuse the established malformed and non-regular path cases for the shared recorder. Keep checks focused before archive and include affected graph files with Meter in one logical batch.

## Plan review -- Codex (Reviewer) -- 2026-12-04

I found no additional ordinary plan issue at `6be4e06f4`. I read the accepted revised proposal, plan, documentation-plan recorder and cache handling, current install references, and the architecture action card. I did not run tests or inspect adopter projects. The separate Security Review assesses the recorder's changed write boundary.

The plan distinguishes selected and opted-out projects, hand-created files at either path, the owner's move and the lock recorder. It retains the existing documentation command and names edited-byte, saved-ancestor, collision and next-preview checks. Its two-entry table has a stated retirement trigger. The proposed recorder and its exact refusal behavior remain unverified until implementation.

**Foundations**:

1. **What already exists?** The documentation-plan recorder and two-path layout catalog provide the existing route; the current upgrade owns lock and ancestor handling.
2. **Is the arc complete?** The plan names install, upgrade, live readers, Cairn's own record and applicable checks. Security and implementation evidence remain outstanding.
3. **Is there a simpler set of changes?** Reuse the existing recorder with a fixed two-entry table rather than adding a second independent move command.
