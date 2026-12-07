# Plan: Record complete, bounded Meter costs at archive

**Source proposal**: dev/proposals/archive/2026-12-07-codex-complete-plan-costs.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [Testing](../rules/testing.md) and [working agreements](../rules/working-agreements.md)

## Build summary

Archive uses current Meter costs where available, carries in named proposal work, and ends the committing run's stage after the move is committed.

## What exists

Archive reads a verified Meter export for the exact checkout. Cost rows already record the source artifact, step, model and tier. The work-intent command writes a timestamped declaration for a hashed run. Meter and the archive test-time reader use that timeline. Claims in a linked worktree use the verified shared log, and a run can declare a stage in its checkout's local log through the existing override. [Archive](../tools/archive.py) · [Work intents](../tools/_intent/cli.py) · [Meter](../tools/meter.py)

## The work

- In the archive CLI and its installed copy, add an explicit `--refresh-meter` option for plan archive batches. Check for the exact configured checkout first. Run the existing Meter refresh once and confirm the checkout's own verified export was written in that batch. Keep reading saved evidence if refresh was omitted or failed. Warn once per plan when current matching costs are unavailable, including when earlier rows survive. A partial refresh may supply proven rows. Proposal and strategy moves keep their existing behavior.
- Use the exact source proposal header and its live and archived paths. Label proposal rows with their source path so matching step names cannot collide. For a proposal with several plans, opening records name the one plan that carries proposal work and mark the others `**Proposal costs**: omit`. Keep verified rows absent from the current export and overlay only matching source, step, model and tier. Preserve independent test-time and turnaround values when new evidence is missing. The six known archived tables already have cutoff-verified corrections at `d5b68ad21`. Inspect this branch for remaining recoverable tables and leave unsupported values unknown.
- Add `intent.py stage --plan <old-path> --close-archive` as the committing run's explicit post-commit step. Prove the exact managed document moved into its archive in the current commit. Close only the matching active declaration for that run; another run, later declaration, wrong artifact or failed commit cannot close it. Use a reserved end marker in the existing stage record shape, keep claims separate, and recognize the marker in Meter usage and archive test-time attribution. Test-time lookup follows the full run timeline, including subsequent plans. Keep the relevant source and shipped copies matched.
- Update the measurement guidance in both trees to describe the batch refresh, per-row preservation, post-commit step, and the shared-log and exact-checkout boundaries. Update the changelog and mark the board row complete at archive.

## Scope check

Follow the [accepted proposal](../proposals/archive/2026-12-07-codex-complete-plan-costs.md). Keep the existing consent, privacy, report and ledger schemas, and archive move rules. There is no installer doctrine change or new source of usage data.

## Shown working

- Extend the archive fixture with exact proposal and plan rows, a same-name step, unrelated rows, and one previously measured row that survives partial refresh. Exercise a linked or unmatched checkout, and the warning when old values survive. Use a synthetic refresh and a checked report, without reading live provider data.
- In a disposable repository show that a staged move or failed commit leaves attribution open, a successful exact archive commit closes the current run's declaration, a different run or later declaration stays active, and the next step gets its usage and graph test time. Reuse named Meter and archive Promise checks. Verify the shipped twins, prose gates, and one committed coverage comparison. Report what the historical correction could establish.
