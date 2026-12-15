# Make upgrades report the work left for the project

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/working-agreements.md

## Decision summary

Give the upgrading agent the checks and replacement commands needed to finish the upgrade safely, including when the project edited a tool. Keep project files and decisions under the project's control.

## Context

In the [three trial upgrades](../release/evidence/v0.12.0-upgrade-trials-2026-12-15.md) all three installations passed integrity. One project kept a local copy of the Python file that reads the graph. The new runner could not import a name it needed from that copy. The recorded version matched. Integrity checked the recorded bytes. Neither check established that the tools ran together.

## Proposal

Make the revision message describe the recorded commit. Draw attention to locally edited tools preserved by the upgrade, including individual modules within packages. Direct the agent to compare each against the selected release, carry forward any still-needed changes and verify the installed commands. Never execute project code from the installer.

Make active callers easier to find in the existing bounded report. Put executable callers ahead of historical prose, keep every match available with the full list and show how to check moved settings, custom instructions, hooks and tests before deleting an old file. Call out obsolete onboarding offers when security modules are consolidated. Leave project boards and policy decisions to their owners.

Correct both former runner locations. The old self-audit becomes `security.py content --audit`, the dispatcher form keeps `--dispatcher`, and scanning named files uses `content` with those files. Include both old verification launchers and the missing 0.11.0 route. Explain the intermediate commits during layout migration and how to check the full report after a merge, including skipped files.

Make the graph migration instructions cover shared worktree storage, backups, unnamed skips, obsolete commands, startup and zero-match guards. Explain how to check that a folder is in scope before replacing the old slash syntax. Fix the blank line at the end of the rendered collaboration guide.

## Rationale

A short preview should help an agent find the work that could break the project. The existing comparisons and path scan already do most of that work. Reuse them without adding an install mode, more disk reads, automatic rewrites of local code or a refusal.

## Alternatives considered

A guide alone leaves incorrect commands in the report. Replacing every modified file can destroy local work. Running installed tools as part of verification would execute the project's code on the installer's authority.

## Documentation / doctrine surface

Keep the procedure in the shipped upgrade guide, the operational advice in the installer and a short entry in the changelog. The collaboration template changes whitespace only. No doctrine, test selection, safety policy or trust decision changes.

## Evidence / verification plan

Check the plan and apply reports against disposable installations. Vary a graph module, exercise both old runner paths, put a live caller after twenty prose references, and verify the installed guide's ending. Check the graph instructions with an isolated copy, including a missing root. Use the existing graph selector for affected development tests and the prose checks for documents. No adopter runs, new permanent cases or release-only suites. There is no scientific result.

## Signals the change is wrong

A warning conceals local edits, the abbreviated report loses a finding from the full list, a suggested command changes the check performed, the installer executes target code, or rendering changes any project rule.

## Scope delta

**Scope delta**: preserved. The separate adopter upgrades stay with their owners.

## Review -- Codex (GPT-6) -- 2026-12-15

**Tier**: usual

An agent should be able to finish an upgrade even when integrity passes with an incompatible local tool. I checked the trial record, upgrade guide, installer, content command and existing assertions at `7d33bc945`. I did not repeat the trials or run permanent tests.

1. **Keep the failed comparison meaningful.** `tests/security/test_git_read_routes.py` lines 788–794 require the old success message on a safe Git read and exclude it on a refused read. Changing only the positive assertion would let a refused read claim success alongside “unavailable”. Update both assertions for the recorded revision, preserve the checks that no program ran and align `tests/test_drift_surfacing.py` lines 92–93. Include a second preview after apply with the local graph edit still present, as in trial 2.
2. **Show what the full list misses.** `install/_scaffold/upgrade.py` lines 6316–6328 and 6404–6416 search indexed files and normally inspect only filled slots in recorded files. A preserved Python tool with no slots can call a retired helper without a hit or a skipped-file warning. Before removal, tell the agent to search preserved code and untracked automation separately. Check this with a local tool containing an old call. Keep the scan limits.

**Foundations**

1. **Should this happen as framed?** The failed graph import shows why a separate startup check matters.
2. **How does it fit the project?** The existing comparisons and bounded scan can guide manual repair.
3. **Best alternative.** A guide alone would leave the installer recommending the wrong self-audit command.
4. **What would show it wrong.** Following the instructions silently drops a check or overwrites a project edit.

**Does any rule weaken or disappear?** None proposed. The project still decides which edits to carry forward.
