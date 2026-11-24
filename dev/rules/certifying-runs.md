# Certifying runs

<!-- promises: Defines when Cairn certifies a committed candidate and how named gaps receive evidence. -->

Cairn certifies a committed candidate from the test graph. Run this procedure
before a push when required, before re-anchor, before a release cut, or when
the Maintainer asks. Use Python 3.13 and a checkout with exactly the committed
files. Graph certification verifies the files and refuses local extras.

```sh
python -B dev/tools/test_graph_run.py certify --release
```

The command reports required files, retained outcomes and named gaps without
running tests. The independent roster includes the complete Mac set and the
Linux and Windows selections from `tests/tier_inventory.py`. Fill a named
gap with `python -B dev/tools/test_graph_run.py run --certification --files`
followed by the required file paths. Group only the gaps you need to resolve.
The runner collects exact cases and records eligible outcomes. A plain graph
pass remains development evidence until its release receipt is established.
Only the Maintainer may call for an exceptional whole-suite run.

Keep a receipt from an earlier run when the graph can verify its original
candidate, actual host, interpreter, collection and unchanged relevant
inputs. The graph reports gaps where it cannot establish that relationship.
A failure or an unsupported skip on a required file leaves it unpassed.
Keep written skip reasons and the existing Security Review requirement for
protected skips. The Mac requires every independent security-family file to
have at least one passing test and allows only the exact opposite-host IDs
named in the native policy for skips in those files.

For other protected cases, the Security Review records the exact host, test
identity, reason and source predicates before the allowance is added to
[`graph_release.py`](../tools/graph_release.py). A skip for a missing tool or
an unverified condition stays a gap.

For the release, collect all three host verdicts for the same full commit.
Record each platform, interpreter, file and case counts, exact skips with
reasons, and prior commits reused. If a host lacks a passing verdict, the
cut waits unless the Maintainer authorizes a named exception in the release
notes with a repair owner and restart condition. The signed prior-anchor
verifier, the separately triggered strict native reports and join, and the
remaining release checks retain their own requirements.
