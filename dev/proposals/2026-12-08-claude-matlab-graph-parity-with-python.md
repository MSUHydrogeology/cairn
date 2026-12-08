# MATLAB test graph at parity with Python

**Author**: Claude Opus 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md` (test tooling is not a high-risk surface; no reader executes project code)

## Decision summary

Make the test graph select MATLAB tests the way it selects Python tests, and make that parity a standing requirement for every language plugin. Three changes, built in order, answer issue #116: an edit to comments or blank lines in a `.m` file changes no key; a `% Guards:` line can name one method or local function (`path/File.m::name`); and an edit to a private method or local function selects only the tests of the public definitions that reach it. The plugin interface gains one reader for a file's code and its definitions, so each later language plugin supplies the same thing.

## Context

Issue #116 comes from the LHM adopter, the MATLAB plugin's first user: about 200 MATLAB files carry `% Promises:` blocks, and `% Guards:` lines are next. The issue asks for balance: a small change should rerun a small set of tests, in MATLAB as in Python.

What exists today, read at `08827ad44`:

- **Python.** A comment-only or blank-line-only edit to a Python file changes no result key (`dev/rules/testing.md:11`). `_stable_hash` in `test_graph.py` hashes a `.py` file without comments and blank lines; the owner and test hashes (`_owner_hash`, `_test_hash`) do the same. A guard can name a function (`path::name`), keyed by that function's own lines. A changed private definition selects the tests of the public definitions that reach it (`_reaching_publics`).
- **MATLAB.** `_stable_hash` returns the Git blob id for every non-`.py` file, so `_add_plugin_keys` keys `plugin:test:` and `plugin:file:` on the whole file, comments included. `matlab_declarations` in `test_graph_plugins.py` accepts only exact file paths in `Guards:` and `Calls:`. Plugin selection is key-based (`_edited_owner_tests`): a test reruns when one of its `plugin:` entries changes.

So a typo fix in a MATLAB help block reruns every test that guards the file, and a test of one class method reruns when any method changes.

**Maintainer direction (2026-12-08, in answer to the scope question):** "this is going to need to be a common element for each language we implement: it needs parity with what we've built in Python, not necessarily default behavior in that language's testing framework. The promise-based test-graph is designed as it is for a reason, and deviations from this can lose much of its value."

## Proposal

**1. The parity requirement.** Add to the module page (`dev/modules/test-graph.md`, both copies) and to the plugin registry's promise block: "Every language plugin selects tests as the Python graph does: an edit to comments or blank lines changes no key while an edit to a declaration does; a guard can name one definition; and a changed private definition selects the tests of the public definitions that reach it. A language's own test-framework conventions do not change this." The accepted eight-language reference-model proposal builds its plugins on this interface, so each of its plans supplies the reader below for its language.

**2. One reader per plugin.** `Plugin` in `test_graph_plugins.py` gains `units`: a function from a file's bytes to its comment-free code and its definitions, or a refusal. Each definition has a name, whether it is public, its comment-free text, the names it uses, and its own declarations. The graph uses `units` where it now uses the blob. A file the reader refuses keeps its blob key, as a Python file that does not parse does today.

**3. The MATLAB reader** (new `test_graph_matlab_source.py`, pure Python, no MATLAB, the existing 2 MiB limit).

- *Comments.* Remove `%` line comments, `%{ … %}` block comments, and the rest of a line after a `...` continuation. A `%` inside a char or string literal is code. A `'` after an identifier, a closing bracket or another `'` is a transpose, not a quote. Blank lines go. An unterminated literal or block refuses the file.
- *Definitions.* A function file's first function is public; its local functions are private, and a nested function belongs to the function around it. In a `classdef` file each method is a definition, public unless its `methods` block says `Access = private`; local functions after the class are private. The class header and its `properties`, `events` and `enumeration` blocks form the file's shared part. A script file is one unit.
- *Declarations stay in the key.* The file's `Promises:`, `Guards:` and `Calls:` and each definition's own help-block `Promises:` are hashed with the code, so editing a promise or a guard still selects what it selects today.

**4. Keys.**

- `plugin:test:` hashes the test's comment-free code and its declarations.
- A whole-file guard on a function file hashes the main function, every local function it reaches, and the file's declarations. A local nothing reaches changes no key. On a `classdef` or script file it hashes all the code and declarations.
- A guard on one definition, `plugin:body:path::name`, hashes that definition, every private definition of the same file it reaches by name, and, in a class, the shared part. So a changed private method reruns the tests of the public methods that reach it, and a changed `properties` block reruns every guard of the file.
- `plugin:promise:` for `Calls:` is unchanged.

**5. Guard syntax.** `matlab_declarations` accepts `path/File.m::name`, where `name` is a MATLAB identifier or a property accessor such as `get.Depth`. A name the reader does not find falls back to the whole-file key and appears in `coverage` as an unresolved guard, as in Python. `Calls:` stays file-level.

**6. Records and the issue.** `dev/rules/testing.md:11` names Python and MATLAB. The module page's MATLAB section shows a method guard. The fixing commit closes #116.

**What it touches.** `test_graph_plugins.py`, the new reader, and `_stable_hash`, `_add_plugin_keys` and the plugin guard index in `test_graph.py`, each with its installed twin under `templates/modules/default-on/`; the module page and its twin; `testing.md`. Python keys do not change.

**Cost and risk.** About 250 lines of reader, 60 in the graph and 150 of tests. MATLAB keys change once, so an adopter's saved MATLAB results go stale once and rerun; LHM has no method guards yet, so that run is small. The risk is a reader that strips code it should keep (a `'` misread), which would hide an edit. The tests below plant each such case.

## Rationale

Parity keeps the graph's value: a test reruns when what it relies on changes, and not otherwise, whatever the language. Doing all three now, while LHM is the only MATLAB user, costs one rerun instead of one per change.

## Alternatives considered

- **Item 1 only.** Removes the commonest reruns but leaves classes keyed whole; the Maintainer chose all three.
- **Use MATLAB's own parser.** Needs a MATLAB runtime to select tests, which `select` does not have today, and differs across hosts.
- **Follow each framework's default.** The Maintainer ruled this out above.

## Documentation / doctrine surface

Developer layer: `dev/modules/test-graph.md`, `dev/rules/testing.md`. Shipped: the module page and tool twins under `templates/`. No `AGENTS.md` or `docs/` change.

## Evidence / verification plan

Permanent tests, on synthetic trees through `select` and `result_keys`, no MATLAB needed: one parameterized check that the reader keeps code in each hard case (a `%` in a char and a string, a transpose after `x`, `)`, `]` and `'`, a block comment, a continuation comment) and refuses an unterminated literal; then selection rows: a help-text edit reruns nothing; a `Promises:` or `Guards:` edit reruns; a method edit reruns only its guards; a private method edit reruns the reaching publics' guards; a `properties` edit reruns every guard of the file; an unreached local reruns nothing. Run the graph's own tests with plain `pytest` (the runner cannot check itself) and record them in the closeout.

## Signals the change is wrong

An LHM edit to code reruns nothing it should, or a help-text edit still reruns tests.

## Scope delta

None.
