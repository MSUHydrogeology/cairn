<!-- Plan opened from the accepted heavy proposal; see the template for the lifecycle. -->

# Plan: The test graph trusts what the project trusts

**Source proposal**: dev/proposals/archive/2026-12-09-claude-graph-trusts-what-the-project-trusts.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

Heavy tier, as the Decision fixed it. Read at the working tree on `0.11-dev` after `21d31fd33`, with the test-coupling build's edits uncommitted beside it; nothing was run.

## Build summary

A project can name its own compilers, its own build and its own Python interpreter for the test graph, the graph records what it saw instead of refusing, and the refusals that guard credentials, other users' data and publishing stay.

## What exists

**Order, updated 2026-12-09.** The runner fold and the environment plan's loader and reader are committed. This plan lands before release certification. The environment plan's joint verification in step 9 follows this plan.

- **Runner fold** (`dev/plans/archive/2026-12-09-fold-runner-execute-steps.md`). Step 4 builds on the shared runner's committed Python launch. The Maintainer withdrew step 7, so the existing host and collection rules hold.
- **Project environment** (`dev/plans/archive/2026-12-09-establish-the-project-environment.md`). Its loader and reader let step 1 read the host record. The joint verification of a changed recorded interpreter is step 9 of that plan.
- **Release certification** (`dev/plans/2026-12-09-ship-release-certification.md`) lands **after** this plan. This plan changes no collection rule (step 7 is dropped), so that plan starts from release collection as it stands.
- **Test coupling** (`dev/plans/archive/2026-12-09-test-coupling-in-the-test-graph.md`) and the five-reader work are committed. The [reader interface migration](2026-12-09-one-reader-interface.md) owns reader files. This plan owns the active runner, selector and store work. Recheck status and claims before editing a shared file.

**Shared files, by sibling**

| Files | Fold | Release certification | Environment | Coupling |
|---|---|---|---|---|
| `languages/interpreted.py` | edits | no | no | no |
| `languages/python/runner.py` | edits | docstring and call edits | no | no |
| `languages/native.py` | maybe (`begin`) | edits | edits (`toolchain` fallback) | no |
| `languages/build.py` | no | no | edits (fallback) | no |
| `core/store.py` | no | edits (`_release_support`) | no | possible |
| `core/select.py` | no | no | no | possible |
| `languages/r/runner.py` | no (R's `plan` hook moves) | no | no | no |

**What the code does today** (each read, not run):

- `languages/build.py` (404 lines): `_compiler` finds a compiler through `native.toolchain(env, default, ...)` from `CAIRN_CC`, `CAIRN_CXX` and `CAIRN_FC` only; `_jdk` and `_jar` do the same for Java; `Build.compile_native` runs a fixed command line per test file and reads the dependency list the compiler writes (`-MD -MF`; Fortran uses a separate `-M` pass); `check_inputs` refuses any listed input that is not on the line, a tracked source or header under the code roots, the harness, the build folder or the toolchain and SDK folders; `Row.forbidden` lists the tracked prebuilt files refused (`*.mod`, `*.smod`, `*.gch`, `*.pch`, `module-info.java`).
- `languages/native.py` (719 lines): `toolchain` takes a program only from the host setting or its default and refuses one inside the checkout; `child_env` builds the one stripped environment and a fixed `PATH`; `run_child` bounds a child; `refuse_host`, `refuse_collect`, `begin`, `acquisition` and `check_after` are the shared launch. `acquisition` binds the driver, the setup file and the shared source hashes; that is where a build file would join.
- `languages/interpreted.py` (373 lines): `Row.refuse_host` and `Row.refuse_collect` default to refusing. Python and MATLAB set both false; JavaScript, Julia, R and Rust leave them true, so those four refuse every host but macOS and refuse release collection (`native.begin(check_host=, no_collect=)`).
- `languages/python/runner.py` (612 lines): `launch_pytest` accepts only `[sys.executable, '-m', 'pytest']` (or with `-B`); `start_pytest` builds that argument list. `core/store.py` records `'python'` as the tools' own major.minor (line 1457). The plug-in is `languages/python/plugin.py`.
- `languages/r/runner.py` (238 lines): the promise block refuses tracked `.Rprofile`, `.Renviron` and `Makevars`, and a test folder with `helper*`, `setup*` or `teardown*` (`refuse_test_folder_files`); `check_loaded` requires the loaded set to equal `packages.csv`. One host folder, `CAIRN_R_LIBRARY`, already exists beside R's own library (plan (h), archived; the proposal's "let (h) go first" is satisfied).
- `core/select.py`: `pytest_config` is a required key (line 2417), with checks near 2503, 2615-2620 and 2803; `canary_folders` is required unless the table has `plugins` (lines 2625-2630, 2817-2818). `core/store.py` Part G reads only folders (line 1514).
- The module page names "Host settings choose the programs, never the repository" at `dev/modules/test-graph.md` lines 199 and 263 (the proposal cited 185 and 245; the page has moved), and the `templates/modules/default-on/test-graph.md` twin at the same lines.

**Reuse.** The recording wrapper reuses `native.run_child` and `native.child_env` for every child. The dependency parsing reuses `build.dependencies`. The project's table keys reuse the existing table validation in `select.py` and `native.tool_file` for tracked-file naming. The R library rule reuses `native.host_folder`. A new piece is justified only for the wrapper and the project-named program lookup (step 1).

**Planned symbols** (new public names; each gets a `Promises:` block; a private function called from another file becomes public):
- `native.project_program(config, key, role, root)`: resolve a program the project's table names, else the host setting; hash it; say which source won.
- `native.same_folder(path, folder)`: whether `path` lies inside `folder`, by walking the ancestors and comparing with `os.path.samefile`.
- `languages/harness/cairn_cc_wrap.py` (a small file run as `CC`, `CXX` and `FC`): log each invocation and the compiler's dependency list.
- `build.read_log(path)`: read the wrapper's log (a regular file, no link, bounded) into inputs and compilers.
- `interpreted.python_program(config, root)`: the project interpreter's identity (path, version, SHA-256), with the floor and pytest check.

## Maintainer direction

On the held step 7 question ("Remove the Mac-only refusal for JavaScript, Julia, R and Rust, with the platform recorded in each result?"), the Maintainer answered, verbatim, 2026-12-09:

> "Well, there's windows too"

> "What would we add Linux and not Windows?"

> "I would prefer that only MATLAB and Python run on all three platforms. In part, I don't want to have that much extra infrastructure for likely a few tiny failures"

> "And running all those extra tests is not small"

So the eight Mac-only languages (C, C++, Fortran, Java, JavaScript, Julia, R and Rust) keep their Mac-only refusal, and step 7 is dropped. Only Python and MATLAB run on all three platforms. (The four compiled rows refuse through `shared.refuse_host()` in `identity` in `languages/build.py`, line 149, with no per-row switch; JavaScript, Julia, R and Rust refuse through `Row.refuse_host`.) Their reason, as I read it: each language opened on another platform is another set of certification runs on that host at every release, and the infrastructure to keep them running. The question that "Yes, widen group 3 that way" answered is still not in the repository; this answer replaces any reliance on it.

## Contract

The program-naming rule and the build contract, written here so the implementer does not choose them mid-flight. The accepted proposal ("A project names its build", "Precedence and recording") covers both, so no new Maintainer acceptance is asked; they were first an open question in the draft and the coordinator settled them by the rules.

**Naming a program (a compiler, a linker, a jar, the Python interpreter).** The table value is one of three forms.
- A **checkout-relative path** (no `..`, no link, read through `native.plain_file`). The program is a tracked project input: its hash comes from `native.committed_file` and joins the result keys, its name joins `verified` so `check_after` sees a build that rewrites its own compiler. It is **never run to measure an identity**; version probes for it run only inside `run`.
- An **absolute path**. Refused if it begins with two slashes or backslashes in either direction, or with `\\?\` or `\\.\`, before any resolve, stat or open (a network-share path on Windows would answer a remote login challenge). Refused if the folder-comparison helper (`native.same_folder`, below) places it inside the checkout.
- A **bare name**. Looked up only in the absolute entries of the fixed `PATH` (the rule `store.py` line 1424 already uses), then run by its absolute path; or, where the host record names one, the record's entry.
- **One order.** The table says what; the host record (from the environment plan's reader) says where; a `CAIRN_*` variable replaces the record's entry for that run and the result says so. A path the table gives is used as given and is never replaced. Where the table names nothing, today's host setting and default apply unchanged.
- **Folder comparison.** One helper, `native.same_folder(path, folder)`, walks the resolved path's ancestors and compares each with `folder` by `os.path.samefile` (same device and file number), so a differently-cased spelling on the Mac's disk cannot slip past. It decides "inside the checkout", "under the user's home" and "under `R_LIBS_USER`".
- **Jars.** The graph never downloads. A `jar` key names a file under these rules. A download made by the project's own build belongs to the build and is not detected.

**The build contract** (a project's `build` key: a CMake configure-and-build, a `make` target or a script). The graph runs it through `run_child` with `native.child_env`, in a fresh working folder, with these variables and no others added:
- `CC`, `CXX`, `FC`: the recording wrapper. The wrapper is handed the real compiler's path by `_compiler` (it does not look the compiler up again). It starts as the tools' interpreter with `-I`; its first line is an absolute interpreter path, never `/usr/bin/env`, because `CC` must be one executable and the fixed `PATH` is not the user's. It passes `--version` and `-dM -E` probes (which CMake and `make` run first) through unlogged and unchanged.
- `CAIRN_BUILD_DIR`: a fresh folder outside the checkout. `CAIRN_HARNESS`: the harness folder. `CAIRN_TESTS`: the requested test files, one per line, each with a **graph-given index** `n`.
- The build must leave `CAIRN_BUILD_DIR/test-<n>` for each index, linked with the harness. Outputs are named by index, never by the file's stem (so `a/test_x.c` and `b/test_x.c` cannot share one executable and credit one with the other's result). The graph refuses a missing, duplicated, linked or non-regular output. It then runs each as it does today.
- The wrapper's log lives in a `tempfile.mkdtemp` folder (owner-only) beside `CAIRN_BUILD_DIR`, not inside it. `build.read_log` reads it through `native.read` (a regular file, no link, bounded). Every logged string is printed only through `select._safe`.
- **What the record is.** The build can write to the log, so the record holds only what the build allowed. `strict_inputs` (step 3) is therefore a project's own tightening, not a guard against a hostile build. The build files and build settings are tracked files named in the table, bound into the result keys beside the setup file.

## The work

Doctrine surface: the descriptive layer (`dev/modules/test-graph.md` and its twin) and the promise blocks of the files below. No `AGENTS.md` change. Each shipped file changes together with its `templates/modules/default-on/_test_graph/` twin and the `dev/.cairn/cairn-lock.yml` rows. Prose edits are exact replacements. One commit per step; declare the step with `intent.py stage`, claim the files (alone, unpiped), print the branch before each commit.

**Not measured, and measured first (step 0).** Two facts are assumptions today: (a) the oldest Python the plug-in supports (run `vermin` as `tests/test_python_floor.py` does, on `plugin.py` and what it imports); (b) whether the wrapper can log argument lists and run a second `-M` dependency pass for `clang` and `gfortran` without changing the build's outputs, and pass the compiler probes through unchanged. The contract and the naming rule are settled in "Contract" above. This Mac has `make`, `clang` and `gfortran` but **no `cmake`**, so a real CMake run cannot be shown here; CMake is covered only by a stub.

**Step 0. Measure.** Record in this plan (revise it in place) the Python floor and the wrapper spike result on `clang` and `gfortran`. If the wrapper cannot keep the build's outputs unchanged, stop and bring it to the Maintainer.

**Step 0 result (2026-12-09).** Vermin 1.9.2, run with the `tests/test_python_floor.py` backport options on `plugin.py` and its local import `environment.py`, reported Python 3.10. This is a static measurement, not a run on Python 3.10; pytest itself also sets a floor. On this Mac I ran a disposable wrapper under Python 3.13. It logged the compile arguments, ran a separate `-M` pass, and invoked `/usr/bin/clang` and `/opt/homebrew/bin/gfortran`. Each produced an object byte-for-byte equal to its direct compile. The wrapper passed `--version` and `-dM -E -` through with identical return code, stdout and stderr for both compilers. The first Fortran dependency pass failed until I added `-cpp` to that pass; the compile itself did not receive that added flag. I did not run a real CMake build or a non-Mac host. This spike covers one simple source per compiler, not every compiler option or build.

**Step 1. Project-named programs (proposal 1, 2; rows 1, 2, 3).** After the environment plan's reader. `native.toolchain` gains the project-first rule through `project_program`, with the naming rule, the order and the folder comparison in "Contract". A program outside the checkout goes into the runner fingerprint (path, version, SHA-256). A program inside the checkout is no longer refused: it is a checkout-relative tracked file whose SHA-256 (from `native.committed_file`) goes into the result keys and whose name joins `verified`; it is **never run to measure an identity**, so `certify` and `run --preview` (which build the fingerprint through each runner's `identity`, `store.py` lines 1450 and 3447) run nothing the branch chose. Version probes for it, and the step 4 floor and pytest check, run only inside `run`, through `run_child` with `child_env`, a fresh working folder and, for Python, `-I`. `native.same_folder` is added and replaces the `is_relative_to` tests (they are bypassed by case on the Mac: probe in the Security Review). `build.py` `_compiler`, `_jdk` and `_jar` take the table's names first; a jar is a file named under the same rules and is never fetched. Keys are added to the `select.py` table check with the same shape rules as other program keys. Files: `languages/native.py`, `languages/build.py`, `core/select.py`, twins. Planted cases: `certify` on a table naming a tracked stub "compiler" that writes a marker file leaves no marker; an in-checkout path spelled in another case is treated as inside; `//example.invalid/share/cc` is refused before any file call (runs on the Mac).

**Step 2. The project's build and the recording wrapper (proposal 1, 2).** Add the table keys `build` and the wrapper, to the build contract in "Contract". Files: `languages/build.py`, `languages/native.py`, the harness wrapper `dev/tools/_test_graph/languages/harness/cairn_cc_wrap.py` and its twin `templates/modules/default-on/_test_graph/languages/harness/cairn_cc_wrap.py`. A project with no `build` key keeps today's fixed command lines unchanged. Planted cases: a build that reads a credential variable the graph strips does not see it; two test files with the same stem in different folders get two outputs and each is credited with its own result; a missing or duplicated output is refused.

**Installer registration decision — 2026-12-09.** The Maintainer authorized the wrapper registration and one Security Review of that registration:

> Authorize the registration and review

Step 2 adds one verbatim default-on `test-graph` entry to `install/_scaffold/config.py`, from `default-on/_test_graph/languages/harness/cairn_cc_wrap.py` to `dev/tools/_test_graph/languages/harness/cairn_cc_wrap.py`. The existing installer selects and copies the file using the same rules as the other test harness files. The Security Review covers the entry, its source and destination, and normal install and upgrade checks for the new file.

**Step 2 result (2026-12-09).** `32fe0587b` binds the configured build and ships the wrapper source. I ran a disposable C++ project through `test_graph.py run --files` on macOS with Python 3.13.13. Both same-stem files passed through the real C and C++ compilers, and the build did not see the planted credential. The C++ link required preserving Clang's C++ invocation name when the executable resolved to `clang`. The focused project-trust file passed 20 tests. Step 3 still needs to persist the compiler inputs the runner observed.

The authorized installer entry is in `1ed1f00ad`; its review is `3e58d480a`. I tested that exact installer against a new `solo-greenfield` project and an existing project installed from `32fe0587b`. The manifest listed the wrapper once. A fresh install and ordinary `upgrade --stage` and `--apply` from the target tree each copied the exact template bytes with a single matching lockfile row. An initial upgrade with `--to` reported the new file as pending by design; the successful upgrade used the exact target tree without `--to`.

**Step 3. The compiled refusals (rows 4, 5).** `check_inputs` no longer refuses an input outside the checkout; it logs each one in the result. `Row.forbidden` no longer refuses tracked `.mod`, `.smod`, `.gch` and `.pch` files (they are tracked, so already in the commit and the keys); `module-info.java` is a Java-language file, not named in the inventory, and stays. **How a project tightens (recommendation, following the Maintainer's "They can tighten it if they want", not a Decision):** one boolean key in the language's table, `strict_inputs`, default false. When true, `check_inputs` and the "compiler the wrapper did not log" check refuse as they do today. The plan reviewer's reading, which I share: a project test or build script cannot refuse an input the graph already read, so only a key gives the Maintainer's words an effect; without the key, step 3 is smaller. No result is marked inexact, rerun every time or kept from certification. Files: `languages/build.py`, `core/select.py`, twins.

**Step 3 result (2026-12-09).** `d47961674` stores bounded compiler observations in the existing local `runs.jsonl`. The graph's format-12 result file and published receipts keep their schemas. The scoped public run logged an extra input, reused its green result and certified. Changing a tracked precompiled header larger than 2 MiB outside the declared code roots staled that result. Enabling strict input checking also staled the relaxed pass. Strict mode refused an unexpected input and a complete wrapper bypass. The existing compiled cases were aligned with the accepted default and strict behavior in `e8b9c5ef`. The focused checks passed on macOS with Python 3.13.13 (23 cases in 43.09 seconds and 42 cases in 0.16 seconds). The committed coverage comparison exited 0. A mixture of logged and bypassed compiler invocations is outside strict mode's evidence.

The same investigation found a Step 1 defect. A tracked compiler ran in an ordinary private checkout at a different absolute path from the caller's and the run refused to save it. `b7169abd` keeps its checkout-relative identity while verifying and executing the private checkout's program. Absolute host programs keep their absolute identity. The disposable project went from run exit 4 to a successful preview, named run, reuse with no rerun and certification. Its compiler log verified where the tracked executable ran. Six focused tests passed on Python 3.13.13 in 39.15 seconds. I did not run Java-specific execution, real CMake or other hosts for these corrections.

**Step 4. Python: the project's interpreter (proposal, Python paragraph).** After the fold lands. `interpreted.python_program` reads the table's interpreter (naming rule in "Contract") and `launch_pytest` and `start_pytest` use it instead of `sys.executable`; the plug-in and pytest run in it, with `-I`, and Cairn's tools stay on their own interpreter. `python_program` neither reads nor writes the per-worktree interpreter binding (a high-risk surface, `dev/rules/protected-surfaces.md`). Its path, version and SHA-256 replace the tools' major.minor in the Python part of the fingerprint (`store.py` line 1457), so a change needs a canary first. An interpreter below the step-0 floor, or with no pytest, is refused with a stated message before any test runs. **The environment check:** `_measure_environment` (`store.py` line 2414) measures the watched packages in the tools' interpreter, and `check_observation` (`languages/python/environment.py` line 117) requires that to equal the plug-in's own report; under a project interpreter they differ and every run would be refused. Step 4 runs the measurement in the project interpreter (`environment.py` run there with `-I` through `run_child`) and leaves `check_observation` unchanged. Files: `languages/python/runner.py`, `languages/python/environment.py`, `core/store.py`, `core/select.py`, twins. Planted case: a project interpreter with a different package set than the tools' passes the environment check on its own packages.

**Step 4 result (2026-12-09).** `9d17e5615` runs pytest and its workers under the selected project interpreter. The macOS proof used a symlinked virtual environment with a watched package present only there. Its two-worker canary passed, the next run reused the result, and ordinary certification passed. Editing only the watched package metadata made certification refuse while leaving the prior pass on disk. The planted external and tracked interpreters left their markers untouched through preview and certification. A tracked forwarding interpreter whose package root could not be validated passively still ran and reused its test. Its read-only certification stayed unadmitted with a stated reason. The format-12 store remains readable by the former reader, public evidence contains the digest of the interpreter observation, and native-only admission and independent release pytest checks keep their prior behavior. The focused existing checks passed on Python 3.13.13 in isolated source, and the committed coverage comparison exited 0 with no incomplete lines. No other host ran for this step.

**Step 5. `pytest_config` and the Python canary (proposal, two paragraphs; two Change rows).** `pytest_config` becomes optional, required only when the project has Python tests; the `reserved`, `taken` and exact-entry checks apply only when it is present; a project with Python tests and none is refused as now. Every site that reads it takes the no-file case; each is checked by reading it: `core/store.py` lines 1071 (`_pytest_settings`), 1322 to 1341 (`pytest_hash`) and 2449; `languages/python/runner.py` line 203 (`-c <root>/<pytest_config>` is left off); and the `select.py` sites at lines 2417, 2503, 2615 to 2620 and 2803. The Python row accepts `canary = "<file>"` like the other rows, and `canary_folders` becomes optional; a table with no canary file, no canary folders and no `plugins` is refused as now. Part G in `store.py` reads the file entry as well as the folders. Files: `core/select.py`, `core/store.py`, `languages/python/runner.py`, twins. The reference-model plan that waited on this (`dev/plans/archive/2026-12-09-reference-model-idiomatic-pass.md`, "Python canary parity") closes here.

**Step 5 result (2026-12-09).** `ac35e818a` passed a disposable C project's preview, one named test and certification without `pytest_config`, `canary_folders` or pytest installed. The Python fixture ran its file canary before the other named test on cold admission and again when its pytest settings changed. Removing those settings refused the Python run before either test started. Both existing focused checks passed on macOS with Python 3.13.13 in 13.93 seconds, and the committed coverage comparison exited 0 without incomplete lines.

**Step 6. R (rows 9, 10, 11).** The named library must be absolute, outside the checkout, and not under the user's home or `R_LIBS_USER`, compared with `native.same_folder` (not `is_relative_to`) and refused before any file call if it begins with two slashes or backslashes (see "Contract"). A difference between the loaded set and `packages.csv` changes the result key and is recorded, not refused; the result certifies like any other (the Decision). Tracked `.Rprofile`, `.Renviron`, `Makevars` and `helper*`/`setup*` refusals go; `--vanilla` and no user library stay. Files: `languages/r/runner.py`, twins. (R's test-folder refusal also moves in the fold plan's "spec step"; coordinate the claim.) Planted case: an R library named by the upper-cased home path is refused.

**Step 6 partial result (2026-12-09).** `574d79c7` removes the R-specific tracked startup-file and test-folder refusals and strengthens the existing library path check. Three focused tests and the disposable upper-cased-home and network path refusals passed. Real `Rscript --vanilla` ignored a planted profile. The selector still needs to admit the project library setting, and the store needs to account for the reported package set in reusable result keys. Existing package equality remains in force until that path is complete.

**R library result (2026-12-09).** `521c1183f` lets the R plugin accept the project's `library` setting through the existing plugin validation. The reference CLI keeps the package store and published source layout. An R graph run copies the pinned extra packages into a stable private folder outside the home and records that location only in the generated test project. The actual disposable reference CLI recorded all five R files and reused all five on its second run. The normal model command wrote its output and left the generated project commit unchanged. The configured library replaced the legacy environment variable. The offline probe seeded matching installed R packages and the available Python provider. Eleven scoped tests passed on Python 3.13.13. The remaining Step 6 work is to bind and report the packages the test actually loaded in the reusable key.

**Step 6 completed (2026-12-10).** `0bea1af1d` puts bounded digests of installed package metadata and the packages each R test loaded into that file's existing format-12 result key. The runner retains the configured package list, library and origin checks. In disposable R-only and mixed R/Python projects, the runner reused and certified saved results. Adding a package to the allowed library made the R results stale while the Python result remained current. Changing the package metadata during execution or before the store write refused the stale result. Thirteen focused tests passed on macOS with Python 3.13.13. The committed coverage comparison exited 0 without an incomplete comparison.

**Step 7. Dropped by the Maintainer.** Runner parity (host and collection) is removed from this plan; see "Maintainer direction". C, C++, Fortran, Java, JavaScript, Julia, R and Rust (all eight) keep their Mac-only refusal; JavaScript, Julia, R and Rust also keep their refusal of release collection; Python and MATLAB are unchanged. The accepted proposal asks for no collection change apart from hosts (the collection wording came only with the parity direction), so none is kept. The number is not reused.

**Step 8. Documents.** Replace the "Host settings choose the programs, never the repository" paragraphs (lines 199 and 263 of the module page and twin) and the promise blocks of `build.py`, `native.py`, `r/runner.py`, `python/runner.py` and `interpreted.py`; update the `[tool.test_graph]` schema reference in the module page; say plainly that the plan reverses a stated design. The page claims no more than the code does: "credentials stay stripped" holds for native children only, since ordinary Python runs pass the whole environment except a few named variables (`python/runner.py` line 241).

**Step 8 result (2026-12-10).** `0a3bd02ca` documented the verified build, interpreter, compiler and R library settings. `8fabadc9f` adds the R package evidence to the module page and its shipped twin. `3b0853fd` places the existing project-trust test file in the unit roster for Mac, Linux and Windows. It keeps the Mac compiled-run assertions, exercises the Linux refusal, and applies POSIX marks to two shell-only cases. All 22 cases passed on macOS with Python 3.13.13 in 44.53 seconds. The strict roster check included the file on all three hosts. I did not run the file on Linux or Windows at this step.

## Scope check

Same as the proposal as the Decision accepted it: all eleven inventory rows as marked, with the **inexact-result rule withdrawn**. The Maintainer's words, verbatim: "I accept it as written, all eleven rows, but do not do the inexact results thing. Frankly testing isn't that important, and certifying a release isn't the same thing as certifying there are no bugs. If it's good enough for the maintainer (who, if they are using compiled languages are likely not novices) it's good enough for Cairn testing. They can tighten it if they want." Runner parity was added by direction and has since been removed (below). So no result is marked inexact; the proposal's evidence items about inexact, always-rerun and never-certifying results are dropped, and replaced by the checks below. **Scope delta**: one removal. Host parity (runner parity, step 7) is removed from the plan, with the Maintainer's words as the allowance ("Maintainer direction" below); nothing else differs from the Decision. The rows are mapped to steps: 1 to 3 (compilers, in-checkout program, jars) in step 1, 4 and 5 (outside input, prebuilt files) in step 3, 6 (Python interpreter) in step 4, 7 and 8 (`pytest_config`, Python canary) in step 5, 9 to 11 (R) in step 6.

**Open questions:** none. `strict_inputs` is kept as a recommendation that follows the Maintainer's "They can tighten it if they want"; the contract and program naming are settled in "Contract".

## Shown working

Tests with no network and no real CMake, in `tests/test_test_graph_project_trust.py` (new), using a stub compiler and `make` where present. Each fails under the error it guards:

- a project-named compiler is hashed into the fingerprint and a swap changes it; a compiler inside the checkout changes the result keys, not the fingerprint;
- a two-compiler build whose stub version strings are known appears in the record in the right order (a value the code did not compute);
- a build-file change reruns its dependents and no others;
- an untracked or outside-the-checkout input is named in the result and the result is stored and certifies; with `strict_inputs` it is refused;
- a build that reads a credential variable the graph strips (a planted one) does not see it;
- a tracked `.Rprofile` in the working folder is not read under `--vanilla` (a direct run on the Mac, R present);
- an R library under the user's home is refused; a package outside `packages.csv` changes the result key;
- pytest runs in a project interpreter other than the tools', its version in the fingerprint; one with no pytest, or below the floor, is refused before any test runs;
- a non-Python project (MATLAB or another row) with no pytest installed and no `pytest_config` entry runs and records its results;
- a Python copy whose canary is its public test runs that file first after an environment change;
- (dropped: the "kept refusals still fire" bullet re-tested code this plan does not edit; the credential case above stays.)
- the planted cases named in steps 1, 2, 4 and 6 (a tracked stub compiler run under `certify` leaves no marker; an upper-cased home path for the R library is refused; `//example.invalid/share/cc` is refused before any file call; two same-stem test files get two outputs; a project interpreter with other packages passes the environment check on its own).

**Not run:** a real CMake build (none installed here); a non-Mac host. Say so in the closeout. The existing `tests/test_reference_build.py` and the graph's own tests run for the touched languages only, scoped first; `tests/test_test_graph_port.py` took over 17 minutes in full on 2026-12-09, so it is not started unasked.

**An independent scientific check is accepted scope.** The proposal names one: the two-compiler stub build above, which fails if a wrong or swapped compiler is recorded first. It is kept as written.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

## Plan review -- Internal reviewer (Claude Sonnet 5.5) -- 2026-12-09

**Verdict: REVISE.** The scope matches the Decision, and the steps are the right size. Four things need fixing before anyone implements: the order against the three sibling plans contradicts them, step 5 misses places that read `pytest_config`, step 0 leaves the build contract to the implementer, and a Decision is labelled as if it were settled. I read the plan, the code it cites at `0e2806954` and the sibling plans' headers. I ran nothing.

**Foundations** (one line each):

1. **What already exists?** The reuse list is sound (`native.run_child`, `child_env`, `host_folder`, `build.dependencies`); I confirmed each exists in `languages/native.py` and `languages/build.py`. One gap: the wrapper must know the real compiler to call, and `_compiler` already resolves it, so say the wrapper receives that path from `_compiler` rather than looking it up again.
2. **Is the arc complete?** No. See findings 1 and 2.
3. **Is there a simpler set of changes, including fewer tests?** Mostly yes. The 12 test bullets are at the limit; the "kept refusals still fire" bullet re-tests code this plan does not edit and can go. Step 3's `strict_inputs` is the one optional mechanism (finding 4).

**Findings**

1. **The ordering contradicts the sibling plans, which now exist (blocking).** This plan says none is "on the board as a plan yet" (line 19); all three have plans at `awaiting-plan-review`, and they disagree with it.
   - Release certification's plan (lines 19 to 20) says it must land after the graph trusts plan. This plan's step 7 waits for release certification. Neither can start.
   - The environment plan (line 15) says its reader (its steps 2 to 5) lands before this plan's Python row and compiler lookups. This plan (line 23) says environment lands after its steps 1 and 4.
   - The fold plan (line 41) recommends fold, then this plan, which agrees with this plan.
   - Fix: pick one order for all four plans and say it once. The least costly: fold first; environment reader second (so step 1 reads one more source rather than leaving a hook); this plan; release certification last, as its own plan already says. Then step 7 no longer waits on release certification, and release certification handles the parity this plan produces. Replace the "written at the same time" paragraph with what the sibling plans actually say, and ask the Maintainer to confirm the order, since three plans are involved.
2. **Step 5 lists too few edit sites (blocking).** `pytest_config` is read in more places than "Part G" and the `select.py` checks:
   - `core/store.py` line 1071 (`_pytest_settings` reads the file with no guard), lines 1322 to 1341 (`pytest_hash`), and line 2449.
   - `languages/python/runner.py` line 203 passes `-c <root>/<pytest_config>` to pytest.
   Making the key optional means each of these takes the no-file case. Name them in the step and add `languages/python/runner.py` to its file list; the "non-Python project runs with no `pytest_config`" test in "Shown working" only covers them if they are all reached. Check by reading each site, not by a wide run.
3. **Step 0 pushes design decisions to the implementer (should fix).** The build contract (what variables the build gets, what it must leave behind) and the program-naming rule are the interface that adopters will write projects against, so they are the Maintainer's to see before step 2, not a paragraph the implementer writes mid-flight. The plan already recommends answers; move them from "recommendation" into a short "Contract" section of this plan, flagged as the open question, so the Maintainer can accept it with the plan. Also name two spike risks in step 0 (b): CMake and `make` probe the compiler with `--version` and `-dM -E` before the real build, so the wrapper must pass those through unlogged and unchanged; and a wrapper run as `CC` needs an executable with an absolute interpreter in its first line, so it cannot use `/usr/bin/env`. The plan says "`/usr/bin/env`-free" but not why; one clause would help the implementer.
4. **A Decision is written as settled (should fix).** Step 3 labels `strict_inputs` "(Decision)". Only the Maintainer decides, and line 89 lists it as an open question. Relabel it "Recommendation". My read: keep the key, because the Maintainer's words ("They can tighten it if they want") ask for a way to tighten, and a project test or build script cannot refuse an input the graph already read. If the Maintainer wants no key, step 3 shrinks.
5. **Step 7 rests on one reply (should confirm).** "Yes, widen group 3 that way" is the only word for removing `refuse_host`; the plan itself says the survey reads those refusals as "not yet tested elsewhere", and nothing here has run on a non-Mac host. Put the open question to the Maintainer in these words: "Remove the Mac-only refusal for JavaScript, Julia, R and Rust, with the platform recorded in each result?" and name the list it refers to, so the answer is unambiguous.
6. **Step 1 and the stripped environment (note for the Security Review, not a finding of mine).** Letting a project name a program inside the checkout, and run its own build, is a trust-boundary change. The plan keeps `child_env` and hashes the program, which is the right shape; I did not judge the sufficiency.

**Not checked:** whether the wrapper approach works on `clang` and `gfortran` (step 0 measures it); the sibling plans beyond their ordering paragraphs; the module-page line numbers 199 and 263 (I saw the first paragraph at line 199 only); any non-Mac host.

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer) -- 2026-12-09

**Obligation**: Internal Security Review

**Verdict: REVISE.** The direction holds: a project-named compiler, build or interpreter run inside `run` reaches nothing a test could not already reach, and the plan keeps `child_env` and the bounds. Six edits are needed where the plan's new inputs reach further than a test does: two commands that promise to run nothing would run branch-chosen programs, two path checks can be bypassed or reach other people's files, Windows has two gaps, and one kept check in step 4 is left unnamed. Read at `53d92b306`; the probes are listed below.

**Threat model.** Attacker: the author of a branch the graph is pointed at (a contributor's pull request, a downloaded project). They control every tracked byte, including the `[tool.test_graph]` table. A second attacker: another person with an account on the same machine (a shared lab Mac, a cluster), who can write shared folders such as `/tmp`. Harm: code run with the user's rights outside `run`; code run from a file someone else can replace; the user's Windows login answer sent to a remote host; a result credited to the wrong test file. Out of scope, by the Decision: anything a test can already do during `run`.

**What I ran** (macOS, system `python3 -I`, probes in the scratch folder, discarded):

- Case on the Mac's disk. `native.toolchain` today refused `<checkout>/cc` ("lies inside the checkout") and accepted and ran the same file spelled `<CHECKOUT>/CC` (it printed the stub's version). `Path('<$HOME upper-cased>/Library').resolve()` keeps the case, `is_relative_to(Path.home())` is `False`, and `os.path.samefile` on the two spellings is `True`.
- Shared folders: `/private/tmp` and `/Users/Shared` are both `drwxrwxrwt` (anyone may write) on this Mac.
- `ntpath.defpath` is `'.;C:\\bin'`: on Windows the fixed `PATH` that `child_env` sets starts with the current folder.

**Findings**

1. **`certify` and `run --preview` would run programs the branch chose.** `certify_command` says it "Runs and writes nothing" (`core/store.py` line 3447). It and `run --preview` (`_prepare_run`, line 2613) build the fingerprint, which calls each runner's `identity` (line 1450). For C, C++ and Fortran, `identity` runs the compiler with `--version` and `-dM -E` (`languages/build.py` lines 110 to 112). Today the host settings choose that program. After step 1 the table chooses it, including a file inside the checkout. `native.begin` also runs `identity` before `acquisition` checks any file against the commit (`native.py` lines 647 to 649). Satisfier: step 1 says a program inside the checkout is never run to measure an identity. Its identity is its hash from `native.committed_file`, and its name joins `verified`, so `check_after` sees a build that rewrites its own compiler. Version probes and the step-4 floor and pytest check run only inside `run`, through `run_child` with `child_env`, a fresh working folder and, for Python, `-I` (isolated mode: no `PYTHON*` variables, no current folder on the import path). One planted case: `certify` on a table naming a tracked stub "compiler" that writes a marker file leaves no marker.
2. **"Inside the checkout" and "under the home folder" must compare folders, not spellings.** The probes above show the current `is_relative_to` test is bypassed by case on the Mac. After this plan the same test decides whether a program is verified against the commit or fingerprinted as a host program (step 1), and whether the R library is under the user's home or `R_LIBS_USER` (step 6). Satisfier: one helper in `native.py` that walks the ancestors of the resolved path and compares each with the folder by `os.path.samefile` (same device and file number). Use it for the checkout, home and `R_LIBS_USER` checks. A program inside the checkout is named by a checkout-relative path read through `native.plain_file` (no `..`, no link); an absolute table path that the helper places inside the checkout is refused. One planted case: an R library named by the upper-cased home path is refused.
3. **A table can name a path that another local user controls.** A committed value such as `/tmp/cc`, `/Users/Shared/rlib` or a cluster scratch folder runs whatever that other person puts there, with the user's rights. Another account holder is outside the project's trust, so this is the credentials class the Decision keeps. A compiler's hash in the fingerprint only notices a swap (canary first) and then runs it; the R library has no hash at all. Satisfier: `project_program` (programs and jars) and the step-6 library check refuse a table-named path whose file or any parent folder can be written by group or others, except a sticky folder (`/tmp`'s mode) whose entry below is owned by the user or root. Host settings the user sets are left alone. One planted case: a program in a fresh mode-0777 folder is refused. If the Maintainer finds this stricter than the project, record it as a residual risk instead.
4. **Windows: refuse network-share paths and the current folder before any file call.** Python and MATLAB already run on Windows, and step 4 lets the table name the Python interpreter; step 7 adds the other rows. On Windows, merely resolving or checking a path like `\\host\share\python.exe` connects to that host over Windows file sharing (SMB) and answers its login challenge with a response computed from the user's credentials (`dev/modules/security-review.md`, "File and path handling"). With finding 1 unfixed, `certify` alone would do it. No helper for this exists in `dev/tools` (searched for `UNC` and "network share"). Satisfier: `project_program` and the library check refuse a value that starts with two slashes or backslashes, in either direction, or with `\\?\` or `\\.\`, before any resolve, stat or open. A bare name is looked up only in the absolute entries of the fixed `PATH` and then run by its absolute path; `store.py` line 1424 already keeps only `os.path.isabs` entries, so reuse that rule. One planted case: the refusal of `//example.invalid/share/cc` happens before any file call. It runs on the Mac.
5. **Step 7: `run_child` cannot bound a child on Windows.** Its kill uses `os.killpg` (`native.py` line 334), and it also uses `os.pread`, `pass_fds` and `start_new_session`. All four are POSIX-only. On Windows the time-limit path would raise `AttributeError` before it killed anything, so the child would outlive the graph. I read this; I did not run on Windows. MATLAB already reaches this path on Windows (`matlab/runner.py` line 237). Linux has these calls. Satisfier: step 7 keeps the refusal on a host where `run_child` cannot bound a child (`os.name == 'nt'`), for the four rows it opens, or adds a Windows kill with one planted timeout case. The module page says which. This also answers the plan review's finding 5 in part: removing the refusal is safe on Linux and is not yet safe on Windows.
6. **Step 4 omits the environment check it would break.** `_measure_environment` (`store.py` line 2414) measures the watched packages in the tools' own interpreter. The plug-in reports its own measurement, and `check_observation` (`languages/python/environment.py` line 117) requires the two to be equal. Under a project interpreter they differ, so every run is refused unless step 4 changes the check, and the plan names neither file. Satisfier: step 4 runs the measurement in the project interpreter (`environment.py` run there with `-I` through `run_child`), leaves `check_observation` unchanged, and adds both files to its list. It also says that `python_program` neither reads nor writes the per-worktree interpreter binding, which is a high-risk surface (`dev/rules/protected-surfaces.md`); the tools stay on their bound interpreter.

**Smaller edits to steps 0 to 2** (one line each in the plan; no planted case needed):

- Jars: "a fetch is recorded" can be read as the graph downloading. Say the graph never downloads; a `jar` key names a file under the program rules; a download made by the project's own build belongs to the build and is not detected.
- Build contract: "one executable per requested file, named by the file's stem" lets `a/test_x.c` and `b/test_x.c` share one executable. The graph would then run A's code under B's name and credit B with A's result. Today executables are numbered (`build.py`, `test-{len(built)}`). Name outputs by a graph-given index, and refuse a missing, duplicated or linked output.
- Wrapper log: `read_log` reads through `native.read` (a regular file, no link, bounded). The log lives in a `tempfile.mkdtemp` folder (owner-only) beside `CAIRN_BUILD_DIR`, not inside it. Every logged string is printed only through `select._safe`. The wrapper starts as the tools' interpreter with `-I`. The build can write to the log, so the plan should say the record holds only what the build allowed. That makes `strict_inputs` a project's own tightening, not a guard.

**Residual risks** (for the Maintainer's disposition; no plan change proposed):

- R1. Ordinary Python runs pass the whole environment except a few named variables (`python/runner.py` line 241), so "credentials stay stripped" holds for native children only. The step-8 module page should not claim more than that.
- R2. Logged outside-input paths contain host paths, user names included. The store sits in the Git common folder (`find_store`, `store.py` line 170) and is not committed. If release certification puts these paths in a published receipt, that plan has to keep them out.

**On the plan review.** I agree the "kept refusals still fire" bullet can go, but keep its credential case: a build reading a stripped variable is the step-2 planted case. Each new refusal above needs only its one planted case.

**Not run:** Windows and Linux; a real CMake build; the wrapper; any graph command (findings 1 and 6 come from reading the code, not from running `certify` or pytest under a second interpreter).

## Response -- Claude Sonnet 5.5 (Developer, plan author) -- 2026-12-09

Every finding is answered. The plan is revised in place and set to ready-to-implement; there is no re-review, as the coordinator ruled. The order and several answers are the coordinator's ruling by the rules, marked below.

**Plan review**
1. **Order: accepted (coordinator's ruling).** Fold first, then the environment plan's loader and reader steps, then this plan in full, then release certification. The "written at the same time" paragraph is replaced with what the sibling plans say; step 7 no longer waits on release certification, whose plan (line 18) already says it follows this plan.
2. **Step 5 edit sites: accepted.** `store.py` lines 1071, 1322 to 1341 and 2449, `python/runner.py` line 203 and the `select.py` sites are named in step 5, with `python/runner.py` added to the file list; each is checked by reading.
3. **Contract left to the implementer: accepted (coordinator's ruling).** A "Contract" section now holds the build contract and the program-naming rule; the accepted proposal covers them, so no new acceptance is asked. The two spike risks (probes passed through; absolute interpreter, not `/usr/bin/env`, and why) are in it. Foundation 1: the wrapper is given the real compiler's path by `_compiler`.
4. **A Decision written as settled: accepted.** Step 3 now reads "recommendation, following the Maintainer's 'They can tighten it if they want'". The key is kept for the reason the review gives.
5. **Step 7 rests on one reply: accepted, and it is worse than the review read.** The question "Yes, widen group 3 that way" answered is not in the repository. Its only record, `dev/plans/archive/2026-12-09-shared-helpers-group-3.md` line 173, shows it answered a proposal to widen the shared-helpers group 3 plan with seven survey findings, none about host or collection refusals; the proposal's Decision says only that "the same reply covered this item". I cannot tell that it covers step 7, so step 7 is held and the question is in the plan and in the header (`Waiting on Maintainer`). The other steps do not wait on it.
6. **Step 1 and the stripped environment: noted.** Answered by the Security Review findings 1 to 4 below.
- **Foundation 3 (fewer tests): accepted.** The "kept refusals still fire" bullet is dropped; the credential case stays.

**Security Review**
1. **`certify` and `run --preview` run branch-chosen programs: accepted.** A tracked program is a checkout-relative file, never run to measure an identity; its hash and name go to the result keys and `verified`; probes run only inside `run` (step 1, "Contract"). Planted case: a tracked stub that writes a marker, run under `certify`.
2. **Case-blind folder tests: accepted.** `native.same_folder` (ancestor walk with `os.path.samefile`) replaces `is_relative_to` for the checkout, home and `R_LIBS_USER`; planted case with an upper-cased home path (steps 1 and 6).
3. **A table can name a path another local user controls: not a refusal (coordinator's ruling); recorded as a residual risk.** See the first residual risk below.
4. **Windows network-share paths: accepted.** Refusal of a leading two slashes or backslashes, `\\?\` or `\\.\` before any file call, in the naming rule and in step 6; bare names resolve only in the absolute entries of the fixed `PATH`. Planted case on the Mac.
5. **Step 7 and `run_child` on Windows: accepted.** Step 7 keeps the refusal for `os.name == 'nt'` for the four rows; Linux is allowed and untested; the module page says which.
6. **Step 4 and the environment check: accepted.** The measurement runs in the project interpreter with `-I`, `check_observation` is unchanged, both files are in step 4's list, and `python_program` does not touch the interpreter binding.
- **Smaller edits: accepted.** Jars (the graph never downloads; a download by the project's build is not detected), output naming by graph-given index with refusal of a missing, duplicated or linked output, and the log (owner-only folder beside the build folder, `native.read`, `select._safe`, the wrapper under `-I`, and `strict_inputs` is a project's own tightening, not a guard) are in "Contract" and step 2.
- **R1: accepted** in step 8: the page claims stripped credentials for native children only. **R2: noted;** logged outside-input paths hold host paths and user names; the store is not committed, and release certification (which comes after this plan) must keep them out of any published receipt. I have not edited that plan.

**Residual risks (for the Maintainer's disposition)**
- **A table-named path in a folder other local users can write** (for example `/tmp/cc` or `/Users/Shared/rlib`) runs whatever another account puts there, with the user's rights. Not refused, by the Maintainer's principle that the graph trusts no more strictly than the project: the project's own build would run that program too. The compiler's hash in the fingerprint notices a swap (canary first) and then runs it; the R library has no hash. Host settings the user sets are not affected.
- The remainder (R1, R2) as above.

**Scope delta**: one removal, host parity (step 7), allowed by the Maintainer's words in "Maintainer direction". Everything else preserved.


**Update after the Maintainer's answer (2026-12-09).** Step 7 is dropped and the `Waiting on Maintainer` line is removed; the plan stays ready-to-implement. Response items above that mention step 7 (plan review 5, Security Review 5) are kept as the record: the Windows `run_child` finding no longer applies because no row is opened to Linux or Windows. Scope delta recorded in "Scope check". Tests for step 7, including the `os.name == 'nt'` table test, are removed.

## Code review -- <reviewer> -- <YYYY-MM-DD>

One review of the code, in the same form. Does every new or changed public function carry a `Promises:` block, and is any function or method called from outside its module, file or class (not counting tests) still named private?

## Implementation closeout -- Codex (Implementation) -- 2026-12-10

The step records above cover the selected programs, wrapper, compiled inputs, Python canary and R library. `68c5c4a29` preserves the caller's confirmed environment record throughout private graph acquisition. The joint disposable check ran, reused and certified a Python test. An interpreter version change required explicit admission and one canary. The caller record stayed byte-identical. The subsequent `e68894478` public environment check covers version drift after retargeting a symlink.

The program and package checks used disposable sources on macOS. I did not run a real CMake build or compile on Linux or Windows for this plan. The existing Mac-only runner policy stays. The broader host graph runs have their own evidence record.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 13712 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| code-review-response | gpt-6.2-sol | high | 45 | 2779887.6 | none | unknown |
| code-review | gpt-6.2-sol | high | 56 | 997848 | none | unknown |
| 8 | gpt-6.2-sol | high | 77 | 2967323.6 | none | unknown |
| Code review | gpt-6.1-terra | medium | 19 | 99118.4 | none | unknown |
| 6 | gpt-6.2-sol | high | 146 | 6299144.8 | none | unknown |
| 4 | gpt-6.2-sol | high | 117 | 9381926.4 | none | unknown |
| 5 | gpt-6.2-sol | high | 34 | 2658527.4 | none | unknown |
| coordination | gpt-6.2-sol | high | 15 | 1073017.8 | none | unknown |
| 3 | gpt-6.2-sol | high | 71 | 1726448 | none | unknown |
| 6 | gpt-6.1-terra | medium | 19 | 86179.4 | none | unknown |
| 1 | gpt-6.2-sol | high | 24 | 639602.8 | none | unknown |
| 4 | gpt-6.1-terra | medium | 116 | 4080045.6 | none | unknown |
| 2-closeout | gpt-6.2-sol | high | 19 | 1714950.6 | none | unknown |
| 2 &#8212; wrapper installer Security Review | gpt-6.2-sol | high | 21 | 331843.6 | none | unknown |
| 2-installer-registration | gpt-6.2-sol | high | 8 | 680802.8 | none | unknown |
| 2-build-wrapper | gpt-6.2-sol | high | 12 | 1054149 | none | unknown |
| 2-focused-checks | gpt-6.2-sol | high | 11 | 947676.4 | none | unknown |
| installer-registration-decision | gpt-6.2-sol | high | 10 | 836066.2 | none | unknown |
| plan-paths | gpt-6.2-sol | high | 7 | 578379.8 | none | unknown |
| 2-wrapper-driver | gpt-6.2-sol | high | 9 | 755945.4 | none | unknown |
| 2 | gpt-6.1-terra | medium | 13 | 79643.8 | none | unknown |
| Step 2 | gpt-6.1-terra | medium | 148 | 1800275.8 | none | unknown |
| Step 1 | gpt-6.1-terra | medium | 121 | 961971.6 | none | unknown |
| Step 0 | gpt-6.1-terra | medium | 19 | 71644.2 | none | unknown |
| record Maintainer direction on step 7 | claude-opus-5-5 | high | 42 | 2891184.8 | none | unknown |
| eight-mac-only | claude-sonnet-5-5 | medium | 3 | 76977.6 | none | unknown |
| drop-step-7 | claude-sonnet-5-5 | medium | 6 | 158992.3 | none | unknown |
| respond-to-reviews | claude-sonnet-5-5 | medium | 11 | 738191.2 | none | unknown |
| open-plan | claude-sonnet-5-5 | medium | 19 | 745579.1 | none | unknown |
| answer plan reviews | claude-opus-5-5 | high | 4 | 385807.8 | none | unknown |
| plan-stage Security Review | claude-opus-5-5 | high | 11 | 568660.2 | none | unknown |
| plan review | claude-opus-5-5 | high | 11 | 869158 | none | unknown |

Commits: 34 before the archive commit (changed the plan or name it).

## Security Review -- GPT-6.2 Sol (high), installer registration -- 2026-12-09

**Verdict.** Pass for the one registration authorized at `75b54e70`. I
checked the committed decision and installer at that revision. The proposed
`verbatim=True` row maps
`templates/modules/default-on/_test_graph/languages/harness/cairn_cc_wrap.py`
to `dev/tools/_test_graph/languages/harness/cairn_cc_wrap.py`. It has the same
source and destination directories as the three existing harness rows
(`install/_scaffold/config.py:1765`). A case-insensitive search of the installer
and lockfile found the `cairn_test.c` row and no existing wrapper claim.

The row adds one fixed write for adopters who select `test-graph`. Both paths
are fixed relative paths. Install uses the existing verbatim copy and path
containment check. Upgrade uses the existing module roster, destination
ownership, collision and linked-path checks. The copy paths read and write
the wrapper as data. The published manifest includes the row and the existing
Layer 4 security scan takes verbatim Python sources from that manifest.
I found no change to those protections in the authorized row.
(`install/_scaffold/install.py:1855`,
`install/_scaffold/upgrade.py:1366`,
`dev/release/security_check.py:653`.)

**Smallest delivery check.** From the implementation commit, install once into
a disposable target with a preset that includes `test-graph`, such as
`solo-greenfield`. Check the `--manifest` output for one verbatim row and check
that the installed file has the source bytes and a single matching lockfile
record with the canonical `modules/` source, `verbatim: true` and the installed
digest. In that same disposable target, remove only the file and its lock
record to model an adopter from before the wrapper. Run ordinary
`upgrade --stage` and `upgrade --apply` from the implementation tree and repeat
the file and lockfile checks. This exercises the existing new-module-file
path. That path stages UTF-8 text, so the byte comparison also checks that
the wrapper survives the upgrade copy. The existing occupied-destination and
linked-path guards remain applicable.
(`tests/test_upgrade_module_additions.py:324` and
`tests/test_upgrade_module_additions.py:385`.)

**Coverage.** I read the committed installer and the authorization at
`75b54e70`. I checked that `32fe0587b` holds the source and its installed
twin as identical regular files with UTF-8 text and LF line endings. The
registration was still pending at that commit. I did not run installation,
upgrade, the wrapper, the test graph or a test suite. This review covers
delivery of the file.

## Code review -- Codex (Internal Code Reviewer) -- 2026-12-10

**Verdict: REVISE.** I found stale promises and two issues named by the code
review template in the implementation handed off at `d9287c2b`.

1. **The compiled runner still promises host-only selection.**
   `dev/tools/_test_graph/languages/build.py:20` says compilers, the JDK and
   jars never come from project settings, but its `_compiler`, `_jdk` and
   `_jar` functions accept those settings. `native.py:18` and the `toolchain`
   docstring also say host settings alone choose the program, although
   `build.py:141` and `build.py:184` pass a project-selected host path through
   `selected`. Update these promises and docstring to describe the actual
   selection and retained checkout rules, and update the shipped twins and
   lockfile entries. A direct read settles the discrepancy.
2. **A changed public function has no Promise block.**
   `languages/python/runner.py:196` changes `launch_pytest` to accept the
   project interpreter, but its docstring has no `Promises:` block. Add the
   outward contract, or record the Maintainer's disposition.
3. **New cross-module calls use a private name.**
   `languages/native.py:232` and `languages/interpreted.py:176` call
   `select._kernel()` from outside its module. Expose or reuse an appropriate
   public access path, or record the Maintainer's disposition.

**Foundations.** The implementation reuses `native.run_child`, `child_env`,
`host_folder` and `build.dependencies`; I found each by name. The runner and
module documentation have shipped twins; finding 1 identifies a contract that
did not follow the behavior. I did not identify a smaller mechanism that
preserves the accepted outcomes.

**Coverage and limits.** I read the committed plan, closeout and selected
implementation paths for program selection, Python execution, the compiler
wrapper and R package reporting. I searched the program and helper names and
the host-only wording, including known positives. I did not inventory every
changed public function or cross-module call, run the implementation tests,
or run CMake, Linux or Windows. I relied on the plan's recorded focused tests
and disposable public-path checks; Linux PATH prerequisites remain unverified.
The wrapper records only calls routed through it, as the implementation states.

## Code-review response — Codex (Implementation) — 2026-12-10

`709192397` resolves the three findings. The build and native runner Promises name project-selected programs and the retained checkout rules. `launch_pytest` promises to run only the bound pytest command. Graph callers use the public `session_kernel` accessor. The accessor rename keeps its existing implementation. The eight installed twins match. Twelve targeted cases passed in 1.03 seconds and the public CLI opened under macOS Python 3.13.13. The committed coverage comparison exited 0 without an incomplete comparison.

The configured Linux VM has `make` on the fixed path. Its PATH lacks `clang`, `clang++` and `gfortran`. `69abc610` keeps the existing Mac compiler runs and gives the same wrapper checks controlled compilers when Linux has none. The three cases passed in 1.05 seconds with real compilers on macOS and in 0.49 seconds from exact source bytes in isolated Linux scratch, both with Python 3.13.13. The Linux check left the host branch unchanged. I did not execute the complete file on Linux or Windows for this step.
