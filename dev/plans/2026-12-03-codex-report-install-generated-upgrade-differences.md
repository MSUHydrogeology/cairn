# Plan: Report existing differences in clean upgrade merges

**Source proposal**: dev/proposals/archive/2026-12-03-codex-report-install-generated-upgrade-differences.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Explain what the upgrade planner can verify when a file merges cleanly and differs from the saved template.

## What exists

The merge planner already distinguishes a clean merge with template differences from one with matching bytes. The report maps this kind to a label that calls the differences local edits. A stock module can fill an AGENTS.md slot before the first upgrade. The current integrity digest is mutable after finalization.

## The work

- In `install/_scaffold/upgrade.py`, use a neutral label and a brief explanation for the existing clean-merge-with-differences report category. Tell adopters that installer-filled content can account for a difference. Preserve the clean category for a file matching the rendered template. Update comments next to the category, comparison and report tests.
- Apply the wording to this report category across mergeable files. Keep the internal kind, staging/apply decisions, digests, ancestor validation, conflict, review-only and verbatim output. Use the existing display map and report routine. Update `install/UPGRADE.md` only if an instruction cites the old display meaning. No governing rule change.

## Scope check

Preserves the accepted proposal and its review response.

## Shown working

Update the public report cases in `tests/test_upgrade.py`. Prove an untouched stock install actually contains the default module's filled AGENTS.md slot, then check the first report avoids false attribution. Check a real adopter edit and a matching file with the existing fixture. Use the nearest existing public stage/apply case to show the adopter edit survives. Keep one relevant ancestor refusal check. Do not restore the retired test that asserted the wrong label.
