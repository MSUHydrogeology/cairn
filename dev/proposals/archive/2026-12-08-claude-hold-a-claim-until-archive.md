# Hold a work claim until its item is archived

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Tier**: light (Maintainer Decision, 2026-12-08)
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/planning-board.md` ("Claims"), `dev/rules/working-agreements.md`; the intent tool is not a high-risk surface and no check, scanner or signing step changes

## Decision summary

Let a claim name the proposal or plan it serves, and have the post-commit hook keep that claim open until the commit that moves the item into its archive folder, instead of releasing it at the first commit. The closeout, archive and board commits after the main commit are then claimed, and the pre-commit check stops reporting them as unclaimed. Only the implementer's claim, taken after acceptance, is held. Every claim, held or not, also expires 7 days after it was made: it stops counting as active, so an abandoned claim cannot warn other sessions for good.

## Context

The post-commit hook releases a claim as soon as one commit touches any file the claim covers (`_cmd_auto_release`, `dev/tools/_intent/cli.py`). An implementation commit therefore ends the claim. The work that follows is a closeout appended to the proposal, the archive move, and the board row, and each of those commits reaches the pre-commit check with no claim. Implementers in this session met the warning at commits `0b4ad307a`, `3035efc18` and `39454254e`. The Maintainer, 2026-12-08: "Yes, draft the claim fix proposal. Stays in this step".

Today the only way to avoid the warning is to claim again before each later commit. That works, but it is easy to forget, and the warning is noise that hides a real unclaimed edit.

## Proposal

1. **A claim can name its item.** `intent claim` gains an optional `--until-archived <path>`, the exact active proposal, plan or strategy path (the same paths `stage --close-archive` accepts). The claim record stores it as one extra field, `hold`. A claim spanned over several records (the 512-byte limit) carries it on each span.
2. **The hook skips a held claim on ordinary commits.** In `_cmd_auto_release`, a claim with `hold` set is not released because a commit touched its files.
3. **The hook releases it at the archive commit.** When the commit deletes the `hold` path and adds the same name under the matching `archive/` folder, the hook releases every held claim of the committing agent with that `hold`. It reuses the move check already written for `stage --close-archive` (`_archive_commit`), so one definition of "archived" serves both.
4. **Every claim expires after 7 days** (Maintainer note below). A claim older than 7 days is treated as ended by `active_intents` and every reader built on it (`list`, the overlap warning, the unclaimed check), with no record written. The period is one named constant, `CLAIM_EXPIRY_DAYS = 7`, at the top of `dev/tools/_intent/conflict.py` beside `DEFAULT_CLAIM_TTL_HOURS`, with a comment saying to change it there; there is no config entry. The prune command (`intent.py prune`; the accepted one-prune-path plan, `dev/plans/archive/2026-12-08-one-prune-path.md`, retires `prune_intents.py`, so the behaviour lives in `intent.py prune` whichever lands first) treats an expired claim as released for its grace window. `intent release <id>` still ends a claim at once. The 4-hour block limit is unchanged.
5. **Edge cases.** `claim` checks `--until-archived` with the same path rule as `_archive_commit` and refuses a typo. In the hook, any failure of the archive check (HEAD is not the archive move, the tool runs outside its checkout, or the `--paths-from-file` mode has no HEAD) leaves the claim held and prints nothing. A claim record without `hold` still reads as before.
6. **Use.** The rule text in `dev/rules/planning-board.md` ("Claims") and the work-intents module (`dev/modules/work-intents.md` and its shipped copy `templates/modules/default-on/work-intents.md`) say: only the implementer's claim, taken after acceptance, carries `--until-archived <that path>`. An author's or reviewer's claim while drafting or reviewing does not, so a reviewer of another identity is not warned on every review. The claim lists the closeout, `dev/PLANNING.md` and any tracked file `python dev/tools/archive.py` will repoint. A claim with no `--until-archived` behaves as today.

The change is in `dev/tools/_intent/cli.py` and `record_io.py` and their shipped copy under `templates/modules/team-gated/_intent/`, with tests in `tests/test_intents.py`: a held claim survives a commit on its files, is released by the archive move, and a claim without `hold` still releases as before and an old-format claim still reads in strict mode; a typo path is refused at claim time; a claim 8 days old is not active and one 6 days old is.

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

Tests in `tests/test_intents.py` as listed above, run once through the cairn environment. After the change, one real plan or proposal item claimed with `--until-archived`, taken through closeout and archive, with `intent list` showing the claim open until the archive commit, recording whether the archive commit warned. Not measured: how often other agents' sessions share an identity with the archiving session.

## Signals the change is wrong

Held claims pile up in `intent list` after their items are archived, or a claim older than 7 days still appears in `intent list`, or held claims are still listed after their item was archived.

## Scope delta

**Scope delta**: preserved. The board row's outcome, no unclaimed warning for the closeout, archive and board commits, is the whole proposal.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

Bottom line: the idea is sound and small, and the hook change fits the code. Three things need fixing in the text before it is accepted; none changes the design. Read at commit bf861d612. I ran no tests.

**Foundations**

1. **Should this happen as framed?** Yes. `_cmd_auto_release` (`dev/tools/_intent/cli.py` ~471-600) releases on any touching commit, so the closeout/archive commits warn as "unclaimed" (`conflict.py` ~619).
2. **How does it fit?** It reuses `_archive_commit` (`cli.py` 167-225) and adds one record field; no new tool.
3. **Best alternative.** Do nothing and claim again before each later commit; weaker, as the proposal says.
4. **What would show it wrong.** Held claims left open after their item is gone (finding 1).

**Findings**

1. **The time limit does not end a claim.** The Decision summary says a never-archived held claim ends "by the existing claim time limit", and "Signals" expects a held claim to block "past the time limit". Neither happens. In `conflict.py` (~80, 807) and `record_io.py` (~623, 725-735), a claim older than the limit (default 4 hours) only stops being able to block; it still warns other sessions, and `prune_intents.py` lists it as a stale unreleased claim and leaves it. The same-agent "unclaimed" warning still treats it as a claim, so the stated outcome holds. Fix: say that an unarchived held claim ends only by `intent release`, that after 4 hours it warns but never blocks, and that prune will list it; replace the second "Signals" example with "held claims still listed after their item was archived or abandoned".
2. **Say which claim holds.** Item 5 says to add `--until-archived` "when claiming for a proposal or plan". An author claiming the proposal while drafting, or a plan claim during plan review, would then sit on that file for the whole item, and a different-identity reviewer committing their review gets the other-session warning (`conflict.py` ~571-575) on every review. Fix: write that only the implementer's claim, taken after acceptance, carries `--until-archived`.
3. **Hook edge cases are unspecified.** `_archive_commit` raises when HEAD is not the archive move, when run outside the tool's checkout, and has no HEAD in the `--paths-from-file` mode of `_cmd_auto_release`. Fix: add one sentence that any such failure leaves the claim held and prints nothing, and one that `claim` validates `--until-archived` with the same path rule as `_archive_commit`, so a typo is refused at claim time instead of never releasing.
4. **The no-warning outcome may miss repointed files.** `python dev/tools/archive.py` also edits tracked files that cite the moved document (`dev/agent_collaboration.md` > "Development lifecycle"). If the archive commit includes such files and the claim does not list them, they still warn. Fix: make the real-item run in the verification plan record whether the archive commit warned, and state in item 5 that the claim lists any file `archive.py` will repoint.

**Does any rule weaken or disappear?** No. The "Claims" rule gains one flag; an ordinary claim behaves as before.

Coverage: read the code paths above and the proposal; ran nothing. Not checked: how `read_log` treats the new `hold` field in strict mode (a test should show an old-format claim still reads).

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

All four findings accepted and applied in place.

1. **Time limit.** The summary and item 4 now say a never-archived held claim ends only by `intent release`; after 4 hours it warns but never blocks, and prune lists it. The second "Signals" example is replaced as suggested.
2. **Which claim holds.** The summary and item 6 say only the implementer's claim, taken after acceptance, carries `--until-archived`.
3. **Edge cases.** New item 5: `claim` validates the path with the `_archive_commit` rule; any archive-check failure in the hook leaves the claim held and prints nothing. The test list adds an old-format claim read in strict mode, which the reviewer flagged as unchecked.
4. **Repointed files.** Item 6 says the claim lists any file `archive.py` will repoint, and the real-item run records whether the archive commit warned.

Not run: any test.

## Maintainer note -- 2026-12-08

> "I think all claims should be released after a period of time, say 1 week."

The Maintainer, same day, as the reason for one week:

> "Nobody works on a single file for more than a week"

And a third note, same day, on the cost of clearing a claim:

> "And the cost of cleaning a claim is really low--just a collision that can in almost all cases be mitigated"

And a fourth note, same day, on whether to keep a config setting:

> "Just make the 1 week setting an obvious variable to change in the module--I am cool with it."

## Response 2 -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

Applied to the proposal in place. Expiry now covers every claim, not only held ones: a claim older than 7 days stops counting as active (item 4), with a `claim_expiry_days` setting for projects that want another figure. This replaces the earlier text that a never-archived held claim would warn "indefinitely" after the 4-hour limit; the summary and the "Signals" and test lines are updated to match. Expiry is computed on reading, so no record is written and nothing about existing logs changes. Cost: the check in `active_intents` runs for every reader, so a long job that really needs a claim past a week must claim again; I judge that acceptable and the Maintainer's number is the default. The Maintainer's follow-up gives the reason for one week: nobody works on a single file longer, so a claim older than that is a leftover, not live work. Not run: any test.

## Response 3 -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

The third note says a wrongly cleared claim costs only a collision that can almost always be mitigated. That supports expiring every claim by plain age with no further safeguard, so I add none. The coordinator reports that the accepted one-prune-path plan (`dev/plans/archive/2026-12-08-one-prune-path.md`) retires `prune_intents.py`; item 4 now puts the expiry's prune behaviour in `intent.py prune`, whichever change lands first. Not run: any test.

## Response 4 -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

The `claim_expiry_days` config entry is dropped. The one-week period is a named constant, `CLAIM_EXPIRY_DAYS`, in the intent code next to the existing claim time limit (item 4), and the shipped copy under `templates/modules/team-gated/_intent/` carries the same constant. One fewer thing to read, validate and document. Not run: any test.

## Decision -- Maintainer -- 2026-12-08

**ACCEPTED** at the light tier, as revised by the four Maintainer notes and Response 4: implementers' claims held until their item is archived; every claim expires after `CLAIM_EXPIRY_DAYS = 7`, a named constant in `dev/tools/_intent/conflict.py`.

> Accept it at light tier and implement

## Implementation closeout -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

Implemented in `aeaec7299`. Measured, not assumed:

- **Built.** `claim --until-archived <path>` stores a `hold`; the post-commit hook keeps a held claim open on ordinary commits and releases it at the commit that archives its document, using `_archive_commit`. A failed check leaves the claim held and prints nothing. Every claim stops counting as active 7 days after it was made, in `active_intents`, so `list`, the overlap warning, the unclaimed check and the hook all see it.
- **Deviation.** `CLAIM_EXPIRY_DAYS` lives in `dev/tools/_intent/record_io.py`, not `conflict.py` as item 4 said. `conflict` imports `record_io`, so the constant in `conflict` would form an import cycle. Only its location differs; the value and the one-place change are as decided. Maintainer to confirm.
- **Prune.** Item 4 said prune treats an expired claim as released for its grace window. Built as: an expired unreleased claim drops once it has been expired for the 30-day grace window (37 days after it was made). This changes the rule that an unreleased claim is never deleted; that rule's text now names this one exception. Such claims no longer appear in the dead-lock report, since they have ended.
- **Tests.** `tests/test_intents.py`: 33 passed (cairn environment, Python 3.13), including the new held-claim, archive-release, failed-archive-check, path-refusal, 7-day-expiry and strict-read cases. Two existing prune expectations changed for the expiry rule.
- **Real-item run.** This proposal and `dev/PLANNING.md` are claimed with `--until-archived`. The closeout commit and the archive commit follow; the archive commit's result (whether the claim released and whether it warned) is recorded in that commit's body.
- **Not run.** Other test modules, the whole suite, and any host or graph run.
