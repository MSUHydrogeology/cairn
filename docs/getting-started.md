# Getting started — a change moving through Cairn

<!-- promises: Walks a reader through one change from a question to an archived record. -->

Agents: read `AGENTS.md`, then use this guide for the project.

The [on-ramp](../install/on-ramp/README.md) helps you choose how much of Cairn to adopt: read the guidance, or install it with a profile. This page follows **one change through the lifecycle** so you can see what each step produces.

Follow along with the [illustrative proposal](../examples/minimal/dev/proposals/archive/0001-add-name-argument.md) and the [finished program](../examples/minimal/). For a scientific example, [check a monthly water budget](../examples/scientific-minimal/README.md#running-the-example).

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

Ask your agent to write the proposal and wait for a decision.

> Let me greet someone by name. Keep the current greeting when I give no name. Before coding, propose how this would work and show me what an existing user would see.

Read the proposal’s “Signals the change is wrong” section. Here, a change to the default greeting would break existing callers.

A proposal's operative text is revised in place while active; git preserves earlier versions. A review is committed on its own and folds into the revision that answers it, which names the review's commit on a `**Reviews**:` header line; decisions are appended and never edited. The file and its history are the audit trail.

### 2. Review

Open a fresh session in the same project. Point the reviewer to the proposal and ask, *“What have we left ambiguous? Give me an input that would expose it.”* One fresh reviewer is enough for this light change.

In the example, the reviewer asks what happens with `python greet.py Ada Lovelace`. Look under “Review outcomes” for the author's answer. The program uses the first argument and ignores the rest. You can still ask for a different design.

### 3. Decide

The **Maintainer** appends the `## Decision` section: accept, reject, or supersede. Agents can propose and review, but only the Maintainer decides whether the change goes ahead. The Decision also sets the tier, light by default. An accepted proposal stays active until its work is under way or done: it moves to the proposal archive in the commit that opens its plan, or, for light work, in a later commit after its final check is recorded.

If you agree, you might say, *“I accept this at light tier. Implement it, check both greetings and record the result.”* If you need full names, ask for a revision before accepting.

A light proposal has no plan: the agent implements it, records the final check in the proposal, then archives it. A non-trivial standard or heavy proposal opens a **plan** in the development records first, which sequences the implementation and gets its own review before the work archives. The `greet` change needs no plan.

### 4. Implement — include tests, docs and examples

Ask the agent to show you what changed and which checks ran. In [the example folder](../examples/minimal/), run `python greet.py` and expect `Hello, world!`. Run `python greet.py Ada` and expect `Hello, Ada!`. Check the proposal’s verification record against those results.

The example uses the project's test runner directly. With Cairn’s optional [test graph](testing.md#day-to-day), the agent can preview the selection, run affected tests through the graph and see which saved results still apply.

### 5. Record

Try a handoff. In a new session, ask, *“Why does the command ignore a second name? Show me the decision and what was checked.”* The archived proposal records the choice. Its verification section covers the default and a single name. It gives no evidence of a two-name test.

## What to do next

* **Working through chat?** See [upgrading an install](tool-usage.md#upgrading-an-existing-install) and [starting or ending a session](tool-usage.md#starting-and-ending-a-session). The [upgrade guide](../install/UPGRADE.md) says, for each earlier release, which route to take; a project older than it lists goes one release at a time.
* **Just exploring?** Read [`docs/methodology/`](methodology/) as a handbook and let it inform how your team already works.
* **Ready to adopt?** Use the [Install Guide](../install/BOOTSTRAP.md) to choose and preview a profile. The [quickstart](quickstart.md) uses a throwaway repository for practice.
* **Need to learn the craft Cairn assumes** (testing, reproducibility, working with AI agents)? See [`further-reading.md`](further-reading.md); Cairn points you to those resources rather than re-teaching them.
