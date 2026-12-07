# Match the functional-prose rule to how agents edit

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: `dev/agent_collaboration.md` "Working tree and commits" and `AGENTS.md` "Functional prose" (the rule this changes)

## Decision summary

Cairn changes its functional-prose rule so that it describes what agents do. Today the rule names `dev/tools/exact_replace.py` and asks for `dev/tools/prose_diff.py` output in trivial-lane commit bodies; agents edit with their harness's exact-replacement tool, and the assessment found 3 of 4,824 commit messages since 2026-11-07 carrying prose-diff output. The proposal offers two directions and asks the Maintainer to pick one.

## Context

The [tools assessment](../strategy/2026-12-07-claude-dev-tools-assessment.md), measured 2026-12-07: `agent_collaboration.md` line 313 says edits to functional prose are "by exact replacement or patch (`dev/tools/exact_replace.py` makes the exact replacement)" and lines 314 to 315 require `prose_diff.py` output in trivial-lane commit bodies. Both tools load, print help and have tests (6 files for `exact_replace.py`). The commit-message count is the note's; a commit body may hold the output without it being counted, and I did not recount.

The rule matters because the "never regenerate or rewrap" half protects against agents silently rewriting rule text, and a trivial-lane commit with no review needs some evidence the edit did not change a rule.

## Proposal

Two options. Option 1 is recommended.

**Option 1: describe the tools as available, keep the duties.**
- Keep: edit by exact replacement or patch, never regenerate or rewrap, list deliberate rule changes in the commit body, a removed or changed rule makes the edit non-trivial.
- Change: "`exact_replace.py` makes the exact replacement" becomes "a harness's exact-replacement tool, or `exact_replace.py`, does". "Include `prose_diff.py` output in trivial-lane commit bodies" becomes a duty to show, in the body, that no rule was removed or changed, by `prose_diff.py` output or by one sentence naming the lines edited.

**Option 2: make the tools part of the routine.** The commit check runs `prose_diff.py` and refuses a trivial-lane prose commit without its output. That keeps the rule as written but adds behavior to a guarded path, so it would carry the heavier tier and a Security Review of the check, and costs every prose commit a step.

**What could go wrong.** Option 1 loosens an evidence requirement: a body sentence is easier to fake than tool output. The rule's own safeguard is that any removed or changed rule makes the edit non-trivial; Option 1 keeps that. The rule file is agent-directed, so the plan must keep the agent duties and their home, not delete them.

**Cost to keep.** Option 1 lowers it (no unfollowed instruction). Option 2 raises it.

## Rationale

A rule that names a tool nobody uses teaches agents to ignore the rule's other clauses. Matching it to practice keeps the real duty (no silent rewrite) visible.

## Alternatives considered

- **Do nothing.** The rule and practice stay apart.
- **Retire `exact_replace.py` and `prose_diff.py`.** Not recommended here: both work and are tested, and the Maintainer's v0.11 focus is use and well-builtness, not removal.
- **Option 2**, above.

## Documentation / doctrine surface

`dev/agent_collaboration.md` lines 313 to 315, the template copy in `templates/core/dev/agent_collaboration.md` if it carries the same sentence (the plan checks), the `AGENTS.md` pointer if its wording changes, and the two tools' help text if it repeats the rule. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md). This edits functional prose, so it goes by exact replacement.

## Evidence / verification plan

Measured so far: the note's counts; I read the rule lines but did not run either tool or recount commits. The plan recounts commit bodies containing prose-diff output across the same window, and runs the prose gates (`tests/check_cairn.py`, claim check). No test suite for text. Does any rule weaken or disappear? Option 1 weakens the mandatory tool output to a statement; the reviewer must judge that.

## Signals the change is wrong

- A trivial-lane commit after the change removes or alters a rule, and its body claims it did not.
- Agents stop mentioning rule edits in bodies.

## Decisions the Maintainer must make

1. **Option 1 or Option 2** (recommended: Option 1).
2. **Evidence form** under Option 1: tool output or a sentence, or require the tool output only for edits to `AGENTS.md` and rule files.
