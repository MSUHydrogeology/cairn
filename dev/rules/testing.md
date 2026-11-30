# Testing promises in Cairn

<!-- promises: Gives Cairn authors a source for promise ownership and test guard declarations. Gives the implementing agent a read-only coverage check, a named verification decision for unclear setup changes at handoff, and a scoped graph refresh before archive. -->

**What testing is for.** The Maintainer, 2026-11-30: "Cairn isn't some high-availability, high-assurance system. It's software designed to help scientists code." Testing here is "a good, functional mechanism"; it is not water-tight, "nor should it ever be so", and "the goal is less work on testing (or its machinery) and more work on the actual code itself." Where a rule or a review asks for more testing than shows a change is right, take the lighter course and say so.

Check a change with the test graph, from the `cairn` environment ([development environments](development-environment.md)): `python -B dev/tools/test_graph_run.py run --files <paths>`. Only a graph run records a result; plain `pytest` records nothing. Run the fewest checks that show a change is right, once. The [verification rules](../agent_collaboration.md#verification) govern run scope. The [certifying-run procedure](certifying-runs.md) governs release checks.

The runner applies the host's roster and its canary to the named files. More than ten distinct files on one host needs the Maintainer's approval ([approved named run guidance](../../tests/README.md#approve-a-larger-run)).

Plain `pytest` is for a developmental check (a test deleted before the plan archives) and while writing a test. Each plan then closes with a graph run of those tests selected by its edits, using the selector (`python -B dev/tools/test_graph.py select BASE HEAD`), on the hosts available to the developer at that time. The runner's own test files, `dev/tools/test_graph*.py`, run with plain `pytest`, because the runner cannot check itself: the plan records the command and result. They still need release graph verdicts.

For a focused development run, `python -B dev/tools/test_graph_run.py run -n 2 --files` followed by the test paths uses pytest-xdist workers in load mode. Serial graph runs refuse worker settings inherited from pytest. A run with workers records results like any other, and certification reads them.

Saved passes stay current across implementation edits when the declared
promises and test inputs stay the same. A change to a test's guard list
refreshes that test only. An edit to a guarded function, class or file reruns the
tests that name it. A changed promise still reaches its guards and
known direct callers. At implementation handoff for graph
inputs, run `python -B dev/tools/test_graph.py coverage BASE HEAD` once for
the committed change. Resolve incomplete comparisons and record the named
checks and why they apply when shared setup impact is unclear.
Before code review, run the named
check for any edit that could affect a guarded outcome, including a refusal.
If the graph would keep an old pass, use `python -B -m pytest` with the
affected test file or case. Keep the existing security and release checks.

## Refresh graph evidence before archive

During implementation, use the coverage comparison and the plan's changes
to identify affected tests. Check their graph status and run affected
checks that need fresh results on the hosts available to the developer at that time. Before archiving,
return every development test file the plan made stale to green on those
hosts. Keep valid passes and
leave unrelated gaps with their existing work.

Use
`python -B dev/tools/test_graph_run.py run --cross-platform --files`
followed by that host's affected files that still need results. The runner
applies the host's roster to the requested files and its canary. Use this
named run for change verification when it covers the edited behavior, so
one run does both jobs. Platform-independent files run on the Mac. See
[which tests run on each host](../../tests/README.md#which-test-files-run-on-each-host).

Release-only checks keep their existing triggers, including focused checks
when a plan changes release machinery. Whole-graph runs still need
Maintainer approval. More than ten distinct files on one host also needs
approval for the exact host and file list. Count planned checks, canaries,
follow-ups and resumed work together. Use the graph's preview and the
[approved named run guidance](../../tests/README.md#approve-a-larger-run).
Native release checks use the release procedure.

## Check the shipped source

The shipped file owns its promise. Exercise it through its public entry point
or a fresh Cairn install from that source. When Cairn keeps an installed twin,
verify the bytes match the shipped file. Put Cairn's pytest coverage in
`tests/`. Repository tools and checks under `dev/` have their own development
purpose. Local plans, decisions and measurements belong to Cairn's own install.

Use the installer manifest to trace a delivered guide to its canonical
template. The template owns the instructions it delivers. The cached merge
bases under `dev/.cairn/base/` preserve the ancestor described in the upgrade
procedure. [Installer manifest](../../install/_scaffold/install.py) and
[upgrade procedure](../../install/UPGRADE.md)

Cairn's proposal and plan templates own the formats for live decisions and
plans. The archive rules own the retained records. A test fixture takes its
meaning from the tests that use it. [Proposal template](../proposals/_template.md),
[plan template](../plans/_template.md) and
[records and archives](../agent_collaboration.md#plans-and-records)

The [scaffold command](../../install/scaffold.py) owns argument parsing and
exit status. `install._scaffold.cli.build_arg_parser` implements its options
and `install._scaffold.cli.main` dispatches to the install and upgrade
workflows. Historical ceremony scripts are evidence owned by the
[measurement index](../measurement/README.md).

## Find owners for shared documents and helpers

The root `AGENTS.md` owns shared agent entry and `OPERATOR.md` owns the
operator route. The [developer index](../README.md#how-this-relates-to-other-docs)
explains where local client guidance lives. An adopter's
`RULES.md` owns project-local rules. `NOTICE.md` owns the license mapping, and `CHANGELOG.md` owns the
release history. GitHub issue and pull request forms own their intake fields.
The session skill templates own the installed skill instructions.

`dev/agent_collaboration.md` owns lifecycle and review. The documentation
plan owns information placement, `PLANNING.md` owns current work, and
the architecture review owns Cairn's architecture findings. The local rules
own their topics and the `README.md` files in `dev/` own placement in their
respective folders. `dev/upstream/_template.md` owns the foldback format.
The published methodology pages own the workflows they explain.

The upgrade and readiness guides own adopter upgrade and readiness. The
release and ceremony runbooks own their command procedures and the ceremony
record keeps receipts. `install/_scaffold/SECURITY_MUTATIONS.md` owns the
installer mutation cases. `tests/README.md` owns placement of test support.
The [generated skills compatibility matrix](../../docs/skills-compatibility.md)
inherits its promise from `install._scaffold.install.render_compatibility_matrix`,
which documents the installed skill entry points for each supported client.

Module-level promises cover the internal helpers that serve those outcomes.
The source's callable promise takes precedence when it owns a public result
or a distinct invariant. Test fixtures and test-only helpers inherit the
guard of the check that uses them.

For installer helpers, `config` owns profile and module selection,
`install` owns placement and the installed roster, and `upgrade` and
`layout_migration` own staged changes and carry-forward of adopter files.
`lockfile` owns installed provenance. `merge` and `slotmerge` own slot
preservation and conflict reporting. `_guard` and `security` own the
installer's containment and safe file operations.

The release command modules own the evidence they assemble and validate.
Their verification helpers serve the checkout, membership, publication,
or signing preconditions of the command that calls them. The gate, AST,
oracle, fixture-root and host helpers in `tests/` own the corresponding
assertions about that evidence. The remaining `tests/` support commands own
their reporting or replay output and the commands in `dev/tools/` own the
local workflow they run.

The shipped Meter, Pulse and session modules own usage accounting, reporting
and session routing respectively. The security verification, audit, portable
sweep and network modules own their reported checks and refusal outcomes.
Their argument, parsing and formatting helpers inherit those contracts.
The scientific example's computing and CLI helpers share its water balance
invariant. The container checks and integrity and module-coverage tools own
the acceptance outcomes named in their command documentation.

## Owner for a live-pinned helper

The callers embed a live digest for `dev/tools/git_read.py`, so this helper and
its byte-identical `templates/skills/_lib/git_read.py` twin stay unchanged in
the inventory. The `select_git`, `run_git` and `load_verified_module` entry
points provide bounded offline reads and caller-pinned execution. Callers decide
how absence and failure affect their own outcomes; this helper does not
authenticate Git or provide a sandbox.

## Put the promise with its owner

A promise describes an outcome a caller, an adopter or another tool relies
on. Name the relevant inputs, outcome or refusal in a `Promises:` list in
the callable's docstring. A module-level list can own a shared contract.
Record which public behavior a private helper supports. Give a helper its
own invariant when callers depend on it directly. Identify the source of a
generated copy or installed twin so the same contract has one owner.

The shipped `templates/modules/team-gated/prose_diff.py` and its installed
twin share the exact bytes pinned by the prose editor. `report_text_change`
owns normalized and raw text comparisons. The command compares the requested
revisions within its read and output limits and reports incomplete evidence.
Unit extraction and formatting helpers serve those outcomes.

For a live Markdown page, state its local contract in a `promises:` HTML
comment or point to its owning rule. For a tool outside Python, use a source
comment or its command guide. Treat archived records as evidence owned by the
archive rules. Machine-read headings, markers and commands are contracts.
Check them through their actual reader. Use review and the prose gates for
meaning, links and examples.

## Link the check to what it guards

Start the test module's `Guards:` list on the next nonblank line. Use the
qualified function name for behavior checked through a function. Use the
repository-relative file path when the test checks a file-level contract or
reads the file as input. Use a family guard only for a test of that family.
For each whole-file guard, explain in the test module why the file is
needed. Put the reason immediately after the `Guards:` list, under
`Whole-file guard reasons:`, and name the corresponding path. A file guarded whole also carries its own promise block (a `Promises:` list in a Python module docstring or a `promises:` comment in a Markdown file) that states what the guarding tests check.
Put the expected behavior in the assertion and keep the promise in its owner.
Existing `Promises:` test lists remain readable during migration.

For an edit to an existing Markdown file, the graph uses declared paths.
Name the repository-relative file when the test depends on its contents.
Use a directory path ending in `/` only when the test checks that collection
of documents.

Keep permanent tests for outcomes that matter through their public entry
points. Check a refusal class once, with parameters when cases share the same
workflow. Use scratch checks for development probes and discard them at
closeout. Follow the [protected-surface rules](protected-surfaces.md) before
cutting an existing guard.

The test-coupling report finds files missing a declaration and points out
private reach. Verify the link to the real promise before moving or cutting a
test.
