# Choose Cairn's initial Consumer must-stay rules

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Give the Consumer three rules it cannot remove when it looks for redundant guidance and tests after a release.

The rules protect Maintainer authority, stop operators when required evidence is missing, and keep secrets out of Git. The Consumer can still consider redundant tests under the checks and reviews already accepted. Changing the list takes a Maintainer Decision.

## Context

The accepted November 21 Consumer proposal reserves the initial must-stay list to the Maintainer. The post-tag procedure is ready. The first live pass still needs that list and the four accepted safeguards.

## Proposal

Approve these initial entries for Cairn's own protected list:

1. Preserve the Maintainer's right to make Decisions, choose push targets, sign, re-anchor, merge and tag, and the requirement for a recorded order before an authorized push or remote handoff cleanup. Source: `AGENTS.md`, “Roles” and “Working tree and commits.”
2. Preserve the Operator stop when required guidance, authority or a protected check cannot be established. Source: `OPERATOR.md`, “Stops.”
3. Preserve the rule against committing credentials, keys, tokens or private data, and the requirement to stop and alert the Maintainer for revocation if that happens. Source: `AGENTS.md`, “Working tree and commits.”

The list protects the stated obligations across their current routes and installed equivalents. It does not protect specific wording. Designate no additional test as permanently exempt on day one. Existing protected tests still require their current Security Review before any allowed change, and every promise still needs a passing public check. Maintain the accepted protected-page and four-check implementation scope; no live pruning is part of this Decision.

## Rationale

These three obligations preserve the boundaries the Consumer is least able to judge from a comparison of speed or quality on a small task. The short list leaves routine wording, evidence and workflow improvements available.

## Alternatives considered

Start with an empty list and rely on ordinary Security Review. That gives the Consumer more discretion over authority and credential rules. Listing every current protected test would freeze implementation choices already governed by Security Review and the public-promise check.

## Documentation / doctrine surface

Put the list in `dev/must-stay.md` and register it in the existing protected-surface rule when implementing outcome D. The published release guide and installed instructions need no further change for this Decision.

Proposed paths:
- `dev/must-stay.md`

## Evidence / verification plan

### Tests required

The list itself needs no wording pin. The accepted outcome D checks stay required, including refusal if a sweep changes the protected list or loses an obligation.

### Examples / smoke checks

A Consumer can suggest combining two equivalent non-protected checks when the promise remains covered and required reviews pass. A proposal to remove the stop for missing authority cannot come from the Consumer.

#### Security preflight

The list is controlled by the Maintainer and read by the post-tag process. The accepted changed-controls refusal supplies a negative control. The existing release guide names the trigger and the four checks. Proposed list entries are traceable to the named current rules. Existing release keys, approval and credential boundaries remain in force.

### Independent scientific check

N/A. This changes the Consumer's authority, with no scientific computation or data processing.

## Signals the change is wrong

A Consumer pass can change a listed obligation, or the page freezes exact wording or test implementations that satisfy the same public promises.

## Scope delta

Preserved. The Decision supplies the initial list required by the accepted Consumer work. The safeguards, archive retirement and first live pass retain their own prerequisites.

## Assurance path

Usual and Security Review. Implement the approved list with outcome D, then verify it through the existing post-tag safeguards.
