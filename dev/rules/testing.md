# Testing promises in Cairn

<!-- promises: Gives Cairn authors a source for promise ownership and test guard declarations. Gives the implementing agent a read-only coverage check and a scoped graph refresh before archive. -->

**What testing is for.** The Maintainer, 2026-11-30: "Cairn isn't some high-availability, high-assurance system. It's software designed to help scientists code." Testing here is "a good, functional mechanism"; it is not water-tight, "nor should it ever be so", and "the goal is less work on testing (or its machinery) and more work on the actual code itself." Where a rule or a review asks for more testing than shows a change is right, take the lighter course and say so.

Check a change with the test graph, from the `cairn` environment ([development environments](development-environment.md)): `python -B dev/tools/test_graph_run.py run --files <paths>`. Only a graph run records a result; plain `pytest` records nothing. Run the fewest checks that show a change is right, once. The [verification rules](../agent_collaboration.md#verification) govern run scope and [certifying runs](certifying-runs.md) governs certification.

More than ten distinct files on one host, or a whole-graph run, needs the Maintainer's approval ([approved named run guidance](../../tests/README.md#approve-a-larger-run)).

Plain `pytest` is for a check you will delete before the plan archives and while writing a test. The runner's own test files, `dev/tools/test_graph*.py`, also run with plain `pytest`, because the runner cannot check itself; the plan records the command and result. Each plan closes with a graph run of the tests the selector picks for its edits (`python -B dev/tools/test_graph.py select BASE HEAD`) on the hosts available at that time. `-n 2` before `--files` uses two xdist workers; a run with workers records results like any other.

The selector picks an edited file's own guarding tests. A test that only names a path in its text does not guard it, and the graph does not read planning folders. A saved pass stays current while the declared promises and test inputs stay the same. At implementation handoff, run `python -B dev/tools/test_graph.py coverage BASE HEAD` once for the committed change and resolve incomplete comparisons.

## Refresh graph evidence before archive

Before archiving, return every development test file the plan made stale to green on the hosts available at that time, and leave unrelated gaps alone. Run `python -B dev/tools/test_graph_run.py run --cross-platform --files` followed by that host's affected files; the runner keeps only files on the host's roster. When the run covers the edited behavior it is also the change verification. Platform-independent files run on the Mac ([which tests run on each host](../../tests/README.md#which-test-files-run-on-each-host)).

Count planned checks, canaries, follow-ups and resumed work together against the ten-file limit; `--preview` shows the list.

## Check the shipped source

The shipped file owns its promise. Exercise it through its public entry point or a fresh Cairn install from that source; where Cairn keeps an installed twin, verify the bytes match. Cairn's pytest coverage lives in `tests/`. Local plans, decisions and measurements belong to Cairn's own install.

Trace a delivered guide to its canonical template through the [installer manifest](../../install/_scaffold/install.py); the template owns the instructions it delivers. The cached merge bases under `dev/.cairn/base/` hold the ancestor described in the [upgrade procedure](../../install/UPGRADE.md).

The [proposal template](../proposals/_template.md) and [plan template](../plans/_template.md) own the formats for live decisions and plans; [records and archives](../agent_collaboration.md#plans-and-records) own the retained records. A test fixture takes its meaning from the tests that use it.

The [scaffold command](../../install/scaffold.py) owns argument parsing and exit status (`install._scaffold.cli.build_arg_parser`, `install._scaffold.cli.main`). Historical ceremony scripts are evidence owned by the [measurement index](../measurement/README.md).

## Find owners for shared documents and helpers

The root `AGENTS.md` owns shared agent entry and `OPERATOR.md` the operator route. An adopter's `RULES.md` owns project-local rules. `NOTICE.md` owns the license mapping and `CHANGELOG.md` the release history. GitHub issue and pull request forms own their intake fields. The session skill templates own the installed skill instructions.

`dev/agent_collaboration.md` owns lifecycle and review. The documentation plan owns information placement, `PLANNING.md` current work, and the architecture review Cairn's architecture findings. The local rules own their topics and the `README.md` files in `dev/` own placement in their folders. `dev/upstream/_template.md` owns the foldback format. The published methodology pages own the workflows they explain.

The upgrade and readiness guides own adopter upgrade and readiness. The release and ceremony runbooks own their command procedures and the ceremony record keeps receipts. `install/_scaffold/SECURITY_MUTATIONS.md` owns the installer mutation cases. `tests/README.md` owns placement of test support. The [generated skills compatibility matrix](../../docs/skills-compatibility.md) inherits its promise from `install._scaffold.install.render_compatibility_matrix`.

Module-level promises cover internal helpers. A callable's own promise takes precedence when it owns a public result or a distinct invariant. Test fixtures and test-only helpers inherit the guard of the check that uses them.

Installer helpers: `config` owns profile and module selection, `install` placement and the installed roster, `upgrade` and `layout_migration` staged changes and carry-forward of adopter files, `lockfile` installed provenance, `merge` and `slotmerge` slot preservation and conflict reporting, `_guard` and `security` containment and safe file operations.

The release command modules own the evidence they assemble and validate; their verification helpers serve that command's preconditions. The gate, AST, oracle, fixture-root and host helpers in `tests/` own the corresponding assertions about that evidence. The remaining `tests/` support commands own their reporting or replay output and the commands in `dev/tools/` own the local workflow they run.

The shipped Meter, Pulse and session modules own usage accounting, reporting and session routing. The security verification, audit, portable sweep and network modules own their reported checks and refusal outcomes. Their argument, parsing and formatting helpers inherit those contracts. The scientific example's computing and CLI helpers share its water balance invariant. The container checks and integrity and module-coverage tools own the acceptance outcomes named in their command documentation.

## Owner for a live-pinned helper

The callers embed a live digest for `dev/tools/git_read.py`, so it and its byte-identical `templates/skills/_lib/git_read.py` twin stay unchanged in the inventory. Its `select_git`, `run_git` and `load_verified_module` entry points provide bounded offline reads and caller-pinned execution; callers decide how absence and failure affect their outcomes. It does not authenticate Git or provide a sandbox.

## Put the promise with its owner

A promise describes an outcome a caller, an adopter or another tool relies on. Name the inputs, outcome or refusal in a `Promises:` list in the callable's docstring; a module-level list can own a shared contract. Record which public behavior a private helper supports, and give a helper its own invariant only when callers depend on it directly. A generated copy or installed twin names its source so the contract has one owner.

The shipped `templates/modules/team-gated/prose_diff.py` and its installed twin share the exact bytes pinned by the prose editor. `report_text_change` owns normalized and raw text comparisons; the command compares the requested revisions within its read and output limits and reports incomplete evidence.

For a live Markdown page, state its contract in a `promises:` HTML comment or point to its owning rule. For a tool outside Python, use a source comment or its command guide. Archived records are evidence owned by the archive rules. Machine-read headings, markers and commands are contracts: check them through their actual reader. Use review and the prose gates for meaning, links and examples.

## Link the check to what it guards

Start the test module's `Guards:` list on the next nonblank line. Use the qualified function name for behavior checked through a function. Use the repository-relative file path when the test checks a file-level contract or reads the file as input; use a family guard only for a test of that family. For each whole-file guard, put the reason immediately after the list, under `Whole-file guard reasons:`, naming the path. A file guarded whole also carries its own promise block (a `Promises:` list in a Python module docstring or a `promises:` comment in a Markdown file) that states what the guarding tests check. Put the expected behavior in the assertion and keep the promise in its owner.

For a Markdown file, name the repository-relative file when the test depends on its contents. Use a directory path ending in `/` only when the test checks that collection of documents.

Keep permanent tests for outcomes that matter through their public entry points. Check a refusal class once, with parameters when cases share the same workflow. Use scratch checks for development probes and discard them at closeout. Follow the [protected-surface rules](protected-surfaces.md) before cutting an existing guard.

The test-coupling report finds files missing a declaration and points out private reach. Verify the link to the real promise before moving or cutting a test.
