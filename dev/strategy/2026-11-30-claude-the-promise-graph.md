# The promise graph: what it is, why it works in modflow_tools, and why it does not yet work in Cairn

**Author**: Claude Fable 5.2 (Implementation)
**Model**: claude-fable-5-2
**Date**: 2026-11-30
**Status**: living
**Type**: living-reference
**Surfaces this would feed**: `dev/rules/testing.md`; the four graph documents now on hold (the roster plan, the graph-features plan, the voiding-rule proposal, the failed-canary draft); the board's step 2 rows.

## Summary

Read this before any work on the test graph. The graph is a settled design, written down over three weeks in modflow_tools and adopted by Cairn on 2026-11-24. It is not to be re-derived from the code.

**Conclusion.** The same tool works in modflow_tools and fails in Cairn because Cairn's tests declare what they guard by file, and modflow_tools' tests declare it by promise. Three further Cairn settings make that worse. The tool is not the main fault. Part of what works in modflow_tools works by circumstance, not by rule, and this note names those parts.

## The question

The Maintainer (chat, 2026-11-30): the promise graph "has been working well" in modflow_tools "but has been working very poorly here in Cairn. We are debugging that, and then making sure that the modflow_tools implementation is working by design, not by accident."

## Method

I read modflow_tools' design record (ten archived proposals from 2026-11-13 to 2026-11-28, its testing rules and its developer testing page) and Cairn's (the faster-testing proposal and its four plans). I measured both repositories on the Mac on 2026-11-30: guard declarations by parsing every test file's docstring, the saved results in each store, Cairn's `status`, and what `select` picks for each of the 38 Cairn commits made after that morning's first test repair. I ran no tests. This note is wrong if narrowing Cairn's guards leaves the selection as broad as it is now.

## The concept

1. **A promise** is behavior a caller can rely on, including what is refused. The artifact the caller uses owns it: a `Promises:` block in the docstring of a public function, class or module, or a `promises:` comment in a Markdown file. Each block is one unit.
2. **A test exists to keep a promise true.** Its module docstring opens with `Guards:` and names the owners whose promises it checks, by qualified name. It names a path only for a real data input, and a whole Python file only with a written reason.
3. **The graph** joins each promise block to the tests that guard it. A file's tests turn green when they pass, and that pass is evidence about those promises.
4. **Only three things make a saved pass stale:** a promise block it guards changed, appeared or disappeared (this reaches the tests of direct callers, one level); the test's own inputs changed (the test file, its fixtures and helpers, data it names); or the test's guard list changed, which refreshes that test alone. An edit to an implementation, a comment or ordinary prose changes nothing. The Maintainer, 2026-11-25: "Graph invalidation due to an implementation change is exactly the behavior we are eliminating. We are testing promises not changed code."
5. **Implementation edits are checked another way.** Before review, the author runs the tests that guard what was edited, by name, and records the result. `coverage` and `lookup` find those tests. A fresh failure that contradicts a green result is a miss: investigate the promise and the guard, and fix what the investigation confirms. A rare miss is accepted.
6. **The environment is checked by a canary, not by discarding results.** The fingerprint covers dependencies, Python, the pytest settings, named programs and the graph's settings table. A new fingerprint runs the canary first. Once it passes, older comparable passes stay usable. If the canary fails, the environment is not accepted and the run's other results wait, neither green nor usable for a release, until the failed canary tests pass on a rerun (Maintainer, 2026-11-30).
7. **One store per repository**, in the shared Git folder, serves every worktree. Each operating system and each machine keeps its own record. A whole run happens once to start a platform, and otherwise only when the Maintainer approves it.
8. **Unguarded** is a list, never a state: a changed promise or input that no test guards. It is never green.
9. **Security tests are ordinary tests.** The Maintainer, 2026-11-21: "Security tests should be just like everything else. Run by the board." `certify` and a release judge the same saved evidence that `status` shows.

## Why it works there and not here

Measured on the Mac, 2026-11-30.

| | modflow_tools | Cairn |
|---|---|---|
| Test files | 284 | 144 |
| Guard entries that name a promise owner | 1,279 of 1,340 (95%) | 87 of 760 (11%) |
| Guard entries that name a Python file | 16 | 469 |
| Guard entries that name Markdown or other paths | 45 | 204 |
| Test files with a saved pass | 276 | 38 |
| Planning documents inside the graph's folders | no | yes (all of `dev/`) |

**1. Cairn guards files, not promises.** A test that guards a whole file goes stale when any promise in that file changes, and a path to a data file goes stale on any byte. This is the largest cause.

**2. Text that names a path counts as a guard, and Cairn's tests build copies of Cairn.** The selector treats a string that names a tracked data file as a guard. In modflow_tools such a string names a real input. Cairn's tests build fixture projects whose paths repeat Cairn's own. A two-line hash edit to Cairn's own lock file selected 57 of the 144 test files; 40 of them name the lock file in text, and in the two I read, the text is about a fixture project in a temporary folder. I did not read the other 38 or trace the 17 that do not name it. Forty-six test files name `AGENTS.md` the same way, the problem that began this work.

**3. Planning documents are graph inputs.** Cairn's settings make all of `dev/` a code folder, so every plan, proposal and board edit is an input. They show as unguarded changes, and they discard runs: the runner drops a whole run when any tracked file under its folders changes during it. Several passing runs were lost that way on 2026-11-30.

**4. The store was never filled.** `status` showed 7 green and 137 stale; 106 of the stale files had no pass at all. Until today the rules called the graph optional, and plans closed with plain `pytest`, which records nothing.

**The result.** Of the 38 commits, 25 selected no test and ten selected one. The other three selected 36, 56 and 57 files: two were lock-file edits, and one changed a shared test helper. Across all 38, `select` picked 76 of 144. `status` took 67 seconds.

## What modflow_tools gets by circumstance

- **The mid-run check.** It exists to catch a test that rewrites a tracked file. It compares every file in the graph's folders, so it would also discard runs for unrelated edits. modflow_tools' planning documents sit outside those folders, so it does not meet that case.
- **Path text as a guard.** It is right only while such text names a real input.
- **What a result is stored under.** The 2026-11-21 design says a pass is stored under the hashes of what it guards. The code stores a snapshot of every file and keeps copies of old files so that it can compare promises later. An agent's reading, which I did not verify: the promise blocks are already separated and hashed during that comparison, and the hashes are not saved.
- **A failed canary.** A Security Review reported that the release path still saves results from a run whose canary failed. I did not verify it.

## Recommendation

Hold new graph design until this note is corrected and agreed. Then, in this order:

1. Check the four held documents against the concept above. The voiding-rule proposal recommends that an implementation edit still makes tests stale, which contradicts item 4.
2. In Cairn, narrow guards to promise owners. The whole-file-guards plan already starts this.
3. Stop fixture path text from acting as a guard in Cairn, and take planning documents out of the graph's folders.
4. Make the three circumstantial behaviors explicit in the shared tool, so that modflow_tools is right by rule.
5. Only then fill Cairn's store on each host. Filled today, it would be mostly stale within a day.

## Open questions

1. Does "green" belong to the test file, as the tool records it, or to the guarded file, shown green when all its guards are?
2. Should each result store the hashes of the promise blocks it guards, as first designed?
3. Cairn's instructions to agents are Markdown. Should a body edit to such a file leave its tests green when its `promises:` comment is unchanged, as `templates/` already does?
