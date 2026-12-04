# Build a minimal starting install for one scientific project

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md

## Decision summary

Build a minimal notebook install with a short guide, a known-result check and the safeguards a solo scientist needs. [Scope for decision](#scope-for-decision)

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

## Second-opinion review -- Claude Opus 5.5 (Reviewer) -- 2026-12-03

**Verdict**: REVISE. The Maintainer asked for this second pass on 2026-12-03 ("They have one review, but I want your second opinion").

**Elapsed**: about 5 minutes of a 45-minute pass over ten proposals. **Tokens**: unknown.

**Coverage**: I read the proposal, the first review and the Response at `f5d4a42e7`, `git show bc1ea761a` for this file, and `_DEFAULT_ON_MODULES` in `install/_scaffold/config.py`. I wrote the adoption-levels strategy note this comes from. Not checked: manifests, a trial install; no tests run.

1. **The accepted finding is not in the operative text.** The Response routes scientific and boundary changes to standard or heavy review with the independent error check and positive control, but commit `bc1ea761a` changed only Status, the Decision summary and the Response; the Proposal section still says only "light proposals". Satisfier: put the Response's routing sentence into the Proposal.
2. **The proposal does not say which development guide the starter gets.** The shipped `templates/core/dev/agent_collaboration.md` is about 4,800 words and describes the full lifecycle. Whether the starter carries it, or a short guide for light proposals and the result check, decides most of the starter's value. The Response's "make the necessary instructions reachable" leaves it open. Satisfier: state "a short starter guide; the full guide arrives when the project moves to the full lifecycle", or state that the full guide ships and why.
3. **Today's default-on modules are not excluded by name.** `_DEFAULT_ON_MODULES` includes `test-graph` and `work-intents`; a starter built from "the existing profile, module ... mechanisms" gets them unless removed. Satisfier: list them as left out of the starter roster.

**Foundations**: Should this happen as framed? Yes; it is the most valuable item in step 4. Best alternative: the first review's documented small configuration. What would show it wrong: the starter installs the same eight modules as today.

## Revised proposal

This section is the scope for the next decision.

Provide a small explicit roster in the existing profile machinery with agent instructions, starter rules and conventions, session routines, light proposals, secrets hygiene and a short development guide in the existing guide location. Review the exact roster against a real notebook and small Python workflow. The starter excludes the test graph, work intents and Meter. The full collaboration guide arrives with the fuller lifecycle. The starter guide tells the scientist how to reach it and complete any applicable standard or heavy review before proceeding.

For work that changes a scientific assumption or a published or acted-on result, retain the independent error check and positive control alongside review of any affected trust boundary. Show one quick notebook change plus a scientific change that escalates correctly and distinguishes a correct answer from a known wrong one. Use the project’s existing result reader for the initial reference. Verify clean install, preserved project-owned files and a transition to the fuller lifecycle through the existing upgrade path. Profiles and their default selection change in their separate proposal.

## Third-opinion review -- Antigravity (Reviewer) -- 2026-12-03

**Verdict**: REVISE (narrow operational clarifications before Decision). Excluding `test-graph`, `work-intents`, and Meter and specifying a short starter guide in the existing guide location closes Claude's main gaps, leaving three concrete items for the proposal/plan boundary.

**Coverage**: Read the revised proposal at `e24c2798d`, `dev/rules/protected-surfaces.md:7-25`, `dev/tools/board.py:431-433`, `dev/tools/board.py:480-482`, `dev/agent_collaboration.md:284`, `install/_scaffold/config.py:91-125`, `install/BOOTSTRAP.md:114-123`, `dev/strategy/2026-12-02-claude-adoption-levels.md:49`, `dev/strategy/2026-12-02-claude-adoption-levels.md:59`, and `dev/strategy/2026-12-02-claude-adoption-levels.md:93`. No tests run.

1. **Protected-surfaces listing and `board.py --next` heavy-tier conflict.** This proposal alters the install contract (`dev/rules/protected-surfaces.md:7-25`) yet omits `dev/rules/protected-surfaces.md` from `**Rules that apply**`. Also note the tooling conflict: `**Review**: usual` matches `dev/agent_collaboration.md:284` (plan-stage Security Review), but `dev/tools/board.py:431-433` and `480-482` still hard-stop heavy Decisions whose source proposal lacks `+ Security Review`. Satisfier: add `dev/rules/protected-surfaces.md` to `**Rules that apply**`, and ensure `dev/tools/board.py` is updated (or `+ Security Review` satisfied) before a heavy Decision.
2. **Lockfile/merge transition for swapping the short guide to the full guide.** Putting a short development guide "in the existing guide location" (`dev/agent_collaboration.md`) means upgrading from Level 1 to the fuller lifecycle replaces one shipped template with a different template at the same destination path. Satisfier: state that the plan specifies how the lockfile base hash and `upgrade` transition that path cleanly without triggering a spurious conflict or customized-file refusal.
3. **Level-1 security-module boundary.** The revised proposal says "secrets hygiene" without stating whether `content-security` (zero install cost per `install/_scaffold/config.py:96-98`) and the one-time history scan (`dev/strategy/2026-12-02-claude-adoption-levels.md:49`, `dev/strategy/2026-12-02-claude-adoption-levels.md:59`, and `dev/strategy/2026-12-02-claude-adoption-levels.md:93`) stay in the starter roster. Satisfier: state the intended Level-1 security items explicitly for the plan's Security Review.

**Foundations**: 1. Should this happen as framed? Yes — highest-value Step 4 change once the guide-upgrade mechanics and Level-1 security boundary are explicit. 2. How does it fit? Prerequisite for adoption-level presets and the `test-graph` budget offer. 3. Best alternative: an explicit `modules:` preset with no second `agent_collaboration.md` variant, avoiding same-path template swaps at the cost of a longer guide. 4. What would show it wrong: upgrading from Level 1 to Level 2 failing with a lock/merge conflict, or Level 1 dropping a safeguard a solo scientist's agent needs.

**Functional prose**: Alters core template prose; the secrets rule, scientific error check, and positive-control requirements must not weaken.

## Scope for decision

The [revised proposal](#revised-proposal) applies with these refinements.

Include the existing content-security module, the secrets rule and the established one-time adoption history check, under its current authority and checks. Keep the test graph, work intents and Meter out of the starter. For the same-path transition to the full collaboration guide, record the verified starter guide as the old merge base and the full guide as the new source using existing lockfile and stage/merge handling. Confirm the transition of a clean file and one with adopter edits; only genuine text collisions require normal resolution. The plan Security Review covers the first install, guide and lockfile transition, and the scientific error check and positive control described above.

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the Gemini-revised decision batches:

> I accept all ten proposals as revised.

Scribed by Codex.
