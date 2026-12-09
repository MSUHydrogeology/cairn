# The test graph trusts what the project trusts, and records exactly what it used

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

## Decision summary

Let a project name its own build (CMake, Make or a script) and its own compilers in its `[tool.test_graph]` table, run the build in the graph's private checkout, and record every compiler and input actually used; drop the graph's refusals that guard against nothing outside the project's own trust, and keep the ones that guard the user's credentials, other users' data and publishing.

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "I assume that a project would provide specific instructions on how they want things built? it shouldn't ignore project settings."

> "But if the project trusts CMake or Make to build their files, then so does Cairn."

> "It doesn't make sense to have a trust threshold more strict thatn the project itself"

> "A compiler is like a python environment--if one changes then we need a canary, right?"

> "Yes, write the proposal"

Today the compiled-language graph ignores the project's build. `dev/tools/_graph/languages/build.py` finds compilers from host settings only (`CAIRN_CC` and its siblings), compiles each test file with a fixed command line and refuses any compiler input it cannot place. The R runner accepts packages only from R's own library. A project that already builds with CMake cannot use the graph as it builds. Read at `2fd813a88`; no run.

## Proposal

**Principle.** The shipped graph runs what the project runs and records exactly what it used. Where the record cannot be exact, the result says so instead of the run being refused. The graph keeps only refusals that protect something outside the project's own trust: the user's credentials, other users' data, publishing.

**1. A project names its build.** In `[tool.test_graph]`, a compiled language may name a build (a CMake configure-and-build, a `make` target, or a script) and its compilers. The graph runs it in its private checkout, into a fresh build folder outside the checkout, with the same bounded children and environment (`native.child_env`) it uses now. The build is project code run with the user's rights, as pytest already is.

**2. What is recorded.**
- **Runner fingerprint:** the path, version and SHA-256 of each compiler and linker actually used. A change needs a canary first, as a Python environment change does today.
- **Result keys:** the build files (`CMakeLists.txt`, `Makefile`, the script) and the `[tool.test_graph]` build settings are inputs. A change reruns the tests that depend on them.
- **Compiler inputs:** every file the compiler read (its dependency list). A tracked input is checked against the commit. An untracked or outside-the-checkout input, and any download the build made, is named in the result and not refused.

**3. Inventory of today's refusals.** Mark = my proposal; the Security Review rules on each row.

| Refusal | Where | Mark |
|---|---|---|
| Compilers from host settings only | `build.py` `_compiler`, `_TOOL_HOSTS` | **Drop** as the only source; the project table names them, a host setting may still override. Hashes stay recorded. |
| Program inside the checkout refused | `native.toolchain` | **Drop**; a tracked program is project code. Record its hash. |
| JDK/JUnit/Gson jars from host settings, never fetched | `build.py` `_jdk`, `_jar` | **Drop** host-only; a fetch is named in the result. |
| Compiler input outside checkout/harness/toolchain refused | `build.py` `check_inputs` | **Drop** the refusal, **keep** the check as the recorded list. |
| Tracked `.mod`, `.smod`, `.gch`, `.pch` refused | `build.py` `Row.forbidden` | **Drop**; they are inputs, so they are recorded. |
| R: packages only from R's own library | `r/runner.py` `check_loaded` | **Drop**; a library the project names is accepted. Record each loaded package's version and checksum. |
| R: loaded set must equal `packages.csv` | `r/runner.py` | **Change** to record-only; a difference is named in the result. |
| R: tracked `.Rprofile`/`.Renviron`/`Makevars`, test-folder `helper*`/`setup*` refused | `r/runner.py` | **Drop** the tracked-file refusals (project code). **Keep** `--vanilla` and no user library, which keep the user's own `~/.Rprofile` and `~/.Renviron` (credentials) out. |
| Mac only; release collection refused | `native.refuse_host`, `refuse_collect` | **Keep**; neither is a trust refusal (a platform limit; collection is a separate surface). |
| Child environment stripped, working folder outside checkout, time and output bounds | `native.child_env`, `run_child` | **Keep**; protects the user's credentials and the host. |
| Report origin and commit checks; no pass for an unlisted case | `native.validate_report`, `finish` | **Keep**; this is what makes the record exact. |

**What could go wrong.** A hostile project could now name a hostile compiler. It could equally name a hostile test, which the graph already runs with the user's rights; the new surface adds no reach. The kept refusals (environment, credentials, publishing) are what bound it. Cost to keep: fewer refusal paths to maintain, one config schema to document.

## Relation to plan (h)

Plan (h) (`dev/plans/2026-12-09-reference-model-shared-build.md`, in plan review) step 3 changes the R runner to accept one host-set library beside R's own, with `packages.csv` still deciding what may load. That is a narrower version of the R rows above. My recommendation: let (h) go first unchanged, because it unblocks the reference model. This proposal then replaces the host setting with the project's table key and turns the `packages.csv` equality into a recorded difference. Both edit `r/runner.py`, so the claims are taken in that order. The reference model's build engine stays specific to the reference model; the two do not share code.

## Rationale

A threshold stricter than the project's own gives no protection (the project already runs its build) and costs real use: projects cannot use the graph as built. Recording exactly what ran protects the result's meaning, which is the graph's job.

## Alternatives considered

- **Do nothing.** Compiled projects keep the fixed command lines; each new build system needs graph code.
- **Keep host-only compilers, add the project's build.** Two sources of truth for what ran; stricter than the project.
- **Refuse unrecorded inputs.** Exact, but turns a recordable fact into a failed run.

## Documentation / doctrine surface

Graph module page and `build.py`, `native.py` and `r/runner.py` promise blocks (exact replacement); `templates/` twin of any shipped file; the `[tool.test_graph]` schema reference. This is protected-surface work: the Security Review rules on the inventory. `AGENTS.md` is unchanged. Doc tier: descriptive layer and tool promise blocks.

## Evidence / verification plan

Not measured yet. Plan: tests with no toolchain and no network, using a stub compiler:
- a project-named compiler is hashed into the fingerprint and a swap changes it;
- a build-file change changes the dependent result keys and no others;
- an untracked input is named in the result, not refused;
- the kept refusals still fire (environment stripped, user `~/.Renviron` not read).

One check against a value the code did not compute: a two-compiler build whose known stub version strings must appear in the fingerprint, which would catch a wrong or swapped compiler recorded as the first. Not run: no real CMake or Make run until the plan.

## Signals the change is wrong

A result whose record omits a file or compiler that ran; a change to a build file that reruns nothing; a kept refusal found to be reachable from project config.

## Scope delta

**Scope delta**: preserved (new proposal).
