# Certifying runs

<!-- promises: Defines when Cairn certifies a committed candidate and what a green graph means. -->

Cairn certifies a committed candidate from the test graph. Certify before a
push when required, before a release cut, or when the
Maintainer asks.

**A green graph certifies.** The Maintainer, 2026-11-30: "A green graph certifies. That's it. Nothing fancier than that." On each required host (Mac, Linux and Windows), in a `git worktree` of the host's main checkout at the commit (or the main checkout itself when it has no uncommitted changes), with Python 3.13 and Git history, every applicable test file is green in the graph and `python -B dev/tools/test_graph.py certify` exits 0. A separate clone keeps its results in its own store, which is lost when the clone is deleted; `status` in the main checkout must show the certified result. Results from runs with workers count. `python -B dev/tools/test_graph.py run` fills a file the graph does not yet show green. A run of the whole roster needs the Maintainer's approval.

**Certify at a cut.** Each host runs `python -B dev/tools/test_graph.py certify --release` in a clean worktree at the candidate. It refuses a Python other than the release policy's `release_python` (3.13), verifies the exact committed checkout, runs that host's release-only files whose saved results are stale, and records them as ordinary results. It then gives the verdict from the graph's saved results. A saved result is keyed by the file's inputs, not by the interpreter that ran it, so a green result from an earlier run counts at the cut; the Python check covers the certifying process only. Each skip in a no-skip tier must match the release policy, read from the skipped cases saved with the file's result. It does not run a failed, skipped or stale ordinary file; it names it. To fill that gap, run `python -B dev/tools/test_graph.py run --files <path>` and certify again. Release Step 3 checks the candidate's commit and bytes independently in the cut clone.

**Spot check at a cut.** After certification, each host runs `python -B dev/tools/test_graph.py run --release-spot-check`. The graph reruns one tenth of that host's green release files, release-only files included, rounding up, in a seeded shuffled order, as a check on the saved results. It writes nothing ([release process](../release/RELEASE_PROCESS.md#252-release-spot-check)).

**A file that is not green.** A failure, or a skip the graph does not accept, leaves the file unpassed on that host. Fix the cause and run that file again.

The graph's writer lock waits up to 10 seconds, then records nothing. Two operating systems sharing one `.git` folder cannot see each other's lock, so give each host its own clean checkout.
