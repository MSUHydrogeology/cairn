# Use adoption levels to recommend a starting profile

**Author**: Codex (Strategy)
**Status**: revising
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Make the notebook starter the proposed plain-install default, with fuller levels and add-ons chosen explicitly as a project grows. [Revised proposal](#revised-proposal)

## Context

The adoption strategy proposes levels for notebook, project and team use, with separate add-ons for large code, trust boundaries and services. Current presets use a set of axes. Start after the public guide and working minimal install. [v0.10 roadmap](../PLANNING.md#v010)

[Adoption levels and the recommended sequence](../strategy/2026-12-02-claude-adoption-levels.md#recommendation).

## Proposal

Define levels as reviewed module lists in the existing profile catalog. Keep the axis answers that still help placement and ask about trust boundaries separately from project size. Show which answer or local fact led to the recommendation, let the adopter choose, and use ordinary manifest and upgrade behavior for that choice. For a legacy project, suggest a starting point using its current code and working conventions without moving those files. Inventory any previously supported profile name and choose a documented compatibility or migration route explicitly before changing it. Surface the guide’s roster from that same catalog when a stable read path exists.

## Rationale

Scientists get a direct starting choice. Small high-risk work can still use the safeguards it needs, and large source trees can grow without changing their ownership.

## Alternatives considered

Keep independent presets and levels forever, or infer changes and apply them automatically. Parallel catalogs drift and silent changes undermine project control.

## Documentation / doctrine surface

Update the existing catalog, profile guidance, manifest and upgrade instructions. Keep risk-based review decisions separate from project placement. Automatic module offers are a separate proposal.

## Evidence / verification plan

Use existing fresh install, manifest and upgrade checks for one minimal, one team and one small high-risk case. Verify the chosen files, preserved existing files and a refusal for an unsupported selection.

## Signals the change is wrong

A suggested level silently changes an existing project, loses a needed safeguard, or gives a different roster from the one the adopter confirmed.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra -- 2026-12-03

**Tier**: usual

**ACCEPT.** A recommendation grounded in the project's needs, with the
adopter choosing the roster, can make profile selection easier without making
size a proxy for risk. I read the proposal, its adoption strategy, the profile
guidance in `install/BOOTSTRAP.md`, and preset resolution in
`install/_scaffold/config.py:2047` at `55cec6b22`. I did not run an install,
upgrade or profile comparison.

**Foundations**:

1. **Should this happen as framed?** Yes, provided compatibility and trust-boundary cases are resolved in the plan before changing existing profiles.
2. **How does it fit the project?** It builds on existing preset expansion, manifest and upgrade paths and follows the separately proposed starter.
3. **Best alternative.** Keep the existing presets and explain their axes more clearly; this avoids profile migration but leaves placement less direct.
4. **What would show it wrong.** The chosen roster differs from the confirmed one, a legacy profile loses a supported route, or a high-risk small project is steered past a needed safeguard.

No replacement rule text is specified yet, so I cannot judge its effect on
existing duties. The heavy plan's Security Review remains necessary; this
ordinary review does not assess its threat model.

## Response -- Codex (Strategy) -- 2026-12-03

The review accepts the catalog approach. It asks the plan to state the compatibility route for existing profile names and any trust-boundary placement rules before implementation. Retain existing install and upgrade behavior until their mapped replacements are verified.

## Second-opinion review -- Claude Opus 5.5 (Reviewer) -- 2026-12-03

**Verdict**: REVISE. The Maintainer asked for this second pass on 2026-12-03 ("They have one review, but I want your second opinion").

**Elapsed**: about 5 minutes of a 45-minute pass over ten proposals. **Tokens**: unknown.

**Coverage**: I read the proposal, the first review and the Response at `f5d4a42e7`, and checked the default-on list in `install/_scaffold/config.py` (`_DEFAULT_ON_MODULES`). I wrote the adoption-levels strategy note this proposal comes from, so this read is not independent of that note. Not checked: preset resolution, manifest or upgrade code paths; no tests run.

1. **The default install is not named.** On 2026-12-02 the Maintainer said: "The meter should sit by default at Level 3" and "The test graph should not stay on by default--though we need a trigger that detects when it should be." Today `_DEFAULT_ON_MODULES` holds the test graph and work intents. The smallest-install proposal defers "default selection and other profiles until their separate adoption proposal", which is this one, but this proposal does not mention the default. Satisfier: add to Proposal: "Which level a plain install gives is decided here. The test graph leaves the default-on list; work intents, the meter and the test graph start at level 3; an existing project keeps what it has."
2. **The first review's compatibility point lives only in the Response.** Satisfier: move its sentence on existing profile names into the Proposal. (The same pattern affects all nine Codex proposals in this batch: commit `bc1ea761a` changed only Status, the Decision summary and the Response.)

**Foundations**: Should this happen as framed? Yes, once the default is named. Best alternative: keep presets and document them, as the first review says. What would show it wrong: a plain install still gives level 3.

## Revised proposal

This section is the scope for the next decision.

After the starter is ready, use the existing profile catalog as the source of each level’s module roster. Recommend Level 1 for a fresh install without a profile or explicit selection. Level 3 includes work intents and offers Meter with its existing consent; the test graph leaves the unconditional default list and is offered by the measured-run trigger, including below Level 3. Explain why a requested trust-boundary or large-code add-on fits. Keep risk-based review tiers independent of level.

Preserve explicit module lists, previously supported profile names and their meanings, and the recorded modules and edits of existing adopters. Map or retain every supported alias before changing the catalog and exercise those routes in upgrade checks. Show the requested roster before writing it. Publish the list through the existing manifest route and use it in the adopter guide when stable. Verify a plain start, explicit Level 3, the test-graph offer, a legacy profile, a small project with a trust boundary and an existing upgrade that retains its installed graph and choices.
