# Plan: Partial reader answers in the core, and MATLAB links every known target (#133, plan 1 of 5)

<!-- claim-check-allow: tests/+lhmtest/TestCase.m, tests/+lhmtest/ -->

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-matlab-reader-reach.md](../../proposals/archive/2026-12-11-claude-matlab-reader-reach.md) (#133), accepted at standard tier, widened by the Maintainer to every language reader and split into a series of plans
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (shipped Python templates); `dev/agent_collaboration.md` > "Review rules" (test tooling is not a high-risk surface), "Verification" and "Cairn Plain Language"

## Build summary

The core accepts a "partial" answer from a language reader, so a test with an unsettled reference can still be green, and the MATLAB reader links every owner it can name instead of giving up.

Terms. An *owner* is a file that defines a name a test calls. A reader's answer for a test is *unavailable* when it could not read an input: the graph then never accepts that test's saved pass. It is *partial* when it linked what the source settles and some references stay unsettled, such as `s.(f)(2)`: the pass counts, and `coupling` says the reach is unknown. To *over-link* is to link every owner a name could mean.

**The series.** This plan is 1 of 5. It changes the shared interface and the MATLAB reader. Plans 2 to 5 apply the same three rules to the Rust, Java, Julia and Fortran readers, one reader each: unavailable only for an input the reader cannot read; over-link a known set; partial for what the source cannot settle. Each reader's plan sorts its own cases, for example Rust's `Thing::new` and `#[cfg]`, Java's same-name types in two packages, Julia's module-qualified chains and Fortran's local names that shadow a module member. Plans 2 to 5 start after this plan's interface commit lands.

## What exists

Read at `d0fa21631`; each `templates/modules/default-on/_test_graph/` file below matches its `dev/tools/_test_graph/` twin (`cmp`).

- `languages/matlab/reader.py` `complete_snapshot` (lines 482 to 648) sets `unavailable` for all six causes in the proposal's table. Its owner tables include Python modules and local functions, skip the tests root, and read a parent class only in the form `classdef T < Base`.
- `core/select.py` `build_index` (line 1185) is the only caller that unpacks the three-part answer. `result_keys` (line 2653) gives each unavailable test an `unverified:` entry.
- `core/coupling.py` `scan` (lines 160 to 162) lists `unavailable:<path>` and reports no reach.
- `core/coverage.py` line 458 marks unavailable tests incomplete. A reader link earns no coverage credit (proposal Response, finding 2).
- The other four readers return the three-part answer in six places: Rust once, Java once, Fortran twice, Julia twice.

**Measured: a link selects only through a promise edit.** I ran two probes in the session scratchpad with the miniforge base Python 3.12.9 and the MATLAB reader test file's helpers. For product code, a body edit selects only tests that guard the file or definition explicitly. A link adds the test to the guards of the linked definition's *promise*. A promise edit to a linked function `later.m` selected the test; a body edit did not. Two more results:

- **A method link selects nothing.** A link to `Base.open` resolves to no definition, so `_guards` never finds the test. A promise edit to `Base.open` selected no test that called `obj.open()`. Today these links feed `coupling` only.
- **`_guards` keeps a test for a method only if the test spells the method name.** A parent's setup method is never spelled, so even a class link would not select it.

So "an edit to each target selects it" in the proposal's evidence plan means a promise edit for product code. For a support file under the tests root, `select_tests` sends every definition edit through `_definition_guards`, so a body edit selects too.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `matlab.reader.complete_snapshot` | Extended. Promises: link every MATLAB owner a call, handle or literal string names; link each parent class whole, following parents' parents; return partial for references the source cannot settle; unavailable only when the test or a guard target cannot be read. |
| `matlab.reader._parents(text, classes, parsed)` | New private. Return the class files of every ancestor named in a `classdef` statement, bare or package-qualified, with a visited set that stops a cycle. |
| `matlab.reader._indirect(text)` | New private. Return the names called by `@name`, `feval('name')` and `str2func('name')`, the code text of a one-literal `eval` or `evalc`, and whether any such call has a computed argument. |
| `select.build_index` | Extended. Promises: unpack `(links, dependencies, unavailable, partial)` and record partial tests in `index['readerPartial']`. |
| `select._guards` | Extended. A test that holds an inheritance link to a class guards every method of that class, without spelling its name. |
| `coupling.scan` | Extended. Promises: a partial test has reach None and the failure line `partial:<path>`. |

No new public name.

## The work

**Commit 1: the interface.** Both copies of:

- `core/facts.py`: the completion answer becomes four parts. Define unavailable and partial as above. Define the inheritance link `('', path, ClassName)`: an empty bound name means the test inherits the class.
- `core/select.py`: `build_index` unpacks four parts and fills `readerPartial`. It keeps empty-bound links out of every lookup by bound name: the test's `imports` map, since Julia's include links already use that key, and `_reaches_name`'s alias map, where several inheritance links would share the key `''`. The other readers of `allImports` key a bound name only to follow attribute chains, which never start with `''`, or match it against the test's promises, which never hold `''`. `_guards` keeps a test for a method when the test holds an inheritance link to the method's class. This is the class-wide guard that `is_special` already gives Python's `__init__`. `result_keys` is unchanged: a partial test gets no `plugin:reader:` entry. Its `Promises:` gains that line.
- `core/coupling.py`: `scan` as planned.
- Rust, Java, Fortran and Julia readers: each of the six return lines gains `False`. Behaviour is unchanged until plans 2 to 5.
- `core/coverage.py`: no change. A partial test changes no gap.

**Commit 2: the MATLAB reader.** Both copies of `languages/matlab/reader.py`, by the proposal's three rules:

1. **Callable owners only.** Owner tables read `.m` files only. They leave out local functions, private methods, and `private/` functions outside the test's own folder. The last changes `testOther` below from unavailable to reach 0.
2. **Over-link known sets.**
   - A name with several owners links each one. A name that is also a variable or the test's own local function is linked anyway.
   - A call that may reach a method gets two links. The first is `(Class, path, Class)` for each class with a public method of that name; it selects through `_guards`, because the test spells the method name. The second, for a call through the test's own object, is the dotted member of each ancestor's protected method, which `coupling` counts.
   - Each ancestor from `_parents` gets an inheritance link. A bare `Base` matches every class file named `Base.m`. `pkg.B` matches files ending `+pkg/B.m`. A parent with no project owner, such as `matlab.unittest.TestCase`, gets no link.
   - `_indirect`'s names count as calls, and its literal code text is scanned with the test's text.
3. **Partial**: a dynamic field call, a computed `eval`/`feval`/`str2func`, a reassigned receiver, a `Static` methods section, and a call to an ancestor's private method.

**Commit 3: documentation and lock.** The MATLAB paragraph of `dev/modules/test-graph.md` and its twin `templates/modules/default-on/test-graph.md`, by exact replacement. It drops "a helper in another file is reached only through a path guard" and "inherited methods are not followed". It states what is linked, over-linked and partial. It also says that a green partial test can be stale after an edit to a function it reaches only by a computed name, that only `coupling` names it, and that a `% Guards:` entry covers such a target. The coupling section defines `partial:`. Lock rows in `dev/.cairn/cairn-lock.yml` are refreshed by script, as `7e0a603b1` did.

Size: 150 to 250 changed lines in one copy of the files, twice that with the twins; not measured. Doctrine surface: none; descriptive and shipped text only. At closeout: `CHANGELOG.md` and the board row.

**Order.** Commit 2's tests-root base class needs #134's support listing from the [run-outcomes proposal](../../proposals/archive/2026-12-11-claude-matlab-run-outcomes.md): until then `tests/+lhmtest/TestCase.m` is listed as a test. That proposal is light tier, so it has no plan; it is implemented from the proposal itself and is ready to implement. Commit 2 does not wait for it: if #134 has not landed, commit 2 leaves out the `testPkg` row, and that row is added in its own commit once #134 lands. The two touch no common file.

## Scope check

This plan carries the proposal as accepted, its Response and the amended Decision. Two scope changes, both from the Maintainer on 2026-12-11:

- Every reader, not MATLAB alone: "Why wouldn't we fix those readers now? i didn't realize I'd agreed to anything liek that. All languages = equal".
- A series of plans: "The proposal doesn't need to be substantially longer does it? It can call for a series of smaller plans."

The probe above sharpens one evidence line: for product code, "an edit selects" is checked as a promise edit. No accepted outcome is dropped.

**Certify count**: `certify` prints a count of partial tests (the Maintainer, below). Commit 1 adds one line to `core/certify.py`'s summary and one assertion.

## Shown working

Permanent, no wording pins:

- `tests/test_test_graph_matlab_reader.py`: one parameterized case through `result_keys` and `select_tests`. Its rows are the proposal's six fixture tests, `testBare < Base`, `testPkg < lhmtest.TestCase` (base under `tests/+lhmtest/`) and an `A < B`, `B < A` cycle.
  - For causes 1 to 6, `key_mismatch(key, key)` is empty.
  - Promise edits select: both `dup.m` copies, `Thing.close`, `later.m` reached by `@later`, `cellfun(@later, ...)`, `feval('later')` and `eval('later()')`, and a linked helper of the cause 6 test. They also select `Base`'s setup method for `testBare`, and both cycle classes.
  - A body edit to the tests-root base's setup method selects `testPkg`.
  - Edits to the Python `PeriodPlan.size` and the other file's local `contains` select no MATLAB test.
  - The cause 6 test also holds `eval(x)` with a computed `x`. Its `key_mismatch` is empty, and a promise edit to a function it reaches only through `x` selects nothing. This pins the accepted trade: a partial pass is accepted and can go stale.
  - One unreadable guard target keeps a non-empty `key_mismatch`.
- `tests/test_test_graph_coupling.py` `test_matlab_subclass_source_access`. Reach becomes 1 for `testDeep` and 0 for `testOther`. A new bare `close(f)` test has reach 0. `testPrivate` and `testShadow` stay None, with `partial:` lines.
- Run `tests/test_test_graph_git_reads.py`'s Rust manifest case unchanged.

Run with `test_graph.py run --files` on those three files, then `select`.

Direct checks, results in the closeout:

- The 2026-12-09 six-commit MATLAB reference replay, before and after, naming every newly selected test; a dropped test is a defect.
- `cmp` on each twin pair, and the prose gates on the two module pages.
- A comment on #133 asking LHM for counts after the release: unavailable, partial and linked tests, and the tests selected by an edit to a duplicated helper, a class with a common method name, and a leaf function. The answer is recorded; it does not hold the release.

Not planned: licensed MATLAB, Windows, Linux, LHM's tree, the other four readers' cases.

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-11

Read at `a8afb5fe9`. I checked the plan's claims against the tree and ran no code. Every twin pair I compared (`select.py`, `coupling.py`, `facts.py`, `matlab/reader.py`) is byte-identical (`cmp`). The line numbers match: `build_index` unpack near 1185, `result_keys` 2651 to 2653, `coupling.scan` 160 to 162, `coverage.py` 458, `complete_snapshot` from 482. The six return lines are real: Rust 346, Java 123, Fortran 260 and 345, Julia 308 and 363. I did not rerun the plan's two selection probes, so "a link selects only through a promise edit" rests on the author's word.

**Foundations**:

1. **What already exists?** The reuse is sound. `is_special` already gives class-wide guards in Python, and the plan reuses the idea through a separate link, not a new reader method. No near-copy found.
2. **Is the arc complete?** Mostly. Consumers of `allImports` at `select.py` 1080, 1226, 1505 and 1567 take every tuple. The plan keeps the empty bound name out of `imports` only, so those four see `''`. I read them and none looks harmed, but the plan does not say so (finding 1). Commit 2 is also blocked on another proposal (finding 2).
3. **Simpler set?** No. One parameterized case plus the coupling test is already few.

**Findings**

1. **Empty bound name in `allImports`.** `_reaches_name` (1567) keys a dict by bound name, so several inheritance links collide on `''`. This is harmless today. Satisfier: add one sentence to commit 1 saying `''` links are skipped wherever a bound name is looked up, and one cycle-fixture row (`A < B`, `B < A`) already covers `_guards`.
2. **Commit 2 waits on #134, which has no plan.** The run-outcomes proposal is accepted, but no plan, owner or date is named. The `testPkg` row cannot go green until `tests/+lhmtest/TestCase.m` stops counting as a test. Satisfier: name the plan that carries #134 in "Order", and state that commit 2's other rows do not wait.
3. **Partial widens what a saved pass can accept.** Before, `eval(x)` made the test unavailable and its pass was never accepted. After, it is accepted and can go stale after an edit to a computed target. That is the accepted Decision. The plan documents it (commit 3), but no check shows it. Satisfier: one row in the permanent case where a partial test stays selected by an edit to its literal targets and `key_mismatch` is empty, so the intent is pinned.
4. **Open question, my recommendation: yes, print the count.** Partial passes are the only silent channel for a stale pass, and one summary line costs little. Wrong if declined: nobody notices the share growing. Satisfier: the Maintainer's answer; if yes, add the line and one assertion in commit 1.
5. **Size claim.** "150 to 250 changed lines, not measured" covers two copies of about eleven files. Satisfier: drop the figure or restate it per copy.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-11

I accept findings 1, 2, 3 and 5; the plan above is revised in place. Finding 4 stays with the Maintainer.

1. **Empty bound name.** Commit 1 now keeps `''` links out of every lookup by bound name: `imports` and `_reaches_name`'s alias map. I read the other readers of `allImports` (lines 1080, 1226 and 1505, and `coupling._reach`). They key a bound name only to follow attribute chains, which never start with `''`, or compare it with the test's promises, so `''` changes nothing there.
2. **Commit 2 and #134.** The run-outcomes proposal is light tier, so no plan will carry #134; it is implemented from the proposal, accepted at `179da5ccd`. "Order" now says commit 2 does not wait: only the `testPkg` row waits for #134, in its own commit.
3. **Partial pins the trade.** The permanent case gains the row: a computed `eval(x)` leaves `key_mismatch` empty, and an edit reached only through `x` selects nothing.
4. **Certify count.** Open for the Maintainer; the reviewer recommends yes. If yes, commit 1 adds the summary line and one assertion. If the answer comes after commit 1, the line goes in its own commit.
5. **Size.** Restated as one copy, doubled by the twins, still unmeasured.

**Status.** No finding removes an accepted outcome or needs a Maintainer decision beyond the open certify question, so the plan moves to ready-to-implement. The "Waiting on Maintainer" line stays until they answer.

## Maintainer addition -- 2026-12-11

Claude asked: "Should `certify` print a count of partial tests?" The Maintainer wrote:

> "Yes, print the partial count"

## Implementation evidence -- Codex -- 2026-12-12

`3bf98a01e` records partial and unavailable answers separately, indexes inherited classes once, and lets both certification forms count the applicable partial files from the result-key pass. The count changes neither the verdict nor the saved key. `1485cbf51` links MATLAB callable owners, inherited classes and literal indirect calls, and preserves known links when a reference is partial. `15c571ff4` updates the two module pages. `09f84233e` finalizes ten installed hashes. All shipped copies match, and installation integrity verified 157 files.

I ran `test_graph.py run -n 4 --files tests/test_test_graph_matlab_reader.py tests/test_test_graph_coupling.py tests/test_test_graph_git_reads.py tests/test_test_graph_port.py` on macOS with Python 3.13.13. All four files are green, with 271 tests passed in 602.01 seconds. The port file covers the added certification assertion. `coverage ff17c2fc1 09f84233e` and `select ff17c2fc1 09f84233e` exited 0.

The six historical MATLAB reference snapshots gave the same full selection lists before and after. Four selected `testBenchmark.m`, `testPublic.m`, `testSteady.m`, `testTransient.m` and `testValidation.m`. Snapshot `a19d3cce1` selected `testPublic.m`, and `3d48da114` selected zero. There were no unverified paths. The disposable reader probe checked that an unreadable test or guard cannot reuse a pass, a readable cross-language guard keeps its key, duplicate ancestor candidates are linked, and computed calls retain their known links. A separate disposable check confirmed that a positive partial count in ordinary certification uses the existing index and leaves its verdict unchanged. I did not run a MATLAB program or test on another host for this reader change.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

A MATLAB test can keep a stale pass after a promise edit to a helper it calls through `eval('later')`. I reviewed `0826be61c`, including `ff17c2fc1..09f84233e`, and read the committed Mac graph and replay evidence. I compared all ten changed installed pairs byte for byte.

**Foundations**

1. The MATLAB helpers reuse the tokenizer and extend `scan.Parsed`. I compared the added helpers and fields with the plan and nearby readers by shared words and read the `code_map.py --planned` and `--recommend` leads. The existing module-name lookup identifies files. The new owner lookup supplies MATLAB package spellings. No suitable existing replacement surfaced.
2. All changed public functions carry `Promises:`. A promise edit to an inherited setup method selects subclass tests even when they never name it. The case under the tests root checks a body edit. The result-key path keeps unreadable tests unverified. The store report supplies the partial count to both certification forms without changing their verdicts.
3. The coupling assertions keep reach unknown for private ancestor calls and reassigned receivers. They cover the new answers for deep inheritance and private functions outside the test's folder. The selection test covers duplicate owners and the accepted stale-pass trade for computed calls.

planned symbols checked: `matlab.reader.complete_snapshot`, `matlab.reader._parents`, `matlab.reader._indirect`, `select.build_index`, `select._guards`, `coupling.scan`. `_calls` handles `@name`, and `_indirect` handles literal and computed arguments.

**Findings**

1. The call scanner in `dev/tools/_test_graph/languages/matlab/reader.py:586` skips a bare name followed by the end-of-line token. In a disposable export on macOS Python 3.13.13, editing the promise in `src/later.m` selected the test with `v = eval('later()')` and changed its key. For `v = eval('later')`, the same edit selected nothing and left the key unchanged. The reader also reported no partial answer for that test. MATLAB allows zero-input calls without parentheses. Link the bare call and use that spelling in the existing `testEval` row to check selection and key mismatch. [MATLAB call syntax](https://www.mathworks.com/matlabcentral/answers/646553-calling-a-function-with-no-arguments#answer_1495456)
2. `dev/tools/_test_graph/core/coverage.py:244` calls three changed functions with existing private names, `_guards`, `_test_import_entities` and `_users`. Route those calls through a public interface, or give the shared functions public names and `Promises:` in both copies.

I relied on the recorded graph run and replay. I ran no MATLAB process or second host.

## Response -- Codex (Implementation) -- 2026-12-12

1. I accept the missed bare name in literal evaluation. The repair keeps the existing token path and uses the current literal evaluation test row for the spelling that was missed.
2. I accept the naming mismatch. The three calls predate this plan, which specifies no new public name. The [per-file reader plan](2026-12-12-per-file-reader-reach.md) now owns renaming the three shared calls as part of its selector and coverage changes. That work stays in v0.11.1.

## Implementation closeout -- Codex -- 2026-12-12

`f39c8ed99` fixes the missing link for a literal zero-input call such as `eval('later')`. A change to the helper's promise selects the test and changes its key. The existing test row guards that outcome. The disposable probe kept the parenthesized form working and reported a computed form as partial. `af234932d` finalizes the installed reader, and installation integrity verified 157 files.

I reran only `test_graph.py run -n 4 --files tests/test_test_graph_matlab_reader.py` on macOS with Python 3.13.13. The file is green, with 37 tests passed in 0.75 seconds. `coverage 09f84233e af234932d` exited 0. The final six MATLAB replay pairs match the baseline, including their unverified lists. I did not run the adopter checkout, a MATLAB program or a second host for this reader plan.

Remaining: Give the three existing shared selector calls public names and promises. Home: [Per-file reader plan](2026-12-12-per-file-reader-reach.md).

Remaining: Apply and verify the same reader outcomes across the other nine languages. Home: [Step 7 of the v0.11.1 board](../../PLANNING.md#v0111) and its five linked plans.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 3 | 195918.4 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 17 | 1117582 | 27.9 s | unknown | none |
| Repair bare literal MATLAB calls | gpt-6.2-sol | high | 11 | 346371.2 | none | unknown | none |
| Commit 2 MATLAB reader | gpt-6.2-sol | high | 64 | 2438062.4 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 76 | 2301027.6 | none | unknown | none |
| implement | gpt-6.2-sol | high | 136 | 4507298.8 | 627.8 s | unknown | none |
| plan review | claude-opus-5-5 | high | 47 | 4175565 | none | unknown | none |
| plan | claude-opus-5-5 | high | 62 | 3437884.8 | none | unknown | none |
| plan review | claude-sonnet-5-5 | medium | 8 | 195776 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 4 | 69228.6 | none | unknown | none |
| plan authoring | claude-opus-5-5 | high | 17 | 1443007 | none | unknown | none |
| plan authoring | claude-sonnet-5-5 | medium | 22 | 615697.3 | none | unknown | none |
| archive | gpt-6.2-sol | high | 5 | 365462.6 | none | unknown | none |

Commits: 17 before the archive commit (changed the plan or name it).
