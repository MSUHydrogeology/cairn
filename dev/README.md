<!-- cairn-internal-ref-allow: docs/methodology/doc-governance.md reason=docs/methodology/ citation convention -- a doctrine reference is a citation to Cairn's published methodology, not an installed local file (see templates/core/AGENTS.md, "Where docs/methodology/ references resolve") -->
# dev/ — the development coordination space

<!-- promises: Routes contributors to the shared agent and operator entry points, and to the development coordination records. -->

[Cairn method background](../templates/core/dev/method-background.md)

`dev/` is Cairn's **deliberation layer**: where the project's direction is argued, decided, and recorded. Except for ignored scratch, it holds durable coordination state, and a cold-starting agent should be able to reconstruct *what the project is doing, and why* from this tree alone.

## The tree

| Path | What it holds |
|------|---------------|
| `README.md` (this file) | The entry point to `dev/`. |
| `agent_collaboration.md` | The role roster, review and revision, and the coordination doctrine. |
| `PLANNING.md` | The roadmap board — queued and active work (a current-state index; completed work migrates out to archived plans, not a "completed" section). |
| `.cairn/` | Configuration the team shares, such as model assignments and access policies, plus installer records and cached copies used during upgrades. |
| `environment_settings.json` | Names, types, and descriptions of environment settings used by tests. Each worktree keeps its actual paths and other values in an untracked record in its Git directory. |
| `tools/` | Installed development tools and support. |
| `release/` | Retained release evidence and its historical snapshot index. |
| `scratch/` | Ignored temporary notes; see its README. |
| `measurement/` | Measurement records. |
| `reflections/` | Session reflections when installed. |
| `proposals/` | One file per substantive change; operative text revises in place and reviews/responses append. |
| `proposals/_template.md` | The proposal structure and the full lifecycle doctrine. |
| `proposals/archive/` | Closed proposals — read for rationale; do not edit. |
| `plans/` | Execution plans for non-trivial accepted standard/heavy proposals; light has no plan. |
| `plans/_template.md` | The plan structure and the plan-archive doctrine. |
| `plans/archive/` | Closed plans — read for what shipped and why. |
| `modules/` | Dimension-selected add-ons — one file per installed module (see `modules/<name>.md` for each). Read each module's `Adds to:` line to find where its content merges into the kernel. |
| `upstream/` | Local drafts for dependency reports and Cairn fold-back. See `upstream/README.md` for the separate channels and publication protocol. |
| `rules/` | Project-owned agent rules listed in `rules/README.md`. Cairn supplies the folder and its index. The adopter adds any project-specific rule files. |
| `strategy/` | Stage-0 exploration notes — comparative research, tool analysis, product strategy — written before a commitment is ready to propose. See `strategy/README.md`. |

The project's **vision** / charter belongs in the descriptive layer rather than the deliberation tree — see Cairn's own `docs/methodology/doc-governance.md` > "Common homes for project vision / charter material" for the choices. (The doctrine reference is intentionally path-less: it points to Cairn's own doctrine, not a file in the adopter's tree; adopters with a local Cairn checkout find it at `<cairn-checkout>/docs/methodology/doc-governance.md`, and adopters reading the published doctrine find it on the Cairn repository.)

## How this relates to other docs

<!-- cairn:slot cross-layer-doc-pointers -->
Cairn's repository is unusual: it is **both** a deliberation tree (this `dev/`) **and** the methodology product Cairn ships. A cold-starting contributor reaches the other layers in one hop:

* **Governing layer (root)** — [`AGENTS.md`](../AGENTS.md) (the shared operational rules) and [`OPERATOR.md`](../OPERATOR.md) (the operator route). Read `AGENTS.md` first. A client that needs a local wrapper may use a client-supported uncommitted file outside Cairn's root-level wrapper discovery and import `AGENTS.md`; do not add a root-level Markdown wrapper.
* **Entry layer (root)** — [`README.md`](../README.md) (the front door), [`CHANGELOG.md`](../CHANGELOG.md), [`SECURITY.md`](../SECURITY.md).
* **Documentation map** — [`dev/DOCUMENTATION_PLAN.md`](DOCUMENTATION_PLAN.md) is the placement-decision procedure (where any new doc goes); [`docs/workflow-role.md`](../docs/workflow-role.md) and [`docs/getting-started.md`](../docs/getting-started.md) orient a newcomer.
* **The methodology product Cairn builds** — the descriptive/published layer that `dev/` exists to evolve: [`docs/methodology/`](../docs/methodology/) (the invariant core), [`install/dimensions/`](../install/dimensions/) (the adaptation axes), [`templates/`](../templates/) (the forkable files), [`install/`](../install/) (the scaffold + procedure), [`install/on-ramp/`](../install/on-ramp/), and [`docs/case-studies/`](../docs/case-studies/). When `dev/` deliberation lands, *these* are usually what changes.
<!-- cairn:end cross-layer-doc-pointers -->

## How to use it

* **Read it on entry.** The session-start orientation pass (see `AGENTS.md`) begins here.
* **Coordinate through it, not around it.** Agents coordinate *stigmergically* — by reading and updating these artifacts, not by message-passing. Nothing load-bearing lives only in a conversation; if it matters, it is written here and committed.
* **Put a file in the right place.** A deliberation goes in `proposals/`; an execution plan in `plans/`; roadmap status in `PLANNING.md`. The `dev/` tree is about the project's *becoming* — aspiration, decisions in progress, the method of deciding — not about the software as it exists today (that is the descriptive `docs/` layer).
