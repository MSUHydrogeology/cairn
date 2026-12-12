# Audit test selection: an edit to a covered file should rerun few tests

**Author**: Claude Opus 5.5 (proposal author)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`

## Decision summary

Narrow the tests' guard lists so that a small edit to a file Cairn's tests cover reruns few test files, and measure it the same way before and after. A guard is one line in a test's `Guards:` list: when the named thing is edited, the test runs again. A whole-file guard names a file without a function, so any code edit to the file reruns the test. Today 684 of the 1,451 guard entries in the 154 roster test files are whole-file guards, and 137 have no written reason. One small edit to each of the 329 covered files selects a median of 4 test files; 125 edits select three or fewer, and the most is 34, for `install/_scaffold/upgrade.py`. The audit narrows guards to the functions and inputs each test relies on, drops guards on files a test never reads, writes a reason for each whole-file guard it keeps, and repeats the measurement at the end against a median of at most three. I propose the heavy tier: 294 of the whole-file guards are in tests of protected surfaces, which may be narrowed only through a Security Review.

Proposed paths: `dev/plans/2026-12-11-test-selection-audit.md`.

## Context

Board step 12 of v0.11.1 carries the Maintainer's goal, first added for v0.12 on 2026-12-10 (`04f4d9984`): reduce whole-file guards substantially, record the counts, and give a reason for each one that remains. The row adds the measure: the same representative edit to each covered file before and after, a median of at most three selected test files per edit, and a report of the edits that select the most. It names one input: `tests/security/test_git_read_routes.py` guards `templates/skills/_lib/tool_startup.py`, but its fixture (`repo()`, lines 288 to 293) copies `dev/tools/tool_startup.py` into both places, so the template copy is never read.

Two audits came before. The v0.9.1 audit (heavy, 2026-12-02) narrowed guards, then restored many in eight later passes after planted edits showed tests no longer selected. Across its 44 historical edits, selected test time fell about 10 percent (444 to 400 minutes), for about 18.9 million weighted tokens (its plan's closeout and cost table, read at `2760dc1be^`). The v0.11 audit (standard, 2026-12-09) timed three slow files and kept every guard. Since v0.9.1, owner guards (`file::name`, which rerun a test only when that definition changes) have grown from 90 of 666 entries to 752 of 1,451.

**What I measured**, at `0feed7ea8` on the Mac with Cairn Python 3.13.13. No test ran.

- *Guards.* A read-only parse (scratch script) of the `Guards:` list of each of the 154 files that `test_graph.py roster cert-files --host mac` lists: 752 owner guards, 684 whole-file guards and 15 folder guards. The whole-file guards are in 140 test files and name 248 distinct files: 496 entries name Python files, 115 Markdown and 73 other files. My parse matched a `Whole-file guard reasons:` line for 547 and none for 137.
- *Protected tests.* 46 of those 140 test files are under `tests/security/` or guard `install/scaffold.py` or `install/_scaffold/`; they hold 294 whole-file guards. This is my approximation; the plan reconciles it with `SECURITY_FAMILY` and the other lists in the protected-surfaces rule.
- *Selection.* A covered file is one that a roster test's guard names, or that `test_graph.py coverage --current` reports as guarded: 329 files. For each I made one throwaway commit on `0feed7ea8` with the edit in Proposal item 1, and `python -B dev/tools/test_graph.py select 0feed7ea8 <edit>` named the selected test files (7 minutes for all 329, eight at a time). Median 4, mean 4.6; 125 edits select three or fewer, 14 select more than ten. The most: `install/_scaffold/upgrade.py` 34, `install/_scaffold/lockfile.py` 27, `templates/skills/_lib/session.py` 25, `templates/skills/_lib/git_read.py` and `install/_scaffold/install.py` 24 each, `install/_scaffold/config.py` 21, `install/verify_integrity.py` 17. For 20 covered files, such as `pyproject.toml`, `dev/plans/_template.md` and fourteen `reference-model/` files, `select` printed "not analyzed" and named no test; they carry 32 whole-file guards.
- *What narrowing can reach.* 651 of the 1,522 selections come from a whole-file guard on the edited file. With all 651 gone, the median would be 3 and the largest 21. This is an upper bound, not a prediction: many Markdown and data guards will stay whole, and an edit inside a narrowed owner still selects its tests. The target is at the edge of what guard narrowing alone can reach.

## Proposal

1. **The measurement.** The plan records the covered-file list, the edit rule and the commands; the script stays in scratch and no tool is added. Python: insert `_audit_edit = 0` as the first statement after the docstring of the first public top-level function (else the first function, then the first method, then the end of the module), a code change that leaves every promise as it is. Markdown: one sentence added at the end. Any other file: one added newline. Each edit is a throwaway commit on the measured commit, and `select` counts what it names. At the end the same rule runs at the final commit. The plan reports the median, the count at three or fewer, and the 15 edits that select the most with the guards behind each.
2. **One decision per whole-file guard**, as in v0.9.1: *narrow* to the owners the test reaches through a public entry; *drop* an entry for a file the test never reads or only names in its text; *keep whole* with a reason under `Whole-file guard reasons:` and a promise block in the guarded file; *add a promise block* to an owner where narrowing needs one. A file stays whole when the test's result depends on all of it: a scan of every line, a byte comparison of twins, a data file read in full. Most Markdown and data guards will stay whole. For an end-to-end test that runs the installer or a tool, the narrow form is the public entries it drives; an edit inside a private helper behind them then reruns the test only through the graph's promise and caller rules. That is the graph's existing design ("Implementation-only edits keep saved passes current", `select.py`), and the main risk here (see "Signals the change is wrong").
3. **Order.** Start with the owner files whose edits select the most, then the remaining test files with unexplained whole-file guards. The audit is done when every whole-file guard is narrowed, dropped or explained, and the closing measurement is recorded. A guard the test needs stays whole whether or not the median reaches three; the closeout says why for each of the 15 largest selections.
4. **The named case.** In `tests/security/test_git_read_routes.py`, replace `templates/skills/_lib/tool_startup.py` with what the fixture reads, `dev/tools/tool_startup.py`, or a narrower owner in it. This is a security test, so it is inside the Security Review.
5. **Guards `select` does not analyze.** For each of the 32 entries, the plan finds whether another route reruns the test, such as a change to the graph settings in `pyproject.toml`. The entry is dropped, or kept with a reason naming that route.
6. **One grouped refresh.** An edited `Guards:` list makes its test stale once; a new promise block does the same to the tests that guard its owner. Up to 140 test files need one rerun on each host, more than the routine limit of ten, so the plan asks the Maintainer once for the file count, with the expected hours from the saved Mac timings. I have not measured those hours.

## Rationale

The graph exists so that an edit reruns the tests whose promises it touches. A whole-file guard on a large owner such as `install/_scaffold/upgrade.py` makes every helper edit there rerun every test that names it. The owner form is already the common convention, and the testing rule already asks for a reason on each whole-file guard; the audit applies both and measures the result one fixed way.

## Alternatives considered

- **Do nothing.** The median stays at 4, edits to the four largest installer files keep selecting 21 to 34 test files, and 137 guards stay unexplained.
- **Change the selector** so a whole-file guard on code reruns its test only when a promise in the file changes. One rule change instead of hundreds of edits, but it changes the graph for every adopter and removes the only way a test can say "any edit here matters". It would need its own proposal.
- **Standard tier with the protected tests left out.** Cheaper, but it leaves 294 guards and most of the largest selections.
- **Split large test files.** Only where the per-guard work shows tests that share no setup; v0.9.1 found `tests/test_reference_scripts.py` the only likely case.

## Documentation / doctrine surface

No rule change is proposed; a gap the audit finds in `dev/rules/testing.md` comes back to the Maintainer. The edits are test docstrings and owner promise blocks. A promise block added to a shipped template or installer module is a shipped change: its byte-identical twin and the lock hash change in the same commit, and an `install/_scaffold/` edit is inside the Security Review. Doc tier: the deliberation record in `dev/`; no `docs/` or doctrine change.

## Evidence / verification plan

The baseline is above; the per-edit lists are in my session scratch and the plan's recorded rule rebuilds them. The plan shows the work by the closing measurement, the grouped graph refresh of the edited test files, and the claim, link and prose gates on edited Markdown. No scientific result is touched.

## Signals the change is wrong

- A narrowed test fails the first time it reruns after an edit its guards no longer select, at an ordinary run or at the release spot check, which reruns one tenth of each host's green release files (`dev/rules/certifying-runs.md`). That guard is restored, and the closeout counts these cases.
- The whole-file count falls but the median and the largest selections barely move.
- Reasons that say only "integration test" without naming what the test depends on.

## Scope delta

None; the board row is carried whole.
