# Remove `upgrade --documentation-plan-moved`

<!-- claim-check-allow: tests/test_upgrade_documentation_plan_moved.py -->

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light tier, no plan)
**Opened**: 2026-12-07
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Cairn removes the `upgrade --documentation-plan-moved` command, its steps text and its tests in v0.11, when the supported starting versions become v0.9 and v0.10. A project still on v0.8, or one whose documentation plan is still at `docs/`, does the move through the tagged v0.10 guide first, where the command still exists; v0.11's guide and its upgrade report say so, as v0.7 is sent to the tagged v0.9.1 guide today. The tier is light (Maintainer, 2026-12-07; see the note at the end): no plan and no Security Review.

## Context

From 0.8.1 the documentation plan file is `dev/DOCUMENTATION_PLAN.md`; before, `docs/DOCUMENTATION_PLAN.md`. `upgrade --documentation-plan-moved` records the owner's Git move by changing one field of one lockfile record. The CHANGELOG (0.8.1) introduced it. It lives in:

- `install/_scaffold/upgrade.py`: the `_DOCPLAN_*` constants and steps text (around line 4826), the argument at about line 5845, and about 21 places that test the flag in the dispatch and refusal logic;
- `install/UPGRADE.md`: the section "Moving the documentation plan into dev/" and the v0.8 row that sends v0.8 projects to the workflow;
- `tests/test_upgrade_documentation_plan_moved.py` (735 lines) and some cases in `tests/test_upgrade.py`;
- `CHANGELOG.md` (history, kept).

The board row says "once v0.8 leaves the two-release upgrade window". That premise is too narrow; I checked it against the files. `install/UPGRADE.md` lists v0.8.0, v0.8.1, v0.9.0 and v0.9.1 as supported starting versions and says the move "can apply after an earlier v0.9 upgrade too"; its `--init-lock` paragraph says a project with no lockfile keeps its file at `docs/DOCUMENTATION_PLAN.md`. So a v0.9.x project can still need the command. The stated rule is the comment above `_OWNER_MOVES` in `upgrade.py`: "Remove an entry once all supported source releases already use its new path." The latest tag is v0.10.0. Removal therefore waits until neither v0.8 nor v0.9 is a supported source, which today they are.

## Proposal

After the Maintainer confirms that no supported source release remains that could have the file at the old path (nothing else qualifies; the replacement guide row and report message below cover any project that does):

1. Before any deletion the plan lists each line against its other callers. `--record-move`, the `_OwnerMove` table and its `architecture-review` entry stay, and so do the shared dispatch tuples (lines about 5684, 5722, 5873, 5953) apart from the flag's own member. Then remove the flag, its parser option, its refusal and report text, the `_DOCPLAN_*` constants and the `documentation-plan` table entry. Keep the merge base logic that keys the saved base on the new path; that is not part of the flag and 0.9 upgrades still need it. The plan must trace that boundary line by line, since the comment at about line 4643 ties them.
2. Remove the UPGRADE.md section and make the v0.8 and v0.9 rows say such a project upgrades first to the last release that has the command, naming a tag that exists. An unknown-option error cannot name a tag by itself, so the plan adds a short message for the removed flag naming that tag, and a test of that message.
3. Remove the dedicated test file and the flag's cases in `test_upgrade.py`. Under the testing rule the tests of a removed behavior go with it; the plan names each removed test and what it covered.
4. Add a CHANGELOG entry under Removed. The 0.8.1 entry stays as history.
5. Run the installer's own guard that the lockfile keys and fidelity manifest still match.

**What could go wrong.** A project still on an older release with the file at the old place would meet an unknown option; the message in step 2 prevents that. A deleted branch could take shared refusal logic with it; Security Review checks each deleted line against its other callers.

**Cost to keep:** this removes about 735 test lines, one guide section and the flag's code from `upgrade.py`, which is the point.

## Rationale

A migration step for a release that is no longer a supported starting version is continuing burden on a protected surface. Removal follows the board rule that deferral does not erase the obligation.

## Alternatives considered

- **Keep it.** Costs a protected surface and a test file; nothing stops its removal except the supported-source condition.
- **Keep the command, remove only the guide.** Leaves untested code behind a missing explanation.
- **Remove now.** Skips the window decision.

## Documentation / doctrine surface

`install/UPGRADE.md` (shipped), `CHANGELOG.md`, and the install and fidelity manifests if the installed set changes. No rule file changes. Routing per [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured by me: the search for the flag's name found it in `CHANGELOG.md`, `install/UPGRADE.md`, `install/_scaffold/upgrade.py`, `tests/test_upgrade.py`, `tests/test_upgrade_documentation_plan_moved.py` and archived plans. The line counts above come from that search and `wc -l`; I did not run anything. The plan will: re-search with the Python `ast` (not `grep -E`, which misbehaves on this Mac), run the affected upgrade tests through the graph runner, and run `verify_integrity`. A scientific result is not touched. The key check: an upgrade of a 0.9 fixture still reads its saved base at the new path, which a mistaken deletion of the base-keying code would break.

## Signals the change is wrong

- A real project turns up still at v0.8 after the removal.
- A 0.9-to-0.10 upgrade fixture fails after the removal.
- The ordinary review finds shared refusal code removed with the flag.

## Decisions the Maintainer must make

1. **The condition**: which release stops supporting v0.8 and v0.9 as starting versions? Until then this row cannot proceed; recommendation: move it to the release that drops them, not v0.11, unless you confirm no such adopter remains.
2. **The bridge release**: which existing tag does an older project upgrade through first? Needed for the UPGRADE.md edit.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `bf1293ff9`

**Tier**: heavy is fair: `install/_scaffold/upgrade.py` is a high-risk surface and the change deletes refusal and dispatch code.

I read the proposal, `install/UPGRADE.md`, the flag's code in `install/_scaffold/upgrade.py` and the board row. I ran no tools or tests; counts are from `wc -l` and a name search (21 matching lines in `upgrade.py`; the test file is 735 lines).

1. **The premise is too narrow; v0.9 projects may still need the flag.** The proposal ties removal to v0.8 leaving the window. But `install/UPGRADE.md` line 57 says the move "can apply after an earlier v0.9 upgrade too", and the `--init-lock` paragraph says a project with no lockfile keeps its file at the old path. A v0.9.x project that never made the move still needs the command. Satisfier: restate the condition as "no supported source release can have the file at the old path", and name the evidence.
2. **The window already has a rule.** `upgrade.py` carries the comment "Remove an entry once all supported source releases already use its new path" above `_OWNER_MOVES`. That, not an unwritten "two-release window", is the stated trigger, and the proposal cites neither. Satisfier: cite it and replace Decision 1.
3. **The shared machinery is not traced.** The flag shares code with `--record-move` (12 matches), the `_OwnerMove` table, which also holds `architecture-review`, and the dispatch tuples at lines 5684, 5722, 5873 and 5953. The proposal says only "about 21 places" and one comment at line 4643. Satisfier: the plan lists each deleted line against its other callers first; this proposal should say that `--record-move` and the architecture-review entry stay.
4. **The error for a stranded project.** "The plan makes the error say what to do" assumes an unknown-option error can name a tag. Satisfier: name the intended message and where it is tested, since an argparse error cannot do this unaided.
5. **Bridge release (Decision 2) is not blocking but the UPGRADE.md edit needs it.** The v0.8 row currently says "follow the workflow directly"; the change to "upgrade first through v0.x" must be a real, existing tag.

**Not checked:** which releases `upgrade.py` currently supports, every flag caller, and any v0.8 or v0.9 adopter still on the old path. The Security Review in the heavy tier must check that last item against the adopters' lockfiles.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

Finding 1: the premise does not hold. I read `install/UPGRADE.md` and the `--init-lock` paragraph: v0.9 starting versions are supported and can still need the command, so the proposal now says removal waits for neither v0.8 nor v0.9 being supported, and the board row's wording is the coordinator's to fix. Finding 2 accepted: the `_OWNER_MOVES` comment is cited and Decision 1 replaced. Finding 3 accepted: `--record-move`, the table and the architecture-review entry stay and the plan traces callers first. Finding 4 accepted: a purpose-written message and its test. Finding 5 accepted: the tag must exist.

## Maintainer correction -- 2026-12-07

The Maintainer, verbatim: "Read the upgrade guide: the last two versions are supported--therefore v0.8 will no longer be a direct upgrade path as of v0.11". Evidence: the table at the top of `install/UPGRADE.md` supports v0.8.x and v0.9.x directly to v0.10 and sends v0.7.x through the tagged v0.9.1 guide. So at v0.11 the supported starting versions are v0.9 and v0.10, and a v0.8 project goes through the tagged v0.10 guide first, where the flag still exists.

**Answered, no longer open:** the two decisions above ("which release stops supporting v0.8 and v0.9" and "which existing tag older projects upgrade through") are settled by this: removal is in v0.11, and the bridge is the tagged v0.10 guide (the last v0.10 tag that exists when v0.11 is cut; the plan names it).

**The v0.9 and `--init-lock` case.** A v0.9 project that deferred the move, or one made with `--init-lock`, can still have `docs/DOCUMENTATION_PLAN.md` when it upgrades to v0.11, so the reviewer's point stands on its merits. The proposal handles it as it handles v0.7 and v0.8: the v0.11 guide has a row telling any project whose documentation plan is still at `docs/` to do the move under the tagged v0.10 guide first, and the v0.11 `upgrade --plan` report detects the old path and prints that same instruction instead of the five steps, with a test of that message. This keeps the command out of v0.11 and strands no one. It is not a Maintainer decision; it follows the rule already stated in `upgrade.py` ("remove an entry once all supported source releases already use its new path"), met by sending the stragglers to the release where the path is still handled.

**Decisions still asked of the Maintainer:** only to accept the proposal as amended: removal in v0.11 with the tagged-v0.10 bridge for any project whose file is at the old path. (Superseded by the next note: no Security Review remains.)

## Maintainer correction -- 2026-12-07 (tier)

The Maintainer, verbatim: "Removing the upgrade flag doesn't trigger a heavy review. Removing something that other security tools aren't based on is not a security risk". Only the Maintainer lowers a tier, and this lowers it. The proposal is now **light**: the Review rules make light the default, say a light proposal gets no plan "however wide the work", and say to take the lighter lane when in doubt; nothing here adds a place where outside input meets the system, and the one-review standard lane would add a plan this removal does not need. It takes no Security Review at any stage.

What changes: wherever the proposal says "the plan", read "the implementing change", which carries the line-by-line list of the flag's callers in its commit body. Nothing now checks adopters' lockfiles for the `docs/` case. The safeguard for that case is the replacement guide row and the upgrade report message with its test (see the earlier note), which route such a project to the tagged v0.10 guide; no lockfile audit is claimed. The Decisions still asked are unchanged: accept the proposal as amended.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Use the standard verification and validation split; accept 4, 5 and 8"

This settles:

- The proposal is accepted at its proposed tier (light), as it now stands: removal of `upgrade --documentation-plan-moved` in v0.11, with the tagged v0.10 guide as the bridge for any project whose documentation plan is still at `docs/`.
- In the coordinator's numbered list, this is item 8.
- The first clause of the quote answers the validation guide's vocabulary question, not this one.

## Closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Removal committed at b218efc09; this closes the test follow-up. The graph run of `tests/test_upgrade.py` at that commit failed `test_plan_lists_files_holding_the_old_plan_path` and `test_a_deleted_tracked_path_is_absent_not_skipped`. Both tested the report scan that the removal deleted (the report now prints one bridge line naming v0.10.1, which two tests added in b218efc09 cover), so 47d78667e deletes them and `_link_or_skip`, which had no other caller. Graph run, `-n 2`, recorded: `tests/test_upgrade.py` and `tests/test_upgrade_record_move_architecture.py`, 204 items passed, 0 failed. Not run: the rest of the roster; `CHANGELOG.md` is listed as unguarded by the graph. The two broken-path flags in this file are resolved with a `claim-check-allow` line for the renamed test file's old name.
