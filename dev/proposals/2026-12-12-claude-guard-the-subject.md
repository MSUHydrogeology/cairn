# Guard only what each test checks

**Author**: Claude Opus 5.5
**Status**: awaiting-review
**Tier**: standard (proposed)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Change the guard rule so a test guards only the thing whose promise it checks, not everything it passes through. Allow a whole-file guard on just two grounds, each tied to a cited assertion line. Then remove every whole-file and folder guard that meets neither. The expected result is that a plan's changes select about ten test files or fewer.

Proposed paths: `dev/rules/testing.md`, the `Guards:` lists in `tests/`, the reason check in `dev/tools/_test_graph/` and its shipped twin, `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12: "This round was about cutting, it should not have added a single whole file guard." And: "I want the narrowest possible justification for whole file guards to be established. Then I want every single whole file guard that doesn't one of these criteria to be eliminated." And: "Individual plans should basically never select more than 10 test files, but like every single one does. Some do 50 or more."

The step 13 audit ([plan](../plans/archive/2026-12-11-test-selection-audit.md)) set out to narrow guards. It removed 52 whole-file guards and added 135, and the median edit still selects four test files. Today 167 test files carry 850 whole-file guard lines, 605 of them on Python files (my count at `ed7858d1d`). The most-guarded files are shared helpers: `templates/skills/_lib/git_read.py` (26 tests), `templates/skills/_lib/session.py` (23) and `install/scaffold.py` (21).

There are two causes.

1. **The rule defines a guard as anything that could change the result.** `dev/rules/testing.md` says a guard "names what, if edited, could change the test's result". Every file and function a test passes through could change its result. So the rule asks for wide guards. Function guards follow the same pattern: 56 tests guard `install._scaffold.cli.main`, the installer's entry point.
2. **Any reason passes.** The rule requires a reason for each whole-file guard but sets no test for one. About 330 of the 829 reason entries say only that the test runs, loads, imports or exercises the file, which is true of every dependency. Some others cite facts unrelated to the test's outcome. One reason says `runner.py`'s bytes feed the graph's cache stamp, but the test recomputes that stamp, and it calls only four of the file's functions.

## Proposal

**1. Guard the subject.** Replace the first rule sentence with: "A guard names the subject of the test: the function, or for a non-code file the file, whose promise the test's assertions check. Do not guard code the test only passes through; that code's own tests guard it, and release certification runs every test." Most tests have one or two subjects.

**2. Two grounds for a whole-file or folder guard.** A whole-file guard is allowed only when:
- **Content:** the file is not code (Markdown, YAML, JSON, text, a template), and a test assertion checks its text; or
- **Bytes:** a test assertion compares the file's exact bytes or hash, such as a twin comparison or a lock-row check.

The reason names the ground and the assertion's line, in the form `<path> — content: line <n>` or `<path> — bytes: line <n>`. Nothing else is a reason. That includes: the test runs, imports, loads, launches or exercises the file; most of the file is reached; the file feeds a cache key; the test is protected. A folder guard needs the same ground for every file in the folder.

**3. A check that reads the ground.** The existing check that a whole-file reason exists also checks that the reason names `content` or `bytes` and a line number in the same test file. A reviewer reads each cited line once. This turns "any explanation" into two words someone can verify.

**4. One pass over the existing guards, by one implementer.**
- A whole-file or folder guard that meets a ground stays, with its reason rewritten in the new form.
- Any other whole-file or folder guard is replaced by function guards on the test's subject, or removed if the subject is already guarded.
- Function guards on code the test only passes through are removed in the same pass. An example is `cli.main` on a test whose assertions check a refusal deeper in the installer.
- This pass adds no guard on a file the test did not already guard. A test found to lack a guard on its subject is listed in the plan, not fixed.
- No assertion, fixture or test body changes.

**5. Protected tests follow the same rule.** The protected-surfaces rule keeps these tests; it does not need broad guards. Because cutting a guard on a protected test needs a Security Review, those edits form one batch that gets the one Security Review.

## Rationale

The guard tells the graph when a result may be stale. A guard on the subject answers whether the promise this test checks still holds. Guards on the path answer whether anything this test touches changed. That second question has a large answer for any end-to-end test, and it is why one edit to `git_read.py` reruns 26 files. The step 11 split already moved whole-product checks to release certification, which runs everything. Narrow development selection now has that backstop.

## Alternatives considered

- **A tighter reason rule alone.** The step 13 audit had a reason rule and a "most of the file" test, and guards grew. Without changing what a guard is, function guards on shared entry points (56 on `cli.main`) keep selections large.
- **A hard cap on selected files.** A cap becomes a target. It invites removing guards from the wrong tests to fit a number. The ten-file figure is the expected outcome and the measure, not a gate.
- **Rewriting tests into unit tests.** This is out of scope here. The pass changes guards only.

## Documentation / doctrine surface

`dev/rules/testing.md` > "Link the check to what it guards" (rule change). The shipped testing module page, if it repeats the sentence, changes with it. No `AGENTS.md` change.

## Evidence / verification plan

- Before and after: the step 13 comparison of 521 one-file edits, which starts no tests. Report the median, the count over ten and the 15 largest selections. Also report the whole-file, folder and function guard counts.
- The changed reason check runs once in its own test file.
- After this lands, each archived plan's "Test files run" column shows the per-plan count.
- No graph refresh of the edited test files is needed beyond what the plan's own changes select. Guard edits do not change what a test checks.

## Signals the change is wrong

- A release certification run turns red on a test that a development selection skipped, where a guard on that test's subject would have selected it. That means the subject was named wrong for that test; fix that test's guard.
- After the pass, many one-file edits still select more than ten test files. That means the subjects are still too broad, or the tests are end-to-end checks that belong in the release set.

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
