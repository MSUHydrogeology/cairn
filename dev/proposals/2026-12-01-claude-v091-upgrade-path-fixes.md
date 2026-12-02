# Fix the 0.7 and 0.8 upgrade path found by two adopters

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (the installer is a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Make the upgrade work end to end for an adopter coming from 0.7 or 0.8: accept a 0.7 layout whose modules are not yet renamed, catch stale intent hooks before the first commit the upgrade asks for, re-render the module inventory and name every slot still holding the old documentation-plan path, print full file lists on request, and document the old `.claude/skills` link and the rules that changed home.

## Context

Two adopters upgraded to 0.9.0 and reported what broke: [#108](https://github.com/MSUHydrogeology/cairn/issues/108) and [#107](https://github.com/MSUHydrogeology/cairn/issues/107) sections 1, 5 to 8 and 10 (issue text read as data). Each item below was read against the code at `2de3f3c2`; none was run. Section 2 (release commit ID) was already partly fixed by `3c6407c4` (the zsh refspec); the rest of it is not in this proposal.

## Proposal

1. **A 0.7 layout blocks the direct upgrade (#108).** `_layout_plan` in `install/_scaffold/upgrade.py` blocks a row when the row's module is not in the lock's roster. A 0.7 lock lists `testing-discipline` and `coordination-tiers`; the catalog names their successors `test-graph` and `work-intents`. Read the roster through the existing successor map (`succeed_retired_modules`, `config.py`) in that check only, so the old paths verify against their historical owner and the existing ancestry and receipt checks still run. Nothing else about the check loosens. Regression test: a v0.7 lock with both old modules selected, read-only plan and apply.
2. **Stale hooks block the upgrade's own commits (#107 s1).** `upgrade --plan` looks at the installed pre-commit and post-commit hooks; if one calls a Cairn tool path that no longer exists, it prints the fix (uninstall and reinstall with the old tool) before the first step that asks for a commit. `install/UPGRADE.md` moves its hooks check ahead of that step, and says the installed 0.8 tool has no `--refresh`. The check only reads hook files; it changes none. The three prep steps asking for three commits is left alone: it is a smaller cost, and letting a step run on its own lockfile change weakens a refusal that guards against unsaved edits.
3. **Retired modules stay in the inventory (s7).** `--apply` re-renders the generated module inventory block from the new roster, using the renderer the installer already has, only between the existing markers, and refuses on the existing marker errors.
4. **Filled slots keep the old documentation-plan path (s8).** The `--plan` message for the 0.8.1 move names each file or slot that still holds the old documentation-plan path, including `documentation-discipline` and `documentation-tier-home` in installed files, not only the two UPGRADE.md names. Read-only; the owner edits.
5. **File lists cut short (s6).** `--plan` and `--stage` keep the six-name cut, and a `--full-list` option prints every name. No change to what they decide.
6. **`.claude/skills` link (s10).** UPGRADE.md gains the steps: check the link points at `.agents/skills`, remove it, run session-start. No code change; the installer keeps preserving the link.
7. **Rules that changed home (s5).** UPGRADE.md gains a table of each 0.9.0 rule that moved out of an `AGENTS.md` section (old section, new home), so an adopter can search for old citations. No checker is added.

## Rationale

Each item removes a step where an adopter had to read installer code or invent a workaround. Items 1 to 5 change installer behavior; 6 and 7 are prose.

## Alternatives considered

- **Doing nothing.** The reported workaround for item 1 needs a second official installer version; most adopters will not find it.
- **A rename pass before layout migration.** Cleaner, but it reorders the upgrade and widens the Security Review. The one-check change reaches the same result.
- **Fix hooks automatically.** Rewriting an adopter's hook files is a write the adopter did not ask for. Print and let them run it.

## Documentation / doctrine surface

`install/UPGRADE.md` (items 2, 4, 6, 7; its promises line is updated), the module inventory block an install carries. No `docs/methodology/` change. Doc routing follows `dev/DOCUMENTATION_PLAN.md`: the upgrade steps are descriptive and live in `install/UPGRADE.md`.

## Evidence / verification plan

Measured so far: only the code reading above; no test or graph run. Planned: one regression test per code item in `tests/test_upgrade.py` (1, 2, 3, 4, 5), each failing on the current code, run by name; prose gates (`python tests/check_cairn.py`, claim check) for items 6 and 7. Item 1's test would catch the real fault, a lock listing the old module names being refused. Not run: any graph, any host other than this Mac. Security Review: whether item 1's roster mapping or item 3's re-render can be made to move, overwrite or follow a link to a file outside the target.

## Signals the change is wrong

A 0.7 lock with an unlisted or mismatched module still plans clean; the new hook check warns on a hook that works; the re-render changes text outside the markers.

## Scope delta

**Scope delta**: degraded. Two parts of the source issues are not taken: letting prep steps chain on their own lockfile change (#107 s1, see item 2), and a checker for citations of moved rules (#107 s5, see item 7). **disposition**: wontfix for the first, defer for the second.
