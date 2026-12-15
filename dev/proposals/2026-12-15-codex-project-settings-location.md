# Keep environment declarations with the other project settings

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Decision summary

Install `dev/.cairn/environment_settings.json` before the first release that includes this feature. The project commits setting names, types, and descriptions there. Each worktree keeps its own confirmed values in the existing local record.

## Context

The [project settings plan](../plans/archive/2026-12-14-project-environment-settings.md) put the file at the top of `dev/`. At `8c98d0d8e`, four other project configuration files in the installer's `_LIVING_STATE_DSTS` already live in `dev/.cairn/`. They cover model selection, measurements, API access, and web hosting. The installer preserves project edits to these files.

The feature is in the 0.12.0 changelog. No local release tag contains the introducing commit `e5eb2bbb6`. I checked the v0.11.0 installer and templates and found no environment settings file. A project that tried a development checkout could still have one.

## Proposal

Proposed paths:
- `dev/.cairn/environment_settings.json`

Move Cairn's empty declaration file and change the install destination in the scaffold configuration, layout catalog, and list of files the project owns. Keep the existing template source, as the installer already maps source files to their destinations. Refresh Cairn's own install record. Only the new destination gets the exemption from integrity hashing.

Update the session reader, its public promise, command help, and shipped copies together. The graph already asks the session reader for settings. It needs no path or lookup of its own. Keep the format, validation, handling of missing files, and environment variables unchanged.

Use one path from the first tagged release. For anyone who tried the development version, explain how to carry declarations over before upgrading and compare both copies if the destination exists. Leave unrelated files at the old path alone. Add no fallback reader or automatic deletion.

## Rationale

A contributor looking for project settings can find them together. Moving the file after release would give installed projects a second location to reconcile. The heavy tier covers the change in where the installer writes and which path it exempts from integrity checks.

## Alternatives considered

Documenting the top-level file alone would leave the exception in place. Reading both paths would require a precedence rule for conflicting declarations. Moving the template source as well would change a second path without changing what a project receives.

## Documentation / doctrine surface

Describe the directory in both development README tables. Update the local environment guide, both test graph guides, the session help, and the 0.12.0 project settings entry. Keep historical records intact. No new rule about where every future file belongs.

## Evidence / verification plan

Inspect the manifest and a disposable fresh install, then try an upgrade from v0.11.0. Verify one declaration file at the new path, preservation of project edits on a subsequent upgrade, and an unchanged pre-existing file at the old path. Check integrity and confirm the exemption names only the new location. Check that a linked parent cannot redirect the reader or installer.

Update existing fixture paths and refusal messages. Run the graph selector and affected tests through the graph. Check that a valid declaration reaches Python and compiled tests, a malformed file names the new path, and values stay outside version control. Check local and shipped copies, claims, links, snippets, and neutrality.

## Signals the change is wrong

An upgrade loses a project edit, a setting disappears from a test, the installer and reader disagree on the path, or a local value appears in the tracked file.
