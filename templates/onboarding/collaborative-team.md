<!-- Cairn onboarding task list: collaborative-team preset. -->

# Onboarding tasks -- collaborative-team

<!-- promises: Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board. Leaves no seed marker and no preset note in the adopter's installed task list. -->

This file ships **one kind of content**: `[seed; id: <name>]`
lines, the day-one PLANNING entries. The scaffold inlines them into
`dev/PLANNING.md`'s `onboarding-tasks` slot at install time, and
nothing reads this file afterward.

The `collaborative-team` preset assumes a richer shape than
solo-greenfield: 2-4 humans + 1-2 agent types on a greenfield or
near-greenfield codebase. The tasks are calibrated for that scale
-- team coordination matters from day one; the second agent type
is part of the expected baseline, not a future upgrade; a team
this size has the standing capacity to notice and file fold-back
candidates upstream early, rather than letting the practice lapse.

## Tasks

* [seed; id: write-style-guide]
  Agree on the conventions together and record them. Write a human style guide in the descriptive docs and a short,
  actionable agent version in project-owned rules, routed from `RULES.md`
  (or in `AGENTS.md` project conventions if no router exists). Add a note to
  keep them aligned; optional preferences may drift. Binding rules and higher
  security, dependency and license duties govern decisions. Report conflicts
  and propose correction. If `modules/documentation-plan.md` exists relative
  to this board, see its Style guide section and use the installed documentation
  plan to choose the human guide's home.

* [seed; id: try-session-start-skill]
  Try the `session-start` skill (`/session-start`): run
  `python dev/tools/session.py session-start` to orient at the top of a
  session. The lifecycle routines are now invokable skills installed under
  `.agents/skills/`; the canonical doctrine is `docs/methodology/session-routines.md`.

* [seed; id: read-lifecycle-doctrine]
  Read `docs/methodology/lifecycle.md` together as a team -- the
  proposal -> review -> decision -> archive shape is the load-
  bearing convention every later coordination behavior assumes.

<!-- cairn:if agent_team in concurrent-multi-type,concurrent-single-type -->
* [seed; id: read-coordination-doctrine]
  Read `docs/methodology/coordination.md`. The work-intent mechanism is
  what prevents collision between concurrent agents in the same
  tree; multi-agent teams need this from day one, not as a
  later upgrade.

* [seed; id: install-work-intent-hooks]
  Install the work-intent git hooks, or record that you are skipping
  them. This preset is concurrent, so the scaffold *recommended* the
  hooks at install time but does **not** install them for you (it
  never mutates `.git/hooks`). Run `python dev/tools/intent.py
  install-hook` + `install-precommit`, then `hooks-status` to confirm.
  Without them, `dev/intents.jsonl` stays empty and the coordination
  signal never fires. To opt out (now or later), re-run either command
  with `--uninstall`; note the choice here so the team's preference is
  on the record.
<!-- cairn:endif -->

<!-- cairn:if agent_team in concurrent-multi-type -->
* [seed; id: read-dual-review-module]
  Read `dev/modules/dual-review.md`. The collaborative-team
  preset installs the dual-review module by default; it carries
  the guidance for staffing a read the Maintainer calls from a
  different agent type, which this team can now staff.
<!-- cairn:endif -->

* [seed; id: walk-dev-tour]
  Walk the `dev/`-tree tour at `dev/modules/onboarding/dev-tour.md`
  together. It carries one paragraph per `dev/` subdirectory plus a
  worked example showing one change through the full lifecycle.
  Reflections are gitignored by default; track them only if agents hand
  work to each other through them.

<!-- cairn:if agent_team in concurrent-multi-type -->
* [seed; id: agent-team-onboarding]
  Walk `dev/modules/onboarding/agent-team-onboarding.md` to align on capability
  tiers + the `Co-Authored-By:` trailer convention for each
  agent in the roster. Multi-agent is this preset's defining
  shape; the agent-team-onboarding doc carries the
  baseline configuration the team uses.
<!-- cairn:endif -->

* [seed; id: fill-team-roster-day-one]
  Convene the team + agents in your first session and fill the
  `team-roster` slot in `dev/agent_collaboration.md`. The
  roster records who is who, so every review names its
  reviewer and a read the Maintainer calls from a different
  agent type can be staffed; a team without an explicit roster
  has reviews no one can attribute, which the
  collaborative-team profile is sized past.
  When you add another agent type, record it in the roster slot and walk
  the agent-team tour in `dev/modules/onboarding/`.

* [seed; id: walk-foldback-protocol]
  The fold-back practice: when the team improves the method
  itself, not just this project, that improvement belongs
  upstream. Notice it, then draft a Cairn issue using
  `dev/upstream/foldback.md`; the team-handoff owner coordinates with the
  team and follows its duplicate-check and publication protocol.

<!-- cairn:if complexity in moderate,complex -->
* [seed; id: fill-model-selection-mapping]
  **Waiting on Maintainer**: fill the model mapping
  If `dev/.cairn/model-selection-mapping.yml` exists, ask the Maintainer which model
  family fills each tier (high, medium, low). Record one row per assigned family using
  the existing schema, naming the family and never a version; add rows for additional
  families assigned to a tier, and record the Maintainer assignment and date. This is an
  assignment, not a benchmark claim. Run `python dev/tools/check_model_selection.py` when
  filling the mapping; it checks shape and placeholders, not the assignment. Delete the
  Waiting line when it passes.
<!-- cairn:endif -->
