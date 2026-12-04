# Plan: Make a small scientific starter install

**Source proposal**: dev/proposals/archive/2026-12-03-codex-smallest-scientific-install.md
**Status**: archived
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

## Plan Security Review -- Codex Sol (Security Reviewer) -- 2026-12-04

The plan needs an executable route to the adoption history check and explicit checks for profile selection and first-install refusals. I read the accepted decision, plan, scaffold, upgrade, template renderer and offline sweep guidance at `be221f56`. I did not run an install, upgrade, scientific workflow or history scan.

1. **Make the existing history check reachable from starter onboarding.** The starter ships `content-security`, which checks content for prompt injection. The runner and policy for checking committed history for secrets belong to the separate `portable-security-sweeps` module (`install/_scaffold/config.py` lines 1340–1356 and 1388–1411). The starter guide needs a usable route to the existing offline sweep from a trusted installation, with its current operator authority, adapter checks and incomplete status. A project with existing history cannot mark that task complete if the runner, required adapter or adequate history is unavailable. Check the route from the installed onboarding instructions on a synthetic repository with history and verify the unavailable-prerequisite outcome. Keep scanner execution outside scaffold installation.
2. **Bind the starter text to a validated preset on both sides of upgrade.** The renderer keeps a region when its selector is absent, and ordinary upgrade currently supplies only the recorded and current axes to it (`install/_scaffold/config.py` lines 1908–1938 and `install/_scaffold/upgrade.py` lines 1159–1171). An old lock or an incomplete profile can therefore leave both instruction sets if the new selector is treated like a missing axis. Specify how a validated starter preset selects the short text, how older locks and other presets select the full text, and how the same selector reaches install, merge reconstruction and staged recovery. Show a public promotion between profiles with equal values on the existing axes, keeping the owner slot and exactly one guide. In the same fixture family, damage the old saved ancestor and verify the existing review-only result. The altered project cache must supply neither a merge base nor authority to replace the guide without review.
3. **Check containment before starter writes and retain the full security catalog.** Scaffold creates directories and writes core files before it reaches the skills copy and its later local state writes (`install/_scaffold/cli.py` lines 473–509 and 538–600). Someone supplying an existing project can occupy a late destination or redirect a parent path. A starter collision preflight that uses only the rendered-file list could leave a partial installation or overlook an unsafe ancillary path. Check the starter's actual write set, including its lock, cache and any selected skill copies, under the existing containment rules. Exercise a late non-regular or redirected starter destination through the public scaffold and assert refusal before any starter write. Keep the profile-scoped install list separate from the full published catalog used for independent security scanning and verification, so a target profile cannot narrow those checks (`install/_scaffold/install.py`, `trusted_upstream`, and `dev/release/security_check.py`, `scan_targets`).

**Foundations**

1. **What already exists?** The offline sweep, guarded scaffold paths, raw ancestor checks and profile-aware merge give the starter reusable safety controls.
2. **Is the arc complete?** Verify the onboarding handoff, selector across the old and new profile states, and full write preflight alongside the ordinary review's scientific escalation check.
3. **Is there a simpler set of changes?** Route the history check to the existing approved runner, derive the guide variant from the validated profile and use the existing path guards over the starter write set.

## Plan review response

Demonstrate an agent recognizing a changed scientific assumption from the
installed guide, enabling the fuller process before editing, and reaching an
independent review and the correct and deliberately wrong result checks.
For existing history, route the installed starter to the separately authorized
portable-sweeps module and its existing offline procedure. A missing prerequisite
leaves the history check incomplete; the installer starts no scanner.

Default legacy locks and other presets to the full text. Use the same preset
projection for install, verification of the clean tree, merge base, incoming
files and staged recovery. Promote from the starter to solo-greenfield with equal
axes. Show a damaged saved ancestor becoming review-only and check that apply
cannot advertise the completed transition while the guide is unmerged.

Check the starter's lock, cache, directories, scoped manifest, binding,
copy receipts and optional skill destinations before writing. Apply the same
existing policy for vendor locations that are preserved. Verify a redirected
or occupied late path leaves the project intact. Keep the unfiltered published
catalog for independent verification and security.

## Implementation checks

The clean starter recorded 47 files. The clean and owner-edited projects
promoted through preview, stage and apply with the same dimensions, intact
project files and valid locks. A damaged base left the guide review-only
and apply refused the profile change. The late-path refusal kept the tree
intact. A synthetic repository reached the installed offline sweep and got
an incomplete result with no adapter available.

The notebook fixture's recorded result matched the independently calculated
7. The water-budget command accepted the hand-balanced fixture at 0 mm and
rejected the wrong fixture at 10 mm against the 0.5 mm tolerance. Session start
and end succeeded in a disposable starter after its initial Git commit.
The starter uses the existing reflection ignore rules for the personal file
session end creates. The unchanged-profile, preset summary, onboarding and
scoped prose checks passed after the fixture and roster corrections.

## Code review -- Codex (Reviewer) -- 2026-12-04

The installed instructions describe the scientific escalation, but the accepted end-to-end demonstration is not recorded. I read `a52a1a44`, the rendered starter's source instructions, the public water-budget example and the reported focused checks. I did not repeat the tests.

For a proposed change to the runoff sign, the starter guide directs an agent to bring a proposal to the Maintainer, enable the full process before editing, and obtain the applicable independent review and error check. Independently, the example's balanced row gives `100 - 30 - 20 - 40 - 10 = 0 mm`; replacing subtraction of runoff with addition gives `40 mm`, outside the stated `0.5 mm` tolerance. The shipped unbalanced row gives `10 mm` under the original equation. These are calculations from the documented synthetic inputs, not a run of the program.

1. **Demonstrate the consequential-change route.** The plan-review response requires an agent to recognize a changed assumption from the installed guide, enable the fuller process before editing and reach independent review plus the correct and planted-error checks. The implementation record reports promotion and water-budget outputs separately; `tests/test_scientific_starter.py` does not exercise or record that combined workflow. Perform or identify the bounded installed-guide walkthrough and record the reviewer, independent expected result and wrong-sign control. Evidence: this plan's Plan review response, `templates/core/dev/agent_collaboration.md`, and `examples/scientific-minimal/water_budget.py`.

**Foundations**:

1. **What already exists?** The installed starter guide names the escalation and independent check; the public example supplies an analytical row and tolerance.
2. **Is the arc complete?** The recorded cases cover the roster, promotion, owner text, collision and history prerequisite. The combined scientific-change demonstration remains unverified.
3. **Is there a simpler set of changes?** Use the existing starter and upgrade routes with the hand-calculated example; no extra scientific framework is needed.

## Code review response

1. **Accept.** In a disposable Git project, the installed starter guide routed
   the proposed runoff-sign change to the full scientific review process. The
   guide now explains how to populate a missing local profile from the starter
   config. Following it enabled the full guide and work intents before any
   equation edit. Using the independent reviewer's expected row, the original
   command accepted 0 mm and a temporary wrong-sign copy rejected 40 mm at a
   tolerance of 0.5 mm. The example's six balanced rows also passed. No
   scientific change was made to the shipped example.

## Plan costs

Saved Meter report age 68 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
