# Plan: Let a project record its own environment settings

**Source proposal**: dev/proposals/archive/2026-12-14-claude-project-environment-settings.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Build summary

A project names its own environment settings in one committed file, records their values per worktree, and the test graph hands each settled value to every language's tests as `CAIRN_SETTING_<NAME>`.

## What exists

- `_NAMES['settings']` in `dev/tools/_session/environment.py` is a fixed set of four names. `_validate` refuses any other name with the generic "invalid shape" text, and `_path` checks a settings value as a folder path. `read_environment` and `set_environment` both go through `_validate`.
- `execution_environment` in `dev/tools/_test_graph/languages/python/runner.py` copies every settled `settings` entry into a release run's Python test environment under its own name. The ordinary-run branch (the `else` near line 344) copies only the caller's environment. Other languages build their child from `process.child_env(extra)` in `core/process.py`, and each runner passes its own extras (`interpreted.py`, `r/runner.py`, `julia/runner.py`, `javascript/runner.py`, `build.py`).
- `release_env_drop` in `core/config.py` already lists names a project wants kept out of release runs.
- Shipped twins: `templates/skills/_lib/_session/environment.py` and the `templates/modules/default-on/_test_graph/` copies of `process.py` and `python/runner.py` are byte-identical to the dev files today and stay so.

**Reuse.** Path settings reuse `_path` and `folder_refusal`; the credential check reuses `_credential_text` and `_PREFIXES`. The one new reader (the declared list) goes in the session kernel, because the writer and the graph both already load the kernel (`test_graph_paths.session_kernel()`); the graph calls it rather than parsing the file itself.

**Planned symbols.**

| Symbol | Job | Reuse |
|---|---|---|
| `declared_settings(root)` (public, in `environment.py`) | Return the project's declared settings as `{name: (kind, description)}`, or refuse a malformed file. Promises: read only the committed list through the kernel's checked reader; apply the name rule; an absent file means none. | New; no existing reader of a project-owned list in the kernel. |
| `project_setting_variables(root)` (public, in `environment.py`) | Return `{'CAIRN_SETTING_<NAME>': value}` for each settled declared entry. Promises: skip unsettled, stale and undeclared entries; never raise for a leftover name. | New; the one place both runners get names, so Python and `child_env` do not each re-derive them. |
| `_project_check(root, name, value)` (private) | Validate a declared `path` or `text` value and return its state. | Extends the folder branch of `_validate`. |

`_validate` gains a branch for a `settings` name that is not built in; `_NAMES['settings']` stays the four built-ins. `process.child_env` gains no new symbol (see item 3).

## The work

1. **The list.** New file `dev/environment_settings.json`, shipped empty (`{}`) as `templates/core/dev/environment_settings.json`. Form: `{"DATA_DIR": {"kind": "path", "description": "Where the model reads its inputs."}}`. Names follow `[A-Z][A-Z0-9_]{0,63}` and may not start with `CAIRN_`; kind is `path` or `text`; the description is one printable line of at most 200 characters; at most 64 entries. Anything else refuses the whole file by name, so a malformed list never silently becomes an empty one.

Proposed paths:
- `dev/environment_settings.json`
- `templates/core/dev/environment_settings.json`

2. **The writer** (`dev/tools/_session/environment.py` and its twin). `declared_settings` reads the list. `_validate` accepts a non-built-in `settings` name only if declared; otherwise the refusal text names `dev/environment_settings.json`. A `path` value goes through `_path` (settled while it exists); a `text` value is at most 1,024 characters, printable, and settled at once; both pass `_credential_text` and `_PREFIXES`, so a credential-shaped value is refused and belongs in `credentials`. Reading differs from writing: a recorded name no longer declared is kept in the result with state `undeclared`, never raising, so the record still loads. `environment check` and `environment_summary` report that state as "no longer declared" and count a declared name with no value as unsettled (`_summary_counts` adds declared names to its unsettled count). `session.py environment set` help text and the descriptions table mention the list.
3. **The runners.** `project_setting_variables` is called in `execution_environment` (release) and in the ordinary-run branch of `runner.py`, for Python. For every other language, `process.child_env` merges the same variables, so each runner's child receives them without editing each runner. Order: the caller's environment and `release_env_drop` still win (a name already present in the caller's environment is not replaced, and a dropped `CAIRN_SETTING_X` is dropped); built-in names and `CAIRN_FOLDER_*` are unchanged. `child_env` reads the record only when called with a root, so the `build.py` version probes (`process.child_env()` with no root) are unchanged. Twins updated to match.
4. **Doctrine.** The settings paragraph of `dev/modules/test-graph.md` and `templates/modules/default-on/test-graph.md`; `dev/rules/development-environment.md` where it lists recorded entries; one `## Unreleased` line in `CHANGELOG.md`. No governing-layer (`AGENTS.md`) change.

The writer and its twin are a protected surface (the per-worktree interpreter binding writer); the plan review is therefore Internal plus Security Review.

## Scope check

The same as the accepted proposal. Nothing is added or dropped. The plan fixes the proposal's open choices: the file is `dev/environment_settings.json`, and the `process.child_env` merge supplies every non-Python language.

## Shown working

Through the test graph only, never plain `pytest`; the graph decides which permanent files to run.

- `tests/test_session_environment.py` (existing file, extended; no new test file): a declared `path` and `text` name record and read back with settled and stale states; an undeclared name and a `CAIRN_` name are refused, the first naming the list file; a credential-shaped `text` value is refused; a recorded name later removed from the list reads back as `undeclared`, the record loads, and `environment check` says so; a declared name with no value counts as unsettled; a malformed list is refused by name.
- The runner tests that already cover `execution_environment` and `child_env` (existing files, extended): a settled project setting reaches a Python test in an ordinary and a release run, and a native test child, as `CAIRN_SETTING_<NAME>`; an invocation override still wins; `release_env_drop` still drops it.
- **Security Review's planted case**: declare `NODE_OPTIONS`, record `--require=/tmp/planted.js`, and run a JavaScript test child. The child's `NODE_OPTIONS` is unchanged and only `CAIRN_SETTING_NODE_OPTIONS` carries the value. This is a disposable probe through the graph's JavaScript runner; record the command and result in the closeout. It is run on the Mac, where Node is available; I have not checked that Node is installed on this machine.
- Twins match byte for byte; run `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on this plan and the changed prose. Release-run coverage is not claimed beyond the files the graph selects.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their existing homes.
<!-- cairn:end verification-commands -->

## Review outcomes

None yet.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
