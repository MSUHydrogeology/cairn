# Plan: Declare Python test hosts and retire whole-file waivers

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual 13b33cd54 (Terra, 2026-12-16), plan security cfc2704e1 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Development environments](../rules/development-environment.md)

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

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Code review -- Sol -- 2026-12-16

I found two problems in ordinary graph commands at `2cb194c87`.

1. A host comment edited in the working tree can hide a test from a run of the committed tree. `core/cli.py:324` gets the host roster through `roster.files_for_host`, which reads working-tree test files at `core/roster.py:480`. Then `core/run.py:1429` binds the actual run to `HEAD`, and `_ordinary_roster` intersects the committed file set with that already filtered roster. On a supported host, an uncommitted declaration for the opposite platform can remove a file even when the committed version is eligible. Keep the configured roster filter separate and apply source declarations once from the bytes used by the command. Check an ordinary run with a committed eligible file and an opposing comment in the working tree.
2. With a roster, `status` loses the path and line for invalid declarations. The call to `run.host_roster` at `core/cli.py:344` raises before `status.status_command` can report the error. The CLI prints only the exception type. Preserve the path and line through that route. The committed `test_conflicting_declarations_refuse_public_commands` already checks for the path and would fail at its `status` assertion.

**Coverage.** I followed the public routes, both release commands’ committed-source check, and the named failure, skip and must-pass controls. The handoff selects the graph release and roster tests. I read the Mac, Linux and Windows preview evidence and did not start a graph run. The waiver removal intentionally makes a legacy-listed failure or skip a gap. An explicit Python file mark grants no case skip, and source case approvals stay separate.

**Planned symbols checked:** `NativeMark`, `scan.test_host`, `python.marks._whole_file_host`. I repeated the search for `Test host:` and `read_accepted`, using the shared scanner and the old status reader as positives. The added roster helper reuses the reader hook and `release.platform_files`. The changed public interfaces carry Promises.
