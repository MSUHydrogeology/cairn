# A consumer: a removal pass after each release, and plans that retire

**Author**: Claude (Strategy), drafted by Claude Sonnet 5.5 (`claude-sonnet-5-5`)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy — the pass removes tests and rules, some beside security guards; it changes the release process and files the gate manifest names; and one page protects a guard from removal.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-20
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/working-agreements.md, dev/rules/conventions.md
**In brief**: After each release, one pass whose only job is to remove tests and rules that no longer earn their place, guarded by a page of what must stay, so Cairn stops only growing.


## Decision summary

**Conclusion.** Cairn only adds; nothing removes. A "consumer" does: a pass after each release tag whose only verb is remove, guarded by one page, in the Maintainer's words, of what must stay. He sees no list of tests or rules, only three numbers: the gate's main test run time, what left, and what came back.

**The change.** Leftovers leave a plan at its disposition (A), archived plans leave at the next release tag (B), and an agent removes tests and rules after each tag (C), guarded by a page of what must stay and four checks (D). The first pass runs in v0.9 (E).

**Choices, decided 2026-11-21.** (1) The archived plans go in one step at the first pass, after each citing proposal gets a line naming the tag and path. (2) The gate's main test run should take at most 20 minutes (61 at 0.8). (3) The pass takes over the rules-and-tests part of the seventh release sweep.

## Context

The hand-run test cut of 8 to 13 November took test functions from 4,071 to 3,138; seven days later the tree held about 270 more.

## Proposal

All five outcomes are authorized; later ones wait on the board for their condition.

**A. Plan disposition.** The plan template's closeout gives every leftover one of four outcomes: fixed; rejected, with a one-line reason (dropping accepted scope still needs the Maintainer's word); a one- or two-line follow-up on `dev/PLANNING.md`; or an issue, which carries any detail the work needs. Lessons go to the session's reflection in `dev/reflections/`; a plan carried by a sub-agent hands them to the coordinating session, and the handoff summary turns each into a rule or a board line or prunes it. Nothing is added to the proposal, which stays the record of what was decided and why. Live documents cite the proposal, not the plan. It ships to adopters in v0.9 and is B's prerequisite.

**B. Plans retire at the tag.** After a tag, each archived plan the tag holds is removed (A leaves no open work in one); a README in the archive folder names the tag. For those archived today, each citing proposal first gets one line naming the tag and path. The removal is one commit holding only deletions under `dev/plans/archive/` and the archive README. Any change to the two generators (`tests/gen_legacy_passes.py`, `tests/gen_legacy_code_review_passes.py`), their pins or the gate manifest is its own commit, follows `release/REANCHOR_RUNBOOK.md`, and is named in the signing record the Maintainer reads.

**C. The consumer.** An agent in the Implementation frame runs it first after each tag, never in the gate. It starts on a clean committed tree. It adds no text to `AGENTS.md` or `RULES.md`. Its licence is a new section "After the tag" in `release/RELEASE_PROCESS.md`, four lines:

1. It removes or merges a test, or moves it between tiers the certifying run still runs. It may remove or merge a rule only by a proposal when the rule is in `AGENTS.md`, `RULES.md`, `dev/rules/`, `dev/agent_collaboration.md` or a shipped template. It adds no rule and changes no behaviour.
2. It never removes a failing test, and never works on files an open plan is changing.
3. It never touches what a person has declared must stay.
4. It decides for itself and records each call: the item, the evidence, and what would show the removal was a mistake. A removal or merge of any test or rule that `dev/rules/protected-surfaces.md` ("Tests exempt from the promise-only cut") names goes only through a Security Review, as today. That covers any removal, merge, rename or move of a test named in `dev/must-stay.md`, of a test function in a file `tests/security_manifest.py` lists, or of a file a `security` pattern in `tests/test_tiers.json` matches. The second agent's pass covers the rest; that agent did not run the sweep, and reads Git's own comparison as well as the record. The Maintainer is not shown a list of tests or rules.

Each removed item leaves one dated line; a restore adds one. Moving a test to a later stage waits for the test ladder in the tightening proposal.

**D. Must-stay page and four checks.** `dev/must-stay.md` changes only by the Maintainer's Decision, plus a Security Review for a security guard. After each sweep: (1) every promise keeps a passing public check and every decision its sentence; (2) nothing still names a removed item as its guard; (3) nothing is gone that the sweep's record does not name, where "gone" is read from Git's comparison with the commit the sweep starts from, as collected test IDs and removed rule lines, not only files; (4) one comparison on seeded faults shows whether the new tests miss what the old caught. Checks 2 and 3 are one small script under `tests/`. The same script fails if the sweep's commits change `dev/must-stay.md`, `tests/security_manifest.py`, the `security` entry of `tests/test_tiers.json`, `tests/fixtures/gate_manifest.json` or the AST baseline. `dev/must-stay.md` joins the high-risk list in `dev/rules/protected-surfaces.md`. The plan for D fixes the seeded-fault set and its cost, and names the record behind each line of the page.

**E. First pass.** It runs on Cairn's tree in v0.9, after the defect arc. It first records its starting numbers and what counts as failure: a check that fails, many restores, or a gate run no shorter.

**Not covered.** The entering side (the test ladder, rules that lapse unless renewed, the smaller entry file) belongs to the tightening proposal.

## Rationale

Agents decide because the Maintainer cannot judge a list of tests, and a sign-off he cannot judge is no control. What must stay is written once, in his words, and checked after the cuts.

## Alternatives considered

- **Keep the sweep inside the gate, with a list for him.** Totals grew, the list cannot be judged, and the gate takes most of a day.
- **Another one-off campaign.** The tree regrew within a week.
- **A "what can go?" question in every review.** A cue naming only removal draws more removal ideas than one naming both.

## Documentation / doctrine surface

Proposed paths:
- `dev/must-stay.md` — the must-stay page; lands with the first plan.

Edited in plans: `release/RELEASE_PROCESS.md`, the plan template's closeout, `docs/methodology/plans.md`, `docs/methodology/lifecycle.md`, `dev/tools/board.py`, `dev/rules/planning-board.md`, the session-end skill, the plans archive and its README, `tests/test_tiers.json`, the two generators and `dev/rules/protected-surfaces.md`.

## Evidence / verification plan

### Tests required

The script must find a planted removed test that a document still names as a guard, and a removal the record omits. After B, `link_check` and the board pass over the whole tree, and the two generators run or skip removed files. The first pass records counts before and after (test functions, guidance words, gate minutes), the four checks' results and next-window restores.

### Examples / smoke checks

A first draft of Cairn's must-stay page: tests that security and release records name as guards; refusal and hostile-state tests; steps only the Maintainer takes (push, re-anchor, merge to master, Decisions); refusals that protect data.

#### Security preflight

The script does not trust the remover's record: it reads what is gone from Git's comparison with the starting commit, and is shown failing on a planted guard-named removal and on a removal the record omits. The pass breaks toward keeping: an unreadable record or page stops it, and it never edits the gate manifest, the baselines or anything the Maintainer signs. Left open: an agent that misjudges a promise, a silent loss no declared promise covers, and a merge that keeps a test's name but drops its assertion, which passes checks 1 to 3.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

A defect traces to a removed test or rule. Restores stay zero for three releases (too timid) or are many in one (too bold). The gate's main run is no shorter after two passes. Questions to the Maintainer exceed a few a pass. Calls lack recorded evidence.

## Scope delta

**Scope delta**: preserved. Nothing accepted is dropped; two things move: the seventh sweep's rules-and-tests part, from the gate to after the tag, and archived plans, from the tree to the tag.

## Assurance path

**Assurance path**: high-assurance. The pass removes tests and rules beside security guards.

## Review -- Claude Sonnet 5.5 (`claude-sonnet-5-5`) -- 2026-11-20

```
Reviewed commit: 033cc5ca
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

Condensed on 2026-11-23. Blocking 1 to 3 (the existing rule for cutting guard tests, the board's reading of the closeout, a check that removing the archive breaks nothing) are closed in the text above; non-blocking 4 to 7 were accepted.

## Review -- Claude Opus 5.5 (`claude-opus-5-5`) -- 2026-11-20

```
Reviewed commit: 734de816d82af50c1d5b70a892886f4a516e47bd
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

Condensed on 2026-11-23. Blocking S-A to S-D (guards and governing text, the script's fence, reading Git by test ID, the signing record) are closed in the review's own words in C, D and B; non-blocking S-E to S-G were accepted.

## Response -- Claude Fable 5.2 (Strategy, author of the design) -- 2026-11-20

All seven blocking findings were accepted and folded into the text above; nothing was declined. One error was Strategy's own: the design spoke of a later test tier that does not exist.

**Elapsed**: unknown. **Tokens**: unknown.

## Decision -- Maintainer (scribed by Claude Fable 5.2) -- 2026-11-21

**Tier**: heavy

**ACCEPTED.** Asked whether he accepts the proposal with Strategy's picks (remove the archived plans in one step, a 20-minute limit for the gate's main test run, the pass replacing the rules-and-tests part of the release sweep), the Maintainer chose:

> "Accept, your picks (Recommended)"

Choices 1 (a), 2 (20 minutes) and 3 (a) are settled, at the heavy tier.

**Elapsed**: unknown. **Tokens**: unknown.

## Decision -- Maintainer (amendment, scribed by Claude Opus 5.5) -- 2026-11-23

Choice A is replaced and B simplified, in the Maintainer's words (chat, 2026-11-23): "the rule should become at plan disposition: either it gets fixed, rejected, put on the PLANNING.md board as a one- or two-line follow-up, or filed as an issue"; "I don't think we should put evidence type things back in the proposal"; finished plans "should exist until a release"; and "Lessons are something we should be keeping in dev/reflections that get summarized at handoff." A and B above are revised in place to match. Choices 1 to 3 stand.

**Elapsed**: unknown. **Tokens**: unknown.
