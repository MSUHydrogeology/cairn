# Testing promises in Cairn

<!-- promises: Gives Cairn authors a source for promise ownership and test guard declarations. Gives the implementing agent a read-only promise and guard inventory, incomplete-comparison check, and scoped graph refresh before archive. -->

**What testing is for.** The Maintainer, 2026-11-30: "Cairn isn't some high-availability, high-assurance system. It's software designed to help scientists code." Testing here is "a good, functional mechanism"; it is not water-tight, "nor should it ever be so", and "the goal is less work on testing (or its machinery) and more work on the actual code itself." Where a rule or a review asks for more testing than shows a change is right, take the lighter course and say so.

Check a change with the test graph, from the `cairn` environment ([development environments](development-environment.md)): `python -B dev/tools/test_graph_run.py run --files <paths>`. Only a graph run records a result; plain `pytest` records nothing. Run the fewest checks that show a change is right, once. The [verification rules](../agent_collaboration.md#verification) govern run scope and [certifying runs](certifying-runs.md) governs certification.

More than ten distinct files on one host, or a whole-graph run, needs the Maintainer's approval of the file count ([approved named run guidance](../../tests/README.md#approve-a-larger-run)).

Plain `pytest` is for a check you will delete before the plan archives and while writing a test. The runner's own test files, `dev/tools/test_graph*.py`, also run with plain `pytest`, because the runner cannot check itself; the plan records the command and result. Each plan closes with a graph run of the tests the selector picks for its edits (`python -B dev/tools/test_graph.py select BASE HEAD`) on the hosts available at that time. `-n 2` before `--files` uses two xdist workers; a run with workers records results like any other. If a worker is lost during such a run, the files whose tests all passed are recorded, and each file left out is named with the reason. A comment-only or blank-line-only edit to a Python file changes no result key and reruns nothing.

The selector picks an edited file's own guarding tests. A test that only names a path in its text does not guard it, and the graph does not read planning folders. A saved pass stays current while the declared promises and test inputs stay the same. At implementation handoff, run `python -B dev/tools/test_graph.py coverage BASE HEAD` once for the committed change and resolve incomplete comparisons.

Use `python -B dev/tools/test_graph.py coverage --current` as a read-only inventory of missing file and symbol promises, private symbols with promises, shared module contracts, guard coverage and input classes it cannot classify. It starts no tests and writes no graph state. `missing-file-promise` names an owner without a promise; `missing-symbol-promise` names an uncovered public declaration; `shared-contract-review` groups public declarations under a module contract; `private-symbol-promise` flags a private declaration for its public owner to review. Private helpers without promises do not appear as missing public symbols. `guard-coverage` distinguishes explicit, import-only and broader file or folder guards. `unclassified-input` identifies files whose behavior the report cannot confidently identify. These rows are advisory; they do not affect selection, result keys or release certification.

## Refresh graph evidence before archive

Before archiving, return every development test file the plan made stale to green on the hosts available at that time, and leave unrelated gaps alone. Run `python -B dev/tools/test_graph_run.py run --cross-platform --files` followed by that host's affected files; the runner keeps only files on the host's roster. When the run covers the edited behavior it is also the change verification.

## Where promises live

The shipped file owns its promise. Exercise it through its public entry point or a fresh install from that source; where Cairn keeps an installed twin, verify the bytes match. Do not test a file by its hash or exact bytes: such a test fails on every edit, comments included, cannot say what broke, and is updated rather than read. Check what the file promises through its reader; assert a hash only where code verifies that digest. Assert what a caller relies on, so a correct rewrite still passes; never pin a past bug's path, a private function's output, wording beyond the key fact, or a count or order nothing promises. A fixed bug usually exposes a missing promise: state it and test that. Name a callable's inputs, outcome or refusal in a `Promises:` list in its docstring; a module-level list can own a shared contract. For a live Markdown page, use a `promises:` HTML comment. Machine-read headings, markers and commands are contracts: check them through their actual reader.

The callers embed a live digest for `dev/tools/git_read.py`, so it and its byte-identical `templates/skills/_lib/git_read.py` twin stay unchanged in the inventory.

## Link the check to what it guards

Start the test module's `Guards:` list on the next nonblank line. A guard names what, if edited, could change the test's result: a function before its file, a file before its folder, a folder only when the test checks every file in it, never a file it only copies. Each guard reruns the test whenever that path changes, so a broad one wastes test time. Use a family guard only for that family's tests. For each whole-file guard, put the reason immediately after the list, under `Whole-file guard reasons:`, naming the path. A file guarded whole also carries its own promise block (a `Promises:` list in a Python module docstring or a `promises:` comment in a Markdown file) that states what the guarding tests check. Put the expected behavior in the assertion and keep the promise in its owner. An import of a module reruns a test when its module promise changes only if the test has no `Guards:` list, or its list names the module or has a line the selector cannot parse.

For a Markdown file, name the repository-relative file when the test depends on its contents. Use a directory path ending in `/` only when the test checks that collection of documents.

Follow the [protected-surface rules](protected-surfaces.md) before cutting an existing guard.
