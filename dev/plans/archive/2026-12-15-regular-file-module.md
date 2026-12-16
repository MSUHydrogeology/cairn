# Plan: Give ordinary file operations their own module

**Source proposal**: dev/proposals/archive/2026-12-15-codex-regular-file-module.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual ee939f5b8 (Codex, 2026-12-15); plan security 67efc3c9e (Codex, 2026-12-15); code usual 5ed98c181 (Codex, 2026-12-15)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Development environments](../../rules/development-environment.md)

## Build summary

Move ordinary file operations into `regular.py` while keeping the same public names and file checks for every caller.

## What exists

At `2852df7f7`, [the initializer](../../tools/_bounded/files/__init__.py) declares the package and implements the ordinary checks. The [startup loader](../../tools/tool_startup.py) reads the literal member list before running any member. It loads relative imports from the supplied bytes. The installer uses the downloaded package before the project has tools. Security commands and the release sweep supply their own fixed sets of sources. The [Git worker](../../tools/_git_read/worker.py) and both generated sweep programs already carry every captured member and its digest.

**Planned symbols.** Reuse every definition below unchanged from the initializer, including each entire `Promises:` block. The jobs summarize those promises. Keeping these together preserves the shared identity and link checks. No new helper or public operation.

| Symbol | Job |
|---|---|
| _OPEN_NO_LINK | Keep the available no-follow and binary flags. |
| linked | Identify symlinks and Windows reparse points. |
| is_link | Check the path itself. Return false for missing paths and raise FileError on other failures. |
| path_has_link | Check components for links, keeping parent steps. Refuse a missing root prefix or an unverifiable path. A false result alone does not prove containment. |
| write_replacing | Replace through an exclusive sibling without writing through links. Keep mode unless given, honor required mode, optional sync and directory handles. Clean up and leave the original on veto. |
| StagedFileChanged | Report loss of the exclusive sibling before publication. |
| _check_staged | Check the sibling against the original open file's identity and type. |
| discard_staged | Remove a temporary name only while it names the original file. |
| stage_bytes | Write, set mode and optionally sync through one handle. Return the sibling and original identity. Honor directory handles and refuse substitution or failure to restore required mode. |
| replace_staged | Recheck identity after caller checks, then rename. Leave cleanup to the owner on refusal. |
| RegularFileTooLarge | Distinguish a file over the caller's limit from other read errors. |
| ordinary_path_components | Check components and leaf type below the root. Preserve missing, wrong-kind, link and escape errors and the explicit missing and follow options. |
| regular_file_key | Compare device, inode, type, size, modification time and, outside Windows, change time. Refuse missing identity. |
| DIR_FD_WALK | Keep the platform capability check for walking by directory handle. |
| open_directory | Yield a checked folder handle or None where unavailable. Follow only on request. Refuse escapes, wrong types and changes. |
| open_regular | Yield a matching binary file. Recheck handle, path, folders and any required link count on normal exit. Preserve missing-file, link, type and identity refusals. |
| open_regular.look | Inspect the path or the name relative to the open folder before and after reading. |
| read_regular_bytes | Return only unchanged bytes. Enforce limits before, during and after the read. Preserve invalid-limit, oversize, missing, link, special-file and identity errors. |

## The work

Add `dev/tools/_bounded/files/regular.py` and `templates/skills/_lib/_bounded/files/regular.py` together with the following changes so every committed package is loadable.

1. Move the definitions and their imports in both copies. Keep the license notices. Import `FileError` and `is_reparse` from `.checked` in the new module. Keep the package promise, the literal `PACKAGE_FILES` tuple with the initializer first and the new member appended, and explicit public imports from all three siblings in each initializer. Preserve the measured-size-plus-one read and the second size check on growth.
2. Add the verbatim skills mapping in `install/_scaffold/config.py` and a matching row with identical old and new paths in `install/_scaffold/layout_catalog.py`. This creates no historical move. Add the member to `_FILES` in `dev/tools/_security/core/__init__.py` and `templates/modules/team-gated/_security/core/__init__.py`, and to `_SERVICE_PATHS` in `dev/release/security_check.py`. Refresh the file and security package initializer records and add the member in `dev/.cairn/cairn-lock.yml`. Preserve adopter ancestry on upgrade. For Cairn itself, regenerate the upstream lock as in Step 2 of the release process.
3. Move the symbol guards to their corresponding definitions in `tests/security/test_code_map.py`, `tests/security/test_prose_tools.py`, `tests/test_archive.py`, `tests/test_intents.py`, `tests/test_security_leaf.py` and `tests/test_session_contained.py`. Update both shared reader locations in Code Map. Preserve the adapter locations, negative controls and host markers. Keep the selector unchanged.

## Scope check

Preserved. No doctrine surface. No caller, loader protocol, permission, dependency, upgrade policy or worker protocol changes.

## Shown working

- Compare the moved definitions and promise text against `2852df7f7`. Compare the three pairs of shipped and local files byte for byte. Check the manifest and lock. Load the service and confirm its public names, signatures and exception identities within each load.
- In disposable projects, install fresh and upgrade a clean installation from `2852df7f7` through stage and apply. Run `install/verify_integrity.py` and exercise an installed read and replacement in both. In a separate baseline install, put unrelated bytes at the new destination. Stage and attempt apply. Require refusal for that collision and compare the member, initializer and lock with their original bytes or absence. No partial activation is safe.
- Exercise content, audit and sweep loads in `tests/test_security_stack.py`, the isolated Git worker in `tests/security/test_git_read.py` and the sweep workers in `tests/release/test_portable_security_sweeps.py`. Check the complete capture works with disk sources unavailable and a member missing along with its digest fails despite a good disk copy. In `tests/release/test_security_check.py` retain the initializer case and include the new member in the same altered-source loop. Require refusal before the planted marker executes and success after restoration.
- Use the test graph for the affected files on applicable hosts. Check coverage against the committed change, resolve missing promises and record the planted case, commands, interpreters, results and any gaps. Run the standing prose gates.

## Implementation evidence

At `9f2202c6f`, I compared the moved definitions against `2852df7f7` byte for byte. Mac Cairn Python 3.13.13 confirmed the 14 public functions and classes kept their Promises, identities within each load, and function signatures. All three shipped pairs matched. The upstream lock rebuild refreshed two living records and dropped the old initializer base. It warned about the absent vendor wrapper. `install/verify_integrity.py --target .` matched all 240 records in scope.

In a disposable Python probe I passed the real service payload to the isolated Git worker with `python -I -B -c` and its bootstrap. A complete capture worked from an empty folder. Removing regular.py and its digest produced worker-source-mismatch even from a folder containing the good source. A changed member with its old digest failed before execution. Content and sweep loaded. Audit reached its preflight and refused the unset python_package token in Cairn's own profile. I counted no audit pass.

The installation agent ran `install/scaffold.py` with the solo-greenfield profile and `upgrade --stage` and `--apply` in disposable projects on Mac with the same interpreter. Both baseline installs verified 229 files. Fresh installation and upgrade each verified 230 files and passed an installed read, replace, and reread. With an occupied destination, stage reported the collision and apply exited 1. The planted file, both initializers, and lock remained byte-identical after each step. These projects had no Git history. The cut trials cover committed projects.

`test_graph.py coverage 4e6538ce6 9f2202c6f` completed with exit 1. It named 11 uncovered definitions in the local copy, no missing Promises, and no incomplete comparison. The six test files moved 22 symbol guards with their definitions, mostly on the shipped copy. The guard set and selector rules stayed the same.

The Maintainer approved “Approve 16 on Mac and 15 each on Linux and Windows”. I used `test_graph.py select 4e6538ce6 9f2202c6f` and each host's status and preview. The only difference was the Mac reference scripts check. The cut runs stale release-only checks.

## Implementation closeout -- Codex -- 2026-12-15

I checked the three saved graph run logs for `9f2202c6f`. All selected files passed. Mac and Linux used Cairn Python 3.13.13. Mac passed 16 files (470 cases passed, five skipped) and Linux passed 15 (450 passed, five skipped). Windows used Cairn Python 3.13.17 and passed 15 files (434 passed, 21 skipped). The code review found no required changes. I left release checks at their existing cut step.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-16 UTC was 63.9% (1,459 of 2,282 recorded replies assigned to a plan or proposal). Meter collection incomplete (source_too_large). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Complete approved three-host graph refresh | gpt-6.3-astra | frontier | 23 | 1602561.2 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 61 | 3929222.8 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 36 | 2370694.4 | 412.8 s | unknown | 16 |
| install-probes | gpt-6.3-astra | frontier | 20 | 621782 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 9 | 390402.8 | none | unknown | none |
| implementing | gpt-6.3-astra | frontier | 11 | 600831.6 | none | unknown | none |
| revising-plan | gpt-6.3-astra | frontier | 3 | 185220.8 | none | unknown | none |
| plan-security-review | gpt-6.3-astra | frontier | 14 | 781597.6 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 53 | 2933297.2 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 11 | 553408.8 | none | unknown | none |
| draft | gpt-6.3-astra | frontier | 7 | 540818.4 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).

## Plan review -- Codex -- 2026-12-15

I found no gap between the accepted proposal and the plan at `27e52b4e7`. I checked the source lists, callers, and test guards and tried the move in memory.

**Foundations**

1. **What already exists?** I matched the planned symbols to the initializer. Searching for `read_regular_bytes` and `stage_bytes` showed why the shared implementation belongs together. Session and the installer adapt errors for their callers. Both use the same file service.
2. **Is the arc complete?** I traced `checked.py` through the install mapping, layout catalog, security core, and release sweep. The plan covers those lists. The Git worker sends each captured source in `service_payload`, which both sweep programs use. I found the initializer guards in the six named test files and both reader locations in Code Map.
3. **Is there a simpler set of changes, including fewer tests?** Extending the existing altered-source loop keeps the initializer check and uses the same execution marker for the new member. The disposable upgrade check separately shows whether a collision could leave a new initializer beside an unrelated file.

I used Python 3.13 on macOS to split the committed initializer in memory and pass the bytes to `tool_startup.load_service` with no package on disk at the supplied location. The moved functions kept their signatures. I replaced and read a temporary file, caught an oversized read through the package's `RegularFileTooLarge`, and confirmed that the package and module shared `FileError`. Removing `regular.py` made the loader reject the source set. I did not run permanent tests, installed upgrades, or worker processes. Those checks still need the implemented change.

## Review outcomes

1. Taken. The path_has_link row now states the root prefix check and the limit of a negative link result.
2. Taken. The isolated worker probe removes both the member and its digest. The existing digest mismatch check remains.

## Code review -- Codex -- 2026-12-15

I found no change to the promised file operations in `9f2202c6f`. The graph runs were still in progress at review.

**Foundations**

1. **What already exists?** I compared both copies with `2852df7f7`. From the open flags onward the moved code matches byte for byte. Searches for `read_regular_bytes` and `replace_staged` led to the existing Session and installer adapters. I found no outside caller of the private helpers.
2. **Is the arc complete?** I verified the three shipped pairs against the lock and traced the new member through the install mapping, layout catalog, security command lists, and release sweep. Both sweep workers use the Git worker's capture and loader. The public definitions retain their Promises and function signatures.
3. **Is there a simpler set of changes, including fewer tests?** I found no check to remove. The six guard edits follow the moved definitions. Only the two shared reader locations change in Code Map. The release loop also tests the new member. No refusal or host condition weakened.

planned symbols checked: `_OPEN_NO_LINK`, `linked`, `is_link`, `path_has_link`, `write_replacing`, `StagedFileChanged`, `_check_staged`, `discard_staged`, `stage_bytes`, `replace_staged`, `RegularFileTooLarge`, `ordinary_path_components`, `regular_file_key`, `DIR_FD_WALK`, `open_directory`, `open_regular`, `open_regular.look`, and `read_regular_bytes`. I found no unplanned definition.

On Mac Python 3.13 I loaded committed bytes with `tool_startup.load_service` in an empty folder. I checked that every global reference resolved, caught an oversized read through the package exception, and vetoed replacement. The original bytes remained and the temporary file disappeared. I read the coverage summary at `4e75dc575` and Mac graph passes for Code Map, prose tools, archive, and Python compatibility. I ran no permanent tests and did not verify final host results or repeat the upgrade trials.
