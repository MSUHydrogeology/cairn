# Plan: Limit removal to versions released at each destination

**Source proposal**: dev/proposals/archive/2026-12-15-codex-retired-destinations.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Installer safety](../../install/SAFETY.md), [Cut Step 5](../release/RELEASE_PROCESS.md#251-checks-to-run)

## Build summary

Correct the installer's evidence for all 138 retired paths. Keep automatic removal for each proven release at its actual destination. Keep all other copies for the project to resolve.

## What exists

In `install/_scaffold/config.py`, part of `_RETIRED_INSTALLS` gives multiple destinations the same versions. Other rows cite development commits. The initial check at `b7c7664eb` found 95 unmatched permissions and 17 inaccurate references across the table. These are leads to verify, not a deletion list. The old and new layouts can legitimately share bytes.

Use the existing classifier in `install/_scaffold/upgrade.py`. It matches source and destination, reconstructs rendered files from cached templates, and checks the committed copy and replacement. Security guide review also uses this evidence. Keep the existing refusal and removal code. The manifest and the layout catalog answer different questions. A layout move cannot prove a release installed a version at its new path.

**Planned symbols.** None.

## The work

1. **Prove the inventory.** In private scratch, extract every tag from v0.2.0 through v0.11.0 independently. Run each tag's own installer manifest, check optional and profile mappings, and trace both ends of moves. Resolve annotated tags to commits. For each installed source, destination, and copy mode, require successful Git reads of the raw template, compute SHA-256, and record the blob ID. Identify any tagged versions missing from the table too. Stop on unavailable evidence.
2. **Repair the table.** In `install/_scaffold/config.py`, keep one tuple for each distinct proven checksum at the exact destination, with its release commit and blob. Split shared destination lists where versions differ. Retain the two earlier guides, manual-only records, replacement advice, and row identities. A development reference to genuinely shipped bytes needs its provenance repaired. Remove only unsupported permissions. Do not generate a runtime lookup, change the lock format, or change layout cleanup. Check fixtures that use these rows and correct only invalid setup while preserving their public checks, guards, and negative controls.
3. **Explain resolution.** In `install/UPGRADE.md`, cover moved copies, named retention or deletion, and the staged security guide. In `dev/release/RELEASE_PROCESS.md`, compare all records to every release, including earlier tags, and preserve the failed-read stop. Add the adopter-facing change to `CHANGELOG.md` under 0.12.0 at closeout. No doctrine change.

## Scope check

An adopter controls its files, lock, and cached text. Removing an unproven digest prevents those inputs from passing as a release and authorizing deletion or bypassing review of local security rules. A development guide with its original cache can now require reconciliation during apply. This is the existing review path in the accepted proposal. No new refusal mechanism. Preserve edited and unverifiable copies, safe path checks, replacement readiness, shared caches, and commit checks. No change to graph selection or the release verdict.

## Shown working

- Compare all 138 rows independently against the tags, including absent permissions, duplicate versions, and commit and blob identity. Compare the manifests for v0.11.0 and the candidate and retain the v0.3.0 to v0.4.0 control. Trace rendered versions through the real cache and settings rules.
- With Cairn Python 3.13 on Mac use disposable projects and public upgrade commands. Compare the plan with removal. Confirm a genuine committed copy clears, a development copy and wrong-path copy stay, and edited rendered text and cache survive. Check bare finalize leaves an unrecognized copy alone. Separately retain by named finalize and delete deliberately then clear by named finalize. Verify the lock and integrity for each.
- Stage a committed unrecognized security guide with matching cache. Refuse missing and wrong checksums. Reconcile project rules, supply the staged guide's SHA-256, apply, and check the original file and cache remain after removal. Compare an unchanged released guide under the same settings. It must need no such review and remain removable.
- Run the existing retirement suite through the graph as the proposal specifies. Use `test_graph.py select`, coverage, and the launch preview for development checks. Reuse fresh passes. Rerun the three supported upgrade routes and integrity checks. Check prose, neutrality, and whitespace. Use the release procedure for the final candidate after archive. A new local master fast-forward requires the Maintainer's direct approval of the exact commit.

## Review outcomes

None yet.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex GPT-6.2 Sol -- 2026-12-15

**Foundations**

1. **What already exists?** Planned symbols checked: none. A search for retirement classification found `_classify_retired_records` in `install/_scaffold/upgrade.py` and its callers for removal, finalize and security guide review. The existing classifier can use the corrected table.
2. **Is the arc complete?** The plan carries over the accepted proposal's full-table repair, manual resolution routes and security guide comparison. The expanded release procedure needs the historical command and the pass conditions below.
3. **Is there a simpler set of changes?** Reuse the existing classifier and retirement suite. Use the public command cases named by the proposal to check the changed permissions and the existing graph evidence for overlapping checks.

**Finding**

1. Make Step 5 runnable on the full release range and state what must match before the cut continues. The current procedure names only `install/scaffold.py --manifest`. In the archived v0.2.0 tree the installer is `bootstrap/scaffold.py`, as confirmed by the earlier manifest extraction. The current procedure also directs the reader from newly disappeared destinations to the retirement table. A reader following that direction could update those rows and leave unsupported permissions in old rows. In the revised procedure, give the historical installer path and direct the person running the cut to compare in both directions: every retired row's permissions must be proved, and every distinct released version for that row must be present. Check the release commit and blob for each permission, and keep the failed-read stop. This uses the same comparison Step 1 already plans and makes it repeatable at the next cut.

I read the plan at `189658f7b`, the accepted proposal, the classifier and the saved tag comparison. The saved comparison reports 47 new and 91 older rows and confirms the earlier installer path. I did not rerun the full inventory, the test graph or an upgrade. Those checks remain implementation evidence.

## Plan review -- Internal Security Review -- Codex GPT-6.3 Astra -- 2026-12-15

**Important. Exercise both kinds of newly authorized removal.** I compared the saved v0.2.0 manifest evidence with the listed versions and independently hashed the seven missing templates from Git. All seven hashes agree with the evidence. Six are rendered. The seventh is the verbatim script `tools/lifecycle_metrics.py`. Adding them under Step 2 expands what an adopter's committed files and lock can cause Cairn to delete. In `install/_scaffold/upgrade.py` at `189658f7b`, lines 1082–1108 use only the digest list for the version check. An incorrect addition can authorize removal even with a bad release reference.

Use the planned genuine-copy probe for both v0.2.0 cases, for example that script and the historical destination dev/NEXT_SESSION.md. Confirm the tagged installer writes the exact source, destination and mode, including the rendered copy's cache (v0.2.0 `bootstrap/scaffold.py`, lines 1374–1388). Keep the wrong-path and edited controls. Leave unrelated destinations and manual-only records unchanged.

**Important. Isolate the guide refusal.** An adopter's matching development cache could let local rules disappear without reconciliation. Use the development template at `bfc32c9c9` (`install/_scaffold/config.py`, line 1707). Resolve staged conflicts first. Try a missing checksum and a different valid 64-digit hexadecimal checksum against those same reviewed bytes. Require the reconciliation message at `upgrade.py` lines 4739–4742 and unchanged live files and lock. Malformed input stops at line 6842 before this comparison. Then supply the correct digest.

**Foundations**

1. **Reuse.** No new symbols. The handoff calls the retirement classifier with Git checks disabled at lines 1236–1237.
2. **Coverage.** The released guide control distinguishes ordinary handoff from project review.
3. **Simpler approach.** Reuse the refusal pattern in `tests/release/test_upgrade_module_additions.py` lines 201–210 in disposable projects.

I checked source and hashes. I did not run upgrades or permanent tests.
