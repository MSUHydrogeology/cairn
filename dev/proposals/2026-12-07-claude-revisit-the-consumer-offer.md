# Revisit whether to offer the Consumer, after a larger adopter workflow

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light tier, no plan)
**Opened**: 2026-12-07
**Rules that apply**: dev/rules/protected-surfaces.md

## Decision summary

Cairn runs the Consumer (its pass that cuts redundant tests and rules) on one larger adopter workflow, records effort and safeguards against the record's two open questions, and then asks the Maintainer whether to offer it to adopters or keep it local. Nothing ships or changes in this proposal; the outcome is a record entry and a recommendation.

## Context

The record at [`dev/release/consumer.md`](../release/consumer.md#scientific-fixture-trial) says, after the 2026-12-04 trial in the public water-budget example: "Keep the Consumer local for now." The trial was small: two models, two matched pairs; one pair differed and the other tied; "the trial provides no comparable token or time measurement"; and the live pass and fixture show the checks "can reject a bad cut" but give "limited evidence about the effort and safeguards in a larger adopter workflow." The Consumer's safeguards are a high-risk surface; the module states who may change them. The v0.10.1 board also queues the post-tag pass, which is a separate row (step 0).

## Proposal

1. **Pick a workflow** with the Maintainer: a larger adopter (LHM or modflow_tools), with a reachable test or rule inventory. The adopter owner agrees first; adopter data stays private, so only counts and findings go in the record.
2. **Run it** under the Consumer module's own procedure with the same four checks, with the draft checklist and without it, using one model tier. Measure what the trial did not: tokens and wall time per candidate, the number of cuts proposed, refused and held, and how many a reviewer would restore.
3. **Record** the result under a new heading in `dev/release/consumer.md`, in the existing table and format, and keep collected inventories and run output local, as the record already requires.
4. **Conclude** with a recommendation (offer, offer with changes, or keep local) and the evidence for it. The Maintainer decides.

No safeguard is edited, loosened or bypassed. A run over ten or more files needs the Maintainer's yes on host, file list and time before it starts; this proposal does not give that yes. Test runs follow the board's rule for finished code (recorded through the graph runner).

**Cost to keep:** one record section. If the answer is "offer", offering is a separate proposal, since it changes what adopters receive.

## Rationale

The first trial could not support an offer or a refusal beyond "local for now". A larger workflow is where cost and the chance of a wrong cut are highest, so it is the fair test.

## Alternatives considered

- **Do nothing.** Leaves "local for now" permanent without evidence.
- **Offer now.** The record itself says the evidence is limited.
- **Retire the Consumer.** Not supported by any measurement; the Maintainer's v0.11 focus is to check what was built is well built and used, not to cut.

## Documentation / doctrine surface

`dev/release/consumer.md` gains a section. No module, rule or shipped file changes.

## Evidence / verification plan

Measured so far: nothing by me; the trial facts are from the record. The new run records tokens, wall time and counts, with the commit and machine for each, and an independent reader scores candidates before seeing their assignment, as in the first trial. The comparison with an expected value is the existing fault check: a deliberately wrong cut the checks must reject. It would catch a Consumer that passes a harmful cut. Prose gates only for the record edit.

## Signals the change is wrong

- The adopter's inventory is too large to run at an affordable cost.
- A bad cut passes the checks on the larger workflow.
- The numbers vary too much between candidates to compare.

## Decisions the Maintainer must make

1. **Which adopter workflow**, and whether its owner agrees.
2. **Cost ceiling** for the run (tokens or hours), so a runaway run is stopped, and the approval of the host, file list and time.
3. **When**: before or after the v0.10.1 post-tag pass (step 0)?

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `bf1293ff9`

**Tier**: light is fair: one record section, no file shipped, no safeguard changed.

I read the proposal, `dev/release/consumer.md` (the trial section and its Recommendation) and `dev/PLANNING.md` rows 0 and 5. I ran no tools. The quotes from the record match it.

1. **The design repeats the trial's weakness.** The first trial had two models and two matched pairs and could not separate the checklist's effect. This proposal does not say how many candidates, workflows or repeats it needs, nor what difference would count. Satisfier: state the sample (for example, N candidates, one model tier, with and without the checklist) and the result that would move the recommendation, or label the result another small trial.
2. **"In the existing table and format" does not fit.** The record's table has columns for test functions, words, gate minutes and removals; tokens, wall time per candidate and cuts proposed, refused and held have no column. Satisfier: say the new numbers go in prose under the new heading, as the first trial's did.
3. **Step 5's own requirements are unstated.** Candidate, host, file list and time need a yes from the Maintainer, and the adopter owner must agree first. Decision 2 asks for a cost ceiling; the proposal should say what happens at the ceiling (stop and record the partial result).
4. **"Test runs follow the board's rule for finished code" is unclear.** A Consumer run is not obviously a test run. Satisfier: say which commands, if any, go through the graph runner.
5. **Decision 3 is partly answered by the board.** Row 0 "run the Consumer's pass after v0.10.1" is queued and row 5 follows; both put this after the pass. Satisfier: state the board order as the default.

**Not checked:** that either adopter has an inventory of useful size, and whether the module's "same four checks" apply unchanged outside a Python test suite.
