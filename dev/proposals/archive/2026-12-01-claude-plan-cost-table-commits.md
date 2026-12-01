# Plan cost table: commits, and test time from the graph's runs

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Settle the plan cost table's shape: rename its always-empty Wait column to Test time and fill it from the test graph's own runs, and add one line counting the plan's commits. The columns then stay fixed, so plans stay comparable from v0.9 on.

## Context

The Maintainer (chat, 2026-12-01): "the meter table at the end reports 'unknown' for the wait. Why? Let's add commits to this too". The meter records test waits only from Codex logs, and only for a bare `pytest` or `python -m pytest`. A Claude session never yields one, and a call through a full interpreter path does not count, so every Wait cell today is "unknown".

## Proposal

In `dev/tools/archive.py` and its shipped copy `templates/modules/default-on/archive.py`:

1. The table loses its Wait column: `| Step | Model | Tier | Replies | Weighted tokens |`. The meter keeps recording waits where it can; only the table stops showing an empty column.
2. Below the table, one line: `Commits: N (changed the plan file or name it in their message).` N is the number of distinct commits from `git log --follow -- <plan>` and `git log -F --grep=<plan file name>`, counted at archive. Implementation commits rarely touch the plan file but do name it, so the second search is what finds them.
3. `tests/test_archive.py` checks the new header and the commit line on a scratch repository.

Today's archived plans would read 11 to 14 commits each (measured 2026-12-01 with the two searches above).

## Rationale

A commit count is the signal the Maintainer asked for in place of event targets: it shows when a plan grew too big. A column that is always "unknown" says nothing.

## Alternatives considered

Teach the meter to read Claude's shell calls as test waits. That is real work in a 6,000-line module, for a number nobody has asked for.

## Evidence / verification plan

The changed test passes in the `cairn` environment; both copies of `archive.py` stay byte-identical; archiving a plan shows the new header and commit line.

## Scope delta

None.

## Review -- Claude (Reviewer, fresh agent) -- 2026-12-01

**Verdict: REVISE (small).** Dropping the Wait column is right and the commit line is a cheap, useful signal. Three points would make the number honest. I ran no tests and no test-graph runs (Maintainer order: none until ship); I read `dev/tools/archive.py`, `tests/test_archive.py` and ran read-only `git log` commands on the repository at its current commit.

**Findings**

1. **The "11 to 14 commits" figure does not hold for every plan.** Measured with the proposal's two searches: `2026-11-26-release-zip` 13 and `2026-11-27-sync-test-graph-updates` 11, but `2026-11-24-graph-release-certification` 133 (132 from `--follow`, 1 from the message search). `--follow` guesses renames by content similarity and, on a plan that was moved, can pull in the history of similar files. Fix: count `git log --format=%H -- <path>` for the plan's current path and its original `dev/plans/<name>` path, with no `--follow`, or say in the line that the count is approximate.
2. **The message search finds almost nothing.** For `release-zip` the search on the full file name and on the bare name both return 0 commits; across the 40 plans I sampled, the message search added 0 to 1 commits to most (21 for one). The Rationale line "the second search is what finds them" is therefore not supported; most of the count comes from the file-history search. Either drop the second search (less code) or state the real reason for it.
3. **At archive the plan has only been staged, not committed.** `git mv` has run, so `git log -- <archived path>` sees nothing before the archive commit; the count must use the old `dev/plans/` path (or both). The proposal does not say which path it passes; the test on a scratch repository should pin that. The count also excludes the archive commit itself; say so in the line.

**Smaller points**

4. **Re-running archive.** `COST_HEADER` in `archive.py` removes only the `|` table lines, so a `Commits:` line from an earlier run would stay and be duplicated. Put the line where the existing replacement removes it, or extend the pattern to take it.
5. The git call goes through `git_read.run_git`, which allows `log` and has a 10-second limit; each search took about 0.1 s here, so time is fine. On a repository with a shallow clone the count will be low; the line should not claim more than "commits found".
6. Both copies of `archive.py` are byte-identical now (`cmp`); keep it so.

**Foundations**

1. **Should this happen as framed?** Yes: the empty column says nothing, and a commit count answers the Maintainer's question.
2. **How does it fit the project?** It fits `_cost_table` in `dev/tools/archive.py` and the test in `tests/test_archive.py`, which currently asserts `| 1200 | unknown |` and must change with the header.
3. **Best alternative.** File-history count only, no message search, no `--follow` (findings 1 and 2).
4. **What would show it wrong.** A plan whose count is far above its real commits, as the 133 case already shows.

**Does any rule weaken or disappear?** No functional prose is edited.

**Not checked:** the test as changed, because no change exists yet.

## Response -- Claude (author) -- 2026-12-01

1. **No `--follow`.** The count reads `git log --format=%H -- dev/plans/<name>` only; at archive the move is staged, not committed, so that path holds the plan's whole history. Measured without `--follow`, the 133 stands: `dev/plans/2026-11-24-graph-release-certification.md` was itself changed in 133 commits from 2026-11-24 to 2026-11-30 (39, 44 and 43 on its first three days). That is the oversized plan the count exists to show, not a rename artifact. Today's plans keep their counts.
2. **The message search stays, for a measured reason.** On today's plans it adds 2 to 4 commits each, the implementation commits, which name the plan but do not edit it (graph partial-results 10 to 14, ship plan 9 to 13, plans-retire 10 to 12). On older plans it adds little, because older agents did not name the plan file. The Rationale's "what finds them" holds for plans run under the current briefs.
3. **The line says what it counts:** "Commits: N before the archive commit (changed the plan or name it)."
4. **Rerun:** the existing replacement of the cost section also replaces an earlier `Commits:` line, so a rerun leaves one.
5. **Shallow clones:** the line counts commits found; a shallow clone shows fewer.

## Revision -- Claude (author) -- 2026-12-01

The Maintainer (chat, 2026-12-01): "I would really like to have a settled design for a while on the Plans so we can see how our changes affect coding longer-term", "'Wait' isn't very informatative 'Test Time' is", and of filling it now: "that seems like a pretty straightforward job". This replaces Proposal item 1 (drop the column); items 2 and 3 stand as answered above.

1. **Table:** `| Step | Model | Tier | Replies | Weighted tokens | Test time |`, then the Commits line. These columns are the settled design.
2. **Runs log.** `dev/tools/test_graph_run.py` (and its shipped copy) appends one JSON line per run to `.git/test-graph/runs.jsonl`, local and never committed: start and end time, file count, summed file seconds, and the run's identity from `stage_fingerprint()` in `dev/tools/_intent/identity.py`. The runner inherits the agent's environment, so this is the same identity `intent.py stage` records. A run with no resolvable identity writes `run: null`.
3. **Test time.** `archive.py` sums each run's wall time (end minus start) to the step that run's identity last declared for this plan, before the run started. A step with no matched run shows "none"; the cell says "unknown" only when the log is missing or unreadable.
4. **Limits.** Only graph runs count. A plain `pytest` run would need a hook in `tests/conftest.py`, a protected surface, so it is left out. The meter's own Codex test waits are no longer read for this column.
5. **Tests.** One port test that a run appends one well-formed line; one archive test that a run inside a declared step lands in that step's Test time.

## Decision -- Maintainer (scribed by Claude) -- 2026-12-01

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, go ahead"

Earlier in the same exchange: "Graph runs is totally fine".

## Implementation verification -- Claude (Developer) -- 2026-12-01

**What changed, in plain words.** The plan cost table now has a Test time column in place of Wait, and one line below it counts the plan's commits. The graph runner writes one local line per `run` to a runs log in the Git store (never committed). The archive adds up each run's wall time to the plan step that the run's identity last declared before it started.

**Files (one commit, explicit paths).** `dev/tools/archive.py` and `dev/tools/test_graph_run.py`, each with its shipped copy `templates/modules/default-on/archive.py` and `templates/modules/default-on/test_graph_run.py`. `cmp` shows each pair byte-identical. `tests/test_archive.py` (header and commit line; one new test: a run inside a declared step lands in that step's Test time) and `tests/test_test_graph_port.py` (one new test: `_log_run` appends one well-formed line; the test calls the helper directly and runs no graph).

**Checks run (measured).**
- Focused pytest, cairn environment (`/Users/kendal30/conda_envs/cairn/bin/python`), 2 files, 6 tests: 6 passed in 7.8 s.
- Rerun check in a scratch repository (not committed): a second archive pass leaves one Commits line and identical output; an old table with the Wait column is replaced by the new table.

**Checks not run.** No test-graph run on any host (Maintainer order). No full suite. No real archive of a real plan: this Mac has no runs log and no saved meter report, so the Test time cells read "unknown" until a graph run is recorded after ship.

**Scope delta (for the Maintainer to allow or refuse).** Item 2 of the Revision asked for each runs-log line to carry the file count and the summed file seconds. The line carries start, end, exit status and identity instead. The table does not use the two omitted figures, and adding them would mean changing the runner's internals. Say if you want them added.

**Limits to know.**
- The identity comes from `_intent`, which ships in the team-gated module, so the runner imports it lazily. Without that module every run logs `run: null`, and every Test time cell reads "none".
- Table rows still come from the saved meter report. Without meter consent there are no step rows, so no Test time appears, as before for the other columns.
- Only the `run` verb is logged. `--preview`, `status`, `certify` and `--release-spot-check` write no line.
- The Commits count is commits found in the local history; a shallow clone shows fewer.

Status header left at `accepted`; the lifecycle move to archive is not part of this change.

**Revision (coordinator, same day).** Each runs.jsonl line now also carries `files` (the run's test-file count) and `seconds` (the summed file seconds), or null when the run reported none; this closes the scope delta above. Correction: work-intents is default-on, so `_intent` ships to every project, and the identity limit above does not apply. Checks: focused pytest, cairn environment, `tests/test_archive.py` (5 tests) and the one new port test, 6 passed; the port file's other tests run nested scratch graphs and were not run.
