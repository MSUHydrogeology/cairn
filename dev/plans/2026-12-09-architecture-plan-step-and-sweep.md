# Plan: The plan's symbol list, the reviewer's check and the release-cut recommendations

**Source proposal**: dev/proposals/archive/2026-12-09-claude-strengthen-the-architecture-module.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

Standard tier, as the Decision fixed it (the Maintainer, 2026-12-09: "Yes, I accept this proposal. Be sure that we use the new Plan format in implementing this one."). This is plan 2 of 2: the prose parts B, C and D. It starts after step 6 of plan 1 (`dev/plans/2026-12-09-architecture-outline-and-comparison.md`), because its text names `--outline`, `--planned` and `--recommend` and the lead count plan 1 measures. The Maintainer's order on who implements, in chat on 2026-12-09: "Also, have this implemented by agents at the correct tier". "New Plan format" is read as the plan template as it stands, with each plan also carrying the "Planned symbols" list; that reading is the coordinator's.

## Build summary

The plan template asks each plan to list the symbols it will add and what they would reuse, the code review records what was checked against that list, and sweep G ranks concrete consolidation recommendations at each release cut.

## What exists

Read at `9c935d474`; nothing was run.

- `dev/plans/_template.md` and its shipped twin `templates/core/dev/plans/_template.md`: "What exists" is free prose ("what could be reused"); the code review line asks only whether public functions carry a `Promises:` block and whether any function called from outside its module is still named private. The template carries a promise-owner comment naming the twin as owner of the installed template's record contract.
- `templates/modules/team-gated/architecture-review.md` (the shipped module page; no `dev/modules/` copy exists) lists the tool and "Applying the frame" with a sentence on the release update.
- `dev/measurement/architecture_review.md`: Cairn's record and its "Critical Helper Homes" table, kept by hand; the forkable frame is `templates/modules/team-gated/architecture_review_template.md`.
- `dev/release/RELEASE_PROCESS.md` line 46: sweep G, "Redundancy / consolidation".
- The proposal's measurements: five of seven jobs had their home in a top five by the word lead, so the plan step is a lead, not a gate.

**Planned symbols.** None: this plan changes prose only and adds no function or class.

## The work

One commit per step; exact replacement for every prose edit; each commit refreshes the shipped twin and lock rows it touches. Before editing for a step, declare it (`intent.py stage`) and claim its files. Doctrine surface: the deliberation layer (`dev/plans/_template.md`, `dev/measurement/architecture_review.md`, `dev/release/RELEASE_PROCESS.md`) and the shipped module page; none in `AGENTS.md`, `docs/methodology/` or the install table.

1. **The plan template (part B).** In `dev/plans/_template.md` and `templates/core/dev/plans/_template.md`, add to "What exists" a "Planned symbols" list: each new public function or class with the `Promises:` text it will carry (one line saying what it does, which becomes its docstring first line, in a project without the test graph), and each new private helper with one plain job line. Under it, one outcome per symbol: reuses entry X, extends entry X with an option, or new with a reason (`python dev/tools/code_map.py --planned <plan>` supplies the top five outline entries per line where the module is installed). Say that a plan with no new symbol writes "none". The plan reviewer's foundations line 1 ("What already exists?") names this list as the thing to check.
2. **The reviewer's check (part C).** In the same two files, extend the code review line: the reviewer compares the symbols actually added with the planned list, gives any unplanned symbol the same comparison (the word lead and the shape lead), and records "planned symbols checked:" followed by the entries found, or "none".
3. **The module text.** In `templates/modules/team-gated/architecture-review.md`, state in "What it ships" and "Applying the frame" the three points of use (before code, at code review, at the release cut), the three new modes, that the outline is generated and never committed, that only Python is outlined where the test graph is absent, and that a lead is not evidence of equivalent behavior. Replace the sentence on the release update with one that points to the ranked list.
4. **Sweep G and the record (part D).** In `dev/release/RELEASE_PROCESS.md` line 46, add that the reader runs `python -I dev/tools/code_map.py --recommend`, reads the leads folder by folder up to the number plan 1 measured, and writes a ranked list into the record, each recommendation naming the copy, the shared function, the option needed, the preserving test and the lines it would delete, with one line for each rejected lead. A recommendation becomes work only through the usual proposal or plan. In `dev/measurement/architecture_review.md`, add the section the sweep writes into. The helper table stays there.
5. **Replay.** After steps 1 to 4 land, one agent that is not told the shared-helpers answer runs the plan step on the seven copied jobs (as if each were about to be written), and a second agent runs sweep G at `35abd704e`. Count the jobs that reach the right home in each. This is a recall test against the shared-helpers proposal's list, so it cannot score jobs that list missed. Accept at four of seven or more; fewer is the proposal's signal that the change is wrong and goes to the Maintainer. Record the counts in the closeout.

## Scope check

Same as the proposal for its prose parts (B, C and D); the tool parts are in plan 1. The layout page stays dropped; the "which central tools it calls" and "where new code goes" lines of the 2026-11-20 proposal are not restored. No file is added to the install table.

## Shown working

Prose gates: `python tests/check_cairn.py`, `python dev/tools/link_check.py` and `python dev/tools/claim_check.py` on each changed file; the template twins match byte for byte where they are meant to; the replay in step 5 is the behavioural check. No permanent test is added: wording tests are not kept (`dev/agent_collaboration.md` > "Verification").

Not run by this plan's author: anything.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
