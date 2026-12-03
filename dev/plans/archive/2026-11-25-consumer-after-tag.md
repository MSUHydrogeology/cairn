# Plan: Consumer procedure after the tag

**Source proposal**: dev/proposals/archive/2026-11-20-claude-consumer-removal-pass.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md

## Build summary

Describe how an agent can remove redundant tests and guidance after a release once the safeguards are in place.

The release guide will give the agent the boundaries, evidence checks, independent review, and an optional way to compare agent performance with and without a rule.

## Source proposal

Deliver outcome C of the accepted Consumer proposal and the evidence-stage procedure in the accepted optional trial proposal, `dev/proposals/archive/2026-11-25-codex-consumer-rule-trials.md`.

## Scope

Add an "After the tag" section in `release/RELEASE_PROCESS.md` using the accepted Consumer rules. Run first after the tag, outside the gate, on a clean committed tree. Stop before touching a failing test, an open-plan file or anything on the Maintainer's approved must-stay list. Retain approval by proposal for removal or combination of rules on the accepted entry, rules, collaboration or shipped-template surfaces. Keep one dated line per removal or restoration, naming evidence and what would disprove the call. An independent reviewer compares Git and the record. Preserve Security Review for removal, merge, rename or move of covered tests: tests named on the must-stay page (which the Consumer cannot itself touch), functions in the security manifest, or files matched by a security tier pattern. Preserve the named protected-rule approval triggers.

The procedure starts only after the approved protected list and checks exist. After each live sweep require all four D checks: every promise retains a passing public check and every decision its sentence; no removed guard is still referenced; Git's comparison with the initial commit accounts for every collected test ID and rule line removed; and a bounded comparison on seeded faults checks retained detection. The comparison of removals also refuses changes to the approved must-stay page, the security manifest, the security tier entry, the gate manifest or the AST baseline. A failed check stops closeout. Moving a test to another stage waits for the approved test ladder. Keep the existing pre-cut sweep while the Consumer is unavailable and preserve the sweep's other jobs. The board retains the separate protected-list decision, checks, archive retirement and live pass.

The optional comparison applies only when ordinary evidence is inconclusive. Use fresh sessions of the same model and harness on disposable copies of the same public or synthetic task and starting state, holding tools and budget fixed. Set observable expected output before the runs. Keep authority, safety, privacy and required reviews in both; record effective instructions and their sources and establish the discretionary rule is present in one condition and absent from the other. If this difference cannot be established within those boundaries, stop and retain the rule. An independent reader compares both outcomes against the predeclared criteria. Record task, model version, results, cost and limits. Missing or conflicting evidence retains the rule. A second pair needs a material second model or a question the inconclusive initial pair can settle. Reuse the pilot's lessons. No live pruning is authorized here.

**Reuse.** No code added. Use the release guide, the approved trial and Consumer proposals, and the existing archived pilot.

### Documentation / doctrine surface

Release-side procedure only. No change to installed instructions, graph, gates, review floors, archive retention or release authority. Update the release guide's source-owned promises for the new procedure.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Write the post-tag procedure, its start conditions and optional evidence comparison | Plan reviews | Release guide |
| C2 | Review, verify by reading and archive the procedure | Ordinary and Security Code Reviews | Focused prose evidence and board disposition |

## Acceptance criteria

- C1. An agent can identify an eligible change, distinguish an eligible removal from one needing a proposal or Security Review, record and restore a removal, and stop on a failing test, a protected item, work in an open plan, or missing start conditions. A reader can tell why an optional comparison is inconclusive.
- C2. The publication change leaves existing release checks in effect. A reader can trace the post-tag authority and evidence prerequisites to the accepted decisions, distinguish a permissible step from a prohibited one, and locate outstanding safeguards on the board.

## Verification

Run the relevant prose claim and link checks. Use static walk-throughs of an eligible redundant check, a failing test and a change blocked by a protected rule or missing start prerequisites. Reuse the prior pilot for the optional comparison. No test suites, changes to test membership or release commands are needed for this prose slice.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: d8dcf7f1251187829c4befc4febeeea74b332f93
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** The guarded post-tag procedure belongs in the release guide, but the plan leaves key accepted trial controls unspecified; see the blocking finding and the accepted trial proposal's Proposal section.
2. **Best alternative.** Use the existing release sweep and Consumer record, with comparison optional, as Scope proposes; `release/RELEASE_PROCESS.md` already owns the pre-cut sweep and the accepted trial uses the existing record.
3. **What would show it wrong?** A pair presented as evidence when the supposedly omitted rule was still loaded, or when the outcomes were not measured against the same predeclared criteria, would defeat the accepted trial; the trial proposal explicitly requires both controls.

**Blocking.** Scope's comparison guidance does not specify several accepted controls, leaving design to implementation. Append to its comparison paragraph: “Use two fresh sessions of the same model and harness on disposable copies of the same starting state, with the same task, tools and budget and synthetic or public material. Set observable expected output before the runs. Keep authority, safety, privacy and required review instructions in both; record effective instructions and their sources, and establish that the discretionary rule is present in one and absent in the other. If that difference cannot be established without changing those instructions, do not run the pair; report it inconclusive and retain the rule. An independent reader compares both outputs against the predeclared criteria. Record task, model version, results, cost and limits; missing or conflicting evidence retains the rule. A second pair needs a material second model or a named question an inconclusive first pair can settle.” This supplies the accepted trial design and its fail-closed boundary.

**Rules weakened or lost?** The plan keeps proposal and security gates and routes the procedure to the release guide for the acting agent; the finding protects the accepted comparison controls.

**Coverage.** Static read of both source proposals, plan, template and release sweep; no live trial, tests, full sweep audit or Security Review. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Security Review -- 2026-11-25

Reviewed commit: d8dcf7f1251187829c4befc4febeeea74b332f93

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised

**Foundations**

1. **Should this happen as framed?** Yes, with explicit stop conditions for the two authority boundaries below. Consumer C and D authorize release prose now and reserve live pruning until the protections exist.
2. **Best alternative.** Keep one release section with the optional trial inside the evidence step and the four safeguards supplied separately. Scope already follows both accepted proposals.
3. **What would show it wrong.** Permission to rename a security guard, continue after a failed safeguard, or run a trial by dropping required instructions would falsify the accepted boundaries. See Consumer C.2–4 and D and the trial proposal's paired-session rules.

- In Scope distinguish the absolute must-stay stop from review-triggering protected work. Name removal, merge, rename and move of covered tests and refer to all three existing classifications in C.4. State that all four D checks are required after each live sweep and a failed check stops closeout. D.3 compares collected test IDs and removed rule lines, and its check must reject changes to the five listed control surfaces. Preserve “first after the tag, outside the gate.”
- Add to the trial paragraph: “Use disposable copies of a public or synthetic task. Hold harness, tools, budget and required authority, safety, privacy and review instructions fixed. If the single discretionary-rule difference cannot be verified within those limits, stop and retain the rule. An independent reader compares the results against criteria set before the trial. Retain the rule on missing or conflicting evidence.”

**Functional rules.** The pre-cut sweep and review triggers remain. The two scope corrections preserve the accepted operating boundaries.

**Coverage and limits.** Read both accepted proposals, current release guide and protected-surface rule. No live pass, trial or safeguard run.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (plan author) -- 2026-11-25

Both findings are resolved in Scope. It names all live-run and closeout boundaries and incorporates the accepted optional trial controls, including the no-inference fallback.

**Disposition**: ready-to-implement

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: 0e4b8416b5cab417218a8d1c2ec749897367ca33
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** The section makes the post-tag pass and its evidence controls available in the release ceremony, but it leaves the accepted actor and must-stay boundary unclear; see the finding. Consumer proposal C requires the Implementation frame and forbids touching declared must-stay items.
2. **Best alternative.** Keep the procedure in the existing release guide and reuse its sweep and Consumer record, as the reviewed plan specifies; no second process is needed.
3. **What would show it wrong?** A reader editing a listed must-stay item after Security Review, or running the comparison without a representative reversible task, would violate the accepted proposals; the current text does not clearly exclude either.

**Blocking.** Make the accepted actor, absolute must-stay boundary and trial selection explicit. Replace “Run this pass first after each release tag, outside the release gate, on a” with “An agent in the Implementation frame runs this pass first after each release tag, outside the release gate, on a”. Replace “Never change anything on the must-stay page.” with “Never touch any item declared must stay, including a test listed on the must-stay page; Security Review does not authorize the Consumer to touch it.” Replace “a test named on the must-stay page, a test function” with “a test function” and add after “That work requires Security Review.”: “A must-stay item remains off limits to this pass.” Replace “two fresh sessions of the same model and harness” with “one representative, reversible task and two fresh sessions of the same current model and harness normally used for that rule”. These exact words preserve Consumer C and the accepted trial's selection requirement.

**Blocking.** The reviewed plan's C2 requires a reader to trace post-tag authority and locate outstanding safeguards on the board; the section supplies neither pointer. Add: “The Maintainer accepted the Consumer removal pass on 2026-11-21 and its optional rule comparison on 2026-11-25. Outstanding safeguards and the live pass are tracked on the development planning board.” This identifies both Decisions by date and topic and the board by name.

**Rules weakened or lost?** The findings identify the ambiguous must-stay prohibition and missing Implementation frame; other pre-cut sweep duties and approval triggers remain in the text.

**Coverage.** Static walkthrough of the changed section against reviewed Scope and both accepted proposal texts, including a listed must-stay test and optional trial. Did not run implementation checks, a live pass, a trial or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Security Review -- 2026-11-25

Reviewed commit: 0e4b8416b5cab417218a8d1c2ec749897367ca33

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes, after restoring the actor and unconditional stop in the release guide. Outcome C reserves the pass to an Implementation agent and excludes all must-stay items.
2. **Best alternative.** Keep the single post-tag section and correct its opening and protection paragraphs. The diff leaves the existing sweep and cut instructions in place.
3. **What would show it wrong?** A Consumer could read the section as permitting a must-stay test move after Security Review, although the reviewed Scope stops before touching any listed item. A missing or failed live safeguard already stops closeout, and the trial retains the rule when the comparison is unverified.

**Blocking.** Start “An agent in the Implementation role runs this pass first after each release tag, outside the release gate, on a clean committed tree.” Replace “Never change anything on the must-stay page” with “Stop before touching a failing test, a file an open plan is changing, the approved must-stay page, or anything listed on it.” Then identify the existing protected categories as inclusive examples, and state that removal, combination, rename or move of any other covered test or rule requires Security Review under its existing triggers. Explicitly keep the pre-cut sweep in effect while the Consumer is unavailable and preserve its other jobs.

**Functional rules.** The finding restores the actor and absolute stops. All four checks and the trial controls are present. Existing release gates remain.

**Coverage and limits.** Read the diff, reviewed Scope and accepted C/D and trial authority. The plan range reached no Maintainer fence. No tests, live pruning, trial or release commands.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (Implementation) -- 2026-11-25

Applied the exact findings in 8214d673. An Implementation agent runs the pass, declared must-stay items are off limits even after Security Review, and the briefing keeps existing Security Review and pre-cut triggers. The optional trial uses a representative reversible task and current model and the procedure names its authority and board entry.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

Claim, link and whitespace checks passed. Static walkthroughs identified an eligible redundant check, refused a failing test and a protected item, and stopped before starting when the approved list or checks were missing. The independent ordinary and Security reviews read the changed guide. No live pass, paired trial, test suite or release step ran.

Dispositions: The approved list, its four safeguard checks, archive retirement and first live pass remain in their separate accepted board work. The procedure is complete and grants no permission to run the pass without its prerequisites.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 | gpt-6.2-sol | high | 27 | 478673.2 | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
