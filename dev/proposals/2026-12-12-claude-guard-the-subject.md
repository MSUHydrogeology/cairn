# Rerun a test for its own subject; follow everything else through promises

**Author**: Claude Opus 5.5
**Status**: awaiting-review
**Tier**: standard (proposed), with one Security Review of the protected-test batch if the Maintainer authorizes it
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Revised**: 2026-12-12, after the Maintainer's direction below. The review and Response at the end read the first version; this version needs a fresh review.
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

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
