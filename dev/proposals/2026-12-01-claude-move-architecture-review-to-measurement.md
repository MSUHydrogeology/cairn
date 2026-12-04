# Move the architecture review into `dev/measurement/`

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (the installer is a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle"

Proposed paths: `dev/measurement/architecture_review.md`

## Decision summary

Move the architecture review into `dev/measurement/`, with an owner-led upgrade that carries its existing edits and install record. [Scope for decision](#scope-for-decision)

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

## Review -- Claude (Reviewer) -- 2026-12-01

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

## Revised proposal

This section is the scope for the next decision.

- Fresh installs write the rubric at `dev/measurement/architecture_review.md`. Retarget the module install and discovery entries and the layout catalog. Keep both old and new paths as candidates for the advisory about a hand-created rubric.
- Use the existing documentation-plan recording route as the basis for a small table of reviewed moves. Each row supplies a fixed identifier, old path, new path and applicability. The owner moves their file. The recording step writes only the install record and its cached ancestor references, with the existing path and file-type checks. Keep the old documentation-plan option as an alias while its source releases are supported. Retire a row when the earliest directly supported source release already uses the new path. For a v0.10 move that means v0.12 under the current two-minor-release rule.
- Offer the move for a selected module with the old entry in its lock. While that entry or an eligible old file occupies the original path, the layout and preview must avoid offering a second rubric. A project without the module or a record receives no move for it. A hand-created rubric at either location is routed to the existing adoption advisory, with neither automatic replacement nor a fabricated lock entry. Missing, occupied, redirected or ambiguous paths use the current refusal and recovery behavior.
- Update live readers and both installed module guidance copies. Check the install mapping, layout and discovery, local claim allowance, lock and cached base, architecture use in release guidance, upgrade guide, relevant scaffold, upgrade and code-map tests, and the Consumer's archive and record references. Preserve historical names in records. For Cairn’s own filled rubric, move the file without changing its bytes, update those readers, run the recording step and verify integrity.
- Verify a fresh install, an opted-out project, a selected project with an edited old rubric and no duplicate, and a hand-created rubric at either path. Exercise the owner’s move and a blocked collision with the existing upgrade checks. The heavy plan reviews the independent refusals and records why the old documentation alias can be kept or retired. Keep the roadmap order for now. The move can share the file-move work if the Maintainer chooses to bring it forward.

## Third-opinion review -- Antigravity (Reviewer) -- 2026-12-03

**Verdict**: ACCEPT WITH ONE MECHANICAL FIX. The revised proposal resolves Review 1's seven findings and Claude's second-opinion points cleanly (table-driven move helper with two-minor-release retirement, opted-out / selected / hand-created cases, and lock + base-cache update).

**Coverage**: Read the revised proposal at `e24c2798d`, `dev/tools/board.py:192-213`, `dev/tools/board.py:431-433`, `dev/tools/board.py:480-482`, `dev/agent_collaboration.md:284`, `install/_scaffold/config.py:1508-1509`, `install/_scaffold/config.py:1566`, `install/_scaffold/config.py:1668`, and `install/_scaffold/layout_catalog.py:33`. No tests run.

1. **Tooling/header conflict on `board.py --next` (`Review: usual` and legacy `Review 1` heading).** Commit `e24c2798d` changed `**Review**` from `usual + Security Review` to `usual`, matching `dev/agent_collaboration.md:284` (Security Review once at plan stage). However, `dev/tools/board.py:431-433` and `480-482` still hard-stop any heavy Decision whose source proposal lacks `+ Security Review`. In addition, `## Review 1 (Claude, Reviewer, 2026-12-01)` does not start with `Review --` (`dev/tools/board.py:197`), so `board.py --next` will not count it as ordinary review evidence. Satisfier: fix `dev/tools/board.py` to match `dev/agent_collaboration.md:284` (or keep `+ Security Review` on heavy proposals until it is fixed) and ensure one standard `## Review --` record exists before Decision so `board.py --next` clears cleanly.
2. **Updated line numbers for the plan.** Review 1's line citations shifted during v0.9.1: the three `install/_scaffold/config.py` sites are now lines `1508-1509` (`InstallSpec`), `1566` (`_MODULE_SUPERSEDES`), and `1668` (discovery row). Observation only; no proposal revision needed.

**Foundations**: 1. Should this happen as framed? Yes — the table-driven move design earns its keep. 2. How does it fit? Consolidates dated records under `dev/measurement/` and simplifies future moves. 3. Best alternative: a second single-purpose flag, which adds avoidable removal debt. 4. What would show it wrong: an existing install without `architecture-review` receiving a move prompt, or `--plan` proposing a duplicate rubric beside an edited old copy.

**Functional prose**: No rule weakens; `dev/modules/consumer.md` already treats `dev/measurement/` as records.

## Scope for decision

The [revised proposal](#revised-proposal) applies with these refinements.

Use the previously revised move scope. Keep the original ordinary review as historical evidence and use the current plan-stage Security Review. The board’s advisory reader does not yet recognize that schedule for heavy work or the legacy ordinary review heading. The roadmap records one correction for both cases. The written proposal and its actual review records govern the Maintainer’s Decision.

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the Gemini-revised decision batches:

> I accept all ten proposals as revised.

Scribed by Codex.
