# Close two gaps in the proposal record format

**Author**: Claude (author of the light proposal for board step 28)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-13
**Reviews**: none yet
**Rules that apply**: [Working agreements](../rules/working-agreements.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

A Decision commit may change the proposal's `**Status**` line as well as add the Decision section, and no longer rewrites the Decision summary; the lifecycle contract says so. The proposal template gets one true value for the `**Plan review**` line of a light proposal: `not required(no plan: light tier)`.

## Context

Both gaps showed up while recording the plain-pytest refusal ([archived proposal](archive/2026-12-13-claude-refuse-plain-pytest.md)).

**Gap 1.** [`lifecycle-contract.md`](../../docs/methodology/lifecycle-contract.md) line 101 says the Decision commit is "Decision-only — the commit touches nothing but this section", and lines 107 to 109 say "the staged change is the Decision section alone". The scribe's commit `b9b887a04` changed three places: it added the Decision section, flipped `**Status**: awaiting-decision` to `accepted`, and put "Accepted at light tier." in front of the Decision summary. The board reads the Status line and the Decision section for the next step (`dev/tools/board.py`, `_next_decision` and the `accepted` branch), so the Status flip has to happen at some point. I searched `dev/tools`, `docs/methodology` and `dev/agent_collaboration.md` for a tool that checks "Decision-only" and found none; it is words only. The lines about a scribe say the scribe "commits nothing else", which means no other file.

**Gap 2.** The template line offers `{{required(Internal) | required(Internal + Internal Security Review)}}`. Lifecycle.md says a light proposal gets no plan, so neither value is true for one. Authors fill it by hand: the archive holds 29 proposals with `not required(no plan: light tier)` and 17 with `none (light has no plan)`, among other forms. I read `dev/tools/board.py`: `_required_reviews` accepts only `required(...)`, but it runs only for a heavy proposal's Decision (line 527) and for plans, so a light proposal never reaches it. I did not run the board on a proposal carrying the new value; the implementation does (see the verification plan).

## Proposal

**Gap 1: the Decision commit may flip the Status line, and only that besides the section.**

1. `lifecycle-contract.md`: row 101 and lines 107 to 109 say the Decision commit adds the Decision section and sets the `**Status**` line to `accepted`, `rejected` or `superseded`, and touches nothing else. The reason goes in the same sentence: the flip is checkable only once the Decision exists, and a separate Status commit would leave a proposal with a Decision that still reads `awaiting-decision`.
2. The Decision summary no longer opens with "Accepted at <tier> tier." The Status line and the Decision section already say it, and the summary then stays the author's text alone. The `_example.md` pair (`dev/proposals/_example.md` and `templates/core/dev/proposals/_example.md`, line 19) loses that sentence. Archived proposals keep theirs.
3. `dev/agent_collaboration.md` keeps "An explicitly authorized Decision scribe quotes the Maintainer verbatim in the Decision and commit body and commits nothing else"; read with the contract, "nothing else" means no other work or file. No change there.

**Gap 2: a value for light.** `dev/proposals/_template.md` and `templates/core/dev/proposals/_template.md` (line 43 of each) become `{{required(Internal) | required(Internal + Internal Security Review) | not required(no plan: light tier)}}`, with one sentence under the Statuses block: a light proposal writes the third value. `dev/proposals/_example.md` is a standard-tier example and stays.

**What it touches.** Two docs files under Cairn's own `docs/methodology/` (not shipped to adopters), two example files and two template files (the shipped ones are under `templates/core/dev/proposals/`), so the lock file entries for the shipped copies change at implementation. No code changes. The cost to keep is nil: the contract then describes what the scribe already does.

**Tier.** Light. `docs/methodology/` is a governing-doctrine surface, so the Maintainer may prefer standard; I take the lighter lane because the change writes down existing practice, no tool enforces the old words, and no outside input is involved.

## Rationale

A contract line that the Maintainer's own scribe breaks at every Decision teaches agents to ignore contract lines. The smallest true statement is "section plus Status line". Keeping the Status flip in the Decision commit avoids a window where the file contradicts itself. Dropping the summary prefix removes the one edit that made the commit more than mechanical. For gap 2, the dominant hand-written form already exists, so the template adopts it.

## Alternatives considered

- **Do nothing.** The contract stays false at every Decision.
- **Status flipped by a second commit.** It satisfies the old words but needs a second commit per Decision and leaves a gap where `board --next` still reads `awaiting-decision` beside a Decision.
- **Keep the summary prefix and allow it in the contract.** Three places to touch at each Decision for text the Decision section already holds.
- **Make the board accept `not required(...)` for light.** No code is needed today, because the check never runs for a light proposal.

## Documentation / doctrine surface

Doctrine layer: `docs/methodology/lifecycle-contract.md` rows and rules named above. Governing and descriptive layers: no change to `AGENTS.md`. Deliberation layer: the two templates and two examples. Per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md), each edit goes to the layer that owns it.

## Evidence / verification plan

The implementer, after acceptance, runs `python dev/tools/claim_check.py` on each edited file, and `python dev/tools/board.py --next` once on a light proposal carrying the new value to confirm it names the implementer step and raises no error about the Plan review line. It runs the test graph on any test whose guard names an edited template or example, with `python -B dev/tools/test_graph.py run --files <paths>`, once, and reports the result. No scientific result is touched. Not checked: any adopter's installed template, since adopters receive the shipped copies at their next upgrade.

## Signals the change is wrong

A tool or test turns up that fails a Decision commit because it also changes the Status line. Or the board reads the summary's first sentence for a status and breaks without the prefix.

## Scope delta

**Scope delta**: preserved. Board step 28 names two gaps (who updates Status at a Decision; a value for light), and both are settled here.

## Review -- Reviewer (fresh agent) -- 2026-12-13

I read AGENTS.md, the proposal, contract rows 98 to 109, `board.py` (`_next_decision`, `_required_reviews`, the accepted branch), both templates and both examples. I ran nothing. Findings, no verdict.

1. **"Touches nothing else" is false for rejected and superseded.** Contract row 102 says those Decision commits also archive the file. Proposal item 1 lets the commit set Status to `rejected` or `superseded` and "touch nothing else", which excludes the move. Name the allowed set exactly: the Decision section, the Status line, and for rejected or superseded the archive move.

2. **Line reference is wrong for one copy.** `**Plan review**` is line 59 in `dev/proposals/_template.md` and line 43 only in `templates/core/dev/proposals/_template.md`. The two files differ a lot (the dev copy has filled slots), so the implementer should find the line by text, and place the new sentence under each file's Statuses block.

3. **The loosening sits on a Maintainer-authority transition.** Precondition (c) exists so a scribe cannot slip other edits into a Decision commit. The proposal's reason, that the flip is checkable only after the Decision exists, holds. The new wording should say the diff is the Decision section plus the one Status line, so a reader can still check it in one `git diff`. The proposal calls this light because no tool enforces the old words. Row 101 sits under "governing doctrine and lifecycle enforcement", so whether light fits is the Maintainer's call. I found no input from outside.

4. **Plan review value already has a home.** `lifecycle.md` line 337 and contract row 140 already define `not required(<rationale>)` for plans. Say in the template sentence that the third value follows that form, so the two statements do not drift.

Checked and fine: nothing in `dev/tools`, `tests`, `install` or `templates` reads "Accepted at" or enforces "Decision-only"; `_next_decision` reads the Decision's `**Tier**` line and outcome words, not the summary. Not checked: board behaviour on the new value (the plan covers it).
