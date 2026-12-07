# The promise graph: what it is, why it works in modflow_tools, and why it does not yet work in Cairn

**Author**: Claude Fable 5.2 (Implementation)
**Model**: claude-fable-5-2
**Date**: 2026-11-30
**Status**: settled
**Type**: design-exploration
**Surfaces this would feed**: `dev/rules/testing.md`; the graph plans and proposals of 2026-11-30; the board's step 2 rows.

## Summary

**Retired 2026-12-07.** The Maintainer: "We have chosen not to have tests go green for blocks. So I think we are ready to retire the note". Before graph work, read the graph as built: the [module page](../../modules/test-graph.md), the [testing rule](../../rules/testing.md) and the tools' own promise blocks. This note is history. Its measurements are from 2026-11-30, and the promise-block report in item 3 and in recommendation 3 was not built.

The graph is a settled design, written down over three weeks in modflow_tools and adopted by Cairn on 2026-11-24.

**Conclusion.** The graph works in modflow_tools because its tests guard promises in Python and its store is kept full. It fails in Cairn for five measured reasons: Cairn's tests guard files, most of Cairn is Markdown that the graph treats as plain data, path text is read as a guard, planning documents are graph inputs, and the store was never filled. The Maintainer's 2026-11-30 decisions are not yet in either copy.

## The question

The Maintainer (2026-11-30): the graph "has been working well" in modflow_tools "but has been working very poorly here in Cairn"; modflow_tools should work "by design, not by accident."

## Method

I read both design records and measured both repositories on the Mac on 2026-11-30: guards, saved results, Cairn's `status`, and what `select` picks for each of 38 Cairn commits. The modflow_tools session reviewed this note read-only; statements marked (review) are its measurements, not mine. Nobody ran tests. I wrote that the note is wrong if narrowing Cairn's guards leaves selection broad; cause 1 records that test.

## The concept

1. **A promise** is behavior a caller can rely on, including what is refused. The artifact the caller uses owns it, in a promise block: a `Promises:` section in the docstring of a public function, class or module, or a `promises:` comment in a Markdown file. Each block is one unit.
2. **A test exists to keep a promise true.** Its docstring opens with `Guards:` and names what it checks. A test may guard a whole file, but then that file needs its own promise block (Maintainer, 2026-11-30).
3. **A test file turns green; a promise block is green when every test file that guards it is green** (Maintainer, 2026-11-30). The runner, the records and the verdict stay per test file: an integration test that guards no block can fail while every block is green.
4. **Each result stores the hashes of the promise blocks it guards and the commit it ran at** (Maintainer, 2026-11-30). A result stays current while those hashes and the test's own inputs are unchanged. The store keeps no tree states: "Green test: commit ID, hashed promise, etc. Doesn't have a 'tree state'" (Maintainer, 2026-11-30). Git already holds every committed tree.
5. **A changed promise block** makes its guards stale, and the tests of direct callers, one level (a test that only imports the module and has a written Guards list that does not name it is not a caller; Maintainer, 2026-12-02). A changed guard list refreshes that test alone. A changed test file, fixture or helper makes the tests that use it stale.
6. **A body edit to a code file or a Markdown file triggers the tests that assure its promises are still met** (Maintainer, 2026-11-30). The graph carries it: the edit makes that owner's guarding tests stale, and the next run reruns and records them ("We should use the graph", Maintainer, 2026-11-30). It does not spread to callers. The Maintainer, 2026-11-25: "Graph invalidation due to an implementation change is exactly the behavior we are eliminating. We are testing promises not changed code." A fresh failure that contradicts a green result is a miss: investigate the promise and the guard.
7. **The environment does not invalidate results by default; it escalates on evidence** (Maintainer, 2026-11-21). A change to test tooling such as pytest, or a library version inside the allowed range, has no effect. A library outside that range, a changed program file or a new Python runs the canary first; once it passes, older comparable passes stay usable. If the canary fails, the run's other results wait, neither green nor usable for a release, until the failed canary tests pass on a rerun (Maintainer, 2026-11-30).
8. **One store per repository**, in the shared Git folder, serves every worktree. Each operating system and each machine keeps its own record. A whole run always needs the Maintainer's approval, a platform's first run included.
9. **Unguarded** is a list, never a state: a promise block or input that no test guards. Such a block is never green; the list is advice and never blocks the verdict (Maintainer, 2026-11-30). **Security tests are ordinary tests**, "just like everything else. Run by the board" (Maintainer, 2026-11-21).

## Where the code differs from the concept

- **What is stored.** Both copies store up to eight snapshots of every file, with copies of old files, and compare promises later; release receipts rest on them. On 2026-11-30 a passing 59-file run could not be recorded because saving would have evicted a snapshot. Item 4 reverses the board plan's choice (review).
- **What turns green.** Both copies record green per test file, as item 3 says. Neither reports which promise blocks are green.
- **Markdown.** A `promises:` comment counts only in a folder the settings mark `declared`. Elsewhere a non-Python file is plain data: any byte change makes every test that names it stale.
- **Body edits.** Since 2026-11-25 a body edit leaves saved results current, and the author runs the guarding tests by name outside the graph. Item 6 reverses that for the edited owner's own guards only.
- **Environment.** Cairn's settings watch pytest, against item 7 (review). No code holds results after a failed canary: modflow_tools records nothing, Cairn's copy records them, and `status` shows old passes green without checking the environment (review).
- **Whole-file guards.** Nothing requires the guarded file to carry a promise block.

## Why it works there and not here

| Measured on the Mac | modflow_tools | Cairn |
|---|---|---|
| Test files | 284 | 144 |
| Guard entries that name a symbol | 1,279 of 1,340 (95%) | 87 of 760 (11%) |
| Guard entries that name a Python file | 16 | 469 |
| Python files; Markdown files | 550; not counted | 283; 817 |
| Applicable test files that are green | 276 of 276 (review) | 7 of 144 |
| `status` time | 0.7 s (review) | 67 s |

**1. Cairn guards files, not promises.** Its tests guard 112 Python files whole; 53 have no module promise block. Cairn has no package folder, so import inference does little (review). A table built later that day found 501 of 528 guard pairs must stay whole: Cairn's tests are end-to-end installer runs, mostly of refusals. Narrowing guards is not the remedy here.

**2. Most of Cairn is Markdown, and the graph treats it as data.** Eighty-six Markdown files carry a `promises:` comment, but only six are in a declared folder. Tests guard 68 Markdown files; 43 have no comment.

**3. Path text counts as a guard, and Cairn's tests build copies of Cairn.** A two-line hash edit to Cairn's own lock file selected 57 of 144 test files; 40 name it in text; in the two I read, that is a fixture project's lock.

**4. Planning documents are graph inputs.** All of `dev/` is a code folder in Cairn's settings. The runner drops a run when any file under its folders changes during it; several passing runs were lost that day.

**5. The store was never filled.** Of the 137 stale files, 106 had no pass at all. modflow_tools keeps its store full by rule: each plan returns what it made stale to green before archive.

**The result.** Of the 38 commits, 25 selected no test and ten selected one. Three selected 36, 56 and 57: two lock-file edits and one shared test helper.

**The copies differ.** 2,463 runner lines differ; only the certifier is identical (review).

## What modflow_tools gets by circumstance

- **The mid-run check** compares every file read. No modflow_tools run has been lost to a document edit: its planning documents are outside the graph's folders and its agents use separate worktrees (review).
- **Path text over-selects there too.** Of its 187 data files, 75 select tests through text. Those rarely change (review).

## Recommendation

In order:

1. Check the held documents against the concept (done).
2. Reconcile the two copies of the tool.
3. Propose the decided changes once, for the shared tool: each result stores its hashes and commit, with no stored tree states; a promise-block report from the test-file states; promise blocks for Markdown outside declared folders.
4. In Cairn, give every wholly guarded file a promise block, replace tree guards with named file sets, and run tests in parallel: "do our best to disentangle the testing so that single edits don't capture so many tests" (Maintainer, 2026-11-30).
5. Measure any change to path-text guards on modflow_tools first (review).
6. Land the failed-canary rule in both copies, then fill Cairn's store on each host.
