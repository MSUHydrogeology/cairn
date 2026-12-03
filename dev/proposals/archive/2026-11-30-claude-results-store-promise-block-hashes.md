# Store the hashes of the promise blocks a result guards, and judge the result by them

**Author**: Claude Fable 5.2 (`claude-fable-5-2`), Implementation. This text replaces, before any review, the one opened on 2026-11-30 as "Drop a run's result only when a promise it guards changed during the run" (Claude Opus 5.5).
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy. It changes when a pass counts as current, so the risk is a false green (a pass shown for content the test did not check). Graph records feed release certification.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md

## Decision summary

Each saved test result should carry the hashes of the promise blocks it guards, and a result should count as current exactly while those hashes and the test's own inputs are unchanged.

**Terms.** The *graph* is Cairn's test tool: `dev/tools/test_graph.py` (the *selector*) and `dev/tools/test_graph_run.py` (the *runner*). A *promise block* is one owner's stated promises: a `Promises:` section in a docstring, or a `promises:` comment in a Markdown file. A test file *guards* blocks through its `Guards:` list. A *result* is one test file's saved pass, skip or failure. A *hash* is a short fingerprint of text; it changes when the text does.

**Already decided.** The design is the strategy note `dev/strategy/2026-11-30-claude-the-promise-graph.md`. The Maintainer (chat, 2026-11-30): "Each result should store the hashes of the promise blocks, yes"; "In some instances an entire file can be guarded, but in that case that file needs a promise block."; "An unguarded promise block should not block certification, just advice." A test file turns green, and a promise block is green when every test file that guards it is. This proposal asks how to build that, not whether.

**What people notice today.** The graph saves a copy of every file and compares whole trees later. Cairn's `status` takes 67 s. A plan committed during a run discards the whole run. Nobody can read from a result what it depends on.

**The change**, in five parts: (1) each result stores a *key*, the hashes of what it guards; (2) `status` and run selection compare keys; (3) a run drops only the results whose key changed while it ran; (4) a `promises:` comment counts in any Markdown file, and a report lists each promise block as green, not green or unguarded; (5) a setting stops path text from acting as a guard.

**The one question, answered** (part 2b; Maintainer, chat, 2026-11-30). When code or prose under an unchanged promise block is edited, the graph itself marks that owner's guarding tests stale and reruns them: "We should use the graph--and do our best to disentangle the testing so that single edits don't capture so many tests." The second half is carried by `dev/proposals/archive/2026-11-30-claude-promise-blocks-for-guarded-files.md`.

**Costs.** Store format 10: every worktree that shares a store updates together, modflow_tools' included. Two comparison rules live side by side until release certification moves to keys. Two tools that the next signing pins change.

## Context

Measured on the Mac on 2026-11-30 at `83181243`, by reading the code and timing three calls.

- **What a result binds to today.** `merge_run` (`test_graph_run.py:662`) stores a snapshot, the Git blob ID of every file under the graph's roots, and each record names one. `board_report` (`:1026`) calls a record live when `select_tests(snapshot, current tree)` does not pick its file. That needs the old files, kept as 428 copies (16 MB).
- **Promise-block hashes already exist.** `_module_definitions(..., promises=True)` (`test_graph.py:318`) hashes each block's normalized text with SHA-256, and `_read_document` (`:453`) reads a Markdown comment. Both are used only to compare two trees.
- **Speed.** Reading Cairn's tree took 0.8 s and building the selector's index 3.2 s; `status` took 67 s. I infer that repeated tree comparison takes the rest; I did not profile it.
- **Mid-run.** `_run_binding_refusal` (`test_graph_run.py:2875`) records nothing when any path's ID changed.
- **Markdown.** A `promises:` comment counts only under a root of kind `declared` (`_is_declared_markdown`, `test_graph.py:503`).
- **Path text.** A test that holds a data file's name in its strings is treated as guarding it (`_needle`, `:1113`; `_data_names`, `:1126`). In Cairn that makes 827 pairs of test file and data file; 137 are also in a `Guards:` list. Forty test files name `dev/.cairn/cairn-lock.yml` this way and do not list it.
- **Release.** `dev/tools/graph_release.py` reads snapshots for release receipts (`recover_legacy_snapshots`, `:528`; `verify_snapshot_code`, `:627`).

## Proposal

**1. The key.** When a result is saved, the runner stores with it a map from name to hash:

- each promise block the test file guards, and each block its guarded owners call directly (one level, as today), found through the selector's existing index, so there is one rule set;
- the test file, and each fixture, helper and data file it uses or lists;
- the source text of each guarded owner (part 2b);
- a guarded Markdown file with no promise block, as its blob ID.

A key also holds an entry for every other branch of `select_tests`: setup roots and plugin registration, exported names, removed imports and helpers, `broad_folders` triggers and unparseable files.

Hashes are of text or Git blob IDs, never of Python's syntax-tree dump: that dump differs between Python 3.12 and 3.13 (measured for the first draft), and a Python upgrade must leave keys unchanged. A file the selector cannot parse enters, as its blob ID, the key of every test file the selector would pick for it, and of every test file when it names none (`test_graph.py:2251-2259`).

**2. Current means the key matches.** (a) `status`, run selection and plain `certify` compute each test file's key on the current tree and compare it with the stored one. The whole recomputed map is compared, names and hashes; an added, removed or unresolved entry is a mismatch. A mismatch is stale, and the reason names the entry that changed. `select BASE HEAD` keeps its two-tree form and calls the same key-entry functions on each tree. The plan lists each branch of `select_tests` with the key entry that carries it. For every planted case, the files `select` picks must be a subset of the files whose key changes; any extra key change is named in the plan. (b) An edit under an unchanged block makes only that owner's guards stale; callers are untouched (the Maintainer's answer above).

**3. Mid-run.** After the tests finish, the runner computes the keys again. The stored key is the one computed before the run; the second only decides keep or drop. The runner records each result whose key is unchanged, and drops and names the rest. Only the changed-path check of `_run_binding_refusal` narrows; its tracked-list, launched-test, graph-table and environment refusals stay, and each changed path in no key is named. A changed environment still records nothing, until the failed-canary rule lands (a separate proposal). A certification run keeps today's whole-tree check.

**4. Markdown and the block report.** A `promises:` comment is a promise block in any Markdown file under the roots. `status --blocks` lists each block as green (every guarding test file is green), not green, or unguarded, and lists each guard that names a whole file with no promise block. The list is advice; `certify` stays per test file.

**5. Path text.** A new setting, `text_guards` (default `true`, today's behaviour). With `false`, a data file affects only the tests that list it in `Guards:`. A repository sets `false` only after each test file that names a data file in text without listing it (Cairn: 690 of 827 pairs) has that file added to `Guards:` or recorded as unread, and after a measurement on modflow_tools (strategy note, step 5).

**What stays.** Records keep their snapshot, and release receipts are untouched. `certify --release`, the spot check and `gap_reason` keep today's snapshot comparison, including the failure rule that holds unverified and guard-only differences (`test_graph_run.py:1100-1110`). A result saved before this change has no key and is judged by today's comparison until its test reruns; nothing reruns only for the format. A record with no key counts only while the same test file has no keyed record with a higher `seq`. It also goes stale when a guarded owner's blob ID differs from its snapshot (part 2b).

**Delivery.** Up to two plans: parts 1 to 3, then parts 4 and 5. They start after `dev/plans/archive/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md` and `dev/plans/archive/2026-11-30-fold-the-tier-roster-into-the-graph.md` are implemented, because all three edit the runner. modflow_tools adopts the files as shipped. One later outcome is queued: remove snapshots and file copies from ordinary results. Revive it when `dev/plans/2026-11-24-graph-release-certification.md` is archived.

## Rationale

The key makes the note's rule checkable: a result is current while what it guards is unchanged. It answers "why is this stale" by name. It ends the whole-tree discard, because a file in no key cannot matter.

The risk is a key that leaves out something the test depends on; that result would stay green wrongly. The two controls are building the key from the selector's own index and the parity test.

## Alternatives considered

1. **Keep snapshots and only narrow the mid-run check** (this file's first draft). Smaller, but it keeps the stored form the Maintainer decided against, and `status` stays slow.
2. **Replace snapshots everywhere now.** That rewrites release certification, which is in code review. Too much at once.
3. **Do nothing.** Cairn keeps losing runs to document commits, and each fix is argued from the code, not from the design.

## Documentation / doctrine surface

`dev/rules/testing.md` (how a result goes stale; the `--blocks` report); the tools' docstrings; `[tool.test_graph]` gains `text_guards`. No change under `docs/methodology/`.

## Evidence / verification plan

### Tests required

In `tests/test_test_graph_port.py`, planted cases in the fixture repository:

- parity: for each planted edit (one per branch of `select_tests` the plan lists), the test files `select` picks are a subset of those whose key changes;
- a key change alone neither opens nor closes a release gap;
- an older pass with no key does not outrank a newer keyed failure;
- an edit under an unchanged block makes that owner's guards stale and no caller's test;
- an unguarded document committed during a run: every result is recorded; a guarded block edited during a run: that result is dropped;
- a `promises:` comment outside a `declared` root counts;
- `text_guards = false`: a file named only in text makes nothing stale; listed in `Guards:`, it does;
- one tree gives the same keys under Python 3.12 and 3.13;
- a result with no key is judged as today.

### Examples / smoke checks

`python tests/check_cairn.py`; `status` time before and after, on Cairn and on modflow_tools.

#### Security preflight — five questions, answered in writing

- **S1.** The key is computed from the working tree, which a test can write. Part 3 records a run in which a test wrote a file outside every key; the run names that file.
- **S2.** Each planted case fails when its key entry is left out; that is the mutation.
- **S3.** `run`, `status` and `certify`; input: every file under the roots.
- **S4.** A parse error or unreadable declaration makes more results stale, never fewer. For a failure record that is the less safe side, because a mismatch clears the failure; so release decisions stay on today's comparison, which holds such failures. A missing key falls back to today's comparison.
- **S5.** A test that reads a file it neither imports nor lists is not made stale by an edit to that file. That holds today for prose; `text_guards = false` widens it to data files, and listing them closes it. Closed by enumeration.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

A green result that a clean rerun turns red, traced to a missing key entry; the parity test needing exceptions; `status` no faster.

## Scope delta

**Scope delta**: preserved. The first draft's mid-run rule is part 3. Its two recommendations, to keep snapshots as the stored form and to keep spreading a body edit to callers' tests, are withdrawn before review: they contradicted the Maintainer's decisions of 2026-11-30.

## Assurance path

**Assurance path**: high-assurance (changes what evidence the graph accepts).

**Not checked.** I wrote no code and ran no tests. I did not profile `status`, measure the cost of computing keys, or trace every selector rule into key form; the plan must show that mapping rule by rule.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 8f42c0fbd2fc9b019fb429803a5e6d85fe0ee218
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Steelman.** A saved pass should say what it depends on, so "why is this stale" has a named answer and an unrelated document commit stops costing a run. Keys do that, and they follow the Maintainer's 2026-11-30 decision.

**Foundations.**
1. *Should this happen as framed?* Yes: the note (item 4) decides stored hashes, and `board_report` (`test_graph_run.py:1026`) calls `select_tests` per snapshot, which needs the 428 copies. The per-test key is the least cost, if it covers every selector branch (finding 1).
2. *Best alternative?* Keep snapshots and add only the mid-run narrowing (Alternative 1). Cheaper, but it keeps the form the Maintainer rejected and leaves `status` at 67 s.
3. *What would show it wrong?* A test file selected by `select BASE HEAD` whose key did not change (a false green); or computing keys is no faster than 67 s. The proposal's own signals cover both.

**Findings.**
1. **Blocking: "one rule set" is not yet specified.** `select_tests` (`test_graph.py:2054-2290`) applies rules that Part 1 does not name: setup roots and `pytest_plugins` registration, exported-name changes, removed imports and helpers, `broad_folders` triggers (line 2279) and opaque-file fallbacks. A plan author could omit one and pass the parity test. Replace the 2a sentence "`select BASE HEAD` keeps its two-tree form; a new test holds the two forms together" with: "`select BASE HEAD` keeps its two-tree form and calls the same key-entry functions on each tree. The plan lists each branch of `select_tests` with the key entry that carries it. For every planted case, the files `select` picks must be a subset of the files whose key changes; any extra key change is named in the plan." Add to Part 1: "A key also holds an entry for each of those branches."
2. **Blocking: the one question to the Maintainer omits its stakes.** Replace the question with: "With 'by name', a body edit leaves the owner's tests green though they never saw the new text, and only the author's memory closes that gap. With 'the graph', the same edit makes those tests stale and the next run reruns them. I have not counted how many Cairn tests that affects; 469 guard entries name whole Python files, so expect many."
3. Non-blocking: say the stored key is the one computed before the run, and the post-run key only decides drop or keep (Part 3).
4. Non-blocking: 2a lists `certify` among key users, yet Delivery says certification keeps snapshots. Name which. Also say which record wins when one test has a legacy and a keyed record (highest `seq`).
5. Non-blocking: what enters the key for a guarded Markdown file with no promise block is unstated; use its blob ID.

**Cuttable.** The Costs paragraph repeats Delivery.

**Elapsed**: about 4 minutes (read-only probes).
**Tokens**: unknown.
**Not covered**: tests, runs and profiling; the 3.12 versus 3.13 dump claim; the 827-pair count; the Python `select` rules past line 2290; `graph_release.py` beyond lines 528 and 627.

## Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: bf3bd4b63d765ea1d116b366d026479e5acc91e9
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Steelman.** A result that names the hashes it rests on can be judged in a second and explained by name, as the strategy note's item 4 decides. The risk is a key narrower than the selector, which is a false green.

**Foundations.**
1. *Should this happen as framed?* Yes, if release decisions stay on committed bytes; today they ride on `board_report` (finding 1). -- `test_graph_run.py:3415`, `graph_release.py:821,831`.
2. *Best alternative.* Keys for `status` and run selection only, snapshots for every release decision. That is finding 1's fix, not a new design.
3. *What would show it wrong.* A planted edit that `select` picks while the key is unchanged, or a key change alone opening or closing a release gap.

**Findings.**
1. **Blocking: release must stay on snapshots.** `_release_verdict` passes `board_report`'s `selected` to `gap_reason`, so a keyed `board_report` silently moves receipts and the "newer matching run failed" check onto keys. In 2a replace "`status`, run selection and `certify`" with "`status`, run selection and plain `certify`". Add to "What stays": "`certify --release`, the spot check and `gap_reason` keep today's snapshot comparison, including the failure rule that holds unverified and guard-only differences (`test_graph_run.py:1100-1110`). A test shows a key change alone neither opens nor closes a release gap."
2. **Blocking: an old record can mask a newer keyed one.** Under "the graph", a pass with no key at body A stays green after a body edit to C, though a keyed run failed at B: the failure's key no longer matches, and today's selector ignores body edits. Add to "What stays": "A record with no key counts only while the same test file has no keyed record with a higher `seq`. If 2b is answered 'the graph', it also goes stale when a guarded owner's blob ID differs from its snapshot."
3. **Blocking: the comparison must cover added and removed entries.** Re-hashing only stored names misses a new `conftest.py` or plugin module, a deleted owner and a guard that resolves to nothing. After "compare it with the stored one" add: "The whole recomputed map is compared, names and hashes; an added, removed or unresolved entry is a mismatch." In Part 1 replace "enters the key as its blob ID" with "enters, as its blob ID, the key of every test file the selector would pick for it, and of every test file when it names none (`test_graph.py:2251-2259`)".
4. **Blocking: Part 3 must narrow one check only, and S1 understates it.** Today any write under the roots drops the run; after Part 3 a write to a file in no key is recorded, so a test writing a file another test reads unlisted (S5) leaves a result for changed content. Append to Part 3's second sentence: "Only the changed-path check of `_run_binding_refusal` narrows; its tracked-list, launched-test, graph-table and environment refusals stay, and each changed path in no key is named." Replace S1's second sentence with: "Part 3 records a run in which a test wrote a file outside every key; the run names that file."
5. **Blocking: `text_guards = false` narrows release evidence too**, because release uses the same selector. Add to Part 5: "A repository sets `false` only after each test file that names a data file in text without listing it (Cairn: 690 of 827 pairs, from the proposal's counts) has that file added to `Guards:` or recorded as unread, and after a measurement on modflow_tools (strategy note, step 5)."
6. Non-blocking: S4 is wrong for failure records: a mismatch clears a failure, so "more stale" is less safe there; finding 1 covers release. I agree with the usual review's finding 1.

**Elapsed**: about 3 minutes, measured from first to last command (read-only).
**Tokens**: unknown.
**Not covered**: tests, runs and planted cases; `merge_outcomes` moves under keys; old-format writers on a shared format-10 store; `test_graph_certify.py` (not read); selector rules before line 2225. Over 300 words: five blocking findings each need exact words.

## Response -- Claude Fable 5.2 (author) -- 2026-11-30

Both reviews are answered by exact replacement in the operative text. Every blocking finding is fixed with the reviewer's words.

**Usual review.**
1. **Fixed (blocking).** Part 2a now makes `select` call the same key-entry functions, has the plan list each `select_tests` branch with its key entry, and states parity as a subset. Part 1 names the other branches.
2. **Fixed (blocking).** The question to the Maintainer states what each answer costs.
3. **Fixed.** Part 3 says the stored key is the pre-run key.
4. **Fixed.** Plain `certify` uses keys; release decisions do not. A record with no key yields to a newer keyed record.
5. **Fixed.** A guarded Markdown file with no block enters the key as its blob ID.
Cut suggestion: the Costs paragraph no longer repeats Delivery.

**Security Review.**
1. **Fixed (blocking).** `certify --release`, the spot check and `gap_reason` stay on the snapshot comparison, with a test that a key change alone moves no release gap.
2. **Fixed (blocking).** An older record with no key cannot mask a newer keyed one.
3. **Fixed (blocking).** The whole map is compared; an unparseable file enters every key the selector would pick for it.
4. **Fixed (blocking).** Part 3 narrows only the changed-path check; S1 says what is newly recorded.
5. **Fixed (blocking).** Part 5 states what must hold before a repository turns `text_guards` off.
6. **Fixed.** S4 says a mismatch is the less safe side for a failure record.

Additions made for findings: usual 1, 2, 3, 5; Security 1 to 6. The text is about 2,000 words, over the 1,000-word target; each addition is a reviewer's exact words.

**Not checked.** I ran nothing. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "`select` picks exactly the test files whose key changes" is replaced by the subset rule (usual finding 1).
- "`certify` compares keys" is narrowed to plain `certify` (Security finding 1).

## The Maintainer's answer to part 2b -- chat, 2026-11-30

Scribed by Claude Fable 5.2. This answers the proposal's one question. It is not the Decision on the proposal, which is still owed.

> "We should use the graph--and do our best to disentangle the testing so that single edits don't capture so many tests."

The operative text now states part 2b as decided: the graph marks the edited owner's guarding tests stale; callers are untouched. Both readings were in front of both reviewers, so this adds no scope here. The second half of the answer is new scope for the promise-blocks proposal and is added there.

## Decision -- Maintainer (scribed by Claude Fable 5.2) -- 2026-11-30

**Tier**: heavy

**ACCEPTED.** Heavy tier, `usual + Security Review` done, plan review `required(Internal + Internal Security Review)`. On part 2b the Maintainer said in chat:

> "We should use the graph--and do our best to disentangle the testing so that single edits don't capture so many tests."

Asked then whether that was also the Decision to accept the whole proposal (heavy tier: results store promise-block hashes; `status` and selection compare them; a run drops only results whose hashes changed; Markdown promise blocks and a block report; a `text_guards` setting; release decisions unchanged), the Maintainer chose:

> "Accept (Recommended)"

**Elapsed**: unknown. **Tokens**: unknown.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-30-fold-the-tier-roster-into-the-graph.md`.
