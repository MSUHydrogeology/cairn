# Plan: Shorten the install guides and check the onboarding materials

**Source proposal**: dev/proposals/archive/2026-12-03-codex-shorter-install-guides.md
**Status**: archived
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
- In this plan, record for each tracked file in `install/` and `templates/onboarding/` whether it matches the live command, contract or installed destination, whether the reader can find and use it in order, and which caller, role or reader needs it. Fix stale prose in place. Name the owner of any separate move, retirement or behavior change.
- Keep the operative sequence in the install guides. When a guide mentions an adopter agent's duty, check that the duty remains in the installed rule or routine that owns it and point to that home. Put public explanations under `docs/` and assessment findings here. Keep the changed pages' stated promises current. No governing rule changes.

## Scope check

Preserves the accepted proposal.

## Shown working

Walk one fresh install and one representative upgrade from each supported minor series through the published commands. Include the existing manual regular-file collision recovery if affected. Compare the guide with the release policy and command help. Leave per-tag verification in the existing release procedure. Run the standing claim, link, snippet and neutrality checks for the changed prose. Run a relevant existing install or upgrade case only if command tracing cannot verify an instruction.

## Plan review -- Codex (Reviewer) -- 2026-12-03

Revise the plan before implementation. I found two omissions against the accepted proposal.

1. **The file assessment omits accepted checks and their record.** The accepted proposal's Response requires each tracked file in `install/` and `templates/onboarding/` to be checked for currency against its live command, contract or installed destination, usable structure and a real role, caller or reader. It requires that record in the plan and a specific follow-up and owner for findings outside the work. The plan asks for a caller, mapping or reader and fixes stale prose, but does not require a per-file currency and structure assessment or its record. Add those checks, the plan record and the named follow-up and owner; a separate inventory artifact is not needed.
2. **The plan does not route adopter agent duties.** The accepted proposal's Response requires guide references to adopter agent duties to point to their installed authoritative home and confirm the duty remains there. `dev/DOCUMENTATION_PLAN.md` identifies `install/BOOTSTRAP.md` as governing the install sequence and scaffold contract. Add this routing and preservation check to the work so a shortened guide does not strand an agent duty.

**Foundations**

1. **What already exists?** `install/BOOTSTRAP.md` and `install/UPGRADE.md` hold the current procedures; the installer mappings and release instructions supply the proposed checks.
2. **Is the arc complete?** Not yet: the accepted assessment and duty-routing checks above must be explicit. I cannot establish that the final guide preserves all stops until it is written.
3. **Is there a simpler set of changes?** Keep the assessments in this plan and use the existing guides and mappings; I found no smaller route that also records the accepted checks.

I read the committed plan at `3e54b0b0d`, the accepted proposal and its review and Response, the plan template, the documentation plan and relevant guide references. I did not walk the install or upgrade commands, inspect every assessed file, or run tests; those are implementation checks.

## Install and onboarding file assessment -- 2026-12-04

Checked each tracked file against its command, installed destination or reader. The table records its current job and placement. All three profile examples resolve, the installer Python files parse, and the container scripts pass their shell syntax check.

| File | Current use and placement |
|---|---|
| `install/BOOTSTRAP.md` | The on-ramp routes adopters here for the full procedure. The opening and setup checks now name the actions in order. |
| `install/DEPENDENCY_BUDGET.md` | Release review's reference for the interpreter floor and dependency exceptions, grouped by tool. |
| `install/PROVENANCE.md` | Both guides route source selection here. The ordinary and signature-verified routes have separate sequences. |
| `install/SAFETY.md` | Bootstrap's reference for containment, source trust and protection of adopter data, organized by operation. |
| `install/UPGRADE.md` | V0.8 and v0.9 go straight to the workflow. Older routes point to tagged guides. Recovery follows the procedure. |
| `install/_scaffold/SECURITY_MUTATIONS.md` | Gives engine reviewers a per-operation inventory of writes and their checks. |
| `install/_scaffold/__init__.py` | Assembles the engine's entry points and shared helpers for the launcher. |
| `install/_scaffold/_guard.py` | Keeps code imports inside the expected source. The boundary stays separate from application logic. |
| `install/_scaffold/cli.py` | Owns scaffold arguments and command routing. The installer CLI owner should correct the old root-path and module examples in the next reviewed engine edit. |
| `install/_scaffold/config.py` | Resolves tokens and profiles and shares the template catalog between install and upgrade. |
| `install/_scaffold/install.py` | Writes initial installed files and preset onboarding tasks, separately from upgrade staging. |
| `install/_scaffold/layout_catalog.py` | Supplies old and current destinations to install and migration code. The data stays separate from the operations. |
| `install/_scaffold/layout_migration.py` | Upgrade calls it to stage a historical layout move or reconcile its receipt before the ordinary merge. |
| `install/_scaffold/lockfile.py` | Common installed-file and digest records for the installer, upgrader and verifier. |
| `install/_scaffold/merge.py` | Classifies and constructs the merge result separately from the code that stages or writes it. |
| `install/_scaffold/security.py` | Centralizes contained filesystem operations. Engine reviewers can trace the write boundary here. |
| `install/_scaffold/skill_copy_receipts.py` | Keeps skill-copy evidence separate from general lockfile records for install and verification. |
| `install/_scaffold/slotmerge.py` | The merge imports this parser for project-fillable sections. |
| `install/_scaffold/upgrade.py` | Owns the plan, stage, apply and recovery commands used by the guide. The entry points distinguish the phases and their checks. |
| `install/check_module_body_coverage.py` | Developers use its inspection report to check whether moved module guidance still has an installed home. |
| `install/codebase-readiness-report.md` | Legacy onboarding routes adopters here before changing routines. Its checklist groups code, data and assumptions. |
| `install/container/Dockerfile` | The container recipe calls this image build. Build inputs stay separate from the adopter procedure. |
| `install/container/acceptance.sh` | The recipe routes maintainers to this contained two-version install and upgrade check. |
| `install/container/floor-gate.sh` | The runtime contract names it for syntax and runtime checks at the interpreter floor. |
| `install/container/recipe.md` | Entry point for contained installation. It gives source verification before build and execution. |
| `install/container/verify-ref.sh` | The recipe and provenance guide use it to verify the source reference before building. |
| `install/dimensions/README.md` | Bootstrap opens this index before profile selection. It relates the six axes to the module layers. |
| `install/dimensions/age.md` | The profile assessment uses its greenfield and legacy choices and their adoption consequences. |
| `install/dimensions/agent-team.md` | The team assessment uses its single-agent and concurrent team shapes to select coordination support. |
| `install/dimensions/complexity.md` | The assessor uses its ordered complexity levels and associated module choices. |
| `install/dimensions/human-team.md` | The team profile uses its team-size choices and coordination needs before selecting a preset. |
| `install/dimensions/language.md` | The assessor uses its single- and multi-language choices before selecting testing guidance. |
| `install/dimensions/size.md` | The assessor uses its size levels alongside the other axes to set the amount of process. |
| `install/fidelity-check.md` | Bootstrap's reference for checking installed files, filled slots and deliberate deferrals. |
| `install/on-ramp/README.md` | Entry point for light and full adoption, followed by profiles and recovery for hand-placed installs. |
| `install/phase-0/README.md` | Explains when project and team assessments supply the profile for the Maintainer to decide. |
| `install/phase-0/project-profile-greenfield.md` | Bootstrap Step I-2 uses it to capture decisions for a new project before installation. |
| `install/phase-0/project-profile-legacy.md` | Bootstrap Step I-2 uses it to inventory inherited state before installation. |
| `install/phase-0/team-profile.md` | Bootstrap Step I-3 uses it to capture people, agent types and team needs before module selection. |
| `install/profiles/collaborative-team.yml` | Runnable example for the collaborative route, with adopter inputs separated from preset selection. |
| `install/profiles/high-rigor-legacy.yml` | Runnable legacy example that selects the readiness tasks through its preset. |
| `install/profiles/solo-greenfield.yml` | Runnable solo example used in Quickstart, with adopter inputs beside its preset name. |
| `install/prompts/bootstrap-lite.md` | The on-ramp sends agents here for a short assessment and profile decision before the same installer command. |
| `install/scaffold.py` | Both guides use this entry point. It loads the engine from the selected Cairn source. |
| `install/verify_integrity.py` | Both guides call it after writes to check recorded bytes and report slot observations separately. |
| `templates/onboarding/agent-team-onboarding.md` | The installer maps it to the preset adopter's team tour, which introduces optional hooks after the roster. |
| `templates/onboarding/collaborative-team.md` | Seeds the collaborative preset's board. The tour and coordination tasks now route to installed guidance. |
| `templates/onboarding/dev-tour.md` | The installer maps it to the preset adopter's tour. It now points to the installed lifecycle for procedure. |
| `templates/onboarding/high-rigor-legacy.md` | Seeds the legacy preset's readiness and coordination tasks ahead of the first substantive proposal. |
| `templates/onboarding/solo-greenfield.md` | Seeds the solo preset's first tasks. It distinguishes the direct typo example from the first change that needs a proposal. |

## Implementation verification -- Codex -- 2026-12-04

On macOS with Python 3.13.13, a fresh collaborative install and representative v0.8.0 and v0.9.1 upgrades passed integrity verification. The v0.8.0 route exercised the documentation-plan move. The v0.9.1 route preserved a folder at a tracked file path, then staged and applied after I moved the folder aside and restored the regular file. I checked the four supported tags' guide paths in local Git. The existing release procedure owns the full per-tag check.

## Code review -- Codex (Reviewer) -- 2026-12-04

The v0.9 route needs to surface one still-applicable migration. I read the committed guide changes and the implementation's recorded macOS install and upgrade checks at `88d974070`. I did not repeat those runs or check Windows.

1. **Route a v0.9 project with the old documentation-plan path.** The version table sends v0.9.0 and v0.9.1 directly to the workflow, while the only pointer to the move is under checks for v0.8. Yet `install/UPGRADE.md` under “Moving the documentation plan into dev/” explicitly permits a project to have applied v0.9.0 before moving that file. The workflow does not direct that project to act on the move report, and the v0.9.1 rehearsal did not cover that state. Link the migration from the common workflow when the report names it, and verify that this v0.9 starting state can find the steps. This preserves the accepted outcome that every supported starting state has a complete route.

**Foundations**:

1. **What already exists?** The guide retains the detailed documentation-plan move and the upgrade report names it.
2. **Is the arc complete?** The new common route, recovery reference, installed onboarding pointers and recorded rehearsals cover the main paths; the finding leaves an older-path v0.9 state without a clear route.
3. **Is there a simpler set of changes?** A conditional link in the common workflow reuses the existing move instructions and report; no new procedure is needed.

## Review disposition -- Codex -- 2026-12-04

The shared workflow now points both supported routes to the documentation-plan move if the old location is still present. The existing v0.8.0 walkthrough exercised those same instructions. The final prose checks passed. The selector lists 11 guarded files. The representative commands already verified the changed procedure, and no installer code changed. Archival is waiting on the Maintainer's choice of final verification scope.

## Closeout -- Codex -- 2026-12-04

> Do not wait to archive plans based on test graph runs. Their own tests indicate the tests are complete. Test graph runs should still happen in logical batches.

The representative installs and upgrades and the final prose checks complete this plan. The graph-selected files are queued for a grouped refresh.

## Plan costs

Saved Meter report age 2102 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| code-review | gpt-6.1-terra | medium | unknown | unknown | unknown | 63.001 s (1 run) |

Commits: 10 before the archive commit (changed the plan or name it).
