# Cairn's project rules

The few rules that apply every turn when working on Cairn, and where the detail lives. Cairn adopts itself, so this is the project router that `dev/rules/README.md` describes. Keep it small.

Run rules add limits to `AGENTS.md`. Release exception: shipped `AGENTS.md` may cite `dev/`.

## Bright lines

- Run the fewest tests that show a change is right, once. Use the prose gates for prose and the test graph for Cairn certification. Only the Maintainer may authorize an exceptional `CAIRN_FULL_SUITE=1` run. Follow the independent release checks at their existing triggers.
- A push or remote handoff cleanup requires a matching recorded Maintainer order; follow `dev/agent_collaboration.md` > "Ordered remote actions". Only the Maintainer chooses targets, signs, re-anchors, merges, or tags.
- Code Cairn ships to adopters is standard-library-only.
- Never commit a credential, key, token or private data; if one is committed, stop and tell the Maintainer to revoke it; history keeps it.
- `AGENTS.md`, `CLAUDE.md` and `RULES.md` together stay at or under 2,000 words.

## Where to read more

| When you | Read |
|---|---|
| are asked for a certifying run | `dev/rules/certifying-runs.md` |
| edit an engine, a protected test, a manifest, the interpreter binding or the portable sweeps | `dev/rules/protected-surfaces.md` |
| write or change code, add an import, name a new file, or retry a failed step | `dev/rules/conventions.md` |
| record a testing promise or link a test to its owner | `dev/rules/testing.md` |
| decide, ask the Maintainer, brief an agent, edit the changelog, or run or cut tests | `dev/rules/working-agreements.md` |
| set up a machine to run Cairn's checks | `dev/rules/development-environment.md` |
| run goodnight | `dev/rules/custom_session_routines.md` |
| edit the roadmap (`dev/PLANNING.md`), or need the Maintainer's standing directions | `dev/rules/planning-board.md` |
