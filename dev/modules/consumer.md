# Module: Consumer

<!-- promises: Gives Cairn one after-tag Consumer procedure, including retirement checks for live references and recent work, its protected safeguards, four closeout checks, a hand-back report of changes left outside the pass worktree, optional rule trial, and progress record. It also gives a first-pass date, a removal question for every test, rule and file in scope, and an adopter section. -->

Run a pass after each release tag, on a clean committed tree. The pass does not perform the cut or change behavior.

For every test, rule and development file in scope, the Consumer asks: "should you be here, or are you just extra paperwork?" What cannot answer is removed. The Consumer never adds anything and never recommends adding anything. This does not restrict restoring a cut, stopping for the Maintainer under Safeguards or step 6, or reporting a problem found during the pass. A problem in a file outside the pass's scope goes in the record's findings or to the Maintainer, never as an edit. It never edits `dev/PLANNING.md`, and never removes archived proposals or strategy notes, which are lasting records. A pass on another project follows "On an adopter" in step 6. The restore line on each cut is the safety net; an independent reviewer, and the Maintainer where removal is permanent or touches rules, give oversight.

## 1. Start

A pass is steps 2 to 6 together. Do not report a pass done after any one of them. A brief that limits a step does not change this; if a brief and this module disagree, stop and ask the Maintainer. Work on a pass branch in a `git worktree` of the main checkout. Write only in that worktree; the exceptions are step 2's Maintainer-approved deletions and step 7's evidence copy. Record each path that `git status --porcelain` lists for the main checkout, with `git hash-object` of its content, or `deleted`, beside the starting commit in ignored `dev/measurement/`.

Start only when the approved safeguards and all four checks are available. Stop if the approved starting version of this module, a governing source, or a required check is unavailable. Record the starting commit and agree with the independent reviewer on the applicable collection settings and hosts. The test scope is agreed at step 3.

For a first pass on a project, ask the Maintainer for a date before the pass starts, and record it in the Consumer record. An item introduced on or before the date is eligible; one introduced after it is kept as recent work. The same date decides which files count as old (step 2). A project needs no release tag for this. For a later pass on a project with no release tags, take up where the previous pass stopped: items are eligible when introduced after the starting commit or date the previous pass recorded in the Consumer record, up to this pass's starting commit.

For a project with release tags and a previous pass, record the first release tag of the older of the last two minor release lines. For the v0.9.1 pass, the boundary is `v0.8.0`. Verify that the tag is an ancestor of the starting commit. Before considering removal, combination or a move of a feature, test or rule, use Git history to establish when the item was introduced. Follow renames and moves where needed. Keep an item introduced after the boundary or date, or when the boundary, date or history is uncertain. Age alone gives no authority to cut. Apply the existing eligibility rules and required decisions. Archived plans use the separate eligibility check below.

**Output:** the starting commit and the boundary tag or first-pass date in the Consumer record.

### Find work that may have lost its purpose

Run `python -I dev/tools/architecture.py consumer discover --root PATH` with trusted Python. It reads code without running it or writing the map cache. It reports private Python definitions with no apparent reference, possible indirect uses and gaps in the scan. The caller evidence gives resolved targets, possible callers including inferred dispatch, and available source lines. Retain exact name matches as leads even when the shared reader cannot resolve a target. Markdown and reStructuredText stay in the inventory. Inspect examples in them directly, along with other languages and indirect calls. A missing reference proves nothing on its own.

Follow recent replacements back through their old helpers, options, tests and instructions, including items kept last time. Ask who would lose what if the whole responsibility disappeared. For example, a converter might have lost its last caller after a file format changed. Check old input support, public promises, external users, names registered as callbacks and recovery commands. A test can still pass after the need has gone.

For prose, ask whether today's agents still need an instruction such as copying a list by hand after a tool began creating it. Use the optional rule trial below when evidence is uncertain. Take proposed software retirements and rule changes to the Maintainer with evidence, affected users and a way to restore them. Keep uncertain items. Discovery makes no cuts and sets no quota.

## 2. Retire archived plans {#retire-archived-plans}

After the tag, the same pass also removes archived plans that no live document names. Let `T` be the new tag, present locally, and start on a clean tree. Where the project has no release tag, `T` is the retirement commit: on a first pass, the last commit on or before the date, and on a later tagless pass, the pass's starting commit. The Commit 2 `blob/T/` form is used only if the project's own host serves a commit id in that form (GitHub does), checked on that host; otherwise the pointer line's `git show` form alone stays. The safeguards and closeout checks below apply to this step too.

- **Unit.** A unit is a file or folder directly under `dev/plans/archive/`, other than the README, that `git ls-tree -r --name-only T -- dev/plans/archive` lists and `HEAD` still has. A plan archived after `T` is not in the set.
- **Search by name.** Search the recorded starting commit for each unit's full entry name. Use the filename for a file, or the folder name ending in `/`. The search covers all tracked text, including allow lists, release policy, tests and installer source. A live reference keeps the unit. Treat a mention inside the unit as part of that unit. Classify other historical mentions only where the existing tag pointer keeps the record usable. A unit stays when a hit cannot be classified, required text cannot be inspected, or a usable pointer cannot be preserved. A command error also leaves the unit in place. Keep the candidate list under ignored `dev/measurement/`.

```sh
# Set scan_commit to the recorded commit and entry to the full unit name.
git grep --text -l -F -e "${entry:?set the unit name}" "${scan_commit:?set the commit}" --
```
- **Read the result.** Exit 0 names files with matches to inspect. The search checks file contents even when Git marks them as binary. Exit 1 means no exact name matched. Any other exit leaves the unit in place. Confirm tag recovery for every candidate and check that the command read the intended commit. A historical link repointed to the verified tag can still appear in the search.
- **Commit 1.** For each unit in the removal set, append one line to each record that names it, meaning each file in `dev/proposals/archive/`, `dev/strategy/archive/` and `dev/measurement/`: "Plan removed at `T`; read it with `git show T:dev/plans/archive/<file>`." A file that names two removed units gets two lines. Links to a removed unit in surviving records the link check reads are repointed in the form the project uses, changing only the link target, by exact replacement, never visible text, a quoted Maintainer sentence or a Decision section's words; the commit body's `prose.py diff` output must show link-target changes only.
- **Commit 2.** In `CHANGELOG.md`, change `blob/master/dev/plans/archive/<file>` to `blob/T/dev/plans/archive/<file>` for each unit in the set, by exact replacement from the file list.
- **Commit 3, retirement.** After the pointer edits, repeat the same search on the committed tree that will be the parent of this commit. Keep units named by a live reference or with uncertain evidence. If the parent changes, refresh the search. Remove the remaining set and update `dev/plans/archive/README.md` with the tag and the `git show T:dev/plans/archive/<file>` recovery form.
- **Final reference check.** The independent reviewer repeats the search on the final candidate. Restore a unit before closeout if a live reference survived or appeared during the pass. Keep its record alongside the sweep.
- **Checks.** Run `python dev/tools/prose.py claims FILE` on each file the pass changed (it takes one file), and `python dev/tools/prose.py links` and `python dev/tools/board.py` over the tree. Each must pass. Run `python dev/tools/prose.py links` again after Commit 2, which also reads the scanner allow-list in `dev/.cairn/scanner-check-allow.json`; a rewritten CHANGELOG line can stop matching a stored allow-list context. A finding there stops the pass for the Maintainer. Add one dated line to the [Consumer record](../measurement/consumer.md) with the units removed, the units kept and `T`. Show the Maintainer no list of plans. A kept unit leaves at a later tag, once nothing live names it.
- **Tracked measurement files.** Remove a tracked file under `dev/measurement/`, except the Consumer record itself, with a pointer line and `git show` recovery, in the same form as a plan, when it is both old (last changed at or before the boundary, or the date on a first pass) and unused (no live file or tool names it).
- **Untracked files no longer needed**, ignored ones included. List the main checkout's tree only; never list or delete in another worktree or another session's tree. Excluded: anything a live file or tool names, Git's own folder, environments and caches that tools rebuild, the pass's own evidence, harness and agent configuration folders (such as `.claude/` and `.codex/`), Cairn's local state under `dev/.cairn/`, `dev/intents.jsonl` and `dev/reflections/`, lock files, the interpreter binding, and any file that may hold credentials, keys or private data, judged by name and place; do not open a file to build the list. These files have no copy in Git, so show the Maintainer a list (name, size, date) that says a deleted untracked file cannot be recovered, and delete only the items the Maintainer names yes to in that message.

**Output:** that dated line.

## 3. List test candidates

List every test function introduced after the boundary the previous pass recorded in the Consumer record and up to this pass's boundary, using the history rule in step 1. A first pass, with no earlier boundary, lists every test function introduced before its boundary, or on or before its date. For each, record its file, its nearest same-behavior test if any, and whether the step 4 limits cover it. For each test the nearest-duplicate check cannot already place, also record a sort against [the testing rule](../rules/testing.md#where-promises-live): it checks a stated promise; or it is a hash or exact-bytes test (a hash that code verifies is fine); or it pins a past bug's path; or it asserts a private function's output; or it asserts wording, a count or an order that nothing promises. Record each class the test meets. A test that meets none, or whose sort is unclear, goes to the independent reviewer, who keeps it only by naming a failure that only it would catch. Refusal tests and hostile-state tests that inject state through an internal hook are exempt (see the coupling report and [protected surfaces](../rules/protected-surfaces.md)). Judge the theme first: for each test file, whose `Guards:` list names the promise owners it protects, ask what failures it would catch that no kept file would, then ask the same of each test in it. A failure is something a caller, a user or a downstream result relies on going wrong. Read the guard-coverage rows of `python dev/tools/test_graph.py coverage --current` and `python dev/tools/test_graph.py coupling` as inputs; the coupling report is file-level and covers only private reach and missing promise lists, so read the test itself for the rest. Where a project has few `Guards:` lists, the reading carries the step, and the record says so. Keep the list under ignored `dev/measurement/` and record its counts, with counts per sort class. The independent reviewer agrees the scope from this list before any cut. A missing list is work to do, not a reason to stop.

**Output:** the list, and its counts in the Consumer record.

## 4. Make test cuts

Remove or combine eligible tests, or move a test between tiers that the release check still runs. A test is cut on one of three grounds. **Overlap:** kept tests catch the same failures, in the same file or in another file guarding the same owners; check 4 applies, with a fault set agreed before the cut. **Paperwork:** the test fails on a correct rewrite rather than on a wrong result, because it is one of the testing rule's classes (a hash or exact bytes no code verifies, a past bug's path, a private function's output, or wording, a count or an order nothing promises); the class is the evidence and check 4 does not apply. **Whole theme:** when every test in a file is overlap or paperwork, the file goes as one cut. Combining tests into one parametrized test stays allowed. Excluded from cutting, in addition to the stop list below: tests the [protected-surface rule](../rules/protected-surfaces.md) exempts (security-tier files, `native` marks, tests of high-risk surfaces, and tests named as guards by a release document, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` or a shipped file), refusal and hostile-state tests, files an open plan is changing, and failing tests; the paperwork ground never applies to an excluded test. After the cuts, `python dev/tools/test_graph.py coverage BASE HEAD` must show no "new uncovered" row; it flags a promise-carrying declaration that lost its last declared test guard, and the reviewer reads code without a promise. The reviewer reads every cut before closeout, and restores in the next window are counted. Moving a test to a later stage uses the test graph's tiers. Stop before touching a failing test, a file an open plan is changing, this module, the checker, `tests/security_manifest.json`, the security tier entry in `pyproject.toml`, or anything listed under Safeguards. Everything else on the candidate list is in scope.

Decide each eligible test removal and record one dated line in the [Consumer record](../measurement/consumer.md), naming the item, evidence (which names the sort class or the duplicate it relied on), and what would show the decision was mistaken. A restoration gets its own dated line and evidence. An independent reviewer who did not run the pass compares Git’s changes from the starting commit with the record.

Removal, combination, rename or move of any other test or rule covered by the [protected-surface rule](../rules/protected-surfaces.md) requires its existing Security Review. This includes `native` marks in test source and files matched by the security tier patterns in `pyproject.toml`. Items in the safeguards list remain off limits to the Consumer even after Security Review.

A step that cuts nothing records the list it checked and the reason for each kept candidate in one line per family.

**Output:** sweep lines in the Consumer record, or the no-cut line.

## 5. Propose rule cuts {#start-and-make-cuts}

Every rule line in scope gets the question in the purpose paragraph: a line stays if a reader would otherwise get something wrong and no other line tells them. On an adopter, only lines the project wrote are in scope, meaning lines that differ from the installer's copy under `dev/.cairn/base/`; report doubtful installed lines to Cairn as candidates for removal there. Remove or combine a rule in `AGENTS.md`, `dev/rules/`, `dev/agent_collaboration.md` or a shipped template only through a Maintainer-approved proposal. Add no rule. Write the rule-cuts proposal on the pass branch so its links, Decision and cuts merge together. The developer who scribes the Maintainer's Decision records it in the proposal on the pass branch before any rule cut. Until the pass branch merges, files on the development branch name the proposal in words, not by link. After the Decision, make the cuts there by exact replacement.

In the same proposal, list for removal each entry of `dev/rules/agent_observations.md` that a rule, plan or issue has taken up, and each entry with no new date since the previous pass. Remove the listed entries after the Decision.

**Output:** the proposal, its Decision and the rule sweep lines.

## 6. Close out

1. Verify that every public promise retains a passing public check and every recorded decision retains its decision sentence. Reuse eligible graph evidence under the [testing rules](../rules/testing.md). Verify commit applicability, guarded inputs, promise, and environment. Use focused named runs for gaps.
2. Check that no remaining live source names a removed test or rule as its guard.
3. Compare the two committed trees and account for each removed collected test ID and each removed nonblank rule line. The comparison refuses edits to this module, the checker, the security manifest, and the security tier entry.
4. For each overlap cut, with one bounded fault set agreed before cuts, compare the old and retained named tests in disposable copies on matched environments. Both must pass with clean behavior and catch each same deliberate fault. For qualification, use one synthetic deterministic result with an agreed correct answer and one deliberately wrong answer. Reuse eligible clean evidence and keep the fault comparison focused.

Close only when all four are verified. Missing, conflicting or inapplicable evidence stops closeout. Review ambiguous or nonliteral guard names independently, using the starting commit and matched collection; unresolved references stop closeout.

### Run the checker for checks 2 and 3

Before any cut, the independent reviewer checks the starting rules, test files and markers, release commands and selection, tier and skip settings. Fix the inventory from that revision. Store the following JSON fields in a private file outside the checkout or in ignored storage. Use literal paths relative to the repository root.

- `base` is the full starting commit ID.
- `test_roots` lists existing test directories. Choose precise roots. The checker expects collection evidence for changed test sources.
- Optional `fixture_data` lists exact starting paths to data under those roots, such as `verification/inputs.csv`. Only the independent reviewer can identify these before a cut. Check that each file is data on both sides. Never list test sources, collected cases or files under Cairn's own `tests/` root. Leave uncertain cases out and report the gap.
- `protected_paths` lists files that must stay unchanged, including project controls. The checker also protects this guide, the launcher, Architecture and session packages, the shared source readers, startup, Git and Markdown readers.
- `policy_sources` lists every starting file containing rules to compare. Exclude the Consumer record.
- `required_collections` lists each required pair of `host` and `settings`. Give each collection recipe its own settings label, even on the same host.
- `collections` contains one object for each required pair. Include the same `host` and `settings`, a `method` describing how the lists were obtained and `before` and `after` objects. Each has a full `commit` and a nonempty `ids` list of unique `path::identity` strings. Keep every parameter case distinct.
- `coverage_gaps` lists unresolved questions, including implicit controls and indirect references. Compare them directly across both commits. Record the evidence before clearing each gap. Use `[]` when none remain.

Verify each inventory's source and completeness independently. Collect with the project's own method in separate disposable copies under matched settings. Reuse verified lists when they apply. A failed collection leaves a gap. Never drop a required pair because another pair covers the same files.

In the candidate's committed `dev/measurement/consumer.md`, start one `## Sweep <full starting commit>` section. Write one `- YYYY-MM-DD | remove | identifier | evidence | restore if` line per distinct removed test ID or nonblank rule line. Use the full test ID or the starting `path:line`. Record other findings and restorations separately. The final comparison row may follow in a separate commit.

From the root of a clean checkout of the approved starting commit, use its trusted Python, launcher and readers. Both full commit IDs must be available. Replace the placeholders with those IDs and the evidence file's resolved path.

```sh
python -I dev/tools/architecture.py consumer check --base START --head CANDIDATE --evidence FILE
```

Read the JSON counts and removals by host and settings. Success covers the automated parts of checks 2 and 3. Exit 2 means the comparison is incomplete. Resolve the reported problem before closeout. The checker reads committed files and evidence without executing tests. Review indirect names, unsupported file types and any selection behavior the tool cannot see.

For Cairn, compare complete pytest collections under the approved collection settings. The checker adds the security manifest, security tier and maintained rule sources to the project evidence. Keep the graph checks in steps 3, 4 and 6.

### On an adopter

Follow the installed Consumer guide. Keep evidence in the project and bring only counts and findings back to Cairn. The reviewer verifies that protected tests remain marked and collected, and compares all settings that mark, select, tier or skip tests. Record how the project identifies its guards. Check each public promise against its surviving tests.

### Progress

Use one summary row per pass in the release record, with starting and candidate commits, before-and-after counts of collected test IDs, from the Mac collection for check 3, and of guidance words, from the scope of the command below, comparable main gate minutes, removals, next-window restores, and the four check outcomes. Reuse ordinary gate evidence and write `unknown` when it is missing or incomparable. Retain the accepted goal of at most 20 minutes for the main test run. Before the first live pass, record the starting numbers and what counts as failure: any failed required check, many restores, or a gate run no shorter. Use the existing release comparison when timing or next-window information arrives. Keep generated reports local under ignored `dev/measurement/`.

```sh
git ls-tree -r --name-only C -- AGENTS.md dev/agent_collaboration.md dev/rules templates \
  | grep -E '^(AGENTS\.md|dev/agent_collaboration\.md|dev/rules/[^/]+\.md|templates/.+\.md)$' \
  | while read -r f; do git show "C:$f"; done | wc -w
```

**Output:** the progress row.

## 7. Hand back

Before removing the pass worktree, copy its `dev/measurement/` evidence files to the main checkout's `dev/measurement/`, named `consumer-<version>-*`. Keep them until the next pass's progress row is committed, then delete them; the committed record is the lasting copy. Compare the main checkout's `git status --porcelain` and `git hash-object` digests with the start record; a difference is any path in only one list or in both lists whose digest changed. List each difference to the Maintainer as "appeared during the pass; author unknown" (with a note from the pass session only if its own commands wrote that path); list a path deleted with the Maintainer's approval by name in step 2 separately as "deleted with approval in step 2", never as stray. Ignored paths, including the step 7 evidence copy in `dev/measurement/`, are outside this check. The pass reverts nothing in the main checkout; the Maintainer decides each difference. For each host the pass ran tests on, run `python dev/tools/remote.py clean <host>` and pass on what it prints. Remove the worktree only when it holds nothing else.

**Output:** the evidence in the main checkout, the worktree removed, and the list of main-checkout differences and host `clean` reports given to the Maintainer, or a statement that there were none.

## Safeguards

Read this section and its governing sources at the starting commit. Stop before touching a listed item or its installed equivalent.

1. The Maintainer alone sets direction and makes Decisions. [AGENTS.md · Roles](../../AGENTS.md#roles)
2. The Maintainer alone chooses push targets, approves merges, signs and tags. An agent may execute an approved local release fast-forward only under the exact approval and checks in Ordered remote actions; the Maintainer executes other merges. [AGENTS.md · Working tree and commits](../../AGENTS.md#working-tree-and-commits)
3. Operators stop and ask the Maintainer if required guidance, authority or a protected check cannot be verified. [OPERATOR.md · Stops](../../OPERATOR.md#stops)
4. Keep credentials, keys, tokens and private data out of Git. If any are committed, stop and tell the Maintainer to revoke them. [AGENTS.md · Working tree and commits](../../AGENTS.md#working-tree-and-commits)
5. Preserve all of Cairn’s framework anchors and the principles they express. Changing or retiring an anchor is a Maintainer strategy decision. [Guide Star · Framework anchors](../strategy/2026-05-14-claude-human-ai-team-development-framework.md#framework-anchors)

Suggest removals or consolidations that uphold the anchors through the existing process. The independent reviewer judges preservation using the starting commit. Changing the safeguards requires a Maintainer Decision. A change involving a security guard also requires Security Review.

## Optional rule trial

When evidence does not settle whether a discretionary workflow rule still helps, choose one representative, reversible task and the current model that normally uses the rule. Use two fresh sessions of the same model and harness on disposable copies of the same starting state, with the same task, tools and budget and public or synthetic material. Set observable expected output before the runs. Keep authority, safety, privacy and required review instructions fixed in both. Record the effective instructions and their sources, and establish that the rule is present in one session and absent from the other. If that difference cannot be established within those limits, report the comparison as inconclusive and retain the rule.

An independent reader compares both outputs against the predeclared criteria. Record the task, model version, results, cost and limits in the Consumer record. Missing or conflicting evidence retains the rule. Run a second pair only for a material second model or a named question the inconclusive first pair can settle. A comparison informs the recommendation and retains the existing proposal, review and approval process. [Accepted trial method](../proposals/archive/2026-11-25-codex-consumer-rule-trials.md#proposal)
