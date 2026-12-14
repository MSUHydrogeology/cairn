# Plan: Group the source readers and move the graph scanner to core

**Source proposal**: dev/proposals/archive/2026-12-14-codex-source-reader-folder.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan security 396204583 (Codex GPT-6, 2026-12-14)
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

I ran `architecture.py map --planned` against the source at `f674d5b44`. The leads included the existing syntax worker and reader lookup. Keep those entry points. The shared scanner reads syntax. All ten graph adapters use a second scanner for cases, marks and hashes. A new language should add its syntax beside the other readers and its test rules beside the adapters. Neither scanner should learn that language’s rules.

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
3. **Installer.** Update config and upgrade under `install/_scaffold/`, their existing inventory checks and any required catalog. Preserve one shared installation with either or both tools and none without them. Use the released scanner’s exact tagged evidence. Apply the readiness check only to the exact “modules/default-on/_test_graph/languages/scan.py” and “dev/tools/_test_graph/languages/scan.py” pair. Require the installed core scanner and every shipped importer to have current bytes and matching ownership before removal. Reuse the existing pending state on a partial upgrade. Leave Meter’s retirement unchanged. Keep local edits and report occupied destinations using existing checks. Identify obsolete development members without automatic deletion. No new upgrade refusal class. Exercise both layouts in temporary targets.
4. **Integration.** Update live descriptions and examples, check reference copies and Consumer protection, regenerate affected lock records with the installer and compare twins. Keep the two caches and formats. No doctrine surface changes. The coordinator runs the graph after commits, records evidence, obtains one ordinary code review and closes the board and changelog at archive.

## Scope check

Same as the heavy-tier Decision in `f674d5b44`. No change to commands, test selection, runner policy, release policy or parsing.

## Shown working

- Check ordinary imports, aliases and the syntax worker. Plant a missing or redirected reader, a malformed inventory and a substituted child. Check refusal before use, absence of disk fallback and release recheck. Confirm flat callers still reject child names.
- Compare installed paths and lock rows for the four tool combinations. Probe upgrades from v0.11.0 and the flat development layout with unchanged, edited and occupied paths. With the new scanner installed, keep one old importer and request removal directly. Verify the file and record remain, then upgrade that importer and verify removal. Check Meter’s separate scanner classification. Run installer integrity.
- Compare ten reference models’ selections and keys with the saved shared-reader results. Check an Architecture-only caller and outlines. Use the existing graph files for the loader, readers, graph cases, skips, hashes, selection, installer and upgrade as needed within ten files on Mac. No new permanent tests.
- Run graph coverage for the committed range. Check promises and guards, links, claims, snippets, content and neutrality.

## Review outcomes

1. Taken. Step 3 requires the new scanner and its importers before removal. The direct removal probe checks both sides of a partial upgrade.
2. Taken. Step 3 identifies the scanner by both exact paths. A separate check covers the Meter row.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex GPT-6 (ordinary Reviewer) -- 2026-12-14

I found no plan-level finding. The accepted proposal calls for the same reader and scanner moves, preserved direct reader access, checked loading and upgrade protection. The plan assigns those changes and checks to the loader, Session, release check and installer. Its comparison of selections and keys addresses the promise that parsing and test selection stay unchanged.

**Coverage:** I read the plan and accepted proposal at `605f417a0`, the loader and Session source, release-check references, installer mappings, and applicable review, testing and protected-surface rules. I repeated the reuse search for the checked loader and retired-file classifier and searched for existing callers and guards; both searches returned known uses. I checked the proposed scope against the accepted proposal. I did not execute the loader, installation, upgrade, reference-model comparison or tests. The nested import behavior, actual upgrade outcomes and preservation of selections remain to be demonstrated during implementation.
