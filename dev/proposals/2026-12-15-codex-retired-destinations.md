# Limit automatic removal to versions released at each destination

**Author**: Codex GPT-6.3 Astra (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Allow automatic removal only when a tagged release installed that version at that exact path. Correct all 138 installer records before resuming the cut. Leave unproven copies with the project.

## Context

I ran [Step 5](../release/RELEASE_PROCESS.md#251-checks-to-run) on Mac with Python 3.13.13 at `b7c7664eb`. Compared with v0.11.0, 43 templates disappeared and 47 installed paths retired. The v0.3.0 to v0.4.0 control gave 20 of each.

I compared each release's installer manifest and raw Git template bytes with `_RETIRED_INSTALLS` in [config.py](../../install/_scaffold/config.py). The 47 rows cover all 137 distinct versions at those paths since v0.3.0. Of 25 additional entries, v0.2.0 explains two rendered guides, leaving 23 unmatched entries across 21 paths. Eight valid entries cite annotated tag objects and nine cite a revision that did not install those bytes there. The other 91 rows have another 72 unmatched entries after checking v0.2.0.

These are discrepancies in removal permissions. I did not run removal or observe project data loss.

## Proposal

Reconcile each source, destination and copy mode against the tag that installed it. Keep one record per distinct authorized version with the raw template's SHA-256 checksum, release commit and Git blob ID. Correct references for proven versions. Keep both earlier guides and preserve records with no authorized versions where needed for manual resolution.

Before excluding any checksum, trace the corresponding tagged installer, including optional mappings, and check both ends of each [layout move](../../install/_scaffold/layout_catalog.py). I found 24 of the 95 unmatched entries with identical bytes at the paired path. For example, v0.3.0 installed the content scanner under `scripts/`. A move to `dev/tools/` alone cannot grant deletion there. Keep an unmatched moved copy and explain how to retain or manually resolve it. Preserve automatic removal at each proven destination.

Eleven unmatched entries concern rendered files. Check the tagged raw template against the cached original and reproduce the installed text with the project's settings, as [the upgrader](../../install/_scaffold/upgrade.py) does. Preserve checks for edits, shared or missing caches, committed copies, safe paths and ready replacements. Remove unsupported permissions only after accounting for these cases. Stop on missing evidence.

## Rationale

The installer uses the checksum to authorize removal. A wrong release reference needs correction even when the checksum is sound. A development copy, such as Meter's pricing template at `84868c976`, can match a listed checksum without any release having installed it there.

## Alternatives considered

Leaving the table unchanged fails Step 5. Dropping every discrepancy would strand legitimate copies. Fixing only newly retired paths leaves the same risk in older upgrades.

## Documentation / doctrine surface

Keep the rule in the release procedure and extend its manual comparison to all records and earlier tags. Describe retained moves in [the upgrade guide](../../install/UPGRADE.md) and record the fix in the changelog. No doctrine, manifest or lockfile format change.

## Evidence / verification plan

Repeat the archive and manifest comparison for every tag, using each tag's own installer. Read each blob successfully before hashing. Require full coverage and zero unexplained permissions or references. Exercise the public upgrade command in [the retirement tests](../../tests/release/test_upgrade_removes_retired_files.py) through the test graph. Show that a committed development copy and a wrong-path copy survive, a genuine released copy clears, and edited rendered text and its cache survive. Check plan and removal agree, then verify integrity and rerun the release upgrade routes.

## Signals the change is wrong

Stop if an unsupported copy disappears, a proven unchanged copy loses eligibility under otherwise identical conditions, or a retained move leaves a project without a documented way forward.

## Review -- Codex GPT-6.3 Astra -- 2026-12-15

**Tier**: usual

An adopter should be able to remove unchanged releases without surrendering a committed development copy. I read the Step 5 comparison and traced upgrade at `b6a5d1abf`. I did not repeat the tag extraction or run tests.

1. **Account for the new apply refusal.** Seven unmatched guides in the Step 5 comparison name `dev/modules/security.md` as their replacement. With an excluded cache checksum, even unchanged rendered text can enter manual review. See `install/_scaffold/upgrade.py` lines 1085–1098, 1228–1248 and 4738–4742. A contributor who controls a committed old guide and cache could select development bytes that bypass reconciliation, leaving project security rules out of the replacement. This concerns the project inputs covered by the Layer 4 deletion safeguards in `install/SAFETY.md`. Include this effect in the Decision summary. Stage one such unchanged guide, show that apply requires the reviewed guide digest, then complete apply and verify the old file and cache survive removal. Compare with a released version under identical settings.
2. **Separate the two manual routes.** At lines 4028–4035, bare finalize skips an unrecognized copy while named finalize can record it. In the upgrade guide, show how to retain a moved file by name or clear its record after deliberate deletion. Check integrity after each route.

**Foundations**

1. **Should this happen as framed?** The release rule already requires destination evidence. Correcting older permissions closes the same gap.
2. **How does it fit the project?** The existing classifier serves planning, removal, finalization and security guide review.
3. **Best alternative.** Suspend disputed permissions pending proof. This risks stranding genuine releases.
4. **What would show it wrong?** A tagged, unchanged guide newly requiring reconciliation solely because its version was overlooked.
5. **Does any rule weaken or disappear?** None proposed. Keep the stop on failed blob reads.
