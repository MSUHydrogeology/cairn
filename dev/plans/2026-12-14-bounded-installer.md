# Plan: Use the shared services in the installer

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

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
| _read_regular_bytes | Reuse the shared regular stream. Preserve missing-file, single-link, size-limit and scaffold error behavior. |
| _stage_exclusive | Keep staged-path ownership for the installer’s multi-file updates, reusing the shared exclusive write where the same guarantees hold. |
| _write_by_replacing | Reuse the shared replacement operation with the installer’s target check, file modes and staged identity checks. |
| stage_bytes | Extract the shared exclusive sibling write. Return the created name and identity after flushing. Preserve descriptor-relative writes, optional modes and sync. Clean up only a name still owned by this write. |
| replace_staged | Extract the rename, rechecking the staged identity after the caller’s veto point. On failure preserve the destination and never unlink a replacement. |

## The work

1. Start only after the other plans demonstrate file and process services in the tools. Keep their install inventory in place. Move the engine bootstrap into install/_scaffold/security.py and reuse it from lockfile.py. Read only the trusted download's templates, before any installed service exists. Preserve the single error identity and the engine's one-way imports. Keep the startup read independent, bounded and link refusing. A broken service must fail before writing through an unchecked path.
2. In the shared files package and both installed copies, factor the exclusive write and replacement into common steps. The installer keeps its target checks before staging and replacement, checks the temporary path and masks preserved modes to ordinary read and write bits. Retain the fresh-file creation mode, POSIX descriptor handling and identity check before cleanup. Session retains its own mode policy. Reuse the checked stream for ordinary reads. Keep the installer's distinction between no file, too many bytes and a refused file. No change to which project paths the installer accepts.
3. In install/_scaffold/upgrade.py replace the second hooks-directory subprocess with read_hooks_path. Preserve the no-repository shortcut, relative paths, explicit global or local settings, link refusal, single-link cap and advisory-only outcome. Keep merge-file on the installer's own temporary data and the labels credential client separate.
4. Check the independent mutation and import rules in install/_scaffold/SECURITY_MUTATIONS.md and tests/test_security_leaf.py against the new call paths. Retain all target guards and negative controls. Update the location of moved operations in these records and install/SAFETY.md where necessary. No doctrine surface. Update the lock, shipped copies and changelog. Close the board row only after the five plans finish.

## Scope check

This is the last plan under the accepted proposal. Earlier services remain independently usable. No new target refusal, test cut, default module choice or alternate installer path is intended. The Maintainer approved the number of affected tests needed on 2026-12-14.

## Shown working

Run the affected security leaf, scaffold loader, upgrade containment, layout, upgrade and install graph files on their applicable hosts. Include fresh installation before a tool folder exists and an upgrade from the released single-file Git reader. Exercise the existing bad-input refusals. Use disposable files to check a staged name swapped before replacement, a redirected helper and a hooks path outside the project. Check the retained file and mode after refusal. Compare duplicate operations and independent reads left, check hashes, coverage and prose. A working install cannot depend on a target's Python helpers.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Sol (Internal Plan Reviewer) -- 2026-12-14

1. Preserve the installer's advisory cases. `upgrade.py:1817–1839` distinguishes no usable Git from Git that could not report a hooks folder. `_git_read/reads.py:458–488` returns `None` for both and uses a different neutral directory and extra Windows environment names. Specify which advisory and environment contracts the installer needs. Exercise the upgrade entry point with no usable Git, a failed query, and a working relative hooks folder.

2. Name the bootstrap owner at each boundary. Startup step 2 changes the lockfile's first read, while installer step 1 moves it into the security leaf after service adoption. Require the intermediate bootstrap to work from the downloaded template tree and identify the commit at which lockfile and installer file access switch to the one engine-owned entry point. Verify a fresh install from an exported tree with no installed project tools and an upgrade with separate downloaded and target trees.

I read the relevant paths at `342e76332`. I did not run implementation or host checks.

## Plan review -- Astra (Internal Security Reviewer) -- 2026-12-14

1. **Carry the created file's identity through every staging caller.** At `342e76332`, [upgrade](../../install/_scaffold/upgrade.py#L2940) obtains the identity from the returned name. A substitution before that lookup becomes the accepted file. [Layout migration](../../install/_scaffold/layout_migration.py#L234) reopens the name for mode changes and flush, then renames or unlinks by name. Keep the identity from the exclusive descriptor through both callers. Check ownership before publication and cleanup, preserve the layout state comparison and publish the lock last. Extend the planned substitution probe to the handoff before the caller's first lookup. Check that neither the destination nor the substituted name changes.
2. **Keep permission failures fatal in the installer.** [Session](../tools/_session/contained.py#L235) ignores a failed mode change. [The installer](../../install/_scaffold/security.py#L89) propagates it. Sharing Session's handling could publish a replacement with broader permissions than a private original. Keep installer mode application mandatory where supported. In a disposable POSIX check, fail the descriptor mode change and confirm the old bytes and permissions remain.

**Foundations** The shared staging operation can supply both the identity and caller-specific mode handling. This avoids a second write implementation. I traced the accepted proposal, containment guards, staging callers and mutation inventory. These checks concern ownership of the installer's own writes. They add no project path restriction. I ran no installation, upgrade or permanent test.
