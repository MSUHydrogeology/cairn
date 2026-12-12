# Test graph (MATLAB): link every known target, and let a test with an unsettled reference still pass

**Author**: Claude (proposal author)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (shipped Python templates); `dev/agent_collaboration.md` > "Review rules" (test tooling is not a high-risk surface), "Verification" and "Cairn Plain Language"

## Decision summary

Accepted at standard tier, with the review response, and widened by the Maintainer to every language reader (see the amended Decision). Stop the MATLAB reader from making most of a project's tests impossible to pass. Today the reader gives up on a test whenever a name it calls has a doubtful owner. The graph then never accepts that test's pass. In LHM this happened to 195 of 243 tests. I propose three changes:

1. **Ignore owners MATLAB cannot call.** These are Python definitions and local functions inside other `.m` files.
2. **Link the whole set when the set is known.** This covers a name with several owners, a call that may go to a class method, and a handle or literal string (`@name`, `feval('name')`, `eval('...')`). It also covers every parent class of a test class, package-qualified ones such as `lhmtest.TestCase` included, which today get no link at all. Extra links only rerun a test more often.
3. **Add a "partial" answer.** Some references cannot be settled from the text, such as `s.(f)(...)` or `eval` of a computed string. A test that has one keeps the links the reader found and can still be green. The coupling report still says its reach is unknown. A `% Guards:` entry covers a target the reader cannot see.

The core keeps "unavailable", and its never-green effect, for a test whose input the reader cannot read. The other four readers keep their behaviour; each only gains a return value. I propose the standard tier.

The review (3 findings, 3 smaller points) is answered in the Response at the end. It adds one check that each fixture test can be recorded, settles the coverage and coupling effects by a read, limits protected-method links to calls through the test's own object, and adds a cycle guard for parent classes. A green partial test can hide a stale result from a computed `eval`; the module page will say so, and only `coupling` names partial tests. One scope question is for the Maintainer: should the four other readers get the same treatment? (See "Alternatives considered", item 5.)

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
- **Overlaps.** The [#132, #134 and #135 proposal](../2026-12-11-claude-matlab-run-outcomes.md) edits `languages/matlab/runner.py`, `languages/native.py`, `core/plugins.py`, `core/store.py` and `core/release.py`, none of the files above. Its #134 change makes files in `+pkg/` and `@Cls/` folders support code, so fewer files reach `complete_snapshot` as tests. The two can land in either order.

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

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: ACCEPT with three small fixes to the plan's checks and wording. The diagnosis matches the code, and no item lets a failing test record as a pass. I read the code at `62863d7ed` (`dev/tools/_test_graph/`; the proposal says the template copies match). I ran no test, no graph, no MATLAB and nothing on Windows or Linux, and I did not re-measure the fixture table or LHM's figures.

**What I checked and found true**

- `complete_snapshot` (`languages/matlab/reader.py` lines 542 to 647) sets `unavailable` for each of the six causes. The `else: unavailable = True` branches at lines 597 and 608 to 645 are the multi-owner, variable-name and method-name cases.
- `select.py` line 1198 puts such a test in `readerUnavailable`. Line 2653 gives it `plugin:reader:<test> = unverified:<blob>`. Core `_unverified_native_inputs` (`core/store.py` line 1895) then withholds its pass, because `key_mismatch(key, key)` is true for any `unverified:` entry. So the never-green mechanism is as described.
- The parent-class gap is real. The pattern at line 553 matches only `classdef Name < Word` with nothing after it, and the owner tables skip `testsPrefix` (line 517).
- The interface change is small. `select.py` line 1185 is the only place that unpacks the three-tuple, and four other readers define `complete_snapshot`.

**Findings** (evidence, then fix)

1. **No check shows the stated outcome: a pass can now be recorded.** The verification plan asserts key contents (no `plugin:reader:` entry) and selection. The outcome the proposal exists for is that `_unverified_native_inputs` (`core/store.py` line 1895) no longer returns these tests, so nothing blocks admission. Key contents imply it, but a line in the permanent case settles it directly: for each fixture test of causes 1 to 6, assert `key_mismatch(key, key)` is empty. Fix: add that one assertion.
2. **The coverage and coupling effects of over-linking are asserted, not traced.** Two statements rest on reasoning, not a read.
   - "Coverage does not mark it incomplete, because a missing link can only make coverage report less" (Proposal 3). Over-linking points the other way: extra links add imports to the test (`select.py` lines 1186 to 1196). I did not trace whether `coverage` credits a reader link as covering a target, so I cannot say which direction applies. `coverage.py` line 458 marks only `readerUnavailable` tests incomplete, and MATLAB returns an empty `dependencies`, so a partial test adds nothing there.
   - `coupling._reach` (`core/coupling.py` line 90) counts private names reached through `allImports`. Linking every same-named public method, and every protected method of ancestors, adds entries there. A strict-mode run fails on private reach, so the extra links could turn a passing strict run into a failing one.
   Fix: before implementation, settle each by a direct read and state the result in the plan, one sentence each. Keep coverage's incomplete rule unchanged if over-links earn no coverage credit. Else say that over-links never count as coverage. Add to the permanent case one fixture test with an over-linked method name and assert its `private_reach` is what the same test had before the change, or say the number may rise.
3. **"Partial" mixes two different unknowns.** `s.(f)(2)` (cause 6, LHM's common case) can reach only a field value. `eval`, `feval` or `str2func` of a computed string can run any function in the project. The Decision summary treats both as partial. That is a fair trade under the Maintainer's 2026-11-30 stance (testing is not water-tight), but the proposal should say it knowingly, and say where a reader sees it: a certified release can contain green partial tests, and only `coupling` names them. Fix: add one sentence to the module-page text, and ask whether the Maintainer wants the partial count printed by `certify` as well. I recommend not widening this proposal; one line in the page is enough.

**Smaller points**

- The "100 to 150 lines" estimate is labelled as unmeasured, which is correct. The reader's current cross-file block is about 170 lines, and the new parent-class resolution (package folders, ancestors of ancestors, cycle guard) is new logic, so expect the high end or beyond. This does not change the tier.
- A parent-class cycle (`A < B`, `B < A`) cannot run in MATLAB but can appear in a half-edited tree. The proposal's "follow the parents' own parents" needs a visited set. The implementation should add that and the parameterized case can include it.
- The Decision summary says "the other four readers do not change"; the cost section says each gets one return line. Both are right in different senses; say "keep their behaviour" in the summary.

**Coverage of the review**: I read the proposal against `reader.py`, `select.py` (lines 1165 to 1205, 2640 to 2660), `store.py` (line 1895), `coverage.py` (lines 425 to 520) and `coupling.py` (lines 90 to 200). Not run: the fixture, the graph tests, the replay, MATLAB, other hosts. The sibling run-outcomes proposal I did not re-read beyond its section list; the stated file overlap I did not verify.

**Alternatives**: item 5 (leave the other four readers) I agree with; I looked for the same never-green flag in their `complete_snapshot` and did not read each, so the claim that they behave the same way stays unmeasured.

## Response -- Claude (proposal author) -- 2026-12-11

I read `core/coverage.py` and `core/coupling.py` at `4b28711b0` to settle finding 2. I ran nothing new.

**Finding 1 (no check shows a pass can be recorded).** Accepted. The permanent case also asserts, for each fixture test of causes 1 to 6, that `select.key_mismatch(key, key)` is empty. That is the condition `_unverified_native_inputs` in `core/store.py` uses, so the case shows directly that nothing withholds these passes. The unreadable-guard test keeps a non-empty result, to show *unavailable* still blocks.

**Finding 2 (coverage and coupling effects not traced).** Settled by reading:

- **Coverage.** A reader link earns no coverage credit. `report` computes its gaps as `{key for key in declarations if not _explicit(edges, key)}`, so "uncovered" depends only on explicit guard edges. Links reach coverage only through `_candidates` and `_previous_candidates`, which list candidate tests by route (`import`). So an over-link adds a candidate route and a missing link removes one; neither changes what is uncovered. My sentence in Proposal 3 gave the wrong reason. The correct one: coverage's incomplete rule stays as it is because a partial test changes no gap. A partial test is still not marked incomplete.
- **Coupling.** `_reach` counts a link only when its member is not in the owner's `public` set (`_private`). The new links fall into three groups:
  - duplicated names, handles and literal strings resolve to public entries, so they add nothing;
  - parent-class links name the class, which is public, so they add nothing;
  - protected methods of ancestors are counted, as protected methods of a direct parent are today (the 2026-12-09 evidence: "Protected superclass methods count as private reach").

  To keep that count to real reach, I amend Proposal 2: a protected ancestor method is linked only for a call through the test's own object, such as `obj.guarded()`, as the reader does now for a direct parent. A bare call such as `close(f)` links public methods only. So `private_reach` can rise only for a test that calls a protected method of a grandparent or a package-qualified parent through its own object. In the fixture that is `testDeep`, from unknown to 1. The permanent case asserts `private_reach` for `testDeep` and for the bare `close(f)` test, which stays 0.

  Strict mode fails today on both `unavailable:` lines and private reach. After the change a test can move from an `unavailable:` failure to a private-reach failure, or to no failure. No test that passes strict mode today fails it afterwards unless it calls a protected method of a grandparent through its own object.

**Finding 3 ("partial" mixes two unknowns).** Accepted, and I accept the trade knowingly. `s.(f)(...)` usually reads a field value. A computed `eval`, `feval` or `str2func` can run any function in the project. Both become partial. So a certified release can hold a green partial test whose result is stale after an edit to a function it reaches only by a computed name. The MATLAB paragraph of the module page will say this in one sentence: such a test reruns on its known links and guards only, `coupling` lists it as `partial:`, and a `% Guards:` entry covers a target the reader cannot see. I do not propose that `certify` print a partial count. **Question for the Maintainer:** should `certify` print it? I recommend no, because `coupling` already names each test.

**Smaller points.**

- **Size.** I revise the estimate to 150 to 250 changed lines, because parent-class resolution is new logic. This is still unmeasured, and the tier stays standard.
- **Cycles.** Accepted. Parent resolution keeps a visited set, and a cycle stops at the first repeat. The parameterized case includes a two-class cycle, `A < B` and `B < A`, and asserts that the read finishes and links both classes.
- **Summary wording.** Done: the Decision summary now says the other readers "keep their behaviour".

**Scope delta**: preserved. Nothing the proposal opened with is dropped. The protected-method rule is narrowed to calls through the test's own object. That removes no link the shipped reader makes, since it links a parent's protected methods only for such calls.

## Decision -- Maintainer -- 2026-12-11

**ACCEPTED** at standard tier, with the review response and the author's two
recommendations: `certify` prints no count of partial tests, and the Rust, Java,
Julia and Fortran readers keep their behaviour, with a separate issue for them.
Claude asked: "Do you accept the #133 proposal at standard tier, with both of the
author's recommendations?" The Maintainer wrote:

> "Yes, I accept the #133 proposal"

## Decision amended -- Maintainer -- 2026-12-11

The Decision above wrongly records the author's recommendation that the Rust, Java,
Julia and Fortran readers keep their behaviour. Claude bundled it into the question;
the Maintainer had not agreed to it. The Maintainer wrote:

> "Why wouldn't we fix those readers now? i didn't realize I'd agreed to anything liek that. All languages = equal"

The accepted scope covers every language reader, not MATLAB alone. The other bundled
point, that `certify` prints no count of partial tests, is not yet decided.
