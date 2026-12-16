# Plan: Declare Python test hosts and retire whole-file waivers

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual 13b33cd54 (Terra, 2026-12-16), plan security cfc2704e1 (Sol, 2026-12-16), code usual 09900a7b6 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Development environments](../../rules/development-environment.md)

## Build summary

Declare which host runs each platform-specific Python test file before the graph checks its results, and retire the lists that waived whole-file failures and skips.

## What exists

`scan.Reader.file_marks` reads `Test host:` comments for other languages. Python's `file_marks` hook in `languages/python/marks.py` reads `native` decorators and recognizes certain module-level pytest skips for ordinary runs without a roster. `status.with_skip_mark_leftout` already feeds ordinary runs and reports. Release reads committed bytes through those reader hooks and applies `release.platform_files` to the independent roster, or to configured tests when there is no roster. The waiver reader in `status.py` has two live verdict callers, `status_command` and `release._release_verdict`. Searches for `Test host:` and `read_accepted` found the existing native-language reader and the current release caller. Reuse these routes and verify the remaining callers when implementing.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `NativeMark` | Distinguish file membership from permission to skip a case. An empty variant set approves no cases. |
| `scan.test_host` | Extract the shared comment syntax from the existing scanner for both reader routes. Promises: Return `nt` or `posix` from a declaration, return `None` for another comment, and refuse any other declared value with the file and line number. |
| `python.marks._whole_file_host` | Read one declaration from actual Python opening comments. Reuse Python tokenization and the shared comment syntax to distinguish source comments from strings and report misplaced or repeated declarations. |

## The work

1. In `dev/tools/_test_graph/core/scan.py` and `languages/python/{marks,reader}.py` under that package, extend the existing `file_marks` hook to report an opening `# Test host: posix` or `# Test host: nt` as a mark keyed by the file path. Read comments as source data, including before a module docstring with a blank line after the comment block. A string or docstring containing the phrase is ordinary text. Refuse invalid, misplaced, repeated or conflicting declarations. Keep Python case-level `native` decorators and exact parameter variants. Keep matching Python case marks alongside the file declaration, including Session’s parameter variants. Refuse a case assigned to the opposite host. Keep existing readers for other languages unchanged.
2. In `core/{status,run,cli,roster,release}.py`, apply explicit file marks to ordinary runs, status, host-specific roster listings and both release commands. Use the requested host for roster listings, even when listing Windows from Mac. Within a roster the eligible files satisfy both sources. For ordinary runs without a roster, keep the existing plain pytest platform-skip inference for files without an explicit declaration. A declared file on its required host stays eligible even if a pytest skip later fires. Propagate invalid or conflicting host declarations as command errors. Use committed bytes in release, preserve checks on whether an eligible host runs a marked file, and refuse a declaration that leaves a host's must-pass file outside that host's release set. Route file eligibility and case skips separately. Python file declarations decide membership. Only the decorators establish Python native case marks and variants. Keep other readers’ existing file-to-case fallback. Keep change-based selection, release-only scheduling, result keys, and environment acceptance on their existing routes.
3. Remove `read_accepted`, both filenames, parser code, and waiver-specific messages and verdict branches from `core/{status,release}.py` and the command description in `core/cli.py`. Status needs green results for applicable files and an accepted environment. A required failure or missing result leaves a release gap. Keep the protected case-skip policy, both approved case skips in `pyproject.toml`, and the must-pass rules. Legacy files have no waiver effect regardless of their contents.
4. Delete *tests/graph_accepted.txt*. Add `# Test host: posix` to `tests/test_session_interpreter.py` and the six Meter files the list named, `tests/test_meter.py`, `tests/test_meter_config.py`, `tests/test_meter_ledger.py`, `tests/test_meter_readers.py`, `tests/test_meter_report.py`, and `tests/test_meter_stages.py`. Preserve the tests and their runtime skips. The Session interpreter test is in the security tier. The plan's Security Review checks its shell-script fixture, the unchanged 37 Session case marks and variants, and continued enforcement of required tests, including the two approved case skips.
5. Update public Promises and the narrow Guards on tests that check them. Update `dev/modules/test-graph.md` and its copy in `templates/modules/default-on/test-graph.md`. Match edited graph sources byte for byte under `templates/modules/default-on/_test_graph/` and give the quality plan the affected paths. The security manifest plan owns the protected-surface rule. The quality plan owns the test README, release procedure, upgrade guide, and changelog. Treat whole-file declarations on protected test surfaces as cuts on the affected hosts. Tell adopters to inspect both legacy names under their configured test root, convert genuine platform restrictions to declarations, report remaining gaps and leave local lists for the project to remove.

## Scope check

Implements the host membership and waiver retirement accepted in `b1c6b1cb2`. Whole-file waivers for failures and skips end under that Decision. Source-based case-skip and must-pass checks retain their existing thresholds.

## Shown working

- Extend `tests/test_test_graph_release.py` and `tests/contract/test_test_graph_roster.py` using `tests/_graph_fixture.py` and disposable projects. Exercise both declaration values with and without a roster. Check ordinary preview, status, applicable roster listings, release and spot-check membership. List both hosts from one process. Refuse a conflicting pair through preview, status, the host listing, and both release commands. On a declared file’s own host, accept its independently approved case skip and refuse an unapproved skip. Keep the plain pytest skip control in `test_ordinary_skip_leaves_a_required_gap_in_both_release_commands`. Show that a required failure, skip or missing result leaves a gap even with committed legacy entries for both names. Include a must-pass file assigned away from its required host as the protected refusal control.
- Check an opening comment followed by a blank line and a docstring. The same phrase in the docstring alone must leave the file eligible. Use disposable inputs through the preview command for invalid, repeated, and misplaced declarations. Require the path and line for each error.
- Remove the obsolete acceptance parser check from `tests/test_test_graph_store.py`, its obsolete guard and the reader stub in `tests/test_test_graph_project_trust.py`. Keep existing skip and native variant controls. Confirm by reading the real membership and policy that the seven declarations are eligible on Mac and Linux and exclude only those seven files on Windows at the same revision.
- Apply standing prose gates and verify source and installed copies. After all plans from the source proposal are implemented, use the canonical Cairn interpreter and the named graph batch to run affected files once. Use the shared coverage handoff check on the committed changes and record the host, interpreter, results and any missing evidence. The Maintainer's hold includes graph commands before integration.

## Review outcomes

1. Taken. Use existing disposable projects to distinguish valid opening comments from ordinary text and to check placement errors.
2. Taken. Step 2 separates file eligibility from case approval, keeping the protected skip controls and all 37 Session marks.
3. Taken. List both requested hosts in one process and propagate declaration errors on each public route.

4. Taken. Step 2 gets candidate paths from the configured roster. The ordinary command applies declarations once to the source bytes it inspects. This also removes a second read of every test file.
5. Taken. Status reports an invalid declaration through its existing source reader so the message includes the file and line.

## Implementation closeout -- Codex -- 2026-12-16

I compared the rosters for one revision. All seven POSIX files remained eligible on Mac and Linux, and none was eligible on Windows. A disposable project on Mac with Python 3.13.13 showed the edited exclusion in preview. The run refused the uncommitted exclusion and honored the committed one, including after a comment-only edit. Preview, status, and the roster named the path and line for a repeated declaration. The source and installed copies matched. Existing skip approvals and must-pass lists stayed in force.

The existing store test first built an obsolete mark by hand. Its replacement called the reader without the source-only root setting and failed on Mac and Linux. I verified both platforms’ declarations against the matching approval and eight negative cases, then passed `root=None` in the test. The two selected files passed all 157 cases on each host. No launch, membership, or case-approval rule changed in that repair.

The [joint graph check](2026-12-16-quality-check.md#joint-graph-check) covers this plan.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-16 UTC was 69.1% (3,398 of 4,915 recorded replies assigned to a plan or proposal). Meter collection incomplete (source_too_large). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| code revision&#44; supply the source-only reader configuration | gpt-6.2-sol | high | 6 | 49045.5 | none | unknown | none |
| code revision&#44; restore the case-skip control | gpt-6.2-sol | high | 14 | 122705.6 | none | unknown | none |
| revise-roster | gpt-6.3-astra | frontier | 19 | 1897636.4 | none | unknown | none |
| revising-code | gpt-6.3-astra | frontier | 10 | 894027.6 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 5 | 71837.2 | none | unknown | none |
| host-integration | gpt-6.3-astra | frontier | 13 | 1346705.6 | none | unknown | none |
| implementation | gpt-6.1-terra | medium | 81 | 508713.45 | none | unknown | none |
| security-review | gpt-6.2-sol | high | 17 | 315332.3 | none | unknown | none |
| draft | gpt-6.2-sol | high | 20 | 355366.8 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).
