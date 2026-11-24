# Let upgrades stage past retired module names

**Author**: Codex
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/working-agreements.md
**In brief**: Let supported older installations prepare an upgrade when their records list two modules Cairn has since retired.

## Decision summary

Cairn can preview an upgrade to its own older install, but it cannot prepare the files for review. The installation record still lists two retired modules. Teach the installer to omit just those two names from the review copy's current module list. The change is one compatibility rule in the installer, with a focused check. An unrecognized name still stops staging. Adopters keep their local files and can review the upgrade as usual.

## Context

The [carried-defects closeout](../plans/archive/2026-11-24-step1-carried-defects.md) records a real `upgrade --stage` refusal. The current install record contains `fold-back-ledger` and `lifecycle-metrics`, and the current inventory catalog has neither. Cairn already accounts for the modules' retired files in its [retirement decision](archive/2026-10-26-claude-upgrade-removes-untouched-retired-files.md).

## Proposal

In v0.9, recognize the two retired names only when preparing the selected-source inventory for review. Validate the roster's shape and uniqueness before dropping those names. Leave lockfile data and its schema, source renderer verification, destination checks, removal rules and apply behavior unchanged. Add a minor changelog line. Step 2 remains the separate authority transition for the reviewed installer change.

## Rationale

A supported historical install can retain names that no longer belong in a current module inventory. Knowing exactly which names Cairn retired permits the review copy without giving the installation record a way to declare arbitrary names valid.

## Alternatives considered

Ask users to edit their lockfiles. That is repeated manual work and changes install evidence. Drop every unrecognized name. That would let a typo or unrecognized record pass the existing check.

## Documentation / doctrine surface

Change the installer and one descriptive changelog entry. Upgrade instructions, authority and procedure stay in their current homes.

## Evidence / verification plan

Through the public `upgrade --stage` command, use an existing review-inventory fixture with a supported old roster. Check that staging creates a current review copy, leaves the original inventory and lockfile untouched, and excludes the retired names. Run the existing unknown-name refusal and the affected renderer correctness node once. Verify the existing installer baseline requirements through their normal scoped checks.

**Security preflight**

1. The old installation record supplies the names. The running installer supplies the two recognized retirements and the current catalog. The selected source still passes the existing renderer verification.
2. An old roster containing any invented name still fails `test_unknown_inventory_member_refuses_stage`. The new success case fails when the two retired names still reach the current catalog.
3. `upgrade --stage` prepares the review copy for this target. The adopted promise is that a supported old roster can prepare that copy and keep its existing files. The public tests exercise the success and refusal.
4. Duplicate, malformed or unknown names still stop staging before a usable review copy exists. Retired names change only what appears in that copy.
5. Someone who controls the trusted installer can change the renderer and catalog. This repair relies on the existing verified installer and has no protection against that capability.

## Signals the change is wrong

A different unknown name stages successfully, the old active modules disappear, the lockfile changes during staging, or stage accepts an unverifiable renderer.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance. The installer accepts two additional historical values at a guarded entry point.

## Review -- GPT-6.1 Terra -- 2026-11-24

```
Reviewed commit: 1470ff82eb0bd837bd47436f21ac7fa0a8ed829f
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

The proposal lets an old installation stage a review copy while preserving its evidence and refusing other unknown names. Its narrow allowlist addresses the observed incompatibility without letting the lockfile define new valid names.

**Should this happen as framed?** Yes, subject to one blocking verification gap. The public success fixture at `tests/test_upgrade.py:1585` checks current entries and the installed inventory; the proposal also requires unchanged lockfile bytes. But the named unknown-name test at `tests/test_upgrade.py:1732` supplies only an unknown name. It cannot catch a filter that drops all unknown names when a retired name is present, and it does not check duplicates of a dropped name. `install/_scaffold/upgrade.py:1538` also converts a null roster to an empty list before rendering, while `_check_lockfile_paths` permits null. The proposal promises malformed rosters refuse, so the public path and check must settle that case.

**Blocking finding — close with exact words.** Append to the verification plan: “Through `upgrade --stage`, exercise a roster containing a recognized retired name and an invented name, a roster with a duplicate retired name, and a null roster. Each must refuse without a usable stage. Keep the success case mixed with at least one current name and both retired names, and assert the current name remains in the review copy.” The plan must specify where null is rejected before the existing empty-list fallback; if null is intentionally supported, the Maintainer must resolve that conflict with the stated refusal promise.

**Best alternative?** Keep the two-name rule in the existing renderer path: `_render_review_inventory` already validates catalog membership and uniqueness before verified rendering (`install/_scaffold/upgrade.py:495`), avoiding a separate tool or general retirement registry.

**What would show it wrong?** A mixed roster stages with an invented name, a duplicate retired name or malformed roster stages, an active name vanishes, or original inventory or lockfile bytes change. The existing renderer refusal check at `tests/test_upgrade.py:1779` covers changed selected-source renderer bytes, not the new filtering behavior.

**Coverage and limits**: Read the committed proposal, public staging path and named fixtures. No implementation, tests, mutation or security review was performed; renderer and retirement behavior beyond these paths was not independently verified.
