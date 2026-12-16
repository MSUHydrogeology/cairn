# Plan: Declare Python test hosts and retire whole-file waivers

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Development environments](../rules/development-environment.md)

## Build summary

Declare which host runs each platform-specific Python test file before the graph checks its results, and retire the lists that waived whole-file failures and skips.

## What exists

`scan.Reader.file_marks` reads `Test host:` comments for other languages. Python's `file_marks` hook in `languages/python/marks.py` reads `native` decorators and recognizes certain module-level pytest skips for ordinary runs without a roster. `status.with_skip_mark_leftout` already feeds ordinary runs and reports. Release reads committed bytes through those reader hooks and applies `release.platform_files` to the independent roster, or to configured tests when there is no roster. The waiver reader in `status.py` has two live verdict callers, `status_command` and `release._release_verdict`. Searches for `Test host:` and `read_accepted` found the existing native-language reader and the current release caller. Reuse these routes and verify the remaining callers when implementing.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `scan.test_host` | Extract the shared comment syntax from the existing scanner for both reader routes. Promises: Return `nt` or `posix` from a declaration, return `None` for another comment, and refuse any other declared value with the file and line number. |
| `python.marks._whole_file_host` | Read one declaration from actual Python opening comments. Reuse Python tokenization and the shared comment syntax to distinguish source comments from strings and report misplaced or repeated declarations. |

## The work

1. In `dev/tools/_test_graph/core/scan.py` and `languages/python/{marks,reader}.py` under that package, extend the existing `file_marks` hook to report an opening `# Test host: posix` or `# Test host: nt` as a mark keyed by the file path. Read comments as source data, including before a module docstring with a blank line after the comment block. A string or docstring containing the phrase is ordinary text. Refuse invalid, misplaced, repeated or conflicting declarations. Keep Python case-level `native` decorators and exact parameter variants. Keep matching Python case marks alongside the file declaration, including Session’s parameter variants. Refuse a case assigned to the opposite host. Keep existing readers for other languages unchanged.
2. In `core/{status,run,cli,roster,release}.py`, apply explicit file marks to ordinary runs, status, host-specific roster listings and both release commands. Within a roster the eligible files satisfy both sources. For ordinary runs without a roster, keep the existing plain pytest platform-skip inference for files without an explicit declaration. A declared file on its required host stays eligible even if a pytest skip later fires. Propagate invalid or conflicting host declarations as command errors. Use committed bytes in release, preserve checks on whether an eligible host runs a marked file, and refuse a declaration that leaves a host's must-pass file outside that host's release set. Keep change-based selection, release-only scheduling, result keys and environment acceptance on their existing routes.
3. Remove `read_accepted`, both filenames, parser code, and waiver-specific messages and verdict branches from `core/{status,release}.py` and the command description in `core/cli.py`. Status needs green results for applicable files and an accepted environment. A required failure or missing result leaves a release gap. Keep the protected case-skip policy, both approved case skips in `pyproject.toml`, and the must-pass rules. Legacy files have no waiver effect regardless of their contents.
4. Delete `tests/graph_accepted.txt`. Add `# Test host: posix` to `tests/test_session_interpreter.py` and the six Meter files the list named, `tests/test_meter.py`, `tests/test_meter_config.py`, `tests/test_meter_ledger.py`, `tests/test_meter_readers.py`, `tests/test_meter_report.py`, and `tests/test_meter_stages.py`. Preserve the tests and their runtime skips. The Session interpreter test is in the security tier. The plan's Security Review checks its shell-script fixture, the unchanged 37 Session case marks and variants, and continued enforcement of required tests, including the two approved case skips.
5. Update public Promises and the narrow Guards on tests that check them. Update `dev/modules/test-graph.md` and its copy in `templates/modules/default-on/test-graph.md`. Match edited graph sources byte for byte under `templates/modules/default-on/_test_graph/` and give the quality plan the affected paths. The security manifest plan owns the protected-surface rule. The quality plan owns the test README, release procedure, upgrade guide, and changelog. Treat whole-file declarations on protected test surfaces as cuts on the affected hosts. Tell adopters to inspect both legacy names under their configured test root, convert genuine platform restrictions to declarations, report remaining gaps and leave local lists for the project to remove.

## Scope check

Implements the host membership and waiver retirement accepted in `b1c6b1cb2`. Whole-file waivers for failures and skips end under that Decision. Source-based case-skip and must-pass checks retain their existing thresholds.

## Shown working

- Extend `tests/test_test_graph_release.py` and `tests/contract/test_test_graph_roster.py` using `tests/_graph_fixture.py` and disposable projects. Exercise both declaration values with and without a roster. Check ordinary preview, status, applicable roster listings, release and spot-check membership. Plant a conflicting pair and verify refusal. Keep the plain pytest skip control in `test_ordinary_skip_leaves_a_required_gap_in_both_release_commands`. Show that a required failure, skip or missing result leaves a gap even with committed legacy entries for both names. Include a must-pass file assigned away from its required host as the protected refusal control.
- Remove the obsolete acceptance parser check from `tests/test_test_graph_store.py`, its obsolete guard and the reader stub in `tests/test_test_graph_project_trust.py`. Keep existing skip and native variant controls. Confirm by reading the real membership and policy that the seven declarations are eligible on Mac and Linux and exclude only those seven files on Windows at the same revision.
- Apply standing prose gates and verify source and installed copies. After all plans from the source proposal are implemented, use the canonical Cairn interpreter and the named graph batch to run affected files once. Use the shared coverage handoff check on the committed changes and record the host, interpreter, results and any missing evidence. The Maintainer's hold includes graph commands before integration.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex Sol (Security Review) -- 2026-12-16

The seven declarations record existing platform restrictions. The plan needs to keep file membership separate from case-skip approval and prove that host listings use the requested host.

1. **What already exists?** I read the committed Session interpreter fixture at `e557c94d1`. Its module skip names Windows, and its stand-in writes an executable `#!/bin/sh` script. A syntax-only count found 37 test functions with 37 `posix` decorators, nine with explicit variant lists. The Session file is in the security tier and absent from Mac's must-pass list. Both approved case skips name separate Windows tests. [Session fixture](../../tests/test_session_interpreter.py) · [release policy](../../pyproject.toml)
2. **Is the arc complete?** `Candidate.accepts_skip` calls `native_host` before it checks approved skips. `native_host` falls back to a file mark for an otherwise unmarked case. A Python file declaration could therefore cause an independently approved skip on the declared host to be refused as a native skip. Specify that Python file declarations decide membership and Python decorators decide native case skips. Preserve the shared fallback for other languages. In the existing release fixture, keep one approved skip accepted and an unapproved skip refused within a declared protected file on its own host. [Release membership and skip policy](../tools/_test_graph/core/release.py) · [release tests](../../tests/test_test_graph_release.py)
3. **Is there a simpler set of changes?** Reuse the host filter with marks keyed by path. Reader `left_out` follows the process host, and ordinary status currently catches mark errors as absent. For the planned roster fixture, check both requested hosts from one process and assert that the conflicting source fails through ordinary preview, status, the host listing, and both release commands. This checks the routes where a test could silently disappear or a bad declaration could be ignored. [Roster command](../tools/_test_graph/core/roster.py) · [status mark reader](../tools/_test_graph/core/status.py)

I read the committed policy and callers and counted the decorators from source. The Maintainer's hold covered all graph commands, so host execution remains unverified.

## Plan review -- Terra (Reviewer) -- 2026-12-16

The plan follows the accepted host and waiver scope, but its checks leave the new declaration parser's boundary unproved.

1. **What already exists?** I checked the proposal and searched the committed graph for `Test host:` and `read_accepted`. The shared scanner reads native-language comments; Python has a separate `file_marks` hook. The two live waiver callers are status and release, as the plan says. The existing native runner tests exercise other languages, so they do not establish the Python comment boundary. [Scanner](../tools/_test_graph/core/scan.py) · [Python marks](../tools/_test_graph/languages/python/marks.py) · [native runner tests](../../tests/test_native_runners.py)
2. **Is the arc complete?** Step 1 promises to reject invalid, misplaced and repeated declarations while ignoring strings and docstrings, but the shown-working section explicitly plants only a conflict. A tokenizer could mistakenly interpret a docstring as a declaration or silently ignore a misplaced declaration without that check failing. Add disposable-project checks through a public graph command for a docstring containing the phrase, an opening comment separated from the docstring by a blank line, and invalid, repeated and misplaced declarations. Assert ordinary text remains eligible and each invalid declaration errors with its file and line. [Plan work and shown-working sections](#the-work)
3. **Is there a simpler set of changes?** The existing reader hook and source scanner are the appropriate reuse points. I found no additional waiver caller in my `git grep` of the graph and tests. I did not run graph commands under the Maintainer's hold, and I have not checked behavior on either host.
