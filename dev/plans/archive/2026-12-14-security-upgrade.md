# Plan: Upgrade existing projects to the security toolset

**Source proposal**: [Security toolset](../../proposals/archive/2026-12-14-codex-security-toolset.md)
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan security 9ce17a719 (Codex, 2026-12-14); code usual 39d71a0e4 (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md)

## Build summary

Upgrade existing projects to the new security commands, keeping each project's earlier checks, review duties and local settings.

## What exists

I read the ordinary upgrade, module adoption, inventory and retirement paths. `_compute_upgrade` adds files for installed modules using Cairn's catalog. `_write_stage` prepares the reviewed files and `_apply_upgrade` checks the original lock, ancestors and destinations before writing. `_classify_retired_records` identifies old copies using Cairn's shipped digests. `--remove-retired` also checks the last commit for the same bytes. `_succeed_profile_modules` handles one-to-one replacements and cannot preserve several independent choices with one bundle name. The inventory already uses shipped digests to keep adopter changes to generated entries.

**Planned symbols.** The [install plan](2026-12-14-security-install-and-upgrade.md) owns `security_modules`, `security_settings` and `security_axes` in `config.py`. Extend the existing `cmd_upgrade` promises for migration, stage freshness, retained settings and safe retirement. New private helpers in `upgrade.py` are listed below.

| Symbol | Job |
| --- | --- |
| `_security_upgrade_state` | Derive the planned roster, recorded and requested duties, and profile input evidence. New shared computation for preview, stage and apply because a roster alone cannot express earlier choices. |
| `_security_guide_handoff` | Use the retirement classifier to identify old guides requiring review and prepare the corresponding review in the staged guide. New because the ordinary merge has one ancestor and this handoff has several. |
| `_security_cutover_complete` | Check that the recorded selection and the replacement files are in place before allowing retirement. New because removal and finalization also run without a stage. |
| `_recorded_security` | Use the config reader to distinguish legacy data from a current lock and explain a refusal in upgrade terms. |
| `_security_specs` | Use the existing module manifest iterator to find the required replacement destinations for an installed roster. |
| `_legacy_security_path` | Find a previous security destination in the existing retirement ledger. |
| `_security_slots` | Reuse the module directive merger for the verification slot and update the old verifier call inside that slot while keeping local instructions. |

## The work

1. **Keep the project's choices** in `install/_scaffold/upgrade.py`. Validate `security.checks` from the lock when present, including an empty list as a recorded choice. A malformed field refuses. An absent field derives the duties from the old roster before adding the mandatory files. An old `security-verification`-only lock gains basic content scanning and the bundle, with zero admitted local checks. Carry previous non-content choices and opt-outs through apply, finalization and later upgrades. A missing content scanner appears in the preview as the one added baseline duty. Compare a valid current profile's explicit security selections, removals and preset transition with the recorded duties, accounting for historical defaults and a superseded `content-security` removal. Show the difference and leave apply blocked until the Maintainer resolves it in the committed profile and stages again. An unrelated scientific preset change keeps the existing bundle choice. Explicit `--adopt-module security` lets a content-only project choose the bundle. It uses the install plan's checks and prerequisites and keeps edits in the guide. Apply ordinary addition collision safeguards before any adoption write when a differing executable is already present. `--init-lock` keeps recognized legacy selections as migration input.
2. **Stage and apply through the existing upgrade.** Use the same resolved roster for the catalog, preview, discovery inventory and new lock. Render old and new guide text with the security axes of their respective rosters and recorded duties. Keep the existing destinations and bytes of content roots, allowlist, reviewed baselines and sweep, API and website policy, including locally edited copies. Check their path ownership with the ordinary collision preflight. Keep requirements such as `python_package` tied to the corresponding check. Show the pending file count and use the existing refusal for structural additions with `--to`. At apply, recompute and compare the transition against the staged evidence and current lock, profile and old-guide state before any live write. When an old guide needs manual reconciliation, the Maintainer computes a SHA-256 digest of the exact staged guide they reviewed and passes it to `--apply --security-guide-sha256`. Compare it to a safe read of the guide before any live write and install those same bytes. Persist the roster and duties together through the existing lock-last path. Keep old names readable in legacy profiles and reuse the inventory reconciler to remove superseded shipped blocks while preserving local text.
3. **Move the instructions before retiring the old route.** Map the seven old security guides and auxiliary network instructions to their sections in `dev/modules/security.md`. Use the existing staged conflict workflow when an old guide differs from shipped text or its ancestor cannot be proved. Have the Maintainer carry local instructions, including custom independent Security Review triggers, into the staged guide. Keep old guides, commands and governing instructions active until the reconciliation is applied. Keep edited executables and report their replacement calls. Apply refuses unresolved security handoffs even with `--ack-review-only` or `--force`. Before removal or finalization can clear an old security record, check a completed replacement lock and its required files on disk. The check holds even before staging and after a partial apply. Scoped finalization of unrelated paths retains its current contract.
4. **Retire shipped copies.** Add exact source and destination pairs and shipped blob digests to `_RETIRED_INSTALLS` in `install/_scaffold/config.py`. Leave same-destination settings out of retirement. Use the current removal command after applying the new route. An unchanged old copy requires the same shipped-byte and last-commit evidence as other retirements. Keep an edited file available for inspection. Extend the old-path advisory with the replacement entry points. Describe the Maintainer's preview, guide reconciliation, apply and retirement sequence in `install/UPGRADE.md`.

## Scope check

This plan delivers the accepted migration and retirement. The install, command and audit plans supply the replacement files, active doctrine, runtime integrity checks and self-hosted copies. The adopter's active security guide is the doctrine surface here. Upgrade carries the text through its review path and preserves the independent review duty.

For the new refusals, a contributor able to change a project profile, staged selection, reconciled guide or old instruction could switch checks or drop a trigger between review and apply. A contributor able to preplace an executable could make the adoption record describe their code as active apparatus. Premature retirement could also leave a project with missing coverage after an incomplete apply. These are the installer threat model for edited project instructions, data that changed during review and unowned destinations. Bind the transition and guide authorization to the reviewed inputs, and reuse unresolved-conflict, safe read and containment checks. The Maintainer still decides whether the reconciled wording means the same thing. The existing upgrade threat model covers writers stopped during apply.

## Shown working

- Extend `tests/release/test_upgrade_module_additions.py` through `scaffold.py upgrade` to cover content omitted, content alone, verification alone and both network tools. Check preview, installed files and lock after apply, finalize and a second stage. Verification alone still reports `NOT_APPLICABLE` after apply. Both network tools retain their settings and use one installed engine. A move between scientific profiles keeps content and introduces no optional duties. Check explicit bundle adoption from content-only, including an edited guide.
- Use the same test file to follow a local review trigger from the legacy guide into the active guide. Show unreconciled stage, profile disagreement and changes to the old guide, staged selection or authorized reconciled guide all leave the old route and lock in place. Test a differing executable already at a new adoption destination and compare the untouched lock and guide. Record the planted refusal.
- Extend `tests/release/test_upgrade_removes_retired_files.py` for retirement before stage, after an interrupted apply, and after retry completes cutover. Use an unmodified and an edited copy in separate scratch projects. Reuse `tests/release/test_upgrade_lists_old_paths.py` for command references in tracked text. Preserve the existing containment and hostile-project checks and run the graph-selected files in scope.
- Check the archived proposal link, the adopter instructions and public promises with the standing prose and graph checks.

## Review outcomes

1. Taken, security review 1. Work item 2 binds the guide to the Maintainer's apply argument and publishes the checked bytes. Shown working changes only the authorized guide to check refusal.
2. Taken, security review 2. Work item 3 checks the installed replacement lock and files before retiring. Shown working covers pre-stage, partial apply and completed retry.
3. Taken, security review 3. Work item 1 preflights adoption before writes. Shown working covers a differing pre-existing executable and checks the old guide and lock.
4. Taken, code review 1. Apply now checks the staged guide against the rendered source when old guides were unchanged. In a disposable project a changed heading applied before `3e01e19c6`. Afterward it exited 2, left the lock and old guide intact and wrote neither replacement. Restoring the expected guide allowed apply without an extra approval.

## Implementation evidence -- Codex (Implementation) -- 2026-12-14

I exercised `install/scaffold.py upgrade` with Cairn Python 3.13 in disposable projects installed from `v0.11.0`. The omitted, content-only, verifier-only and two-network-tool cases applied and retained their recorded duties through finalization and a second stage. The installed `security.py verify local` in the verifier-only project returned `NOT_APPLICABLE`. An old security executable stayed present before stage and after a simulated interruption, then retired after a successful apply. Explicit adoption refused a differing pre-existing executable and kept a local instruction when adoption succeeded.

I ran `upgrade --apply --security-guide-sha256` with the digest of the reviewed guide after changing the staged guide. It refused, and the previous lock stayed byte-identical. The same authorization applied after I restored the reviewed bytes. Separate probes showed that a changed profile request and current records with missing or unsorted checks refuse. I ran the claim checker and parsed the changed Python files.

## Implementation closeout -- Codex -- 2026-12-14

I ran the upgrade checks in the [approved Mac batch](2026-12-14-security-install-and-upgrade.md#approved-mac-graph-files) with Cairn Python 3.13.13 at `1d4e4fd1a`. The graph passed the module additions, retirement, old-path listing, containment, hostile-input, layout and component files. These checks include the blocked explicit revision, edited guide and interrupted upgrade cases. I did not run the upgrade cases on another host.

The first run exposed an upgrade reporting error and fixtures that still named retired modules. The corrected upgrade reports and preserves an edited allowlist and handles an absent profile. The fixtures still exercise the existing Python settings and adoption refusals. The coordinated coverage check found no missing Promises.

## Plan costs

Project attribution on 2026-12-14 UTC was 80.7% (7,187 of 8,902 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.3-astra | frontier | 3 | 173897.6 | none | unknown | none |
| code-revision | gpt-6.2-sol | high | 57 | 4045445 | none | unknown | none |
| revision | gpt-6.3-astra | frontier | 4 | 248491.2 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 13 | 59297.6 | none | unknown | none |
| implementation | gpt-6.2-sol | high | 88 | 2524511.2 | none | unknown | none |
| plan-revision | gpt-6.2-sol | high | 10 | 181646 | none | unknown | none |
| plan | gpt-6.2-sol | high | 26 | 672037.6 | none | unknown | none |
| security-review | gpt-6.2-sol | high | 17 | 251815.2 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 7 | 31223 | none | unknown | none |

Commits: 15 before the archive commit (changed the plan or name it).

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I found no plan finding. I compared the migration with the accepted proposal and read the retirement classifier, profile renamer and inventory reconciliation routes. I did not run an upgrade or test the proposed refusals; the implementation does not exist yet. The security review is separate.

**Foundations**:

1. **What already exists?** `_classify_retired_records` distinguishes shipped, changed, unprovable and blocked files; `_succeed_profile_modules` rewrites individual module names. I also searched for inventory reconciliation and found `_reconcile_upgrade_inventory`, which handles generated blocks. The plan reuses these routes while adding the multi-guide handoff and the separate record of duties that a single bundle name cannot express.
2. **Is the arc complete?** The plan carries legacy selections and settings into preview, stage, apply, finalization and a later stage. It retains the old route during unresolved handoffs, binds apply to the inputs reviewed, and leaves edited retired files available. The install and command plans must supply the replacement guide and entry points before this cutover can be checked end to end.
3. **Is there a simpler set of changes, including fewer tests?** A direct rename cannot distinguish old opt-outs from an instruction to enable the whole bundle. The proposed reuse of the existing conflict and retirement paths is narrower than a separate migration command. The tests cover distinct choices, stale evidence and retirement cases; I found no safe cut by reading the plan.
