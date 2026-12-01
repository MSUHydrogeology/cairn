# Install and upgrade tell the adopter's agents what to set up

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (the installer is a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Every feature that needs a one-time setup reaches the adopter as an instruction their agents act on: a new install seeds a task for it, and an upgrade that brings it lists the same task in its report and in `install/UPGRADE.md`. For v0.9 that is turning on the meter and setting up the test graph.

## Context

The Maintainer (chat, 2026-12-01): "we need to make sure that upgrades and installs see these features. They can't just simply exist. Cairn isn't a library of code that people can call. It's a set of installed instructions that Agents use to help the adopter."

Today a new install seeds onboarding tasks into `dev/PLANNING.md` (seven for `solo-greenfield`, from `templates/onboarding/<preset>.md`); none covers the meter or the test graph. An upgrade seeds nothing and its report names no new feature. The meter's consent is offered only at an explicitly requested session-start, and without it every plan's cost table reads "costs unknown". The test graph does nothing until `python dev/tools/test_graph.py init` writes its settings.

## Proposal

1. **Two new seed tasks** in each preset's onboarding file, in the existing `[seed; id: …]` form:
   - `turn-on-the-meter`: run session-start and accept its meter offer, or follow `dev/measurement/README.md`; until then plan cost tables read "costs unknown".
   - `set-up-the-test-graph`: run `python dev/tools/test_graph.py init`, then preview and run the first selection.
2. **Upgrade report.** When an upgrade adds a module the lock did not have, or a feature on the list below, its report ends with "Set up after this upgrade:" and the same task text. The list is one table in the installer (feature, the module that brings it, the task id), so the next release adds a row, not code.
3. **`install/UPGRADE.md`** gains "After upgrading: set up new features", naming the same tasks, so an agent following the guide finds them.
4. **`archive.py`'s "costs unknown" warning** names the same way to turn the meter on.

Nothing here writes consent, reads provider logs or runs tests: each task stays the adopter's agent's to do, with a person present for the meter.

## Rationale

Instructions are how Cairn reaches an adopter. A feature with no instruction is not delivered.

## Alternatives considered

- **The upgrade appends the tasks to the adopter's `dev/PLANNING.md`.** The board is project-owned; writing to it on upgrade is a bigger change. The report and the guide reach the agent running the upgrade without it.
- **Only document it.** A note nobody is sent to is the problem this fixes.

## Evidence / verification plan

`tests/test_install_time_onboarding.py`'s pinned task counts rise by two for each preset. An upgrade test of an install without `test-graph` shows both tasks in the report. The two copies of `archive.py` stay identical. Tier: proposed light, because the change adds text to output and seed files and alters no read, write or refusal; only the Maintainer may set it.

## Scope delta

None.
