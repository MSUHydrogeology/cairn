# Move the architecture review into `dev/measurement/`

**Author**: Claude (Developer)
**Status**: revising
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (the installer is a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle"

Proposed paths: `dev/measurement/architecture_review.md`

## Decision summary

Install the `architecture-review` module's rubric at `dev/measurement/architecture_review.md` instead of `dev/architecture_review.md`, and give existing installs an upgrade step for the move, copying the one the documentation plan used in 0.8.1.

## Context

The Maintainer (chat, 2026-12-01): "dev/architecture_review.md feels like it should be in measurements too", then "Go ahead with the short move proposal for architecture_review.md". The filled review is a dated record of a project's architecture, like the other files in `dev/measurement/`. The Consumer now treats it as a record, so the move is about where it belongs, not about the plan search.

## Proposal

1. **New installs.** The module's two destination entries in `install/_scaffold/config.py` and its row in `install/_scaffold/layout_catalog.py` name `dev/measurement/architecture_review.md`.
2. **Existing installs.** Reuse the documentation plan's pattern (`upgrade --documentation-plan-moved`): the upgrade report tells the owner to `git mv` the file, because it holds their own review, and a recording step moves the lock record. The upgrade never moves or overwrites the file itself, and never installs a second copy while the old one is present.
3. **Readers.** The module page, its template's own path cite, the release process's lens G link, and the tests that expect the old path (`tests/test_scaffold.py`, `tests/test_upgrade.py`, `tests/security/test_code_map.py`) follow the new path.
4. **Cairn's own tree.** Cairn moves its copy with the same step, as its first user.

## Rationale

One folder for dated records. The step copies a tested pattern instead of inventing one.

## Alternatives considered

- **Leave the file where it is.** The Consumer already treats it as a record, so nothing breaks either way.
- **Move only Cairn's copy.** That would leave Cairn's lock and the module disagreeing, and the next upgrade would reinstall the old path.

## Evidence / verification plan

A fresh install puts the rubric in `dev/measurement/`. An upgrade of an install with an edited old copy reports the move and installs no second copy; after the owner's `git mv` and the recording step, `verify_integrity.py` is clean. The Security Review asks whether the new step can be made to move, overwrite or follow a link to a file it should not.

## Scope delta

None. Tier: heavy, because this changes what the installer does for existing installs. Only the Maintainer may lower it.

## Review 1 (Claude, Reviewer, 2026-12-01)

**Verdict: REVISE.** The move is wanted and cheap to describe, but the proposal copies a pattern built for a default-on file onto an opt-in module without saying what changes, and its list of edits is incomplete. I read the tree at `3dc38efb`. I ran no tests and no test graph (Maintainer order: none until ship); every claim below is from reading code and files.

**Role:** Reviewer, usual review. This is not the Security Review the header asks for. It lists the questions that review should take (finding 6).

**1. Count of edits is wrong (Consistency, Claims).** The proposal says "two destination entries in `config.py`". There are three places in `install/_scaffold/config.py` that name the file: the install spec at line 1502, `_MODULE_SUPERSEDES` at line 1559, and the discovery row at line 1661. Line 1559 is a different thing: it lists a *pre-module local file* that an adopter may already have, so the adopt-module advisory fires when one is found. Do not blindly retarget it. Satisfier: state in the proposal which of the three move and which stay. My reading is that 1559 should list both the old and the new path, because an adopter's own hand-made file may sit at either. `tests/test_upgrade.py` (about lines 2474-2490) pins the advisory for the old path and must keep a positive case.

**2. The 0.8.1 pattern assumes a default-on file (Design completeness).** `_cmd_documentation_plan_moved` (`install/_scaffold/upgrade.py` 4953-5043) refuses unless the lock holds exactly one record for the file. A default-on file is always in the lock. `architecture-review` is opt-in, so most installs have no record and some have the file by adoption only. Satisfier: add one line each for (a) module not installed: the report says nothing and the new step is not offered; (b) module installed and the file at the old path: report the move; (c) file never installed, only adopted by hand (kept destination, no record): say what happens.

**3. "Never installs a second copy" has no mechanism (Fail-closed).** The proposal states the outcome but not how. For the documentation plan the layout catalog row (`install/_scaffold/layout_catalog.py` line 68) carries both the old and new path, and the plan-moved report is gated on the lock record still showing the old path (`_documentation_plan_move_lines`, 5050-5061). The architecture row (line 33) is a single-path row today. Satisfier: say that the row gets the old and new path as the documentation row does, and name the test that fails if an existing install's `--plan` proposes the new path while the old file is present.

**4. Near-copy and removal burden (Consistency, "least continuing burden").** The proposal copies a flag-specific command (`--documentation-plan-moved`, constants `_DOCPLAN_*`, own tests, own text in `install/UPGRADE.md`). A second near-copy for one more file is the "accidental near-copy" the review sweep tells reviewers to flag. `dev/PLANNING.md` line 72 already carries the removal of the first flag. Satisfier, pick one and write it: (a) generalize the command to take the move from a small table of moved files, so the next move costs one row, or (b) keep two flags and add the second flag's removal to `dev/PLANNING.md` next to line 72. The proposal names no flag and no removal. (a) is my recommendation; it also shortens the removal job.

**5. Reader list is incomplete (Drift).** Beyond the files the proposal names, the old path is also in: `install/_scaffold/config.py` (above); `docs/templates.md` line 171 area and `templates/modules/team-gated/architecture-review.md` (lines 10 and 22, named only as "the module page"); `dev/modules/consumer.md` line 31 (the Consumer's record list names `dev/architecture_review.md` — it should name `dev/measurement/`, which it already covers, so delete the extra name); `dev/.cairn/claim-check-allow.json` (lines 26 and 304); `dev/.cairn/cairn-lock.yml` (line 116 plus `base_cache`, line 114, which also holds the old path); `install/UPGRADE.md` (a new move needs its steps there); `CHANGELOG.md` (the old entry at line 362 is history, but the move needs its own entry). `tests/test_scaffold.py` (lines 486-490) and `tests/security/test_code_map.py` (385) are named; `tests/test_upgrade.py` also has the lines named above. Satisfier: replace item 3 with this list or say "every file `git grep architecture_review` finds outside archives, per the list above".

**6. Questions for the Security Review (heavy tier).** (a) The new step writes the lock only (as the documentation step does) and moves nothing: confirm, and confirm it refuses a link, folder or special file at either path, as the documentation step's refusals M7-M9 do, using the same helpers rather than new ones. (b) Which of the proposed refusals are new, and for each: who controls the input, what harm, how it fits the threat model (`Review rules`, upgrade-path refusals). (c) `base_cache` must be updated with the record, or a later `--plan` reads a base for a path the lock no longer names. (d) A kept-destination advisory for a hand-made file at the new path must still fire and never overwrite.

**7. Cairn's own tree (Placement).** Item 4 says Cairn moves "with the same step, as its first user." Say the order: `git mv`, update `claim-check-allow.json` and the Consumer line, run the recording step, run `verify_integrity.py`, commit once. Say also that Cairn's copy is a filled review (it is hash-recorded as edited, `cairn-lock.yml` line 117), so the move must not change its bytes.

**What I checked and found sound:** the tier. Heavy is right because the change alters what the installer does for existing installs. The Context claim that the Consumer treats the file as a record is consistent with `dev/modules/consumer.md` line 31. Not verified: that the 0.8.1 step's refusals suit this file unchanged; the proposal should say which it reuses unchanged.

**Scope delta:** none found.

## Second-opinion review -- Claude Opus 5.5 (Reviewer) -- 2026-12-03

**Verdict**: REVISE; I agree with Review 1's seven findings. The Maintainer asked for this second pass on 2026-12-03 ("They have one review, but I want your second opinion").

**Elapsed**: about 5 minutes of a 45-minute pass over ten proposals. **Tokens**: unknown.

**Coverage**: I read the proposal and Review 1 at `f5d4a42e7`, v0.10 step 0 in `dev/PLANNING.md`, and checked that LHM and modflow_tools each have `dev/architecture_review.md` and lock records naming `architecture-review`. Not checked: the upgrade code itself; no tests run.

1. **Both adopters have the module installed**, so the upgrade step is needed and cannot be skipped. Review 1's case (b), module installed with the file at the old path, is the common case.
2. **Tie the moved-files table to the two-release upgrade rule.** Review 1's finding 4(a), a small table of moved files, is the better choice. v0.10 step 0 (accepted) limits direct upgrades to the two previous minor releases, so each table entry can expire after two minor releases. Satisfier: add "each entry is removed two minor releases after the move", which also retires `--documentation-plan-moved` without a separate board line.
3. **Placement.** The move does not depend on step 3's strategy note. It belongs with step 2's file moves, after the citation cleanup, so it lands under the same rules as the `release/` move.
