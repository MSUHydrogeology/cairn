# Benchmarking guide: how well does the code perform?

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md` (the install and fidelity manifests change; it stays standard because it adds one file and changes no behavior of those surfaces)

## Decision summary

Cairn adds one short shipped guide that helps an adopter design its own benchmarking (measuring speed and memory against the code's own earlier numbers). What a project needs depends on many factors, so the guide sets out the questions to settle and a sound method, and makes no choice of scope, reference machine or order for the project. It is offered when a benchmark folder exists or a change or plan states a speed or memory effect. Driven by the science and well researched, its centre is designing appropriate synthetic benchmark cases. It is text only: no tool, no new check, and nothing in the test graph.

Proposed paths: `templates/modules/team-gated/benchmarking.md` (the module and its install wiring are the plan's to name).

## Context

The Maintainer, 2026-12-07: "'unit testing' 'benchmarking' and 'validation' are three separate ideas." The strategy note [Benchmarking and validation](../../strategy/2026-12-07-claude-benchmarking-and-validation.md) found that only modflow_tools has a benchmark practice (an opt-in pytest marker, about 30 s in all, wall time and peak memory written to JSON, a compare tool that flags a change over 25%, and a tracked baselines page naming commit and machine). LHM records each step's wall time with `--timings` and forbids overlapping runs while timing, but keeps no baseline. On 2026-12-07 modflow_tools had to move 76 ignored benchmark outputs out of `tests/` because they stopped the graph from recording ([#113](https://github.com/MSUHydrogeology/cairn/issues/113)). Nothing in Cairn today tells a project how to time its code.

## Proposal

One guide, about 400 words, with these parts:

1. **What it answers.** Benchmarking compares the code with its own earlier numbers, on the same machine and environment. It is not unit testing (does a piece behave) and not validation (is the science right); it is a measurement, and a measurement is noisy.
2. **Method.** Fixed cases at two or three sizes, so scaling shows; each repeated, with the noise measured before any threshold is set (for a run too long to repeat, such as a whole-model run, record the spread of the per-step times inside the one run and say the number is one sample); machine and environment recorded; overlapping runs never timed.
3. **Where things live.** Raw outputs stay outside Git and outside every test folder. Headline numbers, commit and machine go in a tracked baselines page. The guide carries its own two-line record shape (commit, environment, inputs, command, numbers), the same fields as the scientific-operator guide's private run record, so it does not need that guide installed.
4. **Who judges a slowdown.** The developer reports it; the Maintainer weighs the trade-off. A threshold flags a change, it never blocks one. modflow_tools' 25% is that project's figure, quoted as an example, not a default.
5. **Left to each project:** its cases, sizes, thresholds, tools and reference machine.

**Offer trigger.** The guide is offered when a benchmark folder or marker exists, or a change or plan states a speed or memory effect.

**Not in the test graph.** The graph picks the few tests a promise edit touches and stores pass or fail. A benchmark is a noisy number whose reference goes stale when the machine changes, which no promise hash sees. Putting it there would also put its outputs in a folder the graph walks, which is the #113 failure.

**What it touches.** One new template file and the module list that offers it, so the install manifest changes; no Python. **Cost to keep:** one page, reviewed when a project's practice differs from it.

## Rationale

Without the guide, an agent asked to "make it faster" has no stated way to show it did. The guide gives the same method to every adopter and puts the one working practice (modflow_tools') where others can use it.

## Alternatives considered

- **Do nothing.** Each project invents its own; the next ignored-output problem repeats.
- **Guide plus a compare tool.** Deferred: one adopter has a tool. Revisit when a second needs the same one.
- **Put it in the test graph.** Rejected, as above.
- **Merge with the validation guide.** Rejected: they share only the run record, which already ships.

## Documentation / doctrine surface

A new shipped template (descriptive layer for adopters), the module list, and a one-line pointer from the scientific-operator guide. No change to `AGENTS.md`, the rationale or any rule file. It adds a shipped file, so the install manifest and fidelity manifest change, which is why the tier is standard rather than light. Doc tier routing follows [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured so far: nothing by me. Every number above comes from the strategy note, which read the adopters' documents and ran nothing. The plan will check the guide against modflow_tools' baselines page and compare each figure the guide quotes with its source. The implementer runs the prose gates (`tests/check_cairn.py`) and the scaffold `--manifest` dry run; no test suite is needed for text. It touches no scientific result.

## Signals the change is wrong

- A second adopter's timing practice fits none of the five parts.
- Agents read the guide's thresholds as pass or fail gates.
- No project opens the guide after two releases.

## Decisions the Maintainer must make

1. **Scope** (strategy note, question 3): does benchmarking cover whole-model runs (LHM's step timings) as well as code components (modflow_tools leaves the MODFLOW solver out by design)? Recommendation: both, with whole-model runs recorded as one sample and the guide saying which the project chose; answer "components only" to drop the whole-model sentence.
2. **Reference machine** (question 5): which machine holds a project's baseline when agents work on several? Recommendation: the project names one and the baselines page records it.
3. **Order**: this guide second, after validation, as the note recommends. The board numbers benchmarking step 2 and validation step 3, so the board rows would need re-ordering if you agree; say so if you want benchmarking first.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `bf1293ff9`

**Tier**: standard is fair: one new shipped file changes the install and fidelity manifests, with no code.

I read the proposal, the strategy note, `dev/PLANNING.md` rows 2 to 3, `templates/modules/team-gated/scientific-operator.md` and `dev/rules/protected-surfaces.md`. I ran no tools or tests. I did not recheck the adopter figures (about 30 s, 25%, 76 outputs, #113); they are the note's, from documents only.

1. **Decision 1's recommendation fights the method.** Part 2 asks for fixed cases at two or three sizes, each repeated, with noise measured first. A whole-model run (LHM's step timings) can take hours and cannot be repeated that way. Satisfier: one sentence in Method saying what "repeated" and "noise" mean for a run too long to repeat (for example, record the spread of the per-step times inside one run, and say the number is one sample), or scope the guide to components and make Decision 1 "components only".
2. **The offer trigger uses Cairn's own vocabulary.** "A proposal claims a speed or memory change" fits Cairn's `dev/` tree; a light adopter may have no proposals. Satisfier: reword to the adopter's event ("a change or plan states a speed or memory effect").
3. **A hidden dependency on the Operator guide.** Part 3 says the run record "is the one the scientific-operator guide already ships" (it does: "Private run record" in that file). But the trigger can offer the benchmarking guide to a project that never installed the Operator guide. Satisfier: the guide carries a two-line record shape of its own, or the module list ties the two.
4. **Copying modflow_tools' 25% flag.** The guide says noise is measured before any threshold is set, yet the one worked example is a fixed 25%. Satisfier: say the figure is that project's and not a default.
5. **"Rules that apply: bright lines only" is incomplete.** The manifests are named in `dev/rules/protected-surfaces.md`. Satisfier: list it in the header, with the reason it stays standard (new file, no behavior change to the surface).
6. **Order.** The board numbers benchmarking step 2 and validation step 3; this proposal and the note put validation first. Decision 3 asks, which is right; note the board row will need re-ordering if the Maintainer agrees.

**Not checked:** word count (about 400), the baselines-page claim against modflow_tools itself, and the module-list wiring (the plan's job).

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All six findings accepted. 1: the Method now says what repeating and noise mean for a run too long to repeat, and Decision 1 offers "components only". 2: the trigger now reads "a change or plan states a speed or memory effect". 3: the guide carries its own two-line record shape. 4: the 25% is labelled that project's example. 5: the header lists `dev/rules/protected-surfaces.md` and the reason for standard. 6: Decision 3 notes the board re-order.

## Maintainer addition -- 2026-12-07

The Maintainer, verbatim, after reading the three decisions on scope, reference machine and order: "This should help adopters design benchmarking. What they need depends on a lot of factors. None of those decisions are something to make here."

Folded in: those three decisions are withdrawn from the Maintainer's list, and nothing is asked of the Maintainer here beyond accepting the proposal. The guide's purpose is to help an adopter design its benchmarking. Concretely, the guide poses each as a question for the project to answer and record, and answers none of them: whether it times whole-model runs, code components or both (with the method above for a run too long to repeat); which machine is the reference and how that is recorded; and whether it benchmarks before or after its validation work. The "recommendations" in the earlier decisions list (both scopes; one named machine; second after validation) are withdrawn and are not the guide's content. The earlier Decisions section and the board's step order are left as written history; the board needs no reorder from this proposal.

## Maintainer addition -- 2026-12-07 (second)

The Maintainer, verbatim: "This should be focused around designing appropriate synthetic tests, for instance."

Folded in: the guide is focused on designing appropriate synthetic benchmark cases, on top of the first addition above (it helps adopters design benchmarking and decides nothing for them). Concretely it helps a project build a synthetic case whose size it controls and whose answer it knows, so a timing is of the code and not of changing data: sizes chosen to show scaling, content fixed or generated from a seed, a check that the case still gives its known answer so a "faster" run is not a wrong one, and the guide says what such a case cannot show (real-data behaviour). The Method part keeps the repeat and noise rules; the real-case use (a whole-model run) stays a question each project answers. Nothing new is asked of the Maintainer.

## Maintainer addition -- 2026-12-07 (third)

The Maintainer, verbatim, asked whether the validation guide should likewise help adopters design their validation: "Yes, the validation guide should be exactly that. Both it and the benchmarking guide should be driven by the science. They should be well-researched and offer clear structures to help the adopters design their own implementations, and identify appropriate cases to develop,"

Folded in, following the revised design note (`c64055381`, `1bcaa7cf9`): the guide is driven by measurement science and gives a clear structure to design with: the claim the number supports (speed, memory, scaling), the case, the method, the comparison, where results live. Synthetic cases stay the centre (a size the project controls, content fixed or seeded, a check that each run still gives the known answer, a stated boundary of what the timer includes, and what such cases cannot show). The method part follows published practice: warm-up, repeats, noise measured before any threshold, the spread reported and not only the best run, machine and environment recorded, no overlapping runs. The guide draws on the sources the note lists: Hoefler and Belli (SC15, 2015), Georges, Buytaert and Eeckhout (OOPSLA 2007), Mytkowicz et al. (ASPLOS 2009) and Kalibera and Jones (ISMM 2013). The note checked their index records and abstracts, not the full texts, so the guide's author reads each in full before relying on a passage. It remains a design guide that sets no project's answers; no decision is asked of the Maintainer.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "Use the standard verification and validation split; accept 4, 5 and 8"

This settles:

- The proposal is accepted at its proposed tier (standard), as it now stands, with the Maintainer additions above folded in.
- In the coordinator's numbered list, this is item 4.
- The first clause of the quote answers the vocabulary question in the validation guide's Decision, not this one.
