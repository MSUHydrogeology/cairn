# Offer the next Cairn practice when a project reaches its own budget

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Offer the test graph when an ordinary test run passes the project’s budget or a provisional two-minute default. [Scope for decision](#scope-for-decision)

## Context

The rules-folder offer already has a way to record a decision. The adoption and budget strategy notes call for trialing test time first, then rule text read for one task and review commits for one plan. [v0.10 roadmap](../PLANNING.md#v010)

[Offer strategy](../strategy/2026-12-02-claude-adoption-levels.md).

## Proposal

Start with observed test time from an existing project measurement and a budget the project already states. With no reliable measurement or stated budget, stay quiet. Make one plain offer using the existing decision record, point to the affected practice and remember the reply. Report acceptances and declines in the existing record. Use the same pattern to evaluate the two later signals in order after observing the first offer. Turn a later signal into a shipped offer only after it can show a meaningful recommendation without a new recurring report. A future change to default install contents needs the profile plan’s installer review.

## Rationale

An offer can help when the project sees a real cost. Recording the outcome shows whether the recommendation earned the interruption.

## Alternatives considered

Ship all three prompts with global defaults, or keep recommendations only in a guide. Global defaults guess at project size and make it hard to learn which offer was useful.

## Documentation / doctrine surface

Update the existing offer rule and test-time guidance. The proposal adds no private log source, automatic installs, periodic prompts or new ledger.

## Evidence / verification plan

Use one complete example above budget, one below it and one with missing evidence. Confirm an answered offer stays quiet and an unanswered offer names the measured cost and next action. Record findings from the two later signals if they become measurable.

## Signals the change is wrong

The prompt appears without evidence, repeats after a reply or costs more to maintain than the work it saves.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal aims to offer the test graph only when a project's own evidence shows a time cost worth addressing. I read the proposal at `55cec6b22`, the adoption strategy, the current session-start offer instructions and module-selection guidance. I ran no tests and did not inspect an adopter's measurements.

**Finding:** Define a usable measurement source and exclude projects that already have the graph. `install/BOOTSTRAP.md:114` lists the test graph as default-on, while `templates/modules/default-on/test_graph_run.py:4224` describes test-time logging by the graph runner itself. The proposal does not identify an existing measurement available to a project without that runner, or explicitly suppress offers when it is already selected. Specify how an existing non-graph measurement and stated budget are identified and compared, and make an installed graph a no-offer case. Include both cases in the examples, along with missing or incomparable evidence.

**Foundations**:

1. **Should this happen as framed?** Yes, if the trigger can work without the tool it proposes and avoids redundant offers.
2. **How does it fit the project?** The session-start rule already limits offers and records answers; this needs an additional signal and decision identifier rather than a new ledger.
3. **Best alternative.** Leave a recommendation in the testing guide; it avoids interruption but relies on the Maintainer finding it.
4. **What would show it wrong.** Offers without comparable evidence, repeated answered offers, or an offer for an already selected graph would undermine the stated purpose.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. Compare a locally available CI duration or a deliberately recorded manual duration with the project’s stated time budget for the same named test scope. No private log scan, new benchmark or remote lookup. Stay quiet if the graph is already selected or installed, the existing records disagree, or the measurement is not comparable. Include a measured example without the graph, an already-installed example, and an absent or incomparable measurement in the check. Evaluate the two later signals in roadmap order before shipping any more offers.

## Second-opinion review -- Claude Opus 5.5 (Reviewer) -- 2026-12-03

**Verdict**: REVISE. The Maintainer asked for this second pass on 2026-12-03 ("They have one review, but I want your second opinion").

**Elapsed**: about 4 minutes of a 45-minute pass over ten proposals. **Tokens**: unknown.

**Coverage**: I read the proposal, the first review and the Response at `f5d4a42e7`, and the rules-folder offer in the session-start skill. I wrote the adoption-levels note this comes from. Not checked: adopter measurements; no tests run.

1. **The trigger will almost never fire.** It needs "a budget the project already states" and stays quiet without one. Few projects state a test-time budget, and a locally available CI duration is rare. The Maintainer asked for a trigger "that detects when it should be" on; as written, a project with a slow suite and no stated budget is never offered the graph. Satisfier: Cairn states a default threshold in the offer guidance, used when the project states none, and the measurement may be the wall time of a test run an agent already made in the session (still local, no log scan, no new benchmark).
2. **The Response's changes are not in the Proposal** (commit `bc1ea761a` changed only Status, the Decision summary and the Response). Satisfier: fold them in.

**Foundations**: Should this happen as framed? Yes. Best alternative: a sentence in the testing guide. What would show it wrong: no project is ever offered the graph.

## Revised proposal

This section is the scope for the next decision.

Start with projects that have no test graph installed or selected. Use the elapsed time from an ordinary test run already made, a locally available CI result, or a recorded manual run. Require comparable test scope when using an existing project budget; use the proposed two-minute default for an ordinary project run when no local budget is stated. Exclude one-off slow experiments, uncertain readings and inconsistent scope. These numbers need no separate benchmark. Make one offer through the existing decision record. Show the measured time and the budget used, and remember an answer. Check examples with a local budget, with the default, with insufficient evidence and with the graph already present. Treat two minutes as a pilot setting, since Cairn has not measured a universal threshold. Evaluate the two later signals in roadmap order before enabling any more offers.

## Third-opinion review -- Antigravity (Reviewer) -- 2026-12-03

**Verdict**: ACCEPT WITH TWO BOUNDARIES. Adding the provisional two-minute default and accepting wall time from an ordinary test run already made fixes the "never fires" problem cleanly.

**Coverage**: Read the revised proposal at `e24c2798d`, `install/_scaffold/config.py:124`, `templates/skills/session-start/SKILL.md:85-105`, and `dev/rules/protected-surfaces.md:22-25`. No tests run.

1. **Untrusted-input guard for reading local CI or manual timing records.** The existing `rules-folder-growth` offer in `templates/skills/session-start/SKILL.md:85-105` hard-codes one command, refuses a symlinked module-offer record (`templates/skills/session-start/SKILL.md:94`), and treats file text strictly as data. Reading a "locally available CI result, or a recorded manual run" must not parse arbitrary prose logs where untrusted text could steer session-start. Satisfier: constrain the offer trigger in the plan to a strict fixed-format numeric value (or the elapsed time of an ordinary run already observed in-session) with the same symlink/regular-file/data-only guards and `--drain` skip rule as `rules-folder-growth`.
2. **Explicit sequencing dependency.** Because `test-graph` is in `_DEFAULT_ON_MODULES` (`install/_scaffold/config.py:124`) today, this offer only becomes broadly testable once the starter/profile proposals remove `test-graph` from unconditional defaults (aside from projects that explicitly opted out). Satisfier: note this ordering in the plan so the pilot measures real non-graph projects.

**Foundations**: 1. Should this happen as framed? Yes — one trigger at a time with remembered declines is low-risk and testable. 2. How does it fit? Reuses the adopter module-offer record (`templates/skills/session-start/SKILL.md:94`) and feeds the adoption-levels design. 3. Best alternative: trigger only from in-session ordinary test runs, skipping external CI log files entirely to minimize the read surface. 4. What would show it wrong: repeated noisy offers, zero triggers firing, or session-start acting on untrusted log text.

**Functional prose**: Touches `templates/skills/session-start/SKILL.md`; preserve `--drain` suppression, at-most-one offer per run, and explicit operator consent before installing anything.

## Scope for decision

The [revised proposal](#revised-proposal) applies with these refinements.

Use elapsed time already observed in the session or a bounded, fixed-format local numeric record from a verified regular file. Use an existing duration only if it represents the same ordinary test scope as the budget. Keep arbitrary logs and their contents outside the trigger. Follow the existing offer rules for one offer, remembered answers, explicit consent and suppression in drain mode. Schedule the broader pilot after the profile change creates fresh adopters without the graph. A project that explicitly opted out is a clear early trial case. The two-minute default is a tuneable pilot value, not a measured universal budget.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the Gemini-revised decision batches:

> I accept all ten proposals as revised.

Scribed by Codex.
