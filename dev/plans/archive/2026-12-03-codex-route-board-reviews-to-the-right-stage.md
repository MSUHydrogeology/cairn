# Plan: Route review advice to the required stage

**Source proposal**: dev/proposals/archive/2026-12-03-codex-route-board-reviews-to-the-right-stage.md
**Status**: archived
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

Extend the existing public `board.py --next` fixture in `tests/test_board.py`. Show the accepted heavy route to plan author, ordinary plan review, Security Review and then implementation. Check both the explicit Plan Security Review heading and the existing ordinary heading with a security tier. Use fixture variants for an explicit proposal Security Review obligation, a missing or duplicate required review, conflicting Decisions, an ambiguous source join and the heavy no-plan stop. Include light and standard controls and byte parity.

## Plan review -- Codex (Reviewer) -- 2026-12-03

The plan needs one verification correction before implementation. I read the committed plan and accepted proposal, the review rule, the board's review and source-join paths, and the public fixture. I searched the active artifacts for review headings and searched the tools for existing review readers; the board reader and its installed twin are the relevant reuse. I did not run tests.

**Finding:** The checks do not name the conflicting-Decision and ambiguous-source-join stops that the accepted proposal preserves, or an explicit proposal Security Review obligation on a heavy plan route. `dev/tools/board.py:405-433` and `:458-484` check those obligations and joins on different paths, so the positive route and generic missing-evidence checks alone do not establish that both paths retain them. Add public `--next` cases for conflicting Decisions, ambiguous joins, and a declared proposal Security Review that is missing or present. Also exercise the existing `Plan review --` security form alongside `Plan Security Review --`: `_next_review_state` at `dev/tools/board.py:192-206` already accepts the former, and the plan promises to preserve existing forms.

**Foundations**:

1. **What already exists?** The board has a shared review-state reader and obligation parser; its installed twin must remain in parity. The existing `tests/test_board.py` fixture exercises the public route.
2. **Is the arc complete?** The plan names both tool copies and the live heading repair. The verification cases above are needed to show the accepted evidence stops survive both routes.
3. **Is there a simpler set of changes?** Reusing the existing parsers and route fixture is the smallest approach I found; I found no separate review-routing implementation to reuse.

I did not assess implementation behavior because it has not been written. The plan's no-plan stop keeps the accepted boundary; it does not authorize implementation of heavy work without a plan.

## Code review -- Codex (Reviewer) -- 2026-12-03

The implementation does not yet route accepted heavy work to plan writing. I read commit `65c3cc28`, the accepted proposal, both board copies and the changed public tests. I did not run tests. The implementation commit reports six focused board tests passed and installed-copy parity; it does not name the interpreter.

**Finding:** `dev/tools/board.py:448-450` stops every accepted heavy proposal that has no linked plan. This includes a proposal declaring `Plan review: required(Internal + Internal Security Review)`, for which the accepted proposal and this plan require a plan-author recommendation. The new tests begin the heavy route with a plan already present; `tests/test_board.py:236-241` checks only the no-plan stop and does not exercise a declared plan obligation. Check the source proposal's plan-review obligation and route the declared heavy plan case to the plan author while retaining the stop for missing or conflicting obligations. Add public `--next` cases for the positive route and the missing or conflicting obligation, and mirror the fix in the installed copy.

**Foundations**:

1. **What already exists?** `_required_reviews` parses plan-review obligations and the board already routes standard accepted proposals to a plan author.
2. **Is the arc complete?** The missing accepted-proposal route prevents the first step of the promised heavy workflow. The joined-plan route and installed twin are present.
3. **Is there a simpler set of changes?** Reuse the existing obligation parser and route; I found no separate review-routing implementation to reuse.

I checked the changed tests against the previous versions: they add cases without removing existing checks. I did not independently execute the board or verify other platforms. The reported focused checks do not establish the missing accepted-proposal route.

## Implementation closeout -- Codex -- 2026-12-03

The code-review finding was resolved in `1c7da9b7`. Eight focused public routing cases passed on Python 3.12.9. The related joined graph files passed on macOS and Linux with Python 3.13.13 and Windows with Python 3.13.17. Both installed board copies match. The unrelated stock-upgrade fixture failure is tracked in its own plan.

## Plan costs

Saved Meter report age 1466 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
