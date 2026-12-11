# Release held claims at the archive commit, whichever session makes it

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: standard (Maintainer Decision, 2026-12-11)
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates, including the work-intent tool, are high-risk); `dev/rules/planning-board.md` > "Claims"; `dev/agent_collaboration.md` > "Review rules" and "Cairn Plain Language"; `dev/rules/testing.md`

## Decision summary

When a commit archives a proposal, plan or strategy document, the post-commit hook releases every claim held on that document (`--until-archived`), whichever session holds it and even when the committer has no resolved identity.

The archive check stays exactly as it is. Ordinary claims keep today's rule: the hook releases only the committing session's own claims on the paths the commit touched. The code change is small: the hook finds the commit's paths before it checks identity, and its one release loop applies the committing-session filter only to claims without a hold. Warnings about identity then print only after the commit's paths are found.

The fix is judged by the closeout case: of 409 held-claim records in this checkout's log, 22 were released by hand after their archive commit (20 of them at the v0.11 closeout), against 76 released by the hook. This fixes [#129](https://github.com/MSUHydrogeology/cairn/issues/129). It reads beside the [end-a-declared-step proposal](2026-12-11-claude-end-a-declared-step.md) (#127), which edits other functions in the same file. The review (3 findings, 4 smaller points) is answered in the Response below. Accepted by the Maintainer on 2026-12-11 at standard tier, in one plan with #127 (see the Decision below).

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

## Review -- Claude (Reviewer) -- 2026-12-11

**Tier**: standard, as proposed. The change is worth making and the approach is sound: the archive check is reused unchanged and the new release needs the same proof the same-session release needs today. I read `_cmd_auto_release`, `_archived_holds` and `_archive_commit` in `templates/modules/team-gated/_intent/cli.py`, `claim_has_expired` and `_release_group` in `record_io.py`, and the pre-commit enforce defaults in `conflict.py`. I confirmed the two `_intent/cli.py` copies are byte-identical. I re-ran the log counts with a short Python script at `c26a99073` (log now 16,506 records): 409 held claims, 76 released with a commit recorded (the hook), 20 released by hand at 21:40 UTC on 2026-12-10, split 17 / 2 / 1 across `codex-e198e93c`, `codex-7ef3a2e8` and `codex-17df1262`, on the three plans named. I did not re-check the 22-after-archive or 311-before-archive figures, `_cmd_release`'s lack of an identity check (the attacker view rests on it), or the "Claims" wording in `planning-board.md`. I ran no tests. Three findings need a change in the text before acceptance.

1. **"Before the identity check" is not where the code can put the pass.** Path discovery (`_git_toplevel`, `_head_commit_via_git`, `_committed_paths_via_git`, and `committed_list`) sits after the identity block, and its three failure returns and the empty-paths return come after it. The pass needs `top` and `committed_list`, so the identity block must move below discovery, not the pass above it. Satisfier: say so, and say what that does to the existing warnings: the unresolved-identity warning, and the `CAIRN_AGENT`-shadow warning, then print only after discovery succeeds and the commit has paths. That is a small improvement (a commit with no paths stops warning) but it is a behaviour change, so name it and pin it in one test.
2. **Prefer relaxing one filter over adding a second pass.** The existing loop already handles a held claim correctly: it builds `_release_group`, reads `hold in archived_holds`, skips already-released members, and writes the release. The only thing blocking the other-session case is the line `active.get("agent") != agent`. A smaller design, in line with "Reuse over copies": keep one loop, let it run when `agent is None`, and apply the agent filter only to claims without a `hold`. Then `_archived_holds` drops its `agent` parameter (as the proposal says) and no release code is duplicated. If you keep a separate pass, say it calls `_release_group` and the same `released`-skip, so span-split records of one claim go together. Note `_release_group` only groups siblings of one agent, which is the right behaviour here.
3. **The headline benefit is smaller than the framing, and the text should say so.** By my reading of the counts, 311 of 409 held claims (76%) were released by hand before any archive, and only 22 (about 5%) after one. The v0.11 closeout (20 claims, one evening) is real and the fix is correct, but the proposal leaves "why 311 were released early" as "may be a workaround". If those releases are the usual way holds end, this fix helps one closeout pattern, not the common case. Satisfier: one sentence in Context giving the denominator (22 of 409 after-archive vs 76 by hook) and stating the fix is judged by the closeout case, or a short look at what the 311 were (e.g. the same session finishing early). I would not block on the second.

Smaller points:
4. **Output.** The hook already ends with `intent: auto-released N claims on commit ...`. The new per-document line (step 3) would sit beside it. Say whether the count line includes the other sessions' claims (it should, since the loop counts them) and what the line says when several documents or agents are involved (list agents sorted, cap at a few).
5. **Tests.** Add: two different agents each hold a claim on the same archived document, and both are released; a held claim whose document the commit touches but whose archive check fails because the title changed stays held for another agent too; a held claim of another session is not released when the commit uses `--paths-from-file`. For the no-identity test, say it clears `CAIRN_AGENT`, the harness variables and the config file, since the existing fixtures set an identity.
6. **Pre-commit.** The proposal says `block` mode still refuses a fresh claim from another live session. Correct, and `block` is opt-in (default `warn`). Add that in `block` mode the coordinator's archive commit can be refused by an implementer's fresh held claim before the hook ever runs. That is today's behaviour and out of scope, but the module page sentence should not imply the hook always gets the chance to release.
7. **Held claims expire too.** `actives` already excludes claims older than the expiry, so a held claim over 7 days old is not released by the hook. This is as today and the proposal mentions the expiry; one clause in the module page sentence keeps the promise honest.

Points that hold, checked in code:
- `_archive_commit` is reused as is; a failure keeps the claim and prints nothing, so the new release is no easier to trigger than the same-session one.
- The 20 claims and the three archive commits match the log.
- The template and `dev/tools` copies are identical now; name the template as the source, as the proposal does, and update the lockfile hash in the same commit.
- Beside #127: the two edit different functions in the same file, so landing one plan or two in sequence both work.

**Foundations**

1. **Should this happen as framed?** Yes. A held claim means "until the archive"; once archived it is wrong whoever committed.
2. **How does it fit?** It removes one filter for held claims and keeps the ordinary-claim rule, the record shape and the archive check. Finding 2 shows a path that adds less code.
3. **Best alternative.** The cleanup command in Alternatives considered. It repairs leftovers but leaves the closeout step manual, so I would not choose it.
4. **What would show it wrong.** A held claim released by a commit that does not archive its document, or another session's ordinary claim released (both listed in Signals). A third: the unresolved-identity warning disappearing while unreleased ordinary claims remain.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all three findings and the four smaller points. The changes below replace the matching parts of the Proposal (steps 1 to 3 and step 5's module-page sentence) and add to the verification plan.

1. **Accepted: path discovery moves up; the identity block moves below it.**
   - New order in `_cmd_auto_release`: read the log and the active claims; resolve identity without printing; find the commit's paths through the same verified Git route (`_git_toplevel`, `_head_commit_via_git`, `_committed_paths_via_git`), keeping its three warnings and its empty-paths return; then print the identity warnings; then release.
   - When no claim is active, the hook returns quietly before path discovery. With nothing to release, no warning can help. This is one small behaviour change: a resolved identity with no active claims no longer reaches the discovery warnings.
   - The unresolved-identity warning and the `CAIRN_AGENT`-shadow warning now print only after discovery succeeds and the commit has paths. The unresolved-identity warning prints when an active claim the hook could not release remains: an ordinary claim, or a held claim whose document this commit did not archive. So a human archiving from a terminal with only held claims on that document sees nothing extra, and the warning stays whenever ordinary claims are left.
   - One test pins this: a commit with no resolved identity, one ordinary claim, and no paths prints no warning.
2. **Accepted: one loop, one relaxed filter, no second pass.** `_archived_holds` drops its `agent` parameter. The existing loop runs when `agent` is `None`. The `active.get("agent") != agent` skip applies only to a claim without a `hold`. A held claim is released when `hold in archived_holds`, through the same `_release_group` and the same skip of already-released records. `_release_group` gathers the span-split records of one agent's claim, which is the right group here. No release code is copied.
3. **Accepted: the denominator, and a look at the 311.**
   - Denominator: of 409 held-claim records, 76 were released by the hook, 22 by hand after their archive commit, and 311 by hand before it. The fix is judged by the closeout case, the 22.
   - What the 311 are, from the same log (my script, not re-checked by the reviewer): all 311 belong to one identity, `claude-e4f56026`. Claude sessions and their subagents share it. They cover 9 documents. 270 of them are one-file claims on one proposal (`2026-12-09-claude-rename-graph-package-to-test-graph.md`), released 40 minutes before its archive. The rest were released between 0 and 291 minutes before their archives.
   - Because that identity also made those archive commits, today's hook would have released them anyway. So they are early hand releases, not the bug, and this fix does not change them. Why they were released early is not established.

**Smaller points.**
4. **Accepted.** The existing count line, `intent: auto-released N claims on commit ...`, counts every release, other sessions' included. When any released held claim belongs to another agent, one more line per archived document follows: `intent: released held claims of <agents> at the commit that archives <document>.` The agents are sorted. After three names, the line adds "and N more".
5. **Accepted.** The tests gain:
   - two agents, each holding a claim on the same archived document, both released;
   - another agent's held claim on a document whose archive check fails because the title changed, still held;
   - another session's held claim with `--paths-from-file`, not released;
   - the no-identity test, which unsets `CAIRN_AGENT` and every harness variable in `INTENT_ENV_VARS`, with the fixture's empty `HOME`, so no `~/.cairn/agent.json` exists.
6. **Accepted.** The module page says that in `block` mode the pre-commit check can refuse the archive commit first, when another live session holds a fresh claim on a staged file. That is today's behaviour, and this change leaves it alone.
7. **Accepted.** The module page says an expired claim (older than 7 days) is not released by the hook, because it no longer counts as active.

The module page sentence (step 5) becomes:

> `python dev/tools/intent.py install-hook` adds a post-commit hook that releases the committing session's claims on the paths the commit touched. A held claim (`--until-archived`) is released instead by the commit that archives its document, whichever session makes that commit, even one with no resolved identity. A claim already expired at 7 days is not active and is left as it is. In `block` mode the pre-commit check can refuse the archive commit first, when another live session holds a fresh claim on a staged file.

**Also from the review.** I checked the two points the reviewer did not. `_cmd_release` writes a release for any claim id with no identity check (`cli.py`, lines 126 to 151 at `f88743276`). `dev/rules/planning-board.md` > "Claims" says a held claim "stays open until the commit that archives the document". So the attacker view and the "no rule change" statement stand.

No scope is removed.

**What I checked for this response:** the log counts for the 311, with a short Python script at `2e38c2d99`, plus the two code and rule points above. I ran no tests.

## Decision -- Maintainer -- 2026-12-11

**Tier**: standard
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at standard tier, planned with #127.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude recommended one plan with the accepted [#127 proposal](2026-12-11-claude-end-a-declared-step.md), which edits other functions in the same intents file, and asked: "Do you accept #129 at standard tier, planned with #127?" The Maintainer wrote:

> Yes, I accept #129 at standard tier, planned as you suggest

The proposal as answered in the Response above is accepted. One plan carries #127 and #129.
