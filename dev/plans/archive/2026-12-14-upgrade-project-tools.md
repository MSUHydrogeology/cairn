# Plan: Upgrade to the consolidated project tools

**Source proposal**: [Consolidate project tools](../../proposals/archive/2026-12-14-codex-consolidate-project-tools.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Proposal costs**: omit
**Opened**: 2026-12-14
**Reviews**: plan security 021aabec9 (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Upgrade gives existing projects their selected replacement tools and keeps locally edited copies of the old tools.

## What exists

`module_specs` supplies the files owed to an installed module. `_compute_upgrade` stages new files and merges existing prose, including conflict checks for occupied destinations. Its text merge uses one token map for the cached ancestor and new prose, and keeps populated project slots. `_classify_retired_records` recognizes only exact source and destination pairs in Cairn's catalog and checks released bytes and the project's last commit before deletion. The existing security cutover also waits for published replacement records. `_old_path_lines` reports references in tracked project automation and managed slots. `_old_tool_hook_notes` already checks installed pre-commit and post-commit hooks with bounded reads. These are the reuse points.

**Planned symbols.**

| Symbol | Job |
| --- | --- |
| `_project_tool_tokens` | Derive the next claim-check command from the recorded command and selected replacement. Reuse the installer default and keep the recorded map for reconstructing the ancestor. |
| `_project_tool_replacement_ready` | Check the replacement files and published records before the retirement classifier offers removal. Reuse the containment and regular-file reads used by the security cutover. |

## The work

1. **Render the upgraded instructions.** In `install/_scaffold/upgrade.py`, use the existing addition paths for the consolidated prose command and the Session checker. Leave occupied destinations to normal collision handling. Change the recorded `claim_check_command` only when it equals an exact Cairn default from a released layout and the launcher and required claim-check files match Cairn's selected source. At apply, use the bytes the existing stage freshness check verifies for staged files. An adopted local replacement keeps the old default. Use the old value for the merge ancestor and the new value on the incoming side, in staged review-only copies and in newly added prose. Keep the cached raw templates. Refresh an exact stock generated claim slot from its rendered replacement while preserving locally edited slot text and reporting any remaining old invocation. Preserve other configured command values, including arguments, and write the new token with the successful apply's lockfile. Keep the project's profile and scripts as written. An upgrade targeting a historical source with the old command keeps its old rendering.
2. **Record what can retire.** In the retirement section of `install/_scaffold/config.py`, add the released sources for the five prose scripts, model checker and two forge label scripts. Use each distinct released blob for the actual recorded source/destination pair. Released layouts include `scripts/` and `dev/tools/`. Read the installer catalog at each tag as well as the file history. `markdown_links.py` is absent from the published tags checked through v0.11.0, so there is no released blob to authorize its deletion. Put literal replacement advice on the rows. The label replacements are `python install/labels.py --target <project> --forge github --dry-run` and the corresponding GitLab command, run from the Cairn release.
3. **Wait for the replacement.** Keep deletion in the explicit `--remove-retired` step. In the shared classifier, make `--plan`, retirement and finalization see the same pending state when the relevant new command or its required package files are absent, unsafe to read, or lack the expected published record. Scoped and forced finalization also preserve the entire pending row. Check the exact new source and destination pairs against Cairn's selected mappings and compare safely read bytes to the trusted replacement source. For label scripts, check the release command at its fixed location in Cairn. Match the guide's lock baseline to the trusted source and require the safely read live setup instruction to name the exact release command for that forge. Neither operation runs the label command or contacts a forge. Preserve existing deletion checks and lock-last retry behavior. A spoofed record or a half-applied upgrade cannot authorize deletion. A configured claim override that still names the old executable is a reason to keep that executable and report the invocation.
4. **Report action for old invocations.** Reuse the bounded tracked-file and hook advisories. Report the old reference and the advisory replacement for each affected script, including the release-side location for label setup. Respect the selected source when it still carries the old executable. Keep printing escaped filenames and Cairn-owned guidance. Treat project commands as text and keep the report advisory.

**Doctrine surface.** This plan implements the upgrade path. The consolidation plan owns the governing and shipped prose, the adoption guide and release notes.

## Scope check

This plan carries the proposal's upgrade and retirement work. The companion plans supply the new commands, mappings and documentation. Keep the existing Git reader and upgrade safety checks.

## Shown working

- Through the public scaffold command, extend [retired-file coverage](../../../tests/release/test_upgrade_removes_retired_files.py) with a v0.11.0 project with both prose and model tooling plus issue capture. Preview and stage the expected additions, and check that a pre-apply removal attempt keeps old copies even if a pending replacement exists on disk. Apply, verify the replacement records and run the installed local commands. Then remove only proven copies, keep an edited script and its record, and verify integrity. An absent or linked replacement after apply keeps its predecessor and its record in scoped and forced finalization as well as explicit removal. A review-only guide acknowledged with an old live setup instruction keeps the label script.
- Extend [old-path coverage](../../../tests/release/test_upgrade_lists_old_paths.py) with tracked automation naming a moved checker and the old forge script. Confirm preview and successful apply give the new invocations and leave the automation byte-identical. Use an installed hook for the same advisory where applicable. Check that a historical destination carrying the old scripts gives no false retirement advice.
- Use the existing [upgrade fixtures](../../../tests/unit/test_upgrade_components.py) to check the stock token, a customized claim slot and a failing override. Test the override after upgrade by invoking the installed combined check, checking its incomplete result and the absence of the command's marker, then running the override separately and observing its failure. Check that the public upgrade refuses a conflicting protected launcher. Adopt a different optional claims file and check that the stock command stays on the old path. Check that an unrelated profile token and a filled mapping survive.
- Run named permanent tests through the graph and applicable prose gates. Keep the protected upgrade checks. Security Review's deletion probe supplies matching project records for a replacement that is absent or linked, and confirms that the old released copy stays; no live service is needed.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their existing homes.
<!-- cairn:end verification-commands -->

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I found no additional findings. I compared the plan with the accepted proposal, the retired-record classifier, the security cutover, old-path and hook advisories, and their existing upgrade tests at `73dde000f`. The plan assigns the accepted preservation, replacement and advisory outcomes to public upgrade checks. I searched for existing cutover and advisory helpers and found the ones the plan names. I did not run an upgrade or tests, and I did not independently inventory every released source and destination pair. The release-catalog inventory and the behavior of the implementation therefore remain to be checked against the plan's stated evidence.

## Implementation handoff -- Codex -- 2026-12-14

The Mac graph batch in the [installation plan](2026-12-14-consolidate-project-tools.md) ran under Cairn Python 3.13.13. At 452e49abd, old-path and module-addition checks passed. The adoption fixture still named the old parser. The preview test expected every file in a shortened list. The collision test expected the installer to adopt a protected launcher. I kept the protection and checked both the refused launcher and an adoptable claims file. I repeated the six affected files with `python -B dev/tools/test_graph.py run --retry -n 5 --files` at c657b17eb. Five passed. The retirement case changed ten unrelated lock records, so applying the earlier stage correctly failed. The disposable probe confirmed the refusal before writes. The fixture now stages again. The same command for tests/release/test_upgrade_removes_retired_files.py alone at 7999eec04 passed all 17 cases.

The v0.11.0 cases exercise a filled mapping, custom checker, edited legacy tool and an acknowledged guide that still names an old command. Missing and linked replacements kept the old checker and its record through retirement and both finalization routes. The comparison with aa9085625 found no new missing Promises or unresolved guards.

## Review outcomes

1. Taken, Security Review. Work item 1 and the public collision check bind the new default to Cairn's selected source and the verified stage bytes.
2. Taken, Security Review. Work item 3 requires the current guide instruction and the trusted baseline, and the review-only check exercises that distinction.
3. Taken, Security Review. Work item 3 and the missing or linked replacement check preserve pending records in both finalization forms.

## Implementation closeout -- Codex -- 2026-12-14

The v0.11.0 project kept its filled model mapping, custom checker and edited old tool. The installer waited for working replacements. In the stock retirement probe, explicit removal cleared six unchanged scripts and retained the edited seventh. The graph passed the corrected case and the independent review found no additional issue. I did not change the checks for a stale stage or a protected launcher.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 79.4% (8,243 of 10,379 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.3-astra | frontier | 1 | 68500.8 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 14 | 81178.1 | none | unknown | none |
| handoff | gpt-6.1-terra | medium | 5 | 50085.5 | none | unknown | none |
| handoff | gpt-6.3-astra | frontier | 2 | 119599.6 | none | unknown | none |
| retry-retirement | gpt-6.3-astra | frontier | 10 | 574386 | 72.5 s | unknown | 1 |
| implement | gpt-6.2-sol | high | 112 | 2868298.6 | none | unknown | none |
| revise-plan | gpt-6.2-sol | high | 15 | 212471.1 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 8 | 39466.05 | none | unknown | none |
| plan-security | gpt-6.2-sol | high | 12 | 146827.7 | none | unknown | none |
| write plan | gpt-6.2-sol | high | 15 | 282349.1 | none | unknown | none |

Commits: 16 before the archive commit (changed the plan or name it).

## Code review -- Codex (independent Reviewer) -- 2026-12-14

I found no additional findings at `120683e84`. I compared the accepted upgrade outcomes with the classifier, token migration, finalization, and old-path and hook reporting. The classifier checks the selected replacement and its recorded bytes before retirement; the pending branch keeps the row during finalization. The claim token uses the old value for the merge ancestor and the verified replacement for the incoming side. I repeated the plan's reuse search and searched for cutover and retirement helpers; the existing security cutover and advisory helpers are the relevant matches.

I read the new public upgrade cases and their assertions. The missing and linked replacement cases supply the Security Review's requested deletion probe, including scoped and forced finalization. The handoff records their passing graph run on macOS with Cairn Python 3.13.13. The override, collision, review-only guide, edited script and historical advisory cases cover the other named paths. The changed upgrade tests add assertions without removing an existing refusal or guard. The recorded coverage comparison found no new missing promises or unresolved guards.

I did not run permanent tests or contact a forge. I did not independently inventory every released blob or run the upgrade on Windows. The release catalog inventory and cross-platform behavior remain dependent on the implementation evidence and later host checks.
