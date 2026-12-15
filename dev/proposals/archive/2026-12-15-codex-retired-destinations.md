# Limit automatic removal to versions released at each destination

**Author**: Codex GPT-6.3 Astra (Strategy)
**Status**: accepted
**Tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: proposal usual f3f04c062 (Codex GPT-6.3 Astra, 2026-12-15)
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Allow automatic removal only when a tagged release installed that version at that exact path. Correct all 138 installer records before resuming the cut. Keep unproven copies. Even an unchanged old security guide can then block apply until the Maintainer reconciles its rules with the staged guide and supplies the reviewed guide's checksum.

## Context

I ran [Step 5](../../release/RELEASE_PROCESS.md#251-checks-to-run) on Mac with Python 3.13.13 at `b7c7664eb`. Compared with v0.11.0, 43 templates disappeared and 47 installed paths retired. The v0.3.0 to v0.4.0 control gave 20 of each.

I compared each release's installer manifest and raw Git template bytes with `_RETIRED_INSTALLS` in [config.py](../../../install/_scaffold/config.py). The 47 rows cover all 137 distinct versions at those paths since v0.3.0. Of 25 additional entries, v0.2.0 explains two rendered guides, leaving 23 unmatched entries across 21 paths. Eight valid entries cite annotated tag objects and nine cite a revision that did not install those bytes there. The other 91 rows have another 72 unmatched entries after checking v0.2.0.

These are discrepancies in removal permissions. I did not run removal or observe project data loss.

## Proposal

Reconcile each source, destination and copy mode against the tag that installed it. Keep one record per distinct authorized version with the raw template's SHA-256 checksum, release commit and Git blob ID. Correct references for proven versions. Keep both earlier guides and preserve records with no authorized versions where needed for manual resolution.

Before excluding any checksum, trace the corresponding tagged installer, including optional mappings, and check both ends of each [layout move](../../../install/_scaffold/layout_catalog.py). I found 24 of the 95 unmatched entries with identical bytes at the paired path. For example, v0.3.0 installed the content scanner under `scripts/`. A move to `dev/tools/` alone cannot grant deletion there. Keep an unmatched moved copy and explain how to retain or manually resolve it. Preserve automatic removal at each proven destination.

Eleven unmatched entries concern rendered files. Check the tagged raw template against the cached original and reproduce the installed text with the project's settings, as [the upgrader](../../../install/_scaffold/upgrade.py) does. Preserve checks for edits, shared or missing caches, committed copies, safe paths and ready replacements. Remove unsupported permissions only after accounting for these cases. Stop on missing evidence.

## Rationale

Seven unmatched guides point to `dev/modules/security.md`. I traced the security handoff in the upgrader. It relies on the same check as removal. A committed development template and matching text can therefore bypass review of project rules that the replacement might omit. Keep the existing review requirement when a cached version loses eligibility.

The installer uses the checksum to authorize removal. A wrong release reference needs correction even when the checksum is sound. A development copy, such as Meter's pricing template at `84868c976`, can match a listed checksum without any release having installed it there.

## Alternatives considered

Leaving the table unchanged fails Step 5. Dropping every discrepancy would strand legitimate copies. Fixing only newly retired paths leaves the same risk in older upgrades.

## Documentation / doctrine surface

Keep the rule in the release procedure and extend its manual comparison to all records and earlier tags. Apply the existing [upgrade guide](../../../install/UPGRADE.md) instructions explicitly to moved files. Bare `--finalize` skips an unrecognized copy. To keep the file, review it and run `--finalize <path>` to record its current contents. If the project deliberately deletes it, run `--finalize <path>` after deletion to clear the record. Explain the security guide review and record the fix in the changelog. No doctrine, manifest or lockfile format change.

## Evidence / verification plan

Repeat the archive and manifest comparison for every tag, using each tag's own installer. Read each blob successfully before hashing. Require full coverage and zero unexplained permissions or references. Exercise the public upgrade command in [the retirement tests](../../../tests/release/test_upgrade_removes_retired_files.py) through the test graph. Show that a committed development copy and a wrong-path copy survive, a genuine released copy clears, and edited rendered text and its cache survive. Check plan and removal agree, then verify integrity and rerun the release upgrade routes.

Stage a committed development guide with its matching cache and unchanged rendered text. Require apply to refuse a missing or incorrect checksum. Reconcile project rules into the staged replacement, pass its SHA-256 with `--security-guide-sha256`, complete apply and confirm removal leaves the old guide and cache intact. Under identical settings, an untouched released guide should need no such review and remain removable.

For an unrecognized moved copy, show that bare finalize skips it. Exercise named retention and deliberate deletion separately. Check the lockfile and run `install/verify_integrity.py` after each route.

## Signals the change is wrong

Stop if an unsupported copy disappears, a proven unchanged copy loses eligibility under otherwise identical conditions, or a retained move leaves a project without a documented way forward.

## Review outcomes

1. Taken. The summary and rationale explain the apply refusal. Verification compares the two security guide handoffs through removal.
2. Taken. The documentation and verification sections distinguish named retention from clearing a deleted file's record and check integrity after each.

## Decision -- Maintainer -- 2026-12-15

**Tier**: heavy

**ACCEPTED**. The Maintainer wrote

> Okay, I accept the retirement fix proposal at heavy tier. Go ahead with the plan and reviews, then implement through archival and resume the cut.
