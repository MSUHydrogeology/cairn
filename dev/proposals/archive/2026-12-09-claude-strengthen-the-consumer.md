# Strengthen the Consumer: remove what is only paperwork, on Cairn and on an adopter

**Author**: Claude Opus 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

The Consumer asks every eligible test, rule and file "should you be here, or are you just extra paperwork?" and removes what cannot answer, with light oversight. For tests, it keeps a test for the failures only that test would catch, and judges each test file as a theme. It works through the test graph's `Guards:` lists and the existing read-only reports.

The module text is also fixed so the Consumer can run on an adopter's repository, where the independent reviewer makes checks 2 and 3 by direct comparison. A project's first pass starts from a date the Maintainer gives.

Build it now in v0.11 step 8. Test it in v0.12 on Cairn's own pass after the v0.11 tag and on a second adopter (LHM suggested). The Consumer stays local, never edits `dev/PLANNING.md`, never removes archived proposals or strategy notes, and never adds or recommends adding. No code changes. One plan edits `dev/modules/consumer.md`, including one Safeguards sentence, so the proposal is heavy tier.

This part is the proposal as it stands. Below it are the review, unchanged, and the Maintainer's words; the earlier drafts are at commit `852f669eb`.

## Context

On 2026-12-09 the Maintainer kept the Consumer local and asked for a proposal to strengthen it, to build now and test in Cairn and in another adopter's repository in v0.12, "and the proposal should include the fixes needed to actually run there". The evidence is the [adopter pass on modflow_tools](../../measurement/consumer.md#adopter-pass-on-modflow_tools). Four of its findings shape this proposal:
- The checker could not run there, so checks 2 and 3 were made by hand.
- Plan retirement needed hand-adapted links.
- Most of the project's rule words are installed by Cairn, so cutting them locally would not last.
- The test step removed 1 of 2,923 eligible tests. "No test in a sorted class was cut, because no kept test was shown to catch the same fault": check 4 fits a duplicate, not a test that only pins wording.

Over the same day the Maintainer set the direction this text now follows:
- The Consumer should look at tests "skeptically", asking "should you be here, or are you just extra paperwork", and do the same for rules and files.
- Removing something that has to be added back is far less costly than "having built up too much stuff".
- The Consumer "should never add or recommend adding".
- Tests are "often conceptual, or thematic". The Maintainer agreed to try judging them by failures, not by one promise per test.
- Drop the checker's adopter mode.
- The first pass on a project uses a date in place of the boundary.
- Each instruction is quoted in full under "The Maintainer's words" below.

## Proposal

**Purpose.** For every test, rule and development file in scope, the Consumer asks: "should you be here, or are you just extra paperwork?" What cannot answer is removed.
- *Oversight* comes from an independent reviewer and, where removal is permanent or touches rules, from the Maintainer.
- *The safety net* is the restore line on each cut, not reluctance to cut.
- *Limits.* The Consumer never adds anything and never recommends adding anything. It never edits `dev/PLANNING.md`, a high-interaction surface. It never removes archived proposals or strategy notes, which are lasting records. It stays local to Cairn: nothing ships to adopters.

**1. What is old enough to judge.**
- *First pass on a project.* The agent asks the Maintainer for a date before the pass starts, and the record keeps it. A test or rule line introduced on or before the date is eligible. One introduced after it is kept as recent work. The same date also decides which files count as old (section 4). A project needs no release tag for this.
- *Later passes, project with release tags.* The project keeps the module's tag boundary. Items are eligible when they were introduced after the previous pass's boundary or date, and up to this pass's boundary.
- *Later passes, project with no release tags.* The pass takes up where the previous pass stopped, so each pass can question what the last one could not reach. The Maintainer asked: "The Consumer's own outputs in dev/measurement does the dating, right?" They do. Step 1's output is "the starting commit and boundary tag in the Consumer record", and step 3 reads "the boundary the previous pass recorded in the Consumer record". So the project's Consumer record in `dev/measurement/` holds each pass's starting commit, and on a first pass its date, and the next pass reads them there.
- *History that cannot be traced.* An item whose history cannot be traced is still kept, as now.
- *What this means for each project:*
  - **Cairn** has had passes, so its next pass keeps the boundary: `v0.10.0`, covering tests introduced after `v0.9.0`.
  - **modflow_tools** has had one pass. That pass is now in its `0.3-dev` history, so it keeps its boundary. The 1,385 tests left out last time wait for the boundary to move; they get no special date-based pass.
  - **LHM** has never had a pass and has no tag in its local checkout, so its first pass starts from a date.

**2. Tests: keep a test for the failures only it would catch.** A failure means something a caller, a user or a downstream result relies on going wrong.
- *Judge the theme first.* The test graph's unit is the test file, and its `Guards:` list names the promise owners it protects. For each file, ask what failures it would catch that no kept file would. Then ask the same of each test in it.
- *Excluded from cutting:*
  - security tests, which still need their Security Review;
  - refusal and hostile-state tests, which stay exempt;
  - files an open plan is changing;
  - failing tests.
- *Three grounds for a cut:*
  - **Overlap.** Kept tests catch the same failures, in the same file or in another file guarding the same owners. Check 4 applies as today: a fault set is agreed before the cut, and the kept tests must catch each fault.
  - **Paperwork.** The test fails on a correct rewrite rather than on a wrong result, because it is one of the testing rule's classes: a hash or exact bytes no code verifies; a past bug's path; a private function's output; or wording, a count or an order nothing promises. There is no failure to compare, so check 4 does not apply. The evidence is the class.
  - **Whole theme.** When every test in a file is overlap or paperwork, the file goes as one cut.

  Combining tests into one parametrized test stays allowed.
- *Unclear cases* go to the independent reviewer, who keeps a test only by naming a failure that only it catches.
- *Inputs, all existing and read-only.* The guard-coverage rows of `test_graph.py coverage --current`; the private-reach list of `test_coupling.py`; and reading the tests. No new command. Where a project has few `Guards:` lists, as LHM today, the reading carries the step, and the record says so.
- *Afterwards.* `test_graph.py coverage BASE HEAD` must show no "new uncovered" row. That row flags a promise-carrying declaration that lost its last declared test guard (on the symbol, its file or its folder). Code without a promise is not tracked by it, and the reviewer reads that part.
- *Record.* Every cut has a dated line with a "restore if" condition. The reviewer reads every cut before closeout. Restores in the next window are counted.

**3. Rules.** Every rule line in scope gets the same question, not only repeated lines. A line stays if a reader would otherwise get something wrong and no other line tells them.
- Cuts still go through a rule-cuts proposal the Maintainer decides.
- On an adopter, only lines the project wrote are in scope: lines that differ from the installer's copy under `dev/.cairn/base/`. Doubtful Cairn-installed lines are reported to Cairn as candidates for removal there.
- Agent-observations entries that a rule, plan or issue has taken up, or that have no new date since the last pass, are removed.
- The module's sentence "Name an entry that keeps recurring as a candidate for a rule" is deleted.

**4. Files.**
- *Archived plans* that no live file names are removed, as now.
  - Links to them are repointed in whatever form the project uses, on its own host, including in surviving records the link check reads.
  - A project with no release tag uses a retirement commit in place of the tag; on a first pass, that is the last commit on or before the date.
- *Tracked measurement and scratch files* go the same way, with a pointer line and `git show` recovery, when they are both:
  - old: last changed at or before the boundary, or the date on a first pass;
  - unused: no live file or tool names them.
- *Untracked files no longer needed*, ignored ones included, anywhere in the working tree.
  - Excluded: anything a live file or tool names, Git's own folder, environments and caches that tools rebuild, and the pass's own evidence.
  - They have no copy in Git, so the pass shows the Maintainer a list (name, size, date) and deletes only what the Maintainer says yes to.

**5. On an adopter.** The checker is unchanged and runs only on Cairn. A new module section, "On an adopter", says:
- The pass runs from Cairn's copy of the module at a named Cairn commit. The record stays in the project, and only counts and findings come into Cairn.
- The independent reviewer makes checks 2 and 3 by direct comparison, as on modflow_tools. Check 3 compares the two test collections and trees (`pytest --collect-only` for Python; the test functions at both commits for other languages). Check 2 is the reviewer's own search for surviving references to removed tests and rules.
- The reviewer runs `coverage BASE HEAD`, and confirms that the project's security tests from the start commit are still there and still marked.

**6. Trials in v0.12.** Two passes, each with its own run approval: Cairn's own pass after the v0.11 tag, and a pass on an adopter the Maintainer names (LHM suggested).
- *Planted bad cuts.* Each pass plants bad cuts on a throwaway branch, which the checks must refuse:
  - an unrecorded removal;
  - an overlap cut whose fault no kept test catches;
  - a paperwork cut that leaves a promise-carrying declaration with no guard;
  - on the adopter only, removing a security test, or stripping its marker first.
- *Each record gives:* cuts by ground (overlap, paperwork, whole theme, files, rules); the reviewer's keeps; cost, from the Meter where it can read the sessions; and, one window later, the restores.
- *Who makes checks 2 and 3.* The checker on Cairn; the reviewer on the adopter, so that trial measures how well the reviewer's comparison holds. Check 4 stays an agent check by design.

**7. Plan and tier.** One plan, no code. It edits `dev/modules/consumer.md`:
- the boundary and first-pass date (section 1);
- the test step and check 4's scope (section 2);
- rules (section 3);
- files (section 4);
- the adopter section (section 5);
- the removal-only limit;
- the Safeguards sentence "Suggest simpler ways to uphold the anchors through the existing process, including eligible test consolidation.", rewritten as "Suggest removals or consolidations that uphold the anchors through the existing process."

Heavy tier, with Security Review at the plan stage, for two reasons. The plan changes which cuts the Consumer accepts: paperwork cuts need no fault comparison, and unclear tests are no longer kept automatically. It also edits the Safeguards section, a high-risk surface; accepting this proposal is the Maintainer Decision that sentence needs. If the Maintainer judges check 4's scope not to be a safeguard, standard tier would also fit.

The board's v0.11 step 8 row exists; the coordinator adds the two v0.12 trial rows at the Decision.

## Rationale

The modflow_tools pass failed where the module assumed Cairn's layout, and where its only test-cut check fits duplicates and not paperwork. It succeeded where removal was mechanical. The Maintainer's view is that carrying too much costs more than restoring a wrong cut, and that agents lean toward adding. So the Consumer gets a removal question with a ground that fits paperwork, and oversight is kept where removal is permanent (untracked files) or binding (rules). The work leans on what the test graph already records, the guards and the two reports, rather than on new tools. That fits the testing rule's aim of "less work on testing (or its machinery)".

## Documentation / doctrine surface

Only `dev/modules/consumer.md` changes, in the deliberation layer (`dev/`). The trial results go in `dev/measurement/consumer.md` later. No shipped file, template, tool or `docs/methodology/` file changes.

## Evidence / verification plan

Measured, with sources:
- The modflow_tools figures are from the Consumer record and the project's own record.
- At `5c49bbc56`, with no tests started:
  - `test_coupling.py`: 154 Python test files, 56 with private reach.
  - `coverage --current`: 1,404 guard-coverage rows.
- `Guards:` lists, by search on 2026-12-09: in 283 of modflow_tools' 283 Python test files, and in 62 of LHM's 361.
- How `coverage BASE HEAD` treats guards: read from `coverage.py`, with the coordinator's correction.
- The known duplicate pairs: compared by a short AST script.

The planted bad cuts in the two trials are the end-to-end check. No scientific result is touched.

Not checked:
- `coverage BASE HEAD` on a real cut;
- either report on an adopter;
- whether LHM's MATLAB tests carry guards in another form.

## Signals the change is wrong

- Many restores in the next window.
- A planted bad cut passes.
- A promise owner is left without a passing check after a cut.
- An untracked file is deleted that was needed and that the Maintainer was not shown.
- Cairn's trial still needs a hand-made check 2 or 3, or the adopter trial's reviewer misses a planted cut.
- Judging themes on a project with few `Guards:` lists is too slow to be worth it.

## Decisions the Maintainer must make

1. Accept this proposal at heavy tier.

## Review and the Maintainer's words

The Maintainer asked on 2026-12-09 that only the reviewer's comments and the Maintainer's own words be kept below the proposal. The full earlier text (first draft, responses, additions and superseded statements) can be read at commit `852f669eb`.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-09

Reviewed commit: `b74cc8b9b`

**Tier**: heavy is fair. A3 changes what a Consumer protected control accepts (the checker's three required files, `dev/tools/consumer.py` `_PROTECTED`). The proposal's "no safeguard changes" is true of the Safeguards list but not of the checker, so say "Safeguards section unchanged" only.

**Conclusion**: accept after findings 1 to 4 are closed in the proposal; 5 to 7 can close in the plan.

I read the proposal, `dev/tools/consumer.py` (unchanged since `e16df4eaa`, so its limits are as stated), `dev/modules/consumer.md`, `dev/measurement/consumer.md` and PLANNING row 8. I ran one probe on the reader and no test. The record's figures (99 of 145 plan units, 1 of 2,923 tests, 0.82, 56 security tests) match. I did not check the LHM counts (private).

1. **The "existing body key" does not group a renamed duplicate.** B says the reader's body key groups exact duplicates and the proposal "assumes" it would have found the record's duplicate. I ran `definition_digests` (`dev/tools/_test_graph/languages/python/reader.py:999`) on `def test_a(x): '''doc'''  # c  assert x == 1` and `def test_b(x): assert x == 1`. The digests differ. `_definition_text` (line 237) is `ast.dump(node)`, which includes the function name, so comments and docstrings drop out but a different name does not. Two copies of a test almost always have different names, so B as written would miss the very case it is meant for. The only whole-body hash that ignores names would be new code. Satisfier: B says the command hashes the body with the name left out (a new helper beside the reader's, reused for MATLAB's digest if that has the same property) and the plan tests a pair that differ only in name, comments and docstring. Also run it on the known duplicate (the test cut at `017751453`) before the plan is accepted, since it is one lookup.

2. **A2's collection command may not exist.** The proposal says the graph can list cases for MATLAB without running them and leaves the command to the plan. `dev/tools/_test_graph/core/cli.py` has `select`, `coverage`, `lookup`, `replay`, `status`, `certify`, `roster`, `run` and no list-only command. The MATLAB case names come back from execution (`languages/matlab/runner.py:144` `_rows`, from `outcomes`), and `--collect-roster` needs `--certification`. The checker's promise is that it executes no tests (module, "Run the checker"). If no list command exists, check 3 on LHM needs a static list of `.m` test names, or running MATLAB. Satisfier: state the fallback in the proposal (a static reader list of `path::name`, with the reviewer confirming it against one real run on a sample), or say the trial on LHM needs the graph to gain a list command and that this is out of scope. Do not leave the plan to find that out.

3. **The reference search cannot see non-Python tests, even with A4's wider roots.** `_TEST_PATH` (consumer.py:24) matches only `.py` paths and `_BARE_TEST` only names starting `test_` or `Test`. A removed MATLAB test named in `lhm/` source or a changelog as `foo_test.m` or `testFoo` is not found. A4 widens where it looks, not what it recognizes. Satisfier: A1/A4 also make both patterns use the graph's test-file extensions and naming (or the plan lists which languages check 2 covers), with a test that a removed `.m` test named in a source file is refused.

4. **Adopter mode loses the check that the checker itself did not change, and nothing replaces it by machine.** Today the checker refuses if `dev/tools/consumer.py` or the module differ between start and candidate (`_PROTECTED`, consumer.py:30). In adopter mode those files are not in the project; the replacement is a record line naming the Cairn commit. That is a statement, not a check, and the adopter pass is where an altered checker could be used unnoticed. Satisfier: adopter mode takes `--cairn-commit <full id>` and refuses unless the running `consumer.py` and `consumer.md` blobs equal that commit's (read with `git_read`), and the plan tests a mismatch. State also how "Cairn's tree" is recognized for the refusal in A3 (the presence of any of the three protected files at the start commit is simplest) and test the case of a project that carries only one.

5. **Guard marking can be removed without removing a test.** A3 says no guard-marked test may be removed. A cut can also strip the `pytest.mark.<guard_marker>` line, or change `skip_marker`/`skip_folder` in `[tool.test_graph]`, and then remove or skip the now-unmarked test. The marker is read from test source (`core/store.py:905`, Python only), so the guarded set must come from the start commit, and each must still be collected and still marked at the candidate. The "configuration lines that declare them" covers `guard_marker` but not the skip keys. Satisfier: A3 names these (start-side set; marked at both ends; skip keys unchanged) and D's planted cuts gain "strip the marker, then remove". The marker is also Python-only, so say what an adopter's non-Python guards get: a statement in the record that they have none, as for LHM.

6. **Wording that claims too much.** (a) The Decision summary and "Fit and cost" say "no safeguard changes"; see Tier above. (b) C1 "Commit 1 also repoints ... links in any surviving record the link check reads" widens a module step that today only appends a line; say it is a change to step 2 and test it with `link_check.py` on a fixture. (c) The tier of the second plan (B and C) is not stated; the module is protected (`protected-surfaces.md:25`), so C changes a protected file too and needs the same Security Review, or C must be limited to text outside Safeguards and check steps, and say so.

7. **Smaller points.** D: "removal of a security test, which the checker must refuse" is already true on Cairn (today's mode), so on Cairn's trial it tests nothing new; say that case runs only on the adopter. The trials' success test ("no hand-made checks") should say that check 4 stays an agent check by design, so it cannot count as a hand-made check 2 or 3. The board row for the build is already at PLANNING row 8 (`6753135bc`); the two v0.12 rows are not, so the Decision should name who adds them at the v0.11 tag.

**What holds**: layout reading from the graph's roots (A1) and the explicit mode (A3) fit anchor 17 better than copying files; the candidate command replaces two one-off scans and reuses the reader; the trials are properly separated from the build and carry planted failures, which the first adopter pass lacked; no shipped file changes.

**Not checked**: LHM's counts; whether `.m` files under LHM's `dev/` tests folder are test files; the checker's behavior on a real MATLAB collection; whether the MATLAB reader's digest ignores names.

## The Maintainer's words -- 2026-12-09

All in chat on 2026-12-09, verbatim, in order. Some were relayed by the coordinating Strategy session.

- Accepting the recommendation from the modflow_tools pass, and asking for this proposal: "Okay, I accept your recommendation to keep the Consumer local. I would like you to write a proposal to strengthen it, which we would implement now and then test in Cairn in v0.12 -- and again in another adopter's repo (maybe LHM). Also, the proposal should include the fixes needed to actually run there." Then, on where it sits on the board: "Make that part of Step 8".
- On what else the Consumer might remove: "Retiring old, unused measurements and scratch materials would be good for the Consumer. Leave the PLANNING.md alone, that's a high-interaction surface"
- On whether the Consumer should remove archived proposals and strategy notes: "These are meant to be lasting records"
- On what the Consumer is for: "The Consumer should never add or recommend adding. Its entire purpose is to find things that can be removed."
- On the proposal's direction after the removal-only limit:
> "I think you got ahead of me a bit on the Consumer proposal. I want the Consumer to look at tests skeptically, asking the question "should you be here, or are you just extra paperwork"? It should do that for rules, and it should remove files, both archived plans and untracked files that are no longer needed. Obviously it needs a bit of oversight too, but the risk of removing something that we have to add back in is far lower than the real pain of having built up too much stuff so that we cannot function properly. Agents are far too inclined to add, and not enough to subtract."
- On the test rule that asked each test which promise it checks: "So, I can envision a whole bunch of tests that "check the same promise" because tests aren't written as promise-checks. They are often conceptual, or thematic, right?" Then, to the coordinator's suggestion to judge by failures and themes: "I am willing to try that out, yes. Could you please refresh yourself about the promise graph testing that we have here, and make sure that this proposal really reflects what we are trying to do?"
- On the coordinator's recommendation to drop the checker's adopter mode and have the reviewer make checks 2 and 3 on an adopter: "I agree about dropping the adopter module"
- On the boundary, asked whether it should be dropped for tests and rules: "I think that the boundary should only exist for projects where the Consumer has been run before. Before that, we should have it invoked with a date, determined by the agent from the maintainer"
- On later passes for a project with no release tags taking up where the previous pass stopped: "Absent releases, I think that behavior is reasonable", and to the coordinator's reading: "Yes, that is what I meant"
- On where a pass's starting point is kept: "The Consumer's own outputs in dev/measurement does the dating, right?"
- On this layout: "When this is done, please re-organize the proposal. It doesn't need any more review right?" Then: "Sorry, no remove everything of the history except for the reviewer's comments and my responses. No need for everything else."

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, in chat, verbatim:

> "Once you are done, I accept the proposal as revised and rewritten."

Recorded by Claude Fable 5.2 (Strategy). The revision and re-organization were done at `df3ff0d63`, with two pointers corrected at `92a009bcb`; that text is what is accepted. The tier is the proposed one: the Decision does not change it.
