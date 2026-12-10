# The test graph trusts what the project trusts, and records exactly what it used

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

## Decision summary

Let a project name its own build (CMake, Make or a script) and its own compilers in its `[tool.test_graph]` table, run the build in the graph's private checkout, and record every compiler and input actually used; drop the graph's refusals that guard against nothing outside the project's own trust, and keep the ones that guard the user's credentials, other users' data and publishing.

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "I assume that a project would provide specific instructions on how they want things built? it shouldn't ignore project settings."

> "But if the project trusts CMake or Make to build their files, then so does Cairn."

> "It doesn't make sense to have a trust threshold more strict thatn the project itself"

> "A compiler is like a python environment--if one changes then we need a canary, right?"

> "Yes, write the proposal"

> "The Python interpreter used for the Cairn part might be totally different from whatever the project uses for its own production code"

> "Yes, fold pytest_config into that proposal."

> "Bring Python in line with the others"

Today the compiled-language graph ignores the project's build. `dev/tools/_test_graph/languages/build.py` finds compilers from host settings only (`CAIRN_CC` and its siblings), compiles each test file with a fixed command line and refuses any compiler input it cannot place. The R runner accepts packages only from R's own library. A project that already builds with CMake cannot use the graph as it builds. Read at `2fd813a88`; no run.

## Proposal

**Principle.** The shipped graph runs what the project runs and records exactly what it used. Where the record cannot be exact, the result says so instead of the run being refused. The graph keeps only refusals that protect something outside the project's own trust: the user's credentials, other users' data, publishing.

**This reverses a stated design.** The module page (`dev/modules/test-graph.md`, lines 185 and 245, and its `templates/` twin) and the `build.py` promise block say "Host settings choose the programs, never the repository". This proposal reverses that for compilers, the build and the Python interpreter, and the page changes with it.

**1. A project names its build.** In `[tool.test_graph]`, a compiled language may name a build (a CMake configure-and-build, a `make` target, or a script) and its compilers. The graph runs it in its private checkout, into a fresh build folder outside the checkout, through `run_child` with `native.child_env`, so the credentials the graph strips stay stripped. The build is project code run with the user's rights, as pytest already is.

**2. Precedence and recording.**
- **One rule:** the project's table names the compilers; a host setting (`CAIRN_CC` and siblings) is used only where the project names none. A compiler inside the checkout is a project input: its hash goes into the result keys, not the runner fingerprint, so editing it reruns its dependents and does not force a canary on every commit.
- **Runner fingerprint:** the path, version and SHA-256 of each compiler and linker outside the checkout. A change needs a canary first, as a Python environment change does today.
- **Result keys:** the build files (`CMakeLists.txt`, `Makefile`, the script) and the build settings.
- **Mechanism.** The graph sets `CC`, `CXX` and `FC` to a recording wrapper around the chosen compiler. The wrapper logs each invocation (program, arguments) and the compiler's dependency list for it. CMake and Make honour these variables; a script that calls a compiler by its own path does not. That is a limit, stated next.
- **What stays unseen.** A script or CMake step can still read files that are not compiler inputs (generators, `find_package`, `~/.cmake`), run a compiler by absolute path past the wrapper, or download (`FetchContent`, `curl`). The graph has no detector for these. A build that runs a compiler the wrapper did not log, or whose log shows an input that is untracked or outside the checkout, is **inexact**. Beyond that, the graph can say only what the wrapper saw, not that nothing else was read. Script builds are therefore likely inexact; a plain CMake or Make build that uses `CC`/`CXX`/`FC` is the case the record can cover.
- **An inexact result** is stored and shown, marked inexact, rerun every time, and never certifies. A test shows an untracked input does exactly that.

**3. Inventory of today's refusals.** Each Drop or Change row gives the attacker (always a contributor whose branch the graph runs), the input they control, the harm, and whether the project's own tests could already do it. Under the Maintainer's principle a row is dropped only where they could. **Every Drop and Change row below needs the Maintainer's ruling at the Decision.**

| Refusal (where) | Input and harm | Tests could already? | Mark |
|---|---|---|---|
| Compilers host-only (`build.py` `_compiler`) | Config names a compiler; it runs with the user's rights | Yes: a test runs any program | **Drop**; host setting stays the fallback |
| Program inside checkout (`native.toolchain`) | A program that changes with the commit it judges; the harm is a meaningless fingerprint, not an attack | Yes | **Drop**; hash goes in result keys (rule above) |
| Jars host-only, never fetched (`_jdk`, `_jar`) | Config names a jar or fetch; code runs | Yes | **Drop**; a fetch makes the result inexact |
| Input outside checkout refused (`check_inputs`) | `#include` of a host file (for example a secret) compiled into the test | Yes: test code reads any file | **Drop** the refusal; the input is logged and the result inexact |
| Tracked `.mod`/`.smod`/`.gch`/`.pch` (`Row.forbidden`) | A committed prebuilt file stands in for source | Yes: a commit can hold any binary | **Drop**; tracked, so in the commit and the keys |
| Python runs only in the tools' interpreter (`python/runner.py`, the `sys.executable` check in `launch_pytest`) | Config names an interpreter; it runs with the user's rights | Yes: a test runs any program | **Drop**; the project interpreter is fingerprinted |
| `pytest_config` required in the settings table (`dev/tools/_test_graph/core/select.py`, the key list near line 2409 and the root-file check near line 2607) | A project with no Python tests must still name a pytest file; the harm is a refused run, not an attack | Not a trust refusal | **Change**: optional, required only when the project has Python tests |
| Python canary is folder-only (`select.py` lines 2617-2618, `store.py` "part G" near lines 1491 and 1525) | `canary_folders` must name a folder unless the table has `plugins`; every native row names one file with `canary = "<file>"`. The harm is that a Python copy cannot use its public test as its canary | Not a trust refusal | **Change**: the Python row accepts `canary = "<file>"`; `canary_folders` becomes optional |
| R: library only R's own (`check_loaded`) | A library path puts other code in R | Yes: `library()` of a tracked path | **Drop**, but the named library must be absolute, outside the checkout, and not under the user's home or `R_LIBS_USER` |
| R: loaded set equals `packages.csv` | A package outside the pinned list | Yes | **Change**: a difference changes the result key and marks it inexact |
| R: tracked `.Rprofile`/`.Renviron`/`Makevars`, `helper*`/`setup*` | Project R code run at start | Yes | **Drop** these; **keep** `--vanilla` and no user library, which keep the user's own `~/.Rprofile` and `~/.Renviron` out |

**Python.** Today the Python row starts pytest only as `sys.executable -m pytest` (`dev/tools/_test_graph/languages/python/runner.py`, `launch_pytest` and `start_pytest`), so a project's tests must run in whatever interpreter runs Cairn's tools. This proposal gives the Python row a program setting like every other row:
- The project's table names the project's interpreter; the host record says where it is, used only where the project names none (the rule in section 2).
- pytest and the graph's plug-in run in that interpreter. Cairn's tools stay on their own.
- The project interpreter's path, version and SHA-256 go into the runner fingerprint: a change means canary first, as for a compiler.
- The plug-in needs two things from it: a Python at least as new as the oldest the plug-in supports, and pytest installed there. I have not measured that floor; the plan measures it (with the repository's `vermin` floor check) and states it in the module page. An interpreter below it, or with no pytest, is a stated refusal before any test runs.

**`pytest_config`.** The graph's settings table requires a `pytest_config` entry even for a project with no Python tests. It becomes optional, needed only when the project has Python tests; the other checks that name it (`reserved`, `taken` and the exact-entry check in `select.py`) apply only when it is present. A project with Python tests and no entry is refused as it is today.

**Python canary.** The Python row accepts `canary = "<file>"` like every other row, and `canary_folders` becomes optional. The canary file runs first after an environment change, as for the native rows. A table with neither a canary file, canary folders nor `plugins` is refused as today.

**Kept unchanged:** Mac only and release collection (neither is a trust refusal); the stripped child environment, working folder outside the checkout and time and output bounds (the user's credentials and the host); the report origin and commit checks and "no pass for an unlisted case" (what makes the record exact).

**What could go wrong.** A hostile project could now name a hostile compiler or interpreter. It could equally name a hostile test, which the graph already runs with the user's rights. The kept refusals bound what it can reach. Cost to keep: fewer refusal paths, one config schema, one wrapper.

## Relation to plan (h)

Plan (h) (`dev/plans/archive/2026-12-09-reference-model-shared-build.md`, in plan review) step 3 changes the R runner to accept one host-set library beside R's own, with `packages.csv` still deciding what may load. That is a narrower version of the R rows above. My recommendation: let (h) go first unchanged, because it unblocks the reference model. This proposal then replaces the host setting with the project's table key and turns the `packages.csv` equality into a recorded difference. Both edit `r/runner.py`, so the claims are taken in that order. The reference model's build engine stays specific to the reference model; the two do not share code.

## Rationale

A threshold stricter than the project's own gives no protection (the project already runs its build) and costs real use: projects cannot use the graph as built. Recording exactly what ran protects the result's meaning, which is the graph's job.

## Alternatives considered

- **Do nothing.** Compiled projects keep the fixed command lines; each new build system needs graph code.
- **Keep host-only compilers, add the project's build.** Two sources of truth for what ran; stricter than the project.
- **Refuse unrecorded inputs.** Exact, but turns a recordable fact into a failed run; the inexact-result rule gives the same safety without it.
- **Project names, host pins.** The host keeps an expected hash per compiler. One more source of truth; offered to the Maintainer as the stricter option.

## Documentation / doctrine surface

Graph module page (the "Host settings choose the programs" lines change) and `build.py`, `native.py`, `r/runner.py` and `python/runner.py` promise blocks (exact replacement); `templates/` twin of any shipped file; the `[tool.test_graph]` schema reference. The test graph is not a high-risk surface (`dev/rules/protected-surfaces.md`); heavy tier is proposed because project config now selects the programs run. The Security Review rules on the inventory at the plan stage, after the Maintainer's rulings. `AGENTS.md` is unchanged. Doc tier: descriptive layer and tool promise blocks.

## Evidence / verification plan

Not measured yet. Plan: tests with no toolchain and no network, using a stub compiler:
- a project-named compiler is hashed into the fingerprint and a swap changes it;
- a build-file change changes the dependent result keys and no others;
- an untracked input is named in the result, not refused;
- an untracked input gives a stored, inexact, always-rerun result that never certifies;
- a build that reads an environment variable the graph strips (a planted credential) does not see it;
- a tracked `.Rprofile` in the working folder is not read under `--vanilla` (a direct run);
- an R library under the user's home is refused;
- pytest runs in a project interpreter other than the tools', whose version appears in the fingerprint; one without pytest or below the floor is refused before any test runs;
- a planted non-Python project (MATLAB or another row), run on a Python with no pytest installed and no `pytest_config` entry, runs and records its results;
- a Python copy whose canary is its public test runs that file first after an environment change;
- the kept refusals still fire.

One check against a value the code did not compute: a two-compiler build whose known stub version strings must appear in the fingerprint, which would catch a wrong or swapped compiler recorded as the first. Not run: no real CMake or Make run until the plan.

## Signals the change is wrong

A result whose record omits a file or compiler that ran; a change to a build file that reruns nothing; a kept refusal found to be reachable from project config.

## Scope delta

**Scope delta**: preserved (new proposal).

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer) -- 2026-12-09

**Tier**: usual (read at `3979d74a0`; no code run, no probe written)

**Verdict: REVISE.** The principle is sound: a project that runs its own build already extends the graph the trust it extends to pytest, and `build.py` says so itself ("runs the branch's code with your rights"). The inventory is also accurate where I checked it: `_compiler`, `_TOOL_HOSTS`, `_jdk`, `_jar`, `check_inputs` and `Row.forbidden` exist in `dev/tools/_test_graph/languages/build.py`, and `toolchain` and `check_loaded` read as the table describes (`native.py:160`, `r/runner.py:91`). I did not check the `Row.forbidden` contents or the R `.Rprofile`/`helper*` refusals line by line. The problems are in what the record can promise and in how the drops are decided.

**Foundations**

1. **Should this happen as framed?** Yes for the build and compiler naming. Not yet for "record, never refuse", which the evidence does not support (F2, F3).
2. **How does it fit the project?** It rewrites a deliberate promise: `dev/modules/test-graph.md:185` and `:245` and the `build.py` promise block say "Host settings choose the programs, never the repository". The doc surface lists the module page, so this is known; the proposal should say that it reverses a stated design, not only "drops refusals".
3. **Best alternative.** Project names the build and compilers; the host keeps a pin (an expected hash or version) for each compiler instead of choosing it. That keeps one source of truth and an independent anchor.
4. **What would show it wrong.** A recorded result whose true inputs differ from its record (the proposal's own signal), which F3 shows is likely for script and CMake builds.

**Does any rule weaken or disappear?** Yes: about eight refusals in the inventory. See F1.

**Findings**

**F1. Removed refusals lack the analysis the Review rules ask for, and need a Maintainer disposition per row.** `dev/agent_collaboration.md` > "Review rules" asks for attacker, controlled input, harm and link to the threat model, and says "Keep existing refusals and checks; this rule does not authorize removing or weakening them." The Maintainer's quotes support the principle ("a trust threshold [no] more strict than the project itself"). They do not speak to the rows that are not project-trust refusals: the in-checkout program (`native.toolchain`, which also protects the fingerprint's meaning, since a program inside the checkout changes with the commit it is meant to judge), the R library rule (it stops a user library from being read), and the R `packages.csv` equality. The table says "the Security Review rules on each row", but that review is at the plan stage, after the Decision. Satisfier: add attacker/input/harm for each Drop and Change row, mark each "Maintainer disposition needed", and have the Decision rule row by row, or scope-cut the rows you cannot defend.

**F2. "Record instead of refuse" leaves undefined what a result with unrecorded inputs is.** "The result says so" does not say whether that result is stored, whether it counts toward certification, or whether it is reused on the next commit. If it counts as a pass, an untracked or downloaded input silently gets certified, which is fail-open for the one thing the graph exists to certify. Satisfier: state it in the proposal. I recommend such a result is stored but marked inexact, never certifying, and always rerun, with one test showing an untracked input does that.

**F3. The exactness claims name no mechanism, and the compiler dependency list cannot deliver them.** The "compiler inputs" bullet rests on the compiler's dependency output (`build.py` `check_inputs`, which parses `-M` style text). That covers files a compiler read. It does not cover: which compilers and linkers a CMake, Make or script build ran (the proposal says "each compiler and linker actually used"); files read by generators, configure steps or `find_package` (including the user's `~/.cmake` registry); or downloads (`FetchContent`, `curl` in a script). "Any download the build made, is named" has no detector. The evidence plan's stub compiler tests hashing of a named compiler, not discovery of an unnamed one. Satisfier: for each build kind, name how compilers and inputs are found (for example CMake `compile_commands.json`, a `PATH` shim, a recorded build log), or reword the promise to "records what the compiler reported and what the project named", and say which build kinds can only be recorded as inexact (F2).

**F4. A project-named compiler inside the checkout breaks the canary rule as written.** "A change needs a canary first, as a Python environment change does today" works when the runner fingerprint is stable between commits. A tracked program hashes differently on every commit that edits it, so either every such commit needs a canary or the fingerprint should treat a tracked program as a result-key input and not as the runner fingerprint. The proposal also says the project names the compiler but "a host setting may still override", which is the "two sources of truth" it rejects under Alternatives. Satisfier: one rule for precedence and for where a tracked program's hash is recorded, written into section 2.

**F5. R: a project-named library and a record-only package check are under-specified.** Section 3 accepts "a library the project names", but does not say where it may be. A path under the user's home would bring back the user library that `--vanilla` and "no user library" exist to keep out (`R_LIBS_USER`). Changing `packages.csv` equality to a recorded difference removes the check that pins the R result to its packages; a recorded difference must also change the result key, or it is the same fail-open as F2. The claim that dropping the tracked `.Rprofile`/`.Renviron` refusal is safe because `--vanilla` stays is plausible but unverified; it needs a direct run showing a tracked `.Rprofile` in the working folder is not read. Satisfier: state the library rule (absolute, outside checkout, none under the user's home or `R_LIBS_USER`), make a package difference change the key, and add the `--vanilla` check to the evidence plan.

**F6. The evidence plan has no planted bad input for what is newly accepted.** The review rules ask that a change to what a check accepts be shown once to refuse one planted bad input. The plan tests the kept refusals only through the existing cases. Add: a project-named build that reads an environment variable the graph strips (credentials) must not see it, which confirms the build runs through `run_child` with `child_env` (the proposal asserts this in section 1; no one has read the path for a CMake or script build, and `toolchain` runs only the version probe through it today).

**F7. Tier rationale is wrong, though the tier can stand.** The proposal calls this "protected-surface work", but `dev/rules/protected-surfaces.md` says "Test tooling, such as the test graph and its store, is not a high-risk surface." Heavy still fits the tier rule's other limb (project config now selects the programs run), and an author-proposed tier stands unless the Decision changes it. Satisfier: correct the sentence in "Documentation / doctrine surface" and give that reason.

**Not checked.** I ran no code and no graph. I did not read `r/runner.py` beyond `check_loaded`, did not verify the `Row.forbidden` contents, and did not read plan (h); its overlap with `r/runner.py` is taken from the proposal's own description.

**What I would approve.** The project-names-its-build core, once F1 (Maintainer disposition per dropped row), F2 and F3 (a stated meaning for an inexact result and a detection mechanism, or a narrower promise) and F4 (one precedence rule) are settled in the text. F5 to F7 can close in the plan.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

**F1: accepted.** Section 3 gives input, harm and whether tests could already do it for every Drop and Change row, and marks each for the Maintainer's ruling at the Decision. **F2: accepted.** An inexact result is stored, shown, rerun every time and never certifies; a test is listed. **F3: accepted.** The mechanism is `CC`, `CXX` and `FC` set to a recording wrapper; what a script or download can still do unseen is stated, and that is what makes a result inexact. **F4: accepted.** One precedence rule (project first, host only where it names none); a compiler inside the checkout is a result-key input. **F5: accepted.** The library rule, the key change on a package difference and the `--vanilla` check are in. **F6: accepted.** Credential-variable and R-library planted-input tests added. **F7: accepted.** The sentence is corrected. The module page reversal is stated plainly in the Proposal.

**Addition, 2026-12-09:** the Maintainer's Python-interpreter words, the Python paragraph, its inventory row and its test were added. A second addition folds in `pytest_config` (the Maintainer's words, a paragraph, a Change row and a planted test). A third brings the Python canary in line with the other rows (the Maintainer's words, a paragraph, a Change row and a test).

**Scope delta**: preserved.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-09

**Tier**: heavy

**ACCEPTED** as revised at `7e45311a5`, all eleven inventory rows as marked, **except the inexact-result rule**, which is withdrawn. Where the body or a row says a result is "inexact" (untracked inputs, downloads, a fetched jar, an outside include, an R package outside `packages.csv`), read instead: the graph records what it saw (inputs logged, R differences in the result key as row 10 says), and the result is stored, reused and certifies like any other. No result is marked inexact, forced to rerun, or kept from certification. A project may tighten this for itself; the plan says how. One plan with `Plan review: required(Internal + Internal Security Review)`. The Maintainer's words, verbatim:

> "I accept it as written, all eleven rows, but do not do the inexact results thing. Frankly testing isn't that important, and certifying a release isn't the same thing as certifying there are no bugs. If it's good enough for the maintainer (who, if they are using compiled languages are likely not novices) it's good enough for Cairn testing. They can tighten it if they want."

**Maintainer direction for the plan (2026-12-09, scribed by Claude Opus 5.5).** A read-only survey of shared helpers found that four runners (JavaScript, Julia, R, Rust) refuse any host but macOS and refuse release collection, through `native.begin(check_host=, no_collect=)` and `interpreted.Row.refuse_host` and `refuse_collect`, while Python and MATLAB do neither; the refusal reads as "not yet tested elsewhere". I recommended folding this into this proposal's plan as runner parity; the Maintainer's words, verbatim: "Yes, widen group 3 that way" (the same reply covered this item). The plan gives every runner the same host and collection rules and says what an untested host does.

