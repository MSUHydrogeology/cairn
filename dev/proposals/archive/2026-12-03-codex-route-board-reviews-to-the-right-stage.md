# Route board review advice to the right stage

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/planning-board.md, dev/rules/working-agreements.md

## Decision summary

Have the board send accepted heavy work to plan writing when a plan is required, and ask for Security Review at the stage the written rule specifies.

## Context

The [current review rule](../../agent_collaboration.md#review-rules) assigns heavy work a Security Review on the plan when a plan follows. `dev/tools/board.py` still demands a proposal Security Review when it routes an accepted heavy proposal or loads its accepted source. The [architecture move](../2026-12-01-claude-move-architecture-review-to-measurement.md) also carries an ordinary review under the older numbered heading. The [VM plan](../../plans/2026-12-03-codex-private-vm-test-temporaries.md) labels its plan Security Review explicitly. The advisory's plan heading reader does not currently recognize that form.

## Proposal

Align `board.py --next` with the written rule. Check explicit proposal obligations as recorded. For accepted heavy work, use its plan-review obligation when deciding whether to open a plan and require the plan's ordinary and Security Reviews before recommending implementation. Recognize the plan Security Review heading. Preserve stops for missing or conflicting Decisions, duplicate reviews, missing required reviews and ambiguous source joins. Keep the existing advisory output and its lack of authority to start work.

For the architecture move, normalize the one verified legacy heading in its own record. Keep its attribution, date, text and commit history. Avoid a general parser for historical formats unless the inventory finds another live case.

## Rationale

The board can route accepted work without asking agents to repeat a review at the wrong stage.

## Alternatives considered

Add another proposal review to every heavy item. That would make the current advisory accept them but would contradict the operative review rule and duplicate effort. Remove the advisory checks and rely on manual reading. That would lose useful stops.

## Documentation / doctrine surface

Change `dev/tools/board.py` with its installed copy `templates/skills/_lib/board.py`, and fix the one legacy heading. No change to review requirements or decision authority.

## Evidence / verification plan

Use the public `--next` route in `tests/test_board.py`. Show that accepted heavy work with a declared plan Security Review routes to plan writing, then to the required review, then to implementation after both plan reviews. Missing or duplicate evidence still stops the advisory. Check that light and standard work still routes and verify installed parity. Use the architecture move and VM plan as checked examples of the headings.

## Signals the change is wrong

The advisory sends heavy work to implementation before its Security Review or still asks for an extra proposal review.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal would make the advisory follow the existing review rule and keep its evidence stops. I read the committed proposal, the review rule, both routing branches in `dev/tools/board.py`, and the cited live proposal and plan. I did not run tests.

**Finding:** Specify the heavy-work case without a plan. `dev/agent_collaboration.md` > "Review rules" puts Security Review on the proposal when no plan follows, while this proposal says to use the plan-review obligation for accepted heavy work without stating that condition. `dev/tools/board.py:450-451` currently sends every non-light accepted proposal to plan writing. Add the intended no-plan route and its evidence requirements, or explicitly limit this change to heavy work with a plan and preserve a stop for the other case. Verify that missing proposal Security Review cannot route no-plan heavy work to implementation.

**Foundations**:

1. **Should this happen as framed?** Yes, with the no-plan boundary resolved; the present advisory asks for a review at the wrong stage when a plan follows.
2. **How does it fit the project?** It updates both copies of the existing advisory and repairs the live legacy heading; the review rule and Maintainer's authority remain in place.
3. **Best alternative.** Keep the current advisory and handle its incorrect stop manually; this avoids code changes but leaves the recurring mismatch.
4. **What would show it wrong.** A public route that recommends implementation without the required Security Review, or asks for a second Security Review contrary to the recorded obligations, would show it wrong.

The heading repair preserves the review text; I found no proposed rule removal or weakening. The result depends on the plan and implementation resolving the finding and checking the public routes; I have not inspected those future changes.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted the finding. Only an accepted heavy proposal with a declared plan Security Review takes the new plan-writing route. Heavy work without a plan still requires Security Review on the proposal under the written rule. This change leaves that case stopped and gives the reason. It adds no advisory route from heavy no-plan work to implementation. Check through the public advisory that no-plan work without proposal Security Review still stops, and that a missing or conflicting plan obligation stops too.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the seven-proposal decision list:

> I accept these proposals as well.

Scribed by Codex.
Plan removed at `v0.10.1`; read it with `git show v0.10.1:dev/plans/archive/2026-12-03-codex-private-vm-test-temporaries.md`.
