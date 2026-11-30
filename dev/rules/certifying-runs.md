# Certifying runs

<!-- promises: Defines when Cairn certifies a committed candidate and how named gaps receive evidence. -->

Cairn certifies a committed candidate from the test graph. Run this procedure
before a push when required, before re-anchor, before a release cut, or when
the Maintainer asks. Use Python 3.13 and a checkout with exactly the committed
files. Graph certification verifies the files and refuses local extras.
Use a clean worktree of the persistent repository on each host so the graph
keeps its results in that repository's shared `.git` directory.
Use a checkout with Git history available. The upgrade tests read historical
file contents from Git, which a shallow checkout may omit.

**A green graph certifies.** The Maintainer, 2026-11-30: "A green graph certifies. That's it. Nothing fancier than that." On each required host, `python -B dev/tools/test_graph_run.py certify` exits 0 when every applicable test file is green and the environment is accepted. That is the certification. Results from runs with workers count. The release-receipt steps below (`certify --release`, `run --certification` and the shuffled spot check) are no longer required.

The graph's writer lock waits up to 10 seconds, then records nothing. It does not serialise two operating systems that share one `.git` folder, because their locks cannot see each other, so pruning and rollback narrow that race but do not close it. An older graph writer that creates and deletes the lock file defeats the lock for as long as it runs; a checkout from before this change refuses to record while the lock file exists, and one from before commit c9505cd7 takes no lock. Keep one graph version per store.

```sh
python -B dev/tools/test_graph_run.py certify --release
```

The command reports required files, retained outcomes and named gaps without
running tests. The Mac certifies platform-independent tests and its applicable
platform-dependent tests. Linux and Windows certify only their applicable
platform-dependent tests. Use `system_independent` in `[tool.test_graph_roster]` of
[`pyproject.toml`](../../pyproject.toml) for whole files whose
assertions and fixtures do not depend on the host. Leave mixed and unclassified
files on all applicable hosts. The `release_only` groups retain their
named platforms. Each graph verdict uses only its own required roster.
After writing the promises and guards, build Cairn’s first release graph once per platform
with `python -B dev/tools/test_graph_run.py run --certification --full` and
the Maintainer-authorized `CAIRN_FULL_SUITE=1`. Use the same committed
candidate on all three hosts. Usable results carry forward if other cases
fail. Resume an interrupted build by filling its named gaps with
`python -B dev/tools/test_graph_run.py run --certification --files`
followed by the required file paths. Group only the gaps you need to resolve.
The runner collects exact cases and records eligible outcomes. A plain graph
pass remains development evidence until its release receipt is established.

After the first build, run a full host roster again only when evidence for
the entire roster is unusable and the Maintainer approves the rebuild.
Losing the store, an incompatible evidence format, or a change that affects
every required file can justify a rebuild. Use a fresh exact checkout so
any prior evidence remains available. Otherwise, run the named gaps.

Keep an earlier receipt with its original commit, host, interpreter and
collection when the same selector used for development leaves the test
unselected. A function body edit leaves saved results intact when its declared
promise and tracked test inputs are unchanged. A changed promise
also selects direct callers’ guards. Test edits and declared input or fixture
changes use the same selection rules. A relevant environment change calls
for the graph’s canary and keeps eligible green results. A newer failure
still leaves a gap if the selector finds that failure applies to the current
candidate.
A failure or an unsupported skip on a required file leaves it unpassed.
Keep written skip reasons and the existing Security Review requirement for
protected skips. The Mac requires every independent security-family file to
have at least one passing test and allows only the exact opposite-host IDs
named in the native policy for skips in those files.

For other protected cases, the Security Review records the exact host, test
identity, reason and source predicates before the allowance is added to
[`graph_release.py`](../tools/graph_release.py). A skip for a missing tool or
an unverified condition stays a gap.

For the release, confirm that all three required host graphs are green for
the release inputs. Keep the verdicts, including each platform, interpreter,
file and case counts, exact skips with reasons, and prior commits reused.
If a host lacks a passing verdict, the cut waits unless the Maintainer
authorizes a named exception in the release notes with a repair owner and
restart condition. At the cut, each host also runs the
[shuffled release spot check](../../release/RELEASE_PROCESS.md#shuffled-release-spot-check)
as quality control. The graph verdicts supply the test evidence.
The signed prior-anchor verifier and the independent security and release
checks have their own triggers.
