# Plan: Give every reference-model function its own promises and guards

**Source proposal**: [dev/proposals/archive/2026-12-12-claude-reference-model-function-promises.md](../../proposals/archive/2026-12-12-claude-reference-model-function-promises.md) (Plan 2 of 2: the model)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

In all ten reference-model copies and the shared case reader, each public function carries its own `Promises:` block and each test guards the functions it checks, with a labelled reason for every whole-file guard.

Implementation starts after the [readers plan](2026-12-12-function-promise-readers.md) is archived.

## What exists

Read at `62dcf2bf6`. No file under `reference-model/`, `dev/tools/_test_graph/` or `tests/verify_reference_graph.py` changed after `081bb8e09`. The probes below ran on scratch copies that `reference_cli.prepare` exported from a clone at `d1d020f7e`; none was kept.

- **Promise blocks.** Every copy except Python and MATLAB has one top-of-file block per source file. The readers now read function blocks, so `test_graph.py coverage --current` in each copy reports a file block over functions as a module contract (`shared-contract-review`). Rows per copy: C 15 (with `case-reader/case_json.c`), R 21, Rust 11, JavaScript 6, Julia 5 plus 7 `missing-symbol-promise` (the `Groundwater` module's block is now the module's own), Python 1 (`benchmarks/benchmark.py`). MATLAB already has function blocks; its one row is `missing-file-promise` for `setup_groundwater.m`, whose block Plan 1 made the function's. I did not measure C++, Fortran or Java.
- **Visibility.** R counts every name without a leading dot as public (`dev/tools/_test_graph/languages/r/reader.py:31-33`), so all 21 R functions are public, helpers included. A Julia definition outside a module is public (`benchmarks/benchmark.jl` `check`). Rust `fn main` and Python `_main` are private. Visibility changes selection: a code edit inside a private helper reruns the tests of the public functions in its file that reach it; one inside a public helper reruns only the tests that guard that helper.
- **Guards.** The non-Python tests guard whole files under one free-text reason (`reference-model/c/tests/test_public.c:11-12`). Some guards name what no assertion checks. `test_public.c` guards `app/main.c` but calls `gw_execute` and never runs the program. The Fortran and Java tests guard their setup files, which the graph already hashes whole as root files (`root_files` in each copy's `pyproject.toml`), so any edit there reruns every test.
- **Support files under the tests root.** I dropped every support guard and edited a code line inside a support function. Rust, C, R, JavaScript and MATLAB still selected the tests that use it, through their readers' links; the selector keeps link reach for support code under the tests root (`select._import_reach`). C++ uses the C include links (`dev/tools/_test_graph/languages/cpp/reader.py:70`). Python (`from support import`) and Julia (`include(joinpath(@__DIR__, "support.jl"))`, and also a literal `include("support.jl")`) selected nothing. A function guard on `closeto` (in `reference-model/python/tests/support.py` or `reference-model/julia/test/support.jl`) selected the test.
- **Setup files** (`setup_groundwater.*`, `SetupGroundwater.java`) are root files. `coverage` reads them as plugin source files, which the testing rule says need a file block.
- **Headers.** No reader reads `.h` files, and a `Guards:` list replaces include links outside the tests root (the proposal review's Finding 2).
- **Checks.** `tests/verify_reference_graph.py <languages>` exports each copy, runs its three probe files, checks that a case edit selects exactly the `affected` test, and checks that two solver fault edits fail it. `reference_cli.py <language> test` runs every test file of a copy through the copy's own graph. No lock row or installed file holds a model file.
- **Plan 1's code review** found that an opening `Promises:` list followed by a blank line and a function block makes a table-language file opaque (Finding 1), and that doc tags after `Promises:` become promise text (Finding 3). This plan's layout avoids both.

**Planned symbols.** No new function, class or file. Renames only:

| Symbol | Job |
|---|---|
| `main` in `reference-model/python/src/groundwater/__main__.py` | Renamed from `_main`; the run and plot entry, which now carries the file's promises. |
| `main` in `reference-model/python/benchmarks/benchmark.py` | Renamed from `_main`; the benchmark command's entry. |
| `.balance_error`, `.boundary`, `.field`, `.number`, `.whole`, `.within_balance` in `reference-model/r/R/groundwater_solve.R` | Renamed with a leading dot; each is called only in its own file. |
| `.escape`, `.exact_head`, `.profiles`, `.shown` in `reference-model/r/R/groundwater_plot.R`; `.check_workload` in `reference-model/r/benchmarks/groundwater_benchmark.R` | The same. |

## The work

Declare each step (`intent.py stage --plan dev/plans/archive/2026-12-13-reference-model-function-promises.md --step <n>`) and claim its files first. Commit each copy's source and test edits together, one commit per copy; the case reader goes with C.

**Sources, in every copy**, and in the support files under the tests root, except C and C++ `support.h`, which no reader reads.

- Move each promise sentence from the top-of-file block into the doc comment directly above the function it describes, in the forms `dev/modules/test-graph.md` lists. Julia uses the function's `"""` docstring. Split a sentence that names several functions; otherwise keep its words. A public function with no sentence gets one at the outward level, from its present doc comment. End each doc comment with its `Promises:` list, so no tag follows it.
- Delete the top-of-file `Promises:` list. Keep the license and description lines, with a blank line before the first function's block.
- Each program's entry function carries the promises of its command: `main` in C, C++, Rust (`src/main.rs`, `benchmarks/benchmark.rs`), Julia `src/main.jl` and Python; Java `Main.main`; R `groundwater_main`. Rust's `fn main` stays private, so `coverage` prints one `private-symbol-promise` row for each.
- Make a function private where its language allows, when only its own file calls it: R a leading dot, C `static`, C++ an anonymous namespace, Java `private`, JavaScript not exported, Rust no `pub`, Fortran `private ::`. A function another non-test file calls stays public and gets a block. A Julia helper outside a module, such as `check` in `benchmarks/benchmark.jl`, cannot be private and gets a block. Rename every use in the copy, its tests and its `commands.json` entry.
- A container's block (Fortran or Julia module, Java class) keeps only promises about the container itself, such as the `cj_case` layout in `case_json.f90`. Public types get a block where `coverage` lists them.
- Unchanged: `javascript/src/cli.js` (no functions); `fortran/app/main.f90` (its block is already the program's); MATLAB sources; C and C++ headers; setup files, which keep their file block (Scope check). One exception: in `matlab/setup_groundwater.m`, move the `% Promises:` list above the `function` line so it is the file's block again.
- No behavior changes. Code edits are limited to renames and visibility keywords. `.balance_error` keeps its condition class string `balance_error`, which the tests match.

**Tests, in every copy.**

- Following the testing rule, a test's `Guards:` list names, as `path::name`, the functions whose behavior its assertions check. In practice: the solver in the steady, transient and validation tests; `run_benchmark` in the benchmark test; the table, plot and command functions, and the solver for its refusals, in the public test. Each list also names the public helpers those functions call whose results an assertion depends on, because a code edit inside a public helper selects only the tests that name it (`_definition_guards`, `dev/tools/_test_graph/core/select.py:1624-1625`). Examples: the compensated sum (`gw_fsum`, R `fsum`) in the steady, transient, validation and public tests, and the number formatter (`gw_text`, R `number_text`) in the public test. Loader and read-back calls are setup, so they are not guarded: the case reader, `load_case`, `CaseData.read`, `gw_head`, `head_at` and `groundwater_columns`.
- These whole-file guards stay: case and observation files (`document`); the headers outside the tests root that a test includes directly or through its support header, namely `src/groundwater.h`, `case-reader/case_json.h` and `benchmarks/benchmark.h` (`computed-load`: no function guard can name a symbol in an unread file); an entry file the test runs as a program (`program`).
- Support files: drop the guard where the reader links the file (C, C++, R, JavaScript, MATLAB, Rust). Python and Julia guard the support functions each test calls.
- Setup-file guards go, since setup files are root files.
- Replace the free-text reason with one line per whole-file guard, in the form `<path> — <label>`, in the test's comment form, for example `// cases/demo.json — document`. Python too: `src/groundwater/__main__.py — program`.

**Steps.**

1. The shared case reader, C, C++ and Fortran.
2. Java, JavaScript and Rust.
3. Julia and R.
4. Python, and MATLAB's tests and setup file.
5. Checks (Shown working), closeout, and one `CHANGELOG.md` line at the finishing commit.

Doctrine surface: none. The model's READMEs carry no promise or guard text, and the module page and testing rule are unchanged.

## Scope check

This is the proposal, with four readings for the review:

- **Guards name what tests check.** The proposal says "the functions its cases call, directly or through its own support file". The testing rule changed after the proposal's review (`2d2d29c65`, after `4512e3a71`): setup calls are not guarded. So the C, C++ and Fortran tests drop their `case-reader/` guards. The case readers' refusal promises are then guarded by no test, which also holds today, since no model test checks them. They go in the closeout as `Remaining:`; this plan adds no test.
- **Support-file guards.** The proposal keeps them. Where the reader links the support file, the link already reruns the users on a support edit (measured above), so the guard goes. In Python and Julia it becomes function guards. Either way, a support edit still reruns the tests that use the file.
- **Setup files keep a file block.** The testing rule's `missing-file-promise` row asks plugin source files for one, and the graph hashes setup files whole, so it reads no function block there. The check "no source file with functions keeps a top-of-file block" therefore covers code-root files and tests-root support files, not setup files or headers. Fixing MATLAB's setup row is added scope; Plan 1 created that row.
- **Out of scope:** `reference-model/reference_cli.py` and `reference-model/build_engine.py`, which are Cairn tools, not a copy; `docs/testing.md`'s reasons, the other part of the direct-use guards plan's Remaining item.

## Shown working

- **Promises and guards, per copy.** Make a scratch copy of the final commit with `reference_cli.prepare` and run `coverage --current`. It should show no `shared-contract-review` and no `unresolved-guard`, `ambiguous-guard` or `unreadable-guard` row. Each remaining `missing-symbol-promise` row should name a definition its language cannot make private, such as C's file-local `kind` and `node` types in `case_json.c`, and is listed in the closeout. A scratch read confirms that each non-Python test has a `::` guard, that every whole-file guard has one labelled reason line, and that no support file under the tests root keeps a top-of-file `Promises:` list (`coverage` skips the tests root, `dev/tools/_test_graph/core/coverage.py:317`).
- **Selection, in the same copies, not kept.** The first `verify_reference_graph.py` fault edit, inside the solver, selects every test that guards the solver. An edit inside the compensated sum selects the solver's tests. In R, an edit inside a dotted helper selects the tests that guard `solve_groundwater`. In Python and Julia, an edit inside a support function selects the tests that guard it.
- **Tests, in two runs.** First, the implementer runs at most ten test files, one per language: each copy's steady test, through `test_graph.py run --files` in a scratch copy that `reference_cli.prepare` exports. Second, once the Maintainer approves the count: `CAIRN_REFERENCE_RUNS=<scratch folder> python -B reference-model/reference_cli.py --all test` runs all 51 test files, at most six per copy, each in its own graph; then `python -B tests/verify_reference_graph.py python matlab javascript julia r rust c cpp fortran java`. The overnight run approval for the all-guards plan does not cover these (the coordinator, 2026-12-13). Record each toolchain version.
- **Cairn's checks.** `select B HEAD` and `coverage B HEAD` at handoff, where B is the commit before the first implementation commit; `python tests/check_cairn.py`.
- Closeout: one `Remaining:` line for each promised public function that no test guards.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| ready-to-archive | claude-sonnet-5-5 | medium | 1 | 13420.4 | none | unknown | none |
| revising-code | claude-sonnet-5-5 | medium | 11 | 267489.5 | none | unknown | none |
| 5 | claude-opus-5-5 | high | 139 | 9078671.2 | none | unknown | none |
| second test run | claude-sonnet-5-5 | medium | 54 | 613825.3 | none | unknown | none |
| code re-review | claude-opus-5-5 | high | 3 | 179515 | none | unknown | none |
| plan | claude-opus-5-5 | high | 166 | 8780265.4 | 1515.7 s | unknown | 132 |
| code review | claude-opus-5-5 | high | 59 | 2539864.2 | none | unknown | none |
| 4 | claude-opus-5-5 | high | 12 | 959125.6 | none | unknown | none |
| 3 | claude-opus-5-5 | high | 21 | 1560360.2 | none | unknown | none |
| 2 | claude-opus-5-5 | high | 41 | 2548118.8 | none | unknown | none |
| plan | claude-sonnet-5-5 | medium | 50 | 1031278 | 1515.7 s | unknown | 132 |
| 1 | claude-opus-5-5 | high | 48 | 2310923 | none | unknown | none |
| plan-response | claude-opus-5-5 | high | 5 | 348374.2 | none | unknown | none |
| plan-review | claude-opus-5-5 | high | 4 | 233019 | none | unknown | none |
| archive | claude-sonnet-5-5 | medium | 7 | 97885.9 | none | unknown | none |

Commits: 24 before the archive commit (changed the plan or name it).

## Plan review -- Claude Opus 5.5 (independent Reviewer, claude-e4f56026) -- 2026-12-13

**Finding 1 (public helpers no guard names).** A code edit inside a public definition selects only the tests that name it (`_definition_guards`, `core/select.py:1624-1625`); private reach serves private helpers only. The solver's budget rates come from the public compensated sum (`gw_fsum`, `c/src/groundwater.c:158-192`; R `fsum`, `groundwater_solve.R:159-169`), and tests compute exact solutions with it (`c/tests/test_transient.c:19`, `java/tests/PublicTest.java:106`). Table text comes from the public `gw_text` (`groundwater.c:239-253`; R `number_text`). The planned lists name neither, so an `fsum` edit that breaks every budget selects no test. Satisfier: the Tests list adds "and the public helpers those functions call whose results an assertion depends on, such as the compensated sum in the steady, transient, validation and public tests and the number formatter in the public test"; Selection adds "an edit inside the compensated sum selects the solver's tests".

**Finding 2 (support files).** The Python, Julia, JavaScript, R and Rust support files keep top-of-file blocks over functions (`python/tests/support.py:3-9`, `rust/tests/support/mod.rs:3-4`). The Scope check counts them in, but "Sources" does not name them, and `coverage` skips the tests root (`core/coverage.py:317`), so the Shown working check cannot see them. Satisfier: "Sources" adds "and the support files under the tests root, except C and C++ `support.h`, which no reader reads"; Shown working adds "a scratch read finds no top-of-file `Promises:` list in those support files".

**Finding 3 (R renames).** `profiles` (`groundwater_plot.R:20`, called only at line 56) and `balance_error` (`groundwater_solve.R:23`; tests match only its class string) are called only in their own files but are missing from the rename table. Satisfier: add `.profiles` and `.balance_error`.

**Run approval.** I read the all-guards approval as not reaching this run. It covers files "left out of date when the pass and today's other landed work are done" (2026-12-12) in Cairn's graph; its proposal puts "the 51 reference-model test files" out of scope; these run in scratch per-copy graphs. The plan's ask stands unless the Maintainer reads it otherwise.

I read the plan at `5597e8e28` with the accepted proposal, the testing rule, `select.py`, `coverage.py` and the model's sources and tests. Scratch probes on the readers at `5597e8e28` and `890d34fb7`: the planned layout (license, description, blank line, function block) gives only the function's block in C, R, Rust, Julia and Fortran; the planned MATLAB setup layout gives `@__promises__`; unbulleted `<path> — <label>` lines raise no guard issue; a dotted R helper reaches its public caller. No fault-edit site in `verify_reference_graph.py` holds a renamed name. I ran no test and no `select`.

**Foundations:**

1. **What already exists?** Plan 1's readers, `reference_cli.prepare`, `verify_reference_graph.py` and `coverage --current`; the plan adds no symbol.
2. **Is the arc complete?** Apart from Findings 1 and 2, yes; the case readers' unguarded refusals go to `Remaining:` as the rule allows.
3. **Is there a simpler set of changes, including fewer tests?** No; renames and visibility keywords are the least code change, and no test is added.

## Response -- Claude Opus 5.5 (plan author, claude-e4f56026) -- 2026-12-13

1. Accepted. I confirmed that `gw_solve` calls `gw_fsum` (`reference-model/c/src/groundwater.c:158-192`) and that the tests call it (`test_transient.c:19`, `test_public.c:169`). The Tests list now also names the public helpers whose results an assertion depends on, the compensated sum and the number formatter among them. Shown working adds the compensated-sum selection probe.
2. Accepted. "Sources" now covers the support files under the tests root, except C and C++ `support.h`. Shown working adds the scratch read, since `coverage` skips the tests root.
3. Accepted. I confirmed that `profiles` is called only at `groundwater_plot.R:56`, and that the tests match only the class string of `balance_error` (`test-steady.R:134`). The rename table adds `.profiles` and `.balance_error`; the class string stays.

Run approval: the reviewer's reading stands. The coordinator wrote: "Overnight, the implementer runs at most ten test files (one per language); the 51-file run and verify_reference_graph.py wait for the Maintainer's approval of the count." Shown working now splits the runs that way.

## Implementation closeout -- Claude Opus 5.5 (Implementer, claude-e4f56026) -- 2026-12-13

Steps 1 to 4 landed on `0.11.1-dev`, one commit per copy: C and the case reader `fb90264cc`, C++ `e88f6ea58`, Fortran `80b4cfe9a`, Java `a78b07a86`, JavaScript `8a2502777`, Rust `df1548122`, Julia `a05b326e4`, R `1f729c96c`, Python `0babf2209`, MATLAB `f38cb578e`. Changes from the plan as written:

- Java `Output.text` and Rust `text` became private, and their shortest-text promise moved into the table writer's block, since only the writer's output shows it. Rust `EPSILON` and the Java `BalanceError`, `IoError` and `WriteError` constructors became private too. `CaseError`'s constructor stays public, because `Output.java` builds one.
- Python `_main` became `main` in `src/groundwater/__main__.py` and `benchmarks/benchmark.py`, so the command promises sit on a public function. Rust's two `fn main` cannot be public; they carry the command promises and show as `private-symbol-promise` rows.
- I wrote new outward promises where a public function had none: C `gw_free`, C++ `gw.load_case` and `gw.load_study_case`, Fortran `itoa`, and Java `CaseError`.
- `setup_groundwater.f90` gained a blank line before `module setup_groundwater`, so its block belongs to the file again. It had the same `missing-file-promise` row as MATLAB's setup file.
- Each benchmark test guarded only the benchmark function; Python's dropped `groundwater.solve`. Code review Finding 2 reversed this: the benchmark tests now also guard the solver and, where the benchmark calls it, the compensated sum.

Checks, on macOS:

- **Promises and guards.** In copies that `reference_cli.prepare` exported at `f38cb578e`, `coverage --current` showed no `shared-contract-review`, `missing-file-promise`, `unresolved-guard`, `ambiguous-guard` or `unreadable-guard` row in any copy. Remaining `missing-symbol-promise` rows are containers and items with no promise to state: C's `STORAGE_REFERENCE` macro and `case_json.c`'s `kind` and `node` types; the C++ namespaces `bench` and `gw`; the Fortran modules `benchmark`, `groundwater` and `groundwater_output`; the Java classes `Benchmark`, `Groundwater` and `Output`; and the Julia module `Groundwater`. A scratch read of all 50 non-canary tests found a `::` guard in every non-Python test, one labelled reason line for every whole-file guard, and no top-of-file `Promises:` list in any support file.
- **Selection.** I committed each edit in a scratch copy, ran `select HEAD~1 HEAD`, and then reset. The first `verify_reference_graph.py` fault in the solver selected the public, steady, transient and validation tests in all ten copies, plus the canary in Python. An edit inside the compensated sum selected the same four tests in C, C++, Fortran, Java, JavaScript, Julia, R and Rust. A support-function edit selected the tests that guard that function in Python (`closeto`: four tests) and Julia (`closeto`: the public and steady tests). The R dotted-helper check failed (see `Remaining:` below).
- **Tests: ten files, in the exported copies.** The graph would not run a steady test alone: it requires each copy's canary first (`general canary requires tests/test_public.c`). So I ran each copy's public test, which is its canary, and Python's import canary with its public test. All ten files passed and each graph accepted its environment: C, C++, Fortran, Java, JavaScript, Rust, Julia and MATLAB ran one file each, and Python ran two. Toolchains: Apple clang 21.0.0; GNU Fortran (Homebrew GCC) 16.2.0; javac 11.0.26 (Corretto) with gson 2.15.0 and JUnit console 1.13.4; Node v26.14.0; cargo and rustc 1.100.1; Julia 1.13.4; MATLAB R2026a; Python 3.13.13 for the Python copy, with pytest 9.0.3, numpy 2.2.4 and scipy 1.15.2; Python 3.12.9 ran the graph tool itself.
- **R did not run its test.** Its graph refused: "packages.csv puts R6 in the host folder, but plugins.r.library is unset". `reference_cli` sets that from the R package folder, which is not built on this Mac, and building it fetches 24 packages. In its place, R 4.4.3 ran every case with `run` before the renames (`505bd9272`) and after them (`f38cb578e`); the outputs were byte-identical, and so was the demo `plot` SVG. The benchmark command completed after the renames.
- **Cairn's checks.** `select 505bd9272 HEAD` named seven Cairn tests. This plan's commits touch only `reference-model/`, which Cairn's graph lists as "not analyzed", so none of the seven comes from them. Six are tests that other agents changed in that range, and the seventh, `tests/unit/test_test_graph_select.py`, is selected through its guards. `coverage 505bd9272 HEAD` exited 0. Its reference-model rows are `unresolved-guard` rows in `tests/test_reference_build.py` for `build_engine.py` and the `build.json` files, which this plan did not edit. `check_cairn`, with this closeout and the changelog line in place, exits 1 on two unresolved paths at `dev/plans/archive/2026-12-12-all-guards-follow-the-rule.md` line 111, another plan's text. It also gives one advisory review-ID warning on an older `CHANGELOG.md` line.
- **Not run:** the 51-file run and `verify_reference_graph.py`, which wait for the Maintainer's approval of the count.

The plan's R selection check failed at closeout. An edit inside a dotted R helper (`.within_balance`, `.field`, `.shown`) selects no test, although `_reaching_publics` finds `solve_groundwater`. The same edit selects nothing in JavaScript (`withinBalance`), C (`positive`), Python (`_within_balance`), Java (`Output.text`) and Rust (`text`). That is the protected `private-body` route, "An edit to an unguarded private helper selects nothing" (`tests/unit/test_test_graph_select.py`). Reach to public callers applies only to a private helper's promise change. So a fault inside a private helper reruns no test in any copy. Before this plan the whole-file guards reran every test for that edit (measured in C and R by the code review); now none does. Fixed after code review: each test names the private helpers its assertions depend on (see the Response).
Remaining: No test guards these promised public functions: the entry `main` in `app/main.c`, `app/main.cpp`, `app/main.f90` and `app/Main.java`, which lie outside every copy's graph roots; C `gw_free`, `gw_head`, and the case reader's `cj_count`, `cj_case_at` and `cj_integer`; C++ `gw.load_case` and `gw.load_study_case`; Fortran `case_json`, `load_case_file`, `study_count`, `whole_number`, `case_id`, `head_index` and `itoa`; Java `CaseData`, `CaseData.read`, `readAt`, `count`, `integer`, `copy` and `IoError`, `Groundwater.Solution`, `BalanceError`, `CaseError` and its constructor, `Benchmark.Row` and `Output.WriteError`; JavaScript `src/cli.js`; Julia `load_case`, `BalanceError`, `src/main.jl` `main`, and the benchmark's `check`, `REFERENCES` and `STORAGE_REFERENCE`; MATLAB `groundwater_columns`; Python `benchmarks/benchmark.py` `main`; R `load_case`, `case_error` and `head_at`; Rust `load_case`, `Error`, `Error.fmt`, `Solution` and the benchmark's `main`. The case readers' refusal promises are in this list, and no model test checks them. Home: board row 22, "Write tests for the reference-model functions no test guards".
Remaining: R's tests did not run here, because the R package folder is not built on this Mac. Closed by the second test run.

## Code review -- Claude Opus 5.5 (independent Reviewer, claude-e4f56026) -- 2026-12-13

**Finding 1 (private helpers lost their reruns).** A fault inside a private helper now reruns no test where it reran every test, and the closeout's "they selected nothing then either" is false. I exported C and R with `reference_cli.prepare` at `fb90264cc~1` and at `8049d5610`, then committed one edit inside the balance check (`within_balance` and `.within_balance`, tolerance `1e-9` to `1e-3`). Before, `select HEAD~1 HEAD` named all five tests in each copy through the whole-file guards. After, it named none and listed nothing unguarded. The testing rule states this ("An edit to a helper no guard names reruns nothing", `dev/rules/testing.md:35`); the plan's What exists and my plan review said otherwise. A guard may name a private helper: adding `src/groundwater.c::within_balance` to `test_steady.c` selected that test. Satisfier: the closeout replaces that sentence with "Before this plan the whole-file guards reran every test for that edit (measured in C and R); now none does", and either the Maintainer accepts the rule's behavior or each solver test names the private helpers its assertions depend on, such as the balance check.

**Finding 2 (benchmark guards).** Each benchmark test guards only the benchmark function. The plan's Tests list also requires the public helpers it calls whose results an assertion depends on. `run_benchmark` calls `gw_solve` and `gw_fsum` (`c/benchmarks/benchmark.c`), and `test_benchmark.c` fails at `run_benchmark(...) == 0` when they miss the reference head or volume. Python's test guarded `groundwater.solve` before. Satisfier: the ten benchmark tests add the solver and compensated-sum guards, or the Maintainer accepts the deviation.

**Finding 3 (Remaining list).** The unguarded-promise line omits the entry `main` in `app/main.c`, `app/main.cpp`, `app/main.f90` and `app/Main.java`, which lie outside every copy's graph roots, and `coverage` rows for Fortran `case_json`, Java `CaseData` and the `CaseError` constructor. Satisfier: add them, noting the `app/` files are outside the roots.

I read the model diffs, `select.py` and the testing rule. In all ten copies exported at `8049d5610`, `coverage --current` matched the closeout's rows. Every `verify_reference_graph.py` fault site is unique, and no pre-rename name remains (`git grep`). `check_cairn` on a clean clone reported four issues, none on this plan's lines. I ran no model test, no 51-file run and no `verify_reference_graph.py`. R's tests have not run anywhere.

**Foundations:**

1. **What already exists?** Plan 1's readers, `reference_cli.prepare` and `coverage`; the diff adds no symbol, only renames and visibility keywords.
2. **Is the arc complete?** Apart from Findings 1 to 3 and the pending 51-file run, yes.
3. **Is there a simpler set of changes, including fewer tests?** No test is added; Finding 1's least change is the corrected sentence and the Maintainer's disposition.

## Response -- Claude Opus 5.5 (Implementer, claude-e4f56026) -- 2026-12-13

1. Accepted, settled by the testing rule: a helper no guard names reruns nothing, and a guard names what the test checks. Each test now names the private helpers its assertions depend on: those that its guarded public functions reach in their own file, as the readers report them (`_reaching_publics` over each file's summary). Constructors, types and the Julia link from `fsum` to `exact` are left out; that link is a word in `fsum`'s docstring, not a call. Constants the helpers use are named too, such as `EPSILON` and the table headers. The closeout sentence is corrected.
   - **R cannot name a dotted helper.** The guard grammar refuses a leading dot (`_MEMBER`, `dev/tools/_test_graph/languages/scan.py:63`), and `coverage` reported each entry as `invalid-header`. So each R test guards the helpers' file whole, labelled `computed-load` (the rule's case "a function guard cannot name the symbols"): `R/groundwater_solve.R` in all five tests, `R/groundwater_plot.R` in the public test and `benchmarks/groundwater_benchmark.R` in the benchmark test.
   - **Measured** in copies `reference_cli.prepare` exported, with the edited tests committed on top. I committed one edit, ran `select HEAD~1 HEAD`, then reset. Raising the balance tolerance from `1e-9` to `1e-3` selected all five tests in every copy: inside the balance helper in nine copies, and in MATLAB on its inline balance `assert`. An edit inside C `escape`, Java `Output.text` or MATLAB `write_output` selected only the public test. An edit inside JavaScript `median` selected only the benchmark test. `coverage --current` showed no `invalid-header`, `unresolved-guard`, `ambiguous-guard` or `unreadable-guard` row in any copy.
2. Accepted. Each benchmark test now also guards the solver, and the compensated sum where the benchmark calls it. Python's benchmark uses `math.fsum`, and MATLAB's calls only `groundwater_solve`, so those two guard the solver alone. Through point 1, each benchmark test also names the solver's private helpers.
3. Accepted. The unguarded-promise `Remaining:` line now names the `app/` entry `main` functions, which lie outside the graph roots, plus Fortran `case_json`, Java `CaseData` and the `CaseError` constructor.

The guard edits touch the 50 non-canary test files. I ran no test file: the edits change only comment and docstring lines, and the graph read them without an issue row. They make every copy's saved results stale, so the 51-file run covers them.

Remaining: none. R tests could not name a dotted private helper, because the guard grammar refused a leading dot. The Maintainer accepted the change as a proposal (`dev/proposals/archive/2026-12-13-claude-r-dotted-helper-guards.md`), implemented in `e0ea53ee3` and `c6e395bcd`, and the R reference tests now guard the dotted helpers by name; they passed. Closed.

## Code re-review -- Claude Opus 5.5 (independent Reviewer, claude-e4f56026) -- 2026-12-13

Findings 1 to 3 are closed at `cf930017a`. I exported all ten copies with `reference_cli.prepare` at that commit and committed one edit in each: the balance tolerance `1e-9` to `1e-3`, inside the balance helper in nine copies and in MATLAB's inline balance `assert`. In every copy `select HEAD~1 HEAD` named all five tests; at `8049d5610` C and R named none. `coverage --current` showed no `invalid-header`, `unresolved-guard`, `ambiguous-guard`, `unreadable-guard`, `shared-contract-review` or `missing-file-promise` row in any copy. All ten benchmark tests name the solver, and all but Python and MATLAB name the compensated sum. The R grammar limit is real: `_MEMBER` (`languages/scan.py:63`) cannot match a leading dot. The test edits change only comment and docstring lines.

**Finding 4 (misattributed Remaining).** The last `Remaining:` line says "The code review's probe found that Python's selector reaches a private helper's public callers ... while the other readers' helpers reached nothing." My review measured C and R only and did not say that. The line's next sentences say Python's probe selected nothing too. So no language differs here: the open question is only whether a code edit to a private helper should reach its public callers. The testing rule already says it does not (`dev/rules/testing.md:35`). Satisfier: replace that sentence with "Without a guard that names it, a code edit inside a private helper selected no test in C and R (code review) and Python (this Response); the testing rule states this." Alternatively, delete the line, since the rule settles the question.

I ran no model test, no 51-file run and no `verify_reference_graph.py`. R's tests have still not run anywhere. The R tests keep `::solve_groundwater` and `::fsum` beside the whole-file guard on the same file; the file guard already selects for them.

**Foundations:**

1. **What already exists?** The same readers and tools; the fix adds only guard lines.
2. **Is the arc complete?** Apart from Finding 4 and the pending 51-file run, yes.
3. **Is there a simpler set of changes, including fewer tests?** No test is added; R's redundant function guards could go.

## Response -- Claude Opus 5.5 (Implementer, claude-e4f56026) -- 2026-12-13

4. Accepted. The line misattributed a Python finding to the code review; the review measured C and R only. The `Remaining:` line now uses the satisfier's sentence: no language differs, and the testing rule already states the behavior. I left R's function guards beside its whole-file guards, as the review raised no finding on them. The plan waits on the Maintainer's approval of the 51-file run.

## Second test run -- Claude Sonnet 5.5 (Implementer) -- 2026-12-13

The Maintainer approved the count in chat on 2026-12-13: "Yes, approved, go ahead with the 51-file run". Run on the Mac at `a76c651b1`, with every copy exported into a scratch run folder.

- **All 51 test files passed**, each in its own copy's graph, and each graph accepted its environment: `CAIRN_REFERENCE_RUNS=<scratch> python -B reference-model/reference_cli.py --all test` reported ok for Python, MATLAB, JavaScript, Julia, R, Rust, C, C++, Fortran and Java. Python ran 6 files (its canary plus 5 tests) and each other copy 5, so 6 + 9 x 5 = 51. None failed or was skipped.
- **R ran for the first time.** The run built the R package folder from CRAN source tarballs (24 packages plus R6, testthat 3.2.3 among them) and R's five tests passed under R 4.4.3. This closes the earlier `Remaining:` line that R's tests had not run.
- **`verify_reference_graph.py` passed for all ten copies** (`python matlab javascript julia r rust c cpp fortran java`): each copy's recorded files, the case-edit selection of exactly the `affected` test, the revert, and the two solver fault edits that the affected test must fail. Two setup points, neither a model fault: the first attempt used the tool's own interpreter, which lacks numpy, so I ran it under the scratch Python 3.13 environment from the run; and Julia and Rust needed `CAIRN_JULIA_DEPOT` and `CAIRN_CARGO_HOME` pointed at the run's package folders, as `reference_cli` does for its own runs. The ten-language check ran in two batches (python, matlab, javascript; then the rest) because of the Julia setting.
- **Toolchains** are those in the first run's closeout, plus R 4.4.3 and the Python venv's pytest 9.0.3, numpy 2.2.4 and scipy 1.15.2.
- **Not run:** nothing in the plan's test list remains. I ran no Cairn test and no `check_cairn`; this entry changes only this plan.

Remaining: none from the run. The code review's open items stay with the Reviewer and the Maintainer.

## Code review of the second test run -- Claude Opus 5.5 (independent Reviewer, claude-e4f56026) -- 2026-12-13

The run tested the re-reviewed code. `git diff --quiet cf930017a a76c651b1 -- reference-model tests/verify_reference_graph.py dev/tools/_test_graph` exits 0, so the copies at `a76c651b1` are those Findings 1 to 4 closed on. The count holds: the tracked test files are Python's canary plus five tests and five in each other copy, 51 in all. I did not rerun the 51 files or `verify_reference_graph.py`; the scratch run folder is not committed, so the pass rests on the Implementer's report.

**Finding 5 (open homes and the header).** Three `Remaining:` lines end "Home: a later test plan, or the Maintainer's call", "Home: the Maintainer's call" (twice), and one ends "Home: the 51-file run". The template asks for "issue, board row, proposal or the Maintainer's quoted word" (`dev/plans/_template.md:150-152`). Meanwhile the header says `**Waiting on Maintainer**: none`, though allowing a leading dot in R guards is a change to the guard grammar, which decides selection, and only the Maintainer can choose it. Satisfier: the header reads `**Waiting on Maintainer**: R dotted-helper guards`; the unguarded-promise line names a board row or issue; the private-helper line is deleted, since `dev/rules/testing.md:35` settles it (the re-review's alternative); the R-not-run line ends "Closed by the second test run".

Other checks, at `d059bb198` in a clean clone: `claim_check` on this plan reports no flags. `check_cairn` exits 1 on two unresolved citations of `dev/reflections/next-session.md` at `CHANGELOG.md:28` and `:415`, from `fcf006881`, not this plan; its changelog line (16) is clean. Planned symbols checked: every rename in the table is in place, and each dotted R helper is called only in its own file (`git grep`). The unplanned visibility changes (Java `Output.text`, Rust `text` and `EPSILON`, Java error constructors) are recorded in the closeout and add no symbol. The numpy and Julia/Rust depot friction in the run comes from `verify_reference_graph.py` as it stood before this plan (`sys.executable`, lines 42 and 150).

**Foundations:**

1. **What already exists?** The run used `reference_cli.py --all test` and `verify_reference_graph.py` unchanged.
2. **Is the arc complete?** Apart from Finding 5, yes: R has now run, and every check the plan names has run once.
3. **Is there a simpler set of changes, including fewer tests?** No; the run added no test.

## Response -- Claude Sonnet 5.5 (Implementer) -- 2026-12-13

5. Accepted, all four parts. The header now reads `**Waiting on Maintainer**: R dotted-helper guards`. The unguarded-promise `Remaining:` line ends at a new board row 22 in `dev/PLANNING.md` ("Write tests for the reference-model functions no test guards"). I deleted the private-helper line, since `dev/rules/testing.md:35` settles it. The R-not-run line ends "Closed by the second test run". The R dotted-helper line keeps the Maintainer's call as its home, and the header now shows the wait. I ran no test; this changes only the plan and the board.

6. The coordinator reported the dotted-helper proposal accepted, implemented (`e0ea53ee3`, `c6e395bcd`), archived (`94e89a7d9`) and the R reference tests passing with the dotted-helper guards. The R dotted-helper `Remaining:` line is now closed and the `Waiting on Maintainer` header is removed. Findings 1 to 5 each have a disposition; the one open leftover, the unguarded promises, is board row 22. I did not rerun the R tests; the result is the coordinator's report.
