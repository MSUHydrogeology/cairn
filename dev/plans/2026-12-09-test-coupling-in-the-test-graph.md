# Plan: Test coupling as a report of the test graph

**Source proposal**: dev/proposals/archive/2026-12-09-claude-test-coupling-in-the-test-graph.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

Standard tier (Decision 2026-12-09, "I accept the coupling proposal as written and revised"). It starts after the `_test_graph/` rename (`05bd83737`), which is in. The `run_` prefix rename of the security tools is in progress in this tree; this plan edits none of those files, and its edits to `install/_scaffold/config.py`, `layout_catalog.py` and `CHANGELOG.md` are exact replacements re-read at the tip, because other work is editing them.

Proposed paths:
- `dev/tools/_test_graph/core/coupling.py`
- `templates/modules/default-on/_test_graph/core/coupling.py`
- `tests/test_test_graph_coupling.py`

## Build summary

`python dev/tools/test_graph.py coupling` reports each test's private reach and missing promise declaration for every language the graph reads, and the Python-only `test_coupling.py` is gone.

## What exists

Read at `2945033c1`; nothing was run.

- `dev/tools/test_coupling.py` (328 lines, twin `templates/modules/team-gated/test_coupling.py` the same length): parses Python test files itself with `ast`, resolves project imports against the test's folders and the `[tool.test_graph]` roots, counts names with a leading underscore, counts a nonempty `Guards:` or legacy `Promises:` list, skips nested repositories and virtual environments, and has advisory (exit 0) and strict (exit 1) modes. Tests: `tests/test_test_coupling.py` (215 lines).
- The graph already has the parts (`dev/tools/_test_graph/core/facts.py`): per code file `public` (qualified names the language treats as public), per test file `promises`, `fileGuards`, `names`, `rawModules`, `imported`, `imports`, `allImports`. Verbs live in `core/cli.py` (`init`, `select`, `coverage`, `lookup`, `replay`, `status`, `run`, `certify`, `roster`); `coverage` is the closest model, a read-only report that starts no test and writes nothing.
- Readers: Python (`languages/python/reader.py`, 1060 lines, fills `public` from `_is_public`) and MATLAB (own reader, 461 lines). c, cpp, fortran, java, javascript, julia and rust are table rows over `languages/scan.py`, which sets `public` from each definition's flag (line 266) and, for a test file, returns empty `imports`, `rawModules` and `imported` and fills only `names` (lines 267 to 276). r is a table row too. markdown reads promise comments only. So test-to-code links are missing today for every table-row language; whether `public` is correct for each is not yet measured.
- Adopter reach: `test_graph.py` and `_test_graph/` ship default-on in module `test-graph` (`config.py` line 1651 on). `test_coupling.py` ships in the same module's list but from `team-gated/` (`config.py` line 1772; `layout_catalog.py` line 107). A coupling verb inside the package therefore reaches every adopter that has the graph, which answers the proposal review's fourth point.
- The upgrader has a retired-file route, `_RETIRED_INSTALLS` in `install/_scaffold/config.py` and `upgrade --remove-retired`. The archived plan `dev/plans/archive/2026-12-09-one-content-scan-tool.md` closeout records its limit: a kept `layout_catalog.py` row for a retired file broke upgrades from old layouts, because `_RETIRED_LAYOUT_MOVES` skips a row only when its whole module is retired.
- Callers that name `test_coupling.py` (from `git grep`): `dev/rules/testing.md` line 37 and its template twin line 105, `dev/modules/test-graph.md` line 8 and `templates/modules/default-on/test-graph.md` line 8, `dev/modules/consumer.md`, `templates/core/dev/method-background.md` line 37, `reference-model/reference_cli.py` line 70 and `tests/test_reference_cli.py` line 342, `tests/test_reference_scripts.py`, `tests/test_repo_root.py`, `pyproject.toml` line 197 (test roster), the lock rows in `dev/.cairn/cairn-lock.yml`, `CHANGELOG.md`, and the board row in `dev/PLANNING.md`.

## The work

One commit per step; exact replacement; each commit refreshes the template twin and the lock rows it touches. Before editing for a step, declare it (`intent.py stage`) and claim its files. Doctrine surface: descriptive and deliberation layers only (module pages, `dev/rules/testing.md`); none in `AGENTS.md` or `docs/methodology/`.

1. **Before, and what each reader supplies.** Record the commit. Save to the scratchpad today's `test_coupling.py` report (advisory and `--strict`, exit status and every line) for the Cairn tree and for a small fixture project. Then write a table, per language (c, cpp, fortran, java, javascript, julia, matlab, python, r, rust; markdown is not applicable): does the reader supply (a) its test files, (b) the project files a test imports, (c) the names a test uses from them, (d) promise marks, and (e) a `public` set whose rule matches the language's own (`export` list, `pub`, header declaration, `private`, a leading underscore, a file-scope `static`)? Each cell is measured by running the reader on a three-line fixture, not read from the code. The table goes in this plan's "The work" in place of this sentence and sizes steps 3 and 4; where it shows a language cannot be linked or its `public` cannot be read from source, that language lands as "private reach not checked" and no other language waits for it. This step changes no shipped file.
2. **The report as a graph verb.** Add `dev/tools/_test_graph/core/coupling.py` and its twin `templates/modules/default-on/_test_graph/core/coupling.py`, and a `coupling` verb in `core/cli.py` (and the verb's line in the `test_graph.py` header, with its twin). It asks the graph for the test list, the import links and the promise marks, and for each test reports the names it reaches that are not in the target's `public` set (so no `is_private` function is added) and whether a declaration is present. It keeps the old tool's advisory mode (exit 0) and `--strict` (exit 1 on private reach, a missing declaration or a read failure), its worst-first order, its skip of nested repositories and virtual environments, its exclusion of fixture and test-helper imports, and its escaped names for failures. It reads only; it starts no test and writes no graph state. Roots come from `[tool.test_graph]`, as the graph does. This step is Python only, so the old and new reports can be compared before the other readers change.
3. **Python behaviour, stated.** The Python reader's `public` treats dunder names (`__init__`) as public; today's tool counts a leading underscore as private. Compare the step 1 report with step 2's on the Cairn tree and the fixture: the counts must match except where a test reaches a dunder name. Each such difference is listed in the commit message and in `dev/modules/test-graph.md` as intended. Any other difference is a defect in step 2, fixed there.
4. **Readers: add `public` and test links only where step 1 shows a gap.** One commit per reader family, each with its template twin: the `scan.py` table rows (c, cpp, fortran, java, javascript, julia, r, rust) by that language's own rule through the table, and MATLAB in its own reader. Test files in `scan.py` get `imports`, `rawModules` and `imported` filled from the language's own include, import or `using` form. **Effect on selection:** new test-to-code links can change which tests the graph selects for a changed file. Before the commit, run `select` over the last 30 commits with and without the change (the `replay` verb), keep both lists, and name every test that is newly selected; the graph's selection tests in `tests/test_test_graph_*.py` and the reference-model graph checks run unchanged. Newly selected tests are expected; a test dropped from a selection is a defect. A language whose rule cannot be read from source gets the line "private reach not checked" and no code.
5. **Report wording.** The report lists each language's result in its own section: counted numbers for a language that was read, "private reach not checked" for one that could not be, and "not applicable" for markdown. A language with no answer never prints a zero. Declarations are counted for every language, since promise marks are read by every reader.
6. **Retire the Python-only tool and re-list.** Delete `dev/tools/test_coupling.py` and `templates/modules/team-gated/test_coupling.py`. In `install/_scaffold/config.py` drop the `team-gated/test_coupling.py` entry (line 1772) and add `default-on/_test_graph/core/coupling.py`; add `_RETIRED_INSTALLS` rows, one per `(src, dst)` pair a release shipped (`scripts/test_coupling.py` and `dev/tools/test_coupling.py`), with digests from `git log` on the template. In `layout_catalog.py` the `scripts/test_coupling.py` row (line 107): before choosing, run the three old-layout cases the content-scan plan's closeout names (`tests/test_upgrade.py::test_a_07_*`) with the row kept and with it dropped. Keep it only if those cases pass; if they do not, drop the row, and say so in the commit. This is the one point the content-scan plan got wrong, so it is measured here. The lock rows for the removed tool and the new file are refreshed with `upgrade --finalize <path>`.
7. **Callers and prose.** Repoint to `python dev/tools/test_graph.py coupling`: `dev/rules/testing.md` and its template twin, both `test-graph.md` module pages (the header line that names the report, and a paragraph describing it beside `coverage`, including the per-language "not checked" result and the dunder note), `dev/modules/consumer.md`, `templates/core/dev/method-background.md`, `reference-model/reference_cli.py` (the `GRAPH` tuple) and `tests/test_reference_cli.py`, `tests/test_repo_root.py` and `tests/test_reference_scripts.py` (drop the removed template), the roster in `pyproject.toml`, `CHANGELOG.md`, and the board row in `dev/PLANNING.md`. The generated `dev/.cairn/base/dev/modules/test-graph.md` is refreshed by its usual tool, or left and named in the closeout if no command rewrites it.
8. **Tests.** Replace `tests/test_test_coupling.py` with `tests/test_test_graph_coupling.py`. Kept from the old file, each a case where a bug would mislead: advisory exit 0 and strict exit 1, nested repository and virtual-environment skip, `test_*.py` tools under `dev/tools/` not counted as tests, fixture imports excluded, failure names escaped. New: (a) for each of the ten languages, a fixture with one private and one public name that a test reaches; the report counts the private one and not the public one (a fact the code did not compute, as the proposal requires); (b) a language whose links cannot be read prints "private reach not checked" and no zero, and the other languages still report; (c) the Python counts equal step 1's saved report except for the listed dunder cases; (d) the verb writes no file in the repository and starts no test. Scoped graph tests run per step; full certification is a separate authorized run.

## Scope check

Same as the proposal: preserved. Two readings the plan makes, for the reviewer to confirm. First, proposal step 2 says the command "keeps its name" and step 5 retires the separate install entry; this plan reads that as the name `coupling` on the one graph command, with no `test_coupling.py` file left. Second, the proposal's twin pair (`dev/tools/test_coupling.py` and `templates/modules/team-gated/test_coupling.py`) becomes the `coupling.py` pair under the graph package.

## Shown working

`tests/test_test_graph_coupling.py` (step 8), the selection tests `tests/test_test_graph_*.py`, `tests/test_reference_cli.py`, `tests/test_reference_scripts.py`, `tests/test_repo_root.py`, and the upgrade cases in step 6. Signals the change is wrong: a reader's rule marks a public name private (or the reverse) in its fixture; Python counts differ from the step 1 report beyond the dunder cases; a test is dropped from a replayed selection; an old-layout upgrade stops staging.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

Prose gates: `python tests/check_cairn.py` and `python dev/tools/link_check.py`. Not run by this plan's author: anything; Windows and Linux are not run.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
