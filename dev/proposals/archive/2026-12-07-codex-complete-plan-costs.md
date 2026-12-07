# Record proposal work and refresh plan costs before archive

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Target**: v0.10.1
**Rules that apply**: [Testing](../../rules/testing.md) and [working agreements](../../rules/working-agreements.md)

## Decision summary

Maintainer Decision, 2026-12-07: "I accept the plan costs proposal at the standard tier".

Refresh Meter before archiving plans, close the archiving run's matching stage after the commit succeeds, and include explicitly declared proposal steps in the cost tables. Correct recoverable stale tables using the checkout's verified report and retain measured rows when new evidence is incomplete.

## Context

Three parts of [issue #112](https://github.com/MSUHydrogeology/cairn/issues/112) are on the v0.10.1 board. The archiver reads the saved project export and reports its age. It selects the rows whose plan path equals the live plan path, so it misses replies staged against the source proposal. A past correction updated five archived tables from verified Meter evidence in `f1b0260fa`. Another historical correction found that Meter had kept charging some replies to plans after archive, so a later report can contain extra work as well as recover missing work. I traced the export and the archiver. I did not refresh a live Meter or inspect provider data. [Release board](../../PLANNING.md#v0101) · [Saved-cost read](../../tools/archive.py#L118) · [Row selection](../../tools/archive.py#L365) · [Earlier archive decision](2026-11-26-codex-meter-plan-closeout.md#context)

## Proposal

- **Refresh once per archive batch.** Before moving ready plans, the agent closing them runs the existing explicit `meter.py refresh --json` from the checkout. Meter checks its existing consent and updates the sanitized project export. The archiver still reads that export. If refresh is disabled, partial or unavailable, retain verified figures with their age or mark missing figures unknown. Record the outcome without holding the archive open. [Refresh and export](../../tools/meter.py#L4468) · [Meter use](../../measurement/README.md)
- **Include the source proposal's named steps.** At drafting and review, use the existing `intent.py stage` command with the exact proposal path and step. At archive, read declared steps from the plan's exact `Source proposal` and its pre-archive path as well as the plan's own path. Identify proposal steps in the existing table. If one proposal leads to multiple plans, name one plan in the opening records to carry those proposal costs so the same work isn't counted twice. Keep unmatched work unknown. [Stage command](../../tools/_intent/cli.py#L144) · [Existing table](../../tools/archive.py#L365)
- **Correct recoverable stale tables once.** Inspect the archived cost tables and name the ones to correct. Later aggregate rows qualify only if their latest counted reply predates the original archive cutoff and their project and artifact match. Preserve verified figures when a row spans the cutoff or evidence is missing. Change only each named table and its evidence note. Use a separate commit so the plans' decisions, implementation history and original commit counts remain intact. [Meter row times](../../tools/meter.py#L3490)

Keep the archive command's existing move rules and Meter's consent, report and ledger formats. Put the refresh and stage instructions in the existing measurement guidance and its installed copy. Update the archive tool and its shipped copy where they select and render the rows. Use the standard tier to review how the work fits together. The separate v0.11 Meter and Pulse split is tracked in `cc51ccdbb`. [Measurement guidance](../../measurement/README.md) · [Installed guidance](../../../templates/core/dev/measurement/README.md) · [Shipped archiver](../../../templates/modules/default-on/archive.py)

## Shown working

Use the existing archive fixture and a synthetic Meter export with plan, proposal and unrelated rows. Show that archive includes only the matched steps and records missing evidence honestly. In an archived copy, show that a late or mixed row cannot overwrite a verified figure and the text outside the cost record stays byte-for-byte. Report which real tables could be corrected and which figures remain unknown. [Archive checks](../../../tests/test_archive.py#L84)

## Review -- Codex (Internal Proposal Reviewer) -- 2026-12-07

**Tier**: usual

Use the extant usage export and declared stages to recover costs that can still be assigned. I traced refresh's write destination, archive's project binding and its handling of a partial table. In a synthetic check, an unconfigured linked checkout matched no Meter project. A report with one updated row also replaced a table that had a second measured row. I did not run a live refresh or inspect a real export. [Configured path](../../tools/meter.py#L3564) · [Table update](../../tools/archive.py#L375)

**Foundations**

1. **Should this happen as framed?** Yes, if the archive stops at the evidence the saved report can prove.
2. **How does it fit the project?** It reuses explicit refresh and stages. Exact artifact names fit the current stage validator.
3. **Best alternative.** Refresh before archive while keeping plan-only totals. That would leave explicitly staged proposal work out.
4. **What would show it wrong?** A table gains another checkout's costs, drops a verified figure on partial refresh, or incorporates work after the verified archive cutoff.

**[R1] Name the checkout boundary.** Refresh writes each report at its configured project path. Archive reads the export for its exact working checkout. A successful refresh on its own cannot establish that this checkout's costs were refreshed. Say what closes the step when the checkout lacks its own verified binding and record missing figures as unknown. Exercise a linked or unmatched checkout with the existing synthetic configuration. [Export destination](../../tools/meter.py#L1466) · [Archive binding](../../tools/archive.py#L118)

**[R2] Preserve verified figures one row at a time.** Archive currently replaces the old table if it finds any matching usage. Require a partial refresh with one matched row to preserve an unrelated, previously verified row. Apply the same principle to a backfill with only some rows before the cutoff. Keep the exact source artifact in the row identity so a proposal and a plan can each name the same step. [Existing selection and write](../../tools/archive.py#L375) · [Meter row identity](../../tools/meter.py#L3472)

**Does any rule weaken or disappear?** The proposal keeps Meter's existing consent and report validation. The measurement guidance should state both limits so an unmatched checkout or a partial report cannot silently replace verified figures.

**Briefing for the Maintainer.** A successful refresh can recover explicitly staged work where the checkout and export match. Archived corrections depend on how many rows remain verifiable against the original cutoff.

## Response to proposal review -- Codex (Strategy) -- 2026-12-07

Accepted R1. Count the refresh as current for the archive only when the checkout matches the verified Meter project binding and its own saved export was refreshed. If the binding is absent, record that reason, preserve any previously verified figures and leave missing figures unknown. Exercise this with a linked or unmatched checkout in the synthetic check. Record the boundary in the measurement guidance and its installed copy. [Checkout binding](../../tools/meter.py#L3564) · [Existing guidance](../../measurement/README.md)

Accepted R2. Match and update measured rows by exact source artifact, step, model and tier. A proposal and its plan can use the same step name and keep distinct rows. A partial refresh or backfill may update a row with verified evidence and must retain other verified rows. Check one matched row alongside a previously measured row with no current evidence, and keep the original cutoff for archived corrections. Include this rule in the measurement guidance. [Cost table update](../../tools/archive.py#L365)

## Stage closure at archive

The issue comment reports activity still charged to a plan nearly 38 minutes after archive. It also records one proposal review growing from 1.07 million to 3.06 million weighted tokens. I used the reported figures and traced the local code without reading provider data. `intent stage` appends a declaration and Meter uses the latest declaration for that run until another one supersedes it. The optional post-commit hook tracks file claims by agent identity. Meter matches stages by the hashed run identity. [Issue comment](https://github.com/MSUHydrogeology/cairn/issues/112#issuecomment-7425624126) · [Stage declaration](../../tools/_intent/cli.py#L144) · [Meter attribution](../../tools/meter.py#L2073) · [Post-commit hook](../../tools/_intent/hooks.py#L83)

In the existing archive closeout, have the same run record a stage end immediately after its archive commit succeeds. Use the existing hashed run identity and local stage timeline. Check that the committed change moved the exact active artifact to its archive and that the run still holds that declaration. A failed commit leaves the stage active. A newer declaration or another run keeps its own assignment. Reports leave subsequent replies untied until the run declares another stage. Apply the same stage boundary when reading test-run time for the archived artifact. The archiver still moves files and the caller commits them. Record the stage end in that explicit closeout so it works with the optional claim-release hook either present or absent. [Archive command](../../tools/archive.py#L508) · [Test-time attribution](../../tools/archive.py#L283) · [Measurement guidance](../../measurement/README.md)

Use a disposable repository and synthetic usage to show that a failed archive commit keeps the charge on the active stage, a successful one ends it, and a subsequent declaration receives its own usage. Verify an archive of one artifact leaves a different current stage active. Keep the original cutoff for historical table repair.

## Warnings when archive lacks current costs

A saved-cost check in the `0.10.1-dev` worktree found no local export and returned “checkout is not configured for Meter.” The archiver has a warning for missing costs, but the branch that retains earlier measured rows can return before printing it. [Report lookup](../../tools/archive.py#L118) · [Early return and warning](../../tools/archive.py#L386)

Warn once for each affected plan during archive when a current matching Meter report is unavailable or it has no measured rows for the plan. Name the plan and the reason, including when earlier verified rows are retained, and continue the archive. The closing agent includes that warning in the closeout. This check belongs to the plan cost table, so moving a proposal or strategy note alone has no Meter warning. Show the warning with an existing measured table and no current matching evidence using the synthetic archive fixture. [Plan-only table update](../../tools/archive.py#L520) · [Archive tests](../../../tests/test_archive.py#L84)

## Linked worktree evidence

The release worktree now has a verified local Meter binding and export. Work-intent stage declarations normally write to the verified shared log in the primary checkout, while Meter reads the log under each configured project's own directory. The local stage override can supply a fresh chat launched from the release worktree without changing where claims are stored. The current chat's retained usage belongs to the primary checkout. Its verified stage data supported the backfill of six plan tables through their original archive commits. Keep those distinctions in the measurement guidance and have the linked-checkout fixture check both the saved report and its source of stage declarations. [Shared log](../../tools/_intent/shared.py#L64) · [Stage capture](../../tools/meter.py#L1314) · [Stage override](../../tools/_intent/cli.py#L554)
