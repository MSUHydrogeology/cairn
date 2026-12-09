# Plan: Strengthen the Consumer

**Source proposal**: dev/proposals/archive/2026-12-09-claude-strengthen-the-consumer.md
**Status**: archived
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

Step 1 edits no file; steps 2 to 7 are one commit each, by exact replacement in `dev/modules/consumer.md`: each replacement names its old sentence below, and nothing else in the module is touched. Before each, declare the step (`intent.py stage`) and claim the file. Doctrine surface: the deliberation layer (`dev/`) only; none in `AGENTS.md`, `docs/methodology/` or any shipped template.

**Order with the test-coupling plan.** That plan's step 7 repoints the module's `python dev/tools/test_coupling.py` sentence to `test_graph.py coupling`. Whichever plan lands second re-reads the sentence at the tip and replaces from the current text. At the start (`4de0bf268`) the coupling plan has not touched the module.

**Kept byte-for-byte, in every step:** step 4's stop list ("Stop before touching a failing test, a file an open plan is changing, this module, the checker, `tests/security_manifest.py`, the security tier entry in `pyproject.toml`, or anything listed under Safeguards"), step 4's protected-surface paragraph ("Removal, combination, rename or move of any other test or rule covered by the protected-surface rule requires its existing Security Review ... remain off limits to the Consumer even after Security Review"), step 4's "A step that cuts nothing ..." line, the five numbered Safeguards items and the rest of Safeguards but the one sentence in step 6 below, and the optional rule trial.

1. **Map.** Write, in this step's commit message, a table of each proposal section (purpose and limits, 1 to 7) against the module step it lands in, so the reviewer can check that nothing is dropped and nothing is added. This step edits no file; if the table shows a proposal point with no home, stop and tell the Maintainer.
2. **Purpose, limits and the start (proposal purpose and 1).**
   - Add the purpose sentence after the module's opening paragraph: for every test, rule and development file in scope the Consumer asks "should you be here, or are you just extra paperwork?" and removes what cannot answer. Limits: it never adds or recommends adding (this does not restrict restoring a cut, stopping for the Maintainer under Safeguards or step 6, or reporting a problem found during the pass); never edits `dev/PLANNING.md`; never removes archived proposals or strategy notes; stays local to Cairn.
   - Step 1, boundary paragraph: add the first-pass date (the agent asks the Maintainer before the pass starts; the record keeps it; an item introduced on or before it is eligible, after it is kept as recent work; it also decides which files are old). The sentence "Keep an item introduced after the boundary, or when the boundary or history is uncertain" is extended to say "boundary or date". The paragraph's "feature, test or rule" wording already covers rule lines, so a rule line introduced after the date is kept.
   - Step 1, tagless later passes: the pass starts where the previous one stopped, from the starting commit and date in the project's Consumer record.
   - Step 1's "Record the first release tag of the older of the last two minor release lines" gets "for a project with release tags and a previous pass"; the "Output" line adds the date.
   - Step 3's sentence "A first pass, with no earlier boundary, lists every test function introduced before its boundary." becomes "... before its boundary, or on or before its date."
3. **Tests (proposal 2).** Exact replacements in steps 3, 4 and 6:
   - Step 3: "Record each class the test meets; a test that meets none, or whose sort is unclear, stays on the list unsorted." is replaced by the unclear-case rule (the independent reviewer keeps a test only by naming a failure that only it catches). "Read `python dev/tools/test_coupling.py` as one input; it is file-level and covers only private reach and missing promise lists, so read the test itself for the rest." is extended with the `coverage --current` guard rows, the theme question per test file and its `Guards:` list, and the sentence that where a project has few `Guards:` lists the reading carries the step and the record says so.
   - Step 4: after its opening sentence, add the three grounds (overlap with check 4 and a fault set agreed before the cut; paperwork, where the class is the evidence and check 4 does not apply; whole theme, one cut), that combining into a parametrized test stays allowed, the dated line with "restore if", the reviewer reading every cut, restores counted in the next window, and the afterwards check (`test_graph.py coverage BASE HEAD` shows no "new uncovered" row; the reviewer reads code without a promise). Step 4's "evidence (which names the sort class or the duplicate it relied on)" is kept.
   - Exclusions, stated in step 4 beside the stop list, not in place of it: tests the [protected-surface rule](../../rules/protected-surfaces.md) exempts (security-tier files, `native` marks, tests of high-risk surfaces, and tests named as guards by a release document, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` or a shipped file), refusal and hostile-state tests, files an open plan is changing, and failing tests. The paperwork ground never applies to an excluded test.
   - Step 6, check 4: "With one bounded fault set agreed before cuts, compare ..." gains "for each overlap cut".
4. **Rules and files (proposal 3 and 4).**
   - Step 5: add that every rule line in scope gets the question, a line staying if a reader would otherwise get something wrong and no other line tells them; on an adopter only lines that differ from `dev/.cairn/base/` are in scope and doubtful installed lines are reported to Cairn; the agent-observations removals are listed in the same rule-cuts proposal, so the Maintainer's Decision on that proposal covers them. The sentence "Name an entry that keeps recurring as a candidate for a rule; write no rule." is deleted whole; "Add no rule." stands.
   - Step 2, `T`: add one sentence, "Where the project has no release tag, `T` is the retirement commit: on a first pass the last commit on or before the date; the Commit 2 `blob/T/` form is used only if the project's own host serves a commit id in that form (GitHub does), checked on that host, and otherwise the pointer line's `git show` form alone stays."
   - Step 2, Commit 1 and Commit 2: Commit 1's "append one line" gains: links in surviving records the link check reads are repointed in the form the project uses, changing only the link target, by exact replacement, never visible text, a quoted Maintainer sentence or a Decision section's words; the commit body's `prose_diff.py` output must show link-target changes only. `link_check.py` stays the check.
   - Step 2, sub-bullets (heading and anchor kept): tracked measurement and scratch files, old and unused, removed with a pointer line and `git show` recovery. Untracked files no longer needed: the pass lists the main checkout's tree only and never lists or deletes in another worktree or another session's tree; excluded are anything a live file or tool names, Git's own folder, environments and caches tools rebuild, the pass's own evidence, harness and agent configuration folders (such as `.claude/` and `.codex/`), Cairn's local state under `dev/.cairn/` and `dev/intents.jsonl`, lock files, the interpreter binding, and any file that may hold credentials, keys or private data (judged by name and place; the pass does not open a file to build the list). The list shown to the Maintainer (name, size, date) says a deleted untracked file cannot be recovered; the yes applies only to the items named in that message. "Show the Maintainer no list." is edited to apply to plans.
5. **On an adopter (proposal 5).** A `###` subsection "On an adopter" in step 6, between "Run the checker for checks 2 and 3" and "### Progress", so no step number moves; its anchor is checked by `tests/check_cairn.py`. It says: the pass runs from Cairn's copy at a named Cairn commit and the reviewer reads the module with `git show <commit>:dev/modules/consumer.md`, not from a copy in the adopter's tree; the record stays in the project and only counts and findings come into Cairn; the checker runs only on Cairn; the reviewer makes checks 2 and 3 by direct comparison (collection lists for Python, test functions at both commits for other languages, and their own search for surviving references); the reviewer runs `coverage BASE HEAD`, confirms the start commit's security tests are still there, still marked and collected at the candidate, and confirms the configuration that marks, selects, skips or tiers tests (`guard_marker`, `skip_marker`, `skip_folder`, pytest `addopts` and deselect settings, the security tier entry) is unchanged, or each change is named in the record and treated as a cut. Non-Python guards: the record states that the project has none. The module's `<!-- promises: -->` line is extended to name the first-pass date, the removal question and the adopter section.
6. **Safeguards sentence (proposal 7).** Replace "Suggest simpler ways to uphold the anchors through the existing process, including eligible test consolidation." with "Suggest removals or consolidations that uphold the anchors through the existing process." Nothing else in Safeguards changes. The Decision at `a4141bf04` accepts this edit; `prose_diff.py` on the commit shows one sentence changed.
7. **Read-through and closeout.** Diff the final module against the step 1 map and against the list of old sentences above; confirm the kept-byte-for-byte passages are identical (`git diff` of those passages empty); run the gates under "Shown working"; write the closeout, with `Remaining:` lines for the two v0.12 trials (homes: the board's trial rows); set the status to `awaiting-code-review`.

## Scope check

Same as the proposal: no code, one file, the Safeguards sentence as the only protected-text change. Two readings for the reviewer: (a) new file and scratch rules go under step 2's heading, not a new numbered step, so every existing step number and anchor stays; (b) the trial design stays in the proposal and board, since the module describes a pass, not its trials. The board's v0.12 trial rows already exist (`f732aae3f`). Nothing is deferred except what the proposal itself places in v0.12.

## Shown working

No test shows a prose procedure works; the checks are gates plus a read-through, and the real test is the v0.12 trials with planted bad cuts. Stated plainly:

- `python dev/tools/claim_check.py dev/modules/consumer.md` and `python tests/check_cairn.py` (links and anchors), `python dev/tools/link_check.py`, `python dev/tools/board.py`.
- `dev/tools/prose_diff.py` output in each commit body, to show which rule lines changed; the Safeguards diff is exactly the one sentence.
- `python -m pytest tests/test_consumer.py` once at the end: the checker is unchanged, so this only confirms that the module edit broke nothing the checker reads.
- The step 1 map read against the final text.

Not run: any pass on a real repository, the checker on an adopter, any planted cut. Those are the v0.12 trials.

Signals the change is wrong: the stop list or the protected-surface paragraph of step 4 differs from the starting text; a paperwork cut becomes possible for a test the protected-surface rule exempts; an untracked-file exclusion is missing; a proposal point with no module line, or a module line with no proposal point; any word in Safeguards changed beyond the one sentence; a step number or anchor moved; any wording that tells an agent to add or to recommend adding.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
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

**[S1] The exclusion "security tests" is narrower than the rule it replaces, and the new paperwork ground has no fault check.** The module's step 4 today defers to the [protected-surface rule](../../rules/protected-surfaces.md), whose exempt list is wider than the `security` tier: tests of any high-risk surface (installer, lockfile and manifests, templates, the interpreter binding, the portable sweep), `native` marks, and tests that a release document, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` or a shipped file names as a guard. Plan step 3 lists only "security tests (still need their Security Review)". Under the paperwork ground, "a hash or exact bytes no code verifies" needs no check 4, and unclear cases now default to cut unless the reviewer names a failure. A test that pins a lockfile or install-manifest byte form, outside the `security` tier patterns, could leave as paperwork with no fault comparison and no Security Review. Satisfier: the exclusion bullet says "tests the protected-surface rule exempts (security-tier files, `native` marks, tests of high-risk surfaces and tests named as guards)" with the link, not "security tests"; and, as the Internal review's finding 3 also asks, the plan states that step 4's stop list and its protected-surface paragraph ("Removal, combination, rename or move ... requires its existing Security Review ... remain off limits to the Consumer even after Security Review") stay byte-for-byte. Add both to "Signals the change is wrong".

**[S2] Deleting untracked files: where, and what is never on the list.** (a) Step 1 runs the pass in a `git worktree`; a fresh worktree has no untracked files except the pass's own, so the untracked-file sub-bullet either does nothing or reaches into the main checkout. The plan should say which tree it lists (the main checkout) and that the pass never lists or deletes in another worktree or another session's tree. (b) In this checkout the ignored files include `.claude/` and `.codex/` (harness permission settings and agent memory), `dev/intents.jsonl` (the claim log), `dev/.cairn/*.lock` and the skill-copy receipt, and `dev/reflections/`. The proposal's exclusion is "anything a live file or tool names"; these are named mainly by `.gitignore`, so whether they are excluded depends on whether `.gitignore` counts as a live file. Deleting `.claude/` would change the agent's own security settings, which no Maintainer yes on a file list should do by accident, and deleting a lock or the intent log breaks coordination for other sessions. The interpreter binding is a high-risk surface; it now lives in Git administration, and `.gitignore` still names the older `dev/.cairn/local-env.json`. On an adopter such as LHM, untracked files may also hold private data or credentials. Satisfier: the sub-bullet names these exclusions outright: harness and agent configuration folders, Cairn's local state under `dev/.cairn/` and `dev/intents.jsonl`, lock files, the interpreter binding, and any file that may hold credentials, keys or private data (judged by name and place; the pass does not open a file to build the list). Say also that the list the Maintainer sees states that a deleted untracked file cannot be recovered, and that the yes applies to the items named in that message only.

**[S3] Repointing links inside surviving records edits lasting records.** Step 4 of the plan widens Commit 1 from "append one line" to repointing links "in surviving records the link check reads". Those records are archived proposals and strategy notes, which hold Maintainer Decisions and quoted words, and the proposal says they are lasting records. Satisfier: the step says the edit changes only a link target, by exact replacement, never the visible text, a quoted Maintainer sentence or a Decision section's words, and the commit body's `prose_diff.py` output shows only link-target changes.

**[S4] On an adopter, "still there and still marked" can be met while the security tests no longer run.** The Internal review of the proposal (its finding 5) named skip keys; the accepted text kept only "still there and still marked", and plan step 5 copies it. An adopter pass can leave each test and its marker in place and change `skip_marker` or `skip_folder` under `[tool.test_graph]`, the pytest `addopts` or deselect settings, or the project's security tier entry, so that the marked tests are no longer collected or run. Also, with the checker's adopter mode dropped, nothing compares the module the pass followed against Cairn's. Satisfier: step 5's section adds (i) the configuration that marks, selects, skips or tiers tests is unchanged between start and candidate, or each change is named in the record and is a cut under S1's rule, and the reviewer confirms the start commit's marked security tests are collected at the candidate; (ii) the reviewer reads the module from Cairn at the named commit (`git show <commit>:dev/modules/consumer.md`), not from a copy in the adopter's tree.

**[S5] "Never adds or recommends adding" needs its edges stated.** An agent rewarded for removal can read this limit as forbidding a restore, a report that check 1 found a promise without a passing guard, or a stop under Safeguard 4 (a committed credential). Satisfier: the limit sentence in step 2 of the plan adds that it does not restrict restoring a cut, stopping for the Maintainer under Safeguards or step 6, or reporting a problem found during the pass.

**[S6] The Safeguards sentence (no change asked).** The new sentence drops "simpler ways" and "eligible". Read alone it could suggest removing ineligible items, but it only permits suggesting, "through the existing process", and the five items, "Stop before touching a listed item" and the following change-authority sentences still bind. With S1 closed, the change does not weaken what the Consumer may do to a protected item. The exact text is the one the Maintainer accepted at `a4141bf04`; the step 7 gate that the five items and the rest of Safeguards stay byte-for-byte is the right check, and `prose_diff.py` on the step 6 commit should show one sentence changed.

**Not checked**: any run; whether `link_check.py` reads the archived proposals' Decision sections; which files an adopter keeps untracked; the coupling plan's text for the same passages.

## Response to the plan review and Security Review -- Claude Sonnet 5.5 (Implementation) -- 2026-12-09

All eleven findings are closed in the plan text above; none changes what the accepted proposal says.

- Review 1: the adopter section is a `###` under step 6 before Progress, and the promises line is updated. 2: whichever plan lands second replaces from the current text. 3: each replacement now names its old sentence, and the stop list and protected-surface paragraph stay byte-for-byte. 4: `T` means the retirement commit where there is no tag, with the host check for `blob/<commit>/`. 5: step 1's wording covers rules, and the observations removals ride in the rule-cuts proposal the Maintainer decides.
- Security S1: the exclusion is the protected-surface rule's list, not "security tests", and the paperwork ground never reaches an excluded test. S2: main checkout only, and the named exclusions plus the unrecoverable-deletion notice. S3: link repointing changes targets only. S4: configuration unchanged, collected at the candidate, module read from Cairn's commit. S5: the limit's edges are stated. S6: no change.

## Response to the code review -- Claude Sonnet 5.5 (Implementation) -- 2026-12-09

All four findings are closed at `959e387a5`, by exact replacement in the module. 1: the local-to-Cairn sentence now says the module itself is not shipped and a pass on another project follows "On an adopter". 2: step 2 defines `T` on a later tagless pass as the pass's starting commit. 3: `dev/reflections/` joins the untracked-file exclusions. 4: "scratch folder" is dropped, the bullet names `dev/measurement/` only, and the Consumer record is never a candidate. Rechecked: `claim_check` on the module is OK. The module is 3,747 words (`wc -w`). No changelog entry: the module is local and no adopter sees a change (`dev/rules/working-agreements.md` groups entries by what an adopter would notice). The board row's status is updated to built; the row is struck by the archive step.

## Implementation closeout -- Claude Sonnet 5.5 (Implementation) -- 2026-12-09

The module edits are in at `2cb3f90e4`, `562a67756`, `3b18c5bf8`, `717fb6bc`, `94bc1f55` (steps 2 to 6), after the plan revision at `8b4797aec`. Step 1's map is below, in place of a commit message, since no file changed in it. Checks run: `claim_check` on the module (OK); `link_check` (OK); `board.py` (OK); `tests/test_consumer.py` (20 passed); the stop list, the "cuts nothing" line and the five Safeguards items are identical to `4de0bf268`, and the Safeguards diff is the one sentence. `tests/check_cairn.py` reports 6 issues, all in `dev/proposals/2026-12-09-claude-rename-graph-package-to-test-graph.md` and other files this plan did not touch; none names the module. Not run: any pass, the checker on an adopter, any planted cut.

Map (proposal section, module home): purpose and limits, the opening paragraph; 1, step 1 and step 3's first-pass sentence; 2, steps 3, 4 and 6 check 4; 3, step 5; 4, step 2 bullets; 5, step 6 "On an adopter"; 6 (trials), not in the module, by design; 7, Safeguards sentence and the promises line.

Remaining: the Consumer trial on Cairn after the v0.11 tag. Home: the board's trial row (`dev/PLANNING.md`, "Consumer trial on Cairn").
Remaining: the Consumer trial on a second adopter. Home: the board's trial row ("Consumer trial on a second adopter").
Remaining: the coupling plan, if it lands after this one, re-reads step 3's `test_coupling.py` sentence before its exact replacement. Home: the plan's "Order with the test-coupling plan" paragraph.

## Code review -- Claude Sonnet 5.5 (Reviewer, medium tier) -- 2026-12-09

Reviewed commits: `2cb3f90e4` through `3021f56e5` on `0.11-dev`, read against the plan at `8b4797aec` and the accepted proposal.

**Conclusion**: the module matches the plan, and the stop list, protected-surface paragraph and Safeguards are intact. Two wording gaps (1 and 2) should be closed before the v0.12 trials; 3 and 4 are small.

What I checked: `git diff 4de0bf268 HEAD -- dev/modules/consumer.md` read in full (36 changed lines, all in the places the plan names); the stop-list sentence and "A step that cuts nothing" line occur once each and are identical to `4de0bf268`; the protected-surface paragraph is not in the diff; the Safeguards diff is the one sentence; no heading or anchor moved. I ran `claim_check.py dev/modules/consumer.md` (OK), `link_check.py` (OK), `board.py` (OK) and `tests/test_consumer.py` (20 passed). I ran no pass, no checker on an adopter and no planted cut, as the plan says.

1. **Purpose paragraph contradicts the adopter section.** The new opening paragraph says the Consumer "stays local to Cairn: nothing ships to adopters", while step 1, step 5 and "On an adopter" run a pass on another project. An agent maximizing removal can read the paragraph as limiting the pass to Cairn, or as forbidding edits to a shipped template that step 5 permits through a proposal. Satisfier: replace "It stays local to Cairn: nothing ships to adopters." by exact replacement with wording that says the module itself is not shipped and that a pass on another project follows "On an adopter" (the proposal's own sentence, if it separates the two, gives the words).

2. **Tagless later pass leaves `T` undefined.** Step 2 defines `T` for a project without a tag only "on a first pass" (the last commit on or before the date). Step 1 adds a tagless later pass, but step 2 says nothing for it, so the unit set, the `blob/T/` form and the `git show T:` pointer have no `T`. Satisfier: one sentence in step 2: on a later tagless pass `T` is the pass's starting commit (or the new date's last commit), whichever step 1 recorded.

3. **Untracked-file exclusions miss `dev/reflections/`.** `.gitignore` lines 11 and 12 ignore it, it is neither harness configuration nor `dev/.cairn/`, and a live tool may not name it. It is a file class the list might offer for deletion. Satisfier: add it to the exclusions in step 2, or say it is covered by "named by a live file or tool", with `.gitignore` counted as one.

4. **"Scratch folder" is undefined.** The tracked-files bullet removes "a tracked file under `dev/measurement/` or a scratch folder" when old and unused, but the module names no scratch folder, and the five tracked measurement files include `consumer.md`, the record itself. It survives only because the module links it. Satisfier: name `dev/measurement/` alone, or say what a scratch folder is, and state that the Consumer record is never a candidate.

**Foundations**

1. **What already exists?** The edit reuses the existing steps, anchors, checker pin and the graph's coverage reports; nothing is duplicated.
2. **Is the arc complete?** Every plan step 2 to 6 item has a module home (read against the plan's map); the promises line names the date, the question and the adopter section. Gaps are findings 1 and 2.
3. **Simpler?** One file, no code, no new test; no simpler set. The paperwork ground never reaching an excluded test is stated in step 4, which closes the Security Review's S1.

**Not checked**: any run of a pass; how `consumer.py check` reads the new text beyond the unchanged tests; `tests/check_cairn.py`, whose six issues the closeout places in files this plan did not touch (I did not rerun it); the coupling plan's replacement of the `test_coupling.py` sentence.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 12416 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| code revision | claude-fable-5-2 | frontier | 4 | 400708.8 | none | unknown |
| 7 | claude-sonnet-5-5 | medium | 8 | 172837.9 | none | unknown |
| code review | claude-fable-5-2 | frontier | 3 | 324710.8 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 11 | 266310.3 | none | unknown |
| plan revision and implementation | claude-fable-5-2 | frontier | 3 | 293548.6 | none | unknown |
| 6 | claude-sonnet-5-5 | medium | 4 | 80631.1 | none | unknown |
| 5 | claude-sonnet-5-5 | medium | 1 | 21135.6 | none | unknown |
| 4 | claude-sonnet-5-5 | medium | 2 | 51113.3 | none | unknown |
| 3 | claude-sonnet-5-5 | medium | 1 | 27212.3 | none | unknown |
| 2 | claude-sonnet-5-5 | medium | 2 | 50241.9 | none | unknown |
| 1 | claude-sonnet-5-5 | medium | 18 | 829169.8 | none | unknown |
| plan review | claude-fable-5-2 | frontier | 7 | 716983.2 | none | unknown |
| plan security review | claude-opus-5-5 | high | 6 | 257989.6 | none | unknown |
| plan review | claude-opus-5-5 | high | 8 | 524182 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 10 | 277213.8 | none | unknown |
| plan drafting | claude-fable-5-2 | frontier | 6 | 920986.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; Decision scribe | claude-fable-5-2 | frontier | 5 | 534399.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; revision on the Maintainer&#39;s direction | claude-fable-5-2 | frontier | 73 | 7718950.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; reorganize | claude-opus-5-5 | high | 9 | 861382.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; settle-open-choices | claude-opus-5-5 | high | 5 | 390919.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; maintainer-addition-6 | claude-opus-5-5 | high | 10 | 732740.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; maintainer-addition-5 | claude-opus-5-5 | high | 5 | 1742611.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; maintainer-addition-4 | claude-opus-5-5 | high | 9 | 751465 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; maintainer-addition-3 | claude-opus-5-5 | high | 12 | 1925218.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; maintainer-addition-2 | claude-opus-5-5 | high | 4 | 362824.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; maintainer-addition | claude-opus-5-5 | high | 8 | 591420.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; response | claude-opus-5-5 | high | 8 | 1151210.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; bring to Decision | claude-fable-5-2 | frontier | 3 | 191122.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; proposal | claude-opus-5-5 | high | 18 | 1067841.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; review response | claude-fable-5-2 | frontier | 2 | 225717.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; proposal review | claude-fable-5-2 | frontier | 5 | 522334.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; proposal review | claude-sonnet-5-5 | medium | 15 | 382636.3 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; proposal drafting | claude-fable-5-2 | frontier | 21 | 2392994.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-strengthen-the-consumer.md&#58; proposal drafting | claude-opus-5-5 | high | 23 | 1472411.2 | none | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
