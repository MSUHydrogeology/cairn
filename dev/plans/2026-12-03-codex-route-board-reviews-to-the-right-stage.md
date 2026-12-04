# Plan: Route review advice to the required stage

**Source proposal**: dev/proposals/archive/2026-12-03-codex-route-board-reviews-to-the-right-stage.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/planning-board.md, dev/rules/working-agreements.md

## Build summary

Help the board recommend plan writing and Security Review at the stage the existing rule assigns.

## What exists

Both accepted-proposal routing and joined plan routing currently expect proposal Security Review for heavy work. The plan recognizer also misses the explicit Plan Security Review heading. The architecture move already has an ordinary review recorded under a legacy heading.

## The work

- In `dev/tools/board.py`, share the heavy-stage rule across accepted proposal and plan source handling. Check the recorded ordinary and explicit proposal obligations. Open heavy plan work only when its source declares a plan Security Review. For the active plan, require both plan reviews before implementation. Recognize the explicit Plan Security Review heading and preserve existing heading forms.
- Keep the advisory stop for heavy work without a plan. Keep stops for missing or conflicting Decisions, duplicate reviews, missing required evidence and ambiguous joins. Keep existing output shape and authority. Mirror the installed `templates/skills/_lib/board.py`.
- Normalize only the opening heading of the ordinary review in `dev/proposals/2026-12-01-claude-move-architecture-review-to-measurement.md`, preserving author, date and review content. No rule change.

## Scope check

Preserves the accepted proposal and its review response.

## Shown working

Extend the existing public `board.py --next` fixture in `tests/test_board.py`. Show the accepted heavy route to plan author, ordinary plan review, Security Review and then implementation. Check that missing or duplicate evidence and an unsupported heavy no-plan artifact still stop. Include light and standard controls and byte parity.
