# Close two gaps in the proposal record format

**Author**: Claude (author of the light proposal for board step 28)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-13
**Reviews**: proposal usual 9ae7b4080 (Reviewer (fresh agent), 2026-12-13)
**Rules that apply**: [Working agreements](../../rules/working-agreements.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

A Decision commit consists of the Decision section and the one `**Status**` line (plus the archive move for a rejected or superseded Decision), and no longer rewrites the Decision summary; the lifecycle contract says so. The proposal template gets one true value for the `**Plan review**` line of a light proposal: `not required(no plan: light tier)`.

## Context

Both gaps showed up while recording the plain-pytest refusal ([archived proposal](2026-12-13-claude-refuse-plain-pytest.md)).

**Gap 1.** [`lifecycle-contract.md`](../../../docs/methodology/lifecycle-contract.md) line 101 says the Decision commit is "Decision-only — the commit touches nothing but this section", and lines 107 to 109 say "the staged change is the Decision section alone". The scribe's commit `b9b887a04` changed three places: it added the Decision section, flipped `**Status**: awaiting-decision` to `accepted`, and put "Accepted at light tier." in front of the Decision summary. The board reads the Status line and the Decision section for the next step (`dev/tools/board.py`, `_next_decision` and the `accepted` branch), so the Status flip has to happen at some point. I searched `dev/tools`, `docs/methodology` and `dev/agent_collaboration.md` for a tool that checks "Decision-only" and found none; it is words only. The lines about a scribe say the scribe "commits nothing else", which means no other file.

**Gap 2.** The template line offers `{{required(Internal) | required(Internal + Internal Security Review)}}`. Lifecycle.md says a light proposal gets no plan, so neither value is true for one. Authors fill it by hand: the archive holds 29 proposals with `not required(no plan: light tier)` and 17 with `none (light has no plan)`, among other forms. I read `dev/tools/board.py`: `_required_reviews` accepts only `required(...)`, but it runs only for a heavy proposal's Decision (line 527) and for plans, so a light proposal never reaches it. I did not run the board on a proposal carrying the new value; the implementation does (see the verification plan).

## Proposal

**Gap 1: the Decision commit may flip the Status line, and only that besides the section.**

1. `lifecycle-contract.md`: row 101 and lines 107 to 109 say the Decision commit adds the Decision section and sets the `**Status**` line to `accepted`, `rejected` or `superseded`, and for a rejected or superseded Decision also archives the file (row 102). That is the whole diff, so one `git diff` shows it. The reason goes in the same sentence: the flip is checkable only once the Decision exists, and a separate Status commit would leave a proposal with a Decision that still reads `awaiting-decision`.
2. The Decision summary no longer opens with "Accepted at <tier> tier." The Status line and the Decision section already say it, and the summary then stays the author's text alone. The `_example.md` pair (`dev/proposals/_example.md` and `templates/core/dev/proposals/_example.md`, line 19) loses that sentence. Archived proposals keep theirs.
3. `dev/agent_collaboration.md` keeps "An explicitly authorized Decision scribe quotes the Maintainer verbatim in the Decision and commit body and commits nothing else"; read with the contract, "nothing else" means no other work or file. No change there.

**Gap 2: a value for light.** `dev/proposals/_template.md` and `templates/core/dev/proposals/_template.md` (found by the text `**Plan review**`, since the two files differ and the line numbers differ) become `{{required(Internal) | required(Internal + Internal Security Review) | not required(no plan: light tier)}}`, with one sentence under each file's Statuses block: a light proposal writes the third value, in the `not required(<rationale>)` form that `lifecycle.md` and contract row 140 already define for plans. `dev/proposals/_example.md` is a standard-tier example and stays.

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

Doctrine layer: `docs/methodology/lifecycle-contract.md` rows and rules named above. Governing and descriptive layers: no change to `AGENTS.md`. Deliberation layer: the two templates and two examples. Per [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md), each edit goes to the layer that owns it.

## Evidence / verification plan

The implementer, after acceptance, runs `python dev/tools/claim_check.py` on each edited file, and `python dev/tools/board.py --next` once on a light proposal carrying the new value to confirm it names the implementer step and raises no error about the Plan review line. It runs the test graph on any test whose guard names an edited template or example, with `python -B dev/tools/test_graph.py run --files <paths>`, once, and reports the result. No scientific result is touched. Not checked: any adopter's installed template, since adopters receive the shipped copies at their next upgrade.

## Signals the change is wrong

A tool or test turns up that fails a Decision commit because it also changes the Status line. Or the board reads the summary's first sentence for a status and breaks without the prefix.

## Scope delta

**Scope delta**: preserved. Board step 28 names two gaps (who updates Status at a Decision; a value for light), and both are settled here.

## Review outcomes

1. Taken: Proposal item 1 and the Decision summary now name the allowed set: the Decision section, the Status line, and for rejected or superseded the archive move.
2. Taken: the Gap 2 text finds the template line by its text and puts the sentence under each file's Statuses block.
3. Taken: item 1 says the diff is the Decision section plus the one Status line, checkable in one `git diff`. Not taken: raising the tier. The Tier paragraph already tells the Maintainer that the row sits on a doctrine surface and that standard is theirs to choose.
4. Taken: the template sentence says the third value follows the `not required(<rationale>)` form of `lifecycle.md` and contract row 140.

## Decision -- Maintainer -- 2026-12-13

**Tier**: light

**ACCEPTED.** The Maintainer wrote:

> "Yes, I approve the #28 proposal"

## Implementation verification -- Claude (claude-e4f56026) -- 2026-12-13

Built in `879cb4a05`: the contract's Decision row, rejected/superseded row and "Decision is Decision-only" bullet; the "Accepted at standard tier." prefix removed from both `_example.md` files (still byte-equal); the third `**Plan review**` value and one sentence under the Statuses block in both `_template.md` files; the two local lock hashes refreshed (`dev/proposals/_example.md`, `dev/proposals/_template.md`).

- **Claim check.** `python dev/tools/claim_check.py <file>` on each of the five edited files: OK, no flags.
- **Board.** `python dev/tools/board.py --json` reads this accepted light proposal with `plan_review` `not required(no plan: light tier)` and no error. `board.py --next` printed `NEXT: stop -- artifact declares a Maintainer wait`, from other Maintainer waits on the board, so it did not name an implementer step for this proposal; the JSON read is the check I have.
- **Test graph.** No test guards or names the two templates, the two examples or the contract (`git grep` over `tests/`, `dev/tools`, `templates` found none), so I selected and ran no test.
- **Not checked.** Any adopter's installed template. The shipped lock entries for `templates/core/` copies are not separate rows; only the local copies' hashes exist in `cairn-lock.yml`.
