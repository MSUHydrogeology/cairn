# Warn about a misrecorded subagent step only when the caller is unknown

**Author**: Claude (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`

## Decision summary

When a Claude session declares a plan step, the intent tool always prints a warning that a delegated agent cannot name itself, even in a main session where the step was recorded correctly. The tool should first check the main session's own transcript for the declaration. It warns only when neither that transcript nor a subagent's transcript holds the declaration, and then it says plainly what was recorded.

## Context

Claude Code gives a subagent no ID variable of its own; the subagent sees its parent's `CLAUDE_CODE_SESSION_ID`. Two pieces of the intent tool deal with this:

1. `a6cd68737` (2026-11-30) added transcript matching in `stage_identity`, in `dev/tools/_intent/identity.py`, lines 296 to 319. When Meter consent is on and a subagent transcript was written in the last five minutes, the tool reads the parent session's `subagents/agent-*.jsonl` files for up to five seconds. It looks for one whose latest shell command is this very declaration (`_own_claude_agent_id`). A match records the step against the subagent's own run. Otherwise the step is recorded against the session.
2. `315dd7923` (2026-12-02) added a warning in `dev/tools/_intent/cli.py`, lines 366 to 371. It prints after every recorded Claude step of kind `session` when no `CLAUDE_CODE_AGENT_ID` is set.

The warning's condition is true for every main Claude session. So the warning prints on every step a coordinator declares, after the "stage recorded" line. Today a coordinator read it as a refusal, because it was the only line shown. The warning matters in one case: a subagent whose transcript did not match within five seconds. That subagent's step lands on the parent session's run, replaces the parent's active step, and Meter then charges the parent's later replies to it.

Evidence from `dev/intents.jsonl` on 2026-12-12:
- This session's declarations at 15:05, 15:07 and 15:16 UTC went to its own run, which is correct, and each printed the warning.
- A subagent's declarations at 14:54 and 14:56 went to a separate run, so matching found it.

Both copies of `identity.py` and `cli.py` (`dev/tools/_intent/` and `templates/modules/team-gated/_intent/`) are byte-identical. The test `test_stage_names_its_run_kind_and_warns_when_a_subagent_cannot_name_itself` in `tests/test_intents.py` (lines 293 to 305) asserts the warning on a bare session declaration.

## Proposal

1. **Recognize the main session.** In `stage_identity`, after subagent matching finds nothing, read the main session's own transcript. It is `<projects>/<folder>/<session>.jsonl` under the same `CLAUDE_CONFIG_DIR` root and the same Meter-consent gate that subagent matching uses. Use the same bounded tail read, and match only the latest shell command. If that command is this declaration, the caller is the main session. Reuse `_own_claude_agent_id`'s reading code rather than a copy, for example by giving it the transcript path list.
2. **Pass the outcome to the warning.** `stage_identity` reports one of three outcomes for a Claude session step:
   - *matched a subagent:* recorded as that agent, as today;
   - *matched the main session:* recorded as the session, no warning;
   - *matched neither:* recorded as the session, with a warning.
   `cli.py` prints the warning only for the third outcome.
3. **Reword the warning.** It states the outcome first: the step was recorded against the session. Then it gives the condition and the action: if the caller is a subagent, the step may have replaced the parent's step, and the parent should declare before launching it. Without Meter consent nothing can be matched, so the existing "no agent log was read" note covers that case and the warning is not added on top of it.
4. **Tests.** Change the existing test in `tests/test_intents.py`:
   - a declaration whose command is the latest one in a fixture main transcript prints no warning, and the step is recorded against the session;
   - a declaration with no matching transcript still warns, the known positive;
   - the explicit `--run-kind agent` path still prints no warning.

Codex and Antigravity are unchanged: their runs carry their own IDs.

**What could now pass that failed before.** A subagent declaration that matches the main transcript would go unwarned. That can't happen: a subagent's commands are written to its own `subagents/` file, not to the parent's transcript.

**Cost.** About 30 lines across two functions and their twins, one changed test, and two lock rows. The extra read happens only for a Claude session with Meter consent and a recent subagent, which is the case that already pays up to five seconds of polling.

## Rationale

A warning that prints on every correct run teaches readers to skip it. Then it is skipped in the one case it exists for. Positively identifying the main session costs one bounded read, and it keeps the warning for the real ambiguity.

## Alternatives considered

- **Remove the warning.** Subagent steps that land on the parent's run would go unnoticed.
- **Reword only.** It would still print on every correct declaration.
- **Warn only when a recent subagent transcript exists.** A coordinator that has subagents running would still see it on every declaration, which is the case that misled us today.
- **Do nothing.** Coordinators keep misreading a successful declaration.

## Documentation / doctrine surface

None beyond code. `dev/agent_collaboration.md` > "Plans" already tells a parent to declare before launching a subagent, and that rule stands. Doc tier: `dev/`, through the code.

## Evidence / verification plan

**Measured:**
- the warning's condition (`cli.py` 366 to 371) and the matching (`identity.py` 296 to 319) as read at `e1ad179be`;
- the 2026-12-12 stage records cited above;
- this session's main transcript holds its shell commands as `tool_use` records with `input.command`, in the same shape the subagent files use.

**Shown working:**
- the changed test in `tests/test_intents.py`, run through the graph;
- one live declaration from a main session, with its output recorded in the commit message: no warning, and the step recorded against the session.

## Signals the change is wrong

- A subagent's declaration is recorded against the parent's run with no warning.
- A main-session declaration still warns while Meter consent is on.

## Scope delta

None.
