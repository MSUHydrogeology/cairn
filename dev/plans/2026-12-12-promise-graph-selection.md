# Plan: Make the promise graph select as designed

**Source proposal**: dev/proposals/archive/2026-12-12-claude-promise-graph-selection.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

Product-code tests are selected only through their `Guards:` lists, a function promise change also reaches the guards of its direct callers (including callers that load the file by a literal path), and a test with no guard list never reuses a saved pass.

## What exists

Read at `7cbd8892e`. Every file under `dev/tools/_test_graph/` and `dev/tools/test_graph.py` has a byte-identical twin under `templates/modules/default-on/`; edit the dev copy, copy it over, compare.

- **Import reach lives in three helpers** of `core/select.py`: `guards()` (line 1443) adds `importers`, `classInheritors` and `_command_guards` to the explicit terms; `_module_guards` (1485) adds every importer; `_opaque_guards` (1593) adds every test whose `rawModules` hold the module, minus the trusted list (`_trusts_list`, 1582). The other selection helpers and `result_keys` reach tests through these three, so narrowing them narrows selection and result keys together.
- **Tests-root support code** (helpers, conftests, plugin modules) uses the same helpers; tests use their helpers without guarding them (`helper-edit`, `conftest-*` cases in `tests/unit/test_test_graph_select.py`).
- **Promise units.** `_declared_guards` (1866) handles a function block (`name#promises`) and the top-of-file block (`@__promises__`). For an added block, `select_tests` reads only the newer side but still spreads to callers.
- **Callers.** `users()` (1632) finds direct users through imports and module aliases. It cannot see `_session/shared.py` `_load_git_read_helper`, which loads `git_read.py` from `tool_folder()` plus the literal `"git_read.py"`. Its callers write `_load_git_read_helper().run_git(...)` or bind the result and read `.run_git`. 129 tracked Python files load a file by path (`spec_from_file_location`, `run_path`, `load_source`).
- **Trusted list:** `select_tests` (`trusted`), `_print_selection`, `cli.py` `--long` (its only use), two usage lines, one selector test.
- **Coverage.** `core/coverage.py` `_inventory` prints `missing-file-promise` for every code file without a top-of-file block. `_guard_class` uses `guards(promises=False)` and `_module_guards` to label import-only coverage.
- **Saved passes.** Staleness is `key_mismatch` in `store.py`. A key value of `unresolved` always differs. For native tests, `store._unverified_inputs` also treats any always-differing entry as an unverified input and records nothing.
- **Reader facts.** `python/reader.py` builds `refs` per definition with `_refs`; `languages/__init__.py` `FACTS_FORMAT = 3` must rise when a fact is added. All 165 Cairn test files carry `Guards:`.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `select._import_reach(index, path, qualName)` | Private. The tests that reach a definition by import, inheritance or a named command. Moved out of `guards()` unchanged; called for tests-root paths and by coverage's `import-only` label. |
| `select._load_holders(index)` | Private, built once per index. Returns `{(path, holder): loaded paths}`. It resolves each load literal against the holder file's folder, then each enclosing folder up to the root, and keeps the first tracked code file. New: no existing resolver resolves a bare file name against enclosing folders. |
| `python/reader._load_literals(node)` | Private. Returns the string literals ending in `.py` in one definition's own text, docstrings aside, only when that text calls `spec_from_file_location`, `run_path` or `load_source`; otherwise none. New, written beside `_refs`. |

Removed: `_trusts_list`, the `trusted` result key, `select --long`. Changed public promises: `guards`, `users`, `select_tests`, `result_keys`, `failure_spread`, `coverage.report`.

## The work

Declare each step (`intent.py stage --plan dev/plans/2026-12-12-promise-graph-selection.md --step <n>`) and claim its files first. The retire-certify plan also edits `store.py`, `cli.py`, `test_graph.py`, both rule files and the module page: start from their latest committed state.

1. **Guards only, outside the tests root** (`core/select.py`). `guards()` returns the explicit terms (member guards and promised names). It adds `_import_reach` only for a path under the tests root. `_module_guards` keeps its importer loop only for tests-root paths. `_opaque_guards` becomes `_module_guards` plus tests whose list names the module, and keeps `rawModules` only for tests-root paths. Remove the `skipped` parameter. In `_export_guards`, drop the `uses_export(summary)` test term and keep the Guards-name term and callers. The import-based fallback for unguarded tests goes with these terms. Other callers: `failure_spread` (line 2873) narrows with `guards()` and is listed as a changed promise. The package `__getattr__` branch of `_definition_guards` (line 1554) keeps import reach only under the tests root; elsewhere `__getattr__` is an ordinary definition. In `coverage.py`, `_guard_class` and `_candidates` (line 242) call `_import_reach` for the `import` label, and `_candidates`' whole-file branch keeps reading imports for that label. The `caller` route uses only the explicit guards of `users()`, as selection does. Coverage still shows import reach, but it never selects.
2. **Promise changes, one call deep** (`core/select.py`). Keep the function-block rule: the block's guards plus `_spread_guards` of its direct users, with a private user standing for the public definitions of its own file that reach it, as today. A block with status `added` selects only the function's guards. A top-of-file block change selects only tests whose list names the file, an enclosing folder or the module's dotted name; narrow `_names_module` to exactly that and reuse it. Remove `_trusts_list`. `result_keys` already calls `_declared_guards`, so keys follow selection.
3. **Literal-path callers** (`languages/python/reader.py`, `core/facts.py`, `languages/__init__.py`, `core/select.py`). The reader records a new fact, `loads`: `{definition: load literals}` from `_load_literals`, so only a definition that calls a path loader holds load literals. A literal used for any other purpose, such as a subprocess program (the direct-use guards plan's `program` label) or `'__init__.py'` in `select.load_config`, records nothing. Document it in `facts.py` and raise `FACTS_FORMAT` to 4. In `users()`, a holder works like a module alias. A definition uses top-level name N of loaded file F when its own text names N and names a holder of F: the holder itself, a holder in its own file, or a holder it imports by name. Not linked: a literal bound at module level, a name read by string key (`run_path(...)["name"]`), and a computed path. Callers of those carry a guard. No by-file fallback is used.
4. **Top-of-file blocks in coverage** (`core/coverage.py`). `missing-file-promise` is printed only for a code file with no functions or classes. Keep the other rows.
5. **Unlinked tests** (`core/select.py`, `core/store.py`). `result_keys` gives a test whose list names nothing an entry `unlinked:<path>` with value `unresolved`. This is a test with no `Guards:` list, or one whose entries are all unreadable. Its saved pass then never matches, and `status` names the entry as the stale reason. `store._unverified_inputs` ignores that entry, so a native test without guards still records its run. `select` does not add unlinked tests to its selection.
6. **Remove the trusted list** (`core/select.py`, `core/cli.py`, `test_graph.py`). Remove the `trusted` result, its print and `--long`, and update both usage lines.
7. **Words.** In `dev/rules/testing.md` > "Link the check to what it guards" and its shipped source `templates/core/dev/rules/testing.md` > "Link the test to what it guards", state the model in the selector's terms: code edits rerun the tests whose guards name the changed function or file; a function promise change also reruns its direct callers' guards, a literal-path loader counting; an unguarded helper edit reruns nothing and is checked with temporary tests kept out of the repository; a test with no `Guards:` list is unlinked and reruns until it has one. In both files' "Where promises live" section, replace "a module-level list can own a shared contract" with the top-of-file rule. In both guard sections, rewrite the whole-file sentence ("carries its own promise block"). It becomes: a file guarded whole states what its guarding tests check on its functions, or in a top-of-file block if it has none. In `dev/rules/testing.md` only, remove the import sentence; the shipped file has none. The direct-use guards plan edits the same guard sections after this plan lands. Rewrite `dev/modules/test-graph.md` lines 11–16 and its twin to match. Refresh the edited files' rows in `dev/.cairn/cairn-lock.yml`; `python install/verify_integrity.py --target .` must say OK. Doctrine surface: the testing rule and the module page; no `AGENTS.md` change.
8. **Existing tests.** In `tests/unit/test_test_graph_select.py`, rewrite `test_a_module_promise_edit_skips_importers_whose_guards_list_names_something_else` to the top-of-file rule. In the key-parity check, leave unlinked tests out of `stale - selected`. Move `module-block` to the top-of-file block of the fixture's `whole` module. Give `test_facade` a guard so that `all-entry-lost` and `export-rebound` still select. Change other graph test cases that fail only because they expected import or inheritance reach, and say in the commit which ones. Add no test.
9. **Measure and close.** Run the measurement round and the scratch checks below. Add a `CHANGELOG.md` entry, then hand off with `test_graph.py coverage B F`.

## Scope check

Same as the proposal. Its paths name `select.py`, its readers, the rule, the module page and the lock. This plan also edits `coverage.py` (item 4 requires it), `cli.py` and `test_graph.py` (the `--long` option exists only for the trusted list), `store.py` (one exclusion, so item 5 does not stop native tests from recording) and `facts.py`/`languages/__init__.py` (the new fact). Two readings for review:
- Import reach stays for tests-root support code, because the proposal concerns product code.
- "Fixed literal path" means a literal file name, in a definition that calls a path loader, resolved from the loader's folder upward. Only that reading reaches the `git_read.py` case the proposal names.

## Shown working

- **Measurement round.** B is the commit before the first implementation commit; F is the commit that completes it. Rebuild step 13's covered set at S (`e63dc66dd`) by its rule, and keep the files that still exist. On B and on F, make edits A, B and P as throwaway plumbing commits (step 13's recipe; no checkout or hook) and run `python -B dev/tools/test_graph.py select <base> <edit>` eight at a time with Cairn Python. Edit P adds one sentence to the first function-level `Promises:` block of each Python file. Per edit kind, record the median, mean, counts at three or fewer and above ten, and the 15 largest selections with their guards, beside step 13's S and F. Record `git diff --stat B F -- tests/` so a guard change by other work is not read as a selector effect. The script stays in scratch.
- **Scratch checks, not kept:** the five listed in the proposal's Evidence section, run with `select` and `status` on throwaway commits of `templates/skills/_lib/git_read.py` and a scratch test without a list.
- **Existing tests.** Commit first, then run `python -B dev/tools/test_graph.py run --files <list>`. The list is the test files `select B HEAD` names, so it includes `tests/unit/test_test_graph_select.py`. If it has more than ten files, ask for the count first. Also confirm the twins are byte-identical, `python tests/check_cairn.py` passes, and `verify_integrity` says OK.

## Plan review -- Claude Opus 5.5 (independent Reviewer) -- 2026-12-12

**Finding 1 (design, item 3):** `_load_literals` takes every `.py` literal, not only literals that are loaded. A scratch AST probe found 172 non-test functions with such a literal; only 47 also call `spec_from_file_location`, `run_path` or `load_source`. Examples: `select.load_config` holds `'__init__.py'`, which the upward resolver maps to a package init. `handoff.prune_intents` runs `intent.py` as a subprocess. Edit P would measure these links, not path loading. Satisfier: count literals only in a definition that calls one of those loaders. Or state the wider rule and report the extra links.

**Finding 2 (consistency, item 1):** Some callers that item 1 narrows are not named. After item 1, coverage `_candidates` calls `guards(promises=False)` (`coverage.py:248`, `:260`) and gets nothing for product code. Its whole-file branch (`:251–254`) still reads imports. `failure_spread` (`select.py:2904`) narrows, but the plan does not list it as a changed promise. The package `__getattr__` branch (`:1554`) keeps import reach. Satisfier: for each, say whether it narrows or calls `_import_reach`. List `failure_spread` as a changed promise.

**Finding 3 (drift, item 7):** Both rule files say a file guarded whole "carries its own promise block". `dev/rules/testing.md:33` says that block is a module docstring. Item 4 forbids one in a file with symbols such as `git_read.py`. The shipped rule has no import sentence. Its module-level sentence is under "Where promises live" (line 53). Satisfier: item 7 rewrites the whole-file sentence in both files and names the shipped sections correctly.

**Finding 4 (claims):** `claim_check.py` has had one hard flag since before this review: line 47 cites a fixture path that exists only inside the selector test. Satisfier: mark it as a fixture or add a `claim-check-allow` line.

I checked the cited line numbers, counts (129, 165), twins and test names at `420d30c31`; all match. I ran no tests.

**Foundations:**

1. **What already exists?** Coupling's `missing_promises` (`coupling.py:147`) is the unlinked test. `key_mismatch` already treats `unresolved` as stale.
2. **Is the arc complete?** Yes, apart from Findings 2 and 3.
3. **Is there a simpler set of changes, including fewer tests?** Scope literals to loader calls. No tests added.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-12

1. Accepted. `_load_literals` now records literals only in a definition that calls `spec_from_file_location`, `run_path` or `load_source`. Item 3 says a subprocess program or a non-loading literal records nothing. The scope reading matches.
2. Accepted. Item 1 now names each caller. `failure_spread` narrows and is listed as a changed promise. The package `__getattr__` branch keeps import reach only under the tests root. Coverage's `_guard_class` and `_candidates` take the `import` label from `_import_reach` and from the existing whole-file import branch. The `caller` route uses only explicit guards.
3. Accepted. Item 7 names "Where promises live" and the guard section in both files. It rewrites the whole-file sentence in both, and removes the import sentence only from `dev/rules/testing.md`.
4. Accepted. Item 8 now names the fixture module without a repository path; `claim_check` exits 0.
