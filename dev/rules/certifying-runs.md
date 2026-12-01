# Certifying runs

<!-- promises: Defines when Cairn certifies a committed candidate and what a green graph means. -->

Cairn certifies a committed candidate from the test graph. Certify before a
push when required, before re-anchor, before a release cut, or when the
Maintainer asks.

**A green graph certifies.** The Maintainer, 2026-11-30: "A green graph certifies. That's it. Nothing fancier than that." On each required host (Mac, Linux and Windows), in a clean checkout of the commit with Python 3.13 and Git history, every applicable test file is green in the graph and `python -B dev/tools/test_graph_run.py certify` exits 0. Results from runs with workers count. `python -B dev/tools/test_graph_run.py run` fills a file the graph does not yet show green. A run of the whole roster needs the Maintainer's approval.

**Spot check at a cut.** At a release cut, each host also reruns ten green test files chosen at random, `python -B dev/tools/test_graph_run.py run --spot 10`, as a check on the green graph ([release process](../../release/RELEASE_PROCESS.md#release-spot-check)).

**A file that is not green.** A failure, or a skip the graph does not accept, leaves the file unpassed on that host. Fix the cause and run that file again.

The graph's writer lock waits up to 10 seconds, then records nothing. Two operating systems sharing one `.git` folder cannot see each other's lock, so give each host its own clean checkout.

The signed prior-anchor verifier and the independent security and release checks keep their own triggers. The graph does not replace them.
