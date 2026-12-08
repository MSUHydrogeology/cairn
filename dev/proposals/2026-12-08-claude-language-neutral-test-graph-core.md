# A language-neutral test-graph core with a plugin per language

**Author**: Claude Opus 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md` (test tooling is not a high-risk surface; no reader executes project code)

## Decision summary

Split the test graph into one language-neutral core and one plugin per language. The core holds every selection rule: guard resolution, reach from private to public definitions, result keys, staleness, coverage and the store. A plugin holds only a reader, which turns a file into facts the core understands, and a runner, which runs that language's tests. Python's analysis becomes the first plugin with its selections and saved results unchanged; MATLAB becomes the second and gains the three behaviors issue #116 asks for. The core changes only when a language brings a concept the core lacks. This supersedes the light MATLAB parity proposal and absorbs plan (a) of the eight-language reference-model proposal.

## Context

**Maintainer direction, 2026-12-08.**

> "this is going to need to be a common element for each language we implement: it needs parity with what we've built in Python, not necessarily default behavior in that language's testing framework. The promise-based test-graph is designed as it is for a reason, and deviations from this can lose much of its value."

> "With the parity rule: the selector is language neutral, therefore what's provided to it must be in parity across languages."

> "If we need to break test_graph into a folder with submodules I'm going to be okay with that. What we want is a robust language neutral core with plugins for each language. Nothing about its core should change unless different languages introduce different concepts that need integration."

**Today the selector is not language-neutral** (read at `2b5a8f9ef`). `dev/tools/test_graph.py` (4,107 lines) has two paths.

- **Python, inside the selector.** The `ast` readers (`_module_definitions`, `_block_digests`, `_source_layout`), the import index (`_build_index`, `_resolve_member`), comment stripping (`_stable_hash`, `_owner_hash`, `_test_hash`), reach (`_reaching_publics`, `_definition_guards`), fixtures and exports are woven through `select_tests` and `result_keys`.
- **Plugins, beside it.** `_add_plugin_keys` writes one `plugin:` key per test file and per guarded file, each the whole Git blob. `_edited_owner_tests` reruns a test when one changes. `test_graph_coverage._index_guards` treats a plugin guard as a file path. Nothing on this path knows definitions, privacy or reach.

Issue #116, from the LHM adopter, shows the cost: a MATLAB help-text typo reruns every guarding test, and a test of one class method reruns when any method changes. The light proposal answered it by adding a second copy of the Python rules to the plugin path. With eight more languages accepted (`2026-12-07-claude-reference-model-in-eight-more-languages.md`, heavy), that becomes nine copies that can drift.

## Proposal

**1. Layout.** A package under `dev/tools/` (the plan names it; `test_graph/` cannot share a name with the command) with `core/` and `languages/<name>/`, each language holding `reader.py` and `runner.py`. The current helpers (`test_graph_coverage`, `_certify`, `_environment`, `_roster`, `_plugins`, `_plugin`, `_matlab` and the MATLAB `.m` driver) move into it. `test_graph.py` and `test_graph_run.py` stay as the two documented commands and become short entry points. Installed twins under `templates/modules/default-on/`, `install/_scaffold/config.py` and `dev/.cairn/cairn-lock.yml` follow.

**2. The facts a reader provides.** One shape for every language:

- *File:* path, kind (source, test, test support, data, document), code digest without comments and blank lines but with declarations kept, its declarations (`Promises`, `Guards`, `Calls`), or a refusal that keeps the Git blob as its key.
- *Definition:* qualified name, kind, public or private, code digest, the names its text uses, and its own promise digest.
- *Links between files:* a binding (one file's name resolves to another file's definition, such as a Python import or re-export), a declared call (`Calls:`), test support (a fixture, a conftest, a pytest plugin, a MATLAB setup file), and a data reference.
- *Guards:* a test names a file, a definition (`path::name`) or a folder.

A reader parses, bounded in size, and never runs project code. It does not select.

**3. What the core does with them.** All of it, once: resolve guards; follow a private definition to the public ones in its file that reach it; spread along links to callers; build result keys; select from changed facts; report coverage; keep the store. Key names and their meaning are the core's. A rule written for Python today becomes a core rule over facts, so every language gets it.

**4. Runners.** One runner interface: run named test files in the private checkout and return per-file outcomes and identity. The pytest plugin and the MATLAB launcher move behind it. This is plan (a) of the eight-language proposal (a shared launcher with MATLAB moved onto it), done here so that proposal's plans start from this layout.

**5. The parity rule** (module page and the plugin registry's promise): "The test selector is language-neutral. Every language plugin gives it the same inputs the Python reader does: a file's code without comments and blank lines, with its declarations kept; one unit per definition, marked public or private; and the names each unit uses. Parity is in these inputs, so selection follows the same rules in every language. A language's own test-framework conventions do not change what a plugin provides. A new language adds a reader and a runner; the core changes only for a concept no language has yet, through its own proposal, and the change then applies to every language."

**6. Python unchanged.** Python's readers move into its plugin. Every Python key name and value stays as it is, so saved results stay valid and nothing reruns.

**7. MATLAB at parity, answering #116.** The MATLAB reader, as the light proposal's Response set it:

- *Comments:* `%` line comments, `%{`/`%}` alone on their lines, and the text after `...` go; a `%` in a char or string literal stays. A `'` is a transpose only right after a non-keyword identifier, `)`, `]`, `}`, `.` or another transpose. A command-syntax line (`disp 'x%'`) and a `!` shell-escape line are code. Where unsure, the reader keeps text as code or refuses the file.
- *Definitions:* block openers counted against `end`, with `end` inside `()` or `{}` an index; a file without closing `end`s runs each function to the next one; an unbalanced count refuses. In a function file the first function is public and local functions private; nested functions belong to their parent. In a `classdef`, `Access = private` is private, everything else (protected, `?Class` lists, `Hidden`, `Static`, `get.`/`set.` accessors) is public; the header, `properties`, `events`, `enumeration` and `Abstract` signatures are the class's shared part. Each method file in an `@Class/` folder is a function file.
- *Uses:* names in a definition's text, plus a literal equal to a definition's name (`feval('helper')`).
- *Guards:* `path/File.m::name` joins exact file paths. `matlab_declarations` uses the reader's comment parser.

The core rules then give #116's behavior: a help-text edit changes no key; a method edit reruns its guards; a private method or local function reruns the guards of the publics that reach it, and an unreached local reruns nothing; a change to the class's shared part reruns every guard of the file. MATLAB keys change once, so saved MATLAB results rerun once.

**8. Plans,** in order, each one change a reviewer can hold:

1. Layout and the core/reader split for Python, with identical outputs.
2. The runner interface, with pytest and MATLAB moved behind it.
3. The MATLAB reader at parity, closing #116.

## Rationale

One copy of each selection rule is the only way parity holds as languages are added. Doing it now costs one MATLAB rerun and no Python rerun, with one MATLAB adopter and the eight languages not yet started.

## Alternatives considered

- **The light proposal:** MATLAB rules beside Python's. Fast, but a second copy per language.
- **Keep one file with internal sections.** No boundary a reviewer or a new language can rely on.
- **Rewrite the selector from scratch.** Loses the behavior Python's tests and saved results pin; moving the code keeps it.

## Documentation / doctrine surface

`dev/modules/test-graph.md` (and twin): layout, parity rule, MATLAB method guards. `dev/rules/testing.md:11`: Python and MATLAB. The command lines in rules and docs do not change. No `AGENTS.md` change.

## Evidence / verification plan

Measured above: line counts and function names from the files at `2b5a8f9ef`. Plan 1's proof is identical output: a temporary comparison runs the old and new `select_tests` and `result_keys` over the last 50 commit pairs on `0.11-dev` and the reference model, and every result must match; then `test_graph_run.py status` on the Mac shows no Python file newly stale. The graph's own tests (`test_test_graph_port.py`, `contract/test_test_graph_roster.py`, `test_test_graph_store.py` and the rest) run with plain `pytest`, since the runner cannot check itself. Plan 3 adds one parameterized check of the MATLAB reader's hard cases (each quote, comment and `end` case above) and selection rows on synthetic trees for each #116 behavior. A MATLAB run on the Mac needs the licence and goes to the Maintainer with host, file list and time.

## Signals the change is wrong

A Python selection or key differs after plan 1; a second language needs a core change for a concept Python and MATLAB already share; a MATLAB code edit reruns nothing it should.

## Scope delta

Supersedes `dev/proposals/archive/2026-12-08-claude-matlab-graph-parity-with-python.md`. Absorbs plan (a) of the eight-language proposal; its plans (b) to (d) each add a reader and a runner to this core, at parity.
