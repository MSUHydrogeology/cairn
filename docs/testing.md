# Testing that scales: promises and the test graph

<!-- promises: Explains why agentic coding tangles a test suite, and how promises, guards and the test graph keep testing narrow, fast and meaningful. -->

AI coding agents write tests quickly, and they rarely remove one. Each change adds tests for the details it touched. Over months the suite grows faster than the code, slows every change, and stops saying what it protects: nobody can tell which test guards which behaviour, so nobody dares delete one. Cairn's answer is a testing design that stays narrow as a project grows.

## Promises: the code says what it does

In Cairn, every piece of code and every functional Markdown page declares what it does. Each declaration is a **promise**: behaviour a caller can rely on, including what is refused. It lives with the code that keeps it:

* in Python, a `Promises:` list in the docstring of a public function, class or module;
* in each other test language (MATLAB, JavaScript, Julia, R, Rust, C, C++, Fortran and Java), a `Promises:` list in the comment directly above the function, in that language's own comment form;
* in Markdown, a `promises:` HTML comment at the top of the page.

```python
def route_flow(network, inflow):
    """Route an inflow through a river network.

    Promises:
    - Returns one flow value for every reach.
    - Refuses a network with a loop.
    """
```

A test exists to keep a promise true. It names the promises it checks in a `Guards:` list at the top of its docstring, naming the function, class, module or file whose promise it guards:

```python
"""Routing keeps its flow promises.

Guards:
- flow.route_flow
"""
```

The same list in C++ sits in the test file's opening comment, and names a function the same way:

```cpp
// Guards:
// - src/groundwater.cpp::gw.solve
```

A test that guards no promise has no stated reason to exist. A test that checks a private detail, the exact wording of a message, or a second input that takes the same code path adds cost without protecting anything a caller relies on. Cairn's testing rule keeps a test only for a listed promise checked through a public entry point.

## The test graph: run only what a change can affect

Promises and guards map what the code does to the tests that check it. Cairn's test graph uses that map to decide which results to keep:

* **An implementation edit with unchanged promises** keeps saved results when the test inputs stay the same. Choose focused checks to verify the edit.
* **A changed or removed promise** selects its guards and the tests of known direct callers, because callers relied on the old promise.
* **An edit to a test, fixture or other tracked test input** can select the tests that depend on it. A glob such as `guides/**/*.md` watches matching files, including the first addition and last deletion.

![Two edits to the same function. A body edit keeps all three saved results. A promise edit selects the function's guard and a direct caller's test.](assets/promise-to-rerun.svg)

Suppose `report` calls `balance`, and `balance` calls `recharge` in a different file. If the promised units of `recharge` change, the graph selects tests guarding `recharge` and `balance`. The change stops there. A test guarding only `report` keeps its pass. If two visible definitions could supply the call, the graph follows both.

When a test chooses its target at runtime, name that target in the guard. For example, a Python test running a MATLAB function through the engine can guard `src/leaf.m::leaf`. MATLAB authors can also list known target files under `% Calls:` in the calling file. That declaration covers all the Promises in the listed files.

Each saved result records the declarations and test inputs it covers. It continues to apply while those inputs still match. A run that stops partway keeps the results it already recorded.

Name the narrowest promise owner the test checks. A function guard follows that function's promises. A whole-file guard can also pick up promise changes unrelated to the test.

For a collection, start with a directory name. `guides/*.md` matches Markdown directly in `guides`. `guides/**/*.md` also includes nested guides. `guides/**` covers every admitted file below `guides`. Matching is case-sensitive on every host. The reason `inventory` means the test checks which paths exist. A content edit can still select it.

## Day to day

The test graph installs with Cairn as the `test-graph` module. It reads tests in Python, MATLAB, JavaScript, Julia, R, Rust, C, C++, Fortran and Java, and the promises of Markdown pages. Each language is a plugin that a project turns on in its graph settings (`init` writes Python's when it finds Python tests). Facts that belong to one language, such as Python's settings, are on the [module page](../templates/modules/default-on/test-graph.md).

1. **Set it up once.** `python dev/tools/test_graph.py init` writes the graph's settings into `pyproject.toml`.
2. **See what a change selects.** `python dev/tools/test_graph.py run --preview` lists the test files it would run, and runs nothing.
3. **Run them.** `python dev/tools/test_graph.py run` runs the selection and records each result.
4. **See where things stand.** `python dev/tools/test_graph.py status` shows which test files are green, stale or failed.

A few rules keep this cheap and safe:

* **Large runs need direct approval.** Get the Maintainer's approval to exceed the routine limit (`routine_run_file_threshold`, 10 by default) of distinct files for the agreed work on one host, including follow-up launches. Use the count from `--preview` for `--maintainer-approved N`. If the count changes, check that the files and host are still within the approval before updating `N`. Run the whole suite only when the Maintainer calls for it.
* **A changed environment runs a canary first.** When a test program's version, an installed package outside its allowed range or the graph's settings change, a small set of canary tests runs before anything else is recorded (`--new-environment`).
* **Each machine keeps its own results.** One store per repository serves every worktree, and Mac, Linux and Windows each keep their own record.
* **Check readiness on each host.** `python dev/tools/test_graph.py status` checks whether every applicable test file is green and the graph accepts the current environment. It runs no tests.
* **A run outside the graph records nothing.** For Python that is plain `pytest`. Use such a run only for temporary development checks on uncommitted code; commit permanent graph tests and run them through `test_graph.py run` so green results are kept.

## How the graph is built

![Three layers: the core, the shared toolkit, and a folder for each of the ten test languages. The core reaches languages only through the front door of the languages package.](assets/test-graph-layers.svg)

The graph has three layers. It gets source facts and direct links between callers and definitions from `dev/tools/_source_analysis/`. Its `languages/` folder holds the readers. The installer includes the package with the graph even when you leave out Architecture. The two tools can share readers while keeping their caches and results separate.

* **The core** turns source facts into test declarations, marks and hashes in `_test_graph/core/scan.py`. It selects tests, keeps the saved graph and handles tiers, the release check and the plugin interface. It reaches languages only through the `languages` package (`languages/__init__.py` and its shared helpers), never into a language's own folder, and it keeps no table of test files or framework start-up of its own.
* **The toolkit** helps plugins start programs with limits and build compiled tests.
* **A plugin folder for each language** adapts the shared reader’s facts for the graph. It specifies how its test files are named, how to start its tests and how to turn their output into the core's report. Python's plugin does more than the others: it also supplies selection facts, skip marks and a package check. Other languages can gain the same through optional hooks.

Every language reports skipped tests with their reasons, and every language can mark a test that runs on one platform only. Both work the same way in each language, so a release check treats them alike. The module page lists the files and the exact interface.

## Keeping the suite small

The graph makes a tangle cheaper to run, but it does not untangle it. Two habits do:

* **Guard narrowly.** A guard names what the test checks, not what it calls only to set itself up: a function before its file, a single path before a glob.
* **Keep tests for promises.** Delete tests of private helpers, wording pins and near-duplicate inputs, and delete a test when the promise it guarded goes.

See also [Measuring what agentic work costs](measuring-costs.md): the test time each plan spends comes from the same graph.
