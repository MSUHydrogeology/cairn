# A plan is one page and a working document; reviews are one round and give findings

**Author**: Claude Fable 5.2 (`claude-fable-5-2`), Implementation. Written at the Maintainer's request to record a decision already made in chat.
**Status**: accepted
**Review**: none. The Maintainer made the Decision in chat and asked for this record: "Please record a proposal on the plan template rewrite so that we have a record of why we did it".
**Proposed tier**: light
**Plan review**: not required (no plan)
**Opened**: 2026-11-30
**Rules that apply**: dev/agent_collaboration.md

## Decision summary

A plan becomes a one-page working document that makes its author look at what already exists, and a review becomes one round that says what it did, what did not work and what would fix it.

**Why.** On 2026-11-30 one day's work on the test graph produced six plans and two worksheets of 137,013 words, 47 appended review and response sections, up to eight review rounds on one plan, 254 commits, and one landed code chunk. The Maintainer: "I feel like the plan has functioned mostly as paperwork--expensive paperwork. It is SO important, but just not really done well."

## What a plan is for

The Maintainer's words:

> "The purpose of a plan is to force the more capable agent to imagine the whole arc of the code, and what might need to be included, and how to see common elements between what exists and what should be created new. It's all about not just vibe coding dozens of unique different solutions."

None of that day's plans asked what already worked. modflow_tools had a working copy of the tool; nobody compared the two until the Maintainer asked, and the answer (an ignore list for planning documents, and a store jammed by a layer only Cairn had) took minutes.

## What caused the growth

Measured from the template and the rules as they stood:

1. **Words that set the wrong win.** "No design left to the implementer" made long plans the correct answer. `ACCEPT` and `REVISE` verdicts made a review look like a gate to pass again. "Each criterion is falsifiable" produced a planted mutation for every test. "Accepted scope is a floor" made cutting cost more than building.
2. **A written clearing loop.** The template's amendment section made each revised plan a new attempt that needed its own complete set of reviews, linked by commit IDs.
3. **Three review questions, none about removal.** A reviewer could only add.
4. **Evidence nobody read.** Each record was added to fix a past failure; together they restated what Git and the tests already hold.

The Maintainer on limits: "if we add a hard limit on the plan, agents will find a way around it. It's about what incentivizes them, and how they define success", and "Every constraint is something to win." The word targets already in the template had been routed around: 78,000 of the words were in appendix files.

## Decision

**Accepted** by the Maintainer, chat, 2026-11-30:

> "How about instead of breaking things on purpose we just show that it works to do the thing it's supposed to. If something breaks in the future we'll find it then."

> "The scope delta thing has definitely helped. But it shouldn't need a bunch of words, it's just a check"

> "Testing isn't the record of a change, code doing something is. If a temporary test is what does that, fine. Just list the test names. We don't need records. If they are there, it's because the implementer made them, and they passed."

> "Closeout is important, and does help."

> "Do we need the reviews to show evidence? Can't we just have the agents state what they did, what didn't work, and what would fix it?"

> "Tokens are appended at the end with a simple mechanical run, not be reviewers."

> "We need the designer to consider what exists, the style and architecture of the code, and how to best re-use what we have (which isn't always the solution, of course)."

> "It should be updated as it goes, it is a living document, not appended forever. That should always be in the rules. Reviews can stay, but the main document is just the new plan. That helps keep it short. Again, it's not a permanent record."

> "There is no \"Accept\" status. There is only one review round, including on the code. No clearing round."

> "We don't plan to ever use a plan again after archival. It's just a working document that is done when the release happens. Proposals are what stick around, and git commits."

Earlier the same day: "Remove the verdict word from a plan. Plans are simply reviews, that's it. Remove \"no design left to the implementer\". Add the fourth question. Plans may only be reviewed again when the implementer adds scope mid-flight, with the quoted words approving this. I want to remove security reviews from the final code review. So, only one security review per plan, unless explicitly authorized otherwise."

## What changed

A plan has six parts: what exists; the work (files to edit and what changes in each); a one-line scope check; the names of the tests that show it working; one review of the plan and one of the code; closeout.

Kept on purpose: the installer's slot markers in the shipped template; the sentence about an independent scientific check a proposal names; the headings and status names the board tool reads.

Commits: `2ebab251`, `1d9b9bf6`, `ad38cb06` (review rules), `8d8d6c52` (amendment chain removed; no verdict on plan reviews), `8e5a49fe` (documents brought into line), and `d5c70b26` (the template rewrite: 3,912 words to 729 in Cairn's copy, 3,901 to 755 in the shipped copy).

**Not checked.** Whether the shorter plan does make authors look at existing code; that will show in the next few plans. Proposal reviews still carry verdicts; the Maintainer has not said whether those go too.
