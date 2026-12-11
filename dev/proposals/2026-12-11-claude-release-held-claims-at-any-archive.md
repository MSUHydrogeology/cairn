# Release held claims at the archive commit, whichever session makes it

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates, including the work-intent tool, are high-risk); `dev/rules/planning-board.md` > "Claims"; `dev/agent_collaboration.md` > "Review rules" and "Cairn Plain Language"; `dev/rules/testing.md`

## Decision summary

When a commit archives a proposal, plan or strategy document, the post-commit hook releases every claim held on that document (`--until-archived`), whichever session holds it and even when the committer has no resolved identity.

The archive check stays exactly as it is. Ordinary claims keep today's rule: the hook releases only the committing session's own claims on the paths the commit touched. This fixes [#129](https://github.com/MSUHydrogeology/cairn/issues/129). It reads beside the [end-a-declared-step proposal](2026-12-11-claude-end-a-declared-step.md) (#127), which edits other functions in the same file.

## Context

Terms: a **claim** is a line in the local log `dev/intents.jsonl` saying which files a session is about to edit. A **held claim** is one made with `--until-archived <document>`. An ordinary commit on its files does not release it; only the commit that moves that document into its `archive/` folder does.

**What the code does today** (read at `f88743276`, `templates/modules/team-gated/_intent/cli.py`; `dev/tools/_intent/cli.py` is byte-identical):
- `_cmd_auto_release`, run by the post-commit hook, resolves the committer's identity first. If none resolves, it warns and returns, so it checks nothing.
- `_archived_holds` then looks only at claims whose `agent` equals the committer's identity.
- So a held claim is released only when the session that made it also commits the archive. The archive-close step usually runs in a coordinating session, not in the implementer's.
- The original held-claim proposal named this limit and left it unmeasured: "If the archive commit is made by a session with a different identity, the claim stays until released by hand" (`dev/proposals/archive/2026-12-08-claude-hold-a-claim-until-archive.md`).

**What I measured** in this checkout's log (16,503 records, read 2026-12-11 with a short Python script; archive times from `git log --diff-filter=A` on each archived path):
- 409 held-claim records in all. The hook released 76 of them, on 17 documents. People released 333 by hand.
- 22 of the hand releases came after the document's archive commit had already landed (4 documents). These are the bug.
- 311 hand releases came before the archive (9 documents). I did not establish why; they may be a workaround.
- The v0.11 closeout matches the issue. One run declared the archive step and wrote the archive-end marker for all three plans on 2026-12-10, between 14:22 and 15:00 UTC: `release-checks` (commit `50f8e72a9`), `windows-runner-fixtures` (`eec9e5074`) and `windows-receipt-test` (`08e6488a7`). Their 20 held claims belonged to three other sessions: 17 to `codex-e198e93c`, 2 to `codex-7ef3a2e8` and 1 to `codex-17df1262`. All 20 were released by hand at 21:40 UTC.

**The 20 ordinary claims also closed by hand that evening** are outside this fix; the issue asks to keep the committing-session rule for them. One measured lead: 13 of the 20 carry a hand-chosen name such as `codex-outline`, `codex-recommend` or `windows-plan-review`, not a session-derived `codex-<8 hex>` name. The hook releases a claim only when the committer's resolved identity equals that name. The cause is still unconfirmed, and the 7-day claim expiry already bounds such leftovers.

## Proposal

1. **A held-claim pass that needs no identity.** In `_cmd_auto_release`, after the log is read and before the identity check, add a pass that runs only when some active claim is held.
   - It reads the committed paths through the same verified Git route as today.
   - For each distinct held document that the commit touched, it calls the unchanged `_archive_commit`. That function checks four things: HEAD deletes the exact path; HEAD adds the same file name under `archive/`; the title is unchanged; the lifecycle status is valid for an archive.
   - When the check passes, it releases every unreleased record of every active claim held on that document, whatever its `agent`, with the commit recorded on the release.
   - `_archived_holds` loses its `agent` parameter. Any check failure keeps the claim and prints nothing, as today.
2. **Ordinary claims keep today's path.** The identity check, the shadowed-identity warning, the committing-agent filter and the path match stay as they are. The pass skips held claims, which step 1 has already handled. The unresolved-identity warning prints only when unreleased active claims remain after step 1, so a human archiving from a terminal sees nothing extra.
3. **Say what was released.** When step 1 releases another session's claims, the hook prints one line naming the document and the agents, for example `intent: released 17 held claims (codex-e198e93c) at the commit that archives dev/plans/2026-12-10-release-checks.md.` The archiving session then sees what it closed.
4. **`--paths-from-file` stays as is.** A hand-given path list is not verified against HEAD, so no archive release happens on that route.
5. **Words.** The source is the shipped template. Cairn's own copy follows it byte for byte, and the lockfile hash changes in the same commit.
   - The `cli.py` docstring gains the promise "Release every claim held on a document at the commit that archives it, whichever session holds it."
   - The `--until-archived` help text adds "whichever session makes that commit".
   - The work-intents module page (`templates/modules/default-on/work-intents.md` and `dev/modules/work-intents.md`) changes the hook sentence to: the hook releases the committing session's claims on the paths the commit touched. A held claim is released by the commit that archives its document, whichever session makes it, even with no resolved identity.

**Attacker view.** Today `intent.py release <id>` closes any session's claim with no identity check (`_cmd_release`). The new release also needs a verified archive commit, so it gives a session no power it lacks today. The log is local and untracked, and claims coordinate work; they decide no trust question. The pre-commit check is not changed. It still warns about another session's claim at the archive commit, and in `block` mode it still refuses a fresh claim from another live session.

**Fit and cost.** About 30 lines move or change in one function, plus four lines of text. The record shape, the archive check, `--close-archive` and the Meter do not change. Git reads happen only for a held document that the commit touched, as today. Two writers releasing the same claim at once is harmless, because releases are read into a set.

**Beside #127.** Both proposals edit `_intent/cli.py` but different functions: `_cmd_stage` and the parser there, `_cmd_auto_release` and `_archived_holds` here. Both rely on `_archive_commit` and leave it unchanged. One plan can carry both, or they land one after the other.

**Tier.** Standard. It changes a shipped Python template's behavior across sessions, so not light. No outside input is parsed, no trust check changes and the archive check is reused unchanged, so not heavy.

## Rationale

A held claim means "these files are in use until this document is archived". Once the archive commit lands, that is no longer true, whoever made the commit. Leaving the claim open warns other sessions about finished work and costs a hand release at every closeout.

## Alternatives considered

- **Archive from the implementer's session.** This works only if every implementer stays alive until the archive. The coordinator closes out because implementers usually do not.
- **Release held claims in `archive.py` or `--close-archive`.** That ties release to one tool, and it misses archives made by hand or by a human. The hook sees every commit.
- **A cleanup command for held claims whose document is already archived.** It repairs leftovers after the fact. The hook fix stops them forming, and the 7-day expiry clears old ones.
- **Do nothing.** Every closeout keeps releasing claims by hand: 20 at v0.11.

## Documentation / doctrine surface

Descriptive: the work-intents module page (shipped and local), the `--until-archived` help text and the `cli.py` promise line. No rule changes. `dev/rules/planning-board.md` > "Claims" already says a held claim "stays open until the commit that archives the document"; this makes the code match it. No doctrine page or `AGENTS.md` change. The changelog entry goes in at archive.

## Evidence / verification plan

Measured: the log counts in Context. Planned in `tests/test_intents.py`, with the existing throwaway repository and the `HELD` fixture:
- `bob` holds a claim and `alice` commits the archive move. The claim is released, and the hook names `bob` and the document.
- The same archive committed with no resolved identity (no `CAIRN_AGENT`, no harness variable). The claim is released, and no identity warning prints.
- `bob` holds a claim and `alice` deletes the document without archiving it. The claim stays, silently.
- `bob`'s ordinary claim on a file that `alice` commits stays open (the unchanged rule).
- The existing same-session held-claim tests pass unchanged.

## Signals the change is wrong

- A held claim is released by a commit that does not archive its document.
- An ordinary claim of another session is released by the hook.
- The hook prints new warnings on commits that touch no held document.
