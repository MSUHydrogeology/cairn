# Ship Code Map and the Consumer together as Architecture

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Decision summary

Ship Code Map and the Consumer together in v0.11.1 through the optional `architecture-review` module. Give Cairn and adopters the same commands to find reuse opportunities, identify obsolete work and check proposed removals. Installing the module authorizes no removals.

Proposed paths:
- `dev/tools/architecture.py`
- `dev/tools/_architecture/`
- `templates/modules/team-gated/architecture.py`
- `templates/modules/team-gated/_architecture/`
- `templates/modules/team-gated/consumer.md`

## Context

[Step 22](../plans/archive/2026-12-12-code-map-package.md) kept the Code Map name when it was the architecture module's only executable. The [Consumer](../modules/consumer.md) already prunes tests, rules and development records. Its [checker](../tools/consumer.py) compares committed changes with the removal record. The [first adopter pass](../measurement/consumer.md) needed a manual comparison. The Maintainer now wants to ship the Consumer and have it examine obsolete machinery and prose as well.

The distinction matters. Commit `4602d9f03` removed both direct calls to `_vendor_path_parts`. At `67f612c44` I found its definition in the [skill-copy code](../tools/_session/skill_copies.py), its shipped twin and a historical plan. Session also exposes names dynamically. This merits investigation before anyone cuts it.

## Proposal

**One entry point.** Run these commands with the project's trusted Python.

```text
python -I dev/tools/architecture.py map --planned PLAN.md
python -I dev/tools/architecture.py consumer discover --root PATH
python -I dev/tools/architecture.py consumer check --base START --head CANDIDATE --evidence FILE
```

Move the existing implementations into sibling packages `code_map/` and `consumer/` under `dev/tools/_architecture/`. Keep `dev/tools/architecture.py` small. Reuse tool startup, installed worker loading and the bounded Git reader. Keep all map modes, JSON results, limits, cache location, isolation and diagnostics. Replace the old command paths in live callers and publish the migration. Retire superseded, unedited installations through the upgrader. Preserve local changes and report conflicts.

**Find work that has lost its purpose.** Discovery reads Code Map facts and reports candidates with locations, reasons and gaps. Start with private definitions with no apparent use. Collect exact references during Code Map's existing Python parse where needed. Word similarity cannot identify callers. Compare the existing [unused-definition check](../../tests/quality_gate.py) before writing another scan. Report unsupported languages and incomplete scans explicitly. Preserve existing optional non-Python outlines. Consumer discovery must work without the test graph or Meter. The [v0.12 strategy](../strategy/2026-12-14-codex-shared-source-analysis.md) covers shared language readers separately.

The agent follows recent replacements back to older helpers, options, tests and instructions, including items kept on earlier passes. Ask what would break, for whom, if the whole responsibility disappeared. Check public entry points, external users, registration by name and rare recovery paths. Reconsider instructions written around earlier agents' limitations using the existing paired rule trial where useful. A test can demonstrate behavior while the original need has disappeared.

Keep discovery read-only. Send proposed software retirements and rule changes to the Maintainer with evidence, affected users and a way to restore them. Preserve the age limits, independent review, safeguards and existing authority for routine cuts. No automatic deletion, new feature recommendations or removal quota.

**One checker for every project.** Keep the four [closeout checks](../modules/consumer.md#6-close-out). The command handles surviving references and removal accounting. The independent reviewer verifies scope, evidence, preserved behavior and fault comparisons. Separate project inputs from those shared checks. Use the starting revision's test roots, protected files, settings and project rules. Match before and after test inventories by host, settings, revision, source path and test identity. Preserve individual parameter cases. Use the project's own collection method. Require direct comparison for references or inventories the tool cannot interpret and identify exactly what remains unverified. Never count missing evidence as a pass.

Protect the launcher, checker package, procedure and applicable project controls against changes during a pass. Preserve Cairn's security manifest and tier checks. A candidate cannot opt out by deleting a marker or changing its configuration. Replace mandatory graph commands in the portable guide with the evidence they supply. Keep Cairn's own graph and protected checks in its local verification instructions. Use project-owned records and rules only. Ship an empty record format in the guide.

**Install together.** Ship `templates/modules/team-gated/architecture.py` and `templates/modules/team-gated/_architecture/` byte for byte with Cairn's copies. Install `templates/modules/team-gated/consumer.md` beside the architecture guide. Reuse the [link checker's](../tools/link_check.py) Markdown link and anchor handling. Install the shared parsing functions once when either module needs them. Architecture must work without selecting `doc-drift-prevention`. Keep module selection, the existing assessment and adopter records intact. Move the [layout check](../../tests/check_cairn.py) from its local Consumer exception to installed ownership.

## Rationale

Architecture can now ask both where to reuse work and what still earns its place. One checker keeps fixes available to all projects. Heavy review covers installer ownership, tool loading and preservation of protected checks.

## Alternatives considered

Keeping separate tools leaves adopters with manual checks. Shipping today's checker unchanged assumes Cairn's test layout. Waiting for v0.12 delays useful work that Code Map already supports.

## Documentation / doctrine surface

Update the installed architecture and Consumer guides, [human guide](../../docs/code-map.md), planning and review examples, [Sweep F](../release/RELEASE_PROCESS.md#123-sweep-f-redundancy-and-consolidation), installer inventory, upgrade guidance and changelog. Keep project instructions in their governing files and design history in `dev/`. No change to framework anchors, test selection or release requirements.

## Evidence / verification plan

- Verify a fresh Architecture-only install, an upgrade from the released layout, both modules together and an install without Architecture. Exercise discovery and checking from the installed tool. Check edited files survive upgrade.
- Use a disposable project with an unused helper, a registered callback and a test outside `tests/`. Demonstrate the lead, the limits of that lead, an accounted cut and refusal of an unrecorded cut or changed protection. Keep live Consumer trials in v0.12.
- Run affected existing graph checks for Code Map, the Consumer and installation. Preserve worker isolation and cache reuse. Update public Promises and narrow Guards with moved owners. Verify shipped copies and prose.

## Signals the change is wrong

An adopter needs another optional module to run the Consumer, a missing reader makes code look unused, a protected cut passes, an upgrade loses project edits, or a map command changes its results beyond the documented invocation change.

## Review -- Codex (independent Proposal Reviewer) -- 2026-12-14

**Tier**: usual

The proposal would give adopters a reusable way to find obsolete work and account for cuts, while keeping the decision to remove it with people. I read the proposal, Consumer procedure and checker, Code Map reader loading, installer mappings, and protected-surface rules. I did not run an installed project or tests; implementation evidence remains to be produced.

1. **Define the portable protection baseline.** The proposal says to use the starting revision's protected files, settings and project rules, and that a candidate cannot opt out by changing configuration. It does not say how a project declares these controls, how the reviewer establishes that the declaration is complete, or what happens when a project has no machine-readable declaration. The current checker hard-codes the Consumer, security manifest and tier (`dev/tools/consumer.py`, `_PROTECTED` and `check`); the adopter procedure instead requires the reviewer to check security tests, markers and selection settings directly (`dev/modules/consumer.md`, “On an adopter”). Without a defined baseline, a portable check could report success while missing a project-specific security selector. Specify the baseline's source and independent confirmation, and require explicit unverified results and direct comparison where controls cannot be identified or interpreted.

2. **Specify the reader dependency for standalone discovery.** Code Map loads optional non-Python readers from `_test_graph` and reports their absence (`dev/tools/_code_map/analysis.py`, `_reader_languages` and `outline_entries`). The proposal requires discovery without the test graph, preservation of optional outlines, and an Architecture-only install, but does not say whether those readers ship with Architecture or remain optional. State the intended install and behavior for both cases, including incomplete-scan reporting and a check without the graph. Otherwise an Architecture-only project may lose outlines or mistake absent facts for evidence of non-use.

**Foundations**

1. **Should this happen as framed?** A shared entry point and portable checks address the documented manual adopter comparison, provided the baseline and scan limits are explicit.
2. **How does it fit the project?** It builds on Code Map, the Consumer and installer ownership; it changes their paths and the adopter procedure.
3. **Best alternative.** Keep the tools separate and retain direct adopter comparisons until a portable checker has an agreed baseline.
4. **What would show it wrong?** A representative install cannot preserve controls or reliably disclose incomplete evidence without importing project-specific machinery.

**Does any rule weaken or disappear?** The proposal intends to preserve safeguards, but the portable replacement for mandatory graph commands needs the baseline and fallback above before its effect can be judged.
