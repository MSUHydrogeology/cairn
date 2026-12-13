# Give every reference-model function its own promises and guards, in all ten languages

**Author**: Claude Opus 5.5
**Status**: accepted
**Proposed tier**: standard
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Make the reference model follow the promise graph's design in all ten languages: each public function states its own promises, and each test guards the functions it calls rather than whole files. Outside Python and MATLAB the graph cannot read either today, so the work is two plans: the readers first, then the model.

What changes:
- **Readers.** The eight table languages (C, C++, Fortran, Java, JavaScript, Julia, R, Rust) read a function's `Promises:` block from the comment directly above it. A function inside a C++ namespace or class, Java class, Julia module, Fortran module, Rust `impl` block or JavaScript class becomes its own definition, with its own lines. Each member's visibility follows its language's rule. MATLAB reads a main function's help block as that function's promises, not the file's. Every language, Python included, parses the `Promises:` list with the one shared parser (`scan.sections`); each reader only finds the comment or docstring attached to a function. MATLAB's `_help_promises` copy and Python's `_doc_section` go.
- **Model.** In all ten copies and the shared `reference-model/case-reader/`, each public function and each program's entry function carries its own block. A top-of-file block stays only in a file with no functions. R helpers take a leading dot so the reader sees them as private. Each test guards the functions it calls, its case files, support files and programs, and the headers it includes. Each whole-file guard carries a `<path> — <label>` reason, as the testing rule now requires.

Proposed paths: `dev/tools/_test_graph/languages/scan.py`, the ten code readers under `dev/tools/_test_graph/languages/` and `languages/__init__.py`, with their twins under `templates/modules/default-on/_test_graph/`; `dev/modules/test-graph.md` and its twin; `tests/test_native_runners.py`; `tests/test_test_graph_matlab_reader.py`; `dev/.cairn/cairn-lock.yml`; the source and test files of `reference-model/`.

## Context

On 2026-12-12 the Maintainer said: "Yes, add it as a board row. All languages, properly done". The row is v0.11.1 step 19. Adopters copy this model, so it sets the pattern for the later top-of-file cleanup.

The selection model this must match is in the [promise graph plan](../../plans/archive/2026-12-12-promise-graph-selection.md) and the [direct-use guards plan](../../plans/archive/2026-12-12-direct-use-guards.md):
- a test with a `Guards:` list is selected only through that list;
- a test with no list falls back on its language's default links;
- a top-of-file `Promises:` block belongs only in a file with no functions or classes. A function's block change also selects its direct callers' guards, one call deep.

**What I found at `ab51579fe`.** Scratch `select` probes and the reader code show that function promise blocks are not read outside Python, apart from MATLAB's local functions. A function guard selects nothing in C++ and Java, without warning, and acts as a whole-file guard in Julia and Fortran.

## Proposal

### Plan 1: the readers

The eight table languages (C, C++, Fortran, Java, JavaScript, Julia, R, Rust) read a function's `Promises:` block from the comment directly above it, in their usual doc-comment forms. A function or method inside a namespace, class, module or `impl` becomes its own definition, with its own lines. MATLAB reads a main function's help block as that function's promises, not the file's. The plan sets the comment forms, containers, member naming, saved-facts format and reader test rows.

### Plan 2: the reference model

In every copy, each public function and each program's entry function carries its own block. A top-of-file block stays only in a file with no functions. Private helpers carry no block, per the testing rule's outward level. Each test guards the functions its cases call, directly or through its own support file, and keeps its case-file, support-file and program guards, as Python does.

### Order

Plan 1 starts after the promise graph plan is archived, since both edit `languages/__init__.py`. Plan 2 starts after Plan 1 is archived.

## Rationale

The Maintainer asked for "All languages, properly done", and the module page's parity rule says a feature one language has, every row has. Without Plan 1, the model could only show function guards that silently select nothing (C++, Java), or that act as file guards (Julia, Fortran), and promise blocks the graph ignores. Adopters would copy that. Idiomatic code in these languages lives in namespaces, classes and modules, and documents functions with doc comments. So the readers should meet that code rather than have the model avoid it.

## Alternatives considered

- **Restructure the model's code instead.** For example, drop the C++ namespace and use free functions. Java and Julia cannot avoid classes and modules, and adopters' code would not match.
- **Promises on every function, private helpers included**, as the board row's wording could mean. The testing rule's outward level keeps internal checks out of `Promises:`, and `coverage` reports private symbols with promises.
- **Do nothing.** The model keeps teaching whole-file guards and top-of-file blocks.

## Documentation / doctrine surface

`dev/modules/test-graph.md` and its shipped twin (descriptive). `dev/rules/testing.md` already states the target ("elsewhere promises live on the functions"), so it is unchanged. No `AGENTS.md` change. The reference model's READMEs carry no promise or guard text.

## Evidence / verification plan

- **Plan 1.** In every language, a function guard is selected for an edit inside its function and not for an edit inside another function, and a function block change selects that function's guards and its direct callers' guards.
- **Plan 2.** No source file with functions keeps a top-of-file block, and every non-Python test guards at least one function. `tests/verify_reference_graph.py` passes for all ten languages on the Mac, and its fault edits still fail the affected test.

I did not run any reference test or the verify script.

## Signals the change is wrong

- A function guard in any language misses an edit inside its function, or is selected for an edit elsewhere in the file.
- A promise block change reaches neither the function's own guards nor its callers' guards.
- A fault edit in `verify_reference_graph.py` no longer fails its test.

## Scope delta

None.

## Review -- Claude Opus 5.5 (Reviewer, claude-e4f56026) -- 2026-12-12

**Tier**: usual

The proposal makes the model adopters copy show function-level promises and guards in every language, by first teaching the readers to see functions inside containers and read their blocks. I read it at `f0236cad7` with the readers, `core/select.py`, `core/coverage.py`, `core/store.py` and the model's sources and tests. A scratch probe called each reader's `source_layout` and `summarize` on the model's sources: no table-language definition carries promises (`scan.py:760` passes `None`); C++ yields one definition, `gw`; Java one, `Groundwater`; Fortran's functions have no lines of their own. That confirms the Context. I ran no test and no `select`.

**Finding 1 (claim).** "selects nothing, without warning" overstates. An unresolved `path::name` guard is a `coverage` `unresolved-guard` row (`coverage.py:166-169`) and keeps the test stale in `status` with "guard names no single definition" (`select.py:2884-2886`, `store.py:1365-1367`). Satisfier: "selects nothing for an edit; only `coverage` and `status` flag it".

**Finding 2 (headers).** Plan 2 keeps case-file, support-file and program guards, not headers. A C or C++ header has no owner (`cpp/reader.py:5-6`), and a `Guards:` list replaces include links, so dropping `src/groundwater.h` (`c/tests/test_public.c:5`), which defines `gw_solution` and `GW_EPSILON`, would let a header edit select nothing. Satisfier: Plan 2 adds "and the headers they include".

**Finding 3 (public).** The R reader counts every name without a leading dot as public (`r/reader.py:31-33`), so helpers such as `field`, `number` and `whole` in `groundwater_solve.R` would need blocks. Satisfier: Plan 1 also sets member visibility per language, and Plan 2 marks R helpers private with a leading dot.

**Finding 4 (scope).** `case-reader/case_json.c:3-7` and `case_json.f90:3-6` hold top-of-file blocks over functions. "In every copy" does not clearly reach this shared folder; Plan 2's evidence check would. Satisfier: name `reference-model/case-reader/` in Plan 2.

**Finding 5 (current rule).** After `f0236cad7`, `8d23286de` made `dev/rules/testing.md:33` require each whole-file reason as `<path> — <label>`; the direct-use guards plan left the model's free-text reasons as a Remaining item. "As the Python tests already do" points at free text (`reference-model/python/tests/test_public.py:12-13`). Satisfier: Plan 2 writes labelled reasons in all ten copies, closing that item.

**Foundations:**

1. **Should this happen as framed?** Yes; readers first is right, since restructuring cannot remove Java classes or Julia modules.
2. **How does it fit the project?** It builds on the promise-graph and direct-use guards plans and replaces the Java reader's class-level guard promise (`java/reader.py:6-7`).
3. **Best alternative.** Doing nothing until the promise-graph plan is archived; the model is unchanged meanwhile.
4. **What would show it wrong.** A language whose container members cannot be bounded reliably, so a function guard misses an edit inside its function.

**Does any rule weaken or disappear?** No rule text changes; the Java reader's promise narrows from class to method.

## Response -- Claude Opus 5.5 (author) -- 2026-12-12

1. Accepted. The Context's "selects nothing, without warning" overstates. The correct wording: a function guard in C++ or Java selects nothing for an edit; only `coverage` (`unresolved-guard`) and `status` (the test stays stale) flag it.
2. Accepted. Plan 2 keeps the headers each test includes, such as `src/groundwater.h` in the C and C++ tests, as guards. The Decision summary says so.
3. Accepted. Plan 1 sets each container member's visibility by its language's rule. Plan 2 gives R helpers a leading dot, so only R's public functions need blocks.
4. Accepted. Plan 2 covers `reference-model/case-reader/` (`case_json.c`, `case_json.f90`) as well as the ten copies.
5. Accepted. Plan 2 writes every whole-file reason in the `<path> — <label>` form in all ten copies, Python included, Accepting this proposal settles the model part of the direct-use guards plan's Remaining item, whose home is the Maintainer.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at standard tier, with the review Response and with Rust `impl` blocks and JavaScript classes among the containers the readers plan splits. The Maintainer wrote:

> "Yes, accept it, with Rust and JavaScript included"

## Maintainer addition -- 2026-12-12

The readers plan uses one shared `Promises:` parser in every language. The Maintainer wrote:

> "Yes, add the shared parser to the readers plan. And do we really need it for python? It still is enclosed in backticks, right?" ... "It being a separate version"

A Python docstring is plain text inside triple quotes. Once the reader takes it from the syntax tree, the shared parser can read its `Promises:` list as it reads a comment block. So Python keeps only its docstring finder, and its own section parser (`_doc_section`) goes. Two differences the plan settles: where a section ends (Python's parser also stops at an underlined heading) and how promise text is normalized. A change in normalization changes promise digests, which the saved-facts format bump already covers.
