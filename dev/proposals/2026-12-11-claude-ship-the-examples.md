# Ship the proposal and plan examples to adopters

**Author**: Claude (Developer coordinator)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (installer rows); `dev/agent_collaboration.md` > "The review loop"

## Decision summary

Install `dev/proposals/_example.md` and `dev/plans/_example.md` in every adopter project, point each template to its example, and have the review rule point reviewers to both. The Maintainer has already asked for this; this proposal exists because installer rows need one.

Proposed paths: `templates/core/dev/proposals/_example.md`, `templates/core/dev/plans/_example.md`.

## Context

Commit 647c3b1c6 added the two examples to Cairn's own tree: a real proposal and plan pair (shared Windows runner, 2026-12-09), each at its target length, with reviews that give no verdict. The Maintainer chose the pair ("Yes, use that pair as the examples"), after Claude asked whether to put them "in Cairn's own tree and in the shipped templates". They were not shipped, because installer changes need a proposal.

Three proposals written today skipped the template's review section, and all three reviewers wrote a verdict. Today's rule names a form only for plan and code reviews, so proposal reviewers never meet the "gives no verdict" line.

## Proposal

1. **Ship the examples.** Add `templates/core/dev/proposals/_example.md` and `templates/core/dev/plans/_example.md`, with one install row each in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`, next to the template rows. The examples stay byte-identical to Cairn's copies. Their links to files adopters lack (Cairn's archive, `protected-surfaces.md`, `certifying-runs.md`) are listed in a `<!-- link-check-allow: ... -->` line, the directive `link_check` already reads, so an adopter's `link_check` passes.
2. **Point the shipped templates** to their examples with the same line Cairn's own templates carry.
3. **Review rule**, in both copies of `dev/agent_collaboration.md`: replace "Write a plan or code review in the form `dev/plans/_template.md` gives." with "Write a proposal, plan or code review in the form its template gives; `dev/proposals/_example.md` and `dev/plans/_example.md` show each one."
4. Lock rows for every changed installed file.

Session start already skips `_`-prefixed files (647c3b1c6), and the board and `claim_check` did before.

## Alternatives considered

Keep the examples in Cairn only: adopters' agents keep imitating whatever long record they find. Write a generic example: a real record that worked is what agents copy.

## Signals the change is wrong

An adopter's `link_check`, `claim_check` or `content_scan` flags a shipped example; an upgrade refuses or overwrites an adopter's own `_example.md`; proposal reviews written after this still carry verdicts.

## Review -- <reviewer> -- <YYYY-MM-DD>

**Tier**: {{usual | Security Review}}

Lead with the strongest version of what the proposal is trying to do. Then say
what you did, what did not work, and what would fix it. The review is its
findings and gives no verdict; the author answers each finding, and the
Maintainer decides. A review is about 300 words of the reviewer's own text.

**Foundations** (one line each):

1. **Should this happen as framed?** {{should this exist as framed, and is there a better design, doing nothing included}}
2. **How does it fit the project?** {{what already exists that it overlaps or builds on, and what else it would change}}
3. **Best alternative.** {{the strongest, doing nothing included}}
4. **What would show it wrong.** {{what would make the author withdraw}}

When the change edits functional prose, also answer: **Does any rule weaken or disappear?**
