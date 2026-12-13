# Give every reference-model function its own promises and guards, in all ten languages

**Author**: Claude Opus 5.5
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Make the reference model follow the promise graph's design in all ten languages: each public function states its own promises, and each test guards the functions it calls rather than whole files. Outside Python and MATLAB the graph cannot read either today, so the work is two plans: the readers first, then the model.

What changes:
- **Readers.** The eight table languages (C, C++, Fortran, Java, JavaScript, Julia, R, Rust) read a function's `Promises:` block from the comment directly above it. A function inside a C++ namespace, Java class, Julia module or Fortran module becomes its own definition, with its own lines. MATLAB reads a main function's help block as that function's promises, not the file's.
- **Model.** Each public function and each program's entry function carries its own block. A top-of-file block stays only in a file with no functions. Each test guards functions, case files and support files, as the Python tests already do.

Proposed paths: `dev/tools/_test_graph/languages/scan.py`, the nine code readers under `dev/tools/_test_graph/languages/` (all but Python) and `languages/__init__.py`, with their twins under `templates/modules/default-on/_test_graph/`; `dev/modules/test-graph.md` and its twin; `tests/test_native_runners.py`; `tests/test_test_graph_matlab_reader.py`; `dev/.cairn/cairn-lock.yml`; the source and test files of `reference-model/`.

## Context

On 2026-12-12 the Maintainer said: "Yes, add it as a board row. All languages, properly done". The row is v0.11.1 step 19. Adopters copy this model, so it sets the pattern for the later top-of-file cleanup.

The selection model this must match is in the [promise graph plan](../plans/2026-12-12-promise-graph-selection.md) and the [direct-use guards plan](../plans/2026-12-12-direct-use-guards.md):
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
