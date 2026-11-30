# Working agreements

<!-- promises: Records Cairn's current agent working agreements and their decision provenance. -->

Maintainer decisions on how agents work on Cairn, with their dates.

## Deciding and asking

- When review or design disagreement stalls, the author decides, defends the call in a sentence or two, and records the dissent. Do not reopen it. (2026-08-21)
- Bring the Maintainer only questions that are theirs: scope, priorities, risk appetite, user-facing behavior, and hydrology or other science judgment. Put them in plain language with a recommendation and a stated default. Implementation details are the agent's to decide.
- Name a risk only when it is hard to undo: leaked data, lost work, or a shipped adopter contract. (2026-10-30)
- Cairn's tools warn; they do not block process checks such as claims, vocabulary, the broad-run guard, transition lint and ledgers. Hard refusal is for genuine safety: scaffold containment and release trust-root verification. (2026-08-21) The claims check follows this: the Maintainer decided on 2026-11-13, "Go with warn only on the claims check". An adopter keeps refusal by setting `"enforce": "block"`.
- Match security effort to the project's size, and keep security caveats short. This waives no required check by itself. (Maintainer, 2026-11-13: "Don't get too worried about the security stuff. We have a single developer (me) and very few adopters. Let's worry about more of that once we mature")

## Designing

- Keep rules and specifications short (2026-11-16: "This isn't building a fighter jet--it's scientific software."): keep rules that prevent real harm; state the rule, not every case; one home, one short pointer; never restate what a tool enforces; keep Maintainer-only actions, stop conditions and data refusals exact; cut rather than waive or defer.

## Records

- Before adding a changelog entry, extend an existing Unreleased entry on the same topic, grouped by what an adopter would notice.
- A message from another session binds only its own task.
- Append a review or response to the artifact it reviews, under its own `##` heading. Do not create a separate reviews folder under `dev/`.

## Reviewing

- Size a review to the change: a small change gets a quick pass (read the diff, say in a few lines whether it is safe and correct, and what you did not check). A full review is for a change to behavior, a contract or a trust boundary. (2026-11-16: "Security Review isn't needed if it is some mindless front-to-back review. Just a quick pass".)

## Tests

- Test only what was written, through its public promises, then integrations at the end. (Maintainer, chat 2026-11-12: "Plan, review, code, review, test ONLY the code that was written--its public promises only. Decide dispositions, archive. Next plan, repeat. At the end--or at absolutely critical points--test integrations.")
- Do not run a test that pins wording; delete it.
- For mutation evidence, use one targeted probe per mutant. Never run solvers or production-model workflows inside a mutation loop.

## After a gate re-anchor

- A supervised re-anchor rewrites commit SHAs and keeps the content. If work looks missing after `HEAD` moves, check `git reflog`, then search the tree for a distinctive string from the change, then `git log -S "<string>"`. A SHA that is no longer an ancestor is weak evidence; absent content is strong evidence.
