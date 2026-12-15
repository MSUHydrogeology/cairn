# Plan: Share checked file access

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 1e592f2af (Sol, 2026-12-14); plan security 91b2b0f12 (Astra, 2026-12-14); code usual bccf485c9 (Astra, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md), [Development environments](../../rules/development-environment.md)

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

## Implementation closeout -- Codex -- 2026-12-14

One Windows file binding replaced two. Three callers dropped a dependency for file access. Archive and ZIP no longer ask Git to check files, and the graph can stream a program without Session. Commit f7b271f1c recorded the graph contracts. At 00fc06f63 the Mac checks covered a missing ledger, a linked ledger, a ledger disappearing during use, same-byte replacement and a redirected prose source (Cairn Python 3.13.13).

The [startup plan](2026-12-14-bounded-startup.md#shared-verification) records the graph results for all five plans.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 70.1% (1,637 of 2,336 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| verify | gpt-6.3-astra | frontier | 189 | 15518217.2 | 2420.7 s | unknown | 97 |
| fix-graph | gpt-6.3-astra | frontier | 12 | 1241476 | none | unknown | none |
| remove-duplicates | gpt-6.3-astra | frontier | 7 | 615226 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 44 | 3528462.4 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 19 | 889367.6 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).

## Review outcomes

1. Taken. Keep mandatory mode restoration for Archive.
2. Taken. Document both identity policies and keep their separate controls.
3. Taken. Preserve both Windows controls and retarget their Guards.
4. Taken in code review. State how init_table and pytest_settings handle results and refusals in both copies.
