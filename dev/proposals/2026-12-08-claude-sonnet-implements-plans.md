# Medium tier for accepted-plan implementation

**Author**: Claude Sonnet 5.5 (Proposal author)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light work has no plan)
**Opened**: 2026-12-08
**Rules that apply**: bright lines only

## Decision summary

Cairn's model-selection module moves "Accepted-plan execution" and the implementation of accepted light proposals from the low tier to the medium tier, because the shorter plan format leaves the implementer more judgment. Trivial implementation, non-substantive doc tweaks and Decision scribing stay at low.

## Context

The Maintainer's order, 2026-12-08: "move 'Accepted-plan execution' and the implementation of accepted light proposals from low to medium, keeping trivial implementation, non-substantive doc tweaks and Decision scribing at low; the reason is that the shorter plan format leaves the implementer more judgment."

Today `dev/modules/model-selection.md` and its shipped copy `templates/modules/team-gated/model-selection.md` (identical files) set "Accepted-plan execution" to low, and the fan-out section repeats it in two places (the prose "Executing an accepted, reviewed plan is low, including high-risk chunks" and the table row "Accepted, reviewed plan execution").

What the coordinator's record of 2026-12-08 shows, commits on `0.11-dev`, low-tier (Haiku) implementers:

- Left a reflection grammar copied from the retired tool (found in review `d6da1beec`).
- Revised a plan instead of the code (`60e8d3ce0`).
- Left stale awaiting-blocks entries that failed a graph test (fixed in `31ccbf2ad`).
- Removed the native-marks equality test without running it, which broke a graph test (fixed in `905f06fa0`).
- Three pieces needed no code follow-up: the claim fix (`aeaec7299`), the code map (`1777cfd28`) and the Consumer edit (`5bbfa1abd`).

That is four of seven pieces needing a fix commit. This is a small, uncontrolled record, not an A/B test; I did not check how the three clean pieces differ in difficulty.

## Proposal

In both copies of the module:

1. Table row "Accepted-plan execution": floor low to medium. Notes: "Includes non-trivial and high-risk chunks; review, security and Maintainer fences still apply."
2. Add a row "Implementation of an accepted light proposal": medium. Notes: "No plan exists; the proposal is the brief."
3. Keep at low: "Trivial implementation", "Authorized Decision scribing", "Non-substantive doc tweaks".
4. Fan-out section: change "Executing an accepted, reviewed plan is low, including high-risk chunks; ordinary authoring and reviews are medium" to put plan execution with the medium tasks, and change the table row "Accepted, reviewed plan execution | low, including high-risk chunks" to medium. The sentence that high-risk chunks do not downshift stays; only the number changes.

Cost: slightly higher spend per implementation. Medium implementers match the reviewers' tier, so a review no longer has headroom over the author; the review still comes from a fresh session, as now. This changes `dev/.cairn/model-selection-mapping.yml` not at all (it maps tiers to models, and the medium row already exists).

## Rationale

The short plan format names the outcome and leaves choices to the implementer (what to delete, which tests to run, which stale entries to update). The failures above are judgment failures of that kind, not typing failures. The Maintainer set the direction; this records it.

## Alternatives considered

- Do nothing: the four fix commits recur.
- Keep low and add a pre-merge check: adds ceremony for a judgment problem.
- Raise everything, trivial work included: pays for judgment where none is asked.

## Documentation / doctrine surface

`dev/modules/model-selection.md` and `templates/modules/team-gated/model-selection.md`, same edits, by exact replacement. Both are shipped doctrine-tracked text; no model or vendor name enters them. No change to `AGENTS.md` or the mapping file. The agent memory note "Prefer Sonnet subagents" (implementers Haiku) is stale after this and is mine to update on acceptance.

## Evidence / verification plan

Evidence is the commit record above, read by the coordinator; I did not re-read the commits. Verification after the edit: `diff` of the two copies shows no difference, and `python tests/check_cairn.py` passes. No tests, since this is text only. The plan-execution rows are not pinned by any test I know of; I searched the repository for the phrases and found them only in these two files.

## Signals the change is wrong

- Medium implementers also need fix commits at about the same rate.
- Cost per piece rises with no drop in follow-up commits.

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
