# Proposal: Use release spot checks for quality control

**Author**: Codex (Implementation)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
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


## Ordinary review — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Reviewed commit**: 2d1dd602034a01b83669370891815bf1c586c90b
**Verdict**: Pass; no findings.

The proposal keeps one shuffled check on each host as quality control,
requires repair and rerun on failure, and uses green graphs for test
evidence. It removes separate spot records and repeated checks triggered
solely by a new commit. The decision summary is clear for the Maintainer.

The cut procedure remains the operator's authoritative home. Scope retains
exact commit binding for independent security scans, signing, tag and ZIP
checks; those records remain separate from graph evidence. The degraded
scope names the earlier records and automatic reruns being superseded.
The proposed walkthrough checks the three-host trigger and failure path.

**Coverage**: I read the committed proposal and reviewed its scope and
audience. I ran no tests and did not inspect the eventual amended procedure.

## Response -- Codex -- 2026-11-28

The usual review accepted the proposal without findings.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

None in this review. The proposal's Scope delta names the earlier
commitments this Decision replaces.

## Decision -- Maintainer -- 2026-11-28

**Tier**: light
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED.** The Maintainer directed this change in chat:

> Let’s just have the spot checks be part of the plan, but there’s no need for evidence. If the spot checks turn up a failure we fix it and rerun. The graph certification is the evidence. The spot checks are assurance and QC

> And remove the exact commit statement. Green graphs are the evidence we need

## Implementation verification -- Codex -- 2026-11-28

At `091f036c`, the walkthrough confirmed all three host samples, a rerun on
the affected host after failure, green graphs as the test record, and no
test-result commit matching. The release scans still name the commit that
will be pushed and signed. Command snippets are unchanged. Scoped claims,
links, and content checks passed. The neutrality gate found five existing
vendor-name findings in three untouched templates. No native tests or
release scans ran for this prose change.

**Benefit versus cost**: worth it. The five updated guides remove a duplicate
release record and the blanket three-host rerun. No new recurring step or
code. Revisit if the samples find a recurring class of failure the graph
does not guard. No release timing was measured.

**Elapsed**: unknown
**Tokens**: unknown
**Follow-ups routed**: none.
