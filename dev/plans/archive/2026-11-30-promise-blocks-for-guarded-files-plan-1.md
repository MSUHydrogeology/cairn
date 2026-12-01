# Plan: Promise blocks for guarded files, plan 1 (the table, settings and closing)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-promise-blocks-for-guarded-files.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Build summary

Cairn gets a measured table of every whole-file guard (done), the setting that stops watching pytest, one rule sentence, and a test that stops new whole-file guards on files with no promise block.

**Decided, and why the scope is small.** The Maintainer first chose "Aim for the step 2 signing", then, after the table (C1, commit `c50cafe1`) showed its effect, cut the plan: "Do option 1 now, and keep plan 1's cheap parts" (recorded at the end of this plan). The table's result, measured on the Mac at `4e4f34ba` and not hand-checked beyond a sample: of 528 pairs, 501 stay whole, 19 can narrow to functions, 7 are undecided and 1 can be dropped. So an edit to `install/_scaffold/install.py` would still rerun 38 or 39 test files, `install/scaffold.py` 37 and `install/_scaffold/upgrade.py` 29. The narrowing and block-writing chunks are cancelled; nothing is added to the step 2 signing. What remains is C2 (setting, sentence, test) and C5 (closing runs and a Security Review of C2's diff). Linux and Windows are board waits.

**Expected result.** No edit narrows in this plan: every `Guards:` list stays as it is, so the reruns above do not change. What changes is that a pytest version change no longer invalidates saved results (each host runs its canary once after the setting), and a new whole-file guard on a file with no promise block fails a test. Measured on the Mac with a scratch script, not a run of the graph.

**What would reduce `install.py` further (not in this plan).** Promise blocks on the helpers that own each asserted behavior, with each full-install test guarding the helper blocks it asserts rather than the whole file. That is a per-test reading job and belongs to a later decision by the Maintainer.

Terms. A *guard* is a `Guards:` entry. A *pair* is one guarded file with one guarding test file. The *table* is the appendix beside this plan.

## Source proposal

Accepted 2026-11-30 (heavy): every file a test guards whole gets a promise block or loses or narrows its guard; `watched_distributions = []`; disentangle the most-shared guards. Delivery is two plans; this is plan 1: "the table (with part 5's columns), settings and rule; then the guard changes." The Maintainer's plan change keeps the table, the setting, the rule and the test, and cancels the guard changes.

## Scope

Surfaces: the appendix (done); `pyproject.toml` (one value); `dev/rules/testing.md` (one sentence); `tests/test_test_graph_port.py` (one test). **Plan 1 does not**: write a promise block anywhere, edit any `Guards:` list, edit a manifest or the signing list, set `text_guards` or fill the store.

**Queued outcome, plan 2** (not opened): the module `Promises:` block for each file on the C2 list (each removes its list entry in the same commit), Markdown and template blocks with the install lock refreshed, the path-text setting (waits for the tool), the store fill on three hosts, and whatever narrowing of guards is still wanted from the appendix. Revives on the Maintainer's word; Markdown outside `templates/` waits for the stored-hash proposal's part 4.

**Reuse.** The test's real-tree half is modelled on the ignored scratch `dev/scratch/measure_guards-2026-11-30.py`, which calls `test_graph._build_index`, `_test_guards` and `_module_definitions`. Search for an existing test that counts whole-file guards: `git grep -l -F -e _test_guards -e fileGuards -- tests dev/tools` finds only `dev/tools/test_graph.py` and `test_graph_coverage.py` (a known positive), so none exists.

### Documentation / doctrine surface

`dev/rules/testing.md` (C2). No change under `docs/methodology/`.

## Sequence

**Start condition.** Other plans edit the same files: `2026-11-30-fold-the-tier-roster-into-the-graph.md` (edits `pyproject.toml`), `2026-11-30-the-graph-is-how-cairn-tests.md` and `2026-11-30-results-store-promise-block-hashes.md` (`tests/test_test_graph_port.py`, `testing.md`). C2 starts when they have committed their edits to those files (`git log` and claims checked). One commit per chunk, by explicit paths. Interpreter: the `cairn` environment's Python 3.13.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | The table. Done at `c50cafe1`. | - | `dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-1--appendix.md` |
| C2 | Setting, rule sentence, shrinking-list test. Sonnet. | start condition | one value, one sentence, one test |
| C5 | Closing runs (Sonnet), then Security Review of C2's diff (a fresh agent on a larger model; edits nothing). | C2 | graph results; appended review |

**C1 (done at commit `c50cafe1`, measured at `4e4f34ba`; the method below is the record of how the appendix was built).** Created `dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-1--appendix.md`. It is a separate file because about 500 rows cannot sit in the plan, the reviewer must check them, and the sibling name lets `dev/tools/archive.py` archive it with the plan (the board's plain view skips it; `--json` lists it). A scratch script writes the rows; the file holds results and the commit measured. Every column below comes from the named source, never from reading; where a source cannot decide, the cell says `open`.

*Files table*, one row per guarded Python or Markdown file with no block (96 measured: 54 Python, 42 Markdown), plus `install/scaffold.py`, `templates/skills/session-start/SKILL.md` and `tests/security_manifest.py` (the other three of the nine), plus each tests-root helper and fixture file (29 `.py` helpers measured). Columns: kind (Python or Markdown; under `templates/` or not; the twin path, if byte-identical). Signed: `frozen` (in `frozen_files`), `cascade` (`cascade_mutable`), `ordinary` or `no`, from `tests/fixtures/gate_manifest.json`; `engine` if under `install/_scaffold/` or `install/scaffold.py`. Pinned: `shasum -a 256 <file>`, then `git grep -n -F -e <64 hex> -- . ':!dev/.cairn/cairn-lock.yml' ':!tests/fixtures/gate_manifest.json'`; each other holder is listed, and a holder that loads or checks the file is `pinned`. Measured: both copies of `git_read.py` (19 holders), `prose_diff.py` (2: both `exact_replace.py`), `skill_copy_receipts.py` (2: both `session.py`); `dev/ceremony-record.md` also names ceremony files, which I take to be a record, not a loader (not read). Help text: `__doc__` named in the file (AST); measured 10 of the 54. Blocks now: module block yes or no, and the functions with a `Promises:` block (`test_graph._promise_texts`). Guards today G: test files naming the file whole. Predicted after: `W + max N_f`, where W is the test files keeping the whole guard and N_f the test files naming function f.

*Pairs table*, one row per pair for every file above, and for every other guarded file of the eleven test files that each guard ten or more files (`tests/test_reference_scripts.py` 43, `test_board_json_contract.py` 17, `test_review_stance_in_shipped_files.py` 16, `test_security_stack.py` 16, `test_intents_tool.py` 16, `security/test_git_read_routes.py` 15, `test_scaffold_substrate.py` 14, `test_repin_ceremony.py` 13, `test_python_floor.py` 12, `test_engine_copy_fallback_contained.py` 10, `test_skills_upgrade.py` 10); about 512 pairs measured. Columns: test signed (as above). **Exempt**, true if any of X1 to X4: X1 it asserts on a file on the protected-surfaces list, meaning it imports a function of that file, runs its refusal, or reads it as a file (a file name in `Guards:` alone is not X1; a pair exempt by X1 alone gets a one-line reason in its row). The protected surfaces are `install/scaffold.py`, `install/_scaffold/`, `tests/conftest.py`, `security_manifest.py`, `_ast_attest.py`, `_loader_proto.py`, `_gate_*`, `_oracle*`, the gate and AST fixtures, `lockfile.py`, any `templates/**/*.py`, `templates/core/gitattributes.txt`, `run_portable_security_sweeps.py` and its copy, both `session.py` copies; X2 it is in `SECURITY_FAMILY` or `validated_native_only_nodes()` of `tests/security_manifest.py`; X3 `git grep -l -F <its path> -- release install/SAFETY.md install/_scaffold/SECURITY_MUTATIONS.md templates` hits as a named guard; X4 its source holds `pytest.raises`, `SystemExit`, a nonzero return-code assertion, or a test name with `refus`, `hostile`, `reject`, `unsafe`, `negative`, `symlink`, `escape`, `outside`, `contain`, `travers`, `linked` or `tamper`, or an assertion that a path does not exist after the run. When in doubt: exempt. **Receipt**, true if the test file is in `RELEASE_REQUIRED_FILES`, `release_excluded_files()` or `SECURITY_FAMILY`, matches a `release_only` pattern (`tests/test_tiers.json` today; `[tool.test_graph_roster]` after the roster plan), or its module docstring says "receipt". **Refusals asserted** and **owner function of each**: for each refusal or hostile-state outcome the test asserts, the message literal or exception class it asserts on, and the one function of the guarded file whose body holds that literal or raises that class, found by AST; `none`, `none found` or `several` when it does not resolve to one. **Names**: functions of the file that the test imports or names (AST); whether it reads the file as a file; whether it runs it as a command. **Entry function**: the function the test really exercises. Name functions only when the test imports them, or when its argument list takes a one-handler route read from `install._scaffold.cli.main` (`cli.py:192` to `:203`): first argument `upgrade` goes to `install._scaffold.upgrade.cmd_upgrade`; `--manifest` to `format_manifest`; `--summary` to `format_profile_summary`. Any other install route (`--config` with `--target`; an argument list built at run time; several routes in one test) is `WHOLE-b`, with the reason in the row, unless the early reviewer's sample shows otherwise. Measured: 293 of 335 Python pairs reach the file without importing a name (assumed: through the command); 30 of the 39 `install.py` guards do.

*Outcome*, first match wins, in the proposal's and reviews' own words: a function guard "names the functions whose behavior the test asserts, reached through the entry point it calls; a function with no `Promises:` block gets one first, else the guard is advice only" (C3 writes the block, so this plan's guard is never advice only); "a guard may stay whole only for (a) an exact file input, (b) an end-to-end test whose assertions span the file, or (c) an exempt test under S4"; S4 as rewritten by the Security Review: "A whole-file guard in an exempt test is never dropped outright. It is kept with a block, or replaced by function guards naming every function the test exercises in that file. A guard of a test that needs a release receipt is kept. Each drop row names how an edit to the file still makes the test stale, or says none."
1. Receipt true: `WHOLE-c`.
2. Exempt: `FN` only if the named functions include the imported names, the entry handler and, for each refusal or hostile-state outcome the test asserts, the function that owns it (the one function whose body holds the asserted message literal or exception class, located by AST in the guarded file). A named function with no block is listed for C3 (`FN-NEW`, including every refusal owner without one); one with a block is `FN` only if that block states what the test asserts, else it is `FN-NEW` and C3 extends the block. If an asserted refusal has no literal, or matches no function or several, the row is `WHOLE-c`. A route that is not readable is `WHOLE-b`. None of the functions may lie in a twin, template or pinned file (else `WHOLE-c`). Never `DROP`; the stale-after cell of an exempt row is never `none`. Narrowing still goes through the early Security Review.
3. Not exempt, and the test neither imports a name of the file, reads it, nor reaches it through `main`, `install/scaffold.py` or a subprocess of either: `DROP`; stale-after: none. A test that reaches `install/scaffold.py` or `install/_scaffold/` by any route is never `DROP`. Rules are applied in order and no later rule overrides rule 3's last sentence or rule 2's "never `DROP`".
4. Not exempt, names or reaches functions only: `FN` or `FN-NEW` as in rule 2.
5. Not exempt, reads the file as a file: `WHOLE-a`; runs it as a command whose assertions span the file: `WHOLE-b`.
6. Anything else: `open`.
A file that some pair keeps whole (`WHOLE-*`) needs a module `Promises:` block; writing it is plan 2's work, and the file stays on the C2 list until then. `FN` and `FN-NEW` rows list exact qualified names (form `install._scaffold.install.install_core`). Each `DROP`, `FN` and `FN-NEW` row's stale-after cell says how an edit still makes the test stale (the named function's block, or a body edit to it) or `none`.

**C2.** (a) `pyproject.toml`: `watched_distributions = ["pytest"]` becomes `watched_distributions = []`, by exact replacement. The table hash is part of the environment fingerprint, so each host's next run first runs the canary (`tests/unit/test_merge_module.py`) once; the Mac in C5 (the implementer), Linux and Windows are board waits (owner: the Maintainer-side Cairn Developer session, which syncs the hosts). (b) `dev/rules/testing.md`: after "and name the corresponding path." (line 167, once in the file) add: " A file guarded whole also carries its own promise block (a `Promises:` list in a Python module docstring or a `promises:` comment in a Markdown file) that states what the guarding tests check." `Whole-file guard reasons:` stays; the two do different jobs. (c) In `tests/test_test_graph_port.py` (in neither manifest list, and it already loads `load_config(ROOT / "dev/tools")`), add `test_a_whole_file_guard_names_a_file_with_a_promise_block`. Its first half is a negative control on a scratch tree: a guarded file with a block gives no finding, without one it is named. Its second half reads the real tree and asserts (1) every whole-guarded Python or Markdown file without a block is in the constant `_WHOLE_GUARDS_AWAITING_BLOCKS`, so the test fails when a file not on the list is guarded whole without a block, and (2) every entry of that constant still lacks a block and is still guarded whole, so a stale entry fails. Starting contents: every Files table row (appendix) whose kind is `py` or `md` and whose `block` column starts `no` (96 rows), not the `needs block` column, which is `no` for three of them that are whole-guarded today. The list shrinks only in plan 2: it removes an entry in the same commit that adds the file's promise block (or removes its last whole guard) and deletes the constant when it is empty.

**C5.** *Closing runs.* From a clean detached worktree outside the repo at C2's commit: plain `pytest` on `tests/test_test_graph_port.py` (record command and result); `python -B dev/tools/test_graph.py coverage BASE HEAD`; then `python -B dev/tools/test_graph_run.py run --cross-platform --files <list>` for the files it names plus the canary. A list over ten files needs the Maintainer's approval in chat of "host: Mac; files: <list>" first. Linux and Windows are board waits as in C2. *Security Review.* Reads C2's diff: the setting, the sentence, the test and its two plants (remove one block from a scratch copy; add one unlisted whole guard; the test must fail each time). The reviewer says which appendix columns it read; the appendix was hand-checked only in part.

## Acceptance criteria

- **C1.** Done: the appendix exists at `c50cafe1`.
- **C2.** `watched_distributions` is empty; the sentence is present once; the new test passes under plain `pytest`, fails with a block removed from a scratch copy, fails with an unlisted whole guard, and fails with a stale entry. It runs in under 10 seconds (record the time) or reads fewer files.
- **C5.** Plain `pytest` and the Mac graph results are recorded and the canary ran once; Linux and Windows are named as waiting; one Security Review record: ACCEPT, or findings with exact words.

Tests: one new function (C2). Security preflight: S1 no new decision (the sentence adds a duty; the test reports); S2 the negative control; S3 plain `pytest` on the named file; S4 and S5 not reached (no guard changes, no `text_guards`).

## Scope delta

**Scope delta**: reduced by the Maintainer's word, 2026-11-30: "Do option 1 now, and keep plan 1's cheap parts". Removed units, each conceded by the Maintainer's plan change: C3 (function and module `Promises:` blocks) -- **disposition**: defer to plan 2 (module blocks) and to a later decision (function guards); C4 (the `Guards:` edits and the `select` measurement) -- **disposition**: defer to a later decision, with the table's 19, 7 and 1 rows as its list; the early Security Review of the table -- **disposition**: accept (it existed only to gate C3 and C4).

## Verification

**Changed promises.** The whole-file guard rule in `dev/rules/testing.md` (owner: that file); the new test (owner: `tests/test_test_graph_port.py`). No product file, `Guards:` list or manifest changes. Prose gates on `testing.md`: `claim_check.py` (capture the exit code), `link_check.py`, `content_scan.py`.

**Signing.** This plan adds nothing to the step 2 signing: `pyproject.toml`, `testing.md` and `tests/test_test_graph_port.py` are in neither `frozen_files` nor `ordinary_test_files`.

**Board waits** (owner: the Maintainer-side Cairn Developer session; none blocks finishing): Linux and Windows canary results.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`. The appendix's counts are the C1 script's, hand-checked in part. I did not read the 96 starting rows individually.

## The Maintainer's answer to the plan's questions -- chat, 2026-11-30

Scribed by Claude Fable 5.2 (Implementation), which put the question. The question: "Disentangling Cairn's most-shared guards needs promise blocks on engine functions and guard edits in 75 signed test files, so it cannot land without a signing. How should plan 1 proceed?" The options were: table first, then decide; aim for the step 2 signing; the end-of-release signing; settings only for now. The Maintainer chose:

> "Aim for the step 2 signing"

The option's description, as shown to the Maintainer: "Same table first, but commit now to landing the function blocks and guard edits before the step 2 signing is prepared. Step 2 then waits for this work and its AST re-anchor grows."

**What this changes.** The table still comes first, with its early Security Review. The narrowing that needs a new promise block (outcome `FN-LATER`) does not wait for the end-of-release signing: the function blocks in engine files and the guard edits in frozen test files land before the step 2 signing is prepared, and join its signing list and AST re-anchor. This replaces the accepted proposal's "Land them after the step 2 signing, in the end-of-release signing" for those edits. The author's question 1 (treat any test that guards a protected file as exempt, so nothing is dropped without the Security Review) was shown to the Maintainer with a recommendation of yes and was not objected to; it stands as the plan's reading unless a review changes it. The operative cells are revised by the plan's author in the next commit.

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 294326d0
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (3 blocking)
**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** The plan carries the accepted proposal and the Maintainer's "aim for the step 2 signing" in full, measures its starting point (143 test files, 335 pairs, 8 of 50 `install.py` functions with blocks), puts a human-checked table and an early Security Review before any signed edit, and makes every chunk a safe stop with a shrinking-list test.

**Foundations.** (1) Should it happen as framed? Yes, but the aim will not be met for the top files (finding 1). (2) Best alternative: the same plan with a narrower exemption rule. (3) What would show it wrong: C4's measurement shows an `install.py` body edit rerunning more than 25 files.

**Findings**

1. **Blocking. X1 makes every test of an engine file exempt, so the plan cannot reach the aim for `install.py`, `upgrade.py` or `scaffold.py`.** All 39 `install.py` guards name `install/_scaffold/install.py`, which is itself on the X1 list; rules 3 and 4 never apply. Rule 2 then leaves `FN` only when 3 or fewer functions are found. I read the dispatch (`cli.py:192` on): an install calls `install_core`, `install_skills`, `fan_out_skills`, `install_onboarding`, `install_modules`, `print_report`, `run_module_merge_pass`, `write_install_lockfile` and more, so every end-to-end install test is `WHOLE-b` or `WHOLE-c`. 9 of the 39 import a name; 30 reach it by command. Entry `main` lives in `cli.py`, not `install.py`. My estimate (a count of my reading, not a run): a body edit to any `install.py` helper reruns about 25 to 35 files (the whole guards, owned by the module block), the entry function `install_core` about as many (47 today), so narrowing mostly renames the fan-in. `upgrade.py` is different: the route is one function, `cmd_upgrade`, so its 29 tests narrow to it; an edit to `cmd_upgrade` still reruns about 29, and an edit to a helper reruns none, so the S4 stale-after cell is "none" for every such row. Closing words, three edits. (a) X1: "applies only when the test asserts on that surface (it imports a function of it, runs its refusal, or reads it as a file); a name in `Guards:` alone is not X1. A pair exempt by X1 alone gets a one-line reason in its row." (b) Rule 2: delete the cap of three; "a readable route with any number of named functions stays `FN`; unreadable is `WHOLE-b`." (c) Add to Acceptance C1: "the appendix states, per file of the nine, the predicted rerun count for a helper body edit and for an entry-function edit; where the aim of ten is missed, it says which tests stay wide and why (end-to-end installer tests)."
2. **Blocking. The AST claims are wrong in two ways.** `tests/_ast_attest.py` and `tests/test_ast_attest.py:86` cover only `install/_scaffold/*.py`; a docstring edit in `install/scaffold.py` changes no baseline (it is frozen, so `FROZEN-MODIFIED` applies). A function or class docstring digests with the node (`ast.dump`), so it changes the symbol; only module docstrings are exempt (`"Docstring"` key), as the plan says. But the plan calls every such change a "known-new item". The baseline holds 98 `FunctionDef` keys, including `install_core`, `_install_one`, `main`; a changed one is a CHANGED symbol, and the runbook allows self-service only for four, everything else a Maintainer-run correction. Only symbols in `scaffold_ast_known_new.json` (199 keys) are REKEYED review items. Closing words, in Verification (3): "the AST re-anchor list is `install/_scaffold/*.py` only: each changed function or class is CHANGED if its key is in the baseline and REKEYED if only in the known-new file; derive both by `_ast_attest._merge_current` and `_classify`, never by hand." Delete "or in `install/scaffold.py`" from the Build summary and C3.
3. **Blocking. C1 leaves the key decision to Sonnet.** "The install functions whose output the test asserts" has no mechanical test, so which tests are `FN` is a judgment per row. Closing words: "Name functions only when the test imports them, or when the argument list takes a one-handler route (`upgrade`, `--manifest`, `--summary`). Any other install route is `WHOLE-b`, unless the reviewer's sample shows otherwise."
4. **Non-blocking. Wording of an engine promise.** C3 words each promise "from the row"; the early review approves the function list, not the sentences. Add: "the early review approves the sentence of each promise in an engine file."
5. **Non-blocking. Split rule.** Right valve, but the limits (60 blocks, 100 tests) are unreferenced numbers; C1's threshold is fine. One commit per file in C3 (up to 36) works as docstring-only commits. Cut the "Why the work is large" second bullet and Reuse paragraph without losing an obligation.
6. **Author decisions.** Twins, pinned files and `config.py` consent are consistent with the proposal. The `config.py` caution is stricter than needed (`CASCADE-CHANGED` is a note, `_gate_manifest.py:883`); fine. The `frozen_files` (794), `ordinary_test_files` (850) and `FROZEN-MODIFIED` statements check out; no `install/_scaffold/` file is in `frozen_files`, so "20 frozen" means other files. The signing-list rule (end of C4) lacks the CHANGED class (finding 2) and the `cascade_mutable` baseline JSON, which `scaffold_ast_baseline.json` makes a cascade delta.

**Not covered.** Ran no test or graph command; sampled 6 of 39 guarding tests, not the table; did not read the proposal's three reviews; did not rerun the measuring script's counts. Over the word target (about 750) because three areas and nine questions were asked.

## Response -- Claude Sonnet 5.5 (author) -- 2026-11-30

All three blocking findings are fixed in the operative cells; each non-blocking one is answered. The Internal Security Review is still owed, so the status stays `awaiting-plan-review`.

1. **Blocking 1, fixed.** X1 now applies only when the test asserts on the protected file (imports a function of it, runs its refusal, or reads it as a file); a name in `Guards:` alone is not X1, and an X1-only pair gets a one-line reason. Rule 2 has no cap of three: a readable route stays `FN` with any number of functions, an unreadable one is `WHOLE-b`. C1's criteria now ask for the predicted rerun count per file of the nine, for a helper edit and for an entry-function edit, and for the tests that stay wide with the reason. The Build summary states the expected numbers as a reading of the code, not a run: an `upgrade.py` helper edit reruns none of 29, an edit to `cmd_upgrade` about 29, an `install.py` helper edit about 25 to 35 because the 30 full-install tests stay whole. A short paragraph names the lever not planned here. My earlier 132-of-143 count is marked superseded.
2. **Blocking 2, fixed.** The baseline covers `install/_scaffold/*.py` only; `install/scaffold.py` raises only `FROZEN-MODIFIED`; a changed symbol already in the baseline is CHANGED, only known-new symbols are REKEYED; the signing-list rule derives both by `_ast_attest._merge_current` and `_classify` and adds `scaffold_ast_baseline.json`. Corrected in the Build summary, C3 and Verification.
3. **Blocking 3, fixed.** The reviewer's mechanical rule replaces the judgment: functions are named only for imports or the one-handler routes `upgrade`, `--manifest`, `--summary`; any other install route is `WHOLE-b`.
4. **Non-blocking 4, applied.** The early review approves the sentence of each promise in an engine file before C3 commits it.
5. **Non-blocking 5, partly.** The split rule stays; its 60 and 100 are my estimates, not measured limits, and C1 may replace them. I did not cut the measured bullets because the Maintainer asked to keep the numbers; the superseded bullet is now short.
6. **Non-blocking 6, noted.** `config.py` caution kept (stricter than needed, harmless); "20 frozen" means files outside `install/_scaffold/`.

**Not checked.** I ran no test or graph command and did not rerun the measuring script; I did not read `tests/_ast_attest.py` or the runbook myself and rely on the reviewer's account of them; the expected rerun counts are the reviewer's reading.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

- X1 as "its `Guards:` names a protected file" is withdrawn (finding 1); so is the cap of three functions in rule 2.
- "A docstring edit in `install/scaffold.py` changes the AST baseline" and "every changed symbol is a known-new item" are withdrawn (finding 2).
- "The implementer names the install functions whose output the test asserts" is withdrawn (finding 3).
- The 132-of-143 exempt count is superseded; C1 recounts under the corrected rule.

## Internal Security Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: cd9062e1
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (2 blocking)
**Elapsed**: about 8 minutes by wall clock
**Tokens**: unknown

**Steelman.** The plan carries the proposal's three Security Review limits (pins, S4, scanner) and the AST corrections, and puts every row before an early Security Review.

**Narrowing loses security evidence (measured by reading; no test run).** `cmd_upgrade`'s block promises only dispatch and the dirty-tree and receipt checks (`upgrade.py:5089`). After narrowing, a body edit to `_refuse_if_linked` or `_contained_lockfile_path` makes no test stale, so `run`, `status` and `certify` stay green: `certify` reads records only (`test_graph_run.py:3457`), and release certification keeps receipts across body edits (`certifying-runs.md`). Still caught: the AST check flags the edit (both helpers are in the known-new file, so REKEYED; `test_ast_attest.py` is already red, so the flag hides among expected drift until the Maintainer's trace); the re-anchor runbook's step 4 runs the full suite by plain `pytest`; the release spot check reruns a random 10 percent. Not caught at all outside `install/_scaffold/`. Rule 2 also breaks S4, which requires "every function the test exercises".

1. **Blocking. Refusal owners.** Replace rule 2 with: "2. Exempt: `FN` only if the named functions include the imported names, the entry handler and, for each refusal or hostile-state outcome the test asserts, the function that owns it: the message literal or exception class the test asserts, located by AST in the guarded file; the one function containing it is named (`FN`, or `FN-NEW` for C3). If an asserted refusal has no literal, or matches no function or several, the row is `WHOLE-c`. Unreadable route: `WHOLE-b`. Never `DROP`; the stale-after cell of an exempt row is never `none`."
2. **Blocking. Rule 3 drops engine tests; X4 misses containment tests.** `test_agreement_retired.py:101` calls `main(["upgrade", ...])` and never names `upgrade.py` outside its docstring, so rule 3 (first match) drops it. Replace rule 3 with: "3. Not exempt, and the test neither imports a name of the file, reads it, nor reaches it through `main`, `scaffold.py` or a subprocess of either: `DROP`; stale-after: none. A test that reaches `install/scaffold.py` or `install/_scaffold/` by any route is never `DROP`." In X4, after "`negative`" add: "`symlink`, `escape`, `outside`, `contain`, `travers`, `linked` or `tamper`, or an assertion that a path does not exist after the run" (X1's "runs its refusal" then needs no judgment).
3. **Non-blocking. Block wording.** An `FN` row on an existing block needs that block to state what the test asserts, else C3 adds the promise or the row stays `WHOLE-*`. Per block, both reviews check: it names the refused input and the outcome (exit code, no write); each sentence maps to an assertion that fails if it is false. A narrow block hides no body edit from the owner's guards, but a behavior change under unchanged text reruns no callers.
4. **Non-blocking. Signing list.** Add to Verification (3): "and `tests/fixtures/scaffold_ast_known_new.json`, which is in `frozen_files`, for any REKEYED item."
5. **Non-blocking. Help text.** `cli.__doc__` is adopters' `--help` (`test_profile_grammar.py:743`). Replace the C3 help-text check with: "The ten `--help` module docstrings take no block in plan 1; their files stay on the C2 list."

**Checked.** No engine file is hash-pinned (search of three hashes found none; known positive `git_read.py`: 21 files); no `install/_scaffold` path is in the install lock; plan 1 writes no Markdown block; one commit per file is safe while pinned files and twins take no edit.

**Not covered.** Ran no test or graph command; did not read all 29 upgrade tests, `dev/rules/testing.md` in full, or the REANCHOR runbook's forward-baseline path. Over target (about 620 words) because two blocking findings need exact words.

## Response to the Internal Security Review -- Claude Sonnet 5.5 (author) -- 2026-11-30

Both blocking findings are fixed in the operative cells and the three non-blocking ones are applied, so both required plan reviews are answered. The status is `ready-to-implement`.

1. **Blocking 1, fixed.** Rule 2 now follows the reviewer's words: an exempt test's function guards include the imports, the entry handler and the owner of each asserted refusal, found by AST from the asserted message literal or exception class; no literal, no match or several matches gives `WHOLE-c`; the stale-after cell of an exempt row is never `none`. The pairs table gains columns for refusals asserted and the owner of each; C3 writes a block for each owner without one (a new kind of `FN-NEW`); the early review approves the wording; C1's criteria require every owner to be on the "Promises written" list. The Build summary now says a refusal helper edit reruns the tests that assert it (at most 22 of 29 for `upgrade.py` by a scratch word count, per helper unmeasured) and states what remains uncaught and what catches a wrongly narrowed guard.
2. **Blocking 2, fixed.** Rule 3 takes the reviewer's words: a test that reaches `install/scaffold.py` or `install/_scaffold/` by any route is never `DROP`, and the rule order cannot undo that. X4 gains the listed words and the "path does not exist after the run" form.
3. **Non-blocking 3, applied.** An `FN` on an existing block needs the block to state what the test asserts, else `FN-NEW`; a refusal owner's block names the refused input and outcome, and each sentence maps to an assertion.
4. **Non-blocking 4, applied.** `scaffold_ast_known_new.json` is in the signing-list rule.
5. **Non-blocking 5, applied.** The ten `--help` docstrings take no block in plan 1; their files stay on the C2 list.

**Not checked.** I ran no test or graph command. I did not read `upgrade.py`'s refusal helpers or the asserting tests, so the refusal-owner counts are a word-list estimate; I rely on the reviewer for the facts about `_refuse_if_linked`, the baseline and `test_agreement_retired.py`.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

- Rule 2's "named functions are the imports and the handler" is withdrawn (finding 1).
- Rule 3's unconditional `DROP` for a test that never names the file is withdrawn (finding 2).
- The C3 check of `--help` docstrings against the grammar test is withdrawn; those files take no block (finding 5).

## Plan change -- the Maintainer, chat, 2026-11-30 (scribed by Claude Fable 5.2)

**Why.** C1 is done (the appendix, commit `c50cafe1`). Its table shows the plan's narrowing would change almost nothing: of 528 pairs, 501 stay whole, 19 can narrow to functions, 7 are undecided and 1 can be dropped; an edit to `install/_scaffold/install.py` would still rerun 38 or 39 test files, `install/scaffold.py` 37 and `install/_scaffold/upgrade.py` 29. I put four options to the Maintainer: (1) run the tests in parallel, which the testing rule already allows; (2) finish plan 1 as scoped; (3) take the `upgrade.py` reading that ignores setup installs; (4) split the engine files into smaller modules, later. I recommended option 1, keeping "plan 1's cheap parts: the pytest setting, the rule sentence, and the test that stops new block-less guards", and dropping "the function-block and guard-edit chunks for 19 pairs". The Maintainer said:

> "Do option 1 now, and keep plan 1's cheap parts"

**Cancelled chunks.** C3 (function and module promise blocks) and C4 (the `Guards:` edits and the `select` measurement). The early Security Review at the end of C1 is cancelled too: it existed only to gate C3 and C4.

**Obligations that lapse** (their only source was a cancelled chunk): the early review of the table's exempt, drop and function-guard rows; the early review's approval of promise wording in engine functions; the promise-to-assertion records for C3; the AST CHANGED and REKEYED items and the frozen test files C3 and C4 would have added to the step 2 signing (none is made); the split rule; the measurement at the end of C4.

**Obligations that remain.** C1's appendix stays as the record; its 19 narrowable pairs, 7 undecided rows and 1 drop are not acted on. C2 as written: `watched_distributions = []`, the rule sentence in `dev/rules/testing.md`, and the shrinking-list test whose starting list comes from the appendix. C5: the closing runs, and the final Security Review, now of C2's diff alone. The board waits for Linux and Windows (each host runs its canary once after the setting changes). The tier stays heavy; the Maintainer did not lower it. The Maintainer's rule that a wholly guarded file needs a promise block is untouched: it is plan 2's work (the pointer paragraph), with the path-text setting and the store fill.

**New header values.** Status `revising-plan` until the amendment review below is answered, then `ready-to-implement`.

**The remaining scope does not alter a high-risk surface or widen a boundary**: one graph setting, one rule sentence, one test.

**Not part of this plan.** Option 1 is how graph runs are launched: `dev/rules/testing.md` already allows worker processes for a focused run (`run -n`). Option 4 would be its own proposal.

## Plan amendment review -- Claude Sonnet 5.5 (Reviewer, Internal) -- 2026-11-30

```
Reviewed commit: 98ddd73b
```

**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (2 blocking)
**Elapsed**: unknown
**Tokens**: unknown

**Answers.** (1) Every listed lapse had a cancelled chunk as its only source. Unlisted lapses, all non-blocking: the C3 `--help` check against `tests/test_profile_grammar.py`; the C4 repair of the four unresolved guard paths (appendix, "Guard paths that do not resolve"; leave them to plan 2); the "pinned and twin files take no edit" rule (nothing is edited); the Verification signing list and the "Maintainer's re-anchor and signing" board wait (this plan adds nothing to step 2). The appendix was never reviewed (its own "Not hand-checked: the other 511 pairs"); C2's real-tree assertions catch a wrong list, and the C5 review should say it read only the columns it used. (3) The remaining scope touches no protected surface: `pyproject.toml`, `testing.md` and `test_test_graph_port.py` are in neither `frozen_files` nor `ordinary_test_files`. A final heavy review of C2's diff is coherent: the setting changes when saved results stay valid. (4) Yes: the module-block duty is only a rule sentence and a list here, and the work is plan 2's.

**Findings**

1. **Blocking. The operative cells still order the cancelled work.** Strike: the Build summary's first paragraph from "and, before the step 2 signing" to the end, the "Decided" cost clause (from "Cost:"), the "Size." paragraph and "Expected result" ("After this plan an edit ... reruns none" is false; say "no edit narrows in this plan"); Scope surfaces "`Promises:` blocks ...; `Guards:` lists ..." and "Whatever C3 edits ..."; Sequence rows C3 and C4, the C1 "then the early Security Review", "Each commit in C3 and C4 is a safe stop", the "Early review point" paragraph, the paragraphs C3 and C4, C2(c) "Each C3 and C4 commit deletes the entries it resolves in the same commit" (replace: "Plan 2 deletes entries as it writes blocks"), C5 "at C4's commit" (replace "at C2's commit") and "Reads the diff against the table: every edit ... unless the early review ordered it" (replace "Reads C2's diff: the setting, the sentence, the test and its two plants"), the acceptance bullets C1's last sentence, C3 and C4, the Verification signing list, and Scope delta ("preserved ... move before it": replace "reduced by the Maintainer's word, 2026-11-30: C3 and C4 cancelled").
2. **Blocking. The starting list must be named.** Replace "Starting contents: the Files table's block-less rows" with: "Starting contents: every Files table row (appendix) whose kind is `py` or `md` and whose `block` column starts `no` (96 rows), not the `needs block` column, which is `no` for three of them that are whole-guarded today."

**Not covered.** Ran no test or graph command; did not re-read the appendix rows, only its column header, section list and one count.

## Response to the plan amendment review -- Claude Sonnet 5.5 (author) -- 2026-11-30

Both blocking findings are fixed in the operative cells, which now describe only C1 (done at `c50cafe1`), C2 and C5. The status is `ready-to-implement`. The Plan change, the reviews, the earlier responses and the Maintainer's answer are untouched.

1. **Blocking 1, fixed.** Struck from the operative cells: the "before the step 2 signing" scope and the "Decided" cost clause, the Size and old Expected-result paragraphs (replaced by "no edit narrows in this plan"), the Scope surfaces and "Whatever C3 edits", Sequence rows C3 and C4, the early review and its point paragraph, the C3 and C4 paragraphs, the "safe stop" line, C2(c)'s sentence about C3 and C4 deleting entries (now: plan 2 deletes entries as it writes blocks), C5's wording (now at C2's commit and C2's diff), the C1 criteria beyond "done", the C3 and C4 criteria, the signing list, and the "preserved" scope delta (now recorded as the Maintainer's reduction, with a disposition per removed unit). The table's result stays in the Build summary.
2. **Blocking 2, fixed.** C2's starting list is every Files table row whose kind is `py` or `md` and whose `block` column starts `no` (96 rows), not `needs block`; the list shrinks in plan 2, and the test fails for an unlisted whole guard without a block.
3. **Unlisted lapses, recorded.** Lapsed with their cancelled source (C3 or C4): the `--help` docstring check against `tests/test_profile_grammar.py`; the repair of the four guard paths that do not resolve; the "pinned and twin files take no edit" rule; the signing list and the board wait for the Maintainer's re-anchor and signing. The four paths are a real small defect and are not added to this plan; a separate item would fix them.

**Not checked.** I ran no test or graph command. I did not re-read the appendix rows; the 96-row count comes from its Files table columns.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

- Every commitment of C3 and C4 (blocks, guard edits, measurement, signing-list additions) and the early Security Review are withdrawn by the Maintainer's plan change; the response sections above remain as history.
- "Starting contents: the Files table's block-less rows" is replaced by the exact column rule (finding 2).
- The `--help` check, the unresolved-path repair, the pinned-and-twin rule and the step 2 signing wait lapse with C3 and C4 (finding 3).

<!-- claim-check-allow: tests/test_tiers.json -->

## Code Security Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

**Obligation**: Internal Security Review
**Verdict**: ACCEPT. No blocking findings.

```
Reviewed commit: 633fecf8b0f6861346702b041eb1675c144defda (diffs fda79bf4 and 0f0883b7)
```

**Foundations.** (1) It does what it claims. In a clean worktree the test passed in 2.4 s. Three plants each failed it: (a) dropping the `dev/PLANNING.md` entry gave "guarded whole with no promise block"; (b) listing `dev/tools/board.py`, which has a block, gave "listed, but now has a block"; (c) adding `dev/tools/run_portable_security_sweeps.py` to the `Guards:` list of `tests/test_consumer.py` gave "guarded whole". It reads files with the graph's own `_test_guards`, `_module_definitions` and `_read_document`. (2) Alternative: read only tracked files. (3) What would show it wrong: see the non-blocking findings below.

**Setting.** With an empty list, ordinary runs no longer put pytest's version in the fingerprint. They also no longer check that pytest was imported from its installation (`test_graph_environment.check_observation`, which has nothing left to check). Release certification is separate. It records `pytest` (`graph_release.py:229`) and checks its origin (`:404`), so no refusal is lost there. Each host's one canary is recorded as a wait (Verification).

**`0f0883b7`.** No evidence is lost. The file is untracked and ignored (`.gitignore:21`) and was removed by `390ea1d8`. `_CLOSURE_RATIO_RECORD` is never read (`git grep -F`, checked against `CAIRN_ROOT`). This review is the Security Review that the exempt test needs. However, `tests/test_security_stack.py` is frozen, so "adds nothing to the step 2 signing" is no longer exact. The file joins the many frozen files already changed.

**Rule.** The rule is placed as planned and leaves `Whole-file guard reasons:` intact. It says "carries" while 96 files still do not. Only Python and Markdown files are checked.

**Spot-check.** I checked eight entries: `install/_scaffold/__init__.py`, `install/_scaffold/layout_migration.py`, `templates/core/AGENTS.md`, `templates/modules/team-gated/architecture_review_template.md`, `tests/_ast_attest.py`, `tests/gauge.py`, `dev/PLANNING.md` and `dev/tools/meter.py`. Each is tracked, guarded whole and has no block. I used the guard and block results, not the appendix columns.

**Non-blocking.**
1. An empty `Promises:` heading counts as a block (planted: the entry went stale), but `_declared_input` refuses one. In plan 2, require non-empty text.
2. A `promises:` comment counts in any Markdown file, including files the selector does not read.
3. The test reads untracked files, so the problem `0f0883b7` fixed can return. A local test file or ignored target makes it fail on one host only (planted: an untracked test failed it). It fails loudly and never passes wrongly. Restricting it to `git ls-files` would close this.

**Not covered.** I did not test Windows or Linux, or read the appendix. Elapsed: 7 minutes. Tokens: unknown.

## Plan change -- the Maintainer, chat, 2026-11-30 (scribed by Claude Sonnet 5.5)

> "Finish the promise-blocks. That's just a good thing."

Finished. Its code landed at `fda79bf4`, `0f0883b7` and `3df29f75`; its code Security Review (`1b73d3ba`) found nothing blocking; four test files passed in a clean checkout (548 passed, 8 workers, Mac).


## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 14 before the archive commit (changed the plan or name it).
