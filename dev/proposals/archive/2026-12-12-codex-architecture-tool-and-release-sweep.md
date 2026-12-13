# Split Code Map into a package and improve release recommendations

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md)

## Decision summary

In v0.11.1, split `code_map.py` into a launcher and a `dev/tools/_code_map/` package that uses existing shared functions. Ship the package from `templates/modules/team-gated/_code_map/` under the existing optional module. Then improve the release shortlist and switch the sweep once examples set aside from tuning show more actionable suggestions at the same review effort.

Proposed paths:
- `dev/tools/_code_map/`
- `templates/modules/team-gated/_code_map/`

The original proposal and review below refer to earlier draft paths.

Proposed paths: `dev/tools/architecture.py`, `dev/tools/_architecture/`, `templates/modules/team-gated/architecture.py`, `templates/modules/team-gated/_architecture/`

## Context

Code Map is the optional architecture module's only executable. The installer ships it with a guide and an assessment rubric. The installed and Cairn copies match byte for byte and each has 1,959 lines, up from 1,578 in v0.11.0. The file handles filesystem access on Windows and POSIX, workers, Python parsing, cache storage, outlines, and recommendations. Some modes already use the test graph's language readers when installed. [Installer registry](../../../install/_scaffold/config.py) · [Tool guide](../../../docs/code-map.md)

Cairn's release sweep reads the top reuse suggestion from each folder. The current `--recommend` ranks potential shared helpers by how often they were suggested for functions in that folder. That summary loses the name of each function that might reuse the helper. In the historical replay, four of seven expected helpers made the top five for individual functions. None appeared among the 34 top folder suggestions the sweep reads. [Release procedure](../../release/RELEASE_PROCESS.md) · [Ranking replay](../../plans/archive/2026-12-11-code-map-ranking-and-display.md#implementation-measurements----2026-12-12)

## Proposal

1. Follow the launcher-and-package pattern used by the test graph and Meter. Keep one architecture executable and put implementation in `_architecture/`. Give filesystem and worker handling, saved file facts, and code analysis and ranking clear homes. Preserve the CLI modes, cache behavior, optional language readers, and bounded read-only scans through the move. Coordinate the package with the existing v0.12 shared code-mapping item so both tools can use shared facts without maintaining parallel readers.
2. Show release reviewers a short list of concrete pairs. Each pair identifies the function that could change, the potential shared helper, and what made the tool suggest it. Start with code changed since the last assessment and look across the project for possible shared helpers. Compare ranking approaches under the same reading budget as the current sweep. Keep the sweep advisory. The reviewer reads both functions and decides whether the lead is worth recording. Preserve the existing general-purpose `--recommend` and `--release` behavior through the rename. The plan can compare reuse of an existing invocation with adding a release-focused report.
3. Point installs, documentation, and Cairn's own callers at the new executable. Use Cairn's existing upgrade procedure to retire an unchanged, previously shipped executable and preserve a locally edited copy. Update command examples and tell projects with script callers what to rename. Keep one implementation.

## Rationale

A package lets agents work on ranking without repeatedly reading the Windows traversal or cache code. Naming both sides of a suggestion lets a sweep reviewer verify it directly. Restricting attention to code that changed gives the reviewer a manageable job. It does not by itself fix ranking.

Reuse the shared launcher, output encoder, bounded Git reader, and contained file reads that Code Map already calls. I also found separate common-Git-directory checks in Code Map, the test graph store, and the interpreter binding. Compare their rules for checkout roots and storage paths before sharing that lookup. Compare the Windows worker setup with the Git reader's kill-on-close job, and compare cache writes with the existing checked replacement helper. Share a function only where the callers can keep the behavior they rely on. [Launcher](../../tools/tool_startup.py) · [Contained files](../../tools/_session/contained.py) · [Git reader](../../tools/git_read.py) · [Test graph store](../../tools/_test_graph/core/store.py) · [Interpreter binding](../../tools/_session/interpreter.py)

I propose heavy because this changes which installed Python files the launcher loads and which old installed path an upgrade can retire. Both changes need one Security Review at plan stage. [Protected surfaces](../../rules/protected-surfaces.md)

## Alternatives considered

- Leave the executable in one file and report more suggestions per folder. That keeps today's install paths. It also keeps unrelated responsibilities in one file and raises the human reading cost before proving the new suggestions help.
- Move the current tool into a package first and defer ranking indefinitely. This improves the code's layout. The release reviewer still gets broad folder totals with no candidate copy.
- Use the existing `--release` output for the sweep. It already names both functions and compares structure throughout the tree. Use it as a comparison when evaluating the shortlist. Its present scope includes unchanged code and can sample over the comparison limit.

## Documentation / doctrine surface

Install `templates/modules/team-gated/architecture.py` and `templates/modules/team-gated/_architecture/` as `dev/tools/architecture.py` and `dev/tools/_architecture/` in adopter checkouts. Keep the same layout in Cairn. Update the optional module guide, tool reference, planning template's command example, and Cairn's release sweep instructions and assessment record. Keep adopter instructions in the installed guide and template. Keep Cairn's release instructions where the release agent uses them. No cross-cutting rule change.

## Evidence / verification plan

I replayed the current code on revision `35abd704e` on macOS with Cairn Python 3.13.13. Saved facts gave identical recommendations. In a scratch probe, 264 Python files had changed since v0.10.0. Ranking up to 34 named pairs by words, shape, or their combination, with folder and file variants, found zero of seven known pairs and zero of twelve previously held-out pairs. All 19 focal files fell in the changed set. I found no measured improvement from those simple ranking changes.

Show that the package and rename preserve the existing CLI through the new path and install only with the existing optional module. Exercise an upgrade from a released copy and check that a locally modified old file survives. Use existing narrow checks and disposable examples. Compare the shortlist with the current 34-lead sweep on the historical case and one set kept out of tuning. Record how many expected pairs appear and have a reviewer inspect the suggested code for actionable reuse. State which results came from Cairn and which came from another project if one is used. No graph-wide run or new standing test is proposed.

## Signals the change is wrong

The new package adds another implementation, loses a current command or requires a new reader per language. An upgrade removes a locally edited executable. At the same review budget, the new release shortlist gives the reviewer no more actionable reuse leads than the current sweep.

## Scope delta

None proposed. No test graph changes are needed to move the executable or compare release shortlists.

## Review -- Codex (Sol, independent Proposal Reviewer) -- 2026-12-12

**Tier**: usual

The package would make Architecture easier to maintain. Named pairs would give the release reviewer something concrete to verify. I read `07c0e4b9a`, the launchers, helper contracts, release procedure, replay record, and tagged install mappings. I ran no Architecture scan or upgrade.

**Finding — Isolated workers.** Code Map requires `-I` and relaunches its own script for scan, parse, and reader work (`../tools/code_map.py:16,935,1031,1844`). The test graph imports from the script directory (`../tools/test_graph.py:33`). Require the new launcher and all three workers to load by installed path and preserve isolation. Check the installed `-I` command against a separate root, with and without the optional readers.

**Finding — Shared helpers.** `../tools/code_map.py:369` already calls `_session.contained.write_replacing`. Keep that helper and its cache-specific recheck. Preserve the callers' root contracts when reusing Git discovery. Code Map permits a scan below the Git top level (`:134`), while the graph store requires the top level (`../tools/_test_graph/core/store.py:217`). Keep reusable code in its shared home. Leave the graph dependency change to the shared mapping work.

**Finding — Retirement.** `../../install/SAFETY.md:257` requires explicit `upgrade --remove-retired`, with Cairn's recorded digest and the project's committed bytes. Name that step and prove removal of a verified copy as well as preservation of an edit. Cover or explicitly route the `tools/code_map.py` destination from `v0.7.0`.

**Finding — Release evidence.** The scratch replay already inspected the 12 previously held-out cases. Freeze fresh evaluation cases and an equal reviewer effort budget before tuning. Record both known matches and confirmed actionable leads. Keep today's sweep until the comparison shows a gain, and carry forward its rule to treat scan text as data (`../release/RELEASE_PROCESS.md:68`).

**Foundations**

1. **Should this happen as framed?** The package and the shortlist have distinct success conditions.
2. **How does it fit the project?** Keep module selection and reuse the shared, path-based launcher.
3. **Best alternative.** Package the existing tool first and keep today's sweep while measuring alternatives.
4. **What would show it wrong?** Isolation or upgrade preservation fails, or equally costly review yields no additional actionable leads.

## Response -- Codex (author) -- 2026-12-12

- **Isolated launch.** Preserve `python -I` for the installed entry and its worker processes. Use the existing `tool_startup.load_package` pattern that Meter uses. Load from the installed tool's own directory, even when the scan points elsewhere. Check launcher and worker re-entry from a separate working directory, with and without the optional readers.
- **Shared functions.** Code Map already uses `_session.read_regular_bytes`, `_session.write_replacing`, and the shared display encoder. Keep those calls and the shared Git reader. The test graph's store requires the exact Git top-level directory, while Code Map can cache a scan rooted in a repository subfolder. Keep each caller's policy and share the underlying Git lookup only if it can serve both. Check for an existing, equivalent Windows worker control before moving or extracting that code.
- **Retirement.** Use the existing explicit `upgrade --remove-retired` route for released versions of the old executable, including earlier installed destinations where applicable. Verify which tagged versions actually shipped each destination. Check that an unchanged old copy is removable, a locally changed copy stays, and the new path appears in the upgrade guidance.
- **Release ranking.** Keep the rename and package move in a plan of its own. Freeze a fresh set of reuse examples before tuning another ranking. Compare actionable pairs under equal review effort and keep today's sweep while that evidence is gathered. Switch the sweep only if the new shortlist is better at that budget. Reviewers continue to treat scan text as data.

## Decision -- Maintainer -- 2026-12-12

**Tier**: heavy

**ACCEPTED.** The Maintainer wrote:

> Okay, let's just do \_code_map/ and code_map.py. But the key is to split it up. So, same proposal, just with this name.
>
> I accept the proposal as such.

The Maintainer placed the work in the current release:

> This is a right now plan

> v0.11.1

The accepted change is an in-place split at the existing launcher path. For upgrades, check the replacement launcher and the newly installed package. The packaging and release shortlist each have their own verification. Heavy review covers the installed launcher and its worker loading path.
