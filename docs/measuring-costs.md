# Measuring what agentic work costs

<!-- promises: Explains why to measure agentic work, what Cairn's usage meter records for each plan, how to read a plan's cost table, and what the meter reads and keeps private. -->

Start with the cost table at the end of an archived plan. It shows which models did the work, how much usage Meter could assign to each step and how much time went into tests and delegated work. Check for missing measurements before comparing two plans.

To see the latest recorded day without collecting anything, run `python dev/tools/meter.py day` from the registered project. With collection enabled, `python dev/tools/meter.py refresh --report` updates the ledger and shows the reasons replies went unassigned.

## What drives the cost

* **Model and tier.** Check the project's model guidance before changing models. Cairn sets a medium floor for implementing an accepted plan and for ordinary reviews. Strategy, new design and Security Review call for at least high capability. A tier describes capability. Each model has its own prices.
* **Briefs and documents.** Agents may read the same plan many times. Cairn briefs a reviewer or implementer in one line, naming the document and the role. Keep the details in the document.
* **Plan size.** A plan that bundles several changes can take many commits and be hard to review. Split a large proposal into plans a reviewer can read in one sitting.
* **Test runs.** The [test graph](testing.md) selects tests a change can affect. The cost table shows the time spent on recorded runs, including retries.

## What Cairn records

![Three readers translate different logs into the same evidence, so Meter can count replies and assign them to plan steps under the same rules.](assets/meter-readers-and-core.svg)

With your consent, Meter counts replies in your tools' local logs. An agent declares the step it is working on. Ask the agent to declare the step before sending work to a reviewer. A reviewer can declare a different step or inherit the step active at launch.

The attribution percentage shows how many recorded replies Meter assigned to any plan or proposal. The daily report uses the latest recorded UTC day. The full report also shows the rate for all retained replies. If Meter cannot finish reading a log, it warns you separately.

Meter can recognize a direct launch or match a returned task name to a child's log under the same parent. It can also follow one more generation. For example, a reviewer who launches a helper can pass the original review step to that helper.

When Meter matches a launch request to its result, a helper's first declaration can confirm the plan for earlier replies. Suppose an agent launches a helper during implementation. The helper replies, then declares verification on the same plan. Meter counts the early reply under implementation and uses verification from the declaration onward. If the helper first names another plan or ends work, the earlier reply stays unassigned.

Treat inherited costs as estimates. If a nested launch lacks a separate child ID, Meter can use the ID at the end of the tool result when a real child's log and timing agree. A copied closing block can point to the wrong child if the actual launch is missing. Meter counts only the child's own usage. Missing evidence, a disputed launch or an explicit end can leave replies unassigned.

An archived table uses the UTC days when Meter recorded work on the plan or its included proposal. If Meter assigned 80 of the project’s 100 replies on those days, the table shows 80%. That includes work assigned to other plans. Meter cannot tell which plan an unassigned reply belongs to or how many replies it never saw.

When a plan is archived, `archive.py` writes its cost table. This illustration shows a plan without the agent turnaround column.

![An example plan with four steps. Implementation used 7,078,072 weighted tokens, about $7.08 at list price.](assets/plan-cost-table.svg)

* **Step, model and tier** identify a row. Two models reviewing the same plan can produce two rows. A proposal path before the step identifies work on the proposal.
* **Replies and weighted tokens.** Divide weighted tokens by 1,000,000 to estimate the list price in US dollars. Subscriptions and discounts can change what you pay. Each project supplies its own `dev/.cairn/meter-models.json`. Without prices, the table still shows reply counts.
* **Test time** comes from the step's test-graph runs. Count it once per step even if several model rows show it.
* **Agent turnaround** sums the time from dispatch to return for the recorded assignments and shows how many were timed. Parallel assignments can overlap. Timing uses the requested model, so you can see a duration even when the reply count is unknown.
* **Test files run** counts distinct files named by the step's graph runs, including retries and spot checks. Count this once per step. `none` means no run named its files. `over 1000` means a run was too large to name them.
* **Commits**, the number of commits that changed the plan or name it.

At an explicitly requested session end, the agent runs the usage report. A full handoff also shows the latest day recorded in the ledger.

## Reading the numbers

For example, a row with 12 replies and `unknown` weighted tokens means Meter assigned all 12 but could not price the group. Check the exact model name in the project's price file and whether the log supplied the required token counts. In the usage report, a trailing `+` marks a subtotal that excludes unpriced usage.

If a reviewer is missing altogether, check the reasons in the full report. The parent may have launched the reviewer before declaring the step, or the log may lack the launch record. An agent can recheck recent evidence with `python dev/tools/meter.py refresh --recover-recent --report`. This cannot reconstruct older replies already combined into daily totals.

* If a review costs as much as implementation, look at the model, brief and volume of material under review before deciding why.
* If a step took a long time, compare its recorded test time with the turnaround of delegated work. These times can overlap.
* Compare similar plans using the same price assumptions. Older tables can have fewer columns. Saved daily totals retain the prices used when Meter combined the replies.

## Consent and privacy

Meter reads no provider logs until you agree. At an attended session start, your agent can show which log folders and projects it would read and ask before writing `~/.cairn/meter.json`. A new install or upgrade adds a task to the board to turn on the usage meter.

* The first refresh marks where collection starts. Replies from before that point stay outside the totals.
* Meter keeps usage records in `~/.cairn/meter/ledger.json` on your machine. It builds reports on request. The ledger and reports omit conversation text.
* Archiving a plan records its aggregate measurements, including model names, in the project. Anyone who can read the archived plan can see that table.

Without measurements, the table shows `unknown`. A missing price alone still leaves the reply count visible.
