# Plan: Compare architecture tools and try action cards

**Source proposal**: dev/proposals/archive/2026-12-03-codex-architecture-review-to-improvements.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/testing.md

## Build summary

Compare four architecture tools on one Cairn workflow and use brief action cards to decide what to change in two workflows.

## What exists

Cairn has a filled architecture review, a read-only code map and source promises. The layout-page method describes folders, state and shared tools. The parked adopter trial is separate.

## The work

- Use Cairn revision `92bb9fa92a68d4e98c8e3c50e1b2ac6eb3161ed0`. Compare the four tools on the owner-led documentation-plan move: locate the command, locate the affected install record and cached base, and find evidence that the owner's edits survive. Run one read-only map with the tool and installer subtree exported from that exact commit. Record the revision and command, and treat omissions or incomplete output as gaps. Build a short layout trial page with the existing three lists and make it a section of the strategy note. Show observed answers and misses from each tool.
- Try an action card on the inherited documentation-plan relocation and a second on the recently designed private-checkout graph runner. Name the observation, viable choices including keeping the design, the promise at risk and a bounded before-and-after check. Use the accepted architecture-record move if the first card supports shared relocation logic. Use the graph runner's existing acquisition evidence for the second. If either card suggests another change, route it through a proposal.
- Write one strategy note on which tool to use, what they duplicate and what a real-project trial should measure. Edit module guidance only if the trials show the card changes a decision or materially improves its evidence. No adopter material or new tool.

## Scope check

Preserves the accepted proposal and keeps the separately parked adopter layout trial outside this work.

## Shown working

Compare the four sources with the same questions and check answers against the committed command, state and evidence owners. Record what each card changed and the evidence for acting or keeping the design. Check the new links and claims, and keep the architecture-record move's verification in its own plan.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The comparison needs an explicit way to give the map the pinned revision. I read the accepted proposal, plan, architecture record, layout-page method and code-map entry at `6de5e55b0`. I did not run the map, prepare a layout page or inspect adopter data.

1. **Bind the map to the comparison revision.** The plan says to map the committed installer subtree, but `dev/tools/code_map.py` reads a filesystem and explicitly does not select Git revisions. A scan of the active checkout can therefore describe later or uncommitted bytes while the other tools use the named commit. Run it on a separate verified checkout or export of that exact commit, record the revision and command, and treat an incomplete map as a gap rather than a four-tool conclusion. Evidence: the plan's first work item and the code-map module's opening contract.

**Foundations**:

1. **What already exists?** The architecture record, read-only map, source promises and three-list layout method provide the four inputs without a new tool.
2. **Is the arc complete?** The plan names a shared workflow, two public action-card cases and a strategy home. The map's connection to the selected bytes needs the check above.
3. **Is there a simpler set of changes?** Use the existing map on a verified disposable snapshot and keep the layout trial within the strategy note.

## Plan review response

Use a Git export of the pinned commit for the map. Record the command, declared scope and complete or incomplete result.

## Implementation

The [strategy note](../strategy/2026-12-04-codex-architecture-views.md) records the comparison, the limited Cairn layout trial page and both decisions. The map completed for the specified installer export. The action cards name the owner-byte and merge-base checks for the next plan and the existing graph evidence supporting the current design. The shipped rubric needed no additional step.

## Code review -- Codex (Reviewer) -- 2026-12-04

The comparison and cards are present; the named prose-check outcomes need to be recorded. I read the committed plan and strategy note at `287eb53c`, the pinned command and promise owners, the cited public checks, and the graph closeout. I did not rerun the map or verification.

1. **Record the link and claim checks.** Shown working requires checking the new links and claims, but the implementation record and commit do not state their results. Record the applicable commands and outcomes, including any unresolved issue, so the reviewer can assess the required evidence. Evidence: this plan's Shown working and implementation record.

**Foundations**:

1. **What already exists?** The strategy note uses the four existing tools, a bounded layout trial and the graph plan's recorded acquisition evidence.
2. **Is the arc complete?** The note compares the shared questions, names two decisions and routes the proposed move through existing work. The required check results above remain unrecorded.
3. **Is there a simpler set of changes?** Keep the comparison and cards in the single strategy note; no new tool or shipped rubric step is needed on the evidence recorded.

## Delivery review response

`claim_check.py` passed on the plan and strategy note. The scoped
`tests/check_cairn.py` run on those same two files passed the Markdown link,
anchor and content checks. No pytest run was needed for the comparison.

## Plan costs

Saved Meter report age 26 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 6 before the archive commit (changed the plan or name it).
