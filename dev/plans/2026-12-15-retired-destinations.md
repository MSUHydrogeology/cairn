# Plan: Limit removal to versions released at each destination

**Source proposal**: dev/proposals/archive/2026-12-15-codex-retired-destinations.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 277de3520 (Codex GPT-6.2 Sol, 2026-12-15), plan security 4ab957957 (Codex GPT-6.3 Astra, 2026-12-15)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Installer safety](../../install/SAFETY.md), [Cut Step 5](../release/RELEASE_PROCESS.md#251-checks-to-run)

## Build summary

Correct the installer's evidence for all 138 retired paths. Keep automatic removal for each proven release at its actual destination. Keep all other copies for the project to resolve.

## What exists

In `install/_scaffold/config.py`, part of `_RETIRED_INSTALLS` gives multiple destinations the same versions. Other rows cite development commits. The initial check at `b7c7664eb` found 95 unmatched permissions and 17 inaccurate references across the table. The independent comparison found seven missing v0.2.0 versions. Replace 414 entries with 326 proven entries, keeping five manual-only rows. The old and new layouts can legitimately share bytes.

Use the existing classifier in `install/_scaffold/upgrade.py`. It matches source and destination, reconstructs rendered files from cached templates, and checks the committed copy and replacement. Security guide review also uses this evidence. Keep the existing refusal and removal code. The manifest and the layout catalog answer different questions. A layout move cannot prove a release installed a version at its new path.

**Planned symbols.** None.

## The work

1. **Prove the inventory.** In private scratch, extract every tag from v0.2.0 through v0.11.0 independently. Run each tag's own installer manifest, check optional and profile mappings, and trace both ends of moves. Resolve annotated tags to commits. For each installed source, destination, and copy mode, require successful Git reads of the raw template, compute SHA-256, and record the blob ID. Identify any tagged versions missing from the table too. Stop on unavailable evidence.
2. **Repair the table.** In `install/_scaffold/config.py`, keep one tuple for each distinct proven checksum at the exact destination, with its release commit and blob. Split shared destination lists where versions differ. Retain the two earlier guides, manual-only records, replacement advice, and row identities. A development reference to genuinely shipped bytes needs its provenance repaired. Remove only unsupported permissions. Do not generate a runtime lookup, change the lock format, or change layout cleanup. Check fixtures that use these rows and correct only invalid setup while preserving their public checks, guards, and negative controls.
3. **Explain resolution.** In `install/UPGRADE.md`, cover moved copies, named retention or deletion, and the staged security guide. In `dev/release/RELEASE_PROCESS.md`, compare all records to every release, including earlier tags. Name the earlier bootstrap installer. Require complete coverage in both directions and preserve the failed-read stop. Add the adopter-facing change to `CHANGELOG.md` under 0.12.0 at closeout. No doctrine change.

## Scope check

An adopter controls its files, lock, and cached text. Removing an unproven digest prevents those inputs from passing as a release and authorizing deletion or bypassing review of local security rules. A development guide with its original cache can now require reconciliation during apply. This is the existing review path in the accepted proposal. No new refusal mechanism. Preserve edited and unverifiable copies, safe path checks, replacement readiness, shared caches, and commit checks. No change to graph selection or the release verdict.

## Shown working

- Compare all 138 rows independently against the tags, including absent permissions, duplicate versions, and commit and blob identity. Compare the manifests for v0.11.0 and the candidate and retain the v0.3.0 to v0.4.0 control. Trace rendered versions through the real cache and settings rules.
- With Cairn Python 3.13 on Mac use disposable projects and public upgrade commands. Compare the plan with removal. Confirm that v0.2.0 installs the recorded sources, paths, modes, and rendered cache. Exercise both newly authorized kinds with tools/lifecycle_metrics.py and dev/NEXT_SESSION.md. Confirm each committed copy clears, a development copy and wrong-path copy stay, and edited rendered text and cache survive. Check bare finalize leaves an unrecognized copy alone. Separately retain by named finalize and delete deliberately then clear by named finalize. Verify the lock and integrity for each.
- Stage a committed guide from bfc32c9c9 with matching cache. Resolve conflicts. For the same staged bytes require the guide reconciliation refusal for both a missing checksum and a different valid 64-digit hexadecimal checksum. Confirm live files and lock stay unchanged. Reconcile project rules, supply the staged guide's SHA-256, apply, and check the original file and cache remain after removal. Compare an unchanged released guide under the same settings. It must need no such review and remain removable.
- Run the existing retirement suite through the graph as the proposal specifies. Use `test_graph.py select`, coverage, and the launch preview for development checks. Reuse fresh passes. Rerun the three supported upgrade routes and integrity checks. Check prose, neutrality, and whitespace. Use the release procedure for the final candidate after archive. A new local master fast-forward requires the Maintainer's direct approval of the exact commit.

## Review outcomes

- Ordinary 1 taken. Step 3 gives both historical installer paths and both directions of proof.
- Security 1 taken. Shown working tests newly authorized script and rendered versions from v0.2.0.
- Security 2 taken. Shown working isolates the guide review from argument and conflict failures.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
