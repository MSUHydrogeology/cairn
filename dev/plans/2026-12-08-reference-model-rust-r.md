# Plan: Reference model in Rust and R, with a graph plugin each (plan c)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`, `dev/rules/conventions.md`

The proposal stays active: plan (d) C, C++, Fortran and Java follows. Heavy tier (Decision 2026-12-07), because `cargo` and `Rscript` run tracked project code on the host. This plan builds on plan (b), `dev/plans/2026-12-08-reference-model-javascript-julia.md`, which defines the shared launcher `languages/native.py` and scanner `languages/scan.py`, and starts after (b) steps 1 and 2 are committed. Step 1 re-reads what is then at the head; a name below that differs there is the head's name. The Maintainer's package direction (2026-12-08) covers R, and for Rust the Maintainer said in chat the same day: "You may proceed with Rust downloads as needed". So each language's obvious standard package may be downloaded without a further ask, is pinned by a committed lock, installed once into a host-set folder outside the repository and used offline at test time.

Proposed paths:
- dev/tools/_graph/languages/rust/__init__.py
- dev/tools/_graph/languages/rust/reader.py
- dev/tools/_graph/languages/rust/runner.py
- dev/tools/_graph/languages/r/__init__.py
- dev/tools/_graph/languages/r/reader.py
- dev/tools/_graph/languages/r/runner.py
- dev/tools/_graph/languages/r/test_graph_r_runner.R
- reference-model/rust/
- reference-model/r/

## Build summary

Cairn gains the groundwater reference model in Rust and in R, and a graph plugin for each that runs that copy's own tests on the Mac through the launch, scan and report code shared with plan (b).

## What exists

Read at `717365b9c`; plan (b) read in full; no test run. Toolchains measured on the Mac on 2026-12-08, by the caller and by me.

- **Rust.** `rustc` and `cargo` 1.100.1 (Homebrew, so no `rustup` toolchain download). `~/.cargo` does not exist yet. The built-in test harness prints one `test <name> ... ok` line per case; its JSON output is unstable-only, so the reader parses the text lines (step 4 confirms the lines on 1.100.1). JSON reading has an obvious crate: `serde_json` 1.0.157 (crates.io, `crate_size` 160,492 bytes from the crates.io API; its runtime dependencies are `itoa`, `memchr`, `serde`, `serde_core` and `zmij`, whose sizes I did not measure). The plot (SVG) and CSV are hand-written as in the Python copy; no plotting crate is an obvious choice for a ~50-line polyline.
- **R.** R 4.4.3 at `/usr/local/bin`; `testthat` 3.2.3 and `jsonlite` 2.0.0 are already installed in R's own library (`/Library/Frameworks/R.framework/.../library`), so no R download is needed. `renv` is not installed; the R plot stays hand-written SVG (R's `svg()` device is built with cairo here, but its output does not match the output contract and the Python copy uses none).
- **Plan (b).** `native.py` holds the language-neutral launch code and `scan.py` the header parse and a table-driven scanner; each language supplies a table, a toolchain lookup and a driver. Step 1 below lists the jobs; those (b) left inside its JavaScript or Julia runners move out in this plan.

## The work

One commit per step. Order: 1, 2, then 3 and 4, then 5. Each commit refreshes the twins under `templates/modules/default-on/_graph/` of the files it edits. Prose by exact replacement. Prose gates only for the plan itself.

**Sharing rule (Maintainer, 2026-12-08: "find as many places as possible to share code").** A job that Rust, R and plan (b)'s languages have in common lives once in `native.py` or `scan.py`. A language's own runner holds only what differs: its toolchain names, the shape of its command line, its lock file's format and its report's reader. Step 1 is the audit; the table below names each shared job and its users.

| Job | Shared helper (`native.py` unless noted) | Rust | R | JS, Julia, MATLAB |
|---|---|---|---|---|
| Find the program from host settings, hash the binary and its version output | `toolchain(env_name, default, version_args)` | `cargo`, `rustc` | `Rscript` | `node`, `julia`, MATLAB lookup moves onto it |
| Host-set package folder, never repository settings | `host_folder(env_name)` | Cargo home | R library check | Julia depot |
| Pinned-package allowlist | `check_pins(found, allowed)` over `(name, version, checksum)` tuples; each language parses its own lock into tuples | `Cargo.lock` | `packages.csv` | `Manifest.toml` |
| Refuse tracked files that change what runs | `refuse_files(root, patterns)` | `build.rs`, `.cargo/`, `rust-toolchain*` | `.Rprofile`, `.Renviron`, `Makevars` | Julia's `LocalPreferences.toml` and the like, MATLAB's `startup.m` |
| Bounded child process: timeout, output cap, process-group kill, scrubbed environment | `run_child(argv, env, cwd, limits)` | `cargo metadata`, `cargo test` | `Rscript` driver | node, julia, MATLAB |
| One request and one report schema, one validator | `validate_report` (case rows `{file, case, outcome}`) | Rust's reader converts text lines to rows | driver writes rows directly | same |
| Origin check, shared half | `check_origins(root, reported)`: every reported source path lies in the private checkout | paths from `cargo metadata` | paths from `srcref` | `pathof`, module paths |
| Mac-only refusal and collect-only refusal | `refuse_host`, `refuse_collect` | uses | uses | uses |
| Header parse and scanner | `scan.py`: comment marker and definition keywords are table rows; string rules are table flags | `//`, `fn struct enum impl trait const static mod type macro_rules!` | `#`, `name <- function`, `name = function`, backtick names | existing rows |
| Reader registry functions (`handles`, `module_name`, `plugin_candidates`, `definition_digests`, `file_digest`) | `scan.py`'s base reader built from a language's table | table plus a ~10-line shim | same | (b)'s readers move onto it if they hold copies |
| Test-file naming and registry row | `core/plugins.py` one shared name test | `test_*.rs` | `test-*.R` | existing |
| Plugin tests | one parameterized table in `tests/test_native_runners.py`, one row per language | row | row | rows |
| Verifier and per-copy settings | `verify_reference_graph.py` takes the language; per-language data only in `[tool.cairn_reference]` | block | block | blocks |

Two things cannot be shared and are written once per language: the driver that runs inside the language (R's `.R` file; Rust needs none, `cargo test` is the driver and the reader parses its text) and the translation itself.

1. **Share audit.** Read `native.py` and `scan.py` as committed by (b). Add each helper in the table that is not there. Where (b)'s JavaScript, Julia or MATLAB runner or reader holds its own copy of a table job, move it onto the shared helper in the same commit and update that language's twin. `native.py` changes, so `native_sha256` changes and MATLAB evidence reruns once more; the licensed batch needs no further yes. If the shared set cannot be used as written by one of (b)'s languages, say which and why in the commit body.
2. **Registry and readers.** `core/plugins.py`: `rust` (suffix `.rs`, tests `test_*.rs`, setup `setup_groundwater.rs`) and `r` (suffix `.R`, tests `test-*.R`, setup `setup_groundwater.R`). `setup` is a small source file as for MATLAB, so `select.py` is not edited. `languages/__init__.py` follows; `core/cli.py` should need no edit (confirm with `init --plugin rust --setup setup_groundwater.rs`). Each new `reader.py` is a table in `scan.py`'s form plus the shim. Header: the first comment block after any shebang or `#![...]` line (Rust) or shebang (R); an unreadable header refuses a test file. **Departure, as in (b):** definitions are top-level only; a Rust `impl` block belongs to its type, so a guard on one method reruns on any edit to the type's impl blocks. That selects more tests, never fewer. A `mod tests` inside `src/` is not used: tests live in `tests/`.
3. **R.** `reference-model/r/`: `R/groundwater_solve.R`, `R/groundwater_run.R`, `R/groundwater_plot.R`, `tests/test-*.R` on `testthat`, `benchmarks/groundwater_benchmark.R`, `setup_groundwater.R` (sources the solver and loads the case files; the plugin's `setup`), `packages.csv` (`jsonlite` 2.0.0, `testthat` 3.2.3), `pyproject.toml`, README. JSON is `jsonlite::fromJSON(simplifyVector = FALSE)`; no R JSON reader is written. Written from `SPEC.md` and `cases/`. Runner: `Rscript` from `CAIRN_R`, else `/usr/local/bin/Rscript`, never repository settings; identity (via `toolchain`) hashes the binary and `--version`, plus `packages.csv`, the driver and `native.py`. The driver `test_graph_r_runner.R` runs under `Rscript --vanilla` (no profile or environment file), with `R_LIBS_USER` empty and `options(keep.source = TRUE)`; it checks the two packages' versions against `packages.csv`, runs each file with `testthat::test_file` and a list reporter, and writes the shared report rows. Origin check: each guarded function's `srcref` file and each loaded package's path are reported to `check_origins`, which refuses a source outside the private checkout or a package outside R's library. What this protects: no profile files, no user-level library, guarded code from the checkout. R has no read sandbox and no network block.
4. **Rust.** `reference-model/rust/`: `Cargo.toml` (library `groundwater`, one binary for the run and plot commands, `[dependencies] serde_json`), a committed `Cargo.lock`, `src/lib.rs`, `src/main.rs`, `tests/test_*.rs` (each file a cargo test target, each beginning with the header comment), `benchmarks/` (a cargo example), `setup_groundwater.rs` (the case loader the tests include with `#[path]`; the plugin's `setup`), `pyproject.toml`, README. Written from `SPEC.md` and `cases/`. **Crate and source:** `serde_json` 1.0.157 and its normal dependencies `itoa`, `memchr`, `serde`, `serde_core`, `zmij` (versions and checksums from `Cargo.lock`), all from crates.io (registry `https://index.crates.io`). The one-time fetch runs on the Mac with `CARGO_HOME` set to the host folder (`CAIRN_CARGO_HOME`, default `~/.cache/cairn/cargo`), once to write `Cargo.lock` and once as `cargo fetch --locked`; the total download size is recorded in the commit body (only `serde_json`'s 160,492 bytes is measured so far). Runner: `cargo` and `rustc` from `CAIRN_CARGO`, `CAIRN_RUSTC`, else the Homebrew paths; identity hashes both binaries with `-vV`, `Cargo.toml`, `Cargo.lock`, `native.py`. At test time the runner copies the tracked files to the private checkout, sets `CARGO_HOME` to the host folder, `CARGO_NET_OFFLINE=true`, `CARGO_TARGET_DIR` inside the private checkout, scrubs `RUSTFLAGS`, `RUSTC_WRAPPER` and the other `CARGO_*` and `RUSTC*` variables, and runs `cargo test --offline --locked --test <stem> -- --test-threads=1` per requested file. Before building it runs `cargo metadata --offline --locked`, hands the lock's packages to `check_pins` (only the list above) and the manifest paths to `check_origins`, and calls `refuse_files` for `build.rs`, `.cargo/`, `rust-toolchain*`. It also refuses `[patch]`, `[replace]`, `[build-dependencies]`, `proc-macro = true` and a path or git dependency in `Cargo.toml`. What this protects: no network fetch, no build script or procedural macro, only the pinned crates, the test crate built from the checkout. The compiled test program runs on the host with no sandbox: Rust has no read sandbox, and a test file is trusted tracked code. Build time per run (a fresh target folder) is not measured; step 4 records it, and a run that is too slow for the verifier returns to the Maintainer rather than reusing a target folder across runs.
5. **Verifier, tests, docs.** `tests/verify_reference_graph.py`: add `rust r` to its documented use and the break-the-solver checks (halved cell width, reversed flow sign; each copy's tests must fail). `tests/test_native_runners.py`: one row per language in the parameterized table: planted reports (malformed, foreign file, foreign runtime, duplicate case, missing file result) yield no pass, a missing header is refused, a non-Mac host is refused, an edit to `native.py` changes each identity, a lock listing a package outside the allowlist is refused, a forbidden tracked file is refused; none needs a toolchain. `install/_scaffold/config.py` (protected surface; cite by name): rows and twins, lock and manifests by their maintained commands. Both module pages and `reference-model/README.md`: supported languages, host settings (`CAIRN_R`, `CAIRN_CARGO`, `CAIRN_RUSTC`, `CAIRN_CARGO_HOME`), Mac-only. One `### Major changes` line in `CHANGELOG.md`.

Doctrine surface: module pages and changelog; no `AGENTS.md` or rule change.

**Blocks.** A missing toolchain, a test harness that cannot report cases, or a package that is not the language's obvious choice returns to the Maintainer with the cause; the other language goes on. A crate fetch that fails or is larger than expected (over 50 MB in total) is reported in the commit body before building on it.

## Scope check

Plan (c) of the proposal. Differences from it: the shared module is `languages/native.py` and the scanner `languages/scan.py` (plan (b)'s departure); Rust has no separate driver file because `cargo test` is its driver; top-level definitions only; no `collect_only` (refused by name); `setup` is a small source file; the Rust and R copies use `serde_json` and `jsonlite` under the Maintainer's package direction, so the proposal's rule that a Rust download goes to the Maintainer first is replaced by his 2026-12-08 words.

## Shown working

- **Independent scientific check (accepted scope).** Each copy's tests use the specification's exact steady parabola and two-zone slopes and the water balance; the verifier breaks each solver two ways and shows the tests fail.
- Cross-language check: each copy's `heads.csv` and `budget.csv` for the demo against the Python copy's (same rows and header, steps exact, heads within 1e-9 m, rates within 1e-8 m^2/day).
- Native tests pass in each copy; the verifier's graph runs two unrelated guarded files, a case edit that selects only the `series` file and makes it stale, and a revert that returns it to current.
- `python -B tests/verify_reference_graph.py python matlab javascript julia rust r` on the Mac (this reruns MATLAB, JavaScript and Julia because `native.py` changes); `tests/test_native_runners.py`, `tests/test_test_graph_port.py`, `tests/test_reference_model_graph.py`, `tests/test_scaffold.py` and the coverage check, each by file; ten files or fewer, otherwise host, list and time to the Maintainer first. The cargo and R runs are recorded through the graph runner.
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: Linux and Windows (the new plugins refuse them), release certification, the compile time of the Rust copy until step 4.

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

I read this plan in full, plan (b) (`dev/plans/2026-12-08-reference-model-javascript-julia.md`, status `revising-plan`), `core/plugins.py` and the proposal's 2026-12-08 direction lines. I ran no test file. I measured three things on the Mac: `cargo` and `rustc` are 1.100.1 and `~/.cargo` does not exist; `testthat` 3.2.3 and `jsonlite` 2.0.0 are in R's system library and nowhere else; `Rscript --vanilla` shows only that system library on its search path. I did not measure the crate list, crate sizes, or whether any crate has a build script (no network call; the crates are not fetched). Findings (six); 1 to 3 change the work, 4 to 6 are small.

1. **The shared helpers do not exist in plan (b), so this plan would rewrite (b)'s finished work.** The table names `toolchain`, `host_folder`, `check_pins`, `refuse_files`, `run_child`, `validate_report` and `check_origins`; plan (b) names none of them (its step 1 moves only MATLAB's launcher parts). Step 1 here would add them, then move JavaScript, Julia and MATLAB onto them, edit their twins, change `native_sha256` a second time and rerun MATLAB evidence a second time. That is the "second copy then merge" cost the Maintainer's "find as many places as possible to share code" is meant to avoid, and (b) is not yet implemented. Satisfier: revise plan (b) step 1 to build the table's helpers once, with JavaScript, Julia and MATLAB on them from the start, and have this plan's step 1 shrink to "re-read the head; add only what Rust or R needs that is still missing". If the Maintainer prefers the order as written, say so in the Scope check and accept the second `native_sha256` change.

2. **"No build script or procedural macro" overstates what step 4 protects.** Step 4 refuses a tracked `build.rs` and `proc-macro = true` in the repository's own `Cargo.toml`, then says the run protects "no build script or procedural macro". The pinned crates are compiled on the host too, and as far as I know `serde`, `serde_core` and `serde_json` ship build scripts (not measured here; the plan never opened them). A pinned crate's build script runs arbitrary code at build time with the host user's rights. Two further gaps in the same step: a `build = "x.rs"` key in `[package]` names a script that the filename check for `build.rs` misses; and "scrubs `RUSTFLAGS`, `RUSTC_WRAPPER` and the other `CARGO_*` and `RUSTC*` variables" misses `RUSTDOC*` and `RUSTUP_*`. Satisfier: (a) reword the protection line to say pinned crates' build scripts run, and that the checksum pin, not a refusal, is what constrains them; (b) make `cargo metadata` the check: list every target of kind `custom-build` or `proc-macro` and refuse any whose package is not in the pinned set, plus refuse a `build` key in the repository's own manifest; (c) build the child environment from an allowlist (`PATH`, `HOME`, `CARGO_HOME`, `CARGO_NET_OFFLINE`, `CARGO_TARGET_DIR`) rather than by deleting names. This is the Security Review's ground too; I record it here so the plan is correct before that pass.

3. **R's pin is names and versions of a shared library, not a lock with checksums, and the plan says otherwise.** The table gives `check_pins` over `(name, version, checksum)` tuples and lists `packages.csv` for R, and step 3 lists only `jsonlite` and `testthat`. `testthat` loads many more packages from the same system library (for example `cli`, `rlang`, `R6`, `withr`, `waldo`; read from my memory of its dependencies, not measured here), none of them pinned, and an installed R package carries no file checksum. So for R the allowlist would pass on two version strings while a dozen other packages load unchecked. Satisfier: have the driver report `loadedNamespaces()` with versions and each namespace's path after `testthat::test_file` loads, pin that whole set in `packages.csv`, and state in step 3 that the "checksum" column is the hash of each package's installed `Meta/package.rds` (or is empty, with the check being name, version and path only). Say plainly that R's protection is a version and location check of a system library that a local administrator can change.

4. **Rust header and impl handling, two things that must fail closed.** (a) Step 2 says definitions are top-level only and that a guard on a method "reruns on any edit to the type's impl blocks", but a guard cannot name a method if only top-level names are readable, and the plan does not say which type an `impl` block belongs to for `impl<T> Trait for Vec<T>` or `impl Trait for Foo`. Satisfier: one sentence giving the rule (the type after `for`, else after `impl`, generics stripped) and that an `impl` whose type cannot be read refuses the file. (b) The table row says string rules are "table flags", but Rust raw strings (`r#"..."#`), nested `/* */` comments and the `'a` lifetime versus `'a'` char ambiguity are not flags; R has raw strings and backtick names. Satisfier: name which of these `scan.py` handles and that any unrecognised construct makes the file unreadable (refused), as MATLAB's scanner does.

5. **Reading `cargo test` text needs a count check.** Step 4 says the reader parses `test <name> ... ok` lines. Named failures that would mislead: an `ignored` or filtered case read as a pass, a process killed mid-run that printed some `ok` lines and no summary, and a test printing text shaped like a result line. Satisfier: the reader requires the `running N tests` line and the final `test result: ok. N passed; 0 failed; 0 ignored` line to agree with the case rows, and treats any other state as no pass. Add the one planted-input row for it to the parameterized table in step 5.

6. **Sizing.** The plan is about 2,200 words against the 1,000-word target; the table carries much of the shared design and could live once in plan (b)'s step 1 (finding 1), which also removes most of the overlap with plan (b)'s text. Observation only, no separate satisfier.

Checked and fine: the Maintainer's quoted direction for Rust is in the proposal (line 88) and covers crates from crates.io under a committed lock; R needs no download (`renv` absent, as stated); `testthat` 3.2.3 and `jsonlite` 2.0.0 match the plan; the independent scientific check (exact parabola, two-zone slopes, water balance, solver broken two ways per copy) qualifies as written and is kept; the verification list is by file and stays under the ten-file line, the larger runs go through the graph runner; no `AGENTS.md` or rule change.

**Foundations**

1. **What already exists?** The MATLAB runner and reader, the registry in `core/plugins.py` and `verify_reference_graph.py` cover the launch and scan work; the shared helper set is only a design until plan (b) lands (finding 1).
2. **Is the arc complete?** Nearly: it names registry, readers, twins, config, verifier, docs and changelog. Missing are the build-script handling (finding 2), R's loaded-package set (finding 3) and the `impl` and count rules (findings 4 and 5).
3. **Is there a simpler set of changes?** Yes: build the shared helpers once in plan (b) step 1 and make this plan add only the Rust and R pieces (finding 1).

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
