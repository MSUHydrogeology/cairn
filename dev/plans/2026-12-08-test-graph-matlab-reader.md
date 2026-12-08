# Plan: Test graph MATLAB reader at parity (plan 3)

**Source proposal**: dev/proposals/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

This is the last plan of the proposal, so archiving it archives the proposal and closes issue #116 (the proposal's own order). It starts after plans 1b and 2 are implemented and reviewed (`dev/plans/2026-12-08-test-graph-core-and-python-reader.md`, `dev/plans/2026-12-08-test-graph-runner-interface.md`); step 1 re-reads every line number from that head. The reader rules are the proposal's point 7, which carries the archived light proposal's Response.

Proposed paths:
- dev/tools/_graph/languages/matlab/reader.py
- templates/modules/default-on/_graph/languages/matlab/reader.py
- tests/test_test_graph_matlab_reader.py

## Build summary

A MATLAB reader gives the test graph the same facts the Python reader gives, so a MATLAB help-text edit changes no key, a guard can name one method (`path/File.m::name`), and a private method or local function selects only the tests of the publics that reach it.

## What exists

Read at `4c7198771`, before plan 2 lands.

- MATLAB runs the plugin path, not the Python path. `core/select.py` keys it with `plugin:test:` and `plugin:file:` entries (`_add_plugin_keys`), each the whole Git blob, because `_stable_hash` has no reader for `.m`. `_edited_owner_tests` reruns a test when one changes. `_index_guards` in `core/coverage.py` accepts only exact file paths from `plugin_guards`.
- `core/plugins.py` holds `matlab_declarations` (header `Promises:`, `Guards:`, `Calls:`) with its own comment scan, and `Plugin.declarations`.
- The Python path already does what #116 asks, from facts: `_changed_definitions` over per-definition digests, `_reaching_publics`, `_definition_guards`, `_unit_guards` for code outside definitions, `body:`/`file:` keys through `source_layout` and `owner_hash`. `core/facts.py` names the fields; `languages.reader_for(path)` picks a reader by suffix and takes no configuration.
- `reference-model/matlab/` is a real MATLAB tree (functions, tests, a setup file, a `private/` folder), used for the comparison.

## The work

Order: 1, then 2 to 4 (each its own commit), then 5. Steps 2 and 3 are pure Python and need no MATLAB.

1. **Inventory first.** Write down which reader calls the core makes (`summarize`, `definition_digests`, `block_digests`, `file_digest`, `source_layout`, `owner_hash`, `test_hash`, `guard_declaration`, `declared_input`, `module_name`, `handles`, and the Python-only `fixture_kinds`, `plugin_candidates`, `is_special`, `is_package_init`, `is_support`), and for each Python-only call the neutral answer the MATLAB reader returns. List every plugin-only branch in `select.py`, `coverage.py` and `store.py` (`_plugin_declarations`, `_plugin_test_guards`, `_add_plugin_keys`, `_edited_owner_tests`, the `plugin_guards` argument) as retired, kept or changed. A `.m` file under a project that has not enabled the MATLAB plugin stays data: `reader_for` takes the configuration and answers for `.m` only when the plugin is on. Write also whether a Python public's `body:` key covers the privates it reaches (it is read at `reader.py` `_owner_hash`), since MATLAB inherits that answer.
2. **The reader's scanner.** `languages/matlab/reader.py`, pure Python, no MATLAB, the 2 MiB limit from `facts.py`. It removes comments and finds definitions by the proposal's rules: `%` lines, `%{`/`%}` alone on a line, text after `...`; a `'` is a transpose only after a non-keyword identifier, `)`, `]`, `}`, `.` or another transpose; command-syntax and `!` lines are code; block openers counted against `end` with `end` inside `()` or `{}` an index; a file with no closing `end`s runs each function to the next; an unbalanced count refuses the file. Where unsure it keeps text as code or refuses.
3. **The facts.** The same reader fills the fields in `facts.py` for MATLAB. Definitions: function-file first function public, locals private, nested functions with their parent; `classdef` methods public unless `Access = private`, with the header, `properties`, `events`, `enumeration` and `Abstract` signatures as the shared part (a file-level unit); `@Class/` method files as function files; a script file is its file-level unit. Uses: names in a definition's text, plus a literal equal to a definition's name. Declarations are read before comments are stripped: the file header's `Promises:`, `Guards:`, `Calls:` and a definition's help-block `Promises:` become promise digests, so a promise edit changes a key and other help text does not. `matlab_declarations` and its comment scan move from `core/plugins.py` into the reader (one comment parser); its header rules do not change.
4. **The core over MATLAB facts.** `.m` files of an enabled plugin join the code index. The core gets one generic change: `_index_guards` resolves a guard `path::name` to that definition when the path is a code file and the name one of its definitions, and falls back to the file with an unresolved-guard report otherwise (as a Python name does). It applies to every language; the core gets no MATLAB branch. The plugin copies of rules the core now applies to MATLAB are retired as step 1 lists them. Keys for `Calls:` (`plugin:promise:`) and the setup entry stay as they are. If a #116 behavior cannot come out of core rules over fields, stop and ask the Maintainer; do not add a MATLAB branch.
5. **Install, docs, changelog.** `install/_scaffold/config.py` (a high-risk surface; cite by name, other writers have uncommitted changes there): one row for `reader.py`, its twin, the lock and manifests by their maintained command. `dev/modules/test-graph.md` and its twin (and the base copy by the lock command): the MATLAB reader, method guards (`path/File.m::name`) and its limits (reach by name and by string literal, inside one file; inherited methods not followed). One sentence in `dev/rules/testing.md` line 13's paragraph: an edit to comments or blank lines changes no key in Python or MATLAB. One `### Major changes` line in `CHANGELOG.md`, saying saved MATLAB results rerun once. The closing commit message says `Closes #116`. Prose by exact replacement.

Doctrine surface: the module page, `testing.md` and the changelog; no `AGENTS.md` change.

**Order against MATLAB runs.** Plans 2 and 3 both land before any licensed run (proposal Response 5), so MATLAB evidence reruns once. No MATLAB run starts in this plan; the closeout hands the Maintainer the host, file list and time for the one rerun.

## Scope check

The same as plan 3 in the proposal and its Responses. Choices that are this plan's: guard resolution of `path::name` is generic core code, not a MATLAB hook; MATLAB behavior beyond the proposal's list (a language feature the reader does not model) is kept as code, never dropped; and the runner is untouched.

## Shown working

- A permanent reader test (the third proposed path), with a `Guards:` list, no MATLAB needed. One parameterized check of the reader's hard cases: `%` inside a char and a string, a transpose after `x`, `)`, `]` and `'`, `case 'a%b'`, `[a 'b%']`, `disp 'x%'`, a `%{` block, a `...` comment, a `!` line, `x(end)`, a file with no `end`s, an unbalanced file refused. Then selection rows on synthetic trees through `select_tests` and `result_keys`: a help-text edit changes no key and selects nothing; a `Promises:` or `Guards:` edit selects; a method edit selects only that method's guards; a private method or local function edit selects the guards of the publics that reach it (by name and by `feval('helper')`); an unreached local selects nothing; a `properties` edit selects every guard of the file; a `path/File.m::name` guard resolves and a missing name is reported unresolved.
- The proposal's comparison, rerun for Python only, over the same commit pairs as plan 1b: every Python `select_tests` and `result_keys` result matches the pre-plan head, since step 4 edits shared code. The reference model's MATLAB pairs are expected to differ, and only in MATLAB `plugin:`, `file:` and `body:` keys; any other difference stops the plan. Temporary, not committed.
- The reference model's `.m` files run through the reader: none is refused except by design, and each definition count matches a hand count of five files named in the closeout.
- The graph's own tests, plain `pytest` in the cairn env, run by file: `test_test_graph_port.py`, `test_test_graph_store.py`, `contract/test_test_graph_roster.py`, `test_reference_model_graph.py` (the checks that need no licence), `test_scaffold.py`. If more than ten files are needed, the list goes to the Maintainer with host and time first.
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: any MATLAB run (licence), Linux and Windows (release certification), a Security Review (standard tier; no reader executes project code).
