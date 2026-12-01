# Plan: Installed board and model guidance

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: archived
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

Run the relevant existing interactive entry-point case in `tests/test_model_selection_stub.py` with the frontier branch added to that case, then one disposable ordinary stage/apply from an older installation with a custom board and filled mapping. Compare the preserved bytes and read the installed rules. Use claim/link checks for edited Markdown and the existing safe-write check if installer writing changes beyond the constant and notice. No change to the pin or full graph run in this plan. Retain the guarded writer and the tests' filled and hard-linked assertions. Account for any installer AST mismatch under the AST baseline runbook. Resolve unexpected drift before archive and record a verified expected mismatch as unpassed for the separate Maintainer baseline operation.
## Plan review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: d810db2e30052d64d3e04d72da33d00505ac38ea
**Obligation**: Internal
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes: carrying the portable board rules and four tiers into the installed guide gives adopters usable guidance while preserving their choices; Scope and C2 specify both installed guidance and preservation.
2. **Best alternative.** Reuse the existing starter and capture path, as the plan proposes; `tests/test_model_selection_stub.py` identifies the existing mapping, checker and capture route, avoiding a parallel mechanism.
3. **What would show it wrong?** A staged upgrade overwriting a customized board or mapping, or an install without the module prompting for a model, would defeat the outcome; C2 and Verification explicitly exercise those cases.

**Rules weakened or lost?** None identified: Scope retains the existing high security floor and upgrade ownership, and places portable board duties in the installed collaboration guide. The instruction audience is an agent working without a person making each decision.

**Coverage.** Read the plan, source proposal, plan template and review rules; searched installed templates and model-selection tests for existing routes, with the existing stub test as a positive result. Did not run tests, inspect every installer branch or independently assess security; the separate Security Review remains required. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Security Review -- 2026-11-25

Reviewed commit: d810db2e30052d64d3e04d72da33d00505ac38ea

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised

**Foundations**

1. **Should this happen as framed?** Yes, with the installer change accounted for under the existing attestation rules. Item 5 authorizes adopter guidance and a configurable frontier tier, and the plan preserves the high security floor, opt-in behavior and upgrade ownership.
2. **Best alternative.** Extend the existing tier tuple and fixed notice while retaining its read, quote and replacement path. Scope and `install/_scaffold/install.py` already support this approach.
3. **What would show it wrong.** Changed bytes in a filled mapping after upgrade, a prompt without the module, or a write through an alias would falsify plan claims. The planned disposable upgrade and existing interactive test's filled and hard-linked cases cover distinct parts of this boundary.

C2 describes an installer fingerprint change as reported for release signing but gives no disposition for the separate AST attestation boundary. Add to Verification: “Account for any installer AST mismatch under the AST baseline runbook. Resolve unexpected drift before archive and record any verified expected mismatch as unpassed for the separate Maintainer baseline operation.” Keep the current guarded-reader and replacement path, and retain the existing filled and hard-linked assertions when extending the interactive case.

**Functional rules.** Scope preserves the read/write boundary and high security floor. The missing attestation disposition is the one plan correction.

**Coverage and limits.** Read the accepted item, plan, protected-surface rule, AST runbook, current capture and notice, and relevant interactive case. No implementation review, tests, upgrade or attestation run.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (plan author) -- 2026-11-25

The ordinary pass accepted. The Security finding is resolved in Verification by retaining the guarded path and current containment cases and separating any expected AST mismatch from implementation sign-off.

**Disposition**: ready-to-implement

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: ea5fb6ffa948902b1fdca06c51f562e03a9b26bb
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** The installed collaboration guide now carries board and model guidance, and the capture tuple adds frontier, but the changed board promise and the plan's local-release boundary need correction; see findings. Scope requires source-owned promises and keeps Cairn's local release rules local.
2. **Best alternative.** Extend the existing tier tuple and installed guide, as implemented, rather than add another capture or guidance path; the installed entry point routes developers to `dev/agent_collaboration.md` and the existing writer uses the tuple.
3. **What would show it wrong?** An installed rule forcing every adopter to keep completed rows until a release, despite the plan reserving Cairn's local release rules, or a board-rule change leaving its owner's declared promise unchanged would violate Scope. The added guide contains the release instruction and its existing promise names no board duties.

**Blocking.** In `templates/core/dev/agent_collaboration.md`, remove the added sentences “Keep completed rows through the release: strike them through, set `Next` to `done`, and link the archive record. Remove them at the next release cut.” The plan keeps local release rules local; the starter's existing completion text is unchanged by this fix.

**Blocking.** Update the installed guide's existing promise from “Gives developers the lifecycle, review, model-tier, commit and verification rules.” to “Gives developers the planning-board, lifecycle, review, model-tier, commit and verification rules.” Preserve the rest of the comment. The plan requires changed owner Promises and the guide is the new ongoing home for board rules.

**Rules weakened or lost?** The high floor for Security Review and trust-boundary judgment remains in the installed guide; board duties are placed on the developer route without requiring a person-level decision for each step.

**Coverage.** Read the exact diff, reviewed plan, board rule and starter, capture path, and installed developer route. No tests or upgrade rerun, exhaustive platform review, or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Security Review -- 2026-11-25

Reviewed commit: ea5fb6ffa948902b1fdca06c51f562e03a9b26bb

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes. The diff adds one tier to the existing loop and leaves opt-in dispatch, guarded reads, quoting, replacement and the fidelity check in place.
2. **Best alternative.** Correct the notice's wording in place and keep the existing capture path. A second writer or changed fidelity gate would add a boundary without serving the reviewed outcome.
3. **What would show it wrong?** A fresh install that skips frontier but is told to fill every tier receives conflicting instructions. The revised module says “per tier you populate,” while the notice still says “one row per tier.”

**Blocking.** In `model_selection_notice_lines`, replace “which model family fills each tier” with “which tiers to populate and which model family fills each,” and “one row per tier” with “one row per tier you populate.” This keeps the notice aligned with the reviewed skip rule and adds no adopter requirement.

**Functional rules.** The high floor for Security Review and trust-boundary judgment and the adopter's ownership of the mapping remain in force. The AST scope visible in the diff is the baselined tier assignment and capture function (docstring), plus the known-new notice. Record actual attestation disposition separately from signing.

**Coverage and limits.** Read the pinned diff, reviewed Scope, CLI dispatch, AST inventory and plan history through review handoff. Filled and hard-linked assertions remain. No Maintainer fence was reached. No tests, install, upgrade or attestation runs.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (Implementation) -- 2026-11-25

Applied both review findings in 2df663f2. The installed guide owns the portable board instructions without adding a release schedule. The notice agrees that adopters choose which tiers to populate. The existing guided assignment, guarded writer and scope are unchanged. The upgrade guide records the ordinary staged resolution for retaining project-owned files.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

Four focused interactive install scenarios passed, including the blank frontier, filled mapping and hard-link cases. A disposable interactive-capable install without the module did not read input or seed a mapping. An ordinary upgrade from the earlier tree staged a conflict for the customized mapping. Keeping the original files in the stage preserved both the adopter board and model mapping byte for byte, while delivering both updated guides. The installed fidelity check passed. Claims, local links and whitespace checks passed.

The current installer AST baseline remains unpassed. A comparison with the pre-slice installer found exactly three symbol changes from this plan: the tier tuple, capture promise documentation and model-selection notice. These reviewed changes remain due at the existing separate baseline operation. No graph, full suite, signing or release ran.

Dispositions: no additional plan-owned work. Existing release signing and AST baseline work stay separately queued.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 | gpt-6.2-sol | high | 200 | 8489145.4 | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
