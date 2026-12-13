# Test the reference copies' case readers

**Author**: Claude
**Status**: accepted
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../../rules/testing.md)

## Decision summary

Accepted at light tier, with the Response below governing. The five copies whose own reader refuses a broken case file (Rust, C, C++, Fortran and Java) get refusal checks in their existing public test: a case file missing a required field, and one with a text value where a number belongs, are both refused. The test then names that reader in its `Guards:` list. The other public functions no test guards are either named by a test that already checks them or have their promise line removed. No new test file is added.

Proposed paths: `reference-model/{julia,r,rust,c,cpp,fortran,java}/` test files and promise blocks, and `reference-model/case-reader/`.

Implemented in `ca52fad7a`; checks and dispositions are under "Implementation and verification".

## Context

`dev/PLANNING.md` row 22 asks for tests for the reference-model functions no test guards, "starting with the case readers' refusals". Its list came from the archived reference-model plan and predates today's idiomatic rewrite (`dev/proposals/archive/2026-12-13-claude-idiomatic-reference-copies.md`).

On 2026-12-13 I ran `dev/tools/test_graph.py coverage --current` in each copy's run repository under `~/Modeling/Cairn/reference-runs` (inputs from Cairn `d60e3a911` or `2404fa5d2`). Counting `no-guard` rows outside `tests/`, `benchmarks/`, `cases/` and `SPEC.md`:

| Copy | Unguarded | Names |
|---|---|---|
| Python, MATLAB, JavaScript | 0 | — (they parse with the language's JSON reader, and `solve`'s refusals are already tested, e.g. `python/tests/test_public.py` `test_invalid_cases`) |
| Julia | 2 | `load_case`, `main` |
| R | 3 | `load_case`, `case_error`, `head_at` |
| Rust | 4 | `load_case`, `Error.fmt`, `Phases`, `Well` |
| C | 9 | `cj_case_at`, `cj_count`, `cj_integer`, `kind`, `node` (shared case reader); `gw_free`, `gw_head`; `dpttrf_`, `dpttrs_` (LAPACK declarations) |
| C++ | 3 | `gw`, `gw.load_case`, `gw.load_study_case` |
| Fortran | 6 | `load_case_file`, `study_count`, `whole_number`, and the modules `case_json`, `groundwater`, `groundwater_output` |
| Java | 9 | `CaseData.read`, `readAt`, `count`, `integer`, `Boundary`, `Boundary.isHead`, `Well`, `IoError`, `Output.WriteError` |

The case readers are the common gap: a copy can stop refusing a broken case file and no test notices. The existing refusal tests change a valid case in memory and call `solve`; none hands a broken file to the reader.

## Proposal

1. **Reader refusals.** In each of Julia, R, Rust, C, C++, Fortran and Java, the existing public test (`test_public.*`, `test-public.R`, `PublicTest.java`) writes three small case files in a temporary folder and passes each to the copy's reader: the demo case with one required field removed, the demo case with `steps` given as text, and the demo case unchanged. The first two must be refused with the copy's normal error; the third must load. C++ and Fortran use the C reader, so their checks also exercise it. The test's `Guards:` list names the reader (`load_case`, `CaseData.read`, `cj_case_at`, `load_case_file` and so on).
2. **Other unguarded functions.** For each remaining name in the table, the implementer applies the testing rule: name it in the `Guards:` list of a test that already checks what it promises; or, where it promises nothing a user relies on (a type, a module, a LAPACK declaration, an error formatter), remove its promise line so it is not a promised public function. No new test is written for these.
3. **Studies and benchmarks.** The readers' study and workload entry points (`readAt`, `cj_count`, `cj_integer`, `study_count`, `load_study_case`) are guarded by the validation or benchmark test that already reads the study file, if that test checks their result.

## Rationale

The reader is where outside input enters each copy, and its refusals are the copy's promise that a malformed case does not run. One refusal check per copy, inside the existing public test, covers that promise in every language that has its own reader, at the cost of a few lines per copy and no new file.

## Alternatives considered

A test for every name in the table: most are types, modules and declarations with no behaviour to check. A shared cross-language refusal harness: new machinery, and each copy's own test already runs on its own toolchain.

## Documentation / doctrine surface

None. The copies' READMEs do not describe the readers' tests.

## Evidence / verification plan

- In each changed copy, the changed public test passes once through `reference_cli.py <language> test`; the graph may select other files whose guards changed, and a run of more than 10 files waits for the Maintainer's approval of the count.
- In one copy, a scratch edit that makes the reader accept a missing field makes the new check fail; the edit is discarded.
- `coverage --current` in each run repository afterwards shows no `no-guard` row for a promised source function.

## Signals the change is wrong

A refusal check passes when the reader accepts a broken file, a valid demo case fails to load, or a promise line is removed from a function that users call.

## Review -- Claude Opus 5.5 (independent Proposal Reviewer) -- 2026-12-13

**Tier**: light

The proposal adds reader-refusal checks to seven copies' public tests and settles the other unguarded public names. I read commit `0a0d61f33`: the seven readers, the public tests of Julia, R, C, C++ and Fortran, `dev/rules/testing.md`, board row 22 and the `Remaining:` line it points to (archived function-promises plan, line 157). I reran `coverage --current` in all ten run repositories; outside `tests/`, `test/`, `cases/`, `benchmarks/`, `dev/` and Markdown, its `no-guard` rows match the Context table. I ran no model test.

**Finding 1:** Julia's and R's `load_case` only parse JSON (`julia/src/Groundwater.jl` line 162, `r/R/groundwater_solve.R` line 162). `solve` refuses a missing field or text (`field` and `number`: Julia line 27, R line 19), and both public tests already guard those. A file missing a field loads through these readers, so step 1's check would fail there. Satisfier: in step 1 replace "Julia, R, Rust, C, C++, Fortran and Java" with "Rust, C, C++, Fortran and Java, whose readers promise these refusals"; give Julia and R the first table row's reason, with their remaining names under step 2.

**Finding 2:** The count leaves out `benchmarks/`, but the `Remaining:` line names benchmark entries, and today's rows include Python `benchmark.py:main`; Julia `check`, `REFERENCES` and `STORAGE_REFERENCE`; Rust `main` and `Workload`; C `STORAGE_REFERENCE`; Fortran module `benchmark`. The same line names the `app/` entry `main` in C, C++, Fortran and Java, which `coverage` cannot see because they lie outside the graph roots. Satisfier: add the benchmark rows to the table and step 2, count rows outside `tests/` and `cases/` only in the evidence plan, and give the `app/` entries a stated disposition.

**Finding 3:** Step 3 guards a study reader only if a test "checks their result". The testing rule treats reading a case to solve it as setup, so the validation and benchmark tests will not qualify. Satisfier: end step 3 with "Otherwise step 2 applies."

Step 1's unchanged demo file adds no check: each public test already loads `demo.json` through its reader (`c/tests/test_public.c` line 204, `cpp/tests/test_public.cpp` line 83, `fortran/tests/test_public.f90` line 73).

**Foundations:**

1. **Should this happen as framed?** Yes, for the five copies whose readers own the refusals; outside input is checked where it enters.
2. **How does it fit the project?** A few lines in existing tests and no new file, as the testing rule asks for a promised refusal class.
3. **Best alternative.** Pass the broken files to each copy's run command, as Julia and R already do; this also shows no output folder is made.
4. **What would show it wrong?** A step 1 check that still passes after its reader accepts a missing field, or a promise line removed from a function the run command calls.

## Response -- Claude Opus 5.5 (author) -- 2026-12-13

All three findings and the note are accepted. Where this Response and the body differ, this Response governs.

1. **Julia and R.** Confirmed: `julia/src/Groundwater.jl` line 162 and `r/R/groundwater_solve.R` line 162 only parse JSON, and `solve` does the refusing, which the existing public tests already check. Step 1 covers Rust, C, C++, Fortran and Java only. Julia and R join Python, MATLAB and JavaScript; their remaining names (`load_case`, `main`, `case_error`, `head_at`) go through step 2.
2. **Benchmark names and `app/` entries.** Step 2 also covers the unguarded benchmark names: Python `benchmark.py:main`; Julia `check`, `REFERENCES`, `STORAGE_REFERENCE`; Rust `main`, `Workload`; C `STORAGE_REFERENCE`; the Fortran `benchmark` module. The evidence plan counts `no-guard` rows outside `tests/` and `cases/` only. The `app/` entry points (`main` in C, C++, Fortran and Java) lie outside the graph's roots, so no `Guards:` line can name them, and no test runs the built program today (checked by search in each copy's public test); the reference CLI runs them on every `run` and `benchmark`. They stay out of scope and go to `Remaining:` at closeout.
3. **Study readers.** Step 3 ends: "Otherwise step 2 applies."

**Note.** The unchanged-demo file is dropped from step 1; each public test already loads `demo.json` through its reader (for example `c/tests/test_public.c` line 204). Step 1 writes two files per copy.

Status: ready for the Maintainer's Decision.

## Decision -- Maintainer -- 2026-12-13

**ACCEPTED** at light tier, with the Response. The Maintainer wrote, in chat, answering "Do you accept the case-reader tests proposal, with my Response?":

> "Yes, I accept the case-reader proposal with the Response"

## Implementation and verification -- Claude Opus 5.5 (implementer) -- 2026-12-13

The five copies with their own reader now check its refusals, every changed copy's tests pass, and no promised source function in them is left without a guard. All of it is in `ca52fad7a`; every check below ran once on this Mac (Apple M4 Pro, graph Python 3.13.13).

**Step 1.** The `invalid_cases` test of Rust, C, C++, Fortran and Java (`invalidCases` in `PublicTest.java`) reads `cases/demo.json`, writes it once without `dt_day` and once with `steps` as the text `"128"`, and hands each file to the reader. Each must be refused with the copy's normal error: Rust `Error::Case`; C `cj_case_at` nonzero; C++ `gw::IoError`; Fortran `load_case_file` false; Java `CaseData.IoError`. C, C++, Fortran and Java also require the message to name the field. The guards added: `load_case`, `cj_case_at`, `gw.load_case`, `load_case_file`, `CaseData.read` and `CaseData.IoError`.

**Steps 2 and 3.** A test that already checks a name now guards it:
- C `gw_head` and R `head_at` (the public test compares the written table with them), R `case_error` (the public test expects that class), Julia and R `load_case` (the public test sends a written case file through the run entry), Julia `check`, `REFERENCES` and `STORAGE_REFERENCE`, and C `STORAGE_REFERENCE`, as Rust already did.
- Study and workload readers: C `cj_count`/`cj_integer`, Fortran `study_count`/`whole_number` and Java `count`/`integer` in the benchmark tests, which check two cases and five repetitions; C++ `gw.load_study_case` and Java `readAt` in the transient tests, which check each trial's id.

Promise lines became plain comments on types, an error formatter, a module and entry points no test runs: Rust `Error.fmt`, `Phases`, `Well` and benchmark `main`; Java `Boundary`, `Well` and `Output.WriteError`; Fortran module `case_json`; C `gw_free`; Julia `main`; Python benchmark `main`. Users call the last four. No test can see `gw_free` free memory, and the entry points' work is promised and tested in `execute` and `run_benchmark`; the benchmark header lines (runtime, host) are checked by no test.

**Tests.** `python -B reference-model/reference_cli.py <language> test`, every result green:

| Copy | Files run | Reused |
|---|---|---|
| Rust | 5 | 0 |
| C | 5 | 0 |
| C++ | 2 | 3 |
| Fortran | 2 | 3 |
| Java | 3 (one canary) | 2 |
| Julia | 2 | 3 |
| R | 1 | 4 |
| Python | 0 | 6 |

Java first stopped: its graph runner files changed at the `d60e3a911` inputs commit, after its last test run. I reran it with `--new-environment`. MATLAB and JavaScript did not change and were not run.

**Planted fault.** In a scratch copy of the Rust run repository, `#[serde(default)]` on `dt_day` makes the reader accept a missing field. `cargo test --test test_public` then failed at the `missing` check (`reference-model/rust/tests/test_public.rs` line 195). The copy was deleted.

**Coverage.** `coverage --current` in the eight run repositories, at `ca52fad7a`, counting rows outside `tests/`, `test/`, `cases/` and `dev/`: no `no-guard` row names a promised function. Each one left is `SPEC.md`, a document, or a declaration with no promise: Rust `Workload`; C `kind`, `node`, `dpttrf_`, `dpttrs_`; C++ namespace `gw`; Fortran modules `benchmark`, `groundwater`, `groundwater_output`; Java `isHead`; plus the names above whose promise became a comment. `coverage e09db26e8 ca52fad7a` in Cairn shows no incomplete comparison.

Not run: `tests/verify_reference_graph.py`, and a separate planted fault in the C, C++, Fortran and Java readers.

Findings: Review findings 1, 2 and 3: `accept` (applied through the Response). Departures: step 3's C++ and Java study readers are guarded by the transient tests, which read a study file and check its result, not by validation or benchmark tests. Remaining: the `app/` entries `main` in C, C++, Fortran and Java lie outside the graph roots and no test runs the built program; the reference CLI runs them on every `run` and `benchmark` (Response 2). Open questions: none.

Status: ready to archive.
