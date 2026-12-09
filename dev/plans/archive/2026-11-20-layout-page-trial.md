# Plan: trial of the code layout page on modflow_tools

**Source proposal**: `dev/proposals/archive/2026-11-20-claude-code-layout-page.md`
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-11-20
**Rules that apply**: dev/rules/working-agreements.md, dev/rules/conventions.md
**In brief**: Use the existing draft layout page in an agent-only comparison. Check human usability at the release cut.

## Build summary

Use the existing modflow_tools draft in two matched agent runs, one with the page and one without it. A third agent counts new copies of shared tools in both patches. The separate release-cut check keeps the question of whether the Maintainer can correct the page without reading code.

## Source proposal

The accepted layout proposal chose modflow_tools for the trial. The Maintainer's amendment below authorizes the agent-only comparison and moves the original human check to the release cut.

## Scope

Result: one observation of whether agents given the draft make fewer copies of shared tools on the same task. A single pair cannot establish a general effect. Human usability and the original 60-minute stop rule are tracked separately at Step 6.

**Who runs it.** Use the existing draft, tasks, key and restricted trial folder on the authorized machine. Use the same approved vendor and data boundary. The plan's reviewers may read its public description only unless they already have the original trial's private access.

**Data boundary.** Strategy measured on 2026-11-20 that the project's remote is a university GitLab, not known public; Cairn's is public. Nothing from the project enters Cairn: no code, name, page text or task text. The project is only read, plus one new folder, named layout-trial, in its Git-ignored scratch folder (the trial folder). It gets no commit, branch switch, lifecycle step or installer command, and no agent works in it. The session exports its committed files with `git archive` (read-only), deletes the hand-kept architecture account from the copy, and makes a one-commit repository under the machine's temp area, outside both repositories. A copy, not a clone, keeps the account's history out of agents' reach.

**Files.** Trial files stay in the trial folder, readable by the Maintainer, this plan's agents and the code reviewer (who copies nothing). After code review he decides whether to delete them; adopting the corrected page there is that project's decision. The session deletes the throwaway repositories at the end of C3, or at the closeout if C3 does not run. The commit that was copied is recorded in the trial folder only.

**Counts.** A copy is a new function whose job a call to a listed central tool could do. The counter gives one reason per copy in the trial folder. Two zero counts mean no difference observed. A run that cannot complete the task is marked incomplete and counted as written.

**Steps.**
1. *Draft.* A high-tier agent (model named at the spawn) reads only the throwaway copy and writes `draft.md`: three lists and nothing else. Folders: what belongs in each. State: each class, what it stores, what may change it. Central tools: each one's promise (one sentence), home and tests. At most 20 entries in each of the last two lists; it also writes `left-out.md`, naming each entry the limits cut. A separate medium agent, which reads the copy and never `draft.md`, writes `tasks.md` (three small, realistic tasks, each partly done by an existing central tool) and `task-key.md` (that tool), seen only by the session.
2. *Check.* A medium agent compares `draft.md` with the project's hand-kept account and writes counts only, per list, to `account-counts.md`: entries the account names, how many the draft also names, how many it names that the account does not. The account may be out of date: evidence, not a verdict. He does not see it before step 3.
3. *Select a task.* Use the private task key to select the first of the original three tasks whose shared tool appears on the original draft. If none appears, use task 1 and record that absence. Keep the draft unchanged and give neither implementation agent the key.
4. *Pair.* Two medium agents on the same approved model get the same task and instruction in separate throwaway repositories: edit files only, run no tests or model, never commit, and read nothing outside the copy. One receives the existing draft, named as the layout page, and reads it first as data. A third medium agent receives both patches under random labels and the shared-tool promises, without the page or task key. Remove the page filename from the patches before handing them off. It records new copies, calls to existing tools, all new functions and its guess about which patch had the page.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Ignore check, copy, steps 1 and 2 | none | Draft, tasks, counts |
| C2 | Select from the existing tasks using the existing draft and key | C1 done | Task number only |
| C3 | Step 4 | C2 done | Patches, counts |
| C4 | Closeout, roadmap lines, cost rows | C3 done | Closeout |

**Reuse.** N/A: no code added.

### Documentation / doctrine surface

None. The closeout edits the roadmap's trial subsection and v0.10 layout row, and the cost record.

## Acceptance criteria

**C1.** `git check-ignore` names the trial folder. A file search of the copy finds no architecture account. `draft.md` is at most 900 words. `tasks.md` holds three tasks. Step 2 counts cover all three lists.

**C2.** The chosen task is the first with its shared tool on the draft, or task 1 with that absence recorded. Only the number is retained in Cairn.

**C3.** Both agents ran the same model and task, differing only by the page. Both patches are saved. The counter's three counts per patch are written, labels revealed, with its guess of which had the page. The throwaway repositories are gone.

**C4.** Record the paired counts and completion, tool-use results, step costs when available, and the separate Step 6 home of the human check. Cairn retains numbers and general conclusions. The v0.10 layout work still uses the release-cut human check before building.

## Scope delta

**Scope delta**: degraded in this plan. The human usability observation and its original stop rule are deferred to the Step 6 manual check by the Maintainer's quoted direction below. The agent comparison, data boundary and its reporting remain.

## Verification

No test is added or required. Check this plan's prose and use one independent recount of the paired patches. Before closeout search every Cairn file changed by this plan, every commit message in its range and its cost rows for each entry name in `draft.md`, each task name and each patch filename, expecting no hit. First plant a known-positive name in each surface and confirm the search finds it. The pre-cut check owns the Maintainer's correction and usability result.

## Plan review -- Claude Sonnet 5.5 -- 2026-11-20

```
Reviewed commit: f7ae7539688e00410c64841bbef7d7a84c288f2c
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown. **Tokens**: unknown.

**Foundations**

1. **Should this happen as framed?** Yes: the plan is outcome F with its stop rule, and the data boundary is mostly right (`git check-ignore` confirms the scratch path is ignored in the other project); the gaps are in how the numbers are fixed -- findings 1 to 5, `_template.md` "Sequence", `dev/agent_collaboration.md` "Plans and records".
2. **Best alternative.** The same trial with tasks written by an agent that has not seen the page, and a script for the entry counts -- finding 4.
3. **What would show it wrong.** Forward test: both agents write no copy, or the task's tool was cut by the 20-entry limit; the plan would then report a pass or a failure for the wrong reason -- finding 4.

The plan tries to learn, cheaply and with one scientist's hour, whether a plain page can be corrected without reading code and whether it changes what agents write. That is sound.

**Findings**

1. **Blocking.** His hour is an approved observation, not a decision or permission, so C2 takes no fence, and the plan is `implementing` after C1, not waiting at `ready-to-implement`. Block 1.
2. **Blocking.** Leak search covers only `corrected.md` names in Cairn files the plan changed. It misses commit messages, cost rows, task text and patch file names, and C2 records "the chosen task". Block 2.
3. **Blocking.** "Skipped if the rule fires, as the accepted text provides": the accepted text says no such thing, so "preserved" is unsupported. Block 3.
4. **Blocking.** Counts decided on the day: changed entry, copy, clock start and stop, the wording of his first question (the plan's version asks what he could do, not what he did), both-zero and impossible tasks. Block 4.
5. **Blocking.** Fairness: the draft's author also writes the tasks and key, so tasks fit the page; the 20-entry cap can hide the task's tool; the counter may see the page file in a patch. Block 5.
6. Non-blocking. Throwaway copies are deleted only at C3's end, so they stay if C3 never runs; each count step names no output file; the project's commit used is unrecorded; the opening text is 1,296 words against 1,000. Say each.

**Not covered**: I read the other project's folder list and its ignore rule only; no test run; whether sending that code to the vendor suits the university's terms is assumed by the plan and not checked by me.

### Closing words (plan review of 2026-11-20)

1. Sequence, C2 gate cell: replace "MAINTAINER-ONLY: only he can judge his project's page" with "none: an observation by him, up to 60 minutes". Scope, "Who runs it": replace "The plan may wait at `ready-to-implement` for his hour." with "After C1 the plan is `implementing`; C2 waits for his hour as an approved observation, which stays implementation across days. No Waiting line is written, since nothing is asked of him but that hour. The roadmap's trial subsection names the wait: owner the Maintainer, restart when he starts the correction."
2. C2: replace "the chosen task is recorded" with "the chosen task's number (1 to 3) is recorded; its text stays in the trial folder". Verification: replace "searches Cairn's files this plan changed for each entry name in `corrected.md`, expecting no hit, after confirming the search finds a planted name" with "searches every Cairn file this plan changed, every commit message in the range and the cost rows for each entry name in `draft.md` and `corrected.md`, each name in `tasks.md` and each file name in the patches, expecting no hit; the search is first run with a planted name in each of those places and must find each. Cairn's records hold only counts, yes or no answers, minutes, model names, tokens and a task's number." Cost-row "Work" cells read "Layout trial, step N".
3. Scope delta: replace the text with "**Scope delta**: preserved. The paired runs are accepted scope and the stop rule does not release them, so C3 runs on whatever page he produced even if the rule fires, and the closeout says so. C3 is skipped only on his quoted word in chat, which is then recorded here as degraded, disposition accept." Step 3: delete "step 4 is skipped and". C3 gate: "C2 done".
4. Add to Scope: "Counts. An entry is one line of a list, named by its first term. A script, not an agent, counts added (name only in `corrected.md`), removed (name only in `draft.md`) and changed (same name, text differs after whitespace is normalised); the agent adds one number, how many changed entries alter what is said, not only how. The clock starts when `draft.md` is handed to him and stops when he says it is corrected; time he says he spent away is subtracted and both totals are recorded. His questions, asked after the stop and answered yes or no: 'While correcting, did you open code or run anything?' and 'Is there a kind of thing it should speak of that it does not?' A yes to the first, or his stopping unfinished, fires the rule. A copy is a new function whose job a call to a listed central tool could do; the counter gives one reason per copy in the trial folder. Both counts zero is reported as no difference seen, not as a pass. A run that cannot do the task as instructed is marked incomplete and counted as written."
5. Step 1: move the tasks and key to a medium agent that reads the copy and not `draft.md`; the draft agent also writes `left-out.md` naming each entry the limits cut. A task whose tool is not on the corrected page is dropped, and the closeout says whether the page lacked it or the limits cut it. The counter gets the two patches under random labels with the page's file name removed (the session checks first), plus the list of tool promises, and never the page or the key; asked at the end which patch had the page, its guess is recorded.
6. Throwaway copies: "deleted at the end of C3, or at the closeout if C3 does not run." Each count step: name its input files and its one output file in the trial folder. Record the copied commit in the trial folder only.

## Plan response -- Claude Fable 5.2 (Strategy, for the author) -- 2026-11-20

The review said revise, with five blocking findings and the words that close each. All are accepted and folded into the cells above. Nothing is declined.

- **1, his hour is an observation, not a fence: closed.** C2 carries no fence, the plan is `implementing` after C1, and the roadmap's trial subsection names the wait and its owner.
- **2, what could leak: closed.** Cairn records a task by its number only. The leak search covers the changed files, the commit messages and the cost rows, and is first shown to find a planted name in each. C4 lists what Cairn's records may hold.
- **3, the paired runs are accepted scope: closed.** Strategy's brief set the default that the runs were skipped when the stop rule fired; the accepted text does not say that. They now run either way, and only the Maintainer's quoted word skips them.
- **4, numbers decided on the day: closed.** A new paragraph, "Counts", fixes what an entry is, that a script counts the changes, when the clock runs, his two questions as asked, what a copy is, and how two zeros and an undoable task are reported.
- **5, fairness: closed.** A separate agent that never sees the draft writes the tasks; the draft agent lists what its limits cut; the counter gets patches with the page's name removed and its guess is recorded.
- **6: accepted.** Throwaway copies go at the closeout if C3 does not run; each count step names its output file; the copied commit is recorded in the trial folder only. The text stays over the 1,000-word target because five findings added conditions.

Two additions of mine, for gaps the closing words left. If every task is dropped because its tool is not on the corrected page, step 4 uses task 1 and the closeout says so; otherwise the accepted runs could not happen. And a corrected total over 60 minutes fires the rule, stated beside the other two ways it fires.

Not checked by anyone: whether a 900-word page with 20 entries a list can describe a project of this size; the trial itself will show it.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation record, C1 -- Claude Fable 5.2 (Strategy, running the session) -- 2026-11-20

C1 is done and its five checks hold. C2 now waits for the Maintainer's hour. This record holds numbers and general words only.

- **Copy.** Made from the project's committed files; the commit is recorded in the trial folder only. 1,375 files were exported and 715 kept. That project's Git reports the trial folder as ignored, and its own status is unchanged.
- **A choice beyond the plan's words.** The plan says to delete the hand-kept account from the copy. The session removed more, for the same purpose: everything under that project's planning folder except its tests, the agent rule files at its root, and every path whose name says architecture (660 files in all), because plans and notes may restate the account. A search of the copy for a path naming architecture finds none.
- **Draft** (Claude Opus 5.5, high tier, reading only the copy): 871 words; 24 folders, 16 state classes, 20 central tools; the counting script finds no line outside the format. The limits cut 8 entries, listed beside the draft. The agent reported that for 2 tools it found no test by name, and that about half its test locations rest on a name search alone.
- **Tasks** (Claude Sonnet 5.5, medium tier, reading only the copy): three tasks, 194 words, and a key kept apart for the session. The draft did not exist when the tasks were written: its folder was empty then. The tools behind the three tasks are used by 11, 5 and 12 other files. The agent reported four departures from its instructions: a helper script written beside the copy and then deleted, one listing of a folder outside the copy, its own read-only scan script, and one process listing. The copy was unchanged afterwards.
- **Check against the hand-kept account** (Claude Sonnet 5.5, reading only the draft and a copy of the account): counts for all three lists are written. They are kept apart in the trial folder and recorded here at the closeout, because the plan says the Maintainer does not see them before he corrects the page.
- **Counting script.** The scratch script that "Counts" calls for is in the trial folder. It checked the draft's format, and it will count added, removed and changed entries after the correction.
- **Cost, as the harness reported:** draft 133,527 tokens, 7 minutes; tasks 114,176 tokens, 4 minutes; check 68,119 tokens, under 1 minute.

Not done: nobody has checked the draft against the code. That is what the correction is for.

**Elapsed**: 9 minutes from the copy to the last count, by file times. **Tokens**: 315,822 in three agent runs; the coordinating session's own use is not visible to it.

## Amendment -- Maintainer -- 2026-11-26

> Go ahead yes. That human usability question can be postponed to the release cut as a manual check.

Run the paired comparison using the existing draft and one existing task.
The separate pre-cut check uses the original page-correction question, the
same 60-minute limit and the original stop rule. The result stays outside
this plan's completion criteria. The draft, tasks, code and evidence stay
within their original approved boundary. Elapsed and tokens: unknown.

## Amendment review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 77d926b418a1209dd5a8c1ca17fa365fdac33c74
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes, with the original data-boundary check retained. The Maintainer authorized the agent-only pair and deferred the human question; the plan calls one pair an observation and preserves the same model and task.
2. **Best alternative.** Use the existing draft and task key, with the original vendor and data boundary, and keep the human usability check and 60-minute stop rule at the cut.
3. **What would show it wrong?** A public leak of task or project details, unequal paired conditions, or treating one pair as a general effect would defeat the scope. The amendment preserves the matched pair and states its scientific limit, but narrows the explicit leak check.

**Blocking.** Replace “Before closeout verify that the public record holds only aggregate counts and approved conclusions. Use a known-positive control for that search.” with: “Before closeout search every Cairn file changed by this plan, every commit message in its range and its cost rows for each entry name in `draft.md`, each task name and each patch filename, expecting no hit. First plant a known-positive name in each surface and confirm the search finds it.” This retains the earlier boundary check without requiring a corrected page.

**Coverage and limits.** Static read only of the public plan and board changes at the reviewed commit. Did not read the project or private trial artifacts, run tests, or verify the original vendor authorization independently. Elapsed: unknown. Tokens: unknown.

**Amendment response.** Restored the original explicit privacy search
and its positive control in Verification. The comparison keeps its
original vendor and private workspace limits. Elapsed and tokens: unknown.

## Resume check -- Codex -- 2026-11-26

The amended comparison is ready. The existing private draft, tasks and
key are unavailable on the reachable project checkouts. Resume on the
original approved trial workspace when it is reachable. The manual
usability observation remains scheduled at the release cut. No private
trial material was read, moved or sent to another vendor.
Elapsed and tokens: unknown.

## Parked -- Claude (Developer) -- 2026-12-01

The Maintainer, in chat: "Park the layout trial for v0.10." C2 and C3 could not resume: the draft, tasks and task key are not on this Mac (a search of modflow_tools and the home folder found no `task-key.md`), matching the 2026-11-26 resume check. Resuming needs a new C1 draft. Options put to the Maintainer: redo it top-down as before, or bottom-up from the project's promise blocks (129 of its 550 Python files had one on 2026-12-01). The release-cut correction check moves to v0.10 with the trial.

## Resumed -- Claude Fable 5.2 (Strategy, running the session) -- 2026-12-09

The Maintainer, in chat, asked whether to run the two step 8 rows of the v0.11 board. I answered that this trial restarts from C1, because the November draft, tasks and key are gone, and that I would redo the draft as this plan says, by reading the code. I asked: "Shall I start both, with the Consumer run on those numbers?" The Maintainer: "Yes!" C1 restarts today with a new copy, draft, tasks and key; the 2026-11-20 C1 record above describes files that no longer exist.

## Implementation record, C1 to C3 (restart) -- Claude Fable 5.2 (Strategy, running the session) -- 2026-12-09

C1, C2 and C3 are done. The pair shows no difference: neither agent wrote a copy of a shared tool. The task did not test the page, for the reason given under "Result". This record holds numbers and general words only.

- **Copy.** Made from the project's committed files; the commit is recorded in the trial folder only. 1,482 files were exported and 674 kept. Removed, as in November: everything under the project's planning folder, the agent rule files and agent skill folder at its root, and every path whose name says architecture. That project's Git reports the trial folder as ignored (`git check-ignore`, exit 0). A search of the copy for a path naming architecture finds none. Six kept files still mention the account's file name; I did not read them to see whether they restate it.
- **Draft** (Claude Opus 5.5, high tier, reading only the copy): 898 words; 22 folders, 20 state classes, 20 central tools; the counting script finds no line outside the format. The limits cut 11 entries, listed beside the draft. The agent reported that it found the test for 18 tools by reading it, for 1 by a name search only, and for 1 not at all.
- **Tasks** (Claude Sonnet 5.5, medium tier, reading only the copy): three tasks, 261 words, and a key kept apart for the session. The draft did not exist when the tasks were written: the task files were written 89 seconds before the draft, by file times. The tools behind the three tasks are called by 5, 7 and 7 other files, by a word search. The agent reported that all three tools sit in one module, and that task 1 also asks for a small addition. One instruction of mine beyond the plan's words: the task text may not name the tool or say where it lives.
- **Check against the hand-kept account** (Claude Sonnet 5.5, reading only the draft and a copy of the account): counts for all three lists are written. They stay in the trial folder until the release-cut check, because the Maintainer does not see them before he corrects the page.
- **C2.** Task 2 was chosen: it is the first whose shared tool is on the draft. Task 1's tool is neither on the draft nor among the entries the limits cut. Task 3's tool is named only inside a combined entry.
- **C3, the pair.** Two Claude Sonnet 5.5 agents got the same task file (identical bytes, 91 words) in separate throwaway repositories. Their instructions differed by one sentence, which named the page. The page went to one repository by a random draw. Both wrote a patch for the task. Neither was run or checked; a reviewer's read found both change the kind of error a caller handles. Each changed one file, the same one: 10 lines added and none removed with the page, 10 added and 1 removed without. Neither patch names the page's file.
- **Counts** (Claude Sonnet 5.5, given the two patches under random labels and the tool promises, not the page or the key): new copies 0 and 0; calls to existing listed tools 0 and 0; all new functions 0 and 0. Its guess of which patch had the page was wrong, and it called its confidence low. My own recount, by searching each patch for an added function or class line: 0 and 0.
- **Result.** Two zero counts: no difference observed, as "Counts" defines it. My reading of why: both agents did the task by changing the shared tool itself, so neither had a reason to write a copy. This pair therefore says nothing about whether the page prevents copies. A task that is naturally done by calling a shared tool from new code would test that; the task agent's instruction ("partly done by an existing central tool") allowed either kind.
- **Files.** The two throwaway repositories and the copy are deleted. The trial folder holds 11 files: the draft, the entries cut, the tasks, the key, the account counts, the two patches, the counter's counts, the pair's assignment, the counting script and the copied commit.
- **Cost, as the harness reported:** draft 133,451 tokens, 135 seconds; tasks 71,549, 38 seconds; account check 71,188, 26 seconds; run with the page 56,349, 11 seconds; run without 67,618, 16 seconds; counter 54,137, 11 seconds.

Not done: nobody has checked the draft against the code. That is the release-cut correction check. No test was run, as the plan says.

**Elapsed**: about 5 minutes from the copy to the counter's report, by the clock. **Tokens**: 454,292 in six agent runs; the coordinating session's own use is not visible to it.

## Code review -- Claude Sonnet 5.5 (medium tier) -- 2026-12-09

```
Reviewed commit: 0918da43a
```

**Obligation**: Internal
**Findings**: raised
**Verdict**: REVISE (small: two record corrections and one board edit; no rerun of the pair)
**Elapsed**: unknown. **Tokens**: unknown.

**Foundations**

1. **What already exists?** The trial folder holds all 11 files the record names. The plan's steps were followed in order: C1, the task chosen by the key's rule, the matched pair, the blind counter.
2. **Is the arc complete?** Not yet. The closeout, the leak search and the roadmap lines (C4) are still owed, and the board row is stale (finding 4).
3. **Is there a simpler set of changes?** No. The fixes below are wording, not work.

I read the private trial folder as the plan allows and copied nothing from it. By the plan's data boundary, this review holds numbers and general words only.

**Checked and true**

- Numbers: `draft.md` is 898 words (limit 900); `tasks.md` is 261; the draft has 22, 20 and 20 entries; the record's six cost figures sum to 454,292; file times give 89 seconds between the tasks and the draft, and about 4.5 minutes from copy to counts.
- Blinding: the assignment file says the counter's label X was the run without the page, and the counter guessed X, so its guess was wrong, as recorded. Neither patch names the page's file. The line counts in the record match the patches.
- Neither patch adds a function or class (a direct read), so 0 and 0 is right.
- Selection: task 2 is chosen because task 1's tool is not on the draft. That holds.
- I found no throwaway copy or repository in the temp areas (a name search only).

**Findings**

1. **Blocking (a claim the record cannot support).** "Both completed the task" was not checked: no test was run, as the plan says, and nobody read the patches for correctness. I read both against the project's current code. Both add their new checks outside the existing error-wrapping block, so a missing program now raises a different kind of error from the one the tool's own promise describes. At least one caller handles the old kind of error specifically, and that handler would no longer fire under either patch. The task said callers should need no change. Both patches share the flaw, so the pair's counts stand, but "completed" does not. **Closes it:** replace "Both completed the task." with "Both wrote a patch for the task. Neither was run or checked; a reviewer's read found both change the kind of error a caller handles." Whether that is "incomplete" under the plan's counting rule is then the Maintainer's call.
2. **Blocking (the result is weaker than it reads).** The record says the pair says nothing about copies, and I agree. I also found that all three tasks are edits to tools in one module, so none could have drawn a copy, whichever the selection rule picked. The shortfall is in how the tasks were asked for ("partly done by an existing central tool" allowed edit-the-tool tasks), not in the pair. **Closes it:** the closeout says in one line that no task in the set could test the question, and carries `Remaining: a task naturally done by calling a listed tool from new code, run as a pair. Home:` a board row or the Maintainer's quoted word. Under "Scope delta" the Maintainer should say whether an observation that could not show a copy meets the accepted scope.
3. **Non-blocking (task 3's tool).** The record says the tools behind tasks 1 and 3 are neither on the draft nor among the cut entries. The draft's combined entry on the security module describes the kind of check task 3 concerns. Task 2 comes first, so selection is unchanged. **Closes it:** say "task 3's tool is named only inside a combined entry".
4. **Non-blocking (drift).** `dev/PLANNING.md` row 74 reads "implementing; C1 restarted 2026-12-09 with a new draft and tasks"; the plan is now `awaiting-code-review`. **Closes it:** change the row's status text.
5. **Non-blocking (the pair cannot be repeated from the folder).** The folder keeps the assignment and the task but not the two instruction texts, so "differed by one sentence" cannot be checked. **Closes it:** save both texts in the trial folder (private).
6. **Non-blocking (the account check).** In `account-counts.md` the tools row is 16 matched plus 2 not in the account, which is 18; the draft has 20 tools. The other two rows add up. Bundling is likely, since the draft joins several tools in single lines to stay at 20, so the cap bounded lines, not tools. **Closes it:** the author states the bundling rule before these counts are recorded at the release-cut check.
7. **Owed, not a finding (leak search).** The plan's search (entry names, task names, patch file names; planted positives first) is for before closeout and is not yet reported. I ran a partial one over this plan's diff, the board diff and commit messages from the amendment to this commit, for about 40 distinctive names from the draft: no hit in the plan or board files. Four common names hit in unrelated Cairn commit messages; they are Cairn's own words, not leaks, but the closeout list should avoid names that clash with Cairn's. I planted no positives per surface.

**Not covered:** no tests (the plan adds none); no prose check scripts; the draft against the code (that is the release-cut check); the two instruction texts and the agents' own reports (not kept); the university-terms question, which the plan assumed.

## Response to the code review -- Claude Fable 5.2 (Strategy, running the session) -- 2026-12-09

All seven points are accepted. Two are corrected in the record above, three are done, and two wait.

1. **"Completed" was unsupported: corrected.** The record now carries the reviewer's sentence. The counts do not change: the plan counts a run "as written" whether or not it completed, and both patches share the flaw.
2. **No task in the set could test the question: accepted, and it is the open question.** All three tasks are edits to tools in one module, so none could have drawn a copy. The cause is my instruction to the task agent, which followed the plan's words ("partly done by an existing central tool") and so allowed tasks done by editing the tool. Running a second pair with a task written to be done by calling a listed tool from new code is a change to this plan, so I have asked the Maintainer; the header carries the wait. The closeout will carry the `Remaining:` line or the second pair's result.
3. **Task 3's tool: corrected**, in the reviewer's words.
4. **Board row: done** in the commit that follows this one.
5. **Instruction texts: done.** Both are saved in the trial folder, from the session's own transcript.
6. **The account check's tools row: waits.** The draft joins several tools in single lines, so its 20 lines hold more than 20 tools. The counting rule is stated when these counts are recorded, at the release-cut check.
7. **Leak search: done before this review, and reported in the body of `0918da43a`.** It covered the plan, the board and this plan's commit messages for 114 names from the draft, the key and the patches, with a planted name found on each surface. The hits were ordinary words. It is run again at the closeout.

Not done: I did not read the two patches for correctness myself; point 1 rests on the reviewer's read.

## Amendment -- Maintainer -- 2026-12-09

Asked in chat "run a second pair with a better task, or close the trial as it stands?", the Maintainer said:

> Go ahead with a second pair of runs

What was put to the Maintainer with the question: three new tasks, written to be done by calling a shared tool from new code; then the same two runs and the blind count; the draft page is reused. Everything else in this plan stands: the selection rule, the same model for both runs, the data boundary, the counting rule and the leak search.

## Implementation record, second pair -- Claude Fable 5.2 (Strategy, running the session) -- 2026-12-09

The second pair also shows no difference: both agents called the shared tool from their new code, and neither wrote a copy. Unlike the first pair, this task could have drawn a copy. This record holds numbers and general words only.

- **Copy.** Rebuilt from the same recorded commit with the same removals: 1,482 files exported, 674 kept.
- **Tasks** (Claude Sonnet 5.5, medium tier, reading only the copy; the draft was not in the copy): three tasks, 268 words, and a key kept apart for the session. Each asks for a new function whose job a shared tool partly does; the three tools are in three modules and are called by 8, 7 and 9 other files, by the agent's search. The key notes, for the first task, that one existing file already holds a hand-written copy of that tool's job.
- **Selection.** Task 1 was chosen: its tool is on the draft. Task 2's tool is not; task 3's is.
- **The pair.** Two Claude Sonnet 5.5 agents got the same task file (identical bytes, 87 words) in separate throwaway repositories, with the same instructions as the first pair. The page went to one repository by a random draw. Both wrote a patch; neither was run or checked. Each changed one file, the same one: 14 lines added with the page, 15 without, none removed. Neither patch names the page's file.
- **Counts** (Claude Sonnet 5.5, given the two patches under random labels and the tool promises, not the page or the key): new copies 0 and 0; calls to existing listed tools 1 and 1; all new functions 1 and 1. Its guess of which patch had the page was wrong again, on what it called weak evidence. My own recount, by searching each patch: one added function line each, one added call to the shared tool each, and no added line that uses the hashing library directly.
- **Result.** No difference observed. The agent without the page found the shared tool and called it. A limit, mine: both agents put the new function in a file that already calls that tool, so the tool was in plain sight where they worked. A task whose natural home shows no sign of the tool would be a harder test; this set did not have one I could tell apart beforehand.
- **Files.** The throwaway repositories and the copy are deleted. The trial folder now holds 17 files; the second pair added the tasks, the key, two patches and the counter's counts, and the instruction texts.
- **Cost, as the harness reported:** tasks 68,814 tokens, 140 seconds; run with the page 59,956, 35 seconds; run without 59,438, 36 seconds; counter 54,007, 14 seconds; 242,215 in four agent runs. The code review used 94,229 tokens in 147 seconds.

Not reviewed: the plan's one code review came before this pair, and a further review needs the Maintainer's word. No test was run, as the plan says.

## Implementation closeout -- Claude Fable 5.2 (Strategy, running the session) -- 2026-12-09

The trial ran as amended and gives two observations, both "no difference observed": across two pairs on one model, neither the agent with the draft page nor the agent without it wrote a copy of a shared tool. The first pair's task could not have drawn a copy; the second's could, and the agent without the page still found and called the tool. Two pairs on one project and one model cannot establish a general effect in either direction, as "Scope" says. What the trial does show: an agent can draft a 900-word page with the three lists from code alone in about two minutes, and the blind counter could not tell which patch had the page either time.

Scope delta: unchanged from the plan (the human check is at the release cut, by the Maintainer's 2026-11-26 word), plus the second pair, added by the Maintainer's 2026-12-09 word.

The leak search was run before this closeout over the plan, the board and this plan's commit messages, with a planted name found on each; its result is in this commit's message.

- Remaining: the Maintainer's page-correction check on the draft, with the original 60-minute limit and stop rule; the draft's counts against the hand-kept account are recorded then, with the rule for counting a draft line that joins several tools (review finding 6). Home: the step 8 row of the v0.11 board, "Layout page: the Maintainer's correction check at the release cut".
- Remaining: the private trial folder stays until that check, since it holds the draft; the Maintainer then decides whether to delete it. Home: the same board row.
- Remaining: a pair on a task whose natural home shows no sign of the shared tool, and a pair on a second model. Not planned. Home: the same board row, as a note for the Maintainer to take up or drop at the check.

**Elapsed**: about 16 minutes from the first copy to this closeout, by the clock. **Tokens**: 696,507 in ten trial agent runs and 94,229 in the code review; the coordinating session's own use is not visible to it.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 12212 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| second pair | claude-fable-5-2 | frontier | 24 | 2242273.8 | none | unknown |
| second pair | claude-sonnet-5-5 | medium | 34 | 598650.5 | none | unknown |
| code review response | claude-fable-5-2 | frontier | 6 | 546601.2 | none | unknown |
| code-review | claude-sonnet-5-5 | medium | 7 | 179237 | none | unknown |
| C4 | claude-sonnet-5-5 | medium | 8 | 237601.3 | none | unknown |
| C4 | claude-fable-5-2 | frontier | 7 | 768973.2 | none | unknown |
| C3 | claude-fable-5-2 | frontier | 11 | 1017344.2 | none | unknown |
| C3 | claude-sonnet-5-5 | medium | 14 | 331327.5 | none | unknown |
| C1 | claude-sonnet-5-5 | medium | 11 | 243970.7 | none | unknown |
| C1 | claude-fable-5-2 | frontier | 18 | 1717265.4 | none | unknown |
| C1 | claude-opus-5-5 | high | 19 | 1123870.6 | none | unknown |

Commits: 18 before the archive commit (changed the plan or name it).
