# Hold a work claim until its item is archived

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/planning-board.md` ("Claims"), `dev/rules/working-agreements.md`; the intent tool is not a high-risk surface and no check, scanner or signing step changes

## Decision summary

Let a claim name the proposal or plan it serves, and have the post-commit hook keep that claim open until the commit that moves the item into its archive folder, instead of releasing it at the first commit. The closeout, archive and board commits after the main commit are then claimed, and the pre-commit check stops reporting them as unclaimed. A held claim that is never archived still ends by hand (`release`) or by the existing claim time limit.

## Context

The post-commit hook releases a claim as soon as one commit touches any file the claim covers (`_cmd_auto_release`, `dev/tools/_intent/cli.py`). An implementation commit therefore ends the claim. The work that follows is a closeout appended to the proposal, the archive move, and the board row, and each of those commits reaches the pre-commit check with no claim. Implementers in this session met the warning at commits `0b4ad307a`, `3035efc18` and `39454254e`. The Maintainer, 2026-12-08: "Yes, draft the claim fix proposal. Stays in this step".

Today the only way to avoid the warning is to claim again before each later commit. That works, but it is easy to forget, and the warning is noise that hides a real unclaimed edit.

## Proposal

1. **A claim can name its item.** `intent claim` gains an optional `--until-archived <path>`, the exact active proposal, plan or strategy path (the same paths `stage --close-archive` accepts). The claim record stores it as one extra field, `hold`. A claim spanned over several records (the 512-byte limit) carries it on each span.
2. **The hook skips a held claim on ordinary commits.** In `_cmd_auto_release`, a claim with `hold` set is not released because a commit touched its files.
3. **The hook releases it at the archive commit.** When the commit deletes the `hold` path and adds the same name under the matching `archive/` folder, the hook releases every held claim of the committing agent with that `hold`. It reuses the move check already written for `stage --close-archive` (`_archive_commit`), so one definition of "archived" serves both.
4. **Limits stay.** `intent release <id>` still ends a held claim by hand. The claim time limit still marks an old held claim stale for the block mode of the pre-commit check, so an abandoned item cannot lock files for others indefinitely. `prune_intents.py` is unchanged.
5. **Use.** The rule text in `dev/rules/planning-board.md` ("Claims") and the work-intents module (`dev/modules/work-intents.md` and its shipped copy `templates/modules/default-on/work-intents.md`) say: when claiming for a proposal or plan, add `--until-archived <that path>` and list the closeout and `dev/PLANNING.md` among the files. A claim with no `--until-archived` behaves as today.

The change is in `dev/tools/_intent/cli.py` and `record_io.py` and their shipped copy under `templates/modules/team-gated/_intent/`, with tests in `tests/test_intents.py`: a held claim survives a commit on its files, is released by the archive move, and a claim without `hold` still releases as before.

**Fit and cost to keep.** About one field and one branch in the hook. A held claim stays visible in `intent list` for the life of the item, so another session sees the overlap for longer; that is the point, and the time limit bounds it. If the archive commit is made by a session with a different identity, the claim stays until released by hand; the same limit already applies to any claim.

## Rationale

The warning is a real signal only when it means "someone edited a file nobody claimed". Releasing at the first commit makes it fire on every normal ending of a plan, so people learn to ignore it. Tying the end of the claim to the archive commit matches when the work is actually over, and uses a move check that already exists.

## Alternatives considered

- **Do nothing; claim again before each later commit.** Works, and costs one command each time, but implementers forgot it three times in one session.
- **Release only when every claimed file has been committed.** Closeout and board files are claimed from the start, so the claim would last through them. It breaks the claim of a wide folder (`claim` on a folder ends at the first touching commit, by design) and a claim that lists files that are never touched would never end.
- **Make the pre-commit check ignore the proposal, board and archive paths.** Hides the warning without telling another session the files are in use.

## Documentation / doctrine surface

`dev/rules/planning-board.md` ("Claims"), `dev/modules/work-intents.md` and `templates/modules/default-on/work-intents.md`, and the `intent.py --help` text. `CHANGELOG.md`: one Changed entry. No `AGENTS.md` or `docs/` change.

## Evidence / verification plan

Tests in `tests/test_intents.py` as listed above, run once through the cairn environment. After the change, one real plan or proposal item claimed with `--until-archived`, taken through closeout and archive, with `intent list` showing the claim open until the archive commit and no unclaimed warning. Not measured: how often other agents' sessions share an identity with the archiving session.

## Signals the change is wrong

Held claims pile up in `intent list` after their items are archived, or a claim made with `--until-archived` blocks another session's edits past the time limit.

## Scope delta

**Scope delta**: preserved. The board row's outcome, no unclaimed warning for the closeout, archive and board commits, is the whole proposal.
