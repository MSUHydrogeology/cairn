# Plan: Shorten the install guides and check the onboarding materials

**Source proposal**: dev/proposals/archive/2026-12-03-codex-shorter-install-guides.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md, dev/rules/testing.md

## Build summary

Give adopters a short path through Bootstrap and the supported upgrades, and check that each install and onboarding file still has a job.

## What exists

The current guides combine procedures for multiple releases with shared recovery instructions. The installer mappings identify shipped onboarding files. The release instructions own the supported upgrade range.

## The work

- Put the v0.8 and v0.9 routes first in `install/UPGRADE.md`. Confirm supported patch tags and start conditions in the current release instructions. Route older adopters to the tagged guide for their next supported hop. Keep shared staging, collision recovery, verification and rollback in one reference section.
- In `install/BOOTSTRAP.md`, replace internal gate names with the action, the reason for it and the point to stop. Trace the quoted commands back to their entry points. Keep install choices and security stops intact.
- List the tracked files in `install/` and `templates/onboarding/` for the working check. Give each a current caller, install mapping or reader, then fix stale prose in place. Record a necessary file move, retirement or behavior change as separate work. Do not create an inventory artifact.
- The install guides own the adopter procedures. No governing rule changes. Keep the changed pages' stated promises current.

## Scope check

Preserves the accepted proposal.

## Shown working

Walk one fresh install and each supported upgrade route through the published commands and a regular-file collision through recovery. Compare the guide with the release policy and command help. Run the standing claim, link, snippet and neutrality checks for the changed prose. Run a relevant existing install or upgrade case only if command tracing cannot verify an instruction.

## Plan review -- Codex (Reviewer) -- 2026-12-03

Revise the plan before implementation. I found two omissions against the accepted proposal.

1. **The file assessment omits accepted checks and their record.** The accepted proposal's Response requires each tracked file in `install/` and `templates/onboarding/` to be checked for currency against its live command, contract or installed destination, usable structure and a real role, caller or reader. It requires that record in the plan and a specific follow-up and owner for findings outside the work. The plan asks for a caller, mapping or reader and fixes stale prose, but does not require a per-file currency and structure assessment or its record. Add those checks, the plan record and the named follow-up and owner; a separate inventory artifact is not needed.
2. **The plan does not route adopter agent duties.** The accepted proposal's Response requires guide references to adopter agent duties to point to their installed authoritative home and confirm the duty remains there. `dev/DOCUMENTATION_PLAN.md` identifies `install/BOOTSTRAP.md` as governing the install sequence and scaffold contract. Add this routing and preservation check to the work so a shortened guide does not strand an agent duty.

**Foundations**

1. **What already exists?** `install/BOOTSTRAP.md` and `install/UPGRADE.md` hold the current procedures; the installer mappings and release instructions supply the proposed checks.
2. **Is the arc complete?** Not yet: the accepted assessment and duty-routing checks above must be explicit. I cannot establish that the final guide preserves all stops until it is written.
3. **Is there a simpler set of changes?** Keep the assessments in this plan and use the existing guides and mappings; I found no smaller route that also records the accepted checks.

I read the committed plan at `3e54b0b0d`, the accepted proposal and its review and Response, the plan template, the documentation plan and relevant guide references. I did not walk the install or upgrade commands, inspect every assessed file, or run tests; those are implementation checks.
