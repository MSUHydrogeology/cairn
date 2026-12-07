# Coordination

Multiple contributors — human and AI — work on one codebase
without colliding. Cairn's answer has two parts: a **default
coordination substrate** — stigmergy through a shared `dev/` tree
— and a **Coordination module** of three tiers that escalate with
team concurrency.

## Stigmergy — the `dev/` tree

Cairn's contributors coordinate **stigmergically**: by reading and
updating persistent artifacts, not by message-passing. The shared
artifact *is* the coordination channel. Those artifacts live in a
`dev/` tree — the deliberation layer (`docs/methodology/README.md`):

* the project charter and the roadmap boards;
* the **deliberation record** — proposals, plans, strategy notes;
* the process doctrine governing deliberation itself.

An agent picks up work by reading the `dev/` tree; it hands work
off by updating the `dev/` tree and committing. Nothing
load-bearing lives only in a conversation. This is what lets the
methodology survive context loss, agent handoff, and time: the
durable record is the source of truth, and it is reconstructible
from version control alone.

**Model-agnostic resilience.** Because the coordination channel is
a tree of git-committed files — not a live protocol bound to one
vendor's API — Cairn's coordination depends on no specific AI
tool. A team can run several agent types at once, swap one vendor
for another, or move to a locally-hosted open-weights model, and
the `dev/` tree is unchanged: the orchestration *is* the
filesystem and git, which every tool already speaks. This is a
deliberate resilience property. The dominant 2025 agent protocols
(MCP, A2A, ACP) couple a team's coordination to specific agent
infrastructure; stigmergy does not. An adopting project is never
locked to the model or vendor it started with — the methodology
outlives any single one.

## The Coordination module — three tiers

The deliberation record coordinates *what to build*. A second,
narrower problem is coordinating *who is editing what, right now*,
so two contributors do not collide mid-edit. The Coordination
module addresses it with three tiers that escalate with team
concurrency — one design with a parameter, not three separate
mechanisms.

### Tier 1 — baseline: shared-file & staged-index discipline

Always on, for any version-controlled adoption. A small set of
commit-time rules: a restricted edit cadence on the shared
communication files (the roadmap boards, the changelog),
path-scoped commits (commit named paths, never the whole index),
and the staged-index collision rules below. This tier alone
suffices for a solo or sequential team.

**The staged index is a shared surface.** `git add` and `git mv`
stage a change *immediately* into the repo's single index; a staged
change left sitting there while another agent is active can be
absorbed into that agent's next `git commit` — landing under the
wrong message and author. (Observed in practice across adopters: a
shared-file edit and, repeatedly, plan/proposal-archive `git mv`
renames swept into an unrelated commit — the recurrence is what
promoted these from per-incident notes to standing doctrine.) The
discipline is one structural rule and a **windowless** commit habit:

* **structural** — commit with explicit paths, never a bare `git
  commit`, so another agent's staged work cannot ride into yours;
* **windowless** — for tracked files, `git commit <paths>` stages
  *and* commits atomically: there is **no separate `git add`**, so no
  staged window is ever left exposed. **Verify via the working tree**
  (`git status --short`, `git diff <paths>`) — index-independent, and
  it does not show *other* agents' staged work — **not** via the
  shared `git diff --cached`, which both *manufactures* the window
  (it needs a prior `git add`) and reads back *everyone's* staged
  index.

This inverts the older "stage, then verify `--cached`, then commit"
backstop: in a shared index that verify step is self-defeating — it
opens the very window it is meant to police, and surfaces concurrent
sessions' staged work. Explicit paths prevent unrelated paths riding
into a commit; the windowless habit removes the staging window the
backstops merely narrowed. Three residual cases:

* **failed atomic commit** — if a `git add <paths> && git commit
  <paths>` chain (needed for *new/untracked* files) aborts on a
  pre-commit/intent check, the files are left staged; immediately
  `git restore --staged <paths>` so a failed commit leaves no
  residue.
* **rename** — verify a `git mv` via `git status --short` (the `R
  source -> destination` line), not `git diff --cached`; still name
  *both* sides in the path-scoped commit.
* **untracked content** — inspect it directly or with `git diff
  --no-index /dev/null <path>` (a plain `git diff <path>` shows
  nothing for an untracked file).

Explicit paths do not prevent a same-file sweep: a commit can include
another author's uncommitted changes to a named file. Confirm authorship with
that author or with recorded provenance before attributing the change. Keep
private confirmation details local. Before inspecting
shared paths, agree with the other writers to serialize them through the
commit; a work claim alone is not agreement. Compare each tracked candidate
with HEAD, including staged and unstaged changes, and inspect new files
directly. Reinspect bytes that change before committing. Stop and coordinate
if content is foreign or uncertain; if agreement cannot hold, use separate
worktrees and integrate each author's commit. A noncooperating writer can
still change a file after inspection and defeat this procedure.

The command-level checklist is single-sourced in `dev/agent_collaboration.md` > "Working tree and commits" (the operational reference); this section is the
systemic *why*. **Bright line:** never leave a `git add` exposed
across tool calls, verification, or other work.

### Tier 2 — asynchronous: work intents

For concurrent teams. The baseline catches collisions at *commit*
time; it gives no *pre-edit* signal. A **work intent** adds one:
before touching a collision-prone surface, a contributor writes a
short, untracked file declaring who holds which paths, with what
intent, and a status. It is a courtesy signal, not a lock — it
helps a second contributor *notice* an overlap before editing.

**Required signal+read for coordination-surface files.** A narrow
subset of files in any working tree exists *to coordinate across
sessions or across agents* — handoff notes, planning indices,
collaboration-norm documents, change logs. The courtesy framing
under-specifies the discipline for these: two contributors
silently editing different sections of a long shared file produce
no working-tree conflict, git merges both patches at commit time,
and the coordination signal each thought the other had read was
never read at all. For this subset the protocol upgrades to
**required**: an agent (a) declares an intent naming the file in
its paths set, *and* (b) reads the current intent set to check
for an active intent on the same file. An active intent on the
same file requires deferral or explicit coordination, not
concurrent edit. The required mode extends baseline Tier 2; it
does not replace it. Incidental shared files keep the courtesy
framing. Each adopting team identifies its own required-mode set
— the structural rule is doctrine; the file list is adopter-
local.

**Required `claim` for every nontrivial edit (Tier-2-enabled
teams).** The required-signal-read mode above is the *narrow*
obligation — the coordination-surface subset, where **both** halves
are required: a contributor declares an intent *and* reads the
active set. A concurrent team that has enabled Tier 2 takes on a
**broader** one: a `claim` is required before **every nontrivial
edit**, not only on coordination-surface files. "Nontrivial" means
any change that touches tracked files, alters behavior / doctrine /
tests / docs, or plausibly overlaps another contributor's work;
trivial read-only checks and one-line mechanical follow-ups with no
collision surface are exempt. The two obligations **compose**:
every nontrivial edit needs the `claim` (the pre-edit signal), and
the coordination-surface subset *additionally* needs the `list`
read (because a silent concurrent edit there merges cleanly yet
loses the signal each side assumed the other had seen).

This broad requirement is the **Tier-2-enabled posture** — it earns
its keep only at concurrency, which is exactly where Tier 2 is
gated. A solo or sequential team running only the Tier-1 baseline
keeps the courtesy framing and is **not** forced to claim an intent
for routine edits; the weight tracks the team. And note that even
required, a `claim` remains a **courtesy signal, not a lock**: it
does not block the edit or reserve the path, it makes an impending
overlap *visible* before the edit lands.

### Why the substrate earns adoption — signal-now, benefit-later

A coordination signal a contributor must emit *before* the payoff
arrives faces an **asymmetric-reward problem**: the cost is paid
now, by the signaler; the benefit accrues later, often to
*someone else*. Left there, adherence decays — the rational
individual move is to skip the signal, and a protocol that depends
on everyone signaling anyway erodes. The structural fix is **not**
to lower the signaling cost alone; it is to make the substrate give
the **signaler immediate value at the moment of signaling**. A
work-intent `claim` that runs a live conflict-check against active
claims and warns the signaler about overlaps is the worked
instance: the signaler is repaid *at signal time* — it learns
whether it is about to collide — so the protocol survives without
enforcement. The pattern generalizes to any signal-now /
benefit-later coordination protocol: design the act of signaling so
it returns something the signaler wants right then, and adherence
becomes self-interested rather than altruistic.

### Tier 3 — real-time: typed activity events

For high-concurrency, domain-agent teams. A minutes-scale signal:
an append-only log of **typed activity events** — a typed event
channel, not a chat channel.

### Substrate convergence

The Tier-2 work-intent signal and the Tier-3 typed-event log are
*purposes*, not file formats. Both can ride a single
**append-only claim/release log**: a `claim` event records who
holds which paths with what intent and a unique ID; a matching
`release` event (shared ID) closes it; active intents are claims
without a release. A team need not maintain a directory of
per-intent files to get Tier 2 — one append-only log, written
through atomic small-record appends, serves both tiers and makes
the "who is touching what right now" query a single read. The
per-file form remains valid; the log form is the recommended
substrate once a team has any concurrency, because it gives the
release lifecycle and the auto-close-on-commit hook (below) a
clean home.

## Coordination identity — per-session, not per-agent

A coordination mechanism that records *who* holds a path needs an
identity for that holder. The naive choice — one identity per
**agent** or per **tool** — silently breaks the moment a team runs
**multiple concurrent sessions of the same tool**: every session
resolves to the same identity, so one session's commit-time
auto-release closes *another* session's still-active claims, and
the pre-edit signal each session reads cannot distinguish "my own
claim" from "a sibling session's claim." The identity must be
**per-session**.

The portable rules:

* **Derive identity from the harness's session-scoped
  identifier**, not from a static per-tool name. Most agent
  harnesses expose a session ID in the environment of the shells
  they spawn; it is stable across calls within a session and
  distinct across concurrent sessions. Both the pre-edit claim and
  the commit-time auto-release run inside the same session, so both
  resolve the same value — and sibling sessions resolve different
  values.
* **Hash the *whole* session ID; never take a prefix.** Session IDs
  are often time-ordered (e.g., UUIDv7), meaning their leading bytes
  represent a timestamp — exactly the portion that two near-simultaneous
  sessions share in common. A prefix-derived identity therefore
  collapses precisely the concurrent sessions this rule exists to
  separate. Hash the full ID (e.g. a short hash digest) so the
  derivation is collision-safe and harness-neutral regardless of
  the ID's flavor.
* **A static, machine-global identity override is an escape hatch,
  not a setting.** An explicit override (env var, config file) is
  useful for tests and deliberate one-offs and should remain the
  highest-priority resolution tier. But a *global* override
  (shell-profile export, shared config) re-introduces the exact
  shared-identity collapse — every session on the machine resolves
  to one identity. Keep the override for one-offs; warn when it
  shadows an available session ID; never recommend it as a profile
  setting.
* **Auto-release closes only the committing session's own claims.**
  A post-commit hook that releases active claims whose paths
  intersect the commit is safe *only* because the per-session
  identity scopes it: it matches `claim.identity == this session
  AND paths intersect`. Identity-resolution failure must fail soft
  — warn and skip, never block the commit.

This is a methodology contribution in its own right: it is what
makes a release lifecycle (and its auto-close hook) correct under
same-tool concurrency, which is the common case for AI-agent teams
where one tool spawns many parallel sessions.

### Enforcing the coordination check — warn, then bind a proven conflict

The pre-commit work-intent check is **opt-in**: the adopter installs it with
`python dev/tools/intent.py install-precommit`; the scaffold never installs it.
Once installed, its shipped default is `warn`: an unclaimed staged path warns,
and so does a fresh claim from a different live session, and the commit goes
through. An adopter who sets `"enforce": "block"` has a commit refused only
when a fresh claim from a provably different live session overlaps a staged
path. Freshness
uses the claim TTL (four hours by default). Stale claims still warn but do not
block. The check reports overlaps even when ownership cannot be proved; a
block is withheld without a per-session token.

The setting is read from `dev/.cairn/intent-config.json` (with
`dev/intent-config.json` as a migration fallback). `warn` mode never blocks,
and `confirm` asks before proceeding; without a controlling terminal it
degrades to `block`. The `CAIRN_INTENT_ALLOW_UNCLAIMED` environment variable
and tracked `{"solo_mode": true}` setting both exempt a commit from blocking
while leaving the other-session-overlap warning visible.
They also suppress the self-directed unclaimed-path and unknown-identity
warnings. These settings do not install the hook or change identity handling.

* **Own-claim recognition uses the resolved label only when a session token
  exists.** The token establishes that the committer has a session-specific
  identity; the stored claim label is then compared with the resolved
  committer label. Without a token, every overlap warns, because a static
  agent label cannot establish which session owns the claim, and enforcement
  is withheld. This avoids both a silent false-suppression and blocking a
  possibly own claim.
* **Enforce mode** is read from the project's intent configuration:
  `warn` (surface, never block; the shipped default), `confirm` (proceed only
  after explicit acknowledgement), or `block` (opt-in). The `block` mode refuses
  only a fresh cross-session overlap when a per-session token is available and
  neither exemption is active. With no controlling terminal, `confirm`
  degrades to `block`. The check is fail-open on internal errors, so a tool
  failure does not wedge commits.

Use the same session-specific label for `claim`, the commit, and inherited
post-commit auto-release. Prefer the harness-derived identity. To diagnose a
mismatch, compare `python dev/tools/intent.py whoami` in each relevant command
environment. If an explicit `CAIRN_AGENT` override is needed, provide the same
session-specific value separately to each fresh shell that runs a claim or
commit; the commit shell also launches the post-commit hook. For example,
`CAIRN_AGENT=synthetic-codex-a python dev/tools/intent.py claim --files src/a.py
--action 'edit a'` and, in the fresh shell that commits,
`CAIRN_AGENT=synthetic-codex-a git commit -- src/a.py`. The override sets a
label; by itself it supplies no session token and cannot enable blocking.
Distinct concurrent sessions must use distinct labels: when a token is
available, sharing a label can make one session's claim look like the
committer's own and hide a conflict. A manual `release <claim-id>` closes the
claim by ID; it does not authenticate ownership. Labels and the append-only
log are cooperative coordination signals, not authentication.

These bind **within a shared working tree / shared local intents log** — the
one-machine-many-sessions reality. They do **not** coordinate across
disconnected clones (separate machines do not see each other's local claims);
that needs a committed or server-side substrate, out of scope here.

## The structural firewall

A real-time channel is dangerous to the methodology: real-time
conversation is the medium in which decisions naturally form, and
a decision that forms in chat and never reaches an artifact erodes
the durable record that gives Cairn its bite. The firewall is
**structural, not a remembered norm**. A Tier-3 event has a
constrained type — `start`, `heads_up`, `query`, `handoff`, `ack`,
`release` — and a fixed set of fields: agent, role, paths,
artifact, a short activity note. There is **no free-form decision
or rationale field.** A decision-bearing exchange is expressed by
pointing an event *at* the proposal or plan where the decision is
written; the event references the artifact, it does not contain
the decision. Because the schema admits no place to write a
decision, one cannot be written there. The same firewall — and
the same false-clear discipline — applies to Tier 2: an empty
work-intent set means "nobody declared," never "nobody is
working"; version-control state stays the source of truth.

## The hybrid-coordination doctrine

Cairn is therefore **hybrid**: stigmergic for the durable
*deliberation* layer, real-time for the ephemeral *coordination*
layer, with the structural firewall between them. The deliberation
differentiator is untouched; only coordination latency is
addressed. This split is itself a methodology contribution — it
shows how to add real-time agent coordination *without*
surrendering the recorded-deliberation discipline.

## Scope and limits

* **Cairn ships Tier 1 and Tier 2.** Tier 3 is described here and
  not shipped (dropped 2026-12-01). A structured message channel, a
  real-time bus, and chat-room integration are named, cautioned
  follow-ups, gated on observed need.
* **Worktree topology.** Verified linked worktrees of one clone share
  the main checkout's existing work-intent log when each branch carries
  the updated tool. Separate clones and machines remain separate and need
  the issue tracker or an approved shared service. Typed-event logs do not
  gain worktree sharing; they remain local to their working tree. A branch
  with an older tool silently uses its own claims log.
* **Compaction guard rail.** Two rules. Never depend on the
  channel for *project or decision* state — that reconstructs from
  the durable record, and a session starts by reading artifacts,
  never the channel. But a resuming agent *may* re-read the
  append-only event log to re-acquire ephemeral *coordination*
  state — who is touching what right now — which is safe because
  the log is activity-only.
* **Privacy.** Coordination mechanisms are local by default;
  generated coordination files carry no secrets, credentials,
  local machine paths, or proprietary data; routing activity
  through any third-party service requires explicit Maintainer
  approval.

## Adaptation

Tier 1 is part of the invariant kernel — default-on for every
adoption. Tier 2 ships to every adoption too, as the default-on
`work-intents` module; its commit hooks stay opt-in, and a solo or
sequential team can leave claims unused. Tier 3 is not shipped.

## Cairn testing implementation

Cairn **embodies** this discipline: every file in its own
`tests/` is assigned to one tier by a per-tier configuration,
and a test fails when a file has no tier. Its moved ordinary tests live in
unit, contract, integration, and security subfolders; the graph's configuration
still maps file names to tiers and discovery remains recursive, while workflow
tests and protected apparatus stay at their approved paths.

### Testing-discipline source notes

The tier scheme and the selection rules above are Cairn's summary of established testing practice. The reference for the rest is "Software quality for scientists" (see docs/further-reading.md), which Cairn relies on rather than re-teaching.


## Cairn team roster

Cairn is built by the **Human Maintainer** and one or more **AI agents**.
The Maintainer holds the project's direction, its priorities, and final
decision authority. Agents propose, review, implement, and advise; they do
not make the Decision.

* **Human Maintainer — Anthony Kendall** (MSU Hydrogeology). Holds
  product direction, priorities, and final Decision authority. The sole
  human contributor (the human-team axis is `solo`).
* **Agent contributors — a concurrent, multi-type roster.** More than
  one agent *type* works the tree. Agents propose, review, implement, and
  advise; they do not make the Decision. Specific agent types and models
  are named in the deliberation record (each Review / Response names its
  reviewer for attribution) and mapped to capability tiers in
  `dev/.cairn/model-selection-mapping.yml` — not pinned in this
  vendor-neutral file, so the roster can evolve without amending it.

Refreshed when the team changes.
