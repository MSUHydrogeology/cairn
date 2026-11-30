# The promise graph: what it is, why it works in modflow_tools, and why it does not yet work in Cairn

**Author**: Claude Fable 5.2 (Implementation)
**Model**: claude-fable-5-2
**Date**: 2026-11-30
**Status**: living
**Type**: living-reference
**Surfaces this would feed**: `dev/rules/testing.md`; the four graph documents now on hold (the roster plan, the graph-features plan, the voiding-rule proposal, the failed-canary draft); the board's step 2 rows.

## Summary

Read this before any work on the test graph. The graph is a settled design, written down over three weeks in modflow_tools and adopted by Cairn on 2026-11-24; do not re-derive it from the code.

**Conclusion.** The graph works in modflow_tools because its tests guard promises in Python and its store is kept full. It fails in Cairn for five measured reasons: Cairn's tests guard files, most of Cairn is Markdown that the graph treats as plain data, path text is read as a guard, planning documents are graph inputs, and the store was never filled. Three decisions the Maintainer made on 2026-11-30 are not yet in either copy.

## The question

The Maintainer (chat, 2026-11-30): the promise graph "has been working well" in modflow_tools "but has been working very poorly here in Cairn. We are debugging that, and then making sure that the modflow_tools implementation is working by design, not by accident."

## Method

I read both design records and measured both repositories on the Mac on 2026-11-30: guard declarations, saved results, Cairn's `status`, and what `select` picks for each of 38 Cairn commits. The modflow_tools session reviewed this note against its own record and code with a read-only Opus reviewer; statements marked (review) are its measurements, which I did not repeat. Nobody ran tests. The note is wrong if narrowing Cairn's guards leaves selection this broad.

## The concept

1. **A promise** is behavior a caller can rely on, including what is refused. The artifact the caller uses owns it, in a promise block: a `Promises:` section in the docstring of a public function, class or module, or a `promises:` comment in a Markdown file. Each block is one unit.
2. **A test exists to keep a promise true.** Its docstring opens with `Guards:` and names what it checks. A test may guard a whole file, but then that file needs its own promise block (Maintainer, 2026-11-30).
3. **Green belongs to a promise block**, not to a single promise in it and not to a test file (Maintainer, 2026-11-30). The tests that guard a block turn it green when they pass.
4. **Each result stores the hashes of the promise blocks it guards** (Maintainer, 2026-11-30). A result stays current while those hashes and the test's own inputs are unchanged.
5. **A changed promise block** makes its guards stale, and the tests of direct callers, one level. A changed guard list refreshes that test alone. A changed test file, fixture or helper makes the tests that use it stale.
6. **A body edit to a code file or a Markdown file triggers the tests that assure its promises are still met** (Maintainer, 2026-11-30). It does not spread to callers. The Maintainer, 2026-11-25: "Graph invalidation due to an implementation change is exactly the behavior we are eliminating. We are testing promises not changed code." A fresh failure that contradicts a green result is a miss: investigate the promise and the guard.
7. **The environment does not invalidate results by default; it escalates on evidence** (Maintainer, 2026-11-21). A change to test tooling such as pytest, or a library version inside the allowed range, has no effect. A library outside that range, a changed program file or a new Python runs the canary first; once it passes, older comparable passes stay usable. If the canary fails, the run's other results wait, neither green nor usable for a release, until the failed canary tests pass on a rerun (Maintainer, 2026-11-30).
8. **One store per repository**, in the shared Git folder, serves every worktree. Each operating system and each machine keeps its own record. A whole run always needs the Maintainer's approval, a platform's first run included.
9. **Unguarded** is a list, never a state: a changed promise or input that no test guards. **Security tests are ordinary tests**: "Security tests should be just like everything else. Run by the board" (Maintainer, 2026-11-21).

## Where the code differs from the concept

- **What is stored.** Both copies store a snapshot of every file and keep copies of old files, then compare promises later. The first proposal stored hashes; the board plan replaced them on purpose, and its review rejected a per-file key (review). Item 4 reverses that.
- **What turns green.** Both copies record a test file as green, not a promise block.
- **Markdown.** A `promises:` comment counts only in a folder the settings mark `declared`. Elsewhere a non-Python file is plain data: any byte change makes every test that names it stale.
- **Body edits.** Since 2026-11-25 a body edit leaves saved results current, and the author runs the guarding tests by name outside the graph. Item 6 needs the Maintainer's confirmation of how the graph should carry this (see the open question).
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

**1. Cairn guards files, not promises.** Its tests guard 112 distinct Python files whole; 53 of them have no module promise block. Cairn has no package folder, so the tool's import inference does little and file guards stand in for it (review).

**2. Most of Cairn is Markdown, and the graph treats it as data.** Eighty-six Markdown files carry a `promises:` comment, but only six are in a declared folder. Tests guard 68 distinct Markdown files; 43 have no comment at all.

**3. Path text counts as a guard, and Cairn's tests build copies of Cairn.** A two-line hash edit to Cairn's own lock file selected 57 of 144 test files; 40 name the lock file in text, and in the two I read the text is about a fixture project in a temporary folder.

**4. Planning documents are graph inputs.** All of `dev/` is a code folder in Cairn's settings. The runner drops a run when any file under its folders changes during it, and several passing runs were lost that way on 2026-11-30.

**5. The store was never filled.** Of the 137 stale files, 106 had no pass at all. modflow_tools keeps its store full by rule: every plan returns what it made stale to green before archive.

**The result.** Of the 38 commits, 25 selected no test and ten selected one. Three selected 36, 56 and 57: two lock-file edits and one shared test helper.

**The copies differ.** 2,463 runner lines differ; only the certifier is identical (review).

## What modflow_tools gets by circumstance

- **The mid-run check** exists to catch a test that rewrites a tracked file, and compares every file the tool reads. No modflow_tools run has been lost to a document edit: its planning documents are outside the graph's folders and its agents use separate worktrees (review).
- **Path text over-selects there too.** Of its 187 data files, 75 select tests through text, and one selects 94 test files. Those rarely change (review).

## Recommendation

Hold new graph design until this note is agreed. Then:

1. Check the four held documents against the concept, and correct or withdraw each.
2. Reconcile the two copies of the tool.
3. Propose the three decided changes once, for the shared tool: promise-block hashes stored with each result, green shown per promise block, and promise blocks for Markdown outside declared folders.
4. In Cairn, give every wholly guarded file a promise block, and narrow the rest to promise owners.
5. Take planning documents out of the graph's folders, and measure any change to path-text guards on modflow_tools first (review).
6. Land the failed-canary rule in both copies, then fill Cairn's store on each host.

## Open question

How should the graph carry item 6? One reading: a body edit makes only the tests that guard that owner's promise block stale, the runner reruns and records them, and callers are untouched. The other: those tests are run by name outside the graph, as since 2026-11-25. I recommend the first, because only a graph run records a result.
