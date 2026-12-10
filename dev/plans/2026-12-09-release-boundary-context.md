# Plan for the Cairn release-boundary report

**Source proposal**: dev/proposals/archive/2026-12-09-codex-release-boundary-context.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/rules/planning-board.md`

Proposed paths:
- `dev/release/report_boundary.py`

## Build summary

Report confirmed Cairn checkout dependencies first and summarize adopter and ambiguous paths separately.

## What exists

The [link checker](../tools/link_check.py) already owns keep selection, bounded checkout reads, reference extraction, folder checks and incomplete results. Its shipped twin is verbatim. The installer at [scaffold.py](../../install/scaffold.py) exposes the published manifest, with one row per installed destination. A template source can have several destinations. The [release checklist](../release/RELEASE_PROCESS.md#step-1-bring-the-docs-in-line) calls the original release report.

The proposal records the baseline on the current keep list and the two context errors in the documentation-plan paste blocks. In those blocks the module guide is the source, and the plan and proposal templates are the link's final locations. The local module guide already differs intentionally from its template, so patch the matching text in each copy. The [ZIP checker](../release/build_release_zip.py) is a separate gate.

## The work

1. **Bind the Cairn caller.** Add `dev/release/report_boundary.py` with `main` and an explicit `--details` option. Invoke it as `python -B -m dev.release.report_boundary` from the Cairn checkout. Check that the run directory is this script's own checkout root before loading its files. Use the existing scaffold manifest entry at its fixed checkout path and pass its source/destination mapping as data to the existing report, using the same keep file. Preserve all destinations per template source. The caller reports `INCOMPLETE` with exit 2 on a failed manifest or checkout binding. Share a fixed-path loader already in the repo where it fits, or use the existing scaffold CLI at its absolute path with a bounded runtime and parse its published rows. It never looks for an installer in an adopter checkout.
2. **Classify references in the existing report.** Give the shared report an optional published manifest and detailed view for the Cairn caller. For each existing local Markdown link or definition, resolve the target from its source path first. A root development target is a Cairn finding, even when the same line names an installed file. Explicit backticked `cairn/dev/` references follow the ZIP checker's convention. Where a source is a template, resolve the link from each known installed location and require every applicable target to be an exact installed development destination before treating it as installed guidance. Mixed or unmatched installed development targets stay in review. A kept nested example target can be identified as a kept path. Process literal tokens outside already-classified links. Exact adopter-only names can be summarized as installed destinations, names present in both contexts or neither stay ambiguous, and exact Cairn-only literal names have their own review group. Keep grouped counts and source filenames in the compact view. The detail view keeps source locations and targets. Count distinct reported lines within each group. Preserve ordinary adopter invocations and their output, entry-file exemption, folder checks and incomplete rules.
3. **Fix the confirmed reference problems.** In the documentation-plan guide and its local copy, correct the two plan/proposal paste blocks so their targets are relative to the receiving file. A project-relative code reference is acceptable if it makes the intended location unambiguous. Check the selected approach in the two actual recipient paths. Keep the valid root entry-file block. Correct the published lifecycle passage to place the documentation gate at its actual point in Cairn's release process. Update the release checklist invocation and explain the compact and detailed reports. Refresh the lock records for the edited installed checker and module guide with the existing finalize route. Record the changed release report in the existing Unreleased changelog entry.

## Scope check

The accepted work is the Cairn advisory report and the confirmed documentation repairs. It reuses the installed report, keeps the keep-list formats, and provides no new release gate. The separately reported ZIP directory-link issue stays outside this plan. The lifecycle passage documents the existing trigger. It changes no governing procedure.

## Shown working

- Use the existing public release-boundary tests for the adopter behavior and extend that coverage over the new Cairn command. Use a small indexed checkout with one template source installed at more than one location, a valid installed target, a mixed or unresolved target, an exact name in both namespaces, and a real source link on a line with an installer destination. The compact and detailed views must keep the real link visible. Exercise a missing manifest or mismatched checkout at the caller. Keep the existing containment and incomplete checks.
- Run the compact and detailed Cairn report on the current keep list and record measured counts. Spot-check known examples, including installer destinations, a kept nested example link and an unresolved literal. Check the two documentation blocks against their real installed destinations in a scratch install. Use the scoped claim, link, snippet and neutrality checks and compare the checker with its template copy. Use Cairn's Python 3.13 on macOS.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
