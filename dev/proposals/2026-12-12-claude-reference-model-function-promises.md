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

**What I measured at `ab51579fe`.** Counts come from each reader's `summarize` and from parsing the test headers.
- Every non-Python source file with functions has one top-of-file block and no function block; the C and C++ headers have none. Python has function blocks on `solve` and `write_svg` and one top-of-file block, in `__main__.py`. MATLAB's blocks look like function help. Its reader stores the main function's help as the file's block (`matlab/reader.py` gives the entry function no promises), so no caller spread happens.
- The table scanner gives every definition `promises=None` (`scan.py`, `table_parser`). No function block is read in those eight languages.
- Several readers have no function definitions. The C++ reader sees `src/groundwater.cpp` as one definition, the namespace `gw`. The Java reader sees one class per file. The Julia and Fortran readers name module members but charge every edit to the module.
- The nine non-Python copies have 45 test files with 161 whole-file guards on code files. The six Python test files have 7 function guards and 6 whole-file guards (four `reference-model/python/tests/support.py`, `__main__.py` and `benchmarks/benchmark.py`).

**Probes.** Each probe was a throwaway Git repository in scratch, holding one copy and the graph at `ab51579fe`. In each, `test_steady`'s whole-file solver guard became `<file>::solve`. Then one commit made the edit in the table and `select HEAD~1 HEAD` ran. No test ran, and nothing went into Cairn.

| Language | Edit | `test_steady` selected? |
|---|---|---|
| C (`gw_solve`) | sign flip inside `gw_solve` | yes |
| C++, Java | sign flip inside `solve` | **no**; for C++, `coverage` lists the guard only as an advisory `unresolved-guard` |
| Julia, Fortran | edit to an unrelated function (`escape`, `itoa`) | yes, so the guard acts as a whole-file guard |
| C | change to a new `// Promises:` block above `gw_solve` | **no**; the four tests guarding the file whole were selected, and I did not trace why |

A function guard in C++ or Java therefore misses edits without warning.

## Proposal

### Plan 1: the readers

1. **Function promise blocks in the table languages.** The scanner reads the comment block directly above a definition with the existing `sections` parser. Attributes and annotations may sit between that comment and the definition. The block becomes the definition's `name#promises` unit, which the core already handles. Each table row names the comment forms it accepts:

   | Language | Forms read |
   |---|---|
   | C, C++ | `//` lines or a `/** */` block, on the definition in the `.c`/`.cpp` file (headers stay plain files) |
   | Java, JavaScript | `//` lines or a Javadoc/JSDoc `/** */` block |
   | Rust | `///` or `//` lines |
   | R | `#'` or `#` lines |
   | Julia | `#` lines or the docstring directly above |
   | Fortran | `!` lines, including `!>` |

   A comment that is also the file's header stays the file's block. A promise edit still changes no code digest.
2. **Functions inside containers.** One shared scanner mechanism gives each function or method inside a container its own definition and lines. Each row names its containers: C++ namespace and class, Java class, Julia module, Fortran module (`contains`), Rust `impl`, and JavaScript class. The container keeps the lines outside its members. A member's name is `Container.member`, so a guard can write the qualified name or the last part, as MATLAB guards do today. A guard on a method also covers its class's own lines, as in MATLAB. Java overloads share one name, so one guard covers all of them. Visibility follows each language's existing rule: `public`, `export`, `pub`, a Fortran `public` statement, a C or C++ `static` or anonymous namespace, and R's leading dot.
3. **MATLAB main functions.** A function file's main function holds its help block as `name#promises`. A script or class file keeps the file block.
4. **Saved facts and words.** Raise `FACTS_FORMAT`, since the readers store different facts for unchanged files. Update the module page's language sections ("Definitions count at the top level…") and their twins. Refresh the lock rows.
5. **Tests.** Extend the existing per-language `READERS` rows in `tests/test_native_runners.py`. Each row gains a function block and a method inside a container. Rows whose edit owner was the container now name the member. Add one MATLAB case for the main function's block to `tests/test_test_graph_matlab_reader.py`. No new test file.

### Plan 2: the reference model

6. **Promises.** In every copy, each public function, and each program's entry function, carries its own block in its language's form. The block states its inputs, outcome and promised refusals. Today's top-of-file text moves onto the functions that keep each promise. A top-of-file block stays only in a file with no functions (`javascript/src/cli.js`). Python's `__main__.py` moves its block onto its entry function, renamed `main`. Private helpers carry no block, per the testing rule's outward level. Where a language marks privacy by name, helpers are renamed so the reader sees them as private (R's leading dot, for example).
7. **Guards.** Each test guards the functions its cases call, directly or through its own support file. It keeps its case-file guards and the support-file and program guards Python keeps. The whole-file reasons use the form the testing rule has when the plan runs (the direct-use labels, if that plan's step 2 has landed).
8. **Order.** Plan 1 starts after the promise graph plan is archived, since both edit `languages/__init__.py`. Plan 2 starts after Plan 1 is archived.

## Rationale

The Maintainer asked for "All languages, properly done", and the module page's parity rule says a feature one language has, every row has. Without Plan 1, the model could only show function guards that silently select nothing (C++, Java), or that act as file guards (Julia, Fortran), and promise blocks the graph ignores. Adopters would copy that. Idiomatic code in these languages lives in namespaces, classes and modules, and documents functions with doc comments. So the readers should meet that code rather than have the model avoid it.

## Alternatives considered

- **Restructure the model's code instead.** For example, drop the C++ namespace and use free functions. Java and Julia cannot avoid classes and modules, and adopters' code would not match.
- **Containers only where the model needs them** (C++, Java, Julia, Fortran). This is cheaper, but JavaScript classes and Rust `impl` methods would still belong to their container, against the parity rule.
- **Plain line comments only.** This makes the reader simpler. But Javadoc, `///`, roxygen and Julia docstrings, which adopters already write, would go unread.
- **Promises on every function, private helpers included**, as the board row's wording could mean. The testing rule's outward level keeps internal checks out of `Promises:`, and `coverage` reports private symbols with promises.
- **Do nothing.** The model keeps teaching whole-file guards and top-of-file blocks.

## Documentation / doctrine surface

`dev/modules/test-graph.md` and its shipped twin (descriptive). `dev/rules/testing.md` already states the target ("elsewhere promises live on the functions"), so it is unchanged. No `AGENTS.md` change. The reference model's READMEs carry no promise or guard text.

## Evidence / verification plan

- **Plan 1.** Run the extended reader rows and the MATLAB case through the graph. Repeat the probes above for all eight table languages, plus MATLAB, against the new readers:
  - a function guard is selected for an edit inside its function and not for an edit inside another function;
  - a function block change selects that function's guards and its direct callers' guards.
- **Plan 2.** Check that no source file with functions keeps a top-of-file block. Check that every non-Python test guards at least one function. Run `select` on throwaway commits for each copy: a solver edit selects the solver's guards, and a private-helper edit selects none. Then run `tests/verify_reference_graph.py` for all ten languages on the Mac. Its fault edits sit inside the solver functions and must still fail the affected test, and each copy's tests must pass through the graph.
- Neither plan needs a scientific cross-check of its own. The solvers' numbers do not change, and the verify script's table comparison and fault edits cover that.

I did not run any reference test, the verify script or `coverage` on the model beyond the C++ probe. I also did not check how a Rust `impl` or a JavaScript class is read today.

## Signals the change is wrong

- A function guard in any language misses an edit inside its function, or is selected for an edit elsewhere in the file.
- A promise block change reaches neither the function's own guards nor its callers' guards.
- A fault edit in `verify_reference_graph.py` no longer fails its test.
- An adopter project's saved facts or results go wrong after the format raise, instead of being rebuilt.

## Scope delta

None.
