# Plan: Check live references and protect recent work during Consumer passes

**Source proposal**: dev/proposals/archive/2026-12-03-codex-protect-consumer-retirement-candidates.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/planning-board.md, dev/rules/testing.md

## Build summary

Make the Consumer check all live references to archived plans and verify the age of other cuts.

## What exists

The local Consumer module already defines the post-tag sequence, plan retirement, protected safeguards and independent closeout. Its current Git search lists only the board and deliberation notes, despite the v0.9.1 record identifying live matches in other maintained files.

## The work

- In `dev/modules/consumer.md`, keep the tag eligibility and full file or folder entry names. Use the existing fixed-name Git search over live tracked text at the starting commit. Include source, tests, allow lists and release policy. Distinguish live references from historical records handled by the existing tag pointer. Keep candidates with a live reference, an unclassified reference, unreadable required source or a missing usable pointer.
- After pointer edits, repeat the search on the committed parent immediately before any deletion. Recheck if the parent changes. Confirm against the final candidate at closeout and restore a unit if a live reference survives. Keep the searches read-only and retain the existing independent review.
- Record the tag that bounds the last two minor lines for each Consumer pass. For v0.9.1 it is v0.8.0. Check when each feature, test or rule was added, including moves. Keep items introduced after the cutoff and items with uncertain age. The age bar does not apply to archived plans. Preserve the existing approved scope and safeguards. Update the module's promise. No new tool or governing rule.

## Scope check

Preserves the accepted proposal and its review response.

## Shown working

Run the proposed search on disposable committed inputs with a known positive in an allow list or maintained source, an unreferenced eligible unit, an archive-only pointer, and a live reference introduced after the start. Use the documented decision steps to show that an unclassified reference, unreadable required source and a needed missing tag pointer each keep the unit. Exercise the cutoff with a recent item, an older item, an uncertain item, and a recent archived plan. Use scoped claim, link and snippet checks, with no actual retirements in this plan.

The documented Git search found the allow-list and later installer references in a disposable repository. An unreferenced archived plan stayed eligible, and the historical example was recoverable from its tag. I checked the documented keep decision for an unclassified match, unreadable required text and a missing pointer. The boundary cases included an older renamed file, a recent file and an item with no history. No retirement or graph test ran.

The revised search found a reference in a committed source file containing a NUL byte. It printed the path for the reviewer to inspect. The disposable fixture also confirmed that a plan archived after the age cutoff was eligible when the release tag contained it and the tree had no live references to it. These checks resolve both review findings.

## Plan review -- Codex (Reviewer) -- 2026-12-03

The plan needs a check for incomplete reference evidence before implementation. I read the committed plan, accepted proposal and review response, Consumer module, applicable rules and plan template. I did not run a retirement or test the proposed procedure.

**Finding:** The work keeps a candidate when a reference is unclassified, required source is unreadable, or a usable pointer is missing, but “Shown working” exercises none of those conditions. The existing search in `dev/modules/consumer.md` uses `git grep -q`, which distinguishes a hit, no hit and an error; it does not establish classification or pointer usability. Add disposable cases that demonstrate each of these conditions retains the unit, through the actual documented procedure. This closes the gap between the stated refusals and the evidence for them.

**Foundations**:

1. **What already exists?** The Consumer module has the fixed-name Git search, tag eligibility, pointer edits and independent closeout. The plan extends those rather than adding a deletion tool.
2. **Is the arc complete?** The accepted proposal confines this change to the local Consumer procedure. The plan covers the initial and final searches and the age boundary; the incomplete-evidence cases above remain unverified.
3. **Is there a simpler set of changes?** I found no smaller change that preserves the accepted scope. The existing search and records are the appropriate starting points.

## Code review -- Codex (Reviewer) -- 2026-12-03

The reference search can silently omit required source, so this implementation needs revision. I read implementation commit `9abf7de2`, the accepted proposal and review response, the plan, the Consumer procedure, and applicable rules. I ran the disposable probe below; I did not run a retirement or the prose gates.

**Finding:** `dev/modules/consumer.md:28-30` uses `git grep -I` and treats exit 1 as no matching tracked text. Git silently skips a file it classifies as binary, even when that file is required source containing a live reference. In a disposable committed repository, I wrote `live ref plan.md` followed by a NUL byte to `source.txt`. The documented `git grep -n -I -F -e plan.md HEAD --` returned exit 1; `git grep -a -n -F -e plan.md HEAD --` found the reference. The procedure would not identify that required source as unreadable and could retire the plan. Make the search inspect such files or explicitly identify and keep candidates when required source cannot be inspected, and demonstrate the refusal using the documented procedure.

**Finding:** The plan's “Shown working” requires a recent archived plan to be considered without the age bar. The implementation record lists an older renamed file, a recent file and an item with no history, but does not report the recent archived-plan case. Exercise that case and record its result so the exception is evidenced.

**Foundations**:

1. **What already exists?** The module already has tag eligibility, pointer edits and independent closeout; the change extends its Git search and adds the age check.
2. **Is the arc complete?** The local module is the accepted scope. The final parent and closeout searches are present, but the search omission and missing boundary evidence above remain open.
3. **Is there a simpler set of changes?** The existing Git search and manual decisions remain suitable if they account for files Git skips. I did not identify a smaller complete change.

## Implementation closeout -- Codex -- 2026-12-03

The procedure checks tracked references before retirement and again at independent closeout. Both reviewed search and age controls passed on disposable history, including the binary-classified reference and recent archived plan. The selector chose zero tests for the two procedure commits. No plans were retired by this work.

## Plan costs

Saved Meter report age 1447 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
