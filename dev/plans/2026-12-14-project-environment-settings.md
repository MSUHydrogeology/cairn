# Plan: Let a project record its own environment settings

**Source proposal**: dev/proposals/archive/2026-12-14-claude-project-environment-settings.md
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 5292546bb (Reviewer, 2026-12-14); plan security f233e0059 (Security Review, 2026-12-14)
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
| `declared_settings(root)` (public, in `environment.py`) | Return the project's declared settings as `{name: (kind, description)}`, or refuse a malformed file. Promises: read the list with `read_regular_bytes` (regular file, no link, no change during the read, at most 64 KiB, UTF-8 JSON, duplicate keys refused); apply the one shared name rule; an absent file means none; a malformed file raises one `LifecycleError` naming the file. | New; no existing reader of a project-owned list in the kernel. |
| `project_setting_variables(root)` (public, in `environment.py`) | Return `{'CAIRN_SETTING_<NAME>': value}` for each settled declared entry. Promises: include only settled entries whose value is a string (a `not_used` marker is skipped); skip unsettled, stale and undeclared entries and never raise for them; raise the list's one refusal if the list is malformed. | New; the one place both runners get names, so Python and `child_env` do not each re-derive them. |
| `_project_check(root, name, value)` (private) | Validate a declared `path` or `text` value and return its state. | Extends the folder branch of `_validate`. |

`_validate` gains a branch for a `settings` name that is not built in; `_NAMES['settings']` stays the four built-ins. `process.child_env` gains a keyword `root=None`; no new symbol (see item 3). The name pattern is one module constant used by the list reader and the writer.

## The work

1. **The list.** New file `dev/environment_settings.json`, shipped empty (`{}`) as `templates/core/dev/environment_settings.json`. Form: `{"DATA_DIR": {"kind": "path", "description": "Where the model reads its inputs."}}`. Names follow `[A-Z][A-Z0-9_]{0,63}` and may not start with `CAIRN_`; kind is `path` or `text`; the description is one printable line of at most 200 characters; at most 64 entries. Anything else refuses the whole file by name, so a malformed list never silently becomes an empty one. The file is project-owned: an upgrade never overwrites an adopter's edited copy (the same treatment as `dev/rules/`); the plan names it in the installer's project-owned list.

2. **The writer** (`dev/tools/_session/environment.py` and its twin). `declared_settings` reads the list. `_validate` accepts a non-built-in `settings` name only if declared; otherwise the refusal text names `dev/environment_settings.json`. A `path` value goes through `_path` (settled while it exists); a `text` value is at most 1,024 characters, printable, and settled at once; both pass `_credential_text` and `_PREFIXES`, so a credential-shaped value is refused and belongs in `credentials`. Reading differs from writing: a recorded name no longer declared is kept in the result with state `undeclared`, never raising, so the record still loads. `environment check` and `environment_summary` report that state as "no longer declared" and count a declared name with no value as unsettled (`_summary_counts` adds declared names to its unsettled count). A declared kind that later changes (for example `text` to `path`) makes a recorded value that no longer fits read as `stale`, never raising. Descriptions are shown through `encode_display`. `session.py environment set` help text and the descriptions table mention the list.
3. **The runners.** `execution_environment` keeps its loop for the built-in `settings` names only (`_NAMES['settings']`); a declared name is never copied under its own name, in a release run or any other. Project settings come only from `project_setting_variables`, added to `execution_environment` and to the ordinary-run branch of `runner.py` for Python. There the caller's environment wins and `release_env_drop` can drop a `CAIRN_SETTING_` name. For native test children, `process.child_env(extra=None, *, root=None, drop=())` merges `project_setting_variables(root)` when `root` is given: a `CAIRN_SETTING_<NAME>` that the caller's own environment already holds wins over the record (the child receives the caller's value, though `HOST_ENV` would otherwise hide it), and a name listed in `drop` (the project's `release_env_drop`, compared as the Python branch compares it) is not passed. Each test-child caller passes `root` and its run's `drop`: `interpreted.py` (`unit_env`), `r/runner.py`, `julia/runner.py`, `javascript/runner.py` and the test-run environment in `build.py` (line 383). The version probes (`build.py`, `launch.py:325`, `python/runner.py:184`) and the launcher (`core/launcher.py`) pass no root and never receive settings. Native children follow the same rule as Python: caller's value wins, a dropped name is not passed. Where a caller has no config at its call site, it takes `release_env_drop` from the same loaded config its runner already receives; the implementer records any caller where that is not possible as a Scope delta. The JavaScript runner's `--permission` read list is not widened, so a `path` setting reaches a Node test as text it cannot read. A malformed list fails the run with the list's one-line refusal, not a traceback. Twins updated to match.
4. **Doctrine.** The settings paragraph of `dev/modules/test-graph.md` and `templates/modules/default-on/test-graph.md`; `dev/rules/development-environment.md` where it lists recorded entries; one `## Unreleased` line in `CHANGELOG.md`. No governing-layer (`AGENTS.md`) change.

**Accepted residual risk.** Any commit can change the list, so a pull request controls which names exist and their kinds; the value still comes from the local record, so the exposure is naming only. A `text` value is screened only by its shape, not guaranteed free of secrets, and goes to every test child within the project's own trust.

The writer and its twin are a protected surface (the per-worktree interpreter binding writer); the plan review is therefore Internal plus Security Review.

## Scope check

The same as the accepted proposal. Nothing is added or dropped. The plan fixes the proposal's open choices: the file is `dev/environment_settings.json`, and a `root` option on `process.child_env`, passed by each test-child caller, supplies every non-Python language.

## Shown working

Through the test graph only, never plain `pytest`; the graph decides which permanent files to run.

- `tests/test_session_environment.py` (existing file, extended; no new test file): a declared `path` and `text` name record and read back with settled and stale states; an undeclared name and a `CAIRN_` name are refused, the first naming the list file; a credential-shaped `text` value is refused; a recorded name later removed from the list reads back as `undeclared`, the record loads, and `environment check` says so; a declared name with no value counts as unsettled; a malformed list is refused by name, and the same refusal arrives as one line from a graph run; a declared kind changed from `text` to `path` after recording reads as `stale`; a `not_used` marker is not passed to a test.
- The runner tests that already cover `execution_environment` and `child_env` (existing files, extended): a settled project setting reaches a Python test in an ordinary and a release run, and a native test child, as `CAIRN_SETTING_<NAME>`; for Python, an invocation override still wins and `release_env_drop` drops a `CAIRN_SETTING_` name; for a native child, a caller's own `CAIRN_SETTING_<NAME>` wins over the record, a name in `release_env_drop` is not passed, and a probe or launcher call gets none.
- **Security Review's planted case**: declare `NODE_OPTIONS`, record `--require=/tmp/planted.js`, and run a JavaScript test child. The child's `NODE_OPTIONS` is unchanged and only `CAIRN_SETTING_NODE_OPTIONS` carries the value. A second case calls `execution_environment` with the same record: it holds no bare `NODE_OPTIONS`, only `CAIRN_SETTING_NODE_OPTIONS`. This is a disposable probe through the graph's JavaScript runner; record the command and result in the closeout. It is run on the Mac, where Node is available; I have not checked that Node is installed on this machine.
- Twins match byte for byte; run `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on this plan and the changed prose. Release-run coverage is not claimed beyond the files the graph selects.

**Results** (Mac, Python 3.13.13, `python -B dev/tools/test_graph.py run --files …` from a clean worktree):
- Implemented in `e5eb2bbb6` (lock `2a2af9a26`), with `0c7d2d3d6` (the installer listed `dev/environment_settings.json` twice after a shared-tree commit picked up the line; 219 installer test errors) and `98c50c8f2` (two runner tests updated for the graph-runs-in-one-try change).
- At `cd39f0654`, 12 files with the canaries: failed on the duplicate mapping. At `0c7d2d3d6`: 8 of 9 passed; the canary `tests/unit/test_test_graph_select.py` failed on another writer's file, so nothing was recorded.
- At `6db65dab5`: `tests/test_session_environment.py`, `tests/test_compiled_runners.py`, `tests/test_native_runners.py`, `tests/test_session_kernel.py` passed; `tests/test_test_graph_store.py` was already green there. `tests/test_interpreted_rows.py` passed at `98c50c8f2`.
- The planted `NODE_OPTIONS` case was run by the implementer with a disposable script and a real Node v26.14.0 child: no bare `NODE_OPTIONS` reached the child or the release environment; only `CAIRN_SETTING_NODE_OPTIONS` carried the value.
- Not run: Linux and Windows; they wait for the next grouped refresh.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their existing homes.
<!-- cairn:end verification-commands -->

## Review outcomes

1. Taken, plan review 1: item 3 adds a `root` keyword to `child_env`, and lists each caller that passes it and each that does not; the planned-symbols note says so.
2. Taken, plan review 2: item 3 gives native children the same rule as Python (caller's value wins; a name in `release_env_drop` is not passed) through `child_env`'s `root` and `drop` options; Shown working tests each.
3. Taken, plan review 3: the residual-risk paragraph covers naming-only exposure and the `text` heuristic; `project_setting_variables` requires a string value.
4. Taken, plan review 4: a malformed list raises one refusal and fails the run in one line; the promise "never raise" now covers leftover names only, and Shown working tests it.
5. Taken, plan review 5: item 1 names the list project-owned.
6. Taken, plan review 6: the `declared_settings` promises name `read_regular_bytes` and its checks and the 64 KiB limit.
7. Taken, plan review 7: one shared name-pattern constant is named in the planned symbols note.
8. Taken, security review 1: item 3 restricts the release loop to built-in names, and the planted test adds a release-environment case.
9. Taken, security review 2: item 3 names which `child_env` callers get settings; probes and the launcher get none.
10. Taken, security review 3: item 3 says the JavaScript read permissions are not widened.
11. Taken, security review 4: item 2 reads a recorded value whose declared kind changed as `stale`; Shown working tests it.
12. Taken, security review 5: item 2 and `declared_settings` use `read_regular_bytes` and show descriptions through `encode_display`.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Code review: Internal (Reviewer, 2026-12-14)

Findings only; no verdict. I read `e5eb2bbb6`, `0c7d2d3d6` and `98c50c8f2` against the plan, and ran one disposable probe (a temporary repo with a real list and record, no mocks). I ran no permanent test file. I did not run Linux or Windows.

1. **Unrelated work is in the implementation commit.** `e5eb2bbb6` also adds `dev/tools/_architecture/consumer/checks.py` and its twin under `templates/modules/team-gated/_architecture/consumer/` (528 lines each) and changes `tests/test_consumer.py` (58 lines). None belongs to this plan, and the commit body does not mention them. Closes it: the author names the owning plan for these files in the closeout, or the Maintainer notes they were reviewed elsewhere.
2. **The ordinary Python run and the five native wirings have no test.** The plan's Shown working promises a setting reaches a Python test "in an ordinary and a release run" and a native child. Only `execution_environment` (release) and `process.child_env` are tested, with `project_setting_variables` patched. Deleting the `_project_settings` lines in the `else` branch of `start_pytest`, or `root=`/`drop=` in `r/runner.py`, `julia/runner.py`, `javascript/runner.py`, `interpreted.scratch_env` or `build.py`, fails no test (grep of `CAIRN_SETTING` in `tests/` finds only the three files above). Closes it: in the existing runner tests, assert that each row's `child(...)` environment and the ordinary-run environment carry a patched `CAIRN_SETTING_X`.
3. **A `text` value is not "printable".** Plan item 2 says printable; `_project_check` excludes only ASCII controls. The probe recorded a value holding the Unicode line separator and it reached `child_env` unchanged; a right-to-left override is also accepted. Closes it: add `value.isprintable()` to the `text` branch, in the dev file and its twin.
4. **Compile children get the settings too.** `build.py` `self.env` serves `Build.child` for compilers as well as test programs; the plan names only the test-run environment. Closes it: say so in the test-graph module sentence, or pass settings only for `kind='run'`.
5. **Closeout gaps.** The planted `NODE_OPTIONS` command is not recorded (the plan asks for it); `python tests/check_cairn.py` has no result; twins match (I checked with `cmp`).
6. Observation: a hand-edited record entry under an undeclared name now loads as `undeclared` with its value unchecked (I loaded a dict value under `CAIRN_EVIL`); before, the read refused it. The plan intends this and nothing passes such a value on.

Probe established: real list and record reach `child_env` as `CAIRN_SETTING_*` only, `drop` and a malformed or linked list behave as promised. Not run: all graph runs, Node, other hosts.
