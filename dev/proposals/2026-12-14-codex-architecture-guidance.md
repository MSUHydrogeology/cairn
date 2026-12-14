# Have agents find and propose improvements to a system’s structure

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: proposal usual 1cff70d6c (Codex, 2026-12-14)
**Rules that apply**: [Conventions](../rules/conventions.md), [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Have the agent look across a working system and propose a better structure when it can show what that would make easier to change or test.

An architecture review should discover opportunities before the Maintainer has to name a file to split. During ordinary changes, follow the affected workflow far enough to spot a wider problem. Use the same approach in the release assessment across the project. Bring the Maintainer a concrete recommendation with evidence, an example of how the next change would work and the cost of moving. Leave the decision with the Maintainer.

## Context

The Maintainer initiated this release's reorganizations. The agents could keep adding to a flat group of tools without asking whether several of them were implementing the same responsibility. A search for a helper by name misses this problem.

[Meter's proposal](archive/2026-12-13-codex-meter-core-and-providers.md) found one 799-line reader interpreting three providers and separate assignment code naming providers too. Moving the reader alone would still have left provider rules in two places. The [test graph review](archive/2026-12-13-claude-test-graph-plugin-boundary.md) found language-specific decisions inside an existing shared core. A tidy folder tree can conceal the same problem.

The [architecture guide](../../templates/modules/team-gated/architecture-review.md) helps an agent find possible reuse. The [assessment template](../../templates/modules/team-gated/architecture_review_template.md#4-extensibility) asks whether a new capability fits through a stable extension point. An agent who has found two similar functions still has to decide which differences matter, whether there is a shared responsibility and where it should live.

Cairn made those decisions repeatedly in this release. Its [release assessment](../measurement/architecture_review.md#v0111-release-assessment--2026-12-13) records where consolidating code helped and where keeping similar code apart made sense. The [Architecture proposal](archive/2026-12-14-codex-architecture-and-consumer.md) adds another example. Use the delivered layout once Step 31 lands.

## Proposal

Make the agent responsible for the first diagnosis. Put this method in the guide and the existing assessment prompts. Use the five existing lenses. No new ceremony.

1. **Look across the system before choosing a file.** In an architecture or release review, start with the top-level programs, packages and tests. Group them by the work a user asks for. Include notebooks, background jobs and unchanged code. Identify who reads, interprets, decides, calculates and reports. Trace two related journeys end to end. Where does the same decision appear twice, or one file own several decisions that change independently?
2. **Find the cost in real work.** Read a recent change and its tests. Look for edits repeated across siblings, a growing list of format checks inside a shared calculation, imports reaching into other components' private code, and an isolated rule that needs an entire application to test. Use Code Map for leads. Follow calls and compare responsibilities even when names and implementations differ. Look outside the folder for an existing owner.
3. **Test a different organization on paper.** Choose the most consequential example. Compare leaving it alone with the smallest useful reorganization. Sketch the current and proposed paths from input to result. Name the shared decision, its inputs, units, outputs and failures. Place each genuine variation with the reader or plugin that understands it. Preserve independent checks and installation boundaries. A file move that leaves two owners of the same decision has not solved that problem.
4. **Replay a change and a test.** Walk the last real change and the next credible variation through both designs. Name the files and decisions each would touch. Show where a caller could check the shared result with a small input, which public Promise that test would guard and which end-to-end checks still matter. Distinguish observations from expected savings. Never weaken a test to make a design look simpler.
5. **Bring the finding forward.** In the existing assessment, proposal or plan, lead with the change worth making, its evidence, the cost of moving callers and tests, and what to preserve or retire. Include the case for staying put. For routine work, inspect the affected workflow and its siblings in proportion to the change. Raise a wider opportunity when evidence appears, even on a light change with no plan. Carry on with the requested work and seek a Decision before widening scope. No separate record is required for a light change.

Use short contrasting examples drawn from the following work. Keep Cairn's historical evidence in the [local assessment](../measurement/architecture_review.md). Translate the lessons into adopter tasks in the shipped guide.

| This release | An adopter's decision |
|---|---|
| [Test graph](archive/2026-12-13-claude-test-graph-plugin-boundary.md) shares progress reading but keeps language-specific visibility rules separate. | Two instruments have one result format. Read that format once. Let each instrument interpret its own missing-value codes. |
| [Meter](archive/2026-12-13-codex-meter-core-and-providers.md) keeps source-specific log interpretation beside each reader. | Two stations label observation times differently. Each reader supplies a time in agreed units. One calculation joins the observations to model output. A reader that needs extra files may own those helpers. |
| [Code Map](../plans/archive/2026-12-12-code-map-package.md) separates traversal, analysis and saved facts. Step 31 lets the Consumer reuse the scan. | A model inventory and a retirement review both need the same list of inputs. Give one component responsibility for finding the inputs. Let each caller decide what the inventory means. |

Work one example through from discovery to recommendation. A notebook and a batch tool each read a station file, convert timestamps and join observations to a model. A third station adds a time zone. Inspect both paths and their tests. If joining requires a full run to check one missing hour, show how one shared join on dated observations can be checked with two rows. Put time interpretation in each reader. Retain checks that both entry points pass the correct units. Explain when conversion must stay separate, for example when a station reports a daily total and another reports an instantaneous rate.

Keep the contrasting case already in the assessment template. A small, single-format parser can remain a function. A project gains nothing from a registry with no variation to manage.

## Rationale

The agent can explain the smallest useful change in terms of who calls the code and what must keep working. A file length, similarity score or directory tree alone cannot answer that question. Light tier fits guidance and examples in existing prose. This changes no install selection, command or protected check.

## Alternatives considered

Keeping today's questions leaves the decision method implicit. Prescribing Cairn's folder layout would add machinery to small projects. A separate handbook would put the guidance outside the module the agent already consults.

## Documentation / doctrine surface

Revise the existing installed architecture guide and its source. Fit examples into the existing assessment template where useful. Keep its editable project sections, five lenses and installation markers intact. Preserve adopter assessments on upgrade. Keep local evidence in the existing assessment and descriptive examples in the human guide. Add no required report, review step, folder pattern or test quota.

## Evidence / verification plan

Read the final Step 31 implementation first. Start the example with a project layout and a requested change, without naming the duplication. Verify the instructions lead to both callers, the scattered decision and its testing cost before proposing an owner. Check that the suggested change reduces repeated decisions and that the promised result remains testable through a public entry. Check the instructions against both a planned change and a light change. Trace one shared helper and one deliberate separation back to their callers. Walk the revised instructions against a second input format with different units and against the single-parser example. Check that the agent can explain where conversion belongs, which calculation stays shared and why a small project may leave its layout alone. Use the prose checks and inspect the rendered module and preserved project text in a disposable installation. No new permanent tests.

## Signals the change is wrong

The instructions wait for the Maintainer to suggest a split, stop at similar functions, equate a new folder with better design, force a new package for a single reader, hide a difference in scientific meaning, require the optional test graph or Meter, overwrite a project assessment or ask for another checklist.

## Review outcomes

1. Taken. The method applies with or without a plan. The evidence step checks both cases.

## Decision -- Maintainer -- 2026-12-14

**Tier**: light

**ACCEPTED.** The Maintainer wrote

> Accept the revised Step 33 at light tier

## Implementation verification -- Codex -- 2026-12-14

I followed the station example from the two outputs through time conversion and matching. Both callers need the same rule for missing hours. Two observations can exercise that rule directly. A daily total still needs a different interpretation from a rate. The existing one-format parser has no second interpretation to manage and can stay a function. The working-tree instruction reaches changes with and without a plan.

I traced the shared source walk to both Code Map and discovery. Only the former opens the cache. I checked the revised guide and five-lens assessment in a disposable installation. Upgrade kept the project's own assessment. The claim, link, snippet, content and neutrality checks passed. I used examples and inspected code. I did not measure an adopter's future maintenance savings or run a live Consumer pass.
