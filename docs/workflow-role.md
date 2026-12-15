# Cairn's role in the software-development workflow

<!-- promises: Explains where Cairn fits in scientific software development and which decisions stay with people. -->

Cairn gives you a way to direct an AI coding agent and check its work. The project keeps the decisions in Git. Local tools help the agent coordinate edits, run selected tests and report what it checked.

## What Cairn owns

Cairn governs the **deliberation** around a change — the recorded, reviewed decision-making *upstream* of the code:

* **The lifecycle.** Eligible trivial repairs go straight to implementation and any needed test. Other substantive changes start with a proposal whose Decision sets the light, standard or heavy tier. Light work records implementation and final verification on its accepted proposal; standard and heavy work keep plan triage and their required reviews and checks (see [`methodology/lifecycle.md`](methodology/lifecycle.md)). Cairn sets how each change is argued and reviewed, and keeps the trail.
* **Dual-Review.** One review at every stage (see [`methodology/dual-review.md`](methodology/dual-review.md)): who looks at a change before it lands: a fresh reviewer who did not write it, plus more distance whenever the Maintainer asks.
* **Coordination.** How a human maintainer and one or more AI agents share the tree without colliding (see [`methodology/coordination.md`](methodology/coordination.md)), the role roster ([`methodology/roles.md`](methodology/roles.md)), and the session routines ([`methodology/session-routines.md`](methodology/session-routines.md)).
* **Adaptation.** Which of the above scales up or down with the project's dimensions (see [`../install/dimensions/README.md`](../install/dimensions/README.md)).

## How Cairn works with your tools

* **Testing.** With the optional [test graph](testing.md#day-to-day), Cairn selects test files, starts the configured runners and saves their results. The project's tests define what counts as a pass. Without the graph, use the project's own test commands.
* **Building and releasing.** Your build and deployment tools still produce and publish the software. Cairn's record gives you the decision, supporting checks and known limits.
* **Working through chat.** Describe the result you want in your own words. The [quickstart](quickstart.md) gives you requests to try with your agent. See [further reading](further-reading.md) for testing and reproducibility resources.

## Where the seams meet

```
        Cairn (this repo)                     Your existing tooling
  ┌─────────────────────────────┐
  │ propose → review → decide    │
  │   (recorded deliberation)    │
  │            │                 │
  │            ▼                 │
  │ implement and check ─────────┼──▶  graph or agent starts test runner
  │   tests + docs + examples ───┼──▶  doc builder builds the docs
  │            │                 │
  │            ▼                 │
  │ record (CHANGELOG, archive) ─┼──▶  CI/CD builds, gates, deploys
  └─────────────────────────────┘
```

For example, a passing test can tell you the program converted discharge units correctly. You still decide whether the gauge records are suitable for evaluating the model. Ask the agent to record both the conversion check and your reasons for choosing those observations.

## See also

* [`getting-started.md`](getting-started.md) — a worked trace of one change moving through the lifecycle.
* [`further-reading.md`](further-reading.md) — the craft resources Cairn relies on but does not re-teach.
* [`../install/on-ramp/README.md`](../install/on-ramp/README.md) — how to adopt: read the doctrine, or install it with a profile.
