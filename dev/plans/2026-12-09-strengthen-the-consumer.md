# Plan: Strengthen the Consumer

**Source proposal**: dev/proposals/archive/2026-12-09-claude-strengthen-the-consumer.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

Heavy tier (Decision 2026-12-09, "Once you are done, I accept the proposal as revised and rewritten."). The plan edits one file, `dev/modules/consumer.md`, which is protected: it holds the Safeguards section and the checker refuses a pass that edits it. No code, no template twin, no shipped file. Editing is by exact replacement; no passage is regenerated or rewrapped.

## Build summary

The Consumer module asks every eligible test, rule and file whether it should be here, keeps a test only for the failures it alone would catch, and can run on an adopter's repository.

## What exists

Read at `f732aae3f`; nothing was run.

- `dev/modules/consumer.md` (120 lines): step 1 records a release-tag boundary; step 2 retires archived plans in three commits and is the only step that touches files; step 3 lists tests introduced after the previous boundary and sorts them against the testing rule; step 4 cuts eligible tests with check 4 (fault comparison) as the evidence for every test cut; step 5 proposes rule cuts only for repeated-looking lines and ends "Name an entry that keeps recurring as a candidate for a rule"; step 6 holds the four closeout checks and "Run the checker for checks 2 and 3". Then Safeguards and the optional rule trial.
- Pins on the module: `dev/tools/consumer.py` `_PROTECTED` (line 31) lists it, so a pass refuses to edit it; `dev/rules/protected-surfaces.md` line 25 links `consumer.md#safeguards`. The only anchor linked from elsewhere is `#safeguards`; `#retire-archived-plans` is a heading anchor only. No lock row, template twin or test quotes module text (`tests/test_consumer.py` uses a fixture string), so wording changes break no check by themselves. The headings and anchors stay as they are.
- Inputs the new test step names already exist and are read-only: `python dev/tools/test_graph.py coverage --current` and `coverage BASE HEAD`, and `python dev/tools/test_coupling.py`. The coupling report is being moved into the graph by the test-coupling plan; the module names the command as it stands when each step is committed and the closing step re-reads it.
- Evidence the proposal rests on: the adopter pass in the "Adopter pass on modflow_tools" section of `dev/measurement/consumer.md`.

## The work

Step 1 is the only code-free reading task; steps 2 to 7 are one commit each, each by exact replacement in `dev/modules/consumer.md`. Before each, declare the step (`intent.py stage`) and claim the file. Doctrine surface: the deliberation layer (`dev/`) only; none in `AGENTS.md`, `docs/methodology/` or any shipped template.

1. **Map.** Write, in this step's commit message, a table of each proposal section (purpose and limits, 1 to 7) against the module step it lands in, so the reviewer can check that nothing is dropped and nothing is added. Every later step cites its row. This step edits no file; if the table shows a proposal point with no home, stop and tell the Maintainer, since a new home would be a scope change.
2. **Purpose, limits and the start (proposal sections purpose and 1).** Add to the module's opening and step 1:
   - The purpose sentence: for every test, rule and development file in scope the Consumer asks "should you be here, or are you just extra paperwork?" and removes what cannot answer. The limits: it never adds or recommends adding; never edits `dev/PLANNING.md`; never removes archived proposals or strategy notes; stays local to Cairn (nothing ships). Oversight and the restore line, as the proposal words them.
   - First pass: the agent asks the Maintainer for a date before the pass starts; the record keeps it; an item introduced on or before the date is eligible, after it is kept as recent work; the date also decides which files are old.
   - Later passes: project with tags keeps the tag boundary; project without tags starts where the previous pass stopped, from the starting commit and date held in the project's Consumer record. Untraceable history keeps the item, as now.
   - The three project cases (Cairn, modflow_tools, LHM) are the proposal's illustration, not module text; the module states the rule only.
   - Step 3's first-pass sentence ("A first pass, with no earlier boundary, lists every test function introduced before its boundary") is changed to match, by exact replacement.
3. **Tests (proposal section 2).** Rewrite steps 3 and 4's test passages:
   - Judge the theme first: per test file and its `Guards:` list, what failures would it catch that no kept file would; then the same per test. A failure is something a caller, a user or a downstream result relies on going wrong.
   - Excluded: security tests (still need their Security Review), refusal and hostile-state tests, files an open plan is changing, failing tests.
   - Three grounds: overlap (check 4 applies, fault set agreed before the cut), paperwork (the testing rule's classes; the class is the evidence and check 4 does not apply), whole theme (one cut). Combining into one parametrized test stays allowed. Unclear cases go to the independent reviewer, who keeps a test only by naming a failure only it catches (this replaces "stays on the list unsorted").
   - Inputs: the `coverage --current` guard rows, the coupling report's private-reach list and reading the tests; no new command; where a project has few `Guards:` lists the record says the reading carried the step.
   - Afterwards: `test_graph.py coverage BASE HEAD` shows no "new uncovered" row, and the reviewer reads code without a promise.
   - Record: a dated line per cut with "restore if"; the reviewer reads every cut before closeout; restores in the next window are counted.
   - Check 4 in step 6 is scoped to overlap cuts by an exact replacement of its sentence; checks 1 to 3 unchanged.
4. **Rules and files (proposal sections 3 and 4).**
   - Step 5: every rule line in scope gets the question, and a line stays if a reader would otherwise get something wrong and no other line tells them; cuts still go through a rule-cuts proposal the Maintainer decides. On an adopter, only lines differing from `dev/.cairn/base/` are in scope; doubtful installed lines are reported to Cairn. Agent-observations entries taken up by a rule, plan or issue, or with no new date since the last pass, are removed. The sentence "Name an entry that keeps recurring as a candidate for a rule; write no rule." is deleted whole, since "Add no rule" already stands.
   - Step 2 (heading and anchor kept): archived plans removed as now, with links repointed in whatever form the project uses on its own host, including in surviving records the link check reads (the proposal widens Commit 1's append-only rule; the plan states this plainly in the step and keeps the `link_check.py` run, which is the check). A project with no release tag uses a retirement commit in place of the tag; on a first pass, the last commit on or before the date.
   - Two new sub-bullets in step 2: tracked measurement and scratch files, removed with a pointer line and `git show` recovery when both old and unused; untracked files no longer needed, ignored ones included, with the exclusions the proposal lists, shown to the Maintainer as a list (name, size, date) and deleted only on the Maintainer's yes. Step 2 currently says "Show the Maintainer no list"; that sentence is edited to apply to plans only.
5. **On an adopter (proposal section 5).** Add a new section "On an adopter" after "Run the checker for checks 2 and 3": the pass runs from Cairn's copy of the module at a named Cairn commit; the record stays in the project and only counts and findings come into Cairn; the independent reviewer makes checks 2 and 3 by direct comparison (collection lists for Python, test functions at both commits for other languages; own search for surviving references); the reviewer runs `coverage BASE HEAD` and confirms the security tests from the start commit are still there and still marked. The checker's text is unchanged and the section says it runs only on Cairn.
6. **Safeguards sentence (proposal section 7).** Replace "Suggest simpler ways to uphold the anchors through the existing process, including eligible test consolidation." with "Suggest removals or consolidations that uphold the anchors through the existing process." Nothing else in Safeguards changes; the five numbered items stay byte-for-byte. This is the one edit that needs the Maintainer Decision (given at `a4141bf04`) and the Security Review of this plan.
7. **Read-through and closeout.** Check the final module against the map in step 1, row by row. The trial design (section 6: planted bad cuts, records, who makes checks 2 and 3) lives in the proposal and the v0.12 board rows, not in the module; this step confirms the module text does not contradict it (checks 2 and 3 on Cairn stay the checker's, on an adopter the reviewer's). Run the gates under "Shown working". Add the closeout, `Remaining:` lines with homes (the two v0.12 trial rows), and set the plan to `ready-to-archive` only after the code-review stage.

## Scope check

Same as the proposal: no code, one file, the Safeguards sentence as the only protected-text change. Two readings for the reviewer: (a) new file and scratch rules go under step 2's heading, not a new numbered step, so every existing step number and anchor stays; (b) the trial design stays in the proposal and board, since the module describes a pass, not its trials. The board's v0.12 trial rows already exist (`f732aae3f`). Nothing is deferred except what the proposal itself places in v0.12.

## Shown working

No test shows a prose procedure works; the checks are gates plus a read-through, and the real test is the v0.12 trials with planted bad cuts. Stated plainly:

- `python dev/tools/claim_check.py dev/modules/consumer.md` and `python tests/check_cairn.py` (links and anchors), `python dev/tools/link_check.py`, `python dev/tools/board.py`.
- `dev/tools/prose_diff.py` output in each commit body, to show which rule lines changed; the Safeguards diff is exactly the one sentence.
- `python -m pytest tests/test_consumer.py` once at the end: the checker is unchanged, so this only confirms that the module edit broke nothing the checker reads.
- The step 1 map read against the final text.

Not run: any pass on a real repository, the checker on an adopter, any planted cut. Those are the v0.12 trials.

Signals the change is wrong: a proposal point with no module line, or a module line with no proposal point; any word in Safeguards changed beyond the one sentence; a step number or anchor moved; any wording that tells an agent to add or to recommend adding.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Plan review -- <reviewer> -- <YYYY-MM-DD>

Not yet reviewed.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
