# Record MATLAB errors, skips and support files correctly in the test graph

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-11
**Rules that apply**: `dev/agent_collaboration.md` > "Review rules" (test tooling is not a high-risk surface) and "Cairn Plain Language" rule 12; `dev/rules/protected-surfaces.md` (shipped Python templates); `dev/rules/testing.md`

## Decision summary

Three faults stop a MATLAB project from ever reaching a green test graph; I propose to fix all three in the shipped runner code. An erroring MATLAB test will count as failed instead of making the graph refuse the whole report ([#132](https://github.com/MSUHydrogeology/cairn/issues/132)). A `.m` file inside a package folder (`+pkg/`) or class folder (`@Cls/`) will be support code, never a test, and a test file in which the driver finds no test cases will be recorded as failed instead of voiding the batch ([#134](https://github.com/MSUHydrogeology/cairn/issues/134)). A skipped case in any native runner will count as skipped, as a pytest skip does, so a file with a passing case and a skip is green ([#135](https://github.com/MSUHydrogeology/cairn/issues/135)). The "environment differs" notice will also name the runner that changed instead of saying "programs on PATH". No failing case can become a pass. I propose the light tier.

## Context

LHM (an adopter: Windows, MATLAB R2025a, Cairn 0.11.0, 243 MATLAB test files) ran the graph with the MATLAB plugin and recorded nothing on runs of about 30 and 40 minutes. It patched three places locally; the issues quote the patches. The reader's reach (#133) is a separate proposal.

**What I read** at `61ac0229e`. The template and `dev/tools/` copies of each file below are byte-identical, and none changed by `84e5a1dc8`.

- `languages/matlab/runner.py::_rows` needs exactly one of `passed`, `failed`, `incomplete` per case and otherwise raises "invalid MATLAB case outcome". The driver passes MATLAB's `Failed` and `Incomplete` flags through unchanged.
- `languages/native.py::validate_report` refuses the whole report when any file's plan is empty. It already records a requested file with no result as failed.
- `core/plugins.py` lists any `.m` file below the plugin's `tests` folder whose name begins or ends with "test", ignoring case. LHM's base class `+lhmtest/TestCase.m` matches.
- `languages/native.py::fold` maps every case that did not pass to `failed`. Each native driver reports a skip-like case as `incomplete`: MATLAB assumption failures, C skips, JavaScript skip and todo, Julia broken and empty test sets, R skipped and empty tests, Rust ignored, Java aborted and skipped. I read each driver; none reports a failure or an error as `incomplete` alone.
- `core/store.py::_environment_change_notice` calls any change in the `programs` part "programs on PATH". That part also holds each native runner's identity, which hashes Cairn's own runner files.

**What I measured** with MATLAB R2026a on this Mac, running a scratch test class through `testsuite` and `run`:

| Case | Passed | Failed | Incomplete |
|---|---|---|---|
| passes | 1 | 0 | 0 |
| `verifyTrue(false)` | 0 | 1 | 0 |
| `assertTrue(false)` | 0 | 1 | 1 |
| `error(...)` | 0 | 1 | 1 |
| `assumeTrue(false)` | 0 | 0 | 1 |

`testsuite` on a base class with no `Test` methods (`+pkgx/TestCase.m`) returned 0 cases. A test class inside a package (`+pkgx/testInPkg.m`) did run through the driver's steps when the package's parent folder was on the path: `addpath` of the `+pkgx` folder only warned, and `which` resolved the class. I did not run R2025a or Windows.

## Proposal

1. **MATLAB: failed wins (#132).** In `_rows`, a case is `failed` when `Failed` is set, `incomplete` when only `Incomplete` is set, and `passed` when only `Passed` is set. Any other combination is still refused. The refusal names the file, the case and the three flags, and says that MATLAB's result and Cairn's reader disagree. This is LHM's rule.
2. **MATLAB support folders (#134).** `Plugin` gains `support_prefixes`, empty by default; MATLAB's is `('+', '@')`. `test_plugin` does not list a file when any folder between the plugin's `tests` folder and the file starts with one of them. The file stays a source file that the MATLAB reader reads. This is LHM's patch.
3. **An empty plan fails one file (#134).** In `validate_report`, a requested file whose plan is an empty list is recorded as a file with no result already is: no cases, outcome `fail`. A plan that is not a list, repeats a case or has a bad case name is still refused. This applies to every native runner.
4. **Skipped is skipped (#135).** In `fold`, a case with `failed` set is `failed`, a case with only `incomplete` set is `skipped`, and a passed case is `passed`. `classify_file` then judges the file as it judges pytest's: `pass` with at least one pass and no failure, `skip` when all skipped, otherwise `fail`. `failed()`, the run's exit status, counts a case only when `failed` is set and still counts a file with no cases. Native results still name no skipped case, so `core/release.py::skip_gap` still names a native skip in a no-skip tier as a gap.
5. **Name the changed runner.** When the `programs` part differs, the notice names each entry that differs. A `@runner:<name>` entry reads "the <name> runner (its installed program or Cairn's runner files)"; other entries keep "programs on PATH". Every native adopter meets this notice once when upgrading to 0.11.1, because items 1, 3 and 4 change the runner files.

**What it touches.** `core/plugins.py`, `core/store.py`, `languages/native.py` and `languages/matlab/runner.py` in `templates/modules/default-on/_test_graph/`, their `dev/tools/_test_graph/` copies and lock rows, the module page, and the tests named below. No new file, option or command.

**What could go wrong.**

- **A package test leaves the graph.** Item 2 stops listing a `test*.m` file inside a `+` folder, and I measured that such a test can run today when the project's setup puts the package's parent on the path. The module page will say to keep test files outside package and class folders. LHM's issue names no test inside a package; I do not know whether another adopter has one.
- **A base-class edit reruns nothing.** After item 2 the base class is a support file, so an edit to it reruns only tests that guard it or that the reader links to it. The reader links a superclass only by a bare name (`classdef T < Base`), so `classdef T < lhmtest.TestCase` is not linked, and none of LHM's 240 subclasses would rerun. Today the same edit reran only the base class itself, which then voided the batch, so this is no worse. Linking a package-qualified superclass is reader reach, which belongs to the #133 proposal. Until then, a test can list the base class under `% Guards:`.

**Tier.** Light. The review rules say the test graph is not a high-risk surface. Each item changes a few lines in an existing function, and none lets a failing case record as a pass.

## Rationale

The graph's rule for native results is that nothing unknown counts as a pass, and all five items keep it. Today that rule also makes a correct run impossible: an erroring test, a base class and a host-dependent assumption each void the run or fail it for good, so a MATLAB adopter never reaches a green graph. Items 1, 3 and 4 make native runners decide as pytest already does.

## Alternatives considered

- **Count an unknown MATLAB flag combination as a failed case** (#132's suggestion). That shows a Cairn and MATLAB mismatch as a test failure, so the author debugs a test that is fine. With the measured combinations handled, the refusal should fire only on new MATLAB behaviour, and its message now names it.
- **Decide MATLAB tests by content**, for example a class with a `methods (Test)` block. This keeps package tests, but the core lists tests by name before any reader runs, so it means a reader call during listing. I would take it if a package test turns up.
- **Exclude the folder with `skip_folder`.** Its path rule refuses a part starting with `+`, and changing the setting stales every recorded Python result (#134).
- **Treat `private/` folders as support too.** No project has shown a `test*.m` file there, and after item 3 such a file would fail on its own instead of voiding the batch.
- **Keep `incomplete` as failed.** A host-dependent assumption, such as LHM's symlink case, can then never be green, while the same skip in pytest is accepted.
- **Do nothing.** LHM keeps local patches, and each new MATLAB adopter meets the same faults on its first full run.

## Documentation / doctrine surface

Code and docstrings: `_rows`, `Plugin` and `test_plugin`, `validate_report`'s promise (a file with no planned case fails), `fold`, `failed` and the notice. The module page, `templates/modules/default-on/test-graph.md` and Cairn's installed copy `dev/modules/test-graph.md`, changes in three places. The MATLAB section gains: an error counts as failed, an assumption failure as skipped, files in `+` and `@` folders are support code, and a test file with no cases fails. The Julia line "Skipped, todo and broken tests count as incomplete, never passed" and the compiled-runner line "Skipped and aborted tests count as incomplete" both become: such cases count as skipped, and a file is green with at least one pass and no failure, as for pytest. The changelog entry goes in at the archive commit. No doctrine changes.

## Evidence / verification plan

Measured: the flag table and the package results above (R2026a, macOS). LHM reports its patched results in the issues; I did not rerun them. Nothing here was run on Windows or R2025a.

- **Tests, by editing existing ones.** In `tests/test_native_runners.py`: `test_skipped_and_incomplete_are_not_passes` becomes #135's fold table (pass and skip give pass; skip alone gives skip; a failed case gives fail; exit status 1 only with a failed case). The `empty-plan` case moves from `test_bad_report_is_refused` to `test_missing_results_never_pass` as a failed file. `test_plugin_names` checks through `test_plugin` that `+pkg/TestCase.m` and `@Foo/testBar.m` are not tests and that `sub/testBar.m` is. In `tests/test_test_graph_port.py::test_native_report_requires_complete_case_outcomes`: an error case (failed and incomplete) gives `fail`, an incomplete-only case beside a pass gives `pass`, an empty file gives `fail`, and passed with incomplete is still refused. The planted check is the error case: it must never record `pass` or `skip`.
- **Direct check.** Run `tests/test_reference_model_graph.py` once on this Mac, which drives the real MATLAB driver, and see it record green.
- **Copies and lock.** Check the template and `dev/tools/` copies are identical, update their lock rows with the scoped `install/scaffold.py upgrade --finalize`, and run `install/verify_integrity.py`.
- **Graph refresh** of the affected files in a batch, under the local testing rule.
- After release, ask LHM to drop its patches and confirm that a run records.

## Signals the change is wrong

- A real failure in any native runner records as `skip` or `pass`, meaning a driver reports a failure as `incomplete` alone.
- A test that a project runs lies in a `+` or `@` folder and drops out of the graph.
- The #133 proposal does not link package-qualified superclasses, and an edited shared base class ships with its subclasses unrun.
