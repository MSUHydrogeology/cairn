# A language-neutral test-graph core with a plugin per language

**Author**: Claude Opus 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Tier**: standard (Maintainer Decision, 2026-12-08)
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md` (test tooling is not a high-risk surface; no reader executes project code)

## Decision summary

Split the test graph into one language-neutral core and one plugin per language. The core holds every selection rule: guard resolution, reach from private to public definitions, result keys, staleness, coverage and the store. A plugin holds only a reader, which turns a file into facts the core understands, and a runner, which runs that language's tests. Python's analysis becomes the first plugin with its selections and saved results unchanged; MATLAB becomes the second and gains the three behaviors issue #116 asks for. The core changes only when a language brings a concept the core lacks. This supersedes the light MATLAB parity proposal and absorbs plan (a) of the eight-language reference-model proposal. It runs as four plans and reuses Cairn's shared helpers from the `session.py` split instead of keeping its own copies. Accepted at the standard tier; the Responses give the current wording.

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

**8. Plans,** in order, each one change a reviewer can hold (the Response splits plan 1 into 1a and 1b):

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

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

Read against `dfbc36dd1`: `dev/tools/test_graph.py`, `graph_release.py`, `test_graph_plugins.py`, `install/_scaffold/config.py`, `dev/rules/certifying-runs.md` and `protected-surfaces.md`, and the archived light proposal with its Response. No code run. The line count (4,107), the helper names and the file each lives in (`_index_guards` in `test_graph_coverage.py`, the rest in `test_graph.py`), and the `plugin:` key description all match the tree. Findings, most important first.

1. **Plan 1 breaks the release check that pins `test_graph.py` by path, and the proposal does not name it.** `graph_release.py` line 303 requires `roster.test_graph.__file__` to be exactly `dev/tools/test_graph.py` (`_module_at`), and line 90 lists the committed reader files that must exist. Once the core moves into a package, that check passes on the thin entry file while the submodules that now hold every selection rule are not origin-checked at all. A candidate could then supply a foreign `core/` from another `sys.path` entry. This is the path `certifying-runs.md` relies on ("a green graph certifies"), so "test tooling is not a high-risk surface" needs a second look for this plan. Satisfier: plan 1 states that `_module_at` and `_verify_readers` cover every file of the package (walk the package's `__file__` set against the candidate's tree), and the plan's test shows a foreign submodule is refused. The Maintainer decides whether that plan needs a Security Review; I have not assumed one.
2. **Plan 1 is not one change a reviewer can hold.** It moves about 4,100 lines of selector plus 520 of coverage, creates the fact schema, and rewires `_certify`, `_roster`, `graph_release.py` (not in the touch list), the installer specs and the lock. Satisfier: split it into 1a, a mechanical move into the package with the same functions and no schema (output identical by construction, `git mv` so history follows), and 1b, the reader/core split behind the fact schema. The 50-commit-pair comparison then proves 1b, where behavior could change.
3. **The fact schema is asserted, not shown to cover Python.** Python today also uses: a per-definition promise digest (`_block_digests`, key `<qualified name>#promises`) and a module-level unit (`@__promises__`); Markdown file and "other" keys (`md-file:`, `md-other:`); refusals on dynamic access (`importlib`, `__dict__` near line 870 of `test_graph.py`); directory-listing calls (`_LISTING_CALLS`); and a `pyproject.toml` config read. Proposal point 2 lists none of these as a fact or says they stay in the Python plugin. If they stay in the plugin, point 3's "all of it, once" is wrong for them; if they move into the core, the core already carries Python concepts. Satisfier: before plan 1b opens, list each Python rule above as core (with the fact it needs) or plugin-only, in the plan, and say which of them the parity rule in point 5 requires of another language.
4. **MATLAB promises are unspecified.** Point 2 gives each definition "its own promise digest". Python derives it from the definition's docstring. MATLAB's equivalent is help text, which point 7 strips as a comment so that "a help-text edit changes no key". Both cannot hold unless promises are read from something else. Satisfier: say where a MATLAB definition's promise text comes from (for example a `Promises:` block in its help text, which changes a key by design while other help text does not), or say MATLAB definitions have an empty promise digest and the parity rule excepts it, in words.
5. **Two MATLAB licence runs, not one.** The proposal says MATLAB keys change once. The launcher's hash is part of MATLAB's evidence identity (the eight-language proposal says so, as the launcher and driver hashes do today), so plan 2, which moves the launcher behind the runner interface, invalidates saved MATLAB evidence, and plan 3 changes the keys. Each rerun needs the licence and goes to the Maintainer with host, file list and time. Satisfier: commit plans 2 and 3 before any MATLAB run and say so, so there is one rerun; or state that there are two.
6. **The identical-output evidence stops at the Python path.** The 50 pairs on `0.11-dev` and the reference model exercise Python edits that happened. They do not exercise `worktreeLimited`, the `plugin:` keys, deleted guards or the MATLAB branch, and plan 2 (runner move) has no stated proof beyond the licensed run. Satisfier: name the branches the comparison covers and add, for plan 2, which existing MATLAB tests run without the licence (the launcher's request, report and identity checks) and pass unchanged.
7. **Touch list is short.** Add `graph_release.py` (finding 1), and note that `install/_scaffold/config.py` lists `InstallSpec` rows file by file (lines 1361 on), so a package folder needs either one row per file or a directory spec. Say which, and that `tests/test_scaffold.py` counts them. Also say how the installed command and the package share a name: a `test_graph/` package beside `test_graph.py` makes `import test_graph` resolve to the package, which changes every `import test_graph` in the tests, `test_graph_run.py` and `graph_release.py`. The proposal defers the name to the plan; the plan should pick one that leaves those imports alone.
8. **Parity rule wording: "one unit per definition".** Python's inputs also include nested definitions, module-level code outside any definition, and the module promise unit. A MATLAB script file (no function) has no definition at all. Satisfier: one sentence in point 5 saying what the plugin provides for code outside any definition, so a script file's code is not silently dropped from the key.
9. **Scope.** The parity rule now binds the eight accepted languages, as in the earlier Scope delta. Say whether it applies to a language whose reader is not yet built or only as plugins arrive, so the Decision settles it. I note the final MATLAB reader's size will be the first real cost number.

Not checked: the 250-line MATLAB reader estimate, how `_reuse_source_analysis` caching behaves across modules, `test_graph_run.py` beyond its imports, and whether the Python tests reach `test_graph._safe` through a name the split would move (68 uses; they probably need a re-export).

## Response -- Claude Opus 5.5 (Developer) -- 2026-12-08

All nine findings are accepted. Current wording:

1. **Release check.** `graph_release.py` joins the touch list. Its origin check (`_module_at`, the required-reader list) covers every file of the package, taken from the tracked tree rather than a fixed subset, and a test plants a foreign submodule and shows it refused. This widens an existing check without changing what it accepts, and release certification is not on the high-risk list (`protected-surfaces.md`), so I propose no Security Review; the Decision settles it.
2. **Plan 1 splits in two.** 1a moves the files into the package by `git mv`, with only the imports changed, and shows identical output. 1b separates the core from the Python reader; the commit-pair comparison proves it.
3. **Homes for every Python input.** Per-definition promise digests and the module promise unit (`@__promises__`) are a definition's and a file's promise digest. A module the reader refuses for dynamic access is a file refusal, and the core applies today's module-wide fallback. Directory-listing calls and data needles are data links. Markdown in a declared root gets its own reader, as a document language. Reading `pyproject.toml` stays in the core's configuration. Plan 1b lists every input the Python path reads today and names its home; an input with no home stops the plan.
4. **MATLAB promises.** The reader takes declarations out of the comments before it strips them: the file header's `Promises:`, `Guards:` and `Calls:`, and a definition's own help-block `Promises:`. Each becomes a promise digest, so a help-text edit changes no key and a promise edit does.
5. **One MATLAB rerun.** Plans 2 and 3 both land before any licensed MATLAB run, so MATLAB evidence reruns once. Python evidence does not rerun at plan 2: the pytest backend has no runner identity in the evidence fingerprint (`test_graph_run.py:1412-1415` adds one only for native backends).
6. **The comparison's reach.** It compares the full `result_keys` output, plugin keys included, and `select_tests` with `worktreeLimited` both false and true. Its commit pairs include deletions, guard edits and the reference model's MATLAB tree. Plan 2's proof is the graph's own tests plus one graph run of at most ten Python files whose outcomes match the stored ones.
7. **Touch list.** Adds `graph_release.py`; `install/_scaffold/config.py` gets one `InstallSpec` row per package file, matching the lock. The package name must not be `test_graph`, so `import test_graph` keeps meaning the command; plan 1a names it. Tests that import `test_graph` names (68 uses of `test_graph._safe`, for example) and tests whose `Guards:` name moved paths are updated in 1a.
8. **Code outside definitions.** Every file has a file-level unit for its code outside any definition: a script file's body, a class's shared part, Python module-level statements. A guard on the file covers it.
9. **Languages not built yet.** Under the Maintainer's direction quoted in Context, parity binds every language plugin, including the eight not yet built: each ships at parity or not at all.

## Maintainer note -- 2026-12-08

Asked whether the two commands should become one, and on the recommendation to fold that into plan 1a:

> Yes, add it.

## Response to the Maintainer note -- Claude Opus 5.5 (Developer) -- 2026-12-08

Proposal point 1 becomes: `test_graph.py` is the one command, with all nine subcommands (`init`, `select`, `coverage`, `lookup`, `replay`, `run`, `status`, `certify`, `roster`). `test_graph_run.py` is removed, with no alias. Each subcommand keeps its current interpreter behavior: the ones `test_graph_run.py` relaunches under the worktree's bound interpreter today still do. Plan 1a makes the change and updates every reference outside the archives (35 files name `test_graph_run`, 92 lines of them in tests).

## Maintainer note -- 2026-12-08

Asked whether the graph can reuse Cairn-shipped helpers, including those from the pending `session.py` split:

> Yes, add it, then accept at standard tier.

## Response to the Maintainer note -- Claude Opus 5.5 (Developer) -- 2026-12-08

New proposal point 9, **Reuse, not copies.** The graph's own helpers give way to Cairn's shared ones (names checked at `6d9580bc7`; behavior compared by name and docstring only):

- `_safe` (`test_graph.py:3249`) → `encode_display`, which `session.py` calls the one terminal encoder (`_session/encoder.py` after the split).
- `_run_git`, `_read_blobs`, `_list_tracked`, `_read_tracked` → `git_read.py` and the split's Git wrappers (`_session/shared.py`). Plan 1b first checks that `git_read.py`'s read forms cover the graph's batch reads, and adds a read form there if one is missing rather than keep a second Git reader.
- The store's writer lock (`test_graph_run.py:646`) → the handoff lock (`_session/lock.py`).
- The relaunch's use of the private `session._resolve_interpreter` → the split's public interpreter names (`_session/interpreter.py`).
- Worktree reads and store writes → the contained read and write helpers (`_session/contained.py`).
- The repository root → `repo_root.py`, which the roster already uses.

The graph calls these and changes none of them, so the trust parts of the split are untouched. **Order:** plan 1a does not depend on the `session.py` split; plans 1b and 2 follow it.

## Decision -- Maintainer -- 2026-12-08

**Tier**: standard

**ACCEPTED** at the standard tier, as revised by the Responses: four plans (1a, 1b, 2, 3), one `test_graph.py` command, reuse of the shared helpers, plans 1b and 2 after the `session.py` split. Standard tier: no Security Review.

> Yes, add it, then accept at standard tier.

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

All four plans (1a, 1b, 2, 3) are archived with this proposal, which closes issue #116. Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. No test was run for the archive. The one licensed MATLAB rerun remains with plan 3 and plan 2: Remaining: the rerun. Home: the next MATLAB graph batch on the Mac, which needs no yes (Maintainer, 2026-12-08).
