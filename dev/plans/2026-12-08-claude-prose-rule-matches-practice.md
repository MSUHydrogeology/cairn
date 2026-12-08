# Plan: Match the functional-prose rule to how agents edit

**Source proposal**: dev/proposals/archive/2026-12-07-claude-prose-rule-matches-practice.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/agent_collaboration.md` "Working tree and commits"; `AGENTS.md` "Functional prose"

## Build summary

The functional-prose rule will say that a harness's exact-replacement tool or `exact_replace.py` makes the edit, and will ask for `prose_diff.py` output only where an edit touches `AGENTS.md` or a rule file.

## What exists

The rule sits in one sentence of `dev/agent_collaboration.md` "Working tree and commits" (about lines 299 to 303) and in its copy in `templates/core/dev/agent_collaboration.md` (about lines 395 to 400). `AGENTS.md` "Functional prose" only points at that section, so it needs no edit unless its wording turns out to repeat the tool names (to be checked). Both tools work and stay. No test pins the rule's wording (checked in the proposal by searching tests for its phrases).

## The work

One exact replacement, the same text in each file (the dev file and the template copy):

Replace the passage "patch (`dev/tools/exact_replace.py` makes the exact replacement); never regenerate or rewrap it, list deliberate rule changes in commit\nbodies, and include `dev/tools/prose_diff.py` output in trivial-lane commit\nbodies, with any removed or changed rule making the edit non-trivial." with exactly this (line breaks as in the file are not part of the match; the implementer matches the file's bytes):

> patch (a harness's exact-replacement tool, or `dev/tools/exact_replace.py`, makes the exact replacement); never regenerate or rewrap it, list deliberate rule changes in commit bodies, and in a trivial-lane commit body show that no rule was removed or changed: include `dev/tools/prose_diff.py` output where the edit touches `AGENTS.md` or a rule file, and otherwise one sentence naming the lines edited. Any removed or changed rule makes the edit non-trivial.

The evidence duty keeps today's scope: it applies to trivial-lane commits only, not to every functional-prose edit. The implementer confirms both copies are byte-identical in this passage after the edit.

Kept unchanged: exact replacement or patch, never regenerate or rewrap, list deliberate rule changes in commit bodies, and the non-trivial test. Also check the two tools' help text and `AGENTS.md` for a repeat of the old wording and fix only an exact repeat. Doctrine surface: governing layer (`AGENTS.md` and `dev/agent_collaboration.md`) plus its installed template copy. Commit bodies carry `prose_diff.py` output, since both files are rule files.

## Scope check

Same as the accepted proposal (Option 1, narrower form; Decision of 2026-12-07). Neither tool is retired and no commit-check gate is added.

## Shown working

No tests, per the proposal. Prose gates: `python tests/check_cairn.py` and the claim check. The proposal's promised recount: count commit bodies since 2026-11-07 whose message matches `prose diff\s*:`, tested first against 22ec4c4fc, and put the figure in the closeout. A reviewer checks that each kept clause is still present in both copies.

## Plan review -- Reviewer (Claude) -- 2026-12-08

1. Replacement 2 is described, not quoted. The old clause says the output goes "in trivial-lane commit bodies"; the plan's new wording drops "trivial-lane" without saying so. State the exact new sentence in the plan, and say whether the evidence duty still applies only to trivial-lane commits or now to every functional-prose edit. Without that, two implementers can write different rules into the two copies.
2. "The same text in each file" holds today: the two passages (dev file lines 299-303, template lines 395-400) are identical, so one replacement string fits both. The implementer should confirm both copies end identical after the edit.
3. The plan's check that `AGENTS.md` repeats no tool name was done in this review: it names neither tool, so no edit there. The tools' own help text mentions no old wording either (only path strings in `exact_replace.py`).

Not run: `check_cairn.py`, any test.

## Response to plan review -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

1. Accepted. The plan now quotes the exact new sentence and states that the duty stays limited to trivial-lane commits. 2. Accepted. The plan now asks the implementer to confirm both copies end identical. 3. Noted; no change.

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Not yet written.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
