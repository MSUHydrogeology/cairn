# Plan: Promise blocks for guarded files, plan 1 (the table, settings and guard changes)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-promise-blocks-for-guarded-files.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Build summary

Cairn gets one reviewed table of every whole-file guard, the settings and rule that go with it, and the guard changes that need no new promise block in a signed, engine, pinned or shipped file.

**Questions for the Maintainer.** The proposal can be planned, but plan 1 will barely reduce the most-shared guards. Measured on the Mac on 2026-11-30 with scratch copies of the four exemption tests below (counts may move by a few when C1 recounts):
- 132 of the 143 test files that guard anything are exempt under `dev/rules/protected-surfaces.md` > "Tests exempt from the promise-only cut"; 113 of them name a protected file in `Guards:`. Eight of the nine most-guarded files (`install.py`, `scaffold.py`, `upgrade.py`, `session.py`, `config.py`, `lockfile.py`, `git_read.py`, `security_manifest.py`) have no non-exempt guarding test. Of 373 file-and-test pairs on block-less files, 18 sit in non-exempt tests.
- Of 335 Python pairs, 293 never import a name from the file (assumed: they reach it through the installer's command), 34 import a name that has no block, 8 import only names that have one. Function blocks exist for 8 of 50 functions in `install.py`, 4 of 106 in `upgrade.py`, 3 of 94 in `session.py`, 0 of 87 in `git_read.py`. New blocks in `install/_scaffold/` functions change the AST baseline, so they wait for plan 2 and your re-anchor.
- 75 of the 143 guarding test files are in `frozen_files` of `tests/fixtures/gate_manifest.json`; editing one raises `FROZEN-MODIFIED` (`tests/_gate_manifest.py:794`). 66 are only in `ordinary_test_files` (a changed byte is a note, line 850). Two are in neither.

1. Keep the broad reading of "tests of the surfaces above" (any test whose `Guards:` names a protected file)? **Recommended: yes for plan 1.** It weakens nothing, the early Security Review tests it, and when plan 2 adds the engine blocks the same tests narrow to function guards, not drops.
2. Part 5's narrowing that needs a block first (outcome `FN-LATER` below) cannot happen in plan 1. May it move to plan 2? **Recommended: yes.** The accepted text assigns the guard changes to plan 1 and does not name plan 2 for them, so this needs your word. Without it the nine stay near 39, 37 and 29.

Terms. A *guard* is a `Guards:` entry. A *pair* is one guarded file with one guarding test file. The *table* is the appendix this plan creates. `lookup` and `select` are `dev/tools/test_graph.py` commands.

## Source proposal

Accepted 2026-11-30 (heavy): every file a test guards whole gets a promise block or loses or narrows its guard; `watched_distributions = []`; disentangle the most-shared guards. Delivery is two plans; this is plan 1: "the table (with part 5's columns), settings and rule; then the guard changes."

## Scope

Surfaces: a new appendix beside this plan; `pyproject.toml` (one value); `dev/rules/testing.md` (one sentence); `tests/test_test_graph_port.py` (one test); `Guards:` lists in test files. **Plan 1 does not**: add a promise block anywhere (not in a signed, engine, pinned or shipped file, and none in the three unsigned `dev/tools/test_graph_*.py` files either, which other plans are editing); edit a frozen test file; set `text_guards` or fill the store; edit any product file.

**Queued outcome, plan 2** (not opened): template and unsigned blocks with the install lock refreshed; store runs on three hosts; path text; signed Python blocks in the end-of-release signing; narrowing of `FN-LATER` rows once their blocks exist, and the table's frozen-test rows. Revives when this plan is archived; the signed blocks need the end-of-release signing prepared later; Markdown outside `templates/` waits for the stored-hash proposal's part 4.

**Reuse.** The table's script starts from the ignored scratch `dev/scratch/measure_guards-2026-11-30.py`, which calls `test_graph._build_index`, `_test_guards` and `_module_definitions`. Search for an existing test that counts whole-file guards: `git grep -l -F -e _test_guards -e fileGuards -- tests dev/tools` finds only `dev/tools/test_graph.py` and `test_graph_coverage.py` (a known positive), so none exists.

### Documentation / doctrine surface

`dev/rules/testing.md` only (C2). No change under `docs/methodology/`.

## Sequence

**Start condition.** Other plans edit the same files: `2026-11-28-whole-file-guards-and-run-limit.md` (`Guards:` lists), `2026-11-30-fold-the-tier-roster-into-the-graph.md` (moves `tests/tier_inventory.py`, edits `pyproject.toml`), `2026-11-30-the-graph-is-how-cairn-tests.md` and `2026-11-30-results-store-promise-block-hashes.md` (`tests/test_test_graph_port.py`, `testing.md`). C1 starts when the first three have committed their code chunks (`git log` and claims checked). One commit per chunk, by explicit paths; check `git status` and claims on each test path first. Interpreter: the `cairn` environment's Python 3.13.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | The table. Sonnet. | start condition | appendix; then the early Security Review |
| C2 | Setting, rule, new test. Sonnet. | C1 | one value, one sentence, one test |
| C3 | `Guards:` edits; measurement. Sonnet. | C2 and the early review ACCEPT | edited test files; measured counts |
| C4 | Closing runs. Sonnet. | C3 | graph results, Mac |
| C5 | Security Review of C2 to C4. A fresh agent on a larger model; edits nothing. | C4 | appended review |

**C1.** Create `dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-1--appendix.md`. It is a separate file because about 500 rows cannot sit in the plan, the reviewer must check them, and the sibling name lets `dev/tools/archive.py` archive it with the plan (the board's plain view skips it; `--json` lists it). A scratch script writes the rows; the file holds results and the commit measured. Every column below comes from the named source, never from reading; where a source cannot decide, the cell says `open`.

*Files table*, one row per guarded Python or Markdown file with no block (96 measured: 54 Python, 42 Markdown), plus `install/scaffold.py`, `templates/skills/session-start/SKILL.md` and `tests/security_manifest.py` (the other three of the nine), plus each tests-root helper and fixture file (29 `.py` helpers measured). Columns: kind (Python or Markdown; under `templates/` or not; the twin path, if byte-identical). Signed: `frozen` (in `frozen_files`), `cascade` (`cascade_mutable`), `ordinary` or `no`, from `tests/fixtures/gate_manifest.json`; `engine` if under `install/_scaffold/` or `install/scaffold.py`. Pinned: `shasum -a 256 <file>`, then `git grep -n -F -e <64 hex> -- . ':!dev/.cairn/cairn-lock.yml' ':!tests/fixtures/gate_manifest.json'`; each other holder is listed, and a holder that loads or checks the file is `pinned`. Measured: both copies of `git_read.py` (19 holders), `prose_diff.py` (2: both `exact_replace.py`), `skill_copy_receipts.py` (2: both `session.py`); `dev/ceremony-record.md` also names ceremony files, which I take to be a record, not a loader (not read). Help text: `__doc__` named in the file (AST); measured 10 of the 54. Blocks now: module block yes or no, and the functions with a `Promises:` block (`test_graph._promise_texts`). Guards today G: test files naming the file whole. Predicted after: `W + max N_f`, where W is the test files keeping the whole guard and N_f the test files naming function f.

*Pairs table*, one row per pair for every file above, and for every other guarded file of the eleven test files that each guard ten or more files (`tests/test_reference_scripts.py` 43, `test_board_json_contract.py` 17, `test_review_stance_in_shipped_files.py` 16, `test_security_stack.py` 16, `test_intents_tool.py` 16, `security/test_git_read_routes.py` 15, `test_scaffold_substrate.py` 14, `test_repin_ceremony.py` 13, `test_python_floor.py` 12, `test_engine_copy_fallback_contained.py` 10, `test_skills_upgrade.py` 10); about 512 pairs measured. Columns: test signed (as above). **Exempt**, true if any of X1 to X4: X1 its `Guards:` names a file on the protected-surfaces list (`install/scaffold.py`, `install/_scaffold/`, `tests/conftest.py`, `security_manifest.py`, `_ast_attest.py`, `_loader_proto.py`, `_gate_*`, `_oracle*`, the gate and AST fixtures, `lockfile.py`, any `templates/**/*.py`, `templates/core/gitattributes.txt`, `run_portable_security_sweeps.py` and its copy, both `session.py` copies); X2 it is in `SECURITY_FAMILY` or `validated_native_only_nodes()` of `tests/security_manifest.py`; X3 `git grep -l -F <its path> -- release install/SAFETY.md install/_scaffold/SECURITY_MUTATIONS.md templates` hits as a named guard; X4 its source holds `pytest.raises`, `SystemExit`, a nonzero return-code assertion, or a test name with `refus`, `hostile`, `reject`, `unsafe` or `negative`. When in doubt: exempt. **Receipt**, true if the test file is in `RELEASE_REQUIRED_FILES`, `release_excluded_files()` or `SECURITY_FAMILY`, matches a `release_only` pattern (`tests/test_tiers.json` today; `[tool.test_graph_roster]` after the roster plan), or its module docstring says "receipt". **Names**: functions of the file that the test imports or names (AST); whether it reads the file as a file; whether it runs it as a command.

*Outcome*, first match wins, in the proposal's and reviews' own words: a function guard "names the functions whose behavior the test asserts, reached through the entry point it calls; a function with no `Promises:` block gets one first, else the guard is advice only"; "a guard may stay whole only for (a) an exact file input, (b) an end-to-end test whose assertions span the file, or (c) an exempt test under S4"; S4 as rewritten by the Security Review: "A whole-file guard in an exempt test is never dropped outright. It is kept with a block, or replaced by function guards naming every function the test exercises in that file. A guard of a test that needs a release receipt is kept. Each drop row names how an edit to the file still makes the test stale, or says none."
1. Receipt true: `WHOLE-c`.
2. Exempt: `FN` only if the test's source names functions of the file, has no other route to the file (no file read, no command), and every named function already has a block; otherwise `WHOLE-c`. Never `DROP`.
3. Not exempt, test never names the file outside its docstring: `DROP`; stale-after: none.
4. Not exempt, names functions only: `FN` if all have blocks, else `FN-LATER` (guard stays whole until the block exists).
5. Not exempt, reads the file as a file: `WHOLE-a`; runs it as a command: `WHOLE-b`.
6. Anything else: `open`.
`FN` rows list the exact qualified names (form `install._scaffold.install.install_core`). Each `DROP` and `FN` row's stale-after cell says how an edit still makes the test stale (for `FN`: the named function's block, or a body edit to it) or `none`. Landing: `C3` if the test is not `frozen`; `waits (signing)` if it is; a file that needs a block gets `plan 2`. Pairs whose file is `pinned` take no file edit: they narrow or stay whole.

*Counts.* For each of the nine most-guarded files (`install.py` 39, `install/scaffold.py` 37, `upgrade.py` 29, `session.py` 19, `config.py` 18, `lockfile.py` 14, `session-start/SKILL.md` 13, `git_read.py` 11, `security_manifest.py` 10) and each helper: today and predicted after. For each of the eleven tests: files guarded today and after. Last section: the guarded files that cannot take a block (31 measured: data, YAML, shell; `WHOLE-a`) and any guard path that does not resolve (4 measured, for example `dev/measurement/pip-audit-closure-ratio.md`): fix the path.

*Early review point.* Before C3, a fresh agent on a larger model (not C1's author) does a Security Review of the table: every exempt, receipt, `DROP`, `FN` and `open` row, and the pin search rerun for all rows. Its pass is appended here, rechecks the numbers in the Questions, and ends ACCEPT or REVISE; C3 waits for it.

**C2.** (a) `pyproject.toml`: `watched_distributions = ["pytest"]` becomes `watched_distributions = []`, by exact replacement. The table hash is part of the environment fingerprint, so each host's next run first runs the canary (`tests/unit/test_merge_module.py`) once; the Mac in C4 (the implementer), Linux and Windows are board waits (owner: the Maintainer-side Cairn Developer session, which syncs the hosts). (b) `dev/rules/testing.md`: after "and name the corresponding path." (line 167, once in the file) add: " A file guarded whole also carries its own promise block (a `Promises:` list in a Python module docstring or a `promises:` comment in a Markdown file) that states what the guarding tests check." `Whole-file guard reasons:` stays; the two do different jobs. (c) In `tests/test_test_graph_port.py` (not in the gate manifest at all, and it already loads `load_config(ROOT / "dev/tools")`), add `test_a_whole_file_guard_names_a_file_with_a_promise_block`. Its first half is a negative control on a scratch tree: a guarded file with a block gives no finding, without one it is named. Its second half reads the real tree as the scratch script does and asserts (1) every whole-guarded Python or Markdown file without a block is in the constant `_WHOLE_GUARDS_AWAITING_BLOCKS` and (2) every entry of that constant still lacks a block and is still guarded whole. Starting contents: the Files table's block-less rows. C3's commits delete entries as guards go; plan 2 empties it and removes it.

**C3.** Edit only `Guards:` lists, their `Whole-file guard reasons:` lines and the constant, by exact replacement, for pairs landing at `C3`: `DROP` deletes the entry; `FN` swaps it for the qualified names. No product file, manifest or frozen test file is edited, and no test file is split. The proposed aim (no file's edit reruns more than ten test files, or the table says why) is recorded per file. At handoff run `python -B dev/tools/test_graph.py coverage BASE HEAD` and resolve incomplete comparisons. *Measurement:* in a scratch worktree at C3's commit (`git worktree add --detach`), for each of the nine files plant (i) a block edit (one word of a function's `Promises:` text), commit in the scratch worktree and run `python -B dev/tools/test_graph.py select HEAD~1 HEAD`; (ii) a body edit (a changed string literal inside the same function; a comment-only edit is invisible by design) and count both `select` and the rows containing `guard` in `lookup <qualified function>`. On a scratch copy today a block edit to `install_core` selects 47 files (39 whole-file guards plus 8 others); I did not measure a body edit. Record measured against predicted in the appendix, with any gap explained.

**C4.** From a clean detached worktree outside the repo at C3's commit: plain `pytest` on `tests/test_test_graph_port.py` (record command and result); `python -B dev/tools/test_graph.py coverage BASE HEAD`; then `python -B dev/tools/test_graph_run.py run --cross-platform --files <list>` for the test files whose `Guards:` changed plus the canary. Over ten files needs the Maintainer's approval in chat of "host: Mac; files: <list>" first. Linux and Windows are board waits as in C2.

**C5.** Reads the diff against the table: every edit is a `C3` row; no frozen test file or manifest changed (`git diff --name-only` against `frozen_files`); no `DROP` or `FN` in an exempt or receipt test without the early ACCEPT; each drop's stale-after cell holds. Plants: remove one block from a scratch copy and add one unlisted whole guard; the C2 test must fail each time.

## Acceptance criteria

- **C1.** The appendix holds both tables and the counts; each outcome cell is one of `DROP`, `FN`, `FN-LATER`, `WHOLE-a`, `WHOLE-b`, `WHOLE-c`, `open`, with its rule number; each of the 96 files has a first outcome; the pin search is rerun and its holders listed. The early review passes or lists findings.
- **C2.** `watched_distributions` is empty in the file; the sentence is present once; the new test passes under plain `pytest`, fails with a block removed from a scratch copy, and fails with a stale entry in the constant. It costs under 10 seconds (record the time) or is moved to read fewer files.
- **C3.** Every landed guard edit matches a table row; `coverage BASE HEAD` has no new unresolved token; measured and predicted counts sit side by side for the nine and the eleven. For each of the 17 non-exempt pairs outside frozen tests (18 measured) the row is applied or says why not.
- **C4.** Plain `pytest` result and the Mac graph result recorded; the canary ran once; Linux and Windows named as waiting.
- **C5.** One Security Review record: ACCEPT, or findings with exact words.

Tests: one new function (C2). Security preflight: S1 no new decision (the sentence adds a duty; the test reports); S2 the negative control above; S3 plain `pytest` on the named file, input every `Guards:` list; S4 the rule above; S5 not reached (`text_guards` is plan 2).

## Scope delta

**Scope delta**: preserved. Rows marked `FN-LATER` and `plan 2` are not removed: the table lists them as plan 2's work, and Question 2 asks the Maintainer to confirm that home.

## Verification

**Changed promises.** The whole-file guard rule in `dev/rules/testing.md` (owner: that file); the new test; each edited `Guards:` list (owner: that test file). No entry point or output of a product file changes. Prose gates on `testing.md` and the appendix: `claim_check.py` one file at a time (capture the exit code), `link_check.py`, `content_scan.py`.

**Signing list.** Plan 1 edits no frozen file and no manifest. Edited ordinary test files change only report-only notes (`UNPROTECTED-CHANGED`). Frozen test rows wait for the end-of-release signing; C1's table lists them. `pyproject.toml`, `testing.md` and `tests/test_test_graph_port.py` are in neither manifest list.

**Board waits** (owner: the Maintainer-side Cairn Developer session; none blocks finishing): Linux and Windows canary and changed-file results; the end-of-release signing for frozen rows.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`. I ran the measuring script and `select` and `lookup` once each on a scratch copy. The exempt count uses a scratch version of X1 to X4; I opened only some guard-and-test pairs (`test_reference_scripts.py`, `test_python_floor.py`, and the `install.py` guards by name list), not all 143 tests. I did not read `release/AST_BASELINE_RUNBOOK.md` or `dev/ceremony-record.md`, did not check that every pin holder refuses a mismatch, and did not measure a real body edit.

Proposed paths:
- `dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-1--appendix.md`

## The Maintainer's answer to the plan's questions -- chat, 2026-11-30

Scribed by Claude Fable 5.2 (Implementation), which put the question. The question: "Disentangling Cairn's most-shared guards needs promise blocks on engine functions and guard edits in 75 signed test files, so it cannot land without a signing. How should plan 1 proceed?" The options were: table first, then decide; aim for the step 2 signing; the end-of-release signing; settings only for now. The Maintainer chose:

> "Aim for the step 2 signing"

The option's description, as shown to the Maintainer: "Same table first, but commit now to landing the function blocks and guard edits before the step 2 signing is prepared. Step 2 then waits for this work and its AST re-anchor grows."

**What this changes.** The table still comes first, with its early Security Review. The narrowing that needs a new promise block (outcome `FN-LATER`) does not wait for the end-of-release signing: the function blocks in engine files and the guard edits in frozen test files land before the step 2 signing is prepared, and join its signing list and AST re-anchor. This replaces the accepted proposal's "Land them after the step 2 signing, in the end-of-release signing" for those edits. The author's question 1 (treat any test that guards a protected file as exempt, so nothing is dropped without the Security Review) was shown to the Maintainer with a recommendation of yes and was not objected to; it stands as the plan's reading unless a review changes it. The operative cells are revised by the plan's author in the next commit.
