# Keeping the planning board

<!-- promises: Defines the board's rows, ordering, status, waits and completion rules and the checks required when editing it. -->

`dev/PLANNING.md` lists the work left, in order, and points to where each item's record lives. It is a work list, not a notebook.

## Using the board

- **One line or one table row per item:** the item, its next step, and its record (a plan, a proposal, an issue or a measurement file). Evidence, measurements, history and quotes go in the record, never on the board.
- **Order:** the current release's items in one step-ordered table (`| Step | Item | Next | Record |`) in the order they will be done (never hard-code version names in tools); then later releases; then deferred items, each with the trigger that brings it back.
- **Size:** keep the board under 2,000 words; check with `wc -w` before committing.
- **Editing:** no session owns the board. Claim it, edit by exact replacement, run `python dev/tools/claim_check.py` and `python dev/tools/board.py`, and commit by path; one commit for a batch the Maintainer asks for.
- **Waits:** a next move only the Maintainer can make is its own bullet under "Waiting on you", starting `**Waiting on Maintainer**: `. `python dev/tools/board.py --maintainer` reads only that line. A wait matched to a row parks that row; unmatched waits are surfaced as notices rather than blocking unrelated accepted work.
- **Status, where a row needs one:** `queued`, `active`, `blocked` (name what it waits on), `deferred` (name its trigger), `partial`, or `done`.
- **Completing and removing:** mark completed current-release rows `done` (strikethrough, status `done`, and archive links) so progress stays visible during the release, and remove completed and archived rows when cutting the next release. At a plan's disposition each leftover is fixed, rejected, a one- or two-line row here, or an issue. A deferral needs the Maintainer's word in its record.
- **Security residuals** live in the [security strategy's register](../strategy/2026-08-05-codex-security-strategy.md#live-residual-register); add a row when a trigger fires.
- **Onboarding:** keep it; session start reads it.

## Working rules not stated elsewhere

- **Branch.** Work on `0.9-dev`; `master` holds the release. Implementation may run on its own branch in a worktree and is merged into `0.9-dev` locally once its plan is done and its code review passed. A push or remote handoff cleanup requires a matching recorded Maintainer order; follow `dev/agent_collaboration.md` > "Ordered remote actions". Re-anchoring, merging into `master` and tagging remain the Maintainer's.
- **Claims.** Claim a file before editing it (`python dev/tools/intent.py claim --files <paths> --action "<what>"`). Subagents in one session share one claim identity, so check `git diff` before each commit.

## The Maintainer's standing directions

- Science projects come first; fix what ships before building anything new.
- Windows is an equal partner with macOS and Linux; shipped tools support Python 3.12, and Cairn's certifying runs use 3.13.
- Ship good scientific code, not perfect; simplify any procedure that gets in the way.
- A release of defects alone takes a point number; v0.9 is a tightening release, defects first.
- Run the fewest tests that show a change is right, once; the whole suite only at certification.
- Cairn becomes part of the project it is installed in; an upgrade carries any change of place.
- A meter that does not work as designed is a defect in the release being cut.
- Linux is first-class for working with Cairn; its release procedure need not be.
- Issues close when their development is complete, as part of the plan that completes them.
