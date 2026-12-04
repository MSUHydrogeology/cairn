# Plan: Make a small scientific starter install

**Source proposal**: dev/proposals/archive/2026-12-03-codex-smallest-scientific-install.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Give one scientist a short working setup with a reproducible result check and a supported path to the full lifecycle.

## What exists

The `solo-greenfield` trial installed eight modules and recorded 89 matching files. The existing installer knows presets, the content-security module, profile-sized prose, first-use tasks and checked lockfile ancestors. The session commands already treat missing intent and Meter helpers as optional.

## The work

- Add the opt-in `scientific-starter` preset. Its exact roster is the existing core mapping and skill mapping excluding `dev/tools/meter.py` and `dev/tools/pulse.py`, plus only `content-security` from the module map. Keep the existing core paths so promotions use the same owners. Reject starter preset module overrides before writes. Existing preset and literal-module selection keep their current behavior. Demo the preset on a notebook with a known arithmetic output and the public water-budget workflow.
- Use the existing conditional prose markers at the existing paths for the short agent entry, development guide and result-check guidance. Materialize the short version from the starter preset and the full version from the other presets. The same raw sources, destinations and verified cache digests enter the lockfile. Let the existing merge reconstruct the starter base from its recorded preset and render the selected full profile as the incoming source. Keep a shared editable slot so owner text can survive that change. Add no lock schema or separate migration command.
- Keep the existing session entry points, secrets rule and one-time adoption history check under the existing offline sweep authority. Use the current starter onboarding route to record a reference result with the project's reader and route consequential changes to the full lifecycle before editing. Preserve independent scientific error checks and their planted wrong-result control, and independent Security Review at existing triggers. Give concise instructions for switching profile, previewing the upgrade and deliberately adopting the existing work-intent module when required by the fuller guide. Keep the board from offering Meter or the full optional-module inventory on a fresh starter install.
- Use the same scoped manifest mapping for installing and recording the starter, including ordinary upgrades that keep the starter profile. A regular project-owned notebook, code, data or rules file survives. Use existing path guards and refuse a starter collision at an occupied Cairn-owned destination before writing any starter files. Document the opt-in profile in the adopter guide and name the quickstart's unchanged `solo-greenfield` preset.

Proposed paths:

- install/profiles/scientific-starter.yml
- templates/onboarding/scientific-starter.md

## Scope check

Keeps the scientific and security duties in the accepted decision. Profiles-as-levels and changing the default install remain separate.

## Shown working

Use the public scaffold, integrity and upgrade entry points. Check the exact starter roster, a clean notebook install and an occupied destination. Exercise a routine reproducible result and the water-budget result against an independently expected value and the known wrong input. Promote a clean project and a project with owner text in a shared guide slot; verify the resulting full guide, original project bytes and accepted lock. Check that ordinary starter upgrades cannot add Meter through the unconditional skills list. Use focused checks and batch applicable graph results.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The plan needs to demonstrate the accepted escalation for a consequential scientific change. I read the accepted revised proposal and scope decision, the plan, current core instructions and preset selection at `be221f56`. I did not run an install or scientific check. The separate Security Review covers the install and transition boundaries.

1. **Exercise the scientific change through review.** The accepted revised proposal requires a representative change to a scientific assumption or acted-on result that reaches the appropriate review and retains the independent error check and positive control. Shown working checks a water-budget result against a correct and wrong input, but does not say that a change triggers the full lifecycle before editing or that an independent reviewer and error check are reached. Add a bounded public starter-to-full workflow demonstrating that route, the independent expected result and the planted wrong-result control. Evidence: the source proposal's Response and Revised proposal, and this plan's Shown working.

**Foundations**:

1. **What already exists?** Presets, core mappings, conditional templates and the existing upgrade and lockfile machinery provide the proposed installation and promotion path.
2. **Is the arc complete?** The plan names the short guide, content-security boundary, owner text and full-guide promotion. The accepted scientific escalation demonstration above needs to be explicit.
3. **Is there a simpler set of changes?** Reuse the existing profile and upgrade entry points with a scoped starter roster; no separate migration command is needed by the stated design.
