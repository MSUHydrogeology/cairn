# Revisit whether to offer the Consumer, after a larger adopter workflow

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light tier, no plan)
**Opened**: 2026-12-07
**Rules that apply**: dev/rules/protected-surfaces.md

## Decision summary

Cairn runs the Consumer (its pass that cuts redundant tests and rules) on modflow_tools (the Maintainer's choice), as its own item in step 8 of v0.11, apart from Cairn's own Consumer pass, as the entire Consumer pass over the project's whole inventory (not a sample), records effort and safeguards against the record's two open questions, and then asks the Maintainer whether to offer it to adopters or keep it local. Nothing ships or changes in this proposal; the outcome is a record entry and a recommendation.

## Context

The record at [`dev/measurement/consumer.md`](../../measurement/consumer.md#scientific-fixture-trial) says, after the 2026-12-04 trial in the public water-budget example: "Keep the Consumer local for now." The trial was small: two models, two matched pairs; one pair differed and the other tied; "the trial provides no comparable token or time measurement"; and the live pass and fixture show the checks "can reject a bad cut" but give "limited evidence about the effort and safeguards in a larger adopter workflow." The Consumer's safeguards are a high-risk surface; the module states who may change them. The v0.10.1 board also queues the post-tag pass, which is a separate row (step 0).

## Proposal

1. **Pick a workflow** with the Maintainer: a larger adopter (LHM or modflow_tools), with a reachable test or rule inventory. The adopter owner agrees first; adopter data stays private, so only counts and findings go in the record.
2. **Run it** under the Consumer module's own procedure with the same four checks (the module's checks may not all apply outside a Python test suite; the record says which did). Sample: four candidates at one model tier, two with the draft checklist and two without, on the one workflow. This is another small trial and is labelled so; it moves the recommendation only if the checklist pair differs from the no-checklist pair in cuts a reviewer would restore by at least two, or if any bad cut passes the checks. Measure what the first trial did not: tokens and wall time per candidate, and cuts proposed, refused, held and restored.
3. **Record** the result under a new heading in `dev/measurement/consumer.md`, in prose as the first trial's was (the existing table has no columns for tokens, time or cut counts), and keep collected inventories and run output local, as the record already requires.
4. **Conclude** with a recommendation (offer, offer with changes, or keep local) and the evidence for it. The Maintainer decides.

No safeguard is edited, loosened or bypassed. The adopter owner agrees first, and the host, file list and time need the Maintainer's yes before the run starts; this proposal does not give that yes. At the cost ceiling the run stops and the partial result is recorded as partial. Any test command the Consumer's checks run goes through the graph runner, recorded; the model sessions themselves are not tests.

**Cost to keep:** one record section. If the answer is "offer", offering is a separate proposal, since it changes what adopters receive.

## Rationale

The first trial could not support an offer or a refusal beyond "local for now". A larger workflow is where cost and the chance of a wrong cut are highest, so it is the fair test.

## Alternatives considered

- **Do nothing.** Leaves "local for now" permanent without evidence.
- **Offer now.** The record itself says the evidence is limited.
- **Retire the Consumer.** Not supported by any measurement; the Maintainer's v0.11 focus is to check what was built is well built and used, not to cut.

## Documentation / doctrine surface

`dev/measurement/consumer.md` gains a section. No module, rule or shipped file changes.

## Evidence / verification plan

Measured so far: nothing by me; the trial facts are from the record. The new run records tokens, wall time and counts, with the commit and machine for each, and an independent reader scores candidates before seeing their assignment, as in the first trial. The comparison with an expected value is the existing fault check: a deliberately wrong cut the checks must reject. It would catch a Consumer that passes a harmful cut. Prose gates only for the record edit.

## Signals the change is wrong

- The adopter's inventory is too large to run at an affordable cost.
- A bad cut passes the checks on the larger workflow.
- The numbers vary too much between candidates to compare.

## Decisions the Maintainer must make

1. **Which adopter workflow**, and whether its owner agrees.
2. **Cost ceiling** for the run (tokens or hours), so a runaway run is stopped, and the approval of the host, file list and time.
3. **When**: the board already puts the post-tag pass (row 0) before this; the default is after it. Say so only if you want otherwise.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `bf1293ff9`

**Tier**: light is fair: one record section, no file shipped, no safeguard changed.

I read the proposal, `dev/measurement/consumer.md` (the trial section and its Recommendation) and `dev/PLANNING.md` rows 0 and 5. I ran no tools. The quotes from the record match it.

1. **The design repeats the trial's weakness.** The first trial had two models and two matched pairs and could not separate the checklist's effect. This proposal does not say how many candidates, workflows or repeats it needs, nor what difference would count. Satisfier: state the sample (for example, N candidates, one model tier, with and without the checklist) and the result that would move the recommendation, or label the result another small trial.
2. **"In the existing table and format" does not fit.** The record's table has columns for test functions, words, gate minutes and removals; tokens, wall time per candidate and cuts proposed, refused and held have no column. Satisfier: say the new numbers go in prose under the new heading, as the first trial's did.
3. **Step 5's own requirements are unstated.** Candidate, host, file list and time need a yes from the Maintainer, and the adopter owner must agree first. Decision 2 asks for a cost ceiling; the proposal should say what happens at the ceiling (stop and record the partial result).
4. **"Test runs follow the board's rule for finished code" is unclear.** A Consumer run is not obviously a test run. Satisfier: say which commands, if any, go through the graph runner.
5. **Decision 3 is partly answered by the board.** Row 0 "run the Consumer's pass after v0.10.1" is queued and row 5 follows; both put this after the pass. Satisfier: state the board order as the default.

**Not checked:** that either adopter has an inventory of useful size, and whether the module's "same four checks" apply unchanged outside a Python test suite.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All five accepted. 1: the sample and the result that would move the recommendation are stated, and it is labelled another small trial. 2: results go in prose. 3: the owner's agreement, the yes, and the stop at the ceiling are stated. 4: only test commands go through the graph runner. 5: the board order is the default in Decision 3.

## Maintainer additions -- 2026-12-07

The Maintainer, verbatim, answering the three decisions in order. Workflow: "modflow_tools (the original home of Cairn, and the reason I built it)." Cost ceiling: "How would a cost limit for the run even be enforced? Just agree on a scope." Timing: "This should be a separate item on the list--in its current Step of v0.11. Not with Cairn's own pass."

Folded in:
- **Workflow: modflow_tools.** Decision 1 is answered. The adopter-owner agreement is the Maintainer's, who owns that project; the adopter's data stays private, so only counts and findings go in the record, as before.
- **Scope in place of a cost ceiling.** I agree a ceiling cannot be enforced, so it is dropped, and with it the earlier sentence that the run stops at a ceiling. Instead the run's boundary is a scope agreed before it starts: which part of modflow_tools' test and rule inventory the Consumer reads (a named set of test files or folders and rule files, with its count), four candidates at one model tier as in step 2, and a stop when each candidate has finished that scope. The scope, the host and the time are listed for the Maintainer's yes before the run, as the standing rule for a run over ten files requires; this proposal does not give that yes. Tokens and wall time are measured and reported afterwards, not capped. Decision 2 is answered by "agree a scope"; the scope itself is settled with the Maintainer at that point.
- **Timing: its own item, not tied to Cairn's pass.** Decision 3 is answered. This trial is a separate row in step 5 of v0.11 and does not wait on, or run with, the v0.10.1 post-tag pass (step 0). The board row is the coordinator's to word.

**Decisions still asked of the Maintainer:** accepting the proposal as amended, and later the scope and the run approval named above. The Maintainer has not yet ruled on acceptance, so the status stays `awaiting-decision`.

## Maintainer addition (further) -- 2026-12-07

Told that the run's scope was a named set of test and rule files with four candidates at one model tier, the Maintainer said, verbatim: "It should be the entire Consumer". The coordinator reads that as: the run on modflow_tools is the whole Consumer pass, not a four-candidate sample, and has asked the Maintainer to correct that reading if it is wrong; I follow the coordinator's reading until then.

Folded in, on that reading, replacing the scope and sample in the previous addition and in step 2 of the Proposal:
- **The run is the entire Consumer pass on modflow_tools**: the module's complete procedure and its four checks over the project's whole test and rule inventory, as Cairn's own passes were run, not a sampled subset and not four candidates. The checks that do not apply outside a Python test suite are stated in the record, as before.
- **No A/B comparison of the draft checklist.** The four-candidate design existed to compare the checklist with and without it. A whole pass does not repeat for that comparison; it runs once, with the Consumer as the module now stands, and the record says so. Whether the checklist helps stays an open question the pass does not answer.
- **What is still measured:** tokens and wall time reported afterwards, not capped; cuts proposed, refused, held and restored by an independent reader; whether any bad cut passes the checks. The recommendation (offer, offer with changes, keep local) rests on this one pass over a larger workflow, and the record labels it as one pass.
- **The approval.** The whole inventory is well over ten files, so the host, the file count and the time are listed for the Maintainer's yes before the run, and this proposal does not give it; with a whole pass the count and time estimate are the numbers to agree, in place of a scope.
- **Cost to keep** is unchanged, but the run itself is larger than the sample was; the Maintainer's earlier point that a ceiling cannot be enforced stands, so no ceiling is added.

**Decisions still asked of the Maintainer:** whether my reading of "the entire Consumer" is right (the coordinator has asked too); accepting the proposal as amended; and later the run approval with the whole-inventory count and time. Status stays `awaiting-decision`.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, you are right on the reading, and yes, I accept the proposal as amended."

This settles:

- The reading of "It should be the entire Consumer" is confirmed: the run on modflow_tools is the whole Consumer pass over the project's inventory, not a four-candidate sample. The Maintainer's words are the confirmation the coordinator asked for.
- The proposal is accepted as amended, at its proposed light tier, as it now stands.
- The run itself is not approved by this Decision. Before it starts, the host, the file count and the time estimate need the Maintainer's yes, as the proposal's approval section says.

## Run approval -- Maintainer (recorded by Claude Fable 5.2, Strategy) -- 2026-12-09

The numbers put to the Maintainer in chat, and the answer, verbatim.

- **Host**: "This Mac".
- **Files**: "Up to the 281 test files modflow_tools' test graph knows (294 by file name)".
- **Test time**: "Up to about 1 hour. The last whole run there took 58 minutes for 258 files on 2026-12-04. I expect less, because the pass reuses saved results and reruns only what it cuts."
- **The question**: "Shall I start both, with the Consumer run on those numbers?" ("both" is this run and the layout-page trial.)
- **The Maintainer**: "Yes!"

Told to the Maintainer before the yes, from counts I took that day on the project's checkout:

- The project is on Cairn 0.10.1 and has neither the Consumer module nor its checker, so the pass runs from Cairn's copy of the module. I had not tried the checker on that project's layout.
- The pass makes its cuts on a new branch in a second working folder (a Git worktree) of the project. Nothing merges; that stays the Maintainer's decision for that project.
- About 3,700 test functions predate the boundary tag, by a name search at that tag, against 2,424 in Cairn's first pass. 149 archived plan files exist at the newest tag, which is 1,941 commits back.
- The checkout had 31 uncommitted paths, none a test file, and 6 open plans.
- No Consumer pass has a recorded token or time figure, so agent time is unmeasured.

The yes covers a run within those three numbers. A run that would go past any of them stops and returns to the Maintainer. I ran no test and no pytest collection for these counts.

## Coordination note: the checker does not run on this project -- Claude Fable 5.2 (Strategy) -- 2026-12-09

The pass's runner (Claude Sonnet 5.5) stopped at step 1 and reported, from reading `dev/tools/consumer.py` without running it, that `consumer.py check` refuses this project. It requires `dev/modules/consumer.md`, `dev/tools/consumer.py` and `tests/security_manifest.py` at the start commit, and a `security` tier under `[tool.test_graph_roster]` in `pyproject.toml`. The project has none of these; it marks its security tests with a pytest marker. I have not verified the report against the code myself.

My decision, as coordinator: the pass goes on. Checks 2 and 3 are made by direct comparison of the two trees and collections and by the independent reviewer's own read, and the record says the checker could not run and why. It rests on this proposal's accepted sentence, "The checks that do not apply outside a Python test suite are stated in the record", and on what the Maintainer was told before the run approval. No Cairn file is copied into the project and no stand-in manifest or tier is made, because a stand-in would guard nothing of the project's own. No safeguard and no line of the module or checker changes. The module's "stop if a required check is unavailable" is not followed for these two checks on this run; the Maintainer may reopen that.

This is already a finding for the offer question: the checker reads Cairn's own layout, so an adopter cannot run it as built.

## Outcome -- Maintainer (recorded by Claude Fable 5.2, Strategy) -- 2026-12-09

The pass ran and its result is in the [Consumer record](../../measurement/consumer.md#adopter-pass-on-modflow_tools), with my recommendation to keep the Consumer local. The Maintainer, in chat, verbatim:

> Okay, I accept your recommendation to keep the Consumer local. I would like you to write a proposal to strengthen it, which we would implement now and then test in Cairn in v0.12 -- and again in another adopter's repo (maybe LHM). Also, the proposal should include the fixes needed to actually run there.

And, a moment later: "Make that part of Step 8".

This settles this proposal's question: the Consumer stays local. The second and third sentences are direction for a new proposal, not a Decision on it; that proposal gets its own review and Decision.

The pass's hand-back in the project is done, by the runner's report: the one rule cut the Maintainer accepted for that project is made, the evidence files are copied to the project's ignored measurement folder, and the worktree is removed. The pass branch remains, unmerged. Still open under this proposal: the independent reviewer's read of that one rule line. The proposal is archived when that is done.

The independent reviewer read the rule cut on the pass branch and reports that it matches the record: one sentence removed, the same sentence kept in the other section, and no live file naming it as a guard. Nothing is open under this proposal. The step 8 board row for strengthening the Consumer carries what follows.
