# Reference model in eight more languages, each with a graph plugin

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md` and `dev/rules/certifying-runs.md`

## Decision summary

Cairn writes the one-dimensional groundwater reference model again in R, C++, Fortran, C, Julia, Java, Rust and JavaScript, each in its own folder under `reference-model/`, and gives each language a graph plugin that runs that copy's native tests through the existing test graph, on the Mac only. The plugins share one launcher factored out of the MATLAB plugin, so a language adds a small description, not a new copy of the launch code. The work follows the [strategy note](../strategy/2026-12-07-claude-reference-model-in-many-languages.md) and the Maintainer's words in its Settled section. Not shipped to adopters: the model copies. Shipped, as opt-in module files like MATLAB's: the plugins.

Proposed paths: `reference-model/r/`, `reference-model/cpp/`, `reference-model/fortran/`, `reference-model/c/`, `reference-model/julia/`, `reference-model/java/`, `reference-model/rust/`, `reference-model/javascript/`, `dev/tools/test_graph_native.py` and one `test_graph_<language>.py` per language, with twins under `templates/modules/default-on/`. The plan names the rest.

## Context

On `0.10.1-dev` (not yet merged here) the plugin interface and two copies are done. The module test_graph_plugins.py in dev/tools holds a registry: each plugin names how to recognize a test file, how to read its `Promises:`, `Guards:` and `Calls:` header comments, and which launcher module runs it. Python (pytest) and MATLAB use it. The MATLAB launcher, `test_graph_matlab.py` (374 lines) with a 89-line MATLAB driver, takes the launcher from host settings, not repository settings, runs a fixed driver on only the selected tracked tests and accepts evidence only for the requested files with verified runtime, setup and driver. The Python and MATLAB copies passed 19 and 11 native cases, per the archived plan's record, which I did not rerun. The Maintainer's decisions of 2026-12-07 fix the scope: eight languages, the Mac only, a plugin each, ahead of the benchmarking, validation and security work that uses the model.

I read the specification's section headings and the plugin registry, and the first 60 lines of the MATLAB launcher. I did not read the launcher's remaining 300 lines or the runner's call sites, so how much of the launcher is language-neutral is an estimate the plan must settle. I have not run any language's tools.

## Proposal

**1. Translations.** Each language gets a sibling folder with a solver, a public run and plot entry, native tests and a benchmark, written from `SPEC.md` and `cases/`, not from another copy. A copy is accepted when its tests pass within the specification's tolerances (heads within 1e-9 m, for example); outputs are never compared byte for byte. The Python and MATLAB copies are the finished reference for scope, about 350 and 216 lines of source. Nothing is added to the specification unless a translation exposes an ambiguity; then the specification and cases change first, and every copy is checked against the change.

**2. One shared launcher.** Factor the language-neutral part of the MATLAB launcher into `dev/tools/test_graph_native.py`: bounded request and report, host-resolved toolchain, scrubbed environment, private checkout, exact-file and case inventory match, runtime and driver identity checks. MATLAB moves onto it first, and its existing evidence must still pass, so the shared part is proved on a language already working. Each new language then supplies only what differs: how to find its toolchain, how to build (C, C++, Fortran, Rust and Java compile; the others do not), the command that runs one test file and how to read its report. Doing the restructure now, not after eight copies exist, is the cheaper order.

**3. Declarations.** The registry reads `Promises:`, `Guards:` and `Calls:` in a file's opening comment block. Generalize that reader to take each language's comment marker (`#`, `//`, `!`, `/* */`, `--`) while keeping MATLAB's rules, so every language declares the same way and one edit selects the same tests everywhere.

**4. Test frameworks.** Use the framework the language already ships or standardly uses where it exists (for example, Julia's `Test`, Rust's built-in tests, Node's `node:test`, R's testthat, JUnit for Java), and a small committed harness for C, C++ and Fortran if no standard one reports per-case results cleanly. I have not checked which of these write a per-case result file, or whether Java's test library and R's testthat are installed; the plan checks first. Any download needs the Maintainer's permission, with filename, source and size, before it happens, and the plan prefers what is already on the Mac.

**5. Evidence on the Mac.** Extend the permanent reference verifier (verify_reference_graph.py in the tests folder, on 0.10.1-dev only) with one setting block per language. For each: run two unrelated guarded files, change and revert one committed case, and check that the right file is selected, goes stale, and returns to current. Across languages, check that the same case edit selects the same-named test in all ten. Break each solver on purpose and check its tests fail, so a translated test cannot pass for the wrong reason. Show a malformed or foreign report yields no pass, as for MATLAB. Runs over ten files go to the Maintainer first with host, file list and time, per the standing rule; the certifying-run path stays as the adapters plan set it.

**6. Order.** One plan per group, each one change a reviewer can hold: (a) shared launcher and MATLAB moved onto it; (b) JavaScript, Julia, Rust and R, whose tools run tests without much setup; (c) C, C++, Fortran and Java, which need a build step. A language that blocks (a missing toolchain, a framework that cannot report cases) stops its own plugin and the plan records it; the other languages go on.

## Rationale

The model alone tests nothing in the graph. The plugin alone has no real code to select against. Together they answer the question the strategy note set: does the same edit select the same tests in every language. The Maintainer chose all eight and "a corresponding plugin" each. Putting the shared launcher first keeps eight plugins from becoming eight 374-line copies, each a place to fix every future launch defect.

## Alternatives considered

- **One language at a time, across several releases.** Cheaper per step; but the shared launcher is shaped by the second and third language, and the Maintainer asked for v0.11.
- **Plugins without translations**, tested on toy files. Cheaper, but proves less: the Maintainer's 2026-12-07 clarification was a direct translation, not "a small project".
- **Copy the MATLAB launcher eight times.** Fastest first language, worst to keep.
- **Do nothing.** Issue #114 stays unanswered outside MATLAB, and the benchmarking and validation guides have one comparison language.

## Documentation / doctrine surface

Both test-graph module guides gain one short list of supported languages and the opt-in settings. `reference-model/README.md` lists the new folders. No doctrine, release rule or verdict rule changes. The model copies and their tests stay out of adopter packages; the plugin files join the `test-graph` install map.

## Evidence / verification plan

Measured so far: the counts above, from the archived plans and a read of the registry; no run by me. Each plan states its own commands. Scientific check for every copy: the specification's exact steady parabola and two-zone slopes, which the solver did not compute, which would catch a halved cell width or reversed flow sign; plus the water balance. Prose gates only for this proposal.

## Signals the change is wrong

A language needs more than a few dozen lines of its own beyond the shared launcher, or a plugin cannot tell a case's pass from a skipped case. Copies drift from the specification. Any plugin lets a repository setting choose the program that runs.

## Scope delta

None; this proposal carries the whole board row.

## Review -- Claude Sonnet 5.5 (Internal Proposal Reviewer) -- 2026-12-07

Reviewed commit: `b8b749c74`

**Tier**: the proposal asks for heavy and that stands unless the Maintainer lowers it. It does not say why. `agent_collaboration.md` > "Review rules" says test tooling is not a high-risk surface. Heavy needs a reason: either the launcher alters what a high-risk surface accepts, or outside input meets the system. Finding 3 is my candidate, because a compiler or build tool runs tracked project code on the host.

I read the proposal; the strategy note's title only; `AGENTS.md`; and, through `git show 0.10.1-dev:`, `test_graph_plugins.py` (127 lines), the whole of `test_graph_matlab.py` (374 lines), the verifier verify_reference_graph.py in the tests folder (130 lines), both reference `pyproject.toml` files, the test file lists and the archived plan's evidence lines. I ran no tools and no tests. The counts it cites check out: 374 and 89 lines, 19 and 11 native cases, about 350 Python source lines.

1. **The shared launcher is smaller than the proposal says, and the largest language-specific part is not named.** Part 2 says a language supplies only a toolchain finder, a build, a run command and a report reader. In the MATLAB launcher about half the lines are MATLAB-specific. They are `_launcher`, `_architecture`, `runtime_identity` (reads `VersionInfo.xml`), `_matlab_name` and namespace and private-folder binding in `_file_request`, the `.matlab7rc.sh` copy, and `_START`, which strips the search path to the install. The 89-line driver also checks inside MATLAB which file each test and guarded function was resolved from, and returns `Cairn:NativeOrigin` if the file is foreign. Every language needs its own version of that check, with its own shadowing route (Python's module path, Node resolution, Julia's load path, R's library path, the Java classpath, link order for C, C++ and Fortran). Satisfier: name the per-language driver and origin check in Part 2, and size it from the MATLAB driver. Then the "few dozen lines" signal is measurable, and the proposal says what happens when a language trips it.
2. **Evidence identity must cover the shared file.** `runtime_identity` records hashes of `test_graph_matlab.py` and the driver, and `_request` refuses if they differ. After the refactor, a change to `test_graph_native.py` that is not hashed would let old passing evidence stand for every language. Moving MATLAB onto it also changes its bridge hash, so "its existing evidence must still pass" means a fresh MATLAB run, not a reuse. Satisfier: Part 2 says the shared module's hash joins each language's identity, and that the MATLAB re-run counts as an Operator-host run (it needs the licence) and goes to the Maintainer first under the ten-file rule if it is over ten files.
3. **Build steps run project code, and Part 2 does not say how that fits the scrubbed environment.** MATLAB runs tests only. Compiling C, C++, Fortran, Rust and Java runs compilers and, for Cargo, Gradle, Maven or Make, may run build scripts, fetch dependencies, or write outside the private checkout. Julia, R and Node can fetch packages too. Plausible failure: the build step reaches the network or a user-level package directory, and the pass depends on something no commit holds. Satisfier: the proposal states that builds run offline in the private checkout from tracked files only, that each toolchain's identity is hashed as MATLAB's is, and that a language whose build needs a download stops and asks (the proposal already says this for a test library; say it for build too). This is also the reason to give for heavy.
4. **"Same edit selects the same-named test in all ten" is not true of the two copies that exist.** The probe in each `pyproject.toml` edits `cases/verification/series.json`. Python selects test_series.py; MATLAB selects testSteady.m, both in their tests folders. Each uses a different grouping (Python has `test_pump`, `test_recharge`, `test_refinement`, `test_series`, `test_demo`, `test_validation`; MATLAB has five files), and `SPEC.md` lets a suite group controls. Satisfier: pick the measure. Either fix a test-file roster that all ten copies follow, which means changing the finished Python and MATLAB copies, or say the check is "the edit selects the file that holds the `series` control, whatever its name", with each language's probe naming it.
5. **Dropping a blocked language is scope removal and needs the Maintainer.** Part 6 says a blocked language "stops its own plugin and the plan records it" while the others go on, and the Scope delta says "None". The Maintainer chose all eight. `agent_collaboration.md` > "Working tree and commits" requires the Maintainer's explicit allowance before removing accepted scope, and a reviewer cannot grant it. Satisfier: say a blocked language returns to the Maintainer with the cause, and keep "others go on" as the default for the rest.
6. **The cross-language output comparison has no owner.** `SPEC.md` (line 28) defines comparing run tables across languages: same rows, header, integer steps, heads within 1e-9 m. The proposal's acceptance (Part 1) compares each copy to analytic answers only, and says outputs are never compared "byte for byte". Independent copies can each pass their own tests and still disagree in row order or header. Satisfier: say whether one comparison of all ten run outputs against the Python copy is in scope, and where it lives. If it is not, say so, so the specification's rule is not read as checked.
7. **The declaration reader needs a stated rule for what comes before the header.** MATLAB's reader skips the `function` line and then reads the help block. Java has a `package` line and imports; Rust and Julia have `use` or `using`; C has `#include`; Fortran has `program` or `module`; Node may have a shebang or `'use strict'`. Plausible failure: a language's header is not read, the file declares no guards, and a changed case never selects it, with no error. Satisfier: Part 3 sets, per language, where the header sits, and requires a test file with no readable header to be refused, as MATLAB does for a malformed one.
8. **Plan (b) holds four translations, four plugins and four drivers.** At about 350 lines of source each plus tests, benchmarks and drivers, that is not one read for a reviewer. Satisfier: split (b) into two plans (for example JavaScript and Julia; Rust and R), with the shared launcher already proven by then. Add a one-line size estimate per language from the Python and MATLAB copies, so the Maintainer sees the cost before accepting.
9. **Small.** "Mac only" is not tied to behaviour. The MATLAB launcher already handles Linux and Windows, and the plugins ship to adopters. Say whether the new plugins refuse other hosts with a clear message or are untested there. The verifier's "setting block per language" is in practice a `[tool.cairn_reference]` block in each copy's own `pyproject.toml` plus its plugin settings; say so, so the plan scopes that file.

**Not checked:** whether any toolchain, test library or compiler is installed on the Mac (the proposal says it does not know either); the strategy note's Settled section; certification and the `install` map wiring; the plan-stage details.
