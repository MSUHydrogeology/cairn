# AGENTS.md — {{project_name}}
Written in [Cairn Plain Language 1.1](dev/agent_collaboration.md).

<!-- promises: Installs the operational entry at the project root, selecting starter or full lifecycle instructions for the installed preset. Keeps the section heading that the status-vocabulary advisory points readers to. Holds no one-word placeholder that the installer cannot fill. -->

> **The operational reference for AI agents working on this repository.**
> Read it before work. The deeper *why* lives in
> [`dev/agent_collaboration.md`](dev/agent_collaboration.md) and the `dev/` tree.
>
> Fill marked slots; an unfilled slot is a review finding.

## What this project is

<!-- cairn:slot project-overview -->
(One or two paragraphs: what {{project_name}} is, what it does, and who it is for. The bootstrap drafts this from the Project Profile; the maintainer confirms it. An unfilled slot at first release is a review finding.)
<!-- cairn:end project-overview -->

## Functional prose

Edit functional prose by exact replacement or patch; never regenerate it. Detail: `dev/agent_collaboration.md` > "Working tree and commits".

## The changelog

Use [`CHANGELOG.md`](CHANGELOG.md) to record releases. Its header explains the format and how to handle an existing history.

## Lifecycle and records

Developers follow `dev/agent_collaboration.md` > "Development lifecycle" for statuses, review limits and archive steps.
<!-- cairn:if lifecycle in starter -->
Use the recorded result check for ordinary scientific edits. Open a light proposal for a substantive change within starter scope. Use the guide to reach the full review process before editing a scientific assumption, an acted-on result, or a trust boundary.
<!-- cairn:endif -->
<!-- cairn:if lifecycle in full -->
Before you edit for a plan, declare your step and claim your files with `dev/tools/intent.py` when installed. If it is absent and another session shares the checkout, agree who edits each file before proceeding. Commit your own work, an implementer its changes and a reviewer its review appended to the artifact, folded into the next revision.
<!-- cairn:endif -->

## Review

Use `dev/agent_collaboration.md` > "Review rules" and "Review and revise" for review limits, evidence, audience and Maintainer decisions.

## Roles

Name your role before substantive work. Ask the Maintainer if it is unclear. The Maintainer alone sets direction and makes Decisions.

Operators follow `OPERATOR.md`; developers follow `dev/agent_collaboration.md` > "Developer entry". Project run rules in `OPERATOR.md` may add limits and cannot relax these instructions. An Operator edits no tracked file and runs no lifecycle step. Switch to Implementation before changing code, data handling or credentials. If required guidance, authority evidence or a protected check is absent, stop and ask the Maintainer. Do not fetch missing development guidance elsewhere or change anything.

When a task first needs an unrecorded environment entry, ask the human in chat one question at a time. Propose an answer from what you find; record only an answer the human confirms with `python dev/tools/session.py environment set`. An Operator may record a confirmed answer in the untracked per-worktree record.

Before testing in a fresh checkout, initialize the local environment and check it against the project setup instructions.

Plain language is a safety rule: put the conclusion first, define specialist terms, separate what you measured from what you assumed, give numbers with sources, and say which checks you did not run. If you do not understand a change, pause and say so. Rules: Cairn Plain Language in `dev/agent_collaboration.md`. Rationale: anchor 17 of the published methodology.

## Working tree and commits

Only the Maintainer chooses push targets, approves merges, signs and tags. An agent may execute a local release fast-forward only in an attended run with the Maintainer’s direct approval of the exact commit and destination branch in that agent’s active chat, following Ordered remote actions. The Maintainer executes other merges. An agent pushes only when the Maintainer asks in chat; never a tag or a force-push. Handoff cleanup needs a chat request that names the artifact and where it lives. Follow `dev/agent_collaboration.md` > "Working tree and commits" and "Ordered remote actions". Never commit a credential, key, token or private data. If one is committed, stop and tell the Maintainer to revoke it; history keeps it.

## Verification

Developers follow `dev/agent_collaboration.md` > "Verification" for required checks, scoped testing, the release check and scientific evidence. Keep independent security checks at their existing triggers.

<!-- cairn:slot claim-check -->
(Filled from the `claim-check` default-on module when installed; otherwise write `N/A: claim-check not installed`.)
<!-- cairn:end claim-check -->

When the project selects local verification, the security guide fills this slot. Leave its body empty for the merge.
<!-- cairn:slot security-verification -->
<!-- cairn:end security-verification -->

## Documentation discipline

Route prescription to `AGENTS.md`, deliberation to `dev/`, and description to `docs/`.
<!-- cairn:slot documentation-discipline -->
(Filled from the `documentation-plan` default-on module when installed; otherwise write `N/A: documentation-plan not installed`.)
<!-- cairn:end documentation-discipline -->

## Project-specific conventions

**Finish the agreed useful outcome, with the required assurance, leaving the least continuing burden. Additions earn their keep; deferral does not erase the obligation.** This applies rationale anchor 17 to every design choice.

Search before building; reuse existing code. Name the search in the plan or commit body. High-risk surfaces and added or widened trust boundaries require heavy review. Describe their checks and trust roots here.

<!-- cairn:slot project-conventions -->
(The maintainer fills naming, environment, high-risk surfaces, trust roots, licenses and pitfalls specific to {{project_name}}. An unfilled slot is a review finding.)
<!-- cairn:end project-conventions -->

## Vendor addendum

`VENDOR.md` imports this file with `@AGENTS.md` and holds harness-specific habits for clients that need a wrapper. If a client does not load `AGENTS.md` automatically, use an uncommitted client wrapper containing `@AGENTS.md`.
