# Plan: Load shared services from checked sources

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 1e592f2af (Sol, 2026-12-14); plan security 91b2b0f12 (Astra, 2026-12-14); code usual bccf485c9 (Astra, 2026-12-14)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Conventions](../../rules/conventions.md)

## Build summary

Let each tool start just the services it needs from one checked copy of each source.

## What exists

At 8cd4ea4ca the caller checks bytes before tool_startup.load_source_package executes every declared member. That loader already validates names, hashes and relative imports. Its disk loader load_package accepts only direct children. Keep both contracts. Session and the installer each use a separate reader to get the startup helper. Security commands have fixed file lists and audit or release checks some lists against trusted hashes. A new dependency absent from that list must never be filled from disk.

**Planned symbols.**

| Symbol | Job |
|---|---|
| read_source | New startup form of Session's bounded read. Return up to the limit in bytes for an unchanged regular file below the supplied root. Raise OSError for a link, oversize, escape or replacement. |
| _source_identity | New. Check directory and file identities without following redirects, including Windows reparse points. |
| load_source_package | Extend with attrs. Pass service objects to the root before its initializer runs. Preserve complete membership, source and pin checks. |
| load_service | New. Load files, inspection or process from the known tool folder or supplied checked bytes. Refuse missing, extra or redirected sources and mismatched pins. Pass inspection to process. |
| load_git_reader | New. Bind files and process to the checked Git package. Preserve its startup bytes for child workers. Never read a missing embedded dependency from disk. |
| bounded_service | New Session accessor. Reuse a service within one Session installation and report a load failure as LifecycleError. |
| _load_services | New security core adapter. Build the required services only from the command's captured sources. |
| _release_reader | New release adapter. Use the checked service only after the independent candidate check during a cut. |

## The work

1. In dev/tools/tool_startup.py check component identity before and after reading a bounded regular file. Use nonblocking, no-follow opens where available, compare the handle with the named file everywhere and reject junctions. A trusted root bounds ancestor checks. Limit nested loading to fixed service names. Keep arbitrary nested paths out of load_package. Use separate file lists and existing supplied-byte loaders. Inject the accessor on Session packages. Confirm service isolation using disposable source trees.
2. Change dev/tools/_session/shared.py to use startup for the source readers and Git. Keep only a small independent first read for the startup helper, including the Windows identity check. Change the matching first read in install/_scaffold/lockfile.py and route later package reads through startup. This is the required bootstrap exception to installer-last. The installer plan owns adoption for normal file and hook operations. The Git plan owns the embedded Windows worker.
3. With each service delivery, register the common files in install/_scaffold/config.py and layout_catalog.py, update the shipped twins and lock hashes, the Consumer's protected paths, reference-model/reference_cli.py and explicit copy fixtures including tests/measurements.py. Keep the graph's own execution and selection policy unchanged. No installed file may depend on an absent optional module. Keep today's Git path through the startup-only commit. Switch to service injection when the matching checked sources land.
4. In dev/tools/security.py and its core, capture each command's complete source set, including the services it uses, before running it. Preserve locked audit checks, verified release sources and the network commands' independence. Replace the old shared wait file when both callers migrate. In dev/release/security_check.py retain the independent check of candidate bytes. Supply its pinned sources to the embedded reader. Outside that reader use the launcher's Git service for observations, retaining exact argument forms, byte streams, time limits, exit codes and existing refusals. Keep worktree and index writes and the sterile clone operation separate. The process plan owns Bandit.
5. Update the affected tool description and changelog. Record which independent first reads remain and why. Keep shipped and local copies identical. No doctrine surface changes.

Land the loader and Session startup support first. Exercise session-start and a direct-child load. Load a disposable files package with no process package and a captured one with broken disk sources. Refuse an incomplete mapping even with good disk sources. Land the shared implementations, all dependent callers, fixtures, registry, installed copies and hashes atomically. Check prose links, architecture map, graph status and security commands there. Then migrate the installer and check its manifest.

For the cut, the launcher and candidate occupy the same checkout. Use the independent Git bootstrap only to establish the expected commit and capture and compare the complete executable set. Pass that checked Git reader to subsequent queries. Never load a candidate service to check itself. Plant a marker in a changed service initializer in a disposable clone and require refusal before the marker runs.

## Scope check

One of five plans under the same acceptance. Files, process and Git own their individual migrations. The installer follows those three. Combine interdependent switches in one commit to keep each checkout usable. No scope reduction. The Maintainer authorized the number of affected files needed on 2026-12-14.

## Shown working

Use the existing package loader, content scan, Git reader, release security, install, upgrade and reference scripts graph files. Select the affected files after committing, group related runs across plans and run through the graph on Mac, Linux and Windows. Show a standalone file package works without process. Plant a changed embedded member and a redirected source and require refusal before execution. Check the lock, twins, handoff coverage and prose gates. No permanent test cuts here.

I checked disk and captured loads with Cairn Python 3.13.13 on Mac. A missing or changed supplied member failed despite a good disk copy. A file service worked without the process package. Session startup and the installer read the checked Git reader. Each launcher retains its first read of tool_startup.py. Audit must also read its own lock and launcher before trusting that helper. Release checks the candidate independently before binding its reader.

## Implementation closeout -- Codex -- 2026-12-14

Session and the installer now use one checked reader after loading tool_startup.py (06fea5a74). The isolated Git worker receives captured sources. The installer and the isolated worker can load the file service without an installed Session. Commit beaa7c5a9 switched the callers and checked the shipped copies together. Commit f7b271f1c documented the direct-child loader and verified 239 files against the lock. The release check in tests/release/test_security_check.py plants an execution marker in a changed service and requires refusal with the marker absent.

## Shared verification

These results cover all five service plans. The first Mac upgrade run exposed an incomplete sample publisher. Commit 2a2334aa9 supplied the missing readers. The Windows run at 2b3f527bb reached fixture deadlines before the intended checks. Commit eb3dcea9b required the hang marker and adjusted the tests without changing deployed deadlines.

The Mac graph ran 65 files and reused 43 green files (Python 3.13.13, 2,135 passed, 9 skipped, 12 warnings). At 00fc06f63 the Linux graph ran 16 files and reused 59 green files (Python 3.13.13, 723 passed, 5 skipped). The interrupted Windows run saved only four green files. For the final check I used all 92 paths from `test_graph.py select 1a296ac9a 953b9faec`. On Mac and Linux the graph ran five files per host with Cairn Python 3.13.13. Each host reported 477 passes and one skip. On Windows the graph ran 15 files with Cairn Python 3.13.17 and reported 714 passes and 11 skips. All 15 files went green. The host roster excluded 20 paths and the runner retained three standing file skips. The selector chose no release-only files.

The comparison reported no missing Promises. I checked the two possible moves of `capture_windows_git` in the local and shipped readers. Its Promise moved intact to `worker.py`. The 50 newly unguarded entries are advisory. I verified all 14 startup, Git reader and shared service files against their shipped copies and lock hashes with Cairn Python 3.13.13 on Mac.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on the 2 UTC days with work in this table was 78.2% (11,127 of 14,224 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 3 | 167057.6 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 18 | 1076223.2 | none | unknown | none |
| verify | gpt-6.3-astra | frontier | 34 | 2514733.6 | none | unknown | none |
| verify | gpt-6.2-sol | high | 40 | 803767.6 | none | unknown | none |
| revising-code | gpt-6.3-astra | frontier | 9 | 1065908.4 | none | unknown | none |
| integration | gpt-6.3-astra | frontier | 87 | 8443984.8 | 585 s | unknown | 31 |
| coverage | gpt-6.3-astra | frontier | 17 | 834791.2 | none | unknown | none |
| startup | gpt-6.3-astra | frontier | 16 | 1405570.4 | none | unknown | none |
| revise-plan | gpt-6.3-astra | frontier | 3 | 248394 | none | unknown | none |
| integration-inventory | gpt-6.3-astra | frontier | 26 | 2098646 | none | unknown | none |
| plan-security | gpt-6.3-astra | frontier | 9 | 525484.4 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 3 | 48807.8 | none | unknown | none |
| planning | gpt-6.3-astra | frontier | 27 | 1642695.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-claude-low-level-modules.md&#58; proposal | claude-opus-5-5 | high | 24 | 2153225.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-claude-low-level-modules.md&#58; proposal-review | claude-opus-5-5 | high | 16 | 1039059.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-claude-low-level-modules.md&#58; proposal review | claude-opus-5-5 | high | 22 | 930109.4 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).

## Review outcomes

1. Taken. The work specifies the initial loader and atomic caller switch, commands and installer boundary.
2. Taken. Check both source routes and direct-child compatibility.
3. Taken. The release bootstrap checks the full service set before running it.
4. Taken in code review. Give load_package its own Promises for direct children, injected accessors and failed loads.
