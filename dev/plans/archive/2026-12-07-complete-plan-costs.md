# Plan: Record complete, bounded Meter costs at archive

**Source proposal**: dev/proposals/archive/2026-12-07-codex-complete-plan-costs.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [Testing](../../rules/testing.md) and [working agreements](../../rules/working-agreements.md)

## Build summary

Archive uses current Meter costs where available, carries in named proposal work, and ends the committing run's stage after the move is committed.

## What exists

Archive reads a verified Meter export for the exact checkout. Cost rows already record the source artifact, step, model and tier. The work-intent command writes a timestamped declaration for a hashed run. Meter and the archive test-time reader use that timeline. Claims in a linked worktree use the verified shared log, and a run can declare a stage in its checkout's local log through the existing override. [Archive](../../tools/archive.py) · [Work intents](../../tools/_intent/cli.py) · [Meter](../../tools/meter.py)

## The work

- In the archive CLI and its installed copy, add an explicit `--refresh-meter` option for plan archive batches. Check for the exact configured checkout first. Run the existing Meter refresh once and confirm the checkout's own verified export was written in that batch. Keep reading saved evidence if refresh was omitted or failed. Warn once per plan when current matching costs are unavailable, including when earlier rows survive. A partial refresh may supply proven rows. Proposal and strategy moves keep their existing behavior.
- Use the exact source proposal header and its live and archived paths. Label proposal rows with their source path so matching step names cannot collide. For a proposal with several plans, opening records name the one plan that carries proposal work and mark the others `**Proposal costs**: omit`. Keep verified rows absent from the current export and overlay only matching source, step, model and tier. Preserve independent test-time and turnaround values when new evidence is missing. The six known archived tables already have cutoff-verified corrections at `d5b68ad21`. Inspect this branch for remaining recoverable tables and leave unsupported values unknown.
- Add `intent.py stage --plan <old-path> --close-archive` as the committing run's explicit post-commit step. Prove the exact managed document moved into its archive in the current commit. Close only the matching active declaration for that run; another run, later declaration, wrong artifact or failed commit cannot close it. Use a reserved end marker in the existing stage record shape, keep claims separate, and recognize the marker in Meter usage and archive test-time attribution. Test-time lookup follows the full run timeline, including subsequent plans. Keep the relevant source and shipped copies matched.
- Update the measurement guidance in both trees to describe the batch refresh, per-row preservation, post-commit step, and the shared-log and exact-checkout boundaries. Update the changelog and mark the board row complete at archive.

## Scope check

Follow the [accepted proposal](../../proposals/archive/2026-12-07-codex-complete-plan-costs.md). Keep the existing consent, privacy, report and ledger schemas, and archive move rules. There is no installer doctrine change or new source of usage data.

## Shown working

- Extend the archive fixture with exact proposal and plan rows, a same-name step, unrelated rows, and one previously measured row that survives partial refresh. Exercise a linked or unmatched checkout, and the warning when old values survive. Use a synthetic refresh and a checked report, without reading live provider data.
- In a disposable repository show that a staged move or failed commit leaves attribution open, a successful exact archive commit closes the current run's declaration, a different run or later declaration stays active, and the next step gets its usage and graph test time. Reuse named Meter and archive Promise checks. Verify the shipped twins, prose gates, and one committed coverage comparison. Report what the historical correction could establish.

## Plan review -- Codex (Internal Plan Reviewer) -- 2026-12-07

The plan fits the existing archive, Meter export and work-intent records. I traced those paths at `67af49551` and read the current archive and Meter fixtures. I did not run Meter or access live usage.

**Foundations**

1. **What already exists?** Reuse the exact-checkout export check and the current archive fixture with synthetic Meter evidence. [Archive export read](../../tools/archive.py#L118) · [Archive checks](../../../tests/test_archive.py#L84)
2. **Is the arc complete?** The explicit post-commit step works without the optional claim release hook. Meter's direct and delegated usage, and archive test time, all need the stage boundary. [Stage command](../../tools/_intent/cli.py#L144) · [Meter attribution](../../tools/meter.py#L2073) · [Test time](../../tools/archive.py#L283)
3. **Is there a simpler set of changes?** Keep the existing row values and add the exact source path only where a proposal row needs to be distinguished. Merge refreshed values by identity while retaining saved values for other rows and independent timing columns. [Current cost table](../../tools/archive.py#L365)

**[R1] Finish archive preflight before refreshing.** The saved report is currently read before archive checks each document's status and destination. Replacing that read with a refresh at the same point would write Meter outputs for a batch the archiver refuses. Check readiness and destinations for every document before the explicit refresh. A synthetic batch with an unready plan can show the refresh was never called. [Archive order](../../tools/archive.py#L508)

**[R2] Prove which declaration ends and stop delegated fallback.** Require the writer to distinguish the declaration for the archive commit from a later declaration for the same plan and run. Use a same-plan redeclaration in the close-out check. Meter currently tries the parent stage if direct attribution is untied. Check a delegated run with a closed direct stage and a still-active parent. An explicit end should leave that run untied until its next declaration, and the parent should retain its own stage. [Stage append](../../tools/_intent/record_io.py#L339) · [Delegation fallback](../../tools/meter.py#L2095)

**[R3] Verify freshness for the exact checkout even after a successful receipt.** A refresh writes configured project exports in sequence. A command status alone cannot establish that the exact checkout's saved file was refreshed. Let a synthetic refresh return success while leaving that file unchanged. The archive should warn once and preserve verified saved rows, distinguishing them from current matching evidence. [Export publication](../../tools/meter.py#L4515) · [Saved rows branch](../../tools/archive.py#L386)

**Briefing for the Maintainer.** The requested costs can be recorded with the existing data shape and a bounded post-commit action. Earlier plan rows remain usable when a refresh cannot substantiate current results.

## Plan review resolution -- Codex (Implementation) -- 2026-12-07

- R1. Finish readiness, destination and document checks for the whole batch before invoking Meter. A mixed batch with one refused plan will verify that refresh is never called.
- R2. The close command takes the exact JSON declaration saved by `intent stage --json` before the move. Confirm the committing run, managed path, successful commit and latest matching declaration. Check a newer stage with the same plan and step, and prevent delegated fallback after an explicit close. Record the close time so a declaration made afterward remains usable.
- R3. A successful receipt alone does not prove freshness. Compare the verified export's file identity before and after refresh. An unchanged export can supply verified saved rows with a warning, while a partial refresh may supply proven fresh rows. Cover a refresh that wrote elsewhere.

## Implementation evidence

The archive checks the batch before refresh, verifies the exact checkout's export, and keeps earlier measured rows. Closeout verifies the committed move and the original declaration. Usage and graph test time stop at that boundary. The source and shipped code match. Implementation `da518a1fe`, `16a1bba35`, and `fa143d99`. [Archive tests](../../../tests/test_archive.py) · [Stage tests](../../../tests/test_intents.py) · [Meter tests](../../../tests/test_meter.py)

- Mac Python 3.13.13: 13 archive cases and five focused work-intent and Meter cases passed. I reran the changed test-time case and checked an isolated linked worktree with local and verified shared stages. Both passed. These checks used synthetic reports and did not access provider data.
- The committed comparison from `0c662e549` to `fa143d99` exited 0 and nominated 25 test files. No whole suite or certification ran. Claim, link, snippet, neutrality and diff checks passed.
- The four earlier and two graph-plan cost tables were corrected in `d5b68ad21` using archive cutoffs. That recorded 63 verified rows covering 1,034 replies, with partial source coverage. The only other plan archived on this release branch was the previously deferred Basilisk plan. Its record had no existing cost table or matching usage in the release-worktree export. [Earlier backfill context](../../proposals/archive/2026-12-07-codex-complete-plan-costs.md#linked-worktree-evidence)

## Code review -- Codex (Independent Internal Code Reviewer) -- 2026-12-07

I reviewed `0c662e549..fa143d99`, checked all four committed code twins at `084300cc`, and ran disposable probes on Mac Python 3.13.13. A simulated refresh exception produced a path-free unavailable warning and the archive still used a verified saved report. The checks used synthetic data. Scope was the changed archive and stage behavior.

**Foundations**

1. **What already exists?** The verified local export, row identity, hashed run and stage timeline support the change. [Export and refresh](../../tools/archive.py#L144) · [Meter attribution](../../tools/meter.py#L2082)
2. **Is the arc complete?** The marker stops direct and delegated attribution, and graph test time uses the latest stage across the verified logs. Close the gaps in fallback rows and committed archive evidence below. [Delegated attribution](../../tools/meter.py#L2099) · [Graph test time](../../tools/archive.py#L343)
3. **Is there a simpler set of changes?** Reuse the same destination preflight after refresh and keep already measured pairs when the report is cached. [Archive preflight](../../tools/archive.py#L637) · [Row merge](../../tools/archive.py#L481)

**[R1] Preserve measured pairs when using a cached export.** A plan had a saved row of 10 replies and 1,000 weighted tokens. With refresh omitted, an older verified export for the same row replaced those values with 5 and 500 even as the archive warned that current data was unavailable. Treat a cached export as evidence for missing pairs. Keep already measured pairs unless the exact checkout supplied a refreshed export. Extend the archive fixture with a same-key saved row and a lower cached reply and weight pair. [Refresh fallback](../../tools/archive.py#L174) · [Row overwrite](../../tools/archive.py#L500)

**[R2] Repeat the batch destination check after refresh.** A synthetic refresh created a directory at the second archive destination. The tool archived the first plan and then moved the second into that directory, where the write failed. Recheck every prepared destination and its parent before the first move, alongside the existing source check. A disposable batch should refuse the new directory with both sources still in place. [Destination preflight](../../tools/archive.py#L637) · [Refresh and move](../../tools/archive.py#L657)

**[R3] Verify the committed lifecycle documents before closing a stage.** I captured an archive stage, deleted its ready plan and committed unrelated text at the exact destination. The close command accepted it because the diff contained the expected deletion and addition. Check the committed source and destination headers against the same title and the archive tool's expected status transition for that kind of document. Add the unrelated destination to the exact-receipt check and keep the positive case on a real archive move. [Commit proof](../../tools/_intent/cli.py#L150) · [Archive status handling](../../tools/archive.py#L103)

**Briefing for the Maintainer.** The corrections keep the accepted scope and data shapes. They prevent older evidence from replacing measured costs and make the stage end depend on a committed lifecycle archive.

## Revised after code review -- Codex (Implementation) -- 2026-12-07

- R1. A saved export from an unsuccessful or unverifiable refresh can fill a missing usage pair. It keeps previously measured pairs. The fresh and unchanged export cases passed.
- R2. Recheck the named source files and every destination before the first move after refresh. The synthetic destination conflict refused the batch without moving either file.
- R3. Check the same title and the appropriate lifecycle status in both committed documents before stage close. Four focused intent cases passed, along with disposable proposal and strategy closes. An unrelated replacement leaves the stage active.

The review `5b38628d` covers the implementation through `fa143d99`. This section records its resolution in `f5723cfb` and `306de6f74`. Changed checks ran on Mac Python 3.13.13. Installed copies match.

## Plan costs

The refreshed worktree export had no matching plan rows, and archive warned. Backfilled from this repository's verified primary-checkout export through archive commit `5fd5901a8`. Meter reported partial coverage. Test time and agent turnaround remain unknown.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| open-plan | gpt-6.2-sol | high | 3 | 232151.8 | unknown | unknown |
| internal-plan-review | gpt-6.2-sol | high | 8 | 587429.8 | unknown | unknown |
| resolve-plan-review | gpt-6.2-sol | high | 1 | 78868 | unknown | unknown |
| implement | gpt-6.2-sol | high | 27 | 2103925.6 | unknown | unknown |
| integrate-test-time | gpt-6.2-sol | high | 7 | 569982.6 | unknown | unknown |
| handoff-code-review | gpt-6.2-sol | high | 2 | 165163.8 | unknown | unknown |
| internal-code-review | gpt-6.2-sol | high | 13 | 1084261.6 | unknown | unknown |
| resolve-code-review | gpt-6.2-sol | high | 10 | 830745.2 | unknown | unknown |
| dev&#47;proposals&#47;2026-12-07-codex-complete-plan-costs.md&#58; worktree-cost-backfill | gpt-6.2-sol | high | 18 | 699146.2 | unknown | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
