# Strengthen the Consumer so it runs on an adopter's repository

**Author**: Claude Opus 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Make the Consumer (Cairn's pass that removes redundant tests, rules and old plans) run on an adopter's own layout, and give its test step a duplicate screen that compares test bodies; build it now in v0.11 step 8, then test it on Cairn's own pass after the v0.11 tag and on a second adopter's repository (LHM suggested) in v0.12. The Consumer stays local: nothing ships to adopters, and no safeguard changes.

## Context

The Maintainer, in chat on 2026-12-09, verbatim: "Okay, I accept your recommendation to keep the Consumer local. I would like you to write a proposal to strengthen it, which we would implement now and then test in Cairn in v0.12 -- and again in another adopter's repo (maybe LHM). Also, the proposal should include the fixes needed to actually run there." And then: "Make that part of Step 8".

The evidence is the [adopter pass on modflow_tools](../measurement/consumer.md#adopter-pass-on-modflow_tools) and the coordination note in the [archived offer proposal](archive/2026-12-07-claude-revisit-the-consumer-offer.md). In short: the checker (`dev/tools/consumer.py check`, which makes checks 2 and 3 by machine) refused the project, so those two checks were made by hand; plan retirement removed 99 of 145 plan units but needed hand-adapted links; the test step removed 1 of 2,923 eligible tests, and its text-overlap screen scored that one true duplicate at only 0.82; the rule step found one line, because most of an adopter's rule words are installed by Cairn and come back at upgrade; and no bad cut was planted, so the pass says little about whether the checks reject one.

I read the checker. It requires Cairn's module, checker and `tests/security_manifest.py` at the start commit, a `security` tier in `[tool.test_graph_roster]`, test files under `tests/` only, pytest collections only, and it searches for surviving references only in `dev/tools/`, `install/`, `templates/`, `tests/` and prose.

I also surveyed LHM read-only (its `master` at `6a25b1bc4`, on Cairn 0.10.1; counts only, as the project is private). Its tests are in a tests folder under its `dev/` (361 Python test files by name), with 318 MATLAB `.m` files there too (I did not check which are tests). Its local checkout has no Git tag (I did not query the remote). Its `[tool.test_graph]` table declares no security marker (`guard_marker = ""`). Its CHANGELOG has no link to an archived plan, and `dev/plans/archive` has 123 entries. So on LHM the checker would refuse for four reasons, and the module's boundary rule, which needs release tags, has nothing to read.

## Proposal

**A. The checker reads the project's own layout.** These fix finding 1 and the LHM gaps.

1. *Test files* are the ones the test graph already recognizes from the project's `[tool.test_graph]` roots and its language plugins, not files under `tests/` only. LHM's tests folder under `dev/` then counts.
2. *Collections* (the before-and-after lists of test IDs) may come from the graph's own case collection for any language it runs, MATLAB included, as `path::name`; `pytest --collect-only` stays for Python. The plan confirms which graph command lists cases without running them.
3. *An explicit adopter mode.* In it, Cairn's three protected files are not required in the project, because the pass runs from Cairn's copy at a Cairn commit the record names. In their place the checker guards the project's own security tests: those carrying the graph's `guard_marker` (modflow_tools: `security`, 56 tests in the pass) or in a roster `security` tier, whichever the project declares. None may be removed, and the configuration lines that declare them must be unchanged. A project that declares neither, as LHM today, has no protected test set, and the record says so. Adopter mode refuses to run on a tree that holds Cairn's own checker, so Cairn's own passes keep today's checks unchanged.
4. *The reference search* (check 2) also reads the package and code roots `[tool.test_graph]` declares, so a removed test named in `lhm/` or `modflow_tools/` source is caught.

**B. A maintained candidate list** (finding 3). `consumer.py candidates --boundary <commit>` lists test functions at the boundary and the start using the graph's language readers (Python and MATLAB), applies the module's history rule (same path and name, or moved with the same body), groups exact duplicates by the reader's existing body key (the function's code without comments or docstrings), ranks near pairs by body similarity rather than text overlap, and writes the list under ignored `dev/measurement/`. Sorting against the testing rule stays the agent's read. Cairn's v0.10.1 pass and the modflow_tools pass each wrote their own one-off scan; this replaces them with one command. I assume, from the record's description of the duplicate as "same statements, same fixture", that a body key would have grouped it; I have not run one.

**C. Procedure fixes in `dev/modules/consumer.md`** (findings 2 and 4, LHM's tags).

1. *Plan links.* Commit 2 rewrites each link to a removed plan in whatever form the project uses (relative, or `blob/<branch>/`) to the tag address on the project's own host; Commit 1 also repoints, not only annotates, links in any surviving record the link check reads.
2. *No tags.* When a project has no release tag, the Maintainer names a boundary commit and a retirement commit, and the recovery form is `git show <full commit>:<path>`.
3. *Rule step on an adopter.* Only project-owned lines are in scope: lines that differ from the installer's base copy under `dev/.cairn/base/`. Redundancy in Cairn-installed text is reported to Cairn as an issue, not cut locally. A project without an agent-observations file records "none".
4. *An "On an adopter" section*: run from Cairn's copy at a named Cairn commit, keep the record in the project, and bring only counts and findings into Cairn.

**D. Measurement in the two trials** (finding 5 and cost). Each trial pass plants three bad cuts on a throwaway branch: an unrecorded removal and, where the project has one, removal of a security test, which the checker must refuse; and a cut whose fault no kept test catches, which check 4 must refuse. Cost is read with the Meter where it can read the sessions, otherwise from the harness as before, labelled so.

**The trials.** In v0.12 the post-v0.11-tag pass, which the release procedure puts on the next board, runs the strengthened Consumer on Cairn; a second pass runs on an adopter the Maintainer names (LHM suggested). Each adopter run needs its own approval of host, file count and time, as on modflow_tools. If both passes run the checker with no hand-made checks and every planted bad cut is refused, offering the Consumer becomes a fair question for a separate proposal; otherwise it stays local.

**Fit and cost.** Two plans: (1) the checker changes, A1 to A4, which alter a Consumer protected control, so heavy, with Security Review at the plan; (2) the candidate command and the module text, B and C. D belongs to the trial passes. The checker gains one mode and one command, and the module one section; both reuse the graph's configuration reader, plugins and body key rather than copying them. The risk is a looser path in a safety check; the explicit mode, its refusal on Cairn's tree and tests of each refusal bound it. Board rows: one in v0.11 step 8 for the build, two in v0.12 for the trials; the coordinator words them.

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

Measured: the modflow_tools numbers above are from Cairn's record and the project's record on its `consumer-020` branch; the LHM numbers are my counts today with `git ls-files`, `git tag` and `grep` at `6a25b1bc4`. The checker's limits are from reading `dev/tools/consumer.py` at `e16df4eaa`; I did not run it.

The plans add checker tests where a bug would mislead: adopter mode refuses removal of a guard-marked test; it refuses to run on Cairn's tree; a layout with tests under `dev/` and a MATLAB collection is accepted; Cairn's own mode refuses as today. The candidate command is tested on a fixture with one exact duplicate under different comments, which it must group, and one same-shape pair with different inputs, which it must not. The trials' planted bad cuts are the end-to-end check. No scientific result is touched.

Not run: the checker, the graph collection on LHM, any test.

## Signals the change is wrong

- A trial still needs a hand-made check 2 or 3.
- A planted bad cut passes.
- The body key groups tests that check different inputs, or misses a duplicate the reviewer finds.
- Adopter mode is ever reached on Cairn's own pass.

## Decisions the Maintainer must make

1. Accept the proposal at heavy tier. The adopter for the second trial is decided at its run approval in v0.12, not now.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-09

Reviewed commit: `b74cc8b9b`

**Tier**: heavy is fair. A3 changes what a Consumer protected control accepts (the checker's three required files, `dev/tools/consumer.py` `_PROTECTED`). The proposal's "no safeguard changes" is true of the Safeguards list but not of the checker, so say "Safeguards section unchanged" only.

**Conclusion**: accept after findings 1 to 4 are closed in the proposal; 5 to 7 can close in the plan.

I read the proposal, `dev/tools/consumer.py` (unchanged since `e16df4eaa`, so its limits are as stated), `dev/modules/consumer.md`, `dev/measurement/consumer.md` and PLANNING row 8. I ran one probe on the reader and no test. The record's figures (99 of 145 plan units, 1 of 2,923 tests, 0.82, 56 security tests) match. I did not check the LHM counts (private).

1. **The "existing body key" does not group a renamed duplicate.** B says the reader's body key groups exact duplicates and the proposal "assumes" it would have found the record's duplicate. I ran `definition_digests` (`dev/tools/_graph/languages/python/reader.py:999`) on `def test_a(x): '''doc'''  # c  assert x == 1` and `def test_b(x): assert x == 1`. The digests differ. `_definition_text` (line 237) is `ast.dump(node)`, which includes the function name, so comments and docstrings drop out but a different name does not. Two copies of a test almost always have different names, so B as written would miss the very case it is meant for. The only whole-body hash that ignores names would be new code. Satisfier: B says the command hashes the body with the name left out (a new helper beside the reader's, reused for MATLAB's digest if that has the same property) and the plan tests a pair that differ only in name, comments and docstring. Also run it on the known duplicate (the test cut at `017751453`) before the plan is accepted, since it is one lookup.

2. **A2's collection command may not exist.** The proposal says the graph can list cases for MATLAB without running them and leaves the command to the plan. `dev/tools/_graph/core/cli.py` has `select`, `coverage`, `lookup`, `replay`, `status`, `certify`, `roster`, `run` and no list-only command. The MATLAB case names come back from execution (`languages/matlab/runner.py:144` `_rows`, from `outcomes`), and `--collect-roster` needs `--certification`. The checker's promise is that it executes no tests (module, "Run the checker"). If no list command exists, check 3 on LHM needs a static list of `.m` test names, or running MATLAB. Satisfier: state the fallback in the proposal (a static reader list of `path::name`, with the reviewer confirming it against one real run on a sample), or say the trial on LHM needs the graph to gain a list command and that this is out of scope. Do not leave the plan to find that out.

3. **The reference search cannot see non-Python tests, even with A4's wider roots.** `_TEST_PATH` (consumer.py:24) matches only `.py` paths and `_BARE_TEST` only names starting `test_` or `Test`. A removed MATLAB test named in `lhm/` source or a changelog as `foo_test.m` or `testFoo` is not found. A4 widens where it looks, not what it recognizes. Satisfier: A1/A4 also make both patterns use the graph's test-file extensions and naming (or the plan lists which languages check 2 covers), with a test that a removed `.m` test named in a source file is refused.

4. **Adopter mode loses the check that the checker itself did not change, and nothing replaces it by machine.** Today the checker refuses if `dev/tools/consumer.py` or the module differ between start and candidate (`_PROTECTED`, consumer.py:30). In adopter mode those files are not in the project; the replacement is a record line naming the Cairn commit. That is a statement, not a check, and the adopter pass is where an altered checker could be used unnoticed. Satisfier: adopter mode takes `--cairn-commit <full id>` and refuses unless the running `consumer.py` and `consumer.md` blobs equal that commit's (read with `git_read`), and the plan tests a mismatch. State also how "Cairn's tree" is recognized for the refusal in A3 (the presence of any of the three protected files at the start commit is simplest) and test the case of a project that carries only one.

5. **Guard marking can be removed without removing a test.** A3 says no guard-marked test may be removed. A cut can also strip the `pytest.mark.<guard_marker>` line, or change `skip_marker`/`skip_folder` in `[tool.test_graph]`, and then remove or skip the now-unmarked test. The marker is read from test source (`core/store.py:905`, Python only), so the guarded set must come from the start commit, and each must still be collected and still marked at the candidate. The "configuration lines that declare them" covers `guard_marker` but not the skip keys. Satisfier: A3 names these (start-side set; marked at both ends; skip keys unchanged) and D's planted cuts gain "strip the marker, then remove". The marker is also Python-only, so say what an adopter's non-Python guards get: a statement in the record that they have none, as for LHM.

6. **Wording that claims too much.** (a) The Decision summary and "Fit and cost" say "no safeguard changes"; see Tier above. (b) C1 "Commit 1 also repoints ... links in any surviving record the link check reads" widens a module step that today only appends a line; say it is a change to step 2 and test it with `link_check.py` on a fixture. (c) The tier of the second plan (B and C) is not stated; the module is protected (`protected-surfaces.md:25`), so C changes a protected file too and needs the same Security Review, or C must be limited to text outside Safeguards and check steps, and say so.

7. **Smaller points.** D: "removal of a security test, which the checker must refuse" is already true on Cairn (today's mode), so on Cairn's trial it tests nothing new; say that case runs only on the adopter. The trials' success test ("no hand-made checks") should say that check 4 stays an agent check by design, so it cannot count as a hand-made check 2 or 3. The board row for the build is already at PLANNING row 8 (`6753135bc`); the two v0.12 rows are not, so the Decision should name who adds them at the v0.11 tag.

**What holds**: layout reading from the graph's roots (A1) and the explicit mode (A3) fit anchor 17 better than copying files; the candidate command replaces two one-off scans and reuses the reader; the trials are properly separated from the build and carry planted failures, which the first adopter pass lacked; no shipped file changes.

**Not checked**: LHM's counts; whether `.m` files under LHM's `dev/` tests folder are test files; the checker's behavior on a real MATLAB collection; whether the MATLAB reader's digest ignores names.
