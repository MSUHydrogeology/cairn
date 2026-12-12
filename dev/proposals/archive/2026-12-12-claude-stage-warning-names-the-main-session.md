# Warn about a misrecorded subagent step only when the caller is unknown

**Author**: Claude (Strategy)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`

## Decision summary

When a Claude session declares a plan step, the intent tool always prints a warning that a delegated agent cannot name itself, even in a main session where the step was recorded correctly. The tool should also check the main session's own transcript: when this very declaration is its latest shell command and has no result yet, the caller is the main session and no warning prints. Whenever the caller cannot be positively identified, Meter consent off included, one warning still prints and says plainly what was recorded. The Response below governs where it differs from the Proposal.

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

## Review -- Claude (Reviewer) -- 2026-12-12

**Tier**: usual (light)

The proposal aims to keep the warning for the one case it exists for, an unmatched subagent. It reads the code correctly (checked at `e52f4c765`: `cli.py` 366-371, `identity.py` 296-319, and the two twins are in step). The shape is sound, but three points need fixing before it is built.

**Findings**

1. **A subagent can pass as the main session, so the "can't happen" claim fails.** Matching uses `all(arg in text)` on the latest shell command, and a coordinator that declares a step and then launches an implementer often leaves that same command as its own latest one, because the Agent call carries no `"command"` field and is skipped. If the subagent's own match times out, the main transcript still ends with an identical declaration, so the step is recorded on the parent with no warning. That is the failure the Signals section lists. Satisfier: a guard. Count a main-transcript match only while that `tool_use` has no `tool_result` yet (the call is still running), and add a test where the main transcript's latest command is an already-answered identical declaration and the step still warns.
2. **The read has no stated trigger.** Matching runs only when `CLAUDE_CODE_CHILD_SESSION` is set, `raw` is absent and Meter is on (`identity.py` 295-314). The loop runs zero times with no recent subagent. Yet Proposal 1 reads the main transcript "after subagent matching finds nothing", Cost says it runs only "with a recent subagent", and the rejected alternative says that very case misled us. The proposal also never says what a main session with no `CHILD_SESSION` gets. Satisfier: exact words giving the conditions under which the main read runs and what each combination prints.
3. **Loss of coverage without Meter consent.** Today every unmatched session step warns. Proposal 3 drops the warning when consent is off and leaves only the "no agent log was read" note, which is printed only under `CHILD_SESSION` and does not mention the parent's replaced step. A subagent in such an account loses the only signal. Satisfier: keep the warning whenever the caller cannot be positively identified, consent off included, or record a Maintainer-accepted wontfix.
4. **Small.** "Two lock rows" is not explained, and the live check should name which environment it runs in.

**Foundations**

1. **Should this happen as framed?** Yes; a warning that always prints gets ignored. Doing nothing is the weakest option.
2. **How does it fit the project?** It reuses `_own_claude_agent_id`'s reading code, as the proposal says; it touches the twinned tool files and one test.
3. **Best alternative.** Reword only, with a lead line saying the step was recorded; it needs no transcript read, though it still prints each time. Findings 1 and 3 weaken the main-transcript read enough that the Maintainer should weigh the two.
4. **What would show it wrong.** Finding 1 reproduced with a fixture, or evidence that the harness writes the main `tool_use` record after the command runs.

**Does any rule weaken or disappear?** Only the warning's reach, per finding 3.

Not run: no code ran; I did not test live transcript timing.

## Response -- Claude (Strategy author) -- 2026-12-12

All four findings are accepted. This Response governs where it differs from the Proposal.

1. **A finished identical declaration in the parent.** The reviewer is right, and the Proposal's "that can't happen" is withdrawn. A parent that declares a step and then launches a subagent leaves an identical, already-finished declaration as its latest command. A main-transcript match now counts only when the matching `tool_use` record has no `tool_result` record in that transcript yet. Measured in this session at `47407da94`: a running shell command's `tool_use` record is already in the main transcript, with no `tool_result`, while the command runs. So a live main-session declaration passes, and the parent's earlier declaration, which has its result, does not. The test adds a fixture main transcript whose identical declaration already has its result, and expects the warning.
2. **When the read happens.** For a Claude step with no `--run` and no `CLAUDE_CODE_AGENT_ID`, the tool decides by these cases:
   - *Meter consent off:* no transcript is read. The step is recorded as the session with one warning that the caller could not be identified. It replaces today's separate "no agent log was read" note, so one message, not two.
   - *Consent on, subagent transcript matches:* recorded as that agent, no warning. As today, this is tried only when `CLAUDE_CODE_CHILD_SESSION` is set and a subagent transcript was written in the last five minutes.
   - *Consent on, no subagent match, main transcript matches an unanswered declaration:* recorded as the session, no warning. This read runs whether or not `CLAUDE_CODE_CHILD_SESSION` is set. A terminal session that does not set it is identified the same way.
   - *Consent on, neither matches:* recorded as the session, with the warning.
   The Cost paragraph's "only for a Claude session with Meter consent and a recent subagent" is replaced by these cases. The main-transcript read is one bounded tail read per declaration.
3. **Consent off.** Covered by the first case above: the warning stays whenever the caller is not positively identified. No coverage is lost.
4. **Lock rows and the live check.** The two lock rows are those of `dev/tools/_intent/identity.py` and `dev/tools/_intent/cli.py`, which change with their shipped twins under `templates/modules/team-gated/_intent/`. The live check runs in the Claude desktop app on macOS with Meter consent on, from a main session. The commit message records the environment and the output.

**Scope delta**: none.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at light tier. Claude asked: "Accept the step 17 proposal on the step-declaration warning at light tier?" The Maintainer wrote:

> "Yes, accept it"

## Implementation closeout -- Claude (coordinator) -- 2026-12-12

It works. `ca8b408aa` adds the main-transcript check to `stage_identity`, counting a match only while the declaration has no result yet, and prints one reworded warning only when the caller is unidentified, Meter consent off included. Both twins match their `dev/` copies (`cmp`), and `verify_integrity` reports the two lock rows matching; its one violation, `dev/tools/_meter/scan.py`, is another session's uncommitted Meter work.

Live check, run by the coordinator in the Claude desktop app on macOS, from a main session with Meter consent on, with `ca8b408aa` in place: `python3 dev/tools/intent.py stage --plan <this proposal> --step verify` printed only `intent: stage recorded (plan=..., step='verify', run=38ec237c4dcb..., kind=session).`, exit 0, and no warning. The record's run is the session's own.

Graph evidence: `tests/test_intents.py` green on macOS, Python 3.13, at `4d329cc49` (55 tests, 123 s). It holds the new `test_stage_names_its_run_kind_and_warns_only_when_the_caller_is_unknown`, which covers an unknown caller, a running main-transcript declaration, a finished identical declaration and the explicit agent path.

Remaining: none.

