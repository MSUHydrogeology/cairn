<!-- Cairn onboarding task list: solo-greenfield preset. -->

# Onboarding tasks -- solo-greenfield

<!-- promises: Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board. Leaves no seed marker and no preset note in the adopter's installed task list. -->

This file ships **one kind of content**: `[seed; id: <name>]` lines, the day-one PLANNING entries. The scaffold inlines them into `dev/PLANNING.md`'s `onboarding-tasks` slot at install time, and nothing reads this file afterward.

The `solo-greenfield` preset assumes the lightest shape: one human Maintainer + one AI agent on a new or near-new codebase. The tasks are calibrated for that scale -- no team negotiation, no multi-agent coordination, no legacy-tree pre-pass.

## Tasks

* [seed; id: write-style-guide]
  Set conventions as the first code is written. Write a human style guide in the descriptive docs and a short,
  actionable agent version. Put rules that apply every turn in the
  `project-conventions` slot of `AGENTS.md` and list longer rule files in
  `dev/rules/README.md`. Add a note to keep the two guides aligned.
  Optional preferences may drift. Binding rules and higher
  security, dependency and license duties govern decisions. Report conflicts
  and propose correction. If `modules/documentation-plan.md` exists relative
  to this board, see its Style guide section and use the installed documentation
  plan to choose the human guide's home.

* [seed; id: try-session-start-skill]
  Try the `session-start` skill (`/session-start`): run
  `python dev/tools/session.py session-start` to orient at the top of a
  session. The lifecycle routines are now invokable skills installed under
  `.agents/skills/`; the canonical doctrine is Cairn’s published session-routines method.

* [seed; id: read-lifecycle-doctrine]
  Read **Development lifecycle** in `dev/agent_collaboration.md` to see
  when the project needs a proposal and when it can go straight to work.

* [seed; id: skim-coordination-doctrine]
  Skim **Coordination** in `dev/agent_collaboration.md`. You can defer
  the deeper read until you need to coordinate work. When you add a
  second agent type, walk
  `dev/modules/onboarding/agent-team-onboarding.md`.

* [seed; id: walk-dev-tour]
  Walk the `dev/`-tree tour at `dev/modules/onboarding/dev-tour.md`.
  Its worked example shows how to fix a trivial typo directly.

* [seed; id: open-first-proposal]
  When the project needs a change that calls for a proposal, use
  `dev/proposals/_template.md`. Follow **Development lifecycle** in
  `dev/agent_collaboration.md` through review and decision.

* [seed; id: walk-foldback-protocol]
  The fold-back practice: when you improve the method itself, not
  just your project, that improvement belongs upstream. This is
  your introduction to the installed fold-back template and publication
  protocol (`dev/upstream/foldback.md`); follow it when preparing an upstream
  Cairn issue or PR.
