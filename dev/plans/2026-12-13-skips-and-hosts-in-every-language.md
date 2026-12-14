# Plan: Skips with reasons and platform-only tests in every language

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Proposal costs**: omit
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

The nine other test languages save each skipped case with its reason and source, declare platform-only files and cases in one comment form, and go through the release skip checks Python's skips already pass.

Plan 4 of five, from the accepted Amendment. Plan 5 brings the docs up to date. Paths are under `dev/tools/_test_graph/` unless written out. Line numbers are at `4eea2d221`. Plan 3 edits several of the same files (`languages/scan.py`, `languages/__init__.py`, `core/store.py`, `languages/matlab/runner.py`, `languages/build.py`, `languages/python/runner.py`), so this plan's code starts after plan 3's code is committed, and the implementer rereads those files then.

## What exists

- **Skip records.** A runner's `fold` row may carry `skips`: per skipped case, `outcome` (`skipped`, `xfailed`, `xpassed`), `phase` (`setup`, `call` or None), `reason` and `source` (`core/store.py` lines 60 to 61 and 311 to 319). Only Python's runner gives them (`languages/python/runner.py` lines 416 to 420). The other nine report a skip only as the case outcome `incomplete` (`languages/launch.py` line 52; `case_outcomes` line 709), so their skipped cases are saved unnamed and `release.skip_gap` (`core/release.py` line 258) refuses them in a no-skip tier. The graph format already allows `skips` on every record; no format change is needed.
- **What the frameworks give.** Each framework's skip carries a reason except Julia's: its `Test.Broken` holds only `test_type` and `orig_expr`, with no line (checked on this Mac with Julia 1.13.4). Rust's case pattern already allows the `ignored, <reason>` suffix (`languages/rust/runner.py` line 50); the harness's `cairn_skip(why)` only prints its reason (`languages/harness/cairn_test.c` line 79). The R and Julia drivers also call a case with no check `incomplete` (R line 65, Julia line 47).
- **Marks.** The reader hooks `file_marks` and `declared_skip` exist; only Python implements them (`languages/python/marks.py` lines 481 to 534). `file_marks` feeds the ordinary graph's left-out files (`core/status.py` lines 279 to 287) and the release check's host marks (`core/release.py` lines 464 to 476, `native_roster_problems` line 482, `native_host` line 497). `accepts_skip` (lines 159 to 191) accepts a marked case's skip on the other host only with the reason `requires native <host> test host` at phase `setup` from a mark, the form Cairn's `tests/conftest.py` line 337 applies.
- **Approved skips.** A policy row needs a non-empty `predicates` list (`core/roster.py` line 124), matched against what `declared_skip` returns.
- **Live progress.** `interpreted._note` (`languages/interpreted.py` line 312) writes progress lines without skips, and the core attaches skips only through a runner's `progress_check` (`core/run.py` line 1402), which only Python has.
- **Left from plan 3.** `store._without_unnamed_skips` (line 441) drops unnamed skips of Python records only when an older graph converts.
- **Reuse.** All nine readers are `scan.Reader` instances (`languages/scan.py` line 272), so one implementation there serves them; the shared section rule already ends a list at any `Word words:` heading.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `scan.Reader.file_marks(path, raw, *, config)` | New, so every scan reader offers the hook. Promises: read the `Test host:` declarations; return `{'left_out', 'guarded': False, 'marks'}`, with a file-level mark keyed by the path and a case mark by `path::case`; raise `NativeMarkError` for a host other than `nt` or `posix`, a repeated declaration, or a declaration on a case the reader cannot name as its driver does. |
| `scan.Reader.declared_skip(raw, node, reason, phase, observed, *, config)` | New. Promises: return `[(statement,)]`, where `statement` is the skip's own source text with whitespace collapsed, when the named case holds exactly one of the language's skip forms with this reason as a string literal (at the observed line when the driver gave one); a language whose skip carries no reason (Julia's) matches the case's one skip form; else None. It evaluates no condition. |
| `scan.Language` fields `skip_forms`, `case_name` | New: the language's skip calls, attributes or annotations; and, where cases are calls (JavaScript `test`, R `test_that`, Julia `@testset`), how a case's first line gives its name. |
| Report line `skip` (path, case, kind, reason, where) | New in `launch.parse_lines` and `launch.validate_report`. `kind` is `skipped` or `xfailed`; `where` is `mark`, a line number or `-`. Only an `incomplete` case may have one, at most one. |
| `launch.fold` | Extended: every skipped case gets a `skips` entry: `kind`; phase `setup` with source `{'kind': 'mark'}` for `mark`, else phase `call` with `{'kind': 'call', 'path'[, 'line']}`; a case with no `skip` line saves reason and source None. |
| `launch.with_skips(path, result, details)` | Moved from `python/runner._with_skips`, so Python and the interpreted rows share it. |
| Interpreted rows' `progress_check` | New: adds the progress line's skips through `with_skips`. |
| `release.native_host` | Extended: a path-keyed mark covers every case of its file. |
| `Candidate.accepts_skip` | Extended: on the other host, a marked case's skip with the fixed reason is also accepted at phase `call` when `declared_skip` confirms it. |
| `open_candidate` | Extended: a file whose file-level mark names the other platform leaves this host's release files. |
| `store._without_unnamed_skips` | Extended: applies to every language. |

## The work

1. **Drivers report each skip.** Each driver writes a `skip` line, or, for MATLAB, adds the same fields to its JSON, which `matlab/runner.py` turns into the line's row:
   - JavaScript (`javascript/test_graph_javascript_runner.js`): `skip` gives `skipped`, `todo` gives `xfailed`; the reason is the string, the line the event's.
   - Julia (`julia/test_graph_julia_runner.jl`): `Broken(:skipped)` gives `skipped`, `Broken(:test)` (`@test_broken`) gives `xfailed`; the reason is `orig_expr` when it is a string literal, else its printed text; `where` is `-`.
   - R (`r/test_graph_r_runner.R`): the skip condition's message and its source line.
   - Java (`java/CairnJUnitDriver.java`): `executionSkipped` gives `mark` with its reason; an aborted assumption gives its message and the test class's first stack line.
   - Rust (`rust/runner.py`): `ignored, <reason>` gives `mark`.
   - MATLAB (`matlab/test_graph_matlab_runner.m`): an assumption failure's diagnostic text and stack line, recorded with MATLAB's diagnostics plugin.
   - C, C++ and Fortran (`harness/cairn_test.c`, `cairn_test.h`, `cairn_test.f90`): `CAIRN_SKIP(why)` passes `__LINE__`; Fortran's `cairn_skip(why)` gives `-`.
2. **Report and fold.** `launch.py` parses and checks the `skip` line and folds it as the table says. `interpreted._note` writes each file's skips into its progress line; the interpreted rows gain `progress_check`. `python/runner.py` imports `with_skips`.
3. **One platform declaration.** `Test host: posix` or `Test host: nt` in a test file's opening comments marks the whole file; in the comment block directly above a case it marks that case. `scan.Reader` reads both and implements `declared_skip`; each language's table gives `skip_forms` and, for JavaScript, R and Julia, `case_name`. `python/reader.py` keeps its own hooks (`_PythonReader` overrides both, since `install` at line 1080 would otherwise replace them); Python keeps `pytestmark` and the host marker.
4. **Run-time self-skip.** A marked case skips itself on the other platform with its language's own skip and the reason `requires native <host> test host`, for example `#[cfg_attr(windows, ignore = "requires native posix test host")]` in Rust or `skip_if(.Platform$OS.type == "windows", "requires native posix test host")` in R. Nothing applies it for the author.
5. **Release check** (`core/release.py`). `native_host` reads path-keyed marks; `accepts_skip` widens as the table says; `open_candidate` leaves out other-platform files before `native_roster_problems` checks that a host of the file's platform runs it.
6. **Unnamed skips** (`core/store.py`): `_without_unnamed_skips` drops the `'python'` test.
7. **Interface and copies.** Rewrite `languages/__init__.py` lines 25 to 27 and 59 to 64 for the skip line, both hooks in every reader and `Test host:`. Mirror every change under `templates/modules/default-on/_test_graph/` and refresh the lock rows. No new file.

Doctrine surface: none. Plan 5 documents `Test host:`, the self-skip reason and the skip forms in `docs/testing.md` and the module page.

## Scope check

The Amendment's three items, with these plan decisions:

- **Declaration form.** One comment read by the shared scanner. Readers do not recognize Rust `#[cfg]`, JUnit `@EnabledOnOs` or testthat `skip_on_os()` as declarations, the open question the Amendment left to the plan: one form keeps nine readers on one implementation. A language's own platform condition still works as the self-skip when its reason is the fixed text.
- **Julia's source.** The Amendment says the source line stands in where a language gives no reason; Julia's results give no line either, so the reader finds the skip inside the named testset instead.
- **Approvals.** Non-Python readers evaluate no condition, so an approved row's predicate is the skip statement's own text.
- **Platform-only files at release.** Left out on the other host, as the ordinary graph leaves them out, and the roster must run them on their own platform.

**What could now pass that failed before** (for the code review): a no-skip-tier non-Python file whose named skips pass `accepts_skip`; a marked case's `call` skip with the fixed reason on the other host, in every language; a release that does not run a file declared for the other platform.

## Shown working

- **Report form.** `tests/test_native_runners.py::test_bad_report_is_refused` gains four defects: a `skip` line on a passed case, on an unplanned case, with an unknown kind, and repeated. `test_native_file_outcomes_with_skips` checks the saved `skips` through `fold` and through a progress line.
- **Readers.** One new parameterized test in `tests/test_native_runners.py` over the nine languages: a file-level and a case-level `Test host:` give the expected marks and `left_out`; a bad host, a repeated declaration and an unnamed case are refused; `declared_skip` returns the statement for the literal reason and None for another.
- **Release.** `tests/test_test_graph_store.py::test_release_skip_requires_same_case_active_condition_and_phase` gains a non-Python file: a confirmed `call` skip of a marked case is accepted on the other host and refused on its own, and an approved row with the statement predicate passes a no-skip tier. The same file checks that a path-keyed mark leaves the file out and that `native_roster_problems` names it when no host of its platform runs it.
- **Real drivers.** `tests/verify_reference_graph.py` gains `_SKIPS`, planted like `_BREAKS` in the scratch copy only: one case per language gains a skip with a reason, and the saved record must name that case, kind, reason and source; then a file-level `Test host:` naming the other platform must leave the file out of `run --preview`. No `reference-model/` file changes. Mac only; the code is not host-specific.
- **Unnamed skips.** A direct read of `_without_unnamed_skips` settles item 6.
- **Selection unchanged.** No selection code changes; the three protected selection tests stay unedited.
- **Graph run.** The three changed test files and the reference verifier's ten languages join the end-of-board graph refresh; the coordinator approves the count. Plain `pytest` is never run on them.
- **Copies and prose.** Shipped copies match byte for byte; `install/verify_integrity.py`, `dev/tools/claim_check.py` and `tests/check_cairn.py` pass.

## Plan review -- Claude (Reviewer) -- 2026-12-14

Read at `5e1bd4c00`. Claims checked against the tree: `skip_gap`, `accepts_skip`, `native_host`, `store._without_unnamed_skips`, Python's `file_marks`/`declared_skip`, the C harness. They match the plan's description.

1. **Existing graphs keep their unnamed skips (work item 6).** `_without_unnamed_skips` runs only when a graph of format 11 to 13 converts (`core/store.py` lines 427 and 503); the stored format is 14 and the plan changes no format. A format-14 graph already holding a green non-Python record with `skipped` and no `skips` stays current, and `skip_gap` then says "run the file again" while selection sees nothing stale. Item 6 therefore does nothing for those records. Closes with: either state which existing mechanism makes those files stale (a changed runner identity, read directly), or add the step that does, and drop item 6 if it is only the conversion path.
2. **A path-keyed mark meets `release.unmatched` (line 518).** It lists a mark whose key is not a collected node head; a path key never is. No caller exists now, but the plan says `native_host` reads path keys and leaves `unmatched` alone. Closes with: one line saying `unmatched` skips path keys, or the same edit there.
3. **The widened `accepts_skip` has no stated refusal case beyond the own host.** The new `call` acceptance rests on `declared_skip` evaluating no condition, so a skip with the fixed reason passes on the other host whatever its guard. That is sound only because the own host refuses it and the roster must run the file there (`native_roster_problems`). Closes with: Shown working names the own-host refusal for a non-Python file with the same statement, and a planted case whose file no host of its platform runs, as the plan's Release bullet already half does; add that the planted case is run once with command and result recorded.
4. **Julia's `declared_skip` ignores the reason**, matching "the case's one skip form". Two skips in one testset refuse; one unconditional `@test_skip` passes any approved predicate text. State in the table that Julia's approval is the statement alone.

Not checked: the nine drivers' behavior (no run); the `Test host:` scan was read, not run. Plan 3's code is not yet in this tree, so line numbers in the shared files will move.
