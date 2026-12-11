# A small reference model in several languages

**Author**: Claude Fable 5.2 (Strategy)
**Model**: Claude Fable 5.2 (`claude-fable-5-2`)
**Date**: 2026-12-07
**Status**: promoted (→ reference-model proposal and plans)
**Type**: design-exploration
**Surfaces this would feed**: the language-independent graph row in [`dev/PLANNING.md`](../../PLANNING.md) ([#114](https://github.com/MSUHydrogeology/cairn/issues/114)); the accepted [benchmarking guide](../../proposals/archive/2026-12-07-claude-benchmarking-guide.md) and [validation guide](../../proposals/archive/2026-12-07-claude-validation-guide.md) proposals

## Summary

Cairn should write one small one-dimensional groundwater flow model with a plot, and keep it in several languages. Each copy carries the same promises and the same tests, so it gives Cairn two things it lacks: a test bed for the test graph in each language, and a worked suite of verification, validation and benchmarking cases to develop the two guides against. The Maintainer set the scope on 2026-12-07: a folder in Cairn that the release does not ship, for Cairn development only, on the Mac only. The Python and MATLAB copies were built that day for v0.10.1; the other languages are v0.11 work. This note authorizes no work.

## The question

The Maintainer, 2026-12-07: "Would it be feasible for us to create a relatively simple scientific software codebase (or fork one), and then translate it into ten or so agreed-upon languages, and then make sure we have a testing framework that works in each?" Then: "So, maybe a 1-D groundwater flow case, with some sort of visualization as well? Something to have a very small, but real, level of complexity?" And: "We can also use this to build a benchmarking, verification, and validation test suite to help guide our modules".

Later that day: "This should live as a folder in Cairn that we don't ship in the release. I'm open for suggestions about what that should be." "Let's just use MATLAB for now. We'll only do this on our Mac." "Adopters don't receive it. This is for Cairn development only." "I think we should build all languages at the same time, in v0.11." Then: "We are going to do the first two right now for v0.10.1."

## Method

I read, at Cairn `2532c7c7b`: the board, issue #114, the [promise-graph note](2026-11-30-claude-the-promise-graph.md) and the recommendation of the [benchmarking and validation note](../2026-12-07-claude-benchmarking-and-validation.md).

On the Mac I checked which language tools are on the command path: Python, MATLAB R2026a, gfortran, R, the C and C++ compilers, Java 11 and Node were there. Julia 1.13.4 and Rust 1.100.1 were installed later that day, and I ran a one-line program in each. For "Where it lives and what is built" I read, on `0.10.1-dev` at `d6f1973f9`, the accepted reference-projects proposal, its plan's evidence and the built folder.

Not done: I ran no test and no model, and did not check that each of the other tools works. I did not check which result formats each language's test tool can write, or look for an existing small model to fork. The language list comes from general knowledge, not a survey. The recommendation is wrong if the copies cannot be held to the same answers within a stated tolerance.

## Findings

1. **The graph has no test bed outside Python.** The board says its tests and runner are Python and pytest only. Issue #114 reports an adopter whose 269 MATLAB test files the graph never selects, runs or records.
2. **The two guides have no case to be developed against.** Both centre on synthetic cases (small made-up inputs whose correct answer is known in advance). Today's cases sit in adopters' projects, whose data is private.

## The model

Write it new. A fork brings a licence, a history and more code than the purpose needs.

- **What it solves.** Water level (head) along a line of aquifer over time. Each end is a fixed head, set on the boundary face, or a fixed flow. There is recharge from above and one pumping well.
- **Two zones.** The aquifer has two zones of different hydraulic conductivity (how easily water moves through it). Treating the join correctly is the small but real complication.
- **Implicit time stepping.** Each step solves a small set of linked equations. The solver is about 20 lines and tests a translation well, because some languages count array positions from 1 and others from 0.
- **Files.** It reads one small settings file and writes heads to a plain table file. Every copy uses the same two formats.
- **Size.** As built, 350 lines of Python and 216 of MATLAB, tests not counted. My estimate was 300 to 500.
- **Left out.** Two or three dimensions, nonlinear flow and parameter fitting.

## The suite

Each case is a promise in the model and a test that guards it, the same in every language.

**Verification (is the equation solved right?).** Cases whose exact answer the code did not compute:

- Steady state with recharge: the exact head profile is a parabola, which the solver must reproduce exactly.
- Steady state across two zones: two straight lines that meet at the join.
- A sudden change in head at one end: a known formula over time, valid until the far end responds.
- Water balance: water in, minus water out, equals the change in storage, for any inputs.
- Convergence, on the transient case: halve the cell size and the error must fall at the method's stated rate.
- A limiting case: two zones with equal conductivity must match the one-zone answer.
- A mirrored aquifer must give the mirrored answer.

**Validation (is it the right science?).** A synthetic model has no field data, so the suite makes its own: a finer run with extra detail stands in for the real aquifer, and noise from a recorded seed is added to its heads. It puts the guide's design questions to use: the measure of fit is stated before the run, and the data used to fit is kept apart from the data used to judge. No copy fits parameters: the specification fixes the simpler model. This shows the procedure, not that the model is right about any real aquifer.

**Benchmarking (how fast and how large?).** One size setting controls the number of cells and time steps. Each timed run also checks the water balance, so a faster run is not a wrong one. Each copy is compared with its own earlier numbers, not with other languages.

**The plot.** Head along the line at several times, with the exact answer drawn over it. Every copy writes the same table file. Languages with standard plotting, such as Python, R, MATLAB and Julia, draw the figure themselves; the others, such as C and Fortran, use one shared script. Tests check the numbers and labels that go into the figure, not its pixels.

## How it tests the graph

Every copy holds the same promises, so one question can be asked in each language: does the same edit select the same tests? If a change to the solver's promise selects the solver's tests in Python and nothing in Fortran, the Fortran reader has a defect.

A translated test can pass for the wrong reason. Each test is therefore shown to fail when the code it guards is broken on purpose.

## Where it lives and what is built

The model is in a `reference-model` folder at the repository root, by the Maintainer's Decision on the reference-projects proposal (2026-12-07). The folder is on `0.10.1-dev` and reaches this branch at the merge.

- **Why the root.** The release ships only the paths on its keep list, and Cairn's graph walks only its configured roots. A root folder is outside both with no new rule.
- **Layout.** One specification and one set of case files serve every language. Each language is a standalone project in its own folder, with its own tests and benchmark. A new language adds one sibling folder.
- **Where it runs.** Each project is copied from a named Cairn revision into its own local Git repository, with the graph tools installed there. Edits are made only in Cairn.
- **Evidence so far,** from the plan's record, which I did not rerun: Python passed 19 native test cases and MATLAB 11. The graph recorded passes for three Python test files. A MATLAB graph pass waits on the native adapter for issue #114.

## Options

Do nothing; one language at a time; or every language in one release. The Maintainer chose Python and MATLAB in v0.10.1 and the rest in v0.11.

## Recommendation

Done in v0.10.1: the specification was written and independently checked before either copy, and the Python and MATLAB copies were built. For v0.11:

1. Add the other languages, one sibling folder each. Build each from the specification and the case files, not from another copy, so a translation error is not inherited.
2. Accept a copy when its own tests pass within the specification's tolerance; answers differ in the last digits between languages, so copies are never compared byte for byte.
3. Use the copies as the test bed for issue #114's adapters, MATLAB first.

**The model grows.** The Maintainer, 2026-12-07: "We will then add to the reference model as needed to make sure our testing suite is correct. This reference model will be used for much future work." Each language plugin is tested on its copy.

**Residual risk.** Each addition is made in every language, so the copies can drift. Add to the specification and the case files first, then to every copy.

## Settled

The Maintainer, 2026-12-07: "That list of languages looks good to me. This should become Step 2 so that it is ready for subsequent steps. Yes, each language will get a corresponding plugin built."

1. **The other languages:** R, C++, Fortran, C, Julia, Java, Rust and JavaScript. SQL and Shell are left out: no numerical model is written in them.
2. **Ahead of benchmarking, validation and security,** which use the model. It was step 2 when the Maintainer said this; it is step 3 since the audits took step 1 the same day.
3. **Each language gets a graph plugin,** tested on its copy of the model.

## Outcome homes — 2026-12-10

The [eight-language proposal](../../proposals/archive/2026-12-07-claude-reference-model-in-eight-more-languages.md) and its archived plans record the model copies and plugins; the [v0.11 board](https://github.com/MSUHydrogeology/cairn/blob/v0.11.0/dev/PLANNING.md#v011) records their completion and the Python and MATLAB parity work. The [reference-model guide](../../../reference-model/README.md) describes the current shared cases and commands. The [benchmarking](../../plans/archive/2026-12-09-benchmarking-guide.md) and [validation](../../plans/archive/2026-12-09-validation-guide.md) plans record how the guides used the model. Separate adopter trials and wider studies remain in the [board's deferred follow-ups](../../PLANNING.md#deferred-follow-ups).
