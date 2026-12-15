# Cairn guides

<!-- promises: Routes a reader to a guide by the task they came to do. -->

Choose a starting point. To see how Cairn handles a scientific mistake, [run the water budget](../examples/scientific-minimal/README.md#running-the-example). To practice working with an agent, [try the quickstart](quickstart.md). Already using Cairn? [Start your next session](tool-usage.md#starting-and-ending-a-session).

## Using Cairn

### Try it

* [Quickstart](quickstart.md) -- one small change with one human and one AI agent, on a disposable repository.
* [Getting started](getting-started.md) — follow a proposed change to a greeting program and see what to ask, decide and check.

### Understand it

* [Vision and charter](vision.md) -- what Cairn is for and what it is not.
* [Cairn's role in the workflow](workflow-role.md) -- where Cairn sits in ordinary software development.
* [Related practices](related-practices.md) -- the overlap with decision records, lab notebooks, pre-registration and code review.
* [Cairn Plain Language](plain-language.md) -- the writing standard for what agents write to people: what it asks, why, and how to adopt it.
* [Glossary](glossary.md) -- the terms Cairn uses.
* [Further reading](further-reading.md) -- the craft Cairn relies on but does not re-teach.

### Adopt it

* [The on-ramp](../install/on-ramp/README.md) -- two ways in: read the guidance, or install it.
* [Install Guide](../install/BOOTSTRAP.md) — choose a profile, preview the files, install Cairn and check your first change.
* [Upgrading an install](../install/UPGRADE.md) -- how to pull a newer Cairn release into an adopted repository without losing local edits.
* [Templates and modules](templates.md) -- the installed files and how to use them.
* [Dimensions](../install/dimensions/README.md) -- how the setup changes with the codebase and the team.
* [Solo legacy recipe](solo-legacy-recipe.md) -- one person adopting Cairn on an existing codebase.
* [Adding another agent type](../templates/onboarding/agent-team-onboarding.md) -- bringing a second or third AI agent into a deployment.

### Work with it day to day

* [Testing that scales](testing.md) -- promises, guards and the test graph: how Cairn keeps an agent-written test suite narrow and fast.
* [Code Map](code-map.md) -- the optional Architecture tool's read-only map of a project: its files, public code, likely reuse and what it could not read.
* [Measuring what agentic work costs](measuring-costs.md) -- the usage meter and each plan's cost table: what drives AI cost and how to read it.
* [Learning from each session](learning-from-sessions.md) -- the session-end routine: how what an agent learned becomes evidence for a rule or a fix.
* [Upgrade through a conversation](tool-usage.md#upgrading-an-existing-install) and [start or end a session](tool-usage.md#starting-and-ending-a-session).
* [Tool usage](tool-usage.md) -- worked examples of Cairn's tools.
* [A tour of `dev/`](../templates/onboarding/dev-tour.md) -- the folder where proposals, plans and reviews live.
* [Build a board view](build-a-board-view.md) -- for maintainers, or teams running several agents: turning the board's data into a page.

## Reference

* [The methodology](methodology/README.md) -- the method itself; its front page explains how to read it.

## Contributing to Cairn

* [Skills compatibility](skills-compatibility.md) -- which agents can run Cairn's skills.
* [Documentation plan](https://github.com/MSUHydrogeology/cairn/blob/master/dev/DOCUMENTATION_PLAN.md) -- where each kind of document belongs.
