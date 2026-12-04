# Module: test-graph

<!-- promises: Lists the test graph's installed tools, what they need, the first steps, its read-only coverage report, and which commands are Cairn's own. -->

**Selected when:** default-on.
**Adds to:** seven tools in `dev/tools/` (`test_graph.py` and its
`test_graph_*.py` helpers) and the advisory report `dev/tools/test_coupling.py`.
The rules for using them are in `dev/rules/testing.md`.

The test graph runs only the Python tests a change can affect, and keeps each
result until a test's declared inputs change. A test names what it guards in a
`Guards:` list in its module docstring. A code edit reruns the tests that
guard the changed definition, its file or a folder holding it; a test that only
imports the file is not rerun. A change to a module's promise block also reruns
the tests that import that module, unless their `Guards:` list names other
things and not that module.

`python dev/tools/test_graph.py coverage --current` prints a read-only inventory
of missing file and public symbol promises, private symbols with promises,
public declarations grouped under a module contract, and resolved guard
coverage. Its `unclassified-input` rows name input types the report cannot
confidently interpret. The report starts no tests and writes no graph state.
These findings do not change test selection or certification.

## What it needs

- Python 3.11 or later and `pytest` in the environment that runs the tests;
  `pytest-xdist` for `-n` workers. The tools use only the standard library.
- Python tests in a top-level `tests/` folder, and the project's code in
  `src/<package>/` or a top-level `<package>/` folder.
- No top-level Python package named `dev` of the project's own: the runner
  loads its pytest plug-in as `dev.tools.test_graph_plugin`, and such a
  package would hide it.

A project without Python tests can leave the tools unused, or remove the
module with `modules_remove: [test-graph]` in its profile.

## Start

1. `python dev/tools/test_graph.py init` appends a complete `[tool.test_graph]`
   table to `pyproject.toml` (creating the file if there is none) and keeps the
   rest of the file as it was. It refuses an existing table, a linked
   `pyproject.toml`, or a project without a tests folder or a package folder. The
   tests folder is `tests/`, or the one top-level folder that `testpaths` names in
   `pytest.ini` or `pyproject.toml` (only `pytest.ini` when that file exists, as pytest does); two
   names, a nested path, a glob or a folder with no Python test file are refused.
   A `src/` layout gets `pythonpath = ["src"]`. If no folder under `tests/` holds tests,
   it adds a `canary` folder under `tests/` with one test that imports the project; the graph
   runs the canary folder when the Python environment changes.
2. Commit the table and any new canary file.
3. Name the tests for a change: `python dev/tools/test_graph.py select`.
4. Run them: `python dev/tools/test_graph_run.py run --files <canary test> <tests>`.
   The first run, and any run after the environment changes, must include the
   canary files the runner names. More than ten files, or the whole graph, needs
   the Maintainer's approval of the count (`--maintainer-approved <count>`).
5. `python dev/tools/test_graph_run.py status` shows what is green, stale or failed.

Results live in the repository's Git folder, shared by its worktrees; nothing
is committed.

## Cairn's own parts

Release certification (`run --certification`, `certify --release`) and the
release roster checks use Cairn's own `graph_release.py` and
`tests/security_manifest.py`, which are not installed. These commands refuse
with one line here. `test_graph_roster.py` reads a `[tool.test_graph_roster]`
table only if the project writes one.
