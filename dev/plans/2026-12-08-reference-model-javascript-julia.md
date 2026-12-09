<!-- claim-check-allow: dev/tools/test_graph_native.py, reference-model/javascript/, reference-model/julia/, tests/test_native_runners.py -->

# Plan: Reference model in JavaScript and Julia, with a graph plugin each (plan b)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`, `dev/rules/conventions.md`

The proposal stays active: plans (c) Rust and R and (d) C, C++, Fortran and Java follow. Heavy tier (Decision 2026-12-07), because node and julia run tracked project code on the host. This plan starts after `dev/plans/2026-12-08-shared-helpers-group-1.md` step 4 (shared reads) is committed; step 1 below re-reads what is then at the head.

Proposed paths:
- dev/tools/_graph/languages/native.py
- dev/tools/_graph/languages/javascript/__init__.py
- dev/tools/_graph/languages/javascript/reader.py
- dev/tools/_graph/languages/javascript/runner.py
- dev/tools/_graph/languages/javascript/test_graph_javascript_runner.mjs
- dev/tools/_graph/languages/julia/__init__.py
- dev/tools/_graph/languages/julia/reader.py
- dev/tools/_graph/languages/julia/runner.py
- dev/tools/_graph/languages/julia/test_graph_julia_runner.jl
- reference-model/javascript/
- reference-model/julia/
- tests/test_native_runners.py

## Build summary

Cairn gains the groundwater reference model in JavaScript and in Julia, and a graph plugin for each that runs that copy's own tests on the Mac through the shared launch code the MATLAB runner now holds.

## What exists

Read at `eac0f3635`; no test run, toolchains measured on the Mac on 2026-12-08.

- **Layout.** A language is `languages/<name>/reader.py` and `runner.py` (`core/runner.py` is the interface); the registries are `core/plugins.py` (`PLUGINS`), `languages.reader_for` and `_RUNNER_FOLDERS`. Plan (a) of the proposal, the shared launcher, was not built by the restructure: `languages/matlab/runner.py` (416 lines) plus its 89-line driver still hold every launch check. **Departure:** the shared module is `languages/native.py`, not `dev/tools/test_graph_native.py`.
- **Config.** A plugin table must hold exactly `tests`, `setup` and `canaries` (`select.py` ~2487). `graph_release.py` is MATLAB-only and reads only Cairn's own `tests/`; the reference copies are not in that roster, so release acquisition is untouched.
- **Toolchains.** Julia 1.13.4 (`/opt/homebrew/bin/julia`, arm64); its standard library has `Test` and `Pkg` but no JSON, and `using JSON` fails (no `~/.julia`). Node v26.14.0 (`/opt/homebrew/bin/node`), `node:test` loads and `run` exists. Neither needs a download if the copies use only the standard library.
- **Reference copies.** Python 350 lines of source, MATLAB 216; each has a `pyproject.toml` with `[tool.test_graph]` and `[tool.cairn_reference]`, read by `tests/verify_reference_graph.py`.

## The work

One commit per step. Order: 1, 2, then 3 and 4, then 5. Prose by exact replacement.

1. **Shared launcher.** Move the language-neutral parts of the MATLAB runner into `languages/native.py`: plain-file and bounded reads (the shared read from group 1 where it fits), `_committed_file` and the tracked-bytes check, the request limits, `_unique_pairs`/`_constant`, the per-file report check (`_files`, `_outcome`), the identity-stable re-check after the run, the scrubbed environment and the `fold`, `collect` and `receipts` bodies. MATLAB keeps its launcher lookup, version reader, request shape and driver. Each new runner is then a small description: toolchain lookup and identity, request, command line, driver. Size guide: MATLAB's 505 lines; a runner over it comes back to the reviewer with the cause. **MATLAB evidence reruns once** (its runner hash changes); the licensed batch runs on the Mac without a further yes.
2. **Registry and readers.** `core/plugins.py`: `javascript` (suffix `.js`, tests named `*.test.js`) and `julia` (`.jl`, `test_*.jl`), one shared name test replacing `_matlab_test`. `_RUNNER_FOLDERS`, the `reader_for` list and the `--plugin` choices follow. Each reader gives the core what the MATLAB reader gives: comment-free digests per top-level definition and for the rest of the file, `public`, `refs`, the `Promises:`, `Guards:`, `Calls:` header (first comment block after any shebang, `import` or `module` line), and `path::name` guards. A missing or unreadable header makes a test file refused, as for MATLAB. **Departure:** definitions are top-level only (JavaScript `function`, `class`, `const` bindings; Julia `function`, `struct`, `module`, `macro`, `const`); a method belongs to its class, so a guard on one method reruns on any edit to the class. That selects more tests, never fewer. The scanner (strings, template literals and regex literals; `#=` nesting and character literals) is one shared helper with a small table per language, and a file it cannot count is opaque.
3. **JavaScript.** `reference-model/javascript/`: `src/groundwater.js` (solver, public `run` and `plot`, hand-written SVG as in the Python copy), `tests/*.test.js` on `node:test`, `benchmarks/`, `package.json` (`"type": "module"`, no dependencies; it is the plugin's `setup`), `pyproject.toml`, README. Written from `SPEC.md` and `cases/`, not from another copy. Runner: toolchain from `CAIRN_NODE`, else `/opt/homebrew/bin/node`, never from repository settings; identity hashes the resolved binary and records `--version`; the driver starts `node --permission --allow-fs-read=<private checkout>` and uses `run()` from `node:test`, so a foreign import cannot be read; per-case `test:pass` and `test:fail` events are the report.
4. **Julia.** `reference-model/julia/`: `src/Groundwater.jl`, a committed JSON reader `src/json.jl` (about 70 lines, because the standard library has none and a package would be a download), `test/` on `Test`, benchmark, `Project.toml` (no dependencies; the `setup`), `pyproject.toml`, README. Runner: `CAIRN_JULIA`, else `/opt/homebrew/bin/julia`; `--project` the private checkout, `JULIA_DEPOT_PATH` an empty temporary folder, `JULIA_PKG_OFFLINE=true`, `LOAD_PATH` cut to the checkout; the driver checks `pathof` of each guarded module lies in the checkout, and reads per-case results from the test set tree.
5. **Verifier, tests, docs.** `tests/verify_reference_graph.py` already takes a language name; add `javascript julia` to its documented use and the two break-the-solver checks: one test file fails when its solver is broken on purpose. `tests/test_native_runners.py`: planted reports (malformed, foreign file, foreign runtime, duplicate case) yield no pass, a missing header is refused, and a non-Mac host is refused with a message, all without a toolchain. `install/_scaffold/config.py` (protected surface; cite by name): rows and twins under `templates/modules/default-on/_graph/languages/`, lock and manifests by their maintained commands. Both module pages and `reference-model/README.md`: supported languages, settings, Mac-only. One `### Major changes` line in `CHANGELOG.md`.

Doctrine surface: module pages and changelog; no `AGENTS.md` or rule change.

**Blocks.** A missing toolchain, a framework that cannot report cases or a needed download returns to the Maintainer with the cause; the other language goes on.

## Scope check

Plan (b) of the proposal. Differences from it, each named above: the shared module's name and place, built here because the restructure did not build it; top-level definitions only; no `collect_only` for these runners (release acquisition stays MATLAB-only, so a collect-only request is refused by name); `setup` is a data file, not code.

## Shown working

- **Independent scientific check (accepted scope).** Each copy's tests use the specification's exact series and two-zone slopes and the water balance, and the verifier breaks the solver (halved cell width, reversed flow sign) and shows the tests fail.
- Cross-language check: each copy's `heads.csv` and `budget.csv` for the demo against the Python copy's (same rows and header, steps exact, heads within 1e-9 m, rates within 1e-8 m²/day).
- Native tests pass in each copy; the per-language graph runs of the verifier on two unrelated guarded files, a case edit that selects only the `series` file and goes stale, and a revert that returns it to current.
- `python -B tests/verify_reference_graph.py python matlab javascript julia` on the Mac (the MATLAB rerun is part of it); `tests/test_native_runners.py`, `tests/test_test_graph_port.py`, `tests/test_reference_model_graph.py`, `tests/test_scaffold.py` and the coverage check, each by file; ten files or fewer, otherwise host, list and time to the Maintainer first.
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: Linux and Windows (the new plugins refuse them), release certification.

## Plan review -- <reviewer> -- <YYYY-MM-DD>

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
