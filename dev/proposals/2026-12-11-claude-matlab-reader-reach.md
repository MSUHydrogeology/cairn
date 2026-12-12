# Test graph (MATLAB): link every known target, and let a test with an unsettled reference still pass

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (shipped Python templates); `dev/agent_collaboration.md` > "Review rules" (test tooling is not a high-risk surface), "Verification" and "Cairn Plain Language"

## Decision summary

Stop the MATLAB reader from making most of a project's tests impossible to pass. Today the reader gives up on a test whenever a name it calls has a doubtful owner. The graph then never accepts that test's pass. In LHM this happened to 195 of 243 tests. I propose three changes:

1. **Ignore owners MATLAB cannot call.** These are Python definitions and local functions inside other `.m` files.
2. **Link the whole set when the set is known.** This covers a name with several owners, a call that may go to a class method, and a handle or literal string (`@name`, `feval('name')`, `eval('...')`). It also covers every parent class of a test class, package-qualified ones such as `lhmtest.TestCase` included, which today get no link at all. Extra links only rerun a test more often.
3. **Add a "partial" answer.** Some references cannot be settled from the text, such as `s.(f)(...)` or `eval` of a computed string. A test that has one keeps the links the reader found and can still be green. The coupling report still says its reach is unknown. A `% Guards:` entry covers a target the reader cannot see.

The core keeps "unavailable", and its never-green effect, for a test whose input the reader cannot read. The other four readers do not change. I propose the standard tier. One scope question is for the Maintainer: should the four other readers get the same treatment? (See "Alternatives considered", item 5.)

## Context

LHM reported this in [#133](https://github.com/MSUHydrogeology/cairn/issues/133). LHM has 243 MATLAB test files and 866 tracked `.m` files, in a mixed Python and MATLAB repository, on Cairn 0.11.0. The issue lists six causes and a local patch: LHM commits `3e16c3142`, `d9c3f10f2` and `80ebf6003`. LHM's figures, which I did not check: unavailable tests fell from 195 to 0, 236 of 243 tests carry links, no link the shipped reader found was lost, and the pass takes 2.1 s. The LHM clone on this Mac does not hold those commits, so I did not read the patch.

The Maintainer, 2026-12-11, in chat: "Yes, write proposals for #132 to #135". The testing rule already records the Maintainer's stance on how complete testing must be. The Maintainer, 2026-11-30: testing is not water-tight, "nor should it ever be so" (`dev/rules/testing.md`).

**Why an unavailable test can never be green.** I read the code at `61ac0229e`. The files below are unchanged at `a9ba0261f`, and each `templates/` file matches its `dev/tools/` twin (`cmp`).

- `complete_snapshot` in `languages/matlab/reader.py` returns `(links, dependencies, unavailable)` for each MATLAB test.
- `build_index` in `core/select.py` adds each unavailable test to `index['readerUnavailable']`. `result_keys` then gives that test the entry `plugin:reader:<test> = unverified:<blob>`.
- `key_mismatch` treats any `unverified:` entry as a difference, so the test is always selected and no saved pass is ever current.
- In `core/store.py`, a native (MATLAB) test with such an entry has its pass withheld. In an environment the graph has not yet accepted, one such pass stops the whole run from recording: "unverified declarations affect environment admission".

**Where the flag came from.** `8e72ade3b` (2026-12-09) added the `plugin:reader:` entry for Rust, whose reader is unavailable when the Cargo manifest cannot be read. That is a real input failure. Then `4dc6ae9b7` used the same flag in MATLAB for source forms it does not resolve. The coupling plan's rule for those forms was about the report: "An unavailable fact must never become a measured zero" (`dev/plans/archive/2026-12-09-test-coupling-five-readers.md`, step 3). I found no record that chose never-green for them.

**What I reproduced.** I built a small Git fixture under the session scratchpad. I ran the `coupling` command and `build_index` against it at `a9ba0261f`, using Python 3.12.9 (the Mac's miniforge base, not the `cairn` environment). These tests were reported unavailable:

| Fixture test | Cause in #133 | Why |
|---|---|---|
| calls `size(...)`; a Python `PeriodPlan.size` exists | 1 | Python owners are counted |
| calls `contains(...)`; another `.m` has a local `contains` | 2 | local functions are counted |
| calls `dup()`; `lib/a/dup.m` and `lib/b/dup.m` exist | 3 | two owners |
| calls `close(f)`; class `Thing` has `close` | 4 | possible method |
| `feval('later')` | 5 | any `feval` |
| `v = s.(f)(2)` | 6 | dynamic field call |

Three other cases behaved differently. `h = @later;` and `evalc('later()')` were linked to `later.m`, by accident: the reader scans string text and reads `name;` as a call. `cellfun(@later, {1})` was neither linked nor unavailable. A change to `later.m` would not rerun that test today.

**Parent classes.** The reader finds a parent class only with the pattern `classdef Name < Parent` and a bare `Parent`. The sibling proposal for #132, #134 and #135 noticed this. I added two tests to the fixture. `classdef testPkg < lhmtest.TestCase`, with the base class in the fixture's `+lhmtest` package folder under its tests root, got no link, even for its call `obj.helper()`. `classdef testBare < Base`, which calls no `Base` method, also got no link. Neither was marked unavailable. So an edit to a shared base class, such as its setup method, reruns none of its subclass tests. The reader also skips owners under the tests root when it builds its owner tables, so a base class there is never linked by name.

## Proposal

### 1. Count only owners MATLAB can call

`complete_snapshot` builds its owner tables (`public_entries`, `bare_members`, `dotted_members`) from MATLAB files only. A function file's local functions are left out, because MATLAB cannot call them from another file. A class's private methods are left out for the same reason. A superclass with no owner in the project, such as a toolbox class, needs no link.

### 2. Over-link known sets

Each of these links every owner it names:

- **A name with several owners.** Link each copy. This includes a duplicated superclass name.
- **Every parent class.** Read each parent in `classdef T < A & pkg.B`, bare or package-qualified. Resolve `pkg.B` to `+pkg/B.m`, and follow the parents' own parents. Link the test to each parent class as a whole, wherever it lives, the tests root included. MATLAB runs a parent's setup and teardown methods without any call in the test, so a call-based link is not enough. A parent with no owner in the project, such as `matlab.unittest.TestCase`, needs no link.
- **A call that may dispatch to a method.** Link every public method of that name in the project's MATLAB classes, and every protected method of the test's own ancestors. The reader already knows both sets.
- **A handle or literal string.** Treat `@name`, `feval('name')` and `str2func('name')` as a call to `name`. Read the text of `eval('...')` or `evalc('...')` as code when the argument is one literal.
- **A name that is also a variable, or the test's own local function.** Link it anyway. The module page already accepts this trade for local functions: "a variable named like a local function counts as a use, which only selects more".

### 3. Separate "partial" from "unavailable"

- **Interface.** The completion answer becomes `(links, dependencies, unavailable, partial)`. `core/facts.py` defines both flags:
  - *unavailable*: the reader could not read an input, so results must not match;
  - *partial*: the reader linked what the source settles, and some references stay unsettled.
- **MATLAB.** The reader sets *unavailable* only when the test file or a guard target in the tree cannot be scanned. That is the check at line 546 today. Cause 6 becomes *partial*. So does each case the reader leaves unresolved today, such as a reassigned receiver or a call to a private superclass method.
- **Core.** `build_index` records a partial test in `index['readerPartial']`. `result_keys` adds no `plugin:reader:` entry for it.
  - In `coupling`, a partial test has `private_reach` None and is listed as `partial:<path>`, which strict mode counts as it counts `unavailable:` today.
  - `coverage` does not mark it incomplete, because a missing link can only make coverage report less, never more.
- **The other four readers.** Rust, Java, Julia and Fortran return `partial` False. They behave as today.

### Fit and cost

The change touches `languages/matlab/reader.py`, `core/select.py`, `core/coupling.py`, `core/coverage.py`, `core/facts.py` and one return line in each of the four other readers, in `templates/modules/default-on/_test_graph/` and their `dev/tools/` twins. The reader rewrite is most of it. I estimate it at 100 to 150 lines; I have no measure for this, and LHM's patch is the nearest guide. The plan also refreshes the touched rows in `dev/.cairn/cairn-lock.yml` through the existing finalizer.

**What could go wrong.**

- **A stale pass.** A partial test does not rerun when only a helper it reaches dynamically changes. A `% Guards:` entry fixes that for one test. The module page will say so.
- **Too many reruns.** Common method names such as `get`, `size` or `close` link every test that calls them to every class that defines them. LHM did not report selection sizes.
- **Overlaps.** The [#132, #134 and #135 proposal](2026-12-11-claude-matlab-run-outcomes.md) edits `languages/matlab/runner.py`, `languages/native.py`, `core/plugins.py`, `core/store.py` and `core/release.py`, none of the files above. Its #134 change makes files in `+pkg/` and `@Cls/` folders support code, so fewer files reach `complete_snapshot` as tests. The two can land in either order.

**Tier.** Standard. The review rules say test tooling is not a high-risk surface. The reader is shipped template Python, but the change adds no place where outside input meets the system: the reader still only scans text, and the core refuses no new input. It does change an interface shared by five readers and what the graph records as current, so a reviewed plan should sequence it.

## Rationale

A test that can never be green is worse for an adopter than a rare missed rerun: it stops a new environment from being accepted and hides real failures among unverified ones. The reader already knows the full owner set for causes 1 to 5, so linking that set costs only reruns. For cause 6, the reader has no set to link. The split keeps the coupling report's 2026-12-09 promise, that an unknown reach is not shown as a number. It also stops that report answer from deciding whether evidence can be recorded.

## Alternatives considered

1. **Do nothing.** 195 of 243 LHM tests stay never green, and any of them can stop a run in a new environment from recording.
2. **Port LHM's patch as it is.** It reports cause 6 as available. That is simpler, with no core change. But `coupling` would then print a number for a test whose reach is unknown, which breaks the coupling plan's rule above.
3. **Make a partial test broad.** A broad test reruns on any MATLAB code change. It could be green and never stale. But the issue says cause 6 is common in LHM's scientific tests, mostly data indexing. Every edit would rerun them, and each MATLAB run starts slowly.
4. **Keep "unavailable", but let a `% Guards:` list vouch for the test.** Authors would have to edit many tests, and nothing checks that the vouch covers the dynamic call. Under this proposal, guards already add the reruns.
5. **Apply "partial" to all five readers now.** The Rust, Java, Julia and Fortran readers also mark source forms they do not support as unavailable, such as Rust's `Thing::new`. Those tests are also never green. No adopter has reported it, and I measured none of it. I recommend a separate issue. The Maintainer may widen this proposal instead.

## Documentation / doctrine surface

These change, in the descriptive layer:

- **The MATLAB paragraph** of `dev/modules/test-graph.md` and its installed twin `templates/modules/default-on/test-graph.md`. It still says "a helper in another file is reached only through a path guard or `Calls:`" and "inherited methods are not followed". Both have been out of date since `4dc6ae9b7`. The new text says what is linked, what is over-linked, what is partial, and how a `% Guards:` entry covers a partial test.
- **The coupling section** of the same page defines the `partial:` line.
- **The `Promises:` blocks** of `complete_snapshot`, `build_index` and `result_keys`, and the interface text in `core/facts.py`.

No rule, doctrine or install contract changes. The changelog entry goes in at completion.

## Evidence / verification plan

- **Permanent.** Add one parameterized case to `tests/test_test_graph_matlab_reader.py`, through `result_keys` and `select_tests` on a synthetic tree. Use the six fixture shapes above and the two parent-class tests; an edit to the setup method of the `lhmtest.TestCase` base class must select `testPkg`. For causes 1 to 5, assert two things: the test has no `plugin:reader:` entry, and an edit to each target selects it (both `dup.m` copies, the `Thing.close` method, the handle target). Also assert that edits to the Python `size` method and to the other file's local `contains` select no MATLAB test. For cause 6, assert no `unverified:` entry, and that an edit to a linked helper still selects the test. Keep one unreadable guard target, to show *unavailable* still gives `unverified:`. In `tests/test_test_graph_coupling.py`, update `test_matlab_subclass_source_access` where an answer changes: the two-level `testDeep` gains a link to the protected `Base.guarded`.
- **Other readers unchanged.** Run the existing Rust manifest snapshot case in `tests/test_test_graph_git_reads.py`.
- **Replay.** Repeat the 2026-12-09 six-commit MATLAB reference replay, before and after. Name every newly selected test; a dropped test is a defect.
- **Adopter check.** Comment on #133 to ask LHM for counts after the release: unavailable, partial and linked tests, and the number of tests selected by three edits. The edits are to a duplicated helper, a class with a common method name, and a leaf function. The answer is recorded; it does not hold the release.
- **Twins and prose.** `cmp` each twin pair. Run the prose gates on the module pages.

This is test tooling and touches no scientific result. I ran none of the graph's own tests, no MATLAB, and nothing on Windows or Linux.

## Signals the change is wrong

- LHM reports that a one-method edit to a class with a common method name selects most of its 243 tests. Narrow the method links to receivers the reader can type.
- A certification run finds a partial test failing after an edit to a helper it reaches only dynamically, while its saved pass was current.
- The reference replay drops a test.

## Scope delta

None at opening.
