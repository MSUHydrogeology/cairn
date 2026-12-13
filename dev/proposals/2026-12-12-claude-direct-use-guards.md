# Guards name only what a test uses directly

**Author**: Claude Opus 5.5
**Status**: awaiting-review
**Tier**: standard (proposed), with one Security Review of the protected-test batch if the Maintainer authorizes it
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Supersedes**: [guard-the-subject](2026-12-12-claude-guard-the-subject.md)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

A guard names only what the test uses directly, with function guards preferred. A file guard stays only where the test uses a file as a whole. One pass removes every whole-file guard outside these cases, narrowing it to functions where the test calls them directly. The pass adds no guard and no test case. Each file or folder guard carries a one-word case label in place of its free-text reason.

Proposed paths: the `Guards:` lists and `Whole-file guard reasons:` sections in `tests/`; `templates/core/dev/rules/testing.md` and its installed copy; `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12: "I want the narrowest possible justification for whole file guards to be established. Then I want every single whole file guard that doesn't one of these criteria to be eliminated." And: "guards can only be used for direct calls/use of a file", with function guards "absolutely the preference". And: "Remove whole file guards that don't meet the criteria we've agreed upon."

At `ed7858d1d`, 167 test files carry 850 whole-file guard lines, 605 of them on Python files. The step 13 audit removed 52 and added 135. Of 829 written reasons, about 330 say only that the test runs, loads, imports or exercises the file. The most-guarded file, `templates/skills/_lib/git_read.py`, is guarded as a whole file by 32 test files, and two of them call it directly. This proposal changes guards only. How guards select tests is the [promise-graph proposal](2026-12-12-claude-promise-graph-selection.md).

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
   - `program`: the test runs the file as a program. The program's entry function is the subject; the file guard stands in for it because no call is visible.
   - `copy`: the test compares two copies of the file, or checks a digest that code verifies.
   - `computed-load`: the test loads the file by a computed name the reader cannot resolve.

   A folder guard, labelled `folder`, stays only where the test reads every file in the folder.
4. **One-word labels.** Each whole-file or folder guard carries its case label, `document`, `program`, `copy`, `computed-load` or `folder`, in place of its free-text reason. No free text. A reviewer reads the label for audit. The rule that a file guarded whole must carry its own promise block is removed.
5. **One pass, by one implementer.** It applies items 1 to 4 to every test file, replacing each existing reason with its label, or removing the guard if no case fits. It adds no guard and no test case, and changes no assertion, fixture or test body. It lists without fixing:
   - tests left with no guard on anything they call;
   - tests whose direct subject has no `Promises:` block;
   - functions guarded by more than ten test files.
6. **Protected tests.** Guard removals on tests named in `dev/rules/protected-surfaces.md` form one batch for the one Security Review that rule requires. The plan gives the batch's file and guard counts.

## Rationale

Step 13 showed that any written reason passes and that guards on dependencies grow. Direct use is a fact the test's own code shows. Dependencies are followed through promises, not guards, once the promise-graph proposal lands. If this lands first, indirect tests stop rerunning on dependency code edits at once, which is the intended behaviour. Until the promise link is restored, a promise edit in a dependency reruns only its direct tests; today it does no more than that either.

## Alternatives considered

- **Written reasons with a narrower test** (guard-the-subject, first version). Agents fill any form that grants permission.
- **Deleting all `Guards:` lists and deriving them.** Path loads and separately run programs are common in Cairn's tests, so derivation cannot see them all.

## Documentation / doctrine surface

`dev/rules/testing.md` > "Link the check to what it guards" and its shipped source. No `AGENTS.md` change.

## Evidence / verification plan

- Guard counts before and after, by kind. The count of added guards is zero.
- The 521-edit comparison before and after, which starts no tests.
- Every remaining whole-file or folder guard carries one of the five labels.
- Guard edits change no test's assertions. The graph refreshes only what the pass's own changes select.

## Signals the change is wrong

- A test whose code calls a function directly is left without a guard on it. That is a narrowing mistake, fixed by one guard out and one in.
