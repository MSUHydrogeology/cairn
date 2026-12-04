# Plan: Pilot agent turnaround

**Source proposal**: [Agent turnaround](../proposals/archive/2026-12-04-codex-pilot-agent-turnaround.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Build summary

Measure a coordinator-launched agent run and carry its elapsed time into the plan's cost table.

## What exists

`intent stage --json` emits the current plan-step record. The archive joins usage and test timings independently of the agent runtime and already renders a cost table.

## The work

- Before dispatch, the coordinator captures the exact intent stage, requested model, tier, a fresh 32-hex-digit dispatch ID and an operating-system monotonic timestamp. On a returned result or failure, it calculates integer milliseconds and passes one completion record through standard input to `archive.py --record-turnaround`. An interrupted run with no return has no record.
- The command validates the JSON fields and the exact stage in the bounded local intent log. It appends one short record to `agent-turnaround.jsonl` in the existing measurement directory. Require a regular directory and a regular, single-link file. Refuse linked paths, overlarge input and unknown stage declarations. The archive reads this file with its bounded checked reader, deduplicates identical dispatch IDs, and ignores conflicting IDs. Timing cannot grant lifecycle authority. There is no effect on usage collection or Meter consent.
- Add **Agent turnaround** to the existing archive table and to `dev/plans/_template.md` and its installed copy. Join on step, requested model and tier, retaining unmatched rows. Keep any already-written usage rows when Meter is unavailable. Sum matched durations and show the run count. Update the existing measurement guide and ship the same archive code. No doctrine change.

## Scope check

The pilot covers coordinator-observed dispatches, preserves the existing timing and usage sources, and leaves runtime-wide instrumentation and the separate Meter retention repair open.

## Shown working

Time a real independent review in this plan. In `tests/test_archive.py`, exercise a completed dispatch using a stage captured before a later declaration, one identical retry, one refused unsafe input and the archive of a plan with saved usage and a different timing model. Also show a timing-only archive when Meter data is absent. Run the affected archive file and scoped prose gates. Skip a full tree run.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The plan needs two corrections before implementation. I read the committed plan and accepted proposal, the archive and intent entry points, the measurement guide, and the archive tests at `53767c5eb`. I did not run tests or a timed dispatch.

1. **Explain the table's evidence.** The accepted proposal's review requires a note beside the table that matching labels group timing and usage without proving they came from the same runs. The plan requires a join but omits that note, so readers could infer a run-level match. Add the note and check it in the archive output. Evidence: the proposal's Reviewer and Response sections and `dev/tools/archive.py`'s `_cost_table`.
2. **Check distinct concurrent dispatches.** The accepted proposal's review calls for two dispatches under one declaration to remain distinct when the stage changes before either returns. The plan checks one dispatch and an identical retry, which cannot detect collapsing separate dispatches or misattributing the second completion. Add that case to the named archive checks. Evidence: the proposal's Reviewer and Response sections and `dev/tools/_intent/cli.py`'s `_cmd_stage`.

**Foundations**:

1. **What already exists?** The archive already reads saved Meter usage and renders a cost table; `intent stage --json` supplies a declaration. The plan reuses both.
2. **Is the arc complete?** The plan names the shipped archive and template, the guide, and the public recording path. The two findings above leave the evidence explanation and attribution check incomplete.
3. **Is there a simpler set of changes?** I found no smaller change that preserves the accepted pilot. I searched the archive, templates and archive tests for existing turnaround and cost-table handling; the existing table can be extended.

## Plan review -- Codex (Security Review) -- 2026-12-04

The plan needs to define a safe append and keep the ledger local in adopter
checkouts. I traced the archive, stage, and installer paths at `53767c5eb`.
There was no recorder to exercise at that revision.

1. **Validate the destination before writing.** The archive's existing
   `git_read._checked_bytes` checks the opened file and its path for reads.
   It does not secure a later append. The recorder must check the file it
   actually opens, require one link, and bind creation and append to the
   verified measurement directory. Refuse links and Windows reparse points
   in that path. Use the planted bad input already planned to show that a
   linked destination leaves a separate target's bytes unchanged.
2. **Keep the raw ledger out of Git in adopter checkouts.** Cairn's root
   ignore covers the file, but the installed ignore entries in
   `install/_scaffold/config.py` include only `meter.json` under the
   measurement directory. Close this with a verified ignore entry in the
   adopter checkout, or require the recorder to confirm the destination is
   ignored and untracked before creating or appending. The latter keeps
   this pilot out of the installer.
3. **Treat both inputs as local evidence.** Use the intent tool's resolved log
   so a linked worktree can find the stage its coordinator declared.
   `dev/tools/_intent/shared.py` already validates that binding. Keep only
   the proposed fields in the turnaround ledger. Validate saved rows again
   at archive time, and render caller-supplied labels through the existing
   Markdown escaping in `dev/tools/archive.py`. A matched stage establishes
   attribution to that declaration. The reported duration remains a
   coordinator observation.

**Foundations**

1. **What already exists?** The checked read, intent stage resolver, and
   archive table escaping cover the read and render sides.
2. **Is the arc complete?** The shipped command needs the same checked
   destination and ledger-locality behavior as the self-hosted command.
3. **Is there a simpler set of changes?** Reuse the current readers and
   escaping and keep the new write to one bounded record. I found no need
   for a new trust or lifecycle mechanism.

## Response -- Codex (Implementation) -- 2026-12-04

The table describes timing and Meter usage as separate observations. Exercise two distinct dispatches from the same declaration after a later stage change. Read stages through the existing intent log resolver. Require an ignored destination before opening it and validate the opened regular single-link file inside a pinned directory. The recorder is a macOS/Linux pilot and refuses hosts without these append controls. The archive reader uses the existing checked file reader on every host. Test that a linked destination leaves the separate target unchanged and escape rendered labels using the existing table helpers.

## Code review -- Codex (Reviewer) -- 2026-12-04

One archive path can retain a timing value that the current ledger disqualifies. I read implementation `9544584ba` and the focused test cases and their reported passes. I did not run tests; graph verification is in progress separately.

1. **Remove disqualified saved timing.** `_turnaround_cells` ignores conflicting IDs, but `_cost_table` returns an existing measured table unchanged when no current timing remains, and `_extend_saved_costs` keeps an old timing cell when another timing row remains. Thus a plan with saved usage and a prior timing cell can retain that cell after the ID conflicts, contrary to the plan's rule that conflicting IDs do not count. Preserve saved usage while replacing timing cells from the current valid ledger, and check the public archive path with a saved timing cell and a conflicting ID. Evidence: `dev/tools/archive.py`, `_turnaround_cells`, `_extend_saved_costs`, and `_cost_table`.

**Foundations**:

1. **What already exists?** The archive's checked reader, stage resolver, and cost table handle the existing evidence; the implementation extends them.
2. **Is the arc complete?** The recorder, installed twin, guide, templates, and focused cases are present. The finding leaves conflicting-ID handling incomplete for an existing table.
3. **Is there a simpler set of changes?** I found no smaller approach that preserves saved usage and current valid timing. The existing table extension can replace its timing cells.

## Implementation verification -- Codex -- 2026-12-04

The recorder captured three real review returns. The cost-table preview showed them with Meter usage marked unknown. The code-review correction clears timing from a conflicting dispatch while preserving saved usage. The archive cases cover a later stage declaration, repeat records, conflicting IDs, and refusal of a linked destination.

The focused archive file passed nine cases on macOS and Linux with Python 3.13.13. Windows passed seven cases and skipped the two POSIX recorder cases with Python 3.13.17. Linux and Windows saved graph results. The macOS sandbox prevented saving its receipt after the tests passed. Claim, link, snippet and neutrality checks passed. The graph selected 12 affected files, above the approval limit. Await the Maintainer's choice on completing archival from the focused evidence.

## Closeout -- Codex -- 2026-12-04

> Do not wait to archive plans based on test graph runs. Their own tests indicate the tests are complete. Test graph runs should still happen in logical batches.

The focused archive checks and prose checks complete this pilot. The graph-selected files are queued for a grouped refresh, including the macOS receipt that could not be saved.

## Plan costs

Saved Meter report age 2102 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| code-review | gpt-6.1-terra | medium | unknown | unknown | unknown | 66.518 s (1 run) |
| plan-review | gpt-6.1-terra | medium | unknown | unknown | unknown | 62.796 s (1 run) |
| plan-security-review | gpt-6.2-sol | high | unknown | unknown | unknown | 110.33 s (1 run) |

Commits: 9 before the archive commit (changed the plan or name it).
