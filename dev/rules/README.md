# Cairn developer rules

<!-- promises: Indexes Cairn developer rules and gives project-specific rules a place in the project-rule-index slot. -->

Put brief rules for every turn in the `project-conventions` slot in `AGENTS.md`.
Put run rules in the `project-run-rules` slot in `OPERATOR.md`. They add limits
to `AGENTS.md` and `OPERATOR.md` and never relax either. Put longer development
rules in this folder and list them in the `project-rule-index` slot below.

Developers read `AGENTS.md`, `dev/agent_collaboration.md`, and the applicable
rules below. No rule grants authority where required guidance or evidence is
missing.

## Contents

- [Testing](testing.md): promises, test ownership and how to check a change.

<!-- cairn:slot project-rule-index -->
- [Certifying runs](certifying-runs.md): run authorization and evidence.
- [Protected surfaces](protected-surfaces.md): checks for protected files and tools.
- [Conventions](conventions.md): dependencies, naming, placement, and code style.
- [Working agreements](working-agreements.md): decisions, reviews, and tests.
- [Development environments](development-environment.md): explicit macOS and
  Windows VM interpreter paths and the Windows SSH entry point.
- [Custom session routines](custom_session_routines.md): session-end rules.
- [Agent observations](agent_observations.md): what agents observed in sessions;
  evidence for a rule or a fix, not rules.
- [Planning board](planning-board.md): roadmap edits and Maintainer direction.
<!-- cairn:end project-rule-index -->
