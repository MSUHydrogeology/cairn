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
