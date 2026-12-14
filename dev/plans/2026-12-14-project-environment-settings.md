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

## Plan review: Internal and Security Review (Reviewer, 2026-12-14)

Findings only; no verdict. I read the plan against `environment.py`, `process.child_env` and `python/runner.py` at HEAD 4c6bb1f6e. I ran no tests and built no probe.

1. **Item 3 does not work as written.** `child_env(extra)` takes no root and no runner passes one: the calls in `interpreted.py`, `r/runner.py`, `julia/runner.py` and `javascript/runner.py` all pass only extras. "Merge in `child_env` without editing each runner" needs either a new `root` parameter that every one of those callers must supply, or a per-runner edit. The plan's claim "no new symbol, no runner edits" and its "reads the record only when called with a root" cannot both hold. State which; the touched-file list and the twin list change with the answer.

2. **"Invocation override still wins" is not the same in a native child.** `child_env` starts from the `HOST_ENV` allow-list, so a caller's `CAIRN_SETTING_X` never reaches a native child, and "not replaced if already present" has nothing to test. Say what the rule is for native children (the project record, or nothing) and test that rule, not the Python one. `release_env_drop` is read only by the Python release branch (`config.py`, `runner.py:722`); `child_env` has no config. Dropping `CAIRN_SETTING_X` for native children is therefore either unsupported or needs config plumbed in. Name which.

3. **Security: prefixing makes the planted `NODE_OPTIONS` case safe, and the plan's probe tests the right thing.** Residual points to settle: (a) the list is read from the candidate checkout, so a pull request controls which names exist and whether a name is `path` or `text`; the value still comes from the local record, so the exposure is naming only, but say so. (b) A `text` value is arbitrary printable text of 1,024 characters, handed to every language's test child. That is within the project's own trust, but the plan should record it as the stated residual risk, since the credential screen is a shape heuristic, not a guarantee. (c) `{'not_used': True}` is "settled" in `_validate`; `project_setting_variables` must require a string value, as `execution_environment` does today. Add that to its promises.

4. **Malformed list versus "never raise".** `read_environment` will call `declared_settings`, so one malformed committed list makes `environment check`, the record read and every graph run fail. That is fail-closed and defensible, but it contradicts the promise that `project_setting_variables` never raises. Decide, and test that a malformed list gives one clear refusal rather than a traceback in a graph run.

5. **Upgrade ownership.** `templates/core/dev/environment_settings.json` ships `{}`. The plan does not say whether an upgrade overwrites an adopter's edited list. Name the file as project-owned (as `dev/rules/` is) or the feature loses its list on the first upgrade.

6. **"Kernel's checked reader" is not an existing symbol** in `environment.py`. Say what the read does (size limit, regular file, no link, UTF-8 JSON, duplicate keys) so the Security Review has promises to check.

7. Minor: the name regex in the list (`[A-Z]...`) is stricter than `_validate`'s; keep one source. Test files stay within the "extend existing" aim.

Neutral briefing: the accepted outcome holds. The open choice is item 1, because it sets the size of the runner change and the twin edits. Items 2 and 4 are wording decisions. Item 5 is a small addition. Checks not run: all tests, the claim check, the Node probe.

## Plan review: Security Review (Security Review, 2026-12-14)

Findings only; no verdict. Read at HEAD 5292546bb against `environment.py`, `contained.py`, `process.py`, `python/runner.py`, `javascript/runner.py` and `core/launcher.py`. One throwaway probe, described in finding 1, then discarded. No tests run.

1. **The release run would pass a declared name under its own name.** `execution_environment` (`runner.py:730-736`) copies every settled `settings` entry under its own name. Once `_validate` accepts declared names, a declared `NODE_OPTIONS` or `LD_PRELOAD` reaches the release pytest process unprefixed unless the caller already set it. The probe: I stubbed `session_kernel().read_environment` to return a settled `settings.NODE_OPTIONS` and called `execution_environment`; the result held `NODE_OPTIONS=--require=/tmp/planted.js`. That is the proposal's rejected alternative. The planted Node case would not catch it, because `child_env` starts from `HOST_ENV`. **Fix:** in item 3, have the existing loop copy only `_NAMES['settings']` and take project names only from `project_setting_variables`. Add a release-run case to the planted test: the release environment has no bare `NODE_OPTIONS`, only `CAIRN_SETTING_NODE_OPTIONS`.

2. **Which `child_env` callers get settings.** `child_env` also builds the environment for the launcher (`launcher.py:62,89`, a command run through a remote host) and for the version probes (`build.py`, `launch.py:325`, `runner.py:184`). **Fix:** item 3 names the test-child callers that pass a root and says that the launcher and the probes never get settings.

3. **The JavaScript sandbox.** The Node child runs with `--permission` and can read only the root and its own temporary folder (`javascript/runner.py:63`). A `path` setting, which always lies outside the checkout, arrives as text the test cannot read. **Fix:** add the words "the JavaScript runner's read permissions are not widened for settings" to item 3.

4. **A declared kind changed after a value was recorded.** If a commit changes a declared name's kind from `text` to `path`, `_path` (`environment.py:116-121`) raises on read for the recorded value. One commit would then stop every graph run and `environment check`. **Fix:** read the entry as `stale`, and add a test for it.

5. **Reading the list.** `read_regular_bytes(path, limit, root=root)` (`contained.py:468`) exists and refuses links, special files and files that change during the read. **Fix:** finding 6 of the first review names it, with a byte limit. Pass descriptions through `encode_display` when printing.

Accepted residual risk: the list file can be changed by any commit, and a `text` value is screened only by its shape.
