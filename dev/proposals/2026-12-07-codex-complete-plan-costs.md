# Record proposal work and refresh plan costs before archive

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Target**: v0.10.1
**Rules that apply**: [Testing](../rules/testing.md) and [working agreements](../rules/working-agreements.md)

## Decision summary

Refresh Meter before archiving plans, include explicitly declared proposal steps in their cost tables, and correct stale archived tables where the original costs can be recovered.

## Context

Three parts of [issue #112](https://github.com/MSUHydrogeology/cairn/issues/112) are on the v0.10.1 board. The archiver reads the saved project export and reports its age. It selects the rows whose plan path equals the live plan path, so it misses replies staged against the source proposal. A past correction updated five archived tables from verified Meter evidence in `f1b0260fa`. Another historical correction found that Meter had kept charging some replies to plans after archive, so a later report can contain extra work as well as recover missing work. I traced the export and the archiver. I did not refresh a live Meter or inspect provider data. [Release board](../PLANNING.md#v0101) · [Saved-cost read](../tools/archive.py#L118) · [Row selection](../tools/archive.py#L365) · [Earlier archive decision](archive/2026-11-26-codex-meter-plan-closeout.md#context)

## Proposal

- **Refresh once per archive batch.** Before moving ready plans, the agent closing them runs the existing explicit `meter.py refresh --json` from the checkout. Meter checks its existing consent and updates the sanitized project export. The archiver still reads that export. If refresh is disabled, partial or unavailable, retain verified figures with their age or mark missing figures unknown. Record the outcome without holding the archive open. [Refresh and export](../tools/meter.py#L4468) · [Meter use](../measurement/README.md)
- **Include the source proposal's named steps.** At drafting and review, use the existing `intent.py stage` command with the exact proposal path and step. At archive, read declared steps from the plan's exact `Source proposal` and its pre-archive path as well as the plan's own path. Identify proposal steps in the existing table. If one proposal leads to multiple plans, name one plan in the opening records to carry those proposal costs so the same work isn't counted twice. Keep unmatched work unknown. [Stage command](../tools/_intent/cli.py#L144) · [Existing table](../tools/archive.py#L365)
- **Correct recoverable stale tables once.** Inspect the archived cost tables and name the ones to correct. Later aggregate rows qualify only if their latest counted reply predates the original archive cutoff and their project and artifact match. Preserve verified figures when a row spans the cutoff or evidence is missing. Change only each named table and its evidence note. Use a separate commit so the plans' decisions, implementation history and original commit counts remain intact. [Meter row times](../tools/meter.py#L3490)

Keep the archive command's existing move rules and Meter's consent, report and ledger formats. Put the refresh and stage instructions in the existing measurement guidance and its installed copy. Update the archive tool and its shipped copy where they select and render the rows. Use the standard tier to review how the work fits together. The separate v0.11 Meter and Pulse split is tracked in `cc51ccdbb`. [Measurement guidance](../measurement/README.md) · [Installed guidance](../../templates/core/dev/measurement/README.md) · [Shipped archiver](../../templates/modules/default-on/archive.py)

## Shown working

Use the existing archive fixture and a synthetic Meter export with plan, proposal and unrelated rows. Show that archive includes only the matched steps and records missing evidence honestly. In an archived copy, show that a late or mixed row cannot overwrite a verified figure and the text outside the cost record stays byte-for-byte. Report which real tables could be corrected and which figures remain unknown. [Archive checks](../../tests/test_archive.py#L84)
