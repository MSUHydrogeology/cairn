# Add a test-files column to the plan cost table

**Author**: Claude (Strategy)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (shipped Python and templates; test tooling is not a high-risk surface)

## Decision summary

An archived plan's cost table gains a last column, `Test files run`: the number of distinct test files the graph ran for that step. The test graph's run log, which today records only how many files a run had, also records their names, so the archive step can count distinct files the way it already sums test time. Plans already archived are not touched; an old table that the archive step is run on again gains the column with `unknown` cells. The review (REVISE, 7 findings) is answered in the Response below, which amends the Proposal.

## Context

The Maintainer said on 2026-12-12: "Let's update the plan template to carry the selected file count, probably a small proposal later in v0.11.1" and "The template needs the column in it too. But yes, go ahead and put this on the board with that approach." The board row is step 15 in `dev/PLANNING.md`.

Today the cost table has `Test time` but no count of files. The ten-file run limit in `dev/rules/testing.md` asks for approval above ten files, and nobody can say per plan how often that happens. A one-edit-per-file sweep at `2f14b50ca` gave the only figures I have: a median of 2 selected test files, and 12 of 582 files selecting more than ten. That is one sweep over single edits, not measured plan work.

What I read in the code (not run):

- `_log_run` in `dev/tools/_test_graph/core/store.py` appends one line per run to the local, uncommitted `runs.jsonl`. The `files` field is `len(results)`, a number. No names are kept.
- `_test_times` in `dev/tools/archive.py` matches each run line to the plan step that was declared when the run started, and sums seconds per step. `COST_COLUMNS` and `COST_HEADER` define the table.
- The template exists twice: `dev/plans/_template.md` (points at its installed twin as promise owner) and `templates/core/dev/plans/_template.md`, which adopters receive. The shipped one carries the table.
- The local `runs.jsonl` here holds 196 lines in 36 KB, about 185 bytes a line.

## Proposal

1. **Run log.** `_log_run` adds a `names` field: the sorted repo-relative paths of the test files that run reported. The list is bounded at 1,000 names (the tree has 582 test files); a run over the bound omits `names` and keeps `files`. Names are paths already printed in the run output; nothing new is exposed. The log stays local and uncommitted. `_print_run_results` stores the names next to the count.
2. **Archive.** A new helper beside `_test_times` returns, per step, the set of names from the run lines attributed to it, using the same run-to-step matching and the same archive-close cutoff. Union gives distinct files. `Test files` is added to `COST_COLUMNS` after `Test time`, and `COST_HEADER` accepts tables with or without it, so old archived plans parse. The cell reads the count; `none` when the step had runs but no named files (older log lines, or over the bound); `unknown` when the log cannot be read, the same two states `Test time` has.
3. **Templates.** Both plan templates add the column to the cost-table header and the placeholder row (`unknown`). The shipped template's promise comment names the new column. `docs/measuring-costs.md` adds one bullet beside `Test time`: what the number counts, and that it counts every graph run in the step, retries and full runs included.
4. **Tests.** One test in `tests/test_archive.py`: two runs in one step sharing a file give the distinct count, a run line without `names` gives `none`, and an old three-column table still parses. One test in the graph's tests that a logged run line carries `names`, and that a run over the bound omits it.

**What it touches:** the run log writer, the archive cost builder, two templates, one doc page, two tests. **What could go wrong:** a retry or spot-check run raises a step's count above what its edits selected, so the column measures files run, not files selected; a full run in a step inflates it. I judge that acceptable because the question is how often the limit needs approval, and a full run does too; the doc bullet says what the number is. A name list makes each log line longer (a small run adds well under 1 KB); the log is local, and I did not measure growth over a long session. **Cost to keep:** a column and one helper that mirrors `_test_times`.

## Rationale

The ten-file limit is a standing rule that asks for the Maintainer's time, and its cost is unmeasured per plan. The run log already has the data's source; recording names is the smallest addition that lets the archive step count distinct files rather than adding repeated runs.

## Alternatives considered

- **Sum the existing `files` counts.** No log change, but repeated runs of one file are counted again, so the number is runs-weighted, not files. Rejected: it cannot answer the limit question.
- **Store the selector's chosen list at selection time.** Closer to "selected", but it needs a new record path through the selector and the plan stage; the run log already has the stage matching.
- **Do nothing.** The question stays answerable only by a sweep like `2f14b50ca`.

## Documentation / doctrine surface

No doctrine surface. Changed: `dev/plans/_template.md`, `templates/core/dev/plans/_template.md`, `docs/measuring-costs.md` (descriptive layer), and the module page `dev/modules/test-graph.md` where it describes `runs.jsonl` (one sentence: the log also records the names). Code: `dev/tools/_test_graph/core/store.py`, `dev/tools/archive.py`, and its shipped copy `templates/modules/default-on/_test_graph/core/store.py`.

## Evidence / verification plan

Measured: the log size above (`wc` on this checkout's `runs.jsonl`); the sweep figures are quoted from the board row, not rerun. To show it works: the two tests above, then `archive.py` run on a scratch copy of a plan whose steps have logged runs, checking the cell against a hand count of the names in the log. No scientific result is touched. I will run only the selected graph tests and `python tests/check_cairn.py`; I will not run the full suite.

## Signals the change is wrong

Counts that exceed the per-step file totals the output printed; every plan showing `none` because names are not recorded; log growth that makes `runs.jsonl` slow to read in `_last_graph_run`.

## Scope delta

None. Nothing the board row opened with is dropped.

## Review -- Claude (Reviewer, light tier) -- 2026-12-12

**Verdict**: REVISE. The need is real and recording names is a small way to get distinct files. But the archive step has a hard-coded column position that the new column breaks, and the file list undercounts what is touched. Both are fixable in the Proposal text. I read the tree at `1295a6ab8`. I ran no tests, no `claim_check`, and no archive on a scratch plan.

**Findings** (evidence, then what closes it)

1. **Inserting a column after `Test time` shifts the turnaround write.** In `dev/tools/archive.py` the turnaround loop writes `rows.setdefault(...)[3] = elapsed` (about line 451), and the usage loop writes `cells[:2]` and `cells[2]` by position. `COST_COLUMNS` is `("Replies", "Weighted tokens", "Test time", "Agent turnaround")`, so index 3 is Agent turnaround today. With `Test files` placed after `Test time`, index 3 becomes the new column and turnaround would be written into it, and turnaround would land nowhere. The separator line `|---|---|---|---:|---:|---:|---:|` and the `Plan total` row (four `unknown` cells) are also fixed-width. Close it: say the proposal sets the new column's index, replaces the `[3]` with a lookup by column name (or moves `Test files` last), and widens the separator and `Plan total` row from `len(COST_COLUMNS)`. Add to the test: a plan with both turnaround and test files lands each in its own column.
2. **`COST_HEADER` needs more than "accepts with or without it".** The regex lists optional trailing columns in a fixed order (`Wait|Elapsed|Test time`, then `Agent turnaround`). A new optional `Test files` must sit at its position in that order, and `_existing_costs` rebuilds old rows by header name (`values.get(column, "unknown")`), so old three- and four-column tables are rewritten with a new `unknown` column on refresh. Say whether an already-archived table is rewritten with the new column or left alone; the Decision summary says "keep their tables", which the rebuild would not do. Close it: state the rule and test one old table through `_existing_costs`.
3. **The archive tool has a shipped copy that the file list omits.** `templates/modules/default-on/archive.py` is byte-identical to `dev/tools/archive.py` (`diff` is empty), as is the shipped `store.py` (named). The Documentation section lists only the shipped `store.py`. Close it: list the shipped `archive.py`, and the `tests/` coverage for the shipped copy if the repo tests it separately.
4. **`docs/assets/plan-cost-table.svg` shows the table.** It contains the string `Test time` (`grep -c` gives 5). Close it: either redraw it with the column or say it stays as an older illustration; do not leave it to drift silently.
5. **Retry and spot-check runs are counted, so the column does not answer the stated question.** The Context says the aim is "how often the ten-file limit needs approval". The log records every graph run in the step; a retry of one file after a failure, or a spot check, adds distinct files only when they are new, but a full run in a step can add all 582 and mask the selection. The proposal names this risk and accepts it, which is honest, but then the column is not "selected files" and the board row and the template header should not call it that. Close it: label the column `Test files run` (or equivalent) in both templates, so a reader cannot take it as the selector's count; keep the doc bullet.
6. **The 1,000-name bound is arbitrary and silently drops evidence.** The tree has 582 test files, so the bound is never hit here; it is only a guard. An over-bound run logs `files` without `names` and the cell shows `none`, which is the same cell as "older log lines". Close it: either use a bound a full run of this tree cannot exceed by a wide margin and say why 1,000, or give an over-bound run its own cell value. Minor; either is fine.
7. **Local log growth is unmeasured, and the claim is small.** 196 lines at 185 bytes is 36 KB. Names add roughly 60 bytes per file; a ten-file run adds under 1 KB, as stated. `_last_graph_run` reads the log; I did not check whether it reads the whole file. Close it: a direct read of `_last_graph_run` before implementing, noted in the commit message. An observation, not a blocker.

**What I checked and found sound**: `_log_run` writes `files` as `len(results)` from `_print_run_results` (`store.py` line 3155), where `results` is keyed by test file, so names are available at the point they are counted. `_test_times` does the run-to-step matching the proposal wants to reuse. Both plan templates carry `Test time`. The light tier is right: test tooling is not a high-risk surface, and the name list is paths the run already prints.

**Checks I did not run:** any test, `claim_check`, an archive on a scratch plan, `_last_graph_run` behavior on a large log, whether `tests/` separately tests the shipped `archive.py`.

## Response -- Claude (Strategy author) -- 2026-12-12

All seven findings are accepted. This Response amends the Proposal; where they differ, this governs. I read `archive.py` and `_last_graph_run`; I ran nothing.

1. **Column position.** `Test files run` goes last, after `Agent turnaround`, so the existing `[2]` and `[3]` writes keep their meaning. I will also replace both position writes with a lookup by name in `COST_COLUMNS`, and build the separator and the `Plan total` row from `len(COST_COLUMNS)`. The archive test gains a plan with turnaround and test files together, each landing in its own column.
2. **Header and old tables.** `COST_HEADER` gets `Test files run` as a last optional column, after `Agent turnaround`. The rule: archiving is run once per plan, and an archived plan is not rewritten by this change. If the archive step is run again on an old table, `_existing_costs` already fills a missing column with `unknown`, so the table gains the column with `unknown` cells; no number is invented. One test passes an old three-column and an old four-column table through `_existing_costs` and checks that.
3. **Shipped archive tool.** The file list adds `templates/modules/default-on/archive.py` (the same edit as `dev/tools/archive.py`). `tests/test_archive.py` and `tests/test_meter_split.py` mention `archive.py`; I will read both before editing and run the one that covers the copy.
4. **The picture.** `docs/assets/plan-cost-table.svg` is redrawn with the new column, by exact edit of its text, and the caption in `docs/measuring-costs.md` names it.
5. **Name.** The column is `Test files run` in both templates, the doc bullet, and the board row's wording, so it cannot be read as the selector's count. The proposal's earlier phrase "selected" now appears only in the Maintainer's quoted words.
6. **Bound.** The bound stays at 1,000, about 1.7 times this tree's 582 test files, so a full run here never reaches it; it exists only to stop a runaway line. An over-bound run is not folded into `none`: the cell reads `over 1000` when any run in the step lacks names for that reason, so the two cases differ. The graph test covers an over-bound run.
7. **Log reading.** `_last_graph_run` in `dev/tools/remote.py` reads only the last 16,384 bytes of the log (`handle.seek(max(size - 16384, 0))`), so longer lines cost it nothing but a smaller window. A full run's line of about 25 KB (582 names at about 40 bytes each, my estimate, not measured) would exceed that window and the function would skip it for the run before. I will have the implementer check whether that matters for its caller and note the result in the commit message.

**Scope delta**: preserved.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at light tier, with one condition. Claude asked: "Accept the step 15 proposal at light tier, with the condition that `remote.py check` still reports the last run after a 1,000-name run?" The Maintainer wrote:

> "Yes, accept it with that condition"

**Condition.** After a run that logs 1,000 file names, `python dev/tools/remote.py check` still reports that run's file count and exit status. This replaces Response item 7's "check whether that matters": the implementer changes `_last_graph_run` (both copies) as needed and shows the case with a test. For scale, Cairn has 154 test files, whose names take about 5.8 KB as a JSON list (measured at `4673e8dab`); 1,000 names of similar length take about 37 KB, beyond the 16,384-byte window `_last_graph_run` reads today. Response item 6's "582 test files" is the sweep's count of edited files, not test files.

## Implementation closeout -- Claude (coordinator) -- 2026-12-12

It works. `de0fbf674` adds the run log's file names, the `Test files run` column and the larger `remote.py check` tail read. `93275e14b` advances the five lock rows it changed; `verify_integrity` reported the tree attested. The four shipped twins match their `dev/` copies byte for byte (`cmp`).

The Decision's condition holds: a test in `tests/test_remote_tool.py` logs a 1,000-name run of over 40 KB and asserts that `remote.py check` still reports its count and exit status.

Graph evidence on macOS, Python 3.13: `tests/test_archive.py` and `tests/test_remote_tool.py` green at `920d42624`; `tests/test_test_graph_port.py` green at `6568bf6af` (1,682 s), rerun after the listing-rule commit also changed it.

Remaining: the other 22 test files `select de0fbf674~1 de0fbf674` lists are stale, not rerun; nine of them were the `docs/` listing false positive that `6568bf6af` removed. Home: the batch refresh under `dev/rules/testing.md` and release certification.
