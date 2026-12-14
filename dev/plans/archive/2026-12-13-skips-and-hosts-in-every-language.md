# Plan: Skips with reasons and platform-only tests in every language

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: archived
**Plan review**: required(Internal)
**Proposal costs**: omit
**Opened**: 2026-12-14
**Reviews**: plan usual 8b6389e47 (Claude (Reviewer), 2026-12-14); code usual 63d8d87d2 (Claude (Reviewer), 2026-12-14)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

The nine other test languages save each skipped case with its reason and source, declare platform-only files and cases in one comment form, and go through the release skip checks Python's skips already pass.

Plan 4 of five, from the accepted Amendment. Plan 5 brings the docs up to date. Paths are under `dev/tools/_test_graph/` unless written out. Line numbers are at `8b6389e47`, after plan 3's code (`346a5d0bb`, `2ba58c061`).

## What exists

- **Skip records.** A runner's `fold` row may carry `skips`: per skipped case, `outcome` (`skipped`, `xfailed`, `xpassed`), `phase` (`setup`, `call` or None), `reason` and `source` (`core/store.py` lines 61 to 62 and 312 to 320). Only Python's runner gives them (`languages/python/runner.py` lines 417 to 421). The other nine report a skip only as the case outcome `incomplete` (`languages/launch.py` line 52; `case_outcomes` line 709), so their skipped cases are saved unnamed and `release.skip_gap` (`core/release.py` line 258) refuses them in a no-skip tier. The graph format already allows `skips` on every record; no format change is needed.
- **What the frameworks give.** Each framework's skip carries a reason except Julia's: its `Test.Broken` holds only `test_type` and `orig_expr`, with no line (checked on this Mac with Julia 1.13.4). Rust's case pattern already allows the `ignored, <reason>` suffix (`languages/rust/runner.py` line 50); the harness's `cairn_skip(why)` only prints its reason (`languages/harness/cairn_test.c` line 79). The R and Julia drivers also call a case with no check `incomplete` (R line 65, Julia line 47).
- **Marks.** The reader hooks `file_marks` and `declared_skip` exist; only Python implements them (`languages/python/marks.py` lines 481 to 534). `file_marks` feeds the ordinary graph's left-out files (`core/status.py` lines 279 to 287) and the release check's host marks (`core/release.py` lines 464 to 476, `native_roster_problems` line 482, `native_host` line 497). `accepts_skip` (lines 159 to 191) accepts a marked case's skip on the other host only with the reason `requires native <host> test host` at phase `setup` from a mark, the form Cairn's `tests/conftest.py` line 337 applies.
- **Approved skips.** A policy row needs a non-empty `predicates` list (`core/roster.py` line 125), matched against what `declared_skip` returns.
- **Live progress.** `interpreted._note` (`languages/interpreted.py` line 312) writes progress lines without skips, and the core attaches skips only through a runner's `progress_check` (`core/run.py` line 1402), which only Python has.
- **Left from plan 3.** `store._without_unnamed_skips` (line 442) drops unnamed skips of Python records, and only when a format 11 to 13 graph converts (line 503). A format-14 record that counts skips without naming them stays current: no result key or identity check makes it stale. `skip_gap` names such a file "run the file again", and only for a no-skip-tier or must-pass file.
- **`release.unmatched`** (line 518) lists a mark whose key is no collected case; its one caller, `dev/release/check_release_test_members.py`, passes Python marks only.
- **Reuse.** All nine readers are `scan.Reader` instances (`languages/scan.py` line 272), so one implementation there serves them; the shared section rule already ends a list at any `Word words:` heading.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `scan.Reader.file_marks(path, raw, *, config)` | New, so every scan reader offers the hook. Promises: read the `Test host:` declarations; return `{'left_out', 'guarded': False, 'marks'}`, with a file-level mark keyed by the path and a case mark by `path::case`; raise `NativeMarkError` for a host other than `nt` or `posix`, a repeated declaration, or a declaration directly above any statement other than a named case or one of the language's opening lines, such as a case the reader cannot name as its driver does. |
| `scan.Reader.declared_skip(raw, node, reason, phase, observed, *, config)` | New. Promises: return `[(statement,)]`, where `statement` is the skip's own source text with whitespace collapsed, when the named case holds exactly one of the language's skip forms with this reason as a string literal (at the observed line when the driver gave one); a language whose skip carries no reason (Julia's) matches the case's one skip form whatever the reason, so a Julia approval binds the statement alone; else None. It evaluates no condition. |
| `scan.Language` fields `skip_forms`, `case_name` | New: the language's skip calls, attributes or annotations; and, where cases are calls (JavaScript `test`, R `test_that`, Julia `@testset`), how a case's first line gives its name. |
| Report line `skip` (path, case, kind, reason, where) | New in `launch.parse_lines` and `launch.validate_report`. `kind` is `skipped` or `xfailed`; `where` is `mark`, a line number or `-`. Only an `incomplete` case may have one, at most one. |
| `launch.fold` | Extended: every skipped case gets a `skips` entry: `kind`; phase `setup` with source `{'kind': 'mark'}` for `mark`, else phase `call` with `{'kind': 'call', 'path'[, 'line']}`; a case with no `skip` line saves reason and source None. |
| `launch.with_skips(path, result, details)` | Moved from `python/runner._with_skips`, so Python and the interpreted rows share it. |
| Interpreted rows' `progress_check` | New: adds the progress line's skips through `with_skips`. |
| `release.native_host`, `release.unmatched` | Extended: a path-keyed mark covers every case of its file; `unmatched` leaves path keys out. |
| `Candidate.accepts_skip` | Extended: on the other host, a marked case's skip with the fixed reason is also accepted at phase `call` when `declared_skip` confirms it. |
| `open_candidate` | Extended: a file whose file-level mark names the other platform leaves this host's release files. |
| `store._without_unnamed_skips` | Extended: applies to every language. |

## The work

1. **Drivers report each skip.** Each driver writes a `skip` line, or, for MATLAB, adds the same fields to its JSON, which `matlab/runner.py` turns into the line's row:
   - JavaScript (`javascript/test_graph_javascript_runner.js`): `skip` gives `skipped`, `todo` gives `xfailed`; the reason is the string, the line the event's.
   - Julia (`julia/test_graph_julia_runner.jl`): `Broken(:skipped)` gives `skipped`, `Broken(:test)` (`@test_broken`) gives `xfailed`; the reason is `orig_expr` when it is a string literal, else its printed text; `where` is `-`.
   - R (`r/test_graph_r_runner.R`): the skip condition's message and its source line.
   - Java (`java/CairnJUnitDriver.java`): `executionSkipped` gives `mark` with its reason, without JUnit's `<condition> ==> ` prefix; an aborted assumption gives its message and the test class's first stack line.
   - Rust (`rust/runner.py`): `ignored, <reason>` gives `mark`.
   - MATLAB (`matlab/test_graph_matlab_runner.m`): an assumption failure's diagnostic text and stack line, recorded with MATLAB's diagnostics plugin.
   - C, C++ and Fortran (`harness/cairn_test.c`, `cairn_test.h`, `cairn_test.f90`): `CAIRN_SKIP(why)` passes `__LINE__`; Fortran's `cairn_skip(why)` gives `-`.
2. **Report and fold.** `launch.py` parses and checks the `skip` line and folds it as the table says. `interpreted._note` writes each file's skips into its progress line; the interpreted rows gain `progress_check`. `python/runner.py` imports `with_skips`.
3. **One platform declaration.** `Test host: posix` or `Test host: nt` in the comment block directly above a case marks that case. In a test file's opening comments, in a block followed by a blank line or by one of the language's opening lines (such as imports), it marks the whole file; directly above any other statement it is refused. `scan.Reader` reads both and implements `declared_skip`; each language's table gives `skip_forms` and, for JavaScript, R and Julia, `case_name`. `python/reader.py` keeps its own hooks (`_PythonReader` overrides both, since `install` at line 1095 would otherwise replace them); Python keeps `pytestmark` and the host marker.
4. **Run-time self-skip.** A marked case skips itself on the other platform with its language's own skip and the reason `requires native <host> test host`, for example `#[cfg_attr(windows, ignore = "requires native posix test host")]` in Rust or `skip_if(.Platform$OS.type == "windows", "requires native posix test host")` in R. Nothing applies it for the author.
5. **Release check** (`core/release.py`). `native_host` reads path-keyed marks and `unmatched` skips them; `accepts_skip` widens as the table says; `open_candidate` leaves out other-platform files before `native_roster_problems` checks that a host of the file's platform runs it.
6. **Unnamed skips** (`core/store.py`): `_without_unnamed_skips` drops the `'python'` test, so the core names no language there (plan 3's handoff). It acts only on a converting format 11 to 13 graph. A format-14 non-Python record saved before this plan keeps its unnamed skips and stays green; at release, a no-skip-tier or must-pass file with one gets `skip_gap`'s "run the file again", and one rerun saves the names. No step is added for it: Cairn's no-skip tier is Python only (`pyproject.toml` line 42), and an adopter's costs one named rerun.
7. **Interface and copies.** Rewrite `languages/__init__.py` lines 25 to 27 and 69 to 74 for the skip line, both hooks in every reader and `Test host:`. Mirror every change under `templates/modules/default-on/_test_graph/` and refresh the lock rows. No new file.

Doctrine surface: none. Plan 5 documents `Test host:`, the self-skip reason and the skip forms in `docs/testing.md` and the module page.

## Scope check

The Amendment's three items, with these plan decisions:

- **Declaration form.** One comment read by the shared scanner. Readers do not recognize Rust `#[cfg]`, JUnit `@EnabledOnOs` or testthat `skip_on_os()` as declarations, the open question the Amendment left to the plan: one form keeps nine readers on one implementation. A language's own platform condition still works as the self-skip when its reason is the fixed text.
- **Julia's source.** The Amendment says the source line stands in where a language gives no reason; Julia's results give no line either, so the reader finds the skip inside the named testset instead.
- **Approvals.** Non-Python readers evaluate no condition, so an approved row's predicate is the skip statement's own text; for Julia, whose skip carries no reason, the statement alone.
- **Platform-only files at release.** Left out on the other host, as the ordinary graph leaves them out, and the roster must run them on their own platform.

**What could now pass that failed before** (for the code review): a no-skip-tier non-Python file whose named skips pass `accepts_skip`; a marked case's `call` skip with the fixed reason on the other host, in every language; a release that does not run a file declared for the other platform.

## Shown working

- **Report form.** `tests/test_native_runners.py::test_bad_report_is_refused` gains four defects: a `skip` line on a passed case, on an unplanned case, with an unknown kind, and repeated. `test_native_file_outcomes_with_skips` checks the saved `skips` through `fold` and through a progress line.
- **Readers.** One new parameterized test in `tests/test_native_runners.py` over the nine languages: a file-level and a case-level `Test host:` give the expected marks and `left_out`; a bad host, a repeated declaration and an unnamed case are refused, among them a JavaScript `describe` and an interpolated Julia testset in the opening comments; `declared_skip` returns the statement for the literal reason and None for another.
- **Release.** `tests/test_test_graph_store.py::test_release_skip_requires_same_case_active_condition_and_phase` gains a non-Python file: a confirmed `call` skip of a marked case is accepted on the other host, and the same statement on the case's own host is refused; an approved row with the statement predicate passes a no-skip tier. The same file checks that a path-keyed mark leaves the file out and that `native_roster_problems` names it when no host of its platform runs it.
- **The widened acceptance, planted once.** `accepts_skip` accepts a `call` skip whatever its guard, which is safe only because the own host refuses it and the roster must run the file there. The implementer plants once, in a scratch release project: a non-Python file whose case-level `Test host:` names a platform no roster host runs, with an unconditional self-skip carrying the fixed reason. `run --release` must refuse it through `native_roster_problems`. The closeout records the command and result; the planted case is not kept.
- **Real drivers.** `tests/verify_reference_graph.py` gains `_SKIPS`, planted like `_BREAKS` in the scratch copy only: one case per language gains a skip with a reason, and the saved record must name that case, kind, reason and source; then a file-level `Test host:` naming the other platform must leave the file out of `run --preview`. No `reference-model/` file changes. Mac only; the code is not host-specific.
- **Unnamed skips.** A direct read of `_without_unnamed_skips` settles item 6.
- **Selection unchanged.** No selection code changes; the three protected selection tests stay unedited.
- **Graph run.** The three changed test files and the reference verifier's ten languages join the end-of-board graph refresh; the coordinator approves the count. Plain `pytest` is never run on them.
- **Copies and prose.** Shipped copies match byte for byte; `install/verify_integrity.py`, `dev/tools/claim_check.py` and `tests/check_cairn.py` pass.

## Review outcomes

Plan review `8b6389e47` (Claude (Reviewer), 2026-12-14):

1. Taken: What exists and The work item 6 state that no existing mechanism makes a format-14 record with unnamed skips stale, what the release check does with it, and why no step is added. Item 6 stays, because it also removes the core's last `'python'` name in the store, plan 3's handoff.
2. Taken: `unmatched` leaves path keys out (planned symbols table, The work item 5).
3. Taken: Shown working names the own-host refusal for a non-Python file with the same statement, and a planted release case whose platform no roster host runs, run once with command and result recorded in the closeout.
4. Taken: the `declared_skip` row and Scope check say a Julia approval binds the statement alone.

Code review `63d8d87d2` (Claude (Reviewer), 2026-12-14):

1. Taken: `scan.Reader.file_marks` gives a whole-file mark only for an opening-comment block followed by a blank line or an opening line, and refuses one directly above any other statement (`53d100e54`; planned symbols row, The work item 3, Shown working "Readers").
2. Taken: `CairnJUnitDriver` strips JUnit's `<condition> ==> ` prefix from a skipped test's reason (`53d100e54`; The work item 1).
3. Waiting on the Maintainer's call: a Scope delta, or a named later home for roster membership of non-Python files on Linux and Windows. The code is unchanged.

## Implementation closeout -- Claude (Implementer) -- 2026-12-14

Items 1 to 7 landed in `2ab6b8fde`, with lock rows in `0bf4775d2` and the verifier fixes in `0bb06e36f`. Three implementation choices the plan left open: every reader names its cases through one helper, `scan.case_pattern` (not only JavaScript, R and Julia); a `Test host:` comment directly above a case marks that case even when it also sits in the opening comments; MATLAB's main function is no case.

One finding for the code review: in a project with a roster table, `roster.release_files` gives Linux and Windows only `.py` files (`core/roster.py` line 447). So a non-Python file or case marked `Test host: nt` is always refused by `native_roster_problems`, and only a `posix` mark can pass, through the Mac. This plan does not change roster membership.

Checks run on this Mac (Python 3.12), all by temporary scripts deleted after use, and no plain `pytest` on a permanent test file:
- Each driver run on a small sample printed the expected `skip` lines: JavaScript (node 26.14), Julia 1.13.4, R 4.4.3 (testthat 3.2.3), the C harness (clang) and the Fortran harness (gfortran 16.2), and MATLAB R2026a's diagnostics (reason and line of `assumeFail`). Rust's `parse_run` read a real `cargo test` output with `ignored, <reason>`. Java was checked only through the reference verifier.
- The new and changed test bodies (the four refused skip lines, the saved skips through `fold` and a progress line, the Rust rows, the nine-language `Test host:` test and the non-Python release cases) passed when called outside pytest.
- `tests/verify_reference_graph.py` passed for python, matlab, javascript, r, c, cpp, fortran and java: each saved its planted skip with case, kind, reason and source, and a whole-file mark for the other platform lowered `run --preview`'s applicable count by one, while one for this platform did not. Julia and Rust were not run: `CAIRN_JULIA_DEPOT` and `CAIRN_CARGO_HOME` are unset here, as `tests/release/test_reference_model_graph.py` also requires. A defect fix in the same file: `verify()` read R's toolchain through `cli.native`, which no longer exists.
- Planted release case, once: a scratch copy of the JavaScript reference project at `0bf4775d2`, with `// Test host: nt` above `test('demo tables', ...)`, an unconditional `t.skip('requires native nt test host')`, a roster table that runs `public.test` on the Mac only and one Python test. `python -B dev/tools/test_graph.py run --release` exited 2 with `refused: the nt native mark on tests/public.test.js::demo tables names a host whose roster does not run its file`. Not kept.
- `install/verify_integrity.py --target .`: 194 recorded files match. Shipped copies match byte for byte (28 files). `tests/check_cairn.py`: OK. `claim_check` on this plan: no flags.

`coverage 2413330fb 0bb06e36f` exits 1 on five rows: the module promise blocks of `languages/interpreted.py`, `languages/launch.py`, `languages/matlab/runner.py` and `languages/rust/runner.py`, and `launch.plain_reason`. Disposition: `accept`. The blocks gain one line each about skip lines, and each behavior is guarded on its function: `validate_report`, `fold`, `skip_details`, `with_skips` and `progress_check` by `tests/test_native_runners.py`, MATLAB's `_rows` and `_shape` by `tests/test_test_graph_store.py`, Rust's `parse_run` by `tests/test_native_runners.py`. `plain_reason` runs only in a real Rust or verifier run.

Not run: every permanent test file. `select 2413330fb 0bb06e36f` names 15 files: `tests/contract/test_cairn_prefix_links.py`, `tests/test_compiled_runners.py`, `tests/test_interpreted_rows.py`, `tests/test_module_roster.py`, `tests/test_native_marks_collection.py`, `tests/test_native_runners.py`, `tests/test_reference_graph_components.py`, `tests/test_release_members_components.py`, `tests/test_security_lint.py`, `tests/test_test_graph_coupling.py`, `tests/test_test_graph_git_reads.py`, `tests/test_test_graph_matlab_reader.py`, `tests/test_test_graph_project_trust.py`, `tests/test_test_graph_store.py` and `tests/unit/test_test_graph_select.py`. No run over ten files was launched here.

Review fixes: findings 1 and 2 landed in `53d100e54`, lock rows in `1668e6258`, checked with Python 3.13.13 from the bound environment. Scratch probes refused a `Test host:` comment directly above `describe(...)`, an interpolated Julia testset and a repeated JavaScript name, and kept file marks followed by an import or a blank line. The Java driver, built with the JUnit 1.13.4 console jar, gave `requires native nt test host` for `@DisabledOnOs(value = OS.MAC, disabledReason = ...)`. A graph run at `1668e6258`, from a clean detached worktree, with `--new-environment` (Cairn's Python runner files changed): `tests/test_native_runners.py` and `tests/test_test_graph_store.py` (166 passed) and the six general canary files (455 passed), 8 of 8 green; environment accepted.

Finding 3 of the code review is settled by the Maintainer's Plan change (finding 3) of 2026-12-14: no roster change; the note is in `dev/rules/development-environment.md` (`5de2e1283`).

Remaining: the graph run of the other selected files and of `tests/release/test_reference_model_graph.py` (the reference verifier), Julia and Rust included now that their settings are recorded. Home: the coordinator's end-of-board run (`dev/rules/testing.md` "Refresh graph evidence in batches").

## Plan change -- Maintainer -- 2026-12-14

The Maintainer, in chat: "Take that out of the reference model's default, and set it as a parameter please. It should have no default. Set the other ones as subfolders of the root, please." and "The reference models header docstring should say that the CAIRN_REFERENCE_RUNS must be set in order to run them".

The reference CLI drops its `~/Modeling/Cairn/reference-runs` default: `modeling_folder` refuses an unset `CAIRN_REFERENCE_RUNS`, and the module docstring and `reference-model/README.md` say it must be set. `CAIRN_JULIA_DEPOT` and `CAIRN_CARGO_HOME` are recorded in this Mac's environment record as `<root>/packages/julia` and `<root>/packages/rust`, so the reference verifier runs Julia and Rust.

## Plan change -- Maintainer -- 2026-12-14 (finding 3)

The Maintainer, in chat: "There are no non-python files in Cairn aside from the reference models, right? The reference model tests are only supposed to be run on Mac. That is what we decided--and should be documented." and "This is only because we did not set up those environments. Document that so we don't run into this again".

Finding 3 needs no roster change. Cairn's only non-Python test files are the reference model's, which run on the Mac only; the Linux and Windows release check takes Python files only because those hosts have no other language environments set up. Then: "It's not some cairn thing, it's just that I didn't set those up. So a note somewhere in our development environment rules". The note is in `dev/rules/development-environment.md`; `reference-model/README.md` points to it.

## Plan costs

Project attribution on 2026-12-14 UTC was 80.5% (4,243 of 5,271 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | claude-opus-5-5 | high | 5 | 391520.6 | none | unknown | none |
| implement | claude-opus-5-5 | high | 239 | 18382933.4 | none | unknown | none |
| implementing | claude-opus-5-5 | high | 21 | 1211114.4 | 38.9 s | unknown | 1 |
| code-review | claude-opus-5-5 | high | 32 | 1926221.4 | none | unknown | none |
| plan-response | claude-opus-5-5 | high | 8 | 558313.4 | none | unknown | none |
| plan | claude-opus-5-5 | high | 48 | 3152568.4 | none | unknown | none |

Commits: 16 before the archive commit (changed the plan or name it).
