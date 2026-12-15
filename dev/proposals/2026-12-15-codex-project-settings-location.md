# Keep environment declarations and values in the worktree’s local record

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Decision summary

Stop installing `dev/environment_settings.json` and keep declarations with their values in the worktree’s untracked environment record. A new checkout will learn which settings it needs during setup instead of receiving a list through Git.

## Context

The [project settings plan](../plans/archive/2026-12-14-project-environment-settings.md) put the file at the top of `dev/`. At `8c98d0d8e`, four other project configuration files in the installer's `_LIVING_STATE_DSTS` already live in `dev/.cairn/`. They cover model selection, measurements, API access, and web hosting. The installer preserves project edits to these files.

The feature is in the 0.12.0 changelog. No local release tag contains the introducing commit `e5eb2bbb6`. I checked the v0.11.0 installer and templates and found no environment settings file. A project that tried a development checkout could still have one.

## Proposal

Use the existing `local-env.json` in the worktree’s Git administration directory. Keep values in `settings`. Let the existing `session.py environment set` command record a declaration in a separate `declarations` section of that same file. For example, the confirmed declaration for `DATA_DIR` says its kind is `path` and describes the input folder. The person confirms the actual folder separately. A declaration with no value remains visible in `environment check`. Old records need no rewrite.

Keep the session reader as the single source for the graph. Preserve name, type, size, duplicate, and credential checks, validation of paths, and the existing rules for which confirmed values reach tests as `CAIRN_SETTING_<NAME>`. Read declarations and values from the originating worktree together, including when a run uses a temporary checkout. Never import a declaration from a tracked file or another project. Preserve the existing locked writes, replacement checks, and interpreter validation.

Remove the empty Cairn file, its template, the install and layout entries, and its exemption from integrity hashing. Refresh Cairn’s own lock. An earlier development install may list the old file in its lock. Check that case explicitly and document how to recover local declarations without deleting anyone’s file or silently trusting its contents. No tagged release needs a move.

## Rationale

Two projects can use the same name for different folders. Each worktree already has a place for its interpreter, folders, and confirmed values. Keeping the declaration there avoids another file to locate, edit, and reconcile. The heavy tier covers the install contract and the reader and writer of the interpreter record.

## Alternatives considered

Moving the list into the tracked project configuration directory would still distribute it through Git. A single account-wide list alongside Meter and remote settings could make a project inherit another project’s names. A separate untracked file per worktree would require two reads and two places to update.

## Documentation / doctrine surface

In both development README tables, distinguish the configuration a project shares from the environment record a worktree keeps locally. Update the development environment guide, both test graph guides, the session help, and the 0.12.0 changelog entry. Show how to declare a name and set its value using the existing confirmation rule. Preserve the archived plan.

## Evidence / verification plan

Inspect the manifest, a disposable fresh install, and an upgrade from v0.11.0. Verify that none installs an environment settings file. Check integrity before and after upgrading a development install containing a locally edited copy. Check that a link cannot redirect the local record.

Adapt existing session and runner tests, preserving their refusal cases. Run the selector and affected tests through the graph. Use two disposable worktrees with different values for the same name. Check that each sees only its own settings, that Python and compiled tests receive them, and that an undeclared or stale value stays out. Verify that adding a setting leaves Git clean. Check local and shipped copies, claims, links, snippets, and neutrality.

## Signals the change is wrong

An existing record stops working, a project inherits another’s settings, a checkout can supply its own declarations, or tests lose a confirmed value.

## Scope delta

**Scope delta**: lost — automatic distribution of the list of names to every checkout. **disposition**: accept, subject to the Maintainer’s Decision. A project can describe what tests need in its setup instructions. The agent still asks about one missing entry at a time.

## Maintainer addition -- 2026-12-15

The Maintainer wrote, “paths are machine-specific” and “It should absolutely not be a tracked file, either”.

## Review -- Codex GPT-6 (independent Proposal Reviewer) -- 2026-12-15

**Finding — A new checkout has no required discovery path.** The proposal says a checkout learns needed settings during setup, but says only that a project *can* describe them in setup instructions. Today `project_setting_variables` in `dev/tools/_session/environment.py` returns no variables when there are no declarations; the proposed local record starts empty. A test can therefore run without a setting the project needs, and `environment check` cannot show a declaration it has never learned. The Maintainer has since directed that `AGENTS.md` instruct fresh checkouts to set up the local environment. Specify where projects record the names and descriptions, how that instruction reaches them before relevant tests, and include a fresh-checkout example and a check that exercises the route. The choice to stop automatic distribution remains explicit in the scope delta.

**Foundations**

1. **Should this happen as framed?** The Maintainer's stated direction rules out the tracked file. A per-worktree record fits machine-specific values, subject to the discovery gap above.
2. **How does it fit the project?** The existing session reader validates declarations and supplies the graph, while the local record already holds confirmed values. The change must carry both inputs through temporary checkouts together.
3. **Best alternative.** A separate untracked worktree file keeps declarations local but adds another record and read. Keeping both in the existing record avoids that split, at the cost of changing its schema.
4. **What would show it wrong?** A fresh checkout cannot discover a needed setting, an old value is silently trusted without a confirmed declaration, or a temporary checkout reads another worktree's values.

**Coverage:** I read the proposal at `18090d92f`, the review rules, the environment guide, and the declaration and graph variable reader. I did not run tests, inspect every installer path or independently verify release tags. Migration and link safety remain implementation checks; the separate plan-stage Security Review remains required.
