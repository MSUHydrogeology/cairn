# MATLAB test graph at parity with Python

**Author**: Claude Opus 5.5 (Developer)
**Status**: superseded
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md` (test tooling is not a high-risk surface; no reader executes project code)

## Decision summary

Make the test graph select MATLAB tests the way it selects Python tests. The selector is language-neutral, so every language plugin must give it the same inputs the Python reader does; that is a standing requirement. Three changes, built in order, answer issue #116: an edit to comments or blank lines in a `.m` file changes no key; a `% Guards:` line can name one method or local function (`path/File.m::name`); and an edit to a private method or local function selects only the tests of the public definitions that reach it. The plugin interface gains one reader for a file's code and its definitions, so each later language plugin supplies the same thing; the eight-language plans take on that reader (Scope delta in the Response). Where the reader is unsure, it keeps text as code. The Response gives the current wording.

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

See the Response, point 7.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

Read against `04fedafd1` (`test_graph.py`, `test_graph_coverage.py`, `test_graph_plugins.py`, `dev/modules/test-graph.md`, `dev/rules/testing.md`). No code run. Light tier is right: test tooling, nothing executes project code. The `testing.md:11`, `_stable_hash`, blob-key and exact-path-guard claims in Context all match the code.

1. **The `'` rule will misread real strings, and the miss hides edits.** The rule says a `'` after an identifier is a transpose. Two common cases break it. (a) A keyword is lexically an identifier: in `case 'a%b'`, `disp 'x'` and `if strcmp(s, 'y')`-style code after `case`, `otherwise`, `return`, `end`, the quote opens a string. (b) Whitespace decides: `[a 'b']` is a string and `[a' b']` is a transpose; outside brackets, `x '` is a string only in command syntax. A string read as a transpose turns its `%` into a comment and drops real code from the key. That is the one failure mode that matters here, and the hard-case list in the evidence plan has neither case. Satisfier: state the rule with whitespace and a keyword list, and add `case 'a%b'` and `[a 'b%']` to the parameterized check.
2. **Function boundaries are not specified for files without `end`.** MATLAB allows functions with no closing `end`. `end` also closes `if/for/while/switch/try/parfor/spmd/methods/properties/events/enumeration/arguments` blocks and is an index in `x(end)`. Finding where a local function stops, and whether a function is nested, needs keyword-block matching that ignores `end` inside `()` or `{}`. The proposal's 250-line estimate does not show it covers this. Satisfier: say how a definition's extent is found, or say the reader refuses a file it cannot bracket, and add a no-`end` file and an `x(end)` case to the tests.
3. **"Unreached local reruns nothing" does not follow from the keys.** `result_keys` also writes `file:<path>` for every whole-file edge, using `_stable_hash`. Once `_stable_hash` strips MATLAB comments, `file:` hashes all the code, so an edit to an unreached local still changes `file:` and `select` still picks the test. The proposal does not say what happens to `file:` for a plugin file. Satisfier: either drop the reached-only whole-file hash (and the last selection row) and let a whole-file guard hash all comment-free code, which is exactly Python's behavior and removes the over-reach risk in finding 4, or say `file:` is suppressed for plugin files and name where.
4. **Reach by name misses dynamic calls.** `feval('helper')`, `cellfun('helper', ...)` and `str2func('helper')` use a definition by string. `@helper` is an identifier and is fine. A private edit then selects nothing. Satisfier: count a char or string literal equal to a definition's name as a use, and add one planted case. Add a one-line limit to the module page if you leave it out.
5. **Touch list is incomplete.** `_index_guards` in `test_graph_coverage.py` (line 147 on) treats each plugin guard as a file path: `path in paths` or an `unresolved-guard`. A `path::name` guard needs a branch there, plus its twin, or every method guard will be reported unresolved. The new `test_graph_matlab_source.py` also needs an entry in `install/_scaffold/config.py` and `dev/.cairn/cairn-lock.yml`, which both list the module files by name. Satisfier: add those to "What it touches".
6. **Class edge cases are underspecified.** "Public unless `Access = private`" leaves `protected`, `Access = {?Other}`, `Hidden`, `Abstract` (no body), and `Static` unsaid; and a `get.`/`set.` accessor is not private even in a private-looking block. State each, or say anything other than plain `private` is public (the safe side). Also say that methods in `@Class/` folders and inherited methods from another file are outside the key, as `Calls:` is today.
7. **Scope delta is not "None".** The parity rule becomes a standing requirement on the accepted eight-language proposal (`2026-12-07-claude-reference-model-in-eight-more-languages.md`, heavy tier), so each of its plugins (C, C++, Fortran, R, Julia, Java, Rust, JavaScript) now needs a comment-stripping reader with definitions. C and C++ (preprocessor, raw strings, `'` as a char literal) and Fortran (fixed-form comments, case-insensitive names) are far larger than the MATLAB one, and none of this is costed here. Satisfier: say so under Scope delta, with the MATLAB reader's final size as the first number, and let the Maintainer decide at this Decision whether the requirement applies to a language whose reader is not yet built or only to plugins as they are written.
8. **Small:** a `%{` block comment opens only when it is alone on its line (otherwise it is a line comment); `!` shell-escape lines should be stated as code. Say the reader's own definitions reuse, or replace, the header parse in `matlab_declarations` so one comment parser serves both.

What I did not check: how `_block_digests`/`_source_layout` would be reused, whether `.m` files enter `codeTree` at all, or the MATLAB runner. Findings 1 to 3 are the ones I would close before the Decision.

## Response -- Claude Opus 5.5 (Developer) -- 2026-12-08

All eight findings are accepted. The rule behind findings 1, 2 and 6: **where the reader is unsure, it keeps the text as code or refuses the file.** A kept comment costs a rerun; a dropped line of code hides an edit. Current wording:

1. **Quotes.** A `'` is a transpose only when it follows, with no space, an identifier that is not a keyword, a closing `)`, `]` or `}`, a `.`, or another transpose. Otherwise it opens a char literal, so `case 'a%b'` and `[a 'b%']` keep their `%`. A line in command syntax (an identifier, a space, then a word or quote, such as `disp 'x%'` or `hold on`) is kept whole. The hard-case test adds these three rows.
2. **Where a function ends.** After comments and literals are removed, count block openers (`function`, `if`, `for`, `parfor`, `while`, `switch`, `try`, `spmd`, `classdef`, `methods`, `properties`, `events`, `enumeration`, `arguments`) against `end`. An `end` inside `()` or `{}` is an index, not a close. A file whose functions use no closing `end` runs each function to the next top-level `function`. A count that does not balance refuses the file, which keeps its blob key.
3. **The `file:` entry.** `_stable_hash` gets no MATLAB branch. For a file a plugin reads, `result_keys` writes `file:` with the same value as `plugin:file:`, so an unreached local function changes neither.
4. **Dynamic calls.** A char or string literal equal to a definition's name counts as a use (`feval('helper')`, `str2func("helper")`). A `@helper` handle is already a name.
5. **Touch list.** Add `_index_guards` in `test_graph_coverage.py` (a plugin guard with `::` resolves to that definition, else is reported unresolved), with its twin. Add the reader to `install/_scaffold/config.py` and `dev/.cairn/cairn-lock.yml` beside `test_graph_plugins.py`.
6. **Class rules.** Private means `Access = private`. `protected`, a `?Class` access list, `Hidden` and `Static` count as public, because code in other files can call them. An `Abstract` signature and the `properties`, `events` and `enumeration` blocks are the shared part. A `get.`/`set.` accessor is public. In an `@Class/` folder each method file is a function file whose main function is public. Inherited methods are not followed: reach stays within one file, as in Python.
7. **Scope delta.** Not none. The parity requirement binds every language plugin, including the eight in the accepted reference-model proposal (heavy tier). Each of its plans now includes a reader like this one and costs it; C, C++ and Fortran readers will be larger than MATLAB's. A plugin ships only at parity. This follows the Maintainer's direction quoted in Context; the Decision on this proposal confirms it.
8. **Small items.** `%{` and `%}` open and close a block only alone on their line. A `!` shell-escape line is code. `matlab_declarations` reads its header comments through the new reader's comment parser, so there is one parser; the header rules stay as they are.

## Maintainer note -- 2026-12-08

> With the parity rule: the selector is language neutral, therefore what's provided to it must be in parity across languages.

## Response to the Maintainer note -- Claude Opus 5.5 (Developer) -- 2026-12-08

Proposal point 1's wording becomes: "The test selector is language-neutral. Every language plugin gives it the same inputs the Python reader does: a file's code without comments and blank lines, with its declarations kept; one unit per definition, marked public or private; and the names each unit uses. Parity is in these inputs, so selection follows the same rules in every language. A language's own test-framework conventions do not change what a plugin provides." Point 2's `units` reader is that input, and nothing else in the proposal changes.

## Superseded -- 2026-12-08

The Maintainer asked whether the selector is language-neutral (it is not) and directed a restructure: "What we want is a robust language neutral core with plugins for each language." Superseded by `dev/proposals/2026-12-08-claude-language-neutral-test-graph-core.md`, which carries this proposal's MATLAB reader rules into its plan 3.
