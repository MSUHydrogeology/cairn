# Testing that scales: promises and the test graph

<!-- promises: Explains why agentic coding tangles a test suite, and how promises, guards and the test graph keep testing narrow, fast and meaningful. -->

AI coding agents write tests quickly, and they rarely remove one. Each change
adds tests for the details it touched. Over months the suite grows faster than
the code, slows every change, and stops saying what it protects: nobody can
tell which test guards which behaviour, so nobody dares delete one. Cairn's
answer is a testing design that stays narrow as a project grows.

## Promises: the code says what it does

In Cairn, every piece of code and every functional Markdown page declares what
it does. Each declaration is a **promise**: behaviour a caller can rely on,
including what is refused. It lives with the code that keeps it:

* in Python, a `Promises:` list in the docstring of a public function, class or
  module;
* in Markdown, a `promises:` HTML comment at the top of the page.

```python
def route_flow(network, inflow):
    """Route an inflow through a river network.

    Promises:
    - Returns one flow value for every reach.
    - Refuses a network with a loop.
    """
```

A test exists to keep a promise true. It names the promises it checks in a
`Guards:` list at the top of its docstring, naming the function, class, module
or file whose promise it guards:

```python
"""Routing keeps its flow promises.

Guards:
- flow.route_flow
"""
```

A test that guards no promise has no stated reason to exist. A test that checks
a private detail, the exact wording of a message, or a second input that takes
the same code path adds cost without protecting anything a caller relies on.
Cairn's testing rule keeps a test only for a listed promise checked through a
public entry point.

## The test graph: run only what a change can affect

Promises and guards map what the code does to the tests that check it.
Cairn's test graph uses that map to decide which results to keep:

* **An implementation edit with unchanged promises** keeps saved results
  when the test inputs stay the same. Choose focused checks to verify the edit.
* **A changed or removed promise** selects its guards and the tests of known
  direct callers, because callers relied on the old promise.
* **An edit to a test, fixture or other tracked test input** can select the
  tests that depend on it. An explicit folder guard watches that whole folder.

![Two edits to the same function. A body edit keeps all three saved results. A promise edit selects the function's guard and a direct caller's test.](assets/promise-to-rerun.svg)

Each saved result records the declarations and test inputs it covers. It
continues to apply while those inputs still match. A run that stops partway
keeps the results it already recorded.

Name the narrowest promise owner the test checks. A function guard follows
that function's promises. A whole-file guard can also pick up promise changes
unrelated to the test.

## Day to day

The test graph installs with Cairn as the `test-graph` module, for a Python
project with a `tests/` folder.

1. **Set it up once.** `python dev/tools/test_graph.py init` writes the graph's
   settings into `pyproject.toml`.
2. **See what a change selects.** `python dev/tools/test_graph.py run --preview`
   lists the test files it would run, and runs nothing.
3. **Run them.** `python dev/tools/test_graph.py run` runs the selection and
   records each result.
4. **See where things stand.** `python dev/tools/test_graph.py status` shows
   which test files are green, stale or failed.

A few rules keep this cheap and safe:

* **Large runs need a person's yes.** A run of more than the routine limit
  (`routine_run_file_threshold`, 10 by default) of test files, whether named or
  covering every test, needs the Maintainer's approval of its exact file count,
  passed as `--maintainer-approved N`.
* **A changed environment runs a canary first.** When the Python version, an
  installed package outside its allowed range or the graph's settings change,
  a small set of canary tests runs before anything else is recorded
  (`--new-environment`).
* **Each machine keeps its own results.** One store per repository serves every
  worktree, and Mac, Linux and Windows each keep their own record.
* **Release readiness comes from the results.** `python dev/tools/test_graph.py status`
  says, from the recorded results alone, whether every test file is green or accepted.
* **Plain `pytest` records nothing.** Use it only for temporary development
  checks on uncommitted code; commit permanent graph tests and run them through
  `test_graph.py run` so green results are kept.

## Keeping the suite small

The graph makes a tangle cheaper to run, but it does not untangle it. Two
habits do:

* **Guard narrowly.** A guard names what the test checks, not what it calls
  only to set itself up: a function before its file, a file before its folder.
* **Keep tests for promises.** Delete tests of private helpers, wording pins and
  near-duplicate inputs, and delete a test when the promise it guarded goes.

See also [Measuring what agentic work costs](measuring-costs.md): the test time
each plan spends comes from the same graph.
