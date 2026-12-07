# A small reference model in several languages

**Author**: Claude Fable 5.2 (Strategy)
**Model**: Claude Fable 5.2 (`claude-fable-5-2`)
**Date**: 2026-12-07
**Status**: draft
**Type**: design-exploration
**Surfaces this would feed**: the language-independent graph row in [`dev/PLANNING.md`](../PLANNING.md) ([#114](https://github.com/MSUHydrogeology/cairn/issues/114)); the accepted [benchmarking guide](../proposals/2026-12-07-claude-benchmarking-guide.md) and [validation guide](../proposals/2026-12-07-claude-validation-guide.md) proposals

## Summary

Cairn should write one small one-dimensional groundwater flow model with a plot, and keep it in several languages. Each copy carries the same promises and the same tests, so it gives Cairn two things it lacks: a test bed for the test graph in each language, and a worked suite of verification, validation and benchmarking cases to develop the two guides against. The Maintainer has set the scope (2026-12-07): a folder in Cairn that the release does not ship, for Cairn development only, on the Mac only, with every language built in v0.11. This note authorizes no work.

## The question

The Maintainer, 2026-12-07: "Would it be feasible for us to create a relatively simple scientific software codebase (or fork one), and then translate it into ten or so agreed-upon languages, and then make sure we have a testing framework that works in each?" Then: "So, maybe a 1-D groundwater flow case, with some sort of visualization as well? Something to have a very small, but real, level of complexity?" And: "We can also use this to build a benchmarking, verification, and validation test suite to help guide our modules".

Later that day: "This should live as a folder in Cairn that we don't ship in the release. I'm open for suggestions about what that should be." "Let's just use MATLAB for now. We'll only do this on our Mac." "Adopters don't receive it. This is for Cairn development only." "I think we should build all languages at the same time, in v0.11."

## Method

I read, at Cairn `2532c7c7b`: the board, issue #114, the [promise-graph note](archive/2026-11-30-claude-the-promise-graph.md) and the recommendation of the [benchmarking and validation note](2026-12-07-claude-benchmarking-and-validation.md).

On the Mac I checked which language tools are on the command path: Python, MATLAB R2026a, gfortran, R, the C and C++ compilers, Java 11 and Node are there; Julia and Rust are not. I read which folders the release builder leaves out and which folders Cairn's graph walks.

Not done: I ran no test and no model, and did not check that each tool found works. I did not check which result formats each language's test tool can write, or look for an existing small model to fork. The language list and every line count below come from general knowledge, not a survey or a measurement. The recommendation is wrong if the copies cannot be held to the same answers within a stated tolerance.

## Findings

1. **The graph has no test bed outside Python.** The board says its tests and runner are Python and pytest only. Issue #114 reports an adopter whose 269 MATLAB test files the graph never selects, runs or records; that project's code and data are not Cairn's to use as a test case.
2. **The two guides have no case to be developed against.** Both centre on synthetic cases (small made-up inputs whose correct answer is known in advance). Today's cases sit in adopters' projects, whose data is private.
3. **The graph needs three things per language**, by issue #114's sketch: a reader for promises and guards in comments, a way to find which files a test reaches, and a way to run that language's test tool and read its results.

## The model

Write it new; do not fork. A fork brings a licence, a history and more code than the purpose needs.

- **What it solves.** Water level (head) along a line of aquifer over time. Each end is a fixed head or a fixed flow. There is recharge from above and one pumping well.
- **Two zones.** The aquifer has two zones of different hydraulic conductivity (how easily water moves through it). Treating the join correctly is the small but real complication.
- **Implicit time stepping.** Each step solves a small set of linked equations. The solver is about 20 lines and tests a translation well, because some languages count array positions from 1 and others from 0.
- **Files.** It reads one small settings file and writes heads to a plain table file. Every copy uses the same two formats.
- **Size.** 300 to 500 lines per language (estimate).
- **Left out.** Two or three dimensions, flow where the equation becomes nonlinear, and parameter fitting.

## The suite

Each case is a promise in the model and a test that guards it, the same in every language.

**Verification (is the equation solved right?).** Cases whose exact answer the code did not compute:

- Steady state with recharge: the exact head profile is a parabola.
- Steady state across two zones: two straight lines that meet at the join.
- A sudden change in head at one end: a known formula over time, valid until the far end responds.
- Water balance: water in, minus water out, equals the change in storage, for any inputs.
- Convergence: halve the cell size and the error must fall at the method's stated rate.
- A limiting case: two zones with equal conductivity must match the one-zone answer.
- A mirrored aquifer must give the mirrored answer.

**Validation (is it the right science?).** A synthetic model has no field data, so the suite makes its own: a finer run with extra detail stands in for the real aquifer, and noise from a recorded seed is added to its heads. It puts the guide's design questions to use: the measure of fit is stated before the run, and the data used to fit is kept apart from the data used to judge. This shows the procedure, not that the model is right about any real aquifer.

**Benchmarking (how fast and how large?).** One size setting controls the number of cells and time steps. Each timed run also checks the water balance, so a faster run is not a wrong one. Each copy is compared with its own earlier numbers, not with other languages.

**The plot.** Head along the line at several times, with the exact answer drawn over it. Every copy writes the same table file. Languages with standard plotting, such as Python, R, MATLAB and Julia, draw the figure themselves; the others, such as C and Fortran, use one shared script. Tests check the numbers and labels that go into the figure, not its pixels, which change with every font or library update.

## How it tests the graph

Every copy holds the same promises, so one question can be asked in each language: does the same edit select the same tests? If a change to the solver's promise selects the solver's tests in Python and nothing in Fortran, the Fortran reader has a defect.

A translated test can pass for the wrong reason. Each test is therefore shown to fail when the code it guards is broken on purpose.

## Where it lives

Proposed paths: `dev/reference_model/`, with one folder per language, one for the written specification and one for the shared plotting script.

- The release builder leaves out `dev` and `tests` whole, so either keeps the model out of the release with no new rule. The `examples` folder ships.
- `tests` is the weaker choice: Cairn's graph and pytest would treat the model's test files as Cairn's own, and a new test file there runs on every certification host until listed otherwise.
- Under `dev`, Cairn's own graph reads the files as inputs unless the folder is carved out; the proposal settles that. The model needs its own graph settings either way.

## Options

Do nothing: the graph's new language support is tried only on one adopter's MATLAB code, which Cairn does not hold. One language at a time: lower risk at each step, and slower. Every language in v0.11: the Maintainer's choice.

## Recommendation

1. Write the specification first: the promises, the two file formats, the cases and their exact answers. Every copy is built from it, so an error in it is copied into every language. Settle it before any copy is written.
2. Build every copy in v0.11, on the Mac. Accept a copy when its own tests pass within a stated tolerance; answers differ in the last digits between languages, so copies are never compared byte for byte.
3. Use the copies as the test bed for issue #114.

**Residual risk.** The copies drift unless the model is frozen once they agree, since each change is made in every language.

## Open questions

1. **The folder's name.** The suggestion is above.
2. **The agreed list of languages.** Suggested ten: Python, R, MATLAB, C++, Fortran, C, Julia, Java, Rust and JavaScript. SQL and Shell are left out: no numerical model is written in them. Julia and Rust would need installing on the Mac.
3. **Which step of v0.11**, and whether the MATLAB work for issue #114 in v0.10.1 waits for the model.
