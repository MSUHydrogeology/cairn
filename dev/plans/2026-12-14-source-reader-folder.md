# Plan: Group the source readers and move the graph scanner to core

**Source proposal**: dev/proposals/archive/2026-12-14-codex-source-reader-folder.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

## Build summary

Group the language readers where both tools can use them and put the test graph’s scanner with its other shared operations.

Proposed paths:
- `dev/tools/_source_analysis/languages/`
- `templates/modules/default-on/_source_analysis/languages/`
- `dev/tools/_test_graph/core/scan.py`
- `templates/modules/default-on/_test_graph/core/scan.py`

## What exists

Architecture and the graph both ask [Session](../tools/_session/shared.py) for source facts. The [checked loader](../tools/tool_startup.py) reads a list from the initializer and executes only the supplied bytes. Its flat names currently double as import names. The graph’s release check makes the same assumption. Teach the loader the mapping once. Normal disk imports would lose the checks on what ran.

The shared scanner reads syntax. All ten graph adapters use a second scanner for cases, marks and hashes. A new language should add its syntax beside the other readers and its test rules beside the adapters. Neither scanner should learn that language’s rules.

**Planned symbols.** Move the twelve reader files and graph scanner intact with their public symbols and existing promises. Keep all direct reader names, including the syntax helper.

| Symbol | Job |
|---|---|
| load_source_package | Extend with one optional child name. Execute only listed, checked bytes, refuse malformed paths and preserve separate namespaces and failure cleanup. |
| _package_files | Extend the existing literal inventory check to validate the one named package before reading its members. |
| member_import, build, run | Reuse the loader’s local functions to bind checked children, resolve sibling and parent imports within the inventory and run each member once. |
| source_package | Reuse Session’s cache. Refuse substituted modules, child bindings or root aliases on reuse. |
| source_syntax | Reuse the single-file load. Read only the installed Python syntax helper. |
| reader_for | Reuse lookup by path, returning the same plugin or none. |
| SourceLayout, code_unit_key, Reader, Cases, case_pattern | Move with the graph scanner. Preserve source groups, code hashes, test discovery, patterns and skips. |
| _classify_retired_records | Reuse the released-file classifier and replacement checks to protect the old scanner until the new one is installed. |

## The work

1. **Loader.** Update tool_startup, Session shared and graph core release with their shipped twins. Only Session’s source load opts into the literal child name `languages`. Accept only direct Python files there and require its initializer. Reject competing module names, traversal, other separators and deeper paths before reading members. Keep exact source and pin sets. Use empty search paths for both packages. Keep the actual origins and identity of every module by relative filename, including both initializers. Session checks registered identities and bindings. Release checks committed paths, bytes and lock records at both checks. Keep other callers flat. Probe the loader in isolation.
2. **Readers.** Move ten languages, Markdown and the Python syntax helper to `dev/tools/_source_analysis/languages/` and `templates/modules/default-on/_source_analysis/languages/`. Add a minimal child initializer. Retain only the initializer, facts, scan and resolver at the root. Update relative imports, the literal inventory and root aliases. Move the graph scanner to `dev/tools/_test_graph/core/scan.py` and `templates/modules/default-on/_test_graph/core/scan.py`. Update the adapters, callers and their twins. Retarget existing native runner, MATLAB, coupling, selection and outline guards and fixtures without changing expectations.
3. **Installer.** Update config and upgrade under `install/_scaffold/`, their existing inventory checks and any required catalog. Preserve one shared installation with either or both tools and none without them. Use the released scanner’s exact tagged evidence. Confirm the replacement is installed with the expected bytes and ownership before removal, including a direct removal request. Keep local edits and report occupied destinations using existing checks. Identify obsolete development members without automatic deletion. No new upgrade refusal class. Exercise both layouts in temporary targets.
4. **Integration.** Update live descriptions and examples, check reference copies and Consumer protection, regenerate affected lock records with the installer and compare twins. Keep the two caches and formats. No doctrine surface changes. The coordinator runs the graph after commits, records evidence, obtains one ordinary code review and closes the board and changelog at archive.

## Scope check

Same as the heavy-tier Decision in `f674d5b44`. No change to commands, test selection, runner policy, release policy or parsing.

## Shown working

- Check ordinary imports, aliases and the syntax worker. Plant a missing or redirected reader, a malformed inventory and a substituted child. Check refusal before use, absence of disk fallback and release recheck. Confirm flat callers still reject child names.
- Compare installed paths and lock rows for the four tool combinations. Probe upgrades from v0.11.0 and the flat development layout with unchanged, edited and occupied paths. Run installer integrity.
- Compare ten reference models’ selections and keys with the saved shared-reader results. Check an Architecture-only caller and outlines. Use the existing graph files for the loader, readers, graph cases, skips, hashes, selection, installer and upgrade as needed within ten files on Mac. No new permanent tests.
- Run graph coverage for the committed range. Check promises and guards, links, claims, snippets, content and neutrality.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex GPT-6 (ordinary Reviewer) -- 2026-12-14

I found no plan-level finding. The accepted proposal calls for the same reader and scanner moves, preserved direct reader access, checked loading and upgrade protection. The plan assigns those changes and checks to the loader, Session, release check and installer. Its comparison of selections and keys addresses the promise that parsing and test selection stay unchanged.

**Coverage:** I read the plan and accepted proposal at `605f417a0`, the loader and Session source, release-check references, installer mappings, and applicable review, testing and protected-surface rules. I repeated the reuse search for the checked loader and retired-file classifier and searched for existing callers and guards; both searches returned known uses. I checked the proposed scope against the accepted proposal. I did not execute the loader, installation, upgrade, reference-model comparison or tests. The nested import behavior, actual upgrade outcomes and preservation of selections remain to be demonstrated during implementation.

## Plan review -- Codex GPT-6 (Security Reviewer) -- 2026-12-14

1. **Check that the installed graph can stop using the old scanner.** Step 3 checks the new scanner's bytes and ownership. A partial upgrade can install those bytes and leave an old adapter that still imports the old scanner. For example, the tagged Python reader imports `scan` from the languages package. The current readiness helper checks both a replacement command and its required inputs. Reuse that approach for the scanner and the shipped importers that must switch to it. In the temporary upgrade target, leave one importer at its released version while the new scanner and its lock row are in place. Run `--remove-retired` directly and check that it keeps the old file and its record. Complete the cutover and check that the same command removes the unchanged old copy. [Python reader](../tools/_test_graph/languages/python/reader.py), [replacement readiness and removal](../../install/_scaffold/upgrade.py).
2. **Scope the new readiness check to the scanner's exact retirement row.** The classifier matches exact source and destination paths, but the existing tool-readiness branch dispatches by filename. The retirement table already has a Meter `scan.py`. Adding `scan.py` to that branch would make the Meter file depend on the graph's cutover. Name the exact graph source and destination pair in Step 3 and check that the Meter row keeps its current classification. [Retirement table](../../install/_scaffold/config.py), [classifier](../../install/_scaffold/upgrade.py).

**Coverage** I read the checked loader, Session cache, release checks, retired-file classifier and direct removal path at `605f417a0`. I checked the scanner blob and Python reader in `v0.11.0` and searched the existing retirement rows and replacement guards. I ran no permanent tests or upgrade. The findings concern conditions the implementation and temporary upgrade probe still need to demonstrate.
