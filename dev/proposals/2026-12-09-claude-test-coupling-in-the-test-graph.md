# Make `test_coupling.py` a language-independent report of the test graph

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

Rebuild `dev/tools/test_coupling.py` (and its twin `templates/modules/team-gated/test_coupling.py`) as a report command of the shipped test graph that works for every language the graph reads, not only Python. The report uses the graph's own test list, import links and promise marks. Each language reader adds one optional answer, "is this name private?", and the plan writes that answer for every language the graph has a reader for. A language without an answer reports "private reach not checked". The work starts after the accepted `_graph/` to `_test_graph/` rename.

Proposed paths: `dev/tools/_test_graph/languages/<language>/` (one private-name answer per reader).

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "Should this be a general part of the test_graph?"

> "can it be made language independent?"

> "Yes, this sounds great, and make sure the proposal includes the plan to write them for our language set"

Today `test_coupling.py` is a standalone Python-only tool. It parses Python test files itself, finds project imports, and counts private names (leading underscore) and declaration marks. The graph already lists tests, links each test to the code it imports, and reads promise marks, through readers under `dev/tools/_graph/languages/` for c, cpp, fortran, java, javascript, julia, markdown, matlab, python, r and rust (plus a harness folder). So the coupling tool repeats work the graph does, for one language.

## Proposal

1. **Step 1, confirm what the readers supply.** Before any code, read each language's reader and write down, per language, whether it already yields (a) its test files, (b) the project files a test imports, (c) the names a test uses from them, and (d) promise marks. Anything missing is added to that step's list. Nothing later is sized until this table exists.
2. **Step 2, the report command.** `test_coupling.py` keeps its name and its advisory and strict modes, and drops its own Python parsing. It asks the graph for tests, import links and promise marks, and for each test reports private reach and whether a declaration is present, as it does now.
3. **Step 3, one optional answer per reader.** A reader may supply `is_private(name)`. The plan implements it for each language the graph reads: Python (leading underscore), JavaScript (leading underscore or `#` field, and names an index file does not export), Java and Rust (non-public items, by modifier), C and C++ (names not declared in a header, by the project's own header convention), Fortran (`private` attribute), Julia (leading underscore or a name not exported), R (leading dot or a name not exported), MATLAB (functions in a `private/` folder or marked local). Markdown has no code names, so it is marked not applicable. Where a language's rule cannot be decided from the files the reader already parses, the reader says so instead of guessing, and that language reports "private reach not checked" until a later change adds its answer.
4. **Step 4, report wording.** The report lists each language's result separately, so a reader sees which numbers are counted and which are "not checked". A language with no answer never counts as zero.
5. **Step 5, retire the Python-only code** in both twins, and update `dev/modules/test-graph.md` and its template twin.

**Fit.** The graph already owns the test list, the import links and the promise marks; this adds one report and one optional per-language question. It touches `test_coupling.py`, its twin, the readers, and the module page. It costs one function per language to keep.

**What could go wrong.** A wrong "private" answer misleads in both directions. The plan keeps each rule narrow and says "not checked" when it cannot decide.

## Rationale

The Maintainer asked for it. One report that works from the graph's own facts replaces a Python-only parser, and the languages Cairn supports get the same advice.

## Alternatives considered

* Do nothing: coupling stays Python-only and repeats the graph's parsing.
* Keep a standalone tool and add parsers for each language: it duplicates the readers' work in a second place.
* Python plus a "not checked" line for every other language: smaller, but leaves out the languages the Maintainer asked the plan to cover.

## Documentation / doctrine surface

Descriptive layer: `dev/modules/test-graph.md` and its template twin gain the report and the optional answer. No `docs/methodology/` change and no rule weakened. The shipped code changes (twin pair plus readers).

## Evidence / verification plan

Measured so far: the reader folders listed above, read at `077f6af03`. Not measured: what each reader already supplies (step 1). After the work: for each language, a small fixture with one private and one public name that a test reaches, and the report must count the private one and not the public one, a check against a fact the code did not compute. The existing coupling test fixtures for Python must still give the same counts. Scoped graph tests run per step; full certification is a separate authorized run. Not run yet: any test, since this is a proposal.

## Signals the change is wrong

A language reader whose private rule marks public names private (or the reverse) in its fixture, or Python counts changing from today's for the same tree.

## Scope delta

**Scope delta**: preserved
