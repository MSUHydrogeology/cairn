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

Update the public report cases in `tests/test_upgrade.py` and the existing report assertion in `tests/test_upgrade_added_slots.py`. Prove an untouched stock install actually contains the default module's filled AGENTS.md slot, then check the first report avoids false attribution. Check a real adopter edit and a matching file with the existing fixture. Use the nearest existing public stage/apply case to show the adopter edit survives. Keep one relevant ancestor refusal check. Replace the retired characterization with a check of the corrected public report.

## Plan review -- Codex (Reviewer) -- 2026-12-03

**REVISE:** The plan omits an existing public report test that asserts the old label. `tests/test_upgrade_added_slots.py:528` expects `locally-modified (merged clean)` for a README. Changing the label as planned will break that test. Add that file to the work and update its assertion to check the new category while preserving its added-slot behavior.

I read the plan and accepted proposal at `e743cbb66`, the report and relevant public upgrade cases at that commit, and searched `install/` and `tests/` for both current labels. That search found the positive cases in `tests/test_upgrade.py` as well as the omitted test above. I did not run tests or an upgrade; the planned public-path checks must establish the stated behavior. The separate Security Review remains required.

**Foundations**:

1. **What already exists?** The display map and report routine in `install/_scaffold/upgrade.py` already present the two clean categories; existing public tests exercise reporting and stage/apply.
2. **Is the arc complete?** The report change covers the accepted outcome, but the added-slot test must follow the renamed label as noted above.
3. **Is there a simpler set of changes?** Reusing the current category and report routine is simpler than introducing a second baseline and preserves the accepted scope.
