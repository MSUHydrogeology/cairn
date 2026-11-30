# Cairn developer rules

<!-- promises: Indexes Cairn developer rules and explains that an adopter-owned RULES.md adds local rules. -->

This is Cairn's own developer rule index. Adopters receive their own starter
index and write their own project rules; an adopter's root `RULES.md` adds
local limits to the universal instructions and never relaxes `AGENTS.md`.

Developers read `AGENTS.md`, `dev/agent_collaboration.md`, and the applicable
rules below. No rule grants authority where required guidance or evidence is
missing.

## What does NOT live here

* **Descriptive software docs** — style explanations, library pitfalls and
  architecture belong in `docs/`.
* **Coordination / lifecycle process** — the proposal/plan lifecycle, review
  tiers and work-intents stay in `dev/agent_collaboration.md`.
* **General agent doctrine.** A rule that generalizes beyond this project is a
  Cairn fold-back candidate (a Cairn issue), not a project rule.

Keep Maintainer direction in its operative record, never only in an agent's
memory.

## Contents

- [Certifying runs](certifying-runs.md): run authorization and evidence.
- [Protected surfaces](protected-surfaces.md): checks for protected files and tools.
- [Conventions](conventions.md): dependencies, naming, placement, and code style.
- [Testing](testing.md): promises, test ownership and how to check a change.
- [Working agreements](working-agreements.md): decisions, reviews, and tests.
- [Development environments](development-environment.md): explicit macOS and
  Windows VM interpreter paths and the Windows SSH entry point.
- [Custom session routines](custom_session_routines.md): session-end rules.
- [Planning board](planning-board.md): roadmap edits and Maintainer direction.
