# Choose an architecture tool by the question it answers

**Author**: Codex (Implementation)
**Date**: 2026-12-04
**Status**: settled
**Type**: tool-analysis

## Summary

Use the architecture review to decide what deserves attention, the code map to find where to look, and source promises to decide what behavior to preserve. A short layout page helps when people repeatedly need to find the same shared tool or the state it owns. Cairn's comparison supports a shared handler for two similar record moves and keeping the current test runner design.

## The question

Can a scientist find the entry point for moving an installed documentation plan, see what state the move affects, and find a check that shows their edits survive?

## Method

All four inputs came from Cairn revision `92bb9fa92a68d4e98c8e3c50e1b2ac6eb3161ed0`. The installer and map tool came from `git archive REV install dev/tools/code_map.py`. Running `python -I dev/tools/code_map.py --root install` in the export completed on macOS with 45 files and no reported omissions or diagnostics. The map was scoped to the installer. The [upgrade guide](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/install/UPGRADE.md#moving-the-documentation-plan-into-dev), recording handler and [public checks](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/tests/test_upgrade_documentation_plan_moved.py) supplied the independent answer key. This was one agent comparison of Cairn's own material.

## Findings

| Tool | Entry point | State or downstream effect | Evidence that edits survive |
|---|---|---|---|
| Architecture review | Points to scaffold and upgrade as workflows to trace. | Identifies the lock and install records as contracts. Misses the specific record and merge base. | Calls for keeping integration and security checks. Gives no named check for this move. |
| Read-only code map | Finds the public `cmd_upgrade` and integrity verifier. | Finds the upgrade module. Its public inventory omits the private move handler and does not trace the record or merge base. | Gives source locations. Establishes no behavior. |
| Cairn layout trial page below | Names the public command and owner. | Names the file, lock and cached merge base and who writes each. | Points straight to the edited-file and following-upgrade checks. These pointers were curated. |
| Source promises | Connects upgrade dispatch to the operation's owner. | States that recording refuses while the file is at its old path. The detailed move and cache behavior still needs the handler and tests. | Gives the condition a guard should preserve. The executable check supplies the result. |

### Cairn layout trial page

**Folders**

- `install/` holds the public scaffold command, integrity verifier and owner instructions.
- `install/_scaffold/` holds upgrade decision and state handling.
- `tests/` holds the public move and upgrade checks.

**State**

- The owner moves the editable Markdown with Git.
- The upgrade recorder owns the installed destination in `dev/.cairn/cairn-lock.yml`. The upgrade also uses a cached merge base where the lock names one.

**Central tools**

- `python install/scaffold.py upgrade --target PROJECT --documentation-plan-moved` records the owner's move. Check the edited-file case and the ordinary upgrade before and after recording in the public checks linked above.
- `install/verify_integrity.py` checks the recorded path and hash. The same test file exercises the verifier after the move.

### Action card for inherited upgrade code

The existing documentation-plan move and the accepted architecture-rubric move both record a move the owner performs. Options were keeping the existing single-purpose handler and building another, sharing a fixed two-entry table, or letting projects configure moves. The fixed table gives two concrete consumers one refusal path. The card specifies an improvement the next plan can verify: after moving an edited rubric, compare its bytes with the original, verify the relocated record and preserved merge base, and make an ordinary upgrade preview. The starter state has one edited rubric at the old path. The expected result is one rubric with the same bytes at the new path, and no duplicate proposed. A collision must preserve both files and the lock. The accepted move remains the implementation and verification record.

### Action card for a new graph design

A test run can outlast edits in another checkout. Options were discarding the entire run, narrowing the runner to a list of explicitly selected inputs without a stable checkout, or keeping the current private checkout and rechecking applicability before publishing. Keep the current design. The promise is that a test reads the acquired input and its result applies only while the watched promises and evidence still agree. The existing edit-and-revert case shows the first part and the lasting-edit case shows which result must be refreshed. The recorded macOS setup took 0.75 seconds compared with 9.05 seconds for one eligible saved test file. That comparison describes those runs. [Independent review and verification](../plans/archive/2026-12-03-codex-retain-graph-results-during-edits.md#closeout----codex----2026-12-04)

## Recommendation

Use the lightest tool that answers the live question. Keep the existing rubric and its contrast between inherited and new projects. The cards sharpened one preserving check and justified keeping the second design. The shipped rubric already asks for these checks, so no additional step is warranted from this comparison alone.

## Open questions

Try the same navigation task with a maintainer of an inherited project and a maintainer of a small new project. Record whether they found the shared owner, avoided a needless copy, or chose a better preserving check, along with the effort to keep the layout page current. Use the result to decide whether to add the page or a decision prompt.
