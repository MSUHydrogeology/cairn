# Plan: Share checked file access

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 1e592f2af (Sol, 2026-12-14); plan security 91b2b0f12 (Astra, 2026-12-14)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md), [Development environments](../rules/development-environment.md)

## Build summary

Cairn tools share file checks while each caller decides which paths, links and sizes it accepts.

## What exists

At `8cd4ea4ca`, Code Map and the link checker bind the same Windows file calls twice. A change to rejecting redirected files reaches both. Code Map also compares listed entries with opened handles. NTFS directory sizes can differ between the two. The link checker opens names directly. Session checks ordinary files and replaces bytes through a fresh sibling. The graph imports Session even to hash a program. ZIP verification and Archive get path checks from Git. Keep the stronger directory-handle walk where a caller requires it.

**Planned symbols.** Move the existing Promises with these names. The Git plan owns the complementary checked paths in this package and its FileError.

| Symbol | Job |
|---|---|
| WindowsUnavailable, WindowsLimit | Reuse Code Map exceptions to distinguish unsafe or unsupported access from budget exhaustion. |
| WindowsAPI, WindowsAPI.__init__ | Move the lazy binding for 64-bit Windows file calls. Refuse unsupported layouts. |
| WindowsAPI.open, WindowsAPI.info, WindowsAPI.close | Reuse handle-relative opens, checked disk metadata and handle cleanup. |
| WindowsAPI.admit_root, WindowsAPI.open_child | Reuse local NTFS admission. Check parent, volume and listed identity, type and file size. Close partial handles on failure. |
| WindowsAPI.enumerate, _decode_windows_entries | Move bounded sorted enumeration and its strict directory record decoder together. |
| WindowsAPI.read | Extend with the caller's file limit to count actual bytes, enforce both budgets and refuse changes. |
| linked, is_link, path_has_link | Reuse Session's checks for symlinks, junctions and reparse points. Missing names are unlinked. Fail on uncertain paths. |
| ordinary_path_components, _stat_key | Reuse Session's component and leaf checks below a trusted root and its platform-specific identity comparison. |
| open_directory | Reuse Session's directory walk. Follow only on request. Yield no descriptor on unsupported hosts. |
| open_regular, look | Move Session's checked binary stream and its inner path inspection. Match before opening and on normal exit, retaining optional single-link, follow and directory descriptor rules. |
| read_regular_bytes, RegularFileTooLarge | Reuse Session's read through that stream with size checks before, during and after reading and distinct oversize refusal. |
| write_replacing | Move exclusive sibling creation and rename, preserving mode, sync, directory descriptor and pre-replacement veto with cleanup. |
| _file_errors | New Session adapter to turn file refusals into LifecycleError and retain safe display without importing Session from files. |
| file_service | New cached graph accessor in core/paths.py. Load files directly through the graph's existing startup API. |

## The work

1. Use the startup plan's checked service loader. In `dev/tools/architecture.py` and `dev/tools/prose.py` read components through startup's read_source and pass files to the selected components. Move file operations from `_architecture/code_map/filesystem.py` to windows.py. Leave the worker job locally until the process migration. Delete the duplicate Windows binding including unused job declarations from `_prose/links.py`. Preserve its ValueError refusals, strict text decoding and bound POSIX directory walk.
2. Move the ordinary operations from `_session/contained.py` into the files package entry. Keep Session's public names, exception contract, display encoding, write containment and skill fan-out policy. Avoid loading files during startup's own verification. Use the service for Code Map facts and analysis, Consumer evidence and prose replacement. Keep Session for language readers and project policy.
3. Route graph core and language file users through file_service, including config, status, environment, trees, release, store, initialization, run, Python readers and launch. Keep isolated plugin source authority. In core/process.py stream the executable without a new cap. Keep graph lock ownership and append rules. In `_intent/identity.py` and record_io.py reuse checked consent and strict ledger opening. Keep missing consent disabled, strict malformed-record refusal and best-effort parsing. Meter config, stages, ledger and intent hooks inherit Session's moved operations. Keep live log growth, resume offsets, owner checks and accounting in Meter scan and linereader. Remote's standalone launcher deletes quarantined Windows files by handle outside the tools tree. Its deletion rights and identity checks stay local.
4. Use files.checked_bytes and files.lstat_chain in `dev/tools/archive.py` and the archive read of `dev/release/build_release_zip.py`. Preserve refusal translation, size limits and Git operations. Reuse write_replacing for Archive's repoint writes. Call ntpath.isreserved directly in the release builder. Use read_source in `_security/verify/__init__.py` for runner bytes before digest checks. Keep the sweep's private recording and permission checks. The Git plan migrates its embedded file calls.
5. Update shipped twins under `templates/skills/_lib/`, `templates/modules/team-gated/` and `templates/modules/default-on/` with each move. Coordinate lock hashes, inventory, Consumer protection, reference models and installed fixtures with startup. Document ownership in `docs/tool-usage.md`. No doctrine surface.

For Archive require mode restoration, including special POSIX bits, and report a failure before publication. Exercise the archive command on a referring file with a nondefault mode. Keep Session’s ordinary stream comparison separate from the executable comparison in checked.py. Exercise ordinary files alongside the Windows executable control. Preserve the portable malformed-directory decoder check and native held-parent, junction and identity checks with their original hosts. Leave the link checker’s own refusal and cap controls in place.

## Scope check

Preserved for files. Startup, process, Git and the final installer migration have separate plans. Preserve shipped Python 3.12 support.

## Shown working

Retarget narrow Guards in `tests/security/test_code_map.py`, `tests/security/test_prose_tools.py` and `tests/test_session_contained.py`. Check the decoder and held reparse parent cases against existing guards with Security Review. Keep distinct negative controls and native coverage. Exercise installed file access with a deliberately failing process package. Verify both Windows callers, graph streaming, intent, Meter, Archive and Verify refusals. Exercise ZIP build and publication verification through `tests/release/test_check_release_publication.py` on release Python 3.13.

Record duplicates removed and dependencies dropped. Check twin identity, lock hashes, claims, links, snippets and neutrality. Run graph coverage on committed changes and coordinate selected Mac, Linux and Windows files, fresh install, upgrade and isolated workers with the other plans.

On Mac with Cairn Python 3.13.13 I checked the size boundary, link refusal and restoration of mode 01640. A forced permission error kept the old bytes and left no temporary sibling. Graph hashing streamed a 2,100,000-byte file. One Windows implementation now serves two callers. ZIP, Archive and the graph no longer need unrelated packages for these reads. Both directory controls remain because they check different promises.

I started the named graph checks on Mac, Linux and Windows at 27a1b31e3. The Mac upgrade checks exposed a sample publisher without the required shared readers. Commit 2a2334aa9 completes the sample and keeps the refusal. I will record the results for each host at closeout.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review outcomes

1. Taken. Keep mandatory mode restoration for Archive.
2. Taken. Document both identity policies and keep their separate controls.
3. Taken. Preserve both Windows controls and retarget their Guards.

## Code review -- Astra -- 2026-12-14

**Foundations**

1. **What already exists?** At `68be536fd`, planned symbols checked: `WindowsAPI`, `open_directory`, `open_regular`, `read_regular_bytes`, `write_replacing`, `_file_errors` and `file_service`. Code Map with `--recommend` and searches for file identity and streaming showed different requirements in Meter, the executable checker and ordinary reads. The additional staged-file checks serve the installer too.
2. **Is the arc complete?** I traced the graph's streaming digest, Session exception translation, the link checker and Archive's required mode restoration. The changed report test now checks written bytes. The Windows decoder and held-parent cases still exercise different refusals. The graph report lists the affected callers. I did not run permanent tests or verify native Windows handle behavior. The shared file entries have callable Promises. The changed `init_table` in graph core/initialize.py and `pytest_settings` in languages/python/marks.py still lack them. Add the result and refusal each caller relies on.
3. **Is there a simpler set of changes?** Keep the two identity comparisons. Applying the executable mode exception to ordinary files would weaken the latter check. The graph and plugin each need a file accessor because the isolated plugin receives its own tool directory. I found no new private call between those services.
