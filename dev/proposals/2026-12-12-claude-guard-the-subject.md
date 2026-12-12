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
