# Plan: Test graph MATLAB reader at parity (plan 3)

**Source proposal**: dev/proposals/archive/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

This is the last plan of the proposal, so archiving it archives the proposal and closes issue #116 (the proposal's own order). It starts after plans 1b and 2 are implemented and reviewed (`dev/plans/archive/2026-12-08-test-graph-core-and-python-reader.md`, `dev/plans/archive/2026-12-08-test-graph-runner-interface.md`); step 1 re-reads every line number from that head. The reader rules are the proposal's point 7, which carries the archived light proposal's Response.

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
- The Python path already does what #116 asks, from facts (`_changed_definitions`, `_reaching_publics`, `_unit_guards`, `body:`/`file:` keys); `core/facts.py` names the fields.
- `reference-model/matlab/` is a real MATLAB tree (functions, tests, a setup file, a `private/` folder), used for the comparison.

## The work

Order: 1, then 2 to 4 (each its own commit), then 5. Steps 2 and 3 are pure Python and need no MATLAB.

1. **Inventory first.** Write down which reader calls the core makes (`summarize`, `definition_digests`, `block_digests`, `file_digest`, `source_layout`, `owner_hash`, `test_hash`, `guard_declaration`, `declared_input`, `module_name`, `handles`, and the Python-only `fixture_kinds`, `plugin_candidates`, `is_special`, `is_package_init`, `is_support`), and for each Python-only call the neutral answer the MATLAB reader returns. List every plugin-only branch in `select.py`, `coverage.py` and `store.py` (`_plugin_declarations`, `_add_plugin_keys`, `_edited_owner_tests`, the `plugin_guards` argument) as retired, kept or changed. **Setup guard:** a reduced `_plugin_test_guards` stays, config-driven and not a reader fact: it gives every MATLAB test the configured setup file as a guard, so a setup edit reruns them (`plugin:file:` as today). A test the reader refuses keeps its blob key. **Plugin off.** `reader_for(path)` stays configuration-free and keeps its cache; the MATLAB reader's `handles` is suffix-only, and the core's `_code_reader` and `_document_reader` (and the other callers of `reader_for` under `dev/tools`, listed in step 1) skip a `.m` path unless the MATLAB plugin is in `config['plugins']`, so a `.m` file in a project without the plugin stays data. `facts.py` says so. Write also whether a Python public's `body:` key covers the privates it reaches (it is read at `reader.py` `_owner_hash`), since MATLAB inherits that answer.
2. **The reader's scanner.** `languages/matlab/reader.py`, pure Python, no MATLAB, the 2 MiB limit from `facts.py`. It removes comments and finds definitions by the proposal's rules: `%` lines, `%{`/`%}` alone on a line, text after `...`; a `'` is a transpose only after a non-keyword identifier, `)`, `]`, `}`, `.` or another transpose; command-syntax and `!` lines are code; block openers counted against `end` with `end` inside `()` or `{}` an index; a file with no closing `end`s runs each function to the next; an unbalanced count refuses the file. Where unsure it keeps text as code or refuses.
3. **The facts.** The same reader fills the fields in `facts.py` for MATLAB. Definitions: function-file first function public, locals private, nested functions with their parent; `classdef` methods public unless `Access = private`, with the header, `properties`, `events`, `enumeration` and `Abstract` signatures as the shared part (a file-level unit); `@Class/` method files as function files; a script file is its file-level unit. Uses: names in a definition's text, plus a literal equal to a definition's name. Declarations are read before comments are stripped: the file header's `Promises:`, `Guards:`, `Calls:` and a definition's help-block `Promises:` become promise digests, so a promise edit changes a key and other help text does not. `Calls:` travels in one new field, `calls` (a language-neutral declared call, named in the proposal's point 2; Python's `commands` means CLI apps and is not reused), added to `facts.py` with the file list below. `matlab_declarations`, `FileDeclarations` and the comment scan move from `core/plugins.py` into the reader (one comment parser; header rules unchanged); `Plugin.declarations` is retired, the core reads `guards` and `calls` from facts, and the MATLAB runner imports `matlab_declarations` from the reader (its calls at `test_graph_matlab.py` lines 184 and 197, now `languages/matlab/runner.py` after plan 2).
4. **The core over MATLAB facts.** `.m` files of an enabled plugin join the code index. The core gets one generic change: `_index_guards` resolves a guard `path::name` to that definition when the path is a code file and the name one of its definitions, and falls back to the file with an unresolved-guard report otherwise (as a Python name does). It applies to every language; the core gets no MATLAB branch. The plugin copies of rules the core now applies to MATLAB are retired as step 1 lists them. Keys for `Calls:` (`plugin:promise:`) and the setup entry stay as they are. If a #116 behavior cannot come out of core rules over fields, stop and ask the Maintainer; do not add a MATLAB branch.
5. **Install, docs, changelog.** `install/_scaffold/config.py` (a high-risk surface; cite by name, other writers have uncommitted changes there): one row for `reader.py`, its twin, the lock and manifests by their maintained command. `dev/modules/test-graph.md` and its twin (and the base copy by the lock command): the MATLAB reader, method guards (`path/File.m::name`) and its limits (reach by name and by string literal, inside one file; a helper in another file is reached only through a path guard or `Calls:`, as today, so parity is not cross-file reach; inherited methods not followed; a variable named like a local function counts as a use, which only over-selects). One sentence in `dev/rules/testing.md` line 13's paragraph: an edit to comments or blank lines changes no key in Python or MATLAB. One `### Major changes` line in `CHANGELOG.md`, saying saved MATLAB results rerun once. The closing commit message says `Closes #116`. Prose by exact replacement.

**Files edited** (each with its `templates/modules/default-on/_graph/` twin where it has one): `core/select.py`, `core/coverage.py`, `core/plugins.py`, `core/facts.py`, `languages/__init__.py`, `languages/matlab/runner.py` (plan 2's file), `install/_scaffold/config.py`, `dev/.cairn/cairn-lock.yml`. Tests whose text uses the plugin names change: `tests/test_test_graph_port.py` and `tests/test_reference_model_graph.py`.

Doctrine surface: the module page, `testing.md` and the changelog; no `AGENTS.md` change.

**Order against MATLAB runs.** Plans 2 and 3 both land before any licensed run (proposal Response 5), so MATLAB evidence reruns once. No MATLAB run starts in this plan; the closeout hands the Maintainer the host, file list and time for the one rerun.

## Scope check

The same as plan 3 in the proposal and its Responses. Choices that are this plan's: guard resolution of `path::name` is generic core code, not a MATLAB hook; MATLAB behavior beyond the proposal's list (a language feature the reader does not model) is kept as code, never dropped; and the runner is untouched.

## Shown working

- A permanent reader test (the third proposed path), with a `Guards:` list, no MATLAB needed. One parameterized check of the reader's hard cases: `%` inside a char and a string, a transpose after `x`, `)`, `]` and `'`, `case 'a%b'`, `[a 'b%']`, `disp 'x%'`, a `%{` block, a `...` comment, a `!` line, `disp("a...b")` (not a continuation), a `classdef` with `properties`, `enumeration` and `methods` blocks each closed by `end`, `x(end)`, a file with no `end`s, an unbalanced file refused. Then selection rows on synthetic trees through `select_tests` and `result_keys`: a help-text edit changes no key and selects nothing; a `Promises:` or `Guards:` edit selects; a method edit selects only that method's guards; a private method or local function edit selects the guards of the publics that reach it (by name and by `feval('helper')`); an unreached local selects nothing; a `properties` edit selects every guard of the file; a `path/File.m::name` guard resolves and a missing name is reported unresolved; a setup-file edit selects every MATLAB test; a `Calls:` edit changes its `plugin:promise:` key; a `.m` file with the plugin off is data.
- The proposal's comparison, rerun for Python only, over the same commit pairs as plan 1b: every Python `select_tests` and `result_keys` result matches the pre-plan head, since step 4 edits shared code. The reference model's MATLAB pairs are expected to differ in MATLAB tests only: `plugin:test:` and `plugin:file:` give way to `test:`, `guards:`, `file:`, `body:` and `promise:` keys, and `plugin:promise:` and the setup `plugin:file:` stay; a difference in any Python test's keys, or any selection other than MATLAB's, stops the plan. Temporary, not committed.
- The reference model's `.m` files run through the reader: none is refused except by design, and each definition count matches a hand count of five files named in the closeout.
- The graph's own tests, plain `pytest` in the cairn env, run by file: `test_test_graph_port.py`, `test_test_graph_store.py`, `contract/test_test_graph_roster.py`, `test_reference_model_graph.py` (the checks that need no licence), `test_scaffold.py`. If more than ten files are needed, the list goes to the Maintainer with host and time first.
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: any MATLAB run (licence), Linux and Windows (release certification), a Security Review (standard tier; no reader executes project code).

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

The plan is the right shape (one reader, the core gets no MATLAB branch), but four gaps would stop the build partway: the file list is short, `reader_for` has no way to learn the configuration, the setup-file guard has no home once the plugin guard path is retired, and `Calls:` has no field to travel in. I read the plan, `facts.py`, `core/coverage.py`, `core/select.py`, `core/plugins.py`, `languages/__init__.py` and plan 2, and ran no test. Findings (six):

1. **Proposed paths omit most of what the steps edit.** Only three paths are listed. Steps 2 to 5 also edit `core/select.py` (`_plugin_declarations`, `_plugin_test_guards`, `_edited_owner_tests`, `_add_plugin_keys`), `core/coverage.py` (`_index_guards` and its `plugin_guards` argument), `core/plugins.py` (`matlab_declarations` moves out), `languages/__init__.py` (`reader_for`), `core/facts.py` (its docstring says "Today's one code reader is Python's"), the plan 2 MATLAB runner (it calls `matlab_declarations(...).calls` today, `test_graph_matlab.py` lines 184 and 197, so its import changes), the `templates/modules/default-on/_graph/` twins of each, `install/_scaffold/config.py`, `dev/modules/test-graph.md` with twin and base copy, `dev/rules/testing.md` and `CHANGELOG.md`. Fix: list them, so claims and `claim_check` cover them; say which existing tests change (`test_test_graph_port.py` and `test_reference_model_graph.py` use the plugin names).
2. **`reader_for(path)` cannot answer "plugin on".** Step 1 says it "takes the configuration", but it takes a path only, caches the readers in a process-wide `_READERS` list, and `facts.py` states it takes no configuration. It has five callers under `dev/tools` (the `_code_reader` and `_document_reader` helpers in `select.py` among them). Fix: choose one and write it in step 1. Either (a) pass `config` through those five callers and keep `_READERS` configuration-free (the MATLAB reader's `handles(path)` stays suffix-only and the core skips `.m` when the plugin is off), or (b) change the signature and state how the cache is keyed. A `.m` file in a project without the plugin must stay data; add that case to the reader test.
3. **The setup-file guard has no home.** `_plugin_test_guards` adds `config['plugins'][name]['setup']` to every native test, and `_add_plugin_keys` turns it into a `plugin:file:` key (this is what makes a setup edit rerun MATLAB tests). Step 1 lists `_plugin_test_guards` and the `plugin_guards` argument as candidates to retire; step 4 says the setup entry "stays". The two cannot both hold unless a named place keeps it. Fix: say in step 1 whether the setup guard moves into the core as a config-driven guard (not a reader fact) or stays in a reduced `_plugin_test_guards`, and add a selection row to "Shown working": a setup edit selects every MATLAB test.
4. **`Calls:` has no field.** `declaration.calls` is read by `_add_plugin_keys` for the `plugin:promise:` keys, and `facts.py` lists no `calls` field (its nearest is `commands`, "declared calls"). The plan keeps those keys but step 3 fills only `Promises:` and `Guards:` into facts. Fix: name the field that carries `Calls:` (reuse `commands` if its meaning fits, else say a field is added and why), and say the runner imports `matlab_declarations` from the reader (a runner imports from the reader and core, never the reverse). Say whether `FileDeclarations` and `Plugin.declarations` are retired with it.
5. **Reach is by name inside one file; state what that means for other files and for variables.** MATLAB has no imports, so the reader cannot link a call in `a.m` to a function in `b.m`; the reach rule has nothing like Python's `imports`. Step 3's limits (module page) should say that a cross-file helper is reached only through a path guard or `Calls:`, which is what MATLAB has today, so no one reads "parity" as cross-file reach. Name matching also treats a variable or struct field called like a local function as a use. That only over-selects, which is the safe direction, so state it as a limit; no change to the plan beyond the sentence.
6. **Two proof gaps, and length.** (a) The Python comparison says any difference other than MATLAB `plugin:`, `file:` and `body:` keys stops the plan; MATLAB tests will also gain `test:`, `guards:` and `promise:` keys and lose the `plugin:` families, so the check as written would stop on a correct build. List the expected key families. (b) The reader test omits `...` inside a string (`disp("a...b")`, where it is not a continuation) and a `classdef` whose methods block uses `end` with `properties` and `enumeration` blocks, the two places a block count most often goes wrong; add both rows. The plan is 1,302 words against the 1,000-word target; fixing 1 to 4 will add some, so trim the "What exists" list (the Python-path bullet restates facts the reader of plan 1b already knows).

Not findings: stopping and asking when a #116 behavior needs a MATLAB branch is right; reading declarations before comments are stripped is right; the Security Review omission is right for standard tier, since the reader only scans text.

**Foundations** (one line each):

1. **What already exists?** The Python reader, the facts contract and `_changed_definitions` are reused whole; finding 4 is where a MATLAB fact has no existing field.
2. **Is the arc complete?** Nearly: the file list (1), `reader_for` (2), the setup guard (3) and the `Calls:` field (4) are the gaps.
3. **Is there a simpler set of changes?** No; a second code reader behind the same facts is the smallest route to method guards, and finding 2(a) keeps the lookup change small.

Not run: any test, any reader code, the comparison.

## Plan review dispositions -- Claude (Plan author) -- 2026-12-08

1. Accepted: step 5 lists the edited files, twins and changed tests.
2. Accepted, option (a): `reader_for` and its cache stay configuration-free; the core's callers skip `.m` unless the plugin is on; a plugin-off row is in the reader test.
3. Accepted: a reduced `_plugin_test_guards` keeps the setup guard, config-driven; a setup-edit row is added.
4. Accepted: a new `calls` field in `facts.py`; `matlab_declarations` and `FileDeclarations` move to the reader, `Plugin.declarations` is retired, the runner imports from the reader.
5. Accepted: the limits sentence names cross-file reach and variable over-selection.
6. Accepted: the expected key families are listed, and the string-`...` and `classdef` rows are added. The "What exists" list is trimmed; the plan is still over the length target by the additions.

## Code review -- Claude (Code reviewer) -- 2026-12-08

The build does what the plan asks: one MATLAB reader, no MATLAB branch in the core, and Python behavior unchanged. I read commit 529523b6f and ran no test file and no MATLAB. I did run the plan's comparison script (plan 1b's tools, old head `HEAD^` against new head) and some one-off selection probes on a copy of the reference model. Findings (three, none blocking):

1. **The changelog says more than the code does for a private body edit.** The `CHANGELOG.md` line says "a private method or local function selects the tests of the public definitions that reach it". Measured: a body edit to the local function `boundary_terms` in the reference model changes only the `body:` key of a test that guards `boundary_terms` itself; a test guarding the public `groundwater_solve` that calls it keeps every key and is not selected. Python does the same: a body edit to a private `_g` that a guarded public `f` calls changed no key and selected nothing (a public body edit did select). The reach rule applies when a `Promises:` list changes, which is what the module page says ("A change to the promise of a private method or local function") and what the reader test checks. Satisfier: add "promise" to the changelog sentence, or say a private body edit selects only tests that guard it by name.
2. **A comment-only edit to the setup file still reruns every MATLAB test.** The setup file sits outside the code roots, so the core reads no reader digest for it and its `file:setup_groundwater.m` key is the Git blob. I appended `% x` to the reference model's setup file: `file:` changed in all four tests (`plugin:file:` did not). `testing.md` and the module page say a comment edit changes no key in MATLAB. This only over-reruns, so it is the safe direction. Satisfier: one clause on the module page that the setup file is hashed whole, or leave as is and accept.
3. **The plan's records are missing.** The plan asks step 1 to write the reader-call inventory and the retired, kept and changed rows, and to say whether a Python public's `body:` key covers the privates it reaches; and the closeout to name five files for a hand count and give the host, file list and time for the one MATLAB rerun. The commit adds none of these (its message is two lines). The Python answer, measured above, is "no: its own lines only". Hand count I did: all 11 reference-model `.m` files read, none refused, and the `function` line counts match the reader's definition counts (for example `groundwater_solve.m` 3, `testSteady.m` 10, `testTransient.m` 5, `groundwater_run.m` 2, `testPublic.m` 2). Satisfier: a short closeout section with the inventory, those five counts and the rerun line.

Comparison results (the plan's gate):
- Python: all 50 commit pairs of plan 1b give identical `select_tests` (both worktree modes) and `result_keys` before and after this commit.
- Reference-model MATLAB history (6 pairs): every MATLAB test loses `plugin:test:` and the guard `plugin:file:` entries and gains `test:`, `guards:`, `body:`/`file:`/`data:`/`promise:` entries; `plugin:file:` for the setup file stays but its value is now the comment-free digest. Selection changed only toward fewer false reruns: a comment-only edit selects nothing (it selected `testPublic` before), the `unverified` and `unguarded` reports for the unchanged tests are gone, and a guard-list edit now shows as `guard_only`. A body edit still selects all four tests (they path-guard the file), and a deleted guarded source still selects its test. No Python test's keys differ and no selection other than MATLAB's differs.
- Probes on the reference model: a help-text or inline-comment edit selects nothing; a promise edit, a local-function body edit and a setup edit select the guarding tests; a `path::name` guard resolves, selects only the member's test on a body edit, and a missing name stays `guard:` unresolved.

Read and found sound: `_index_guards` resolves `path::name` for every language and falls to the unresolved report otherwise; `_code_reader(path, config)` is the only gate and every other `reader_for` caller is behind it; the runner reads the file part of a `path::name` guard; `Plugin.declarations`, `_plugin_declarations` and the plugin copy of the comment scan are gone with no leftover caller (`git grep`); every `_graph` file and the module page are byte-identical to their twins; the install row is in place. Reader probes (abstract-free classdef with `properties`, `events`, `enumeration` and private `methods`, nested functions, `arguments`, no-`end` files, `x(end)`, transposes, `case 'a%b'`, `[a 'b%']`, `disp 'x%'`, `%{` blocks) gave the expected definitions and public/private split.

Not run: every test file (including the new reader test), any MATLAB run, Linux and Windows, `tests/check_cairn.py`, a Security Review (standard tier).

## Code review dispositions -- Claude (Implementer) -- 2026-12-08

1. Accepted: the CHANGELOG sentence now says a change to the *promise* of a private method or local function selects the tests of the publics that reach it. A private body edit selects only the tests that guard it, in Python and MATLAB alike.
2. Accepted, lighter course: the module page and its twin say the setup file is hashed whole, so a comment edit to it reruns every MATLAB test. The over-rerun is the safe direction; no code change. The lock hash for the page follows.
3. Accepted: the records follow.

## Closeout

**Step 1 answers.**
- Reader calls the core makes: `handles`, `module_name`, `summarize`, `definition_digests`, `block_digests`, `file_digest`, `source_layout`, `lines_hash`, `line_groups`, `owner_hash`, `test_hash`, `guard_declaration`, `declared_input`, `normalize_newlines`. MATLAB answers the Python-only calls neutrally: `fixture_kinds`, `plugin_candidates`, `is_special`, `is_support` and `is_package_init` return empty or false.
- Retired: `Plugin.declarations`, `_plugin_declarations`, the plugin copy of the comment scan, the `plugin:test:` keys, the per-guard `plugin:file:` keys, and the plugin `edited` augmentation in `select_tests`.
- Kept: the setup-file guard (`_plugin_test_guards`, reduced to the config-driven setup entry; key `plugin:file:setup`) and the `Calls:` key (`plugin:promise:`, now from the new `calls` fact).
- Changed: `_code_reader(path, config)` skips a reader whose `PLUGIN` is not enabled; `_index_guards` resolves `path::name` for every language; the runner reads only the file part of a guard.
- A Python public's `body:` key covers only its own lines, not the privates it reaches (measured; the reviewer confirmed). A private edit reaches the publics through the private's promise. MATLAB inherits this.

**Hand count.** The five files: `groundwater_solve.m` 3, `testSteady.m` 10, `testTransient.m` 5, `groundwater_run.m` 2, `test_graph_matlab_runner.m` 3 (implementer); the reviewer counted `testPublic.m` 2 and read all 11 reference-model `.m` files with none refused. Each count matches the reader's definition count.

**The one licensed MATLAB rerun (for the Maintainer's yes).** Host: the Mac with the installed MATLAB launcher. Files: the MATLAB tests of `reference-model/matlab` (the five `test*.m` files in that folder's `tests` directory, as the graph selects them; the reviewer saw four selected), run through the graph runner so the result is recorded. Time: not measured by me; I have no earlier run time to cite, so the Maintainer should supply or accept the estimate at the batch. Saved MATLAB results rerun once because their keys changed; no MATLAB run was started here.

**Held runs (batch follows).** `test_test_graph_port.py`, `test_test_graph_store.py`, `contract/test_test_graph_roster.py`, `test_reference_model_graph.py`, `test_scaffold.py`, `test_test_graph_matlab_reader.py`; `tests/check_cairn.py`; the base-copy refresh of the module page at release.

**Batch-run fix (2026-12-08): roster tiers.** `tests/contract/test_test_graph_roster.py::test_every_cairn_test_file_is_in_exactly_one_tier` named three test files with no tier: `test_test_graph_matlab_reader` (this plan; unit), `test_forge_label_tool` (workflow) and `test_meter_split` (integration), each added to `pyproject.toml`'s `[tool.test_graph_roster]` with the other plans' files. Behind it sat a pattern that places no file, `test_upgrade_documentation_plan_moved`, whose test was removed in `b218efc09`; it is gone from the workflow tier.

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. This closes every Remaining line above that waits on the batch run; no test was run for the archive.

The one licensed MATLAB rerun (saved MATLAB results rerun once because their keys changed) ran on the Mac at 87feb6360, in the reference-run repository: 5 of 5 files green, the 4 stale ones and the canary. A later preview after refreshing the tools to f63edb3ba found none stale. Nothing remains.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 10885 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | claude-opus-5-5 | high | 34 | 2638559.2 | 3457.4 s | unknown |
| closeout | claude-sonnet-5-5 | medium | 8 | 219116.2 | 3457.4 s | unknown |
| 5 | claude-sonnet-5-5 | medium | 15 | 462033.9 | none | unknown |
| code review | claude-opus-5-5 | high | 21 | 1428411.4 | none | unknown |
| code-review | claude-sonnet-5-5 | medium | 2 | 58037.4 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 67 | 2109659.1 | none | unknown |
| implement | claude-opus-5-5 | high | 4 | 284437.8 | none | unknown |
| 1 | claude-sonnet-5-5 | medium | 88 | 4786021 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 13 | 298575.6 | none | unknown |
| revise plan | claude-opus-5-5 | high | 4 | 259947.8 | none | unknown |
| revise plan | claude-sonnet-5-5 | medium | 2 | 47448.3 | none | unknown |
| write plan | claude-sonnet-5-5 | medium | 5 | 132581.6 | none | unknown |
| plan review | claude-opus-5-5 | high | 4 | 237513 | none | unknown |
| plan-review | claude-sonnet-5-5 | medium | 2 | 33572.8 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 9 | 256431.7 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 3 | claude-sonnet-5-5 | medium | 7 | 220530 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 3 | claude-opus-5-5 | high | 3 | 180895.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 2 | claude-opus-5-5 | high | 3 | 169291.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 2 | claude-sonnet-5-5 | medium | 10 | 290330.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 1b | claude-opus-5-5 | high | 3 | 142666.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 1b | claude-sonnet-5-5 | medium | 9 | 282591.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; plan 1a authoring | claude-opus-5-5 | high | 3 | 161211.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; plan 1a authoring | claude-sonnet-5-5 | medium | 17 | 557351.9 | none | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
