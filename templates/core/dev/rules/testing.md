# Testing rules

<!-- promises: Routes work to a focused reproducible check and gives projects using the test graph its rules for checking and recording promises. -->

Testing is a good, functional check on the code, not a proof of it. Where a rule or a review asks for more testing than shows a change is right, take the lighter course and say so.

## Check a change

<!-- cairn:if lifecycle in starter -->
Run the named reference check with the project's own reader or command. Compare its output with the recorded answer in the stated units and tolerance. When a change alters a scientific assumption or a result people act on, use the full review route in the development guide before editing. Derive the expected answer independently and verify the check rejects the known wrong result.
<!-- cairn:endif -->
<!-- cairn:if lifecycle in full -->
Use the project's existing test or result check for the public promise the change affects. Run the fewest checks that show it works, once. Start a run that may outlast your tool's command time limit as a background job and wait for it to finish; a run cut off by a time limit has to start again. If the project does not have a test graph, record the outcome in the normal change record. The [measured offer](README.md#when-tests-take-longer-than-their-budget) explains when it may be worth adding a graph.

If the project uses the test graph (`dev/modules/test-graph.md`), `python dev/tools/test_graph.py select` names the tests a change can affect, and `python dev/tools/test_graph.py run --files <paths>` runs them and keeps the result. Only a graph run records a result in that graph.

Get the Maintainer's direct approval before exceeding the routine limit (`routine_run_file_threshold`, 10 by default) of distinct test files for the same work on one host. The approval covers the agreed work and host, including follow-up launches within that scope. Use the count from `--preview` for `--maintainer-approved N` when the command requires it. If the count changes, check that the files still serve the approved work on that host before updating `N`. The graph counts automatic environment checks separately, unless those files alone exceed the limit. A whole-suite run still requires the Maintainer to call for it.

In graph projects, never run a direct check (such as plain `pytest`) on a permanent test file, before or after committing: it records nothing, so the graph runs the file again. Direct checks are only for temporary test code you write and delete before committing. Commit permanent tests and code, then run them once through `test_graph.py run`. When the graph run is deferred, commit and wait for it. Refresh the graph files affected by the change on applicable hosts. Group refreshes when several related plans finish.

If the graph is installed, run `python dev/tools/test_graph.py coverage BASE HEAD` once for the committed change at implementation handoff and write the missing promises it lists. `python dev/tools/test_graph.py coverage --current` inspects missing file and public symbol promises, private symbols with promises, shared module contracts, guard coverage and input classes the report cannot classify. Private helpers without promises are not reported as missing public symbols. The command starts no tests and changes no graph state. Its findings are advisory and do not affect selection or the release check.

## Where promises live

The file that ships a behaviour owns its promise. Write a public function's or class's `Promises:` block, or a code file's top-of-file block where one belongs, in the same commit as the code; making a private name public or moving it into a new file counts as writing it. Name a callable's inputs, outcome and promised refusals in a `Promises:` list in its docstring. A top-of-file `Promises:` list belongs only in a file with no functions or classes; elsewhere promises live on the functions. For a Markdown page, use a `promises:` HTML comment. Test a promise through its public entry point, in-process where practical.

**How tightly to promise.** Promise what a caller, a user or a downstream result relies on: an output, a scientific or data invariant, a file or format others read, or a refusal that keeps bad input from corrupting data, misleading a result or weakening security. Input from outside the code, such as a user's argument, a configuration value or a data file, can earn a refusal promise; a value only the project's own code passes, such as a private helper's argument, does not. Keep those internal checks in the code without a `Promises:` line or a permanent test. This project's promise level is **outward** unless the Maintainer writes **strict** here, for a project whose unchecked input could cause harm, such as code that controls equipment or decides about people: then every input check the code makes is a promise with one test per refusal class. The level changes what authors promise and test, not the test graph or its coverage report. It does not touch the refusal tests that the security modules and the development guide's verification rule keep.

## Link the test to what it guards

Start the test module's `Guards:` list in its docstring. A guard names what the test checks: a function whose own behavior an assertion depends on, or a file the test reads as data or a document, runs as a program or loads by path. A call that only builds a project or state, or only reads a result back, is setup; guard neither. Guard the source template when a test checks a property of the generated document, such as whether the project name replaced its token. Leave out a template used only to set up the project. A test that reaches the checked function through `main` or another entry point names that function. A test that checks one entry of a shared table through shared code guards the table, not the shared code: a test that checks one module's script installs at its path guards the table that maps modules to paths, not the function that copies files. Prefer a function to its file and an exact path to a pattern. Use a glob only for a collection the test checks. Leave files copied only for setup out of the list. The promise graph reaches what the test does not name, one call deep. Each guard reruns the test whenever that path changes, so a broad one wastes time.

Use a repository-relative pattern starting with a literal directory. `*` matches within a name and `**` as a complete path part spans zero or more directories. For example, `guides/**/*.md` covers Markdown at every depth under `guides`. Use `guides/**` only for the entire collection. A trailing slash is invalid. Keep wildcards out of symbol guards and `Calls:`.

For each whole-file guard or glob, put one line under `Whole-file guard reasons:` immediately after the list. Write only `<path or pattern> — <label>`. Choose one reason that describes the assertion.

- `document` reads data or text, including source code read as text or parsed.
- `program` runs the entry file. Guard the entry file and name the functions checked with function guards.
- `copy` compares copies or checks a digest the code verifies.
- `computed-load` loads a file by a computed path or covers symbols a function guard cannot name.
- `inventory` checks which paths exist. If the test also reads their contents, use the applicable content reason instead.

Labels explain the test. Each matched file still counts as a whole-file input, including for `inventory`.

The selector reruns a test that has a `Guards:` list only through that list. A code edit reruns the tests whose guards name the changed function or file. Changing or removing a function's existing `Promises:` block also reruns tests guarding its known direct callers, one call deep, within or across files. If several visible definitions could supply the call, each counts. A caller that loads the file by a literal path counts, and so does a MATLAB caller that names the file in its `% Calls:` list. Adding a first block leaves the caller's guard out of selection but can make its saved pass stale.

A change to a top-of-file block reruns only the tests whose list names that file, a glob matching it or its dotted module name. An edit to a helper no guard names reruns nothing: check it with temporary tests and keep them out of the repository. A test with no `Guards:` list falls back on its language's default links: a promise change in code it imports, calls or includes reruns it, one call deep as above, and so does a top-of-file change in such a file. A body-only edit reruns it only when its reader links the whole file (a module loaded by name, a header include).

## What to keep

- Keep a test only for a listed promise checked through a public entry: primary workflows, scientific or data invariants, and one parameterized check per promised refusal class. Delete private-helper tests, change-specific pins, wording pins and input variations that take the same code branch.
- Prefer properties to snapshots: assert invariants such as conservation or a round trip. Test each input regime and its transitions once.
- Do not test a file by its hash or exact bytes. Such a test fails on every edit, comments included, cannot say what broke, and is updated rather than read. Check what the file promises through its reader instead. Assert a hash only where the hash is itself the contract: a digest that code verifies, or two files that must stay byte-identical.
- Assert what a caller relies on, so a correct rewrite still passes. Never pin a past bug's path, a private function's output, or a count or order nothing promises. A harmless rewording must still pass. Never require a particular phrase in guidance or a diagnostic. Check the outcome, such as a refused write leaving the original file intact. Check required syntax through its reader and preserved content against the input that supplied it. A fixed bug usually exposes a missing promise: state it and test that.
- A promised refusal is proven by bad input that it refuses loudly, not only by the happy path.
- A test written while debugging is scratch work; delete it before the plan archives.
- Never weaken an assertion, tolerance, input or mock just to make a check pass. If an expected value changes, state the promise that changed and why.
- Simulations use real equations on small domains, with analytical or convergence benchmarks.
- A test's tier comes from where it lives (its folder, or a roster that maps file names to tiers), never from a label someone remembers to apply.
- When installed, `python dev/tools/test_graph.py coupling` lists tests that reach into private names or lack a promise list, worst first. It is a review prompt, not a deletion list.
<!-- cairn:endif -->
