# Plan: Move the architecture review into measurements

**Source proposal**: dev/proposals/archive/2026-12-01-claude-move-architecture-review-to-measurement.md
**Status**: archived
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

## Plan Security Review -- Codex Sol (Security Reviewer) -- 2026-12-04

The plan needs to state what authorizes copying a saved merge base and which commands can act on the new catalog row. I read the accepted proposal, plan, installer threat model, recorder, layout and cache readers, and existing public-command fixtures at `6be4e06f4`. I did not run the installer or project tests.

1. **Define which saved ancestor can be copied and what occupies its destination.** The current recorder passes an empty cache write set. The shared writer protects an ancestor the current lock references, but permits replacement of an unreferenced cache (`install/_scaffold/upgrade.py` lines 2408–2448 and 5439–5441). The general lock path check only proves that `base_cache` stays within the project (lines 395–436). Someone who can edit an adopter checkout can therefore supply misleading cache records or a pre-existing file under the new cache path. Derive destination authority from the fixed move entry. Verify that the recorded old cache belongs to this rubric and that its regular-file bytes agree with the saved ancestor evidence. Account for an eligible recovered cache under the existing bounded recovery rules. Refuse an unrelated cache reference, a redirected or non-regular cache, or a destination owned by another record or holding different bytes. An identical unreferenced copy can be reused after interruption. Keep the old cache and lock coherent until the final lock replacement. Exercise the new public recorder with an unrelated in-project cache reference and an occupied new cache with different bytes. Both cases must leave the rubric, lock and caches unchanged. Exercise retry with an identical destination. These checks concern pre-existing checkout state under the installer threat model in `install/SAFETY.md`.
2. **Separate discovery of an owner move from permission to perform it.** `_LAYOUT_MOVES` currently treats every changed catalog pair as a historical automatic move, and `_legacy_layout_paths` uses that same set to decide whether the old migration is pending. The historical planner can write the new file and retire the old one (`install/_scaffold/upgrade.py` lines 4774–4779, 4812–4829, 4996 and 5072–5097). Adding the architecture pair must neither authorize that writer to move adopter content nor cause the recorder to wait for a historical move that cannot apply. Keep the new pair visible to duplicate detection while excluding it from historical move authorization and pending-state checks. Carry the existing one-action and no-`--to` rules onto the new recorder, including its alias dispatch (lines 5748–5772 and 5909–5921). Show that a selected old rubric remains owner-managed through public plan and stage and that recording can then complete. Verify that a mixed write action fails before changing the tree.

**Foundations**

1. **What already exists?** The recorder guards both rubric paths, and the shared writer can publish a cache before replacing the lock.
2. **Is the arc complete?** The plan describes the desired separation. It needs explicit cache preflight and guards at the historical planner and new command entry.
3. **Is there a simpler set of changes?** Reuse the existing path guards and lock-last writer, with a narrow cache preflight and an owner-move distinction in catalog consumers.

## Plan Security Review response

Authorize the saved ancestor only at its fixed old cache path or the existing
recovery namespace keyed to the old destination, and only if its regular bytes
match the recorded digest. Refuse a conflicting new cache or other record's
cache. An identical unreferenced copy is safe to reuse on retry. Preserve the
old cache until the guarded lock replacement. Check these conditions through
the recorder with the same public command and confirm refusal leaves the
installed file, lock and caches intact.

Exclude the owner-moved architecture pair from historical layout planning
and pending-state checks. Keep the ordinary preview and stage duplicate
check. Put the new action under the existing mutual-exclusion and no-`--to`
rules. Verify preview and stage leave the old rubric owner-managed.

Cairn's self-host profile opts into architecture review and its lock records
the rubric under its exact template source, but the lock's module list omits
the module. Accept that combination as evidence of selection for the fixed
row. Keep existing installed-module selection and require a real matching
install record in either case.

## Implementation checks

On macOS Python 3.13, the focused move file passed its 30 unaffected cases.
Seven architecture cases were blocked by a fixture that did not select the
module. With an explicit module selection, all seven passed. The separate
adoption, scaffold and installed-code-map checks passed. These cover the
legacy alias, old-path preview and staging, recovery cache ownership, a
conflicting and an identical cache, collisions, and the next upgrade preview.

Cairn's owner move matched the original file bytes, and the recorder advanced
only its lock record. After fixing depth-dependent links, scoped finalize
recorded the review's new hash. The integrity verifier reports no violation
for that record and 18 unrelated recorded files still differ from their
installed hashes. The moved and updated prose passed the scoped integrity
check once the historical changelog citation was retained in its allowance.

## Code review -- Codex (Reviewer) -- 2026-12-04

I found no additional actionable ordinary issue in `fd074667`. I read the committed installer, catalog, recorder and focused tests against the accepted plan and assessed the reported macOS Python 3.13 results. I did not repeat tests or inspect adopter projects.

The recorded checks cover the existing alias, owner-managed staging, edited rubric and ancestor preservation, unregistered paths, conflicts and the next preview. The recorder keeps the old ancestor and writes the lock last; the architecture row is excluded from the automatic historical move. Cairn's moved record passed its own integrity check after its link correction and finalize. The verifier still reports 18 unrelated hash differences, so this is not a clean whole-install integrity result.

**Foundations**:

1. **What already exists?** The shared recorder, catalog and lock-last cache writer reuse the existing documentation-plan route and its path checks.
2. **Is the arc complete?** Fresh and existing selected paths, opt-out, adoption, collision and self-host recording have focused evidence. The unrelated integrity differences remain outside this review's demonstrated result.
3. **Is there a simpler set of changes?** The fixed two-entry table reuses the existing recorder without creating another independent move mechanism.

## Plan costs

Saved Meter report age 37 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
