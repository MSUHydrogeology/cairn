# Plan: Make adoption levels real install choices

**Source proposal**: dev/proposals/archive/2026-12-03-codex-profiles-as-adoption-levels.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Start fresh scientific projects with the small install and give growing projects a clear path to more tools while preserving existing installations.

## What exists

The starter already supplies Level 1, an exact file roster and a route to the full process. The scaffold has one preset catalog and a before-install summary. Upgrades use the selected profile, recorded modules and existing merge rules. The [adoption strategy](../strategy/2026-12-02-claude-adoption-levels.md#the-levels) describes the responsibilities of each level. The separately accepted budget-offer work owns the test-time trigger.

## The work

- Use the preset catalog for fresh starts. A fresh config with neither a preset nor a literal module list selects the existing starter, preserving its project settings. Keep the three older named presets and their resolved rosters as compatibility choices. Preserve literal selections and existing upgrades, including empty or partial old profile records. Keep the file manifest without a selected config complete for its existing consumers. Reuse the same selected roster in the before-install summary, selected manifest output and installation.
- Put the notebook, project and team choices in that catalog. Project adds the full lifecycle, reference and claim checks, and the documentation plan. Team adds work intents and model selection and offers Meter through its existing consent routine. Offer the test graph through the accepted budget rule that follows this work. Keep large-code, trust-boundary and hosted-service choices available through their existing modules. Keep scientific result checks and risk-based review at every level. Changes between levels use the existing profile, lock and upgrade routes. Keep installed modules and user edits until the adopter explicitly chooses a removal.
- In the existing bootstrap assessment routes, ask about credentials, private data and network exposure separately from size. For legacy projects use a bounded list of local, regular paths and declared practices. Skip links, do not read data, credentials or logs, and leave placement undecided when the visible facts are incomplete. Show the stated basis, roster and choice before install. Preserve the adopter's code and directory layout. Point the on-ramp and bootstrap to the same catalog and selected-roster output instead of maintaining a second roster.

## Scope check

The trigger's measurement and remembered offer belong to the following accepted proposal. The upgrade's existing security and approval checks stay in place. Doctrine surface: installer and bootstrap profile choice and placement guidance.

## Shown working

Compare the displayed and installed roster for one fresh default, explicit team and literal choice, and compare older named presets against their current public behavior. Apply an upgrade with the graph and work intents already recorded and with an edited guide. Verify the tools and edits survive. Use a small sensitive-data scenario to show the separate safeguard recommendation before writes, and a legacy project with links or ambiguous evidence to show bounded placement and abstention. Exercise the graph offer with the next plan's named evidence. Check public promises and their guards, and refresh affected graph files in a batch.

## Plan review -- GPT-6.1 Terra -- 2026-12-04

**REVISE.** The compatibility outcome needs a more explicit upgrade check. The accepted scope requires every supported preset to keep its original choices and to exercise those routes in upgrade checks. `install/_scaffold/config.py` currently combines each of the three older presets with `_DEFAULT_ON_MODULES`, resolved axes and overrides; changing the default can therefore alter more than the unmodified preset roster. The plan compares old presets with current behavior but only specifies one upgrade with recorded modules. Name checks for all three old preset routes through upgrade, including representative axis and module overrides and an empty or partial recorded profile, against their pre-change resolved choices. Also retain the accepted proposal's unsupported-selection refusal check. This makes the upgrade promise distinguishable from a fresh-resolution comparison.

I read the plan, accepted proposal and strategy, preset resolution, and the existing bootstrap prompt at `b1ab3deb3`. I did not run tests or an installation. The separate Security Review covers the legacy inventory boundary.

**Foundations**:

1. **What already exists?** The preset catalog, selected manifest, summary and upgrade merge routes are the right existing homes; the starter has its own fixed roster.
2. **Is the arc complete?** The plan connects plain fresh starts, explicit choices and preserved upgrades, but the old-profile upgrade evidence needs the checks above. The measured graph offer remains with the separately accepted follow-on work.
3. **Is there a simpler set of changes?** Reuse catalog resolution and the existing manifest and upgrade routes as planned; a separate level catalog would create another roster to maintain.

## Plan Security Review -- Codex Sol (Security Reviewer) -- 2026-12-04

Scope the new default to fresh selection and preserve the authority boundaries in both bootstrap routes. I read the accepted decision, plan, profile and manifest code, upgrade and module-adoption paths, and bootstrap guidance at `b1ab3deb3`. I did not run the installer or project tests.

1. **Persist the choice made for a fresh install and preserve the old fallback.** Current scaffold selection has a separate no-preset branch, and upgrade deliberately falls back to the embedded profile when the current profile is missing or incomplete (`install/_scaffold/cli.py` lines 340–408 and `install/_scaffold/upgrade.py` lines 702–769). Apply the new default only at fresh selection after validating the inputs. Record the resolved starter identity in its lock through the current writer, even when the input omitted the preset. Reuse that identity on its next ordinary upgrade. Keep an explicit empty module list exact, and refuse an incompatible explicit request rather than treating it as a missing choice. An existing lock without a complete profile must keep its current fallback, full guidance and recorded modules. Extend the fresh default check through its next upgrade so it proves the profile is recorded and stable, alongside the ordinary review's legacy upgrade coverage. Keep the unrestricted `--manifest` catalog independent of the target or selected preset. The release scan and upstream integrity comparison use the full catalog (`dev/release/security_check.py`, `scan_targets`, and `install/_scaffold/install.py`, `trusted_upstream`).
2. **Keep placement advisory and retain the broader trust-boundary question.** The existing legacy profile includes untrusted local input at deserialization, subprocess, file and path boundaries (`install/phase-0/project-profile-legacy.md` lines 105–113). The named questions about credentials, private data and network exposure need to supplement those triggers. Keep legacy assessment in the existing agent and Maintainer exchange, using a bounded inventory of local regular paths beneath unlinked parents and declared facts. Treat repository text as data, leave skipped or missing evidence undecided, and omit sensitive values from the recommendation and profile. Preserve the explicit stop and Maintainer acceptance in both the full bootstrap and the pasteable prompt (`install/BOOTSTRAP.md` lines 195–250 and `install/prompts/bootstrap-lite.md` lines 60–74 and 97–118). Acceptance covers the resolved roster shown before writes. Advice alone never adopts a module or grants Meter consent. Use a small offline project with untrusted local input to verify the safeguard recommendation, and check that the bounded legacy path disregards a linked entry, leaves the decision open where facts are missing and reaches no write or collection action.

**Foundations**

1. **What already exists?** Bootstrap has a pre-install acceptance step, upgrade has a saved-profile fallback, and the published manifest already supplies independent consumers.
2. **Is the arc complete?** Verify that a defaulted fresh install stays a starter on upgrade and that both advice routes retain the existing trust questions and approval step.
3. **Is there a simpler set of changes?** Resolve the fresh choice once in the existing catalog and keep placement in the existing read-only advice and acceptance flow.

## Plan review response

- Resolve the new default after fresh config validation. Record the resolved
  starter identity in the existing lock and preserve it on upgrade. A blank
  or unsupported explicit preset or an incompatible selection is a refusal.
  An explicit empty module list stays literal. Missing or partial old records
  retain the old fallback. Both bootstrap routes show the exact resolved
  roster for approval before writes. The unselected manifest stays complete.
- Check the public upgrade path for all three compatibility presets against
  their existing resolved rosters. Include representative axis and module
  overrides, absent or partial records, and a newly defaulted starter
  that stays a starter. Reuse upgrade fixtures and include one unsupported
  selection that leaves the target unchanged.
- Keep legacy advice in the existing bootstrap exchange. Use declared facts
  and bounded local path metadata under checked, unlinked parents. Stop when
  the inventory bound is reached or evidence is missing. Do not copy sensitive
  values into the profile. Keep untrusted local input in the trust questions,
  including deserialization, subprocess and file or path input. Walk through
  a small offline case with that risk and a linked or ambiguous legacy case.
  Maintainer roster approval, optional module selection and Meter consent
  remain separate actions.

## Implementation checks

The focused preset, starter and manifest checks passed, including the default
install and its next upgrade. Summary, selected manifest and the recorded
files agreed for explicit project, team and empty module choices. Each of the
three compatibility presets kept its resolved modules after stage and apply.
The checks covered an axis override, a removed module, missing and partial
profiles, and a recorded project edit. The blank-preset check left the target
untouched. The team included Meter without turning it on. The graph was absent
from each of the new level profiles. Scoped prose checks passed.

## Code review -- GPT-6.1 Terra -- 2026-12-04

**REVISE.** Two paths can present a roster that is not the one installed:

1. `_fresh_selection` in `install/_scaffold/cli.py` accepts any name in a literal `modules:` list. The summary shows that name, but `install_modules` in `install/_scaffold/install.py` warns and skips an unknown module. A misspelled safeguard can therefore appear in the approved selection and be absent from the installed files. The blank-preset check does not cover this path. Refuse an unsupported literal selection before writing and show that refusal through the public selection and install routes.
2. `install/BOOTSTRAP.md` I-6 still instructs the agent to present a fixed eight-module default-on list, including the test graph and work intents, although the default starter selects only content security. Replace that fixed example with the actual resolved selection and preserve the stop for Maintainer approval.

I inspected the implementation at `0ac89f20`, the plan and reported focused checks. The checks cover the default's saved identity and next upgrade, each old preset, representative overrides, and selected manifest comparisons; I did not repeat them. Walking the legacy guidance for a small offline project accepting untrusted local files leads to a security-review recommendation independent of size. A linked path is skipped, and missing facts leave placement open; the guidance keeps the roster approval and Meter consent separate. This is a reading of the instructions, not an executed agent assessment.

**Foundations**:

1. **What already exists?** Preset resolution, the manifest and the lock's embedded profile support a shared selection and upgrade fallback.
2. **Is the arc complete?** The compatibility and default-upgrade checks are reported; the two roster discrepancies above remain.
3. **Is there a simpler set of changes?** Validate the literal selection in the shared selection path and derive the approval example from the existing summary.

## Code review response

1. **Guard.** Summary, selected manifest and install now refuse an unknown
   module in a literal selection. The focused refusal check confirmed the
   target was untouched.
2. **Accept.** Bootstrap now uses the actual preview for the approval roster.
   The template inventory and the legacy recipe distinguish the older presets
   from the new default. The three changed pages passed the scoped prose check.

## Plan costs

Saved Meter report age 85 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
