# Proposal: Use release spot checks for quality control

**Author**: Codex (Implementation)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Target**: v0.9
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Keep the 10 percent shuffled spot check on each platform. Fix failures and
rerun the affected check. The green graphs supply the test evidence. Remove
the separate spot-check record and the release guide's requirement to match
commit IDs across test results. This changes release guidance only.

## Context

The [shuffled spot-check decision](archive/2026-11-28-codex-shuffled-release-spot-check.md)
requires three fresh result records after every candidate change. The graph
already checks whether earlier test results still apply to the release inputs.

## Proposal

Update the v0.9 cut instructions, certifying and testing rules, security
checklist and provenance cross-reference. Run the existing serial 10 percent
command on Mac, Linux and Windows as part of each cut. A failure must be fixed
and the affected check rerun. A new commit alone does not restart passing spot
checks or require new test records. Confirm each host's required graph is green
for the release inputs and fill named gaps. Keep the exact commit binding
for the independent release security scans and signing, tag and ZIP checks.

## Rationale

Each platform still looks for order-dependent failures. The graph verifies
the evidence already available, so the cut can avoid repeated tests and
duplicate reports.

## Alternatives considered

Keep all three exact-commit spot records. This keeps proof of precisely when
each sample ran, at the cost of repeating the samples after unrelated edits.

## Documentation / doctrine surface

The release procedure owns the cut. The security and provenance pages point
to it. The certifying and testing rules distinguish graph evidence from
quality control.

## Evidence / verification plan

Read the amended cut from an operator's perspective. Verify it calls for a
sample on each host and a rerun after failure, can finish after an unrelated
late edit without resampling, and still calls for the graph and independent
security and publication checks. Run the scoped prose gates.

## Signals the change is wrong

An operator can skip a platform or pass a failed spot check, is asked to save
separate spot evidence, or can release with a graph gap or mismatched scan
and tag commits.

## Scope delta

**Scope delta**: degraded. Supersedes the earlier requirements to save spot
records and to rerun every sample when the candidate commit changes. The
three required samples and failure repair stay in scope.

## Assurance path

Light, with one usual review. The implementation is prose-only and does not
change test runner, scanner, signer or verifier behavior. No new outside
input or change in signing authority.
