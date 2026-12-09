# Strengthen the Consumer so it runs on an adopter's repository

**Author**: Claude Opus 5.5 (Strategy)
**Status**: awaiting-decision
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

The Consumer asks every eligible test, rule and file "should you be here, or are you just extra paperwork?" and removes what cannot answer, with light oversight. For tests it keeps a test for the failures only it would catch, judging each test file as a theme through the test graph's `Guards:` lists and existing read-only reports. This proposal makes it do that, and fixes the module text so it can run on an adopter's repository, where the independent reviewer makes checks 2 and 3 by direct comparison. Build it now in v0.11 step 8; test it in v0.12 on Cairn's own pass after the v0.11 tag and on a second adopter (LHM suggested). It stays local, never edits `dev/PLANNING.md`, never removes archived proposals or strategy notes, and never adds or recommends adding. It changes no code: it changes the module's test-cut grounds, check 4's scope and one Safeguards sentence, so it is heavy tier. The current statement at the end of this file is the proposal as it now stands.

## Context

The Maintainer, in chat on 2026-12-09, verbatim: "Okay, I accept your recommendation to keep the Consumer local. I would like you to write a proposal to strengthen it, which we would implement now and then test in Cairn in v0.12 -- and again in another adopter's repo (maybe LHM). Also, the proposal should include the fixes needed to actually run there." And then: "Make that part of Step 8".

The evidence is the [adopter pass on modflow_tools](../measurement/consumer.md#adopter-pass-on-modflow_tools) and the coordination note in the [archived offer proposal](archive/2026-12-07-claude-revisit-the-consumer-offer.md). In short: the checker (`dev/tools/consumer.py check`, which makes checks 2 and 3 by machine) refused the project, so those two checks were made by hand; plan retirement removed 99 of 145 plan units but needed hand-adapted links; the test step removed 1 of 2,923 eligible tests, and its text-overlap screen scored that one true duplicate at only 0.82; the rule step found one line, because most of an adopter's rule words are installed by Cairn and come back at upgrade; and no bad cut was planted, so the pass says little about whether the checks reject one.

I read the checker. It requires Cairn's module, checker and `tests/security_manifest.py` at the start commit, a `security` tier in `[tool.test_graph_roster]`, test files under `tests/` only, pytest collections only, and it searches for surviving references only in `dev/tools/`, `install/`, `templates/`, `tests/` and prose.

I also surveyed LHM read-only (its `master` at `6a25b1bc4`, on Cairn 0.10.1; counts only, as the project is private). Its tests are in a tests folder under its `dev/` (361 Python test files by name), with 318 MATLAB `.m` files there too (I did not check which are tests). Its local checkout has no Git tag (I did not query the remote). Its `[tool.test_graph]` table declares no security marker (`guard_marker = ""`). Its CHANGELOG has no link to an archived plan, and `dev/plans/archive` has 123 entries. So on LHM the checker would refuse for four reasons, and the module's boundary rule, which needs release tags, has nothing to read.

## Proposal

**A. The checker reads the project's own layout.** These fix finding 1 and the LHM gaps.

1. *Test files* are the ones the test graph already recognizes from the project's `[tool.test_graph]` roots and its language plugins, not files under `tests/` only. LHM's tests folder under `dev/` then counts.
2. *Collections* (the before-and-after lists of test IDs). Python keeps `pytest --collect-only`. The graph has no command that lists MATLAB or other non-Python cases without running them (the reviewer checked its commands; case names come back from execution), and adding one is out of scope. So for a non-Python language the list is static: the graph's language reader lists each test file's test functions as `path::name` at both commits. Check 3 for that language then compares functions, not parametrized cases, and the record says so. The independent reviewer confirms the static list against one real run on a sample of files before relying on it.
3. *An explicit adopter mode*, `--adopter --cairn-commit <full id>`. Cairn's three protected files are not required in the project, because the pass runs from Cairn's copy. That copy is checked by machine, not only named: the checker refuses unless its own `consumer.py` and the module page are byte-identical to those files at the named Cairn commit, read from Cairn's repository with `git_read`. A tree counts as Cairn's when any of the three protected files exists at the start commit; adopter mode refuses such a tree, so Cairn's own passes keep today's checks unchanged.
   In place of Cairn's files, adopter mode guards the project's own security tests: those carrying the graph's `guard_marker` (modflow_tools: `security`, 56 tests in the pass) or in a roster `security` tier, whichever the project declares. The guarded set is taken at the start commit. Each guarded test must still be collected, and still carry the marker, at the candidate, so stripping the marker and then removing the test is refused. The `guard_marker`, `skip_marker`, `skip_folder` and `skip_plugin` keys of `[tool.test_graph]` and any roster `security` entry must be unchanged. The marker is read from Python source only, so non-Python tests have no machine guard; the record says so, as it says LHM declares no guarded tests at all today.
4. *The reference search* (check 2) reads the package and code roots `[tool.test_graph]` declares, so a removed test named in `lhm/` or `modflow_tools/` source is caught. It also recognizes non-Python tests: its path and bare-name patterns use the graph plugins' test-file extensions and naming, not only `.py` paths and `test_`/`Test` names, so a removed MATLAB test named in source or a changelog is refused.

**B. A maintained candidate list** (finding 3). `consumer.py candidates --boundary <commit>` lists test functions at the boundary and the start using the graph's language readers (Python and MATLAB), applies the module's history rule (same path and name, or moved with the same body), groups exact duplicates by a body key that leaves out the function's name, comments and docstring, ranks near pairs by similarity of those same name-free bodies rather than by text overlap, and writes the list under ignored `dev/measurement/`. The reader's existing digest cannot serve as the key, because it includes the function name, so two copies under different names differ (the reviewer's probe); the name-free key is a new helper beside the reader's. For MATLAB the plan reuses the MATLAB reader's digest if it already leaves the name out, and otherwise adds the same helper. Sorting against the testing rule stays the agent's read. Cairn's v0.10.1 pass and the modflow_tools pass each wrote their own one-off scan; this replaces them with one command.
   Measured on the two known duplicates (a Python AST comparison I ran, with the name and docstring left out): the modflow_tools pair, at the parent of its cut, has identical bodies, so the key groups it. Cairn's v0.10.1 pair, at the parent of `017751453`, does not: one copy names a local variable that the other writes inline. So the exact key finds the first and only the near-pair ranking can find the second; both are needed.

**C. Procedure fixes in `dev/modules/consumer.md`** (findings 2 and 4, LHM's tags).

1. *Plan links.* Commit 2 rewrites each link to a removed plan in whatever form the project uses (relative, or `blob/<branch>/`) to the tag address on the project's own host. Commit 1 changes too: today it only appends a pointer line, and it will also repoint links in any surviving record the link check reads. The plan tests that change with `link_check.py` on a fixture.
2. *No tags.* When a project has no release tag, the Maintainer names a boundary commit and a retirement commit, and the recovery form is `git show <full commit>:<path>`.
3. *Rule step on an adopter.* Only project-owned lines are in scope: lines that differ from the installer's base copy under `dev/.cairn/base/`. Redundancy in Cairn-installed text is reported to Cairn as an issue naming what could be removed there, not cut locally. A project without an agent-observations file records "none".
4. *An "On an adopter" section*: run from Cairn's copy at a named Cairn commit, keep the record in the project, and bring only counts and findings into Cairn.
5. *Retire old, unused measurement and scratch files* (Maintainer addition, below), as a new part of step 2 beside plan retirement and with the same name search.
   - *Unit*: each file or folder directly under `dev/measurement/` or `dev/scratch/`, except each folder's README and `.gitignore`, the Consumer record, and the current pass's own evidence files.
   - *Unused*: no live file names it at the start commit, by the same `git grep` search plans get, which covers tool source, rules, READMEs and the board. A ledger a live tool writes or reads (for example `suite-runs.jsonl`, `agent-turnaround.jsonl`) is named by that tool and so stays.
   - *Old*: a tracked file last changed at or before the boundary tag; an ignored file last modified before the boundary tag's date.
   - *Tracked units* leave as plans do: a pointer line in each record that names them, with `git show <tag>:<path>` as the recovery form.
   - *Ignored units* have no copy in Git, so removing one is permanent. The pass lists them for the Maintainer (name, size, date) and deletes only those the Maintainer says yes to in chat; the rest stay. The record gives the counts listed, deleted and kept.
   Measured today: Cairn tracks 5 files in `dev/measurement/` (2 last changed before 2026-11-20) and keeps 45 ignored entries in `dev/scratch/`; 57 local files across the two folders were last modified before 2026-12-01. modflow_tools tracks 10 measurement files and has 27 entries in its scratch folder; LHM tracks 4 and has 6. I did not judge which of these are unused.
6. *Never in scope.* The Consumer does not edit `dev/PLANNING.md`; it reads the board only as one of the live files that keep a unit. Archived proposals and strategy notes are lasting records and are never retired.
7. *Removal only.* The Maintainer, 2026-12-09: "The Consumer should never add or recommend adding. Its entire purpose is to find things that can be removed." The module gains this limit in step 1, and two sentences that ask for more change:
   - Step 5, "Name an entry that keeps recurring as a candidate for a rule; write no rule.", is deleted (plan 2).
   - The Safeguards section's "Suggest simpler ways to uphold the anchors through the existing process, including eligible test consolidation." becomes "Suggest removals or consolidations that uphold the anchors through the existing process." Because it is in the Safeguards section, the Maintainer's acceptance of this proposal is the Decision that changes it, and it goes in plan 1, which has the Security Review.
   Kept, because each serves a removal: step 2's pointer lines, which keep a removed plan recoverable; combining tests in step 4, which reduces them; the optional rule trial, whose comparison decides whether a rule can go; and C3's report to Cairn, which names Cairn-installed text that could be removed, not text to add.

**D. Measurement in the two trials** (finding 5 and cost). Both trial passes also run C5, so its first use is measured: units listed, kept and removed, and any restore needed later. Each trial pass plants bad cuts on a throwaway branch: an unrecorded removal, which the checker must refuse; and a cut whose fault no kept test catches, which check 4 must refuse. The adopter trial also plants, where the project has guarded tests, the removal of one and the stripping of one's marker followed by its removal, both of which the checker must refuse. On Cairn those security cases are already refused by today's mode, so they test nothing new there and run only on the adopter. Cost is read with the Meter where it can read the sessions, otherwise from the harness as before, labelled so.

**The trials.** In v0.12 the post-v0.11-tag pass, which the release procedure puts on the next board, runs the strengthened Consumer on Cairn; a second pass runs on an adopter the Maintainer names (LHM suggested). Each adopter run needs its own approval of host, file count and time, as on modflow_tools. If both passes make checks 2 and 3 with the checker and none by hand, and every planted bad cut is refused, offering the Consumer becomes a fair question for a separate proposal; otherwise it stays local. Check 4, the fault comparison, stays an agent check by design and does not count as a hand-made check.

**Fit and cost.** Two plans. (1) The checker changes, A1 to A4, with the module's "Run the checker" text that describes them. They alter what a Consumer protected control accepts, so this plan has Security Review at the plan stage. (2) The candidate command and the module text, B and C. The command is a separate read-only subcommand that shares no path with `check` and changes nothing it accepts; C edits steps 2 and 5 and adds the adopter section, and touches neither the Safeguards section nor the step 6 checks. So plan 2 takes the lighter lane, internal plan review only; if its review finds it reaching the checks or the Safeguards, it gains the Security Review too. C7's step 5 deletion goes in plan 2; its Safeguards sentence goes in plan 1. D belongs to the trial passes. The checker gains one mode and one command, and the module one section; both reuse the graph's configuration reader, plugins and readers rather than copying them. The risk is a looser path in a safety check; the explicit mode, the byte check of the running copy, its refusal on Cairn's tree and tests of each refusal bound it. Board rows: the v0.11 step 8 row for the build exists (`6753135bc`); the coordinator adds the two v0.12 trial rows at the Decision.

## Rationale

The Maintainer wants the Consumer strong enough to judge again on evidence. The modflow_tools pass showed that the parts that failed were layout assumptions and a weak screen, not the four checks themselves. Fixing those makes the next two passes measure the Consumer instead of measuring hand work around it.

## Alternatives considered

- **Do nothing.** The next adopter pass would repeat the hand checks, and LHM would fail on more counts.
- **Offer plan retirement alone**, the smaller option in the record. It fixes the part that already worked and leaves the test step's weakness.
- **Copy Cairn's files into the adopter.** Rejected in the coordination note: a stand-in manifest guards nothing of the project's own.
- **Read every eligible test by hand.** The record judged that far costlier; a body key finds exact duplicates for little cost.

## Documentation / doctrine surface

`dev/modules/consumer.md` and the checker's docstring change (deliberation layer, `dev/`). The trial results go in `dev/measurement/consumer.md` later. No shipped file, template or `docs/methodology/` file changes, and the Safeguards section is unchanged.

## Evidence / verification plan

Measured: the modflow_tools numbers above are from Cairn's record and the project's record on its `consumer-020` branch; the LHM numbers are my counts today with `git ls-files`, `git tag` and `grep` at `6a25b1bc4`. The checker's limits are from reading `dev/tools/consumer.py` at `e16df4eaa`; I did not run it. The two duplicate-pair results in B are from a short Python AST comparison I ran on 2026-12-09 at the parents of the two cuts; it was not the proposed command.

The plans add checker tests where a bug would mislead: adopter mode refuses removal of a guard-marked test, and refuses a marker stripped and then the test removed; it refuses a changed `guard_marker` or skip key; it refuses when its running copy differs from the named Cairn commit; it refuses a tree holding any one of Cairn's three protected files; a removed MATLAB test named in a source file is refused; a layout with tests under `dev/` and a static MATLAB list is accepted; Cairn's own mode refuses as today. The candidate command is tested on a pair that differs only in name, comments and docstring, which it must group, and on one same-shape pair with different inputs, which it must not. The trials' planted bad cuts are the end-to-end check. No scientific result is touched.

Not run: the checker, any listing on LHM, any test. Not checked: whether the MATLAB reader's digest leaves the name out, and which `.m` files in LHM are tests.

## Signals the change is wrong

- A trial still needs a hand-made check 2 or 3.
- A planted bad cut passes.
- The body key groups tests that check different inputs, or misses a duplicate the reviewer finds.
- Adopter mode is ever reached on Cairn's own pass.
- A retired measurement or scratch file is needed again within the next release window, or an ignored file is deleted without the Maintainer's yes.

## Decisions the Maintainer must make

1. Accept the proposal at heavy tier. The adopter for the second trial is decided at its run approval in v0.12, not now.

## Scope delta

**Scope delta**: degraded
- Non-Python collections were to come from the graph's own case collection; they are now static function lists, because no list-only graph command exists. **disposition**: accept (the record names the coarser comparison; a graph list command is a separate proposal if a trial shows the need).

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

## Response -- Claude Opus 5.5 (Strategy) -- 2026-12-09

All seven findings and the tier note are accepted and folded into the body above; the header and summary are rewritten. Nothing is declined.

- **Tier note and 6a.** The summary and "Fit and cost" now say the Safeguards section is unchanged and the checker, a protected control, changes.
- **1.** Accepted. B now names a new name-free body key beside the reader's digest, and the test pair differs only in name, comments and docstring. I ran the lookup asked for, as a short AST comparison with the name and docstring left out: the modflow_tools duplicate has identical bodies and would be grouped; Cairn's v0.10.1 duplicate (parent of `017751453`) would not, because one copy names a local variable the other writes inline. So the exact key alone misses a real duplicate, and the near-pair ranking stays in B for that case. Whether the MATLAB reader's digest leaves the name out is left to the plan, with a new helper if it does not.
- **2.** Accepted the reviewer's first option: non-Python lists are static `path::name` function lists from the graph's readers, confirmed by the reviewer against one real run on a sample; check 3 for those languages compares functions, and the record says so. A graph list-only command is out of scope (Scope delta).
- **3.** Accepted. A4 now makes the path and bare-name patterns use the graph plugins' extensions and naming, with a test that a removed `.m` test named in source is refused.
- **4.** Accepted. Adopter mode takes `--cairn-commit` and refuses unless its running `consumer.py` and module page equal that commit's blobs; a tree is Cairn's when any of the three protected files exists at the start; both have tests, including a tree with only one of the files.
- **5.** Accepted. The guarded set is taken at the start, each must be collected and marked at the candidate, the marker and three skip keys must be unchanged, D plants "strip the marker, then remove", and the record states that non-Python tests have no machine guard.
- **6b.** Accepted: C1 says it changes step 2's Commit 1 and is tested with `link_check.py` on a fixture. **6c.** Plan 2 takes the lighter lane: the candidate command is a separate read-only subcommand and C stays outside Safeguards and the step 6 checks, and the module's "Run the checker" text moves to plan 1 with the checker changes it describes. If plan 2's review finds it reaching either, it gains the Security Review.
- **7.** Accepted. The security planted cuts run only on the adopter; check 4 stays an agent check by design; the step 8 row exists at `6753135bc`, and the coordinator adds the two v0.12 rows at the Decision.

Status: `awaiting-decision`. The one decision for the Maintainer is acceptance at heavy tier.

## Maintainer addition -- 2026-12-09

The Maintainer, in chat, verbatim, relayed by the coordinating Strategy session: "Retiring old, unused measurements and scratch materials would be good for the Consumer. Leave the PLANNING.md alone, that's a high-interaction surface". Earlier in the same exchange, on the coordinator's suggestion that the Consumer take on removing archived proposals and strategy notes: "These are meant to be lasting records".

Folded in, by the author (Claude Opus 5.5, Strategy):
- **C5** adds retirement of old, unused files under `dev/measurement/` and `dev/scratch/`, using plan retirement's name search. Ignored files have no Git copy, so each deletion needs the Maintainer's yes to a named list; tracked files keep a `git show` recovery form.
- **C6** states that the Consumer never edits `dev/PLANNING.md` and never retires archived proposals or strategy notes.
- The Decision summary names both, and D measures C5 in both trials. C5 and C6 are module text, so they go in plan 2.
- **Scope delta**: preserved; this adds scope and drops none.

Not taken in: the coordinator's other suggestions from `dev/release/RELEASE_PROCESS.md`, on which the Maintainer has not ruled. Status stays `awaiting-decision`; the one decision is still acceptance at heavy tier.

## Maintainer addition (further) -- 2026-12-09

The Maintainer, in chat, verbatim, relayed by the coordinating Strategy session: "The Consumer should never add or recommend adding. Its entire purpose is to find things that can be removed."

Folded in, by the author (Claude Opus 5.5, Strategy):
- **C7** states the limit beside C6. I searched `dev/modules/consumer.md` and this proposal for anything that has the Consumer add or recommend an addition. Two module sentences did: step 5's recurring-entry sentence, which plan 2 deletes, and the Safeguards sentence "Suggest simpler ways...", which plan 1 narrows to removals and consolidations. The items kept, and why, are listed in C7. In this proposal, the new tool and checker modes are development work done for the Consumer, not output of a pass, and C3 now reads as a removal report.
- The Decision summary names the limit. **Scope delta**: preserved.
- **The step 6 suggestion is withdrawn by the coordinator**: the coordinating Strategy session withdraws its suggestion that the Consumer take on the step 6 read from `dev/release/RELEASE_PROCESS.md`, because that read checks removals and is not a search for things to remove.

Status stays `awaiting-decision`; the one decision is still acceptance at heavy tier, which now also changes one Safeguards sentence.

## Maintainer addition (third) -- 2026-12-09

The Maintainer, in chat, verbatim, relayed by the coordinating Strategy session:

> "I think you got ahead of me a bit on the Consumer proposal. I want the Consumer to look at tests skeptically, asking the question "should you be here, or are you just extra paperwork"? It should do that for rules, and it should remove files, both archived plans and untracked files that are no longer needed. Obviously it needs a bit of oversight too, but the risk of removing something that we have to add back in is far lower than the real pain of having built up too much stuff so that we cannot function properly. Agents are far too inclined to add, and not enough to subtract."

What I take from it, by the author (Claude Opus 5.5, Strategy). The earlier text was mostly about making the Consumer run on another layout. The Maintainer's point is what the Consumer does once it runs: it should doubt each item and remove what cannot justify itself, with oversight but without the caution that let it cut 1 of 2,923 eligible tests on modflow_tools.

The fact that matters most is finding 3 of the [adopter pass](../measurement/consumer.md#adopter-pass-on-modflow_tools): "No test in a sorted class was cut, because no kept test was shown to catch the same fault." Check 4 asks that a kept test catch the same fault as the removed one. That fits a duplicate. It cannot fit a test that is paperwork, such as one that pins wording nothing promises, because there is no fault worth catching and so no kept test to show. As written, the module cannot remove the very tests the Maintainer means. The consolidated statement below gives such tests their own removal ground.

The earlier body, the Response and the two earlier additions stay above as history. **Scope delta**: preserved; nothing is dropped, and the test-cut grounds and file scope widen. Where they differ from what follows, the consolidated statement governs.

## Consolidated statement (superseded by the current statement at the end) -- 2026-12-09

**Purpose.** For every test, rule and development file in scope, the Consumer asks: "should you be here, or are you just extra paperwork?" What cannot answer is removed, with oversight from an independent reviewer and, where removal is permanent or touches rules, from the Maintainer. Re-adding a wrongly removed item is cheaper than carrying too much, so the restore line on each cut, not a reluctance to cut, is the safety net. The Consumer never adds anything and never recommends adding anything. It never edits `dev/PLANNING.md`, a high-interaction surface, and never removes archived proposals or strategy notes, which are lasting records. It stays local to Cairn: nothing ships to adopters.

**1. Tests.** A test introduced at or before the boundary tag is eligible, as now. Security tests (marked, or in a security tier) still need their Security Review, refusal and hostile-state tests stay exempt, and files an open plan is changing and failing tests stay out. Each eligible test stays only if it checks a stated promise, under [the testing rule](../rules/testing.md#where-promises-live), that no kept test also checks. Otherwise it is cut on one of two grounds:

- *Duplicate.* A kept test checks the same promise. Check 4, the fault comparison, applies as today.
- *Paperwork.* The test checks no stated promise and meets one of the testing rule's classes: it pins wording, a count or an order that nothing promises; it pins a hash or exact bytes that no code verifies; it follows a past bug's path; or it asserts a private function's output. Check 4 does not apply, because no fault needs catching. The evidence is the class and the promise the test does not check, and close-out check 1 (every public promise keeps a passing public check) still holds.

A test whose class or promise is unclear goes to the independent reviewer, who keeps it only if they can name the promise it checks; it is no longer kept automatically. Every cut has its dated record line with a "restore if" condition, the reviewer reads every cut before closeout, and the next window's restores are counted as the measure of what over-cutting cost.

A maintained command, `consumer.py candidates --boundary <commit>`, lists the eligible tests with the graph's language readers (Python and MATLAB). It groups exact duplicates by a body key that leaves out the name, comments and docstring, and ranks near pairs by the similarity of those same bodies. Sorting into classes stays the agent's read. On the two known duplicates, that key groups the modflow_tools pair and misses Cairn's v0.10.1 pair (one copy names a local variable the other writes inline), so both the key and the ranking are kept.

**2. Rules.** Every rule line in scope gets the same question, not only repeated lines: a line stays if a reader would otherwise get something wrong and no other line tells them. Cuts still go through a rule-cuts proposal the Maintainer decides, which is the oversight. On an adopter only project-owned lines are in scope, meaning lines that differ from the installer's base copy under `dev/.cairn/base/`. Cairn-installed lines the pass doubts are reported to Cairn as candidates for removal there. Entries in the agent-observations file that a rule, plan or issue has taken up, or that have no new date since the last pass, are removed. The module's sentence "Name an entry that keeps recurring as a candidate for a rule" is deleted.

**3. Files.**

- *Archived plans* that no live file names are removed at the tag, as now. Links to them are repointed in whatever form the project uses, on its own host, and also in surviving records the link check reads. A project with no release tag uses a boundary commit and a retirement commit the Maintainer names, with `git show <commit>:<path>` as the recovery form.
- *Tracked measurement and scratch files* that are old (last changed at or before the boundary) and unused (no live file or tool names them) are removed the same way, with a pointer line and `git show` recovery.
- *Untracked files that are no longer needed*, ignored ones included, anywhere in the working tree. This excludes files a live file or tool names (ledgers, logs, settings), Git's own folder, environments and caches that tools rebuild, and the pass's own evidence. These have no copy in Git, so the pass shows the Maintainer a list (name, size, date) and deletes what the Maintainer says yes to. That one list is the oversight for permanent removals.

**4. Running on an adopter.** These are the fixes the modflow_tools pass showed it needs, and that LHM would need too.

- The checker finds test files through the test graph's own configuration and language plugins, not only under `tests/`.
- Python test lists come from `pytest --collect-only`. Other languages use static `path::name` function lists from the graph's readers, which the reviewer confirms against one real run on a sample.
- The checker gains an explicit adopter mode, `--adopter --cairn-commit <id>`. It refuses unless its own code and the module page match that Cairn commit byte for byte. It refuses on Cairn's own tree.
- In adopter mode the checker guards the project's security tests, taken at the start commit. Each must still be collected and still marked at the end, and the marker and skip settings must not change.
- The reference search covers the project's own code folders and recognizes test names in every language the graph reads.
- A module section explains how to run from Cairn's copy, keep the record in the project and bring only counts and findings into Cairn.

**5. Trials in v0.12.** Cairn's own pass after the v0.11 tag, then a pass on an adopter the Maintainer names (LHM suggested), each with its own run approval. Each pass plants bad cuts on a throwaway branch that the checks must refuse: an unrecorded removal, and a duplicate cut whose fault no kept test catches. On the adopter it also plants removal of a guarded test, and stripping a test's marker before removing it. Each record gives cuts by ground (duplicate, paperwork, files, rules), the reviewer's keeps, cost (from the Meter where it can read the sessions) and, one window later, restores. Checks 2 and 3 are made by the checker on both passes; check 4 stays an agent check by design.

**6. Plans and tier.** Heavy.

- *Plan 1* has Security Review at the plan stage, because it changes what the Consumer's protected controls accept: the checker (section 4), the test-cut grounds and check 4's scope (section 1), and the Safeguards sentence "Suggest simpler ways to uphold the anchors..." The plan rewrites that sentence as "Suggest removals or consolidations that uphold the anchors through the existing process." Accepting this proposal is the Maintainer Decision that sentence needs.
- *Plan 2* has internal review: the candidate command and the module text for rules (section 2), files (section 3) and the adopter section.
- The board's v0.11 step 8 row exists; the coordinator adds the two v0.12 trial rows at the Decision.

**What would show it wrong.** Many restores in the next window; a planted bad cut that passes; a public promise left without a passing check after a paperwork cut; a deleted untracked file that was needed and that the Maintainer was not shown; or a trial that still needs a hand-made check 2 or 3.

**Decision asked of the Maintainer.** Accept this consolidated statement at heavy tier.

## Maintainer addition (fourth) -- 2026-12-09

The Maintainer, in chat, verbatim, relayed by the coordinating Strategy session: "So, I can envision a whole bunch of tests that "check the same promise" because tests aren't written as promise-checks. They are often conceptual, or thematic, right?" The coordinator answered that the rule should rest on failures, not on a promise per test: keep a test for the failures only it would catch, and judge a theme as a group. The Maintainer: "I am willing to try that out, yes. Could you please refresh yourself about the promise graph testing that we have here, and make sure that this proposal really reflects what we are trying to do?"

What I read, by the author (Claude Opus 5.5, Strategy): [the testing rule](../rules/testing.md) and [the test-graph module page](../modules/test-graph.md) at `5c49bbc56`, and the guard comparison in `dev/tools/_test_graph/core/coverage.py`. What they say, and what it changes:

- **Testing here is for less work, not more.** The rule opens with the Maintainer's words that the goal is "less work on testing (or its machinery) and more work on the actual code itself". The consolidated statement's per-test promise question and its new `candidates` command both pull the other way. The current statement drops the command.
- **The graph's unit is the test file, which is a theme.** Each test file declares in its `Guards:` list the promise owners it protects, and runs and turns green as a file. So the graph already records what each theme is there for, and which owners several themes guard. The test step now judges a file as a group first.
- **The rule already lists the paperwork classes** under "Where promises live": a hash or exact bytes no code verifies, a past bug's path, a private function's output, wording, a count or an order nothing promises. Its reason fits the failure framing: such a test "fails on every edit" and "cannot say what broke". It catches change, not failure.
- **Two read-only reports already exist and start no tests.** `test_coupling.py` lists private reach, and the rule calls it "a review prompt, not a deletion list". `test_graph.py coverage --current` lists guard coverage per owner.
- **A guard check already exists for afterwards.** From reading `coverage.py`, not by running it, `coverage BASE HEAD` reports a `new uncovered` row, and exits 1, for a declaration that had an explicit guard at the base and has none at the head. So it catches an owner whose last explicit guard a cut removed. It does not see owners guarded only by a broader folder or file guard. *Corrected below: this reading was wrong; see "Correction -- coverage BASE HEAD".*

The coordinator's counts, checked by me with both reports at `5c49bbc56`, no tests started:
- `test_coupling.py`: 154 Python test files, 56 with private reach (608 reaches in all), and 1 without a promise list.
- `coverage --current`: 1,404 guard-coverage rows (732 broader-folder, 414 broader-file, 225 no-guard, 18 explicit, and 15 that combine a broader guard with an import), plus 79 missing-file-promise, 38 missing-symbol-promise and 23 private-symbol-promise rows.

On the adopters, a search for a `Guards:` header today found it in 283 of modflow_tools' 283 Python test files, in 62 of LHM's 361, and in none of LHM's MATLAB files. So on LHM the graph says little about what each theme guards, and the test step there rests mostly on reading. I did not run either report on an adopter.

**Scope delta**: degraded for one unit. The `consumer.py candidates` command is withdrawn. **disposition**: accept. The guard data and the two existing reports narrow the comparison to tests that guard the same owners. The measured duplicates showed an exact body key finds only one of the two known pairs anyway.

## Correction -- coverage BASE HEAD -- 2026-12-09

The coordinator corrected my reading of `dev/tools/_test_graph/core/coverage.py`, and I checked it against the code at `5c49bbc56`.
- `_index_guards` turns a folder guard into an edge on each file under it, and a file guard into an edge on the file.
- `_explicit` (line 176) returns a declaration's own edges together with its whole file's edges.
- `_guard_class` labels explicit-guard, broader-file-guard and broader-folder-guard all from a nonempty `_explicit` result.

So the `uncovered` test in `report` counts a declared guard of any of those forms. It reports a declaration that had any declared test guard at the base and has none at the head. Its real limit is different from what I wrote. It tracks only declarations that carry a promise: a `Promises:` list, a module contract, or a Markdown `promises:` comment. An import-only link does not count as a guard. Code with no promise is not tracked at all. The current statement below is corrected to match. I still have not run it on a real cut.

## The proposal as it now stands -- current -- 2026-12-09

**Purpose.** For every test, rule and development file in scope, the Consumer asks: "should you be here, or are you just extra paperwork?" What cannot answer is removed, with oversight from an independent reviewer and, where removal is permanent or touches rules, from the Maintainer. Re-adding a wrongly removed item is cheaper than carrying too much, so the safety net is the restore line on each cut, not reluctance to cut. The Consumer never adds anything and never recommends adding anything. It never edits `dev/PLANNING.md` and never removes archived proposals or strategy notes. It stays local to Cairn: nothing ships to adopters.

**0. What is old enough to judge: the boundary, or a first-pass date.** The Maintainer, in chat, 2026-12-09, verbatim: "I think that the boundary should only exist for projects where the Consumer has been run before. Before that, we should have it invoked with a date, determined by the agent from the maintainer". That answered the coordinator's question about the boundary, which on modflow_tools left 1,385 of 4,308 tests out of reach (newer than the boundary, or with history the pass could not trace).

- *First pass on a project.* The agent asks the Maintainer for a date before the pass starts, and the record keeps it. A test or rule line introduced on or before that date is eligible. One introduced after it is kept as recent work. The date takes the place of the tag-derived boundary in step 1 and in sections 1 to 3. A project needs no release tag for this.
- *Later passes.* A project with release tags, such as Cairn or modflow_tools, keeps the tag boundary as the module has it: items introduced after the previous pass's recorded boundary, or its date, and up to this pass's boundary. A project with no release tags, such as LHM, takes up where the previous pass stopped, so each pass can question everything the last one could not reach (settled choice 2 below).
- *What this means for each project:*
  - **Cairn** has had recorded passes (v0.9.1, v0.10.1), so its pass after the v0.11 tag keeps the boundary. By the module's rule that is `v0.10.0` (tagged 2026-12-05), covering tests introduced after `v0.9.0`, the previous pass's boundary, and up to `v0.10.0`.
  - **modflow_tools** has had one pass, with boundary `v0.1.0`. Its pass branch is now in the history of the project's `0.3-dev` checkout, which I checked today. So it has "been run before" and keeps the boundary from now on. The 1,385 tests that pass left out stay out until a later boundary reaches them; the date rule does not reopen them.
  - **LHM** has never had a pass and its local checkout has no tag, so its first pass, the v0.12 adopter trial if the Maintainer picks LHM, starts with a date the Maintainer gives.

*Choices the Maintainer's words left open, now settled.*
1. **The date also decides which files count as old on a first pass.** That covers the plan-retirement tag `T` (on a project without tags, the retirement commit is the last commit on or before the date) and "old" for measurement, scratch and untracked files. Settled by the coordinating Strategy session, which told the Maintainer it would settle this unless the Maintainer objected.
2. **On a project with no release tags, a later pass takes up where the previous pass stopped.** The coordinator put to the Maintainer: "On a project with no release tags, such as LHM, a later pass takes up where the previous pass stopped. Each pass can then question everything the last one could not reach. Projects that do have releases, such as Cairn and modflow_tools, keep the tag boundary as the module has it." The Maintainer, in chat, 2026-12-09, verbatim: "Absent releases, I think that behavior is reasonable", and to the coordinator's reading: "Yes, that is what I meant". The plan writes what "where the previous pass stopped" is recorded as (the previous pass's date or starting commit), so the next pass can read it from the record.
3. **modflow_tools gets no special date-based pass.** It waits for its boundary to move. Settled by the coordinator, as in 1.
4. **A test whose history cannot be traced is still kept**, as the module says now. Settled by the coordinator, as in 1.

**1. Tests: keep a test for the failures only it would catch.** A failure means something a caller, a user or a downstream result relies on going wrong. Tests are written as themes, not as one check per promise, so the judgment works the way the test graph does.

- *Judge the theme first.* The graph's unit is the test file. Its `Guards:` list names the promise owners it protects. For each file, ask what failures it would catch that no kept file would. Then ask the same of each test inside it.
- *Eligible.* Tests introduced on or before the first-pass date, or within the boundary on later passes (section 0). Excluded:
  - security tests, which still need their Security Review;
  - refusal and hostile-state tests, which stay exempt;
  - files an open plan is changing, and failing tests, which stay out.
- *Three grounds for a cut:*
  - **Overlap.** Kept tests catch the same failures, within the file or in another file guarding the same owners. Check 4 applies as today: a fault set is agreed before the cut, and the kept tests must catch each fault.
  - **Paperwork.** The test catches no failure that matters. It fails on a correct rewrite rather than on a wrong result, because it is one of the testing rule's classes: a hash or exact bytes no code verifies; a past bug's path; a private function's output; or wording, a count or an order nothing promises. There is no failure to compare, so check 4 does not apply. The evidence is the class.
  - **Whole theme.** When every test in a file is overlap or paperwork, the file goes as one cut, and its `Guards:` entries go with it.

  Combining tests into one parametrized test stays allowed.
- *Unclear cases.* A test whose worth is unclear goes to the independent reviewer, who keeps it only by naming a failure that only it catches.
- *Inputs, all existing and read-only:*
  - `coverage --current`'s guard-coverage rows: which files guard which owners. Owners guarded by several files are where overlap is likely.
  - `test_coupling.py`: private reach, which prompts the private-output question.
  - Reading the tests.

  No new Consumer command is added. Where a project has few `Guards:` lists, as LHM today, the reading carries the step, and the record says so.
- *Afterwards.* `coverage BASE HEAD`, which the rule already asks for at handoff, must show no `new uncovered` row. That row flags a declaration carrying a promise that had a declared test guard (on the symbol, its file or its folder) before the cut and has none after. That is the machine part of closeout check 1 (every public promise keeps a passing public check). The reviewer reads the rest, chiefly code that carries no promise, which the comparison does not track.
- *Record.* Every cut has its dated line with a "restore if" condition. The reviewer reads every cut before closeout. Restores in the next window are counted as the measure of what over-cutting cost.

**2. Rules.** Every rule line in scope gets the same question, not only repeated lines. A line stays if a reader would otherwise get something wrong and no other line tells them.
- Cuts still go through a rule-cuts proposal the Maintainer decides, which is the oversight.
- On an adopter, only project-owned lines are in scope: lines that differ from the installer's base copy under `dev/.cairn/base/`. Cairn-installed lines the pass doubts are reported to Cairn as candidates for removal there.
- Agent-observations entries that a rule, plan or issue has taken up, or that have no new date since the last pass, are removed.
- The module's sentence "Name an entry that keeps recurring as a candidate for a rule" is deleted.

**3. Files.**
- *Archived plans* that no live file names are removed at the tag, as now.
  - Links to them are repointed in whatever form the project uses, on its own host, including in surviving records the link check reads.
  - A project with no release tag uses a retirement commit in place of the tag, with `git show <commit>:<path>` to recover a file. On a first pass it is the last commit on or before the first-pass date (settled choice 1, section 0).
- *Tracked measurement and scratch files* that are old (last changed at or before the boundary, or on a first pass the first-pass date) and unused (no live file or tool names them) are removed the same way, with a pointer line and `git show` recovery.
- *Untracked files that are no longer needed*, ignored ones included, anywhere in the working tree.
  - Excluded: files a live file or tool names, Git's own folder, environments and caches that tools rebuild, and the pass's own evidence.
  - These have no copy in Git, so the pass shows the Maintainer a list (name, size, date) and deletes only what the Maintainer says yes to.

**4. Running on an adopter: module text only, no checker change.** The coordinator recommended to the Maintainer: "drop the adopter mode. On an adopter, the independent reviewer makes those two checks by direct comparison, as on modflow_tools, and uses the graph's comparison where guards are explicit. The module's text fixes for adopters stay: link forms, projects without tags, and which rule lines are in scope." The coordinator has since corrected "where guards are explicit" to "where code carries a promise". The Maintainer, in chat, 2026-12-09, verbatim: "I agree about dropping the adopter module". The coordinator and I read "module" as the checker's adopter mode.

The checker stays as it is and runs only on Cairn. A new module section, "On an adopter", says:
- The pass runs from Cairn's copy of the module, at a Cairn commit the record names, and keeps its record in the project. Only counts and findings come into Cairn.
- The checker does not run there. The independent reviewer makes checks 2 and 3 by direct comparison, as on modflow_tools, and this replaces the module's "stop if a required check is unavailable" for those two checks on an adopter:
  - Check 3 compares the two test collections and the two trees: `pytest --collect-only` for Python, and for other languages the test functions at both commits.
  - Check 2 is the reviewer's own search for surviving references to removed tests and rules.
- The reviewer also runs `coverage BASE HEAD` to check that each declaration carrying a promise keeps a declared guard (section 1). Code without promises gets the reviewer's read alone.
- The project's security tests are taken at the start commit. The reviewer confirms each is still there and still marked.

The text fixes stay: link forms and projects without tags (section 3), and which rule lines are in scope (section 2).

**Scope delta**: degraded for these units, each **disposition**: accept (Maintainer, quoted above):
- the checker's adopter mode and its byte check of the running copy;
- the checker's reading of the project's test folders and languages;
- static function lists as checker input;
- the checker's wider reference search.

On an adopter, checks 2 and 3 are made by direct comparison, so they rest on the reviewer as they did on modflow_tools.

**5. Trials in v0.12.** Two passes, each with its own run approval:
- Cairn's own pass after the v0.11 tag;
- a pass on an adopter the Maintainer names (LHM suggested).

Each pass plants bad cuts on a throwaway branch, and the checks must refuse them:
- an unrecorded removal: the checker refuses it on Cairn, and the reviewer's direct comparison must catch it on the adopter;
- an overlap cut whose fault no kept test catches, which check 4 must refuse;
- a paperwork cut that leaves a declaration carrying a promise with no declared guard, which `coverage BASE HEAD` must flag;
- on the adopter only, the removal of a security test, and the stripping of a test's marker before removing it, which the reviewer must catch.

Each record gives:
- cuts by ground (overlap, paperwork, whole theme, files, rules);
- the reviewer's keeps;
- cost, from the Meter where it can read the sessions;
- one window later, the restores.

On Cairn the checker makes checks 2 and 3. On the adopter the reviewer makes them by direct comparison, so that trial measures how well the reviewer's comparison holds. Check 4 stays an agent check by design.

**6. Plans and tier.** Heavy, with one plan. No code changes, so the earlier split into a checker plan and a text plan is gone. The plan edits `dev/modules/consumer.md` only:
- step 1's boundary, with the first-pass date (section 0), with the four settled choices;
- the test step (section 1): the failure question, theme judgment, the three grounds, the reviewer deciding unclear cases, and check 4 applying to overlap cuts only;
- the rules step (section 2);
- the files step (section 3);
- the adopter section (section 4);
- the removal-only limit;
- the Safeguards sentence "Suggest simpler ways to uphold the anchors...", rewritten as "Suggest removals or consolidations that uphold the anchors through the existing process."

The tier stays heavy, with Security Review at the plan stage. The plan changes what cuts the Consumer accepts: paperwork cuts no longer need a fault comparison, and unclear tests are no longer kept automatically. It also edits the Safeguards section, a high-risk surface. Accepting this proposal is the Maintainer Decision that the Safeguards sentence needs. If the Maintainer judges check 4's scope not to be a safeguard, the lighter standard tier would also fit; I propose heavy because the change loosens a check on removal.

The board's v0.11 step 8 row exists. The coordinator adds the two v0.12 trial rows at the Decision.

**What would show it wrong.**
- Many restores in the next window.
- A planted bad cut passes.
- A promise owner is left without a passing check after a cut.
- An untracked file is deleted that was needed and that the Maintainer was not shown.
- Cairn's trial still needs a hand-made check 2 or 3, or the adopter trial's reviewer misses a planted cut.
- Theme judgment on a project with few `Guards:` lists turns out too slow to be worth it.

**Not checked.**
- `coverage BASE HEAD` on a real cut: I read its code, with the coordinator's correction, and did not run it.
- Either report on an adopter.
- Whether LHM's MATLAB tests carry guards in some other form.

**Decision asked of the Maintainer.** Accept this current statement at heavy tier.
