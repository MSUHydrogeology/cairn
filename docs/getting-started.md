# Getting started — a change moving through Cairn

<!-- promises: Walks a reader through one change from a question to an archived record. -->

Agents: read `AGENTS.md`, then use this guide for the project.

The [on-ramp](../install/on-ramp/README.md) helps you choose how much of Cairn to adopt: read the guidance, or install it with a profile. This page follows **one change through the lifecycle** so you can see what each step produces.

If you want to read the artifacts of a real (tiny) instance alongside this narrative, open the [worked examples index](../examples/README.md) or [`examples/minimal/`](../examples/minimal/) — it carries the actual proposal, code, and test for the change traced below. ([`examples/scientific-minimal/`](../examples/scientific-minimal/) shows the same shape on a tiny science workflow — a mass-balance invariant — if you want a domain-flavored example.)

Cairn supports Windows natively; the [quickstart](quickstart.md) includes PowerShell steps.

> **What to expect.** The five steps below add work *before*
> code: you write the decision down first, review it, accept it,
> *then* implement. That is intentional. On changes large enough to
> warrant a proposal, this sequence can keep assumptions visible and
> reduce collisions and rework. Smaller changes take a lighter lane
> (see the figure below).

## The five steps

Not every change needs all five. Eligible trivial repairs go straight to implementation and any needed test. Other substantive work starts with a proposal; its Decision sets the tier. The steps below show the proposal path:

![Three lanes: trivial work takes the direct path; light work keeps implementation and final verification on its accepted proposal; standard and heavy work retain plan triage and required reviews. A change gets the heavy tier when it alters what a high-risk surface does or accepts, or adds a place where outside input meets the system; merely touching a surface does not. When in doubt, take the lighter lane and say why. Ordinary uncertainty takes the lighter lane with a reason; stop on a newly discovered boundary. Every lifecycle step is a commit.](assets/three-lanes-of-change.svg)

A substantive change moves through [propose → review → decide → implement → record](methodology/lifecycle.md). Here is one example: add an optional name argument to a `greet` command-line program. Because this adds a capability, it starts with a proposal.

### 1. Propose

You write a proposal as a committed Markdown file in the development records — context, the change, and the alternatives you considered. The act of writing it is the point: it forces the reasoning into the open *before* code is written, where it can be reviewed cheaply.

A proposal's operative text is revised in place while active; git preserves earlier versions. A review is committed on its own and folds into the revision that answers it, which names the review's commit on a `**Reviews**:` header line; decisions are appended and never edited. The file and its history are the audit trail.

### 2. Review

A reviewer who did not write it — a fresh session of an agent counts, and the file names who they were (see [Dual-Review](methodology/dual-review.md)) — appends a `## Review` section. They check the reasoning, not just the proposed code: should this happen as framed, what is the best alternative, and what evidence would show the idea is wrong? One fresh reviewer is enough. If the Maintainer wants more distance on a particular change, they can ask for another model or a person.

### 3. Decide

The **Maintainer** appends the `## Decision` section: accept, reject, or supersede. Agents can propose and review, but only the Maintainer decides whether the change goes ahead. The Decision also sets the tier, light by default. An accepted proposal stays active until its work is under way or done: it moves to the proposal archive in the commit that opens its plan, or, for light work, in a later commit after its final check is recorded.

So far, Cairn's own archive has no proposals with `rejected` status. That describes this project's record, not a target for yours: many ideas end in conversation before anyone opens a proposal, and a proposal can be rejected.

A light proposal has no plan: the agent implements it, records the final check in the proposal, then archives it. A non-trivial standard or heavy proposal opens a **plan** in the development records first, which sequences the implementation and gets its own review before the work archives. The `greet` change needs no plan.

### 4. Implement — include tests, docs and examples

Commit the change with its test and any needed doc or example update. The test is part of the change, not an afterthought. Cairn does not run those tests. Your test runner does (see [`workflow-role.md`](workflow-role.md) for the boundary). Cairn's job is to make sure the test is required and that it gets reviewed.

### 5. Record

The archived proposal (and plan, if there is one) records the decision and its reason. A one-line `CHANGELOG` entry records what users will notice. Together, these files and the commit history show what changed and why.

## What to do next

* **Working through chat?** See [upgrading an install](tool-usage.md#upgrading-an-existing-install) and [starting or ending a session](tool-usage.md#starting-and-ending-a-session). The [upgrade guide](../install/UPGRADE.md) says, for each earlier release, which route to take; a project older than it lists goes one release at a time.
* **Just exploring?** Read [`docs/methodology/`](methodology/) as a handbook and let it inform how your team already works.
* **Ready to adopt?** Install it with the scaffold and a profile — see the [on-ramp](../install/on-ramp/README.md) for how to choose one, and [`quickstart.md`](quickstart.md) to try the smallest install on a throwaway repository first.
* **Need to learn the craft Cairn assumes** (testing, reproducibility, working with AI agents)? See [`further-reading.md`](further-reading.md); Cairn points you to those resources rather than re-teaching them.
