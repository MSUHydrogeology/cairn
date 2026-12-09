# Plan: Reference model in C, C++, Fortran and Java, with a graph plugin each (plan d)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: revising-plan
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`, `dev/rules/conventions.md`

The proposal stays active. Heavy tier (Decision 2026-12-07): compilers and the JVM run tracked project code on the host. This plan builds on plan (b), `dev/plans/2026-12-08-reference-model-javascript-julia.md`, whose step 1 builds the whole shared native layer. It starts after (b) steps 1 and 2 are committed; step 1 re-reads the head, and a name below that differs there is the head's name. Plan (c), `dev/plans/2026-12-08-reference-model-rust-r.md`, builds on the same layer and shares nothing else with this plan; whichever of (c) and (d) commits first, the other re-reads the registry, config, README and verifier files it also edits and checks claims before editing any. The Maintainer's word, 2026-12-08: "find as many places as possible to share code". So this plan adds one thing to (b)'s layer, the compiled build step, and what each language still needs.

Proposed paths:
- dev/tools/_graph/languages/build.py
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
- reference-model/case-reader/
- reference-model/c/
- reference-model/cpp/
- reference-model/fortran/
- reference-model/java/
- tests/test_compiled_runners.py

## Build summary

Cairn gains the groundwater reference model in C, C++, Fortran and Java, and a graph plugin for each that compiles that copy offline from tracked files and runs its tests on the Mac through the shared native layer.

## What exists

Measured on the Mac 2026-12-08; no test run.

- **Toolchains.** Apple clang 21, GNU Fortran 16.2, OpenJDK 11.0.26, GNU Make 3.81. `/usr/bin/cc` and `/usr/bin/java` are probably shims: the implementer measures what they resolve to (`cc -###`) before choosing what to hash. No C, C++ or Fortran test library is installed. JUnit's console jar (1.13.4, 3,159,930 bytes, SHA-1 `62734191af1bfc78ee17181ca38b94dbb5eb7737`, Maven Central) is at `~/.local/share/junit/` by the Maintainer's install; Gson (step 5) is fetched by the implementer. The plan review confirmed the flags named below on these tools.
- **From plan (b) step 1, used unchanged:** `toolchain`, `host_folder`, `check_pins`, `refuse_files`, `run_child` with the one allowlisted `child_env`, the `{file, case, outcome}` report with a `planned` list and `parse_lines`, `check_origins`, `refuse_host`, `refuse_collect`, the committed-file and bounded-read helpers, `fold`, `collect`, `receipts`, and `native_sha256` in every identity. From step 2: the `scan.py` language table, its base reader and the shared name test. Run repositories hold `reference-model/<language>`, `SPEC.md` and `cases/` only (README, "Prepare a run repository").

## The work

One commit per step, order 1 to 7. Each commit refreshes the twins under `templates/modules/default-on/_graph/` of the files it edits. Prose by exact replacement.

1. **One compiled build step, `languages/build.py`, for all four languages.** It holds a table row per language (compiler lookup name, flags, source suffixes, output) and one function that builds and one that makes the runner module. Everything else is (b)'s: `toolchain('CAIRN_CC', '/usr/bin/cc', ...)` and likewise `CAIRN_CXX`, `CAIRN_FC` (`/opt/homebrew/bin/gfortran`) and `CAIRN_JAVA`/`javac`; `run_child` for the compile and for the test run; `check_origins`; `refuse_host`; `refuse_collect`; `fold`, `collect`, `receipts`. It compiles in place from the private checkout, with only the requested test file, the setup file and the tracked files of the language's source suffixes (`.c .h`, `.cpp .h`, `.f90`, `.java`) passed to the compiler, output going to a private build folder. Nothing else is copied, so a `META-INF/services` entry or `junit-platform.properties` never reaches the Java class path, which is the build folder and the two jars only. Flags: `-ffp-contract=off` (all native compilers, so fused multiply-add does not change results), `javac --release 11 -proc:none`, include folders limited to the checkout and the harness folder, no `-L`, no `make`. gfortran adds `-static-libgfortran -static-libgcc -static-libquadmath`; the implementer checks with `otool -L` that only system libraries remain, and if one does not, hashes that library into the identity. One executable or JVM per test file. A planned case with no row counts failed (that is (b)'s rule). Per-language `runner.py` is a few lines binding a row to `build.py`; if the registry can take a table the implementer drops the folders and says so. Identity adds `build.py`, the harness files and the Java driver. Size guide as (b): each row plus the Java driver under 505 lines; `build.py` and the harness count once.
2. **One harness and one report form for C, C++ and Fortran.** `cairn_test.c` writes the report once: before any case runs, `plan` lines, then one `case` line per case with `passed`, `failed` or `incomplete`, to the path in `CAIRN_REPORT`, in the line form `parse_lines` reads. (The implementer reads `parse_lines` at the head; if it wants another form, the writer follows it, and no second format is made.) `cairn_test.h` adds the macros (`CAIRN_CASE`, `CAIRN_CHECK`, `CAIRN_CLOSE`) and a `main`; each case records `__FILE__`, which is the absolute path the runner compiled, for `check_origins`. `cairn_test.f90` is a thin module over the same C writer through `bind(C)`. The harness reports the compiler's own version (`__VERSION__`, `compiler_version()`), the runner adds the path it built with, and `validate_report` compares both with the identity. Java: `CairnJUnitDriver.java` (about 80 lines) calls JUnit's launcher, writes the same lines, refuses a class whose code source is outside the build folder and reports the requested absolute source path. Copies' tests `#include "cairn_test.h"` from the harness folder: `build.py` passes the include path, and each copy's README build line passes `-I` to `dev/tools/_graph/languages/harness` in a Cairn checkout.
3. **Registry and readers.** Four rows over (b)'s name test and `scan.py` table (`c`: `.c`, `test_*.c`; `cpp`: `.cpp`, `test_*.cpp`; `fortran`: `.f90`, `test_*.f90`; `java`: `.java`, `*Test.java`), each reader a table row plus a short shim. New table kinds: brace depth with `//` and `/* */` and string and character literals (C, C++, Java), and keyword-to-`end` with `!` comments, case-insensitive, `&` continuation (Fortran). The header (`Promises:`, `Guards:`, `Calls:`) is the first comment block after any SPDX line, `#include`, `package`, `import`, `use`, `implicit none` or `program`/`module` line; no readable header refuses the file, tested once per language. Definitions are top-level only; a method or module procedure belongs to its class or module (more tests selected, never fewer). `declaration_extension` is one suffix, so `.h` files have no owner: they are plain files under a code root, guarded by blob id (the implementer confirms in `select.py`, `_kind`, and tests it once). `.cc`, `.hpp`, `.F90` and `.f95` are not recognised; the copies use the four suffixes only, and the verifier checks each copy's test count.
4. **C, C++ and Fortran copies, one shared case reader.** `reference-model/case-reader/` holds one C reader (`case_json.c`, `.h`) for the closed case schema in `SPEC.md` (anything else refused), used by C directly, by C++ as `extern "C"` and by Fortran through `bind(C)`. This is a departure from "each language in its own folder", for the Maintainer's sharing order. Each copy has `src/`, `app/` (command line), `tests/`, `benchmarks/`, `setup_groundwater.<ext>` (the case loader the tests include; the plugin's `setup`), `pyproject.toml` (listing the case reader as a code root) and a README with the one build line. Solver, plot and CSV writers are written from `SPEC.md` and `cases/`, not from another copy, and stay per language, because the cross-language table comparison is the check on them. Source estimates: C 400 lines, C++ 330, Fortran 380 (reader about 90); unmeasured. Fortran files in `src/` sort in dependency order.
5. **Java copy, reading JSON with Gson.** `reference-model/java/`: `src/`, `tests/*Test.java` on JUnit 5, benchmark, `SetupGroundwater.java` (the plugin's `setup`), `pyproject.toml`, README; estimate 330 lines, with no JSON reader to write. The Maintainer chose Gson, 2026-12-08: "Yes, use Gson". It is Gson 2.15.0 (the newest release; its parent build sets `maven.compiler.release` 8, so it runs on Java 11), source `https://repo1.maven.org/maven2/com/google/code/gson/gson/2.15.0/gson-2.15.0.jar`, 316,396 bytes, published SHA-1 `3c8f3903bd90f774de74f126be756bbc1408abcb` (read from Maven Central's `.sha1` file; I fetched no jar). The implementer fetches it once into a host folder outside the repository, beside the JUnit jar; the download needs no further ask. Paths come from host settings, never repository settings: `CAIRN_JUNIT` (else `~/.local/share/junit/junit-platform-console-standalone-1.13.4.jar`) and `CAIRN_GSON` (else `~/.local/share/gson/gson-2.15.0.jar`). Each is refused if inside the checkout; the runner never downloads. Each jar's SHA-256 joins the identity, and the implementer records the SHA-1 check against Maven Central's published value in the commit body. Both jars are on the class path with the build folder and nothing else.
6. **Verifier, run repositories, tests, docs.** `tests/verify_reference_graph.py` takes `c cpp fortran java`, a `[tool.cairn_reference]` block per copy, the break-the-solver checks, and the table comparison against the Python copy's `heads.csv` and `budget.csv`. `reference-model/README.md` run-repository command: the `git archive` of `SPEC.md` and `cases` also archives the case-reader folder when the language is `c`, `cpp` or `fortran`; the `git add` line adds it, and the single conditional add of `setup_groundwater.m` becomes one loop over each language's setup file (`.c`, `.cpp`, `.f90`, `SetupGroundwater.java`, with the names plans (b) and (c) add); Java's note says the JUnit and Gson jars are host-set, not in the repository. The verifier builds one run repository (Fortran, which uses the case reader) from that command and runs a case in it. `tests/test_compiled_runners.py`, no toolchain needed, one table row per language: planted reports (malformed, foreign file, missing plan line, duplicate case, planned case not reported, foreign class origin) give no pass; a `META-INF` file and a `junit-platform.properties` in a Java checkout are not on the class path; an absolute `#include` in a test is recorded as reaching outside (see below); planted `CPATH`, `LIBRARY_PATH`, `DYLD_LIBRARY_PATH`, `GFORTRAN_*`, `CLASSPATH`, `JAVA_TOOL_OPTIONS` and `_JAVA_OPTIONS` do not reach the build; a missing header is refused; a non-Mac host is refused; an edit to `build.py`, a harness file or `native.py` changes every identity. `install/_scaffold/config.py` (protected surface; cited by name): rows and twins. Both module pages and the reference README: languages, host settings, Mac-only. One `### Major changes` line in `CHANGELOG.md`.
7. **Run on the Mac.** The four graph batches and the verifier, by the rule under Shown working.

Doctrine surface: module pages and changelog; no `AGENTS.md` or rule change.

**What the Mac run protects.** Offline builds from tracked files with a fixed compile line the repository cannot change; no toolchain or jar chosen by repository settings; evidence bound to toolchain, harness, driver and shared modules. It does not sandbox: a compiled test or the JVM runs with the user's rights and can read files or use the network, and an absolute `#include "/..."` or Fortran `include` reaches outside the checkout, since the include path limits search, not the source. The nearest sandbox, the deprecated `sandbox-exec`, is not built. The Security Review decides whether these gaps need more.

**Blocks.** A missing toolchain, a framework that cannot report cases, returns to the Maintainer with the cause; the other languages go on.

## Scope check

Plan (d) of the proposal. Differences: one build step for all four languages on (b)'s layer; one harness and report form; one shared case reader, so the copies are not each wholly in their own folder; direct compiler calls, no Make; top-level definitions only; no `collect_only`; `setup` is a small source file; Java reads JSON with Gson, a host-folder jar, so Java has no reader of its own.

## Shown working

- **Independent scientific check (accepted scope).** Each copy's tests use the specification's exact steady series and two-zone slopes and the water balance; the verifier breaks each solver two ways (halved cell width, reversed flow sign) and shows its tests fail.
- Table comparison for all four against the Python copy; native tests pass in each copy; the verifier shows two unrelated guarded files select correctly, a `series` case edit selects only its file and makes it stale, and the revert returns it to current.
- `tests/test_compiled_runners.py` and (b)'s files, each by file; ten files or fewer, otherwise host, list and time to the Maintainer first; compile-and-run batches over ten files ask likewise.
- Prose gates: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`. Not run: Linux and Windows (refused), release certification.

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

## Response to plan review -- Claude (Plan author) -- 2026-12-08

The body above is consolidated against plan (b) as revised at `403e018cd`. Dispositions:

1. Accepted. The Rust claim is gone; `compiled.py` is folded into `build.py`; compile and run call (b)'s `toolchain`, `run_child` and `check_origins`, and `build.py` keeps only the argv table, the compile step and the runner factory. Ordering with plan (c) is stated in the opening paragraph.
2. Accepted. One report form: the harness writes the lines `parse_lines` reads, read at the head, no second format.
3. Accepted, by a simpler route: nothing is copied; only suffix-matched tracked files are passed to the compiler, so resource files never reach the class path. Absolute includes are named as a gap for the Security Review. Planted cases are in step 6.
4. Accepted: `-static-libquadmath` added, checked with `otool -L`, a remaining library hashed into the identity.
5. Accepted: `.h` is a plain file guarded by blob id, confirmed and tested once; the unrecognised suffixes are named.
6. Accepted: step 6 lists the README command changes and the verifier builds one run repository from them.
7. Accepted: `build.py` passes the include path and each README line passes `-I` to the harness folder.
8. Trimmed; still over the 1,000-word target.
9. No action. Java's JSON reader is closed: the Maintainer chose Gson (step 5); the closed-schema reader is dropped.

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
