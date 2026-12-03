# Build a minimal starting install for one scientific project

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Give one scientist a small Cairn installation with a known-result check and a clear route to fuller review when the work needs it.

## Context

The adoption-level strategy starts with a notebook-scale project. Existing installer profiles and defaults are geared toward projects already using more of the lifecycle. A minimal profile needs a reviewed inventory and a complete upgrade path to a fuller level. [v0.10 roadmap](../PLANNING.md#v010)

[Adoption levels and the recommended sequence](../strategy/2026-12-02-claude-adoption-levels.md#recommendation).

## Proposal

Add one deliberately chosen starter roster with operative agent instructions, basic rules and conventions, session routines, light proposals, secrets hygiene and a documented known-result check. Choose its exact file list before coding by comparing the current install manifest with a notebook and a small Python workflow. Use the existing profile, module, onboarding and lockfile mechanisms. Preserve project-owned files and make fuller practices addable through the existing install and upgrade routes. For a notebook without pytest, ask for a named reference result and a reproducible way to compare it, using the project’s existing reader or command. Keep default selection and other profiles until their separate adoption proposal.

## Rationale

The smallest usable installation should help a scientist answer a real question and grow without first teaching the team a large governance system.

## Alternatives considered

Document a manual minimal setup, or make the full install the only choice. A manual setup can drift from the supported upgrade and ownership behavior.

## Documentation / doctrine surface

Use existing scaffold, manifest, gate and onboarding homes, with the short starter guidance beside current profiles. A reviewed file inventory and Security Review belong to the plan because it changes the install contract.

## Evidence / verification plan

Show one clean notebook-scale install and one transition to a fuller existing profile while retaining owned files. Compare a small independent expected result with a deliberately wrong result. Check a collision refusal and the existing lockfile read through the normal public routes.

## Signals the change is wrong

The initial install needs a full plan workflow to make a small choice, leaves no way to check a result, or strands a project when it grows.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra -- 2026-12-03

**Tier**: usual

**REVISE.** A small supported installation could let a scientist start with
less process while retaining a way to check results and grow. I read this
proposal, its adoption strategy, `dev/rules/protected-surfaces.md`, and
`templates/core/dev/agent_collaboration.md` at `55cec6b22`. I did not install
the starter or run the proposed checks.

**Finding:** The proposal offers light proposals and one known-result check,
but does not say how the starter handles a change that needs standard or heavy
review, or an independent scientific error check and positive control. The
current shipped collaboration guidance requires those scientific checks for
changes to assumptions or published or acted-on results
(`templates/core/dev/agent_collaboration.md:124`); a saved result alone does
not establish an independent check. Specify how the starter recognizes and
routes those cases, retaining the applicable checks, or identify any proposed
change to that obligation for an explicit Maintainer decision. Include a
representative scientific change in the plan's verification.

**Foundations**:

1. **Should this happen as framed?** Yes, if the smaller starting roster retains a clear route for changes needing more assurance.
2. **How does it fit the project?** It uses the existing installation and upgrade mechanisms; the proposed inventory must reconcile the current shipped duties with the lighter workflow.
3. **Best alternative.** Document a small configuration of the current installer, accepting its present workflow cost.
4. **What would show it wrong.** A scientist cannot check a result, reach the required review or grow without losing owned files.

The exact starter instructions are not yet specified, so I cannot determine
which existing rules would change. Security Review is scheduled at plan stage;
this ordinary review does not replace it.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. Light is the starter’s everyday authoring path. For a change to a trusted boundary, a scientific assumption or an acted-on result, the starter points to and retains the existing standard or heavy process and the required independent scientific error check and positive control. Make the necessary instructions reachable from the installed tree and add only the existing practices the project needs to complete that work. No choice of roster removes those duties. Verify one routine notebook change and one representative scientific change that reaches the appropriate review and distinguishes a correct result from a known error.
