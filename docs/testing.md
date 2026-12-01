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
* in Markdown, a `<!-- promises: ... -->` comment at the top of the page.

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

Promises and guards together form a map from what the code does to the tests
that check it. Cairn's test graph reads that map, and after a change it reruns only the tests that the
change can affect:

* **An edit to a function's body** reruns the tests that guard that function.
  The promise may still hold, so the guarding tests check it.
* **An edit to the promise itself** also reruns the tests of the code that calls
  it directly, one level out, because callers relied on the old promise.
* **An edit to a test file, a fixture or a helper** reruns the tests that use it.

Everything else keeps its result.

![Two edits to the same function. A body edit reruns only the test that guards that function; an edit to the promise text also reruns the test of a direct caller. The test guarding the other function stays green in both cases.](assets/promise-to-rerun.svg)

Each passing result keeps a key: the hashes of the promise blocks its test
guards, the bodies that own them, and the test's own inputs, with the commit it
ran at. The result stays green until one of those changes, however much else in
the project moves. A run that is stopped partway keeps every test file that had
already passed.

The narrower the guard, the narrower the rerun. A test that guards one function
reruns when that function changes; a test that guards a whole file reruns on any
edit to that file. Name the narrowest thing the test checks.

## Day to day

The test graph installs with Cairn as the `test-graph` module, for a Python
project with a `tests/` folder.

1. **Set it up once.** `python dev/tools/test_graph.py init` writes the graph's
   settings into `pyproject.toml`.
2. **See what a change selects.** `python dev/tools/test_graph_run.py run --preview`
   lists the test files it would run, and runs nothing.
3. **Run them.** `python dev/tools/test_graph_run.py run` runs the selection and
   records each result.
4. **See where things stand.** `python dev/tools/test_graph_run.py status` shows
   which test files are green, stale or failed.

A few rules keep this cheap and safe:

* **Large runs need a person's yes.** A run of more than ten test files needs
  the Maintainer's approval of its exact file count, passed as
  `--maintainer-approved N`. The first run, which covers every test, is one of
  these.
* **A changed environment runs a canary first.** When the Python version, an
  installed package outside its allowed range or the graph's settings change,
  a small set of canary tests runs before anything else is recorded
  (`--new-environment`).
* **Each machine keeps its own results.** One store per repository serves every
  worktree, and Mac, Linux and Windows each keep their own record.
* **Release readiness comes from the results.** `python dev/tools/test_graph_run.py certify`
  says, from the recorded results alone, whether every test file is green.
* **Plain `pytest` records nothing.** Use it for scratch checks while writing a
  test; only a graph run keeps a result.

## Keeping the suite small

The graph makes a tangle cheaper to run, but it does not untangle it. Two
habits do:

* **Guard narrowly.** A guard names what, if edited, could change the test's
  result: a function before its file, a file before its folder.
* **Keep tests for promises.** Delete tests of private helpers, wording pins and
  near-duplicate inputs, and delete a test when the promise it guarded goes.

See also [Measuring what agentic work costs](measuring-costs.md): the test time
each plan spends comes from the same graph.
