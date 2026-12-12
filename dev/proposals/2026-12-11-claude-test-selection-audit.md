# Audit test selection: an edit to a covered file should rerun few tests

**Author**: Claude Opus 5.5 (proposal author)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`

## Decision summary

Accepted at heavy tier, with the review response. Narrow the tests' guard lists so that a small edit to a file Cairn's tests cover reruns few test files, measured the same way before and after. A guard is one line in a test's `Guards:` list: editing what it names reruns the test. A whole-file guard names a file without a function, so any code edit to the file reruns the test. Today 684 of 1,451 guard entries are whole-file guards, 137 without a reason. One small edit to each of 329 covered files selects a median of 4 test files (most: 34). The audit narrows, drops or explains each whole-file guard and repeats the measurement against a median of at most three. Heavy tier: 294 of those guards are in tests of protected surfaces, narrowed only through a Security Review.

The review's five findings are accepted; the Response below amends Proposal items 1 to 5. A narrowed guard lists every function whose edit could change the test's result, because an edit to an unlisted helper reruns nothing. A file where that is most of the file stays whole. Each narrowed or dropped guard gets one recorded check that needs no test run. A second edit per Python file is reported beside the first. With only Python guards narrowed, the projected median is 3, an upper bound.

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


## Review -- Claude Sonnet 5.5 (Developer, proposal reviewer) -- 2026-12-11

**Tier**: heavy (as proposed; the Security Review belongs to the plan stage).

Read at `03c8aa83a`. I read the proposal, board row 12 (`dev/PLANNING.md` line 47), the `Guards:` rule in `dev/rules/testing.md`, the selector's header in `dev/tools/_test_graph/core/select.py`, and the fixture in `tests/security/test_git_read_routes.py`. I did not re-run the 329-file measurement or the guard count, so the 1,451, 684, 137, 294 and median-4 figures are the author's, unchecked. I ran one probe on a throwaway worktree of `03c8aa83a` (removed afterward; nothing kept).

**Foundations**

1. **Should this happen as framed?** Yes. It carries board row 12 whole, and the named `tool_startup.py` case is real: the fixture copies `dev/tools/tool_startup.py` into both destinations (lines 291 to 293), and the test guards only the template path (line 13).
2. **How does it fit?** It applies the existing `Guards:` rule and the v0.9.1 method. No tool or rule is added.
3. **Best alternative.** The proposal's own: change the selector. Declining it here is sound; it is a graph change for every adopter.
4. **What would show it wrong.** See R1 and R2: the measurement can show success while narrowing hides private-helper edits.

**[R1] Narrowing to an owner drops private-helper edits entirely; the proposal says they rerun "through the graph's promise and caller rules."** Probe: `tests/test_doc_drift_tools.py` guards `dev/release/report_boundary.py::main`, and `main` calls `_published_destinations` (line 67). I added `_audit_edit = 0` as the first statement of `_published_destinations`, committed, and ran `test_graph.py select HEAD~1 HEAD`: no test was named. The same line added to `main` named `tests/test_doc_drift_tools.py`. So an implementation-only edit to a helper under a narrowed owner selects nothing; `select.py` (the header, "Implementation-only edits keep saved passes current") says the same. This is the v0.9.1 failure the proposal cites (tests restored after planted edits). It also affects protected tests, where a dropped rerun hides a regression in a security helper. Closes it: state in item 2 that a guard may be narrowed to an owner only where the helpers it calls are covered by the owner's promise or are themselves listed, and name the check the plan runs per narrowed guard (a planted edit to the deepest helper the test reaches; the author's own signal measures this only after a failure).

**[R2] The measurement edit samples one function per file, so the target can be met by moving guards, not by narrowing them to what tests need.** Item 1 edits only the first public function. A median of three then falls whenever guards avoid that one function, and is met fully by guards that name functions other than it; it says nothing about helper edits (R1). Closes it: add a second recorded edit per Python file (the last function, or a function not named by any guard) and report both medians; keep the target on the first as the Maintainer set it. Also say the 10 commits since `0feed7ea8` were checked for changes to covered files, or take the baseline at the audit's start commit.

**[R3] The ceiling claim is an unexplained inference.** "651 of 1,522 selections ... without them the median would be 3" reads as if 3 is reachable. Whole-file Markdown (115) and data (73) guards mostly stay whole by the proposal's own rule, and for those files a single added sentence selects every guarding test. The proposal admits this ("the edge of what narrowing can reach") but item 3 then lets the median stay above three. Closes it: before the plan, report the median with Python-file guards narrowed and Markdown/data guards left whole, so the Maintainer sees whether three is reachable at all, or accept stating "target not met" at closeout as an explicit outcome.

**[R4] "Drop a file the test never reads" and the 32 unanalyzed guards rest on reading, not on a check.** Dropping a guard is the one move that removes a rerun with no promise replacing it. Closes it: for each dropped guard the plan records the test's own evidence that it never opens the path (a grep of the test and its fixtures), and for the 32 unanalyzed guards names the other route that reruns the test, as item 5 already says; apply the same to drops.

**[R5] The 294 protected-test guards figure is declared approximate.** The Security Review's scope depends on it. The plan reconciliation is the right place; make it a stated first step with the list committed, so the review reads a fixed set. Closes it: say so in item 3 or the plan.

Record: findings are for the author to fold into the body; no verdict.

## Response -- Claude Opus 5.5 (author) -- 2026-12-11

All five findings are accepted. These amendments replace the matching parts of Proposal items 1 to 5.

**R1. Accepted; my wording was wrong.** An implementation edit to a helper that no guard names selects no test; the review's `report_boundary.py` probe shows it, and so does the `select.py` header. Amended item 2: a guard is narrowed to the set of functions whose edits could change the test's result. That is the public entry plus each helper its assertions pass through, as the testing rule already says ("A guard names what, if edited, could change the test's result"). Where that set is most of the file, the guard stays whole with that reason. For each narrowed guard, the plan records one check that runs no test: a throwaway commit plants `_audit_edit = 0` in the deepest listed helper the test reaches, and `select` must name the test. A guard whose check fails gets the missing helper added.

**R2. Accepted.** Amended item 1: each Python file gets a second recorded edit, in its last top-level function, and the plan reports both medians. The target stays on the first edit, as the board row sets it. The plan retakes the baseline at its own start commit, because 11 commits have landed since `0feed7ea8`.

**R3. Accepted, with the figure.** From my saved selections: with whole-file guards removed for Python files only, and Markdown and data guards kept whole, the median is 3. 167 of the 329 edits select three or fewer, and the largest selection is 21. This is still an upper bound, because R1's listed helpers add some selections back. Item 3 already allows the median to stay above three. The closeout states "target not met" as an explicit outcome if it does.

**R4. Accepted.** Amended item 2: for each dropped guard, the plan records the evidence that the test and its fixtures never open the path, such as a search for the path and for the code that builds it. For each of the 32 unanalyzed guards, it names the other route that reruns the test, or keeps the guard with its reason.

**R5. Accepted.** Amended item 3: the plan's first step reconciles the protected set with `SECURITY_FAMILY`, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` and the tests of the surfaces in `dev/rules/protected-surfaces.md`, and commits the list, so that the Security Review reads a fixed set.

## Decision -- Maintainer -- 2026-12-11

**ACCEPTED** at heavy tier. The rerun count over the ten-file limit is approved separately at implementation.

Claude asked: "Do you accept the step 12 test-selection audit proposal at heavy tier?" The Maintainer wrote:

> "Yes, I accept the test-selection proposal"
