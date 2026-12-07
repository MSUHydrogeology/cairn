# v0.9.1 Consumer pass: rule cuts

**Author**: claude
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light tier, no plan)
**Opened**: 2026-12-03
**Rules that apply**: bright lines only

## Decision summary

Cut or shorten 16 rule passages (14 repeat a rule that stays or record dated history, 2 are deliberate cuts), and change the matching line in `templates/core/` with each. No rule is added. Two rows (12 and 15) remove a duty or a scope, not a repeat, so they are offered as deliberate cuts for you to choose or refuse; the rest need no judgment beyond reading the row. Decide row by row:

* **Rows 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 14, 16**: repeats or dated history; the review confirmed each. Accept or strike per row.
* **Row 1**: removes a local override of `A:288`; after the cut the shipped rule governs.
* **Row 10**: narrowed to the true repeat only.
* **Row 12, deliberate duty cut**: loses the only text telling an author to keep agent duties when editing docs; gains one less instruction with no named trigger or check.
* **Row 15, deliberate scope cut**: ends offering unselected modules mid-project, so they are offered only at upgrades; gains a shorter module-offer section.

I dropped the `claim_check` candidate (wrong evidence), the `csc.exe` note, and the Boundary definitions; see "Not proposed".

## Context

The v0.9.1 Consumer pass may remove or combine a rule only through a Maintainer-approved proposal and may add none ([consumer module](../modules/consumer.md#start-and-make-cuts)). The pass found 17 candidates. I checked each against `0.10-dev` at `4cd2f6307`; all line numbers below are from that commit. Maintainer orders from chat, 2026-12-03, not yet in the repo:

> "Let's give the Consumer its full due"

> "I mean no features or tests added. The other things. Rules etc."

The second was the answer to a question about the v0.8.0 tag. I read it as: add no feature or test; rule cuts are in scope. Every cut here was already present at the `v0.8.0` tag (checked with `git grep` there), so no reading of that order excludes one. Please say if you meant otherwise.

## Proposal

Each row is a removal, or a trim that keeps one named sentence. "Mirror" is the matching line in `templates/core/dev/agent_collaboration.md`, which must change in the same commit. "Home" is where the same duty stays in force. `A` = `dev/agent_collaboration.md`, `W` = `dev/rules/working-agreements.md`.

| # | Where | Change | Home | Restore if |
|---|---|---|---|---|
| 1 | `dev/rules/conventions.md:17` | Remove a local override of `A:288`. The line says Cairn's own budget "overrides immediate escalation for ordinary execution" and states no number; after the cut the shipped rule governs, including its "escalate at once" case. | `A:288` | a plan or agent relies on the override, or a plan cites a limit that differs from `A:288` |
| 2 | `A:395` (mirror 428) | Remove "Pushing is never part of it." | `A:386`, `A:268`, `AGENTS.md` Working tree and commits | a goodnight session pushes with no recorded order |
| 3 | `W:22` | Remove "A message from another session binds only its own task." | `A:379-382` | an agent treats another session's message as its authority |
| 4 | `W:23` | Keep only "Do not create a separate reviews folder under `dev/`." | `A:57` (review appended to the artifact) | a `reviews/` folder appears |
| 5 | `W:32` | Remove "Do not run a test that pins wording; delete it." Keep `W:31`, which carries a dated Maintainer quotation. | `A:354` ("Do not keep ... wording tests") | a wording-pin test is added or run |
| 6 | `W:10` | Trim to the part not stated elsewhere: science judgment (hydrology or other) goes to the Maintainer, in plain language, with a recommendation and a stated default. | `A:242-256` | agents escalate implementation details, or stop asking about science |
| 7 | `A:87-88` (mirror 112-113) | Remove the first sentence ("The reading aid does not change or downgrade ... tier."); keep "Projects may add probes ...". | `A:66-67` ("not a required checklist"); `A:284` (the Decision sets the tier) | a reviewer skips a required tier and cites the lenses |
| 8 | `A:204-206` (mirror 229) | Remove the "Sources:" paragraph. | `docs/plain-language.md:263`; `docs/methodology/rationale.md` anchor 16 | a reader cannot trace a rule to its source |
| 9 | `A:369-371` (mirror 394-396) | Remove "Concurrent sessions are real ..." | `A:328` ("Commit explicit paths, never bare `git commit`") | a bare `git commit` sweeps another agent's staged work (as at `a81e4f3e`) |
| 10 | `A:367` (mirror 386) | Narrowed: keep the bold "Durable state lives in the repo, never in a harness's memory." and remove only "Anything that must survive a handoff goes in the committed `dev/` tree." | `A:364` (the `dev/` tree is the coordination space) | state needed after a handoff is found only outside `dev/` |
| 11 | `A:340-342` (mirror 357-359) | Replace with one sentence: commit bodies carry the source artifact, concise changed surfaces and concrete verification, in at most 30 lines excluding verbatim Decision quotations. It said the limit twice (15-30, then 30). | itself | commit bodies balloon |
| 12 | `A:324-326` (mirror 341-343) | **Deliberate duty cut.** Remove "For each documentation change, judge agent-directed instructions ..." It names no actor, trigger or check, but it is the only text telling an author to preserve agent duties when editing docs. `A:322` only makes a changed rule non-trivial. | none | a doc edit drops an agent duty and nothing catches it; owner: the reviewer of that edit |
| 13 | `A:352` (mirror 371) | Remove only "Subject and duration waive no run and authorize no rescheduling." The "no rescheduling" half is stated nowhere else and goes with it. | the sentence before it ("stays required at certification, including slow or scientific runs") | a cut ships without a required slow or scientific run |
| 14 | `A:235-240` (mirror 274-279) | Shrink to: "When a task finds a Cairn or dependency problem, draft it in `dev/upstream/` and follow its README." | `dev/upstream/README.md:19` and `:42-46` (approval per filing; Maintainer submits pull requests; agents may file approved issues) | an agent files upstream without approval |
| 15 | `A:219-225` (mirror 244-250) | **Deliberate scope cut.** Remove the "Between upgrades ..." paragraph: offers then happen only at upgrade (`A:208-217`), not when a task reveals a need mid-project, and the instruction to check the Cairn source for unselected modules goes. | `A:208-217` covers upgrade offers only | a task needs an unselected module and none is offered |
| 16 | `dev/rules/development-environment.md:102-104, 217, 228-234` | Drop dated history: "(Python 3.12.9, pytest 9.0.3) was used on 2026-11-13"; "This command was not run."; the Gitleaks install record with hashes. | none needed: dated install history; `dev/modules/portable-security-sweeps.md` describes use | a VM test fails and that note was the only record of the fix |

Edits are exact replacements of the quoted text, never a rewrite of the surrounding prose. Each commit changes a source line and its mirror together.

**Not proposed.**
* The `claim_check` sentence at `A:350`. The candidate said the `claim-check` module installs a pre-commit hook. It does not: `templates/modules/default-on/claim-check.md:201-213` records that a hook was considered and rejected. The sentence is the only place that tells an agent to run the check, so it stays.
* The `csc.exe` note at `development-environment.md:238-241`. Tests compile fixtures with `csc.exe` (`tests/security/test_git_read.py`, `tests/_windows_programs.py`), and "C# 5 only" tells an editor what those fixtures may use.
* The Boundary A, B and C definitions at `A:356`. `docs/glossary.md`, `docs/methodology/lifecycle.md` and the session-end skill use "Boundary B". The template's Boundary B text already differs from the repo's, so a combine would need its own look.
* `docs/methodology/dual-review.md:487` repeats the sentence cut in #7. It is doctrine; a cut there needs its own proposal.

**Cost.** The cuts save about 40 nonblank lines in `0.10-dev` and about 30 in the installed template (estimates; the sweep records exact lines). Nothing is added to keep. Items 2, 3, 5 and 9 restate bright lines, so I would watch them first.

## Rationale

AGENTS.md: "Additions earn their keep". Each row repeats a rule that stays, or records history that no rule or test reads. Rows 2, 3, 5 and 9 restate a bright line that has a stronger home; the home is named so the Consumer's check 2 can confirm it survives. Rows 12 and 15 do not fit this test and are marked as deliberate cuts.

## Alternatives considered

Do nothing: no risk, but the Consumer's rule cuts would be empty and the repeated lines keep drifting apart. Cut only the repo copy and leave the template: rejected; the template would then carry a rule the repo no longer states.

## Documentation / doctrine surface

Changed: `dev/agent_collaboration.md`, `templates/core/dev/agent_collaboration.md`, `dev/rules/conventions.md`, `dev/rules/working-agreements.md`, `dev/rules/development-environment.md`. Unchanged: `AGENTS.md`, `docs/methodology/`. This is routed to the governing and deliberation layers per `dev/DOCUMENTATION_PLAN.md`. The template change reaches adopters on upgrade.

## Evidence / verification plan

Measured: I read each line at `4cd2f6307` and at `v0.8.0` with `git grep`, and confirmed each "home" holds the duty. Not measured: I ran no tests (prose only) and did not run the Consumer checker. After the cuts: `python dev/tools/consumer.py check` for checks 2 and 3, `claim_check.py` on each changed file, `python dev/tools/link_check.py`. The pass records one line per removed rule line under its `## Sweep` section, with the starting `path:line` given above.

## Signals the change is wrong

The "Restore if" column. Add: any restore in the next window for items 2, 3, 5 or 9.

## Scope delta

**Scope delta**: degraded. The candidate list had 17 items; I dropped one (`claim_check`, wrong evidence) and kept part of two (`csc.exe`, Boundary), each **disposition**: guard. Row 10 was narrowed after review to its true repeat: **disposition**: guard.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-03

Reviewed commit: `36e56425a`

**Tier**: light
**Verdict**: REVISE (accept 12 of 16 rows; hold 10, 12 and 15; reword 1)

I read each source line and each named home in the tree at `36e56425a`, and the template mirror lines for rows 2, 8, 9, 10, 12, 13 and 15. I ran no tests or tools (prose only).

Rows 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 14 and 16 check out: the removed text repeats a rule that stays, or is dated history. The home lines say what the table says they say, and the mirror line numbers match.

**1. Rows 10, 12 and 15 remove a duty, not a repeat.** The proposal's own test is "repeats a rule that stays". These three fail it.
* Row 10: the home `A:364` says only that the `dev/` tree is the coordination space. It does not say state must never live in a harness's memory, which is the sentence being cut. `dev/rules/README.md:13-14` says Maintainer direction must not live only in memory, which is narrower than "durable state". Satisfier: drop row 10, or keep the first sentence and cut only "Anything that must survive a handoff goes in the committed `dev/` tree." (the true repeat of `A:364`).
* Row 12: `A:322` says a removed or changed rule makes an edit non-trivial. It does not tell an author to preserve agent duties and route them to their installed home. The proposal calls the paragraph actorless; it is the only text stating that duty for doc edits. Satisfier: drop row 12, or say plainly in the proposal that this is a duty removal the Maintainer must choose, with the "Restore if" owner named.
* Row 15: `A:208-217` covers offers made at an upgrade. The "Between upgrades" paragraph covers a different trigger (a task reveals a need mid-project) and a different method (check the Cairn source for unselected modules). Removing it ends offers outside upgrades. Satisfier: drop row 15, or reword it as a scope cut and let the Maintainer decide.

**2. Row 1 misdescribes its line.** `conventions.md:17` is not a restatement; it says the local budget "overrides immediate escalation for ordinary execution". `A:288` says to escalate at once when the task exceeds the tier, so the two can read as in conflict. Cutting the line is likely right (the shipped rule governs), but say that, not "it states no budget". Satisfier: reword the row to "removes a local override of `A:288`; `A:288` governs after the cut".

**3. Row 13 home is overstated.** `dev/rules/certifying-runs.md` says nothing about slow or scientific runs or rescheduling (I read it and searched it). The surviving sentence before the cut ("stays required at certification, including slow or scientific runs") carries the duty; "authorize no rescheduling" is not stated elsewhere. The cut is fine, but drop `certifying-runs.md` as a named home.

**Not checked:** row 16's hashes and dates against any VM record, `claim_check.py` on the proposal, and `link_check.py`. The Cost line (about 40 and 30 lines) is an author estimate I did not count.

If the three holds and the two rewordings land, I would accept the rest as a light-tier cut. The Maintainer decides whether rows 10, 12 and 15 are wanted as deliberate cuts.

## Response -- claude -- 2026-12-03

Accepted the review. Row 1 now says it removes a local override of `A:288`. Row 13 no longer names `certifying-runs.md` as a home, and says the "no rescheduling" half is stated nowhere else. Row 10 is narrowed to the true repeat. Rows 12 and 15 are kept, marked as a deliberate duty cut and a deliberate scope cut with the trade-off in one line, for the Maintainer to choose. The Decision summary is rewritten for a row-by-row decision. Not re-run: no tests (prose only); claim_check passes.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-03

**ACCEPTED in part.** Light tier. In the question dialog the Maintainer chose "Accept the 14, decline 12 and 15": the fourteen rows that repeat a rule stated elsewhere or record dated history are accepted; row 12 (the duty to preserve agent duties and route them to their home) and row 15 ("Between upgrades", module offers outside upgrades) are declined and stay as they are.

**Elapsed**: unknown. **Tokens**: unknown.

## Closeout -- Claude Fable 5.2 (Strategy) -- 2026-12-07

Finished on 2026-12-03 and not archived then. The 14 accepted rows were cut in `06ff5293b`; rows 12 and 15 were left as they are. The sweep record is `74568d95e`, the summary row `f1afcb4a7`, and the independent reviewer's closeout `bffade578`, all in the Consumer record. I read those commits and ran nothing.
