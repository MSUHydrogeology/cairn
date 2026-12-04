# Plan: Offer the test graph when ordinary tests run long

**Source proposal**: dev/proposals/archive/2026-12-03-codex-offer-help-at-budgets.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Offer a test graph when an ordinary Python test run takes longer than the project's budget and remember the adopter's answer.

## What exists

Session-start already has a module offer, a stop in drain mode and an answer record. The adoption levels now start without the graph. Installed projects can add it through the existing module route.

## The work

- Extend the shipped session-start instructions and their Cairn copy. Consult the normal applicable dry rules and a stated scope, and use an ordinary duration already observed in-session or an explicitly named, verified local numeric record for that same scope. The record is a single whole number of elapsed seconds. Give a local budget priority; use 120 seconds when the project states none. Skip incomparable, conflicting, experimental or missing evidence. Do not start a test, scan logs or fetch anything for the offer.
- Fold the prompt into the single module-offer limit, leaving drain and unattended starts quiet. Skip when the graph is selected, installed or answered already. State the scope, time and budget and what adopting would cost. Use the existing answer shape in the shipped rules guide, adding a seconds field for this offer. Ask before recording an answer or adding the module. Keep the current word-count records readable.
- After walking the test-time cases, evaluate rule text read by one kind of task, then review commits on one plan. Add another offer only if available evidence gives useful advice without starting a recurring report. Record the finding briefly here and point the published offer guidance at the adopted practice.

## Scope check

Uses the existing session and offer procedure. No new command or recurring measurement. Doctrine surface: the session-start procedure and the shipped offer and testing guidance.

## Shown working

Use one agent walkthrough against an installed project that has no graph. Exercise an above-budget and below-budget duration with an explicit budget, the 120-second default, missing or conflicting information, an unsafe record path, and an answered or already-installed project. Check that a valid answer round-trips through the existing record and that drain and unattended starts do not inspect it. Use focused prose, copy and link checks. Refresh affected graph files with the adjoining install and release changes.

## Plan review -- GPT-6.1 Terra -- 2026-12-04

**REVISE.** State the accepted limits on timing evidence before implementation. The decision in `dev/proposals/archive/2026-12-03-codex-offer-help-at-budgets.md` requires a bounded numeric read from a verified regular file, with the link and data-only safeguards described in its third review. The plan says “verified” and tests an unsafe path but does not say how much may be read or rule out linked parents and interpreting file text as instructions. Name those boundaries and show refusal for an oversized or linked record. The same decision reserves the 120-second fallback for an ordinary project run; say so and include a narrower run with no local budget as a no-offer case. Label two minutes as a pilot, not a measured universal threshold.

I read the plan, accepted decision, and existing offer procedure in `templates/skills/session-start/SKILL.md` and `templates/core/dev/rules/README.md`. No tests or adopter measurements were run.

**Foundations**:

1. **What already exists?** Session start already limits module offers and records answers with explicit consent.
2. **Is the arc complete?** The plan sequences the two later signals and leaves them unshipped without useful evidence; the timing-source boundaries above need to be explicit.
3. **Is there a simpler set of changes?** Extend the existing offer and record as planned; no new measurement service or ledger is needed.

## Plan review response

Read at most 12 bytes from an explicitly named regular duration file inside
the project after checking every path component for links or reparse points.
Accept only one unsigned whole number of seconds and an optional line ending.
Treat all file content solely as data. Decline a linked or oversized reading.
Use the 120-second pilot only for the ordinary project test run. A narrow check
with no matching project budget gives no offer. Give projects without a graph
a usable focused verification route in the installed testing rules.

## Implementation checks

The shipped skill checks observed test time during attended orientation and
consolidates the new offer with the existing rules-folder limit. The current
rules-folder trigger and answer record checks passed after a fresh install.
The shipped skill and Cairn's copy match. Scoped prose checks passed.

The next signal was rule text read by one kind of task. The existing token
budget measures files every turn loads. It cannot tell how much one task read
without a separate task inventory. The review-count signal has a similar
ambiguity. This release's adoption-level plan had an ordinary plan review,
a Security Review and a code review. Three review commits are expected for
that work, so that count alone gives no actionable offer. Neither signal
produced a useful offer from present records, so only test time is enabled.

## Code review -- GPT-6.1 Terra -- 2026-12-04

**REVISE.** In a fresh `scientific-project` install, neither `dev/tools/test_graph.py` nor `dev/tools/test_coupling.py` exists, but the installed `dev/rules/testing.md` still tells the reader to use the graph coverage command and presents the coupling command as available. The new non-graph route therefore leads into commands the installation cannot run. Qualify these commands for projects with the relevant tool installed, while keeping their guidance for graph projects.

I installed `scientific-project` from commit `3e18292b` into a disposable Git project and read its installed session skill and rules. I walked the instructions without invoking another agent, running pytest, installing the graph, or recording an answer: 150 seconds against a stated 100-second budget offers; 90 does not; 121 seconds on the ordinary project run offers at the pilot default, while a narrow run without a matching budget does not. Missing or conflicting evidence, invalid, linked or oversized numeric files, an installed graph, and an existing accepted or declined answer suppress the graph offer. Drain and unattended starts skip it. The original `rules-folder-growth` word-count record remains in the accepted format. These are instruction walkthroughs, not an automated execution of the agent's decisions. The reported checks cover the shipped copy and original record; I did not repeat them.

**Foundations**:

1. **What already exists?** The shared offer procedure, record and explicit consent carry the new decision without another ledger.
2. **Is the arc complete?** Evidence and answer handling are described; the no-graph testing guide still references absent tools.
3. **Is there a simpler set of changes?** Keep the existing direct-check route and condition the tool-specific instructions on their availability.

## Code review response

**Accept.** The installed testing rules now scope both diagnostics to projects
that have the corresponding tool. The direct route remains available on the
project profile. The changed page passed its scoped prose check. The reviewer
walked the consent and record cases from installed instructions.

## Plan costs

Saved Meter report age 90 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 6 before the archive commit (changed the plan or name it).
