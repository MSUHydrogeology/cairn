External-repo paths: `docs/methodology/plans.md`, `docs/methodology/lifecycle.md`
<!-- The plan template. Copy everything below the rule into
     `dev/plans/<YYYY-MM-DD>-<slug>.md`, replace each prompt with your answer
     (or `N/A`), and re-read this file before writing. -->

# Plan template

<!-- promises: Gives authors one Build summary and the fields needed to record verification of source promises and guards, issue closeout, and plan costs from Meter and the test graph. -->
Written in [Cairn Plain Language 1.1](../agent_collaboration.md).

A plan is a working document: revise it in place as the work goes. A review is appended and committed on its own; the revision that answers it removes it, names its commit on the `**Reviews**:` line and records one outcome per finding under `## Review outcomes`. A plan is about 1,000 words: name the files and what changes in each, and leave final wording to the implementation unless the exact words are the decision. `_example.md` beside this template is a real one, from review to closeout. It is finished when the release happens and is not read again after archiving; proposals and git commits are the record. The archive tool appends token counts. A non-trivial accepted standard or heavy proposal opens a plan; light has none. Opening a plan archives its source proposal in the same commit. Name the plan `<YYYY-MM-DD>-<slug>.md`. Write it in Cairn Plain Language (`dev/agent_collaboration.md`).

## Lifecycle

```
awaiting-plan-review -> revising-plan -> ready-to-implement
  -> implementing -> awaiting-code-review <-> revising-code
  -> ready-to-archive -> archived
```

Each status names who holds it next. When the next move is the Maintainer's, add the header line `**Waiting on Maintainer**: <what>` (colon outside the bold, under 48 characters) beside Status and delete it when they answer. `python dev/tools/board.py --maintainer` lists them.

**The summary.** Begin `Build summary` with one plain sentence on its own line; the board displays it. A path that does not exist yet trips `prose.py claims`: list it under a literal `Proposed paths:` line, one bullet per line, and drop it once it exists.

---

# Plan: {{short title}}

**Source proposal**: {{dev/proposals/archive/...}}
**Status**: awaiting-plan-review
**Plan review**: {{required(Internal) | required(Internal + Internal Security Review)}}
**Opened**: {{YYYY-MM-DD}}
**Reviews**: {{none yet | plan usual <commit> (<reviewer>, <YYYY-MM-DD>); code usual <commit> (<reviewer>, <YYYY-MM-DD>)}}
**Rules that apply**: {{rule file paths listed in dev/rules/README.md | bright lines only}}

## Build summary

One plain sentence on what this plan delivers.

## What exists

What the code already has that this work touches or resembles: its style and architecture, and what could be reused. Reuse is weighed, not assumed; a new piece is fine when reuse fits worse.

**Planned symbols.** List each new public function or class, and each name made public or moved into a new file, with its `Promises:` text, and each new private helper with one plain job line. Without the test graph, give each public symbol one sentence describing what it does; that sentence becomes the first line of its docstring. Use a Markdown table with `Symbol` and `Job` headers, at most 200 rows and 400 characters per line. For each symbol, state whether it reuses an entry, extends an entry with an option, or is new, with a reason. Where the architecture-review module is installed, `python -I dev/tools/architecture.py map --planned` supplies five outline leads per line. A plan with no new symbol writes "none".

## The work

The files to edit and what changes in each. Rewrite this as the work goes, so it always shows the current plan. Name the doctrine surface it touches, or say there is none.

<!-- cairn:slot documentation-tier-home -->
(Filled from the `documentation-plan` default-on module when installed — paste content from `dev/modules/documentation-plan.md` > "Merged into" > Block 3: dev/plans/_template.md. The merged content names the per-layer routing rule for doc + doctrine changes, pointing at `dev/DOCUMENTATION_PLAN.md`. If documentation-plan is not installed, replace with `N/A: documentation-plan not installed`. An unfilled slot is a review finding.)
<!-- cairn:end documentation-tier-home -->

## Scope check

The same as the proposal, or what differs and the Maintainer's quoted word for it.

## Shown working

The names of the tests, temporary or permanent, that show it does what it should.

**An independent scientific check is accepted scope.** If the proposal names one, it becomes an acceptance criterion. A replacement qualifies only if it fails under the error the original names. If nothing qualifies, dropping the check is a scope reduction under *Scope delta* and needs the Maintainer's quoted allowance. Saying that the result now rests on the implementation does not settle it. When the check fails for real during implementation, one line records whether anything else would have shown the error.

<!-- cairn:slot acceptance-doc-tooling -->
  (Adopter-specific doc-generation tooling — the exact schema source + render command, the snippet-sync command, the CLI / notebook smoke surfaces the project uses. Fill with the project's commands, or replace with `N/A: no generated or snippet-synced docs`.)
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their existing homes.



Record each whole-tree run once in its existing release record. For another authorized run, include SHA, commands, results and failures in a useful commit message under `Whole-tree run -- <tested SHA>`; readers can find it with `git log --all --grep='Whole-tree run --'` among locally fetched refs. Create no record-only commit and backfill no archive; absence is not evidence of a pass.
<!-- cairn:end verification-commands -->

## Plan review -- <reviewer> -- <YYYY-MM-DD>

This section is appended and committed on its own; the next revision removes it. One review of the plan. Say what you did, what did not work, and what would fix it. The review is its findings and gives no verdict; the author answers each finding and moves the plan on. A review is about 300 words of the reviewer's own text.

**Foundations** (one line each):

1. **What already exists?** <check the planned symbols list against code that already does this, or part of it>
2. **Is the arc complete?** <what else has to change for this to work end to end: callers, twins, shipped copies, documents>
3. **Is there a simpler set of changes, including fewer tests?** <one that delivers the same thing>

A plan review does not reopen whether the idea should happen.

## Code review -- <reviewer> -- <YYYY-MM-DD>

Appended and folded like the plan review. One review of the code, in the same form. Does every new or changed public function carry a `Promises:` block, and is any function or method called from outside its module, file or class (not counting tests) still named private?

Compare the symbols actually added with the planned symbols list. For each unplanned symbol, make the same comparison using shared words and, where the architecture-review module is installed, code-shape leads from `--recommend`. Record "planned symbols checked:" followed by the entries found, or "none".

## Review outcomes

Written by the revision that removes a review, one line per finding, never edited afterwards.

1. Taken: {{what changed and where}}.
2. Not taken: <why>.

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Whether it works, what was not done, and where each leftover went. Write each leftover as `Remaining: <what>`, ending `Home: <issue, board row, proposal or the Maintainer's quoted word>`. What changed and the checks run go in the commit messages.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
