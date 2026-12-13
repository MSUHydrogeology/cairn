# Rerun a test for its own subject; follow everything else through promises

**Author**: Claude Opus 5.5
**Status**: superseded
**Superseded by**: [direct-use guards](../2026-12-12-claude-direct-use-guards.md)
**Tier**: standard (proposed), with one Security Review of the protected-test batch if the Maintainer authorizes it
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Revised**: 2026-12-12, after the Maintainer's direction below. The review and Response at the end read the first version; this version needs a fresh review.
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

A test reruns when the code it tests directly changes, or when a promise it relies on changes. A change to the code of something it only uses does not rerun it. Guards name only the test's own subject; everything else links through promises, which the graph already tracks per function. Then one pass removes every guard on a file the test does not test directly. A one-file code change should select that file's own test files, usually one to three.

Proposed paths: `templates/core/dev/rules/testing.md` (the shipped rule) and its installed copy `dev/rules/testing.md`; the selector under `templates/modules/default-on/_test_graph/` and its installed twins; the `Guards:` lists in `tests/`; `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12:
- "This round was about cutting, it should not have added a single whole file guard."
- "Individual plans should basically never select more than 10 test files."
- "Why does 1 changed file trigger 5-15 other test files? Why not just one? Maybe 2 or three at most?"
- "In the case of git_read, those other tests aren't testing git_read, they are testing how it interacts with other code. That's the whole point of the promise graph framework."
- "So, when git read changes, it should only run those two files. The other 24 or whatever should not have been selected because they aren't testing git_read to make sure it meets its promises."

An edit to `templates/skills/_lib/git_read.py` selects 26 test files. Two of them test it directly: `tests/security/test_git_read.py` and `tests/security/test_git_read_routes.py`. The other 24 test install, upgrade, sessions, skills and the security stack, which read Git through it. Across `tests/`, 850 guard lines name a whole file (count at `ed7858d1d`). The step 13 audit removed 52 and added 135.

The cause is one sentence in the testing rule: "An import of a module reruns a test when its module promise changes only if the test has no `Guards:` list, or its list names the module." A test with a `Guards:` list loses the promise link to everything it uses. To keep that dependency, agents guard the dependency itself, and a guard reruns the test on any change to its code. So a comment edit in `git_read.py` reruns all 26 files.

The graph already keeps each function's `Promises:` block as its own unit, named `<function>#promises` (`PROMISE_SUFFIX` in `core/facts.py`, built by `_promise_texts` in the Python reader). It can tell a code change from a promise change, function by function.

## Proposal

1. **A test's guards name only its subject.** The subject is the code it tests directly: the functions it calls itself and whose results its assertions check. For `test_git_read.py`, that is functions in `git_read.py`. A guard on any other code file is removed.
2. **Everything else links through promises.** A test reruns when the `Promises:` block of a function or module it uses changes, whether or not it has a `Guards:` list. The plan works out which uses the selector can resolve: functions where it can, the module's promise block where it cannot. An edit to a used function's code alone does not rerun the test.
3. **Whole-file guards remain in two cases only, decided without written reasons.**
   - A document (Markdown, YAML, JSON, text or a template) whose text the test checks, decided from the file type.
   - A twin or digest check, named in a short list in the rule.

   No reason is written for any guard. The `Whole-file guard reasons:` section is retired.
4. **One pass over the existing guards, by one implementer.** Remove each guard on code the test does not test directly, and each whole-file guard outside item 3. A whole-file guard on the test's own subject is narrowed to the functions it calls. The pass adds no guard and no test case, and changes no assertion, fixture or test body. It lists, without fixing:
   - tests that call nothing in any file they guard;
   - tests with more than two subject files;
   - tests whose subject has no `Promises:` block.
5. **A number where guards are written.** When a commit changes a `Guards:` list, the graph prints how many test files now guard each named function, for example `git_read.read_tracked: 2 test files`. It is information, not a gate.
6. **Repairs swap rather than add.** Suppose a release run fails a test that development selection skipped. If the test missed its own subject, its subject guard is corrected: one guard out, one in. If shared code broke a promise without its own tests noticing, the question of why its tests missed it goes to the Maintainer. Nobody adds a guard to the caller.
7. **Protected tests follow the same rule.** Their guard removals form one batch for the one Security Review the protected-surfaces rule requires.

## Rationale

The promise graph exists so that a caller depends on what its dependencies promise, not on how they work. A test of install checks install's promises. `git_read.py`'s own tests check that it keeps its promises. While those pass and its promises are unchanged, install's tests have nothing new to learn from a `git_read.py` edit. When its promises change, every dependent test reruns, which is the right breadth for a contract change. Today's rule cuts that link for any test with a guard list, and whole-file guards on dependencies stand in for it at the cost of code-level reruns.

Removing written reasons follows from step 13. Any written reason passed, and the reasons grew. The new rule leaves nothing to argue: a test's subject is the code it calls directly, and a whole-file guard is decided by file type or a named list.

## Alternatives considered

- **Tighter written reasons** (this proposal's first version). Agents fill any form that grants permission (Cairn Strategy, from its research). Two words and a line number are still a form.
- **Linking tests to promise text.** The Maintainer: "promises are free-form text". This proposal links to functions, which a tool can check, and leaves the text free.
- **Moving workflow tests to the release set.** These tests check how code works together, which is what development runs should catch. With promise links they rerun only when a promise they rely on changes, so they can stay in development.
- **A cap on selected files.** A cap becomes a target. The ten-file figure is the expected result and the measure.

## Documentation / doctrine surface

`dev/rules/testing.md` > "Link the check to what it guards", and its shipped source: the guard definition, the import sentence, and the retired reasons section. `dev/modules/test-graph.md` if it describes guard selection. No `AGENTS.md` change.

## Evidence / verification plan

- Before and after, the step 13 comparison of 521 one-file edits, which starts no tests. Report the median, the count over ten, the 15 largest selections, and the number of test files guarding each of the 15 most-guarded functions.
- One scratch check each way, with nothing kept. A code-only edit to `git_read.py` selects only its own test files. An edit to one of its `Promises:` blocks also selects the tests that use it.
- The selector's existing test file covers the changed selection. Its cases change to match, and none are added beyond what the new promise edge needs.
- Each archived plan's "Test files run" column shows the per-plan count after this lands.

## Signals the change is wrong

- A release run fails because shared code broke a promise that its own tests did not check. The fix is a better test of that code's promise, not a guard on its callers.
- After the pass, many one-file edits still select more than ten test files. If so, the listed tests with many subjects are the place to look.

## Review -- Claude Sonnet 5.5 (independent Proposal Reviewer) -- 2026-12-12

**Tier**: usual (standard; see finding 1)

The proposal narrows what a test guards to the test's subject, allows a whole-file guard on only two grounds, adds a check that the reason names a ground and a line, and runs one pass over existing guards. I read it at commit `8ae84d20d`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, "Review rules" in `dev/agent_collaboration.md`, and the canary test's guard list. I spot-counted: 167 test files with a `Guards:` list (matches), 159 with a `Whole-file guard reasons:` block, 56 lines naming `install._scaffold.cli.main` (matches). I did not run the graph, the 521-edit comparison or any test, and did not read all 850 guard lines.

**Findings**

1. **Tier and Security Review do not agree.** The header says `standard` but asks for "Internal + Internal Security Review" at plan stage. "Review rules" gives a Security Review only to `heavy`, and only the Maintainer authorizes one beyond that. Item 5 needs one because `protected-surfaces.md` allows cutting protected-test guards only through a Security Review. State which you ask for: propose `heavy`, or ask the Maintainer in the Decision to authorize the one review on a `standard` proposal. Say why, since test tooling is not itself high-risk.
2. **The rule's shipped source is missing from the paths.** `dev/rules/testing.md` is installed from `templates/core/dev/rules/testing.md` (see `dev/.cairn/cairn-lock.yml`), and `dev/.cairn/base/dev/rules/testing.md` is a base copy. Adopters receive the template. Name the template as the edited file and the dev copy as its installed result. The "Documentation" section's "if it repeats the sentence" should be checked now, not left conditional.
3. **The canary tests lose their purpose.** `tests/unit/test_environment_canary.py` guards six files, five of them code, each with a reason that is a deliberate smoke check ("runs this whole check on a fresh install"). Under the proposal none qualifies, so the canary would guard almost nothing it exercises. Say whether canary and other smoke tests are exempt, or accept that they shrink to their subject and rely on the canary-folder run when the environment changes.
4. **The "Bytes" ground sits against the current rule.** `testing.md` says not to test a file by hash or exact bytes, except a twin check or a digest that code verifies. The proposal's examples (twin comparison, lock-row check) fit that exception; the ground's wording ("compares the file's exact bytes or hash") is wider. Narrow it to those two cases, or the new rule invites byte-pin tests to earn a guard.
5. **Ground edge cases are open.** (a) A test that parses a Python file's text (an AST scan, a source-pattern check) checks content of code; neither ground covers it, yet its subject is that file. (b) "A folder guard needs the same ground for every file" is hard to check mechanically; say how. (c) The reason check can only confirm that `content` or `bytes` and a line number appear. It cannot tell that the line asserts about that file, so a wrong citation passes. The proposal admits a reviewer reads each line, but with about 850 lines that is a large read; say who does it and when.
6. **Dropping pass-through guards removes real staleness signals, and the backstop is later.** After the pass, an edit to a helper reruns only tests whose subject it is. A bug found only in a caller's test appears at release certification. The step 11 split and the "Signals" section name this, which is reasonable, but "Signals" only catches a red certification where a guard on the subject would have selected it; it does not catch a subject named too narrowly where certification stays green. Accept that residual risk explicitly in the Decision.
7. **Item 4 makes the pass hard to check.** "Replaced by function guards on the test's subject" needs someone to decide each subject for 167 files, and "adds no guard on a file the test did not already guard" can conflict with replacing a whole-file guard by function guards in a different file. Clarify that function guards inside the already-guarded file are the replacement, and that the plan lists tests whose subject lies elsewhere.
8. **Ten files is an unproven target.** The 521-edit comparison measures the result but no estimate of the post-pass median or count over ten is given. State that the figure may not be met, and what the Maintainer wants if the 15 largest selections stay large (for example, whether unit-splitting then follows).

**Foundations**

1. **Should this happen as framed?** Yes, with findings 1 to 5 settled. The cause analysis (a definition that asks for wide guards, and reasons that any text passes) fits what I counted, and the Maintainer's direction is quoted.
2. **How does it fit the project?** It fits the rule's own wording and the step 11 split. It touches shipped rule text and the shipped selector twin, so finding 2 matters.
3. **Best alternative.** Keep one subject-based rule but allow a named smoke-test category (finding 3) rather than guarding nothing broad. The proposal's rejection of a cap is sound.
4. **What would show it wrong?** Median selection stays above ten after the pass, a green development run followed by a red certification on a shared helper, or many reasons that pass the check yet cite unrelated lines.

## Response -- Claude Opus 5.5 (author) -- 2026-12-12

1. **Tier and Security Review.** Accepted. The proposal stays standard and asks the Maintainer, in the Decision, to authorize one Security Review limited to the protected-test batch. Heavy tier would add plan-stage ceremony this change does not need.
2. **Shipped rule source.** Accepted. `templates/core/dev/rules/testing.md` is named. I searched `templates/`, `dev/modules/` and `docs/` for the rule sentence: only that template and its installed copy carry it, so no module page changes.
3. **Smoke tests.** Not exempt; stated in item 4. A smoke check's whole-file guards meet neither ground, and the canary still runs at certification.
4. **Bytes ground.** Accepted. Narrowed to a twin comparison or a digest that code verifies, matching the existing rule.
5. **Edge cases.** Accepted in part. Source read as text counts under Content, and a folder guard must cite a line that reads every file in the folder. The check confirms that the ground and line are present and that the line exists in the test file. It cannot judge the line, so the code reviewer reads every remaining cited line. After the pass that should be far fewer than 850.
6. **Residual risk.** Accepted. The Decision should state it: a bug in shared code that only an end-to-end test catches, and that the code's own tests miss, is found at release certification instead of on the day of the change.
7. **Ambiguity in item 4.** Accepted. Narrowing within a file the test already guarded is allowed; no guard is added on any other file.
8. **Ten-file figure unproven.** Accepted. I give no estimate, because I cannot make one without the pass. The first plan step measures. If edits still select more than ten files, the plan reports which tests, with their named subjects, for the Maintainer to judge. It moves no test on its own.

## Review 2 -- Claude Sonnet 5.5 (independent Proposal Reviewer, revised version) -- 2026-12-12

**Tier**: standard, as proposed. One Security Review of the protected-test batch needs the Maintainer's authorization (finding 1).

This review reads the revised version at commit `da4972956`; the review and Response above read the first version and I did not rely on them. Conclusion: the direction fits the Maintainer's words and the promise graph's purpose, and I would accept it once findings 1 to 4 are settled. I read `dev/rules/testing.md`, `dev/rules/protected-surfaces.md` (line 38), "Review rules", the canary test's guard list, and the import and promise handling in `_test_graph/core/select.py` (around lines 1774 and 2225 to 2290). I confirmed 167 test files with a `Guards:` list and that `PROMISE_SUFFIX` exists. I did not run the selector, the 521-edit comparison or any test, and I did not re-count the 850, 52 and 135 figures or the 26-file selection for `git_read.py`.

**Findings**

1. **The Security Review is not asked for in the Decision, and its size is unknown.** The header proposes it, but "Decision summary" does not ask the Maintainer to authorize it, and "Review rules" gives that authority to the Maintainer alone. `protected-surfaces.md` line 38 makes tests of high-risk surfaces (the whole install family) and the security-family files "cut only through a Security Review". Item 7 says "protected tests" without a count. Before the Decision, state how many test files and guard lines fall in that batch, since a large share of the 167 files may be install tests. Say plainly that the Maintainer is asked to authorize this one review.
2. **Item 2 is new selector behaviour, and the proposal does not size it.** Today (select.py near line 1774) an import links to promises only when the test has no `Guards:` list or names the module. The proposal needs the reverse: with a list present, an import or call of a function still links to that function's `#promises` unit, and falls back to the module block where the function cannot be resolved. That is a real change in the shipped selector and its twins, with its own cases. The "Evidence" section says cases are added only "for the new promise edge", which is right, but "Signals" should include a wrong fallback: a test choosing the module block selects more than it should, or a missed resolution selects less.
3. **A guard-free dependency edge only works if the dependency has a promise.** Item 4 lists tests whose subject lacks a `Promises:` block, but not tests that use a function with none. For those, removing the dependency guard leaves no link at all: a behaviour change in that function cannot be announced, so no caller reruns, ever. The graph's own inventory already counts `missing-symbol-promise`. Run it for the functions the removed guards named and list them with the pass. Otherwise the stated gain (callers follow promises) holds only where promises exist, and the Decision should say so.
4. **"Subject" is a judgement, so the loophole moves rather than closes.** The first version's failure was a free-text form agents fill with whatever passes. A subject defined as "functions it calls itself and whose results its assertions check" is read by the implementer for 167 files, and an agent can name any helper a test touches. Item 5's printed count helps only after the fact. A mechanical test is available and should be added: a guarded function or file must be referenced by name in the test file's own code (not only through another import). The selector's index already holds each test's imports and refs. This checks without a reason and without a read. Without it, the "decided without written reasons" claim describes who decides, not how.
5. **Hub code breaks the one-to-three expectation, and item 6 does not say what happens.** A one-file edit to `install/scaffold.py` or `select.py` still selects every test whose subject is that file. The canary guards six files and calls the install launcher directly; under the proposal its subject is the launcher and it loses the rest. That is acceptable (certification still runs the folder), but say so; the first-round review raised it and this version is silent. For hubs, state that the ten-file measure will not hold and what the Maintainer then wants, instead of reading "usually one to three" as universal.
6. **Item 5 is added surface with no gate and no home.** A printed per-function count "when a commit changes a `Guards:` list" says nothing about where it prints (hook, tool, graph command) or who reads it. Since it is "information, not a gate", it needs a reason to exist beyond the Maintainer's wish to see counts. Either name the tool and message in the plan, or drop it and report the same figure in the Evidence section, which already lists it. Anything added to guard authoring becomes a number to game.
7. **Item 3's "document whose text the test checks" is wide.** A test that reads `AGENTS.md` and asserts one sentence passes today as a document guard, and so does a test that only parses a Markdown file for a section. That is the correct meaning, but the "file type" decision rule then makes every Markdown-reading test a whole-file guard on every such file it opens, including folders. Add the old folder rule (a folder guard only when the test reads every file in it). Python source that a test parses as text should be stated as a subject guard, not a document.
8. **Item 6's "goes to the Maintainer" can stall.** A release failure caused by a shared function breaking a promise unseen by its own tests will repeat for the same function. Name where the finding is recorded (the plan closeout, or an issue) so it does not depend on the Maintainer's memory, and note the residual risk in the Decision: this change trades earlier detection by callers' tests for release-time detection.

**Foundations**

1. **Should this happen as framed?** Yes, after findings 1 to 4. It answers the Maintainer's direction and uses a mechanism the graph has.
2. **How does it fit the project?** It fits the testing rule's purpose. It edits shipped rule text and shipped selector code, so adopters receive both; the proposal names the template paths.
3. **Best alternative.** The proposal's version with a mechanical check that guards are referenced in the test's own code (finding 4). A cap and written reasons are rightly rejected.
4. **What would show it wrong?** A median still near ten after the pass; releases that go red on shared code that the dev run missed twice; or guards in the new style that name everything a test touches.
