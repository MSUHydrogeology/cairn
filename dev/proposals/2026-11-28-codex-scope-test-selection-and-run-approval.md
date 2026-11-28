# Proposal: Select tests for the promise that changed

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Decision summary

Make a changed function promise select the tests that guard its behavior.
Use whole-file guards only when a test checks a file-level contract or
consumes the file as data. Before an ordinary run starts more than ten
test files on a host, show the scope and ask for approval. Keep the rule
that plans restore the results they make stale. This adds no report,
approval record or new type of guard. Recommend doing it before the v0.9
graph refresh so over-selection does not drive that run.

## Context

Changing the skill-copy routing promise selected 56 files. A guard on
the entire installer selected 49, including link-check and Meter tests.
Tracing callers added seven more, including a test of how upgrade
handles a retired document. A newly added release README also selected
45 files through inferred name matches. These associations can make a
small plan responsible for an unrelated run. [Selector](../../dev/tools/test_graph.py) · [Skill-copy entry](../../install/_scaffold/install.py)

Cairn's focused-check guidance allows at most five other test files.
Pytest refuses more than 40 files per unapproved invocation after
collection, and the graph checks approval before launching the whole
applicable graph. A large partial graph can still start. [Verification](../agent_collaboration.md#verification) · [Pytest guard](../../tests/conftest.py)

## Proposal

1. **Match the guarded outcome.** For a changed function promise, use
   the existing exact symbol guards. Send inferred caller, import and
   ambiguous legacy guard links to the existing coverage report for
   focused verification. A caller test qualifies for automatic selection
   when its guard includes the changed behavior. Reserve a source file
   guard for a real module-level promise or a test that consumes the
   whole file as an artifact. Use a directory guard only for a test of
   that collection. Apply exact guards to regular Markdown additions,
   removals and moves as well as edits. Keep the existing handling for
   unreadable inputs, changed tests and fixtures, and newer applicable
   failures.

2. **Migrate the guards that matter.** Trace the high-fan-out installer
   guard to each test's assertions. Replace incidental whole-file
   coverage with exact owner symbols or actual input paths. Keep
   genuine skill-copy checks at install, upgrade and session start.
   Before dropping an affected guard, map protected, refusal and native
   cases to an exact replacement guard or their existing independent
   trigger. Keep unresolved affected evidence ineligible. Use the same
   migrated relationships for saved passes and newer failures. An
   applicable newer failure stays open, and unreadable declarations
   remain unverified. Limit changes to guards implicated by the audit.

3. **Ask before a broad run.** Keep the focused-check guidance. Require
   Maintainer approval above ten distinct test files per host for
   ordinary development or plan closeout. Include planned checks and
   retries in the same scope. Before each launch, count distinct files
   already launched or requested in its scope, including environment
   checks, conditional follow-ups and resumed work. Preview and refuse
   the larger scope before starting it. Match approval to the exact
   host and file list in the existing plan or task record, including on
   resume. One approval can cover the named scope across batches.
   Splitting work does not waive it. Direct pytest must establish its
   scope and any approval before collecting test modules. If the scope
   cannot be bounded, name the files or get approval. Keep higher
   limits on their existing validated release routes, including the
   40-file named certification ceiling and the release spot checks.

## Rationale

The archive rule works when the graph can distinguish likely impact from
proven coverage. A cap gives the team a chance to inspect an unusually
large selection before it spends host time. Ten leaves room for a
moderate closeout while catching work well below the existing broad-run
guard.

## Alternatives considered

Keep the limit at 40 and only clean up the installer guards. That helps
the current example but still allows broad partial launches and future
whole-file guards. Use only a mechanical limit without fixing selection.
That converts false positives into approval requests and leaves plans
stuck.

## Documentation / doctrine surface

Update Cairn's local testing and certifying-run rules and graph and pytest
guidance. Preserve the release procedure and the graph's adopter-shipment
decision.

## Evidence / verification plan

Use a read-only replay of the skill-copy change to compare actual selected
files and explain real gains or losses in coverage. The replay must keep
genuine copy tests and exclude unrelated consumers. Verify a retained pass
for an unrelated function, a real exact-file dependency and unreadable
input. Use small public command fixtures to check ten files allowed,
eleven refused before execution, a valid approved scope, and the existing
resume and parallel paths. Reuse the broad-run tests for direct pytest.
Run focused checks only.

## Signals the change is wrong

An unrelated function promise invalidates a passing whole-file guard, a
test that checks the changed outcome stays green without applicable
evidence, or a group of launches exceeds the limit without approval.

## Scope delta

**Scope delta**: degraded relative to the accepted automatic direct-caller
selection rule. Request the Maintainer's allowance to use inferred caller
links as review candidates. Keep automatic selection for verified affected
behavior through exact guards. The before-archive rule and independent
release checks stay in scope.

## Assurance path

**Assurance path**: high-assurance

The proposal changes how protected test evidence is selected and how
the pytest guard refuses a launch. Ordinary and Security Reviews check
that a narrower selection preserves required checks, existing failures,
and the separate release controls.


## Ordinary review — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Reviewed commit**: ea76126b7be65a72556da6a319e7aba0cf36a3bf
**Verdict**: Revise; one blocking finding.

The proposal pairs more precise promise selection with approval before a
broad run, so the archive rule can remain without making a plan run clearly
unrelated tests. Its summary gives the Maintainer the intended outcome and
limit. The replay and bounded command fixtures can expose selection and
approval mistakes without a full suite.

**Blocking — changed caller obligation.** `dev/rules/certifying-runs.md`
says a changed promise also selects direct callers' guards. The proposal
moves inferred caller links to a report unless the guard includes the
changed behavior, yet says scope is preserved. State that loss in the scope
delta and decision summary, explain the replacement and its limit, and seek
the Maintainer's explicit allowance; alternatively preserve automatic direct
caller selection. This makes the changed obligation reviewable.

The ten-file threshold counts planned checks, retries and conditional
launches, and retains release and security triggers. The implementation plan
must make the cross-batch count and approval usable without creating a way to
reset the scope by splitting work. Runtime and human approval burden are
unknown until the proposed replay and fixtures.

**Coverage**: I read the committed proposal and the direct-caller rule. I ran
no tests and did not audit the selector or approval implementation.

## Security Review — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `ea76126b7be65a72556da6a319e7aba0cf36a3bf`
**Tier**: Security Review
**Verdict**: Revise

**Should this happen as framed?** Yes once the migration and launch
boundaries below are explicit. Narrowing incidental selections preserves
useful receipts when the remaining guards still cover the required behavior.

**Best alternative.** Keep existing selection for an affected guard until
its replacement or independent trigger is identified. That preserves the
current evidence boundary while the limited migration proceeds.

**What would show it wrong?** A protected refusal losing its required check,
a newer applicable failure becoming green through migration, or an ordinary
launch exceeding the cumulative approval scope.

1. **Blocking — migrated evidence.** Add after item 2: “Before dropping an
   affected guard, map each existing protected, refusal and native case to its
   exact replacement guard or its existing independent trigger. If the
   mapping is unresolved, keep the affected evidence ineligible for a passing
   verdict. Re-evaluate retained receipts and newer failures using the same
   migrated relationships. Preserve applicable newer failures and the
   existing conservative handling for unreadable declarations.”
2. **Blocking — enforce scope before execution.** The current `_refuse_broad_run_if_warranted`
   acts on collected items. Add to item 3: “Before a graph child starts,
   count distinct files across the requested scope, including possible
   canaries and conditional follow-ups and files already launched under a
   resumed scope. Bind approval to the host and exact file set in the
   existing plan or task record and match it on resume. Higher release
   limits apply only through the existing validated routes. The direct
   pytest guard must establish scope and approval before collection imports
   test modules.”

**Coverage.** Static read of the proposal, existing broad-run guard, graph
approval and failure references, and certification and protection rules.
No tests or implementation review. Elapsed and tokens unknown.

## Response -- Codex -- 2026-11-28

Accept the ordinary finding. The scope delta names the earlier automatic
caller selection this proposal asks the Maintainer to replace. The
certifying-run rule will match that decision if accepted.

Accept both Security Review findings. Named replacement guards or existing
triggers must account for protected checks. Unresolved relationships stay
unverified. The approval covers an exact host and file scope, including
continuations, and direct pytest must bound the run before it collects test
modules.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

The acceptance scope now explicitly requests replacing automatic selection
from inferred caller relationships. No implementation outcome proposed
here was withdrawn in review.
