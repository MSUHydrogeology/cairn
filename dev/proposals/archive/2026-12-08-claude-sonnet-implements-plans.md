# Medium tier for accepted-plan implementation

**Author**: Claude Sonnet 5.5 (Proposal author)
**Status**: accepted
**Review**: usual
**Proposed tier**: light (the tier question is answered in the Response)
**Plan review**: none (light work has no plan)
**Opened**: 2026-12-08
**Rules that apply**: bright lines only

## Decision summary

Cairn moves "Accepted-plan execution" and the implementation of accepted light proposals from the low tier to the medium tier, in every place that states the implementer tier (the model-selection module, the developer rule and its shipped copy, and the roles doctrine), because the shorter plan format leaves the implementer more judgment. Trivial implementation, non-substantive doc tweaks and Decision scribing stay at low.

## Context

The Maintainer's order, 2026-12-08: "move 'Accepted-plan execution' and the implementation of accepted light proposals from low to medium, keeping trivial implementation, non-substantive doc tweaks and Decision scribing at low; the reason is that the shorter plan format leaves the implementer more judgment."

Today `dev/modules/model-selection.md` and its shipped copy `templates/modules/team-gated/model-selection.md` (identical files) set "Accepted-plan execution" to low, and the fan-out section repeats it in two places (the prose "Executing an accepted, reviewed plan is low, including high-risk chunks" and the table row "Accepted, reviewed plan execution").

What the coordinator's record of 2026-12-08 shows, commits on `0.11-dev`, low-tier (Haiku) implementers:

- Left a reflection grammar copied from the retired tool (found in review `d6da1beec`).
- Revised a plan instead of the code (`60e8d3ce0`).
- Left stale awaiting-blocks entries that failed a graph test (fixed in `31ccbf2ad`).
- Removed the native-marks equality test without running it, which broke a graph test (fixed in `905f06fa0`).
- Three pieces needed no code follow-up: the claim fix (`aeaec7299`), the code map (`1777cfd28`) and the Consumer edit (`5bbfa1abd`).

Traceability, from `git log` trailers (review finding 3):

| Piece | Commit | Trailer |
|---|---|---|
| Plan revision instead of code | `60e8d3ce0` | Haiku |
| Stale awaiting-blocks entries | broken by `52a922d1c`, fixed by `31ccbf2ad` | Haiku, then Opus |
| Native-marks test removed unrun | broken by `b4e6ee3cd`, fixed by `905f06fa0` | Haiku, then Opus |
| Reflection grammar from the retired tool | found by review `d6da1beec`; the implementing commits `6c6073bcf` and `8d63c1c3e` carry no trailer | not traceable |

Four of seven pieces needed a fix commit, but one of the four cannot be tied to a model by trailer; the coordinator's record is the only source for it. This is a small, uncontrolled record, not an A/B test; I did not check how the three clean pieces differ in difficulty.

## Proposal

**Order scope.** The coordinator rules that the Maintainer's order ("switch to Sonnet now") covers every statement of the implementer tier, so the edit list is the four files in "Documentation / doctrine surface".

In both copies of the module:

1. Table row "Accepted-plan execution": floor low to medium. Notes: "Includes non-trivial and high-risk chunks; review, security and Maintainer fences still apply."
2. Add a row "Implementation of an accepted light proposal": medium. Notes: "No plan exists; the proposal is the brief. Work that qualifies as trivial implementation stays at low: when the two rows both fit, the trivial row wins."
3. Keep at low: "Trivial implementation", "Authorized Decision scribing", "Non-substantive doc tweaks".
4. Fan-out section: change "Executing an accepted, reviewed plan is low, including high-risk chunks; ordinary authoring and reviews are medium" to put plan execution with the medium tasks, and change the table row "Accepted, reviewed plan execution | low, including high-risk chunks" to medium. The sentence that high-risk chunks do not downshift stays; only the number changes.

In `dev/agent_collaboration.md` ("Model tier") and its shipped copy `templates/core/dev/agent_collaboration.md`: move "executing an accepted, reviewed plan (high-risk chunks included)" and add "implementing an accepted light proposal" to the Medium sentence; Low keeps trivial implementation and Decision scribing. In `docs/methodology/roles.md`: move the same two items from the Low-capability tier bullet to the Medium-capability tier bullet. The sentence "Low execution never lowers review or security obligations" is reworded to "Execution at any tier never lowers ...", so no obligation weakens.

Cost: slightly higher spend per implementation. The review still comes from a fresh session, as now. This changes `dev/.cairn/model-selection-mapping.yml` not at all (it maps tiers to models, and the medium row already exists).

## Rationale

The short plan format names the outcome and leaves choices to the implementer (what to delete, which tests to run, which stale entries to update). The failures above are judgment failures of that kind, not typing failures. The Maintainer set the direction; this records it.

## Alternatives considered

- Do nothing: the four fix commits recur.
- Keep low and add a pre-merge check: adds ceremony for a judgment problem.
- Raise everything, trivial work included: pays for judgment where none is asked.

## Documentation / doctrine surface

`dev/modules/model-selection.md` and `templates/modules/team-gated/model-selection.md` (same edits), `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md` (line 18 and line 111 "Model tier"), and `docs/methodology/roles.md` (lines 184-185, "Low-capability tier"), all by exact replacement. No model or vendor name enters them. No change to `AGENTS.md` or the mapping file. The `roles.md` edit is a doctrine change; the tier below says why light still fits. The agent memory note "Prefer Sonnet subagents" (implementers Haiku) is stale after this and is mine to update on acceptance.

## Evidence / verification plan

Evidence is the commit record above; I re-read the trailers with `git log`, not the diffs. Search: `grep -rIl "Accepted-plan execution\|plan execution"` found only the two module files, but missed the lowercase "executing an accepted, reviewed plan" wording; a case-insensitive search for that phrase and "Low-capability" finds the other three files. `grep -in` of `tests/check_cairn.py` for "model-selection", "model tier" and "capability" found nothing, but the reviewer reports `check_cairn.py` matching a case-insensitive search; the plan-time check is to run `python tests/check_cairn.py` before and after. Verification after the edit: each module pair and the `agent_collaboration.md` pair show the same tier wording, and `check_cairn.py` passes. No test suite, since this is text only (no tests for text changes).

## Signals the change is wrong

- Medium implementers also need fix commits at about the same rate.
- Across the next ten implemented pieces after the change, the fraction needing a fix commit stays near four in seven, or cost per piece rises with no drop in fix commits. The Maintainer reviews that count; nothing automatic checks it.

## Scope delta

**Scope delta**: preserved. Nothing the order named is dropped.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

Reviewed commit 6e757e0b0. Coverage: read the proposal, both module copies, the rule text in `dev/agent_collaboration.md`, and the cited commits' trailers. Did not run `check_cairn.py`.

1. **The "only in these two files" claim is false (Evidence).** The same rule is also at `dev/agent_collaboration.md` line 18 ("Low: executing an accepted, reviewed plan (high-risk chunks included)"), `templates/core/dev/agent_collaboration.md` line 111 (shipped copy), and `docs/methodology/roles.md` lines 184-185 ("Low-capability tier"). Editing only the module files leaves the repo contradicting itself. These surfaces belong in "Documentation / doctrine surface".
2. **Tier fit.** `docs/methodology/` is a doctrine surface under the proposal template's triggers. The author should say whether light and "bright lines only" still fit, or propose standard. Whether the Maintainer's order covers doctrine and the developer rule is a question for the Maintainer.
3. **Evidence is not traceable (Context).** `31ccbf2ad` and `905f06fa0` carry Opus trailers and fix breakage from other commits (`52a922d1c`, `b4e6ee3cd`, both Haiku trailers). `d6da1beec` is a review commit; `60e8d3ce0` has a Haiku trailer. Name the originating commit and trailer for each of the four pieces so "four of seven" can be checked.
4. **Search not reproducible (Evidence).** The search pattern is not given. `tests/check_cairn.py` matched my case-insensitive search for the phrases; I did not read the hit. If it pins the rule, "text only, no tests" needs revising.
5. **Overlapping rows (Proposal item 2).** A light proposal can be trivial work. State which row wins ("Trivial implementation" low versus "Implementation of an accepted light proposal" medium).
6. **Minor.** "No headroom over the author" is unmeasured; soften or drop it. "Signals the change is wrong" has no window or count.

## Response -- Claude Sonnet 5.5 (Proposal author) -- 2026-12-08

Findings are numbered as in the review.

1. **Accepted.** The claim was false; I searched for one capitalization. The edit list now includes `dev/agent_collaboration.md`, `templates/core/dev/agent_collaboration.md` and `docs/methodology/roles.md`, under the coordinator's ruling that the Maintainer's order covers every statement of the implementer tier. The search method is now stated.
2. **Light stays, with the reason, for the Maintainer to overrule.** `dev/agent_collaboration.md` > "Review rules" gives heavy only when a change "alters what a high-risk surface does or accepts"; this change raises a capability floor, so it removes no check and accepts nothing new. It does edit `docs/methodology/roles.md`, which is a doctrine surface, so a proposal is required (this one) and I say it plainly: if the Maintainer reads that surface as warranting standard (with a plan), the Decision sets it. When in doubt the rule says take the lighter lane.
3. **Accepted in part.** Table added. Three of the four pieces trace to Haiku trailers (with Opus fixing the breakage). The reflection-grammar piece cannot be traced: the commits that implemented it (`6c6073bcf`, `8d63c1c3e`) have no trailer, so the coordinator's record is the only source and the proposal says so.
4. **Accepted in part.** My own search of `tests/check_cairn.py` found no hit for the phrases; the reviewer's differs. I did not resolve the difference; the verification plan runs `check_cairn.py` before and after the edit, and reads any hit.
5. **Accepted.** Proposal item 2 now says the trivial row wins when both fit.
6. **Accepted.** The "no headroom" sentence is dropped. The wrong-signal bullet now has a count (ten pieces) and a threshold, owned by the Maintainer.

## Decision -- Maintainer -- 2026-12-08

**ACCEPTED** at the light tier, as revised by the Response.

> Accept the Sonnet proposal at light tier

## Implementation closeout -- Claude Opus 5.5 (coordinator) -- 2026-12-08

`3c19135b5` (Claude Sonnet 5.5, Implementer) edits the five files by exact replacement: both model-selection module copies (plan execution and a new light-proposal row at medium, trivial row wins; fan-out prose and row at medium), both `agent_collaboration.md` copies ("Execution at any tier never lowers review"), and `docs/methodology/roles.md`. `cef6b9e22` archives. Checks: `tests/check_cairn.py` clean (232 files); no tests (prose). The signal to read is the fix-commit fraction over the next ten implemented pieces.
