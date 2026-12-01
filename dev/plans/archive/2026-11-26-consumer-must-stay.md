# Plan: Install Cairn’s Consumer safeguards list

**Source proposal**: dev/proposals/archive/2026-11-25-codex-consumer-must-stay.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Give the Consumer one project-local page for the rules and principles it must preserve.

The page links directly to the Guide Star’s framework anchors and four existing authority and security rules. Cairn’s developer rules give the page protected status.

## Source proposal

The [accepted safeguards proposal](../../proposals/archive/2026-11-25-codex-consumer-must-stay.md) supplies the initial list. The [parent Consumer proposal](../../proposals/archive/2026-11-20-claude-consumer-removal-pass.md#proposal) puts this page in the first plan. The four checks must be available before a live sweep starts and pass before closeout.

## Scope

Create `dev/must-stay.md` with the five approved entries and one canonical section link per entry. Say that the Consumer stops before touching a listed item. A reviewer uses the Guide Star at the sweep’s starting commit to judge whether an eligible change preserves an anchor. If the page or governing guidance cannot be read, stop. Changing the page requires a Maintainer Decision and, for a security guard, Security Review. Changing or retiring an anchor is a Maintainer strategy decision.

Register the page as high risk in `dev/rules/protected-surfaces.md`. Keep the current rule-proposal path, eligible test authority and all four post-tag checks. The separate work to implement the remaining outcome D checks and the first live pass remain on the board with the parent proposal. The first pass stays blocked until its safeguards exist.

**Reuse.** N/A: no code added. Reuse the existing [post-tag procedure](../../../release/RELEASE_PROCESS.md#after-the-tag) and canonical sections named in the accepted list.

### Documentation / doctrine surface

Cairn’s local protected page and developer rule only. Add an owner-side promise to the page covering the five obligations and their sources, and update the protected-surface rule’s source-owned promise. Keep the accepted proposal’s archive and the board links current.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Write and register the approved list, then check its sources and boundaries | Plan review, focused prose checks, independent code reviews | Cairn-local safeguard page and high-risk registration |

## Acceptance criteria

- A reader can locate the current rule behind each of the four authority and security entries and reach the complete anchor index through one link. The page states its change authority and distinguishes protecting the anchors from improving eligible mechanisms.
- The protected-surface rule names the page and points to its change authority. From the page and release guide, a reader can explain when to stop and identify all four prerequisites to closing a live pass. Eligible test consolidation still follows the existing procedure.

## Scope delta

**Scope delta**: preserved. The parent proposal explicitly puts the page in the first plan. Its remaining checks precede the first live pass.

## Verification

Run the standing prose gates and check the committed page and rule against the approved entries and release procedure. Walk through an eligible test consolidation, an anchor-related change that weakens a principle, and unavailable governing guidance. Confirm the latter two cannot proceed and that live work still requires every existing check. Read the protected rule to verify the registration. No new permanent test or live sweep belongs to the list slice.

## Plan review -- GPT-6.1 Terra (ordinary Reviewer) -- 2026-11-26

Reviewed commit: 2c137cad747fd039b48c790fa5228f4447d30b22

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The plan installs the five approved entries and registers the page as high risk; the accepted safeguards proposal and parent Consumer outcome D require those outcomes.
2. **Best alternative.** Reuse the authoritative links and existing post-tag procedure, as the plan does. A second list of anchors or tests would add upkeep; the accepted proposal calls for the complete anchor index and existing protections.
3. **What would show it wrong?** A Consumer touching a listed item or starting without the four checks would defeat the boundary. The plan requires the stop and retains the first-pass gate; `release/RELEASE_PROCESS.md` also stops when the page or checks are missing.

**Does any rule weaken or disappear?** None identified. The plan preserves the existing rule-proposal path, test authority and four checks; `dev/PLANNING.md` queues the remaining D work before the first pass.

**Coverage.** I read the committed plan, both accepted proposals, protected-surface rule, board and post-tag procedure. I am a fresh reviewer and did not author the plan. I ran no tests or live sweep and did not review an implementation. Elapsed: unknown. Tokens: unknown.

## Plan review -- GPT-6.2 Sol -- 2026-11-26

**Reviewed commit**: `2c137cad747fd039b48c790fa5228f4447d30b22`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes. The accepted safeguards proposal fixes the five entries. The plan registers the page as high risk, requires a Maintainer Decision for changes and retains Security Review for any change involving a security guard.
2. **Best alternative.** Link the canonical sources and reuse the post-tag procedure. This keeps the existing authority for eligible test consolidation and covered rule proposals. A copied anchor index or second inventory of protected tests would create another record to keep current.
3. **What would show it wrong?** A sweep could proceed with unreadable guidance, use a changed Guide Star to judge its own cuts, or begin before its required checks exist. The plan requires a stop on unreadable guidance, pins the Guide Star to the starting commit and leaves the first live pass blocked. The post-tag procedure also stops closeout on a failed or unavailable check and requires refusal when protected controls change.

**Coverage and limits.** Static read of the pinned plan, the accepted safeguards and Consumer C–D, the board, the protected-surface and testing rules, the listed authority sources and the post-tag procedure. I ran no tests or probes and reviewed no implementation or live sweep.

## Response -- Codex (plan author) -- 2026-11-26

Both plan reviews accepted. The Source proposal now distinguishes when the four checks must be available from when they must pass.

**Disposition**: ready-to-implement

**Elapsed**: unknown
**Tokens**: unknown

## Implementation review -- GPT-6.1 Terra (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: `c61f7a253200e8979705d593f1be6fdc319b17cc`
**Reviewed range**: `a7b4ed02..c61f7a25`
**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT

The page gives the Consumer a single boundary while leaving the governing rules and eligible improvements in their authoritative homes.

1. **Should this happen as framed?** Yes. `dev/must-stay.md` reproduces the five accepted entries and their canonical sources, stops on unavailable guidance and before listed items, and states the starting-commit review and change authority. The protected-surface rule registers the page as high risk.
2. **Best alternative.** Reuse the canonical sources and post-tag procedure, as implemented. The release guide retains the proposal route for covered rules and the existing authority for eligible test consolidation.
3. **What would show it wrong?** A pass that touches a listed item, weakens an anchor, or closes without the four checks would defeat the boundary. The page states the stop and preservation judgment; `release/RELEASE_PROCESS.md` names the four checks and stops closeout if one fails or is unavailable.

**Rules and audience.** No weakened or lost rule identified. The instructions address the Consumer and reviewer in their workflow; Maintainer authority remains in the cited governing sources.

**Coverage and limits.** Read the committed diff, accepted plan and proposal, cited Operator stop, and post-tag procedure. Reused the commit's passing claim, link, snippet, neutrality and whitespace checks; ran no checks, tests, security review or live sweep. Elapsed: unknown. Tokens: unknown.

## Implementation review -- GPT-6.2 Sol (Security Review) -- 2026-11-26

**Reviewed commit**: `c61f7a253200e8979705d593f1be6fdc319b17cc`
**Reviewed range**: `a7b4ed02..c61f7a25`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT

The approved page gives a Consumer a firm stop and keeps eligible changes under the existing release procedure.

1. **Should this happen as framed?** Yes. The page carries the five approved entries and stops before a listed item or installed equivalent. The release guide also bars the Consumer from editing the page itself, and the protected-surface rule registers it as high risk. Page changes require a Maintainer Decision and Security Review for a security guard. Changing or retiring an anchor remains a Maintainer strategy decision.
2. **Best alternative.** Use the canonical Guide Star and release procedure, as implemented. Eligible test consolidation still follows that procedure, including Security Review for covered tests. Covered rule changes still need a proposal.
3. **What would show it wrong?** Starting without readable governing guidance or all four checks, judging a cut against anchors the sweep changed, or closing with a failed or unavailable check would bypass the safeguards. The page requires the starting commit for guidance and review. The release guide keeps the start and closeout gates, and the board queues the remaining checks before the first live pass.

**Coverage and limits.** Read the pinned diff, accepted plan and safeguards proposal, cited authority rules, Guide Star index, protected-surface registration, post-tag procedure and board entry. Static review only. I ran no tests, probes, implementation checks or live sweep. Elapsed and tokens unknown.

## Implementation closeout -- Codex -- 2026-11-26

C1 passed at `c61f7a25`. The five entries resolve to their governing sections. The page and release procedure allow an eligible test consolidation and stop on missing guidance or a cut that weakens an anchor. The protected-surface rule registers the page and links to its change authority. Claim, link, snippet, neutrality and whitespace gates passed with Python 3.12. Ordinary and Security Review accepted without findings.

No pytest run or live Consumer pass. The remaining outcome D checks and the first pass stay on the v0.9 Consumer row under the parent Decision.

Dispositions: `accept` — safeguards list and high-risk registration delivered in C1.

**Benefit versus cost**: worth it -- preserves all anchors with one reference and adds one project-local page. Revisit if the index moves or an equivalent rule cannot be traced. Runtime and ongoing review cost unknown.

**Elapsed**: unknown
**Tokens**: unknown

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C1 | gpt-6.2-sol | high | 116 | 2798752.4 | unknown |
| plan-review | gpt-6.2-sol | high | 15 | 234144 | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
