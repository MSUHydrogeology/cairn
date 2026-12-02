# v0.9.1 graph fixes: keep good results, say why, and stop false failures

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Decision summary

Fix seven small problems in the test graph and its tests so a good run is not thrown away and a failure says why: keep results from workers that survived a crash, name the reason a stored board is refused, let `init` find tests outside `tests/`, add a restart token that closes the gap in #106, ignore comments and blank lines when hashing, delete the unused blob-writing code, and give timing-free tests generous time limits. Nothing here changes what a promise is or which tests run for an edit; the design stays as in the [promise-graph note](../strategy/2026-11-30-claude-the-promise-graph.md).

## Context

The v0.9.1 board (step 3) lists these items; the evidence is issues #107 sections 3, 12 and 13, #106, and the Maintainer's 2026-12-01 orders. Each is a defect or a cost, not a new feature. I read both issues as data and the code named below; I ran no graph and no pytest. Two board items I could not tie to code: I found no "v0.9.0 waiver" in the repository, the release notes I could reach or the tools (see Alternatives and the open question below).

## Proposal

All edits are to `dev/tools/test_graph.py` and `dev/tools/test_graph_run.py` and their byte-identical twins under `templates/modules/default-on/`, plus tests in `tests/test_test_graph_port.py`.

1. **Keep results from surviving xdist workers (#107 s12).** Today `test_graph_run.py` returns "an xdist worker did not report the complete, consistent collection and origin" and records nothing. In the reported run, 7,147 tests passed and 6 failed after one worker was replaced, yet no result was kept, and a 20-minute run was repeated serially. Change: when a worker is lost, record each test file whose every test result arrived and passed on a worker that reported a consistent collection; name each file left unrecorded, with the reason. A lost worker's files are never recorded green. Anything else inconsistent (wrong distribution mode, unrequested xdist work) still discards the run.
2. **Say why a stored board is refused (s13).** `_valid_board` returns a yes or no. Make it return the first rule that failed, and have `status` print it instead of "the board is empty". The board's contents are still refused as before.
3. **`init` with tests outside `tests/` (s3).** `init_table` requires a root `tests/`. Change: use pytest's `testpaths` when set; refuse a `tests/` folder that holds no tracked file (the adopter's leftover held only `__pycache__`). I do not add a new option; `testpaths` is the setting adopters already have.
4. **Generation token (#106).** Write a random token when a graph file is created. The run records it at launch (`pending` gains a `generation` key); publication refuses a run whose token differs from the graph's. This catches every restart, including one whose sequence has passed the launch value. A graph without a token gets one at its next write, so no old board is refused for lacking it. The sequence check stays.
5. **Hash keys without comments and blank lines.** `_test_hash` hashes the whole file apart from the module docstring. Hash instead the file's token stream with comments and blank lines removed (keeping a `coding:` line in the first two lines), for test files and for body-edit keys of code files. A comment edit then makes no test stale. It uses `tokenize`, not `ast.dump`, so keys do not change with the Python version. A real code change, including a string, still changes the key. Cost: every saved key changes once, so every saved result is stale once; the plan refreshes the hosts' stores as it already does before archive.
6. **Remove the dead blob-writing code.** `write_blob` is called only by tests; `guard_history_may_overlap` only by its definition and the unused-definition whitelist in `tests/quality_gate_unused_def_whitelist.py`. Delete both, `_BLOBS_MADE` and the tests that exist to exercise them, in the tool and its twin. Reading an existing store is not changed. The "v0.9.0 waiver" is unresolved: I ask the Maintainer to name it (see Signals).
7. **Generous test time limits.** Two Windows files failed on time while three hosts shared the Mac's 14 cores, and passed alone. In `tests/security/test_git_read.py`, raise each timeout whose test is not about timing; leave those that assert a timeout fires (the 0.15 and 0.2 second limits, the "hang" controls). `tests/test_upgrade.py` runs v0.7 code that fixes `git --version` at 10 seconds; do not edit that code, rerun instead. **`test_git_read.py` has test IDs listed in `tests/security_manifest.py`, so it is among the tests exempt from the promise-only cut** ([protected surfaces](../rules/protected-surfaces.md)): the plan changes only numeric limits, adds, removes and renames no test ID, and says so in its commit; a Security Review is not needed for a larger limit, because no check is cut.

What could go wrong: item 1 records a file whose tests ran on a replaced worker in a state we cannot see; the rule above (every result reported, consistent collection) is the guard. Item 5 could hide a change that lives in a comment, such as a `# noqa` or type pragma; those change no behavior the graph promises. Continuing burden: item 4 adds one field; item 6 removes more code than items 1 to 5 add, in line with anchor 17.

## Rationale

Each item removes a place where the graph discards good evidence (1, 5), hides why (2), refuses a valid project (3), leaves a known gap in the release record (4), keeps unused code (6), or fails on a busy machine for a reason unrelated to the test (7). Together they make the store fill more reliably, which the promise-graph note names as the first failure in Cairn.

## Alternatives considered

Do nothing: the store stays hard to fill; the #106 gap is non-blocking but real. Fold items into the step 4 guard audit: that audit changes what tests guard, a different risk. Hash comments only for test files: leaves code-file comment edits triggering reruns. Add a `--tests` option to `init`: more surface than `testpaths`. Keep `write_blob` for the planned no-tree-state design: the note's item 4 removes stored snapshots, so no writer is needed.

## Documentation / doctrine surface

`dev/rules/testing.md` gains one sentence on the lost-worker rule and the unrecorded list. `dev/modules/test-graph.md` and its template twin describe `init`'s `testpaths` use. CHANGELOG gets the user-visible items (1 to 4). No doctrine under `docs/methodology/` changes. Doc tier home: deliberation in `dev/`, description in the module page.

## Evidence / verification plan

Measured: the #107 s12 numbers above (from the issue, not reproduced by me); the dead-code call sites by `grep` on the tree at `2de3f3c2`, with the known positive that `write_blob` is found in `tests/test_test_graph_port.py` (negative search checked against that). Not measured: how many saved keys item 5 changes, how many `git_read` timeouts are not timing checks (the plan lists them by line).

Checks: new tests in `tests/test_test_graph_port.py` for a simulated lost worker, a refused board's reason, `init` with `testpaths` and with an empty `tests/`, and a restarted graph with a climbed sequence; a comment-only edit leaving a key unchanged and a code edit changing it. Each plan closes with the selector's graph run on the available hosts, approved by the Maintainer by file count. No scientific result is touched, so no expected-value check applies. Not run: any graph run or pytest, at this stage.

## Signals the change is wrong

A lost-worker file recorded green that later fails; a comment-only edit that hid a real change; a release record refused because an old graph had no token; a timing test that stopped failing when its code broke. Open question for the Maintainer: what is the "v0.9.0 waiver" (board step 3)? Without a name it is out of this proposal.
