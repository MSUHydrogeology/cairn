# Cairn methodology

<!-- promises: Indexes the published method and routes readers to the rules by purpose. -->

This directory publishes Cairn’s vendor-neutral methodology: the shared
practices, why they exist, and the agreements that make them usable. It
explains the method; adopters' instructions live in their installed
`AGENTS.md` and `dev/` files. For an introduction to Cairn, see the top-level
`README.md`.

The published methodology is separate from the forkable templates.
`docs/methodology/` explains the reasoning; `templates/` carries the
installed guidance into an adopter repository; `dimensions/` describes how
an adoption adapts the method. Read this directory to understand Cairn; use
the templates and installed guidance to adopt it.

## How to read this tree

| File | The question it answers |
|------|-------------------------|
| `README.md` (this file) | How is methodology organized; what is the documentation model? |
| `lifecycle.md` | How does a change move from idea to shipped — the proposal and plan lifecycles? |
| `lifecycle-contract.md` | What are the legal states, the legal transitions, and the authority each transition needs? |
| `proposals.md` | What is specific to a proposal — its sections, review passes and Decision? |
| `plans.md` | What is specific to a plan — chunks, plan review, code review and archive? |
| `dual-review.md` | How is a change reviewed — one stance at every stage, and how distance is recorded? |
| `roles.md` | Who does what — the role roster and how it scales with the team? |
| `collaboration-stance.md` | How do the team's agents engage each other — the collaborative-skeptic conduct stance? |
| `coordination.md` | How do concurrent contributors coordinate without colliding? |
| `session-routines.md` | How does a work session start and end so context survives handoff? |
| `onboarding.md` | How does a new project get oriented — once, at install? |
| `doc-governance.md` | Where does a piece of documentation or methodology content live? |
| `runtime-contract.md` | What must an adopter provide to run the scaffold engine — the Python floor and the tested matrix? |
| `consolidation-review.md` | What does the manual half of the redundancy gate check? |
| `rationale.md` | Why this method at all — the framework anchors and the gap analysis behind it? |

The invariant core is small by design. A project running Cairn
*also* selects optional modules along the adaptation dimensions
(`dimensions/`); the methodology here is what no dimension removes.

## The four-layer documentation model

A Cairn project's documentation answers four different questions.
The question a document answers determines where it belongs. Any
adopting repository can use this model to keep rules, decision records,
and descriptions of current software distinct.

### 1. Entry layer — "What is this, and how do I enter?"

The repository front door and the release record — `README.md`
and a changelog. These live at the repository **root** because
external convention puts them there; their placement is inherited,
not chosen.

### 2. Governing layer — "How must I build?"

Prescriptive methodology a contributor — human or AI — must follow to
make a correct change. Two properties define the layer: it is
**prescriptive** ("do X", "build it this way") and it **governs
how something is built or organized**. It has two ranges:

* **Cross-cutting governing methodology** — prescription that applies
  repository-wide regardless of task. It lives at the **root**,
  the one place every contributor and every agent tool sees first.
  The cross-vendor convention is an `AGENTS.md` file; methodology
  specific to a single agent tool is split into its own file that
  imports `AGENTS.md`, so the shared content stays single-sourced.
* **Domain-local governance** — prescription that governs the
  organization of *one domain* and lives **in that domain** (a
  test-tier guide in the test directory; a proposal-structure
  template beside the proposals). A domain owns the rules for its
  own organization.

### 3. Deliberation layer — "What should the project become, and how do we decide?"

The project charter, the roadmap boards, the **deliberation
record** (proposals, plans, strategy notes), and the process
methodology governing deliberation itself. Its defining property: it
is about the project's *becoming* — aspiration, decisions in
progress, and the method of deciding — **not** about the software
as it exists today. Cairn places this layer in a `dev/` tree (see
`coordination.md`).

### 4. Descriptive layer — "How does the software work?"

Documentation of the software *as it exists today*, tiered by
audience. Its defining property: it **describes current reality**
— it neither prescribes how to build nor deliberates what to
build.

**Keeping descriptive docs in sync.** A descriptive doc that
*mirrors* a source of truth — a schema, example configs, an API
surface — must not be hand-maintained in parallel with that source;
it drifts. The discipline is **generate it outward from the source**
(or extract the snippet from a runnable example) and **guard it with
a drift gate** that fails the build when the two diverge. Default to
source-authoritative links; reach for snippet-sync only where inline
readability earns the sync cost. The model says *where* a doc lives;
this says *how* a generated/reference doc stays honest. The
`doc-drift-prevention` team-gated module ships the mechanism
(generators, snippet-sync, the CI drift gate) when selected; it is not a
universal automatic gate. A project can apply the principle without it.

### The routing rule

Route any documentation artifact by one question — *what is it
doing?*

* Prescribing how to build, cross-cutting and always relevant →
  **governing layer**, root.
* Prescribing how *one domain* is organized → **governing layer**,
  domain-local, in that domain.
* Deliberating what to build, or how the team decides →
  **deliberation layer**, `dev/`.
* Describing the software as it exists today → **descriptive
  layer**, tiered docs. This includes *local how-to* for extending
  one surface — description of current reality plus its extension
  procedure.
* Front door / release record → **entry layer**, root.

The qualifier that does the most work is **cross-cutting**.
"Prescribes how to build" alone is too broad: a how-to for
extending one surface prescribes steps, but it is *local*, not
cross-cutting — it is descriptive-layer content. Only
cross-cutting, always-relevant prescription belongs in root
governing methodology.

## Voice follows layer

Each layer carries a voice, and matching voice to layer keeps a
reader oriented. Governing methodology is **imperative** — it states
rules. The deliberation record is **deliberative** — it argues a
case. Descriptive documentation is **descriptive**, turning
imperative only where it gives a concrete procedure. The voice
tells a reader whether they are being given a rule, shown a
decision, or shown how something works.
