# Plan: Reference model in C, C++, Fortran and Java, with a graph plugin each (plan d)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`, `dev/rules/conventions.md`

The proposal stays active: plan (c) Rust and R follows or runs beside this one. Heavy tier (Decision 2026-12-07): compilers and the JVM run tracked project code on the host. The Maintainer's word, 2026-12-08: "As you do this, find as many places as possible to share code". So every job below that two languages can do alike is one shared module, named in the work. This plan starts after plan (b) (`dev/plans/2026-12-08-reference-model-javascript-julia.md`) steps 1 and 2 are committed, because it reuses what they build: step 1 re-reads `languages/native.py`, `languages/scan.py` and the registry at the head and uses the names found there (the helper names below are plan (b)'s). Plan (c) edits the same registry, config, README and verifier files: check claims before editing any.

Proposed paths:
- dev/tools/_graph/languages/build.py
- dev/tools/_graph/languages/compiled.py
- dev/tools/_graph/languages/harness/cairn_test.c
- dev/tools/_graph/languages/harness/cairn_test.h
- dev/tools/_graph/languages/harness/cairn_test.f90
- dev/tools/_graph/languages/c/__init__.py
- dev/tools/_graph/languages/c/reader.py
- dev/tools/_graph/languages/c/runner.py
- dev/tools/_graph/languages/cpp/__init__.py
- dev/tools/_graph/languages/cpp/reader.py
- dev/tools/_graph/languages/cpp/runner.py
- dev/tools/_graph/languages/fortran/__init__.py
- dev/tools/_graph/languages/fortran/reader.py
- dev/tools/_graph/languages/fortran/runner.py
- dev/tools/_graph/languages/java/__init__.py
- dev/tools/_graph/languages/java/reader.py
- dev/tools/_graph/languages/java/runner.py
- dev/tools/_graph/languages/java/CairnJUnitDriver.java
- reference-model/native/case_json.c
- reference-model/native/case_json.h
- reference-model/c/
- reference-model/cpp/
- reference-model/fortran/
- reference-model/java/
- tests/test_compiled_runners.py

## Build summary

Cairn gains the groundwater reference model in C, C++, Fortran and Java, and a graph plugin for each that builds that copy offline from tracked files and runs its tests on the Mac through the launch code plan (b) shares.

## What exists

Measured on the Mac 2026-12-08, read at `717365b9c`; no test run.

- **Toolchains.** Apple clang 21 (`cc`, `c++`; `/usr/bin/cc` is probably the Xcode shim, so the implementer measures what it resolves to with `cc -###` before choosing what to hash), GNU Fortran 16.2 (`/opt/homebrew/bin/gfortran`), OpenJDK 11.0.26 (`/usr/bin/java`, `javac`, likewise probably shims), GNU Make 3.81. No CMake, Maven or Gradle. No C, C++ or Fortran test library is installed. JUnit's console jar (1.13.4, 3,159,930 bytes, SHA-1 `62734191af1bfc78ee17181ca38b94dbb5eb7737`, from Maven Central) is at `~/.local/share/junit/` by the Maintainer's install.
- **Plan (b) gives this plan** (names as in plan (b); re-read at the head): `languages/native.py` (plain-file and bounded reads, `_committed_file`, request limits, `_unique_pairs`, the per-file report check `_files`/`_outcome`, post-run identity re-check, scrubbed environment, `fold`, `collect`, `receipts`, and the Mac-only refusal); `languages/scan.py` (header parse by comment marker, table-driven scanner for comments, strings and bracket depth); the registry (`core/plugins.py`, `languages/__init__.py`); `tests/verify_reference_graph.py` taking a language name; the setup-file rule (`setup` is a small source file ending in the plugin's suffix); the identity rule (`native.py`'s hash joins every identity as `native_sha256`).
- **Reference copies.** Python (352 lines of source) and MATLAB (209). Run repositories hold only `reference-model/<language>`, `SPEC.md` and `cases/` (README, "Prepare a run repository").

## The work

One commit per step. Order: 1, then 2, then 3 to 6, then 7. Each commit refreshes the twins under `templates/modules/default-on/_graph/` of files it edits. Prose by exact replacement.

1. **One build-and-run module for all four languages.** Two new modules, each used by every language here and by plan (c)'s compiled language (Rust):
   - `languages/build.py`: the build step. It resolves the toolchain from host settings (`CAIRN_CC`, `CAIRN_CXX`, `CAIRN_FC`, `CAIRN_JAVA_HOME`, `CAIRN_JUNIT`; never repository settings), then from fixed Mac defaults; hashes what it resolves (binary, `--version` text, and for Java the JUnit jar's SHA-256); copies only the requested tracked test, the setup file and the tracked sources out of the private checkout (`native._committed_file`) into a private build folder; and runs the language's compile argv built from a table row (compiler, standard flag, `-ffp-contract=off` or the equivalent so floating-point results do not depend on fused multiply-add, include or class-path folders limited to the checkout and the harness folder, output name). No `make`, no `-L`, no network, no processor discovery (`javac -proc:none`). The run's environment is `native.py`'s scrubbed one; a test plants `CPATH`, `LIBRARY_PATH`, `DYLD_LIBRARY_PATH`, `GFORTRAN_*`, `CLASSPATH`, `JAVA_TOOL_OPTIONS` and `_JAVA_OPTIONS` and shows none reaches the build.
   - `languages/compiled.py`: the runner factory. Given a table row, it builds the request with `native._request`, calls `build.py` once per requested test file, runs the result (a native executable, or `java` on the build folder and the jar for Java) with a time limit and a private report path, then hands the report to `native.validate_report` and the `fold`, `collect` and `receipts` bodies. One executable or JVM per test file, so a crash or hang belongs to one file and every case the file planned but did not report counts as failed. The identity is the toolchain hash, the harness and driver hashes, `build.py`, `compiled.py` and `native_sha256`.
   - Each language folder (`c/`, `cpp/`, `fortran/`, `java/`) holds the registry's `reader.py` and `runner.py`, each a few lines that bind one table row to the shared code. If the registry can take a table, the implementer drops the folders and says so in the commit.
   - Size guide: plan (b)'s 505 lines is the sum for one language. Here `build.py`, `compiled.py` and the harness files count once for all four, and each row plus the Java driver must stay under it; over it comes back to the reviewer with the cause.
2. **One harness and one report format, for C, C++ and Fortran; Java writes the same format.** `harness/cairn_test.c` holds the report writing, once: it writes a `plan` line naming every case before any case runs, then one `case` line per case with `passed` or `failed`, to the path in `CAIRN_REPORT`, in the line format `native.py` reads. `cairn_test.h` (C and C++) adds the macros: `CAIRN_CASE(name)`, `CAIRN_CHECK`, `CAIRN_CLOSE(a, b, tolerance)` and a `main` that runs the cases. `cairn_test.f90` is a thin module that calls the same C writer through `bind(C)`, so Fortran has no second writer. `java/CairnJUnitDriver.java` (about 80 lines) calls JUnit's launcher on the requested class, writes the same lines, and refuses a class whose code source is outside the build folder (the origin check). The test file's path in each line is given by the runner on the command line, not by the test. Hashed with the identity.
3. **Registry and readers, one scanner.** `core/plugins.py` gains four rows (`c`: `.c`, tests `test_*.c`; `cpp`: `.cpp`, `test_*.cpp`; `fortran`: `.f90`, `test_*.f90`; `java`: `.java`, `*Test.java`), one shared name test as plan (b) does for its rows; `languages/__init__.py` follows. The four readers are table rows over `scan.py`, which gets one added table kind: brace-depth definitions for C, C++ and Java (`//` and `/* */`, string and character literals) and keyword-pair definitions for Fortran (`!`, `module`/`program`/`subroutine`/`function` to `end`, case-insensitive, `&` continuation). The header (`Promises:`, `Guards:`, `Calls:`) is the first comment block after any SPDX line, `#include`, `package`, `import`, `use`, `implicit none` or `program`/`module` line; no readable header refuses the file, tested once per language. **Departure** (as plan (b)): definitions are top-level only, a method or module procedure belongs to its class or module, so a guard on one selects more tests, never fewer. Headers (`.h`) carry no declarations and are guarded as whole files.
4. **C, C++ and Fortran copies, one shared case reader.** `reference-model/native/case_json.c` and `.h` read a case (the closed schema in `SPEC.md`: numbers, strings, two nested objects, one number array; anything else is refused) once, for all three copies; C++ calls it as `extern "C"`, Fortran through `bind(C)`. This is a departure from "each language in its own folder": the run-repository command in `reference-model/README.md` gains one archive path for `reference-model/native`, and each copy's `pyproject.toml` lists it as a code root, so an edit to it selects the tests that guard it. Each copy has `src/` (the solver and the plot and CSV writers, written from `SPEC.md` and `cases/`, not from another copy), `app/` (the command-line entry), `tests/` (using the harness), `benchmarks/`, `setup_groundwater.<ext>` (the case loader the tests include; the plugin's `setup`), `pyproject.toml` and a README with the one build line for people. Plot and CSV writers stay per language: the cross-language table comparison is the check on them. Size estimates, source only: C 400 lines, C++ 330, Fortran 380 (the shared reader about 90). Fortran sources in `src/` sort in dependency order (stated in its README; a wrong order fails to compile).
5. **Java copy.** `reference-model/java/`: `src/`, `tests/*Test.java` on JUnit 5, benchmark, `SetupGroundwater.java` (the plugin's `setup`), `pyproject.toml`, README. The JDK has no JSON reader. The obvious choices (Gson, Jackson) are compiled-language downloads, which the proposal sends to the Maintainer first, so this plan writes a closed-schema reader (about 80 lines, the one reader that cannot be shared) and asks for no download; if the Maintainer prefers Gson, that replaces it, with name, source and size given then. Estimate: source 380 lines. The jar's path comes from `CAIRN_JUNIT`, else `~/.local/share/junit/junit-platform-console-standalone-1.13.4.jar`, never repository settings.
6. **Verifier, tests, docs.** `tests/verify_reference_graph.py` (already language-named) gains `c cpp fortran java`, a `[tool.cairn_reference]` block per copy and the break-the-solver checks; the table comparison against the Python copy's `heads.csv` and `budget.csv` (same rows and header, steps exact, heads within 1e-9 m, rates within 1e-8 m²/day) runs once for all four. `tests/test_compiled_runners.py`, no toolchain needed: planted reports (malformed, foreign file, missing plan line, duplicate case, case planned but not reported, foreign class origin) give no pass; a missing header is refused per language; a non-Mac host is refused; the planted environment above; an edit to `build.py`, `compiled.py`, the harness or `native.py` changes every identity. `install/_scaffold/config.py` (protected surface; cited by name): rows and twins for the new files. Both module pages and `reference-model/README.md`: supported languages, settings, Mac-only, the shared reader. One `### Major changes` line in `CHANGELOG.md`.
7. **Run on the Mac.** The four graph batches and the verifier, per the Maintainer's file-count rule below.

Doctrine surface: module pages and changelog; no `AGENTS.md` or rule change.

**What the Mac run protects, stated plainly.** Offline builds from tracked files; a fixed compile line the repository cannot change; no toolchain or jar chosen by repository settings; evidence bound to the toolchain, harness, driver and shared modules. It does not sandbox: a compiled test or the JVM runs with the user's rights and can read files or use the network. JavaScript gets a permission flag in plan (b); here the nearest equivalent is the deprecated `sandbox-exec`, which this plan does not build. The Security Review decides whether that gap needs more.

**Blocks.** A missing toolchain, a framework that cannot report cases, or a build that needs a download returns to the Maintainer with the cause; the other languages go on. If `gfortran`'s output needs `DYLD_*` to find `libgfortran`, the build links it statically rather than set it.

## Scope check

Plan (d) of the proposal. Differences, each named above: one build module and one runner factory for all four languages; the harness is one C writer plus a macro header and a thin Fortran module, with Java writing the same format; one shared case reader in `reference-model/native/`, so the copies are no longer each wholly in their own folder (the Maintainer's "find as many places as possible to share code"); direct compiler calls, no Make; top-level definitions only; no `collect_only` (refused by name, as plan (b)); `setup` is a small source file; Java adds no download.

## Shown working

- **Independent scientific check (accepted scope).** Each copy's tests use the specification's exact steady series and two-zone slopes and the water balance; the verifier breaks each solver two ways (halved cell width, reversed flow sign) and shows its tests fail.
- Cross-language table comparison for all four against the Python copy.
- Native tests pass in each copy; the verifier shows two unrelated guarded files select correctly, a `series` case edit selects only the file that guards it and makes it stale, and the revert returns it to current.
- `tests/test_compiled_runners.py` and the files plan (b) already adds, each by file; ten files or fewer, otherwise host, list and time to the Maintainer first. Compile-and-run batches over ten files ask first likewise.
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: Linux and Windows (refused), release certification.

## Plan review -- Claude (Sonnet 5.5) -- 2026-12-08

Read at `50750f214`. Checked: plan (b) and (c) text, `core/plugins.py`, `core/select.py`, `reference-model/README.md`, `SPEC.md`, a matlab `pyproject.toml`. Probed on the Mac (no repository test run): clang 21, gfortran 16.2, OpenJDK 11.0.26, the JUnit jar's size and SHA-1 match the plan; `cc`, `javac -proc:none` and `gfortran -ffp-contract=off` all accept the flags named. Python copy is 352 source lines, as stated. Not checked: any name from plan (b), because `languages/native.py`, `scan.py` and `build.py` do not exist yet and (b) is still `revising-plan`.

1. **Plan (c) contradicts this plan about who shares `build.py` and `compiled.py`.** Step 1 says both modules serve "plan (c)'s compiled language (Rust)". Plan (c) says Rust needs no driver, runs `cargo test`, and parses its text lines; it never mentions `build.py` or `compiled.py`. Plan (c) also puts the shared jobs in `native.py` as `toolchain`, `run_child`, `refuse_host`, `check_origins` and `validate_report`, while this plan has `build.py` hash the toolchain itself and `compiled.py` run the child with its own time limit: two copies of jobs (c) is about to share, against the Maintainer's "share code" order. Satisfier: in step 1, delete the Rust claim; say which of (c) and (d) commits first (they both edit the registry, config and README); have `build.py` and `compiled.py` call (c)'s `toolchain` and `run_child` (or whatever the head holds) and keep only the compile argv table and the copy-into-build-folder step.
2. **Two report formats are named.** Step 2 has the harness write `plan` and `case` lines "in the line format `native.py` reads"; plan (c) has `validate_report` take case rows `{file, case, outcome}` and says Rust's reader converts text lines into rows. Which one `native.py` reads is not known until (b) commits. Satisfier: step 1 states the format found at the head and step 2 writes exactly that; if the head reads rows, the C writer emits rows, not a second line format.
3. **Build copies only what the compile line expects.** Step 1 says "tracked sources" are copied but not which. Two failures would matter: a `META-INF/services` or `junit-platform.properties` copied into the Java build folder is loaded by the JUnit launcher and runs repository code before the origin check; and an absolute `#include "/..."` or Fortran `include` reaches outside the checkout, so "include folders limited to the checkout" limits the search path, not the source. Satisfier: copy only files with the language's source suffix (`.c .h .f90 .java`); and in "What the Mac run protects" say that absolute includes are not blocked, so the Security Review decides. One planted case for each (a `META-INF` file; an absolute include) in `tests/test_compiled_runners.py`.
4. **Gfortran static link is not fully static.** Probed: `gfortran -static-libgfortran -static-libgcc` still links `/opt/homebrew/opt/gcc/lib/gcc/current/libquadmath.0.dylib` by absolute path. No `DYLD_*` is needed, so the Blocks clause holds, but that library is outside the identity hash. Satisfier: add `-static-libquadmath` and re-check with `otool -L`, or hash the library; say which.
5. **Registry suffix is one string.** `Plugin.declaration_extension` (`core/plugins.py`) holds a single suffix, and `select.py` (line ~2496) requires the setup file to end with it. `.h` has no owner among the four rows, and `c` and `cpp` would both claim it. Step 3 says headers are "guarded as whole files" without saying how. Satisfier: state that `.h` files under a code root are plain files guarded by blob id (read `_kind` in `select.py` to confirm) and test it once; also say `.cc`, `.hpp`, `.F90`, `.f95` are not read, so a copy that uses them is refused.
6. **Run-repository command is under-specified.** The README command archives the language's folder under the reference-model folder with `--strip-components 2`, `git add` lists fixed paths, and only `setup_groundwater.m` gets a conditional add. Step 6 says "one archive path"; it also needs `native` in the `git add` line, each language's setup file (`.c`, `.cpp`, `.f90`, `SetupGroundwater.java`), and the Java build's need for the JUnit jar noted. Satisfier: step 6 lists the command lines changed, and the verifier builds one run repository from that command for one language.
7. **The harness is a dependency of the copies' own tests.** Tests `#include "cairn_test.h"` from the harness folder planned in step 2, a path that run repositories get only through the graph archive and that people building a copy by hand (README "one build line") do not have. Satisfier: the README line passes `-I` to that folder and says so, or the harness header is the only file a copy needs and is named in each copy's README.
8. **Tier and length.** Heavy is correct (compilers and the JVM run tracked code). The plan is 2,031 words against the 1,000-word target for plans; "What exists" and "Scope check" repeat step text. Satisfier: trim when revising; not a blocker.
9. **Observations, no action required.** Sizes (C 400, C++ 330, Fortran 380, Java 380) are estimates and unmeasured. `/usr/bin/cc` is a shim and the plan already says to measure what it resolves to; do so before choosing what to hash. The no-sandbox gap is stated honestly and is for the Security Review. The plan cannot start until (b) steps 1 and 2 commit; it says so.

Open for the author: findings 1, 2, 3, 5 and 6 change the plan text; 4 and 7 change a flag or a README line. None needs a Maintainer Decision.

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
