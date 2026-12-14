# Teach the architecture module how to decide where code belongs

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Conventions](../rules/conventions.md), [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

After the Architecture reorganization in v0.11.1, give the adopter's agent a short way to decide when to split a file, reuse a helper, isolate a plugin or leave working code together. Draw the examples from this release and apply them to scientific software.

## Context

The [architecture guide](../../templates/modules/team-gated/architecture-review.md) helps an agent find possible reuse. The [assessment template](../../templates/modules/team-gated/architecture_review_template.md#4-extensibility) asks whether a new capability fits through a stable extension point. An agent who has found two similar functions still has to decide which differences matter, whether there is a shared responsibility and where it should live.

Cairn made those decisions repeatedly in this release. Its [release assessment](../measurement/architecture_review.md#v0111-release-assessment--2026-12-13) records where consolidating code helped and where keeping similar code apart made sense. The [Architecture proposal](2026-12-14-codex-architecture-and-consumer.md) adds another example. Use the delivered layout once Step 31 lands.

## Proposal

Put the reasoning beside the existing planning and review instructions. An agent working on a real change should be able to answer “Where should this go?” in the plan it already writes.

1. **Trace one real change.** Follow the entry point to the result a user relies on. Mark what changes together and what changes for different reasons. A long file with one clear job can stay together. A short launcher that decides every format's rules may already need a split.
2. **Find the owner.** Use Code Map and inspect the callers, including unchanged files and shared tools outside the folder. Compare inputs, units, outputs, errors, permissions and which files install together. Share the work when those obligations agree. Keep a necessary difference visible.
3. **Draw the boundary.** Put a common decision in the shared code. Keep each format's interpretation beside its reader. Describe the data that crosses between them. Try placing the next real variation. If adding a new format requires editing a chain of format checks in the shared calculation, revisit that boundary.
4. **Follow the old path once more.** Check whether a move leaves an unused helper or misleading instruction. Use the Consumer when a retirement needs investigation. Keep a supported entry point or external promise until a decision permits changing it.

Use short contrasting examples drawn from the following work. Keep Cairn's historical evidence in the [local assessment](../measurement/architecture_review.md). Translate the lessons into adopter tasks in the shipped guide.

| This release | An adopter's decision |
|---|---|
| [Test graph](archive/2026-12-13-claude-test-graph-plugin-boundary.md) shares progress reading but keeps language-specific visibility rules separate. | Two instruments have one result format. Read that format once. Let each instrument interpret its own missing-value codes. |
| [Meter](archive/2026-12-13-codex-meter-core-and-providers.md) keeps source-specific log interpretation beside each reader. | Two stations label observation times differently. Each reader supplies a time in agreed units. One calculation joins the observations to model output. A reader that needs extra files may own those helpers. |
| [Code Map](../plans/archive/2026-12-12-code-map-package.md) separates traversal, analysis and saved facts. Step 31 proposes sharing the map with the Consumer. | A model inventory and a retirement review both need the same list of inputs. Give one component responsibility for finding the inputs. Let each caller decide what the inventory means. |

Keep the contrasting case already in the assessment template. A small, single-format parser can remain a function. A project gains nothing from a registry with no variation to manage.

## Rationale

The agent can explain the smallest useful change in terms of who calls the code and what must keep working. A file length, similarity score or directory tree alone cannot answer that question. Light tier fits guidance and examples in existing prose. This changes no install selection, command or protected check.

## Alternatives considered

Keeping today's questions leaves the decision method implicit. Prescribing Cairn's folder layout would add machinery to small projects. A separate handbook would put the guidance outside the module the agent already consults.

## Documentation / doctrine surface

Revise the existing installed architecture guide and its source. Fit examples into the existing assessment template where useful. Keep its editable project sections, five lenses and installation markers intact. Preserve adopter assessments on upgrade. Keep local evidence in the existing assessment and descriptive examples in the human guide. Add no required report, review step, folder pattern or test quota.

## Evidence / verification plan

Read the final Step 31 implementation first. Trace one shared helper and one deliberate separation back to their callers. Walk the revised instructions against a second input format with different units and against the single-parser example. Check that the agent can explain where conversion belongs, which calculation stays shared and why a small project may leave its layout alone. Use the prose checks and inspect the rendered module and preserved project text in a disposable installation. No new permanent tests.

## Signals the change is wrong

The instructions force a new package for a single reader, hide a difference in scientific meaning, require the optional test graph or Meter, overwrite a project assessment or ask for another checklist.

## Review -- Codex (independent Reviewer) -- 2026-12-14

**Tier**: usual

The proposal would turn architecture evidence into a practical decision method while allowing a small project to keep a simple layout. I read the proposal, the installed architecture guide and assessment template, the lifecycle rules and the installer mapping. I did not run an installation or inspect the unfinished Step 31 implementation.

1. **The stated place for the decision excludes light work.** The proposal says an agent should answer where code belongs “in the plan it already writes.” The lifecycle in `dev/agent_collaboration.md` > “Plans” says a light proposal gets no plan, however wide the work. An agent implementing a light change has no such record, and creating one would conflict with the proposal's aim to add no required report. Specify where the reasoning belongs when there is no plan, or make the decision method usable without a required written record. A direct read of the revised instructions against both lanes would settle this.

**Foundations**

1. **Should this happen as framed?** The existing guide finds possible reuse, and the template asks architecture questions; a short method connects those leads to an actual change. The no-plan case needs a home.
2. **How does it fit the project?** It builds on the installed guide and its five-lens assessment, and preserves the assessment's project-specific text. Step 31 may change the tool and its placement, so the proposed implementation check against the delivered layout matters.
3. **Best alternative.** Keep the existing questions and add only a worked example to the guide. That costs less text but leaves the decision method more implicit.
4. **What would show it wrong.** An example that recommends sharing code with incompatible units or errors, or that needs a registry for one parser, would undermine the method.
5. **Does any rule weaken or disappear?** The proposal says to retain the five lenses, installation markers and project text; it proposes no explicit rule removal. I have not seen the resulting prose, so I cannot verify that preservation yet.
