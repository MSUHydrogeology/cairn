# Test the reference copies' case readers

**Author**: Claude
**Status**: proposed
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md)

## Decision summary

Proposed at light tier. Each reference copy that reads case files with its own code gets refusal checks in its existing public test: a case file missing a required field, and one with a text value where a number belongs, are both refused, and the demo case still loads. The test then names that reader in its `Guards:` list. The other public functions no test guards are either named by a test that already checks them or have their promise line removed. No new test file is added.

Proposed paths: `reference-model/{julia,r,rust,c,cpp,fortran,java}/` test files and promise blocks, and `reference-model/case-reader/`.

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
