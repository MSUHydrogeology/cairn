# Plan: Split Code Map into a package

**Source proposal**: dev/proposals/archive/2026-12-12-codex-architecture-tool-and-release-sweep.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md)

## Build summary

Keep `code_map.py` as the entry point and move the implementation into `_code_map/` for v0.11.1.

Proposed paths:
- `dev/tools/_code_map/`
- `templates/modules/team-gated/_code_map/`

## What exists

The 1,959-line Code Map tool owns argument parsing, three isolated worker modes, filesystem traversal, cached file facts, and reuse suggestions. Workers restart the script's exact path under `python -I`, which keeps the scan root and the current directory out of Python's import search. The command and its shipped copy share `tool_startup.py`, the session file reader, atomic file replacement and display encoder, and the bounded Git reader. Non-Python analysis uses the test graph's language readers when installed. Windows uses its own handle-relative traversal and worker job. [Code Map](../tools/code_map.py) · [Startup](../tools/tool_startup.py) · [Contained files](../tools/_session/contained.py) · [Git reader](../tools/git_read.py)

The test graph store and interpreter binding also resolve the common Git directory. The store requires the Git top level, while Code Map accepts a scan rooted in a subfolder. The Git reader also has Windows worker-job code, but its worker owns different error handling and cleanup. Keep those callers' contracts when reusing shared functions. The existing package loader supports verified sibling packages and the existing file helpers already do the Code Map reads and writes.

**Planned symbols.** The existing `code_map.main` remains the supported entry. Keep its `Promises:` block there. The package modules are internal, with these interfaces between them. Record any additional cross-module interface before implementation review.

| Symbol | Job |
|---|---|
| `code_map.main` | Preserve the existing flags, bounded JSON, exit statuses, isolated workers, and cache behavior through the launcher. |
| `_code_map.cli.main` | Receive the trusted launcher path, parse arguments, and dispatch the command or worker under the existing limits. |
| `_code_map.scan.scan_worker` | Open the named root through the existing platform checks and collect bounded results without writing source files. |
| `_code_map.filesystem` | Move the platform traversal and handle cleanup together. Continue using the contained file helper where it already applies. |
| `_code_map.facts` | Move cache location, admission, format validation, and atomic publication together. Preserve existing fact keys and limits. |
| `_code_map.analysis` | Move isolated parse and reader requests, outlines, plan suggestions, and recommendation ranking. |

## The work

1. **Keep one entry point.** Turn `dev/tools/code_map.py` into the thin launcher. Read the exact named `_code_map` constituents from the installed tool's folder through the existing contained file reader. Execute those bytes with `tool_startup.load_source`, registering the checked package and each module before its consumers import it. Bind the launcher path for all worker restarts and its directory for the session and optional-reader lookups. Keep the current source-template lookup. The launcher owns the bounded JSON startup refusal so it can report a missing or refused constituent. Match current execution under `-I` for the shipped source and an installed copy.
2. **Separate the work.** Place command and worker dispatch in the package CLI, traversal in scan and filesystem modules, cache operations in facts, and parsing, outlines and ranking in analysis. Keep dependencies directed from command to scan to the supporting modules. Reuse `git_read.run_git`, `_session.read_regular_bytes`, `_session.write_replacing` and the shared encoder. Keep the common-directory and Windows job policies where they are while their calling requirements differ. Keep the same comparison rules, output fields, parser budgets, `facts.json` format, Python producer version, reader version, and read-only source boundary.
3. **Install the package with its module.** Mirror `dev/tools/_code_map/` in `templates/modules/team-gated/_code_map/`. Use the existing Architecture Review install mapping in `install/_scaffold/config.py` for the package files. A clean install or upgrade of the selected module gets the existing launcher and the new package. Check the install lock, module layout, and release keep rules for the new paths. Update `docs/code-map.md`, the optional module guide, and the Unreleased changelog to describe the split and the callable entry path. The release shortlist is the other Step 22 row. No governing doctrine changes.

## Scope check

Matches the accepted v0.11.1 decision at `6d51b703d`. The package split keeps the current command and analysis behavior. The release ranking work has its own acceptance check and does not have to land in this commit. The v0.12 shared language-reader work remains the home for changing what Code Map depends on.

## Shown working

- Update existing fixtures in `tests/security/test_code_map.py` and `tests/test_code_map_outline.py` to copy the package and address moved implementation helpers through their owning files. Preserve the CLI assertions, Windows native marks, limits and refusal cases. Adjust guards only for the components each file actually checks. Any new permanent case needs separate Maintainer approval.
- Run the two Code Map files with Cairn Python and use the existing install-component and reference-script checks in `tests/unit/test_install_components.py` and `tests/test_reference_scripts.py` for the installed mapping and twins. On a disposable install, run the scan, Python parse and optional-reader paths with a working directory separate from the installation and scan root. Verify bounded JSON status and schema when an internal constituent is missing or redirected, and check that redirected code did not execute. Use the existing checks for native Windows worker and traversal behavior.
- Check a clean upgrade and an upgrade with one new package member already occupied. The second must preserve the occupied file and leave the previous launcher and lock bytes in place through the existing installer collision handling.
- On a disposable checkout, run the relocated launcher with an existing valid cache and compare the relevant output from the recorded tool. Exercise standalone Python analysis and optional-reader analysis. Compare ship and Cairn copies, run installer integrity, scoped graph coverage, and the standing prose checks. No scientific result changes.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

## Plan review -- Terra (independent Reviewer) -- 2026-12-12

**Finding:** The plan specifies the launcher path for worker restarts, but does not specify the tool directory for sibling loaders after their functions move into the package. `_kernel` and `_reader_languages` currently derive that directory from their own `__file__` in `dev/tools/code_map.py`. If moved unchanged, they look inside `_code_map/` for `tool_startup.py`; session helpers and optional readers then fail to load. Pass or derive the trusted launcher directory for these lookups as well, preserving the source-template fallback. Check the installed isolated command from a separate working directory and scan root, both with standalone Python and with optional readers.

I reviewed plan commit `ca4b503bb`, its accepted proposal, the existing launcher and package loader, Code Map's worker and sibling-loading paths, the installer mapping, and the named test fixtures. I compared the common Git directory checks in Code Map, the graph store, and the interpreter binding, and the Windows job helpers in Code Map and the Git reader. Their different caller policies support keeping those policies in place. I ran no behavioral or Windows checks; the proposed installation and cache comparisons remain to be measured.

**Foundations:**

1. **What already exists?** The path-based package loader, contained reads and writes, shared encoder, and bounded Git reader already serve this work. The loader checks the package folder and initializer; the plan separately calls for checking named package files.
2. **Is the arc complete?** The plan covers the installed twin, worker restarts, cache compatibility and module upgrade. The sibling-loader path above needs an explicit home and installed-path evidence.
3. **Is there a simpler set of changes, including fewer tests?** Keep the existing helpers and their policies, passing the launcher's trusted directory through the package. Use the planned disposable installed checks instead of adding a permanent private-helper test.

## Security Review -- Sol (Security Review, high tier) -- 2026-12-12

A scanned repository can control its source files and layout, including when it is the current directory. Its files must never run in Code Map. The Python runtime and the maintainer's installed tool code remain trusted, as in `docs/code-map.md:112` and the earlier readers review.

1. **Bind execution to the checked package files.** Step 1 checks named paths, but `dev/tools/tool_startup.py:95` checks only the folder and initializer before using Python's normal package loader. Normal imports can use cached bytecode or resolve a different file from the one checked. Require launcher and worker startup to execute only the verified source bytes of the named `_code_map` members. Reuse the contained reader and the supplied-source pattern in `dev/tools/tool_startup.py:146`. Keep the existing optional reader boundary.
2. **Require an observable startup refusal.** The existing incomplete-result path lives inside `dev/tools/code_map.py:1836`. After the split, the launcher needs a bounded JSON refusal it can emit even when the startup helper or package is unavailable. Extend the planned disposable installed check to assert the refusal status, JSON schema and absence of execution for a redirected internal member. Exercise scan, Python parse and optional-reader startup from a working directory separate from the installation and scan root. The existing isolation test at `tests/security/test_code_map.py:166` supplies the planted module check.
3. **Check the upgrade with an occupied package destination.** `install/_scaffold/upgrade.py:4311` already blocks apply when a new module member collides. The clean path alone does not establish that the new mapping reaches this guard. In the disposable upgrade check, occupy one new member path and verify that apply refuses, preserves that file and leaves the previous launcher and lock in place.

I reviewed `ca4b503bb`, the accepted decision, the loader and worker launch sites, installer collision handling and CLI fixtures. I ran no behavioral checks or Windows checks.

## Response -- Codex (plan author) -- 2026-12-12

- **Tool directory and checked execution.** Bind the launcher and its directory once and pass both to the package. I verified in a disposable Python 3.13.13 probe that `tool_startup.load_source` registers an initializer as a package, supports relative imports of already checked members, and executes the supplied bytes. Use that existing loader with the contained reader for the fixed list of package files, including worker starts. The installed tool folder stays the source of session helpers and optional readers.
- **Startup and upgrade.** The launcher emits the existing bounded JSON envelope even if package loading fails. Verify the installed worker paths from a separate working directory, a redirected internal member's refusal, and the upgrade collision behavior. Keep the installer engine's existing handling.
