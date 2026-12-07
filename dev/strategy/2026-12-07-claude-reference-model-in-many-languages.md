# A small reference model in several languages

**Author**: Claude Fable 5.2 (Strategy)
**Model**: Claude Fable 5.2 (`claude-fable-5-2`)
**Date**: 2026-12-07
**Status**: draft
**Type**: design-exploration
**Surfaces this would feed**: the language-independent graph row in [`dev/PLANNING.md`](../PLANNING.md) ([#114](https://github.com/MSUHydrogeology/cairn/issues/114)); the accepted [benchmarking guide](../proposals/2026-12-07-claude-benchmarking-guide.md) and [validation guide](../proposals/2026-12-07-claude-validation-guide.md) proposals

## Summary

Cairn should write one small scientific model, a one-dimensional groundwater flow model with a plot, and keep the same model in several languages. It is feasible. Each copy carries the same promises and the same tests, so it gives Cairn three things it lacks: a public test bed for the test graph in each language, a worked suite of verification, validation and benchmarking cases for the two guides, and an adopter with no private data. Translating is the cheap part. The cost is installing each language's tools on each machine and keeping the copies in step. Start with Python, MATLAB and Fortran, and add languages once the pattern holds. This note authorizes no work.

## The question

The Maintainer, 2026-12-07: "Would it be feasible for us to create a relatively simple scientific software codebase (or fork one), and then translate it into ten or so agreed-upon languages, and then make sure we have a testing framework that works in each?" Then: "So, maybe a 1-D groundwater flow case, with some sort of visualization as well? Something to have a very small, but real, level of complexity?" And: "We can also use this to build a benchmarking, verification, and validation test suite to help guide our modules".

## Method

I read, at Cairn `2532c7c7b`: the board, issue #114, the [promise-graph note](2026-11-30-claude-the-promise-graph.md) and the recommendation of the [benchmarking and validation note](2026-12-07-claude-benchmarking-and-validation.md).

Not done: I ran nothing. I checked no language's tools on any machine. I did not check which result formats each language's test tool can write. I did not look for an existing small model to fork. The language list and every line count below come from general knowledge, not a survey or a measurement. The recommendation is wrong if the first three copies cannot be held to the same answers within a stated tolerance.

## Findings

1. **The graph has no test bed outside Python.** The board says the graph reads promises from Python, Markdown and notebooks, and that its tests and runner are Python and pytest only. Issue #114 reports an adopter whose 269 MATLAB test files the graph never selects, runs or records. That is another project's code, with private data, so Cairn cannot use it as its own test case.
2. **The two guides have no worked example.** Both centre on synthetic cases (small made-up inputs whose correct answer is known in advance). Their examples today would have to come from the adopters' own projects, whose data is private.
3. **"A testing framework that works in each" has two parts.** The first is each language's own test tool; all the candidate languages have one. The second is Cairn's graph on top. Issue #114 sketches what that needs for each language: a reader for promises and guards in that language's comments, a way to find which files a test reaches, and a way to run the tests and read their results.

## The model

Write it new; do not fork. A fork brings a licence, a history and more code than the purpose needs.

- **What it solves.** Water level (head) along a line of aquifer over time. Each end is a fixed head or a fixed flow. There is recharge from above and one pumping well.
- **Two zones.** The aquifer has two zones of different hydraulic conductivity (how easily water moves through it). The code must treat the join correctly. This is the small but real complication.
- **Implicit time stepping.** Each step solves a small set of linked equations. The solver is about 20 lines and tests a translation well, because some languages count array positions from 1 and others from 0.
- **Files.** It reads one small settings file and writes heads to a plain table file. Every copy uses the same two formats.
- **Size.** 300 to 500 lines per language (estimate).
- **Left out.** Two or three dimensions, flow where the equation becomes nonlinear, and parameter fitting. Each adds lines without adding a new kind of test.

## The suite

The suite follows the guides' three ideas. Each case is a promise in the model and a test that guards it, the same in every language.

**Verification (is the equation solved right?).** Cases whose exact answer the code did not compute:

- Steady state with recharge: the exact head profile is a parabola.
- Steady state across two zones: two straight lines that meet at the join.
- A sudden change in head at one end: a known formula over time, valid until the far end responds.
- Water balance: water in, minus water out, equals the change in storage, for any inputs.
- Convergence: halve the cell size and the error must fall at the method's stated rate.
- A limiting case: two zones with equal conductivity must match the one-zone answer.
- A mirrored aquifer must give the mirrored answer.

**Validation (is it the right science?).** A synthetic model has no field data, so the suite makes its own: a finer run with extra detail stands in for the real aquifer, and noise from a recorded seed is added to its heads. The case then shows the guide's design questions in use: the measure of fit is stated before the run, and the data used to fit is kept apart from the data used to judge. It shows the procedure. It does not show that the model is right about any real aquifer.

**Benchmarking (how fast and how large?).** One size setting controls the number of cells and time steps. Each timed run also checks the water balance, so a faster run is not a wrong one. Each copy is compared with its own earlier numbers. Comparing languages with each other is not the purpose.

**The plot.** Head along the line at several times, with the exact answer drawn over it. Python, R, MATLAB and Julia have standard plotting; C, C++, Fortran and Java do not. Every copy writes the same table file. The four with plotting draw the figure themselves and the others use one shared script. Tests check the numbers and labels that go into the figure, not its pixels, which change with every font or library update.

## How it tests the graph

Every copy holds the same promises, so one question can be asked in each language: does the same edit select the same tests? If a change to the solver's promise selects the solver's tests in Python and nothing in Fortran, the Fortran reader has a defect. A project in one language cannot give that comparison.

A translated test can pass for the wrong reason. Each test is therefore shown to fail when the code it guards is broken on purpose.

## Options

- **Do nothing.** The graph's new language support is tried only on one adopter's MATLAB code, which Cairn does not hold.
- **Fork an existing model.** More realistic, but larger, licensed and without exact answers by design.
- **Python and MATLAB only.** Serves issue #114's first target and nothing after it.
- **One model, staged across languages** (recommended).

## Recommendation

1. Write the model, its promises, its suite and its plot in Python first, and freeze it.
2. Translate to MATLAB, the language of LHM's model core, and Fortran, the language MODFLOW is written in. Accept a copy when its own tests pass within a stated tolerance; answers differ in the last digits between languages, so copies are never compared byte for byte.
3. Use the three copies as the test bed for issue #114.
4. Add R, Julia, C++, C and Java in the order the graph work reaches them. SQL and Shell are widely used in science but are not languages a numerical model is written in; Rust or JavaScript could fill those places.

**Residual risk.** Ten copies drift unless the model stays frozen, since each change is made ten times. Tool installs differ by machine, and MATLAB needs a licence. Timings invite a contest between languages that teaches nothing about Cairn.

## Open questions

1. **Where it lives.** A folder in Cairn, or its own public repository that adopts Cairn. The second would also exercise install, upgrade and the Consumer on a project with no private data.
2. **The agreed list** of languages, and whether GNU Octave may stand in for MATLAB on a machine with no licence.
3. **Whether adopters receive it** as a worked example with the guides.
4. **Which release** takes the first stage: with issue #114, or after it.
5. **Which machines** hold which language tools.
