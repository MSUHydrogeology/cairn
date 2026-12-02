# Plan: Say "graph", not "board", for the test graph

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-graph-not-board.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/conventions.md, dev/rules/planning-board.md

Proposed paths: `tests/graph_accepted.txt`

## Build summary

The test graph tools will say "graph" in every message, help string, doc and comment, write `graph-<platform>.json` and read `tests/graph_accepted.txt`, while still reading both old names.

Terms are the proposal's; where its Response differs from its first text, the Response governs. The *stub* is the old `board-<platform>.json` rewritten with a format number above any older tool code reads. The Maintainer's Decision: "Accept, with the stub (Recommended)". Tier: standard.

**Order.** Start only after plan review. Step 3's code-review fix (the v0.9.1 graph fixes plan, `dev/plans/2026-12-02-v091-graph-fixes.md`) landed at `399a02ed`; it edited the same two files, `dev/tools/test_graph_run.py` and `tests/test_test_graph_port.py`, so re-read both at the new HEAD before C1; the line numbers below were read at `5f2d7b82` and will have moved.

## What exists

- Source: `templates/modules/default-on/test_graph*.py` and `graph_release.py`; `dev/tools/` holds verbatim copies (`InstallSpec(..., verbatim=True)` in `install/_scaffold/config.py`). Copy, never hand-edit the second one, then sync the lockfile hashes as the board plan did.
- `_BOARD_NAME` (line 118) is the one name of the results file. Uses: read (630), write (950, 1036), existence checks (2438, 3116, which decide "a new store"), and the old-folder import (1025, 1068-1077, which stays on the old name inside `promise-board/`).
- `_store_blob_references` (871-900) globs `board-*.json`, returns None (no pruning) on an unreadable file or a format outside `_READ_FORMATS`; `_MAX_PLATFORM_BOARDS = 16` counts files; `_reject_newer_board` (577) is the message older code prints for a higher format.
- `_read_accepted` (3897) reads `_ACCEPTED_NAME` with plain-file, 64 KiB, UTF-8 and line checks. `dev/tools/test_graph.py` already refuses the old `tool.test_board` key (3311-3314): the model for the both-names refusal.
- Counting command, from the proposal: `ast` and `tokenize` over `dev/tools/test_graph*.py` and `graph_release.py`, counting string constants matching `board`. Baseline: 26 messages in `test_graph_run.py`, 4 help strings in `test_graph_plugin.py`.

## The work

Edit the templates, then copy to `dev/tools/`. Functional prose by exact replacement. Internal names stay.

**C1. Messages and prose.** Reword the 26 message strings, 4 help strings, and the docstrings and comments in the five graph files (37 + 12 in `test_graph_run.py`; 3, 1, 1, 1 elsewhere) from "board" to "graph". Backticked identifiers keep their names. Names stay: `promise-board`, `promise-board-4`, `board-*` patterns, the plugin's `board…` result keys, `tool.test_board` text in `test_graph.py`. Then update the test lines that assert reworded text (search all `tests/` for each of the 26 strings, not a few phrases).

**C2. Results file with the stub.** New `graph-<platform>.json` name; one helper returns per platform the file to read: the graph file if valid, else the old file. Reads (630), existence checks (2438, 3116: "neither name exists") and scans (871-900, counted once per platform against `_MAX_PLATFORM_BOARDS`, a stub skipped when its platform has a valid graph file) use it. The write replaces `graph-<platform>.json` first and only after that succeeds rewrites `board-<platform>.json` as the stub (format above `_READ_FORMATS`); a failure in between leaves the old file valid. The stub deletes nothing. The old-folder import keeps its old name. The file's own format number does not change.

**C3. Accepted-files list.** `_read_accepted` reads `tests/graph_accepted.txt`; only the old name present: read it and print `rename tests/board_accepted.txt to tests/graph_accepted.txt`; both present: refuse naming both. Same checks on either name. `git mv tests/board_accepted.txt tests/graph_accepted.txt` in Cairn.

**C4. Docs.** `tests/README.md` line 58 and any mention in `dev/modules/test-graph.md`; reword `CHANGELOG.md` line 46 and add one Unreleased entry: names changed, old names still read, the old results file becomes a stub so a downgrade stops with "newer tool code", old-name reads end when the results-file format number next changes, and modflow_tools renames its `tests/board_accepted.txt` on upgrade. Doctrine surface: none (`docs/methodology/` "board" lines mean `dev/PLANNING.md`); descriptive layer only.

## Scope check

Same as the accepted proposal, with its Response (stub, per-platform reads, both-name store checks, removal at the next format change). Nothing dropped.

## Shown working

- Counting command reports 0 message strings and 0 help strings containing "board" in the five files, in both copies.
- New tests, one each, in `tests/test_test_graph_port.py`: after a write the old name holds a stub above `_READ_FORMATS` and the graph file reads; a store with only `board-<platform>.json` is read, does not trigger the old-folder import, and counts once; both accepted-files names refuse, and the old name alone reads with the warning.
- `cmp` of each template and its `dev/tools` copy shows no difference.
- Run through the test graph after the fix lands: `python -B dev/tools/test_graph_run.py run --files tests/test_test_graph_port.py` plus the files C1 touches, with the `cairn` environment; plain `pytest` for the runner's own `dev/tools/test_graph*.py` files, command and result recorded. Ask the Maintainer before any run over ten files. Prose gates on C4: `claim_check.py` (capture the exit code), `tests/check_cairn.py`, `link_check.py`.
- Not shown: an older tool run against a stub (read from the code only), and Windows.

## Plan review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

**Verdict**: REVISE. The plan delivers the accepted proposal and its Response (stub, per-platform reads, both-name checks), but C2 breaks on the code at `399a02ed`: a stub can be read as if it were a real graph file, and the new step 3 status text reads the old name directly and is not listed. I read the plan at `7ea90045` and `dev/tools/test_graph_run.py` at `399a02ed`. I ran no graph and no pytest; I ran one `ast` and `tokenize` count over the graph files.

1. **A stub can be taken for a newer graph.** C2 says the helper returns "the graph file if valid, else the old file". If `graph-<platform>.json` is damaged, the old file is the stub (format above `_READ_FORMATS`). `read_board(..., refuse_newer=True)` then raises `_reject_newer_board`, and `_board_file_reason` prints "written by newer tool code (format N); use that code". That is false: the tool is current and the graph file is merely bad. State that the helper never falls back to a file it recognises as a stub, so a bad graph file reads as an empty graph, as today. Add a test: bad graph file plus stub gives an empty board and no "newer tool code" text.
2. **The stub is not defined.** C2 gives "a format number above any older tool code reads" and nothing else. Name the number and the body. `FORMAT` is 11 and the next format change makes it 12, so a stub at 12 would then look like a valid format. Pick a number that cannot meet `FORMAT` soon, or mark the stub with a key the new code tests, and say how the removal at the next format change deletes or ignores it. CHANGELOG says old-name reads end "when the format number next changes"; tie that to the same rule.
3. **Step 3's status text is missing from C2.** `_board_file_reason` (line 1038 onward) says "no graph file is stored for this host", "the graph file cannot be read ..." and "written by newer tool code (format N)". It reads `_BOARD_NAME` at line 1036, which the plan lists as a write site (950, 1036); 1036 is a read, and the writes are 950 and the two `_reject_newer_board(_read_json(pathBoard, ...))` calls at 976 and 980. All three must go through the helper. Otherwise `status` on a store holding only `board-<platform>.json` says "no graph file", and on a stub says "newer tool code". Add `_board_file_reason` and `_older_board_note` (line 1025; it stays on the old folder) to the C2 site list, and a test of the three texts on old-name-only, graph-plus-stub and bad-graph-plus-stub stores. Line numbers in the plan have moved (`_reject_newer_board` is now 573, `_read_accepted` 3896); the plan already says so, so cite function names instead.
4. **Generation token path.** Format 11 stores a random `generation`; a run keeps the token it launched on and publishes only if the stored one matches (`_generation_refusal`, `_launch_generation`). With the old name read as a fallback, the first write must carry the old file's token (or the format-10 token `_tokenless_generation` makes) into the new graph file unchanged. If it did not, a run launched before the first write would be refused as "replaced". Add one test: a run launched on an old-name-only store publishes, and the graph file holds the same token.
5. **The count check cannot read zero.** "0 message strings and 0 help strings containing board" conflicts with C1, which keeps `promise-board`, `board-*` and the `board…` keys. I counted non-docstring string constants containing "board" at 399a02ed: 31 in `test_graph_run.py` (the plan says 26 messages), 15 in `test_graph_plugin.py` (the plan says 4 help strings), 4 in `test_graph.py`, 0 elsewhere. Docstring constants match the plan (37 in the runner; 3, 1, 1, 1 in `test_graph_certify.py`, `test_graph.py`, `test_graph_plugin.py`, `graph_release.py`), comments 12. I cannot tell which 5 and 11 extras are kept names. Replace the check with a listed set of kept strings (name, count) and say the count of everything else is 0.
6. **Plan 2's skip-mark messages need no edit.** The five texts (lines 3154, 3998, 4007, 4017, 4335: "left out by this platform's skip mark") contain no "board"; the plan can say so in one line so no one rewords them. The step 3 refusal texts already say "graph file" and become true once C2 lands; the neighbours that still say "board file name" (line 968) and "the board was written by newer tool code" (line 577) are in C1's list.

**Foundations** (one line each):

1. **What already exists?** `_board_file_reason` and the old-folder note exist and are missed (findings 1, 3); the `tool.test_board` refusal is the right model for C3.
2. **Is the arc complete?** No: the stub's number and recognition, the status text and the token carry-over are open. C3, C4 and the lockfile sync are covered.
3. **Is there a simpler set of changes?** No for the aim after the Decision. Findings 1 and 2 are cheaper if the stub has a marker key than if code guesses from the format number.

**Does any rule weaken or disappear?** No. C3's both-name refusal adds a refusal for a local file that the project's own user controls; the threat-model question is answered by the proposal (a rename is an upgrade step, not an attack surface). Length: 803 words, under the 1,000 target; findings 1 to 5 add about 100.

**Not checked:** an older tool against a stub, Windows, the lockfile sync, `claim_check.py` on this file.
