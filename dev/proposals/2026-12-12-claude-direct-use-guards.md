# Guards name only what a test uses directly

**Author**: Claude Opus 5.5
**Status**: accepted
**Tier**: standard, with one Security Review of the protected-test batch
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Supersedes**: [guard-the-subject](archive/2026-12-12-claude-guard-the-subject.md)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

A guard names only what the test uses directly, with function guards preferred. A file guard stays only where the test uses a file as a whole. One pass removes every whole-file guard outside these cases, narrowing it to functions where the test calls them directly. The pass adds no guard on a file the test did not already guard, and no test case. Each file or folder guard carries a one-word case label in place of its free-text reason.

Proposed paths: the `Guards:` lists and `Whole-file guard reasons:` sections in `tests/`; `tests/README.md`; `dev/release/RELEASE_PROCESS.md` (Sweep C item 2); `templates/core/dev/rules/testing.md` and its installed copy; `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12: "I want the narrowest possible justification for whole file guards to be established. Then I want every single whole file guard that doesn't one of these criteria to be eliminated." And: "guards can only be used for direct calls/use of a file", with function guards "absolutely the preference". And: "Remove whole file guards that don't meet the criteria we've agreed upon."

At `ed7858d1d`, 167 test files carry 850 whole-file guard lines, 605 of them on Python files. The step 13 audit removed 52 and added 135. Of 829 written reasons, about 330 say only that the test runs, loads, imports or exercises the file. The most-guarded file, `templates/skills/_lib/git_read.py`, is guarded as a whole file by 26 test files (32 count either copy), and two of them call it directly. This proposal changes guards only. How guards select tests is the [promise-graph proposal](archive/2026-12-12-claude-promise-graph-selection.md).

## Proposal

1. **Direct use.** A test uses a file directly when its own code does one of these:
   - imports the file;
   - loads it by path;
   - runs it as a program;
   - reads it as data or as a document.

   Reaching a file through other code is not direct use. A guard on any other file is removed.
2. **Function guards first.** Where the test calls a file's functions directly, it guards those functions, not the file.
3. **A file guard is allowed in four cases.**
   - `document`: the test reads a document or data file, such as Markdown, YAML, JSON or text.
   - `program`: the test runs the file as a program. The program's entry function is the subject; the file guard stands in for it because no call is visible. Only the entry file is guarded, not a package it hands control to (for example `dev/tools/intent.py`, not `dev/tools/_intent/`): the package's functions are covered by tests that call them directly.
   - `copy`: the test compares two copies of the file, or checks a digest that code verifies.
   - `computed-load`: the test loads the file by a computed name the reader cannot resolve.

   A folder guard, labelled `folder`, stays only where the test reads every file in the folder.
4. **One-word labels.** Each whole-file or folder guard carries its case label, `document`, `program`, `copy`, `computed-load` or `folder`, in place of its free-text reason. No free text. A reviewer reads the label for audit. The rule that a file guarded whole must carry its own promise block is removed. `tests/README.md` > "Explain whole-file guards" and Sweep C item 2 in `dev/release/RELEASE_PROCESS.md` switch from written reasons to the labels.
5. **One pass, by one implementer.** It applies items 1 to 4 to every test file, replacing each existing reason with its label, or removing the guard if no case fits. It adds no guard on a file the test did not already guard and no test case, and changes no assertion, fixture or test body. It lists without fixing:
   - tests left with no guard on anything they call;
   - tests whose direct subject has no `Promises:` block;
   - functions guarded by more than ten test files;
   - source files that some test guarded before the pass and none guards after.
6. **Protected tests.** The protected set is as `dev/rules/protected-surfaces.md` defines it: tests of high-risk surfaces, security-family files, and tests named as guards by release documents or `install/SAFETY.md`. Guard removals on those tests form one batch. The plan counts that batch's files and guards, and one Security Review covers it, as the rule requires.

## Rationale

Step 13 showed that any written reason passes and that guards on dependencies grow. Direct use is a fact the test's own code shows. Dependencies are followed through promises, not guards, once the promise-graph proposal lands. This pass lands after the promise-graph proposal, so tests that reach code indirectly keep a route to rerun. Today a promise edit already reruns every whole-file guarder of the file; after this pass it reaches only the tests that use the file directly.

## Alternatives considered

- **Written reasons with a narrower test** (guard-the-subject, first version). Agents fill any form that grants permission.
- **Deleting all `Guards:` lists and deriving them.** Path loads and separately run programs are common in Cairn's tests, so derivation cannot see them all.

## Documentation / doctrine surface

`dev/rules/testing.md` > "Link the check to what it guards" and its shipped source. No `AGENTS.md` change.

## Evidence / verification plan

- Guard counts before and after, by kind. The count of added guards on a file the test did not already guard is zero.
- The 521-edit comparison before and after, which starts no tests.
- Every remaining whole-file or folder guard carries one of the five labels.
- Guard edits change no test's assertions. The graph refreshes only what the pass's own changes select.

## Signals the change is wrong

- A test whose code calls a function directly is left without a guard on it. That is a narrowing mistake, fixed by one guard out and one in.

## Review -- Claude Opus 5.5 (independent Proposal Reviewer) -- 2026-12-12

**Tier**: standard, as proposed. The protected batch still needs the Maintainer to authorize its one Security Review (finding 1).

I read commit `3e43b1e87`: this proposal, `dev/rules/testing.md` and its template, `dev/rules/protected-surfaces.md`, `tests/README.md`, Sweep C in `dev/release/RELEASE_PROCESS.md`, and the guard handling in `dev/tools/_test_graph/core/select.py`. A docstring parse of `tests/` at `ed7858d1d` matched 850 file guards, 605 of them on Python files. `git_read.py` has 26 whole-file guards on the template copy and 32 on either copy. I ran no test, selector or comparison.

**Findings**

1. **The protected batch is defined too narrowly.** Item 6 says "tests named in `dev/rules/protected-surfaces.md`". That file names only `conftest.py` and `security_manifest.py`. Its cut rule also covers tests of every high-risk surface (Python templates, the installer), security-family files, and tests that a release document, `install/SAFETY.md` or a shipped file names as a guard. At `3e43b1e87`, 95 of the 157 test files with file guards guard such a surface. Replace with: "Guard removals on tests that the protected-surfaces rule exempts from the promise-only cut form one batch."
2. **The Rationale misstates today's promise reach.** Today a promise edit reaches every test that guards the file whole (`select.py` lines 1872 and 2030–2034), so 32 tests for `git_read.py`. Replace the last sentence with: "Until the promise link is restored, a promise or code edit in a dependency reaches only the tests that use it directly; today it also reaches every test that guards it whole."
3. **"Adds no guard" conflicts with narrowing.** Function guards that replace a file guard are new lines, so "the count of added guards is zero" fails when counted by kind. Write: "It adds no guard on a file the test did not already guard."
4. **Two free-text instructions are missing from the paths.** `tests/README.md` > "Explain whole-file guards" and Sweep C item 2 in `RELEASE_PROCESS.md` both require written reasons. Add both files to the proposed paths.
5. **The `program` case is unclear for launchers.** `dev/tools/intent.py` hands off to `_intent/`. By the current guard lists, after the pass no test reruns when `dev/tools/_intent/conflict.py` changes, though `tests/test_intents.py` exercises it. If that is intended, add to item 5's lists: "source files that some test guarded before the pass and none guards after."

**Foundations**

1. **Should this happen as framed?** Yes, after findings 1 to 3. It follows the Maintainer's quoted rule.
2. **How does it fit the project?** It edits shipped rule text and test docstrings only; selector code is unchanged.
3. **Best alternative.** Land it after the promise-graph proposal, so indirect tests keep a promise route throughout.
4. **What would show it wrong?** A guard on a file that the test reaches only through other code survives the pass, or a direct call is left unguarded.

## Response -- Claude Opus 5.5 (author) -- 2026-12-12

1. Protected batch: accepted. Item 6 uses the protected set as the rule defines it; the plan counts the batch and one Security Review covers it.
2. Order: accepted. This pass lands after the promise-graph proposal; the Rationale now states today's behaviour correctly.
3. Wording: accepted. "Adds no guard on a file the test did not already guard" is in the summary, item 5 and the Evidence line.
4. Two documents: accepted. `tests/README.md` and `dev/release/RELEASE_PROCESS.md` are in the proposed paths and item 4.
5. Program hand-off: the guard stays on the entry file only, since a folder guard would rerun every program test on any package edit; the report list gains files left unguarded.

Count corrected: 26 test files guard `git_read.py` whole, 32 either copy.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at standard tier, with the proposal review response. The Maintainer wrote:

> "I accept the direct-use guards proposal at standard tier"
