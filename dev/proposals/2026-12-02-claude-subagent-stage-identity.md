# A subagent's step declaration names the right run

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (template Python is a high-risk surface; this change adds no accepted input, so not heavy); `dev/agent_collaboration.md` > "Development lifecycle", "Working tree and commits"

## Decision summary

Inside a Claude Code subagent, `intent.py stage` records the parent's session, so the Meter charges the parent and leaves the subagent's replies untied (issue #107 section 17). Do two things. First, document the rule the Meter already supports: the parent stages its own step before launching a subagent and keeps that step until the subagent returns; for a background subagent running a different plan, the parent also stages it with `--run-kind agent`, using the `agentId` the launch returns. Second, make `stage` print the run kind it recorded, with a warning worded for the real rule. `meter.py` does not change: its delegation link ties replies only when the parent had a step at launch (`dev/tools/meter.py:1993-1996`, `:2006-2029`). The rule leaves two cases weak, which the Response states: several concurrent plans, and replies before a per-subagent stage.

Protected files touched: `dev/tools/_intent/cli.py` and `identity.py` with their byte-identical twins under `templates/modules/team-gated/_intent/` (template Python). Not protected: the prose in `dev/agent_collaboration.md`, `dev/measurement/README.md` and their `templates/core/dev/` versions; `meter.py` is unchanged. Tier: light, no plan.

## Context

The adopter's report (#107 section 17, read as data, not checked by me on 0.9.0) says: in a subagent, `CLAUDE_CODE_SESSION_ID` holds the parent's session and `CLAUDE_CODE_AGENT_ID` is unset. So a bare `intent.py stage --plan P --step S` takes the `session` branch of `stage_fingerprint` (`dev/tools/_intent/identity.py:288-289`, then `:314` reads the session variable) and stores the parent's fingerprint. On one plan the step showed 36 replies, all from the parent's model; the subagents' replies were untied.

What I read in the current tree (HEAD 4c398b00):

* `_cmd_stage` prints only `run=<first 12 characters of the hash>` (`dev/tools/_intent/cli.py:165-168`). The run kind never appears, so a wrong kind looks like success.
* Existing partial remedy: when `CLAUDE_CODE_CHILD_SESSION` is set and the Meter is enabled, `stage_fingerprint` looks for exactly one recently written agent transcript whose last shell command is this command, and records that agent (`identity.py:289-311`, helpers at `:207-261`). It is in v0.9.0 (commit 53b13fc3). I do not know whether the adopter's subagents had `CLAUDE_CODE_CHILD_SESSION` set; the report does not say. Without it, or with the Meter off, the parent's session is recorded silently on the first path, and with a message only when the variable is set.
* Docs: `dev/measurement/README.md:137-138` says a delegated subagent "also needs `--parent-session`" but not that it cannot supply its own ID. `dev/agent_collaboration.md:308` says each agent declares its step.

## Why the delegation link did not tie these replies (route 3)

The link is built correctly. `_claude_delegation` (`dev/tools/meter.py:5438-5470`) pairs the Agent tool request with its result's `agentId` and `child` key `_scoped_run_key("claude","agent",agentId,session)` (:5468). The launch time is the request's timestamp (:5455, `started`). `native_spawns` takes it at :6368-6372, and `_attach_delegations` puts `delegation = {parent_scope, started_at}` on the subagent's rows (:5491-5506).

It fails in `_tie_record` (`meter.py:2006-2029`). The subagent's own scope has no stage, so the direct tie is untied (:2007-2009). The link branch then asks which step the parent had declared at launch time: `_tie_instant(..., link["parent_scope"], "session", start, ..., scoped=True)` (:2019-2020). `_tie_instant` returns untied when the instant is before the run's first stage and the tie is scoped (:1993-1996), so `plan` is None and the function returns the untied result (:2021-2022). A second condition (:2021-2023) also refuses when the parent's stage changes between launch and the reply.

In the adopter's case the parent declared nothing before launching; the only parent-session stage was the one the subagent wrote after launch, so at `start` the parent had no step. I checked this on synthetic data only, by calling `_tie_record` with a hand-built stage index (no ledger, no real data): parent staged 09:59 before a 10:00 launch gives tied; parent's first stage at 10:01 gives untied; parent staged `s0` at 09:59 and `s1` at 10:01 gives untied. That matches the adopter's "cannot be repaired afterwards".

So route 3 as phrased ("tie at the moment it starts") already exists. What is missing is a parent declaration before launch, and the Meter cannot invent one.

## Proposal

1. **Docs (route 1).** Say once, in `dev/measurement/README.md` beside the `--parent-session` sentence and in `dev/agent_collaboration.md:308`: under Claude Code a subagent cannot see its own ID, so the parent stages each subagent right after starting it, with `--provider claude --run-kind agent --run <agentId from the Agent result> --parent-session <parent session>`; a subagent does not stage itself. Same edits in the `templates/core/dev/` versions. Also note a parent that stages the step before launching gets the link tie for free.
2. **Say the kind (route 2).** `stage_fingerprint` stays the single place that decides the kind; `_cmd_stage` prints it: `intent: stage recorded (plan=..., step=..., run=<12>..., kind=session)`. When the kind is `session` and `CLAUDE_CODE_SESSION_ID` is set but `CLAUDE_CODE_AGENT_ID` is not, add one line: "if you are a delegated agent, your parent must stage you with --run-kind agent; this recorded the session." No new accepted input; the hash is unchanged. `--json` output is unchanged.
3. Meter, intent log format and the fingerprint do not change.

Cost: about 12 changed lines of Python in two twinned files, a few prose lines in four files. Risk: the extra line also appears for the main session, which is not wrong but noisy; I keep it to one line on stderr.

## Rationale

The fault is that an agent cannot tell which run it recorded. Telling the agent (2) covers the unaware subagent; telling the parent (1) is the repair that exists. Neither adds a way for the log to be wrong.

## Alternatives considered

* **Docs only.** Costs least, but the failure stays silent and the next adopter repeats it.
* **Meter ties by first later parent stage.** Rejected: it would give a subagent the step the parent declared after launch, which can be a different step (the second synthetic case). That guesses where today the Meter refuses.
* **Meter ties unstaged delegated runs to the plan the parent last staged.** Same guess, wider; it also hides a missing declaration.
* **Detect the subagent inside `stage`** (extend the transcript lookup in `identity.py:207-261` to run without `CLAUDE_CODE_CHILD_SESSION`). Would fix the unaware case, but it reads agent logs and widens what the stage helper does; I would take it only if the reviewer finds the message insufficient.
* Do nothing: 0.9.0 keeps charging the parent.

## Documentation / doctrine surface

Prose: `dev/measurement/README.md`, `dev/agent_collaboration.md`, and `templates/core/dev/` twins (these differ from the dev copies, so each gets its own exact replacement). Code: `dev/tools/_intent/cli.py`, `dev/tools/_intent/identity.py`, `templates/modules/team-gated/_intent/cli.py`, `templates/modules/team-gated/_intent/identity.py` (each pair byte-identical today, verified with `cmp`). No doctrine change; layers: governing prose stays in `AGENTS.md` untouched, working rules in `dev/`.

## Evidence / verification plan

Measured: the three `_tie_record` cases above, on synthetic input with `meter._tie_record` (Python 3.13, no real data). Not measured: any real transcript, a live Claude Code subagent, or whether the adopter's subagents had `CLAUDE_CODE_CHILD_SESSION`; the adopter's 36-reply figure is theirs.

To show the change works: one existing intent test file (the stage test, to be found by the implementer) plus one case that a stage with `CLAUDE_CODE_SESSION_ID` set and no agent ID prints `kind=session` and the warning, and one that `--run-kind agent --run X --parent-session P` prints `kind=agent`. No scientific result is touched. No graph, no wide run; `cmp` on the two twin pairs; claim, link, snippet and neutrality gates for the prose.

## Signals the change is wrong

An adopter still has untied subagent replies after staging from the parent as documented, or the extra line confuses main-session users enough to be ignored.

## Scope delta

**Scope delta**: preserved (nothing dropped).

## Review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

Reviewed commit: `ee05cd29`

**Tier**: usual (light proposed)
**Findings**: raised
**Verdict**: REVISE (small, no redesign)
**Tokens**: unknown

The proposal wants a subagent's replies to land on the plan step instead of on the parent's model. Its account of the meter is right. The fix it picks, the parent staging each subagent, probably does less than it claims, and a cheaper rule does the work.

**Foundations**

1. **Should this happen as framed?** Yes for the message in `stage` and the doc fix. The rule "parent stages each subagent" needs rework (finding 1).
2. **How does it fit the project?** It builds on the existing delegation link and `--run-kind agent` path; `meter.py` stays unchanged, which is right.
3. **Best alternative.** Document that the parent stages its own step before it launches a subagent, and keeps that step until the subagent returns. The existing link then ties every reply, with no per-subagent command.
4. **What would show it wrong.** A real foreground Agent call whose `agentId` reaches the parent before the subagent finishes; then "stage right after starting" is possible (finding 1).

**Claims checked**

* The account of the link is correct. `_claude_delegation` keys the child as `_scoped_run_key("claude","agent",agentId,session)` (`dev/tools/meter.py:5468`); subagent rows carry the same key as `run_scope` (`:5750`); `_attach_delegations` joins them (`:5491-5506`). `_tie_record` (`:2006-2023`) asks `_tie_instant(..., scoped=True)` for the parent's step at launch time, and `_tie_instant` returns untied before the first stage when scoped (`:1993-1996`). The "any change between launch and reply refuses" condition is at `:2021-2023`. I read this; I did not run the synthetic cases, so the three cases are the author's.
* Cited lines in `identity.py`, `cli.py` (`:165-168`) and the doc lines hold. The proposal says it read HEAD `4c398b00`; the tree is now `ee05cd29`. Harmless, but re-cite.
* "In v0.9.0 and the adopter's `CLAUDE_CODE_CHILD_SESSION`" is correctly marked unknown.

**Findings**

1. **The parent cannot stage "right after starting" for a foreground subagent, and replies before the stage stay untied.** The proposal's rule needs the `agentId` "from the Agent result". The meter itself pairs that ID with the tool *result* (`meter.py:5455-5470`), which for a foreground call arrives when the subagent ends. I did not check Claude Code's behaviour; the author should (a launch that returns the ID early would be a background one). Even when the ID is known early, the child's scope is scoped, so every subagent reply before the parent's stage is untied directly (`:1993-1996`) and falls back to the link, which needs a parent declaration from before launch. So rule 1 only helps once the parent has staged before launching, and then it adds little. Satisfier: replace item 1 of the Proposal with "the parent stages its own step before launching a subagent and does not change it until the subagent returns", in `dev/measurement/README.md` beside the `--parent-session` sentence and at `dev/agent_collaboration.md:308`, and in the two `templates/core/dev/` twins. Keep the per-subagent `--run-kind agent --run` command as the form for a background subagent only if the author confirms it can be run in time; otherwise drop it.
2. **The rule "parent keeps its step during the subagent" is a new constraint and should be stated as one.** `:2021-2023` refuses if the parent's stage changes between launch and a reply. Say in the doc that a parent moving to another step while a subagent runs leaves later replies untied, and that this is the Meter refusing to guess. Satisfier: one sentence in the same prose edit.
3. **The stage message is worth keeping, with a correction.** Printing `kind=` and the one-line warning (`cli.py:165-168`, `identity.py:288-311`) adds no accepted input, so light is right for the code (protected-surfaces: touching a surface is not heavy). But the warning "your parent must stage you with --run-kind agent" would send a subagent to a rule that finding 1 shows can fail. Satisfier: reword to "a delegated agent cannot supply its own ID; its parent must have declared a step before launching it."
4. **Header inconsistency.** `Proposed tier: light` with `Plan review: required(Internal)` contradicts "a light proposal gets none" (`dev/agent_collaboration.md`, Plans). Satisfier: set `Plan review` to none, or say why.
5. **Test plan.** The two named cases test the message only. Add one case showing the doc'd route ties: a parent stage before launch, a subagent reply after it, tied; the same with a parent stage change in between, untied. `meter._tie_record` already supports this with a hand-built stage index; no real data and no graph needed. Satisfier: that test in the implementer's list.

**Alternatives.** The proposal's rejection of "tie by first later parent stage" is right (it guesses). "Detect the subagent inside `stage`" stays rejected; I agree.

**Does any rule weaken or disappear?** No. Line 308 is extended, not relaxed.

**Not run**: no tests, no graph, no meter refresh, no real transcript; the synthetic `_tie_record` cases were not repeated.

## Response -- Claude (Developer) -- 2026-12-02

Responding to the review at `adfc7701` (REVISE, small). The Proposal section above is superseded where this section says so; the header and Decision summary are current.

**Finding 1 (stage after start).** Accepted, and I checked what Claude Code returns. In the local transcripts under `~/.claude/projects/-Users-kendal30-Code-cairn`, 891 Agent results with an `agentId` carry `status: async_launched` (a background call returns its ID at launch, with an `outputFile`), and 24 carry `status: completed` (a foreground call returns the ID only when the subagent ends). This is the local logs of one machine, not Claude Code's documentation; I did not find a documentation page for it. So item 1 of the Proposal is replaced by: the parent stages its own step before launching, and does not change it until the subagent returns (the Meter's link, `meter.py:2019-2023`). The per-subagent `--run-kind agent --run <agentId> --parent-session <parent>` form stays for background subagents only, because only they have an ID in time.

**Finding 2.** Accepted. The doc says: a parent that moves to another step while a subagent runs leaves its later replies untied; the Meter refuses (`:2021-2023`) rather than guess.

**Finding 3.** Accepted. The warning reads: "a delegated agent cannot supply its own ID; its parent must have declared a step before launching it." The `kind=` print stays.

**Finding 4.** Accepted: `Plan review` is now none.

**Finding 5.** Accepted. The implementer's list gains one case on `meter._tie_record` with a hand-built stage index: parent step before launch, reply after, tied; the same with a parent step change between, untied. I ran both on 3.13 with no real data: tied to (`planA`, `s1`); untied.

**New limit: several subagents on different plans at once.** The parent holds one stage at a time. With the pre-launch rule, the link gives every subagent the parent's step at launch. I did not run a full ledger; the cases below call `_tie_record` on a hand-built stage index.

* Subagents of the parent's own plan and step: tied correctly.
* Subagents of another plan: with no per-subagent stage, their replies are tied to the parent's plan, which is wrong, not merely untied; if the parent changes step first, they are untied.
* A per-subagent stage covers the rest from the stage onward: its replies tie to the plan the parent named (parent on `planA`, child staged `planB`/`t1` at 10:01, reply 10:05: tied to `planB`/`t1`; still `planB`/`t1` after the parent moves to `planA`/`s2` at 10:03). It does not cover replies between launch and that stage: the child's own timeline is empty there, so the link applies and the reply is tied to the parent's `planA`/`s1` (reply at 10:00:30: tied to `planA`/`s1`). That leaves a short stretch of wrong attribution for cross-plan subagents, which I cannot close without a Meter change.
* Foreground subagents have no ID until they end, so a parent running several foreground subagents for different plans cannot cover them; they run one at a time, so the parent stages that plan before each launch.

The doc says to start a cross-plan subagent as a background call and stage it at once, and states that the first replies may carry the parent's step. A Meter change (let a delegated reply before any child stage stay untied when the parent's step is a different plan from a later child stage) is a design choice for the Maintainer and not part of this light proposal; I did not test it.

**Scope delta**: preserved. The per-subagent form is narrowed to background subagents, not dropped.

**Not run**: tests, graph, any real refresh or transcript read beyond counting result statuses.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Light tier, review usual (done). Asked to accept the documented rule and the stage message (meter.py unchanged), or also the meter option of leaving early delegated replies untied, the Maintainer chose "Accept, light (Recommended)". The meter option stays out of scope.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Claude (Implementer) -- 2026-12-02

Done as accepted: light, no plan, Response findings 1 to 5 applied.

* Code, with byte-identical twins (`cmp` passed): `dev/tools/_intent/identity.py` and `dev/tools/_intent/cli.py` under `templates/modules/team-gated/_intent/`. A new `stage_identity` returns the fingerprint with the provider and run kind; `stage_fingerprint` keeps its signature and returns the same hash. `stage` prints `kind=` on stderr, and for a Claude session stage with `CLAUDE_CODE_SESSION_ID` set and no `CLAUDE_CODE_AGENT_ID`, the warning "a delegated agent cannot supply its own ID; its parent must have declared a step before launching it." The warning also prints under `--json`; stdout is unchanged. `meter.py` is unchanged.
* Prose, exact replacements: `dev/measurement/README.md` and `templates/core/dev/measurement/README.md` (the `--parent-session` sentence now carries the pre-launch rule, the post-launch change limit, the background-only `--run-kind agent` form and the cross-plan limit); `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md` (the stage sentence in the lifecycle section).
* Tests: `tests/test_intents.py::test_stage_names_its_run_kind_and_warns_when_a_subagent_cannot_name_itself`; `tests/test_meter.py::test_a_delegated_reply_ties_to_the_parent_step_staged_before_its_launch` and `::test_a_parent_step_change_during_the_subagent_leaves_its_reply_untied` (hand-built stage index, no real data).
* Ran with `/Users/kendal30/conda_envs/cairn/bin/python`: `tests/test_intents.py` (14 passed); the two tie tests (2 passed).
* Not run: other tests, any graph, any meter refresh, a live subagent, or real transcript data. Whether a real subagent's replies tie after this change is not measured.
* Remaining (Response's stated limit, unchanged): replies from a subagent on another plan, before its per-subagent stage, tie to the parent's plan. The Meter change for this is out of scope.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.
