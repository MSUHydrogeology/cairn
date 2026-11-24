# Testing promises in Cairn

<!-- promises: Gives Cairn authors a source for promise ownership and test guard declarations. -->

Run the fewest checks that show a change is right, once. The
[verification rules](../agent_collaboration.md#verification) govern run scope.
The [certifying-run procedure](certifying-runs.md) governs release checks.

For a focused development run, `python -B dev/tools/test_graph_run.py run -n 2 --files`
followed by the test paths uses optional pytest-xdist workers in load mode.
Serial graph runs refuse worker settings inherited from pytest. Release receipts
and strict native reports require serial evidence.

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

The root `AGENTS.md`, `RULES.md` and `CLAUDE.md` own agent entry and local
routing. `NOTICE.md` owns the license mapping, and `CHANGELOG.md` owns the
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

Module-level promises cover the internal helpers that serve those outcomes.
The source's callable promise takes precedence when it owns a public result
or a distinct invariant. Test fixtures and test-only helpers inherit the
guard of the check that uses them.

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

Start the test module's `Guards:` list with one bullet per guarded public
symbol or exact repository-relative input path. Start the list on the next
nonblank line. Use an existing family guard when the whole family is an input.
Put the expected behavior in the assertion and keep the promise in its owner.
Existing `Promises:` test lists remain readable during migration.

Keep permanent tests for outcomes that matter through their public entry
points. Check a refusal class once, with parameters when cases share the same
workflow. Use scratch checks for development probes and discard them at
closeout. Follow the [protected-surface rules](protected-surfaces.md) before
cutting an existing guard.

The test-coupling report finds files missing a declaration and points out
private reach. Verify the link to the real promise before moving or cutting a
test.
