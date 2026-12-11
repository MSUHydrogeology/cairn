# Keeping the planning board

<!-- promises: Defines the board's rows, ordering, status, waits and completion rules and the checks required when editing it. -->

`dev/PLANNING.md` lists the work left, in order, and points to where each item's record lives. It is a work list, not a notebook.

## Using the board

- **One line or one table row per item:** the item, its next step, and its record (a plan, a proposal, an issue or a measurement file). Evidence, measurements, history and quotes go in the record, never on the board.
- **Order:** the current release's items in one step-ordered table (`| Step | Item | Next | Record |`) in the order they will be done (never hard-code version names in tools); then later releases; then deferred items, each with the trigger that brings it back.
- **Size:** keep the board under 2,000 words.
- **Editing:** claim it, edit by exact replacement, run `python dev/tools/claim_check.py` and `python dev/tools/board.py`, and commit by path.
- **Waits:** a next move only the Maintainer can make is its own bullet under "Waiting on you", starting `**Waiting on Maintainer**: `. `python dev/tools/board.py --maintainer` reads only that line. A wait matched to a row parks that row; unmatched waits are shown as notices.
- **Reading another release:** `python dev/tools/board.py --roadmap --release NAME` prints one section as a read-only list; no row there is a drain move.
- **Status, where a row needs one:** `queued`, `active`, `blocked` (name what it waits on), `deferred` (name its trigger), `partial`, or `done`.
- **Completing and removing:** remove a completed row and add it to the count above the table; the changelog and `dev/plans/archive/` keep the history. An archived plan stays until a later release tag removes it, unless a live document still names it. Each leftover from a plan is fixed, rejected, a one- or two-line row here, or an issue. A deferral needs the Maintainer's word in its record.
- **Security residuals** live in the [security strategy's register](../strategy/2026-08-05-codex-security-strategy.md#live-residual-register).

## Working rules not stated elsewhere

- **Branch.** Work on the development branch of the version in progress (`X.Y-dev`); `master` holds the release. Implementation may run on its own branch in a worktree and is merged into that branch locally once its plan is done and its author has answered the code review. A push follows the rule in `dev/agent_collaboration.md` > "Ordered remote actions".
- **Claims.** Claim a file before editing it (`python dev/tools/intent.py claim --files <paths> --action "<what>"`). Subagents in one session share one claim identity, so check `git diff` before each commit. A claim stops counting as active 7 days after it was made (`CLAIM_EXPIRY_DAYS`, `dev/tools/_intent/record_io.py`). Only the implementer's claim, taken after acceptance, adds `--until-archived <that document path>`; it then stays open until the commit that archives the document. An author's or reviewer's claim does not, and neither does an ordinary claim.

## The Maintainer's standing directions

- Science projects come first; fix what ships before building anything new.
- Windows is an equal partner with macOS and Linux; shipped tools support Python 3.12, and Cairn's certifying runs use 3.13.
- Ship good scientific code, not perfect; simplify any procedure that gets in the way.
- Quick iteration makes better software: long development times hide bugs too, and most bugs come from features left half-built, which then need a point release. Finish a feature end to end before polishing its checks (Maintainer, 2026-12-02).
- A release of defects alone takes a point number; v0.9 is a tightening release, defects first.
- Every run of finished code goes through the graph runner, so its results are recorded; plain pytest is for checks during an edit (Maintainer, 2026-12-02). A run over ten files still shows host, file count and time first.
- Cairn becomes part of the project it is installed in; an upgrade carries any change of place.
- A meter that does not work as designed is a defect in the release being cut.
- Linux is first-class for working with Cairn; its release procedure need not be.
- Issues close when their development is complete, as part of the plan that completes them.
