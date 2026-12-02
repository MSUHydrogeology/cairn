# Say "graph", not "board", for the test graph

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (template Python); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Working tree and commits"

Proposed paths: `tests/graph_accepted.txt`

## Decision summary

Rename the test graph's "board" wording so "board" means only `dev/PLANNING.md`: every message the graph tools print, the graph docs and changelog, the results file (`board-<platform>.json` becomes `graph-<platform>.json`) and the accepted-files list (`tests/board_accepted.txt` becomes `tests/graph_accepted.txt`). The graph tools still read both old names, and the old accepted-files name prints a rename warning. After a successful write of the new results file, the old file is rewritten as a higher-format stub, so older tool code stops with its existing "newer tool code" message instead of pruning blobs. The old-name reads end when the results-file format number next changes. Internal function and variable names do not change.

## Context

The Maintainer (chat, 2026-11-30): "let's use the word 'graph' instead of 'board'. Because 'board' is the PLANNING board." On 2026-12-02 they repeated it ("Board is only PLANNING") and, offered a choice of scope, picked "Messages, docs, file names (Recommended)" verbatim. The words came from modflow_tools (`promise board`, `test board`), where the same tool is called the board.

Today a sentence such as "the board is empty" can mean either file. Counts, from the commands under Evidence (macOS, 2026-12-02, HEAD 5f2d7b82):

| Site | Count |
|---|---|
| Messages in `dev/tools/test_graph_run.py` that print or raise "board" | 26 of 31 quoted strings (the other 5 are names: `promise-board-4`, `promise-board`, `board-`, `board-*.json`, `board_accepted.txt`) |
| Help text in `dev/tools/test_graph_plugin.py` ("promise board plugin") | 4 of 15 (the other 11 are result keys such as `boardPlugin`, which stay) |
| Docstrings and comments in the graph tools | 37 + 12 (`test_graph_run.py`), 3 (`test_graph_certify.py`), 1 each (`test_graph_plugin.py`, `graph_release.py`, `test_graph.py`) |
| Copies | `templates/modules/default-on/` holds byte-identical copies of the six tool files (`cmp` on `test_graph_run.py` agrees), so each count applies twice |
| Docs | `tests/README.md` line 58; `CHANGELOG.md` line 46 (Unreleased) |
| Tests that quote old text or names | 18 lines in `tests/test_test_graph_port.py` name `board-<platform>.json` or `board_accepted`; 151 of its lines contain "board" in all (mostly identifiers, which stay), and the plan sorts out which assert message text |

modflow_tools has `tests/board_accepted.txt` today and no `graph_accepted.txt`.

## Proposal

1. **Messages and prose.** Reword each printed message, help string, docstring and comment so "board" becomes "graph" or "graph file" (for example "the graph is empty", "old graph not imported"). Backticked identifiers in docstrings keep their names. Past changelog entries stay as written; one new Unreleased entry states the rename, and line 46 is reworded.
2. **Results file.** The tools write `graph-<platform>.json`. A platform's file is read from the new name, else from `board-<platform>.json`, using the same validity checks. The next write creates the new file and leaves the old one in place, never deleted (the store move to `test-graph/` did the same). Scans of other platforms' files, including blob pruning, read both patterns so a blob is never dropped because only one name was read. The file's format number does not change.
3. **Accepted-files list.** `certify` reads `tests/graph_accepted.txt`; if only `tests/board_accepted.txt` exists it reads that and prints a warning: `rename tests/board_accepted.txt to tests/graph_accepted.txt`. If both exist it refuses, as it does for `tool.test_board` plus `tool.test_graph` in `pyproject.toml` today. The same plain-file, size and line checks apply to either name. Cairn renames its own 4-line file with `git mv`.
4. **Unchanged.** Function and variable names (`board_report`, `_BOARD_NAME`, `read_board` and the rest), the result keys the plugin passes between workers, `promise-board`/`promise-board-4` (names of old folders on disk), and everything about `dev/PLANNING.md` and `dev/tools/board.py`.
5. **Both copies.** `dev/tools/` and `templates/modules/default-on/` change together, so adopters get the same behaviour on upgrade. modflow_tools adopts the new names on its next upgrade; its old file keeps working and shows the warning until renamed.

**What could go wrong.** A checkout of older tool code sharing the same git directory (a worktree not yet updated) does not look for `graph-*.json`; its pruning could delete blobs that only the new file names. The Maintainer's trees update together, so I accept this and name it; the plan should say so in the changelog entry. A second risk: a missed message site. The plan re-runs the counting command and expects the 26 and 4 to reach 0.

**Cost to keep.** Two read paths for the old names, with no removal date. The reviewer may prefer a removal release; I would set it when the next format change happens.

## Rationale

One word per thing, chosen by the Maintainer. Keeping internal names avoids a rename of about 300 identifiers across two copies and 150 test lines for no reader benefit.

## Alternatives considered

- Do nothing: leaves two meanings for "board" in prints the Maintainer reads.
- Messages and docs only, keep the file names: the Maintainer asked for the file names too.
- Rename identifiers as well: the Maintainer chose not to.
- Move the old file instead of leaving it: older worktree code would then see an empty graph and rerun everything.

## Documentation / doctrine surface

Graph docs and changelog as listed (governing and descriptive layers: `tests/README.md`, `CHANGELOG.md`; the graph module pages hold no "board" wording today). No doctrine under `docs/methodology/` changes; its "board" lines mean `dev/PLANNING.md`. `dev/rules/planning-board.md` is unchanged.

## Evidence / verification plan

Counting commands (read-only, run 2026-12-02):

- Strings, docstrings and comments: `python3 -c` over `ast` and `tokenize` for each file in `dev/tools/test_graph*.py` and `graph_release.py`, counting string constants matching `board` (case-insensitive), split by docstring and non-docstring, plus comment tokens. Known positive: it reports 31 strings in `test_graph_run.py`, which matches a hand listing of the same file.
- Tests: `grep -n -i "board_accepted\|board-" tests/test_test_graph_port.py | wc -l` gives 18.
- Copies: `cmp dev/tools/test_graph_run.py templates/modules/default-on/test_graph_run.py` gives no difference.

Not run: any graph command or pytest (orders for this step). After implementation, the plan names: the counting command at 0 message sites; prose gates (`claim_check`, link, neutrality) on the docs; one test that an old `board-<platform>.json` and an old `board_accepted.txt` are still read, with the warning, and one that both names present refuses. No scientific result is touched.

## Signals the change is wrong

A reader still sees "board" in a graph message; a graph run on modflow_tools forgets its recorded results (the old file was not read); a blob goes missing after a mixed-version run.

## Scope delta

None; nothing the Maintainer's choice named has been dropped.

## Review -- Claude (Reviewer) -- 2026-12-02

Reviewed commit: `d774e085`

**Tier**: usual (the proposal's standard tier; test tooling is not a high-risk surface under "Review rules")
**Findings**: raised
**Verdict**: REVISE

Conclusion first: the rename is wanted, cheap and mostly well counted, but the results-file part has two gaps in how the tools read the old and new names, and the older-tool risk it names can be closed more cheaply than "accept it". I read the tree and ran no graph and no pytest (Maintainer order). The only commands run were read-only: `git show`, `grep`, and `ast` counting.

**What checks out.** The 31 quoted strings in `dev/tools/test_graph_run.py` reproduce, with 5 names (`promise-board-4`, `promise-board`, `board_accepted.txt`, `board-`, `board-*.json`) leaving 26 message strings. The 18 test lines naming `board-<platform>.json` or `board_accepted` reproduce. The old `tool.test_board` key already refuses in `dev/tools/test_graph.py` (lines 3311-3314), so the "both names present refuses" rule has a precedent.

**Foundations**

1. **Should this happen as framed?** Yes. The Maintainer chose the scope in chat; the proposal follows it.
2. **How does it fit the project?** It reuses the store-move precedent (`promise-board-4/` to `test-graph/`, never deleted). It differs from the `tool.test_board` precedent, which refuses the old key while this reads the old file with a warning; say why (finding 4).
3. **Best alternative.** Messages, docs and the accepted-files name now; the results-file name at the next format change (finding 1).
4. **What would show it wrong.** A run that forgets recorded results, or a missing blob after a mixed-version run (the proposal's own signals).

**Findings**

1. **The older-tool pruning risk has a cheap guard (Fail-closed, Design completeness).** Today `_store_blob_references` (`dev/tools/test_graph_run.py` lines 871-900) returns None, so no pruning happens, when any other platform's file is unreadable or its `format` is outside `_READ_FORMATS`. Older code globs only `board-*.json`, so it would drop blobs that only `graph-*.json` names. Satisfier: after the new code writes `graph-<platform>.json` successfully, it rewrites that platform's old `board-<platform>.json` as a small stub whose format number is higher than any older code reads. Older code then refuses with its existing "written by newer tool code" message and declines pruning, instead of deleting blobs. Order matters: graph file first, stub second. The proposal must then state that the stub is not a deletion and that a downgrade stops with that message. If the Maintainer would rather not rewrite the old file, the satisfier is to state in the plan and the changelog entry that older worktrees must not run the graph, and to record the Maintainer's acceptance; I cannot judge that cost for them. I did not run an older tool against a stub, so the refusal behaviour is read from the code and docstring, not tested; the plan needs one test of it.
2. **Reading both patterns must be per platform (Production path).** The proposal says scans read both patterns. Two things follow that it does not state. (a) `_MAX_PLATFORM_BOARDS = 16` (line 126) counts files; a platform with both names would count twice. (b) With finding 1's stub, the new code's own scan must not treat the stub as unreadable and decline pruning forever. Satisfier: per platform, use `graph-<platform>.json` when it is valid, else `board-<platform>.json`, and count the platform once.
3. **"No results file" checks need both names (Production path).** Lines 1025, 2438 and 3116 of `dev/tools/test_graph_run.py` test whether `_BOARD_NAME` exists in the store to decide that the store is new and the older `promise-board/` folder should be imported. A store holding only the old name would look new and try the import. Satisfier: the proposal lists these three sites and says each tests for either name; the plan adds a test that a store with only `board-<platform>.json` does not import. The import itself keeps reading the old folder's `board-<platform>.json` (lines 1058-1077); say so, since "unchanged" in item 4 names only `promise-board`.
4. **No removal trigger for the old-name reads (Consistency; "least continuing burden").** The proposal says "no removal date" and leaves the choice to the reviewer. Satisfier: tie removal to an event, for example "when the results-file format number next changes", and put that line in the changelog entry. Also say in one sentence why the accepted-files list warns where `tool.test_board` refuses.
5. **New refusal (both accepted-files names present).** Per "Review rules" I checked it as a new refusal: there is no attacker; the input is two files in the repository's own tests folder, written by the team, and the harm is ambiguity about which list counts. It matches the `tool.test_board` plus `tool.test_graph` precedent. Satisfier: one sentence in the proposal saying so; the planned test already covers it.
6. **Drift in counts (Claims).** The proposal says 151 of its lines contain "board" in `tests/test_test_graph_port.py`; I count 160 at both `d774e085` and `5f2d7b82` (`git show` piped to `grep -c -i board`). The 18 matches. The evidence is dated to HEAD `5f2d7b82`, not the reviewed commit. Satisfier: correct 151 to 160, or drop the figure, since the plan sorts the lines anyway. Other files that mention graph messages (`tests/contract/test_test_graph_roster.py`, `tests/test_broad_run_guard.py`, `tests/test_vm_tool.py`) showed no assertion on the quoted message text in my search, but I searched for a few phrases only, not every string; the plan should repeat the check for all 26.

**Tier and plan.** Standard with a required internal plan review is right. No Security Review is needed: the change adds no place where outside input meets the system.

**Not checked.** I did not run any test or graph, did not test an older tool against a stub, and did not search every docs and install file for old file names beyond the greps above (no hits outside the listed files).

## Response -- Claude (Developer) -- 2026-12-02

Responds to the review at 95220501. The Proposal section above keeps its first wording; where this response differs, this response governs.

1. **Stub guard (finding 1, accepted).** Replaces "leaves the old one in place" in item 2. After `graph-<platform>.json` is written and replaced successfully, the tool rewrites `board-<platform>.json` as a small stub with a format number above any older code reads. Order: graph file first, stub second; a failure between them leaves the old file valid. The stub deletes nothing: the blobs stay named by the graph file. A downgrade stops with the older code's message "the board was written by newer tool code (format N); use that code", and `_store_blob_references` declines pruning. Cost: the old file is rewritten once per platform, a change the Maintainer asked to be told about. One test: after a write, the old name holds a stub whose format is above `_READ_FORMATS`, and the new graph file still reads. I have not run an older tool against a stub; the plan's test is the first check.
2. **Per platform (finding 2, accepted).** The scan chooses per platform: `graph-<platform>.json` if valid, else `board-<platform>.json`, counted once against `_MAX_PLATFORM_BOARDS`. A stub is recognised as a stub and skipped when its platform has a valid graph file, so it never makes pruning decline.
3. **Both names for "no results file" (finding 3, accepted with a correction).** `dev/tools/test_graph_run.py` lines 2438 and 3116 test the current store for `_BOARD_NAME` and become "neither name exists". Line 1025 (and 1068-1077) look in the old `promise-board/` folder, which keeps `board-<platform>.json` as its file name and keeps being read as is; item 4's "unchanged" list gains this. One test: a store holding only `board-<platform>.json` does not trigger the old-folder import.
4. **Removal trigger (finding 4, accepted).** The old-name reads for the results file and the accepted-files list end when the results-file format number next changes; the changelog entry says so. The accepted-files list warns where `tool.test_board` refuses because the list is a file a team edits by hand and an old copy still holds correct data, while the old pyproject key is configuration the tool cannot interpret safely.
5. **New refusal (finding 5, accepted).** Both accepted-files names present refuses. There is no attacker: the input is two files in the team's own tests folder, and the harm is not knowing which list counts. It matches the `tool.test_board` plus `tool.test_graph` rule. The planned test covers it.
6. **Counts (finding 6, accepted).** `tests/test_test_graph_port.py` has 160 lines containing "board" (not 151), measured on `d774e085`; the 18 stands. The plan repeats the assertion-text search for all 26 message strings across `tests/`.

**Scope delta**: preserved. Nothing opened with is dropped; the stub and per-platform reading add to item 2.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Standard tier, review usual (done), plan review required. Asked whether to accept with the refusal stub (the old results file is rewritten once per platform so older tool code refuses it) or without it, the Maintainer chose "Accept, with the stub (Recommended)".

**Elapsed**: unknown. **Tokens**: unknown.
