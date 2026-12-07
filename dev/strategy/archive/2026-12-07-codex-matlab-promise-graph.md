# One promise graph for LHM’s Python and MATLAB tests

**Author**: Codex (Strategy)
**Model**: gpt-6.2-astra
**Date**: 2026-12-07
**Status**: promoted (→ [native test graph adapter proposal](../../proposals/archive/2026-12-07-codex-native-test-graph-adapters.md))
**Type**: design-exploration
**Surfaces this would feed**: v0.10.1 step 2 (shipped in [CHANGELOG](../../../CHANGELOG.md)), issue #114, and a possible test-graph proposal.

## Summary

LHM already has native MATLAB tests. I recommend trying one of them through Cairn’s existing `select`, `run --files` and `status` commands. Python can still coordinate the run. The graph needs to know which behavior a test guards, what can change its answer, and whether the named file actually passed. MATLAB can supply that evidence through its own test framework. The first design choice is whether to let MATLAB identify its test files directly or have LHM maintain a Python test wrapper for each native file.

## What I checked

I traced declaration reading, test discovery and saved-result keys in Cairn at `4639cb629`. The coverage reader accepts Markdown promise comments, including one in a notebook’s first Markdown cell. Test discovery accepts Python filenames matching pytest conventions. The guard reader expects a Python syntax tree, and the result-key builder starts from Python test files. Changing a filename filter alone would leave MATLAB files without the inputs needed to reuse a pass. The runner launches pytest and checks its collection and outcomes. [Selector and keys](../../tools/test_graph.py) · [Runner and file verdicts](../../tools/test_graph_run.py)

I read LHM at commit `9e8e2e977`. Its graph configuration already includes its test folder and model code. I ran neither MATLAB nor pytest.

LHM’s `run_all.m` sets MATLAB’s search path order and runs the entire test folder. Its latent-heat test class contains two methods and describes the expected behavior in a promise comment. Both methods use a shared comparison helper. The model function documents inputs and units but has no marked promise block. The test’s three-argument calls use `unit_conversions` and bypass the optional call to `sat_vap_pressure`.

External-repo paths: `dev/tests/matlab/run_all.m`, `dev/tests/matlab/characterization/test_latent_heat_evap.m`, `dev/tests/matlab/+lhmtest/TestCase.m`, and `lhm/helper/physical/latent_heat_evap.m` in LHM.

## What belongs in the graph

The graph gives each promise a source owner and records a verdict for each test file. A saved result is tied to its input hashes and the commit tested. Promise declarations and guards guide selection and coverage. A Python test and a MATLAB test can guard the same owner and keep their own file results. [Current graph](../../modules/test-graph.md) · [Archived starting note](2026-11-30-claude-the-promise-graph.md)

For the LHM trial, the model function could own one file-level `% Promises:` block covering the result and its units. The MATLAB test could name that file in a `% Guards:` list. Repository-relative paths distinguish same-named files. The test’s existing numerical assertions would still provide the evidence. The graph also needs the files used to produce it, including the shared comparison helper, the conversion function MATLAB resolved and the path setup. Those inputs can be declared for the trial. Inspect their resolved locations in the private checkout before reusing a result. This matters in LHM, which has a `unit_conversions.m` under both `frontend/` and `lhm/`.

An edit to the function body should select its own guards. Changing the promise should also select tests of known direct callers, one level. For example, LHM’s `latent_flux.m` calls `latent_heat_evap`. For this trial LHM could declare that call in the caller’s source and have its test guard the caller. That distinction lets a promise edit reach the caller’s test while a body edit reaches only the edited owner’s guards. Changing a shared test helper should select its users. Selection and saved-result keys must agree in each case. An unresolved dependency must be visible and prevent reuse of the affected pass. The assumption to test is that LHM can describe this limited set of links without maintaining a second model of its code.

## Options

| Option | What LHM gains | What it costs |
|---|---|---|
| Keep the current runners | LHM keeps its documented MATLAB workflow. | A MATLAB pass stays outside Cairn’s graph. |
| Have pytest launch MATLAB | Cairn can use its current Python runner. | One wrapper around the suite gives one verdict. Per-file wrappers can restore detail, but LHM must keep their identities, inputs and outcomes aligned with the native files. |
| Let the graph dispatch selected files to pytest or MATLAB | Both languages can guard the same owner and report each test file under its own path. | Cairn must connect native discovery, dependencies and run evidence to its existing result store. |

## A first trial and what would settle it

I favor direct dispatch for the existing latent-heat test on one licensed LHM host. Keep discovery narrow enough to recognize the chosen test class and its declared files. Reuse LHM’s path setup and its test assertions. MATLAB’s `testsuite` can collect a named file, and `TestResult` identifies each case and reports failure and incomplete execution. Match the collected identities to returned outcomes. An empty suite, a missing outcome or an unavailable runtime cannot produce a pass. Preserve LHM’s practice of treating an incomplete case as unsuccessful. Record the host and MATLAB runtime with the evidence so that a pytest pass cannot vouch for a MATLAB run. [MathWorks test collection](https://www.mathworks.com/help/matlab/ref/testsuite.html) · [MathWorks test results](https://www.mathworks.com/help/matlab/ref/matlab.unittest.testresult-class.html)

A later proposal could demonstrate that the two existing test methods produce one current file result, that a deliberately failing assertion removes green, and that the graph selects the expected files after a body, promise or helper edit. Include one unrelated Python test as a control and one declared direct caller to distinguish the first two edits. The existing file-count approval still applies across both runners. This is an ordinary model-unit test on fixed inputs. Release certification, whole-model validation and automatic inference of MATLAB calls each need evidence beyond this example.

Before promotion, establish which host and runtime LHM would use, how its existing path setup can serve a selected file, and whether the resolved dependencies can be recorded economically. If the graph cannot distinguish the intended model copy from one earlier on the MATLAB path, or cannot account for the test’s helper inputs, this trial has not established that a saved native pass is reusable.
