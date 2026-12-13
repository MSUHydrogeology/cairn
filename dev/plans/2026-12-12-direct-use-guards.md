# Plan: Guards name only what a test uses directly

**Source proposal**: dev/proposals/archive/2026-12-12-claude-direct-use-guards.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

Every whole-file guard in `tests/` is either one of five labelled cases or is removed, and function guards replace file guards where a test calls the functions directly.

## What exists

Read at `420d30c31`.

- **Guards.** `tests/` has 188 tracked Python files. 157 carry a `Whole-file guard reasons:` section in the module docstring, a free-text line per guarded file. The proposal counted 850 whole-file guard lines at `ed7858d1d`; the first step recounts at the plan's base commit.
- **No code reads the reasons.** A search of `dev/`, `templates/`, `install/` and `docs/` finds `Whole-file guard reasons` only in prose: `tests/README.md` ("Explain whole-file guards"), `dev/release/RELEASE_PROCESS.md` (Sweep C item 2), `dev/rules/testing.md` and its source `templates/core/dev/rules/testing.md`, the lock base copy `dev/.cairn/base/dev/rules/testing.md`, and the tests' own docstrings. The selector reads only the `Guards:` list, so the label change is prose and removals change which tests rerun.
- **Order.** This plan follows the [promise graph plan](2026-12-12-promise-graph-selection.md). Start only after that plan's step 9 is committed, so tests that reach code indirectly already reach it by promise. Start each step from the latest committed state; that plan also edits `tests/unit/test_test_graph_select.py`, both rule files and the lock.
- **Protected set.** `dev/rules/protected-surfaces.md` exempts from the promise-only cut: tests of high-risk surfaces, security-family files and `native` marks, and tests that a release document, `install/SAFETY.md` or `install/_scaffold/SECURITY_MUTATIONS.md` names as a guard.

**Planned symbols.** None. No code is added; this is guard text, rule prose and the lock.

## The work

Declare each step (`intent.py stage --plan dev/plans/2026-12-12-direct-use-guards.md --step <n>`) and claim its files first.

1. **Count and list, before any edit.** Parse every `tests/` docstring (`ast.get_docstring`) at the base commit. Record, in scratch: whole-file and folder guards by test file and by guarded path, split by Python, Markdown, data and folder; the number of function guards; the protected batch (test files that match the protected set, with their guard counts); and the 521-edit comparison inputs. The script stays in scratch.
2. **Rule words.** Replace the free-text instruction with the five labels in: `dev/rules/testing.md` > "Link the check to what it guards", `templates/core/dev/rules/testing.md` > "Link the test to what it guards", `tests/README.md` > "Explain whole-file guards" (retitle to the labels), and `dev/release/RELEASE_PROCESS.md` Sweep C item 2. State the direct-use definition (imports, loads by path, runs as a program, reads as data or a document), function guards first, the four file cases and the `folder` label, and remove "a file guarded whole also carries its own promise block". Exact replacement, not regeneration. Refresh the rows in `dev/.cairn/cairn-lock.yml` and the base copy; `python install/verify_integrity.py --target .` must say OK. Doctrine surface: the testing rule; no `AGENTS.md` change.
3. **The pass over `tests/`, one implementer.** For each file guard in each test file, in this order: (a) if the test's own code calls functions of the file directly, replace the file guard with those function guards; (b) else if one of the four cases fits, keep the guard and replace its reason line with the label (`document`, `program`, `copy`, `computed-load`) and, for folders, `folder`; (c) otherwise remove it. `program` guards only the entry file (`dev/tools/intent.py`, not `dev/tools/_intent/`). Add no guard on a file the test did not already guard, and no test case; change no assertion, fixture or test body. Where a test guards a file and a function in it, the function guard stands and the file guard goes unless a case applies.
   - Edit by exact replacement or patch, a file at a time. Ordinary tests first, in batches that each commit alone.
   - **Protected batch.** The files in the protected set form one separate commit, so one Security Review reads exactly those removals. Count its files and guards in the commit message.
4. **Lists without fixing.** Write in the plan's closeout: tests left with no guard on anything they call; tests whose direct subject has no `Promises:` block; functions guarded by more than ten test files; source files that some test guarded before the pass and none guards after. Each carries one `Remaining:` line with its home.
5. **Close.** `CHANGELOG.md` entry, then hand off with `test_graph.py coverage B F`.

## Scope check

The same as the proposal, with one reading for review: "reads it as data or as a document" includes a test that opens a Markdown, YAML, JSON or text file by path to check its content, and excludes reading a file only to copy it into a scratch repository (that is `copy` only when the test compares copies or checks a digest code verifies). Files outside `tests/` that hold guards, if any, are listed in step 1 and covered by the same rules.

## Shown working

- **Counts.** Before and after, by kind, from the step 1 script. The number of guards added on a file the test did not already guard is zero: for every test, the set of files its new guards sit in (a function guard counts as its file) is a subset of the files it guarded before.
- **Labels.** Every remaining whole-file or folder guard carries exactly one of the five labels, and no `Whole-file guard reasons:` free text remains.
- **Bodies unchanged.** `git diff` of `tests/` shows changes only inside module docstrings' `Guards:` and label sections; an AST comparison of each file with its docstring removed is identical before and after.
- **Selection.** Run the 521-edit comparison before and after (step 13's recipe, starting no tests): record median, mean, counts at three or fewer and above ten, and the 15 largest selections with their guards. The check that the selection falls and that no edit to a function a test calls directly selects fewer tests than before.
- **Existing checks.** `python tests/check_cairn.py`, `python dev/tools/claim_check.py` and `link_check.py` on the changed prose, the byte comparison of rule copies, and `test_graph.py select <base> HEAD` to name the tests the pass's own changes select. If it names more than ten files, ask for the count first. Run the named files with `test_graph.py run --files <list>`.
- **Security Review.** One Internal Security Review of the protected batch commit, as the rule requires. A new negative control is not needed because no check is added or widened.
