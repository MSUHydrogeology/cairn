# Plan: Keep test setup small and retire obsolete launchers

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md), [Development environments](../rules/development-environment.md)

## Build summary

Remove the old audit and Windows launchers and duplicate pip list, and share the small parts of test setup that do the same job.

## What exists

I traced the ten support modules in `tests/`. [The graph fixture](../../tests/_graph_fixture.py) calls the real graph entry point, key builder, and store. [Meter support](../../tests/meter_support.py) makes a temporary home and logs, then runs the real Meter. [Session support](../../tests/session_support.py) creates repositories and sample files. Its callers exercise the real Session code. [Session tree](../../tests/_session_tree.py) copies the launcher and packages. The tag fixture reads historical data with the installer’s Git reader. These tools do not need second implementations.

The tests locate Cairn by `.zenodo.json`. Installed tools resolve their known location. Using one lookup for both would change which checkout the tests exercise. The shared Git reader handles reads. Fixture setup also writes and commits, so keep those operations local. Keep the graph startup stand-in for isolated suites. The security manifest plan isolates its remaining permanent-file target.

**Planned symbols.**

| Symbol | Job |
|---|---|
| _windows_programs.compile_stand_in_source | New shared test helper. Compile the supplied source into the requested Windows executable with the caller’s compiler and timeout. Fail with compiler output on error or if the output is missing. |
| _upgrade_fixture._lock_payload | Reuse the installer’s public lockfile reader and fail setup clearly if there is no readable mapping. Keep independent output checks in their callers. |

## The work

1. Remove `tests/audit_report.py` and its two historical audit cases, imports, and Guard from `tests/test_replacement_tools.py`. Keep the board and review-reading checks. The old parser counted zero reviews on a plan with three. Sweep G remains the check on completed work.
2. Remove `tests/run_windows_interpreter_binding.py`. It targets an obsolete location and simulates graph startup. Preserve both source and shipped variants of the four junction and link locations in [the binding tests](../../tests/security/test_git_interpreter_binding_portable.py). For a Windows binding change the implementing agent reads the recorded results for all eight Windows cases. Missing, failed, or skipped cases leave verification open. Record that duty in [development environments](../rules/development-environment.md). Leave POSIX exclusions unchanged.
3. Remove those two root exceptions in `dev/.cairn/root-count-allow.json` with the scripts. Commit this change before the quality plan removes the checker and counter entries. That plan owns the final layout check. Do not widen its exceptions.
4. Retire `tests/requirements-dev.txt`. Keep Vermin at least 1.8.0 in `environment.yml` with the existing Bandit and pip-audit requirements. Update `tests/test_python_floor.py` setup advice. Keep the separate container setup, historical installer migration, and runtime dependency policy intact.
5. In `tests/_upgrade_fixture.py` replace the duplicate comment stripping and JSON parsing for routine setup with `read_lockfile`. Check each caller in the release upgrade tests. Keep direct inspection where the raw serialized output is the evidence. Preserve independent digests. Keep Git fixture setup independent of installed tooling.
6. Share only the compiler invocation between `tests/_windows_programs.py` and `tests/_git_stand_in.py`. Retain each compiler path, existing 120 and 60 second timeouts respectively, cleanup, and reuse of one compiled program per process. Keep the Git relay’s streams and return code, and the other launcher’s embedded script bytes. The production security sweep supervises its own verified executable and must stay independent.

**Doctrine.** Update the [dependency budget](../../install/DEPENDENCY_BUDGET.md) and [runtime contract](../../docs/methodology/runtime-contract.md) together. Keep a manual pip route to the same tools. Distinguish the local skip when Vermin is missing from the required Mac release result. The quality plan integrates shared guides and the changelog.

## Scope check

Same as accepted. Keep the independent Windows checks and all distinct refusal cases. The plan-stage Security Review checks the obsolete launcher removal, the protected fixtures, and the independence of the retained checks.

## Shown working

Run the prose checks. Check installed tool versions against the environment and search current workflows for removed commands, using the live floor check as a positive control. Compare ordinary fixture reads with real installer output and confirm malformed fixture data cannot yield a usable lock. Use disposable inputs for the compiler refusal and check a working stand-in on Windows. Record which platform ran each probe.

Hold every graph run until all six plans are implemented. Use the shared handoff in the quality plan to cover the selected replacement-tool, floor, upgrade, and Windows fixture callers. Preserve the existing host and release rosters. No direct run of permanent pytest files.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex Sol (Security Review) -- 2026-12-16

The Windows launcher can retire once the plan identifies evidence that shows all eight named Windows cases ran. A green file result alone cannot show that.

1. **What already exists?** At `e557c94d1`, the launcher points to the former test directory under bootstrap and reads JUnit to refuse skipped cases. The live Windows test crosses four reparse-point locations with the source and shipped Session copies. It checks the handoff refusal, the installer refusal and the untouched sentinel. The binding file remains in the security tier. [Old launcher](../../tests/run_windows_interpreter_binding.py) · [Windows cases](../../tests/security/test_git_interpreter_binding_portable.py) · [roster](../../pyproject.toml)
2. **Is the arc complete?** The Python runner folds results into a file outcome with details for skips and expected failures. It discards the temporary report containing the identities of passing cases. Name the existing run evidence the implementer will preserve from the single authorized Windows graph run, such as the graph's per-case output before cleanup. Match all eight expected IDs to passes from the committed revision and record the interpreter. Apply that verification when changing either binding copy or its Windows fixtures. Missing IDs keep verification open even when the file is green. [Runner evidence](../tools/_test_graph/languages/python/runner.py) · [Windows verification guidance](../rules/development-environment.md#windows-vm)
3. **Is there a simpler set of changes?** Share the compiler invocation and keep each caller's source, compiler path, timeout and temporary directory. Use one Windows run to verify both stand-in behaviors. The Git relay must still expose child output and exit status, and the packaged-script executable must still change bytes when its embedded script changes. For the lock reader, preserve the raw before-and-after assertion in the retired-owner refusal test. That assertion protects the file even when the shared reader would return the same mapping. [Git relay](../../tests/_git_stand_in.py) · [script launcher](../../tests/_windows_programs.py) · [upgrade refusal](../../tests/release/test_upgrade.py)

I checked the committed source and roster. I did not run the graph, either Windows executable, or the permanent tests.

## Plan review -- Terra (Reviewer) -- 2026-12-16

Retiring the duplicate dependency list leaves one setup comment pointing to a deleted file.

1. **What already exists?** I searched the committed tree for both launchers and `requirements-dev.txt`, using the floor test as a known positive. The dependency budget and runtime contract name the pip list, and the plan assigns both updates. The installer layout catalog also names a historical migration, which the plan explicitly retains. The upgrade fixture's `_lock_payload` duplicates JSON parsing while other fixture paths already call the installer reader. [Dependency budget](../../install/DEPENDENCY_BUDGET.md) · [upgrade fixture](../../tests/_upgrade_fixture.py)
2. **Is the arc complete?** `environment.yml` says its pip-style equivalent is `tests/requirements-dev.txt`. Step 4 deletes that file but does not assign the comment. Remove or update the comment when retiring the list, so someone setting up the tools is not directed to a missing file. [Environment](../../environment.yml)
3. **Is there a simpler set of changes?** Reusing the installer lock reader and sharing only compiler invocation preserve the separate evidence and compiler choices. I read those call sites and the accepted proposal; I did not run the Windows fixtures or graph commands under the Maintainer's hold. Whether the revised fixtures work on Windows remains unverified until the named checks run.
