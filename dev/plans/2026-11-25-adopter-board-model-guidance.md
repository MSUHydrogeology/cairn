# Plan: Installed board and model guidance

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: awaiting-plan-review (ordinary and Security reviewers)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/planning-board.md, dev/rules/protected-surfaces.md

## Build summary

Make board working rules and all four model tiers available to projects that install or upgrade Cairn.

The installed guidance and model mapping starter will explain the four tiers. New interactive installs can record a frontier assignment. An upgrade keeps the project's board and model choices.

## Source proposal

Item 5 of the accepted Step 3 tightening proposal carries applicable board rules and four configurable, vendor-neutral tiers to adopter guidance and its mapping starter through the supported install and upgrade routes.

## Scope

Use the installed collaboration guide as the ongoing home for the portable board rules: one row with the next step and record, ordered work, standalone Maintainer waits, and closing work with its archive and issue. Keep the board starter's existing parser markers and layout, point to the guide, and avoid duplicate instructions. Cairn's word budget, named branch, and local release rules stay local.

Extend the model-selection guide, seed and existing interactive installer notice and prompts to include frontier. Keep the existing high floor for security reviews and trust-boundary judgment. Frontier covers the hardest strategy, architectural and security decisions when the work warrants it. Preserve the other capability floors, vendor neutrality, skip behavior, opt-in module selection, mapping shape and existing upgrade ownership. Use the installed route's role context and reconcile Cairn's own copies where they mirror the same contract. Update owner Promises and exact Guards for changed behavior.

**Reuse.** The board starter already provides table and wait syntax. The installer already seeds and captures the mapping, treats it as living state, and supplies an independent fidelity checker. Use those routes, without altering upgrade merge logic or the checker's definition of a filled mapping.

### Documentation / doctrine surface

The installed collaboration guide, board starter and model-selection module describe how adopters work. The mapping remains project-owned. No change to the entry-point's authority or published review requirements.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Reconcile installed board and capability guidance and add frontier to the current seed, prompt and notice | Plan reviews | Maintained guidance, starter and capture |
| C2 | Review and check fresh install and upgrade; record disposition and archive | Ordinary and Security Code Reviews | Focused evidence and board closeout |

## Acceptance criteria

- C1. Fresh installs and existing projects receiving upgraded guidance can locate the board rules and all four task floors. The installer prompts for frontier after the three current tiers and accepts an empty frontier from an adopter who chooses to skip it. The notice agrees with the module and names a check the adopter can run.
- C2. A staged and applied upgrade delivers the new guidance while retaining a customized planning board and a previously filled mapping. A fresh interactive adoption can save a frontier model, and an installation without the module gains no model prompt. An installer fingerprint change is reported for the separately queued release signing.

## Verification

Run the relevant existing interactive entry-point case in `tests/test_model_selection_stub.py` with the frontier branch added to that case, then one disposable ordinary stage/apply from an older installation with a custom board and filled mapping. Compare the preserved bytes and read the installed rules. Use claim/link checks for edited Markdown and the existing safe-write check if installer writing changes beyond the constant and notice. No change to the pin or full graph run in this plan. The installer still uses the same guarded destination and write path.
