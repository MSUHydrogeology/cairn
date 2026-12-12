# Add a test-files column to the plan cost table

**Author**: Claude (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (shipped Python and templates; test tooling is not a high-risk surface)

## Decision summary

An archived plan's cost table gains a `Test files` column beside `Test time`: the number of distinct test files the graph ran for that step. The test graph's run log, which today records only how many files a run had, also records their names, so the archive step can count distinct files the way it already sums test time. Plans archived before this change keep their tables; the archive step still reads them.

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
