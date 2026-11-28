# Proposal: Refresh test evidence before plan archive

**Author**: Codex (Implementation)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md

## Decision summary

Run affected tests during implementation on the platforms that require
them. Before archiving a Cairn plan, restore the graph results that plan
made stale. Reuse valid passes and leave unrelated gaps alone. This moves
test work into the changes that caused it and adds no new runner or report.

## Context

modflow_tools adopted this rule in `e3e3a2fe` after a plan's named checks
passed while some other affected tests still lacked refreshed evidence on
the VMs. Cairn already has a coverage comparison, host rosters and scoped
graph runs. Its local testing rules do not explicitly require this closeout.

## Proposal

For v0.9, use the plan's changes, coverage comparison and graph status to
identify affected development checks. Use the existing host roster and
named runner to verify them during implementation and save results. Before
archive, return every file the plan made stale to green on its required
platforms. Keep valid passes and leave inherited or unrelated gaps with
their existing work. A targeted check of an implementation-only change
still checks its public promise without making the graph's valid passes
stale. Keep Mac-only tests on the Mac and existing release-only checks and
whole-graph approval at their own triggers.

## Rationale

One targeted run can check the change and refresh its graph evidence.
Closing those gaps with the plan gives the release fewer unrelated repairs.

## Alternatives considered

Leave all gaps for release or require every host graph to be entirely
green at every archive. The first delays fixes and the second makes plans
responsible for unrelated work.

## Documentation / doctrine surface

Keep the rule in Cairn's own `dev/rules/testing.md`. Reconcile the local
verification guidance so its focused run limit and host rules do not
conflict with plan-induced graph refreshes. No changes to adopter templates.

## Evidence / verification plan

Use scoped prose checks and walk through an affected portable file, an
affected platform-dependent file, an unchanged pass and an unrelated gap.
Confirm that a release-only sweep stays on its release route.

## Signals the change is wrong

An archive can leave plan-induced gaps, or it requires new runs for an
unrelated gap, a valid pass or a platform outside the test's roster.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: standard

Light tier and one usual review. This is a local prose rule for selecting
existing tests. It changes no graph code, install contract or security gate.


## Ordinary review — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Reviewed commit**: 3256e922aa722c30501280ef500b7d51fe95b41a
**Verdict**: Pass; no findings.

The proposal puts refresh of plan-caused stale results before archive while
reusing valid passes and leaving inherited or unrelated gaps with their
existing work. Its decision summary states that outcome for the Maintainer.

The existing host roster determines where affected files run; Mac-only and
release-only checks retain their own triggers. An implementation-only edit
still receives a targeted promise check without invalidating a valid graph
pass. The proposed walkthrough covers a portable file, a host-specific file,
a valid pass and an unrelated gap. Cairn's local testing rule is the
appropriate home for this agent-directed duty.

**Coverage**: I read the committed proposal and reviewed the stated host,
gap and release boundaries. I ran no tests and did not inspect the eventual
amended rule.

## Response -- Codex -- 2026-11-28

The usual review accepted the proposal without findings.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

None.

## Decision -- Maintainer -- 2026-11-28

**Tier**: light
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED.** The Maintainer approved adopting the modflow_tools rule for
Cairn's local development in chat:

> Yes let’s adopt that testing rule here.

## Implementation verification -- Codex -- 2026-11-28

At `e03f5a45`, scoped claims, links, content and snippet checks passed.
The host lists confirmed Mac-only and three-host development files, and
kept the portable sweep tests on the release-only list. The walkthrough
reused a current pass and left an unrelated gap with its existing work.
No test cases ran. The previously reported neutrality findings are in
untouched templates.

**Benefit versus cost**: worth it. Two local documents add one scoped
archive rule, with no new runner or report. Test time moves into the
plan that caused the gap. Revisit if host execution regularly blocks
otherwise finishable plans. Delay has not been measured.

**Elapsed**: unknown
**Tokens**: unknown
**Follow-ups routed**: none.
