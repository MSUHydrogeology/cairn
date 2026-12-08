# Plan: Match the functional-prose rule to how agents edit

**Source proposal**: dev/proposals/archive/2026-12-07-claude-prose-rule-matches-practice.md
**Status**: archived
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

## Implementation closeout -- Claude (Implementer) -- 2026-12-08

Done: the one exact replacement is in `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md` (commit 8aa69202d). The passage is byte-identical in both copies. `AGENTS.md` and the two tools are unchanged.

Checks run: `python tests/check_cairn.py` (OK, 233 files); `dev/tools/claim_check.py` on each rule file (OK). No tests, per the plan.

Gap: the commit body of 8aa69202d lacks `prose_diff.py` output. The tool reads committed refs, so it could run only after the commit. HEAD had moved to 9e9258b84 (another writer's commits), so the body was not amended. `prose_diff.py HEAD~1 HEAD` on 8aa69202d lists two changed rules, one per file: the old sentence is replaced by the new one. Under the rule's own test, a changed rule makes the edit non-trivial, so a reviewer should judge it as a rule change, not a wording fix.

Recount (plan's pattern `prose diff\s*:`, case-insensitive; the case-sensitive form misses the known positive 22ec4c4fc, which writes "Prose diff:"): 3 commit bodies since 2026-11-07 match (22ec4c4fc, f2daeab9f, 4c5c1b028), out of 5251 commits in that range.

Not done: the plan is not archived and its status line is unchanged; archive is a separate step for the Maintainer to order.

## Code review -- Claude (Reviewer) -- 2026-12-08

**Reviewed:** 8aa69202d (the rule edit) and f15684b76 (the closeout).

1. Finding (minor, no rule change needed): the commit body of 8aa69202d has no `prose_diff.py` output, though the plan says commit bodies carry it. The rule's own text asks for that output only in trivial-lane commits, and this edit is non-trivial (it changes a rule), so the rule is not broken. The closeout already states the gap and the two changed rules, so the Maintainer can judge the commit as a rule change. Leave as is.

Checked by reading: the added line in both files matches the plan's quoted sentence exactly (one match in each file, and the changed lines hash the same across the two diffs). Every kept clause is still present: exact replacement or patch, never regenerate or rewrap, list rule changes in commit bodies, the non-trivial test. The evidence duty still applies only to trivial-lane commits. `AGENTS.md` and `dev/rules` do not mention `prose_diff` or the old wording, so nothing else needs fixing. The recount figure (3 matches) is in the closeout and was not re-run.

Not run: `check_cairn.py`, any test, the recount.

## Plan costs

Saved Meter report age 1124 min. Overall coverage is unknown. Recent attribution recovery was partial. 10276 project replies have no plan assignment. No current matching Meter costs: Meter refresh was not requested for this batch.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 9 before the archive commit (changed the plan or name it).
