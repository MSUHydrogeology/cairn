<!-- cairn-internal-ref-allow: docs/methodology/lifecycle.md docs/methodology/proposals.md docs/methodology/plans.md docs/methodology/dual-review.md docs/methodology/session-routines.md docs/methodology/roles.md reason=docs/methodology/ citation convention -- a doctrine reference is a citation to Cairn's published methodology, not an installed local file (see templates/core/AGENTS.md, "Where docs/methodology/ references resolve") -->
# The lifecycle contract

<!-- promises: Defines the lifecycle status transitions and the actor responsible at each transition. -->

This page records the historical design of a machine-readable lifecycle
contract. Its checker and planner were retired; current lifecycle authority is
in the installed instructions and proposal and plan templates, and reviewers
judge their records. The material below explains the former design rather than
claiming an active attestation gate.

## The authority contract — the safety boundary

A tool may **mechanize the assembly, the gates, and the formatting**; it
must **never mechanize the judgment**. This boundary is what lets
mechanization *serve* the deliberation instead of eroding it, and it is
stated here as a contract, not an aspiration:

1. **Structural attestation, not authenticity.** A tool **attests the
   structure and presence** of an authority-bearing artifact — a
   blockquote is present, visually isolated, and matches the commit
   message — and reports a *missing or malformed* one. It **never
   confirms authenticity**: a local tool has no access to the harness's
   chat or system logs, so it cannot know whether a quoted authorization
   was truly given. The **committing harness/operator remains the sole
   guarantor** that the quote is real. The tool reports a missing
   attestation; it never asserts a valid one.
2. **Infer, validate, quote — never invent.** A tool may **infer**
   structural state from committed artifacts, **validate** attestations
   those artifacts carry, and **quote** authority-bearing inputs. It may
   **not invent** them: it never authors a disposition, a finding, or an
   authorization.
3. **A status flips only on a machine-verifiable precondition.** When the
   documentary precondition for a transition is absent, the tool reports
   the **missing attestation** rather than guessing the transition is
   legal.
4. **The visible pause is preserved.** Mechanization prepares and quotes;
   an agent or the Maintainer owns the transition. The tool's output is a
   *proposal* — a scaffold and a manifest of what would change — not a
   mutation and not a commit.

The retired checker/planner was designed to honor this contract: it
**reports and proposes; it does not write the corpus and does not
commit.** Any future mutating arm is a separate, separately-reviewed
privilege (see [`lifecycle.md`](lifecycle.md) and the proposal that
defers it); this contract governs what such an arm would have to honor,
but the read-only program neither needs nor claims that privilege.

## Identity: AI reviewer vs. human authority

Several preconditions turn on *who* authored a section — a review is
authored by a reviewer (an AI agent or a human), but a **Decision** is a
**Human Maintainer** authority. The contract distinguishes them by an
**extensible, vendor-neutral identity model**, never a closed enum:

* The author token is parsed generically from the section header
  (`## Review -- <name> (<role>) -- <date>`), preserving the real
  identity (`Codex`, `Claude`, `Antigravity`, `Gemini`, a future agent). <!-- vendor-ok: example author identities the parser preserves -->
* Classification is **three-way and positive**, never a denylist
  residual: an identity is **known-AI** (on an allowlist/registry of AI
  agent identities), **known-human-Maintainer** (on a *project-owned
  Maintainer allowlist*), or **unknown**. Both lists are extended by
  configuration, never a code edit — the same open posture as the
  tier-to-model mapping the `model-selection` module seeds at
  `dev/.cairn/model-selection-mapping.yml`.
* **Humanity must be proved, never assumed.** A denylist alone cannot
  establish human authority — a novel, renamed, or local agent identity
  would launder into a "residual human." So a terminal **Decision**
  authored by an **unknown** identity is a *structural violation* (the
  project has not declared that Maintainer), **not** a silent human
  pass. The AI registry stays fail-*safe* (a missing entry never
  reclassifies a known AI as human); the Maintainer allowlist is its
  deliberate inverse, fail-*closed* (no configured Maintainer ⇒ no byline
  can be confirmed human).

This forecloses the failure mode where any non-allowlisted agent
(`Antigravity`, `Sage`, a future or renamed identity) is misread as the <!-- vendor-ok: example of a non-allowlisted agent identity -->
human Maintainer, which would corrupt both authorship checks and the
human/AI split the Decision authority depends on. None of this
authenticates the quoted authorization — the tool attests *structure*;
the committing operator guarantees the quote.

## The proposal state machine

```mermaid
flowchart LR
    AR["awaiting-review<br/>(a reviewer holds it)"] --> AD["awaiting-decision<br/>(the Maintainer holds it)"]
    AR --> RV["revising<br/>(the author holds it)"]
    RV --> AD
    RV -. Maintainer added scope .-> AR
    AD --> ACC["accepted"]
    AD --> REJ["rejected"]
    AD --> SUP["superseded"]
```

| Transition | Authority | Machine-verifiable preconditions |
|---|---|---|
| → **awaiting-review** | author | the file exists under `dev/proposals/`; carries the house front-matter (`Author`, `Date opened`, `Status: awaiting-review`) and the opening sections (context, the change, alternatives, evidence/verification plan, signals-it-is-wrong); a mandatory `Plan review:` line is present. |
| awaiting-review → **revising** | a reviewer (AI or human), **not the author** | a `## Review -- <reviewer> ... ` section is appended; its author token is **not** the proposal's author (reviewer-authorship); operative sections may be revised in place; earlier versions remain in git history, and the review is its own commit. |
| revising → **awaiting-decision** | author | the author revises operative proposal sections in place, removes the review, adds its entry to the `**Reviews**:` header line (the commit that added the review) and records one outcome per finding under `## Review outcomes`, which no later edit changes. The current `### Withdrawn / superseded commitments` ledger records replacements and withdrawals. The revision carries the proposal to the Decision; it returns to `awaiting-review` instead **only when the Maintainer added scope** (material the review never saw), and only that material gets the round. |
| awaiting-decision → **accepted** | **Human Maintainer** | a `## Decision -- <Maintainer> ... ` section is appended that (a) is authored by the human Maintainer identity, (b) **quotes an authorization verbatim** in an isolated blockquote, (c) is **Decision-only** — the commit adds this section and sets the `**Status**` line to `accepted`, and changes nothing else, so one `git diff` shows it; the flip belongs in the same commit because it is checkable only once the Decision exists, and a separate Status commit would leave a proposal with a Decision that still reads `awaiting-decision`, and (d) does **not** archive the file (an accepted proposal stays in `dev/proposals/`). |
| awaiting-decision → **rejected** / **superseded** | **Human Maintainer** | as **accepted**, except the Decision commit sets the `**Status**` line to `rejected` or `superseded` and **also** archives the file (moves it to `archive/`). |

**Per-type rules made explicit** (the checker validates structure +
presence; the operator guarantees authenticity):

* **Decision is Decision-only and quotes verbatim.** The tool attests
  that a Decision section carries an isolated authorization blockquote
  and that the staged change is the Decision section plus the one `**Status**`
  line (and, for a rejected or superseded Decision, the archive move). It never
  authors the disposition or the quote.
* **A review carries reviewer-authorship.** A generated review scaffold
  carries **no reviewer attribution** — the reviewer fills their own
  identity; the tool never attributes a review to an agent that did not
  write it.
* **Reviews fold; Decisions append.** A review is an *appended* section in its
  own commit. The revision that answers it removes it, names its commit on the
  `**Reviews**:` line and records outcomes that no later edit changes. A Decision
  section is appended and never modified. A review that needs no revision stays in
  the file, and claim-marker maintenance on it — the one bounded exception — is
  defined in [`lifecycle.md`](lifecycle.md) and is not a lifecycle transition.

## The plan state machine

```mermaid
flowchart TD
    APR["awaiting-plan-review<br/>(a plan reviewer holds it)"] --> RVP["revising-plan<br/>(the author holds it)"]
    APR --> RTI["ready-to-implement<br/>(the implementer holds it)"]
    RVP --> RTI
    RTI --> IMP["implementing<br/>(the implementer holds it)"]
    IMP --> ACR["awaiting-code-review<br/>(a code reviewer, never the implementer)"]
    ACR --> RVC["revising-code<br/>(the implementer holds it)"]
    ACR --> RTA["ready-to-archive"]
    RVC --> RTA
    RVC -. further pass the caps allow .-> ACR
    RTA --> ARC["archived"]
```

| Transition | Authority | Machine-verifiable preconditions |
|---|---|---|
| → **awaiting-plan-review** | author | the plan-open commit creates the plan **and** archives the source proposal (the source proposal moves to `archive/` in this commit); the plan carries the mandatory `Plan review:` line. A `not required(<rationale>)` plan opens instead at `ready-to-implement`, or at `implementing` when the opening commit carries the implementation evidence. |
| awaiting-plan-review → **revising-plan** | author | plan-review findings are applied in place; that carries the plan to `ready-to-implement` (next row). The plan review has one round. Revising the plan during implementation changes no status. |
| → **ready-to-implement** → **implementing** | author | for a review-required plan, a plan-review section **matching the declared obligation** has landed and the plan-open and first-implementation commits are **distinct**; for a `not required` plan, execution may combine with plan-open (fast multi-stage). |

**The plan review is a fresh-context, one-round pass, always.** A plan
whose surface calls for security treatment declares `Plan review:
required(Internal + Internal Security Review)`, an obligation of **two**
distinct passes, met only by a second `## Plan review` pass whose
`**Obligation**: Internal Security Review` line matches it — never by a
record headed `## Security review (...)`, which is not a pass at all; an
ordinary Internal pass against that declaration leaves the obligation
**unmet**. No tool reads that line: reviewers and the Maintainer do. Code
review's floor is unchanged and independent of this: **not the implementing
agent**. History: a plan whose header still declares the retired external
tier is read as written, never rewritten or warned. Full contract in
[`dual-review.md`](dual-review.md) > "Plan review is Internal, always".
| implementing → **awaiting-code-review** → **revising-code** | a reviewer, then the implementer | a code-review pass section is appended in its own commit and folded into the revision that answers it; the reviewer is **never** the implementing agent. Findings move the plan to `revising-code`; the implementer's answer carries it to `ready-to-archive`, and back to `awaiting-code-review` **only for a further pass the caps allow**. |
| awaiting-code-review *or* revising-code → **ready-to-archive** → **archived** | author | **the plan-archive precondition holds: a code review has occurred** (the archive commit is distinct from the implementing commits); **and** every explicitly-deferred follow-up carries a recorded disposition in an auditable `Dispositions: …` block (the older `Follow-ups migrated to: …` spelling stays valid), presented as one batch at archive-preparation, with any `defer` carrying the Maintainer's quoted authorization; the loop-fidelity sign-off names the implementing commit and the governing Revised section. |

A plan is a working document: revise it in place as the work goes. Status,
progress markers, commit hashes and verification notes update in place.
A review is committed on its own and folds into the revision that answers it;
decisions append and are never edited. The published plan method specifies the metadata fill, records and advisory reader boundary.

## What is machine-verifiable vs. human-owned

The boundary the checker must respect, restated operationally:

* **Machine-verifiable (the tool reports / scaffolds):** the current
  `Status:`, the set of legal next transitions from it, the *structural*
  presence/absence of each transition's documentary precondition (a
  Review section exists; a Decision carries an isolated blockquote; the
  plan-archive review section is present; an accepted proposal has not
  been edited in place), and a *proposed* house-format scaffold for a
  chosen transition.
* **Human-owned (the tool never produces):** the disposition itself, the
  content of any review finding, and — above all — the **verbatim
  authorization** a Decision quotes. The tool reports that an attestation
  is *missing or malformed*; it never asserts one is *valid*, and it
  never authors one.

When a precondition is structurally absent the tool reports the **missing
attestation** and declines to present the transition as ready — it never
guesses a transition legal to be helpful.

## Adaptation

This contract is the executable face of the lifecycle, which is part of
Cairn's **invariant kernel** ([`lifecycle.md`](lifecycle.md) >
"Adaptation"). What scales with the team is the *staffing* of the review applied
within it (see [`dual-review.md`](dual-review.md)), not the state machine.
The former checker is retired. Teams follow their installed instructions and
templates, and reviewers assess the records.
