# Plan: Test graph package and one command (plan 1a)

**Source proposal**: dev/proposals/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: awaiting-plan-review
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

Proposed paths:
- `dev/tools/_graph/`
- `templates/modules/default-on/_graph/`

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
