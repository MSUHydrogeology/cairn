# Ship Code Map and the Consumer together as Architecture

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: proposal usual 53d8dbafe (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md)

## Decision summary

Ship Code Map and the Consumer together in v0.11.1 through the optional `architecture-review` module. Give Cairn and adopters the same commands to find reuse opportunities, identify obsolete work and check proposed removals. Installing the module authorizes no removals.

Proposed paths:
- `dev/tools/architecture.py`
- `dev/tools/_architecture/`
- `templates/modules/team-gated/architecture.py`
- `templates/modules/team-gated/_architecture/`
- `templates/modules/team-gated/consumer.md`

## Context

[Step 22](../../plans/archive/2026-12-12-code-map-package.md) kept the Code Map name when it was the architecture module's only executable. The [Consumer](../../modules/consumer.md) already prunes tests, rules and development records. Its checker (`git show v0.11.0:dev/tools/consumer.py`) compares committed changes with the removal record. The [first adopter pass](../../measurement/consumer.md) needed a manual comparison. The Maintainer now wants to ship the Consumer and have it examine obsolete machinery and prose as well.

The distinction matters. Commit `4602d9f03` removed both direct calls to `_vendor_path_parts`. At `67f612c44` I found its definition in the [skill-copy code](../../tools/_session/skill_copies.py), its shipped twin and a historical plan. Session also exposes names dynamically. This merits investigation before anyone cuts it.

## Proposal

**One entry point.** Run these commands with the project's trusted Python.

```text
python -I dev/tools/architecture.py map --planned PLAN.md
python -I dev/tools/architecture.py consumer discover --root PATH
python -I dev/tools/architecture.py consumer check --base START --head CANDIDATE --evidence FILE
```

Move the existing implementations into sibling packages `code_map/` and `consumer/` under `dev/tools/_architecture/`. Keep `dev/tools/architecture.py` small. Reuse tool startup, installed worker loading and the bounded Git reader. Keep all map modes, JSON results, limits, cache location, isolation and diagnostics. Replace the old command paths in live callers and publish the migration. Retire superseded, unedited installations through the upgrader. Preserve local changes and report conflicts.

**Find work that has lost its purpose.** Discovery reads Code Map facts and reports candidates with locations, reasons and gaps. Start with private definitions with no apparent use. Collect exact references during Code Map's existing Python parse where needed. Word similarity cannot identify callers. Compare the existing [unused-definition check](../../../tests/quality_gate.py) before writing another scan. Report unsupported languages and incomplete scans explicitly. In v0.11.1 Architecture alone ships the Python reader. When the graph is installed, Code Map can still use its readers for non-Python outlines. Consumer discovery uses Code Map alone and requires neither the graph nor Meter. An outline without reference data or an absent reader leaves those uses unknown. Name the affected files and languages and mark the result incomplete. Never label an item unused on that evidence. The [v0.12 strategy](../../strategy/2026-12-14-codex-shared-source-analysis.md) covers shared language readers separately.

The agent follows recent replacements back to older helpers, options, tests and instructions, including items kept on earlier passes. Ask what would break, for whom, if the whole responsibility disappeared. Check public entry points, external users, registration by name and rare recovery paths. Reconsider instructions written around earlier agents' limitations using the existing paired rule trial where useful. A test can demonstrate behavior while the original need has disappeared.

Keep discovery read-only. Send proposed software retirements and rule changes to the Maintainer with evidence, affected users and a way to restore them. Preserve the age limits, independent review, safeguards and existing authority for routine cuts. No automatic deletion, new feature recommendations or removal quota.

**One checker for every project.** Keep the four [closeout checks](../../modules/consumer.md#6-close-out). The command handles surviving references and removal accounting. The independent reviewer verifies scope, evidence, preserved behavior and fault comparisons. Separate project inputs from those shared checks. Before any cut the independent reviewer checks the starting commit's project rules, test sources and markers, collection settings and release commands against the proposed inventory of test roots and protected controls in the evidence. Include settings that select or skip tests. Where controls are implicit or unsupported, report the affected checks as unverified until the reviewer compares the two revisions directly. An unresolved gap stops closeout. No new permanent configuration is required. Match before and after test inventories by host, settings, revision, source path and test identity. Preserve individual parameter cases. Use the project's own collection method. Require direct comparison for references or inventories the tool cannot interpret and identify exactly what remains unverified. Never count missing evidence as a pass.

Protect the launcher, checker package, procedure and applicable project controls against changes during a pass. Preserve Cairn's security manifest and tier checks. A candidate cannot opt out by deleting a marker or changing its configuration. Replace mandatory graph commands in the portable guide with the evidence they supply. Keep Cairn's own graph and protected checks in its local verification instructions. Use project-owned records and rules only. Ship an empty record format in the guide.

**Install together.** Ship `templates/modules/team-gated/architecture.py` and `templates/modules/team-gated/_architecture/` byte for byte with Cairn's copies. Install `templates/modules/team-gated/consumer.md` beside the architecture guide. Reuse the link checker's (`git show b83e3a2f8:dev/tools/link_check.py`) Markdown link and anchor handling. Install the shared parsing functions once when either module needs them. Architecture must work without selecting `doc-drift-prevention`. Keep module selection, the existing assessment and adopter records intact. Move the [layout check](../../../tests/check_cairn.py) from its local Consumer exception to installed ownership.

## Rationale

Architecture can now ask both where to reuse work and what still earns its place. One checker keeps fixes available to all projects. Heavy review covers installer ownership, tool loading and preservation of protected checks.

## Alternatives considered

Keeping separate tools leaves adopters with manual checks. Shipping today's checker unchanged assumes Cairn's test layout. Waiting for v0.12 delays useful work that Code Map already supports.

## Documentation / doctrine surface

Update the installed architecture and Consumer guides, [human guide](../../../docs/code-map.md), planning and review examples, [Sweep F](../../release/RELEASE_PROCESS.md#123-sweep-f-redundancy-and-consolidation), installer inventory, upgrade guidance and changelog. Keep project instructions in their governing files and design history in `dev/`. No change to framework anchors, test selection or release requirements.

## Evidence / verification plan

- Verify a fresh Architecture-only install, an upgrade from the released layout, both modules together and an install without Architecture. With the graph absent, check Python discovery and an explicit gap for non-Python source. With the graph present, verify the same outline as before. Exercise the installed checker with an implicit protection and confirm it reports the gap. Check edited files survive upgrade.
- Use a disposable project with an unused helper, a registered callback and a test outside `tests/`. Demonstrate the lead, the limits of that lead, an accounted cut and refusal of an unrecorded cut or changed protection. Keep live Consumer trials in v0.12.
- Run affected existing graph checks for Code Map, the Consumer and installation. Preserve worker isolation and cache reuse. Update public Promises and narrow Guards with moved owners. Verify shipped copies and prose.

## Signals the change is wrong

An adopter needs another optional module to run the Consumer, a missing reader makes code look unused, a protected cut passes, an upgrade loses project edits, or a map command changes its results beyond the documented invocation change.

## Review outcomes

1. Taken. “One checker for every project” specifies how the independent reviewer establishes the starting controls and handles an incomplete inventory.
2. Taken. “Find work that has lost its purpose” and the installation checks distinguish available readers from missing evidence in both installations.

## Decision -- Maintainer -- 2026-12-14

**Tier**: heavy

**ACCEPTED.** The Maintainer wrote

> Okay! Go for it. I accept this under heavy tier
