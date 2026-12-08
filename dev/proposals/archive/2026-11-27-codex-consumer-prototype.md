# Bring Cairn’s Consumer into one prototype module

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Decision summary

Give Cairn’s Consumer one module, a small checking tool, and a record of what each pass achieves.

The release guide will point to the module after tagging. The module brings the existing rules, safeguards and optional agent trials together. A local tool compares evidence before and after cuts. One short record per pass shows whether Cairn got leaner while keeping its promises. Adopter installation is a v0.10 choice after the pilot.

## Context

The [release procedure](../../../release/RELEASE_PROCESS.md#after-the-tag) holds the workflow and four checks, [the approved list decision](2026-11-25-codex-consumer-must-stay.md#proposal) records what stays, and the [pilot](../../plans/archive/2026-11-25-consumer-rule-trial-pilot.md) records the optional trial method. The [accepted Consumer proposal](2026-11-20-claude-consumer-removal-pass.md#proposal) calls for a checker and measurements; the [board](../../PLANNING.md) still tracks the checks before the first live pass.

## Proposal

- **One local module for v0.9.** Make `dev/modules/consumer.md` the source for the workflow, the four checks, the approved safeguards and the optional paired trial of a rule on current agents. Move the safeguards there, preserve their change authority and links to the governing rules and Guide Star, and repoint live links and the high-risk registration. Keep the release guide’s post-tag trigger, with a direct pointer to the module. Preserve the existing pre-cut sweep while the Consumer is unavailable and its other duties once the Consumer starts.
- **One checking tool.** Use `dev/tools/consumer.py`, with focused tests under `tests/`. The tool checks and reports. The agent still decides and records eligible test removals, covered rule cuts still require a Maintainer-approved proposal, and an independent reviewer checks the result. Keep all existing stops and Security Review triggers. Start only with the approved safeguards and every check available. Close only when all four pass.
- **Verify functionality on both sides.** Reuse the test graph’s saved passing evidence and focused runs for gaps. For the bounded comparison already approved, match the old and new tests’ platform, promises, and deliberate faults in disposable checkouts. Check that retained tests catch the same faults and pass on the unchanged behavior. Keep the decision-sentence check. The tool combines the existing duties to reject broken guard references and account for removed collected cases and rule lines against Git. It refuses changes to the relocated safeguards and the other protected controls already named in the accepted proposal.
- **Track progress.** Keep generated evidence in ignored `dev/measurement/`. Use `dev/release/consumer.md` for dated removal and restoration entries, optional trial results, and one summary per pass. Record the compared commits, test-function and guidance-word counts, comparable gate minutes, removals, next-window restorations, and check verdict. Keep the approved first-pass failure criteria. Reuse ordinary gate timings and mark unavailable comparisons unknown. Commit only the short record.

The v0.10 board item will pair the existing end-to-end pilot with a decision on offering the module to adopters. The local prototype adds no install or upgrade changes.

## Rationale

One module gives the agent a single place to learn the workflow. Keeping the tool beside Cairn’s other development commands makes the test tree easier to navigate. The saved comparison shows whether cuts saved time while keeping behavior covered.

## Alternatives considered

Keep the checklist in the release guide and write only the checker. That is a smaller patch, but the workflow, safeguards and trial method stay spread across files. Shipping now would commit adopters to an interface before the prototype has evidence.

## Documentation / doctrine surface

The local module owns procedure and safeguards, the release guide owns timing, the protected-surface rule names the new home, and the release evidence index points to the durable record. Preserve accepted decisions and pilot records. Update promises and affected guards on moved sources.

Proposed paths:
- `dev/modules/consumer.md`
- `dev/tools/consumer.py`
- `dev/release/consumer.md`

## Evidence / verification plan

### Tests required

Use focused command checks for a sound report, a missing removal entry, a leftover guard reference, and a changed protected control. Verify the before-and-after comparison on one bounded example. Keep permanent tests on promised tool outcomes. Use prose gates for moved guidance.

### Examples / smoke checks

Trace one eligible redundant test from the release pointer through review, focused comparison and the progress record. An unresolved safeguard keeps the pass open.

#### Security preflight

- S1. The independent reviewer fixes the clean start and result commits and uses the approved pre-sweep checker. Derive removed rule lines from Git and removed test IDs from complete collections of both commits under matched platform and collection settings. Reuse independently verified collections when available. Verify that each saved pass or focused run applies to the named commit, promise, guarded inputs and environment. For each predeclared fault, confirm both old and retained checks detect it and both clean controls pass. Incomplete, mismatched or unverified evidence leaves closeout open.
- S2. Use the focused refusal cases above and a positive control.
- S3. At closeout, `python dev/tools/consumer.py check` compares the named commits, record and evidence using existing local readers. The module names the separate promise, decision and fault checks it relies on.
- S4. Missing, inconsistent or unreadable inputs halt closeout. The checker reports and never edits project files or grants approval.
- S5. Independent review still judges whether an apparently equivalent cut keeps the underlying promise and framework anchors. The checker cannot establish that judgment from counts or matching names.

### Independent scientific check

N/A. The prototype keeps the existing independent scientific checks and changes no scientific calculation.

## Signals the change is wrong

A cut loses a safeguard or a previously detected fault, or the new measurements require extra broad runs. The prototype can also fail if the two homes drift or repeated passes leave gate time unchanged.

## Scope delta

**Scope delta**: preserved. The previously approved safeguards, checks, first-pass trigger and review authority move with the procedure.

## Assurance path

**Assurance path**: high-assurance. Ordinary and Security Review cover the moved safeguards and the new local checker.

## Review -- Codex Terra (Reviewer) -- 2026-11-27

**Reviewed commit**: `f247a3a64b239322f8cb48c62871201f32fea783`
**Tier**: usual
**Findings**: none blocking
**Verdict**: CLEAR
**Elapsed**: unknown
**Tokens**: unknown

The proposal brings the accepted post-tag Consumer into one local module, with a reporting tool and durable evidence before a later adopter decision. The title and summary convey that outcome.

**Should this happen as framed?** Yes. The proposal carries the four checks, independent judgment, protected-control refusals, the pre-cut sweep and optional trial from `release/RELEASE_PROCESS.md` and the accepted Consumer proposal. `dev/PLANNING.md` retains the end-to-end pilot before the adopter decision.

**Best alternative.** Keep the procedure in the release guide and add the checker alone; that leaves the workflow and safeguards in separate homes. The proposed single module gives the acting agent one procedural home without adding an installation ceremony.

**What would show it wrong?** A lost safeguard or previously detected fault, extra broad runs, or unchanged gate time over repeated passes would challenge the outcome. The proposal names these signals and requires before-and-after evidence.

**Non-blocking advice.** Specify the accepted first pass's failure criteria and next-window restoration accounting in the plan and durable record; these appear in the accepted proposal's first-pass and evidence sections.

**Coverage and limits.** Static review of the committed proposal, its accepted Consumer source, release procedure, safeguards, board and review rules. No tests, implementation review or Security Review.

## Review -- GPT-6.2 Sol -- 2026-11-27

```
Reviewed commit: f247a3a64b239322f8cb48c62871201f32fea783
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Consolidation gives the Implementation agent one procedure and preserves independent judgment if the evidence is checked independently. See Proposal and Consumer C–D.
2. **Best alternative.** Keep the existing release-guide procedure and safeguard page while adding the checker. That avoids moving a protected page but leaves two places to consult. See Release Procedure, “After the tag,” and the protected-surface rule.
3. **What would show it wrong?** A partial test collection or unexercised fault could count as proof that a cut preserves detection. See S1–S4 and Consumer D.

**Blocking.** Git establishes source changes. The current S1 leaves the remover’s collection and run evidence unchecked against the compared revisions. Replace S1 with:

> S1. The independent reviewer fixes the clean start and result commits and uses the approved pre-sweep checker. Derive removed rule lines from Git and removed test IDs from complete collections of both commits under matched platform and collection settings. Reuse independently verified collections when available. Verify that each saved pass or focused run applies to the named commit, promise, guarded inputs and environment. For each predeclared fault, confirm both old and retained checks detect it and both clean controls pass. Incomplete, mismatched or unverified evidence leaves closeout open.

**Rules and audience.** The move can preserve the absolute stop, Maintainer authority and release triggers. The existing trial retains the rule when the result is inconclusive or missing.

**Coverage.** I read the committed proposal, accepted C–D, safeguard list and registration, release procedure, and optional-trial decision and pilot. I ran no tests, probes or live pass.

## Response -- Codex (proposal author) -- 2026-11-27

Applied the Security Review replacement in S1. Existing eligible graph evidence and verified collections can be reused. Applied the ordinary review’s advice in Track progress, keeping first-pass failure criteria and next-window restorations. The release guide points to the module at the post-tag step. The proposal awaits a Maintainer Decision.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

None.

## Decision -- Maintainer -- 2026-11-27

**Elapsed**: unknown
**Tokens**: unknown
**Tier**: heavy

**ACCEPTED.**

> Okay this sounds good. Please proceed!
Plan removed at `v0.10.1`; read it with `git show v0.10.1:dev/plans/archive/2026-11-25-consumer-rule-trial-pilot.md`.
