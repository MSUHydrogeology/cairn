# Reuse installed projects and make eight upgrade checks reach profile recovery

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: proposal usual c9585fbd5 (Codex, 2026-12-14)
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

Prepare matching installations once per worker in four development test files and fix eight cases that can pass when the upgrade stops too soon.

I estimate that one worker on Mac could make about 18 installation attempts instead of 112. Keep every distinct input, public command under test, refusal, host and independent check. The time saved is unknown.

## Context

I traced the fixtures and counted calls with parameter rows expanded at `fb8f562bf`. The ranks come from the Maintainer’s list of slow files. Times are saved Mac graph results with Python 3.13.13. The counts assume a single worker, Git 2.45 or later, working links and no retries. They include deliberate installation refusals.

| Rank and file | Mac | Install attempts | Where work repeats |
|---|---:|---:|---|
| 3. `tests/test_upgrade_edit_check_runs_no_project_programs.py` | 3:32 | 1 | 32 project copies. Nineteen cases prepare the same edit and staged upgrade. |
| 4. `tests/test_installer_state_checks.py` | 5:49 | 42 | 73 project copies. Five cases also copy and commit the template tree. |
| 5. `tests/unit/test_upgrade_layout_and_modules.py` | 5:09 | 68 | 51 installations use the same work-intents configuration. |
| 8. `tests/test_upgrade_refuses_hostile_project_data.py` | 1:23 | 1 | 158 project copies and 249 upgrade subprocesses. |

These counts precede the [approved reductions](../2026-12-14-astra-remaining-tool-tests.md). Apply its two merges apiece in files 4 and 5 once. Count the three installations they save separately. The [earlier split](../../plans/archive/2026-12-12-install-upgrade-test-sets.md) already identifies cases that need only a few records.

## Proposal

### Give each check the smallest starting project that answers its question

Keep preparation near the tests that use it. Share builders through `tests/_upgrade_fixture.py` only when the inputs match. Build each reusable project in a temporary folder once per participating worker. Give writers isolated copies, preserving links and modes. Never hardlink writable files to the original. Rebind any copied Git administration directory as the protected-surfaces rule requires. Keep host-specific state and logs local to each case.

* **3. Edit checks.** Follow the existing session fixture at line 197. Prepare the committed project, edit and real stage at line 774 once for the six cases at 558, twelve at 906 and control at 929. Check that a relocated stage still applies to its own project before relying on it. If relocation changes the result, share only the earlier steps. Keep the real Git failures, timeouts, working control, native force checks and linked worktrees. Reset the Git version cache for each case.
* **4. Installer state.** Group setup by installation, recorded history, retirement and local edits. Extend the pattern at lines 996 and 2238 with distinct starting projects for matching solo, skills, old-helper and architecture cases. Keep fresh installs where setup itself is observed, including pre-existing files, refused lock writes and starter promotion. At 3075 use one real Git history with the relevant template and record. Keep independent local edits and checks for unintended writes. The literal filename check at 3319 needs two tracked files. Aim for about ten installations.
* **5. Layout and adoption.** Use the approach at lines 829 and 1225. Prepare the work-intents project once. Keep the actual install over the pre-existing hardlink at 418. Separate the empty roster, plain solo, scientific and explicit-module profiles. Build only the needed board, inventory and lock where the existing helper at 819 suffices. Keep first adoption distinct from repeat adoption, including all fourteen damaged-baseline cases at 983. Aim for about six installations.
* **8. Hostile project data.** At 828 six metadata fields each take eight inputs. Keep all 48 independent command invocations and their output and no-write checks. Reuse one prepared project per field within a worker for these read-only refusals. Restore the original metadata before each variation and compare the full tree after each refusal against that variation’s starting state. Discard a changed project before another case uses it. Keep separate copies for successful writes, link changes and audited reads.

### Make a successful apply part of the eight profile checks

At lines 253 and 275 in file 8, three line-break inputs and five invalid values reach `--apply` without a staged upgrade. In `install/_scaffold/upgrade.py`, line 4586 returns before profile recovery at 5124. An absent profile alone proves nothing here.

Start with the profile absent. Write each changed lock first, then build the matching one-file stage with `_plant_stage` from `tests/test_upgrade_lockfile_path_containment.py:497`. Reversing that order can trigger the stale-lock refusal.

Require the real command to succeed and install the expected note while leaving the profile absent. Retain the traceback and injected-line checks. Pair one existing case with an otherwise identical clean run that installs the note and produces a readable profile with the original project name, preset and size. This catches recovery being disabled altogether. Keep the existing present-profile control at line 908.

## Rationale

Repeated installation obscures which operation failed. A prepared project makes the changed input visible. Copies still cost time, particularly on Windows, and a shared project can leak state. Keep real installations where the installer’s own output matters.

## Alternatives considered

Doing nothing leaves eight misleading passes. One shared project for every file mixes profiles and Git histories. Dropping field combinations would lose evidence about which inputs each command checks.

## Documentation / doctrine surface

Keep the work in Cairn’s tests and this development record. Update fixture descriptions and keep Guards tied to the Promises exercised. Preserve selection, tiers, native marks, security triggers and shipped behavior. Standard tier fits because this changes setup and strengthens existing assertions. It authorizes no further protected cuts.

## Evidence / verification plan

I read source and saved results. I ran no tests. Compare the original inputs, assertions and host marks with the revision. Show that removing the stage fails the repaired checks and that a good profile is actually created. Check isolation after a failed case. Report installations, copies and command counts separately from elapsed time.

After committing, use graph coverage and run the selector’s set unchanged. Compare successful file times on the same host and interpreter when available. The saved Windows runs of 3 and 8 failed and cannot establish a speedup.

## Signals the change is wrong

Reject a shortcut if a case depends on order, a copy changes which check fires, an earlier refusal satisfies a profile check or the new setup costs more than it saves.

## Review -- Codex (Reviewer) -- 2026-12-14

**Tier**: usual

The proposal aims to reduce repeated installation while preserving the checks, and to make eight profile checks reach the operation they claim to check. I found no proposal finding. I read the named tests, the stage builder, the apply and recovery path, and the applicable testing and protected-surface rules. The existing profile tests call apply without planting a stage; `_apply_upgrade` returns when stage metadata is absent, before calling `_self_heal_profile_config`. The proposed successful staged apply and clean-profile control address that gap. The existing hostile-metadata test checks refusal and compares a project snapshot for each input; the proposal retains those checks and requires restoring metadata and discarding a changed project.

I did not run tests or the graph, verify the installation counts or timings, or demonstrate that a relocated stage works. Those remain implementation evidence, especially on Windows where the proposal reports no successful baseline. The reuse is conditional on preserving behavior; copying Git administration also requires rebinding under `dev/rules/protected-surfaces.md`.

**Foundations**:

1. **Should this happen as framed?** Yes: sharing matching setup can remove repeated work while retaining distinct inputs and checks; the eight current checks can pass before recovery runs.
2. **How does it fit the project?** It builds on the session fixtures in the named tests and the existing `_plant_stage` helper; it changes development tests, not the shipped upgrade behavior.
3. **Best alternative.** Keep the existing isolated setup and repair only the eight profile checks; this preserves the current isolation cost without claiming a speed improvement.
4. **What would show it wrong.** A reused project changes which branch is reached or leaks a prior case's state, the repaired checks pass without a successful apply, or measured setup costs exceed the savings.

## Decision -- Maintainer -- 2026-12-14

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the proposal at standard tier"
