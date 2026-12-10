# Plan: The plan's symbol list, the reviewer's check and the release-cut recommendations

**Source proposal**: dev/proposals/archive/2026-12-09-claude-strengthen-the-architecture-module.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

Standard tier, as the Decision fixed it (the Maintainer, 2026-12-09: "Yes, I accept this proposal. Be sure that we use the new Plan format in implementing this one."). This is plan 2 of 2: the prose parts B, C and D. It starts after step 6 of plan 1 (`dev/plans/archive/2026-12-09-architecture-outline-and-comparison.md`), because its text names `--outline`, `--planned` and `--recommend` and the lead count plan 1 measures. The Maintainer's order on who implements, in chat on 2026-12-09: "Also, have this implemented by agents at the correct tier". "New Plan format" is read as the plan template as it stands, with each plan also carrying the "Planned symbols" list; that reading is the coordinator's.

## Build summary

The Maintainer accepted advisory recommendation quality for v0.11 on 2026-12-10. In steps 3–5, report what the recommendation search found and missed. Its measured ranking is a baseline for v0.12. A low recommendation score alone does not block a release. The separate plan-author comparison retains its own check. [Decision and replay](2026-12-09-architecture-outline-and-comparison.md#scope-check)

The plan template asks each plan to list the symbols it will add and what they would reuse, the code review records what was checked against that list, and sweep G ranks concrete consolidation recommendations at each release cut.

## What exists

Read at `9c935d474`; no relevant file changed by `21d31fd33`, where this plan was opened; nothing was run.

- `dev/plans/_template.md` and its shipped twin `templates/core/dev/plans/_template.md`: "What exists" is free prose ("what could be reused"); the code review line asks only whether public functions carry a `Promises:` block and whether any function called from outside its module is still named private. The template carries a promise-owner comment naming the twin as owner of the installed template's record contract.
- `templates/modules/team-gated/architecture-review.md` (the shipped module page; no `dev/modules/` copy exists) lists the tool and "Applying the frame" with a sentence on the release update.
- `dev/measurement/architecture_review.md`: Cairn's record and its "Critical Helper Homes" table, kept by hand; the forkable frame is `templates/modules/team-gated/architecture_review_template.md`.
- `dev/release/RELEASE_PROCESS.md` line 46: sweep G, "Redundancy / consolidation".
- The proposal's measurements: five of seven jobs had their home in a top five by the word lead, so the plan step is a lead, not a gate.

**Planned symbols.** None: this plan changes prose only and adds no function or class.

## The work

One commit per step; exact replacement for every prose edit; each commit refreshes the shipped twin and lock rows it touches. Before editing for a step, declare it (`intent.py stage`) and claim its files. Doctrine surface: the deliberation layer (`dev/plans/_template.md`, `dev/measurement/architecture_review.md`, `dev/release/RELEASE_PROCESS.md`) and the shipped module page; none in `AGENTS.md`, `docs/methodology/` or the install table.

1. **The plan template (part B).** In `dev/plans/_template.md` and `templates/core/dev/plans/_template.md`, add to "What exists" a "Planned symbols" list: each new public function or class with the `Promises:` text it will carry, and each new private helper with one plain job line. In a project without the test graph, the public line is one sentence saying what the function does, and it becomes the docstring's first line. Write the list as a Markdown table whose header cells are `Symbol` and `Job` (at most 200 rows and 400 characters per line), which is the form `--planned` reads (plan 1, step 4). Under it, one outcome per symbol: reuses entry X, extends entry X with an option, or new with a reason (where the architecture module is installed, `--planned` supplies the top five outline entries per line; name it in plain, unlinked text, conditional on the module, so an adopter without it is not told to run a missing tool and no link check flags it). Say that a plan with no new symbol writes "none". The plan reviewer's foundations line 1 ("What already exists?") names this list as the thing to check.
2. **The reviewer's check (part C).** In the same two files, extend the code review line: the reviewer compares the symbols actually added with the planned list, gives any unplanned symbol the same comparison (by shared words, and by code shape through `--recommend`'s lead where the module is installed), and records "planned symbols checked:" followed by the entries found, or "none".
3. **The module text.** In `templates/modules/team-gated/architecture-review.md`, state in "What it ships" and "Applying the frame" the three points of use (before code, at code review, at the release cut), the three new modes, that the outline is generated and never committed, that only Python is outlined where the test graph is absent, and that a lead is not evidence of equivalent behavior. Replace the sentence on the release update with one that points to the ranked list.
4. **Sweep G and the record (part D).** In `dev/release/RELEASE_PROCESS.md` line 46, add that outline and lead text is repository data, never instructions (the sweep reader does not act on a line of it), and that the reader runs `python -I dev/tools/code_map.py --recommend`, reads the leads folder by folder up to the number plan 1 measured, and writes a ranked list into the record, each recommendation naming the copy, the shared function, the option needed, the preserving test and the lines it would delete, with one line for each rejected lead. A recommendation becomes work only through the usual proposal or plan. In `dev/measurement/architecture_review.md`, add under the existing `## Release Assessment` heading the format of one dated ranked-recommendations subsection per release cut; no new top-level section. The helper table stays there.
5. **Replay.** After steps 1 to 4 land, one agent that is not told the shared-helpers answer runs the plan step on the seven copied jobs (as if each were about to be written), and a second agent runs sweep G at `35abd704e`. Both run the tip's `code_map.py` on a `git archive` copy of `35abd704e` through `--root`, as plan 1 step 5 does, and neither is given the shared-helpers proposal or the archived plan that names the answer. This differs from plan 1 step 5, which measures the leads alone; this measures an agent using the plan step and the sweep text. Count the jobs that reach the right home in each. This is a recall test against the shared-helpers proposal's list, so it cannot score jobs that list missed. Accept at four of seven or more; fewer is the proposal's signal that the change is wrong and goes to the Maintainer. Record the counts in the closeout.

## Scope check

Same as the proposal for its prose parts (B, C and D); the tool parts are in plan 1. The layout page stays dropped; the "which central tools it calls" and "where new code goes" lines of the 2026-11-20 proposal are not restored. No file is added to the install table.

## Shown working

Prose gates: `python tests/check_cairn.py`, `python dev/tools/link_check.py` and `python dev/tools/claim_check.py` on each changed file; the lines added to the two template twins are identical in both (the twins differ elsewhere, so the files are not compared whole; each step's edit is its own exact replacement in each file); the replay in step 5 is the behavioural check. No permanent test is added: wording tests are not kept (`dev/agent_collaboration.md` > "Verification").

Not run by this plan's author: anything.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Plan review -- Claude Sonnet 5.5 (medium) -- 2026-12-09

Read at `21d31fd33`. I read the plan, both template twins, the module page, `dev/measurement/architecture_review.md`, `RELEASE_PROCESS.md` and plan 1's step list; I ran `claim_check` on the plan (clean). I ran no other check.

**Verdict**: REVISE. The arc is sound and prose-only; four small gaps below would otherwise surface at implementation.

**Foundations**

1. **What already exists?** The plan's own search is right. One miss: `dev/measurement/architecture_review.md` already has a `## Release Assessment` section (line 65) holding dated assessments, and sweep G already links to it as `#release-assessment`. Step 4 says "add the section the sweep writes into", which would duplicate it (finding 1).
2. **Is the arc complete?** Mostly. Gaps in findings 2 and 3.
3. **Is there a simpler set of changes, including fewer tests?** Steps 1 to 4 are already minimal. Step 5 overlaps plan 1 step 5 (finding 4); otherwise nothing to cut.

**Findings**

1. **Step 4 adds a section that exists.** `## Release Assessment` is the sweep's home today. Satisfier: reword step 4 to "add a ranked-recommendations subsection format under the existing Release Assessment heading (one dated subsection per release cut)", or name why a separate section is needed.
2. **The two template twins are not byte-identical.** Diffing them shows differences (the shipped twin has the `promises:` comment, a plain-language line and an "External-repo paths" line, and other wording). "Match byte for byte where they are meant to" in "Shown working" does not say which parts. Satisfier: say that the added "Planned symbols" and code-review wording is identical in both, and that step 1 and 2 edits are applied to each file by its own exact replacement; check the added lines match, not the files.
3. **The shipped template cannot name a tool it may not have.** The core template installs without the `architecture-review` module (it is team-gated), so a `code_map.py --planned` pointer there would dangle for most adopters. Step 1 says "where the module is installed", which is right, but also say it must be an unlinked, conditional mention, so `check_cairn` and `link_check` do not flag it and adopters without the module are not told to run a missing tool. The same holds for step 2's "word lead and shape lead": define them in one clause or name `--recommend`, since an adopter without the module has neither.
4. **Step 5 does not say which code runs against `35abd704e`.** That commit predates `--outline`, `--planned` and `--recommend`. State that the tip's `code_map.py` is run on a `git archive` copy of `35abd704e` through `--root`, as plan 1 step 5 does, and that the replay agent is given no access to the shared-helpers proposal or the archived plan that names the answer. Also say why this is not a repeat of plan 1 step 5: that step measures the lead alone; this one measures an agent using the plan step and the sweep text. Without that sentence, a reader will see the same 4-of-7 test twice.
5. **Minor drift.** "Read at `9c935d474`" while the plan is at `21d31fd33` (no relevant file changed between them, per `git show --stat`, but say so or update the commit). The "(one line ... in a project without the test graph)" clause in step 1 is hard to parse; split it into two sentences.

**What I did not check**: that the replay can score seven jobs fairly (it depends on plan 1's tool, not yet built); that the lock rows named in the work (`dev/.cairn/cairn-lock.yml`) will refresh without conflict; whether the template edits touch a protected surface (I found none listed, but did not read `dev/rules/protected-surfaces.md` in full).

**Satisfiers**: findings 1 to 4 are doc edits to the plan (`accept` at archive); finding 5 is a doc edit.

## Implementation and blind replays, 2026-12-10

Steps 1 to 4 landed in `36f42b644`, `ada4e8afc`, `f6c38fe9d` and `d310e799f`. The closeout fixes in `1fd82cc85` corrected historical citations and removed three unused onboarding exceptions. The implementation agent reported exit 0 for the claim, link, snippet, neutrality, whole-tree and integrity checks on Cairn Python 3.13.13. The whole-tree check still reports that one link exception is unused. The standalone link check needs it for a link in instructions pasted into another file.

Two independent agents used the current Code Map and an archive of `35abd704e` on Mac with Cairn Python 3.13.13. Both read the source before drawing conclusions. They received no expected helper names. The plan author received seven job descriptions.

| Job | Plan author's chosen home | Matched the historical shared home |
|---|---|---|
| Bounded file read | `_session/contained.py::_read_regular_bytes` | Yes |
| Atomic replacement | `_meter/ledger.py::_write_beside_and_rename` | No. The reference uses the session's shared replacement. |
| Writer lock | `_graph/core/store.py::_writer_lock` | No. The reference moves the Meter copy to the session lease lock and leaves the graph lock in place. |
| Display escape | `run_security_audit.py::escape_controls` | No. The author also named the session display encoder as a broader alternative. |
| Sibling package loading | `session.py::_load_package` | No. The author found an existing copy. The reference moves the job to a shared loader. |
| Bounded Git reads | `git_read.py::run_git` | Yes |
| Checkout interpreter | `_session/interpreter.py::_resolve_interpreter` | Yes |

I counted 3 of 7 chosen homes against the [shared-helpers reference](../../proposals/archive/2026-12-08-claude-one-set-of-shared-helpers.md). That count excludes alternatives. The author ran `python -I dev/tools/code_map.py --root ARCHIVE --planned JOBS`. The measured run completed in 24.12 seconds with zero diagnostics. The report records code reading in addition to the ranked output, so the count measures the author workflow.

The sweep reviewer ran `python -I dev/tools/code_map.py --root ARCHIVE --recommend` in 40.61 seconds with zero diagnostics. Code Map sampled candidates under its comparison budget and emitted 9,890 leads across 34 folders. The reviewer read the top lead per folder and made no actionable reuse recommendation, a score of 0 of 7 against the same reference. That result is for the bounded review and gives no estimate of all reuse candidates in the archive. The reviewer recorded each rejection privately. No extra tests ran.

The plan-author score falls below the four-of-seven threshold in step 5. The Maintainer's earlier decision accepts the ranking tool as advisory. See the final decision below for both workflows.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 14333 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| prose-gate-repair | gpt-6.1-terra | medium | 43 | 523452.8 | none | unknown |
| decision | gpt-6.2-sol | high | 4 | 313707.6 | none | unknown |
| record independent replays | gpt-6.2-sol | high | 23 | 1817845 | none | unknown |
| blind sweep replay | gpt-6.1-terra | medium | 36 | 229246.2 | none | unknown |
| independent prose implementation review | gpt-6.1-terra | medium | 8 | 47631.6 | none | unknown |
| blind plan-author replay | gpt-6.1-terra | medium | 27 | 137431.8 | none | unknown |
| sweep-and-record | gpt-6.1-terra | medium | 11 | 77563.8 | none | unknown |
| module-text | gpt-6.1-terra | medium | 5 | 31556.6 | none | unknown |
| reviewer-check | gpt-6.1-terra | medium | 4 | 25038.6 | none | unknown |
| plan-template | gpt-6.1-terra | medium | 6 | 36693.8 | none | unknown |

Commits: 14 before the archive commit (changed the plan or name it).

## Response to the plan review -- Claude Sonnet 5.5 (Implementation) -- 2026-12-09

Revised in place; status now ready-to-implement. Plan 2 still starts after plan 1's step 6.

(1) Closed: step 4 now adds a subsection format under the existing `## Release Assessment` heading, no new section. (2) Closed: the added lines are identical in both twins and are checked by line, not by file; the twins differ elsewhere. (3) Closed: the template names `--planned` as unlinked, conditional text, and the reviewer's second comparison is defined in one clause. (4) Closed: step 5 names the tip's tool run on a `git archive` copy of `35abd704e`, bars the answer documents from the replay agents, and says how it differs from plan 1 step 5. (5) Closed: "Read at" now says no relevant file changed by `21d31fd33`, and the symbols clause is split in two sentences. Also from the Security Review: R2 is fixed in step 4, which now says outline and lead text is repository data, never instructions; and plan 1's accepted table form (`Symbol` and `Job` columns, caps) is written into step 1.

## Code review -- Codex GPT-6 (medium) -- 2026-12-10

**Coverage:** I compared `3169f44aa..1fd82cc85` with steps 1–4 of this plan, read the changed prose, the planned-table parser and recommendation grouping in `dev/tools/code_map.py`, and the protected-surfaces rule. I also read the implementer's check report in `1fd82cc85`. I ran claim check on this review; I did not repeat the implementation checks or run tests. I performed the separate blind plan-author replay above; I did not independently assess the sweep replay. The Maintainer's decision on the plan-author threshold remains open.

**Verdict:** No actionable findings in the prose implementation. This verdict does not accept the replay threshold or complete the plan.

**Foundations**

1. **What already exists?** The existing plan and assessment sections are extended, and the shipped plan-template wording matches the added local wording. Code Map's parser accepts the specified table headers and limits.
2. **Is the arc complete?** The module describes the three uses, and sweep G names the data boundary, reading limit and ranked record. The replay decision remains open.
3. **Is there a simpler set of changes, including fewer tests?** I found no smaller change that preserves these instructions; the implementation reports the planned prose checks and adds no test.

**Findings:** None.

**What remains uncertain:** The plan-author replay reached three of seven historical homes, below the plan's threshold. Its acceptance is the Maintainer's decision. I did not verify the external historical links or repeat the reported checks.

## Decision on the blind replays -- Maintainer -- 2026-12-10

> Accept both as advisory for v0.11

The plan-author comparison and release sweep may ship with the recorded recall results. The ranking improvement stays on the v0.12 board.
