# Plan: Upgrade existing projects to the security toolset

**Source proposal**: [Security toolset](../proposals/archive/2026-12-14-codex-security-toolset.md)
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Build summary

Upgrade existing projects to the new security commands, keeping each project's earlier checks, review duties and local settings.

Proposed paths:
- `dev/modules/security.md`

## What exists

I read the ordinary upgrade, module adoption, inventory and retirement paths. `_compute_upgrade` adds files for installed modules using Cairn's catalog. `_write_stage` prepares the reviewed files and `_apply_upgrade` checks the original lock, ancestors and destinations before writing. `_classify_retired_records` identifies old copies using Cairn's shipped digests. `--remove-retired` also checks the last commit for the same bytes. `_succeed_profile_modules` handles one-to-one replacements and cannot preserve several independent choices with one bundle name. The inventory already uses shipped digests to keep adopter changes to generated entries.

**Planned symbols.** The [install plan](2026-12-14-security-install-and-upgrade.md) owns `security_modules`, `security_settings` and `security_axes` in `config.py`. Extend the existing `cmd_upgrade` promises for migration, stage freshness, retained settings and safe retirement. New private helpers in `upgrade.py` are listed below.

| Symbol | Job |
| --- | --- |
| `_security_upgrade_state` | Derive the planned roster, recorded and requested duties, and profile input evidence. New shared computation for preview, stage and apply because a roster alone cannot express earlier choices. |
| `_security_guide_handoff` | Use the retirement classifier to identify old guides requiring review and prepare the corresponding review in the staged guide. New because the ordinary merge has one ancestor and this handoff has several. |

## The work

1. **Keep the project's choices** in `install/_scaffold/upgrade.py`. Take `security.checks` from the lock when present. Otherwise derive it from the old roster before adding the mandatory files. An old `security-verification`-only lock gains basic content scanning and the bundle, with zero admitted local checks. Carry previous non-content choices and opt-outs through apply, finalization and later upgrades. A missing content scanner appears in the preview as the one added baseline duty. A valid current profile can request a different set of duties. Compare its explicit security selections, removals and preset transition with the recorded duties, accounting for historical defaults and a superseded `content-security` removal. Show the difference and leave apply blocked until the Maintainer resolves it in the committed profile and stages again. An unrelated scientific preset change keeps the existing bundle choice. Explicit `--adopt-module security` is the route for a content-only project to choose the bundle. It uses the install plan's checks and prerequisites and keeps edits in the guide. `--init-lock` keeps recognized legacy selections as migration input.
2. **Stage and apply through the existing upgrade.** Use the same resolved roster for the catalog, preview, discovery inventory and new lock. Render old and new guide text with the security axis of their respective rosters. Keep the existing destinations and bytes of content roots, allowlist, reviewed baselines and sweep, API and website policy, including locally edited copies. Check their path ownership with the ordinary collision preflight. Keep requirements such as `python_package` tied to the corresponding check. Show the pending file count and use the existing refusal for structural additions with `--to`. At apply, recompute and compare the transition against the staged evidence and current lock, profile and old-guide state before any live write. Persist the resulting roster and duties together through the existing lock-last path. Keep old names readable in legacy profiles so a textual many-to-one rename cannot erase an opt-out. Use the current inventory reconciler to remove superseded shipped blocks and preserve local text.
3. **Move the instructions before retiring the old route.** Map the seven old security guides and auxiliary network instructions to their sections in `dev/modules/security.md`. Use the existing staged conflict workflow when an old guide differs from shipped text or its ancestor cannot be proved. Have the Maintainer carry local instructions, including custom independent Security Review triggers, into the staged guide. Keep old guides, commands and governing instructions active until the reconciliation is applied. Keep edited executables and report their replacement calls. Apply refuses unresolved security handoffs even with `--ack-review-only` or `--force`. Protect `--remove-retired` and finalization from completing an old security route while its replacement is pending. Scoped finalization of unrelated paths retains its current contract.
4. **Retire shipped copies.** Add exact source and destination pairs and shipped blob digests to `_RETIRED_INSTALLS` in `install/_scaffold/config.py`. Leave same-destination settings out of retirement. Use the current removal command after applying the new route. An unchanged old copy requires the same shipped-byte and last-commit evidence as other retirements. Keep an edited file available for inspection. Extend the old-path advisory with the replacement entry points. Describe the Maintainer's preview, guide reconciliation, apply and retirement sequence in `install/UPGRADE.md`.

## Scope check

This plan delivers the accepted migration and retirement. The install, command and audit plans supply the replacement files, active doctrine, runtime integrity checks and self-hosted copies. The adopter's active security guide is the doctrine surface here. Upgrade carries the text through its review path and preserves the independent review duty.

For the new apply refusals, a contributor able to change a project profile, staged selection or old instruction could switch checks or drop a trigger between review and apply. That is the installer threat model for edited project instructions and stale project data. Bind the transition to the current lock, profile and guides, and reuse the unresolved-conflict and containment checks. The Maintainer still decides whether the reconciled wording means the same thing. The existing upgrade threat model covers writers stopped during apply.

## Shown working

- Extend `tests/release/test_upgrade_module_additions.py` through `scaffold.py upgrade` to cover content omitted, content alone, verification alone and both network tools. Check preview, installed files and lock after apply, finalize and a second stage. Verification alone still reports `NOT_APPLICABLE` after apply. Both network tools retain their settings and use one installed engine. A move between scientific profiles keeps content and introduces no optional duties. Check explicit bundle adoption from content-only, including an edited guide.
- Use the same test file to follow a local review trigger from the legacy guide into the active guide. Show unreconciled stage, profile disagreement and a changed old guide between stage and apply all leave the old route and lock in place. Place one misleading change in the staged selection as the negative case. Record the refusal and compare the original bytes once.
- Extend `tests/release/test_upgrade_removes_retired_files.py` for the cutover order and two copies of a retired entry, one unmodified and one edited in separate scratch projects. Reuse `tests/release/test_upgrade_lists_old_paths.py` for command references in tracked text. Preserve the existing containment and hostile-project checks and run the graph-selected files in scope.
- Check the archived proposal link, the adopter instructions and public promises with the standing prose and graph checks. These are the planned checks. I read the implementation paths and have run no migration, retirement or platform tests for this draft.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I found no plan finding. I compared the migration with the accepted proposal and read the retirement classifier, profile renamer and inventory reconciliation routes. I did not run an upgrade or test the proposed refusals; the implementation does not exist yet. The security review is separate.

**Foundations**:

1. **What already exists?** `_classify_retired_records` distinguishes shipped, changed, unprovable and blocked files; `_succeed_profile_modules` rewrites individual module names. I also searched for inventory reconciliation and found `_reconcile_upgrade_inventory`, which handles generated blocks. The plan reuses these routes while adding the multi-guide handoff and the separate record of duties that a single bundle name cannot express.
2. **Is the arc complete?** The plan carries legacy selections and settings into preview, stage, apply, finalization and a later stage. It retains the old route during unresolved handoffs, binds apply to the inputs reviewed, and leaves edited retired files available. The install and command plans must supply the replacement guide and entry points before this cutover can be checked end to end.
3. **Is there a simpler set of changes, including fewer tests?** A direct rename cannot distinguish old opt-outs from an instruction to enable the whole bundle. The proposed reuse of the existing conflict and retirement paths is narrower than a separate migration command. The tests cover distinct choices, stale evidence and retirement cases; I found no safe cut by reading the plan.

## Security Review -- Codex GPT-6 (plan stage, heavy tier) -- 2026-12-14

I read the accepted proposal and traced staging, apply, explicit adoption, finalization and retirement in `bfc32c9c9`. I ran no upgrade or platform tests.

**Foundations**

1. **What already exists?** `_apply_upgrade` checks the live lock, ancestors and destinations. `_classify_retired_records` uses Cairn's shipped-byte evidence. `_cmd_adopt_collisions` already shows the pattern for an operator to authorize specific reviewed bytes.
2. **Is the arc complete?** The draft covers stale live inputs. It needs a check for edited staged output and a positive test for when the replacement becomes active.
3. **Is there a simpler set of changes?** Reuse the current stage for guide edits and the ordinary addition preflight for security executables.

**Findings**

1. **Bind the reconciled guide to the review.** In `_apply_upgrade`, exactness checks cover the list of staged names and the conflict check looks for markers. A contributor with access to the review area could change the reconciled guide after review and remove a local trigger while the lock, profile and old-guide hashes still match. Bind the exact guide bytes to the Maintainer's apply authorization outside editable stage metadata. Prove a change to the reviewed guide alone refuses before a live write.
2. **Require positive evidence of cutover before retirement.** `_cmd_remove_retired` and `_cmd_finalize_lockfile` can run without a stage, and `_apply_upgrade` can write some files before lock advancement fails. A pending-stage check alone would miss a checkout with no stage or a failed, partial apply. Require the completed transition and the required replacement files before retiring or clearing the legacy records. Test retirement before the first stage and after an interrupted apply, then complete the retry and show retirement succeeds.
3. **Check bundle adoption before recording executable ownership.** `_cmd_adopt_module` currently records a differing executable already at an unowned destination and warns. A contributor could preplace a file that the new bundle would then attest. For newly selected security executables, use the ordinary addition collision refusal before writing any files or checks. Test a differing pre-existing executable and verify the lock and live guide remain unchanged.
