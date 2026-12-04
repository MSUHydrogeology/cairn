# Architecture improvements and clearer adopter documentation

**Author**: Codex (Strategy)
**Model**: GPT-6.2 Sol
**Date**: 2026-11-27
**Status**: settled
**Type**: product-strategy
**Surfaces this would feed**: the two adopter items on the [v0.10 board](../PLANNING.md), the optional architecture-review module, and Cairn’s public documentation.

## Summary

Help adopters turn one architecture finding into a verified improvement, and help prospective adopters see what Cairn adds before they install it. Extend the existing review frame and public entry pages. A single before-and-after architecture example can support both changes.

## The question / felt gap

Can a team use an architecture review to make a better next decision? Can a scientist encountering Cairn find out what it adds, what an install contains, and what using it looks like?

## Method

Read the shipped architecture module and rubric, Cairn’s own recent assessment, and the public routes from the README and site to the adopter guides, examples, and case studies. Compared the site’s on-ramp target with the paths tracked in the checkout. This establishes what the materials currently say and where they point. Reader comprehension and the effect on adopter architecture remain unmeasured.

## Findings

### Architecture improvement

The module already provides five review lenses, a read-only code map, examples for inherited and new designs, and a place to rank consolidation opportunities. The map analyzes Python symbols and reports other languages as unsupported for symbol analysis. Teams can still trace a mixed-language workflow through its files, interfaces, and behavior. [Module](../../templates/modules/team-gated/architecture-review.md) · [Review frame](../../templates/modules/team-gated/architecture_review_template.md#contrasting-applications) · [Code map](../../docs/code-map.md)

Cairn’s own assessment illustrates how to go beyond a score. Two sets of test fixtures looked alike. One was removed after checking that the public-command tests did not use it. A second pair stayed separate because the tests exercised different install presets. The assessment records each choice and the behavior that needed to remain covered. [Release assessment](../measurement/architecture_review.md#release-assessment)

Add a short **What should we change?** section to the existing frame. Start with one adopter workflow. Name the observed friction, recommend the smallest worthwhile change, identify the behavior or scientific assumption it must preserve, and state what would show the improvement helped. Route worthwhile work through the project’s existing change process and link the result back to the review. Record why the current design should stay when it already serves the project. Use focused evidence from that workflow, such as a public path check or an independent scientific check when a research assumption changes.

For a legacy system, trace two import paths that disagree on missing values and share normalization only where their intended behavior agrees. For a new system, a simple workflow with explicit inputs, units, and outputs may already be the right design. The same prompts support both cases. An adopter should be able to finish the review with a concrete next action or a reason to keep the design.

### Adopter documentation

The README and project site explain the purpose and lifecycle. The comparison with familiar practices, installed inventory, runnable examples, and real-project stories live in separate guides. The site source still links **Choose how much to adopt** to the old on-ramp path. The tracked guide is under `install/on-ramp/`. [README](../../README.md) · [Site source](../../docs/index.html) · [On-ramp](../../install/on-ramp/README.md)

Use the existing README and site to answer four questions in order.

1. **What problem does it solve?** Keep scientific assumptions, decisions, and evidence understandable as collaborators and agents change.
2. **What does it add?** Put independent review before consequential coding and keep the decision and its evidence beside the code. Explain the overlap with Git, ordinary review, and lab notebooks. [Related practices](../../docs/related-practices.md)
3. **What would I get?** Show what a small install adds, which modules are optional, and where a new or inherited project should start. Keep the handbook path visible for readers who want to try the method first. Align the public architecture module description with the shipped guidance for both new and legacy systems. [Templates and modules](../../docs/templates.md) · [On-ramp](../../install/on-ramp/README.md)
4. **Can I see it work?** Link directly to the runnable water-budget example and a short account of what review caught in LHM or `modflow_tools`. The examples are instructional. The case studies share Cairn’s maintainer and show how the method was used. [Worked examples](../../examples/README.md) · [Case studies](../../docs/case-studies/README.md)

## Options

Leave the architecture frame as a diagnostic and let adopters invent their own follow-through, or add a small decision-and-check prompt to it. Leave the public pages as they are, or route readers from those pages to the material already available. A separate assessment tool or another public guide would add upkeep to both paths.

## Recommendation

Develop the two v0.10 items independently and share one small before-and-after example. Show what review noticed, what the Maintainer chose, and the focused check that established the result. Use the existing frame and entry pages as the publishing homes.

## Open questions

- Try the review prompts on one inherited workflow and one new design. Check whether they produce a bounded action or a defensible decision to keep the design. If the prompts add a report without improving the choice, simplify them.
- Ask a fresh reader to explain the approach, choose a new-project or existing-project starting route, and find both a runnable example and a real use case. If they still need a tour, improve the routing before adding more material.
