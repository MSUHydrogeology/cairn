# Plan: Ship the scientific Operator module

**Source proposal**: dev/proposals/archive/2026-12-03-codex-scientific-operator-module.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Give scientific Operators a starter for running supported workflows, keeping a private run record and checking results against a reference.

## What exists

The shipped `OPERATOR.md` sets stops and authority. Project run rules live in `RULES.md`; optional guidance uses the existing module installer, orientation offer and answer record. The [Operator strategy](../strategy/2026-12-02-claude-operator-role.md) describes the command and notebook patterns from two scientific adopters. The [water-budget example](../../examples/scientific-minimal/README.md) has a public command with balanced and wrong-result fixtures.

## The work

- Give the root Operator entry a short positive description and route to the optional module when installed. Keep the four existing stops and the release-tree paragraph intact in both copies. Reporting a missing interface is part of operating; code changes, workarounds through internals, and edits to tracked configurations require the development route. Use existing commands and notebooks. Any broader scratch-script use is an explicit project choice under the same limits.
- Ship one optional `scientific-operator` guide through the module mapping and inventory. Put the run-rules starter and run-record examples inside it. The adopter shapes and approves its own operating rules. Use read-only inputs, deliberate config overrides, distinct private outputs, and stop only work the Operator started. Use a supported command for notebook parity when a project provides one; use the established notebook interface for a notebook-only project. No runner or record writer is needed.
- Give each example a code revision, config stack, input identity, reuse or rebuild reason, run result, independent reference, units, tolerance and allowed differences. Keep sensitive values and raw evidence in the project-approved private run location. Have a fresh reader reconstruct one inherited workflow from non-private evidence, flag a missing or unexplained change and check a notebook result independently. Show how scope, uncertainty and provenance limit a validation claim.
- Offer the guide at any adoption level when existing run rules or a supported scientific command or notebook is known. Reuse the attended session-start offer limit and answer record. Use confirmed facts or bounded local read-only evidence from project rules and directly named workflow documentation. Preserve separate authorization for recording an answer and adopting. Keep the guide out of unsolicited onboarding lists and presets.

Proposed paths:
- templates/modules/team-gated/scientific-operator.md

## Scope check

Doctrine surface: the Operator entry, shipped run guidance and existing offer procedure. The module grants no additional operating authority. Issue [#19](https://github.com/MSUHydrogeology/cairn/issues/19) remains open for wider scientific governance.

## Shown working

Use existing public install and adopt routes on disposable projects, and verify the manifest and lock. Confirm unselected projects omit the optional guide and the core stops still apply in a release tree without `dev/`. Walk through an attended offer for a documented command or notebook, a weak or linked signal, a recorded answer and drain mode. Exercise the inherited water-budget command once with reference and wrong-result fixtures, keeping scratch outside tracked files. Use one notebook example with a hand-computed expectation and an independent read of the records. Check the edited prose. Batch any affected graph files with related installer and guidance work.

## Plan review -- GPT-6.1 Terra -- 2026-12-04

**REVISE.** The accepted decision in `dev/proposals/archive/2026-12-03-codex-scientific-operator-module.md` requires the rationale for allowed differences as well as the differences themselves, and a fresh reader to reconstruct the inherited-workflow comparison from the allowed record. The plan names allowed differences but not their rationale, and asks the reader to reconstruct a workflow rather than the comparison. Add both requirements to the record and focused evidence; retain the check for an unexplained difference.

I read the plan, accepted decision, Operator strategy, shipped Operator entry and water-budget example. The plan preserves the release-tree stops, avoids expanding authority and keeps #19 open for broader governance. Its notebook and wrong-result checks provide appropriate focused evidence once the comparison record includes the missing rationale. I ran no tests or scientific workflow. The separate Security Review covers the installer and operating boundary.

**Foundations**:

1. **What already exists?** The Operator entry, module and offer routes, and water-budget reference provide the starting points.
2. **Is the arc complete?** The workflow, private record and independent notebook check are planned; the comparison rationale and reconstruction need the clarification above.
3. **Is there a simpler set of changes?** Reuse the supported workflows and existing record and offer procedures; no generic runner is needed.
