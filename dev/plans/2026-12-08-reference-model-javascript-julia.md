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

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

I read the plan, the MATLAB runner (`runner.py`, all of it), `core/plugins.py`, `languages/__init__.py`, the plugin checks and setup handling in `core/select.py`, the MATLAB-specific parts of `graph_release.py`, and the MATLAB reference copy's `pyproject.toml`. I ran no test file. I ran two small probes of `node` and `julia` in the scratchpad (no repository files). Findings (five); the first three change what the plan can build.

1. **`setup` as a data file fails the config check, and the plan names no file to change.** The plan's Scope check says "`setup` is a data file, not code" (`package.json`, `Project.toml`). `select._validate_plugins` (`core/select.py` ~2494) refuses a setup that does not end with the plugin's `declaration_extension` (`.js`, `.jl`) with "use a readable plugin source file". `select.py` (line ~1663) also makes the setup path the guard of every test of the plugin, and `rootFiles`/`_exact_entry` treat it as a tracked root file. So `package.json` as `setup` is refused at `init`, and the plan's proposed paths do not list `core/select.py` or its twin. Fix: either name the one-line change in `_validate_plugins` (setup need not end in the extension when it is a data file; say what then reads it, because the `_source_plugin` test on line 1663 is on the test file, not the setup), or make `setup` a small `.js`/`.jl` file as MATLAB's `setup_groundwater.m` is. The second needs no core change and is what MATLAB does; choose, and say which files get claimed. `select.py` has uncommitted edits in the working tree from another session; the implementer must check claims first.

2. **Moving the launch checks into `native.py` takes them out of the hashes the release evidence binds.** `graph_release.py` (`_MATLAB_BRIDGE`, `_MATLAB_DRIVER`, `_matlab_provenance`, lines ~566-605) checks `bridge_sha256` against the committed bytes of `languages/matlab/runner.py` only, and the runner's `identity` hashes only that file and the driver. Step 1 moves the committed-file check, the request limits, the report check (`_files`, `_outcome`) and the post-run identity check into `native.py`. After that, an edit to `native.py` changes no recorded hash, so MATLAB evidence stays "current" over changed verification code. The plan says "`graph_release.py` ... release acquisition is untouched" and that the MATLAB hash changes once; neither covers this. Fix: say that the MATLAB `identity` also hashes `native.py` and `_matlab_provenance` checks it (this puts `graph_release.py` and its twin in the work), or keep the report check inside each runner. The first is the smaller maintenance. The new plugins need no `graph_release` row (collect-only is refused), but their own identity should hash `native.py` too, so the same rule holds.

3. **The two sandbox lines as written do not work; I measured both.** (a) JavaScript: with `node --permission --allow-fs-read=<checkout>`, `run()` from `node:test` starts one child process per test file, and that is denied: every file came back as `test:fail` with "Access to this API has been restricted. Use --allow-child-process". Allowing child processes would let a test file start anything, which drops the point of the flag. `run({isolation: 'none'})` under `--permission --allow-fs-read=<checkout>` works (I saw `test:pass`); the cost is that all requested files share one process, so one file's global state can reach another's and a hang or `process.exit` in one ends the run. Say which the plan builds, record that cost, and have the driver treat a missing per-file result as a failure. Also say whether `--allow-fs-read` covers Node's own binary and libraries (it did in my probe) and that the permission model limits file reads only, not network or the rest of the host unless the other `--allow-*` flags stay absent. (b) Julia: "`LOAD_PATH` cut to the checkout" removes `@stdlib`, and `using Test` then fails with "Package Test not found in current path" (I ran it). The path must keep `@stdlib` (`JULIA_LOAD_PATH=@stdlib:<checkout>` worked). Julia has no read sandbox at all, so the plan's wording should say what the Julia run protects (no depot, no network install, loaded modules from the checkout) and not imply the isolation JavaScript gets.

4. **Smaller gaps, one line each.** (a) The shared scanner "helper with a small table per language" has no home among the proposed paths and does not say whether it reuses the MATLAB reader's 760 lines (`languages/matlab/reader.py` `_scan`, `_decode`, header parse). Name the file and whether MATLAB moves onto it (reuse over copies). (b) `languages/__init__.py` (`_RUNNER_FOLDERS`, `reader_for`), `core/plugins.py` and `core/cli.py` (`--plugin`) are edited per step 2 but are not in the proposed paths or the claim list, and each has a twin under `templates/modules/default-on/_graph/`. (c) "Size guide: MATLAB's 505 lines" does not match what I counted: 416 (runner) plus 89 (driver) is 505, so the guide is the sum; say so, since the runner alone is 416. (d) The `--plugin` choices at `cli.py` line 45 come from `PLUGINS` with a `declaration_extension`; check `init --plugin javascript` needs no further change after item 1.

5. **Scientific check and sizing.** The independent check is kept and breaks the solver two ways per copy; it qualifies as written. Writing each copy from `SPEC.md` alone, with the cross-language comparison to the Python outputs, is a fair test of the specification. The committed Julia JSON reader (about 70 lines) was chosen to avoid a download. The Maintainer has since said in chat, 2026-12-08: "We can download Julia packages, btw". That removes its reason, and the Maintainer's "Every piece of unique code is another thing to maintain" points the same way. Revise step 4 to weigh JSON.jl installed once into a host-set depot, pinned by a committed `Manifest.toml` (versions and tree hashes) and loaded offline at test time. Costs to state in the revision: (a) the runner must set `JULIA_DEPOT_PATH` to that host depot (read-only for the run) instead of an empty temporary folder, so finding 3b's protection is weaker: any package in the depot is loadable, and the checkout's `Manifest.toml` is what limits it, so the driver should check the manifest lists only JSON.jl and its dependencies; (b) a first-time install is a download and needs the Maintainer's word per host as this plan's Blocks line says; (c) the identity should hash the `Manifest.toml`. The package route removes about 70 lines and a reader that needed its own tests; I would take it, unless the Security Review objects to loading depot code. I found no reason to split the plan; the order 1, 2, then 3 and 4, then 5 is sound.

6. **The JavaScript side against the widened word.** The Maintainer widened the allowance to "That's true for any of the interpreted languages that have an obvious choice" (source proposal Decision, `7f84db5b5`). I checked each place the JavaScript copy writes its own code. JSON reading is built in. `node:test` is the built-in test framework and the obvious choice. The solver has no package equivalent. The plot is hand-written SVG, as in the Python copy, which uses only `xml.etree` (no plotting package). I find no obvious npm package for a ~50-line polyline SVG; D3 or a chart library would add a large dependency tree and a `package-lock.json` to pin for no gain, so the JavaScript plan can stay at "no dependencies"; state in step 3 that this is the outcome of the check, so the plan does not look as if it skipped it. The same test applies to Julia's plot and CSV output, which step 4 does not mention: hand-written SVG and CSV lines are the same size as in Python and I would keep them (Plots.jl or CairoMakie are heavy installs); JSON.jl (item 5) is the one obvious choice there. If the Maintainer wants a package for either, that is a scope decision for them, not for this review.

**Foundations** (one line each):

1. **What already exists?** The MATLAB runner and driver, the registry and the reference verifier cover most of it; the plan reuses them, but it must also reuse the MATLAB reader's scanner (finding 4a) rather than add a second one.
2. **Is the arc complete?** No: the setup check (finding 1), the release hashes (finding 2), the sandbox flags (finding 3) and the twins and registry files (finding 4b) are missing from the work.
3. **Is there a simpler set of changes?** Yes for finding 1: a small `.js`/`.jl` setup file needs no change to `select.py`. The rest of the structure is already the small one.

A plan review does not reopen whether the idea should happen. Revise the plan for findings 1 to 3, then it can go to the Security Review; finding 3 is the part that most needs that read.

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
