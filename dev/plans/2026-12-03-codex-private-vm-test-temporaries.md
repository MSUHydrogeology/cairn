# Plan: Give each VM test run a private temporary folder

**Source proposal**: dev/proposals/archive/2026-12-03-codex-private-vm-test-temporaries.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/development-environment.md, dev/rules/testing.md

## Build summary

Give each VM test run its own temporary folder and provide a read-only check for the VM’s current work.

## What exists

The VM helper currently cleans account-wide pytest temp folders. The native graph runner prepares pytest arguments and owns receipt publication. Local VM access and interpreter choices live in the development-environment rules.

## The work

- After the graph result-retention work settles the runner path, give each graph launch and direct configured-interpreter pytest launch a unique regular directory outside the checkout. Pass the owned base directory as an explicit pytest argument across the point where the runner discards inherited overrides. Refuse conflicting temp options and verify the argument before collection. Keep ordinary commands and checkout and graph behavior.
- Remove account-wide cleanup from every command, including `clean`. Clean only the exact freshly allocated directory whose ownership and containment can still be verified. Leave and report an ambiguous or redirected directory. Use the platform filesystem handling already in the helper where it can meet these conditions.
- Add the Maintainer-requested read-only `vm.py check`. Print the VM checkout commit, a brief summary of its test processes, and the latest existing graph-run summary if available. Use counts or states and selected result fields. Report unavailable fields explicitly. Do not print raw process arguments, clean or start tests.
- Update the development-environment rule and relevant tool promises. Keep these changes in local developer tooling.

## Scope check

Preserves the accepted proposal. Includes the separately requested read-only VM check from the v0.10 board.

## Shown working

Use the existing VM command-construction checks. On Windows and Linux, run two bounded invocations beside an unrelated sentinel. Verify separate paths, cleanup after success and failure, and preservation of neighbors and a redirected path. Check read-only reporting while one test process is active and with missing run data. Check that normal graph launch still saves its scoped result.

### Windows diagnosis

The retired-module upgrade test passed in 54.74 seconds on Windows using Python 3.13.17, Git 2.56.0.windows.4 and the v0.9.1 code in a private checkout. The v0.7.0 installer's direct Git discovery check succeeded in 0.57 seconds. Another test process was present at the start and had exited by the end. We did not add artificial load on the shared VM. The historical message covers several discovery failures, so this run leaves the cause open. If it recurs, capture the historical Git command's outcome before changing the test or its timeout.
