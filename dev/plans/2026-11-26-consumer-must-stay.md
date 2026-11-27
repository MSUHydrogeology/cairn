# Plan: Install Cairn’s Consumer safeguards list

**Source proposal**: dev/proposals/archive/2026-11-25-codex-consumer-must-stay.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Give the Consumer one project-local page for the rules and principles it must preserve.

The page links directly to the Guide Star’s framework anchors and four existing authority and security rules. Cairn’s developer rules give the page protected status.

## Source proposal

The [accepted safeguards proposal](../proposals/archive/2026-11-25-codex-consumer-must-stay.md) supplies the initial list. The [parent Consumer proposal](../proposals/archive/2026-11-20-claude-consumer-removal-pass.md#proposal) puts this page in the first plan and requires the four checks before a live sweep.

## Scope

Create `dev/must-stay.md` with the five approved entries and one canonical section link per entry. Say that the Consumer stops before touching a listed item. A reviewer uses the Guide Star at the sweep’s starting commit to judge whether an eligible change preserves an anchor. If the page or governing guidance cannot be read, stop. Changing the page requires a Maintainer Decision and, for a security guard, Security Review. Changing or retiring an anchor is a Maintainer strategy decision.

Register the page as high risk in `dev/rules/protected-surfaces.md`. Keep the current rule-proposal path, eligible test authority and all four post-tag checks. The separate work to implement the remaining outcome D checks and the first live pass remain on the board with the parent proposal. The first pass stays blocked until its safeguards exist.

**Reuse.** N/A: no code added. Reuse the existing [post-tag procedure](../../release/RELEASE_PROCESS.md#after-the-tag) and canonical sections named in the accepted list.

Proposed paths:
- `dev/must-stay.md`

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
