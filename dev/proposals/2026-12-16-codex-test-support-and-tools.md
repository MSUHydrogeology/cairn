# Give Cairn’s tools and test fixtures separate homes

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Retire two obsolete commands, move or consolidate six files, and keep fifteen files with the tests they support. Use the same measurement tools Cairn installs for adopters. Keep Cairn’s own checks out of adopter installations.

Proposed paths:
- `dev/tools/measurements.py`
- `dev/tools/verify_counts.py`
- `dev/tools/token_budget.py`
- `dev/.cairn/measurements.json`
- `dev/release/check_cairn.py`
- `reference-model/verify_reference_graph.py`
- `dev/requirements-dev.txt`

## Context

I inspected all 23 top-level files in `tests/` whose names do not start with `test_` after the quality gate moved at `c07a4f61b`. Several descriptions still send readers to obsolete paths. The [layout check](../../tests/check_cairn.py) requires every tracked file under `dev/tools/` to have an owner in the installer manifest. A move there makes sense for a tool adopters receive. A test helper belongs with its tests even if many of them use it.

## Proposal

### Retire two commands

| File in `tests/` | Evidence and cost of removal |
|---|---|
| `audit_report.py` | Its own usage points at the old tools folder. Running it on the Mac flagged 146 of 157 archived plans. It counted zero reviews for [the sweep plan](../plans/archive/2026-12-15-sweep-package.md), which records three in its header. It also misses the current closeout heading. Retire the old report, its dedicated cases in `test_replacement_tools.py`, and its root exception. Preserve the board checks. This gives up its reproducible historical sample and separate review file attribution. |
| `run_windows_interpreter_binding.py` | It runs pytest with a stub graph option against an obsolete bootstrap path. Remove this runner and its root exception. Keep [the binding cases](../../tests/security/test_git_interpreter_binding_portable.py) and their security tier. Use the real Windows graph for recorded results. The old script also rejected every skip. Retain a check of the recorded cases when a trial specifically requires zero skips, since the normal roster permits native host exclusions. |

I found no active workflow naming either script in v0.10.0, v0.10.1, v0.11.0, or this checkout. I searched outside the tests, deliberation records, and exception lists. The current cut explicitly calls `check_cairn.py`. That positive comparison helps distinguish a live command from a file that only its own tests call. Git cannot tell me when someone last ran either script by hand.

### Move or consolidate six files

| File in `tests/` | Destination and behavior |
|---|---|
| `measurements.py` and `verify_counts.py` | Use the exact [installed tools](../../install/_scaffold/config.py) at `dev/tools/measurements.py` and `dev/tools/verify_counts.py`. Put ordinary project data in `dev/.cairn/measurements.json`. Keep the check of the module count in [Quickstart](../../docs/quickstart.md) in Cairn’s checker using the installer’s preset expansion and the shared annotation reader. The installed counters do not know Cairn presets. Reject an unknown key and an escaping root as before. Never let a document choose a command. |
| `token_budget.py` | Use the shipped version at `dev/tools/token_budget.py`. It measures the project where installed, with a labelled character estimate. The local variant uses the working directory and can load an optional tokenizer. Give up that optional count. Keep explicit file selection, byte counts, cap warnings, and strict failure. |
| `check_cairn.py` | Move this Cairn-only command beside the quality gate at `dev/release/check_cairn.py`. Keep layout, links, claims, content, and count checks intact. Reuse the existing prose and security tools. Replace stale pointers in release instructions, templates, local copies, fixtures, and allowances together. |
| `verify_reference_graph.py` | Move to `reference-model/verify_reference_graph.py` beside [the reference commands](../../reference-model/README.md). It already uses their export and execution functions. Preserve the ten languages, planted model faults, saved-result checks, and isolation. Cairn tests guard the harness. Each model continues to run its own graph. |
| `requirements-dev.txt` | Move the pip list to `dev/requirements-dev.txt`. It supports development tools and release scans as well as tests. Keep `environment.yml`, floor checks, and dependency instructions in agreement. Preserve the historical installer migration table. |

### Keep fifteen files

| Files | Why they belong with the tests |
|---|---|
| `_git_stand_in.py`, `_windows_programs.py` | The first records and forwards real Git calls. The second builds substitute programs that run on each host. Their jobs differ. |
| `_graph_fixture.py`, `_graph_started.py` | Temporary projects and a stub option for isolated tests of pytest controls. Keep the stub confined to temporary suites. |
| `_release_tags.py`, `_upgrade_fixture.py` | Read tagged tables as data and prepare temporary upgrade projects. |
| `_repo_root.py`, `_session_tree.py` | Find the test checkout and install session files in a disposable project. |
| `meter_support.py`, `session_support.py` | Test accounts, usage logs, repositories, and stand-ins. A leading underscore alone does not justify changing every import. |
| `security_manifest.py`, `graph_accepted.txt` | The release checks and Consumer read the protected test roster. The graph separately reads platform exceptions. Keep both at their established paths. |
| `conftest.py`, `__init__.py`, `README.md` | Pytest controls, package identity, and test instructions. Move the count-checking instructions with their command. |

## Rationale

One installed implementation of each shared command removes three competing versions. Reserve the heavy review for the affected trust checks, guarded fixtures, and installation boundaries. No new module or general helper folder is needed.

## Alternatives considered

Moving everything under `dev/tools/` would require shipping test support or weakening the ownership check. Keeping the two unused launchers would preserve misleading commands. Updating the old audit parser would create a second reader for lifecycle evidence without a current user.

## Documentation / doctrine surface

Update the developer setup, release procedure, reference guide, installation and methodology references, and shipped and local module instructions at the same time as their commands. Keep historical evidence intact. No new adopter command, dependency, or permission.

## Evidence / verification plan

Check each installed twin against its template. Use the selector and existing tests for the moved commands. Show that a wrong Quickstart count, a missing helper, and an escaping measurement root still fail. Confirm layout ownership and that the release membership and Windows binding cases are unchanged. Check the reference command on a disposable export. Preserve distinct failure cases when folding duplicate tests together.

## Signals the change is wrong

A documented command fails from its intended location, a wrong count passes, the Windows checks disappear, or a new adopter receives Cairn-only tooling.

## Scope delta

None. This is a placement and retirement proposal. The Consumer improvement and full documentation review have their own v0.13 board items.

## Review -- Sol -- 2026-12-16

**Tier**: usual

**Foundations**

1. **Should this happen as framed?** Put executable commands with their workflows, keep fixtures with their tests, and reuse the adopter implementations where their contracts fit.
2. **How does it fit the project?** The three entries in `install/_scaffold/config.py` already define the installed measurement commands. Cairn's checker owns the project-specific preset count.
3. **Best alternative.** Leave the checker beside the tests while consolidating the measurement tools. This avoids changing layout ownership and leaves the release command's location harder to find.
4. **What would show it wrong.** A retained command still needs its old path, or an adopter receives Cairn's checker or measurement data.

**Does any rule weaken or disappear?** The proposal preserves the documented release checks. Retiring the Windows runner leaves a stricter trial condition without a named check, as described below.

1. **Define who checks zero skips.** The removed `tests/run_windows_interpreter_binding.py` checks every skip itself. The proposal says to retain a check when a trial requires zero skips but names neither the reader nor its trigger. Name the person or command that inspects the saved Windows results, the cases it must find, and how it rejects missing or skipped cases. Preserve the normal roster's platform exclusions.
2. **Give the reference command a startup path outside the test package.** `tests/verify_reference_graph.py` imports `_repo_root` in both invocation modes. Moving the file alone breaks the documented direct command before it reaches the export. Name the existing root resolver the moved command will use and exercise that entry point as well as the graph's invoking test.
3. **Name the installation boundary check.** Layout ownership answers which files are allowed at a path. It cannot establish which files ship. Check the release keep list and resolved installer mappings for the new checker and JSON paths. If the checker goes under `dev/tools/`, give checkout-only tools explicit layout ownership while preserving the check for unowned files.

I read the committed command, installer, and test entry points at `b5554f2bc`. I ran no permanent tests or release checks.
