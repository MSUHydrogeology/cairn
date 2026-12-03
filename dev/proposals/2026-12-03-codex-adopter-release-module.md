# Offer release guidance to projects that publish software

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md

## Decision summary

Offer software publishers a release guide and starter keep list that cover archive contents, third-party notices and citation metadata. [Scope for decision](#scope-for-decision)

## Context

The roadmap links issues #82 and #83. The grown-project strategy records release guidance in LHM and modflow_tools. Cairn’s own ZIP plan already demonstrates a keep list and a release boundary that leaves the development tree out. [v0.10 roadmap](../PLANNING.md#v010)

[Adopter release requirements](../strategy/archive/2026-11-16-claude-guidance-for-grown-projects.md), [Cairn release ZIP plan](../plans/archive/2026-11-26-release-zip.md).

## Proposal

Provide short release guidance and a project-owned starter keep list through the existing module machinery. Offer it when a local version tag or released changelog entry shows recurring release work and no release rule is already present. On acceptance, help the project spell out what readers receive, how to verify the archive, and when to review open plans and easy leftovers. Keep signing, pushing and publication with the Maintainer. Reuse the own-repo ZIP pattern and installed link and manifest checks where applicable. Keep the first module useful without shipping a publisher or GitHub integration.

## Rationale

A project can make a reproducible release with its own content and rules while keeping developer materials and private evidence out.

## Alternatives considered

Copy Cairn’s entire ceremony or prescribe only a generic checklist. The existing keep list makes a smaller module actionable without Cairn-specific signing and pinning.

## Documentation / doctrine surface

Add a shipped optional module and install mapping, a project-owned keep-list starter and guidance in the existing offer home. The plan records exact proposed paths and ownership. Security Review covers the installation and archive boundary.

## Evidence / verification plan

Use an adopter tree with its own release rule and one without. Verify a new offer occurs only for the appropriate tree, installed guidance and starter are usable, existing choices remain untouched and a proposed archive omitting unrelated development files retains the intended release inputs.

## Signals the change is wrong

A project unexpectedly receives a publishing action, loses its current release rule, or ships files outside its stated keep list.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal aims to make a project's release contents explicit without taking publication authority from its Maintainer. I read the proposal at `55cec6b22`, the grown-project strategy, the existing module-offer instructions, the Cairn ZIP builder and keep list. I ran no tests and did not inspect either adopter's current release rule. The plan must establish the archive boundary and its checks.

**Finding:** Specify how the offer distinguishes a release version from another Git tag and detects an existing release rule. The proposal treats a local version tag or released changelog entry as evidence, but gives no recognition or uncertainty rule; the current offer at `templates/skills/session-start/SKILL.md:85` uses a bounded, explicit trigger and stays quiet when it lacks one. Without a defined check, a project with an unrelated tag or a release procedure outside the assumed file could receive an inappropriate offer. Define conservative recognized evidence, where the agent looks for existing rules, and what happens when either is ambiguous; exercise an unrelated tag and an existing rule outside the new module's destination.

**Foundations**:

1. **Should this happen as framed?** Yes, with a bounded trigger and project-owned release choices.
2. **How does it fit the project?** It extends the installed optional-module and offer routes; Cairn's own builder reads a keep list from the tagged tree, but its format and assumptions need not fit every adopter.
3. **Best alternative.** Provide a standalone checklist without an offer or starter list; it is simpler but leaves each project to discover and translate the guidance.
4. **What would show it wrong.** An unsolicited publishing action, overwritten release rule, archive outside its approved list, or repeated unsuitable offers would defeat the proposal.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. Recognize a reachable local release tag in the project’s stated version pattern, defaulting to a stable three-part version with optional leading `v`, or a dated released-version heading in the project’s changelog. An unrelated or ambiguous tag is not evidence. Read the existing module inventory, project entry rules, and explicitly linked or conventional local release guides before offering. If a rule is already present or the bounded check cannot tell, stay quiet. Verify an unrelated tag, a release rule in a different documented home, and a clear candidate. The offer makes no changes until the adopter accepts.

## Second-opinion review -- Claude Opus 5.5 (Reviewer) -- 2026-12-03

**Verdict**: REVISE. The Maintainer asked for this second pass on 2026-12-03 ("They have one review, but I want your second opinion").

**Elapsed**: about 4 minutes of a 45-minute pass over ten proposals. **Tokens**: unknown.

**Coverage**: I read the proposal, the first review and the Response at `f5d4a42e7`, and confirmed that LHM has a releases rule file and modflow_tools a release plan reconciliation rule file in their own rules folders (file existence only; I did not read them). Not checked: Cairn's ZIP builder; no tests run.

1. **It is not grounded in the two adopters' own release rules.** Its sources are an archived Cairn strategy note and Cairn's own ZIP plan, which carries Cairn-specific steps. Both adopters already wrote release rules. The adoption-levels note's harvesting rule is to generalize only what two adopters converged on. Satisfier: the plan compares the two adopters' rules first and the module ships only the steps both use.
2. **It does not say whether code ships.** "Reuse the own-repo ZIP pattern and installed link and manifest checks" could mean guidance only or an archive builder. Heavy fits shipped code that builds an archive; guidance plus a starter keep list fits standard. Satisfier: state which, and let the tier follow.
3. **The Response's trigger rules are not in the Proposal** (commit `bc1ea761a`). Satisfier: fold them in.

**Foundations**: Should this happen as framed? Yes, smaller. Best alternative: the first review's standalone checklist. What would show it wrong: the module asks an adopter to adopt Cairn's own release ceremony.

## Revised proposal

This section is the scope for the next decision.

- Compare the established release rules of LHM and modflow_tools before selecting module content. Generalize only shared practices. Use Cairn’s existing keep-list exercise as a worked example. Ship guidance and a keep-list starter through the existing module route. Adopters keep their existing archive and publishing tools.
- Recognize a reachable local release tag that matches the project’s stated version pattern, or a stable three-part version with an optional lowercase `v` by default, or a dated released-version heading in its changelog. Check the module inventory, governing project rules and clearly linked or conventional release guides. Offer only when the evidence is clear and the project lacks a procedure. Let the adopter decide before adding anything.
- The guide covers the chosen release contents, a repeatable check of the archive, review of easy closeout items, and the Maintainer’s publication steps. Test a clear release project, an unrelated tag and a project that already has a release rule in another documented home. Confirm the module never writes over an existing project-owned list. Recommend standard at Decision if the guide and starter use existing installation routes without new execution or protected behavior; retain the current proposed heavy tier until that Decision.

## Third-opinion review -- Antigravity (Reviewer) -- 2026-12-03

**Verdict**: REVISE (missing `#83` disposition and protected-surfaces / tier reconciliation). Grounding the module in the intersection of LHM's and `modflow_tools`'s release rules and keeping publishing tools with the adopter is a clear improvement, but one roadmap requirement is still unaccounted for.

**Coverage**: Read the revised proposal at `e24c2798d`, `dev/PLANNING.md`, `dev/strategy/archive/2026-11-16-claude-guidance-for-grown-projects.md:36`, `dev/rules/protected-surfaces.md:7-25`, `dev/tools/board.py:431-433`, `dev/tools/board.py:480-482`, `dev/agent_collaboration.md:284`, and `install/_scaffold/config.py:5-6`. No tests run.

1. **Silent omission of `#83` (third-party notices and attribution).** Both `dev/PLANNING.md` and `## Context` cite `#82` and `#83`, and `dev/strategy/archive/2026-11-16-claude-guidance-for-grown-projects.md:36` lists third-party notices and citation metadata among what those issues requested. Neither `## Proposal` nor `## Revised proposal` mentions third-party notices or citation metadata, while `**Scope delta**` still says `preserved`. Satisfier: either include third-party notices and citation checks (if both adopters converge on them) in the comparison scope, or declare an explicit `**Scope delta**` deferring `#83` so the Maintainer decides knowingly.
2. **Tier and protected-surfaces check (`_MODULE_MAPPINGS` + trigger read boundary).** The revised proposal suggests lowering to `standard` at Decision if no execution code ships, while keeping `heavy` until Decision. Note that adding a shipped module edits `_MODULE_MAPPINGS` in `install/_scaffold/config.py` (named as a trust anchor at `install/_scaffold/config.py:5-6` and a high-risk surface in `dev/rules/protected-surfaces.md:9-15`) and adds a local tag/changelog read trigger at session start. Satisfier: add `dev/rules/protected-surfaces.md` to `**Rules that apply**`, keep local tag/changelog reads bounded and symlink-safe, and note the `dev/tools/board.py:431-433` conflict if the Maintainer keeps `heavy`.

**Foundations**: 1. Should this happen as framed? Yes once `#83` is explicitly in or explicitly deferred. 2. How does it fit? Harvests proven adopter release habits without shipping a publisher. 3. Best alternative: ship the guidance + starter keep list as a manual opt-in module first, then add the tag/changelog trigger once the offer pattern matures. 4. What would show it wrong: an adopter archive leaking `dev/` or missing third-party notices, or an agent tagging/pushing without a Maintainer order.

**Functional prose**: Must preserve the Maintainer-only rule for signing, tagging, pushing, and publication.

## Scope for decision

The [revised proposal](#revised-proposal) applies with these refinements.

The revised scope includes checking third-party notices, attribution and citation metadata in the two adopters’ existing release practices and carrying useful shared guidance into the module. Explicitly address both #82 and #83 in the plan closeout. Keep the offer’s local tag and changelog reads bounded, read-only and limited to verified regular paths. Reuse the existing offer and install machinery, with a plan Security Review for the module mapping and the local detection boundary. Keep all signing, tagging, pushing and publication in the Maintainer’s hands. A comparison may distinguish shared essentials from project-specific ceremony.

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the Gemini-revised decision batches:

> I accept all ten proposals as revised.

Scribed by Codex.
