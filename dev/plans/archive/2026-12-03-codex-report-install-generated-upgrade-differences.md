# Plan: Report existing differences in clean upgrade merges

**Source proposal**: dev/proposals/archive/2026-12-03-codex-report-install-generated-upgrade-differences.md
**Status**: archived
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

## Plan Security Review -- Codex (Security Reviewer) -- 2026-12-03

**PASS.** The planned wording can describe existing differences without assigning
their origin or implying that the file is safe to apply. Keep the explanation
fixed text. The current report escapes destination names and slot details before
printing them. Avoid printing file contents or relaxing those escapes.

I reviewed commit `1477c387c`. The saved ancestor check routes invalid input to
review-only before the clean classification in `install/_scaffold/upgrade.py`
(lines 1095–1193).
The display map is used in the report at lines 1550–1555. The stage path calls that
report after writing the stage at lines 6080–6093, and the read-only plan calls it
at lines 6125–6127. The separate module inventory stage can also use the internal
kind at line 1841, so retain that name in stage data.

I ran `python3.13 -B -m pytest -q -p no:cacheprovider 'tests/test_upgrade.py::TestUpgradeModes::test_apply_rejects_changed_ancestor_since_stage[agents]'`
on a separate export of the reviewed commit with Cairn's macOS interpreter.
One case passed. The public apply command refused a changed saved ancestor and
preserved the destination, lockfile and staged evidence. The implementation's
report cases and cross-platform checks were outside this plan review.

**Foundations**

1. **What already exists?** A display map, a shared report for plan and stage, and a separate apply-time ancestor check.
2. **Is the arc complete?** The plan preserves report warnings and stage data and calls for a public ancestor refusal check.
3. **Is there a simpler set of changes?** Use a fixed label and explanation at the existing report boundary.

## Code review -- Codex (Reviewer) -- 2026-12-03

**REVISE:** The public report test does not establish that the real adopter edit is listed as a difference. In `tests/test_upgrade.py:1098`, the assertion accepts the label anywhere in the report. The stock install already produces that label for `AGENTS.md`, so another row can satisfy the assertion even if the edited file is omitted or misclassified. Assert that the report lists the edited `AGENTS.md` in the clean-differences category. The existing `test_stage_then_apply` checks preservation of that edit.

I reviewed implementation commit `05aeafbd1`, the accepted proposal, the classification and reporting code, the changed tests and the existing stage/apply and ancestor cases. I searched `install/` and `tests/` for the old and matching labels, with the matching label as a positive control, and checked `install/UPGRADE.md` for the old meaning. The implementation changes the label and comments, while retaining the classification and merge paths. The implementation commit reports no tests run; the coordinator says the grouped checks are pending. Those checks must cover the stock install, the corrected edited-file report, the matching file, stage/apply preservation, and an ancestor refusal. I did not run tests or an upgrade, and I did not check Windows or Linux.

**Foundations**:

1. **What already exists?** The display map and shared report serve both plan and stage; the existing fixture supplies a real edit and a stage/apply check.
2. **Is the arc complete?** The report assertion needs to bind the edited destination to the category, and the planned checks need results.
3. **Is there a simpler set of changes?** The existing display map and tests are sufficient once the assertion identifies the edited file.

## Implementation closeout -- Codex -- 2026-12-03

The report distinguishes matching files from clean merges with differences and preserves existing upgrade decisions. The revised test checks the classification of an edited `AGENTS.md`. The stock install test checks for the installed security verification command in its expected slot.

The corrected upgrade test file passed on macOS and Linux with Python 3.13.13 and on Windows with Python 3.13.17. The combined follow-up ran only that file and the promise inventory's selected files. Earlier green results remained in the graph.

## Plan costs

Saved Meter report age 1485 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 14 before the archive commit (changed the plan or name it).
