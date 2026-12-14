# Plan: Upgrade to the consolidated project tools

**Source proposal**: [Consolidate project tools](../proposals/archive/2026-12-14-codex-consolidate-project-tools.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Proposal costs**: omit
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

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

1. **Render the upgraded instructions.** In `install/_scaffold/upgrade.py`, use the existing addition paths for the consolidated prose command and the Session checker. Leave occupied destinations to normal collision handling. Change the recorded `claim_check_command` only when it equals an exact Cairn default from a released layout and the upgrade carries the new checker. Use the old value for the merge ancestor and the new value on the incoming side, in staged review-only copies and in newly added prose. Keep the cached raw templates. Refresh an exact stock generated claim slot from its rendered replacement while preserving locally edited slot text and reporting any remaining old invocation. Preserve other configured command values, including arguments, and write the new token with the successful apply's lockfile. Use the existing stage freshness check and derive the token change from trusted source and the current lock at apply. Keep the project's profile and scripts as written. An upgrade targeting a historical source with the old command keeps its old rendering.
2. **Record what can retire.** In the retirement section of `install/_scaffold/config.py`, add the released sources for the five prose scripts, model checker and two forge label scripts. Use each distinct released blob for the actual recorded source/destination pair. Released layouts include `scripts/` and `dev/tools/`. Read the installer catalog at each tag as well as the file history. `markdown_links.py` is absent from the published tags checked through v0.11.0, so there is no released blob to authorize its deletion. Put literal replacement advice on the rows. The label replacements are `python install/labels.py --target <project> --forge github --dry-run` and the corresponding GitLab command, run from the Cairn release.
3. **Wait for the replacement.** Keep deletion in the explicit `--remove-retired` step. In the shared classifier, make `--plan`, retirement and finalization see the same pending state when the relevant new command or its required package files are absent, unsafe to read, or lack the expected published record. Check the exact new source and destination pairs against Cairn's selected mappings and compare safely read bytes to the trusted replacement source. For label scripts, check the release command at its fixed location in Cairn and use the installed issue-capture guidance and its current lock baseline as the sign that the label instructions were upgraded. Neither operation runs the label command or contacts a forge. Preserve existing deletion checks and lock-last retry behavior. A spoofed record or a half-applied upgrade cannot authorize deletion. A configured claim override that still names the old executable is a reason to keep that executable and report the invocation.
4. **Report action for old invocations.** Reuse the bounded tracked-file and hook advisories. Report the old reference and the advisory replacement for each affected script, including the release-side location for label setup. Respect the selected source when it still carries the old executable. Keep printing escaped filenames and Cairn-owned guidance. Treat project commands as text and keep the report advisory.

**Doctrine surface.** This plan implements the upgrade path. The consolidation plan owns the governing and shipped prose, the adoption guide and release notes.

## Scope check

This plan carries the proposal's upgrade and retirement work. The companion plans supply the new commands, mappings and documentation. Keep the existing Git reader and upgrade safety checks.

## Shown working

- Through the public scaffold command, extend [retired-file coverage](../../tests/release/test_upgrade_removes_retired_files.py) with a v0.11.0 project with both prose and model tooling plus issue capture. Preview and stage the expected additions, and check that a pre-apply removal attempt keeps old copies even if a pending replacement exists on disk. Apply, verify the replacement records and run the installed local commands. Then remove only proven copies, keep an edited script and its record, and verify integrity. A replacement missing after apply must still keep its predecessor.
- Extend [old-path coverage](../../tests/release/test_upgrade_lists_old_paths.py) with tracked automation naming a moved checker and the old forge script. Confirm preview and successful apply give the new invocations and leave the automation byte-identical. Use an installed hook for the same advisory where applicable. Check that a historical destination carrying the old scripts gives no false retirement advice.
- Use the existing [upgrade fixtures](../../tests/unit/test_upgrade_components.py) to check the stock token, a customized claim slot and a failing override. Test the override after upgrade by invoking the installed combined check, checking its incomplete result and the absence of the command's marker, then running the override separately and observing its failure. Check that an unrelated profile token and a filled mapping survive.
- Run named permanent tests through the graph and applicable prose gates. Keep the protected upgrade checks. Security Review's deletion probe supplies matching project records for a replacement that is absent or linked, and confirms that the old released copy stays; no live service is needed.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their existing homes.
<!-- cairn:end verification-commands -->

## Plan review -- Codex (Security Review) -- 2026-12-14

Findings on `73dde000f`, from the plan, accepted proposal and paths below. I read the existing public upgrade path. The proposed deletion probe awaits implementation.

1. **An adopted collision can become the new default checker.** The existing collision route records a project file as a fork (`install/_scaffold/upgrade.py:3384–3498`). If “carries the new checker” means a mapping or published row exists, a checkout that supplies its own launcher or package leaf can get new instructions pointing at its code. Refusing deletion alone still leaves the generated command pointing there. Closes it: advance the stock token and refresh the generated slot only when the launcher and required claim-check files match the selected trusted source, using apply's verified bytes for staged files. A public upgrade case adopts a different launcher and checks that the stock command stays on the old path.
2. **A new guide baseline can coexist with old label instructions.** `--ack-review-only` can publish a recovered upstream ancestor while leaving the live file in place (`upgrade.py:4848–4871`, `4941–4945`). A project-controlled guide can therefore still direct agents to the soon-deleted script even with the expected ancestor. Closes it: bind the baseline to the trusted source and require the safely read live setup instruction to name the exact release command for that forge. Check an acknowledged review-only guide with the old instruction and assert the old script stays.
3. **Pending needs a specific finalization branch.** The finalize loop clears `gone`, handles `blocked`, and otherwise can advance the record hash (`upgrade.py:3751–3787`). Closes it: specify that pending never clears or rehashes an affected row, including in scoped and forced finalization. The absent or linked replacement probe should also check that both finalization forms preserve the affected record.

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I found no additional findings. I compared the plan with the accepted proposal, the retired-record classifier, the security cutover, old-path and hook advisories, and their existing upgrade tests at `73dde000f`. The plan assigns the accepted preservation, replacement and advisory outcomes to public upgrade checks. I searched for existing cutover and advisory helpers and found the ones the plan names. I did not run an upgrade or tests, and I did not independently inventory every released source and destination pair. The release-catalog inventory and the behavior of the implementation therefore remain to be checked against the plan's stated evidence.
