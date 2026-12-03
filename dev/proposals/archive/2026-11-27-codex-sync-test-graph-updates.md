# Bring the latest test graph controls into Cairn

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Decision summary

Bring modflow_tools' latest test graph updates into Cairn's own checkout.
Preview work before it runs, resume interrupted runs, and see which tests
explicitly guard a promise. Keep named runs inside the requested files and
preserve newer failures. Check that the process and its workers use the
same versions and locations for the installed packages Cairn watches.

## Context

Cairn's [existing port](../../plans/archive/2026-11-24-port-test-graph.md)
already supports named runs and pass reuse. The
[release graph plan](../../plans/2026-11-24-graph-release-certification.md)
owns the per-platform roster and release receipts.

The modflow_tools handoff identifies its archived plan at `74606320` and
the named-run implementation at `6633a51b`, `cb16345f`, and `4f42e44a`.
It also identifies the earlier preview, resume and environment work
(`d794dbea`, `50ec70d1`, `af93d11d`) and the promise coverage and
selection updates (`224b760b`, `47aa66dd`, `f9e5b690`, `4c47a3e0`).
Cairn already has an unreadable-template failure safeguard at `0db8abf1`.
Compare behavior with the source corrections at `dff73e3f` and `c863c5d0`
and bring across any gap.

## Proposal

- **Preview and resume.** Have the preview and ordinary execution use the
  same launch preparation. Preview runs no tests and writes no graph data.
  Require approval for any ordinary whole-graph launch in that invocation,
  including fallback and resume. Resume a named run only with the original
  tracked file list and applicable environment evidence. Keep older
  compatible graph data readable.
- **Bound named runs.** Reuse Cairn's `run --files` and the upstream early
  and final pytest argument checks. Verify the requested local worker count
  and transport. Recheck tracked paths before launching and publishing.
  Under the existing writer lock, preserve newer applicable failures and
  unrelated verdicts, including across worktrees.
- **Check the environment.** Measure the watched installed packages in Cairn's
  own configuration and compare the controller and worker reports. A changed
  measurement requires the complete applicable environment check. Missing or
  mismatched reports withhold new evidence. An environment check can be due
  while saved passes remain reusable under Cairn's promise rules.
- **Show what guards a promise.** Add read-only `coverage` and `lookup`
  commands to the existing selector for committed and current work. Show
  candidate tests separately from explicit guards and flag ambiguity.
  Follow explicit test, fixture and prose inputs. At implementation handoff
  for edits to graph inputs, read coverage for the change, resolve incomplete
  comparisons, and record the justified named checks for unclear shared setup
  edits. Preserve passes when implementation or template wording changes
  leave the promises and relevant test inputs intact.

Port the missing behavior through the existing runner, selector and plug-in.
Keep Cairn's format-9 store, the shared certifier, the native release adapter,
per-platform roster and exact receipt eligibility. Ordinary runs update
development evidence, and newer applicable ordinary failures can leave
release gaps. Only native certification can establish or replace release
receipts after the existing candidate, exact-case and environment checks.
Integrate in Cairn's own development tools. Adopter shipment remains separate.

## Rationale

The projects already share the core graph behavior. Taking the reviewed
improvements together gives Cairn a consistent path from preview to saved
evidence while keeping the release path and evidence usable.

## Alternatives considered

Copy the whole upstream runner. It would be quicker to import, but would
replace Cairn's release adapter and host-specific receipt rules.

## Documentation / doctrine surface

Update the [testing rules](../../rules/testing.md) and existing graph help and
test guide for the new commands and any changed verification steps.

## Evidence / verification plan

### Tests required

Use focused checks of the public graph promises. Verify a preview leaves
the store unchanged and predicts the launch. Check whole-graph approval,
exact named resume, refusal before unrelated setup runs and local worker
validation. Check a changed watched package and a missing or mismatched
worker report. Verify the named handoff for unclear setup changes.
Exercise an ordinary pass and a newer applicable ordinary failure against
a retained release receipt. The pass creates no release receipt or base.
The failure stays visible as a release gap until eligible evidence resolves it.
Preserve newer failures under the writer lock.
Compare old and new selection for one unchanged promise and one changed
promise. Preserve a failure through malformed, unreadable and restored
template input until valid verification replaces it. Check that release
roster and receipt eligibility still work with existing evidence.

### Examples / smoke checks

Run one read-only preview in Cairn. Use small named platform checks for the
changed launch behavior on Mac, Linux and Windows. Run scoped prose checks.

#### Security preflight

S1. The operator supplies named paths and whole-graph approval. Git and the
checkout supply tracked paths. The process and workers report execution
details. The graph store supplies prior evidence.

S2. A harmless extra setup path, mismatched worker report, or newer
compatible failure must prevent the corresponding launch or write. The
matching request still works.

S3. Focused CLI checks exercise `run --files`, `run --preview`, and
`run --resume`. The testing guide will say, “Named runs launch only the
requested tracked files, and preview launches nothing.”

S4. Unverified scope or environment stops launch or publication.
Unresolved coverage stays visible. Existing applicable evidence remains.

S5. A malicious test inside the approved selection still runs as test code.
The change limits selection and attribution within that existing trust model.

### Independent scientific check

N/A. No scientific result or assumption changes.

## Signals the change is wrong

Preview starts a test, an unlisted test runs, a repeated run erases a newer
failure, or unchanged promises trigger routine reruns.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance. The change affects executable test
selection, subprocess controls and evidence used at release.

## Review -- GPT-6.1 Terra (ordinary Reviewer) -- 2026-11-27

```
Reviewed commit: 3a19f6d7333527c91f8bf9563404a5c4ee5ae3d5
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** A shared launch path and clearer coverage can make saved evidence more useful while retaining Cairn's release controls, if the decision states the admission and handoff obligations below. [Proposal](#proposal)
2. **Best alternative.** Keep the existing runner and add the missing controls there; copying upstream wholesale risks Cairn's independent release eligibility. [Release plan](../plans/2026-11-24-graph-release-certification.md)
3. **What would show it wrong?** Withdraw the approach if preview and execution cannot agree on the launch, or an older pass can erase a newer applicable failure. [Verification plan](#evidence--verification-plan)

**Blocking findings**

- The environment decision is incomplete for the Maintainer: specify that watched installed distributions are measured, when changed evidence requires admission, and how missing or mismatched controller and worker reports affect launch and publication. Verify those cases. The proposal currently names a distribution list but leaves those consequences unclear. [Proposal](#proposal)
- The handoff duty is incomplete. Specify running coverage for the implementation range, resolving incomplete comparisons, and recording justified named checks for shared setup edits; verify that the updated testing rule gives an actor and trigger. Upstream `dev/rules/testing.md` at `eb023b60` assigns these steps at implementation handoff. Saved passes alone do not verify implementation edits. [Cairn testing rule](../rules/testing.md)

I read the committed proposal, Cairn testing rules and release plan, and the upstream bounded-run plan and testing rules. No existing rule is proposed for removal, but the handoff duty needs the clarification above. I did not run tests or inspect private data; Security Review is separate.

## Review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

```
Reviewed commit: 3a19f6d7333527c91f8bf9563404a5c4ee5ae3d5
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Adopt the ordinary-run controls with an explicit release boundary. The proposal already preserves the native adapter, and `dev/tools/test_graph_run.py`, lines 2072–2122, restricts the release receipt merge to native certification.
2. **Best alternative.** Keep the current runner and defer the port. This preserves the existing receipt gate but also leaves the ordinary scope and shared-store contention concerns that the proposed controls address.
3. **What would show it wrong?** Evidence that preview starts pytest, that a resumed whole-graph run launches without approval for that invocation, or that ordinary results supply a release receipt or hide a newer applicable failure would invalidate the design. See the proposal’s Security preflight and `dev/tools/graph_release.py`, lines 828–838.

**Blocking — state and verify the release boundary.** The proposal names exact receipt eligibility but does not say what the shared ordinary writer may do to a retained release result. Add after “per-platform roster and exact receipt eligibility.”

> Keep ordinary approval, resume, and worker reports in the ordinary run path.
> Ordinary runs may update development evidence and leave a release gap when a
> newer applicable failure is recorded. Only native certification may establish
> or replace a release receipt, and release certification still requires the
> existing candidate, exact-case and environment checks.

Add to “Tests required.”

> With a retained release receipt in the shared store, exercise both a passing
> ordinary run and a newer applicable ordinary failure. The pass creates no
> release receipt or certification base, and the failure remains visible as a
> release gap until eligible evidence resolves it.

I read the committed proposal, the native merge and gap checks, and the
certifying-run rules. I ran no tests and did not verify the upstream
implementation or any host behavior.

## Response -- Codex (proposal author) -- 2026-11-27

The proposal now names installed-package changes and mismatched worker
reports, and specifies the coverage check at implementation handoff. The
release boundary is explicit. Ordinary passes cannot establish release
receipts, and focused checks cover a newer failure that leaves a release gap.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

None.

## Decision -- Maintainer -- 2026-11-27

**Elapsed**: unknown
**Tokens**: unknown
**Tier**: heavy
**ACCEPTED.**

> Please accept both proposals. Do the test graph first. Then the meter

Implement first.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-24-port-test-graph.md`.
