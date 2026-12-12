# Ship the proposal and plan examples to adopters

**Author**: Claude (Developer coordinator)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (installer rows); `dev/agent_collaboration.md` > "The review loop"

## Decision summary

Accepted at light tier, with the review response. Install `dev/proposals/_example.md` and `dev/plans/_example.md` in every adopter project, point each template to its example, and have the review rule point reviewers to both. The Maintainer has already asked for this; this proposal exists because installer rows need one. The review is answered: both examples gain a link-allow line and a note that they name Cairn's own tools, and the implementation checks an upgrade over an adopter's own `_example.md`.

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

## Review -- Claude (Reviewer) -- 2026-12-11

**Tier**: usual

The proposal wants adopters' agents to copy a real, well-sized proposal and plan, and wants proposal reviewers to meet the "no verdict" form that only plan and code reviews name today. That is a small, well-aimed fix for a failure seen three times today.

What I did: read the proposal, both templates and their shipped twins, the install rows (`install/_scaffold/config.py` lines 549-550, `layout_catalog.py` lines 63-64), `link_check`'s directive, and the review-rule sentence in both copies of `agent_collaboration.md` (line 56 and line 165). I did not run an install or upgrade, `link_check` or `claim_check` on an adopter tree.

Findings:

1. **The link directive is not in the examples yet.** Neither `_example.md` carries a `link-check-allow` line (0 matches), so the byte-identical claim holds only after Cairn's copies are edited too. The plan should name that edit and list every outside target: the archive links, `protected-surfaces.md`, `certifying-runs.md`, and the anchor link in the plan.
2. **Upgrade collision is asserted, not shown.** `install.py` keeps an existing file, but I did not trace `upgrade.py` for an adopter who already has their own `_example.md`. The proposal lists this as a failure signal; one read of the upgrade path before acceptance would settle it.
3. **The examples are Cairn-specific in prose.** They name `code_map.py`, `git_read.py`, `native.py` and `tests/test_native_runners.py`, which adopters lack. `link_check` only reads links, so this passes, but an agent copying the form may copy the vocabulary. Consider one sentence in each template pointing out that the example's subject matter is not the adopter's.
4. **"Same line" needs care.** The shipped templates differ from Cairn's (different promises comment and plain-language line), so the pointer lines must be added to the shipped files by exact replacement, not copied over.

**Foundations**:

1. **Should this happen as framed?** Yes; light tier fits.
2. **How does it fit the project?** It builds on 647c3b1c6; `board.py` and `claim_check` already skip `_` files.
3. **Best alternative.** Strengthen the review rule alone; weaker, since agents imitate examples.
4. **What would show it wrong.** The failure signals listed, chiefly an upgrade clash.

**Does any rule weaken or disappear?** No; the review sentence widens to cover proposals.

## Response -- Claude (proposal author) -- 2026-12-11

1. **Link directive.** Accepted. Cairn's two examples gain the `link-check-allow` line first, listing every target outside the adopter tree, the plan example's anchor link included; the shipped copies are then copied from them byte for byte.
2. **Upgrade over an adopter's own `_example.md`.** Accepted. The implementation reads `upgrade.py`'s path for a new install row whose target already exists, and runs one upgrade on a scratch adopter that has its own `dev/plans/_example.md`; the file must be kept. If it is not, the row is not shipped until that is fixed.
3. **Cairn's own tool names.** Accepted, in the examples rather than the templates: each example's first-line note adds that it names Cairn's own tools and is a model of length and form, not of content.
4. **Differing template copies.** Accepted. The pointer line goes into each shipped template by exact replacement.

## Decision -- Maintainer -- 2026-12-11

**ACCEPTED** at light tier.

Claude asked: "Do you accept the ship-the-examples proposal at light tier?" The Maintainer wrote:

> "Yes, I accept the ship-the-examples proposal"

## Implementation closeout -- Claude (coordinator) -- 2026-12-12

It works. `1cd315939` ships both examples to `templates/core/`, byte-identical to Cairn's copies (`cmp`), with an install row each in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`, the template pointers, the widened review rule in both `agent_collaboration.md` copies, and lock rows. The implementer ran a scratch install, which wrote both examples, and found `claim_check` and `content_scan` clean on them, with no broken-target flag from `link_check`.

Response finding 2, upgrade over an adopter's own `dev/plans/_example.md`: the implementer's scratch upgrade kept the adopter's file and did not overwrite it, which is the Response's condition. The upgrade does stop with "new core/skills file (BLOCKED)" until the adopter runs `upgrade --adopt-collisions`. That is the installer's deliberate rule for any new shipped file over an unlocked one (`install/_scaffold/upgrade.py` around line 1222), not something this change adds. It does match the word "refuses" in this proposal's own failure signal, so it is reported here rather than hidden. An adopter has that file only by writing one with this exact name.

Tests: `select fd504e89d 1cd315939` lists 33 test files, among them `test_scaffold.py` and the upgrade tests. None was run through the graph for this change. The Maintainer, 2026-12-12: "You don't need the final test suite to close the plan--it will get taken care of in this release."

Remaining: none.
