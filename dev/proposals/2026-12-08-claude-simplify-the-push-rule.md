# Simplify the push rule

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/working-agreements.md`, `dev/rules/planning-board.md`; bright lines only (no check, scanner, signing or hash-pinned surface changes)

## Decision summary

Replace the recorded five-field push order with plain chat: when the Maintainer asks an agent in chat to push a non-release branch, the agent runs an ordinary `git push` of it. `master`, release branches, tags, force-pushes and unattended runs (drain, goodnight, scheduled work) stay off-limits to agents, and the Maintainer alone still signs, merges and tags. Handoff cleanup follows the same chat-request rule.

## Context

Today `AGENTS.md` ("Working tree and commits") says a push or remote handoff cleanup "requires a matching recorded Maintainer order". `dev/agent_collaboration.md` > "Ordered remote actions" defines that order: a named actor, the full source commit, the remote, the destination ref and limits, all verified before acting. The same sentence is repeated in `dev/agent_collaboration.md` > "Working tree and commits", in `dev/rules/planning-board.md` ("Branch"), and in the shipped copies (`templates/core/AGENTS.md`, `templates/core/dev/agent_collaboration.md`).

The Maintainer, 2026-12-07, chat (quoted in the board row's commit `929d98f01`):

> "I will never name those things, in any kind of way. That's not how humans work."
> "I type `git push` in the terminal. That's what a human does."

So the rule asks for an artifact the Maintainer will not write. The result is that either pushes stop, or an agent invents a record the Maintainer never read. Neither protects anything.

## Proposal

New rule text, replacing "Ordered remote actions" (heading kept so links and `install/UPGRADE.md:359` stay valid):

> An agent pushes only when the Maintainer asks for it in chat during the current session, and only the branch the Maintainer names (or, if they just say "push", the current branch to its configured upstream). Use plain `git push`. An agent never pushes `master` or any release branch, never pushes a tag, never force-pushes (no `--force`, `--force-with-lease`, `+ref`), and never pushes from a run with no Maintainer present: drain, goodnight, scheduled and other unattended runs. Handoff cleanup (removing an artifact from a remote service) likewise needs a chat request that names the artifact. The Maintainer alone chooses targets beyond that, signs, merges and tags.

Edits, each by exact replacement:

1. `AGENTS.md` and `templates/core/AGENTS.md`, "Working tree and commits": change "A push or remote handoff cleanup requires a matching recorded Maintainer order." to "An agent pushes a non-release branch only when the Maintainer asks in chat; never `master`, a tag or a force-push."
2. `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`: replace the "Ordered remote actions" body with the text above, and the matching sentence in "Working tree and commits". Update that section's `<!-- promises: -->` line to say pushes follow a chat request and the listed limits.
3. `dev/rules/planning-board.md` "Branch": "A push needs a matching recorded Maintainer order (...)" becomes "A push follows the rule in `dev/agent_collaboration.md` > 'Ordered remote actions'."
4. `CHANGELOG.md`: one Changed entry.

Nothing else changes. Drain's no-remote-write rule and goodnight's "never authorizes a push" (`dev/agent_collaboration.md:372`) stay as written; the new rule restates them in one list. The release push stays with the Maintainer's signed-push script.

**Cost to keep.** The rule shrinks from about 150 words and five fields to about 100 words with no record to keep. One new risk: an agent reads an offhand mention ("we should push soon") as a request. The text requires an ask to push, and the remote's history shows any mistake. A wrong push to a development branch is recoverable by the Maintainer; the irreversible ones (release, tag, force) stay forbidden.

## Rationale

A rule the Maintainer will not follow trains agents to work around it. A chat request is the form a person actually uses, and it still leaves the Maintainer's words in the session record. The fenced cases are the ones that cannot be undone or that no person is watching.

## Alternatives considered

- **Do nothing.** Pushes stay blocked on a record the Maintainer will not write.
- **Keep the order but let the agent draft it.** Then the agent writes its own authorization, which is the weak point an order is meant to prevent.
- **Let agents push any branch without asking.** Removes the Maintainer's say over when work leaves the machine. Rejected.
- **Allow `master` on request.** The release push is signed by the Maintainer; keep it theirs.

## Documentation / doctrine surface

Governing layer: `AGENTS.md` and its shipped copy. Deliberation layer: `dev/agent_collaboration.md`, `dev/rules/planning-board.md`, and the shipped collaboration rules. No `docs/methodology/` change: `session-routines.md:130` ("Pushing always waits on explicit...") already agrees. This edits functional prose, so the Review's rule-weakening question applies: the recorded-order check is removed on purpose; the force, tag, `master` and unattended limits are kept and now stated in one place.

## Evidence / verification plan

Prose only; no tests. After editing: `python dev/tools/claim_check.py` on the changed files, `python tests/check_cairn.py` for links and claim paths, and a search (tested against a known positive, the current phrase "recorded Maintainer order") showing no copy of the old sentence remains outside archives, reviews and this proposal. Not run: any test selection (prose edits get the prose gates only).

## Signals the change is wrong

An agent pushes a branch the Maintainer did not ask about, or any push of `master`, a tag or a force appears in the remote's history.

## Scope delta

**Scope delta**: preserved. The board row's outcome (plain `git push` on non-release branches when asked in chat; `master`, tags, force-pushes and unattended runs off-limits) is the whole proposal. Dropped by design: the five-field recorded order.
