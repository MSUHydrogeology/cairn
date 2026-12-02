# Plan: Say "graph", not "board", for the test graph

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-graph-not-board.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/conventions.md, dev/rules/planning-board.md

Proposed paths: `tests/graph_accepted.txt`

## Build summary

The test graph tools will say "graph" in every message, help string, doc and comment, write `graph-<platform>.json` and read `tests/graph_accepted.txt`, while still reading both old names.

Terms are the proposal's; where its Response differs from its first text, the Response governs. The *stub* is the old `board-<platform>.json` rewritten with a format number above any older tool code reads. The Maintainer's Decision: "Accept, with the stub (Recommended)". Tier: standard.

**Order.** Start only after plan review. Step 3's code-review fix (the v0.9.1 graph fixes plan, `dev/plans/archive/2026-12-02-v091-graph-fixes.md`) landed at `399a02ed`; it edited the same two files, `dev/tools/test_graph_run.py` and `tests/test_test_graph_port.py`, so re-read both at the new HEAD before C1; the line numbers below were read at `5f2d7b82` and will have moved.

## What exists

- Source: `templates/modules/default-on/test_graph*.py` and `graph_release.py`; `dev/tools/` holds verbatim copies (`InstallSpec(..., verbatim=True)` in `install/_scaffold/config.py`). Copy, never hand-edit the second one, then sync the lockfile hashes as the board plan did.
- `_BOARD_NAME` is the one name of the results file. Uses, by function: `read_board` (read), `write_board` and its two `_reject_newer_board(_read_json(pathBoard, ...))` calls (write), `_board_file_reason` (the `status` text: "no graph file is stored for this host", "cannot be read", "written by newer tool code"), the new-store checks in the run and certify entry points, and the old-folder import and `_older_board_note`, which look inside `promise-board/` and stay on the old name.
- `_store_blob_references` globs `board-*.json`, returns None (no pruning) on an unreadable file or a format outside `_READ_FORMATS`; `_MAX_PLATFORM_BOARDS = 16` counts files; `_reject_newer_board` prints the message older code shows for a higher format; `_generation_refusal` and `_launch_generation` keep the format 11 restart token.
- `_read_accepted` reads `_ACCEPTED_NAME` with plain-file, 64 KiB, UTF-8 and line checks. `dev/tools/test_graph.py` already refuses the old `tool.test_board` key (the `tool.test_board` check in the pyproject reader): the model for the both-names refusal.
- Counting command, from the proposal: `ast` and `tokenize` over `dev/tools/test_graph*.py` and `graph_release.py`, counting string constants matching `board`. Baseline at `399a02ed`: 31 non-docstring strings in `test_graph_run.py`, 15 in `test_graph_plugin.py`, 4 in `test_graph.py`, 0 elsewhere; docstring and comment counts as in C1.

## The work

Edit the templates, then copy to `dev/tools/`. Functional prose by exact replacement. Internal names stay.

**C1. Messages and prose.** Reword the 26 message strings, 4 help strings, and the docstrings and comments in the five graph files (37 + 12 in `test_graph_run.py`; 3, 1, 1, 1 elsewhere) from "board" to "graph". Backticked identifiers keep their names. Kept strings, a closed list: in `test_graph_run.py` 6 (`promise-board-4`, `promise-board`, `board-` twice, `board-*.json`, `board_accepted.txt`) and the 26 messages are reworded; in `test_graph_plugin.py` the 11 `board…` result keys stay and 4 help strings are reworded; in `test_graph.py` the 4 `test_board` strings stay. The step 3 skip-mark texts ("left out by this platform's skip mark") hold no "board" and need no edit; its refusal texts already say "graph file". Then update the test lines that assert reworded text (search all `tests/` for each of the 26 strings, not a few phrases).

**C2. Results file with the stub.** New `graph-<platform>.json` name. One helper returns, per platform, the file to read: the graph file if present, else the old file, and **never an old file it recognises as a stub**, so a bad graph file reads as an empty graph, as today, and never as "newer tool code". It serves `read_board`, `write_board`, `_board_file_reason` (all three texts), the new-store checks ("neither name exists") and `_store_blob_references` (once per platform against `_MAX_PLATFORM_BOARDS`; a recognised stub is skipped when its platform has a graph file). The old-folder import and `_older_board_note` keep the old name.

*The stub.* Body: `{"format": 99, "movedTo": "graph-<platform>.json"}`. Format 99 is above any format older code reads and far above `FORMAT` (11), so the next format change cannot reach it; older code stops at the `format` check with its "newer tool code" message before any other check. A stub is recognised by exactly that key set with `movedTo` equal to the expected name; a real graph file never holds `movedTo`. At the removal event (the results-file format number next changes) the old-name read is deleted; a stub left on disk stays inert and still stops older code.

*Write order.* The write carries the stored `generation` token (or the one `_tokenless_generation` makes for an old file) into the new graph file unchanged, replaces `graph-<platform>.json` first, and only after that succeeds rewrites the old file as the stub. A failure in between leaves the old file valid. The stub deletes nothing. The file's own format number does not change.

**C3. Accepted-files list.** `_read_accepted` reads `tests/graph_accepted.txt`; only the old name present: read it and print `rename tests/board_accepted.txt to tests/graph_accepted.txt`; both present: refuse naming both. Same checks on either name. `git mv tests/board_accepted.txt tests/graph_accepted.txt` in Cairn.

**C4. Docs.** `tests/README.md` line 58 and any mention in `dev/modules/test-graph.md`; reword `CHANGELOG.md` line 46 and add one Unreleased entry: names changed, old names still read, the old results file becomes a stub so a downgrade stops with "newer tool code", old-name reads end when the results-file format number next changes, and modflow_tools renames its tests/board_accepted.txt on upgrade. Doctrine surface: none (`docs/methodology/` "board" lines mean `dev/PLANNING.md`); descriptive layer only.

## Scope check

Same as the accepted proposal, with its Response (stub, per-platform reads, both-name store checks, removal at the next format change). Nothing dropped.

## Shown working

- The counting command, in both copies, reports in each file only the kept strings listed under C1 and 0 docstring or comment lines saying "board" for the graph.
- New tests, one each, in `tests/test_test_graph_port.py` (the first three are the review's): a bad graph file plus a stub reads as an empty graph with no "newer tool code" text; `status` gives the right text on an old-name-only store, a graph-plus-stub store and a bad-graph-plus-stub store; a run launched on an old-name-only store publishes and the graph file holds the same generation token; and after a write the old name holds a stub above `_READ_FORMATS` and the graph file reads; a store with only `board-<platform>.json` is read, does not trigger the old-folder import, and counts once; both accepted-files names refuse, and the old name alone reads with the warning.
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

## Response -- Claude (Developer) -- 2026-12-02

Responds to the plan review at a86f8688. The Build summary, What exists, The work and Shown working above are rewritten in place.

1. **Stub taken for a newer graph (accepted).** The helper never falls back to an old file it recognises as a stub. Test added: bad graph file plus stub reads as an empty graph with no "newer tool code" text.
2. **Stub undefined (accepted).** Body `{"format": 99, "movedTo": "graph-<platform>.json"}`. The marker is the key `movedTo`, which no real graph file holds; the number 99 cannot meet `FORMAT` at its next change. Removal: the old-name read is deleted at the next results-file format change; a leftover stub stays inert. CHANGELOG states the same rule.
3. **Status text (accepted).** `_board_file_reason` and the new-store checks go through the helper; `_older_board_note` stays on the old folder. Sites are cited by function name. One test of the three texts on old-name-only, graph-plus-stub and bad-graph-plus-stub stores.
4. **Generation token (accepted).** The first write carries the old file's token (or the `_tokenless_generation` one) into the graph file; test: a run launched on an old-name-only store publishes with the same token.
5. **Count check (accepted).** Replaced by a closed kept-strings list under C1, with the baseline from the review (31, 15, 4) at `399a02ed`. I did not re-run the count; the implementer does at the start of C1 and records it.
6. **Skip-mark texts (accepted).** One line under C1 says they need no edit.

No blocking finding is open; status set to ready-to-implement.

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

**Verdict**: ACCEPT. Four small findings, none blocking. I read `96fb529f`, `4c398b00`, `4f333024` and `fba7e6bd` in a scratch worktree at `fba7e6bd`. I ran only `tests/test_test_graph_port.py` by `-k` (stub, accepted-files, both-names, old-name, bad-graph, graph-file selections: 5 passed, cairn environment), one `ast`/`tokenize` count, `cmp` of the copies, and a small probe script on a temporary folder. I ran no graph and did not run an older tool against a stub (read from the code only).

What holds, from the code:

- **Stub never read as a graph.** `_results_path` returns the graph path whenever the old file passes `_is_stub` (exact keys `format`, `movedTo`; `movedTo` equal to the graph name; format 99). `read_board`, `write_board` (both `_reject_newer_board` calls), `_board_file_reason` and `_store_blob_references` all go through it. The test `test_a_bad_graph_file_beside_a_stub_reads_as_an_empty_graph` covers a damaged graph file and a `{"format": 11}` one; neither says "newer tool code". I probed a stub whose `movedTo` names another file: `_is_stub` says False, so it reads as an unknown newer file and is refused with "newer tool code", which is the safe direction.
- **Stub deletes nothing; older code refuses it.** `_write_stub` runs only after `os.replace` of the graph file succeeded, skips a folder or an existing stub, and swallows `OSError` so a failure leaves the old file valid. It overwrites only the old file's content, whose graph the new file already holds. Format 99 is above `FORMAT` (11), so the `version > FORMAT` check in `_reject_newer_board` and the `_READ_FORMATS` check in `_store_blob_references` stop older code (the same two checks that stop it for format 12; read, not run).
- **Generation token.** `read_board` reads the old file when no graph file exists; a format 11 token comes through unchanged, a format 10 or snapshot file gets `_tokenless_generation` of its stored text, the same value every read. `write_board` stores `fresh`, so the graph file holds that token. `test_a_write_on_an_old_name_only_store_keeps_the_token_and_leaves_a_stub` asserts the stored token equals the launched one and `_generation_refusal` is empty. Good.
- **Per-platform count.** `_store_blob_references` builds the platform set from both globs, so a platform with both names counts once; the test fills 15 such platforms plus own (16, allowed) and a 17th old-name-only one (returns None). The own platform's old file is skipped by the graph-name comparison, correctly. An unreadable file for a platform still returns None (no pruning), as before.
- **The implementer's skip of a stub-only platform** (graph file absent, old file a stub): its blobs are named by nothing readable, the writer lock is shared, and a skipped stub still takes one of the 16 slots (conservative). I judge the choice sound. It is the one new branch with no test (finding 1).
- **Messages.** Count over `dev/tools/test_graph*.py` and `graph_release.py`: non-docstring strings containing "board" are 6 in `test_graph_run.py` (the five kept names plus the `board-` prefix in the new `_results_names`), 11 result keys in `test_graph_plugin.py`, 4 `test_board` strings in `test_graph.py`, 0 elsewhere. No printed message says board; the docstring and comment hits left are identifiers (`board_report`, `merge_run board`), earlier-name references, or the `promise-board` store names. The four templates match their `dev/tools` copies (`graph_release.py` has no template, as in the plan).
- **C3 and C4.** `_read_accepted` refuses both names, reads the old one with the rename line on `err`, and applies the same checks to either (test shown above). `tests/graph_accepted.txt` is a pure rename. CHANGELOG states the rule the plan asked for. `af6e2bd0` repointed the citations.

**Findings**

1. **The stub-only branch has no test.** `test_a_platform_with_both_names_counts_once_against_the_file_limit` has graph-plus-stub and old-name-only platforms, not a stub with no graph file (`_store_blob_references` `continue` after `_results_path`). Satisfier: a test where `board-zz.json` is a stub for `graph-zz.json`, which is absent, and the result is the own set (probe result today: `set()`); guard.
2. **A fresh store also gets a stub.** `_write_stub` has no "old file exists" check, so the first write on a store that never had `board-<platform>.json` creates one (probe: created). This is not in the plan or CHANGELOG ("turns the old file into a stub"). It is harmless and arguably good, since older code then stops instead of starting a second graph, but it is unplanned. Satisfier: either one CHANGELOG clause ("the first write leaves a stub under the old name, new store or not"), accept, or an `os.path.lexists(pathOld)` test in `_write_stub`; the Developer picks and says which in the closeout.
3. **A stub-only store skips the old-folder import.** `_results_exist` is true when only a leftover stub is present (graph file deleted by hand), so `run` does not try the `promise-board/` import and reads an empty graph. It needs a deleted graph file beside a stub, a rare state. Satisfier: `wontfix` with that reason, or have `_results_exist` ignore a recognised stub.
4. **Commit text counts.** The C1 commit says 5 kept strings in `test_graph_run.py`; `4c398b00` added a sixth (`board-` in `_results_names`). The plan's "closed list" under C1 should say 6. Satisfier: one-line plan edit at closeout; accept.

**Falsify attempts:** damaged graph file beside a stub (read as empty, no newer-code text); mismatched stub (refused as newer, safe); stub-only platform (skipped, no error); fresh store (stub created, finding 2). Nothing weakened: no check, refusal or limit was removed; `_MAX_PLATFORM_BOARDS` still counts files per platform and both-name refusals only add refusal.

**Not checked:** an older tool against a stub, Windows (`os.replace` over an open old file), the full test file, the graph run through the plan's "Shown working" command, `tests/check_cairn.py` on this tree.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.

## Plan costs

Saved Meter report age 400 min. Overall coverage is unknown. Recent attribution recovery was partial. 7870 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
