# Proposal: Narrow whole-file test guards and cap routine runs

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Decision summary

Review whole-file test guards across Cairn and narrow them to the existing
function guards wherever the test checks particular functions. Keep a
whole-file guard for a genuine file-level contract or file input. Before
an ordinary run starts more than ten test files on a host, show the scope
and ask for approval. Plans still restore the results they make stale.
The promise graph keeps its existing declarations and selection rules.
Recommend doing this before the v0.9 graph refresh.

## Context

Changing the skill-copy routing promise selected 56 files. A guard on
the entire installer selected 49, including link-check and Meter tests.
Existing caller selection added seven more. This proposal addresses the
whole-file declarations across the tree. [Selector](../../../dev/tools/test_graph.py) · [Skill-copy entry](../../../install/_scaffold/install.py)

The existing guard parser finds 685 whole-file entries across 142 test
modules. Of these, 487 point at tracked Python files. A file can appear
in several test modules. The audit will establish which entries can
be narrowed.

Cairn's focused-check guidance allows at most five other test files.
Pytest refuses more than 40 files per unapproved invocation after
collection, and the graph checks approval before launching the whole
applicable graph. A large partial graph can still start. [Verification](../../agent_collaboration.md#verification) · [Pytest guard](../../../tests/conftest.py)

## Proposal

1. **Review every whole-file guard.** Inventory file path entries in
   tracked tests across Cairn using the existing guard reader or coverage
   tooling. Trace each entry to what the test exercises or reads. Use
   existing qualified function names for tests of function behavior, such
   as `install._scaffold.install.fan_out_skills`. Reserve a whole-file
   guard for a module-wide contract, a file consumed as data, or a test
   of the file as an artifact. The promise stays in the function or module
   that owns it. Keep the existing caller and document-selection rules.

2. **Narrow verified guards.** Change a declaration only after identifying
   the function or input that the test depends on. Before removing an
   affected guard, map protected, refusal and native cases to their
   replacement guard or existing independent trigger. Leave a guard in
   place when its actual dependency cannot yet be established. Use the
   existing graph rules to reevaluate the affected files and reuse valid
   passes. Newer applicable failures and unreadable declarations keep
   their existing treatment.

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

A qualified function guard follows the public behavior the test exercises.
A broad guard on the installer can make a plan refresh tests for unrelated
behavior. Ten leaves room for a moderate closeout and gives the team time
to inspect a larger selection before it starts.

## Alternatives considered

Fix only the installer guards and keep the 40-file threshold. That would
reduce the known hotspot while leaving other broad guards and large
partial launches in place. Naming individual promises within a function
would add identifiers that could drift from the code and tests.

## Documentation / doctrine surface

Update [Cairn's local testing rule](../../rules/testing.md#link-the-check-to-what-it-guards)
so new and revised tests default to qualified function guards for code.
Use a whole-file guard only when the test checks a file-level contract or
depends on the file itself as input or as an artifact. Change the existing
run guidance and affected test declarations. Preserve the certifying-run
selection rule, release procedure and adopter-shipment decision.

## Evidence / verification plan

Account for the existing whole-file guards through the audit. Compare the
skill-copy selection before and after with a read-only replay. Keep the
genuine copy checks and a representative test that actually depends on a
whole file. Distinguish remaining caller selections from whole-file guards.
Use small public command fixtures for ten files allowed, eleven refused
before execution, a valid approved scope, and resume and parallel paths.
Reuse the broad-run tests for direct pytest. Run focused checks only.

## Signals the change is wrong

A broad guard remains where its actual function dependency is known, a
required guard disappears during audit, or launches exceed the limit
without approval.

## Scope delta

**Scope delta**: expanded to evaluate whole-file guards across Cairn, at
the Maintainer's direction. The narrower guard declarations use the
existing graph. The earlier draft's changes to inferred caller and
Markdown selection are withdrawn. **Disposition**: accept. The archive
rule, approval limit and independent release checks stay in scope.

## Assurance path

**Assurance path**: high-assurance

The proposal changes guard declarations, including protected tests, and
the pytest launch limit. Ordinary and Security Reviews check preservation
of required coverage, existing failures and independent release controls.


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

## Scope clarification -- Maintainer chat -- 2026-11-28

> I don’t know about the selection based on exact promises. That would require a promise naming scheme and let things get out of date easily. We already evaluated this when designing the promise graph. Instead we just need guards to be on functions unless they genuinely are whole file.

> So basically make this evaluating the whole file guards in the tree and narrowing them wherever possible. I like the other parts.

The audit now covers the tree. The function and file guard syntax stays.
The added review scope is the tree-wide audit, including how changes to
protected guard declarations retain coverage.


## Added-scope ordinary review — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Reviewed commit**: df2f4b3f967bf0d6f62fb21f1ba2345b20053eb3
**Verdict**: Pass; no findings.

The expanded audit inventories whole-file guards in tracked tests across
Cairn and traces each to the behavior or input it checks. It narrows known
function dependencies using existing syntax, retains genuine module and
artifact guards, and leaves unresolved dependencies in place. Protected,
refusal and native cases need a replacement guard or independent trigger
before removal. The audit must account for the inventory and replay the
known hotspot, so its result can be assessed without assuming every guard
should narrow.

My first review found a changed direct-caller selection obligation. The
revised scope withdraws that change and preserves the existing rule; this
added audit does not need new promise identifiers. The amount of tracing
work is unknown until the inventory is made.

**Coverage**: I read the revised committed proposal and my earlier review.
I ran no tests and did not independently inventory the guards. The unchanged
approval cap is outside this added-scope review.

## Security Review of added scope — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `df2f4b3f967bf0d6f62fb21f1ba2345b20053eb3`
**Tier**: Security Review
**Verdict**: Accept

**Should this happen as framed?** Yes. Items 1 and 2 keep actual file
inputs and module or artifact contracts at file scope, and require an
established dependency before narrowing a guard. Protected, refusal and
native checks must have a replacement guard or an existing independent
trigger. The audit should retain that mapping as evidence.

**Best alternative.** Keep an existing whole-file guard whenever the
actual dependency is unresolved. Item 2 already requires that fallback.

**What would show it wrong?** A protected check missing its former coverage
without a mapped replacement, a file fixture losing its input guard, or
a newer applicable failure becoming green during reevaluation. Item 2
preserves existing handling for newer failures and unreadable declarations.

**Coverage.** Static read of the added scope and the first Security Review.
The launcher cap and independent release paths were outside this pass.
No implementation review or tests. Elapsed and tokens unknown.

## Response to added-scope reviews -- Codex -- 2026-11-28

Both reviews accepted the tree-wide audit without blocking findings. The
plan will verify changes against the tests' own dependencies and preserve
existing protection or its exact replacement. The existing guard parser
supplied the Context inventory without starting tests. The approval
threshold and the plan archive rule retain their previous scope.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

Withdraw the earlier draft's changes to inferred caller and Markdown
selection. The Maintainer directs a change to guard declarations using
the existing graph.

## Decision -- Maintainer -- 2026-11-28

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED.** The Maintainer approved the revised proposal in chat:

> I accept the proposal as revised. Please proceed
