# Plan: Make the promise graph select as designed

**Source proposal**: dev/proposals/archive/2026-12-12-claude-promise-graph-selection.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

A test with a `Guards:` list is selected for product code only through that list, a function promise change also reaches the guards of its direct callers (including callers that load the file by a literal path), and a test with no list keeps its language reader's default selection (item 5, as changed after landing).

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

Declare each step (`intent.py stage --plan dev/plans/archive/2026-12-12-promise-graph-selection.md --step <n>`) and claim its files first. The retire-certify plan also edits `store.py`, `cli.py`, `test_graph.py`, both rule files and the module page: start from their latest committed state.

1. **Guards only, outside the tests root** (`core/select.py`). `guards()` returns the explicit terms (member guards and promised names). It adds `_import_reach` only for a path under the tests root. `_module_guards` keeps its importer loop only for tests-root paths. `_opaque_guards` becomes `_module_guards` plus tests whose list names the module, and keeps `rawModules` only for tests-root paths. Remove the `skipped` parameter. In `_export_guards`, drop the `uses_export(summary)` test term and keep the Guards-name term and callers. The import-based fallback for unguarded tests goes with these terms. Other callers: `failure_spread` (line 2873) narrows with `guards()` and is listed as a changed promise. The package `__getattr__` branch of `_definition_guards` (line 1554) keeps import reach only under the tests root; elsewhere `__getattr__` is an ordinary definition. In `coverage.py`, `_guard_class` and `_candidates` (line 242) call `_import_reach` for the `import` label, and `_candidates`' whole-file branch keeps reading imports for that label. The `caller` route uses only the explicit guards of `users()`, as selection does. Coverage still shows import reach, but it never selects.
2. **Promise changes, one call deep** (`core/select.py`). Keep the function-block rule: the block's guards plus `_spread_guards` of its direct users, with a private user standing for the public definitions of its own file that reach it, as today. `_spread_guards` also counts the whole-file and folder guards of each user's file; the Maintainer approved this after the measurement round: "Yes, approve counting the caller file guards". A block with status `added` selects only the function's guards. A top-of-file block change selects only tests whose list names the file, an enclosing folder or the module's dotted name; narrow `_names_module` to exactly that and reuse it. Remove `_trusts_list`. `result_keys` already calls `_declared_guards`, so keys follow selection.
3. **Literal-path callers** (`languages/python/reader.py`, `core/facts.py`, `languages/__init__.py`, `core/select.py`). The reader records a new fact, `loads`: `{definition: load literals}` from `_load_literals`, so only a definition that calls a path loader holds load literals. A literal used for any other purpose, such as a subprocess program (the direct-use guards plan's `program` label) or `'__init__.py'` in `select.load_config`, records nothing. Document it in `facts.py` and raise `FACTS_FORMAT` to 4. In `users()`, a holder works like a module alias. A definition uses top-level name N of loaded file F when its own text names N and names a holder of F: the holder itself, a holder in its own file, or a holder it imports by name. Not linked: a literal bound at module level, a name read by string key (`run_path(...)["name"]`), and a computed path. Callers of those carry a guard. No by-file fallback is used.
4. **Top-of-file blocks in coverage** (`core/coverage.py`). `missing-file-promise` is printed only for a code file with no functions or classes. Keep the other rows.
5. **Unlinked tests** (`core/select.py`, `core/store.py`). Replaced after landing: see "Maintainer change after landing". As first built, `result_keys` gave a test whose list names nothing an entry `unlinked:<path>` with value `unresolved`. This is a test with no `Guards:` list, or one whose entries are all unreadable. Its saved pass then never matches, and `status` names the entry as the stale reason. `store._unverified_inputs` ignores that entry, so a native test without guards still records its run. `select` does not add unlinked tests to its selection.
6. **Remove the trusted list** (`core/select.py`, `core/cli.py`, `test_graph.py`). Remove the `trusted` result, its print and `--long`, and update both usage lines.
7. **Words.** In `dev/rules/testing.md` > "Link the check to what it guards" and its shipped source `templates/core/dev/rules/testing.md` > "Link the test to what it guards", state the model in the selector's terms: code edits rerun the tests whose guards name the changed function or file; a function promise change also reruns its direct callers' guards, a literal-path loader counting; an unguarded helper edit reruns nothing and is checked with temporary tests kept out of the repository; a test with no `Guards:` list falls back on its language's default links (an import, call or include of the changed code reruns it; changed after landing, see below). In both files' "Where promises live" section, replace "a module-level list can own a shared contract" with the top-of-file rule. In both guard sections, rewrite the whole-file sentence ("carries its own promise block"). It becomes: a file guarded whole states what its guarding tests check on its functions, or in a top-of-file block if it has none. In `dev/rules/testing.md` only, remove the import sentence; the shipped file has none. The direct-use guards plan edits the same guard sections after this plan lands. Rewrite `dev/modules/test-graph.md` lines 11–16 and its twin to match. Refresh the edited files' rows in `dev/.cairn/cairn-lock.yml`; `python install/verify_integrity.py --target .` must say OK. Doctrine surface: the testing rule and the module page; no `AGENTS.md` change.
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

## Measurement round -- Claude Opus 5.5 (Implementer) -- 2026-12-12

B is `c41bc2424`; F is `b3e126e27` (implementation `a8d347b63` plus the caller-file guard fix). I rebuilt the covered set at S (`e63dc66dd`) by step 13's rule: files a guard names, plus files `coverage --current` at S lists with an explicit, file or folder guard. That gives 330 files; step 13 recorded 333, and I did not trace the three-file gap. 328 still exist at B. Each edit was a throwaway plumbing commit on B or on F, counted by that commit's own `select`, eight at a time, with Cairn Python 3.13.13. All 1,308 commands exited 0. No test started. `git diff --stat B F -- tests/` shows one file, `tests/unit/test_test_graph_select.py` (19 lines changed), so no other guard change affects these counts.

| Edit | Files | Median S / F13 / B / F | Mean S / F13 / B / F | Three or fewer S / F13 / B / F | Above ten B / F |
|---|---:|---|---|---|---|
| A | 328 | 4 / 4 / 4 / 4 | 4.18 / 4.42 / 4.45 / 4.45 | 130 / 136 / 132 / 132 | 19 / 19 |
| B | 186 | 5 / 5 / 5 / 5 | 4.78 / 5.14 / 5.15 / 5.15 | 72 / 78 / 77 / 77 | 13 / 13 |
| P | 140 | none / none / 5 / 5 | none / none / 7.09 / 7.55 | none / none / 50 / 50 | 17 / 20 |

S and F13 are step 13's figures; step 13 had no edit P and did not count selections above ten. Edits A and B selected exactly the same number at B and at F for every file, as predicted. Edit P went up for 13 files, down for 5 and stayed the same for 122. The rises come from callers' whole-file guards (the `install/_scaffold/` callers) and from literal-path callers: `_load_content_scan` in `dev/tools/archive.py` and `dev/tools/_intent/conflict.py` loads `tool_startup.py` by path and calls its `load_source`, so an edit to that function's block now also selects `tests/test_archive.py`, `tests/test_board.py` and `tests/test_intents.py`. The drops are tests that only imported a changed module, such as `tests/test_test_graph_git_reads.py` for `core/cli.py` `main`.

Largest selections at F. `whole`, `folder` and `owner` are guards on the edited file or function; `caller` is a guard on the file or function of a direct user; `other` is a route this tally did not name, such as a guard written as a dotted name it could not match.

| Rank | Edited file | Definition | Tests | Guard routes |
|---|---|---|---:|---|
| A1 | `templates/skills/_lib/git_read.py` | `worktree_exclusions` | 25 | 22 whole, 3 folder |
| A2 | `install/_scaffold/upgrade.py` | `cmd_upgrade` | 23 | 12 owner, 11 whole |
| A3 | `templates/skills/_lib/session.py` | `build_parser` | 23 | 21 whole, 2 folder |
| A4 | `install/_scaffold/lockfile.py` | `read_lockfile` | 21 | 15 owner, 6 whole |
| A5 | `templates/skills/_lib/tool_startup.py` | `repo_root` | 19 | 16 whole, 3 folder |
| A6 | `install/_scaffold/config.py` | `load_config` | 18 | 10 owner, 8 whole |
| A7 | `install/_scaffold/install.py` | `module_merge_directives` | 17 | 15 whole, 2 owner |
| A8 | `templates/skills/_lib/_session/skill_copies.py` | `reconcile_skill_copies` | 15 | 8 whole, 7 folder |
| A9 | `dev/tools/git_read.py` | `worktree_exclusions` | 13 | 13 whole |
| A10 | `templates/core/AGENTS.md` | `markdown` | 13 | 9 whole, 4 folder |
| A11 | `install/_scaffold/security.py` | `_read_regular_bytes` | 12 | 9 whole, 3 owner |
| A12 | `templates/skills/_lib/_session/encoder.py` | `encode_display` | 12 | 7 folder, 4 whole, 1 owner |
| A13 | `install/scaffold.py` | `_verify_within_root` | 11 | 11 whole |
| A14 | `install/verify_integrity.py` | `verify` | 11 | 9 whole, 1 other, 1 owner |
| A15 | `templates/core/dev/PLANNING.md` | `markdown` | 11 | 7 whole, 4 folder |
| B1 | `install/_scaffold/cli.py` | `main` | 41 | 35 owner, 6 whole |
| B2 | `install/_scaffold/install.py` | `write_install_lockfile` | 29 | 15 whole, 14 owner |
| B3 | `templates/skills/_lib/git_read.py` | `read_origin_from_config` | 25 | 22 whole, 3 folder |
| B4 | `templates/skills/_lib/session.py` | `main` | 24 | 21 whole, 2 folder, 1 owner |
| B5 | `templates/skills/_lib/tool_startup.py` | `load_source` | 19 | 16 whole, 3 folder |
| B6 | `install/_scaffold/upgrade.py` | `_cmd_upgrade` | 15 | 11 whole, 4 owner |
| B7 | `templates/skills/_lib/_session/skill_copies.py` | `_heal_skills_fanout` | 15 | 8 whole, 7 folder |
| B8 | `dev/tools/git_read.py` | `read_origin_from_config` | 13 | 13 whole |
| B9 | `install/_scaffold/security.py` | `_remove_unchanged_file` | 11 | 9 whole, 2 owner |
| B10 | `install/scaffold.py` | `_load_engine` | 11 | 11 whole |
| B11 | `templates/modules/team-gated/content_scan.py` | `main` | 11 | 7 whole, 4 folder |
| B12 | `templates/skills/_lib/_session/encoder.py` | `_encode_child_output` | 11 | 7 folder, 4 whole |
| B13 | `templates/skills/_lib/_session/interpreter.py` | `_read_git_pointer` | 11 | 7 folder, 4 whole |
| B14 | `dev/tools/tool_startup.py` | `load_source` | 10 | 10 whole |
| B15 | `install/verify_integrity.py` | `main` | 10 | 9 whole, 1 other |
| P1 | `install/_scaffold/slotmerge.py` | `substitute_tokens` | 55 | 40 caller, 6 owner, 5 whole, 4 other |
| P2 | `install/_scaffold/config.py` | `load_config` | 51 | 22 other, 11 caller, 10 owner, 8 whole |
| P3 | `install/_scaffold/install.py` | `run_module_merge_pass` | 51 | 33 caller, 15 whole, 3 owner |
| P4 | `install/_scaffold/upgrade.py` | `_cairn_root` | 46 | 34 caller, 11 whole, 1 other |
| P5 | `install/_scaffold/security.py` | `_read_regular_bytes` | 42 | 26 caller, 9 whole, 4 other, 3 owner |
| P6 | `install/_scaffold/cli.py` | `main` | 41 | 35 owner, 6 whole |
| P7 | `install/_scaffold/lockfile.py` | `read_lockfile` | 39 | 17 caller, 15 owner, 6 whole, 1 other |
| P8 | `templates/skills/_lib/git_read.py` | `capture_windows_git` | 25 | 22 whole, 3 folder |
| P9 | `install/_scaffold/merge.py` | `merge_file` | 24 | 10 caller, 7 other, 4 whole, 3 owner |
| P10 | `templates/skills/_lib/session.py` | `build_parser` | 24 | 21 whole, 2 folder, 1 caller |
| P11 | `install/_scaffold/layout_migration.py` | `resolve_revision` | 23 | 12 other, 6 caller, 5 whole |
| P12 | `templates/skills/_lib/tool_startup.py` | `load_source` | 19 | 16 whole, 3 folder |
| P13 | `install/_scaffold/_guard.py` | `verify_within_root` | 17 | 12 caller, 3 whole, 2 other |
| P14 | `dev/tools/git_read.py` | `capture_windows_git` | 13 | 13 whole |
| P15 | `dev/tools/tool_startup.py` | `load_source` | 13 | 10 whole, 3 caller |

**Scratch checks** (throwaway commits on F, nothing kept; `templates/skills/_lib/git_read.py` has 25 file or folder guards outside the release-only folder):
- A code edit to `run_git` selected 25 tests; every one names the file or its folder.
- An edit to the private helper `_under` selected the same 25 and nothing beyond the file guards.
- Adding a `Promises:` block to `run_git` selected the same 25. Changing that block then selected 33: the 8 extra tests guard `_session/shared.py`, `interpreter.py` or `skill_copies.py`, whose functions reach `run_git` only through `_load_git_read_helper`'s literal-path load.
- A test with no `Guards:` list has `unlinked:<path>` = `unresolved` in its key. With a saved pass at that key, `status` reports it stale, "unlinked: no Guards: list names anything, so no saved pass is reused". A linked test with a pass at its key stays green. A native test whose only always-different entry is `unlinked:` is not treated as having unverified inputs.
- Changing `git_read.py`'s top-of-file block selected exactly the 25 tests whose list names the file, its folder or its module. `coverage --current` lists 61 `missing-file-promise` rows at F (72 at B), none for a code file with functions or classes.

**Existing tests.** `tests/unit/test_test_graph_select.py` passed (76) by direct pytest. `select B F` names 17 test files, over the ten-file limit, so the graph run waits for the Maintainer's approval of that count. `verify_integrity` says OK and the twins are byte-identical. `tests/check_cairn.py` exits 1 only on stale paths that were already there (the next-session note in `CHANGELOG.md` and the retire-certify plan).

**Departures from the plan.** `_spread_guards` also counts the whole-file and folder guards of each caller's file. Without it, the path-loaded session callers of `run_git` reached no test, which the proposal names as a sign the change is wrong. `_deleted_guards` keeps its name scan only under the tests root. `_opaque_guards` also keeps tests whose list names a member of the unreadable module, since the member cannot be resolved. An added function block selects only the function's guards, but a caller's guard key still gains the new `promise:` entry, so those tests go stale without being selected; that is the safer direction.

## Code review -- Claude Opus 5.5 (independent Reviewer, claude-e4f56026) -- 2026-12-12

**Finding 1 (drift):** For a new function block, `select` and the saved-result keys disagree. A scratch probe on the parity fixture added a block to the fixture function `read`. `select` named only the fixture test `test_caller`, but `test_outer`, which guards a caller of `read`, went stale. `run` reruns stale files, so the `CHANGELOG.md` line "A new block reruns only the function's own guards" and the `result_keys` promise "by the rules `select_tests` selects with" do not hold here. The parity case `promise-added` misses it because its fixture function `plain` has no guarded caller. Satisfier: both texts say a new block selects only the function's guards and makes its callers' saved passes stale.

**Finding 2 (placement):** `_spread_guards` now also counts a caller file's whole-file and folder guards (`b3e126e27`). Item 2 said "as today", so this is a deviation from the accepted plan, made without asking the Maintainer. It serves the proposal: without it, Edit P reaches no session caller of `run_git`, which the proposal lists as a sign the change is wrong. Satisfier: item 2 names caller file and folder guards, and the closeout records the Maintainer's yes.

**Finding 3 (drift):** Under the tests root, an unlinked test is still selected through an import. In the probe, the `helper-edit` case selected the unlinked fixture test `test_support`. That matches the kept tests-root import reach, but item 5 says `select` adds no unlinked test, the module page says "no source edit selects it", and the `_key_stale` docstring says "never selected". Satisfier: say "no product-code edit" in the module page and its twin, and fix the docstring.

I reviewed `c41bc2424..0f7306648`. Checks I ran (Python 3.12.9): the selector test file directly (76 passed); `verify_integrity` OK; twins identical; `claim_check` exit 0; `coverage B F` exit 0 (112 uncovered and 34 unresolved-guard advisory rows); probes at F and at B (in B, the new block also selected `test_outer`). I did not repeat the measurement or run the 17 files. Unchecked by any test run: the `store.py` changes (`board_report` reason, `_unverified_inputs`); I settled them by direct read. Uncertain: a literal resolves to the first same-named file going upward, so a loader whose runtime folder differs is missed without any notice.

**Foundations:**

1. **What already exists?** `_names_module`, `_declared_path_guards` and `_spread_guards` are reused. `scan.join_relative` is close to `_load_target`'s join, but does not walk upward.
2. **Is the arc complete?** Yes, apart from Findings 1–3 and the 17-file run waiting on the Maintainer.
3. **Is there a simpler set of changes, including fewer tests?** No; no tests were added.

## Response -- Claude Opus 5.5 (Implementer) -- 2026-12-12

1. Accepted. `CHANGELOG.md` and the `result_keys` promise now say a new function block selects only the function's guards and makes its callers' guards stale.
2. Accepted. Item 2 now names the caller file and folder guards. The Maintainer approved the change: "Yes, approve counting the caller file guards".
3. Accepted. The module page, its twin and the `select_tests` promise say "no product-code edit" selects an unlinked test; the `_key_stale` docstring says the same. Under the tests root, import reach can still select one.

## Maintainer change after landing -- Claude Opus 5.5 (Implementer, claude-e4f56026) -- 2026-12-12

The graph run of the 11 files that use the change (after `6b07bc715`) failed 25 tests. Two roster tests were unrelated. Ten expected import reach for tests that have a `Guards:` list, and `497141b4b` removed those checks. Thirteen were MATLAB and C tests with no list, which item 5 made always stale and unselectable. The Maintainer first answered "All languages should be in parity. All should use Guards. That should never have been accepted.", and `497141b4b` gave those fixtures lists. The Maintainer then reversed item 5: "Sorry, I didn't understand the implications. We should use what we had before" and "Any language where a test doesn't have a guard should fall back on their language-default behavior for test selection".

What changed:

- A test with a `Guards:` list is selected for product code only through that list, as before.
- A test with no list is selected through its reader's default links (Python imports, MATLAB calls, inheritance and package lookup, C and C++ includes, and the rest), in every language. In `core/select.py`, `_default_reach` keeps that reach for every test under the tests root and, elsewhere, only for tests with no list (`_unlinked`). `guards`, `_module_guards`, `_deleted_guards`, the package `__getattr__` hook, `_opaque_guards` and `_export_guards` use it. A top-of-file block change also reaches the tests with no list that import the module or its direct users.
- The `unlinked:` key entry, its `status` reason and the `_unverified_inputs` exclusion are gone.
- The selector parity cases and the MATLAB, C project-trust and store fixtures are back to their state before `497141b4b`. The top-of-file selector test now expects its test with no list to be selected.
- `CHANGELOG.md`, both testing rules and both module pages say a test with no list falls back on its language's default links.
- Whole-file reader links follow the same rule. A reader records a whole-file link when a test loads a file by path or names a module without binding a name. The behavior check found two: a Python `import_module` literal and a C header include. A C source include and R `source()` resolve as named links instead; the other readers were not probed. `build_index` now records such a link in `readerFiles` only for a test with no list, or for any test when the file is under the tests root. So a test with a list is no longer selected through one, by a code edit, a data edit or its `reader:file:` key entry. Its key drops the entry too: the key follows selection, so an edit to a file its list does not name keeps its saved pass, as for any other file its list leaves out. In `tests/test_test_graph_coupling.py`, the checks that a listed partial Python test, the C and C++ header test and the C and C++ shadow test were selected through such a link are removed.

## Behavior check -- Claude Opus 5.5 (Reviewer, claude-e4f56026) -- 2026-12-12

The Maintainer asked whether the ten listed behaviors match what is intended. I checked them at `ab51579fe` with scratch Git repositories, not kept. Each probe committed a base and one edit. It ran `select BASE HEAD` through `dev/tools/test_graph.py` `main`, started in the scratch repository. It then compared `result_keys` of both commits with `key_mismatch`. "Stale" below means a saved pass at the base key would not be reused. Languages: Python, MATLAB, C and R. To separate new behavior from old, I reran the Python, MATLAB and C probes with the tools at B (`c41bc2424`).

In short: items 3, 5, 7, 9 and 10 match. Items 1, 2, 4, 6 and 8 have the gaps below.

1. **Guards only.** Python matches. A function guard (`lib.core.compute`), a `path::name` guard, a whole-file guard and a folder guard each select. A listed test that imports the code, or loads it with an `import_module` literal, is never selected by a body, promise or top-of-file edit. C and R match for `path::name` and whole-file guards; a listed test that `#include`s or `source()`s the file is not selected. **Does not match** for two guard forms outside Python:
   - The shared header reader (`scan.guard_entry`) refuses a folder guard (`lib/`) in MATLAB and C (probed), and in the other scan readers, which use the same check. Coverage's guard index records it as `invalid-header`. The test's list is then empty, so it counts as a test with no list and its default links select it. Probe: `testLibFolder.m` was selected by a `Box.value` promise change only through its call to `Box`.
   - A MATLAB dotted guard (`Box.value`) keys the function body (`body:lib/Box.m::Box.value`). A change to `Box.value`'s `Promises:` block neither selects that test nor makes it stale. The scan readers put dotted entries in `fileGuards`, and `guards()` reads only `promises` and `path::name` entries. At B the test was selected through its call to `Box`.
2. **No list: default links.** Promise and top-of-file changes select tests with no list through a Python import, a MATLAB call, a C include and an R `source()`. **Does not match** the rule and module page wording for a body-only edit. In all four languages, a body edit of an imported, called, included or sourced function selects no test that has no list, and its key does not change. Only a whole-file reader link selects such a test on a body edit: Python `import_module("lib.core")`, and a C header include (`lib/lib.h`, keyed as data). B behaved the same in Python, MATLAB and C, so this is the earlier default. The rule says "an import, call or include of the changed code reruns it", and the module page says "selects it, in every language"; both claim more than the code does. The CHANGELOG ("keeps its language's default selection") does not. Two more differences:
   - MATLAB: a test with no list that calls a caller (`useBox`) of the changed function is not selected by `Box.value`'s promise change. In Python the matching test (`from lib.caller import use`) is selected. See item 4.
   - The "Maintainer change" note says a C source include and R `source()` record whole-file links. In the probes, `#include "../../lib/lib.c"` and `source("../../lib/lib.R")` resolved as named links (`importers` on `lib/lib.c::shown`), not `readerFiles`. So a body edit selects nothing through them.
3. **Tests-root support code.** Matches in Python and MATLAB. A body edit to `tests/helper.py` or `tests/matlab/helperFn.m` selected the listed and the unlisted test that use it, keyed on `support:` entries. Extra: in Python, a function promise change also selects a listed test that imports a tests-root helper calling the changed function (`test_helper_user.py`, list `lib.other.x`). The helper is a direct caller whose guards keep import reach. A top-of-file change does not select that test.
4. **One call deep.** Python matches. A changed or removed block on `compute` selected its function, `path::name`, whole-file and folder guards. It also selected the guards of the caller `use` and its file `lib/caller.py`, and the guards of callers that load `core.py` through `spec_from_file_location`, `runpy.run_path` and `imp.load_source`. It did not select the guard of `outer`, two calls away, or a listed importer. **Does not match** for MATLAB, where callers in other files are not found. `Box.value`'s promise change selected neither `lib/useBox.m`'s whole-file guard nor its `::useBox` guard. `users()` finds callers only through import links and names in the same file, and the MATLAB reader records no links for non-test code. C and R have no function-level `Promises:` blocks, because the scan readers set none, so this item applies only to Python and MATLAB.
5. **New block.** Matches. In Python, a new block on `plain` selected only the whole-file and folder guards of `lib/core.py`; no test guards `plain` itself. It made its callers' guards stale without selecting them (`test_caller_file.py`, `test_uses_plain.py`). In MATLAB, a new block on `Box.plain` selected only the whole-file guard. "The function's own guards" includes the whole-file and folder guards of its file.
6. **Top-of-file block.** Matches what is listed, in all four languages. Selected: lists that name the file, its folder (Python only, item 1) or its dotted module (Python), and tests with no list that reach the file. Function guards in the file are not selected. **Extra:** tests with no list that reach a direct user of the file are selected too (Python `test_unlinked_caller.py`, and `test_helper_unlinked.py` through a tests-root helper). The "Maintainer change" note says so. The CHANGELOG, both rules and both module pages say only "the tests whose list names the file". They do not mention the folder, the dotted module or the direct-user reach.
7. **Body-only edit.** Matches. Python selected the function, `path::name`, whole-file and folder guards. MATLAB, C and R selected the `path::name` guard (in MATLAB also the dotted one) and the whole-file guard. Folder guards work only in Python (item 1).
8. **Select and keys agree.** They agree in every probe except the documented new-block case and one more. **Does not match** for a Python test whose list names a dotted module (`lib.core`). Its key holds `guard:lib.core` = `unresolved`, which always differs. So the test is stale after every commit, even after edits that select nothing for it (a tests-root helper edit, a body edit in `lib/caller.py`). `select` picks it only for a top-of-file change. B behaved the same, but item 6 now names the dotted module as a guard that selects.
9. **Missing top-of-file promise.** Matches in Python, MATLAB, C and R. `missing-file-promise` was listed for `lib/nofunc.py`, `lib/script.m`, `lib/nofunc.c` and `lib/nofunc.R`, and not for files with functions or classes. **Extra:** `coverage` lists `missing-symbol-promise` for a MATLAB function file's entry function and for C and R functions. Those readers have no function-level block for them, and only a top-of-file block clears the row. In C, R and a MATLAB function file, promises can therefore live only in a top-of-file block. Both rule files forbid that: "A top-of-file `Promises:` list belongs only in a file with no functions or classes; elsewhere promises live on the functions."
10. **environment.yml fingerprint.** Matches. `deps` stayed the same after a reworded comment, an added comment (indented too), added blank lines and CRLF line ends. A package edit changed it. So does a trailing comment on a package line (`- numpy  # pinned`), as "comment-only" says.

**Words checked.** I read `CHANGELOG.md` line 15 and both rule files: `dev/rules/testing.md` ("Where promises live", "Link the check to what it guards") and `templates/core/dev/rules/testing.md` ("Where promises live", "Link the test to what it guards"). I also read `dev/modules/test-graph.md` and its byte-identical twin `templates/modules/default-on/test-graph.md`. These texts agree with each other. Their differences from the code are those under items 2, 6 and 9.

**Not checked.** The C++, JavaScript, Julia, Rust, Fortran and Java readers; `status` against a real saved store (I used the key comparison that `status` uses); R at B. I ran no repository test file, including the parity cases in `tests/unit/test_test_graph_select.py`.

## Response -- Claude Opus 5.5 (Implementer, claude-e4f56026) -- 2026-12-12

<!-- claim-check-allow: tests/helper.py, tests/matlab/helperFn.m -->

The behavior check's item 3 cites those two paths in its scratch repositories, not in this one.

1. **Folder and dotted guards outside Python.** Fixed. `scan.guard_entry` accepts a folder guard ending in `/`, so a MATLAB or C list naming `lib/` is a list and selects through it. A header-list entry with no folder that is no code file or root file (`Box.value`) is now read as a definition name for promise selection (`select._guard_name`), as `coverage` already read it for keys. Probe: a `Box.value` promise change and a body edit each select both the `Box.value` and the `src/` test, and the keys agree.
2. **No list, body-only edit.** The code keeps the earlier default, so the words change. Both rules and both module pages now say a promise or top-of-file change in imported, called or included code reruns a test with no list, and a body-only edit does so only through a whole-file link. My note on whole-file links named C source includes and R `source()` wrongly; it now names the two the check found. The MATLAB caller case is item 4.
3. **Tests-root helpers.** As intended. A helper under the tests root keeps import reach, so its callers' guards and importers count.
4. **MATLAB callers in other files.** MATLAB declares them with a `% Calls:` list in the caller's header; the reader does not infer them. A Calls list counted only the caller file's whole-file guards. It now counts every guard on the caller file or its definitions, in `result_keys` and `failure_spread`. Probe: with `% Calls: src/Box.m` in `src/useBox.m`, a `Box.value` promise change selects the `src/useBox.m::useBox`, whole-file and `src/` guards. Without a Calls list it selects none of them. The rules and module pages now name the Calls list.
5. **New block.** As intended.
6. **Top-of-file words.** The rules and module pages now name the folder and the dotted module. They also name the reach of tests with no list (item 2). `CHANGELOG.md` says the same.
7. **Body-only edit.** As intended. Folder guards now work in every header reader (item 1).
8. **Dotted module guard.** Fixed. `coverage` no longer reports a guard naming a module's dotted name (`lib.core`) as unresolved, so the key holds no always-different entry. Probe: a body edit neither selects nor stales the test; a top-of-file change does both.
9. **Promises in C, R and MATLAB function files.** Deferred to the accepted proposal `dev/proposals/2026-12-12-claude-reference-model-function-promises.md`. Its readers plan gives every reader function-block reading through one shared parser. Until then, a promise change in those files selects only the lists that name the file, a folder holding it or its dotted module, and tests with no list. No interim rule makes a top-of-file block the promise of every definition.

After landing (`967aba10c`), the whole-file guard check in `tests/unit/test_test_graph_select.py` (`_whole_guards_without_blocks`) now follows `coverage`. A file guarded whole with functions or classes needs a block on each public function, class and public method. A top-of-file block still covers them until the cleanup pass, as `coverage` reports `shared-contract-review` for it. A file with neither needs a top-of-file block. `dev/tools/code_map.py` passes. Six list entries no longer had a whole-file guard and were removed: `status.py`, the Python `environment.py`, `foldback.md`, `token_budget.py`, `dual-review.md` and `test_verify_counts.py`. The file then passed: 77 passed.

Checks (Cairn Python 3.13.13, each file directly with pytest): `tests/test_test_graph_matlab_reader.py` 37 passed; `tests/test_test_graph_git_reads.py` 28; `tests/test_test_graph_coupling.py` 18; `tests/test_test_graph_project_trust.py` 22; `tests/test_test_graph_store.py` 30. In `tests/unit/test_test_graph_select.py`, 76 passed and 1 failed: `test_a_whole_file_guard_names_a_file_with_a_promise_block` names `dev/tools/code_map.py` and its twin. Those are guarded whole by `tests/test_code_map_outline.py` and `tests/security/test_code_map.py` and have no promise block. The test reads guard lists and promise blocks only, and none of the files it reads changed in this commit. Probes ran in scratch repositories, not kept.

## Implementation closeout -- Claude Opus 5.5 (Implementer, claude-e4f56026) -- 2026-12-12

Landed on `0.11.1-dev` in six commits: `6b07bc715` (the plan, with the review answer), `497141b4b`, `41306cc93` (tests with no list fall back on their reader's links, after the Maintainer reversed item 5), `ab51579fe` (whole-file reader links follow the same rule), `967aba10c` (the behavior check's fixes) and `1fff2e537` (the whole-file guard check follows `coverage`).
- **The model:** a test with a `Guards:` list is selected for product code only through that list. A function promise change also reaches its direct callers' guards, one call deep, counting literal-path loaders and MATLAB `% Calls:` lists. A test with no list keeps its language reader's default selection.
- **Reviews:** every finding of the plan review, the code review and the behavior check has a disposition above. Behavior item 9 is deferred to the accepted `dev/proposals/2026-12-12-claude-reference-model-function-promises.md`.
- **Evidence:** the measurement round is recorded above. The final graph run after `1fff2e537` ran the 8 stale files that use the change on the Mac with Python 3.13.13: 209 passed in 191.97 s, and 2 green files were reused.
- **Not run:** the release check and the 124 other stale files outside that run. The release check covers them.
- **Remaining:** none in this plan.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | claude-opus-5-5 | high | 5 | 413847.6 | none | unknown | none |
| 8 | claude-opus-5-5 | high | 156 | 11679844 | none | unknown | none |
| behavior check | claude-opus-5-5 | high | 2 | 270918 | none | unknown | none |
| code-review | claude-opus-5-5 | high | 11 | 527585.4 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 18 | 463932.3 | none | unknown | none |
| plan-review | claude-opus-5-5 | high | 279 | 23484024 | none | unknown | none |
| plan | claude-opus-5-5 | high | 79 | 5729623.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-promise-graph-selection.md&#58; plan | claude-sonnet-5-5 | medium | 94 | 2411070.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-promise-graph-selection.md&#58; plan | claude-opus-5-5 | high | 43 | 3495994.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-promise-graph-selection.md&#58; revise | claude-sonnet-5-5 | medium | 4 | 86959.9 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-promise-graph-selection.md&#58; proposal-review | claude-opus-5-5 | high | 59 | 3470064 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-promise-graph-selection.md&#58; proposal-review | claude-sonnet-5-5 | medium | 5 | 128379.4 | none | unknown | none |

Commits: 12 before the archive commit (changed the plan or name it).
