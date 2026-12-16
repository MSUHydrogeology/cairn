# Plan: Keep test setup small and retire obsolete launchers

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual 2b9522626 (Terra, 2026-12-16), plan security fa54ec107 (Sol, 2026-12-16), code usual 2f1027bc7 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Protected surfaces](../../rules/protected-surfaces.md), [Development environments](../../rules/development-environment.md)

## Build summary

Remove the old audit and Windows launchers and duplicate pip list, and share the small parts of test setup that do the same job.

## What exists

I traced the ten support modules in `tests/`. [The graph fixture](../../../tests/_graph_fixture.py) calls the real graph entry point, key builder, and store. [Meter support](../../../tests/meter_support.py) makes a temporary home and logs, then runs the real Meter. [Session support](../../../tests/session_support.py) creates repositories and sample files. Its callers exercise the real Session code. [Session tree](../../../tests/_session_tree.py) copies the launcher and packages. The tag fixture reads historical data with the installer’s Git reader. These tools do not need second implementations.

The tests locate Cairn by `.zenodo.json`. Installed tools resolve their known location. Using one lookup for both would change which checkout the tests exercise. The shared Git reader handles reads. Fixture setup also writes and commits, so keep those operations local. Keep the graph startup stand-in for isolated suites. The security manifest plan isolates its remaining permanent-file target.

**Planned symbols.**

| Symbol | Job |
|---|---|
| _windows_programs.compile_stand_in_source | New shared test helper. Compile the supplied source into the requested Windows executable with the caller’s compiler and timeout. Fail with compiler output on error or if the output is missing. |
| _upgrade_fixture._lock_payload | Reuse the installer’s public lockfile reader and fail setup clearly if there is no readable mapping. Keep independent output checks in their callers. |

## The work

1. Remove *tests/audit_report.py* and its two historical audit cases, the three detached-review cases that called only that parser, its imports, and its Guard from `tests/test_replacement_tools.py`. Keep the board and review-reading checks. The old parser counted zero reviews on a plan with three. Sweep G remains the check on completed work.
2. Remove *tests/run_windows_interpreter_binding.py*. It targets an obsolete location and simulates graph startup. Preserve both source and shipped variants of the four junction and link locations in [the binding tests](../../../tests/security/test_git_interpreter_binding_portable.py). When either binding copy or its Windows fixture changes, the implementer checks all eight Windows cases in the same authorized graph run. Use the Python plugin’s per-case outcomes in `progress.jsonl` or `results.json` before temporary cleanup. Match the eight named variants in the committed file to eight passes and record the revision and interpreter. The saved file result alone lacks passing names. Missing, failed, or skipped cases leave verification open. Record that duty in [development environments](../../rules/development-environment.md). Leave POSIX exclusions unchanged.
3. Remove those two root exceptions in `dev/.cairn/root-count-allow.json` with the scripts. Commit this change before the quality plan removes the checker and counter entries. That plan owns the final layout check. Do not widen its exceptions.
4. Retire *tests/requirements-dev.txt*. Keep Vermin at least 1.8.0 in `environment.yml` with the existing Bandit and pip-audit requirements. Replace the obsolete pip-list comment with the manual setup reference. Update `tests/test_python_floor.py` setup advice. Keep the separate container setup, historical installer migration, and runtime dependency policy intact.
5. In `tests/_upgrade_fixture.py` replace the duplicate comment stripping and JSON parsing for routine setup with `read_lockfile`. Check each caller in the release upgrade tests. Keep direct inspection where the raw serialized output is the evidence. Keep independent digests and the raw before-and-after lock comparison on a retired-owner refusal. Keep Git fixture setup independent of installed tooling.
6. Share only the compiler invocation between `tests/_windows_programs.py` and `tests/_git_stand_in.py`. Retain each compiler path, existing 120 and 60 second timeouts respectively, cleanup, and reuse of one compiled program per process. Keep the Git relay’s streams and return code, and the other launcher’s embedded script bytes. The production security sweep supervises its own verified executable and must stay independent.

**Doctrine.** Update the [dependency budget](../../../install/DEPENDENCY_BUDGET.md) and [runtime contract](../../../docs/methodology/runtime-contract.md) together. Keep a manual pip route to the same tools. Distinguish the local skip when Vermin is missing from the required Mac release result. The quality plan integrates shared guides and the changelog.

## Scope check

Same as accepted. Keep the independent Windows checks and all distinct refusal cases. The plan-stage Security Review checks the obsolete launcher removal, the protected fixtures, and the independence of the retained checks.

## Shown working

Run the prose checks. Check installed tool versions against the environment and search current workflows for removed commands, using the live floor check as a positive control. Compare ordinary fixture reads with real installer output and confirm malformed fixture data cannot yield a usable lock. Use a disposable input for compiler refusal. In one Windows check verify that the Git relay preserves child output and exit status, and that changing the embedded script changes the other executable’s bytes. Record which platform ran each probe.

Hold every graph run until all six plans are implemented. Use the shared handoff in the quality plan to cover the selected replacement-tool, floor, upgrade, and Windows fixture callers. Preserve the existing host and release rosters. No direct run of permanent pytest files.

## Review outcomes

1. Taken. Step 4 removes the stale setup reference in the environment file.
2. Taken. Step 2 names the per-case evidence and the eight expected passes. Reuse the same run without changing graph storage.
3. Taken. Preserve the independent lock observation in Step 5 and verify both compiler callers on Windows.

4. Taken. Report captured diagnostics when the compiler times out, keeping the caller’s time limit.
5. Taken. Read the Windows plugin’s per-case results during the combined run and check all eight source and installed variants.

## Implementation closeout -- Codex -- 2026-12-16

With macOS Python 3.13.13 I compared 259 entries against a real installation. The fixture refused malformed JSON, a non-object, and invalid UTF-8. With a one-second timeout, the disposable compiler left no executable and reported both output streams. The installed development tools matched the documented versions. I found no live workflow using the retired launchers or pip list.

On Windows ARM64 with Python 3.13.17 the compiler rejected invalid C# and changed its output when the embedded program changed. The relay preserved standard input, both output streams, and exit status 23.

I checked the Windows plugin’s results at `f1a788d3d` before temporary cleanup. Under the Windows ARM64 Cairn interpreter (Python 3.13.17) all eight `test_windows_reparse_points_refuse_binding_access` cases passed. The `source` and `shipped` variants each passed `admin`, `binding-directory`, `binding-leaf`, and `dot-git`.

The [joint graph check](2026-12-16-quality-check.md#joint-graph-check) covers this plan.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-16 UTC was 69.1% (3,398 of 4,915 recorded replies assigned to a plan or proposal). Meter collection incomplete (source_too_large). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| implementing | gpt-6.2-sol | high | 48 | 741276.1 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 18 | 455432.5 | none | unknown | none |
| security-review | gpt-6.2-sol | high | 12 | 251642.3 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 2 | 208162.4 | none | unknown | none |

Commits: 11 before the archive commit (changed the plan or name it).
