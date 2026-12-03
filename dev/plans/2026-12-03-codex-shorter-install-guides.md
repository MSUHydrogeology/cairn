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
