# Plan: Test graph package and one command (plan 1a)

**Source proposal**: dev/proposals/archive/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

The proposal stays active: plans 1b, 2 and 3 follow this one, so this plan does not archive it.

## Build summary

The test graph moves into one package of files that keep their code unchanged, and `test_graph.py` becomes the single command with all nine subcommands, so that plan 1b can split the core from the Python reader.

## What exists

Read at `67ae74504`.

- **Two commands.** `dev/tools/test_graph.py` (4,107 lines) is the selector with `init`, `select`, `coverage`, `lookup` and `replay`. `dev/tools/test_graph_run.py` (4,475 lines) is the store and runner with `status`, `run`, `certify` and `roster`. Each has its own `main`. Only the second relaunches itself under the worktree's bound interpreter (`_relaunch_under_binding`), for every verb it has.
- **Sibling modules** import each other by bare name (`import test_graph`), with an `if __package__:` branch for the package form that the tests use (`dev.tools.test_graph_run`).
- **The pytest child.** `_plugin_module` in the runner names the plugin as `<tool folder>.test_graph_plugin`, and `_admit_evidence` refuses a result unless the plugin file is that exact path. So the plugin cannot move until plan 2 changes that check. The plugin imports `test_graph_environment` as a sibling.
- **Tool folder.** `load_config(start)` takes the tool's folder from `start`, and both mains default it to their own file's folder. A `main` moved into the package would silently get the wrong folder.
- **Precedent.** `dev/tools/_intent/` is an engine package beside a thin launcher, installed one `InstallSpec` row per file in `install/_scaffold/config.py`, with its twin under `templates/modules/`. The `session.py` split is planned to follow it as `_session/`.
- **Pins.** `graph_release.py` requires `test_graph_roster.py` and `test_graph_certify.py` by path in `_verify_readers`, and `_import_roster`, `_module_at` and the certify import check each module's origin by file name. `tests/contract/test_test_graph_roster.py` checks the same origins.
- **Not touched by results.** The saved-result fingerprint is the pytest settings and the environment (`pytest_hash`, `test_graph_environment.identity`), not any graph tool file, so moving files stales no Python result.

## The work

Order: 1, 2 together with 3, then 4 to 6, then 7.

1. **The package** `dev/tools/_graph/`, named like `_intent/` (it cannot be `test_graph`, so `import test_graph` keeps meaning the command). Move by `git mv`, so history follows:
   - `core/select.py` from `test_graph.py`; `core/store.py` from `test_graph_run.py`; `core/certify.py`, `core/coverage.py`, `core/roster.py`, `core/plugins.py` from the `test_graph_*` files of those names.
   - `languages/python/environment.py` from `test_graph_environment.py`, so the plugin and the runner both reach it by package path.
   - Stay where they are until plan 2: `test_graph_plugin.py`, `test_graph_matlab.py` and `test_graph_matlab_runner.m` (the runner interface moves them). Their imports change; the plugin's two import lines become `from ._graph.languages.python import environment as test_graph_environment`, with the matching top-level form for the `else` branch. The MATLAB launcher's hash is part of MATLAB evidence identity, so saved MATLAB evidence reruns once; the proposal already schedules that rerun after plan 3.
2. **Only imports change in the moved files.** Each module imports its siblings with `from . import select as test_graph` (the old name stays, so no body line changes). Plan 1b rewrites those bodies, so the alias goes then. `core/roster.py` finds `repo_root.py` beside itself today; make it find `dev/tools/repo_root.py` the way the layout check allows (no literal `parents[N]`).
3. **One command.** `core/cli.py` holds one `main(argv, out, err, start)` with all nine verbs: the two old `main` bodies move into it unchanged, each verb keeping its exit codes. `prog` becomes `test_graph`; the usage lines and promise lists of both docstrings are merged by exact replacement. The default `start` is the entry file's folder, passed in by `test_graph.py`, never the package's. `test_graph.py` is rewritten as a short entry: it relaunches under the bound interpreter for `status`, `run`, `certify` and `roster` only (as `test_graph_run.py` does today), not for the selector verbs, then calls `main`. `test_graph_run.py` is deleted with no alias.
4. **Release checks** (`graph_release.py`). Its origin checks cover every `_graph` file, taken from the committed tree, not a fixed list, and the required-reader list names the new paths. `_import_roster` and the certify import use the new dotted names. A test in `tests/contract/test_test_graph_roster.py` plants a foreign `_graph/core/select.py` and shows it refused.
5. **Callers.** `dev/tools/vm.py` (its command and its pattern for a graph run), the pytest plugin docstring, the roster docstring, and every tracked file outside the archives that names `test_graph_run` (31 files, plans and proposals aside; 78 lines in `tests/test_test_graph_port.py`). Tests that import `test_graph` names, and tests whose `Guards:` name a moved path, are updated; the port test's fixture that copies the selector and runner now copies the package too. Prose edits are exact replacements.
6. **Install surface** (`install/_scaffold/config.py`, a high-risk surface; cite by name, other writers have uncommitted changes there).
   - Replace the `InstallSpec` rows for the moved files with one row per `_graph` file (as `_intent/` does), with twins under `templates/modules/default-on/_graph/`, and update `dev/.cairn/cairn-lock.yml` and the manifests by their maintained command.
   - Add `_RETIRED_INSTALLS` rows, one per old path: `test_graph_run.py`, `test_graph_certify.py`, `test_graph_coverage.py`, `test_graph_environment.py`, `test_graph_roster.py` (each in v0.9.0, v0.9.1, v0.10.0, v0.10.1) and `test_graph_plugins.py` (v0.10.1 only). Digests come from `git cat-file blob <tag>:templates/modules/default-on/<file>`, one per distinct blob, in the form of the existing `verify_stems.py` rows. `6c6073bcf` is the precedent.
7. **Docs and changelog.** `dev/modules/test-graph.md` and its template twin, `dev/rules/testing.md` and `templates/core/dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/development-environment.md`, `docs/testing.md`, `tests/README.md` and the three reference-model READMEs: each command line `test_graph_run.py X` becomes `test_graph.py X`. One `### Major changes` line in `CHANGELOG.md` under `## Unreleased`: `test_graph_run.py` is gone, use `test_graph.py`; `upgrade --remove-retired` removes an unedited old copy.

Doctrine surface: the module page and the two rules named above, and the command text in the docs. No `AGENTS.md` change and no rule's meaning changes.

## Scope check

The same as plan 1a in the proposal and its Responses (one command, release checks over the whole package, retired and twin rows). Two placements are this plan's choice and drop no scope: the pytest plugin, the MATLAB launcher and its driver move in plan 2 with the runner interface, because the plugin's path is checked by the runner today; and the Python environment code moves now because the plugin and the runner both need it.

## Shown working

- `git diff -M` of the moved files shows only import lines, the merged `main` and docstring usage lines changed. Any other changed line is explained in the commit body.
- Temporary comparison in a scratch worktree: old and new `test_graph.py select BASE HEAD` output, and `status` output, agree on five commit pairs of `0.11-dev`, with the worktree both clean and dirty. Not kept.
- The graph's own tests through the graph runner, cairn env (`/Users/kendal30/conda_envs/cairn/bin/python -B dev/tools/test_graph.py run --files ...`): `test_test_graph_port.py`, `test_test_graph_store.py`, `test_test_graph_ignored_worktree.py`, `contract/test_test_graph_roster.py` (with the foreign-submodule case), `test_broad_run_guard.py`, `test_vm_tool.py`, `unit/test_environment_canary.py`, `test_scaffold.py`, `test_upgrade_removes_retired_files.py`. If `select` names more than ten files, the list goes to the Maintainer first with host and time.
- A scratch install shows the new rows install the package, and the retired rows remove an unedited old `test_graph_run.py` and keep an edited one.
- `git grep test_graph_run` outside archives finds only the retired rows, the changelog line and history; negative search proved on a known positive (`evolution_infer`).
- Prose gates on the edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: Linux and Windows (release certification), any MATLAB run, the 50-pair identical-output comparison (plan 1b).

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

The plan fits the proposal and its Responses, and the facts it states hold where I checked them: `test_graph.py` has 4,107 lines and `test_graph_run.py` 4,475; `_plugin_module` and `_admit_evidence` pin the plugin to `<tool folder>/test_graph_plugin.py`; the retired-row versions are right (`test_graph_run`, `certify`, `coverage`, `environment` and `roster` exist in v0.9.0 to v0.10.1, `test_graph_plugins.py` only in v0.10.1; `environment` has one blob across all four); `CHANGELOG.md` has `## Unreleased`. The gaps are in step 2, "only imports change": several moved lines are not import statements, and they break once the file sits two folders deeper. I read the code and ran no test. Findings (six, none changes scope):

1. **Sibling modules that stay behind are loaded by a built name.** `_native_plugin` (`test_graph_run.py` line 2193) imports `f'{__package__}.test_graph_matlab'`; in `core/store.py` that becomes `...\_graph.core.test_graph_matlab`, which does not exist, so loading the MATLAB launcher fails in package form (tests, `graph_release`). `graph_release.py` line 583 builds the same kind of name (this one is fine, it stays in `dev/tools`). `test_graph_matlab.py` lines 25 to 29 import `test_graph` and `test_graph_plugins` as siblings; after the move a bare `import test_graph` would find the new entry file, not the selector. An import-line search misses the first case. Fix: name each in step 1 as a deliberate edit (store loads the launcher by the tool package, the launcher imports from `_graph.core`), and show one load of the MATLAB launcher in package form without running MATLAB.
2. **`__file__` uses in moved code.** (a) `_release_support` (`test_graph_run.py` lines 2103 to 2112) tests for `graph_release.py` beside `__file__` and does `from . import graph_release`; in `core/` it always says "release certification ... is not installed here" and exits 2, so `certify --release` and certification runs stop working in Cairn itself, and nothing fails in an adopter copy to show it. (b) `_bound_interpreter` (line 4451) puts the file's own folder on `sys.path` to `import session`, and its `except Exception` returns None: from a deeper folder the relaunch under the bound interpreter would turn off with no message. Keep both helpers in the entry file, or point them at the tool folder. (c) `roster.py`, `select.py` lines 3904 and 3926, and `run` line 4320 are already in the plan. Fix: list (a) and (b) beside (c) and show one run of `certify --release` reaching `graph_release`.
3. **`graph_release.py` imports the selector as `test_graph` itself.** Lines 29 to 31 import it and 16 uses follow (`_verify_revision`, `_run_git`, `_blob_digest`, `load_config`, `key_mismatch`, `_test_file_limit`). After step 3 `test_graph` is the short entry and has none of these. `_import_roster` (lines 302 to 306) also requires `roster.test_graph is test_graph` and checks that object against `dev/tools/test_graph.py`. Step 4 names only the roster and certify imports. Fix: step 4 says `graph_release` imports `_graph.core.select`, compares it with the roster's own alias, and checks the new origin of `select.py` inside the package. The planted-`select.py` case already in step 4 then covers it.
4. **The merged `main` is new code, not a move.** The two mains each build their own parser (`prog='test_graph'` over 5 verbs, `prog='test_graph_run'` over 4) and each handles its own parse errors and exit codes. One `main` with nine verbs needs a dispatch the plan does not describe, and "move unchanged" does not describe it. A flag lost in the merge would pass any test that does not use it. Fix: say that `cli.py` builds one parser from the two parser bodies and gives the exit codes of each, and compare `--help` for all nine verbs and one refusal per verb between old and new in the scratch worktree already in "Shown working".
5. **How the entry finds `_graph` is not stated.** `intent.py` loads `_intent` by path under one canonical name and refuses a linked or foreign folder. This entry runs as a script (bare `_graph`) and as `dev.tools.test_graph` (the tests), which gives two module identities, and `graph_release` compares identity with `is`. State that the entry uses the same `if __package__:` branch as today, and that every `__init__.py` under `_graph/` is empty. The pytest child imports `_graph.languages.python.environment` through the plugin; an `__init__` that imports `cli` would load the whole core in every child, and the code-root origin check (`_check_code_reports`, line 1925) would then judge those modules.
6. **Docs and changelog list is short.** (a) `CHANGELOG.md` `## Unreleased` has `### Minor changes` and `### Removed` only; the `### Major changes` at line 43 belongs to 0.10.1. Say which heading takes the line, or that the heading is new. (b) `reference-model/README.md` lines 36 to 42 name each graph file in a `git archive` command; it needs the new package folder and not the old names, or the reference project gets no package. (c) Step 7 omits `dev/release/RELEASE_PROCESS.md` line 256, `dev/measurement/README.md`, and `tests/test_python_floor.py` line 43, and `Guards:` lines in `tests/contract/test_test_graph_roster.py` (14, 20) and `tests/test_broad_run_guard.py` (26) name moved paths. I count about 33 tracked files naming `test_graph_run` outside archives and plans, not 31 (generated copies under `dev/.cairn/base/` and the template twins included). Fix: define step 5 by the final `git grep` for each of the six moved names, as "Shown working" already does for `test_graph_run`, and drop the count.

**Foundations** (one line each):

1. **What already exists?** The `_intent/` package, its twin layout and the `verify_stems.py` retired rows are reused; the by-path loader of `_intent` is deliberately not (finding 5).
2. **Is the arc complete?** Not yet: `graph_release`'s own selector import (3), the built-name loads and `__file__` uses (1, 2), the reference-model copy list and three docs (6) are the gaps.
3. **Is there a simpler set of changes?** No: keeping the plugin and the MATLAB pair in `dev/tools` for plan 2 is the right cut.

Not run: any test, the scratch comparison, the digest steps, or the scratch install. Disposition: findings 1 to 6 are for the implementer to fold into the plan or the work; none changes scope.

## Code review -- Claude (Code reviewer) -- 2026-12-08

The code does what the plan says, and each of the six plan-review gaps is closed in it. I read commits `ada4fb786` and `b5a93ad02`, ran no test file, and ran the commands named below. One finding, and it is small. Findings:

1. **A port test now writes to live module state.** In `tests/test_test_graph_port.py`, `test_a_graph_run_appends_one_line_with_the_identity_it_ran_under` used `runpy.run_path`, which gave it a private copy of the runner. It now uses `namespace = vars(store)`, the real module, and sets `totals['launched'] = True` on the real `_RUN_TOTALS` without clearing it. The test then ends. Any later test in the same process that calls `_log_run` directly sees `launched` set and writes a runs-log line it should not. `cli.main` clears the totals when a run starts, so only a direct `_log_run` call can be misled. Fix: set the key with `monkeypatch.setitem(totals, 'launched', True)`, or call `totals.clear()` at the end.

**What I checked, and what it showed**

- **Moved files.** I compared each moved file with `67ae74504`. Besides import lines, only these changed: usage text, `repo_root_api()` and `tool_folder()` (new in `select.py`), `_tool_package()` (new in `store.py`), and the two `main` bodies, which left. `certify.py`, `plugins.py` and `environment.py` are byte-identical. An undefined-name scan of the package and the entry finds none that this change caused.
- **Plan-review findings.** (1) `store.py` loads the MATLAB launcher and `graph_release` by `_tool_package()`, and the launcher imports from `_graph.core`. (2a) `_release_support` looks for `graph_release.py` through `tool_folder()`, and `certify --release` in this checkout got past it to `_verify_readers`. (2b) `_bound_interpreter` stays in the entry. (3) `graph_release` imports `_graph.core.select`, and `_graph_origins` checks every loaded `_graph` module against the committed tree. (4) `cli.py` keeps both parser bodies and all exit codes; I read it against both old mains line by line and found no flag or exit code lost. (5) The entry uses the `if __package__:` branch, and every `__init__.py` is empty. (6) The reference-model copy list, `RELEASE_PROCESS.md`, `dev/measurement/README.md` and the `Guards:` lines are updated, and the changelog heading is new.
- **Install rows.** I recomputed every digest in the six retired rows from `git cat-file blob <tag>:templates/modules/default-on/<file>`. Each row's digest and blob id match, and every distinct blob across v0.9.0 to v0.10.1 is covered. All twins under `templates/modules/default-on/` equal their `dev/tools/` copies.
- **Scratch install** (`solo-greenfield` preset). It writes all 12 `_graph` files, including the four zero-byte `__init__.py` files, which are the first zero-byte files under `templates/`. In it, `test_graph.py --help` and the `bogus` verb work, and `certify --release` refuses with the one-line "not installed here" message. In this checkout, `--help`, `status`, `select HEAD~3 HEAD` and `roster check` run; `roster check` lists unplaced test files that belong to other plans.
- **Callers.** `git grep` for the six old names outside plans, proposals, archives, the changelog and the retired rows finds only the generated `dev/.cairn/base/` copies, which are the upgrade baseline.

**Not established, and why it is not a finding**

- **Scratch comparison.** `gcmp2.out` shows the old and new `select`, `coverage`, `init`, `replay` and refusal output agree. Its `certify` and `roster list` differences (137 against 135 files) come from comparing different base trees, not from this change: these two commits add or remove no test file. `status` and `--help` for each of the nine verbs were not compared old against new, as the plan promised. I ran them on the new code only.
- **Tests.** None run, by order. Run the nine files the plan names in the Maintainer's batch.
- **Not run.** Linux, Windows and MATLAB.

**Outside this plan.** `certify` on an empty graph calls `_older_board_note`, which is defined nowhere. It was already undefined before the move (`ada4fb786^:dev/tools/test_graph_run.py` line 4053), so this change did not cause it. It needs its own owner; I have not made a board row.

**Foundations**

1. **What already exists?** The `_intent/` package, its twin layout and the `verify_stems.py` retired rows are reused as planned.
2. **Is the arc complete?** Yes for plan 1a. The plugin and the MATLAB pair stay for plan 2, and `_graph_origins` already covers a file added to the package later.
3. **Is there a simpler set of changes?** No. The merged `main` is two moved bodies and a dispatch.

## Closeout -- 2026-12-08

Built in `ada4fb786` and `b5a93ad02`; the code-review fix is in the closeout commit. Dispositions:

- **Plan review findings 1 to 6:** folded into the work; the code review confirms each.
- **Code review finding 1 (the port test left `_RUN_TOTALS` marked as launched):** fixed. The test now patches `store._RUN_TOTALS` with a private dict, so the real totals are not touched.
- **Scratch comparison:** `gcmp2.out` ran 26 cases. Output and exit codes agree for every `select`, `coverage`, `init`, `replay` and `run` usage case. The only differences are the expected ones: `lookup` paths, usage text that now lists nine verbs, and `certify` and `roster list` counts from comparing different base trees.
- **`status` and `--help` for each verb, old against new:** not compared. Accepted, not run. `status` is the moved store body with no edit, and `--help` text differs by design (one parser). Plan 1b's identical-output comparison covers `status` again.
- **Tests:** none run, by order. The run joins the Maintainer's batch after Step 3 of the board; it names the nine files in "Shown working". Linux, Windows and MATLAB stay with release certification.
- **Remaining:** `certify` on an empty graph calls `_older_board_note`, which is defined nowhere. It was undefined before this plan (`test_graph_run.py` at `67ae74504`, line 4053), so this plan did not cause it. It is a cheap defect left open here; it has no board row yet. *Closed by `0e84a34c0` (plan 1b); this line is stale.*
- **Batch-run fixes (2026-12-08):** two failures came from this plan's files. (1) `tests/test_notice_install.py::test_every_template_py_source_carries_spdx_header`: the five `_graph/**/__init__.py` files were empty and so carried no SPDX header; each now holds the two header lines in the template and in `dev/tools/_graph/`, and the five lock hashes are refreshed. (2) `tests/test_test_graph_port.py::test_a_whole_file_guard_names_a_file_with_a_promise_block`: `test_graph.py` and `_graph/core/cli.py` are guarded whole and had no `Promises:` block; each (both copies, lock hashes refreshed) now has one that states what the file does, not a new rule. The claim-check directive lines in this plan moved to `dev/.cairn/claim-check-allow.json`.
- **Proposal:** stays active for plans 1b, 2 and 3.

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. This closes every Remaining line above that waits on the batch run; no test was run for the archive.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 10885 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | claude-opus-5-5 | high | 3 | 158059.6 | none | unknown |
| closeout | claude-sonnet-5-5 | medium | 2 | 79792.2 | none | unknown |
| 1-7 implement | claude-sonnet-5-5 | medium | 132 | 5965994 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 7 | 205511.8 | none | unknown |
| code review | claude-opus-5-5 | high | 6 | 314454.8 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 16 | 330320.5 | none | unknown |
| implement | claude-opus-5-5 | high | 4 | 165344.6 | none | unknown |
| plan review | claude-opus-5-5 | high | 5 | 301712.6 | 946.5 s | unknown |
| plan-review | claude-sonnet-5-5 | medium | 3 | 103097.3 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 26 | 552874.1 | 946.5 s | unknown |
| plan-author | claude-sonnet-5-5 | medium | 8 | 288716.1 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 3 | claude-sonnet-5-5 | medium | 7 | 220530 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 3 | claude-opus-5-5 | high | 3 | 180895.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 2 | claude-opus-5-5 | high | 3 | 169291.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 2 | claude-sonnet-5-5 | medium | 10 | 290330.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 1b | claude-opus-5-5 | high | 3 | 142666.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 1b | claude-sonnet-5-5 | medium | 9 | 282591.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; plan 1a authoring | claude-opus-5-5 | high | 3 | 161211.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; plan 1a authoring | claude-sonnet-5-5 | medium | 17 | 557351.9 | none | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
