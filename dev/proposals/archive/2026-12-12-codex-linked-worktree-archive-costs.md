# Recover plan costs when archiving from a linked worktree

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Custom session routines](../../rules/custom_session_routines.md)

## Decision summary

When only the verified main checkout is registered, archive from a linked checkout using costs Meter has already attributed to the main checkout. Missing costs stay unknown. Close the captured archive step after unrelated intervening commits when the original archive move was made by a single-parent commit and the final Git tip matches the tip captured at the start of close. [Planning board, Step 21](../../PLANNING.md)

## Context

The linked archive commits `040b7324b` and `a503f60be` recorded “checkout is not configured for Meter” and no measured costs. The direct-use linked checkout shares the main checkout's intent log, but Meter chooses a report by the exact configured checkout path. The main-checkout archive `e2301d3d9` recovered the direct-use table. The Promise graph table was recovered from the saved ledger in `e0bd61064`. [Direct-use guards plan](../../plans/archive/2026-12-12-direct-use-guards.md) · [Promise graph plan](../../plans/archive/2026-12-12-promise-graph-selection.md)

The board records that direct-use archive close was refused. The reason for that particular refusal is unverified. During the Code Map archive, the coordinator saw an unrelated commit advance `HEAD` after the archive and used `--end` after `--close-archive` refused. The current code checks the archive move only at `HEAD`. A read through the existing Git reader at `ac6715558` found `e2301d3d9` as the latest first-parent commit that touched either exact direct-use path. [Current close command](../../tools/_intent/cli.py)

## Proposal

- **Plan costs.** Ask Meter for the current checkout first. A registered checkout keeps its own report, even if it has no matching plan rows. Only on the specific unconfigured-checkout result, reuse the proof behind the archiver's stage-log lookup. That proof checks the reciprocal Git worktree pointers and rejects links. Try the one verified main checkout through Meter's existing exact configured-path lookup. Use the chosen checkout for the batch's saved-report retry. Saved mode reads the ledger with no provider collection. After the existing archive preflight, an explicit `--refresh-meter` requests one normal refresh over the sources and projects already approved in Meter's consent. The table receives only the selected checkout's aggregate, filtered by the existing exact plan and proposal row matching. Keep the existing saved and partial coverage labels and unavailable-cost warning. [Archiver](../../tools/archive.py) · [Linked worktree proof](../../tools/_intent/shared.py) · [Meter](../../tools/_meter/scan.py)
- **Stage close.** Capture the current commit and use the existing bounded Git reader to find its latest first-parent commit touching either the exact active path or its exact archive path. First-parent history follows the branch through the commits that directly advanced it. Verify the candidate with the existing regular-file delete/add and title/status checks, and verify the source is absent and the proved archive blob is still at the captured tip. A later change to either path, missing evidence or a change to the tip during close leaves the stage active. Keep the receipt, same-run and latest-stage checks, timestamp rules, and end marker. The post-commit claim hook still checks the commit at `HEAD`. [Current close and hook](../../tools/_intent/cli.py)

## Rationale

The worktree proof and exact Meter lookup avoid a new project identity or consent setting. Verified history handles intervening commits without trusting a commit named by the caller or any file in the working tree. Keeping only the latest touch of either path avoids closing against a superseded archive. Propose heavy because the shipped Python tools change which checkout can request a report and which commit can prove an archive close. The existing policy calls for one Security Review at the plan stage. [Proposal tiers](../../agent_collaboration.md#proposals) · [Protected surfaces](../../rules/protected-surfaces.md)

## Documentation and verification

Update the measurement instructions, the shipped and self-hosted tool copies, and their existing install lock rows. Use the existing archive and intent cases, with disposable Git worktrees and synthetic Meter probes for gaps. Check registration precedence and saved versus explicit refresh. Break the worktree proof and verify the archiver warns without querying another report. Exercise a valid move followed by an unrelated commit, a later change to an archive path, and an invalid move. Confirm refusals append no marker and keep the existing wrong-run and stale-receipt checks. A new permanent test needs separate justification and Maintainer approval. No provider-log collection or CLI test was run to draft this proposal. [Measurement instructions](../../measurement/README.md) · [Archive tests](../../../tests/test_archive.py) · [Intent tests](../../../tests/test_intents.py)

## Review -- Codex (Sol, independent Proposal Reviewer) -- 2026-12-12

**Tier**: usual

The proposal would recover already-attributed costs from a linked worktree and let the captured stage close after unrelated commits. I read `e7e1814e9`, the archive, intent and Meter paths, and both recovered cost tables. I ran a disposable Git 2.53.0 probe under Python 3.13.13. I did not exercise archive or stage close, or collect provider logs.

**Finding — Report coverage.** `../tools/_meter/readers.py:210` attributes usage by the recorded folder and `../tools/_meter/ledger.py:1478` selects the report by exact configured path. A shared intent log alone cannot supply missing usage attribution. Say explicitly that the fallback retrieves rows Meter has already attributed to the verified main checkout. Keep missing rows unknown and keep attribution and consent rules unchanged. Check a synthetic main report containing both a matching and an unrelated plan.

**Finding — Merge commits.** In the probe, `git log --first-parent -1` on both paths selected the merge that brought in the archive. The existing `diff-tree` form in `../tools/_intent/cli.py:196` returned no rows. Comparing the merge with its first parent returned the delete and add. Specify whether a merge that introduces the archive qualifies, and check that case through `stage --close-archive` while preserving the hook's existing check.

**Finding — Tip changes.** `../tools/_intent/cli.py:272` compares `HEAD` just before a separate append. The proposed promise about tip changes during close is broader. Specify that the command refuses a mismatch at its final tip comparison, or define how the comparison and append share a lock.

**Foundations**

1. **Should this happen as framed?** Both repairs address recorded workflow failures. The scope and merge behavior need to be explicit.
2. **How does it fit the project?** Reuse the shared intent proof, Meter's report selection and the bounded Git reader.
3. **Best alternative.** Continue archiving from the registered checkout and coordinate close before another commit. That retains the manual workaround.
4. **What would show it wrong?** A linked archive writes rows from the wrong report, or a stale move closes a stage.

## Response -- Codex (author) -- 2026-12-12

- **Report coverage.** The fallback retrieves rows Meter has already attributed to the verified main checkout, including rows collected by an explicit refresh under existing consent. Meter keeps its current attribution and consent rules. Missing rows stay unknown. Use a synthetic main report with an exact plan match and an unrelated plan, and verify the archive includes only the exact match.
- **Merge commits.** The candidate that deletes the active path and adds the archive path must have one parent, as required by the existing move check in practice. Explicitly refuse a merge that introduces the archive, even if its first-parent diff shows the expected move. Exercise that refusal through `stage --close-archive` and check that it appends no marker. Unrelated intervening commits can still precede a successful close, and the post-commit hook keeps its current `HEAD` check.
- **Tip changes.** Reread `HEAD` at the final comparison before appending the close marker. Refuse if it differs from the tip captured at the start. Keep the comparison and append separate.

## Maintainer direction recorded on the board

The original Step 21 board entry at `88e20f4c3` quotes the Maintainer on 2026-12-12.

> This is totally unacceptable

## Decision -- Maintainer -- 2026-12-12

**Tier**: heavy

**ACCEPTED.** The Maintainer wrote:

> I accept the Step 21 proposal at heavy tier. Go ahead with the plan and reviews, then delegate the implementation and take it through archival.
