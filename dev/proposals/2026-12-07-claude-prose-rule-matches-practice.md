# Match the functional-prose rule to how agents edit

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: `dev/agent_collaboration.md` "Working tree and commits" and `AGENTS.md` "Functional prose" (the rule this changes)

## Decision summary

Cairn changes its functional-prose rule so that it describes what agents do. Today the rule names `dev/tools/exact_replace.py` and asks for `dev/tools/prose_diff.py` output in trivial-lane commit bodies; agents edit with their harness's exact-replacement tool, and I recounted: of 4,842 commits since 2026-11-07, 3 bodies carry actual prose-diff output (the "Prose diff:" label; 22ec4c4fc shows the output form), 33 mention the tool by name, mostly in commits that maintain it, and 79 mention `exact_replace`. The Maintainer accepted Option 1 in its narrower form on 2026-12-07: the duties stay, either a harness's exact-replacement tool or `exact_replace.py` makes the edit, `prose_diff.py` output is required where an edit touches `AGENTS.md` or a rule file, one sentence naming the lines edited suffices elsewhere, and neither tool is retired.

## Context

The [tools assessment](../strategy/2026-12-07-claude-dev-tools-assessment.md), measured 2026-12-07: `agent_collaboration.md` line 313 says edits to functional prose are "by exact replacement or patch (`dev/tools/exact_replace.py` makes the exact replacement)" and lines 314 to 315 require `prose_diff.py` output in trivial-lane commit bodies. Both tools load, print help and have tests (6 files for `exact_replace.py`). The recount used a Python search of `git log --since=2026-11-07` full messages with the case-insensitive pattern `prose diff\s*:` for output, tested against 22ec4c4fc (a known body with output) before use; `prose[_-]diff` for mentions. What it cannot do: identify trivial-lane prose commits, since only 6 messages say "trivial lane" (none with output) and the lane is not recorded in a field. So the share among trivial-lane commits is unmeasured; the 3 is a count of output, and the proper denominator is unknown. No test file pins the rule's wording (a `git grep` of tests for its phrases found none); the template copy at `templates/core/dev/agent_collaboration.md` line 411 carries the same sentence.

The rule matters because the "never regenerate or rewrap" half protects against agents silently rewriting rule text, and a trivial-lane commit with no review needs some evidence the edit did not change a rule.

## Proposal

Two options. Option 1 is recommended.

**Option 1 (recommended, in the narrower form): describe the tools as available, keep the duties, and keep the tool output where a rule file is touched.**
- Keep: edit by exact replacement or patch, never regenerate or rewrap, list deliberate rule changes in the commit body, a removed or changed rule makes the edit non-trivial.
- Change: "`exact_replace.py` makes the exact replacement" becomes "a harness's exact-replacement tool, or `exact_replace.py`, does". "Include `prose_diff.py` output in trivial-lane commit bodies" becomes a duty to show, in the body, that no rule was removed or changed, by `prose_diff.py` output where the edit touches `AGENTS.md` or a rule file, and by one sentence naming the lines edited elsewhere.

**Option 2: make the tools part of the routine.** The commit check (the intent pre-commit check, `dev/tools/_intent/`, or a new hook; the plan would name the file) runs `prose_diff.py` and refuses a trivial-lane prose commit without its output. That keeps the rule as written but adds a gate on a guarded path, so it would be heavy with a Security Review of the check, and costs every prose commit a step.

**What could go wrong.** Option 1 loosens an evidence requirement: a body sentence is easier to fake than tool output. The rule's own safeguard is that any removed or changed rule makes the edit non-trivial; Option 1 keeps that. The rule file is agent-directed, so the plan must keep the agent duties and their home, not delete them.

**Cost to keep.** Option 1 lowers it (no unfollowed instruction). Option 2 raises it.

## Rationale

A rule that names a tool nobody uses teaches agents to ignore the rule's other clauses. Matching it to practice keeps the real duty (no silent rewrite) visible.

## Alternatives considered

- **Do nothing.** The rule and practice stay apart.
- **Retire `exact_replace.py` and `prose_diff.py`.** Not recommended here: both work and are tested, and the Maintainer's v0.11 focus is use and well-builtness, not removal.
- **Option 2**, above.

## Documentation / doctrine surface

`dev/agent_collaboration.md` lines 313 to 315, the template copy in `templates/core/dev/agent_collaboration.md` if it carries the same sentence (line 411, same sentence), the `AGENTS.md` pointer if its wording changes, and the two tools' help text if it repeats the rule. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md). This edits functional prose, so it goes by exact replacement.

## Evidence / verification plan

Measured so far: the note's counts; I read the rule lines but did not run either tool or recount commits. The plan recounts commit bodies containing prose-diff output across the same window, and runs the prose gates (`tests/check_cairn.py`, claim check). No test suite for text. Does any rule weaken or disappear? Option 1 weakens the mandatory tool output to a statement; the reviewer must judge that.

## Signals the change is wrong

- A trivial-lane commit after the change removes or alters a rule, and its body claims it did not.
- Agents stop mentioning rule edits in bodies.

## Decisions the Maintainer must make

1. **Option 1 or Option 2** (recommended: Option 1).
2. **Evidence form** under Option 1: the proposal recommends tool output for edits to `AGENTS.md` and rule files and a sentence elsewhere; say if you want a sentence everywhere or output everywhere.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `0d3b24bc5`

**Tier**: standard is fair, but the proposal edits a rule agents follow, so the plan must show each clause kept. I read the proposal and `dev/agent_collaboration.md` lines 311 to 316 (the rule text quoted matches). I ran no tools.

1. **The headline figure does not reconcile.** The proposal says 3 of 4,824 commit messages since 2026-11-07 carry prose-diff output. `git log --since=2026-11-07` gives 4,839 commits today; 33 mention `prose_diff` or `prose-diff` and 77 mention `exact_replace` in the message. Mentions are not output, but the proposal's own caveat ("I did not recount") means the case for dropping the duty rests on an unchecked number. Satisfier: recount with a stated pattern for actual output and for trivial-lane commits only, before the Maintainer picks an option.
2. **The denominator is wrong for the claim.** The duty applies only to trivial-lane prose commits, not to all 4,824. Satisfier: count trivial-lane prose commits and how many carried output.
3. **Option 1 weakens an evidence duty to a sentence, as the proposal admits.** The safeguard is "removed or changed rule makes it non-trivial", which depends on the author judging it. Satisfier: Decision 2's narrower form (tool output required for `AGENTS.md` and rule files, a sentence elsewhere) should be the recommendation, or Option 1 should keep the output requirement where a rule file is touched.
4. **Option 2 is stated as heavy with a Security Review** but its commit check is a new gate on a guarded path; if kept as an alternative, name the file it would change.
5. **Mirror and tool help.** The proposal says the plan checks the template copy and tool help; it should say which tests pin the rule text (the edit is functional prose and could break one).

**Not checked:** the 3-of-4,824 count itself, the template copy, and the six `exact_replace.py` test files.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All five accepted. 1: recounted with a tested pattern; 3 of 4,842 commits since 2026-11-07 carry output, 33 mention the tool. 2: the trivial-lane denominator cannot be measured from commit messages, and the proposal now says so instead of implying a rate. 3: the narrower form is now the recommendation. 4: Option 2 names where its check would live. 5: no test pins the wording; the template copy is named.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "Got it, accept option 1, and scribe my acceptance of the proposal as such,"

This settles:

- Decision 1: Option 1 is accepted. Option 2 is not adopted.
- Decision 2: the evidence form is the recommended one: `prose_diff.py` tool output for edits to `AGENTS.md` and rule files, and a sentence elsewhere.
- `exact_replace.py` and `prose_diff.py` both stay. Neither is retired.
- Standard tier, so a plan is next.
