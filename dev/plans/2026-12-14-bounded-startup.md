# Plan: Load shared services from checked sources

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 1e592f2af (Sol, 2026-12-14); plan security 91b2b0f12 (Astra, 2026-12-14)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md)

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

I started the named graph checks on Mac, Linux and Windows at 27a1b31e3. The Mac upgrade checks exposed a sample publisher without the required shared readers. Commit 2a2334aa9 completes the sample and keeps the refusal. I will record the results for each host at closeout.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review outcomes

1. Taken. The work specifies the initial loader and atomic caller switch, commands and installer boundary.
2. Taken. Check both source routes and direct-child compatibility.
3. Taken. The release bootstrap checks the full service set before running it.

## Code review -- Astra -- 2026-12-14

**Foundations**

1. **What already exists?** At `68be536fd`, planned symbols checked: `read_source`, `_source_identity`, `load_source_package`, `load_service`, `load_git_reader`, `bounded_service` and `_release_reader`. Code Map with `--recommend` and a source search show that the additional `captured_services` groups the launcher's inputs and reuses the checked loaders. No new private service entry is needed.
2. **Is the arc complete?** I traced the cut sweep in security_check.py through the committed blob comparison to the captured runner. The checked sources include the reader, process, inspection and files before the reader handles the policy. The direct-child package loader keeps its location check. Captured process refuses absent inspection. Changed fixtures carry the new package, and the sweep test now damages service members too. Graph coverage includes the package loader and release security callers. Host results were pending. I did not run permanent tests.
3. **Is there a simpler set of changes?** Keeping the first read separate avoids relying on the package under inspection. The additional loaders have callable Promises. The changed `load_package` in tool_startup.py still has its contract in the module header. Put its public behavior, including the injected service and source accessors, in its own Promises block. The graph's missing-promise report alone does not distinguish a shared header from a callable contract.
