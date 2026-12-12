# Audit test selection: an edit to a covered file should rerun few tests

**Author**: Claude Opus 5.5 (proposal author)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`

## Decision summary

Narrow the tests' guard lists so that a small edit to a file Cairn's tests cover reruns few test files, measured the same way before and after. A guard is one line in a test's `Guards:` list: editing what it names reruns the test. A whole-file guard names a file without a function, so any code edit to the file reruns the test. Today 684 of 1,451 guard entries are whole-file guards, 137 without a reason. One small edit to each of 329 covered files selects a median of 4 test files (most: 34). The audit narrows, drops or explains each whole-file guard and repeats the measurement against a median of at most three. Heavy tier: 294 of those guards are in tests of protected surfaces, narrowed only through a Security Review.

Proposed paths: `dev/plans/2026-12-11-test-selection-audit.md`.

## Context

Board step 12 of v0.11.1 carries the Maintainer's goal from 2026-12-10 (`04f4d9984`): reduce whole-file guards substantially, record the counts, and give a reason for each that remains, measured by the same edit to each covered file before and after, with a median of at most three selected test files. It names one input: `tests/security/test_git_read_routes.py` guards `templates/skills/_lib/tool_startup.py`, but its fixture (`repo()`, lines 288 to 293) copies `dev/tools/tool_startup.py` into both places.

The v0.9.1 audit (heavy, 2026-12-02) narrowed guards, then restored many after planted edits showed tests no longer selected; selected test time fell about 10 percent for about 18.9 million weighted tokens (its plan, read at `2760dc1be^`). The v0.11 audit kept every guard. Owner guards (`file::name`, rerun only when that definition changes) have since grown from 90 of 666 entries to 752 of 1,451.

**What I measured**, at `0feed7ea8`, Mac, Cairn Python 3.13.13, no test run:

- *Guards.* A scratch parse of the 154 roster test files (`test_graph.py roster cert-files --host mac`): 752 owner, 684 whole-file and 15 folder guards. The whole-file guards are in 140 test files: 496 name Python files, 115 Markdown, 73 other. 137 have no matching reason line.
- *Protected tests.* 46 of the 140 are under `tests/security/` or guard `install/`; they hold 294 whole-file guards (my approximation; the plan reconciles it with `SECURITY_FAMILY` and the protected-surfaces lists).
- *Selection.* 329 covered files: named by a guard, or guarded per `coverage --current`. One throwaway commit per file with the edit in Proposal item 1, counted by `test_graph.py select 0feed7ea8 <edit>` (7 minutes). Median 4; 125 edits select three or fewer; the most are `install/_scaffold/upgrade.py` 34, `install/_scaffold/lockfile.py` 27 and `templates/skills/_lib/session.py` 25. For 20 files, such as `pyproject.toml`, `select` printed "not analyzed" and named no test; they carry 32 whole-file guards.
- *Ceiling.* 651 of 1,522 selections come from a whole-file guard on the edited file. Without them the median would be 3. That is an upper bound: many Markdown and data guards will stay whole, so the target is at the edge of what narrowing can reach.

## Proposal

1. **The measurement.** The plan records the file list, edit rule and commands; no tool is added. Python: insert `_audit_edit = 0` as the first statement of the first public top-level function (else the first function, method, or the module's end), which changes code but no promise. Markdown: one added sentence. Other files: one added newline. `select` counts each throwaway commit. At the end the same rule runs at the final commit; the plan reports the median, the count at three or fewer, and the 15 largest selections with their guards.
2. **One decision per whole-file guard**, as in v0.9.1: *narrow* to the owners the test reaches through a public entry; *drop* a file the test never reads; *keep whole* with a reason and a promise block in the file; *add a promise block* where narrowing needs one. A file stays whole when the result depends on all of it, such as a scan of every line or a data file read in full. For an end-to-end test, the narrow form is the public entries it drives; a private-helper edit then reruns it only through the graph's promise and caller rules ("Implementation-only edits keep saved passes current", `select.py`). That is the main risk.
3. **Order.** Largest selections first, then the remaining unexplained guards. Done when every whole-file guard is narrowed, dropped or explained. A needed guard stays whole even if the median stays above three.
4. **The named case.** Replace the `tool_startup.py` template guard with `dev/tools/tool_startup.py`, or a narrower owner in it, inside the Security Review.
5. **Unanalyzed guards.** Each of the 32 is dropped, or kept with a reason naming another route that reruns the test.
6. **One grouped refresh.** Each edited `Guards:` list, and each new promise block's guarding tests, goes stale once: up to 140 test files per host. The plan asks the Maintainer once for that count, with hours from the saved Mac timings, which I have not measured.

## Rationale

A whole-file guard on a large owner such as `install/_scaffold/upgrade.py` makes every helper edit there rerun every test that names it. The owner form is already the common convention, and the testing rule already asks for a reason on each whole-file guard.

## Alternatives considered

- **Do nothing.** The median stays at 4 and 137 guards stay unexplained.
- **Change the selector** so a whole-file guard reruns only on a promise change. One change instead of hundreds, but it alters the graph for every adopter and removes the way a test says "any edit here matters"; it needs its own proposal.
- **Standard tier without the protected tests.** Cheaper, but it leaves 294 guards and most of the largest selections.

## Documentation / doctrine surface

No rule change. Edits are test docstrings and owner promise blocks; a block in a shipped file changes its twin and lock hash in the same commit, and `install/_scaffold/` edits are inside the Security Review. Doc tier: `dev/` only.

## Evidence / verification plan

The baseline is above; the plan's recorded rule rebuilds it. The work is shown by the closing measurement, the grouped graph refresh, and the claim, link and prose gates. No scientific result is touched.

## Signals the change is wrong

- A narrowed test fails on its first rerun after an edit its guards no longer select, at an ordinary run or the release spot check (one tenth of each host's green release files, `dev/rules/certifying-runs.md`). Restore that guard and count the case.
- The whole-file count falls but the median barely moves.
- Reasons that say only "integration test".

## Scope delta

None; the board row is carried whole.
