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

Two exact replacements, the same text in each file (the dev file and the template copy):

1. "(`dev/tools/exact_replace.py` makes the exact replacement)" becomes "(a harness's exact-replacement tool, or `dev/tools/exact_replace.py`, makes the exact replacement)".
2. "and include `dev/tools/prose_diff.py` output in trivial-lane commit bodies, with any removed or changed rule making the edit non-trivial" becomes: show in the commit body that no rule was removed or changed, by `dev/tools/prose_diff.py` output where the edit touches `AGENTS.md` or a rule file, and by one sentence naming the lines edited elsewhere; any removed or changed rule still makes the edit non-trivial.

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

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Not yet written.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
