# Measuring what agentic work costs

<!-- promises: Explains why to measure agentic work, what Cairn's usage meter records for each plan, how to read a plan's cost table, and what the meter reads and keeps private. -->

Agentic coding has a running cost: the AI usage of every reply, and the time
spent waiting on tests. That cost is easy to spend and hard to see, and what
drives it is rarely where you would guess. Cairn measures it per plan and per
step, so you can see what a piece of work cost and change how the next one is
run.

## What drives the cost

A few choices dominate:

* **Which model does the work.** The largest model costs many times what a small
  one does for the same step. Assign each kind of work the smallest model
  that can do it (the optional `model-selection` module records the mapping): implementing an accepted plan is small-model
  work, reviews take a middle model, and the largest model is kept for strategy,
  new design and security review.
* **How much an agent is told.** A long brief produces a long answer. Cairn
  briefs a reviewer or implementer in one line, naming the document and its
  role; the repository holds the rest.
* **How long the documents are.** Every agent that touches a plan rereads it,
  and its reviews with it. Short plans and reviews that carry only findings are
  read again and again for less.
* **How big a plan is.** A plan that bundles several changes runs long, takes
  many commits and is hard to review. Split a large proposal into plans a
  reviewer can read in one sitting.
* **How many tests run.** The [test graph](testing.md) reruns only the tests a
  change can affect, and the time it spends shows up on the plan.

## What Cairn records

Cairn's usage meter reads your AI tools' own local logs and counts the replies
of each agent session. Agents say which plan step they are working on
(`python dev/tools/intent.py stage --plan <plan> --step <step>`), so each reply
lands on the step it served.

When a plan is archived, `archive.py` writes its cost table:

![A plan's cost table: one row per step with the model, its tier, the replies, the weighted tokens, the test time and the test files run, then a line counting the plan's commits.](assets/plan-cost-table.svg)

* **One row per step**, such as plan review, implementation and code review,
  with the model and its tier.
* **Replies and weighted tokens.** Tokens are weighted by each model's price, so
  weighted tokens divided by 1,000,000 is about the list price in US dollars.
  Cairn ships no prices: you fill the project's price file,
  `dev/.cairn/meter-models.json`, and your agent can do it from a board task.
  Without it the table shows counts and `unknown` weighted tokens.
* **Test time**, the time the step's test-graph runs took.
* **Test files run**, the number of distinct test files the step's graph runs
  ran. It counts every graph run in the step, retries, spot checks and full
  runs included, so it is files run, not the files the selector chose. `none`
  means no run named its files, and `over 1000` means a run was too large to
  name them. A plan archived before this column existed shows `unknown` if its
  table is refreshed.
* **Commits**, the number of commits that changed the plan or name it.

At the end of each session, the session-end routine also reports recent usage
across the project.

## Reading the numbers

* A step that costs far more than its neighbours usually ran on a larger model
  than its work needed, or read more than it had to.
* A review that costs as much as the implementation is a sign the brief or the
  review grew too long.
* A plan with many commits or long test time is a candidate for splitting next
  time.
* Compare plans of the same kind over time: the table's columns stay the same
  from release to release.

## Consent and privacy

The meter reads nothing until you agree. The first time, your agent offers it
at a session start: it shows exactly which log folders and projects it would
read, and asks for your yes before writing the consent file
`~/.cairn/meter.json`. A new install or upgrade adds a task to your board,
"Turn on the usage meter", so the offer is not missed.

* The full record of replies stays on your machine, in
  `~/.cairn/meter/ledger.json`.
* Nothing is written into a project: the meter builds each report from that
  ledger and shows only counts.
* Cost tables in your plans hold counts and model names, never the text of any
  conversation.

Until the meter is on, a plan's cost table reads "costs unknown".
