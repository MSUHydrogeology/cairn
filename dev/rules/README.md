# Cairn developer rules

<!-- promises: Indexes Cairn developer rules and explains that an adopter-owned RULES.md adds local rules. -->

This is Cairn's own developer rule index. Adopters receive their own starter
index and write their own project rules. An adopter's root `RULES.md` adds
local limits to the universal instructions.

## What lives here

Developers read `AGENTS.md`, `dev/agent_collaboration.md`, and the applicable
rules below.

Project `RULES.md` remains adopter-owned and grants no authority where
required instructions or evidence are missing.

* **Developer procedure** — implementation, review, testing, and lifecycle detail.

## Optional run rules

Project-owned run rules add limits and never relax `AGENTS.md`. They do not
grant authority when required development guidance is absent.

## What does NOT live here

* **Descriptive software docs** — style explanations, library pitfalls and
  architecture belong in `docs/` per your documentation plan. A short,
  actionable agent style extract may live here and be indexed from `RULES.md`.
* **Coordination / lifecycle process** — the proposal/plan lifecycle,
  review tiers, work-intents. That stays in `dev/agent_collaboration.md`
  and other top-level `dev/` coordination docs.
* **General (non-project) agent doctrine.** If a rule generalizes beyond
  this project it is a Cairn fold-back candidate (filed as a Cairn
  issue), not a project rule — it belongs *up*
  in Cairn methodology, not here.

## How files arrive and leave

Session orientation follows the role routes in `AGENTS.md` and
`dev/agent_collaboration.md`. Keep Maintainer direction in its operative
record, never only in an agent's memory.

## Contents

- [Certifying runs](certifying-runs.md): run authorization and evidence.
- [Protected surfaces](protected-surfaces.md): checks for protected files and tools.
- [Conventions](conventions.md): dependencies, naming, placement, and code style.
- [Testing](testing.md): promises and test ownership and how to check a change.
- [Working agreements](working-agreements.md): decisions, reviews, and tests.
- [Development environments](development-environment.md): explicit macOS and
  Windows VM interpreter paths and the Windows SSH entry point.
- [Custom session routines](custom_session_routines.md): session-end rules.
- [Planning board](planning-board.md): roadmap edits and Maintainer direction.
