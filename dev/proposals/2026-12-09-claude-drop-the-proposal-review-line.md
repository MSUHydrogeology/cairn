# Drop the proposal `**Review**:` line

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`

## Decision summary

Remove the `**Review**:` header line from both proposal templates, and make the board stop reading it, because every proposal gets one usual review and a heavy tier's one Security Review is always held at the plan stage.

## Context

The Maintainer, 2026-12-09, verbatim: "Is a "heavy proposal with no plan" even really a thing?", "That feels like a contradiction in terms" and "Seems like we just drop the Review line entirely, right? I agree with the others".

Light has no plan; standard and heavy always have one (`dev/agent_collaboration.md`, line 274). So the clause "or on the proposal when no plan follows" never applies, and the line's only other value, `usual`, is the same for every proposal. The line records nothing the tier and the plan's `**Plan review**:` line do not. One proposal has already needed a scribe's correction because the line and the tier disagreed (2026-12-08 shared helpers).

## Proposal

* Drop `**Review**:` from `dev/proposals/_template.md` and `templates/core/dev/proposals/_template.md`.
* Drop "or on the proposal when no plan follows" from `dev/agent_collaboration.md` (line 274), its twin `templates/core/dev/agent_collaboration.md`, and "only when no plan follows" from `docs/methodology/dual-review.md` (line 22).
* `dev/tools/board.py` and its twin `templates/skills/_lib/board.py` stop reading the line: no `Review` column, no `review` key in `--json`, and a proposal needs exactly one review section and no proposal-stage Security Review. A proposal that still carries the line, or a Security Review section, active or archived, is read as before and never breaks the board. `docs/build-a-board-view.md`, the two session-start skill texts and `docs/methodology/session-routines.md` lose their mention of the line. `tests/test_board.py` is updated, with one test that a legacy line and section still route.
* Left alone: the "Security Review trigger" sentence in the template's triage slot. It names what makes a change heavy, which still matters at the plan stage. Existing proposals keep their lines; none is edited.

Cost: this change removes about 40 lines net. The one adopter-visible break is the removed `review` JSON key, for a consumer of `board.py --json` that read it (the `cairn-board/1` schema name is unchanged).

## Rationale

A line that is always `usual`, or that contradicts the tier, is a place to make mistakes and nothing else.

## Alternatives considered

Keep the line and fix the wording: leaves a field with one real value. Do nothing: the wrong clause stays in the rules.

## Documentation / doctrine surface

`dev/agent_collaboration.md` and its template twin, `docs/methodology/dual-review.md`, both proposal templates, `docs/build-a-board-view.md`, `docs/methodology/session-routines.md`, and the two session-start skill texts. Prose edits are exact replacements. Does any rule weaken or disappear? The heavy tier's Security Review at the plan stage is unchanged; only a clause that could not apply is removed.

## Evidence / verification plan

Done so far: `tests/test_board.py` and `tests/test_replacement_tools.py` pass (60 tests); `python tests/check_cairn.py` reports no issues. Not run: the full suite, and the installed-template (twin) sync checks.

## Signals the change is wrong

A heavy proposal that really has no plan, or a consumer of `board.py --json` that depended on `review`.

## Scope delta

**Scope delta**: preserved
