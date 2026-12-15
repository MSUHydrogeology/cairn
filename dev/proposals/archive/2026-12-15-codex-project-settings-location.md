# Keep environment declarations and values in the worktree’s local record

**Author**: Codex
**Status**: accepted
**Tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: proposal usual 5b9eff300 (Codex, 2026-12-15)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Development environments](../../rules/development-environment.md)

## Decision summary

Stop installing `dev/environment_settings.json` and keep declarations and values in the worktree’s untracked environment record. On a fresh checkout, `AGENTS.md` directs the agent to set up that record and check the project’s requirements before running the affected tools or tests.

## Context

The [project settings plan](../../plans/archive/2026-12-14-project-environment-settings.md) put the file at the top of `dev/`. At `8c98d0d8e`, four other project configuration files in the installer's `_LIVING_STATE_DSTS` already live in `dev/.cairn/`. They cover model selection, measurements, API access, and web hosting. The installer preserves project edits to these files.

The feature is in the 0.12.0 changelog. No local release tag contains the introducing commit `e5eb2bbb6`. I checked the v0.11.0 installer and templates and found no environment settings file. A project that tried a development checkout could still have one.

## Proposal

Add the same setup instruction to Cairn’s `AGENTS.md` and its template. On a fresh checkout, use the project’s Python from the worktree root to run `python dev/tools/session.py environment init`. If the command proposes a record, show the person the interpreter and destination. Run the printed confirmation command only after the person agrees. Keep any existing record. This records which Python to use. It does not install Python or create a virtual environment.

Use the existing project conventions section in `AGENTS.md` to name the setup instructions for tools that need local settings. For example, a project can say its input tests need a folder named `DATA_DIR` and explain what belongs there. Omit all machine paths and values from those instructions. Before the affected run, the agent checks `python dev/tools/session.py environment check` against those instructions, asks about missing entries one at a time, and records only confirmed answers. An empty list alone cannot establish that setup is complete.

Use the existing `local-env.json` in the worktree’s Git administration directory. Keep values in `settings`. Let the existing `session.py environment set` command record a declaration in a separate `declarations` section of that same file. For example, the confirmed declaration for `DATA_DIR` says its kind is `path` and describes the input folder. The person confirms the actual folder separately. A declaration with no value remains visible in `environment check`. Old records need no rewrite.

Keep the session reader as the single source for the graph. Preserve name, type, size, duplicate, and credential checks, validation of paths, and the existing rules for which confirmed values reach tests as `CAIRN_SETTING_<NAME>`. Read declarations and values from the originating worktree together, including when a run uses a temporary checkout. Never import a declaration from a tracked file or another project. Preserve the existing locked writes, replacement checks, and interpreter validation.

Remove the empty Cairn file, its template, the install and layout entries, and its exemption from integrity hashing. Refresh Cairn’s own lock. An earlier development install may list the old file in its lock. Check that case explicitly and document how to recover local declarations without deleting anyone’s file or silently trusting its contents. No tagged release needs a move.

## Rationale

Two projects can use the same name for different folders. Each worktree already has a place for its interpreter, folders, and confirmed values. Keeping the declaration there avoids another file to locate, edit, and reconcile. The heavy tier covers the install contract and the reader and writer of the interpreter record.

## Alternatives considered

Moving the list into the tracked project configuration directory would still distribute it through Git. A single account-wide list alongside Meter and remote settings could make a project inherit another project’s names. A separate untracked file per worktree would require two reads and two places to update.

## Documentation / doctrine surface

Put the fresh checkout instruction in both agent entry files. Replace the top-level file row in both development README tables with a note about the local record outside the tracked tree. Update the development environment guide, both test graph guides, the session help, and the 0.12.0 changelog entry. Show how to declare a name and set its value using the existing confirmation rule. Preserve the archived plan.

## Evidence / verification plan

Inspect the manifest, a disposable fresh install, and an upgrade from v0.11.0. Verify that none installs an environment settings file. Check integrity before and after upgrading a development install containing a locally edited copy. Check that a link cannot redirect the local record.

Follow the installed `AGENTS.md` in a fresh clone with the input folder example. Confirm the preview leaves no record, setup identifies the required folder before any affected run, and a repeat visit keeps the record without asking again. Use disposable example data only.

Adapt existing session and runner tests, preserving their refusal cases. Run the selector and affected tests through the graph. Use two disposable worktrees with different values for the same name. Check that each sees only its own settings, that Python and compiled tests receive them, and that an undeclared or stale value stays out. Verify that adding a setting leaves Git clean. Check local and shipped copies, claims, links, snippets, and neutrality.

## Signals the change is wrong

An existing record stops working, a project inherits another’s settings, a checkout can supply its own declarations, or tests lose a confirmed value.

## Scope delta

**Scope delta**: lost — automatic distribution of a machine-readable list of names to every checkout. **disposition**: accept, subject to the Maintainer’s Decision. The agent follows project setup instructions to learn which local settings the task needs.

## Review outcomes

- Fresh checkout discovery — taken. The proposal names the agent entry point, the project conventions section, and the setup check before the first affected run. Verification includes a fresh clone and a second visit.

## Maintainer addition -- 2026-12-15

The Maintainer wrote, “paths are machine-specific” and “It should absolutely not be a tracked file, either”.

The Maintainer added, “There should be AGENTS.md instructions for a fresh checkout, then, telling it to set up the local environment.”

## Decision -- Maintainer -- 2026-12-15

**ACCEPTED** at heavy tier, including the change to how fresh worktrees discover settings. The Maintainer wrote:

> Accept at heavy tier for 0.12. Do not add more than one short sentence to AGENTS.md about this.
