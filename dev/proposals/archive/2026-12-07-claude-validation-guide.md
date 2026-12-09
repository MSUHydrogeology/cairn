# Validation guide: does the code meet its scientific objectives?

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md` (the install and fidelity manifests change; it stays standard because it adds one file and changes no behavior of those surfaces)

## Decision summary

Cairn adds one shipped guide that helps an adopter design its own validation, driven by the science and well researched: a clear structure (objectives, the check that judges each, its reference) across three checks (solved right, unchanged, right science), centred on identifying and designing appropriate synthetic cases, meaning small made-up inputs whose correct answer is known in advance. It draws on published verification and validation practice, decides none of the project's choices, ships as text with no tool or pass-or-fail gate, and keeps validation runs out of the test graph. The Maintainer chose the standard split: "verification" means solved right and "validation" means right science.

Proposed paths: `templates/modules/team-gated/validation.md` (the module and its install wiring are the plan's to name).

## Context

The Maintainer, 2026-12-07: "'unit testing' 'benchmarking' and 'validation' are three separate ideas." Issue [#19](https://github.com/MSUHydrogeology/cairn/issues/19) asks for the same gap to be closed. The strategy note [Benchmarking and validation](../../strategy/2026-12-07-claude-benchmarking-and-validation.md) read LHM and modflow_tools and found:

- Both already treat "solved right" as code: LHM checks a water balance each hour and five exchange identities each day; modflow_tools' `diagnose` judges a run's mass-balance error against a limit.
- Known-solution cases are missing in both: LHM lists five analytic solutions and two intercomparisons, all to-do; I found none in modflow_tools (search incomplete).
- "Did the answer change?" is solved and shipped: the scientific-operator guide's result check, with tolerance and allowed differences.
- Scoring against observations is a scorecard a scientist reads (LHM's `postprocess --snow`), not a test.

What no project is asked to do today is state its scientific objectives.

## Proposal

One guide, about 500 words, built on the three checks:

1. **Solved right (verification).** Conservation and bound checks in the code, plus small known-solution cases. Reference: the equation's own answer. A miss is a defect.
2. **Unchanged (regression).** A pointer to the shipped result check. No new text.
3. **Right science (fit).** A scorecard against observations. Metrics and thresholds are stated before the run; several thresholds are scored where the choice is arbitrary; missing data count as missing; data used to fit the model are kept apart from data used to judge it. That last point is Cairn's advice from standard practice, not an adopter's practice, and I have no reference to cite; the guide labels it so and says what to do when the data are too few to split (state it, and treat the fit as untested on held-out data). Raw scores stay in the private run location; a tracked summary carries only approved non-private facts. A scientist, not an agent, accepts a poor fit, and the acceptance goes in the run record, in a line saying who accepted it and why.

**The objectives list.** One short table in the project's own records: objective, the check that judges it, the reference, who accepts a miss (recorded in the run record). The guide supplies the table shape; the content is the project's.

**Offer trigger.** The guide is offered when the scientific-operator guide is in use, or observation data or a comparison command exists.

**Not in the test graph.** A validation run touches most of the code, takes minutes to days, and is judged against a reference that goes stale when observations change. The graph stores pass or fail for a few selected tests and cannot see that. Small known-solution cases that run in seconds may still be ordinary tests guarding a promise such as "conserves mass"; whether they may is decision 2 below.

**What it touches.** One new template, the module list, and a pointer in the scientific-operator guide. No Python. **Cost to keep:** one page; the risk is that the objectives list becomes paperwork, so the guide asks for one line per objective.

## Rationale

A wrong number is science's main risk, so validation goes first. Naming the three checks lets a project say which one it lacks, and the objectives list makes "does it do what we said" a thing that can be asked.

## Alternatives considered

- **Do nothing.** The Operator guide covers regression only; nothing asks for objectives.
- **Pass-or-fail gates on scores.** Rejected: a fixed threshold becomes a target to tune against (LHM's snow design guards against exactly this).
- **A validation tool.** Rejected for now; two adopters need to want the same one first.
- **Put it in the test graph.** Rejected: see above.
- **One framework with benchmarking.** Rejected: they share the run record only.

## Documentation / doctrine surface

A new shipped template, module list entry, install manifest and fidelity manifest change (hence standard), and one pointer line in the scientific-operator guide. No change to `AGENTS.md`, rationale or rule files. Routing per [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Numbers above are the strategy note's, which read documents and ran nothing. The plan will recheck each adopter fact against the source it cites, and run `tests/check_cairn.py` and the scaffold `--manifest` dry run. No test suite for text. One scientific check belongs in the guide's own worked example: a known-solution case compared with a value the code did not compute, which would catch a reversed sign or a unit slip. The guide must state that example, not claim it works until an adopter runs it; the plan's acceptance step requires that run.

## Signals the change is wrong

- A project writes the objectives list once and never opens it again.
- A third adopter's checks fit none of the three categories.
- Scientists read "solved right" as "validated".

## Decisions the Maintainer must make

1. **Words** (note, question 1): adopt LHM's split, where "verification" means solved right and "validation" means right science, or use "validation" for all three? Recommendation: LHM's split, since it is the established usage.
2. **Known-solution cases** (question 2): may small ones sit in the test graph as promises, or must every one stay outside? Recommendation: fast ones may, long ones run as Operator runs.
3. **Acceptance** (question 4): does a release state its validation status in its notes? (The guide already places the scientist's acceptance in the run record.) Recommendation: release notes state it only for a release that claims skill.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `bf1293ff9`

**Tier**: standard is fair for the same reason as the benchmarking guide (new shipped file, manifests change, no code).

I read the proposal, the strategy note's validation section, `templates/modules/team-gated/scientific-operator.md` and the board rows. I ran no tools or tests. The adopter facts are the note's, from documents; I did not recheck them.

1. **Title and Decision 1 disagree.** The title, summary and file name use "validation" for all three checks, but Decision 1 recommends LHM's split, where "verification" is solved right and "validation" is right science. If the Maintainer accepts the recommendation, the guide's name, the "Signals" line ("read 'solved right' as 'validated'") and the summary all change. Satisfier: settle Decision 1 before the plan, and say in the summary which vocabulary the guide uses.
2. **The summary says "nothing in the test graph" but Decision 2 may allow it.** Part 1 and the "Not in the test graph" paragraph already say fast known-solution cases may be ordinary tests. Satisfier: reword the summary to "validation runs are not in the test graph; small known-solution cases may be".
3. **Held-out data is new doctrine with no source.** "Data used to fit are kept apart from data used to judge" is standard practice, but the proposal says neither adopter does it, so Cairn would be teaching a method it has not seen working. Scientific-validity lens: satisfier is a cited reference or a plain label ("Cairn's advice, not an adopter's practice"), and an adopter's note on what happens when the data are too few to split.
4. **"Who accepts a miss" is an agent duty with no home.** The table has a column for it, and Decision 3 asks where a scientist's acceptance is recorded. Without the answer the column will stay empty. Satisfier: name the record (the run record) in the guide's text, not only in the decision.
5. **Header omits `dev/rules/protected-surfaces.md`** though the manifests it names change. Satisfier: list it.
6. **The worked example is only promised.** The plan should require the example to be run by an adopter before the guide says it works; the proposal already says so, so carry it into the plan's acceptance step.

**Not checked:** the "none found in modflow_tools" search (the note calls it incomplete), the 500-word length, and #19's text against the guide.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All six findings accepted. 1 and 2: the summary now says which vocabulary follows decision 1 and that only small known-solution cases may be in the graph. 3: held-out data is labelled Cairn's advice, with the too-few-data case. 4: acceptance is named in the guide text and the run record; Decision 3 is narrowed to release notes. 5: header lists the protected-surfaces rule. 6: the plan's acceptance step requires an adopter to run the worked example.

## Maintainer addition -- 2026-12-07

The Maintainer, verbatim, asked whether the validation guide should likewise help adopters design their validation: "Yes, the validation guide should be exactly that. Both it and the benchmarking guide should be driven by the science. They should be well-researched and offer clear structures to help the adopters design their own implementations, and identify appropriate cases to develop,"

Folded in, following the revised design note ([note](../../strategy/2026-12-07-claude-benchmarking-and-validation.md), `c64055381`, `1bcaa7cf9`):

- **Purpose.** The guide helps an adopter design its validation and identify the cases to develop. It does not choose them.
- **Centre: solved right.** The guide helps a project pick case types whose exact answer the code did not compute and says what each catches and cannot: an analytic solution; a manufactured solution (choose the answer, derive the source term, check the code recovers it); a conservation, symmetry or bound identity; a limiting or degenerate case; a convergence test (the error falls at the method's stated order); a metamorphic relation for code with no exact answer; comparison with another code. For each case the project names the plausible error it would catch (a reversed sign, a unit slip, an off-by-one boundary), uses the smallest size that exercises it, fixes the tolerance before the run with its basis, and breaks the code on purpose once to show the case can fail.
- **Unchanged and right science** stay short: a pointer to the shipped result check, and design questions for fit (metrics stated before the run, several thresholds, missing data, fit data kept apart from judge data, who accepts a poor fit and where it is recorded).
- **Researched.** The guide draws on the sources the note lists: Oberkampf and Roy (2010), Roache (1998), Salari and Knupp (Sandia SAND2000-1444), Refsgaard and Henriksen (2004), Kanewala and Bieman (2014), Chen et al. (2018), Klemeš (1986) and Bennett et al. (2013). The note checked their publisher or index records and abstracts, not the full texts, so the guide's author reads each in full before the guide relies on a specific passage, and the guide cites by the record the note gives. This also answers the earlier finding that the held-out-data advice had no source.
- **Decisions.** Decisions 2 and 3 (small cases in the test graph; release-note status) are withdrawn as the Maintainer's and are posed in the guide as questions each project answers; my earlier recommendations on them are not the guide's content. Only decision 1 (words) remains; the Maintainer's words did not address it, and the recommended LHM split stands until they say otherwise.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "Use the standard verification and validation split; accept 4, 5 and 8"

This settles:

- The vocabulary (decision 1): "verification" means solved right, and "validation" means right science. This is the split the Maintainer named, which the proposal recommended.
- The proposal is accepted at its proposed tier (standard), as it now stands, with the Maintainer additions above folded in.
- In the coordinator's numbered list, this is item 5.
