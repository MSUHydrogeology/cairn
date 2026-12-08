# Roles

<!-- promises: Explains the authority and duties of each role in a Cairn development team. -->

Cairn's work is organized by **roles**, not by people. A role is a
*frame* — a stance, a set of responsibilities, a kind of output.
One contributor (a human, or an AI agent) fills different roles at
different times; what matters is that the role is *named* before
substantive work, because different roles produce different
artifacts and a silently-wrong role wastes a turn.

## Roles guide the work

Naming a role does more than record who is working: it tells the
contributor which stance to take and what kind of output to produce.
An AI agent reading as a Reviewer should examine a change differently
than it would while Implementing that change. Naming the role keeps
that stance clear for the turn. Without it, an agent may drift between
helping, critiquing, and implementing, making its output hard to
interpret.

## The Human Maintainer

One role is not interchangeable: the **Human Maintainer**. The
Maintainer holds product direction, scientific priorities, and
**final Decision authority** — the accept / reject / supersede
call on every proposal (`lifecycle.md`). Agents propose, review,
implement, and advise; the Maintainer decides. This is the fixed
point of the methodology: a scientific project has a human
accountable for its scientific direction, and Cairn does not
diffuse that accountability into the agent team.

Every adoption elects exactly one Maintainer. A multi-human team
still designates one Decision authority; shared decision rights
are a named follow-up, not the v1 model.

## The role roster

Beyond the Maintainer, the roster is a set of frames any
sufficiently capable agent can fill:

* **Strategy / Research** — surveys the landscape, frames
  problems, drafts proposals, holds the long-horizon view.
* **Implementation** — carries an accepted proposal through its
  plan: the code, the docs, and a test only where none covers the change.
* **Reviewer** — a fresh reviewer who did not write the work, on the
  work's side (`dual-review.md`): it questions the work's foundations
  and answers the stage's questions in writing. Also carries
  **post-review decision-support**: a *neutral briefing* that lays out
  the decision space for the Maintainer — the trade-offs, what each
  option changes on disk, and a defensible recommendation — **without
  steering** the Decision. It supports the Maintainer's call; it does
  not pre-empt it, and the Decision authority stays the Maintainer's. A useful
  briefing also makes meaningful build, run, understanding and maintenance
  costs visible, includes a credible less involved option and its losses, and
  keeps the recommendation separate from the options.
* **Operator** (optional) — runs the project's software under its run rules,
  reproduces and diagnoses defects, and files them. It follows the User
  Agent's capture-vs-fix guidance after explicitly switching to Implementation.
* **User Agent** — exercises Cairn from an adopter's position:
  exercises the workflows, captures friction as issues, and **debugs
  from the user's seat** — reproduces and diagnoses failures from real
  use, rather than from a synthetic test. The capture-vs-fix boundary
  holds even mid-diagnosis: a fix that is not a defect fix under
  `dev/agent_collaboration.md` > "Working tree and commits", or is not cheap,
  is *captured* (routed to the owning implementer or an issue), not
  landed ad-hoc — **scope, not size, is the bar**: diagnosing a bug
  from the user's seat is not authorization to re-decide the owning
  surface's design, so a one-line change that re-decides that design is
  captured, while a larger fix squarely within the bug's own contract
  may land. When the
  team uses an issue tracker, the capture surface (issue structures,
  the capture-vs-fix rule, the tracker-unavailable fallback) is the
  `team-gated/issue-capture` module.
* **Security Review** — a focused-mode pass over the surfaces
  where untrusted input meets the system. Its standing protocol —
  the trust-boundary checklist and the review cadence — is the
  `team-gated/security-review` module, selected when the project
  has a non-trivial trust boundary.

A role is a *frame*, not a person. One agent fills several across
a session; switching roles within a session is fine but must be
**explicit** ("switching to Review mode"). Mixing roles silently
leads to deliberation drift — a reviewer who starts implementing,
or an implementer who quietly re-decides scope.

## The roster scales with the team

The roster is not fixed; it is selected from the team's shape (the
team axes in `dimensions/`). Three points on that scale:

* **Minimal** — the Maintainer plus one generalist agent wearing
  every hat across sessions. The lifecycle and the one review
  still hold (the reviewer is the same agent in a fresh session;
  the Maintainer may ask for a different agent type, or read it
  themselves, when they want more distance).
* **Small-medium** — **lifecycle-stage roles**: a Strategy agent
  and an Implementation agent, each owning a stage of the
  lifecycle.
* **Large** — **domain-specialized agents**: each Domain Agent
  owns the full proposal → plan → implement arc for one domain of
  the codebase, and the one reviewer can come from a different
  domain (domain rotation, `dual-review.md`).

The bootstrap reads the team's shape and installs the matching
roster — never more roster than the team can staff. A solo
scientist with one agent is not handed an apparatus built for a
five-agent team; the methodology adapts down as honestly as it
adapts up.

## Confirm the role before substantive work

Because roles produce different artifacts, an agent **names its
role before substantive work** — and if the role is neither
explicit nor inferable from the request, it asks rather than
assuming. Many requests are role-explicit by their verb ("review
this", "implement that"); for those, the agent states the inferred
role and proceeds. The cost of confirming is one sentence; the
cost of guessing wrong is a turn spent in the wrong frame.

## When to dispatch which role

Naming the role is upstream of a prior question the Maintainer faces
every session: *which* role does this piece of work want? A few
heuristics, by the kind of work:

* **Strategy / Research** — when the work is *framing*, not building: a
  problem-space characterization, an audit of an emerging concern, a
  multi-year direction, or a decision that needs options weighed before
  any code. If you cannot yet name the files a change touches, you are
  in Strategy, not Implementation.
* **A Domain role** (the partitions your profile defines — e.g. by
  subsystem) — when the work needs *judgment about a specific area's
  contracts and invariants*. Reach for the domain even when **no code is
  touched**: a proposal that only moves docs or renames a config still
  changes a domain's contract, and "no code touched ≠ no domain
  involvement" — a doc that misstates a subsystem's behavior is a domain
  defect. Route a change *through* the domain that owns the surface, not
  around it.
* **Legacy** — when the change lands in an undocumented or untested part
  of the tree, where the safe move is to characterize current behavior
  before altering it. Legacy is a *precondition discipline*, not a
  separate task: it gates the Implementation that follows.
* **The Reviewer** — when a substantive change is ready to be
  questioned: a fresh session, asking the stage's questions
  (`dual-review.md`). The dispatch does not pick a kind of review. The
  Maintainer may ask for more distance on one named artifact; that call is
  theirs, never inferred from the change's risk or size.

The dispatch is a frame, not a person: one capable agent fills many of
these across a week. The point is to enter each piece of work in the
*right frame*, because the frame determines the artifact — and the
wrong frame produces a confident artifact of the wrong kind.

## Capability floors — model selection by role and risk

A role is filled by an agent of some capability. In a multi-model
team, *which* model fills which role is not a neutral matter: an
under-capable Reviewer misses the very findings that justify the
review, and a high-capability model filling every role wastes
capacity and develops a context monopoly that erodes its distance
from the author when it later fills a Review role.

Each role has a **capability floor** — the minimum capability
required to fill the role responsibly given the project's risk
profile. The floor is named using **adopter-local capability tier
labels** (high / medium / low capability); each adopting team
maps the labels to its specific model lineup in its own
configuration.

The task sets the default floor; the lane governs the process used
to do and review the work, not the model tier. Apply these task
floors:

* **High-capability tier** — strategy and research, premise-checking,
  genuinely novel design, security or trust-boundary judgment, and
  Security Review. A task that makes one of these judgments stays high
  even when it appears inside an ordinary proposal or implementation.
* **Medium-capability tier** — ordinary proposal authoring and ordinary
  proposal, plan and code reviews. Code review also requires a fresh
  reviewer who did not implement the work. A premise-check inside a
  proposal is a separate high-tier task; its result is handed to the
  medium-tier author. Executing an accepted, reviewed plan, including
  non-trivial and high-risk chunks, and implementing an accepted light
  proposal are also medium.
* **Low-capability tier** — trivial implementation;
  and scribing a Decision when the Maintainer has explicitly authorized
  the scribing. High capability is permitted but not required for these
  tasks. The task's review and security obligations remain in force.

The Maintainer may raise a task's floor. Lowering a task below its
default floor requires an explicit Maintainer Decision naming the task,
the lowered floor, the rationale and the scope. A low-tier execution
floor grants no authority to decide, review, waive a fence or make a
security judgment.

**Docstring and comment cleanup, and related edits, may be written at low.**
This covers an edit that changes only docstrings, comments and other
non-executable wording: no executable token, and no bytes that a test, manifest
or attestation pins. It lowers the writing step only. The review keeps its
stage's floor (medium for code review), and where the edit touches a surface
this project's `AGENTS.md` names as high-risk it also owes any Security Review
the heavy-tier rule requires for that edit, at high. When in doubt, take the lighter lane and say why (`dev/agent_collaboration.md` > "Review rules"). Nothing in this row lowers a review or
removes a Security Review.

An adopter maps these generic tiers to its own model lineup. The
doctrine sets floors by task; the lifecycle lane still sets the
proposal, plan and review process. Neither lane nor risk label alone
changes a task's floor.

**Diversity within tier.** Where multiple models meet a tier's
floor, a different *model architecture* than the author's is
available as useful distance when the Maintainer assigns it or
asks for it. It strengthens the floor; it does not replace it, and
it is never a default an agent applies. The floor is necessary;
model-architecture diversity is distance on request.

The mechanism that operationalizes the floor — a tier rubric and a
per-role default mapping template — lives in
`templates/modules/team-gated/model-selection.md`, conditionally
installed at the moderate-or-complex end of the complexity axis.
Specific model names, vendor identities, and tier-to-model
mappings stay in the adopter's own mapping file
(`dev/.cairn/model-selection-mapping.yml`); the doctrine names the
invariant, the module instruments it, the mapping file identifies
the models.

**Orchestrated work — the fan-out.** The floor binds not only the
human-role roster but **orchestrated sub-agents**: a fan-out leaf
takes its floor from its own task, never by inheriting the
orchestrator's tier — the place the model-cost multiplier is
largest. A stronger, independent check can lower a *generative*
step's floor only when the model that checks the output is strictly
more capable (a stronger model from the same maker counts, a model at
the same tier does not, and same-model fresh-session independence is
*time* independence, not capability headroom), acceptance criteria
are pre-declared, the output is falsifiable without trusting the
author, and a failed check escalates rather than retrying at the
cheap tier.

**Escalation applies to every role, not only the fan-out.** Work written
below its floor, or a review blocked on a defect that tier should have caught,
is re-run once one tier up; do not retry it at the same tier. For a correctable
execution error in work at or above its floor, allow up to two same-tier retries
after the initial failed attempt. Each retry uses concrete failure feedback,
retains earlier failure evidence and reruns only the affected check during the
correction loop. After two failed retries, re-run once one tier up. Escalate
immediately if the failure shows the task exceeds the assigned tier. Retries
never replace independent review or Security Review, waive an accepted criterion
or required check, expand authority, cross a plan fence or data-governance
boundary, or change capability floors. Before repeating a potentially
destructive operation, establish the previous attempt's effects. Final Boundary
B and all other required checks remain due. A review finding is not an execution
retry.

**The cost rule's check is not a review.** An orchestrator may run a
sub-agent's generative step on a cheaper model only when the model that checks
the output is at a tier strictly above it; a stronger model from the same
maker counts, and a model at the same tier does not. The check is
the orchestrator's. It is never filed as a proposal, plan or code review pass
and never counts toward one, and no lifecycle review requires a different
architecture. Sending the context packet to a second maker's model crosses the
data-governance gate below, so that gate applies first.

Bright-line work never downshifts, and **no downshift
crosses a data-governance boundary**, regardless of cost. The
`model-selection` module holds the authoritative lists — the
bright-line set (Security Review, the high-risk trust boundaries,
premise-checking, novel design) and the
data-governance / tool-parity gate (proprietary code, collaborator
data, unpublished work, the security-review surface) — alongside the
task-type→tier rubric that operationalizes all of this.
