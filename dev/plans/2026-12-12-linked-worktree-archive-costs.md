# Plan: Recover plan costs from linked worktrees

**Source proposal**: dev/proposals/archive/2026-12-12-codex-linked-worktree-archive-costs.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Custom session routines](../rules/custom_session_routines.md)

## Build summary

Use the verified main checkout's Meter costs when archiving from an unregistered linked worktree, and close the archive stage after unrelated commits.

## What exists

- The archiver's `_stage_logs` locates its own stage log and a distinct shared log only when the work-intent tool belongs to that checkout. The intent engine's `shared_intents_path` checks both directions of the Git worktree pointer chain and rejects linked path components. Reuse the verified shared-log result to identify the main checkout. [Archiver](../tools/archive.py) · [Worktree proof](../tools/_intent/shared.py)
- Meter's `plan_costs` matches a configured checkout by its exact path. It returns “checkout is not configured for Meter” before any provider refresh if there is no match. Its saved route uses the existing ledger. A normal explicit refresh uses the approved sources and projects and returns only the current configured project's aggregate. The archiver already matches exact plan and proposal rows and keeps earlier measured rows and independent timing. [Meter](../tools/_meter/scan.py)
- The intent CLI's `_archive_commit` proves an archive move at `HEAD` and also serves the post-commit hook. The existing Git reader supports bounded history and tree queries. A read at `ac6715558` found the direct-use archive `e2301d3d9` with a first-parent query on the two exact paths. [Intent CLI](../tools/_intent/cli.py) · [Git reader](../tools/git_read.py)

**Planned symbols.** No new public symbols.

| Symbol | Job |
|---|---|
| `archive._plan_costs` | Extend the existing private request to select the verified fallback only on the unconfigured-checkout result. |
| `_intent.cli._archive_move` | Extract the existing private move proof so both stage close and the hook can verify an exact commit. |
| `_intent.cli._latest_archive_touch` | Find the most recent first-parent commit that touched either exact path at the captured tip. |

## The work

1. **Select the Meter report.** In `dev/tools/archive.py`, ask Meter for the local checkout first. A local report or any failure other than the specific unconfigured-checkout result follows the existing route. For that result, take only the verified main root identified by the distinct shared intent-log path. If verification fails, keep the ordinary no-cost warning. Pass that main root to the existing exact Meter lookup, and keep the selected root for the batch's saved retry. A saved request uses the ledger with no collection. After the existing batch preflight, explicit `--refresh-meter` may run the ordinary consented refresh once. Keep the existing recheck before moving files, exact report row matching, unknowns, coverage labels, and independent timing.
2. **Verify the archive before closing.** In `dev/tools/_intent/cli.py`, keep the exact active lifecycle path and derive its matching archive path as today. Capture the current commit. Use the bounded Git reader and a path-limited first-parent query with rename detection off to identify the latest touch of either path in that commit's history. Verify a single-parent candidate with the existing regular-file source deletion, destination addition, same title and allowed lifecycle status. Verify that the source is absent and the proved regular archive blob is still at the captured tip. Missing, failed or ambiguous evidence leaves the stage active. A merge that introduces the archive or a later touch of either path also leaves it active. Keep the existing receipt, run, latest-stage and timestamp checks and write the same marker on success. At the final comparison just before append, refuse if `HEAD` differs from the captured tip. Keep comparison and append separate. For the post-commit hook, retain the exact move check at `HEAD` with no history lookup.
3. **Ship and explain.** Apply these changes to the byte-identical copies at `templates/modules/default-on/archive.py` and `templates/modules/team-gated/_intent/cli.py`. Refresh the matching rows in `dev/.cairn/cairn-lock.yml` through the existing finalize route. Explain the already-attributed fallback, existing refresh scope and linked session guidance in [Measurement](../measurement/README.md). Update the affected tool promises and the existing Unreleased changelog at closeout. No governing doctrine change.

## Scope check

Matches the [accepted heavy proposal](../proposals/archive/2026-12-12-codex-linked-worktree-archive-costs.md) and its review response, accepted at `bdf3ee2c9`. The direct-use and Promise graph tables have already been recovered at `e2301d3d9` and `e0bd61064`. The work uses the existing Meter attribution, configuration, consent and Git reader boundaries. The plan receives one ordinary and one Security Review before implementation.

## Shown working

- On the committed implementation, run `python -B dev/tools/test_graph.py run --files tests/test_archive.py tests/test_intents.py` with Cairn Python. These files cover archive moves and exact cost rows, unconfigured warnings, captured stage closure and refusals, and release of held claims at the archive commit. At handoff run the existing read-only graph coverage comparison for the committed change.
- In disposable Git worktrees with synthetic Meter data, exercise archive with a registered local checkout, then with only its verified main checkout registered. Include both the exact requested plan row and an unrelated row. Check the table, no collection in saved mode, and one ordinary explicit refresh with the saved retry still aimed at the chosen project if refresh fails. Break the reciprocal worktree pointer proof and verify that the archiver warns and never asks for another checkout's report.
- In a disposable repository, call `stage --close-archive` with the captured receipt after a valid single-parent archive followed by an unrelated commit. Verify exactly one marker for that run. Verify that later changes to either path, an archive introduced in a merge, or a changed tip at the final comparison leave the stage log untouched. Use the existing intent cases for a stale or wrong-run receipt, invalid move and hook behavior. Record the commands and outcomes of the planted refusals. Keep disposable probes out of the repo. Any new permanent test needs separate justification and Maintainer approval.
- Compare both shipped copies with their self-hosted twins, verify installer integrity for the updated lock rows, and run the standing prose gates on changed prose. Record the interpreter, commands and results in the closeout. No independent scientific check applies.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
