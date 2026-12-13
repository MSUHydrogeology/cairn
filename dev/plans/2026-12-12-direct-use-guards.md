# Plan: Guards name only what a test uses directly

**Source proposal**: dev/proposals/archive/2026-12-12-claude-direct-use-guards.md
**Status**: ready-to-implement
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

1. **Check the order, then count and list, before any edit.** Confirm with `git log` that the promise graph plan's step 9 is committed; stop if it is not. Parse every `tests/` docstring (`ast.get_docstring`) at the base commit. Record, in scratch: whole-file and folder guards by test file and by guarded path, split by Python, Markdown, data and folder; the number of function guards; the protected batch; and the 521-edit comparison inputs. The scripts stay in scratch.
   - **Protected list.** A test is protected if any base-commit guard, by path, folder, dotted name or `file::name`, names a high-risk surface, or if it is a security-family file, carries a `native` mark, or is named as a guard by a release document, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` or a shipped file. Commit the list, with its file and guard counts, into this plan before step 3.
   - **Direct-call list.** For each test, an AST list of the repository functions it imports, names or calls, with a name imported through `install/scaffold.py` mapped to the function the engine package defines (for example `scaffold.main` to `install/_scaffold/cli.py` `main`). Run it after each batch against the new guard set; a listed function with no guard is fixed by one guard out and one in. Before step 3, check on a throwaway commit that `select` resolves a guard on such a defining function.
   - **Label check.** Also check every remaining whole-file or folder line against the label form of step 2.
2. **Rule words.** Replace the free-text instruction with the five labels, keeping the `Whole-file guard reasons:` heading and giving each line the form `<path> — <label>`, in: `dev/rules/testing.md` > "Link the check to what it guards", `templates/core/dev/rules/testing.md` > "Link the test to what it guards", `tests/README.md` > "Explain whole-file guards" (retitle to the labels), and `dev/release/RELEASE_PROCESS.md` Sweep C item 2. State the direct-use definition (imports, loads by path, runs as a program, reads as data or a document), function guards first, the four file cases and the `folder` label, and remove "a file guarded whole also carries its own promise block". Exact replacement, not regeneration. Refresh the rows in `dev/.cairn/cairn-lock.yml` and the base copy; `python install/verify_integrity.py --target .` must say OK. Doctrine surface: the testing rule; no `AGENTS.md` change.
3. **The pass over `tests/`, one implementer.** For each file guard in each test file, in this order: (a) if the test's own code calls functions of the file directly, replace the file guard with those function guards; (b) else if one of the four cases fits, keep the guard and replace its reason line with the label (`document`, `program`, `copy`, `computed-load`) and, for folders, `folder`; (c) otherwise remove it. `program` guards only the entry file (`dev/tools/intent.py`, not `dev/tools/_intent/`). Add no guard on a file the test did not already guard, and no test case; change no assertion, fixture or test body. Where a test guards a file and a function in it, the function guard stands and the file guard goes unless a case applies.
   - **Order of the cases.** A test that reads a file's text or parses its source (including Python read as text or with `ast`) keeps that file as `document`, or the folder as `folder` when it reads every file there, before rule (a) applies. A name imported through `install/scaffold.py` counts as a call into the engine function that defines it, so (a) guards that defining function.
   - Edit by exact replacement or patch, a file at a time. Ordinary tests first, in batches that each commit alone.
   - **Protected batch.** The files in the protected set form one separate commit, so one Security Review reads exactly those removals. Count its files and guards in the commit message. A removal that would leave a high-risk file (the surfaces in `protected-surfaces.md`) with no guard stays out of the commit; the commit message names the file and its last guarders, and it goes to the Maintainer.
4. **Lists without fixing.** A test whose list would end empty is left empty (it becomes unlinked, which the graph shows as stale), unless it is protected, when it keeps its most direct file guard. Run `status` after the pass and report the count of newly unlinked tests; each is listed with `Remaining:` and the Maintainer's call to delete it, so none is left to rerun silently. Write in the plan's closeout: tests left with no guard on anything they call; tests whose direct subject has no `Promises:` block; functions guarded by more than ten test files; source files that some test guarded before the pass and none guards after. Each carries one `Remaining:` line with its home.
5. **Close.** `CHANGELOG.md` entry, then hand off with `test_graph.py coverage B F`.

## Scope check

The same as the proposal, with one reading for review: "reads it as data or as a document" includes a test that opens a Markdown, YAML, JSON or text file by path to check its content, and includes Python source read as text or parsed, and excludes reading a file only to copy it into a scratch repository (that is `copy` only when the test compares copies or checks a digest code verifies). Files outside `tests/` that hold guards, if any, are listed in step 1 and covered by the same rules.

## Shown working

- **Counts.** Before and after, by kind, from the step 1 script. The number of guards added on a file the test did not already guard is zero: for every test, the set of files its new guards sit in (a function guard counts as its file) is a subset of the files it guarded before.
- **Labels.** Every remaining whole-file or folder guard carries exactly one of the five labels, and no `Whole-file guard reasons:` free text remains.
- **Bodies unchanged.** `git diff` of `tests/` shows changes only inside module docstrings' `Guards:` and label sections; an AST comparison of each file with its docstring removed is identical before and after.
- **Selection.** Run the 521-edit comparison before and after (step 13's recipe, starting no tests): record median, mean, counts at three or fewer and above ten, and the 15 largest selections with their guards. The check that the selection falls and that no edit to a function a test calls directly selects fewer tests than before.
- **Existing checks.** `python tests/check_cairn.py`, `python dev/tools/claim_check.py` and `link_check.py` on the changed prose, the byte comparison of rule copies, and `test_graph.py select <base> HEAD` to name the tests the pass's own changes select. If it names more than ten files, ask for the count first. Run the named files with `test_graph.py run --files <list>`.
- **Security Review.** The plan-stage Security Review reads this plan; a second one reads the protected batch commit, as the rule requires, and step 1 records that batch's size first. A new negative control is not needed because no check is added or widened.

## Plan review -- Claude Sonnet 5.5 (Internal Reviewer) -- 2026-12-12

I read the plan at `14c5227ef`, its accepted proposal and review, the testing rule, the protected-surfaces rule, `tests/README.md`, Sweep C, and the promise-graph plan's items 1 to 9. A docstring parse of `tests/*.py` found 165 files with a `Guards:` list and 855 file-shaped guard lines; 56 of those files guard only files, no function. A search of `dev/`, `install/` and `templates/` found no code that reads `Whole-file guard reasons`, so the plan's claim holds. I ran no selector, test or comparison.

**Findings**

1. **A test left with no guards becomes permanently stale.** Promise-graph item 5 gives a test whose list names nothing the entry `unlinked:<path>` = `unresolved`, so its saved pass never matches and `status` reports it stale. Step 3(c) can empty a list, and step 4 expects such tests ("left with no guard on anything they call"). The plan does not say what the pass does with them, so it could turn many tests red in `status`. Satisfier: add to step 3 either "a test whose list would end empty keeps its single most direct file guard, labelled" or "it is listed in step 4 and `status` is run to show the count of newly unlinked tests". Pick one in the plan.
2. **The label form is unspecified.** Step 3 says "replace its reason line with the label", but not the heading or line shape. "No `Whole-file guard reasons:` free text remains" can be read as dropping the heading. Satisfier: state the exact form, for example the heading kept and each line `<path> — <label>`, in step 2's rule text and step 3, and have step 1's script also check each line against that form for the Labels check.
3. **The direct-call check has no method.** "No edit to a function a test calls directly selects fewer tests than before" and the proposal's signal "a direct call is left unguarded" need a definition of "calls directly". Step 3(a) otherwise rests on one implementer's judgment across 165 files. Satisfier: in step 1 name the method (for example, an AST list of the repo functions each test imports or names, compared with its new guard set) and run it after each batch.
4. **Two Security Reviews are not told apart.** The header requires an Internal Security Review at the plan stage; "Shown working" adds one on the protected-batch commit. The protected-surfaces rule asks for the latter, but the plan does not say so, and the batch size is unknown until step 1. Satisfier: one sentence saying the plan-stage review reads this plan and the later one reads the batch commit, and that step 1 records the batch's file and guard counts first.
5. **Ordering with the other plan is a convention only.** The plan says to start after promise-graph step 9, but no step checks it. If step 3 ran first, a removed whole-file guard would still lose its import reach. Satisfier: add to step 1 "confirm promise-graph step 9 is committed (`git log`)", and stop if it is not.

**Not findings.** The scope check's reading of "reads as data" is consistent with the proposal. Rule copies are covered by step 2's lock refresh and integrity check.

## Security Review -- Claude Opus 5.5 (Security Reviewer, plan stage) -- 2026-12-12

```
Reviewed at: 14c5227ef (plan body unchanged at b7b9c159a)
```

**Tier**: standard, with one Security Review (proposal Decision). This is the plan-stage review the header names; Internal finding 4 covers whether a second one reads the batch commit.
**Findings**: raised

Conclusion first: as written, step 3 would strip engine guards from security-family tests, and nothing stops a high-risk file from losing every guard. All four findings close in the plan text.

**Threat.** No outside attacker. After the promise-graph plan, a code edit reruns only tests whose guards name the changed function or file (its step 7), and the release check "gives the verdict from the graph's saved results; a saved result from an earlier run counts" (`dev/modules/test-graph.md` line 450). A guard removed from a protected test lets its old pass survive an edit to that file through release; only the 10% spot check could catch it.

**What I did.** Read the plan, the proposal with review and Response, `protected-surfaces.md`, the promise-graph plan, `install/scaffold.py`, `tests/security_manifest.py`, and the guards and imports of the tests that guard `install/_scaffold/security.py`. Scratch greps only; nothing run or kept.

**Findings**

1. **Calls through the scaffold facade lose their engine guards.** `install/scaffold.py` replaces itself with the engine package (line 151), so `main` and `read_lockfile` are defined in `install/_scaffold/cli.py` and `lockfile.py`. `tests/test_skills_security.py` (`SECURITY_FAMILY`) imports them that way (line 67) but guards `install/_scaffold/install.py` and `security.py`. Step 3 forbids the new files, and (c) removes the old ones, so edits to the installer's writes and containment no longer rerun it. 66 test files import through the facade. Satisfier, in step 3: "A name imported through `install/scaffold.py` counts as a call into the engine file that defines it. On a protected test, keep each existing `install/_scaffold/` file guard as `computed-load`: the facade loads the engine by a computed path (`_load_engine`, line 120)." If the Maintainer prefers guards on the defining functions, that widens the proposal's fence and is their call.
2. **Step 3's order narrows a source scan.** `tests/test_security_leaf.py` (`SECURITY_FAMILY`) parses every `install/_scaffold/*.py` with `ast` (lines 204–206) to prove each write routes through containment (`SECURITY_MUTATIONS.md` line 32), and also calls functions in `security.py` and `install.py`. (a) runs first, so those become function guards, and the Scope check's `document` reading names only Markdown, YAML, JSON and text. A new unguarded writer in `install.py` would rerun nothing. Satisfier: check (b) before (a) for whole-file reads — "A test that reads a file's text or parses its source keeps the file guard as `document`, or the folder as `folder` when it reads every file there" — and add "Python source read as text or parsed with `ast`" to the Scope check.
3. **A high-risk file left unguarded is only listed.** Step 4 records "source files ... none guards after" as `Remaining:`. On a protected surface that is fail-open. Satisfier, in the protected batch: "A removal that would leave a file on the protected-surfaces list with no guard stays out of the commit; the commit message names the file and its last guarders." Step 1 computes that list first.
4. **The protected set is narrower than the rule.** Line 20 drops "a shipped file names as a guard" (`protected-surfaces.md` line 38), and step 1 does not say how "tests of high-risk surfaces" is decided; the 2026-12-11 audit's Security Review found 29 files missed through dotted and `file::name` guards. Satisfier: restore the clause, and in step 1: "A test is protected if any base-commit guard, by path, folder, dotted name or `file::name`, names a high-risk surface, or a document the rule names lists it. Commit the list in the plan before step 3."

**Not a finding.** The pass edits docstrings only; selector code, `native` marks and `SECURITY_FAMILY` stay, and the AST-identity check catches a body change.

**Not checked:** guard counts, protected tests beyond those guarding `security.py`, and the 521-edit comparison.

## Response -- Claude Sonnet 5.5 (author) -- 2026-12-12

Internal review:

1. Empty lists: accepted. The pass leaves them empty and lists each with the count from `status`, for the Maintainer to delete; protected tests keep their most direct guard (step 4).
2. Label form: accepted. Heading kept, lines `<path> — <label>` (step 2); the label check in step 1 tests it.
3. Direct-call method: accepted. The AST list in step 1 runs after each batch.
4. Two reviews: accepted. The Shown working line now tells them apart.
5. Order: accepted. Step 1 starts by checking the promise graph plan's step 9.

Security Review:

1. Facade calls: accepted in the form the proposal already gives. A name imported through `scaffold` is a direct call into the function the engine defines, so the guard moves to that function and widens nothing; the other engine files that function reaches follow by promise, as the proposal intends. Step 1 checks that `select` resolves such a guard. Whether the other engine files stay guarded is item 3: a removal that would leave one with no guard stays out of the commit. I did not adopt `computed-load` for them, because the proposal limits that case to loads the reader cannot resolve.
2. Source scans: accepted. Step 3 reads (b) before (a) for a test that reads or parses a file; the Scope check names Python source.
3. Unguarded high-risk file: accepted (step 3, protected batch).
4. Protected set: accepted. The clause is restored and the step 1 rule is as the reviewer wrote it.
