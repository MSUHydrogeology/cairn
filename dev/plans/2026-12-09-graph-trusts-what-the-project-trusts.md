<!-- Plan opened from the accepted heavy proposal; see the template for the lifecycle. -->

# Plan: The test graph trusts what the project trusts

**Source proposal**: dev/proposals/archive/2026-12-09-claude-graph-trusts-what-the-project-trusts.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

Heavy tier, as the Decision fixed it. Read at the working tree on `0.11-dev` after `21d31fd33`, with the test-coupling build's edits uncommitted beside it; nothing was run.

## Build summary

A project can name its own compilers, its own build and its own Python interpreter for the test graph, the graph records what it saw instead of refusing, and the refusals that guard credentials, other users' data and publishing stay.

## What exists

**Order against the three sibling plans** (written at the same time; none is on the board as a plan yet, so this is my reading of their accepted proposals):

- **Runner fold** (`dev/proposals/archive/2026-12-09-claude-fold-runner-execute-steps.md` once archived; today `dev/proposals/2026-12-09-claude-fold-runner-execute-steps.md`) lands **before** this plan's Python and parity steps. It deletes Python's second launch branch (`_whole` in `interpreted.py`) and moves Rust's and MATLAB's start-up into shared helpers. My Python step edits `launch_pytest` and `start_pytest`, and my parity step edits `Row.refuse_host` and `Row.refuse_collect`; doing either first means editing code the fold deletes. Steps 1 to 3 below (compiled build, in `build.py` and `native.py`'s `toolchain`) do not touch the fold's code and may start first.
- **Release certification** (`dev/proposals/2026-12-09-claude-ship-release-certification.md`) lands **before** this plan's collection step (step 7). It decides what release collection is in the shipped graph and removes every `graph_release.py` reference; my parity step would otherwise edit `native.refuse_collect`, `native.collect` and `native.receipts` while that plan rewrites them. Its other steps and mine do not overlap.
- **Project environment** (`dev/proposals/2026-12-09-claude-establish-the-project-environment.md`) lands **after** this plan's steps 1 and 4. It adds the host record (`interpreters`, `compilers` in `local-env.json`) that says where a program is. This plan builds the one lookup (project table, then host setting `CAIRN_*`) and leaves a single place where the record becomes a third source; the environment plan fills it. Until then the host setting is the only fallback. Its install questions, its other sections and its drift check do not depend on this plan and may land any time.
- **The test-coupling build** (live; uncommitted edits in `dev/tools/_test_graph/core/coupling.py`, `core/facts.py`, `languages/scan.py` and the `c`, `cpp`, `javascript` and `r` `reader.py` files, with their `templates/` twins, and `tests/test_test_graph_coupling.py`). This plan edits none of those files. It does edit `languages/r/runner.py` (not `reader.py`), `core/select.py` and `core/store.py`, which the coupling build may also touch; every step re-reads `git status` and the claims first and takes the claim before editing.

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

**Planned symbols** (new public names; each gets a `Promises:` block):
- `native.project_program(config, key, role, root)`: resolve a program the project's table names, else the host setting; hash it; say which source won.
- `languages/harness/cairn_cc_wrap.py` (a small file run as `CC`, `CXX` and `FC`): log each invocation and the compiler's dependency list.
- `build.read_log(path)`: read the wrapper's log into inputs and compilers.
- `interpreted.python_program(config, root)`: the project interpreter's identity (path, version, SHA-256), with the floor and pytest check.

Proposed paths:
- `dev/tools/_test_graph/languages/harness/cairn_cc_wrap.py`
- `templates/modules/default-on/_test_graph/languages/harness/cairn_cc_wrap.py`
- `tests/test_test_graph_project_trust.py`

## The work

Doctrine surface: the descriptive layer (`dev/modules/test-graph.md` and its twin) and the promise blocks of the files below. No `AGENTS.md` change. Each shipped file changes together with its `templates/modules/default-on/_test_graph/` twin and the `dev/.cairn/cairn-lock.yml` rows. Prose edits are exact replacements. One commit per step; declare the step with `intent.py stage`, claim the files (alone, unpiped), print the branch before each commit.

**Not measured, and measured first (step 0).** Four facts are assumptions today: (a) the oldest Python the plug-in supports (run `vermin` as `tests/test_python_floor.py` does, on `plugin.py` and what it imports); (b) whether a `/usr/bin/env`-free wrapper script can log argument lists and run a second `-M` dependency pass for `clang` and `gfortran` without changing the build's outputs; (c) what contract a project build must meet for the graph to use its output (below); (d) how a committed table names a program that lives at different paths on different machines. This Mac has `make`, `clang` and `gfortran` but **no `cmake`**, so a real CMake run cannot be shown here; CMake is covered only by a stub.

**Step 0. Measure and write the contract.** Record in this plan (revise it in place): the Python floor; the wrapper spike result on `clang` and `gfortran`; the build contract, stated in one paragraph. My recommendation for the contract: the graph runs the project's build command with the variables `CC`, `CXX`, `FC` (the wrapper), `CAIRN_BUILD_DIR` (a fresh folder outside the checkout), `CAIRN_HARNESS` (the harness folder) and `CAIRN_TESTS` (the requested test files, one per line); the build must leave one executable per requested file in `CAIRN_BUILD_DIR`, named by the file's stem, linked with the harness. The graph then runs each as today. For the program-naming question (d), my recommendation: the table value is a checkout-relative path, an absolute path, or a bare name; a bare name is looked up in the host setting, then the fixed `PATH`. If the contract cannot be written in one paragraph, stop and bring it to the Maintainer.

**Step 1. Project-named programs (proposal 1, 2; rows 1, 2, 3).** `native.toolchain` gains the project-first rule through `project_program`: the table names the program; a host setting is used only where the table names none; the host record from the environment plan plugs in here later. A program outside the checkout goes into the runner fingerprint (path, version, SHA-256). A program inside the checkout is no longer refused: its SHA-256 goes into the result keys (`acquisition` binds it with the setup file), so editing it reruns its dependents and does not force a canary on every commit. `build.py` `_compiler`, `_jdk` and `_jar` take the table's names first. A fetched or named jar is hashed and bound; a fetch is recorded, not refused. Keys are added to the `select.py` table check with the same shape rules as other program keys. Files: `languages/native.py`, `languages/build.py`, `core/select.py`, twins.

**Step 2. The project's build and the recording wrapper (proposal 1, 2).** Add the table keys `build` (a CMake configure-and-build, a `make` target or a script) and the wrapper. The graph writes the wrapper into scratch, sets `CC`, `CXX` and `FC` to it, runs the build through `run_child` with `native.child_env` (credentials stay stripped), into a fresh build folder outside the checkout, and reads the log with `build.read_log`. The build files and build settings are tracked files named in the table and are bound into the result keys beside the setup file. A project with no `build` key keeps today's fixed command lines unchanged. Files: `languages/build.py`, `languages/native.py`, the harness wrapper `dev/tools/_test_graph/languages/harness/cairn_cc_wrap.py` and its twin `templates/modules/default-on/_test_graph/languages/harness/cairn_cc_wrap.py`.

**Step 3. The compiled refusals (rows 4, 5).** `check_inputs` no longer refuses an input outside the checkout; it logs each one in the result. `Row.forbidden` no longer refuses tracked `.mod`, `.smod`, `.gch` and `.pch` files (they are tracked, so already in the commit and the keys); `module-info.java` is a Java-language file, not named in the inventory, and stays. **How a project tightens (Decision):** one boolean key in the language's table, `strict_inputs`, default false. When true, `check_inputs` and the "compiler the wrapper did not log" check refuse as they do today. No result is marked inexact, rerun every time or kept from certification. If the Maintainer prefers no key, a project tightens with its own test or build script; that is the alternative and costs no code. Files: `languages/build.py`, `core/select.py`, twins.

**Step 4. Python: the project's interpreter (proposal, Python paragraph).** After the fold lands. `interpreted.python_program` reads the table's interpreter (or the host fallback) and `launch_pytest` and `start_pytest` use it instead of `sys.executable`; the plug-in and pytest run in it, and Cairn's tools stay on their own interpreter. Its path, version and SHA-256 replace the tools' major.minor in the Python part of the fingerprint (`store.py` line 1457), so a change needs a canary first. An interpreter below the step-0 floor, or with no pytest, is refused with a stated message before any test runs. Files: `languages/python/runner.py`, `core/store.py`, `core/select.py`, twins.

**Step 5. `pytest_config` and the Python canary (proposal, two paragraphs; two Change rows).** `pytest_config` becomes optional, required only when the project has Python tests; the `reserved`, `taken` and exact-entry checks apply only when it is present; a project with Python tests and none is refused as now. The Python row accepts `canary = "<file>"` like the other rows, and `canary_folders` becomes optional; a table with no canary file, no canary folders and no `plugins` is refused as now. Part G in `store.py` reads the file entry as well as the folders. Files: `core/select.py`, `core/store.py`, twins. The reference-model plan that waited on this (`dev/plans/archive/2026-12-09-reference-model-idiomatic-pass.md`, "Python canary parity") closes here.

**Step 6. R (rows 8, 9, 10).** The named library must be absolute, outside the checkout, and not under the user's home or `R_LIBS_USER` (reusing `native.host_folder` plus a home check). A difference between the loaded set and `packages.csv` changes the result key and is recorded, not refused; the result certifies like any other (the Decision). Tracked `.Rprofile`, `.Renviron`, `Makevars` and `helper*`/`setup*` refusals go; `--vanilla` and no user library stay. Files: `languages/r/runner.py`, twins. (R's test-folder refusal also moves in the fold plan's "spec step"; coordinate the claim.)

**Step 7. Runner parity: host and collection.** After release certification lands. Give every runner the same host and collection rules. Recommendation, since the survey reads the four refusals as "not yet tested elsewhere": remove `Row.refuse_host` and `Row.refuse_collect` and the matching `check_host` and `no_collect` arguments; a host other than the Mac runs, and the runtime record names the platform so a result says where it ran; "untested host" is a line in the module page, not a refusal. Collection follows whatever the release-certification plan makes of `collect` and `receipts`; every runner that can report case ids offers it, and one that cannot says so in one message. Files: `languages/interpreted.py`, `languages/native.py`, the six runners, twins. If release certification has not landed, this step waits; it does not edit around it.

**Step 8. Documents.** Replace the "Host settings choose the programs, never the repository" paragraphs (lines 199 and 263 of the module page and twin) and the promise blocks of `build.py`, `native.py`, `r/runner.py`, `python/runner.py` and `interpreted.py`; update the `[tool.test_graph]` schema reference in the module page; say plainly that the plan reverses a stated design.

## Scope check

Same as the proposal as the Decision accepted it: all eleven inventory rows as marked, plus runner parity, with the **inexact-result rule withdrawn**. The Maintainer's words, verbatim: "I accept it as written, all eleven rows, but do not do the inexact results thing. Frankly testing isn't that important, and certifying a release isn't the same thing as certifying there are no bugs. If it's good enough for the maintainer (who, if they are using compiled languages are likely not novices) it's good enough for Cairn testing. They can tighten it if they want." And for parity: "Yes, widen group 3 that way". So no result is marked inexact; the proposal's evidence items about inexact, always-rerun and never-certifying results are dropped, and replaced by the checks below. **Scope delta**: none beyond the Decision. The rows are mapped to steps: 1 to 3 (compilers, in-checkout program, jars) in step 1, 4 and 5 (outside input, prebuilt files) in step 3, 6 (Python interpreter) in step 4, 7 and 8 (`pytest_config`, Python canary) in step 5, 9 to 11 (R) in step 6.

**Open questions for plan review** (not decided here): the build contract and program naming in step 0; `strict_inputs` against no key (step 3); whether an untested host should only be named in the record (step 7).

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
- the kept refusals still fire (stripped environment, working folder outside the checkout, time and output bounds, origin and commit checks, no pass for an unlisted case);
- every runner follows the same host and collection rule (step 7), checked by one table-driven test.

**Not run:** a real CMake build (none installed here); a non-Mac host. Say so in the closeout. The existing `tests/test_reference_build.py` and the graph's own tests run for the touched languages only, scoped first; `tests/test_test_graph_port.py` took over 17 minutes in full on 2026-12-09, so it is not started unasked.

**An independent scientific check is accepted scope.** The proposal names one: the two-compiler stub build above, which fails if a wrong or swapped compiler is recorded first. It is kept as written.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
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

## Code review -- <reviewer> -- <YYYY-MM-DD>

One review of the code, in the same form. Does every new or changed public function carry a `Promises:` block, and is any function or method called from outside its module, file or class (not counting tests) still named private?

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Whether it works, what was not done, and where each leftover went.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
