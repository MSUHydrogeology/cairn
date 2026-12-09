# Make `test_coupling.py` a language-independent report of the test graph

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

Rebuild `dev/tools/test_coupling.py` (and its twin `templates/modules/team-gated/test_coupling.py`) as a report command of the shipped test graph that works for every language the graph reads, not only Python. The report uses the graph's own test list, import links and promise marks. The one answer is the graph's existing `public` set (`core/facts.py`, filled by the Python reader and by `scan.py`); the plan checks it for every language the graph reads, adds only what is missing, and adds missing test-to-code links. A language whose answer or links cannot be read from source reports "private reach not checked" and blocks no other language. Adopters get the command with the default-on test-graph module; the separate `scripts/test_coupling.py` install entry and its twin go. The work starts after the accepted `_test_graph/` to `_test_graph/` rename.

Proposed paths: `dev/tools/_test_graph/languages/<language>/` (additions only where a reader lacks `public` or test links).

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "Should this be a general part of the test_graph?"

> "can it be made language independent?"

> "Yes, this sounds great, and make sure the proposal includes the plan to write them for our language set"

Today `test_coupling.py` is a standalone Python-only tool. It parses Python test files itself, finds project imports, and counts private names (leading underscore) and declaration marks. The graph already lists tests, links each test to the code it imports, and reads promise marks, through readers under `dev/tools/_test_graph/languages/` for c, cpp, fortran, java, javascript, julia, markdown, matlab, python, r and rust (plus a harness folder). So the coupling tool repeats work the graph does, for one language.

## Proposal

1. **Step 1, confirm what the readers supply.** Before any code, read each language's reader and write down, per language, whether it already yields (a) its test files, (b) the project files a test imports, (c) the names a test uses from them, and (d) promise marks. Anything missing is added to that step's list. Nothing later is sized until this table exists.
2. **Step 2, the report command.** `test_coupling.py` keeps its name and its advisory and strict modes, and drops its own Python parsing. It asks the graph for tests, import links and promise marks, and for each test reports private reach and whether a declaration is present, as it does now.
3. **Step 3, check `public` and the test links, per language.** No new `is_private` is added: the graph's `public` set is the answer, and a name a test reaches that is not in it is private. Step 3 checks each reader (c, cpp, fortran, java, javascript, julia, matlab, python, r, rust; markdown is not applicable) and adds `public` only where it is missing, by that language's own rule (for example the `export` list, `pub`, a header, `private`). It also adds test-to-code links where a reader lacks them: `scan.py` leaves `imports` empty for test files. New links can change which tests the graph selects for a changed file, so the step names that effect and checks it against the graph's selection tests. Where a language's links or `public` cannot be read from source, it reports "private reach not checked" and no other language waits for it. **Behaviour change:** the Python reader treats dunder names as public, so Python counts will differ from today's tool for tests that reach dunder names; the step lists the change.
4. **Step 4, report wording.** The report lists each language's result separately, so a reader sees which numbers are counted and which are "not checked". A language with no answer never counts as zero.
5. **Step 5, adopter route.** Coupling becomes a `test_graph.py` command, shipped with the default-on test-graph module. Retire the Python-only code, the separate `scripts/test_coupling.py` install entry (`install/_scaffold/config.py`, `layout_catalog.py`) and its team-gated twin, and update `dev/modules/test-graph.md` and its template twin.

**Fit.** The graph already owns the test list, the import links and the promise marks; this adds one report that reuses the `public` answer. It touches `test_coupling.py`, its twin, the readers, and the module page. It costs one function per language to keep.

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

Measured so far: the reader folders listed above, read at `077f6af03`. Not measured: what each reader already supplies (step 1). After the work: for each language, a small fixture with one private and one public name that a test reaches, and the report must count the private one and not the public one, a check against a fact the code did not compute. Python counts must match today's tool except for the named dunder change. Scoped graph tests run per step; full certification is a separate authorized run. Not run yet: any test, since this is a proposal.

## Signals the change is wrong

A language reader whose private rule marks public names private (or the reverse) in its fixture, or Python counts changing beyond the dunder change.

## Scope delta

**Scope delta**: preserved

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer) -- 2026-12-09

**Tier**: standard, proposal stage (read at `82654b0c0`; I read the files named below and ran no test)

**Verdict: REVISE, small.** The aim is right and the standard tier fits: a plan is wanted, and the test graph is not a high-risk surface (`dev/agent_collaboration.md` > "Review rules"). One premise is wrong in a way that changes the size of step 3, and two things should be stated before the Decision.

1. **The graph already has a per-language "public" answer, so the new `is_private(name)` mostly duplicates it.** `dev/tools/_test_graph/core/facts.py` lines 20-22 define `public` as the names, among a file's definitions and bound imports, "that the language treats as public (the rest are private)". The Python reader fills it (`dev/tools/_test_graph/languages/python/reader.py` line 760, from `_is_public` at line 461) and the shared reader for the other languages fills it from each definition's `public` flag (`dev/tools/_test_graph/languages/scan.py` lines 150 and 266). The proposal says each reader "adds one optional answer", which reads as new work in eight readers. Please recast step 3 as: use `public` as the one answer, check it per language against the rules the proposal lists, and add only what is missing. That keeps one answer, not two that can disagree (`dev/rules/conventions.md` reuse rule applies).
2. **Python counts may change, and the proposal's own signal would catch it.** Today's tool counts a leading underscore as private. The reader's `_is_public` exempts dunder names such as `__init__` (line 456). If the report switches to `public`, a test reaching a dunder name moves from "private" to "public". Say which behaviour is kept, and either keep today's counts or record the change as intended.
3. **Step 1 is already partly answered, and it decides whether the scope holds.** For the non-Python readers, `scan.py` (lines 267 and 275-276) returns empty `imports` and empty `rawModules` and `imported` for a test file; only `names` is filled. So for those languages "the names a test uses from project files" is not supplied today. The proposal allows for this ("anything missing is added"), but then the Decision accepts a plan for eight languages with the size unknown. Please state what happens if step 1 finds a language cannot link test to code: it should land as "private reach not checked" for that language, not stall the other seven. Step 3 already allows this; make it explicit for linking too.
4. **Adopter reach is unstated.** The twin ships to adopters as `scripts/test_coupling.py` (`install/_scaffold/layout_catalog.py` line 100). Say whether an adopter has the graph package at the path the new tool would import from, or the tool is to run only where the module is installed.

**Checked and fine**: the Maintainer's three quoted words match the proposal's scope (language independent, part of the graph, a plan covering the language set); the reader folder list matches the tree (c, cpp, fortran, java, javascript, julia, markdown, matlab, python, r, rust, harness); the "after the rename" order is stated and the rename Decision exists; the per-language fixture check (one private, one public name) tests against a fact the code did not compute; Scope delta `preserved` is accurate.

**Not checked**: whether each language's private rule listed in step 3 is decidable from what its reader parses (that is step 1's job); any test; the template twin's differences, if any, from `dev/tools/test_coupling.py` beyond the equal line count (328 each).

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the coupling proposal as written and revised"

