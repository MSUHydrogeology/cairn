# Plan: Group the source readers and move the graph scanner to core

**Source proposal**: dev/proposals/archive/2026-12-14-codex-source-reader-folder.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan security 396204583 (Codex GPT-6, 2026-12-14); code usual 55a7fb1bb (Codex GPT-6, 2026-12-14); code usual 89bc51308 (Codex GPT-6, 2026-12-14, same review, symbol check)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Group the language readers where both tools can use them and put the test graph’s scanner with its other shared operations.

## What exists

Architecture and the graph both ask [Session](../../tools/_session/shared.py) for source facts. The [checked loader](../../tools/tool_startup.py) reads a list from the initializer and executes only the supplied bytes. Its flat names currently double as import names. The graph’s release check makes the same assumption. Teach the loader the mapping once. Normal disk imports would lose the checks on what ran.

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

1. **Loader.** Update tool_startup, Session shared and graph core release with their shipped twins. Only Session’s source load opts into the literal child name `languages`. Accept only direct Python files there and require its initializer. Reject competing module names, traversal, other separators and deeper paths before reading members. A child reader takes a name at the root as well, so reserve that name before loading either copy. Keep exact source and pin sets. Use empty search paths for both packages. Keep the actual origins and identity of every module by relative filename, including both initializers. Session checks registered identities and bindings. Release checks committed paths, bytes and lock records at both checks. Keep other callers flat. Probe the loader in isolation.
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

## Implementation handoff -- Codex -- 2026-12-14

I checked `605f417a0` through `43c290275` on Mac with Cairn Python 3.13.13.

- All 13 moves preserved executable bodies apart from imports. Ten adapters kept their behavior and imported the core scanner. The five reader and selection test files changed only guard paths. The install inventory test now compares relative paths recursively. The guide copies and shipped code matched. The installer regenerated the affected lock records. `python install/verify_integrity.py --target .` matched 233 files and excluded six living records.
- In disposable targets the loader refused malformed inventories, missing files, redirects, foreign bindings and mismatched pins. Flat callers rejected nested names. Two installations had separate readers. The syntax worker parsed without the other readers. The loader agent checked Windows path construction with `ntpath`. I did not run a Windows or Linux host.
- On an exported candidate I called `test_graph.main(["run", "--release"])` with a stop marker in place of the test run. The clean checkout reached the marker. A substituted reader at startup, a replaced child binding at recheck and a mismatched nested reader hash each returned 2. I ran no release suite.
- The installer agent upgraded a v0.11.0 target. An occupied destination stopped writes. Direct `--remove-retired` kept the scanner with one old importer or a stale hash, and removed the unrelated Meter scanner independently. After all ten importers switched, the command kept a local edit and removed a restored stock copy. On a development target it reported all twelve flat readers and preserved their bytes and records. Selecting the earlier development revision kept its active scanner. The separate preview targeting v0.11.0 stopped at the existing security ownership check.
- In ten disposable reference projects, all 30 input removals selected the same tests. All 51 keys and saved green results matched the pre-move comparison. A reference refresh replaced the flat readers. Consumer refused a changed nested reader. Architecture alone resolved a call to `sample` and produced the same outline and caller counts as before across ten languages.
- `architecture.py map --recommend` on the committed export reported 1,193 outline entries and reached its 20,000 caller limit. The loader records the modules by filename so Session and release can share the mapping. No new public function. The prose gates passed and I parsed the updated diagram as XML.
- `python -B dev/tools/test_graph.py coverage 605f417a0 43c290275` found no missing Promises, incomplete comparisons or newly unresolved Guards. Status 1 reports 22 entries without direct guards under the reader folder. I checked the moves and public results above. I kept the existing narrow checks.
- I used `python -B dev/tools/test_graph.py run --cross-platform --retry -n 4 --files` on the following Mac files. All eight passed (523 cases, no skips). The runner reported 99 stale files outside this run. I did not run the full graph. The install checks cover the four module combinations and adoption in both orders.

- `tests/test_package_loader.py`
- `tests/test_native_runners.py`
- `tests/test_test_graph_matlab_reader.py`
- `tests/test_test_graph_coupling.py`
- `tests/unit/test_test_graph_select.py`
- `tests/test_code_map_outline.py`
- `tests/unit/test_install_components.py`
- `tests/unit/test_upgrade_layout_and_modules.py`

## Review outcomes

1. Taken. Step 3 requires the new scanner and its importers before removal. The direct removal probe checks both sides of a partial upgrade.
2. Taken. Step 3 identifies the scanner by both exact paths. A separate check covers the Meter row.
3. Taken. Both loaders now reject collisions between root names, the child package and its reader aliases in the literal inventory before member reads.

## Implementation closeout -- Codex -- 2026-12-14

The four shared files stay at the package root. Each tool can use the ten language readers independently. The graph keeps its scanner in core. The shipped migration preserves local edits and reports obsolete development files. The checks above cover this move. I did not run a full graph, another host or a release cut.

After code review I checked `33719616b` and the scoped lock update `a2edf6af2`. In a disposable call to `load_source_package` on each copy, the source callback recorded only the initializer read when a reader and root module shared a name, in either order. The child package name was also reserved. Distinct names loaded. The release probes and integrity check passed again. Coverage for `43c290275` through `a2edf6af2` returned 0. Of the same eight files, only `tests/test_package_loader.py` needed a refresh. All 16 cases passed through the Mac graph with Cairn Python 3.13.13.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 80.8% (9,427 of 11,662 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 73838.8 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 1 | 79852.8 | none | unknown | none |
| code-revision | gpt-6.3-astra | frontier | 27 | 1953410.8 | 40.6 s | unknown | 1 |
| Loader | gpt-6.2-sol | high | 28 | 402631.7 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 24 | 135207 | none | 107.632 s (1 run) | none |
| code-review | gpt-6.3-astra | frontier | 16 | 1148791.6 | none | unknown | none |
| handoff | gpt-6.3-astra | frontier | 1 | 66730.4 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 92 | 5836238 | 262 s | unknown | 8 |
| implementation | gpt-6.2-sol | high | 71 | 1164852.7 | 262 s | 859.369 s (3 runs) | 8 |
| 2 | gpt-6.2-sol | high | 22 | 271651.5 | none | unknown | none |
| plan-revision | gpt-6.3-astra | frontier | 4 | 192620 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 28 | 1385671.2 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 22 | 330980.2 | none | 143.713 s (1 run) | none |
| plan-review | gpt-6.1-terra | medium | 19 | 85548.25 | none | 77.358 s (1 run) | none |
| planning | gpt-6.3-astra | frontier | 18 | 1516377.6 | none | unknown | none |
| code-revision | gpt-6.2-sol | high | unknown | unknown | unknown | 55.795 s (1 run) | unknown |
| dev&#47;proposals&#47;2026-12-14-codex-source-reader-folder.md&#58; decision | gpt-6.3-astra | frontier | 1 | 111986.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-source-reader-folder.md&#58; planning-board | gpt-6.3-astra | frontier | 2 | 208767.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-source-reader-folder.md&#58; revise-proposal | gpt-6.3-astra | frontier | 4 | 449578 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-source-reader-folder.md&#58; proposal-review | gpt-6.3-astra | frontier | 7 | 712686.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-source-reader-folder.md&#58; proposal-review | gpt-6.1-terra | medium | 14 | 65277.5 | none | 56.438 s (1 run) | none |
| dev&#47;proposals&#47;2026-12-14-codex-source-reader-folder.md&#58; proposal | gpt-6.3-astra | frontier | 6 | 639601.2 | none | unknown | none |

Commits: 19 before the archive commit (changed the plan or name it).

## Plan review -- Codex GPT-6 (ordinary Reviewer) -- 2026-12-14

I found no plan-level finding. The accepted proposal calls for the same reader and scanner moves, preserved direct reader access, checked loading and upgrade protection. The plan assigns those changes and checks to the loader, Session, release check and installer. Its comparison of selections and keys addresses the promise that parsing and test selection stay unchanged.

**Coverage:** I read the plan and accepted proposal at `605f417a0`, the loader and Session source, release-check references, installer mappings, and applicable review, testing and protected-surface rules. I repeated the reuse search for the checked loader and retired-file classifier and searched for existing callers and guards; both searches returned known uses. I checked the proposed scope against the accepted proposal. I did not execute the loader, installation, upgrade, reference-model comparison or tests. The nested import behavior, actual upgrade outcomes and preservation of selections remain to be demonstrated during implementation.
