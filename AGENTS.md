# AGENTS.md — Cairn

<!-- promises: Gives agents working on Cairn its operational rules and routes them to the developer and Operator guides. Keeps the section heading that the status-vocabulary advisory points readers to. -->

> Operational rules for agents working here. Read this file and the relevant
> artifact/evidence before acting. The deliberation record lives in `dev/`;
> deeper rationale and review procedure live in `docs/methodology/`.

Cairn is a vendor-neutral, Open Science methodology for research teams using AI coding agents. It coordinates through committed files, not a particular model or tool. Cairn builds itself using Cairn.

**Published methodology references.** `docs/methodology/<name>.md` cites Cairn's published methodology. Adopters do not receive that directory; they receive the operative `AGENTS.md` and `dev/` tree.

## Lifecycle and records

Developers follow `dev/agent_collaboration.md` > "Development lifecycle" for statuses, review limits and archive steps. Before you edit for a plan, declare your step (`python dev/tools/intent.py stage --plan <plan> --step <step>`) and claim your files (`python dev/tools/intent.py claim`); then commit your own work, an implementer its changes and a reviewer its review appended to the artifact, folded into the next revision.

## Functional prose

Edit functional prose by exact replacement or patch; never regenerate it. Detail: `dev/agent_collaboration.md` > "Working tree and commits".

## Review

Use `dev/agent_collaboration.md` > "Review rules" and "Review and revise" for review limits, evidence, audience and Maintainer decisions.

## Roles

Name your role before substantive work. Ask the Maintainer if it is unclear. The Maintainer alone sets direction and makes Decisions.

Operators follow `OPERATOR.md`; developers follow `dev/agent_collaboration.md` > "Developer entry". Project run rules in `OPERATOR.md` may add limits and cannot relax these instructions. An Operator edits no tracked file and runs no lifecycle step. Switch to Implementation before changing code, data handling or credentials. If required guidance, authority evidence or a protected check is absent, stop and ask the Maintainer. Do not fetch missing development guidance elsewhere or change anything.

When a task first needs an unrecorded environment entry, ask the human in chat one question at a time. Propose an answer from what you find; record only an answer the human confirms with `python dev/tools/session.py environment set`. An Operator may record a confirmed answer in the untracked per-worktree record.

Before testing in a fresh checkout, initialize the local environment and check it against the project setup instructions.

Plain language is a safety rule: put the conclusion first, define specialist terms, separate what you measured from what you assumed, give numbers with sources, and say which checks you did not run. If you do not understand a change, pause and say so. Rules: Cairn Plain Language in `dev/agent_collaboration.md`. Rationale: `docs/methodology/rationale.md` anchor 17.

## Working tree and commits

Only the Maintainer chooses push targets, approves merges, signs and tags. An agent may execute a local release fast-forward only in an attended run with the Maintainer’s direct approval of the exact commit and destination branch in that agent’s active chat, following Ordered remote actions. The Maintainer executes other merges. An agent pushes only when the Maintainer asks in chat; in Cairn, never `master`, a tag or a force-push. Handoff cleanup needs a chat request that names the artifact and where it lives. Follow `dev/agent_collaboration.md` > "Working tree and commits" and "Ordered remote actions". Never commit a credential, key, token or private data. If one is committed, stop and tell the Maintainer to revoke it; history keeps it.

## Verification

Developers follow `dev/agent_collaboration.md` > "Verification" for required checks, scoped testing, the release check and scientific evidence. Keep independent security checks at their existing triggers.

## Project conventions and protected surfaces

**Finish the agreed useful outcome, with the required assurance, leaving the least continuing burden. Additions earn their keep; deferral does not erase the obligation.** This applies rationale anchor 17 to every design choice.

## Vendor addendum

`AGENTS.md` is tool-neutral. `VENDOR.md` is a thin harness wrapper for tools that need one; harness-specific habits live there. If a client does not load `AGENTS.md` automatically, use an uncommitted client wrapper containing `@AGENTS.md`.
