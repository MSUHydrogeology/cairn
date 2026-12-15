# Plan: Limit removal to versions released at each destination

**Source proposal**: dev/proposals/archive/2026-12-15-codex-retired-destinations.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 277de3520 (Codex GPT-6.2 Sol, 2026-12-15), plan security 4ab957957 (Codex GPT-6.3 Astra, 2026-12-15)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Installer safety](../../../install/SAFETY.md), [Cut Step 5](../../release/RELEASE_PROCESS.md#251-checks-to-run)

## Build summary

Limit automatic removal to the same releases that can upgrade directly. For 0.12.0 this means v0.10.0, v0.10.1, and v0.11.0. Leave older surviving copies alone.

## What exists

The first repair at `c1f5ce7ce` checked all tags. The Maintainer then narrowed the window. Only 72 of 138 paths have versions that a supported starting release shipped. The three starting manifests identify five further moves handled by the layout catalog.

Use the existing classifier in `install/_scaffold/upgrade.py`. It matches source and destination, reconstructs rendered files from cached templates, and checks the committed copy and replacement. Security guide review also uses this evidence. Keep the existing refusal and removal code. The manifest and the layout catalog answer different questions. A layout move cannot prove a release installed a version at its new path.

**Planned symbols.** No new production symbols. The test repair added two unplanned symbols in `tests/test_installer_state_checks.py`.

| Symbol | Job |
|---|---|
| `_historical_rows` | New test helper. Use the existing `_git_blob` to build rows for old layout cases that have left the window. |
| `historical_rows` | New fixture. Supply those rows only during the tests that need them, so production permissions stay narrow. |

## The work

1. **Prove the inventory.** Use each direct starting tag and the candidate. Include every tag of the preceding two minor releases and any earlier tags of the current minor. Compare source, path, copy mode, and optional mappings. Resolve annotated tags to commits and check both ends of moves. Stop on failed Git reads before hashing.
2. **Repair the table.** In `install/_scaffold/config.py`, keep one record per retired destination, with each distinct supported checksum, release commit, and blob. Delete expired records and versions. Keep the existing classifier, lock format, replacement checks, and layout handling. In `tests/test_installer_state_checks.py`, `tests/test_upgrade_edit_check_runs_no_project_programs.py`, and `tests/release/test_upgrade_removes_retired_files.py`, use supported examples or isolated fixture records for historical cases. Preserve the refusal classes, negative controls, and host checks. The earlier failed pair needs two genuinely different versions of one script.
3. **Explain resolution.** Align `install/UPGRADE.md`, `dev/release/RELEASE_PROCESS.md`, and the 0.12.0 changelog. Check both directions within the window. Keep the failed-read stop. Record the 1.0 review of upgrade support and retirements under deferred work in `dev/PLANNING.md`. No change to direct upgrade routes.

## Scope check

An adopter controls its files, lock, and cached text. Removing an unproven digest prevents those inputs from passing as a release and authorizing deletion or bypassing review of local security rules. A development guide with its original cache can now require reconciliation during apply. This is the existing review path in the accepted proposal. No new refusal mechanism. Preserve edited and unverifiable copies, safe path checks, replacement readiness, shared caches, and commit checks. No change to graph selection or the release verdict.

## Shown working

- Compare the supported manifests with the candidate and verify every retained checksum and reference both ways. Confirm agreement with the layout catalog. Demonstrate that expired files stay untouched.
- On Mac with Cairn Python 3.13 use disposable projects and public commands. Compare plan and removal for a genuine supported script and rendered file, unproven and moved copies, and edited text and cache. Check bare finalize leaves a modified retired record alone. Verify named retention and deletion separately on a retained path. Verify the resulting lock and integrity.
- Stage a committed guide from bfc32c9c9 with matching cache. Resolve conflicts. For the same staged bytes require the guide reconciliation refusal for both a missing checksum and a different valid 64-digit hexadecimal checksum. Confirm live files and lock stay unchanged. Reconcile project rules, supply the staged guide's SHA-256, apply, and check the original file and cache remain after removal. Compare an unchanged released guide under the same settings. It must need no such review and remain removable.
- Run the existing retirement suite through the graph as the proposal specifies. Use `test_graph.py select`, coverage, and the launch preview for development checks. Reuse fresh passes. Rerun the three supported upgrade routes and integrity checks. Check prose, neutrality, and whitespace. Use the release procedure for the final candidate after archive. A new local master fast-forward requires the Maintainer's direct approval of the exact commit.

### Implementation evidence

Mac, Cairn Python 3.13.13. At `c1f5ce7ce` the first five-file graph run passed 287 cases and failed two. Both assumed a changed file but wrote the same released bytes twice. The Maintainer then narrowed the scope. The fixtures in `646f1ea29` and `77f6403d1` use supported paths, two genuinely different shipped scripts, explicit expired controls, and isolated historical fixtures for the old layout protections. No additional upgrade path or production exception.

- I independently extracted the three starting tags and the candidate at `5b4742fa8`, ran each manifest, and compared Git blob reads with the archived bytes. Of 77 disappeared paths, five moved. The other 72 account for exactly 96 versions in `64edfd51e`. Both directions matched, with no extra permissions, missing entries, or mismatched references. The manifest did not change.
- At `77f6403d1`, removal in disposable projects cleared a supported script and rendered file with its cache. It kept an expired path, a moved copy, expired or development bytes at supported paths, edited text, and an edited cache. Bare finalize left an unmatched record alone. Named retention preserved the baseline and refreshed the recorded hash. After deliberate deletion, named finalize cleared the record. Both resolutions passed integrity.
- At the same commit the guide from `bfc32c9c9` needed review. Missing and wrong 64-digit checksums refused without changing live or staged files. The reviewed checksum allowed apply and removal kept the guide, record, and cache. The v0.11.0 control applied without review and removal cleared all three. Both passed integrity.
- At `646f1ea29` the supported v0.10.0, v0.10.1, and v0.11.0 upgrades passed integrity on 267, 265, and 261 records. The first two used the documented layout moves. Only test fixtures changed after that trial.

- At `77f6403d1` six selected development files and the retirement release file gave 460 passes, one skip, and one failure. Resetting the simulated cache failure also removed the test setup before the retry. In `8b5fe2dce` only that simulated failure ends before the retry. I kept all assertions. At `ad35cb983` the two selected files passed all 236 cases. All seven files now have passing results. The cut covers other files and hosts.
- The graph coverage reports showed no missing promises for these changes. I checked the new test symbols against Code Map and searched the test fixtures. The historical rows reuse the existing Git read and supply test data that the production table no longer has.

## Review outcomes

- Ordinary 1 taken. Step 3 gives both historical installer paths and both directions of proof.
- Security 1 taken. Shown working tests newly authorized script and rendered versions from v0.2.0.
- Security 2 taken. Shown working isolates the guide review from argument and conflict failures.

## Plan change -- Maintainer -- 2026-12-15

> Yes, let's do the rolling two-minor-version window. Go ahead and revise the plan accordingly, implement through archival, and resume the cut.

**Scope delta**. The direct upgrade window replaces the all-tags inventory. The seven additional v0.2.0 checksums and the earlier guides fall outside it, as do all other versions last shipped before v0.10. The first review's historical command and the two v0.2.0 controls applied to the earlier implementation. Their evidence does not authorize removal in the revised one. Keep both directions of proof and all security checks in the window.

## Implementation closeout -- Codex -- 2026-12-15

I verified the retirement table against all three supported releases. All 96 versions match their destinations. The upgrade trials and seven graph files passed on Mac with Cairn Python 3.13.13. I found no outstanding repair. The archive commit updates the 0.12.0 upgrade note. The cut checks the final candidate on each host. The board carries the v1.0 policy review.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 66.2% (5,559 of 8,396 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| ready-to-archive | gpt-6.3-astra | frontier | 1 | 48303.6 | none | unknown | none |
| awaiting-code-review | gpt-6.3-astra | frontier | 11 | 513671.6 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 9 | 76616.4 | none | unknown | none |
| awaiting-code-review | gpt-6.2-sol | high | 6 | 77279.3 | none | unknown | none |
| implementing | gpt-6.3-astra | frontier | 225 | 16929458.4 | 590.7 s | unknown | 7 |
| 2 | gpt-6.3-astra | frontier | 40 | 2017046 | none | unknown | none |
| implementation | gpt-6.2-sol | high | 13 | 172116.5 | none | unknown | none |
| implementing | gpt-6.2-sol | high | 3 | 38826.4 | 590.7 s | unknown | 7 |
| revising-plan | gpt-6.3-astra | frontier | 4 | 315922 | none | unknown | none |
| awaiting-plan-review | gpt-6.3-astra | frontier | 27 | 1987454.8 | none | unknown | none |
| plan-security-review | gpt-6.3-astra | frontier | 11 | 400839.6 | none | unknown | none |
| drafting | gpt-6.3-astra | frontier | 5 | 481866 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-retired-destinations.md&#58; decision | gpt-6.3-astra | frontier | 7 | 514251.6 | none | unknown | none |

Commits: 17 before the archive commit (changed the plan or name it).

## Code review -- Codex GPT-6.2 Sol -- 2026-12-15

Reviewed `fc2bcdeac`. The narrower inventory implements the Maintainer's recorded window. I compared the configuration and test changes with `28654b600` and traced consumers of the table in `install/_scaffold/upgrade.py`. The nine Markdown paths whose replacement is the new security guide still participate in reconciliation. Their narrower digest lists can require review of old local rules. The commit leaves the reconciliation check itself intact. I read the implementation evidence for the refused checksums and the released-guide comparison.

The changes to the release tests preserve the nested-file and sibling checks and use both supported and expired script and rendered examples. The old coupling path now has a positive preservation assertion for both file and lock record. In the state checks, the historical fixture supplies rows for the old path refusals, while the release tests exercise the production table. The cache retry keeps those rows active and lifts only the simulated removal failure before checking recovery. I found no new skip or relaxed host requirement in the changed tests.

Planned symbols checked: `_historical_rows` and `historical_rows`. The fixture reuses the existing `_git_blob` reader in the state tests and injects historical inputs for their existing checks. I found no new production function or newly private cross-module caller.

The 0.12.0 changelog entry is still due at archive under the working-tree rules. Its existing upgrade bullet says the preview flags edited tools. Add the exact-path, supported-release condition and the preservation of unproven copies there, as Step 3 requires.

I did not rerun the permanent tests or reconstruct the full manifest inventory. The set-wide check and the three upgrade trials are the recorded implementation evidence. The final candidate's release check is still due after archive.
