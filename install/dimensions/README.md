# Dimensions — adapting Cairn to a project

<!-- promises: Routes profile choices through the project and team characteristics they depend on. -->

The `docs/methodology/` tree describes the **invariant core** — what every
Cairn adoption keeps. This tree describes the **adaptation**: how a
specific project, with its specific codebase and team, selects
*how much apparatus* it runs on top of that core.

The principle: the invariant core is small, and every dimension
below *adds* structure only as the project warrants it. A small,
new, simple project run by one scientist with one agent is a valid
Cairn adoption — it runs the core and little else. A large, legacy,
multi-team project runs the full apparatus. The methodology is the
same; the configuration differs.

## The adaptation matrix

A project is positioned on six axes, in two groups. The split
matters: a codebase's size and a team's size are independent — a
5,000-line repository with a PI, three students, and two agents,
and a 200,000-line repository maintained by one person, land at
very different points, and they should.

### Codebase axes — what the software is

| Axis | Range | What it drives |
|------|-------|----------------|
| **Age** (`age.md`) | greenfield ↔ legacy | Whether a retrofit apparatus is needed — a legacy-agent role, a surface-readiness map, characterization testing. |
| **Size** (`size.md`) | small ↔ large | Whether the *code* is partitioned into domains, and whether the role roster specializes by domain. |
| **Complexity** (`complexity.md`) | simple ↔ complex | Review weight and verification depth — how thin or thick the evidence plan is, whether an unexplained "N/A" on the independent scientific check is a review finding. |
| **Language** (`language.md`) | single ↔ multi | Whether a multi-language test architecture and cross-language seam doctrine are needed. |

### Team axes — who builds it

| Axis | Range | What it drives |
|------|-------|----------------|
| **Human team** (`human-team.md`) | solo ↔ multi-human | Decision-authority handling and human-review patterns. |
| **Agent team** (`agent-team.md`) | single agent ↔ multiple agents / types | The role roster, who is available to be the one reviewer, and the coordination tiers (`../docs/methodology/coordination.md`). |

Each axis has its own document in this directory, and each carries
a **scoring rubric**: the observable signals — module count,
contributor count, language count, test coverage, public-API
surface, codebase age, model risk, agent count — that place a
project on the axis. The bootstrap records a reproducible reason
for each placement, so the configuration is auditable rather than
a judgment call lost to memory.

The matrix is **extensible**: a seventh axis can be added without
disturbing the core.

## The three module layers

What an adoption installs is sorted into three layers. This is
what makes "the invariant core is small" an honest claim.

* **The core** — present in every adoption; what makes it Cairn at
  all. Eligible trivial repairs take the direct path with any needed
  test and no code review. Other substantive work starts with a proposal
  whose Maintainer Decision sets light, standard or heavy. Light keeps
  implementation and final verification on the accepted proposal;
  standard and heavy retain plan triage and their required reviews,
  checks and fences. Heavy adds one Security Review, at the plan stage. One person, the
  Maintainer, makes the final decisions. The record is append-only and
  committed in git. Agents coordinate by reading and writing files in a
  shared `dev/` folder.
  The core also includes the baseline coordination tier and the
  session routines.
* **Default-on modules** — installed unless a dimension removes
  them: reflections, claim-check, incident-trackers,
  documentation-plan, content-security, and security-verification. (The
  authoritative per-module rationale is the gate table in
  `install/BOOTSTRAP.md` > I-5.)
* **Team-gated modules** — activated only when the team has the
  structure to run them: staffing guidance for a read the
  Maintainer has called, in the Dual-Review module; the
  domain-agent roster;
  the legacy-agent role and readiness map; the multi-language test
  architecture; the asynchronous and real-time coordination tiers.

### What your profile actually decides

```mermaid
flowchart LR
  P(["your project"])
  P --> ALW["ALWAYS<br/>the core<br/>+ 6 default-on modules"]
  P --> AX["YOUR SIX AXES"]
  P --> JG["YOUR JUDGMENT<br/>no axis decides these"]

  AX --> AT["agent-team =<br/>concurrent-multi-type"] --> DR["dual-review"]
  AT --> CT["coordination-tiers"]
  AX --> CX["complexity =<br/>moderate or complex"] --> MS["model-selection"]
  CX --> TD["testing-discipline"]
  AX --> HT["human-team =<br/>small-multi or large-multi"] --> CB["CONTRIBUTING.md"]
  AX --> LG["language = multi"] --> DL["dual-language-tests"]
  LG --> DD["doc-drift-prevention"]
  AX --> SZ["size = medium or large"] --> DD
  AX --> SZL["size = large<br/>+ distinct scientific domains"] --> DA["domain-agents"]

  JG --> SR["security-review<br/>a non-trivial trust boundary"]
  JG --> IC["issue-capture<br/>the team uses an issue tracker"]
  JG --> EX["examples-gallery<br/>the project publishes one"]
  JG --> PS["python-security<br/>the python_package token is filled"]
```

*A complete six-axis profile does not complete the module selection. Most of
the roster is derived — but four modules are not reachable from any axis:
three are judgments about the project, and one waits on a profile token. If you
fill in the six axes and stop, those four are the ones you silently skipped.
Age is a similar case: setting `age: legacy` does not add `legacy-agent` by
itself, so for an existing codebase you add it (and `testing-discipline`)
yourself; see [`../../docs/solo-legacy-recipe.md`](../../docs/solo-legacy-recipe.md).*

A team-gated module is not "advanced" — it is simply unstaffable
below a certain team shape. A solo, single-agent team still runs every
review: a fresh session of the same agent. It can ask for another model
or a person whenever the Maintainer wants more distance, and the
Dual-Review module's staffing guidance applies once a second agent type
is available.

## The minimal viable configuration

The smallest honest Cairn adoption is **the core plus the default-on
modules**, with the role roster collapsed to the Maintainer plus one
generalist agent. It runs the recorded, reviewed lifecycle; it does
not run team machinery it cannot staff, such as a domain-agent roster
it does not need.

This is the configuration that makes Cairn adoptable by a small,
new project and not only by a large, complex one. Every axis
position above the minimum *adds* — it never subtracts from the
core.

## How the matrix is used

The bootstrap (`../`) assesses a target project against
these axes, writes a **dimension profile** — for example,
"legacy · large · complex · multi-language · multi-agent" — and
selects the role roster, the modules, and the review weight from
that profile. The profile is presented to the Maintainer for
acceptance before anything is installed. The per-axis documents
here are what the bootstrap reads to make those selections; the
case studies (`../../docs/case-studies/`) show the matrix applied to two
real projects.
