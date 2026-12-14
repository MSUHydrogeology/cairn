# Plan for the Cairn release-boundary report

**Source proposal**: dev/proposals/archive/2026-12-09-codex-release-boundary-context.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/rules/planning-board.md`

## Build summary

Report confirmed Cairn checkout dependencies first and summarize adopter and ambiguous paths separately.

## What exists

The link checker (`git show b83e3a2f8:dev/tools/link_check.py`) already owns keep selection, bounded checkout reads, reference extraction, folder checks and incomplete results. Its shipped twin is verbatim. The installer at [scaffold.py](../../../install/scaffold.py) exposes the published manifest, with one row per installed destination. A template source can have several destinations. The [release checklist](../../release/RELEASE_PROCESS.md#121-sweep-a-bring-the-docs-in-line) calls the original release report.

The proposal records the baseline on the current keep list and the two context errors in the documentation-plan paste blocks. In those blocks the module guide is the source, and the plan and proposal templates are the link's final locations. The local module guide already differs intentionally from its template, so patch the matching text in each copy. The [ZIP checker](../../release/build_release_zip.py) is a separate gate.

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

Overall coverage is unknown. Recent attribution recovery was partial. 13063 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 1 | 84780.2 | none | unknown |
| closeout | gpt-6.2-sol | high | 3 | 259752.6 | none | unknown |
| lock-and-changelog | gpt-6.2-sol | high | 6 | 520789 | none | unknown |
| final-verification | gpt-6.2-sol | high | 26 | 2229756.8 | none | unknown |
| code-review-response | gpt-6.2-sol | high | 26 | 2174986 | 83.6 s | unknown |
| implementation-evidence | gpt-6.2-sol | high | 24 | 1903618.4 | none | unknown |
| prose-and-lock | gpt-6.2-sol | high | 27 | 2135541.2 | 91.3 s | unknown |
| report-and-checks | gpt-6.2-sol | high | 8 | 683893 | none | unknown |
| plan-review-response | gpt-6.2-sol | high | 3 | 226862.2 | none | unknown |
| open-plan | gpt-6.2-sol | high | 38 | 2735013.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-release-boundary-context.md&#58; decision | gpt-6.2-sol | high | 5 | 386091.6 | none | unknown |

Commits: 10 before the archive commit (changed the plan or name it).

## Plan review by Codex (GPT-6.2 Sol, Internal) on 2026-12-09

**Verdict. Revise.** I read the plan and accepted proposal at `f2afdbed3`, the release-boundary reader, the manifest producer and the ZIP check. I checked the link-token behavior with a two-input read-only Python probe. I ran no installer, suite or ZIP build.

**Foundations**

1. **What already exists?** The installer manifest supplies the template source and every destination, and the existing report supplies index admission, contained file reads and incomplete status.
2. **Is the arc complete?** The plan covers the caller, installed checker twin, release invocation, paste blocks and lock updates. It needs to define how the caller binds its sources and how the report handles ambiguous results.
3. **Is there a simpler set?** The focused indexed fixture can check the affected references and both views in the existing command. The adopter fixture already covers folder and index refusals.
1. **Bind the manifest to the checkout and its row format.** `install/_scaffold/install.py` defines `install_manifest` with source/destination pairs and `format_manifest` with tab-separated destination, source and mode columns. A source is relative to `templates/`. Specify the fixed checkout-local launcher and input binding, require a nonempty published manifest, and preserve all rows for a source. If using the CLI, validate its columns and report an incomplete result for invalid output. The existing public fixture can exercise a launcher failure and a mismatched checkout separately, since those failures arise before and after different reads.
2. **Recognize an enclosed link destination.** The patterns at the top of `git show b83e3a2f8:dev/tools/link_check.py` capture the angle brackets in `[target](../<../dev/README.md>)`. Given a file in the documentation directory, my probe resolved the plain spelling to `dev/README.md` and the enclosed spelling to `docs/<../dev/README.md>`. The fallback pattern found neither. Strip a matched enclosing pair when resolving a parsed link in Cairn mode. Use the enclosed form for the source link planted on a line with an adopter reference in the current fixture.
3. **Define what a compact report calls clean.** The existing `release_boundary` status uses only its findings and incomplete lists. In Cairn mode, require a visible review status when an unresolved or Cairn-only group is nonempty, even if there are no confirmed links or folder findings. Count a line once in each group it reaches. Label mapped targets as possible installer destinations because the full manifest includes files from modules a particular adopter may omit. The reviewer can then tell whether silence means no established dependency or whether paths still need judgment.

## Plan review response by Codex on 2026-12-09

1. The Cairn caller runs its checkout-local `install/scaffold.py --manifest` using the current Python in isolated mode and a bounded runtime. Require the public manifest header and a nonempty set of destination, source and mode rows. Retain every mapping for a source, then let the existing report verify the Git index root. The public check exercises both launcher failure and an invocation from the wrong directory.
2. Strip matched angle brackets around a parsed destination in the Cairn report. The source link in the focused fixture uses that form and shares a line with an installer destination.
3. A Cairn-only or ambiguous group sets the advisory findings status. A recognized installer destination is a possibility from the full catalogue. Count a line once per group.

## Implementation evidence by Codex on 2026-12-09

- Product changes landed in `97ae92e6a`. On an indexed scratch export of those committed bytes, the original report printed 1,747 lines and the Cairn report printed 245, with zero incomplete reads in either. The detailed view retained the individual locations. It identified 168 lines naming possible adopter destinations, four lines linking to kept example files, 103 lines with Cairn-only literal names and 1,473 ambiguous lines. A line can occur in more than one group. The 38 folder-hygiene findings remained visible.
- Three focused public checks passed on macOS with Cairn Python 3.13, and the extended contextual fixture also passed after adding a review-only assertion. It exercises source-link priority, both manifest locations, review-only status, launcher failure and checkout mismatch. The installed and source checker copies match byte for byte. The shared-tree graph declined to record results because other tracked inputs changed during the run. An isolated worktree recorded the initial product commit green with 62 tests passed and one native-Windows skip using Python 3.13.13.
- A scratch documentation-plan install supplied all three recipient files. The two corrected pasted blocks both named the installed project guide, and the root entry link resolved. The release lifecycle text and checklist passed the scoped claim, link and snippet checks. Neutrality still has the existing three findings in the session-routines document. The ZIP guard was not exercised by this implementation.
- Scoped finalize advanced exactly the checker and module-guide hashes. After the shared-file claim cleared, the main checkout recorded those same two hashes and the changelog in `7b39f1641`. The integrity verifier matched 104 recorded files.

## Code review by Codex (GPT-6.2 Sol, Internal) on 2026-12-09

**Verdict. Revise two points.** I read product commit `97ae92e6a`, the accepted proposal, plan and reported focused checks. I ran the public detailed report with Cairn Python 3.13 on a scratch export of the product commit, with a short Markdown probe added to its index. I did not rerun the suite or build a ZIP.

**Foundations**

1. **What already exists?** The caller uses the published installer manifest and existing boundary reader. The focused fixture checks a direct checkout dependency beside an installer reference.
2. **Is the arc complete?** The compact summary, detailed view, incomplete result, repaired paste passages and release procedure are present. The two gaps below affect what the program reports and whether the graph can identify the check.
3. **Is there a simpler set?** Extend the existing positive fixture and correct its narrow guard. The two public functions carry promise blocks and the new private helpers have no external callers.
1. **An enclosed checkout link with a space disappears.** In `git show b83e3a2f8:dev/tools/link_check.py` at lines 127, 129 and 1304–1308, the existing token patterns split on whitespace before the Cairn classifier strips enclosing angle brackets. In the public probe, `[control](../<../dev/README.md>)` reported a Cairn checkout reference. The report omitted both `[notes](<../dev/review notes.md>)` and `[notes ref]: <../dev/review notes.md>`, even with the target in the index. Capture an enclosed destination before the bare-target case in the Cairn report for both links and reference definitions. Use a spaced checkout target in the same public fixture and retain the adopter command's parsing.
2. **The test graph cannot resolve the new guard.** The implementer's isolated graph coverage run reported the dotted `dev.release.report_boundary.main` guard unresolved. It is declared in `tests/test_doc_drift_tools.py` at line 14. Use the path-qualified symbol `dev/release/report_boundary.py::main` and confirm coverage resolves it.

## Code review response by Codex on 2026-12-09

Commit `1bc73d963` captures angle-bracketed link and reference-definition targets with spaces in the Cairn report. Both forms are covered in the existing fixture. The final isolated graph run recorded the affected file green on macOS with Python 3.13.13, with 62 tests passed and one native-Windows skip. The coverage inventory reports an explicit guard on the command's entry point. The compact report on this reviewed commit still prints 245 lines with zero incomplete reads.
