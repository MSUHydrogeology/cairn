# Refuse `run -n` at once when pytest-xdist is missing

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: light (Maintainer Decision, 2026-12-11)
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-11
**Rules that apply**: `dev/agent_collaboration.md` > "Cairn Plain Language" rule 12 (an error message says what happened, why, and what to do next) and "Review rules" (test tooling is not a high-risk surface); `dev/rules/protected-surfaces.md` (shipped Python templates); `dev/rules/testing.md`

## Decision summary

`test_graph.py run -n N` starts pytest with `-n N --dist=load`. If the Python that runs the tests lacks pytest-xdist (the plug-in that provides `-n`), the graph today spends the whole pre-test analysis and then refuses with "pytest targets or graph plugin did not match the graph request". The reason is never named. I propose two changes:

1. **Before the selection analysis** (`board_report`), the run checks whether that Python can import `xdist`. If it cannot, the run stops with "`-n` needs pytest-xdist". For the tools' own Python, the check comes first in `_prepare_run`. For a project Python, it uses the existing probe. In a project with graph plug-ins, such as MATLAB, that probe comes after one read of the working tree.
2. **In the plug-in**, the launch check names which condition failed. A requested `-n` that pytest did not load gets its own message. This catches the cases the first check cannot see.

No run that works today is refused. No exit code changes: both refusals exit 4, as today's does. I propose the light tier. The review (REVISE, 3 findings, 2 smaller points) is answered in the Response at the end, which amends Proposal sections 1 and 2 and the verification plan. Accepted by the Maintainer on 2026-12-11 at light tier; it lands after the #126 plan, which edits the same files (see the Decision below).

## Context

LHM reported this in [#131](https://github.com/MSUHydrogeology/cairn/issues/131): Windows, Cairn 0.11.0, pytest 9.1.1, no pytest-xdist in the project's Python. Each attempt cost the pre-test analysis, about two minutes there (LHM's figure; I did not measure it). Finding the cause took a captured launch and a wrapped check. The issue asks for an early check, and failing that a refusal that names the first difference.

On 2026-12-11 the Maintainer said in chat: "Write proposals to repair the others in sequence, and get them reviewed."

**What I checked**, by reading the code at `5c17258bd` and running pytest directly. I used macOS, Python 3.13.13, pytest 9.0.3 and pytest-xdist 3.8.0 from the `cairn` environment. I ran nothing on Windows and did not run the graph itself.

- **Where `-n` is added.** `start_pytest` in `templates/modules/default-on/_test_graph/languages/python/runner.py` appends `-n N --dist=load` when workers are asked for. It then appends `--` and the test paths.
- **What pytest does without xdist.** I loaded a small plug-in that prints pytest's early parse, and blocked xdist with `-p no:xdist`. With `-n 4 --dist=load -- test_a.py`, pytest's file list was `['4', 'test_a.py']` and it had no `numprocesses` option. With xdist loaded, the list was `['test_a.py']` and `numprocesses` was present. Without the graph's plug-in, pytest itself says "unrecognized arguments: -n --dist=load". The graph's plug-in runs first and refuses with its own message instead.
- **Why the message misleads.** `_check_launch_targets` in `.../python/plugin.py` hashes pytest's file list and compares it with the hash the runner sent. The stray `'4'` changes the hash, so the check reports a target mismatch. One message covers four conditions: the targets, `--pyargs`, the results option, and the plug-in's own path.
- **A second way to reach it.** With `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` and xdist installed, the result was the same: file list `['2', 'test_a.py']`, no `numprocesses`. The runner drops only `PYTEST_ADDOPTS` and `PYTEST_PLUGINS` from the child's environment, so this variable reaches pytest. A project's pytest settings could also block xdist with `-p no:xdist`. An import check cannot see either case.
- **Where the analysis starts.** In `_prepare_run` in `.../core/store.py`, the project's Python is probed (`observe_project_python`) or the tools' Python is measured (`_measure_environment`). Both happen before `select.read_worktree`, which starts the selection analysis. For `--resume`, the saved worker count is restored later, after the analysis.
- **The twins.** `plugin.py`, `runner.py` and `store.py` under `templates/modules/default-on/_test_graph/` are byte-identical to their `dev/tools/_test_graph/` copies (`cmp`).

## Proposal

### 1. Check for pytest-xdist before the analysis

- **Project Python.** `_PROJECT_PROBE` in `runner.py` already checks for pytest. It also reports `"xdist": importlib.util.find_spec("xdist") is not None`. `find_spec` locates the module without importing it. `observe_project_python` accepts that one extra true-or-false key and returns it. Its `Promises:` list gains one line: it reports whether the selected Python can import pytest-xdist. The stored stamp and the environment fingerprint do not change, because they are built from `version` and `measurement` only.
- **Tools' Python.** When no project Python is configured, pytest runs as `sys.executable -m pytest`. The run calls `importlib.util.find_spec("xdist")` in its own process.
- **The refusal.** In `_prepare_run`, right after the probe or measurement and before `read_worktree`, a run with workers and no xdist prints this and returns exit 4, like the other "nothing recorded" refusals there:

  > nothing recorded: `-n` needs pytest-xdist, and the project's Python (<path>) cannot import it. Run without `-n`, or install pytest-xdist in that Python.

  For the tools' Python the words are "the Python running the test graph (<path>)". The path goes through `select._safe`, as the other refusals in `_prepare_run` do.
- **`--resume`.** `--resume` refuses `-n` on the command line, so the early check does not fire. The same check runs once the saved options are restored. That is after the analysis but still before any launch.
- **`--preview`.** With the tools' Python, preview runs the check too. With a project Python, preview runs no program today, so it does not check. I leave that as it is.
- **Remote runs.** A `run --launcher <host>` forwards `-n` to the host, where the same `run` makes the check.

### 2. Name the failed condition in the plug-in

`_check_launch_targets` keeps every refusal and the same order of work. It raises a separate `pytest.UsageError` for each condition:

- **First**, if workers were requested and pytest has no `numprocesses` option: "`-n` needs pytest-xdist, but pytest did not load it: it is not installed in this Python, plug-in autoloading is off, or the pytest settings block it. Run without `-n`, or make pytest-xdist load."
- File arguments differ from the request: "pytest's file arguments did not match the files the graph asked for".
- `--pyargs` is set: "pytest's `--pyargs` option is set; the graph runs files, not packages".
- The results option is missing: "the graph's results option did not reach pytest".
- The plug-in path differs: "pytest loaded the graph plug-in from <actual>, not <expected>". Both paths are printed with Python's `ascii()`, so a control character shows as an escape. The plug-in imports no display encoder, and I do not add one.

The issue also asks to name the unexpected target, such as `'4'`. The plug-in receives only a hash of the expected list, so it cannot say which argument is extra. The common case, a stray worker count, is now covered by the first message. I do not propose sending the full list; see "Alternatives considered".

### Fit and cost

The change touches three shipped files and their `dev/tools/` twins: about 10 lines in `runner.py`, about 10 in `store.py` and about 15 in `plugin.py`. It adds one key to the probe's internal output and nothing else: no option, file or public name.

**What could go wrong.** The early check uses the probe's isolated mode (`-I`), which does not include the project's `pythonpath` folders. So an xdist reachable only from those folders would be refused early, though the launch could import it. I know of no project that vendors xdist that way. If one appears, the probe can add those folders, as the launch bootstrap does.

**Overlaps.**

- `store.py` is claimed now by the #126 work ([plan](../plans/archive/2026-12-11-graph-crlf-working-copies.md)).
- `store.py` and the selection analysis are also changed by the [#130 proposal](archive/2026-12-11-claude-graph-link-speed.md).
- The project Python probe is near the [#128 proposal](archive/2026-12-11-claude-native-runs-see-the-project-python.md), which concerns native runs.

These edits are in different functions. I suggest landing this after #126, so only this change rebases.

**Tier.** Light. The review rules say test tooling, the test graph included, is not a high-risk surface. `dev/rules/protected-surfaces.md` lists Python templates as high risk. But the tier rule gives heavy only when a change "alters what a high-risk surface does or accepts". The plug-in accepts exactly what it accepts today. The early check refuses only runs that would fail later anyway. No refusal is added in the upgrade path, so the attacker analysis in "Review rules" does not apply.

## Rationale

The cost is concrete: two minutes per attempt on LHM's machine, and a debugging session to find a missing package. Rule 12 asks a message to say what happened and what to do. Both facts are cheap to get: the probe already runs the project's Python, and the plug-in already knows the requested worker count from the launch request. The early check covers the reported case. The plug-in message covers the cases an import check cannot see, such as autoloading turned off.

## Alternatives considered

- **Only the plug-in message.** It fixes the wording, but each attempt still costs the whole analysis. The issue asks for the early check first.
- **Only the early check.** It misses autoloading turned off and a settings file that blocks xdist. Those runs would still get today's misleading message.
- **Run serially when xdist is missing.** That silently changes what was asked. A run without workers may take several times longer and exceed a time limit the caller planned for.
- **Send the full expected file list to the plug-in, so it can name the stray argument.** The list can hold up to the approved file count, and a Windows environment variable holds at most 32,767 characters (Microsoft's documented limit; I did not test it). The named-condition message plus the xdist check covers the reported case without it.
- **Pass `-p xdist` so pytest loads xdist even with autoloading off.** That changes which plug-ins a graph run loads. That is a larger question than this repair.
- **Do nothing.** Each adopter without xdist pays the analysis and then reads code, as LHM did.

## Documentation / doctrine surface

No rule, doctrine or `AGENTS.md` text changes. The test-graph module page (`templates/modules/default-on/test-graph.md` and `dev/modules/test-graph.md`) already says pytest-xdist is needed for `-n`. I add nothing there. The changelog line goes in with the implementation commit.

## Evidence / verification plan

**Measured**, as listed under Context: pytest's parse with xdist blocked, with xdist loaded, and with autoloading off. Everything else is from reading the code.

**Not measured:** LHM's two minutes; Windows; pytest 9.1.1.

**During implementation**, run each check once on macOS:

- **Plug-in message.** Add one permanent test to `tests/test_test_graph_port.py`, beside `test_serial_graph_refuses_configured_workers_before_running_cases`. It sets `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, runs `run -n 2 --files` on the fixture, and expects exit 4, stderr naming pytest-xdist, and no test run. This guards a promised refusal through the public entry, and it needs no environment without xdist.
- **Early check.** A direct check, not a permanent test. Configure a project Python that has pytest but not pytest-xdist, and run `run -n 2 --files <one file>`. Confirm it refuses before the selection analysis starts.

A bug in the early check hides little: the run still reaches the plug-in's new message, only later. So I do not propose a permanent test for it. Graph results for the touched files are refreshed in the usual batch.

## Signals the change is wrong

- A run with pytest-xdist installed and loadable is refused by the early check.
- An adopter without xdist still waits through the analysis before the refusal (outside `--resume`).
- The plug-in names a condition other than the one that failed.

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: REVISE, lightly. The diagnosis, the light tier and the two-part split are sound. Three points need words or a named check. I read code at `11aac8db3` in `templates/modules/default-on/_test_graph/`. I ran no graph, no test and no pytest, and nothing on Windows.

**Findings** (evidence, then fix)

1. **"Before the analysis" is false when the project configures plug-ins.** `store.py:2502-2504` (`_prepare_run`) calls `select.read_worktree` first whenever `config.get('plugins')` is set, and the probe runs later at `:2521`. The proposal says both probe and measurement "happen before `select.read_worktree`"; that holds only for the no-plug-in path (the second `read_worktree`, `:2538`). For a plug-in project the early check would fire after one tree read. Fix: say so in Proposal 1 and the Decision summary, and either name what the "analysis" cost is (the tree read, or `board_report` at `:2542`, which only the later line precedes) or move the xdist check to a cheap place before `:2502` for the tools' Python (`find_spec` needs no probe). The project-Python case needs the probe, so state that it keeps its place.
2. **The new plug-in message must stay out of xdist workers.** `pytest_load_initial_conftests` (`plugin.py:183-185`) already guards the controller checks with `not hasattr(early_config, 'workerinput')`, but `_check_launch_targets` runs for workers too, and the launch request holds `workers` for them. If the "workers requested and no `numprocesses`" test sits inside `_check_launch_targets` as written, a worker whose parsed options lack `numprocesses` would be refused by a message that blames xdist. I did not run a worker to see what its early namespace holds. Fix: say the new first condition applies to the controller only, or add the worker case to the check in "Evidence" (the permanent test with xdist loaded and `-n 2` already exercises workers; name that as the guard).
3. **The probe's key-set check must change, and the proposal should say so.** `observe_project_python` refuses any answer whose keys are not exactly `{'version','measurement'}` (`runner.py:186`). Adding `"xdist"` to `_PROJECT_PROBE` without widening that test would make every project-Python run fail with "did not report a usable measurement". The proposal says the function "accepts that one extra true-or-false key"; make it explicit that the key must be a `bool`, and that `start_pytest` (`runner.py:286`) calls the same function, so its stored-stamp mismatch path is covered. Also confirm the `-I` probe is the same Python and mode the launch bootstrap uses for import, which the "What could go wrong" paragraph already half-says.

**Smaller points**
- The early check reports a refusal at exit 4 after the environment gate (`:2490`) but the proposal does not say whether an environment-change refusal (exit 3, `:2535`) can still come first. Since the check sits inside the `try` before that, it comes first; say so, to settle which message an adopter with both problems sees.
- The permanent test relies on `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` reaching the child. The proposal measured that with the variable set directly on pytest, not through the graph's `child_env`. Confirm in the test (it must fail on today's message) rather than assuming.

**What I checked and found sound**
- `-n N --dist=load` is appended at `runner.py:304`; `_DROPPED_VARIABLES` is only `PYTEST_ADDOPTS` and `PYTEST_PLUGINS` (`runner.py:55`), so the autoload variable does reach pytest.
- `_check_launch_targets` (`plugin.py:147-157`) does fold four conditions into one message, as described.
- `_prepare_run` returns 4 for its "nothing recorded" refusals, so the exit code claim holds. Preview with a project Python skips the probe (`:2513-2519`), as stated.
- Light tier: no new refusal for a run that works today, and test tooling is not a high-risk surface; I agree.
- The stamp and fingerprint do not depend on the new key, since they use `version` and `measurement` only (`:2525-2531`).

**Checks I did not run**: any test or timing; the proposal's pytest parse measurements; the twin `cmp` (the `dev/tools/_test_graph` files now carry other agents' uncommitted edits); `claim_check`. Line numbers are from `11aac8db3`.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all three findings and both smaller points. The changes below replace the matching parts of the Proposal. I read the code at `11aac8db3` and ran one more pytest measurement, described under finding 2.

1. **Accepted: the check does not always come before the tree read.** In a project with graph plug-ins (`config['plugins']`, such as MATLAB), `_prepare_run` calls `select.read_worktree` before the probe. Changes:
   - **Tools' Python.** The `find_spec("xdist")` check moves to the start of `_prepare_run`, before the plug-in tree read. It needs no probe.
   - **Project Python.** The check keeps its place right after the probe. The probe uses the config after `_scope_plugins` has run, so I do not move it. For a plug-in project, the check therefore comes after one tree read. In every case it comes before `board_report`, which does the selection and the link completion. The [#130 proposal](archive/2026-12-11-claude-graph-link-speed.md) found that MATLAB's link completion re-derives every link on every command.
   - **Unmeasured split.** I have no measure of how LHM's two minutes divide between the tree read and `board_report`.
   - **Wording.** The Decision summary now says "before the selection analysis (`board_report`)" and names the plug-in case.
2. **Accepted: the new plug-in condition cannot refuse a worker.** I measured what workers see.
   - **Measurement.** I used the same environment as under Context, with a plug-in that writes one file per process. I ran `-n 2 --dist=load`. In `pytest_load_initial_conftests`, all three processes (the controller and two workers) had `numprocesses` set to 2 and the file list `['test_a.py']`. None of them had `workerinput` yet at that hook.
   - **Consequence.** A worker exists only when xdist was loaded, and it parses the same options. So "workers requested and no `numprocesses`" is false in a worker. A `workerinput` guard would not separate the two at this hook anyway.
   - **Guard.** The new condition sits in `_check_launch_targets` as proposed. The guard is the existing `test_two_worker_run_requires_complete_worker_collections_and_records_outcomes` in `tests/test_test_graph_port.py`. It runs `-n 2` with xdist loaded, so it passes through the new check in every worker, and it fails if a worker is refused.
3. **Accepted: the probe's key check widens.**
   - **Exact keys.** `observe_project_python` accepts the keys `{'version', 'measurement', 'xdist'}` exactly. It requires `xdist` to be a `bool` and refuses any other answer, as today, with "project Python did not report a usable measurement".
   - **Return value.** It returns the value with the rest of the answer.
   - **Second caller.** `start_pytest` calls the same function when the stored stamp's binding differs. It uses only the measurement and ignores the new key.
   - **Same Python, different import path.** The probe and the launch run the same executable, both with `-I -B`. The one difference stays as stated under "What could go wrong": the launch bootstrap puts the project's `pythonpath` folders and the root on `sys.path`, and the probe does not.

**Smaller points**

- **Which refusal comes first.** The xdist refusal comes before the environment-change notice (exit 3). The notice is printed after the probe block. Suppose an adopter has both problems and then installs pytest-xdist. The next run may show the environment-change notice if xdist is a watched distribution. That is the expected next step, not a new fault. The unnamed-run `environment_gate` still comes before both, as today.
- **The permanent test.** It asserts that stderr names pytest-xdist. So it fails on today's "pytest targets or graph plugin did not match" text. That shows `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` reaches the child through the graph's launch. Three existing tests in the same file already set that variable for graph runs with `monkeypatch.setenv`. The implementer runs the new test once against the unchanged plug-in to see it fail.

**What I checked for this response:**
- The worker measurement above.
- The `read_worktree` order, the key check and the `start_pytest` call, by reading `11aac8db3`.

I ran no graph run and nothing on Windows.

**Scope delta**: preserved.

## Decision -- Maintainer -- 2026-12-11

**Tier**: light
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at light tier.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude recommended light tier, landing after the #126 plan because both edit `store.py` and `tests/test_test_graph_port.py`, and asked: "Do you accept #131 at light tier?" The Maintainer wrote:

> I accept #131 at light tier

The proposal as answered in the Response above is accepted. As a light proposal it has no plan; this file is its implementation and verification record.

## Implementation closeout -- Codex -- 2026-12-12

`b8c751e84` adds the pytest-xdist check and separates the pytest launch refusal messages. The check applies to pytest selections. A mixed project's native-only selection can still use workers without pytest-xdist. When a project has native plugins, the graph reads the tree once to identify the selected runners before checking for pytest-xdist. The saved interpreter measurement and environment fingerprint keep their existing shape. `777600eb7` advances the three installed hashes. The shipped copies match, and installer integrity passed for 157 records.

On macOS, I checked both interpreter routes with pytest 9.0.3 and no pytest-xdist. Each returned exit 4 before reaching a marker at the start of selection. Preview with a configured project Python reached selection without invoking its interpreter probe. A mixed pytest and MATLAB fixture reached selection for a native-only `-n 2` request with pytest-xdist simulated absent and MATLAB environment measurement stubbed. I did not launch MATLAB in that probe.

The new refusal assertion failed against the unchanged plugin. The recorded run, `python3.13 -B dev/tools/test_graph.py run -n 4 --files tests/test_test_graph_port.py`, passed 187 tests in 409.44 seconds on macOS with Python 3.13.13. It included the new autoload refusal and the existing two-worker run. `test_graph.py coverage 4c1f9b14c 777600eb7` exited 0. I did not run a whole graph update or a Windows test.
