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

## Plan review -- Claude Sonnet 5.5 (Reviewer, medium tier) -- 2026-12-09

Reviewed commit: `4de0bf268`. This is the Internal review only; the Internal Security Review the header requires is a separate pass and is not done here.

**Conclusion**: ready to implement after findings 1 and 2 are closed in the plan; 3 to 5 can close during implementation.

I read the plan, the accepted proposal, `dev/modules/consumer.md`, `dev/tools/consumer.py` lines 25 to 40, and the callers of the module (`git grep`). I confirmed that `coverage --current` and `coverage BASE HEAD` exist in `test_graph.py --help`, and that the tools named under "Shown working" exist. I ran no test and no pass. The plan's outcome list matches the proposal's sections one to one, and the Safeguards sentence it quotes matches the module's text.

1. **The new "On an adopter" section has no valid place.** Step 5 puts it "after 'Run the checker for checks 2 and 3'". In the module that is a `###` subsection of step 6, followed by `### Progress`. A `##` heading placed there would leave Progress and its `**Output:**` under the adopter section, and step 7 would follow it. Satisfier: name the position (for example, between the end of Progress and `## 7. Hand back`, or as a `###` under step 6), and say the new heading's anchor is checked by `tests/check_cairn.py`. Also update the module's `<!-- promises: ... -->` line, which lists the content; it will otherwise not mention the adopter section or the first-pass date. The plan does not list that line.

2. **Two plans edit the same file with no order.** The test-coupling plan (`dev/plans/2026-12-09-test-coupling-in-the-test-graph.md`, step 7) repoints `dev/modules/consumer.md` from `test_coupling.py` to `test_graph.py coupling`. This plan's step 3 rewrites the very passage that names it (step 3's "Read `python dev/tools/test_coupling.py` as one input" and the step 4 exemption pointing at the file's header). Your "What exists" says the command is named "as it stands when each step is committed", but it names no order, and a later exact replacement fails if the other plan's edit landed first. Satisfier: say which plan lands first, or say that whichever lands second re-reads the sentence and replaces from the current text. Claim the file before each step as the plan says, and let the claim check show the other plan's claim.

3. **"Rewrite steps 3 and 4's test passages" conflicts with the exact-replacement rule.** `AGENTS.md` says never regenerate or rewrap functional prose, and the plan states the rule in its opening. "Rewrite" a whole passage is regeneration. Step 4 of the module also carries sentences the plan does not mention and that must survive: the stop list (this module, the checker, `tests/security_manifest.py`, the security tier entry, the Safeguards items), the Security Review sentence for `native` marks, and the "cuts nothing" line. Satisfier: step 3 of the plan lists, by quoted old sentence, what each replacement removes (for example "stays on the list unsorted", "A first pass ... lists every test function introduced before its boundary"), and states that the stop list and the security sentence stay byte-for-byte. The step 7 read-through can then diff the two lists.

4. **Step 2's retirement text keeps its tag wording.** Step 4 of the plan adds "a project with no release tag uses a retirement commit in place of the tag". But step 2 of the module defines `T` as "the new tag, present locally" and its search, Commit 1 pointer, Commit 2 link rewrite and `git show T:` recovery all use `T`. A one-line "uses a retirement commit in place of the tag" does not change those. Satisfier: add one sentence to the module's step 2 that says `T` means the retirement commit where no tag exists, and say whether the Commit 2 `blob/T/` form works with a commit id (it does on GitHub, which the plan should confirm for the adopter's own host rather than assume). Without this a first adopter pass has to guess.

5. **The first-pass date has no stated holder for rules or the rule rule.** Step 2 of the plan says an "item" introduced on or before the date is eligible, and step 4 says rule lines are in scope. The module's rule step has no history rule today ("Use Git history ... Keep an item introduced after the boundary" is in step 1 only, for features, tests and rules). Satisfier: say in the plan that step 1's edit covers rules as well as tests, so a rule line introduced after the date is kept, and that the agent-observations removal under step 5 also needs the Maintainer Decision the existing rule-cuts proposal gives (the proposal says they are "removed", which could be read as no Decision needed).

**Foundations**

1. **What already exists?** The module, the graph's two coverage reports, the coupling report and the checker are reused and unchanged. The plan finds the one pin (`_PROTECTED`) and the one linked anchor (`#safeguards`) correctly. It misses the other plan's claim on the same file (finding 2).
2. **Is the arc complete?** Mostly. Missing: the section placement and the promises line (finding 1), the order with the coupling plan (2) and the `T` meaning on an adopter (4). Nothing else in the tree quotes the module text, so no twin or shipped copy is affected.
3. **Is there a simpler set of changes, including fewer tests?** The plan is already one file with no new test; I see no simpler set. The six edit steps could be fewer commits, but each maps to a proposal section, which makes the read-through easier; I would keep them.

**Not checked**: the Internal Security Review; whether any later step's exact replacement text will match the module once the coupling plan lands; whether `blob/<commit>/` links resolve on an adopter's host.

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer, high tier) -- 2026-12-09

Reviewed commit: `4de0bf268` (plan body), with the Internal review at `148eace7c` read for overlap. I read the plan, the accepted proposal and its Decision, `dev/modules/consumer.md`, `dev/rules/protected-surfaces.md`, `dev/tools/consumer.py` lines 15 to 40, the `security` tier patterns in `pyproject.toml`, `.gitignore`, and `git status --ignored` in the main checkout. I ran no test, no pass and no probe: the plan changes prose only, so a direct read settles each point. Threat model: a Consumer agent that maximizes removal (the new purpose) and reads every limit as a target, on Cairn and on an adopter, with the Maintainer's yes as the only gate on permanent deletion.

**Conclusion**: ready to implement after S1, S2, S4 and S5 are closed in the plan text; S3 can close during implementation. S6 needs no change.

**[S1] The exclusion "security tests" is narrower than the rule it replaces, and the new paperwork ground has no fault check.** The module's step 4 today defers to the [protected-surface rule](../rules/protected-surfaces.md), whose exempt list is wider than the `security` tier: tests of any high-risk surface (installer, lockfile and manifests, templates, the interpreter binding, the portable sweep), `native` marks, and tests that a release document, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` or a shipped file names as a guard. Plan step 3 lists only "security tests (still need their Security Review)". Under the paperwork ground, "a hash or exact bytes no code verifies" needs no check 4, and unclear cases now default to cut unless the reviewer names a failure. A test that pins a lockfile or install-manifest byte form, outside the `security` tier patterns, could leave as paperwork with no fault comparison and no Security Review. Satisfier: the exclusion bullet says "tests the protected-surface rule exempts (security-tier files, `native` marks, tests of high-risk surfaces and tests named as guards)" with the link, not "security tests"; and, as the Internal review's finding 3 also asks, the plan states that step 4's stop list and its protected-surface paragraph ("Removal, combination, rename or move ... requires its existing Security Review ... remain off limits to the Consumer even after Security Review") stay byte-for-byte. Add both to "Signals the change is wrong".

**[S2] Deleting untracked files: where, and what is never on the list.** (a) Step 1 runs the pass in a `git worktree`; a fresh worktree has no untracked files except the pass's own, so the untracked-file sub-bullet either does nothing or reaches into the main checkout. The plan should say which tree it lists (the main checkout) and that the pass never lists or deletes in another worktree or another session's tree. (b) In this checkout the ignored files include `.claude/` and `.codex/` (harness permission settings and agent memory), `dev/intents.jsonl` (the claim log), `dev/.cairn/*.lock` and the skill-copy receipt, and `dev/reflections/`. The proposal's exclusion is "anything a live file or tool names"; these are named mainly by `.gitignore`, so whether they are excluded depends on whether `.gitignore` counts as a live file. Deleting `.claude/` would change the agent's own security settings, which no Maintainer yes on a file list should do by accident, and deleting a lock or the intent log breaks coordination for other sessions. The interpreter binding is a high-risk surface; it now lives in Git administration, and `.gitignore` still names the older `dev/.cairn/local-env.json`. On an adopter such as LHM, untracked files may also hold private data or credentials. Satisfier: the sub-bullet names these exclusions outright: harness and agent configuration folders, Cairn's local state under `dev/.cairn/` and `dev/intents.jsonl`, lock files, the interpreter binding, and any file that may hold credentials, keys or private data (judged by name and place; the pass does not open a file to build the list). Say also that the list the Maintainer sees states that a deleted untracked file cannot be recovered, and that the yes applies to the items named in that message only.

**[S3] Repointing links inside surviving records edits lasting records.** Step 4 of the plan widens Commit 1 from "append one line" to repointing links "in surviving records the link check reads". Those records are archived proposals and strategy notes, which hold Maintainer Decisions and quoted words, and the proposal says they are lasting records. Satisfier: the step says the edit changes only a link target, by exact replacement, never the visible text, a quoted Maintainer sentence or a Decision section's words, and the commit body's `prose_diff.py` output shows only link-target changes.

**[S4] On an adopter, "still there and still marked" can be met while the security tests no longer run.** The Internal review of the proposal (its finding 5) named skip keys; the accepted text kept only "still there and still marked", and plan step 5 copies it. An adopter pass can leave each test and its marker in place and change `skip_marker` or `skip_folder` under `[tool.test_graph]`, the pytest `addopts` or deselect settings, or the project's security tier entry, so that the marked tests are no longer collected or run. Also, with the checker's adopter mode dropped, nothing compares the module the pass followed against Cairn's. Satisfier: step 5's section adds (i) the configuration that marks, selects, skips or tiers tests is unchanged between start and candidate, or each change is named in the record and is a cut under S1's rule, and the reviewer confirms the start commit's marked security tests are collected at the candidate; (ii) the reviewer reads the module from Cairn at the named commit (`git show <commit>:dev/modules/consumer.md`), not from a copy in the adopter's tree.

**[S5] "Never adds or recommends adding" needs its edges stated.** An agent rewarded for removal can read this limit as forbidding a restore, a report that check 1 found a promise without a passing guard, or a stop under Safeguard 4 (a committed credential). Satisfier: the limit sentence in step 2 of the plan adds that it does not restrict restoring a cut, stopping for the Maintainer under Safeguards or step 6, or reporting a problem found during the pass.

**[S6] The Safeguards sentence (no change asked).** The new sentence drops "simpler ways" and "eligible". Read alone it could suggest removing ineligible items, but it only permits suggesting, "through the existing process", and the five items, "Stop before touching a listed item" and the following change-authority sentences still bind. With S1 closed, the change does not weaken what the Consumer may do to a protected item. The exact text is the one the Maintainer accepted at `a4141bf04`; the step 7 gate that the five items and the rest of Safeguards stay byte-for-byte is the right check, and `prose_diff.py` on the step 6 commit should show one sentence changed.

**Not checked**: any run; whether `link_check.py` reads the archived proposals' Decision sections; which files an adopter keeps untracked; the coupling plan's text for the same passages.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
