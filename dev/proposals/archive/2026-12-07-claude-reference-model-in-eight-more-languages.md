# Reference model in eight more languages, each with a graph plugin

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md` and `dev/rules/certifying-runs.md`

## Decision summary

Maintainer Decision, 2026-12-07: "For this reference model proposal, I accept it at the heavy tier."

Cairn writes the one-dimensional groundwater reference model again in R, C++, Fortran, C, Julia, Java, Rust and JavaScript, each in its own folder under `reference-model/`, and gives each language a graph plugin that runs that copy's native tests through the existing test graph, on the Mac only. The plugins share one launcher factored out of the MATLAB plugin, so a language adds a small description and its own driver, not a new copy of the launch code. Builds run offline from tracked files, and a blocked language returns to the Maintainer. The heavy tier is asked for because compilers run tracked project code on the host. The work follows the [strategy note](../../strategy/archive/2026-12-07-claude-reference-model-in-many-languages.md) and the Maintainer's words in its Settled section. Not shipped to adopters: the model copies. Shipped, as opt-in module files like MATLAB's: the plugins.

Proposed paths: `reference-model/r/`, `reference-model/cpp/`, `reference-model/fortran/`, `reference-model/c/`, `reference-model/julia/`, `reference-model/java/`, `reference-model/rust/`, `reference-model/javascript/`, `dev/tools/test_graph_native.py` and one `test_graph_<language>.py` per language, with twins under `templates/modules/default-on/`. The plan names the rest.

## Context

On `0.10.1-dev` (not yet merged here) the plugin interface and two copies are done. The module test_graph_plugins.py in dev/tools holds a registry: each plugin names how to recognize a test file, how to read its `Promises:`, `Guards:` and `Calls:` header comments, and which launcher module runs it. Python (pytest) and MATLAB use it. The MATLAB launcher, test_graph_matlab.py (374 lines) with an 89-line MATLAB driver, takes the launcher from host settings, not repository settings, runs a fixed driver on only the selected tracked tests and accepts evidence only for the requested files with verified runtime, setup and driver. The Python and MATLAB copies passed 19 and 11 native cases, per the archived plan's record, which I did not rerun. The Maintainer's decisions of 2026-12-07 fix the scope: eight languages, the Mac only, a plugin each, ahead of the benchmarking, validation and security work that uses the model.

I read the registry, the whole MATLAB launcher, both reference settings files and the specification's headings. I have run no language's tools and do not know which toolchains and test libraries are installed.

## Proposal

**1. Translations.** Each language gets a sibling folder with a solver, a public run and plot entry, native tests and a benchmark, written from `SPEC.md` and `cases/`, not from another copy. Source size is about 350 lines for Python and 216 for MATLAB; each plan states an estimate per language before it opens. A copy is accepted when its tests pass within the specification's tolerances (heads within 1e-9 m, for example). The specification's cross-language rule is also checked: after the copies pass their own tests, one Mac check in the verifier compares each copy's run tables with the Python copy's (same rows and header, integer steps exactly, heads within 1e-9 m). "Not byte for byte" means within those limits. The finished Python and MATLAB copies stay as they are. The specification changes only if a translation exposes an ambiguity; then the specification and cases change first and every copy is checked against the change.

**2. One shared launcher, and a driver per language.** Factor the language-neutral part of the MATLAB launcher into `dev/tools/test_graph_native.py`: bounded request and report, host-resolved toolchain, scrubbed environment, private checkout, exact-file and case inventory match, and identity checks. About half the MATLAB launcher is MATLAB-specific, so each language supplies, as its own work: toolchain lookup and identity; a build step (C, C++, Fortran, Rust and Java compile); the run command and report reader; and a driver with an origin check. That check confirms the test file and each guarded function resolved from the tracked checkout and refuses a foreign one, by the language's own route (module path, Node resolution, load path, library path, classpath, link order). The MATLAB pair of launcher and driver (463 lines) is the size guide: a language that exceeds it comes back to the plan reviewer with the cause.

**Evidence identity.** The shared module's hash joins every language's identity, as the MATLAB launcher and driver hashes do today, so a change to it cannot leave old passing evidence standing. Moving MATLAB onto the shared module changes its hash, so its evidence is re-run, not reused. That re-run needs the licence on the Maintainer's host and goes to the Maintainer first with host, file list and time if it is over ten files.

**Builds.** Builds run offline, in the private checkout, from tracked files only, with each toolchain's identity hashed as MATLAB's is. A build or package fetch (Cargo, Gradle, Maven, Make, and Julia, R or Node packages) that needs a download stops and asks the Maintainer with filename, source and size.

**3. Declarations.** The registry reads `Promises:`, `Guards:` and `Calls:` in a file's opening comment block. Generalize the reader to each language's comment marker (`#`, `//`, `!`, `/* */`, `--`), keeping MATLAB's rules. Per language the plan sets where the header sits: the first comment block after any package, import, shebang or module line. A test file with no readable header is refused, as MATLAB refuses a malformed one, so a file never silently declares no guards. The plan tests a missing header for each language.

**4. Test frameworks.** Use the framework the language already ships or standardly uses where it exists (Julia's `Test`, Rust's built-in tests, Node's `node:test`, R's testthat, JUnit for Java), and a small committed harness for C, C++ and Fortran if no standard one reports per-case results cleanly. The plan first checks which write a per-case result file and which are installed. Any download needs the Maintainer's permission first, with filename, source and size, and the plan prefers what is already on the Mac.

**5. Evidence on the Mac.** Extend the permanent reference verifier (verify_reference_graph.py in the tests folder, on 0.10.1-dev only) with one `[tool.cairn_reference]` block per language in each copy's own settings file, plus its plugin settings; the plan scopes those files. For each language: run two unrelated guarded files, change and revert one committed case, and check that the right file is selected, goes stale and returns to current. Across languages the check is that an edit to the `series` case selects the file that holds the `series` control, whatever its name; each language's probe names that file. Break each solver on purpose and check its tests fail, so a translated test cannot pass for the wrong reason. Show a malformed or foreign report yields no pass, as for MATLAB. Runs over ten files go to the Maintainer first with host, file list and time; the certifying-run path stays as the adapters plan set it.

**6. Hosts.** The new plugins refuse any host other than the Mac with a clear message, since they are tested nowhere else, and each module guide says so.

**7. Order and blockage.** Four plans, each a change a reviewer can hold: (a) shared launcher with MATLAB moved onto it; (b) JavaScript and Julia; (c) Rust and R; (d) C, C++, Fortran and Java, which need a build step. A language that blocks (a missing toolchain, a framework that cannot report cases, a download) returns to the Maintainer with the cause; the other languages go on by default. Nothing is dropped without the Maintainer.

## Rationale

The model alone tests nothing in the graph, and a plugin alone has no real code to select against. Together they answer the question the strategy note set: does the same edit select the same tests in every language. The Maintainer chose all eight and a plugin each. The shared launcher keeps eight plugins from becoming eight 374-line copies, each a place to fix every future launch defect. Builds run project code on the host, which is the reason for the heavy tier: the rule says test tooling is not a high-risk surface, but a compiler running tracked code is a place where outside input meets the system.

## Alternatives considered

- **One language at a time, across several releases.** Cheaper per step; but the shared launcher is shaped by the second and third language, and the Maintainer asked for v0.11.
- **Plugins without translations**, tested on toy files. Cheaper, but the Maintainer asked for a direct translation, not "a small project".
- **Copy the MATLAB launcher eight times.** Fastest first language, worst to keep.
- **Do nothing.** Issue #114 stays unanswered outside MATLAB, and the benchmarking and validation guides have one comparison language.

## Documentation / doctrine surface

Both test-graph module guides gain a short list of supported languages, the opt-in settings and the Mac-only refusal. `reference-model/README.md` lists the new folders. No doctrine, release rule or verdict rule changes. The model copies and their tests stay out of adopter packages; the plugin files join the `test-graph` install map.

## Evidence / verification plan

Measured so far: the counts above, from the archived plans and a read of the registry and launcher; no run by me. Each plan states its own commands. Scientific check for every copy: the specification's exact steady parabola and two-zone slopes, which the solver did not compute, which would catch a halved cell width or reversed flow sign; plus the water balance. Prose gates only for this proposal.

## Signals the change is wrong

A language needs more than the MATLAB pair's 463 lines. Copies drift from the specification or from each other's tables. Any plugin lets a repository setting choose the program that runs, or lets a build reach the network or a user-level package folder and pass because of it.

## Scope delta

None; this proposal carries the whole board row. A blocked language returns to the Maintainer, not out of scope.

## Review -- Claude Sonnet 5.5 (Internal Proposal Reviewer) -- 2026-12-07

Held at `22eda6a19`; the author's Response is at `91d6ef84c`. The consolidation at `e1f8efaaa` folded every settled point into the body above and removed both sections; this heading records that the review took place.

## Decision -- Maintainer -- 2026-12-07

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim, recorded at `8d37dc76e`:

> "For this reference model proposal, I accept it at the heavy tier."

**Maintainer direction on packages (2026-12-08, scribed by Claude Opus 5.5).** The Maintainer's words, verbatim: "We can download Julia packages, btw" and "That's true for any of the interpreted languages that have an obvious choice". So for an interpreted language (JavaScript, Julia, R), a package that is the language's obvious standard choice may be downloaded without asking first; the plan names it with its source, and it is pinned by the language's lockfile, installed into a host-set package folder outside the repository and loaded offline at test time. Prefer such a package to Cairn-only code. The "Builds" rule above still applies to compiled languages and to any package that is not the obvious choice.

**JUnit for Java (2026-12-08).** The Maintainer chose JUnit over a Cairn-only harness and installed it on the Mac: `~/.local/share/junit/junit-platform-console-standalone-1.13.4.jar` (3,159,930 bytes, SHA-1 `62734191af1bfc78ee17181ca38b94dbb5eb7737`), from Maven Central. It reports version 1.13.4 on OpenJDK 11.0.26. JUnit 5 is the line for Java 11; JUnit 6 needs Java 17. Plan (d) reads the jar's path from host settings, as the MATLAB runner reads its program.

**Further Maintainer directions (2026-12-08, scribed by Claude Opus 5.5).** Verbatim: "You may proceed with Rust downloads as needed", so Rust crates follow the package direction above (obvious standard crate, pinned by a committed `Cargo.lock`, fetched once into a host-set Cargo home, built with `--offline --locked`). And: "As you do this, find as many places as possible to share code", so every launch, scan, build, report-reading and origin-check job that two languages share lives in the shared modules, with only the language's own difference in its runner.

**Gson for Java (2026-12-08).** Asked whether the Java copy should carry its own JSON reader or use Gson, the Maintainer answered, verbatim: "Yes, use Gson". Gson is fetched once from Maven Central into a host-set folder, like the JUnit jar, and hashed into the Java runner's identity.

**Every language on the shared layer (2026-12-08).** The Maintainer's words, verbatim: "Python and MATLAB should use that toolchain as well, and any other languages". The shared native layer that plan (b) step 1 builds serves every language's runner, Python and MATLAB included, and any language added later; a runner keeps only its language's own difference. Interpreter resolution itself stays with group 2 of the shared-helpers proposal.

**Maintainer direction on matching tests (2026-12-09, scribed by Claude Opus 5.5).** The eight new copies share one test layout: five files (public, steady, transient, benchmark, validation) and 13 cases. Python's copy has six files and 18 collected cases; MATLAB's has five files and 11 cases, with the demo tables and plot as one case and no invalid-input case. The Maintainer's words, verbatim: "I think the Python and MATLAB tests should match exactly. Please rewrite them." So the Python and MATLAB test suites are rewritten to the same five files, the same 13 cases with the same names (in each language's naming form) and the same checks and limits as the eight. Python's canary file stays, because it is the graph's own check. The work is a further step on plan (b), which already moved Python and MATLAB onto the shared layer, and it gets that plan's code review.

**Maintainer direction on one shared command runner (2026-12-09, scribed by Claude Opus 5.5).** How to build and run each copy is written three times: in each copy's README, in `tests/verify_reference_graph.py`, and in one-off scripts such as the coordinator's benchmark runner. The Maintainer's words, verbatim: "My point about the JSON commands were to have a single python function be able to execute everything so we wouldn't need three copies of how to use the functions, we'd only need one. Think of this as a small shared CLI." So a committed command file for the reference copies (build, run, plot, test and benchmark per language, with placeholders) and one small Python CLI that executes it become the single source. The READMEs, the verifier and any benchmark run use it, and a test runs every entry. Host settings come from the shared native layer's toolchain lookup, not a second copy. The graph's own `build.py` stays independent of the command file, because it serves any adopter's project. The work is a new plan (e) under this proposal, at the proposal's tier.

**Maintainer direction on runner parity (2026-12-09, scribed by Claude Opus 5.5).** Plan (f) as first written left Python's runner out and kept Rust's and MATLAB's own bodies. The Maintainer's words, verbatim: "I don't think the languages runners should be different at all unless technical differences between languages require it. Parity. Python doesn't get special treatment for the reference models". So every language's graph runner, Python included, uses the one shared interface. A runner keeps its own code only where a technical difference between the languages requires it, and the plan names each such difference and why it cannot be a table row or a hook.

**Maintainer direction on vectorized code (2026-12-09, scribed by Claude Opus 5.5).** For plan (g), the Maintainer's words, verbatim: "Make sure you're not looping in Python, MATLAB, or R, unless you must. Use vectorized code". So in those three copies the work inside a time step (assembly, the tridiagonal solve, the budget and the outputs) uses whole-array operations and each language's built-in solver; the loop over time steps stays, because each step needs the one before. Python cannot vectorize on its standard library alone, so under the direction on packages above, NumPy (and SciPy if the banded solve needs it) become pinned dependencies of the Python copy.

**Maintainer direction on runner features and a launch interface (2026-12-09, scribed by Claude Opus 5.5).** The Python runner carries features beyond the other runners: live per-file progress, parallel workers, and checks for runs inside Cairn's own virtual machines (`dev/tools/vm.py`, which adopters do not receive, while the graph's VM handling ships in `templates/`). Asked whether those should ship that way, the Maintainer's words, verbatim: "Yes, add it to plan (f)." and "And with the VM handling, I would not view that as something to ship, instead generalize what this is, some sort of project-specific interface through which tests are run. It could be a remote shell or something too". So plan (f) sorts each Python-only feature as general (given to every runner through the shared layer), a real technical difference of pytest (kept), or Cairn-specific. The Cairn-specific VM handling leaves the shipped graph. In its place the graph gains one language-neutral launch interface: local launch is the default, and a project may configure another launcher, such as a VM, a remote shell or a container. Cairn's VM launcher lives in Cairn's own project configuration. Evidence records which launcher and host produced it. This adds a trust boundary, so plan (f) returns to plan review and Security Review.

**Maintainer direction on one shared build (2026-12-09, scribed by Claude Sonnet 5.5).** Asked where each language's environment setup should live, the Maintainer's words, verbatim: "And the environment setup should be part of the build for python, right?", "Yes, do the same for Julia and Rust", "All environment/package setups should be part of the build", "Think about how the build itself can be a shared tool with a language-specific specification file", and, on the engine being reference-model-only, "I get you on the build engine. Yes, that's specific to the reference model setup here." So the reference model gets one build engine, not the graph's, and one data spec file per language (`reference-model/<language>/build.json`). The engine finds tools through the host-only lookup, makes `<modeling folder>/packages/<language>`, fetches pinned files by URL and SHA-256 (the only place anything downloads), runs setup only when a stamp differs from the hash of the spec plus its lock files, and compiles with today's build argv. Python gets a venv from `requirements.txt` by hash, and `{python}` then resolves to it for every action and language; Julia and Rust get their locked packages in the store; Java gets the Gson jar by hash; R gets its packages in `packages/r`, which needs the R graph runner to accept that one host-set library beside R's own, a trust-check change that returns the plan to Security Review. The stores already made by hand must come out identical, and the CLI gains its missing route for `--new-environment`. The work is a new plan (h) under this proposal, at the proposal's tier, after plan (g).
