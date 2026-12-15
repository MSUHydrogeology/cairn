# Plan: Use the shared services in the installer

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 1e592f2af (Sol, 2026-12-14); plan security 91b2b0f12 (Astra, 2026-12-14); code usual bccf485c9 (Astra, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md)

## Build summary

Use the shipped file service before an adopter has installed any tools and ask the Git reader where to look for hooks.

## What exists

The launcher checks the scaffold engine's location. Its security leaf imports only the standard library. The lockfile module already locates the shipped kernel relative to the engine, independent of the adopter. Its startup read belongs to the startup plan. Security cannot import lockfile, which already depends on security.

The installer reads a missing file as absent. A directory, redirect, object substitution or excess bytes are errors. It sometimes needs a single link. Session's open_regular gives the same descriptor and name comparison and can check only the final component relative to a caller-approved parent. The installer also stages multiple files before a coordinated replacement. That workflow needs the staged path, which write_replacing does not return.

**Planned symbols.**

| Symbol | Job |
|---|---|
| startup_kernel | Move the independent startup check from the lockfile into the standard-library security leaf. Return the source kernel path, verified helper bytes and loader namespace for this installation. Refuse redirected or invalid sources. |
| _files | New cached accessor. Load the file service through that startup namespace without loading the Git reader or any target code. |
| read_regular_bytes | Reuse the shared regular stream. Preserve missing-file, single-link, size-limit and scaffold error behavior. |
| stage_exclusive | Keep staged-path ownership for the installer’s multi-file updates, reusing the shared exclusive write where the same guarantees hold. |
| write_by_replacing | Reuse the shared replacement operation with the installer’s target check, file modes and staged identity checks. |
| stage_bytes | Extract the shared exclusive sibling write. Return the created name and identity after flushing. Preserve descriptor-relative writes, optional modes and sync. Clean up only a name still owned by this write. |
| replace_staged | Extract the rename, rechecking the staged identity after the caller’s veto point. On failure preserve the destination and never unlink a replacement. |

## The work

1. Start only after the other plans demonstrate file and process services in the tools. Keep their install inventory in place. Move the engine bootstrap into install/_scaffold/security.py and reuse it from lockfile.py. Read only the trusted download's templates, before any installed service exists. Preserve the single error identity and the engine's one-way imports. Keep the startup read independent, bounded and link refusing. A broken service must fail before writing through an unchecked path.
2. In the shared files package and both installed copies, factor the exclusive write and replacement into common steps. The installer keeps its target checks before staging and replacement, checks the temporary path and masks preserved modes to ordinary read and write bits. Retain the fresh-file creation mode, POSIX descriptor handling and identity check before cleanup. Session retains its own mode policy. Reuse the checked stream for ordinary reads. Keep the installer's distinction between no file, too many bytes and a refused file. No change to which project paths the installer accepts.
3. In install/_scaffold/upgrade.py replace the second hooks-directory subprocess with read_hooks_path. Preserve the no-repository shortcut, relative paths, explicit global or local settings, link refusal, single-link cap and advisory-only outcome. Keep merge-file on the installer's own temporary data and the labels credential client separate.
4. Check the independent mutation and import rules in install/_scaffold/SECURITY_MUTATIONS.md and tests/test_security_leaf.py against the new call paths. Retain all target guards and negative controls. Update the location of moved operations in these records and install/SAFETY.md where necessary. No doctrine surface. Update the lock, shipped copies and changelog. Close the board row only after the five plans finish.

Before this plan the lockfile owns the download's independent first read. Exercise it from templates before moving that read to the security leaf in the same commit as both installer callers. Keep the no-usable-Git advisory distinct from lookup failure. Use the selected host Git with read_hooks_path, retain the installer’s HOME and XDG_CONFIG_HOME policy and check a relative answer against the target.

Carry the exclusive descriptor’s identity to upgrade.py and layout_migration.py without trusting a later lookup. Require the same identity when changing mode, flushing, publishing or cleaning a staged name. Keep the layout state comparison and publish the lock last. Make permission application mandatory where supported. Substitute the staged name immediately after creation and confirm both destination and replacement survive. Fail descriptor chmod on POSIX and check the original mode and contents.

## Scope check

This is the last plan under the accepted proposal. Earlier services remain independently usable. No new target refusal, test cut, default module choice or alternate installer path is intended. The Maintainer approved the number of affected tests needed on 2026-12-14.

## Shown working

Run the affected security leaf, scaffold loader, upgrade containment, layout, upgrade and install graph files on their applicable hosts. Include fresh installation before a tool folder exists and an upgrade from the released single-file Git reader. Exercise the existing bad-input refusals. Use disposable files to check a staged name swapped before replacement, a redirected helper and a hooks path outside the project. Check the retained file and mode after refusal. Compare duplicate operations and independent reads left, check hashes, coverage and prose. A working install cannot depend on a target's Python helpers.

On Mac with Cairn Python 3.13.13 I verified a fresh installation and a tagged v0.11.0 upgrade through plan, stage and apply at 3cb6c9274. All 13 new Git reader and service files matched their shipped bytes and hashes. Integrity matched 250 adopter records, excluding eight living files. The old reader awaits explicit retirement. The old-path advisory could not read slot markers in content_scan.py. Hook paths, redirected startup, staged-name substitution and failed permission changes passed disposable checks. The two staging callers share a writer and the second hooks lookup is gone.

## Implementation closeout -- Codex -- 2026-12-14

The installer reads tool_startup.py independently from its own templates before it can use the shared services. Both staging callers now keep the original descriptor identity. Commit f7b271f1c checked replacement and lock publication and ecdbbf420 documented the four callers. Commit 36caba833 restored three current inventory digests and checked all 50 digests against the current table and eight local tags on Mac with Cairn Python 3.13.13.

The [earlier upgrade sweep](../../release/evidence/v0.11.1-sweeps-2026-12-13.md#not-changed) traced the old-path warning to quoted slot markers in the retired scanner. Removing the unchanged old Git reader remains an explicit adopter choice through `--remove-retired`.

The [startup plan](2026-12-14-bounded-startup.md#shared-verification) records the graph results for all five plans.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 70.1% (1,637 of 2,336 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| verification | gpt-6.3-astra | frontier | 34 | 2945158.8 | 91.8 s | unknown | 5 |
| windows-verification | gpt-6.3-astra | frontier | 9 | 784433.2 | none | unknown | none |
| windows-timeout | gpt-6.3-astra | frontier | 40 | 3804687.6 | none | unknown | none |
| inventory | gpt-6.3-astra | frontier | 5 | 328146 | none | unknown | none |
| public-contracts | gpt-6.3-astra | frontier | 26 | 1929728.8 | 1645 s | unknown | none |
| revise | gpt-6.3-astra | frontier | 14 | 886994.8 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 24 | 1410028 | none | unknown | none |
| fixture | gpt-6.3-astra | frontier | 14 | 807962.8 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 24 | 1520102.8 | none | unknown | none |
| plan-security | gpt-6.3-astra | frontier | 6 | 259852 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 2 | 19991 | none | unknown | none |
| planning | gpt-6.3-astra | frontier | 9 | 597189.2 | none | unknown | none |

Commits: 14 before the archive commit (changed the plan or name it).

## Review outcomes

1. Taken. Keep the hooks advice and environment distinctions.
2. Taken. Identify the independent reader at each landing.
3. Taken. Carry identity through both staging callers and test substitution.
4. Taken. Preserve installer permission failures and check the old file.
5. Taken in code review. Make stage_exclusive and read_regular_bytes public, declare the identity and mode contract, and update callers, guards and mutation inventory together.
