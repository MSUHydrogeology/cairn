# Say "graph", not "board", for the test graph

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (template Python); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Working tree and commits"

Proposed paths: `tests/graph_accepted.txt`

## Decision summary

Rename the test graph's "board" wording so "board" means only `dev/PLANNING.md`: every message the graph tools print, the graph docs and changelog, the results file (`board-<platform>.json` becomes `graph-<platform>.json`) and the accepted-files list (`tests/board_accepted.txt` becomes `tests/graph_accepted.txt`). The graph tools still read both old names, and the old accepted-files name prints a rename warning. Internal function and variable names do not change.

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
