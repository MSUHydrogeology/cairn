# Give a project that adopts Architecture a first review and a next one

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Conventions](../rules/conventions.md), [Planning board](../rules/planning-board.md), [Testing](../rules/testing.md)

## Decision summary

When a project adopts Architecture, schedule its first system-wide review and keep one next review visible on the planning board.

The agent looks for work the project could make easier to change or test. A review can conclude that the current design fits. Use the existing assessment to record what the agent found. The Maintainer still decides whether to change the design.

## Context

The [module](../../templates/modules/team-gated/architecture-review.md) says it adds no standing routine. The [onboarding task](../../install/_scaffold/config.py) points to the assessment. A plan can lead to a search for similar code, but the team may never ask whether the original division of work still makes sense. The Maintainer initiated this release's reorganizations.

[Step 33](2026-12-14-codex-architecture-guidance.md) teaches how to examine a system. A separate question remains. Who starts that examination when nobody has proposed a change?

## Proposal

**At adoption.** The agent doing the existing Architecture onboarding task reads the guide and schedules the first review on the project's board. If there is working code, review it at the first planning opportunity. For an empty project, use the first end-to-end workflow as the trigger. On an existing installation, the next developer who takes up planning checks for a review row. If the project has already assessed its structure, use that assessment to choose what comes next. Keep project edits and avoid duplicate rows.

**As work proceeds.** Put a short direction at Developer entry in the collaboration guide. Where Architecture is in use, the agent choosing work reads the project's actual board and checks the review trigger. The agent finishing a milestone checks it too. An arrived milestone or date makes the review a candidate for the next authorized work. A board entry grants no permission to start during session orientation. The board tool need not interpret dates or prose. If two recent changes touched the same unrelated components, or testing a single calculation requires setting up the whole application, bring the review forward and name the example. Do not interrupt an active assignment.

**During the review.** The agent follows the architecture guide, starting with the whole project. Compare related workflows, inspect maintenance and test costs and identify the strongest improvement worth considering. Use Code Map where useful. The Consumer can help investigate a suspected leftover. Running a removal pass, changing the design and adding tests each retain their own authority. This is an assessment of the software. It adds no round of artifact review and confers no release approval.

**At close.** In the existing assessment, record the evidence, recommendation or reason to keep the current structure, and any uncertainty. Update the same board row with one concrete next trigger and the assessment link. Prefer a milestone the project already tracks. For example, after adding a second station format, check whether conversion still belongs in the readers. If no milestone is planned, use a calendar date that fits the project's pace. When a milestone disappears, replace it during ordinary board maintenance. A matching release assessment can do this work once. A release never waits on it.

Example of a project-owned row, with the assessment link resolved relative to that project's board.

```text
| 4 | Review how station data reaches the model | After the second station format lands | [Assessment](measurement/architecture_review.md) |
```

## Rationale

The project sees one upcoming review and a reason for its timing. An inactive project incurs no background work. The cost is one board row and time spent reading the system at the chosen milestone. A date can pass between sessions. The next agent checks it when planning resumes.

## Alternatives considered

A release-only check misses projects that rarely publish. Reviewing the entire system on every plan repeats the work and misses light changes. A timer, new command or generated report would add maintenance without choosing a useful question.

## Documentation / doctrine surface

Give the review cycle one home in the installed architecture guide. Point to it from the existing assessment's setup instructions and the local and shipped collaboration guides. Keep the local assessment and release sweep consistent. Preserve editable assessments and the five existing lenses. Leave plan and proposal templates, installer behavior, session automation, the board reader and release conditions unchanged.

## Evidence / verification plan

Walk a new empty project, an established project with an edited assessment and a project without Architecture through onboarding and the next planning session. Follow a milestone, a date and an early warning from the board to the guide, the existing assessment and the next row. Check that a coincident release assessment runs once, that a project without the module has no new duty and that a review finding alone never authorizes implementation. Check installed links, claims, snippets, content and neutrality. No new permanent tests.

## Signals the change is wrong

The review still waits for the Maintainer to recognize a design problem, the agent has to infer the trigger from an optional guide, two rows accumulate, local assessment text is replaced, a quiet project repeatedly runs scans, or a release waits for the review.

## Review -- Codex (Reviewer) -- 2026-12-14

**Tier**: usual

The proposal gives an Architecture project a visible occasion to assess its whole design, while leaving actual design changes to the Maintainer. The board and existing assessment offer a small way to remember the next occasion without a timer or a release gate.

**Finding 1.** The existing onboarding text contradicts the proposed standing duty. `install/_scaffold/config.py:2513` tells an adopter that Architecture yields “no expanded architecture obligation”; the proposal adds an ongoing board trigger and review. The documentation surface leaves installer behavior unchanged but does not account for that generated text. An adopter could follow the onboarding result and miss the cycle. Identify how the shipped onboarding text will be made consistent with the new duty, while preserving the stated installer behavior and adopter edits, and include that route in verification.

**Foundations**

1. **Should this happen as framed?** A board trigger is a proportionate way to make periodic assessment visible; its timing remains a project judgment.
2. **How does it fit the project?** It builds on the installed Architecture guide, onboarding task, assessment and board. The current module explicitly says it adds no standing routine, so that statement also needs updating.
3. **Best alternative.** Keep assessments on demand; this avoids recurring work but depends on someone recognizing the need first.
4. **What would show it wrong?** Repeated reviews with no useful question, duplicate rows, or a release waiting on the assessment would challenge the proposal's benefit and boundaries.

**Does any rule weaken or disappear?** The existing module's no-standing-routine statement changes deliberately; I found no proposed weakening of change authorization or release checks.

**Coverage.** I read the proposal, the module, Cairn's assessment, the onboarding inventory and board rules. I did not run an installation or simulate the proposed workflow; the proposal's verification plan calls for those scenarios. The frequency and benefit of future reviews remain unmeasured.
