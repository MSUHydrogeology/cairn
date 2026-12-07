# Remove `upgrade --documentation-plan-moved`

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Cairn removes the `upgrade --documentation-plan-moved` command, its steps text and its tests, once v0.8 projects no longer fall inside the supported upgrade window; a project still on v0.8 first upgrades to the last release that carries the command. The tier is heavy because the installer is a high-risk surface.

## Context

From 0.8.1 the documentation plan file is `dev/DOCUMENTATION_PLAN.md`; before, `docs/DOCUMENTATION_PLAN.md`. `upgrade --documentation-plan-moved` records the owner's Git move by changing one field of one lockfile record. The CHANGELOG (0.8.1) introduced it. It lives in:

- `install/_scaffold/upgrade.py`: the `_DOCPLAN_*` constants and steps text (around line 4826), the argument at about line 5845, and about 21 places that test the flag in the dispatch and refusal logic;
- `install/UPGRADE.md`: the section "Moving the documentation plan into dev/" and the v0.8 row that sends v0.8 projects to the workflow;
- `tests/test_upgrade_documentation_plan_moved.py` (735 lines) and some cases in `tests/test_upgrade.py`;
- `CHANGELOG.md` (history, kept).

The board row says "once v0.8 leaves the two-release upgrade window". I could not find that window written in `install/UPGRADE.md` or the rule files; the latest tag is v0.10.0, and v0.10.1 and v0.11 are queued. Whether v0.8 is already out, and which release ends it, is the Maintainer's call and the first thing to confirm.

## Proposal

After the Maintainer confirms the window has closed:

1. Remove the flag, its parser option, its refusal and report text, the `_DOCPLAN_*` constants and the dispatch branches in `upgrade.py`. Keep the merge base logic that keys the saved base on the new path; that is not part of the flag and 0.9 upgrades still need it. The plan must trace that boundary line by line, since the comment at about line 4643 ties them.
2. Remove the UPGRADE.md section and make the v0.8 row say a v0.8 project upgrades first to the last release that has the command (name the tag).
3. Remove the dedicated test file and the flag's cases in `test_upgrade.py`. Under the testing rule the tests of a removed behavior go with it; the plan names each removed test and what it covered.
4. Add a CHANGELOG entry under Removed. The 0.8.1 entry stays as history.
5. Run the installer's own guard that the lockfile keys and fidelity manifest still match.

**What could go wrong.** A project still on v0.8 with the file at the old place meets an unknown option, not an explanation. The plan makes the error say what to do. A deleted branch could take shared refusal logic with it; Security Review checks each deleted line against its other callers.

**Cost to keep:** this removes about 735 test lines, one guide section and the flag's code from `upgrade.py`, which is the point.

## Rationale

A migration step for a version nobody installs is continuing burden on a protected surface. Removal follows the board rule that deferral does not erase the obligation.

## Alternatives considered

- **Keep it.** Costs a protected surface and a test file; nothing stops v0.8 users except the window.
- **Keep the command, remove only the guide.** Leaves untested code behind a missing explanation.
- **Remove now.** Skips the window decision.

## Documentation / doctrine surface

`install/UPGRADE.md` (shipped), `CHANGELOG.md`, and the install and fidelity manifests if the installed set changes. No rule file changes. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured by me: the search for the flag's name found it in `CHANGELOG.md`, `install/UPGRADE.md`, `install/_scaffold/upgrade.py`, `tests/test_upgrade.py`, `tests/test_upgrade_documentation_plan_moved.py` and archived plans. The line counts above come from that search and `wc -l`; I did not run anything. The plan will: re-search with the Python `ast` (not `grep -E`, which misbehaves on this Mac), run the affected upgrade tests through the graph runner, and run `verify_integrity`. A scientific result is not touched. The key check: an upgrade of a 0.9 fixture still reads its saved base at the new path, which a mistaken deletion of the base-keying code would break.

## Signals the change is wrong

- A real project turns up still at v0.8 after the removal.
- A 0.9-to-0.10 upgrade fixture fails after the removal.
- Security Review finds shared refusal code removed with the flag.

## Decisions the Maintainer must make

1. **The window**: is v0.8 now outside it, and if not, which release ends it? Recommendation: remove in v0.11 only if you confirm no v0.8 adopter remains.
2. **The bridge release**: which tag does a v0.8 project upgrade through first?
