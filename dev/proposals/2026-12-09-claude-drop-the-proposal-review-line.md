# Drop the proposal `**Review**:` line

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`

## Decision summary

Remove the `**Review**:` header line from both proposal templates, and make the board stop reading it, because every proposal gets one usual review and a heavy tier's one Security Review is always held at the plan stage.

## Context

The Maintainer, 2026-12-09, verbatim: "Is a "heavy proposal with no plan" even really a thing?", "That feels like a contradiction in terms" and "Seems like we just drop the Review line entirely, right? I agree with the others".

Light has no plan; standard and heavy always have one (`dev/agent_collaboration.md`, line 24, "when standard/heavy triage requires one; light has no plan"; and the board test `test_next_keeps_heavy_work_without_plan_stopped`). So the clause "or on the proposal when no plan follows" never applies, and the line's only other value, `usual`, is the same for every proposal. The line records nothing the tier and the plan's `**Plan review**:` line do not. One proposal has already needed a scribe's correction because the line and the tier disagreed (2026-12-08 shared helpers).

## Proposal

* Drop `**Review**:` from `dev/proposals/_template.md` and `templates/core/dev/proposals/_template.md`.
* Drop "or on the proposal when no plan follows" from `dev/agent_collaboration.md` (line 274), its twin `templates/core/dev/agent_collaboration.md`, and "only when no plan follows" from `docs/methodology/dual-review.md` (line 22).
* `dev/tools/board.py` and its twin `templates/skills/_lib/board.py` stop reading the line: no `Review` column, no `review` key in `--json`, and a proposal needs one `Review --` section, and only that heading counts as the review (a `Security Review --` section never stands in for it). A proposal that still carries the line or a Security Review section, active or archived, never breaks the board; extra review sections no longer stop it. `docs/build-a-board-view.md`, the two session-start skill texts and `docs/methodology/session-routines.md` lose their mention of the line. `tests/test_board.py` is updated, with tests that a legacy line plus a Security Review section still routes at `awaiting-review`, `accepted` and plan routing, and that a proposal with only a `Security Review --` section still routes to the reviewer.
* Left alone: the "Security Review trigger" sentence in the template's triage slot. It names what makes a change heavy, which still matters at the plan stage. Existing proposals keep their lines; none is edited. The two shipped examples (`examples/minimal/dev/proposals/archive/0001-add-name-argument.md` and `examples/scientific-minimal/dev/proposals/archive/0001-add-mass-balance-invariant-test.md`) have the line removed, so they match the new template.

Cost: this change removes about 40 lines net. The one adopter-visible break is the removed `review` JSON key, for a consumer of `board.py --json` that read it (the `cairn-board/1` schema name is unchanged).

## Rationale

A line that is always `usual`, or that contradicts the tier, is a place to make mistakes and nothing else.

## Alternatives considered

Keep the line and fix the wording: leaves a field with one real value. Do nothing: the wrong clause stays in the rules.

## Documentation / doctrine surface

`dev/agent_collaboration.md` and its template twin, `docs/methodology/dual-review.md`, both proposal templates, `docs/build-a-board-view.md`, `docs/methodology/session-routines.md`, the two session-start skill texts, and the two shipped examples. The board no longer routes a Security Review on a proposal; one the Maintainer asks for is asked for in chat, as the Review rules already allow. Prose edits are exact replacements. Does any rule weaken or disappear? The heavy tier's Security Review at the plan stage is unchanged; only a clause that could not apply is removed.

## Evidence / verification plan

The edits were undone before review (`2db9ee60f`), so nothing here is measured on the current tree. When the edits are redone after the Decision, rerun `tests/test_board.py` and the twin-sync check and say so at closeout. Not run: the full suite.

## Signals the change is wrong

A heavy proposal that really has no plan, or a consumer of `board.py --json` that depended on `review`.

## Scope delta

**Scope delta**: preserved


## Review -- Claude Sonnet 5.5 (Developer, proposal reviewer) -- 2026-12-09

**Tier**: usual

Read at `2db9ee60f`. I read the proposal and the undone edits in `62303d7de` (board.py, its twin, tests, prose). I ran nothing; the author's 60-test result is for the tree before the undo and I did not repeat it. Findings only.

The idea holds. The `**Review**:` line is `usual` for every proposal, and the one proposal-stage Security Review it could route is already barred by the tier rule, which puts that review at the plan stage. The board change is small and I found no other reader of the field in `dev/tools/` or `templates/skills/` besides the two `board.py` twins (the two copies are byte-identical in `62303d7de`).

**[R1] Line 274 does not say what the Context cites it for.** The Context says "standard and heavy always have one (`dev/agent_collaboration.md`, line 274)". Line 274 is the tier sentence and says nothing about plans being required. The support is line 24 ("when standard/heavy triage requires one; light has no plan") and the board test `test_next_keeps_heavy_work_without_plan_stopped`, which shows an accepted heavy proposal with no plan stops rather than getting a proposal-stage Security Review. Closes it: cite line 24 and that test in place of "line 274" in the Context.

**[R2] `_proposal_reviewed` is looser than the code it replaces.** It returns true for any `Review --` or `Security Review --` heading. A proposal that has only a Security Review section and no ordinary review now counts as reviewed; the old code required the ordinary review (`if not ordinary`) first. No such proposal exists in the tree that I found, but the board is the guard that sends a reviewer. Closes it: match the `Review --` heading only (a legacy Security Review section never stands in for the ordinary one), and add a one-line test that a proposal with only a `Security Review --` section still routes to the reviewer.

**[R3] "Does any rule weaken or disappear?" is answered a little too flatly.** The author's pre-Decision option of writing `usual + Security Review` on the line, and the board sending a Security reviewer for it, both go away. The tier rule already sets the heavy Security Review at the plan stage, so no required check is lost. But a Maintainer-authorized Security Review on a proposal (the Review rules allow one) is no longer routed by the board. Closes it: add one sentence to the Documentation section saying the board does not route such a review and the Maintainer asks for it in chat, as the Review rules already allow.

**[R4] The tolerated-legacy test needs to cover the stop it removes.** The old `proposal review evidence conflicts` stop is deleted, so extra reviews are now silently accepted. That is intended, but the planned test covers only a legacy line and one Security section on a source proposal at plan routing. Closes it: the one test should also assert the same legacy proposal at stages `awaiting-review` and `accepted` (the two other places `_proposal_reviewed` is read), since the replaced code changed all three.

**[R5] Shipped examples still carry the line.** `examples/minimal/dev/proposals/archive/0001-add-name-argument.md` and `examples/scientific-minimal/dev/proposals/archive/0001-add-mass-balance-invariant-test.md` show `**Review**: usual`, and `docs/build-a-board-view.md` line 35 documents the `review` key. The proposal handles the doc line; "Existing proposals keep their lines" does not say whether the two adopter-facing examples do. Closes it: state that they are left alone as legacy-form examples, or edit them; either is fine, but pick one.

**[R6] Evidence covers the old tree.** "Done so far" reports tests that passed before the undo. Closes it: the implementer reruns `tests/test_board.py` and the twin-sync check after redoing the edits, and the closeout says so; the proposal's "Not run" line already lists them.

Foundations:

1. **Should this happen as framed?** Yes. A field with one real value, which has already disagreed with the tier once, is cost with no use. A lighter mechanism than keeping and rewording it does not exist.
2. **How does it fit the project?** It overlaps only the board and the tier rule; the second `board.py` twin and the three prose twins are named. Light is the right tier: no refusal, trust root or outside input is touched.
3. **Best alternative.** Keep the line, drop only the clause. That leaves a constant field and a board column; worse.
4. **What would show it wrong.** A real heavy proposal that must be Security-reviewed before it has a plan, or an adopter whose tooling reads `review` from `--json`. I found neither.

Does any rule weaken or disappear? No required check does. See R3 for the one routing option that does.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

All six accepted as ruled by the coordinator. R1: the Context cites line 24 and the heavy-without-plan board test. R2: only `Review --` headings count; a test covers a proposal with only a Security Review section. R3: a sentence in the doctrine surface says a further proposal Security Review is one the Maintainer asks for in chat. R4: the legacy-line test covers `awaiting-review`, `accepted` and plan routing, and the Proposal says extra review sections no longer stop the board. R5: both examples are edited to match. R6: the evidence line now says the checks are rerun after the edits are redone.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-09

**Tier**: light

**ACCEPTED** as revised at `144e41a7f`. The edits return from `62303d7de` with the Response's changes (R2, R4, R5), and this proposal is their implementation record. The Maintainer's words, verbatim:

> "Yes, accept it as written. Thank you"

(Scribe's correction: this section was first written at `6684075e3` from the Maintainer's direction, "Seems like we just drop the Review line entirely, right? I agree with the others", which asked for the proposal and did not accept it. The edits at `43e33d7b0` were made before the Maintainer's acceptance above, which covers them as written.)

## Implementation verification -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

Implemented at `43e33d7b0`: the edits from `62303d7de`, plus R2 (only a `Review --` heading counts as the review), R4 (one test covers a legacy `**Review**:` line with an extra Security Review section at awaiting-decision, accepted and plan routing), a test that a Security Review section alone still routes to the reviewer, and R5 (the line removed from the two shipped examples). `claim_check.py` returned no flags on each prose file.

Checked directly: through `test_graph.py run --files` with `/Users/kendal30/conda_envs/cairn/bin/python`, nine files (`tests/test_board.py`, `tests/contract/test_board_closeout_warning.py`, `tests/test_skills_install.py`, `tests/test_upgrade_side_door_parity.py` and five more that the graph selected for these inputs): 157 passed. `test_upgrade_side_door_parity.py` and `test_skills_install.py` are the twin-sync checks. The graph refused the full set of 23 selected files at its limit of 10 and had no Maintainer approval to raise it, so 14 selected files were not run. The run could not record its results ("the test graph store has a writer lock"), so the graph shows these files as not green.

## Archive verification — Codex (Implementation) — 2026-12-10

I read the saved Mac graph with Python 3.13.13. All four named board and install checks above are now green with zero skips. The installed board and its shipped source are byte-identical. This archive moves the proposal record and leaves release certification to its existing checks.
