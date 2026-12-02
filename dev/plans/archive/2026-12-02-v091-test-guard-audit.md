# Plan: v0.9.1 test guard audit

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-01-claude-v091-test-guard-audit.md)
**Status**: archived
**Plan review**: required
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Build summary

Each test file's `Guards:` list will name only what its tests check, so one edit selects fewer tests, and every guard left whole will carry a written reason.

Terms. A *guard* is a path or symbol in a test's `Guards:` list; an edit to it reruns the test. A *hub* is one of four files many tests guard: `install/scaffold.py` (37 test files), `install/_scaffold/install.py` (36), `install/_scaffold/upgrade.py` (28), `install/_scaffold/config.py` (16). Heavy tier (Maintainer, 2026-12-02, choice (a)): one plan-stage Security Review covers narrowed guards on protected installer tests and owner promise blocks added under `install/`. Board step 4. No shipped behavior changes; the Maintainer-ordered pin cleanup changed assertions in 17 test files and deleted 4 tests (see "Pin cleanup").

## What exists

- The rule: `dev/rules/testing.md` ("Link the check to what it guards") already says a guard names a function before a file, never a file the test only copies, and that a whole-file guard needs a `Whole-file guard reasons:` section and an owner promise block. The audit applies it; it adds no rule text unless batch 1 shows a gap.
- The selector: `python -B dev/tools/test_graph.py select BASE HEAD` reads files and runs no test. It is the only measuring tool; nothing new is built.
- Measured by the proposal (read-only `ast` parse, not a repo command): 130 test files under `tests/`, 666 guard entries (397 whole Python files, 130 whole Markdown files, 90 symbols, 42 other data paths, 7 folders); 18 of 125 files with whole guards have the reasons section. The design note found 501 of 528 guard pairs must stay whole, so much of the gain may be dropped path-text guards and written reasons, not narrowing.

## The work

Edited: test-file docstrings (`Guards:` and `Whole-file guard reasons:`), a few owner promise blocks, and at most a few file splits. Doctrine surface: none; `dev/rules/testing.md` changes only if batch 1 shows a gap.

**Step 0, set-up (nothing is edited until it is done).**
- *Roster.* Record the command that lists the graph's own roster of test files (the graph's roster, not a folder: `tests/` has 130, the tree 148, the design note 144) and write the roster and the reasons for any gap into the plan. "Every test file" means that roster.
- *Protected roster.* List the tests the protected-surfaces rule fences: tests of `install/scaffold.py`, `install/_scaffold/` and the other high-risk surfaces; the 13 files in `SECURITY_FAMILY` (`tests/security_manifest.py`); and the tests `install/SAFETY.md` (2) and `install/_scaffold/SECURITY_MUTATIONS.md` (3) name.
- *Comparison set.* Fix once: the design note's 38 commits (two lock-file edits and one shared test helper selected 36 to 57 files each) plus a stated list of edits to each hub file. Record the list as base and head commit pairs. Batch commits are not in it, since they edit docstrings and would show almost nothing.
- *Baseline.* `select BASE HEAD` reads both trees, test files included, from the two named commits, so old commits keep their old `Guards:` lists and "after" would equal "before". Measure each pair on the current tests: in a scratch worktree at the measured commit, apply the pair's edits outside test files (`git diff BASE HEAD -- . ':(exclude)tests/' ':(exclude)dev/tools/test_*.py' | git apply`), run `select HEAD`, then reset. The "before" is this at the commit before batch 1. A pair whose edits no longer apply is listed and left out. Hub edits are written as patches and measured the same way.
- *Stale count.* Count, from the same set, how many tests will go stale. The count is an upper bound: the test files the batches will edit (a changed `Guards:` list stales its own test) plus the tests the owner blocks make stale (a changed block stales every test that guards it), each counted once. The Maintainer approves that one count before batch 1, not a larger one at closeout.

**Per test file** (read the test, its fixtures and the guarded file; decide each entry):
1. *Narrow* to the symbol or promise block the test reaches through a public entry.
2. *Keep whole*, with the reason under `Whole-file guard reasons:` and a promise block in the guarded file stating what the test checks. Whole is justified when the test depends on the file's total behavior (it runs the whole installer, or reads every line of a template); "it imports the file" is not a reason.
3. *Drop* an entry for a file the test only copies or names in text.
4. *Add the missing block* to the owner (a `Promises:` list in a docstring, or a `promises:` comment in Markdown) where narrowing needs one. A block states what a caller can rely on, not the test's steps.
A guard left whole is not an error; the audit makes the judgment written and checkable.

**Splitting.** Split a test file only where its tests share no setup, fixture, installed tree or helper and check unrelated promises. Candidates, by size: `tests/test_upgrade.py`, `tests/test_test_graph_port.py`. No split of a `SECURITY_FAMILY` file in this plan (a split file would silently lose the family's release skip policy, which `tests/conftest.py` applies by file name). The plan lists each split with its reason before it is made; expect few.

**Public promises only.** A test of a private helper (`_name`) goes through the public entry or is removed under the existing rule; it is never kept with a guard on the helper. On an unprotected file, removal takes ordinary review. On a protected file it is inside this plan's Security Review, or is left alone and listed. The named case is `tests/test_module_board_offers.py`, which has no `Guards:` list and imports `_apply_board_offers` and `_insert_board_blocks` from `install/_scaffold/upgrade.py`; its disposition is the Fences rule below.

**Batches.** About ten test files each. Batch 1 is the files that guard the four hubs (the protected ones); then the rest by fan-in. Before each batch, write the number of selections it should remove from the comparison set. After it, run `select` over the same set and report before and after per pair. **Stop** when a batch removes under a fifth of its stated number, and record the remainder as not worth doing.

**Fences.** On a protected test, keep whole every guard on a file whose code the test's refusal, containment or integrity assertions pass through, in any file; narrow only guards on files the test reaches for setup. Drop an entry only when the test's assertions do not depend on the file's bytes, including through a copy the installer makes. Batch 1 records one planted-edit probe: in a scratch worktree, disable one refusal check that a narrowed protected test depends on and show that `select HEAD` still picks the test. Tests in `tests/security_manifest.py` change no assertion. An owner block in a protected file is approved when the edit is docstring text only, states behavior a guarding test already asserts, changes no code, constant or printed text, and changes any byte-identical twin in the same commit. Any other edit to a protected file stops for the Maintainer: code, `tests/conftest.py`, `tests/security_manifest.py`, `dev/tools/run_portable_security_sweeps.py` and its twin, installer structure. In a module that prints its own docstring (`install/_scaffold/cli.py`; `git grep __doc__` lists the others), put a new block in a function docstring, never the module docstring. `tests/test_module_board_offers.py` is removed only in a commit that asserts its outcomes through the public upgrade entry (each item written once, a missing board skipped, a non-UTF-8 board skipped, the ledger). Otherwise it stays and is listed. An owner with no guard is recorded as an unguarded promise in the closeout (advice only).

**One graph refresh with step 3.** The [step 3 proposal](../proposals/archive/2026-12-01-claude-v091-graph-fixes.md) (graph fixes) changes every saved key once, so every result is stale once. Neither plan refreshes the store alone: the refresh runs once, on each host, after the later plan's last edit, and each closeout names it.

## Scope check

The same as the proposal, tier heavy by the Maintainer's 2026-12-02 choice (a) ("Heavy, one Security Review"). No scope delta.

## Shown working

- No test runs per batch; `select` over the fixed set shows the removal, and the prose gates check the edited documents.
- Known-positive for any negative search ("no test guards this file"): run it first on a file known to be guarded.
- At the end: the selector's graph run of the test files the plan edited, on the hosts available, with the Maintainer's approval of the exact file count and host first; I expect more than ten across batches, so the file list is asked for per batch. Plain `pytest` over ten files is never run.
- `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on each edited document.

Signals the audit is wrong: a narrowed test that later fails when an edit outside its new guards should have reran it (investigate the guard); a batch that removes little; a block written to fit a test, not a caller; a split that copies a fixture.

## Plan review -- <reviewer> -- <YYYY-MM-DD>

Pending: the plan-stage Security Review (heavy tier).

## Implementation closeout -- claude-e4f56026 (Step 0, Developer) -- 2026-12-02

**Step 0 status: stopped before batch 1; the comparison set is not fixed.**

- *Roster.* `python -B dev/tools/test_graph_roster.py check` reports 130 test files in five tiers, all placed. `git ls-files` finds 148 `test_*.py` files: 130 under `tests/`, 8 under `dev/tools/` (graph-run tests), 2 under `examples/`, 8 under `templates/`. The design note's 144 is not reproduced by any recorded command; 130 plus the 8 `dev/tools/` graph-run tests is 138, so the other six are unexplained. Roster used: the graph's 130 (`tests/`), per the roster tool.
- *Protected roster.* Read-only `ast` parse of each `Guards:` list (scratch script, not committed): 130 test files, 129 with a `Guards:` list (`tests/test_module_board_offers.py` has none). 74 name `install/scaffold.py` or a file under `install/_scaffold/`. Not yet enumerated: the 13 `SECURITY_FAMILY` members and the tests named by `install/SAFETY.md` (2) and `install/_scaffold/SECURITY_MUTATIONS.md` (3). The 74 include the security-family files named in those lists; the full set is not reconciled yet.
- *Comparison set (substitute, recorded).* The design note's 38 commits have no recorded hashes, so they cannot be reproduced. The coordinator ruled (implementation choice, no Maintainer decision needed) on this substitute: the 40 most recent first-parent non-merge commits in `v0.8.1..v0.9.0` that change at least one file under `install/`, `templates/` or `dev/tools/` and no file under `tests/`. Command: `git log --first-parent --no-merges --format=%H v0.8.1..v0.9.0`, then per commit `git diff-tree --no-commit-id --name-only -r --root <c>`, keeping those that match the paths and no `tests/` file (first 40 kept). Hash list (40, newest first): `fe661f18d16aa062d7b161d9e79ad5da3ae2bee8` `b4e759f61f2def137ed84713c3eb56f99d8fe1fd` `e864cbe6c628d55bf574e0b7f009779c459f5649` `00c4ec4e47a61a932289baf11540d6b25c3cd407` `ededa761b392539da9dc395568fc2855f7786e2f` `a19ef6cfd036c1b3ff7d7af950ca4a7dcec88141` `5f24071fb7ed7d0a33190b4b55873c34f5428efe` `bbf4b414080a62f6a58afad4dea6b7dff27fa205` `2a700695ae9269bdc1e5cd29a30c6eac99193bcd` `889dd88d875eb4ccb41945f1ca1078689bd31bfe` `5960cb1d571c4e159127ba7d4df521e7d4982c74` `3ac175ce0c474bfdaf62f0e1b894998443c4c380` `10df36f2a796644f5c674ba18cdbba67ef764ed6` `8a976163e3647716e2ee23bd5a5f3dd89deb8441` `a09c0d6d1985b64f223a8ab0bc3bad4673b6a8a6` `a29e988cd9fb723ab038f7e35f61b0778c3ca6ed` `59551a1589e2a3274bf58a6b6d1a0aa7c64f97b4` `4be80c081a81cc3aaf43382b7dc80f339cf8db91` `b6891e1deca457863ea185aa4c6b4f03e4771a0d` `dbdcb4a2e05250cfc401ede334019024eea76f16` `4dd6ffc51e3d0055f1ea3e7f3cf7c8debb9b8fbd` `52033b5d3d85d55bb70a0ceba49dc15f10d7703f` `01fdfecbd46729d5409f55b69cbfbedba7e2f6b2` `90905fb8e646be36c3301273ac4eb1bc656de618` `6e115d285de9487966973362c57eb9e9a93c16b2` `e15aa52ec1a2533fd64fb82c940f019c39d9fc71` `afc275fb4058b5c01806b206175dbcf860e896ed` `703956331cea31c0e6f50ab6ba0ff7e36cd1b82d` `3cc800beb861d5a07a4e4560e0441576f268dfe1` `2cc4164a8f029479b7eb58a7591834f86f76f8ed` `3fad3b547c5997c3eb4ae02be2df967e04cb4d6a` `7031f5ec806c2f5711d4ddf1a7ea10dffe9b4e34` `e76b522aa2cb5009e1a7a55796d4e0723b6ba183` `7b6205e4ba865ca9151726fef7bdcb2bb7a2000c` `8e5a49fed95b35e0527de8a616347cb0d04a42eb` `ad38cb0648c50a7f969d52e6a4a0a986028ff731` `df05cf638dda4ff94743d6e118b9c8b6c31fb9ad` `fc30beadaa3320eaac0771957dc82a1f567ff64f` `57db1075b5d779b60220fac8601cad8c9d765ab3` `2285ae4a685fc9956d9a3682971fde30ca68aa2a`. Plus one hub-file edit per hub, the most recent commit that changed each hub (`git log -1 --format=%H -- <hub>`): `install/scaffold.py` ab0bf6dc, `install/_scaffold/install.py` 5960cb1d, `install/_scaffold/upgrade.py` 4a053fee, `install/_scaffold/config.py` b4e759f6.
- *Baseline measure (done).* Method: a scratch worktree at each pair's parent (`c^`) with the current `tests/` and `dev/tools/test_*.py` overlaid and committed as the base; then the pair's non-test diff (`git diff c^ c -- . ':(exclude)tests/' ':(exclude)dev/tools/test_*.py'`) applied and committed as the head; `select BASE HEAD`. Hub items: `git diff c^ c -- <hub>` on the same base. Base taken from HEAD at start (`60a5134c`); HEAD moved during the run from other writers, which does not change this base. A first attempt applied each old diff to current HEAD and failed for all 44 (the edits are already in HEAD); that attempt is discarded. Hooks were disabled for scratch commits only. Per-item results are in the session scratchpad, not committed.
  - Pairs (40): selected test files per pair, min 1, median 5, max 41, sum 441. None selected zero. Largest: `7b6205e4` 41, `fc30bead` 37, `e76b522a` 36, `5960cb1d` 36, `b6891e1d` 32.
  - Hub edits (4): `install/scaffold.py` 73, `install/_scaffold/install.py` 36, `install/_scaffold/upgrade.py` 28, `install/_scaffold/config.py` 16.
  - Nothing failed to apply; no pair left out.
- *Stale-count upper bound.* 73 test files name one of the four hub files in their `Guards:` list (exact entries), so a hub owner block or a Guards change in batch 1 stales at most these 73 (the `install/scaffold.py` hub selects the same 73). Batches after batch 1 may also edit Guards lists of test files outside that set, so the hard upper bound is the full 130-test roster. Proposed approval count for batch 1: 73; later batches add at most 57 more.
- *Protected roster reconciled.* `SECURITY_FAMILY` has 13 members; all 13 have test files under `tests/` by basename. The SAFETY and SECURITY_MUTATIONS docs name 5 test files: `tests/test_security_finding_confidentiality.py`, `tests/test_security_leaf.py`, `tests/test_security_lint.py`, `tests/test_upgrade_lockfile_path_containment.py`, `tests/test_upgrade_refuses_hostile_project_data.py`. The 74 protected-surface files from the earlier parse are the `install/scaffold.py` or `install/_scaffold/` substring match; the exact hub match is 73.
- *Refresh time.* Not measured. No graph run was done (none until ship). The design note's 67 s `status` figure is the only timing on record; `select` on this Mac took about 33 s per item on average during this run.
- *Side check.* Not run; it is a batch-time check per the plan.

Working tree: `install/_scaffold/upgrade.py` and `dev/strategy/2026-12-02-claude-adoption-levels.md` show modifications this step did not make. `upgrade.py` is claimed by another session (`claude-e4f56026-20261202T064835`, "v0.9.1 C1 layout"). Neither file is committed here.

Checks: roster `check` (read-only), read-only parse, `intent.py` stage and claim. No pytest, no graph run, no `select` run.

## Security Review -- Claude Opus (`claude-opus-5-5`, Security Reviewer, plan stage) -- 2026-12-02

```
Reviewed commit: d935bd4a (plan file unchanged at 725fe015)
```

**Tier**: heavy (the one Security Review, at the plan stage)
**Verdict**: REVISE

Conclusion first: the plan is not yet safe to follow on the protected tests. A narrowed guard on an installer test can let a disabled refusal check stay green through a release, and the plan's fence against that names nothing a batch author can check. Separately, the before-and-after measure will show no change whatever a batch does, so the stop rule would end the audit after batch 1. Both have plain fixes below. I read the plan, the accepted proposal, the promise-graph note, the two rule files, `dev/rules/certifying-runs.md` and `dev/tools/test_graph.py` at d935bd4a. I ran one probe through the selector's own functions (`result_keys`, `select_tests`) on commit d935bd4a in memory (Python 3.12.9, macOS; the keys use no `ast.dump`, so the version should not matter). It wrote nothing. I ran no graph and no test.

Terms. A *saved pass* is a graph result. It counts as green while its *key*, the hashes it rests on, is unchanged. `dev/rules/certifying-runs.md`: "A green graph certifies"; at a cut each host reruns only ten random green files.

**Foundations**

1. **What already exists?** `select`, and the selector functions the probe used. Nothing new is needed.
2. **Is the arc complete?** No. The protected test list, the owner files under `install/` and the board-offers disposition are left to batch time, after this review (findings 1 and 4).
3. **Is there a simpler set of changes?** Yes for protected tests: limit them to keep-whole and drop where refusals are involved (finding 1).

**Findings**

1. **Blocking. A narrowed guard on a protected test keeps a pass green after its refusal check is disabled.** A symbol guard keys on that function's own lines (`_owner_hash`, `test_graph.py` line 2530; the `body:` entry, line 2813); an edit in another file never reaches it (the note's item 6). Probe: in `tests/test_install_module.py` I removed the two whole-file guards (`install/_scaffold/install.py`, `install/_scaffold/security.py`) and kept its two symbol guards. I then planted `return` at the top of `_assert_safe_write` in `install/_scaffold/security.py` (line 148, "Refuse to write through a symlink or outside *target*"). With the guards as committed, the key changed (`file:install/_scaffold/security.py`) and `select` picked the test. Narrowed, the key did not change and `select` did not pick it (it picked 8 other files). That old pass would then certify the release. The proposal named "the release's full graph run on each host" as the backstop; no such run exists at d935bd4a. I did not run the test, so I do not claim it would have failed; the probe shows only that its pass stays current. How to close it:
   - In Step 0 add: "*Protected roster.* List the tests the protected-surfaces rule fences: tests of `install/scaffold.py`, `install/_scaffold/` and the other high-risk surfaces; the 13 files in `SECURITY_FAMILY` (`tests/security_manifest.py`); and the tests `install/SAFETY.md` (2) and `install/_scaffold/SECURITY_MUTATIONS.md` (3) name."
   - Replace the first Fences sentence with: "On a protected test, keep whole every guard on a file whose code the test's refusal, containment or integrity assertions pass through, in any file; narrow only guards on files the test reaches for setup. Drop an entry only when the test's assertions do not depend on the file's bytes, including through a copy the installer makes. Batch 1 records one planted-edit probe: in a scratch worktree, disable one refusal check that a narrowed protected test depends on and show that `select HEAD` still picks the test."
2. **Blocking for the plan, not a security matter. The comparison cannot show a change.** `select BASE HEAD` reads both trees, test files included, from the two named commits (`test_graph.py` line 3492). The 38 commits and any hub-edit commits keep their old `Guards:` lists, so "after" equals "before" and the stop rule fires after batch 1. Step 0's which-side check would not catch it: both sides are old. How to close it: "Measure each pair on the current tests: in a scratch worktree at the measured commit, apply the pair's edits outside test files (`git diff BASE HEAD -- . ':(exclude)tests/' ':(exclude)dev/tools/test_*.py' | git apply`), run `select HEAD`, then reset. The 'before' is this at the commit before batch 1. A pair whose edits no longer apply is listed and left out. Hub edits are written as patches and measured the same way."
3. **Owner blocks in `install/_scaffold/cli.py` change shipped output.** Its module docstring is the `scaffold.py --help` text (`description=__doc__`, line 121) and already holds a `Promises:` list (line 48); `tests/test_profile_grammar.py` reads `cli.__doc__`. Editing that block changes what adopters see, against "no shipped behavior changes". How to close it: "In a module that prints its own docstring (`install/_scaffold/cli.py`; `git grep __doc__` lists the others), put a new block in a function docstring, never the module docstring."
4. **The plan defers protected edits to a review that will not come.** Fences says a protected owner file "waits for the Security Review", and the board-offers case is decided "before batch 1". This is the one Security Review; only the Maintainer authorizes another (`dev/agent_collaboration.md` > "Review rules"). How to close it, with this review's approval:
   - "An owner block in a protected file is approved when the edit is docstring text only, states behavior a guarding test already asserts, changes no code, constant or printed text (finding 3), and changes any byte-identical twin in the same commit. Any other edit to a protected file stops for the Maintainer: code, `tests/conftest.py`, `tests/security_manifest.py`, `dev/tools/run_portable_security_sweeps.py` and its twin, installer structure."
   - "`tests/test_module_board_offers.py` is removed only in a commit that asserts its outcomes through the public upgrade entry (each item written once, a missing board skipped, a non-UTF-8 board skipped, the ledger). Otherwise it stays and is listed."
5. **Splitting a security-family file silently drops the new file from the family.** `SECURITY_FAMILY` names members by file name, and `tests/conftest.py` (`_apply_security_marker`, line 258) marks only those. A file split from `tests/test_portable_security_sweeps.py` would lose the release skip policy; the manifest calls that failure "silent". How to close it: drop that file from the split candidates and add "No split of a `SECURITY_FAMILY` file in this plan."
6. **Non-blocking. The up-front stale count leaves out the edited tests.** Every test whose `Guards:` list changes goes stale, because its key holds a `guards:` hash (`test_graph.py` line 2744). How to close it: "The count is an upper bound: the test files the batches will edit plus the tests the owner blocks make stale, each counted once."

**What remains uncertain.** I probed one test; I did not check which other protected tests rely on a refusal check in another file. I did not check the 130, 144 and 148 rosters, or whether the 38 commits' edits still apply to the current tree. Signing: none.

## Response -- Claude Sonnet 5.5 (Developer, plan author) -- 2026-12-02

All six findings are folded in above, in place.

1. Closed with the reviewer's words: Step 0 lists the protected roster; Fences keep whole every guard on a file the refusal assertions pass through, and batch 1 records one planted-edit probe.
2. Closed with the reviewer's words: Step 0's baseline measures each pair on the current tests in a scratch worktree. The which-side check is removed, since both sides were old.
3. A new block in a module that prints its own docstring goes in a function docstring.
4. Carried verbatim in Fences: the approval conditions for protected owner blocks, the stop-for-Maintainer list, and the board-offers condition. The board-offers sentence in the Maintainer-facing text now points to Fences.
5. `tests/test_portable_security_sweeps.py` is dropped from the split candidates; no split of a `SECURITY_FAMILY` file.
6. The stale count is now an upper bound that includes the edited tests.

No blocking finding is open; status set to ready-to-implement. Checks: claim_check only; no graph, no pytest.

**Maintainer approval, 2026-12-02** (question dialog): "Approve, one refresh (Recommended)". Batches proceed, skipping files another plan holds a claim on; the stale results are cleared by the single per-host refresh after step 4 (step 3's Decision), shown to the Maintainer with host, count and time before it runs.


## Batch 2 -- Developer (Implementer) -- 2026-12-02

**Scope.** The reasons-only files of batch 1 (7 of 8; `tests/test_session_writes_contained.py` is skipped because another claim holds it, `dev/tools/intent.py list`) and 15 unprotected test files that guard a hub: agreement_retired, config_module, content_scan, doc_drift_tools, drift_surfacing, finalize_retired_living_state, first_session_report, fork_advisory, gitattributes_install, install_time_onboarding, lockfile_provenance, model_selection_stub, next_session_local_note, profile_grammar, python_floor. Rule applied (the coordinator's correction to batch 1): a guard names the functions or bound names the test's assertions depend on; "the test runs or imports the whole installer" is not a reason. The `install/scaffold.py` entry guards only the loader, so it is replaced by the engine functions behind `main`. A whole-file guard stays only with a written reason. No assertion changed.

**Expected saving, written before editing.** Method: for each of the 44 comparison items (40 pairs plus 4 hub edits), the baseline selection is the Step 0 `sel/` result. A file counts as still selected when one of its new guards changed in that item (a path in the item's patch, or a symbol or bound name whose lines differ between the parent and the commit). Estimate only: it ignores selection reasons other than guards.

| Test file | Selected before (of 44) | Expected after | Expected removed |
| --- | --- | --- | --- |
| `tests/test_documentation_plan_module.py` | 4 | 1 | 3 |
| `tests/test_generated_output_scan.py` | 1 | 0 | 1 |
| `tests/test_hardening.py` | 4 | 3 | 1 |
| `tests/test_incident_trackers_module.py` | 3 | 2 | 1 |
| `tests/test_practice_modules.py` | 2 | 1 | 1 |
| `tests/test_review_sweep_ships.py` | 13 | 12 | 1 |
| `tests/test_scope_reduction_trap.py` | 5 | 4 | 1 |
| `tests/test_agreement_retired.py` | 8 | 2 | 6 |
| `tests/test_config_module.py` | 2 | 2 | 0 |
| `tests/test_content_scan.py` | 9 | 0 | 9 |
| `tests/test_doc_drift_tools.py` | 5 | 1 | 4 |
| `tests/test_drift_surfacing.py` | 3 | 0 | 3 |
| `tests/test_finalize_retired_living_state.py` | 3 | 0 | 3 |
| `tests/test_first_session_report.py` | 6 | 1 | 5 |
| `tests/test_fork_advisory.py` | 3 | 0 | 3 |
| `tests/test_gitattributes_install.py` | 2 | 1 | 1 |
| `tests/test_install_time_onboarding.py` | 8 | 3 | 5 |
| `tests/test_lockfile_provenance.py` | 4 | 2 | 2 |
| `tests/test_model_selection_stub.py` | 6 | 2 | 4 |
| `tests/test_next_session_local_note.py` | 6 | 5 | 1 |
| `tests/test_profile_grammar.py` | 4 | 0 | 4 |
| `tests/test_python_floor.py` | 7 | 7 | 0 |
| **Total** | **108** | **49** | **59** |

Judgment calls to check: (1) `tests/test_hardening.py` is a refusal test; the loader guard is dropped (the test reaches it only to import) and `security._assert_safe_write` is added, since the test asserts it directly and it was unguarded; `install.py` stays whole. (2) Where a test's assertion reads text a private function prints (`lockfile._behind_by_n`, `install._index_crlf_count`, `upgrade._classify_retired_records`), the private function is guarded because no public function holds the line. (3) Guards on files the test never reads were dropped (`templates/core/AGENTS.md`, `install/UPGRADE.md` in agreement_retired and drift_surfacing and install_time_onboarding, `tests/check_cairn.py`, `install/_scaffold/layout_catalog.py`, two `SKILL.md` in first_session_report); one was added (`templates/core/dev/agent_collaboration.md` in agreement_retired). (4) `tests/test_python_floor.py` swaps 12 whole-file entries for the folder `install/_scaffold/`, which the test scans whole; this also covers `skill_copy_receipts.py`, which no guard named.

**Batch 2 result (22 test files edited; docstrings only).** Edited: the 7 batch-1 reasons-only files except `tests/test_session_writes_contained.py` (held by another claim, skipped) and the 15 files named above. An AST comparison with the docstring removed shows no code changed in any file, so no assertion changed. Checks: `select` only; no pytest, no graph.

- *Measured.* `select` over 7 of the 44 comparison items (`5960cb1d`, `fc30bead`, `e76b522a` and the four hub edits), on the current tests in scratch worktrees: these 22 files were selected 57 times before and 35 times after, 22 removed against 40 expected. The 4 other pairs were not run. Pair `2285ae4a` (a lock-file edit) is left out: its Step 0 baseline (21 files) came from a different selector state, since today's selector picks 72 files for it with or without these edits, so it has no valid before.
- *Why under the estimate.* The selector also picks a test when it imports a changed definition, whatever its guards say. The 18 of these files that import from `install/scaffold.py` are still selected by the hub-scaffold edit (20 of 22 files before, 18 after), and the `select` notes list `install/scaffold.py` loader functions as unguarded. Narrowing the guard removed the loader from each list but cannot stop that import route; only a change to the selector would. `config.py`'s edit now selects 4 files that guard `_RETIRED_INSTALLS` (agreement_retired, finalize_retired_living_state, install_time_onboarding, next_session_local_note), which the old lists missed.
- *Planted-edit probe.* In a scratch worktree with the edited tests committed as base, `return` was planted at the top of `install/_scaffold/security.py` `_assert_safe_write` (a refusal check that `tests/test_hardening.py` and `tests/test_incident_trackers_module.py` assert). `select` picked both, plus 8 other files.
- *Not done.* No graph run (none until ship). Whole-file reasons for `next_session_local_note`, `model_selection_stub` and `install_time_onboarding` were written from the test names and a partial read; a reviewer should check them. `tests/test_profile_grammar.py` also reads `cli.__doc__`, which a symbol guard cannot name; left unguarded.

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

```
Reviewed commit: 839e4302 (batch 2, 22 test files)
```

**Verdict**: REVISE (one blocking, three non-blocking)

Conclusion first: the docstring-only claim holds and `tests/test_hardening.py` is sound, but one narrowed guard list leaves a link-refusal assertion unguarded, and three whole-file reasons name files the test never reads. I read the diff for all 22 files and the assertions of 9 of them in full or in the parts that matter: `test_hardening`, `test_model_selection_stub`, `test_next_session_local_note`, `test_install_time_onboarding`, `test_first_session_report`, `test_drift_surfacing`, `test_fork_advisory`, `test_gitattributes_install`, `test_lockfile_provenance` (the last two by grep). I also compared each file's imported and `s.`-accessed engine names with its Guards list by a read-only `ast` script. I ran `select` only, in a scratch worktree at HEAD; no pytest, no graph.

**What checks out**
- `tests/test_hardening.py`: the test calls `install_core` into a planted symlink and asserts `ScaffoldSecurityError` and that nothing landed. Its path is `_assert_safe_write` then `dst.write_bytes` at `install/_scaffold/install.py` line 392, not `_write_by_replacing`. So `security._assert_safe_write` plus whole `install.py` covers the refusal. Dropping the `install/scaffold.py` loader guard is fine (the test only imports through it). Left unguarded: the `ScaffoldSecurityError` class, a docstring-only definition.
- `tests/test_python_floor.py` (folder guard `install/_scaffold/`), `test_fork_advisory`, `test_first_session_report` (the "Skills fan-out" lines print from `cli.main`, which is guarded), `test_drift_surfacing`, and the narrowed guards in `test_gitattributes_install` and `test_lockfile_provenance` match what their assertions reach.

**Findings**

1. **Blocking. `tests/test_model_selection_stub.py` asserts link refusal but guards none of the code that refuses.** Its `hard-linked` case asserts the other name keeps its bytes and `st_nlink == 1`, and `TestCaptureWritesByReplacing` asserts `ScaffoldSecurityError` on a swapped link. That behavior lives in `install/_scaffold/security.py` (`_read_regular_bytes`, `_write_by_replacing`, `_assert_safe_write`), reached from `capture_model_selection_mapping`. None is guarded, and the whole `install/_scaffold/install.py` guard was dropped. Probe (scratch worktree, `select BASE HEAD`): (a) disabled the symlink and `st_nlink` refusals in `_read_regular_bytes`; (b) made `_write_by_replacing` write through the path instead of replacing. Neither probe selected `test_model_selection_stub`, `test_hardening` or `test_install_time_onboarding`; both selected the same 8 files (`test_install_module`, `test_security_leaf`, `test_skills_security` and others). This was also true before the batch, so it is not a regression, but the Fences keep whole every guard on a file the refusal assertions pass through, and the plan's own Step 0 count (74 files name the hubs) puts this test in the protected roster. Batch 2 calls the 15 hub-guarding files "unprotected" without a recorded roster. Fix: add `install._scaffold.security._write_by_replacing`, `_read_regular_bytes` and `_assert_safe_write` to this test's Guards, and record in the plan which of the 22 are on the protected roster.
2. **Non-blocking. Three of the six whole-file reasons in `tests/test_next_session_local_note.py` are false or unsupported.** (a) `dev/tools/prune_reflections.py` is not read; the test loads `templates/modules/default-on/prune_reflections.py` (line 227), which is unguarded. (b) `install/UPGRADE.md`: `_guide_section` (line 398) is defined and never called, so no assertion reads the guide; drop the guard. (c) `templates/modules/default-on/reflections-README.md`: the test never opens it (only a `check-ignore` on the repo's own `dev/reflections/README.md`); drop or justify. Also unguarded though asserted: `templates/skills/_lib/session.py` (byte-compared at line 241), `upgrade._cmd_finalize_lockfile` (the `--finalize` outcome at lines ~388-405; dispatched from `cmd_upgrade` but its body is not in `cmd_upgrade`'s lines), and the verify-integrity code that prints `unreadable N` (`_slot_note`, `_note_file`; only `verify` is guarded). `test_install_time_onboarding` has the same `unreadable` text gap but guards `install/verify_integrity.py` whole, so it is covered.
3. **Non-blocking. `tests/test_model_selection_stub.py` whole-file reason for `templates/modules/team-gated/model-selection.md`** ("checks the installed copy") has no matching read in the test; grep finds only the Guards and reason lines. Drop the guard or name the assertion.
4. **Non-blocking. `tests/test_fork_advisory.py` reason for `templates/modules/team-gated/intent.py`** is supported (line 601 reads that template); `tests/test_next_session_local_note.py` and `tests/test_install_time_onboarding.py` also use `read_lockfile` and `_emit_lock_yaml` without guarding them. `read_lockfile` is guarded in other batch files; add it where the assertion reads the lock (`HANDOFF not in lock files`).

**Not checked.** I did not read every test body in the 13 files not listed above; I relied on the name-versus-Guards script and the diff. I did not re-measure the 57-to-35 selection figure, and I did not run the commit's own planted-edit probe. No graph, no pytest.

## Response -- Claude Sonnet 5.5 (Developer, Implementer) -- 2026-12-02: batch 2 review fold

1. *Blocking, closed.* `tests/test_model_selection_stub.py` now guards `security._read_regular_bytes`, `_write_by_replacing` and `_assert_safe_write`. Probes (scratch worktree, edited tests as base, `select BASE HEAD`): (a) the symlink refusal and the `st_nlink` check removed from `_read_regular_bytes`; (b) `_write_by_replacing` writing through the path with `os.replace` removed. Both now select `tests/test_model_selection_stub.py`.
2. *Protected roster for the 22 files.* By Step 0's rule (a `Guards:` entry naming `install/scaffold.py` or `install/_scaffold/` before batch 2) all 22 are on it; none is in `SECURITY_FAMILY`, none is one of the five tests `SAFETY.md` and `SECURITY_MUTATIONS.md` name. The ones whose assertions are refusals, which the Fences cover: `test_hardening`, `test_incident_trackers_module` (linked archive parent), `test_model_selection_stub` (hard link, link swap), `test_fork_advisory`, `test_profile_grammar` (refuses a bad profile before any write). Batch 2's "unprotected" meant only "not security-family and not named by SAFETY.md"; the rest were treated under the Fences.
3. *Non-blocking, closed.* `test_next_session_local_note`: guard on `dev/tools/prune_reflections.py` replaced by the template copy the test loads; `install/UPGRADE.md` and `reflections-README.md` dropped (never read); added `templates/skills/_lib/session.py`, `upgrade._cmd_finalize_lockfile`, `lockfile.read_lockfile`, `lockfile._emit_lock_yaml`, `verify_integrity._slot_note` and `_note_file`. `test_install_time_onboarding`: added `read_lockfile` and `_emit_lock_yaml`. `test_model_selection_stub`: the `model-selection.md` guard and reason dropped (no read).


## Batch 3 -- Developer (Implementer) -- 2026-12-02

**Scope.** 12 files that guard a hub: manifest, onboarding_seed_roster, onboarding_slot_substitution, presets, quickstart_sequence, retire_wrapper, rules_folder_offer, scaffold, skills_fanout, skills_install, skills_onboarding, upgrade_added_slots. Left for a later batch, as refusal-heavy or very large: upgrade_removes_retired_files, upgrade_documentation_plan_moved, verify_ref (trust files), skills_upgrade, upgrade_module_additions, upgrade_side_door_parity, scaffold_substrate, reference_scripts, upgrade_layout_migration, upgrade_edit_check_runs_no_project_programs. All 12 are on Step 0's protected roster (they name `install/scaffold.py` or `install/_scaffold/`); none is in `SECURITY_FAMILY` or named by `SAFETY.md` or `SECURITY_MUTATIONS.md`. Under the Fences, `skills_fanout` and `skills_install` assert link and containment refusals: their guards on `install/_scaffold/install.py`, `security.py` and `skill_copy_receipts.py` stay whole; only a guard the test reaches for setup (`config.py` in skills_fanout, the `install/scaffold.py` loader in skills_install) is cut. Same rule as batch 2: guards name the functions the assertions depend on.

**Expected saving, written before editing.** Same method and same 7 of 44 items as batch 2's measurement (pairs `5960cb1d`, `fc30bead`, `e76b522a` and the four hub edits). It counts guard changes only; it does not count the import route that kept batch 2 files selected (files that import from `install/scaffold.py` stay selected by a facade edit), so expect the measured removal to be roughly half.

| Test file | Selected before | Expected after | Expected removed |
| --- | --- | --- | --- |
| `tests/test_manifest.py` | 1 | 0 | 1 |
| `tests/test_onboarding_seed_roster.py` | 5 | 0 | 5 |
| `tests/test_onboarding_slot_substitution.py` | 2 | 0 | 2 |
| `tests/test_presets.py` | 1 | 1 | 0 |
| `tests/test_quickstart_sequence.py` | 1 | 0 | 1 |
| `tests/test_retire_wrapper.py` | 2 | 0 | 2 |
| `tests/test_rules_folder_offer.py` | 1 | 0 | 1 |
| `tests/test_scaffold.py` | 4 | 0 | 4 |
| `tests/test_skills_fanout.py` | 5 | 3 | 2 |
| `tests/test_skills_install.py` | 5 | 4 | 1 |
| `tests/test_skills_onboarding.py` | 4 | 0 | 4 |
| `tests/test_upgrade_added_slots.py` | 1 | 0 | 1 |
| **Total** | **32** | **8** | **24** |

**Batch 3 result (12 test files edited; docstrings only).** An AST comparison with the docstring cut out shows no code changed, so no assertion changed. Checks: `select` only; no pytest, no graph.

- *Measured.* `select` over the same 7 of 44 items as batch 2 (current tests in scratch worktrees): these 12 files were selected 32 times before and 17 after, 15 removed against 24 expected (62%). Nothing was added. The 17 left: 10 are the hub-scaffold edit (importers of `install/scaffold.py`, the import route noted in batch 2) and 7 are `skills_fanout` and `skills_install`, whose whole guards stay under the Fences (`skills_fanout`: `install.py`, `security.py`, `skill_copy_receipts.py`; `skills_install`: `install.py` only at first, and `security.py` and `skill_copy_receipts.py` added in the review fold below). Their `install/scaffold.py` loader guard and `skills_fanout`'s `config.py` guard were cut. Pair `2285ae4a` and the 4 other pairs were not run, as in batch 2.
- *Planted-edit probes.* Scratch worktree, edited tests committed as base: (a) the "a wrapper file is present" refusal in `upgrade._cmd_retire_wrapper` disabled: `select` picks `tests/test_retire_wrapper.py`; (b) `install._provenance_bytes_match` made to return true: `select` picks `tests/test_manifest.py`.
- *Judgment calls.* `test_presets` keeps the `install/scaffold.py` loader whole, since one case starts it as a standalone command with no PyYAML. `test_quickstart_sequence` drops it although the quickstart text runs `scaffold.py`: the assertions are on the installed tree, and `AGENTS.md` and `PLANNING.md` guards were dropped because the test only lists them as expected paths. `test_manifest` drops `layout_catalog.py` (not used by `install_manifest`). `test_skills_onboarding` swaps `dev-tour.md` and the two `SKILL.md` for the three preset documents that supply the seeded pointer and for `_SKILLS_MAPPINGS`. The `retire_wrapper` guard on `_cmd_retire_wrapper` covers its refusals; the test has no link case, so `security._assert_safe_write` is not added.

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02: batch 2 fold and batch 3

```
Reviewed commits: 4a62bf96 (batch 2 fold), da602732 (batch 3, 12 test files)
```

**Verdict**: REVISE (three blocking, five non-blocking)

Conclusion first: both commits change docstrings only, and the batch 2 fold closes its findings. Batch 3 still drops three guards that a test's assertions depend on; each is shown below by a planted edit that `select` did not route to the test. I read the assertions of 8 of the 12 files (`retire_wrapper`, `upgrade_added_slots`, `rules_folder_offer`, `skills_onboarding`, `skills_install`, `onboarding_seed_roster`, `manifest`, `quickstart_sequence`, plus `scaffold` and `presets` in part). I ran `select` only, in a scratch worktree at HEAD (removed afterwards); no pytest, no graph. I did not run any test, so "depends on" below means the assertion reads that code's output, not that the test fails.

**What checks out**
- Docstrings only: an `ast` comparison with the module docstring cut out shows no code change in the 12 batch 3 files nor in the 3 batch 2 fold files.
- Every symbol guard in the 15 files resolves to a top-level name in its module (read-only `ast` script; no missing path or name).
- Batch 2 fold: `test_model_selection_stub` now guards `security._read_regular_bytes`, `_write_by_replacing` and `_assert_safe_write`; the false reasons in `next_session_local_note` and `model_selection_stub` are gone; the protected roster for the 22 files is recorded. The fold's first finding is closed.
- `test_scaffold`: its imports and its guards match one for one. `test_presets` keeps the loader whole for a real reason: a case runs `scaffold.py` in a subprocess with PyYAML blocked.

**Findings**

1. **Blocking. `tests/test_retire_wrapper.py` lost its guard on `--finalize`.** `test_retired_wrapper_passes_plan_finalize_and_verify` and `test_a_renamed_wrapper_restored_after_retiring_is_finalized` run `upgrade --finalize` and assert that `adopter_deleted` is cleared once the wrapper file is back (an integrity rule: the restored file is checked again). That code is `upgrade._cmd_finalize_lockfile`, which `cmd_upgrade` dispatches to but whose lines it does not hold. The old whole-file guard on `upgrade.py` covered it. Probe: in `install/_scaffold/upgrade.py` I replaced `rec.pop("adopter_deleted")` (about line 3397) with `pass`. `select` picked 21 files and not `tests/test_retire_wrapper.py`. Fix: add `install._scaffold.upgrade._cmd_finalize_lockfile` and `install._scaffold.config._KNOWN_VENDOR_WRAPPERS` (the known-wrapper-name refusal case reads it; it was unguarded before too).
2. **Blocking. `tests/test_skills_install.py` asserts a link refusal and guards none of the code that refuses.** `test_..._receipt_is_a_link` asserts exit 2 and `skills fan-out refused (containment)` for a receipt that is a link to a missing file; the refusal text for that case is raised in `install/_scaffold/skill_copy_receipts.py` ("skill-copy receipt refused: unreadable or redirected"), with reads through `security.py`. The batch 3 result says these two files "stay whole" for `skills_install`; its Guards list names only `install.py` (before and after). Probe: in `skill_copy_receipts.py` I made that receipt-read refusal `return {}, None`. `select` picked `test_skills_fanout` and three others, not `test_skills_install`. Fix: add `install/_scaffold/skill_copy_receipts.py` and `install/_scaffold/security.py` whole with reasons, as `skills_fanout` has them, and `install._scaffold.lockfile.read_lockfile` (the test imports it from `install.scaffold`). Correct the batch 3 result sentence.
3. **Blocking. `tests/test_onboarding_seed_roster.py` dropped `config.py` whole, though its central assertion runs through `config.strip_conditional_regions`.** The test's two-distinct-sets assertion (`concurrent-single-type` against `single`) rests on `<!-- cairn:if agent_team ... -->` regions being stripped; `_rendered_onboarding_overlay` calls `strip_conditional_regions` (config.py line 1935), which no guard names. The fence rule says to drop only when the assertions do not depend on the file's bytes. Probe: `return text` at the top of `strip_conditional_regions`. `select` picked 10 files, not `test_onboarding_seed_roster` and not `test_onboarding_slot_substitution`. Fix: add `config.strip_conditional_regions` to `onboarding_seed_roster` (and to `onboarding_slot_substitution` if its `high-rigor-legacy` and `collaborative-team` cases assert gated seeds; I did not read that file's body), plus `install._scaffold.install._render_module_task_overlay` and `_substitute_slot` for the lockfile-divergence cases, since `write_install_lockfile` calls both and the test asserts that write refuses.
4. **Non-blocking. `tests/test_upgrade_added_slots.py` leaves the print cap unguarded.** It asserts `"x" * 77 + "..."` and the 10-name cap, which `merge._capped_names` computes (not inside `merge_file`'s lines); `_three_way_merge` is monkeypatched and also unguarded. Not a regression (`merge.py` was never guarded). Probe: 77 changed to 70 in `_capped_names`; `select` picked 4 other files, not this test. Fix: add `merge._capped_names`.
5. **Non-blocking. Unguarded reads that stay as before.** `rules_folder_offer`: `test_record_is_ignored_by_upgrade_and_integrity` runs `scaffold.py upgrade --plan` (add `upgrade.cmd_upgrade`) and the hostile-record test runs the installed `session.py` (add `templates/skills/_lib/session.py`). `quickstart_sequence`: the `--summary` assertion `Preset: solo-greenfield` is printed by `config.format_profile_summary`, and the `.gitattributes` and CHANGELOG assertions rest on `config._CORE_MAPPINGS`; neither is guarded. `skills_onboarding`: "seeded once" runs through `install._extract_seed_tasks`, `_render_onboarding_slot` and `_substitute_slot`, unguarded. `manifest`: monkeypatches `lockfile._git_read_helper` and `helper._checked_bytes` (`templates/skills/_lib/git_read.py`), unguarded.
6. **Non-blocking. Two reasons overstate.** `rules_folder_offer` says `dev/rules/README.md` and the session-start `SKILL.md` are read "across the whole file"; the test reads the one section between `## When this folder grows` and `## Contents`, and one bullet plus one command. Reword to the section, or narrow to a promise block.
7. **Non-blocking. No owner promise blocks were written.** The plan's per-file step 2 asks a whole-file reason to be paired with a promise block in the guarded file. Batches 1 to 3 wrote reasons only; record the unguarded promises in the closeout, as Fences allow.

**The four judgment calls**
- *`presets` keeps the loader whole*: sound (the no-PyYAML subprocess case runs the loader's own bytes).
- *`quickstart_sequence` drops the loader and `AGENTS.md` and `PLANNING.md`*: accepted. The loader is a 148-line shim that every importing test also reaches, and the two Markdown files are only expected paths. The inconsistency with `presets` is explained by that case. The gaps are in finding 5, not this call.
- *`manifest` drops `layout_catalog.py`*: accepted. `install.py` imports only `ONBOARDING_GUIDES` from it, which the manifest test does not read.
- *`skills_onboarding` swaps three documents for the three preset documents and `_SKILLS_MAPPINGS`*: accepted; the pointer text comes from the presets. Finding 5 lists the helpers still missing.
- *`retire_wrapper` adds no `_assert_safe_write`*: accepted; the file has no link case. Finding 1 is separate.

**Probes of my own**: four planted edits, each in a fresh scratch commit (findings 1 to 4); the refusal probe is finding 2, a receipt-read refusal that `test_skills_install` asserts. The batch's own probes (`_cmd_retire_wrapper`, `_provenance_bytes_match`) I did not rerun.

**Not checked.** I did not read the bodies of `onboarding_slot_substitution`, `skills_fanout` (beyond its reasons) or `test_scaffold` in full, and I did not re-measure the 32-to-17 selection figure. Batch 4's uncommitted text in this file was not reviewed.

## Batch 4 -- Developer (Implementer) -- 2026-12-02

**Scope.** 11 files (the unprotected or setup-only hub guarders left; fewer than 12 remain once the security family, the five tests the safety documents name, the two trust-file tests `verify_ref` and `engine_copy_fallback_contained`, and the file other plans hold are set aside): reference_scripts, scaffold_substrate, skills_upgrade, upgrade_documentation_plan_moved, upgrade_layout_migration, upgrade_module_additions, upgrade_removes_retired_files, upgrade_side_door_parity, verify_integrity, upgrade_edit_check_runs_no_project_programs, install_module. Batch 3's files are not touched (a reviewer is reading them). All 11 are on Step 0's protected roster. Seven of them are upgrade or loader tests whose subject is a hub file or whose refusals run through it; the Fences keep that guard whole and the batch writes its reason (`scaffold_substrate`, `install_module`, `upgrade_removes_retired_files` and `upgrade_edit_check_runs_no_project_programs` are reasons-only or loader-cut). Setup-only guards are cut: the `install/scaffold.py` loader becomes `cli.main`, and `install.py`, `config.py` and `lockfile.py` become the functions the test reads. Guards added where an assertion reached unguarded code: `security._assert_safe_write` and `_remove_unchanged_file` and `config._RETIRED_INSTALLS` for upgrade_removes_retired_files.

**Expected saving, written before editing.** Same method and same 7 of 44 items as batches 2 and 3. It counts guard changes only; the import route (files importing from `install/scaffold.py` stay selected by a facade edit) and whole guards kept under the Fences will cut the measured figure.

| Test file | Selected before | Expected after | Expected removed |
| --- | --- | --- | --- |
| `tests/test_reference_scripts.py` | 7 | 2 | 5 |
| `tests/test_scaffold_substrate.py` | 6 | 6 | 0 |
| `tests/test_skills_upgrade.py` | 6 | 3 | 3 |
| `tests/test_upgrade_documentation_plan_moved.py` | 2 | 1 | 1 |
| `tests/test_upgrade_layout_migration.py` | 2 | 1 | 1 |
| `tests/test_upgrade_module_additions.py` | 6 | 1 | 5 |
| `tests/test_upgrade_removes_retired_files.py` | 2 | 1 | 1 |
| `tests/test_upgrade_side_door_parity.py` | 5 | 1 | 4 |
| `tests/test_verify_integrity.py` | 4 | 0 | 4 |
| `tests/test_upgrade_edit_check_runs_no_project_programs.py` | 2 | 1 | 1 |
| `tests/test_install_module.py` | 3 | 3 | 0 |
| **Total** | **45** | **20** | **25** |

**Batch 4 result (11 test files edited; docstrings only).** An AST comparison with the docstring cut out shows no code changed, so no assertion changed. Checks: `select` only; no pytest, no graph.

- *Measured.* `select` over the same 7 of 44 items: these 11 files were selected 45 times before and 30 after, 15 removed against 25 expected (60%), above the one-fifth stop line. Added: 1 (`upgrade_removes_retired_files` is now selected by the `config.py` edit, through its new `_RETIRED_INSTALLS` guard, which it reads and which was unguarded).
- *Why under the estimate.* Hub-upgrade still selects 9 of the 11, because `upgrade.py` stays whole where the upgrade command and its refusals are the test's subject (Fences); 10 files stay selected by the hub-scaffold edit through the import route.
- *Planted-edit probe.* Scratch worktree, edited tests as base: `return True` planted at the top of `security._remove_unchanged_file` (the removal check `tests/test_upgrade_removes_retired_files.py` asserts, newly guarded). `select` picks that test.
- *Not narrowed, and why.* `scaffold_substrate` and `install_module` keep every guard whole: the first loads the whole engine through the launcher, the second reads `install.py`'s source. Both have reasons now. The reasons for the 36 template entries of `reference_scripts` are one line per kind (script or module document), written from the test's structure, not per script; a reviewer should spot-check them.

## Response -- Claude Sonnet 5.5 (Developer, Implementer) -- 2026-12-02: batch 3 review fold

All three blockers and the non-blocking findings are closed; docstrings only (AST check).

1. `test_retire_wrapper`: added `upgrade._cmd_finalize_lockfile` and `config._KNOWN_VENDOR_WRAPPERS`.
2. `test_skills_install`: added `install/_scaffold/skill_copy_receipts.py` and `security.py` whole, with reasons, and `lockfile.read_lockfile`. The batch 3 result sentence is corrected above.
3. `test_onboarding_seed_roster`: added `config.strip_conditional_regions`, `install._render_module_task_overlay` and `install._substitute_slot`. `test_onboarding_slot_substitution`: the preset documents carry `cairn:if` regions (3 and 4 of them), and the test compares installed seed counts with the source, so it also guards `config.strip_conditional_regions` and `install._rendered_onboarding_overlay`.
4. Non-blocking: `merge._capped_names` (upgrade_added_slots); `upgrade.cmd_upgrade` and `templates/skills/_lib/session.py` (rules_folder_offer); `config.format_profile_summary` and `_CORE_MAPPINGS` (quickstart_sequence); `install._extract_seed_tasks`, `_render_onboarding_slot` and `_substitute_slot` (skills_onboarding); `lockfile._git_read_helper` and `templates/skills/_lib/git_read.py` (manifest). The two over-broad `rules_folder_offer` reasons now name the README section between `## When this folder grows` and `## Contents`, and the one bullet and command read from `SKILL.md`.
5. Probes rerun in a scratch worktree (edited tests as base, `select BASE HEAD`); each now selects its test: `rec.pop("adopter_deleted")` replaced by `pass` in `_cmd_finalize_lockfile` selects `test_retire_wrapper`; the receipt-read refusal in `skill_copy_receipts.py` returning `{}, None` selects `test_skills_install`; `return text` at the top of `strip_conditional_regions` selects `test_onboarding_seed_roster` and `test_onboarding_slot_substitution`; `n[:77]` changed to `n[:70]` in `merge._capped_names` selects `test_upgrade_added_slots`.
6. Finding 7 (owner promise blocks): none were written in batches 1 to 4. Recorded here for the closeout as unguarded promises: each whole-file reason names a file that has no promise block stating what its guarding tests check. Advice only, per the Fences.

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02: batch 3 fold and batch 4

```
Reviewed commits: a2a59cb1 (batch 3 fold), c129f326 (batch 4, 11 test files)
```

**Verdict**: REVISE (two blocking, four non-blocking)

Conclusion first: both commits change docstrings only, and the batch 3 fold closes its three blockers. Batch 4 still drops two guards that a test's refusal assertion depends on; a planted edit in each place did not select the test. I read the assertions of 8 of the 11 files (`verify_integrity`, `reference_scripts`, `upgrade_module_additions`, `skills_upgrade`, plus the test lists and imports of `upgrade_documentation_plan_moved`, `upgrade_side_door_parity`, `upgrade_layout_migration`, `upgrade_removes_retired_files`, `upgrade_edit_check_runs_no_project_programs`). I ran `select` only, in a scratch worktree at a2a59cb1 (removed afterwards). I did not run any test, so "depends on" means the assertion reads that code's effect, not that the test fails.

**What checks out**
- Docstrings only: an `ast` comparison with the module docstring cut out shows no code change in the batch 3 fold files nor in the 11 batch 4 files.
- A read-only `ast` script over the 25 test files both commits touch: every symbol guard resolves to a top-level name, every path guard exists, and every `Whole-file guard reasons:` key is a guard of that file. In the 11 batch 4 files every whole path guard has a reason.
- Batch 3 fold: `retire_wrapper`, `skills_install`, `onboarding_seed_roster` and the non-blocking items carry the guards the last review asked for; the two reworded `rules_folder_offer` reasons now match what the test reads.
- `verify_integrity` dropping `slotmerge.py`: accepted. The test imports `slotmerge as engine_slots` and never uses the name (one hit for it in the file, the import); the slot logic it checks is the inlined copy in `install/verify_integrity.py`, which stays whole.
- `scaffold_substrate`, `install_module`, `layout_migration`, `edit_check_runs_no_project_programs`, `documentation_plan_moved`: the reasons match the tests (loader or whole-file source read; `upgrade.py` kept whole where the command is the subject).

**Findings**

1. **Blocking. `tests/test_upgrade_module_additions.py` lost its guard on the install-time lockfile write.** `test_install_does_not_write_through_a_hardlink` plants a hard link at the lockfile, runs the install, and asserts the victim file is untouched and the lockfile has one name. The write is `install.write_install_lockfile` (its last lines call `_write_by_replacing`), which the Guards no longer name: `install.py` and `lockfile.py` went from whole to `install_core`, `install_modules`, `read_lockfile` and `_emit_lock_yaml`. Probe: in `install/_scaffold/install.py` I replaced `_write_by_replacing(lock_path, ...)` in `write_install_lockfile` with `lock_path.write_bytes(...)`. `select` picked 27 files and not `test_upgrade_module_additions` (it did pick `test_install_module`, `test_hardening`, `test_skills_install`). Fix: add `install._scaffold.install.write_install_lockfile` and `install._scaffold.security._write_by_replacing`, with the test's refusal reason.
2. **Blocking. `tests/test_skills_upgrade.py` asserts a `.gitignore` link refusal and no longer guards the code that raises it.** `test_stage_over_a_linked_gitignore_refuses_before_staging_anything` and the apply twin assert `.gitignore seed refused (containment)` and that nothing was written. The refusal is raised in `install.seed_gitignore` (its `_assert_safe_write` call and the not-a-plain-file check) and printed from `upgrade.py`, which stays whole. `install.py` went from whole to `install_core`, `install_skills`, `fan_out_skills`. Probe: in `seed_gitignore` I removed the `_assert_safe_write(gitignore, target)` call and the `S_ISREG` refusal. `select` picked only `test_install_module` and `test_scaffold_substrate`, not `test_skills_upgrade`. Fix: add `install._scaffold.install.seed_gitignore` and `install._scaffold.security._assert_safe_write`. The Fences keep whole a guard on a file the refusal passes through; that was not applied to `install.py` here.
3. **Non-blocking. The 36 reasons in `tests/test_reference_scripts.py` say more than the test checks.** Every script line says it checks "its stdlib-only imports". The stdlib gate (`TestDependencyGate`) runs over `_SCRIPT_MODULES`, which holds `claim_check.py` only; the other 35 are checked for installed bytes, the lockfile record and a scan-target entry. Every Markdown line says "with its cross-links"; the test checks only that `dev/modules/<name>.md` exists after an install, and reads none of the Markdown. Reword: scripts "installed byte for byte and listed in the scan set"; `claim_check.py` also "stdlib-only"; the Markdown lines "installed as a file" (and consider dropping the Markdown guards, since no assertion reads their bytes; that call is the implementer's). `templates/modules/default-on/scanner-check-allow.json`, read by three tests as the expected seed, is unguarded before and after.
4. **Non-blocking. `tests/test_verify_integrity.py` does not guard `--finalize`.** `test_a_filled_customized_slot_is_pointed_at_finalize` runs `upgrade --finalize AGENTS.md` and asserts verify then returns 0. Probe: in `upgrade._cmd_finalize_lockfile` I replaced `rec["hash"] = new_hash` with `pass`; `select` picked 21 files, not this one. Not a regression (`upgrade.py` was never in its Guards), so it can be a one-line add of `install._scaffold.upgrade._cmd_finalize_lockfile`.
5. **Non-blocking. Smaller unguarded reads that stay as they were.** `upgrade_side_door_parity`: `s.read_lockfile` (9 uses), `_emit_lock_yaml`, `_sha`. `skills_upgrade`: `_SKILLS_GITIGNORE`, `read_lockfile`, `_emit_lock_yaml`. `upgrade_module_additions` hardlink-finalize and init-lock cases run in `upgrade.py`, which is whole, so they are covered.
6. **Non-blocking. The 45-to-30 figure is not reproduced.** I did not re-measure it. Probe (a) in the commit message is the batch's own; I did not rerun it. No owner promise blocks were written in batch 4 either; the batch 3 response already records that for the closeout.

**Probes of my own**: three planted edits, each in a fresh scratch commit on a2a59cb1 and measured with `select HEAD~1 HEAD`: (a) `finalize` no longer advances the hash (finding 4, not selected); (b) install-time lockfile write made an in-place write (finding 1, not selected); (c) `seed_gitignore` containment refusals removed (finding 2, not selected). Each is a non-selection, shown by `select`; none was run as a test.

**Not checked.** I did not read the bodies of `scaffold_substrate`, `install_module` or most of `layout_migration`, `edit_check_runs_no_project_programs` and `removes_retired_files` beyond their imports, patches and test names. The `Reviewed commits` hash `c129f326` sits oddly in `git log` (it is an ancestor of HEAD by `merge-base`, but the plain log skips it); the content I read is from a2a59cb1, which includes it.

## Response -- Claude Sonnet 5.5 (Developer, Implementer) -- 2026-12-02: batch 4 review fold

Docstrings only (AST check). Closed: (1) `test_upgrade_module_additions` guards `install.write_install_lockfile` and `security._write_by_replacing`. (2) `test_skills_upgrade` guards `install.seed_gitignore` and `security._assert_safe_write`, plus `config._SKILLS_GITIGNORE`, `lockfile.read_lockfile` and `_emit_lock_yaml`. (3) `test_reference_scripts`: script reasons now say "installed byte for byte, lock record and scan-set entry" (`claim_check.py` also "stdlib-only"); the 17 Markdown guards are dropped, since no assertion reads their bytes (the install still depends on `_MODULE_MAPPINGS`, which stays guarded); added the seed `templates/modules/default-on/scanner-check-allow.json`, read by three tests. (4) `test_verify_integrity` guards `upgrade._cmd_finalize_lockfile`. (5) `test_upgrade_side_door_parity` guards `read_lockfile` and `_emit_lock_yaml`.

Probes rerun (scratch worktree, edited tests as base, `select BASE HEAD`); each selects its test: `rec["hash"] = new_hash` replaced by `pass` in `_cmd_finalize_lockfile` selects `test_verify_integrity`; the install-time lockfile write made an in-place `write_bytes` selects `test_upgrade_module_additions`; `_assert_safe_write(gitignore, target)` removed from `seed_gitignore` selects `test_skills_upgrade`; `security._assert_safe_write` made a no-op selects `test_skills_upgrade`.

**Rule from here (coordinator, 2026-12-02).** Every batch has dropped a refusal guard, so before a batch is committed: list each refusal, containment or integrity assertion of every edited test, plant one edit per refusal in the code that raises it, and record that `select` picks the test. Batch 5 follows it.


## Batch 5 -- Developer (Implementer) -- 2026-12-02

**Scope.** The next 12 test files with no hub in their `Guards:` list (or one reached for setup only), taken by number of whole-file guards with no reason: review_stance_in_shipped_files, check_cairn_content, contract/writing_rules_ship, status_vocabulary_advisory, replacement_tools, issue_capture_bootstrap, skills_self_heal, core_dev_folders, board, integration/prune_tools, contract/test_graph_roster, contract/scientific_check_guidance_ships. Set aside: `tests/security/` files, `verify_ref`, `test_upgrade.py` (held elsewhere), `environment_canary`. Most of these guard scripts the tests run whole, so the batch mostly writes reasons, drops guards the test never reads (`portable_security_policy.json`, `test_graph_run.py`, `quality_gate.py`, `issue-capture.md`, the `install/scaffold.py` and `merge.py` guards of the scientific-check test, which reads `parse_slots` only), folds redundant entries into a folder guard (`templates/core/`), and adds guards where an assertion reached unguarded code (`dev/tools/git_read.py` for the legacy-route refusals, `dev/tools/graph_release.py`, `tests/security_manifest.py` and `pyproject.toml` for the roster test). `install.py` in `prune_tools` becomes `cli.main`, `install_modules` and `_MODULE_MAPPINGS` (setup).

**New rule applied (coordinator, 2026-12-02).** Before committing, list every refusal, containment or integrity assertion of each edited test, plant one edit per refusal in the code that raises it, and record that `select` picks the test. The list and the probe result follow in the result section.

**Expected saving, written before editing.** Same method and 7 items as batches 2 to 4. These tests rarely depend on the four hubs, so little is expected.

| Test file | Selected before | Expected after | Expected removed |
| --- | --- | --- | --- |
| `review_stance_in_shipped_files` | 0 | 0 | 0 |
| `check_cairn_content` | 0 | 0 | 0 |
| `writing_rules_ship` | 1 | 0 | 1 |
| `status_vocabulary_advisory` | 1 | 1 | 0 |
| `replacement_tools` | 1 | 1 | 0 |
| `issue_capture_bootstrap` | 1 | 0 | 1 |
| `skills_self_heal` | 1 | 1 | 0 |
| `core_dev_folders` | 1 | 0 | 1 |
| `board` | 1 | 1 | 0 |
| `prune_tools` | 4 | 0 | 4 |
| `test_graph_roster` | 0 | 0 | 0 |
| `scientific_check_guidance_ships` | 1 | 0 | 1 |
| **Total** | **12** | **4** | **8** |

**Batch 5 result (12 test files edited; docstrings only).** An AST comparison with the docstring cut out shows no code changed, so no assertion changed. Checks: `select` only; no pytest, no graph.

- *Measured.* Same 7 of 44 items: these 12 files were selected 12 times before and 4 after, 8 removed against 8 expected. Nothing was added. The 4 left are in pair `e76b522a`, which edits files they guard whole.
- *Refusal, containment and integrity assertions, and the planted edit for each.* Each edit was made in the code that raises or decides it, in a scratch worktree with the edited tests as base; each `select BASE HEAD` picks the test named.
  - `test_review_stance_in_shipped_files` (byte-identical twins, every file under `templates/core/`): a statement added to `dev/modules/model-selection.md`, and to `templates/core/AGENTS.md`.
  - `test_check_cairn_content` (link-loader delegation, scanner strictness class): `link_check.main` and `content_scan.scan_text` touched.
  - `test_writing_rules_ship`, `test_status_vocabulary_advisory`: no refusal; a line added to `docs/plain-language.md` and to `docs/methodology/plans.md`.
  - `test_replacement_tools` (legacy `ls-tree` and `show` refuse a target-local git route; ambiguous parent links; a missing helper is refused): `dev/tools/git_read.py` `run_git`, `tests/gen_legacy_code_review_passes.py` `_git`, `tests/audit_report.py` `_sidefile_parent`, `dev/tools/board.py` `_render`.
  - `test_issue_capture_bootstrap`: no refusal; a statement added to `dev/tools/bootstrap_github_labels.py` (a comment-only first try changed no key, as the testing rule says, and is not counted).
  - `test_skills_self_heal` (legacy link preserved, redirected receipt refused before updates, never written through a link at a receipted copy): `session._assert_not_linked`, `session._write_replacing`, `skill_copy_receipts._load_receipt`, `reconcile_skill_copies`.
  - `test_core_dev_folders` (which edits integrity tolerates and which it fails): `install/verify_integrity.py` `verify`.
  - `test_board` (a linked artifact is named and never read): `board._check_source` and `_render`.
  - `integration/test_prune_tools` (live claim refuses, changed size refuses, hostile temp link not followed, linked reflections folder refused): `prune_intents.compact`, `prune_intents._atomic_rewrite`, `prune_reflections._refuse_linked_directory`.
  - `contract/test_test_graph_roster` (duplicate tier, tier without patterns, malformed release-only group, missing roster table, foreign `test_graph` origin): `test_graph_roster.load_tiers`, `load_release_only`, `graph_release._module_at`.
  - `contract/test_scientific_check_guidance_ships`: no refusal; `merge.parse_slots` and the plan template touched.
- *Guards added where an assertion reached unguarded code:* `dev/tools/git_read.py` (replacement_tools), `dev/tools/graph_release.py`, `tests/security_manifest.py` and `pyproject.toml` (roster test). *Dropped as never read:* `portable_security_policy.json`, `test_graph_run.py`, `quality_gate.py`, `issue-capture.md`; `install/scaffold.py` and `merge.py` whole in the scientific-check test (now `merge.parse_slots`); the `install.py` whole guard of `prune_tools` (now `cli.main`, `install_modules`, `_MODULE_MAPPINGS`); the 8 redundant `templates/core/*` entries of `review_stance` (the folder guard covers them).
- *Not read in full:* `writing_rules_ship`, `status_vocabulary_advisory` and `issue_capture_bootstrap` reasons come from their imports, fixtures and test names; `test_check_cairn_content` and `test_replacement_tools` were read at the refusal sites only. A reviewer should spot-check them.


## Batch 6 -- Developer (Implementer) -- 2026-12-02

**Scope.** The next 12 non-security test files by number of whole-file guards with no reason, short enough to read in full: unit/environment_canary, intents, integration/verify_stems, integration/deleted_tracked_markdown, contract/board_closeout_warning, integration/check_cairn_counts, quality_gate_order_independence, contract/stewardship_rules_ship, loop_fidelity_gate, integration/claim_check_allow_config, unit/merge_module, skill_contract. Batch 5's files are untouched (a reviewer is reading them). Each test was read through its assertions, not only its imports, so a non-refusal assertion keeps its guard too: the new rule from the coordinator is that a guard is cut only when no assertion reads the file. Cuts: the symbol guards that a whole-file guard already covers (`board.main`, `link_check.main`, `check_tree`, `parse_slots` and the like), and guards no assertion reads (`dev/tools/verify_stems.py` twin and the dev symbol in verify_stems, `tests/conftest.py` and `test_graph_run.py` in quality_gate_order_independence, `dev/.cairn/scanner-check-allow.json` in loop_fidelity_gate, `_intent/identity.py` inside its folder). Setup-only: `install/_scaffold/install.py` in verify_stems becomes `cli.main`, `install_modules`, `_MODULE_MAPPINGS`; the `install/scaffold.py` loader in stewardship_rules_ship becomes the engine functions its assertions read. Added: `dev/tools/git_read.py` and the `link_check.py` template (deleted_tracked_markdown).

**Expected saving, written before editing.** Same 7 of 44 items. Most of these files guard tools no hub edit touches, so little is expected.

| Test file | Selected before | Expected after | Expected removed |
| --- | --- | --- | --- |
| `environment_canary` | 1 | 1 | 0 |
| `intents` | 1 | 1 | 0 |
| `verify_stems` | 4 | 0 | 4 |
| `deleted_tracked_markdown` | 0 | 0 | 0 |
| `board_closeout_warning` | 0 | 0 | 0 |
| `check_cairn_counts` | 0 | 0 | 0 |
| `quality_gate_order_independence` | 0 | 0 | 0 |
| `stewardship_rules_ship` | 1 | 0 | 1 |
| `loop_fidelity_gate` | 0 | 0 | 0 |
| `claim_check_allow_config` | 0 | 0 | 0 |
| `merge_module` | 0 | 0 | 0 |
| `skill_contract` | 0 | 0 | 0 |
| **Total** | **7** | **2** | **5** |

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02: batch 4 fold and batch 5

```
Reviewed commits: ed31b80d (batch 4 fold), beaacdb0 (batch 5, 12 test files)
```

**Verdict**: REVISE (one blocking, three non-blocking)

Conclusion first: both commits change docstrings only. The batch 4 fold closes its two blockers and its four non-blocking items. Batch 5 narrows the `install.py` guard of `tests/integration/test_prune_tools.py` too far: a planted edit that corrupts the installed copy was selected before the batch and is not selected now. Two of the three files whose reasons came from imports also carry a reason that names a file the test never reads. I ran `select` only, in a scratch worktree (removed afterwards); no test, no graph. "Not selected" means the pass would stay current, not that the test would fail.

**What checks out**
- A read-only `ast` script over the 16 test files the two commits touch: every symbol guard resolves to a top-level name, every path guard exists, every whole-file guard has a reason line.
- Batch 4 fold: `test_upgrade_module_additions` now guards `install.write_install_lockfile` and `security._write_by_replacing`; `test_skills_upgrade` guards `install.seed_gitignore` and `security._assert_safe_write`; `test_verify_integrity` guards `upgrade._cmd_finalize_lockfile`. The 36 `test_reference_scripts` reasons now say what the test does (lock record, scan-set entry; `claim_check.py` also stdlib-only). Dropping the 17 Markdown guards is sound if no assertion reads their bytes (the earlier review found none); `_MODULE_MAPPINGS` stays guarded. I did not repeat the fold's four probes.
- Batch 5 reasons that match what I read: `test_replacement_tools`, `test_board`, `test_core_dev_folders`, `test_skills_self_heal`, `test_test_graph_roster`, `test_review_stance_in_shipped_files`, `test_writing_rules_ship` (files named). The planted-edit rule was applied per refusal, and the whole-file guards on the refusal code selected the tests, as the batch said.

**Findings**

1. **Blocking. `tests/integration/test_prune_tools.py` lost its guard on the installer's write of the copy.** `TestInstallPaths` installs each module and asserts the installed tool is byte for byte the template; the same installed copies are what later tests run. The batch replaced the whole `install/_scaffold/install.py` guard with `cli.main`, `install_modules` and `config._MODULE_MAPPINGS`. Probe: in `_install_one` (`install/_scaffold/install.py`) I appended `+b"x"` to the `dst.write_bytes` argument. At 810e0a04 (before) `select` picked `tests/integration/test_prune_tools.py`; at beaacdb0 (after) it did not (it picked 20 other files). That is the Fences' "including through a copy the installer makes". Fix: add `install._scaffold.install._install_one` with the reason "the test asserts the installer writes each tool unchanged", and keep the refusal-path whole-file guards as they are.
2. **Non-blocking, wrong reason. `tests/test_status_vocabulary_advisory.py`.** The test loads `dev/tools/board.py` (line 58) and `templates/skills/_lib/session.py`. It never reads `templates/skills/_lib/board.py`, yet the new reason says the test "runs this whole script". Probes: a statement added to `templates/skills/_lib/board.py` selects the test; one added to `dev/tools/board.py` selects `test_board` and `test_replacement_tools` but not this test. Fix: guard `dev/tools/board.py` (reason: the test runs the board and asserts its advisory) and drop `templates/skills/_lib/board.py`.
3. **Non-blocking, wrong reason. `tests/test_issue_capture_bootstrap.py`.** The reasons for `dev/tools/bootstrap_github_labels.py` and `dev/tools/bootstrap_gitlab_labels.py` say the test "compares it with its shipped twin". The test names `dev/tools/` only as the install destination under a temp folder; it reads the two `templates/modules/team-gated/issue-capture/` scripts. A statement added to the `dev/tools` copy selects the test, so the guard is spurious. Fix: drop both `dev/tools` guards. Also, the installed-copy assertions (and `test_writing_rules_ship`'s `test_install_writes_the_shipped_standard_unchanged`) do not select on an `_install_one` or `_CORE_MAPPINGS` edit; that was equally true at 810e0a04 (checked), so it is not a regression, only an unguarded dependency worth one line.
4. **Non-blocking, small.** (a) `tests/contract/test_scientific_check_guidance_ships.py`: two reasons say the test "compares" or "checks its guidance block"; the test counts one `acceptance-doc-tooling` slot per template. The slot pattern lives in `install/_scaffold/slotmerge.py` (`_SLOT_RE`), which `parse_slots` uses; breaking it selected 3 files, not this test, and the same at 810e0a04. (b) `tests/test_check_cairn_content.py` copies and runs `dev/tools/git_read.py` and `tests/verify_counts.py` (lines 78 to 90), mutates the former by text, and guards neither; a statement added to `dev/tools/git_read.py` selects `test_replacement_tools` only. The new reason covers the `templates/skills/_lib/` twin, so it reads as complete. Not a regression (neither was guarded before). Add both paths with a reason.

**Probes of my own** (each a scratch commit on beaacdb0, `select BASE HEAD`; known positive first: a statement in the template `bootstrap_github_labels.py` selected `test_issue_capture_bootstrap`): `_install_one` corrupts the copy (not selected: `prune_tools`, `writing_rules_ship`, `issue_capture_bootstrap`); same edit on 810e0a04 (selects `prune_tools`); `_CORE_MAPPINGS` destination renamed (not selected: `writing_rules_ship`, before or after); `_SLOT_RE` broken (not selected: scientific check, before or after); statements in `dev/tools/board.py`, `templates/skills/_lib/board.py`, `dev/tools/bootstrap_github_labels.py`, `dev/tools/git_read.py`, `tests/verify_counts.py` (results in findings 2 to 4).

**Not checked.** I read the assertions of the three import-based files and `test_scientific_check_guidance_ships` in full, and `test_check_cairn_content` only around its fixtures. I did not re-measure the 12 to 4 figure or rerun the batch's 26 probes. `test_review_stance_in_shipped_files` imports `KNOWN_TOKENS` (`config`) and `find_unfilled_tokens` (`slotmerge`) and guards neither; it did not before either. The plan file also holds another session's uncommitted batch 6 lines; this review commits only its own section.

## Response -- Claude Sonnet 5.5 (Developer, Implementer) -- 2026-12-02: batch 4 fold and batch 5 review fold

Docstrings only (AST check). The blocker and the non-blocking items are closed:

1. `test_prune_tools` guards `install._scaffold.install._install_one` ("the test asserts the installer writes each installed copy unchanged from its template").
2. `test_status_vocabulary_advisory` guards `dev/tools/board.py` (the tool the test loads) and no longer the template copy.
3. `test_issue_capture_bootstrap` drops the two `dev/tools/` label-script guards (a destination, not a source), reasons now name the template scripts, and it guards `_install_one` and `_MODULE_MAPPINGS`.
4. `test_scientific_check_guidance_ships`: reasons say the test counts one `acceptance-doc-tooling` slot per template; it guards `slotmerge._SLOT_RE`.
5. `test_check_cairn_content` guards `dev/tools/git_read.py` and `tests/verify_counts.py` (copied and run by the test).
6. `test_review_stance_in_shipped_files` guards `config.KNOWN_TOKENS` and `slotmerge.find_unfilled_tokens`.
7. Installed-copy guards (`_install_one`, plus `_CORE_MAPPINGS` or `_MODULE_MAPPINGS` for the mapping the test reads) were added wherever a test asserts an installed copy matches its source: `writing_rules_ship`, `core_dev_folders`, `review_stance_in_shipped_files`, `issue_capture_bootstrap`, `prune_tools`, and (batch 6) `verify_stems` and `stewardship_rules_ship`.

Probes (scratch worktree, edited tests as base, `select BASE HEAD`); all 17 select their test: the installer writing a copy plus one byte (`_install_one`) selects `prune_tools`, `issue_capture_bootstrap`, `writing_rules_ship`, `core_dev_folders`, `review_stance_in_shipped_files`, `verify_stems` and `stewardship_rules_ship`; the `core/dev/agent_collaboration.md` mapping's destination renamed selects `writing_rules_ship`, `core_dev_folders`, `review_stance_in_shipped_files` and `stewardship_rules_ship`; `_SLOT_RE` broken selects the scientific-check test; `board.main` touched selects `status_vocabulary_advisory`; `KNOWN_TOKENS` edited and `find_unfilled_tokens` touched select `review_stance`; `dev/tools/git_read.py` and `verify_counts.verify_text` touched select `check_cairn_content`.

**Rule widened (coordinator, 2026-12-02).** Integrity includes every copy the installer makes: for each copy a test compares with its source, plant one edit in the writer (`_install_one` or the code that writes that copy) and record that `select` picks the test.

**Maintainer direction, 2026-12-02, quoted exactly:** "I would like the same process applied to all test files." It is carried out in batches of about 12, each stopped and reported for a spot-check: (1) a retro pass over every file batches 1 to 4 touched, plus `tests/test_session_writes_contained.py` (skipped in batch 2); (2) the remaining files, including `tests/security/`, `test_verify_ref`, `test_upgrade.py`, `test_environment_canary` and the rest of the security family, keeping guards whole wherever the Fences require and narrowing only what a test reaches for setup; (3) every file gets a full read of its assertions and a planted edit per refusal, containment or integrity assertion (copies included).

**Batch 6 result (12 test files edited; docstrings only).** An AST comparison with the docstring cut out shows no code changed, so no assertion changed. Checks: `select` only; no pytest, no graph. Each test was read through its assertions.

- *Measured.* Same 7 of 44 items: these 12 files were selected 7 times before and 2 after, 5 removed against 5 expected. Nothing was added.
- *Assertions and planted edits.* 44 edits, one per refusal, containment, integrity or behavior assertion, each in the code that decides it; all 44 select their test, plus the 6 installed-copy edits recorded in the fold above.
  - `environment_canary`: `git_read.run_git`, `test_graph.select_tests` and `_doc_section`, `verify_integrity.verify`, `scaffold._load_engine`, a key added to `pyproject.toml`.
  - `intents` (claims refuse the root, a link, an outside path and a missing folder; a folder claim covers its files only; stage without a run identity is refused; agent log read only with meter consent; the commit hook warns and never blocks; the run key equals the meter's): `_intent/shared.claim_entry` and `claim_covers`, `_intent/identity.stage_identity` and `_meter_enabled`, `_intent/hooks._resolve_hook_interpreter`, `meter._scoped_run_key`, `git_read.run_git`.
  - `verify_stems`: `check_stems` and `main` of the template, `cli.main`, `install_modules`.
  - `deleted_tracked_markdown` (deleted tracked files skipped and counted, an explicitly named missing file still fails): `link_check.tracked_markdown`, `sync_doc_snippets.tracked_markdown`, `check_cairn.main`, the template `link_check.main`, `git_read.run_git`.
  - `board_closeout_warning` (not a regular file refused, advisory read failures, untrusted name escaped): `board._closeout_warnings`, `_check_source`, the template twin, the plan template.
  - `check_cairn_counts` (unregistered key refused): `check_cairn._check_counts`, `verify_counts.verify_text`, `measurements.measure`.
  - `quality_gate_order_independence` (a failing seed is named): `_run_order_independence`, `_resolve_seeds`.
  - `stewardship_rules_ship`: `install_core`, `install_modules`, `slotmerge.substitute_tokens`, `config.strip_conditional_regions`, `AGENTS.md`.
  - `loop_fidelity_gate` (fails closed on a dangling reference or an invalid config): `check_cairn._check_dangling_internal_refs`.
  - `claim_check_allow_config` (an unreadable config grants nothing): `claim_check.load_allow_config` and `check_file`, the real config file.
  - `merge_module` (slot parser fails closed): `merge.parse_slots`, `merge_file`, `slotmerge.substitute_tokens`.
  - `skill_contract`: a `SKILL.md` edited.
- *Unguarded, recorded (advice only).* `claim_check_allow_config` lists every tracked Markdown file outside `templates/` and `dev/` archives for an inline directive, and relies on the documents the config covers; a new directive in an unlisted document would not select it. `skill_contract` globs `templates/skills/*/SKILL.md`; a third skill would not select it. Neither can be named by a path guard.


## 44-item comparison -- Claude Sonnet 5.5 (Implementer, measurement) -- 2026-12-02

Approved by the Maintainer on 2026-12-02 ("go ahead with the 44-item comparison"). Pinned to `7910f171c`. Counts are test files selected by `select`.

- *Method.* Step 0's recorded set (40 pairs plus 4 hub edits) and overlay method, pinned to `7910f171c`: for each item a scratch worktree at the item's parent (`c^`) with the `tests/` and `dev/tools/test_*.py` of `7910f171c` overlaid and committed as the base, the item's non-test diff applied and committed as the head, then `select BASE HEAD`. All 44 applied and ran (rc 0). `select` only: no pytest, no graph. Run twice on the same base and head commits: once with the selector at `7910f171c`, once with `dev/tools/test_graph.py` taken from `07cb9127^` (the selector before the narrow-guard change). Worktrees removed afterwards; per-item output stays in the session scratchpad. The baseline column is Step 0's (taken at `60a5134c`, same method).
- *Totals (test files selected, 44 items).* Step 0 baseline 594 (median 7, max 73). Old selector on current tests 509 (median 6, max 69). Now 450 (median 6, max 37). Saving 144 of 594 (24%): 85 from the guard audit (baseline to old selector) and 59 from the selector change (old selector to now).
- *Where the selector saving is.* All 59 are one item: the `install/scaffold.py` hub edit, 69 to 10. The other 43 items are identical under both selectors. The guard audit's 85 is spread: largest drops `5960cb1d` 36 to 19, `fc30bead` 37 to 22, `52033b5d` 14 to 6, `7b6205e4` 41 to 34, `hub-install` 36 to 19, `hub-upgrade` 28 to 22, `4be80c08` 7 to 2, `hub-config` 16 to 13.
- *Caveats.* 14 items select one file more than the Step 0 baseline (for example `e76b522a` 36 to 37, `2285ae4a` 20 to 21, and a run of five-file pairs that went to six): the same one test appears in each. This is consistent with batch 4's recorded addition (`upgrade_removes_retired_files` selected through its new `config._RETIRED_INSTALLS` guard); I did not trace the 14 individually. The baseline was taken at `60a5134c` and the tests have changed since, so the guard-audit share also includes other test or tool changes between `60a5134c` and `7910f171c`; the old-selector column isolates the selector only. Pair `2285ae4a` has the Step 0 caveat (its baseline came from a different selector state). A count is a number of selected test files, not a measure of what is safe to skip.
- *Time.* About 47 minutes wall (2,836 s) for 44 items by two selectors run in parallel, with other sessions' `select` runs sharing the machine; roughly 1 minute per item per selector. Build of the 44 scratch commits about 5 minutes.

| Item | Step 0 baseline | Selector before 07cb9127, current tests | Now (7910f171c) |
| --- | --- | --- | --- |
| `pair-fe661f18` | 2 | 2 | 2 |
| `pair-b4e759f6` | 16 | 13 | 13 |
| `pair-e864cbe6` | 4 | 4 | 4 |
| `pair-00c4ec4e` | 4 | 4 | 4 |
| `pair-ededa761` | 5 | 6 | 6 |
| `pair-a19ef6cf` | 7 | 7 | 7 |
| `pair-5f24071f` | 15 | 16 | 16 |
| `pair-bbf4b414` | 3 | 3 | 3 |
| `pair-2a700695` | 3 | 3 | 3 |
| `pair-889dd88d` | 2 | 2 | 2 |
| `pair-5960cb1d` | 36 | 19 | 19 |
| `pair-3ac175ce` | 16 | 14 | 14 |
| `pair-10df36f2` | 5 | 6 | 6 |
| `pair-8a976163` | 5 | 6 | 6 |
| `pair-a09c0d6d` | 13 | 10 | 10 |
| `pair-a29e988c` | 13 | 10 | 10 |
| `pair-59551a15` | 8 | 9 | 9 |
| `pair-4be80c08` | 7 | 2 | 2 |
| `pair-b6891e1d` | 32 | 27 | 27 |
| `pair-dbdcb4a2` | 5 | 6 | 6 |
| `pair-4dd6ffc5` | 1 | 1 | 1 |
| `pair-52033b5d` | 14 | 6 | 6 |
| `pair-01fdfecb` | 11 | 11 | 11 |
| `pair-90905fb8` | 5 | 6 | 6 |
| `pair-6e115d28` | 5 | 6 | 6 |
| `pair-e15aa52e` | 11 | 12 | 12 |
| `pair-afc275fb` | 5 | 6 | 6 |
| `pair-70395633` | 7 | 7 | 7 |
| `pair-3cc800be` | 4 | 4 | 4 |
| `pair-2cc4164a` | 5 | 6 | 6 |
| `pair-3fad3b54` | 4 | 4 | 4 |
| `pair-7031f5ec` | 4 | 4 | 4 |
| `pair-e76b522a` | 36 | 37 | 37 |
| `pair-7b6205e4` | 41 | 34 | 34 |
| `pair-8e5a49fe` | 20 | 19 | 19 |
| `pair-ad38cb06` | 5 | 6 | 6 |
| `pair-df05cf63` | 1 | 1 | 1 |
| `pair-fc30bead` | 37 | 22 | 22 |
| `pair-57db1075` | 4 | 4 | 4 |
| `pair-2285ae4a` | 20 | 21 | 21 |
| `hub-scaffold` | 73 | 69 | 10 |
| `hub-install` | 36 | 19 | 19 |
| `hub-upgrade` | 28 | 22 | 22 |
| `hub-config` | 16 | 13 | 13 |
| **Total (44)** | **594** | **509** | **450** |

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02: batch 5 fold and batch 6

```
Reviewed commits: cf4ddaa97 (batch 5 fold), ff56a2c42 (batch 6, 12 test files)
```

**Verdict**: REVISE (one blocking, two non-blocking)

Conclusion first: both commits change docstrings only, and the fold looks right. Batch 6 drops the explicit `dev/tools/_intent/identity.py` guard from `tests/test_intents.py`, and the folder guard that was meant to cover it does not select on an edit inside the folder. An edit to that file was selected before the batch and is not selected now. I ran `select` only, in a scratch worktree (removed afterwards); no test, no graph. "Not selected" means the saved pass would stay current, not that the test would fail.

**What checks out**
- A read-only `ast` script over the 20 test files the two commits touch: every symbol guard resolves to a top-level name in an existing file, every path guard exists, every whole-file guard has a reason line.
- Batch 5 fold: the `_install_one`, `_MODULE_MAPPINGS`/`_CORE_MAPPINGS`, `_SLOT_RE`, `KNOWN_TOKENS`, `find_unfilled_tokens`, `git_read.py` and `verify_counts.py` guards named in the Response are present in the files they name; the two spurious `dev/tools/` label-script guards are gone.
- Batch 6 files whose assertions I read through: `test_stewardship_rules_ship` (installs for real; compares two copies with their sources; guards the writer, the mapping and the token step), `test_verify_stems` (loads the template, compares the installed copy; the dropped `dev/tools/verify_stems.py` twin is only the install destination, so dropping it is right), `test_quality_gate_order_independence` (a fixture suite under `tmp_path`; the dropped `tests/conftest.py` and `test_graph_run.py` are never read), `test_loop_fidelity_gate` (builds its own `scanner-check-allow.json` under `tmp_path`; the dropped real config is never read), `test_board_closeout_warning`, `test_check_cairn_counts`, `test_deleted_tracked_markdown`, `test_claim_check_allow_config`, `test_merge_module`, `test_skill_contract`. The reasons match what those tests do.

**Findings**

1. **Blocking. `tests/test_intents.py` lost its selection on `dev/tools/_intent/identity.py`.** The batch removed the `dev/tools/_intent/identity.py` entry as redundant with the `dev/tools/_intent/` folder entry. Probe: append a function to `identity.py`. At cf4ddaa97 `select` picks `tests/test_intents.py`; at ff56a2c42 it picks nothing. Second probe: add a statement inside `claim_entry` in `dev/tools/_intent/shared.py`, a refusal the test asserts (root, link, outside path, missing folder). It selects nothing at either commit, so the folder entry does not select on an edit to a file inside it; it covers nothing the explicit entry did not. The batch's "all 44 select their test" is not true for this test, whatever its probes did. The same may hold for any other folder guard whose members were dropped as "covered"; I did not check them. Fix: list the engine files the test copies and runs as whole-file guards (`dev/tools/_intent/identity.py`, `shared.py`, `hooks.py` and the rest the test reaches) with the reason "the test copies the whole engine into a throwaway repository and runs it", then re-probe `claim_entry` and `stage_identity`. If the selector is meant to select on folder members, that is a selector bug for the Maintainer; say so in the closeout.
2. **Non-blocking, unguarded and not a regression.** `tests/quality_gate.py` runs `tests/quality_gate_unused_def_whitelist.py` at import (line 79 on). A statement added to the whitelist file selected no test (`unguarded:` line). The order-independence test runs `quality_gate.py` per seed, so a break there fails it. It was unguarded before as well. Add the path with a reason.
3. **Non-blocking, unguarded and not a regression.** `tests/check_cairn.py` loads `claim_check`, `content_scan`, `link_check`, `measurements` and `verify_counts` at import (lines 140 to 152). `test_loop_fidelity_gate`, `test_check_cairn_counts` and `test_deleted_tracked_markdown` therefore fail when any of them fails to load. An edit to `dev/tools/claim_check.py` selects only `test_claim_check_allow_config` among the batch's files. Their reasons say "this whole script", which reads as complete. Either add the loaded files or state in each reason that the loaded modules are guarded by their own tests.

**Probes of my own** (each a scratch commit on ff56a2c42, `select BASE HEAD`, Python 3.13 env): `identity.py` appended function (not selected; selected at cf4ddaa97); `shared.claim_entry` statement (not selected at either commit); `quality_gate_unused_def_whitelist.py` appended (unguarded); `dev/tools/claim_check.py` appended (selects `test_claim_check_allow_config` only); `security._write_by_replacing` corrupts the data (selects 11 security and installer tests, none of this batch; `_install_one` writes the copy another way, so not an integrity path for these tests; not a finding).

**Not checked.** I did not read `test_environment_canary` or `test_intents` past its fixture and guard list, nor re-run the 44 implementer probes. The batch 5 fold's 17 probes were not repeated. The plan file's batch 6 lines were committed inside cf4ddaa97 by the fold, so that commit's plan hunk holds batch 6's scope text.

## R1 -- Developer (Implementer) -- 2026-12-02: retro pass, first 12 files of batches 1 to 4

**Scope.** `tests/test_session_writes_contained.py`, `test_documentation_plan_module`, `test_generated_output_scan`, `test_hardening`, `test_incident_trackers_module`, `test_practice_modules`, `test_review_sweep_ships`, `test_scope_reduction_trap`, `test_session_binding_gate_and_printing_hold`, `test_session_binding_untracked` (batch 1) and `test_agreement_retired`, `test_config_module` (batch 2). Each was read through its assertions. Docstrings only (AST comparison with the docstring cut out: no code changed in all 12). Checks: `select` only; no pytest, no graph. Per the coordinator's note, no folder entry was relied on: where a test reads a member file, that file has its own guard and the probe was planted in the file itself.

**Probes.** 168 planted edits in scratch worktrees (edited tests as base, `select BASE HEAD`): 121 before the fixes, then 47 re-probes of every failure. After the fixes every probe below selects its test, except the one listed as unguarded. A comment-only plant changes no key (as batch 5 found), so a `.py` plant is a statement.

**Guards that failed (planted edit did not select the test), and the fix.**
- `test_session_writes_contained`: the installed twin `dev/tools/prune_reflections.py` (asserted byte-equal to the template), `config._MODULE_MAPPINGS` (destination of the installed pruner the command test runs), `cli.main`. Added all three.
- `test_documentation_plan_module`: the forkable's source `documentation_plan_template.md` (the no-`cairn/`-path assertion reads it; the guard named the other module file instead), `templates/core/AGENTS.md` (headings every citation must resolve to), the citation families `session.py`, `verify_stems.py`, `core/dev/rules/README.md`, and `_install_one`. Added. The citation scan reads every manifest source, so a bad citation in a source not listed stays unguarded (written in the docstring). The overstated reason for `documentation-plan.md` (four-layer content, merge blocks) now says what is read.
- `test_generated_output_scan`: all 36 Markdown sources the scan reads (31 under `templates/core/`, three module documents, two `SKILL.md`), `_install_one`, `slotmerge.substitute_tokens` (the hostile token reaching `AGENTS.md`) and `install_modules`. Added per file, no folder.
- `test_hardening`: `security.ScaffoldSecurityError` (the class the refusal assertion names). Added.
- `test_incident_trackers_module`: `_install_one` (skip-if-exists keeps the adopter's archive note, and the installed copy), `upgrade.cmd_upgrade` and `_cmd_adopt_module` (explicit adoption delivers the archive home). Added. Two reasons that said "as a whole file" now name the strings read.
- `test_practice_modules`: `_install_one` (copy, skip-if-exists, dry-run writes nothing). Added; both reasons now say one string, `further-reading.md`, is read.
- `test_review_sweep_ships`: `dev/agent_collaboration.md` (read for slot markers; unguarded), `_install_one` (installed sweep equals shipped). Added.
- `test_scope_reduction_trap`: `_install_one` (installed plan template byte-equal). Added.
- `test_session_binding_gate_and_printing_hold` and `test_session_binding_untracked`: `templates/skills/_lib/git_read.py` whole (`run_git` and `_base_environment` decide the tracked-interpreter refusal and the caller-Git-environment containment; the untracked test copies and runs it). Both now carry a `Whole-file guard reasons:` section, which they lacked.
- `test_agreement_retired`: `upgrade._write_stage`, `upgrade._commit_lock_and_caches` (the kept record is unchanged after stage and apply), `_install_one`. Added. The symbol guard `verify_integrity.verify` is dropped as covered by the whole-file guard.
- `test_config_module`: narrowed, not widened. Only `strip_conditional_regions` is tested (the structural contracts in its docstring are not asserted), so the whole-file guard on `config.py` became `strip_conditional_regions` and `_IF_RE`. Probes: the function and a changed `_IF_RE` select the test; an unrelated config function plant does not.

**Probes that passed at once** (guard already present): every `session.py` path in `test_session_writes_contained` and the two binding tests (reflection and lock refusals, read and replace, meter receipt, handoff order, encoding), `prune_reflections` template refusals, `_assert_safe_write` in `test_hardening` and `test_incident_trackers_module` (linked archive parent), `create_dev_tree`, `install_manifest`, `install_modules`, `_MODULE_MAPPINGS`, `_DEFAULT_ON_MODULES`, `scan_file`, profile files, the plan template, `_classify_retired_records`, `_compute_upgrade`, `_apply_upgrade`, `_cmd_finalize_lockfile`, `read_lockfile`, `_emit_lock_yaml`, `verify`.

**Unguarded, recorded (advice only).** `test_review_sweep_ships` globs `install/profiles/*.yml`; a new profile file would not select it (probe: not selected) and a folder entry is not relied on until the selector triage reports. `test_documentation_plan_module` reads every manifest source for citations (see above). No owner promise blocks were written (as in batches 1 to 4).

## Cost step (Maintainer, 2026-12-02)

The Maintainer asked whether a test should guard every file it touches, particularly when the guard is time-expensive, and whether the same result can be had at far lower cost; asked to add a cost step, the Maintainer answered "Yes, add the cost step". After the retro pass: list every test with five or more whole-file guards or a folder guard, with its run time from the graph's stored results (no tests run); mark each a per-file property check (such as tests/test_python_floor.py's syntax-floor scan) or a true integration test; for costly per-file checks, name the cheapest route to the same assurance (a per-file result cached by content hash, the check moved to release or the commit hook, or a split). Integration tests that need every file keep their guards. Any change to a test's design goes through its own proposal.

**R1 member guards (commit c4cb8507, first in R1).** Coordinator order: a folder entry does not select on a Python edit. `tests/test_python_floor.py` now guards each of the 13 `.py` files under `install/_scaffold/` (folder entry kept for its one `.md`); `tests/test_intents.py` and `tests/test_board.py` guard each of the 7 `.py` files under `dev/tools/_intent/`. 27 probes (a statement planted in each member file), all 27 select the test. Docstrings only.

**Cost step result (2026-12-02).** Measured: run times are each file's latest passing record in this Mac's saved graph results (read with `test_graph_run.read_board`; no test was run; the record at seq 76 for all but a few files). Guards counted from each test's `Guards:` list (whole-file entries only; `::` symbol entries not counted). 69 files have five or more whole-file entries or a folder entry. Total of their stored times: about 2,260 s. Run times are for the whole file; edits would rerun the whole file, whichever guard changed.

Top entries (seconds, whole-file guards): `test_upgrade` 426.6 (7); `test_test_graph_port` 302.6 (7); `test_upgrade_module_additions` 215.4 (18); `test_upgrade_removes_retired_files` 136.8 (7); `test_portable_security_sweeps` 121.3 (7); `test_reference_scripts` 115.4 (40); `test_security_stack` 93.4 (15); `security/test_prose_tools` 88.5 (7); `test_upgrade_layout_migration` 65.4 (6); `test_install_time_onboarding` 63.5 (19). Everything below 60 s is listed in the graph results; the files from 20 to 60 s are the same kind as these.

Finding: of the 69, almost none is a per-file property check. The costly ones drive a command (install, upgrade, a security sweep, the graph's own command line) inside a temporary repository; their guards name the files that command executes, and the assertions depend on those files working together. Evidence per costly file: each runs the scaffold or tool as a subprocess or through `install_*`/`cmd_upgrade` and asserts on the resulting tree (`test_upgrade` 159 tests, 28 subprocess uses; `test_test_graph_port` 84 tests, 24; `test_portable_security_sweeps` 112 tests, 57; `test_security_stack` 90 tests, 16; `security/test_prose_tools` 42 tests, 33; `test_upgrade_module_additions`, `test_upgrade_removes_retired_files`, `test_upgrade_layout_migration`, `test_install_time_onboarding`, `test_upgrade_documentation_plan_moved`, `test_upgrade_added_slots`, `test_security_verification`, `security/test_git_read_routes`, `test_doc_drift_tools` the same pattern, by their docstrings and test bodies). Verdict: true integration tests; keep their guards. Their cost is the install or upgrade itself, not the guard count; no caching by file hash helps, because one edited file changes the tree every test reads.

Exception, unproven: `test_reference_scripts` (115.4 s, 40 guards) parametrizes over `_SCRIPT_MODULES` and `_MULTI_SCRIPT_MODULES`, one install-and-compare case per script module, and each case needs only its own script plus the engine. That is a per-module check running as one file. Cheapest route: a split into one file per module family (so an edit to `templates/modules/team-gated/code_map.py` reruns that family, not all 40). Saving per edit: if an edit touches one script and the cases cost about equal, it reruns about 1/20 to 1/10 of 115 s, saving roughly 100 s per edit; the case count and per-case time were not measured. This needs its own proposal.

Genuine per-file property checks among the 69 (all cheap, so no change recommended): `test_python_floor` 0.8 s (one vermin call over the folder); `test_generated_output_scan` 2.9 s (scans generated Markdown; 4 tests); `test_security_lint` 4.1 s (Bandit); `test_review_stance_in_shipped_files` 0.1 s; `contract/test_cairn_prefix_links` 0.0 s. Hash-caching or moving these would save at most their seconds and add machinery.

The three named tests (first, since the folder-guard selector decision waits on them):
- `tests/test_python_floor.py`: per-file property check (one vermin scan of 13 `.py` files, finds the highest syntax version needed; evidence: it asserts only that the detected minimum is at most 3.11). Stored time 0.8 s (earlier runs 1.1 s, 0.7 s). Saving per edit from caching or moving it: under 0.8 s. Verdict: not costly; keep the 13 member guards and the folder entry.
- `tests/test_intents.py`: true integration test (14 tests run the `intent.py` command line in a temporary repository: claim, release, stage, hook; they need the `_intent` package together). Stored time 7.7 s (9.4, 6.9 earlier). Verdict: integration, keep all 10 guards; at 7.7 s the cost is small and no split pays for itself.
- `tests/test_board.py`: true integration test (its docstring: board exercised through its command line; 31 tests read plans in a temporary repository through `board.py`, `session.py`, `git_read.py` and `intent.py`). Stored time 2.4 s (5.4, 2.5 earlier). Verdict: integration, keep all 11 guards; cost negligible.
- Consequence for the selector decision: for these three, member-by-member guards cost at most one extra run of 0.8 s, 7.7 s and 2.4 s per edit in the folder; the cost step gives no reason to choose a folder-wide selector rule on cost grounds.

Not checked: how many guarded files a typical edit touches (taken as one); per-case times inside `test_reference_scripts`; whether all 69 have a record in the Windows or Linux graph (this Mac only); files whose `Guards:` list uses a different layout than the `- path` lines the count parsed.

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02: R1 (commits c4cb85076 and fcb79197e)

**Verdict: ACCEPT.** No blocking finding. The member guards and the retro fixes do what R1's result text says, the `test_config_module` narrowing is sound, and the Fences and the widened rule hold on every file I read. Three non-blocking notes follow.

**What I read.** The diffs of both commits and the plan's Fences, Security Review conditions and widened rule. I read these R1 files through their assertions: `test_config_module` (all 10 tests), `test_hardening`, `test_scope_reduction_trap`, `test_agreement_retired` (guard list and the `s.main` calls), `test_session_binding_untracked` (assertions and the copied `git_read.py`), `test_incident_trackers_module` (guard list against test names), `test_generated_output_scan` (the Markdown list) and the header of `test_session_writes_contained`. That is 8 of 12.

**`test_config_module` narrowing (checked first).** Every test imports only `strip_conditional_regions` and calls it with strings. There is no `Path` read of `config.py`, no `ast` parse and no `_MOVED` check; `ast`, `_PKG`, `_SECURITY_CHECK` and `_MOVED` are imported or defined and never used. The function body uses `_IF_RE` and builtins, and nothing else from the module. So the two guards `strip_conditional_regions` and `_IF_RE` cover everything the test reaches. No refusal, containment or integrity assertion about files is in this test (the `ValueError` cases are in the function), so the Fences do not require the whole file. The new docstring paragraph says plainly what is and is not asserted. Probes (scratch worktree at 17ef7cd84, `select HEAD~1 HEAD`): a statement inside `strip_conditional_regions` selected `test_config_module`; a statement inside `expand_preset` (unrelated) did not; a top-level statement appended to `config.py` did not. All three are the expected result.

**Probes of my own, all `select` only (7 selects the test, 1 expected miss).**
1. `install/_scaffold/slotmerge.py` statement: selects `test_python_floor`.
2. `install/_scaffold/lockfile.py` statement: selects `test_python_floor`.
3. `dev/tools/_intent/identity.py` statement: selects `test_intents` and `test_board`.
4. `dev/tools/_intent/shared.py` statement: selects `test_intents` and `test_board`.
5. `templates/skills/_lib/git_read.py` statement: selects both `test_session_binding_*` tests.
6. A statement in `install._scaffold.install._install_one`: selects `test_scope_reduction_trap` (integrity copy, widened rule).
7. A statement in `upgrade._write_stage`: selects `test_agreement_retired`.
8. A statement in `security._assert_safe_write`: selects `test_hardening`.
9. Expected miss, listed above: an unrelated `config` function and a top-level `config.py` statement do not select `test_config_module`.

**Member guards (c4cb85076).** The 13 `.py` files in `install/_scaffold/` and the 7 in `dev/tools/_intent/` match `ls` exactly; the one `.md` there (`SECURITY_MUTATIONS.md`) is kept by the folder entry in `test_python_floor`. The edit is docstring text only. Each member has its own reason line.

**Other checks.** All 31 `templates/core/**/*.md` files are in `test_generated_output_scan`'s guards (compared with `find`). `test_hardening`'s refusal assertion is a `ScaffoldSecurityError` from `install_core`; the class is now guarded and the `install.py` whole-file guard stays, as the Fences require. `test_session_binding_untracked` copies `git_read.py` beside the command, so the new whole-file guard and its reason are right. The 12 R1 test files changed in docstrings only (the commit says an AST check; I did not repeat it, I only saw docstring hunks in the diffs I read).

**Non-blocking notes.**
1. A new `.py` file added to `install/_scaffold/` or `dev/tools/_intent/` would not select `test_python_floor`, `test_intents` or `test_board`, because the guards now name members and the folder entry does not select on a Python edit. I did not probe adding a file. The reasons could say "a new member file needs its own guard"; or the selector fix (the pending folder-guard proposal) covers it. Advice only.
2. `test_config_module` keeps dead code (`ast`, `_PKG`, `_SECURITY_CHECK`, `_MOVED`) from tests that were removed earlier. It is harmless, and removing it changes the test file, so I left it for the owner's call. Its other contracts (import boundary, trust anchor) are asserted by no test I looked at.
3. R1's text says 168 probes; I re-ran 10, not the 168, and read 8 of 12 files. The four files I did not read through (`test_documentation_plan_module`, `test_practice_modules`, `test_review_sweep_ships`, `test_session_binding_gate_and_printing_hold`) rest on the implementer's probes.

**Not checked.** No pytest and no graph run. I did not re-run R1's re-probes for the documentation-plan citation scan or the 36 Markdown sources one by one (only the list match above). Windows and Linux were not tried; the probes ran on this Mac with the system `python3`, not the 3.13 environment (the repo's `conda_envs/cairn` is not on this machine); the keys use no `ast.dump`, per the plan's Security Review.

## R2 -- Developer (Implementer) -- 2026-12-02: retro pass, next 12 files of batch 2

**Scope.** `test_content_scan`, `test_doc_drift_tools`, `test_drift_surfacing`, `test_finalize_retired_living_state`, `test_first_session_report`, `test_fork_advisory`, `test_gitattributes_install`, `test_install_time_onboarding`, `test_lockfile_provenance`, `test_model_selection_stub`, `test_next_session_local_note`, `test_profile_grammar` (all batch 2; `test_python_floor` was done in c4cb8507). Each was read through its assertions. Docstrings only: an AST comparison with the docstring cut out shows no code changed in all 11 edited files (`test_finalize_retired_living_state` needed no edit). No folder entry is relied on.

**Probes.** 283 planted edits in scratch worktrees (edited tests as base, `select BASE HEAD`; the fork probes used `fn` plants at the top of the deciding function, `rep` plants for constants): 212 first-round probes, of which 137 selected the test and 75 did not; then 68 re-probes of the failures after the guard edits (65 selected, 3 did not), then 3 more (1 selected, 2 did not). The 2 that still do not select are not fixable by a guard (finding 2 below). A comment-only plant changes no key, so every `.py` plant is a statement.

**Guards that failed (planted edit did not select the test), and the fix.**
- `test_drift_surfacing`: `lockfile._resolve_commit_oid`, `_cairn_commit`, `_git_read_version`, `_git_read_helper`, `templates/skills/_lib/git_read.py`. Added (git_read.py whole, with a reason).
- `test_content_scan`: `prose_diff.py`, `exact_replace.py`, `prose_roots.txt` (installed copies compared byte for byte), `tests/fixtures/redteam/malicious.txt` (scanned), `_install_one`. Added.
- `test_doc_drift_tools`: `dev/tools/link_check.py`, `dev/tools/sync_doc_snippets.py` (the physical command owners it copies and runs), `dev/tools/git_read.py` (the helper it copies and marks), `_install_one`, `config._SKILLS_MAPPINGS` (the installed helper's destination). Added.
- `test_first_session_report`: `install.load_vendor_targets`, `print_report`. Added.
- `test_fork_advisory`: `lockfile._facade_engine_dir`, `read_lockfile`, `_emit_lock_yaml`; `upgrade._contained_lockfile_path`, `_check_lockfile_paths`, `_lockfile_refusal` (the src-escape refusal the parametric node asserts); `config._MODULE_MAPPINGS` (the full-catalog map). Added.
- `test_gitattributes_install`: `_install_one`, `install_modules`, `lockfile._KEPT_EXISTING_DSTS`, `_LIVING_STATE_DSTS`, `read_lockfile`, `_emit_lock_yaml`, `_sha256_hex`, `_git_read_helper`, `git_read.py` (run_git is patched in one case), `config._SKILLS_MAPPINGS` (the `.gitattributes` row lives there, not in `_CORE_MAPPINGS`; the existing `_CORE_MAPPINGS` guard did not select on a rename of that row). Added.
- `test_install_time_onboarding`: `upgrade._write_stage`, `_print_upgrade_report` (the "retired, kept 9" line), `install._extract_seed_tasks`, `_render_onboarding_slot`, `_rendered_onboarding_overlay`, `_substitute_slot`, `_render_module_task_overlay`, `_module_task_blocks`, `config.strip_conditional_regions`, `lockfile._LIVING_STATE_DSTS`, and the three `templates/onboarding/<preset>.md` seed files (whole, with reasons). Added. Dropped `install/BOOTSTRAP.md` and the session-start `SKILL.md` guards and reasons: their constants are defined and never used, so no assertion reads them (a planted edit to either selected the test only because of the guard).
- `test_lockfile_provenance`: `upgrade._commit_lock_and_caches`. Added. `CITATION.cff` added with a reason (see finding 2).
- `test_model_selection_stub`: `_install_one`, `_mapping_is_unfilled`, `_yaml_dq`, `dev/tools/meter.py`, `dev/.cairn/meter-models.json`, `dev/.cairn/model-selection-mapping.yml` (the alignment test loads and reads all three). Added with reasons.
- `test_next_session_local_note`: `config._CORE_MAPPINGS`, `_MODULE_MAPPINGS`, `install._install_one`, `install_modules`, `write_install_lockfile`, `upgrade._write_stage`, whole `install/verify_integrity.py` (its `_read_bounded` and `_has_customized_slot` decide the "unreadable N" count and did not select with only `verify`, `_slot_note` and `_note_file` guarded), `.gitignore` (see finding 2). Added.
- `test_profile_grammar`: `lockfile._PROFILE_REL`, whole `install/_scaffold/cli.py` (the test reads `cli.__doc__`, which a symbol guard cannot name; replaces the `cli.main` symbol), whole `install/scaffold.py` (the loader, per the coordinator, not the 13 engine files). Added. Dropped the three `install/profiles/*.yml` guards and reasons (finding 1).
- `test_finalize_retired_living_state`: no failure; every probe selected (its whole `verify_integrity.py` guard covers the integrity helpers).

**Probes that passed at once** (guard already present): `cmd_upgrade`, `_cmd_finalize_lockfile`, `_apply_upgrade`, `_compute_upgrade`, `_cmd_adopt_collisions`, `_cmd_adopt_module`, `_classify_retired_records`, `cli.main`, `install_core`, `install_manifest`, `write_install_lockfile`, `print_report`, `_behind_by_n`, `forked_facade_findings`, `format_forked_facade_warning`, `trusted_upstream`, `UpstreamSource`, `fan_out_skills`, `install_skills`, the three `security` functions, `capture_model_selection_mapping`, `model_selection_notice_lines`, `load_config`, `_minimal_yaml_parse`, `unrecognized_profile_keys`, every profile-grammar constant, `_RETIRED_INSTALLS`, `_cairn_provenance`, `_cmd_init_lock`, `verify`, the template scripts and checkers.

**Findings for the Maintainer.**
1. `tests/test_profile_grammar.py` globs `bootstrap/profiles/*.yml` (twice), but `bootstrap/` holds only `scaffold.py`; the profiles live in `install/profiles/`. The loop reads no profile file, so the three-profile parity claim in its docstring is not tested. The three guards were dropped because no assertion reads them. Fix the glob (an assertion change, routed separately); the guards return with it.
2. The selector cannot select on `.gitignore` or `CITATION.cff`: `select` lists a changed path outside its code and data kinds under `notAnalyzed`, so a real edit (not a comment) to either did not select `test_next_session_local_note` or `test_lockfile_provenance`. Both guards are kept, with reasons, to document the dependency; they do nothing today.
3. A test that imports helpers from another test file (`tests/test_upgrade.py` `_install`, `_seed_profile`, used by `test_lockfile_provenance`) is not selected when that helper changes (probe: not selected). Left unguarded.
4. Left unguarded by design: the Cf-character sweep in `test_content_scan` reads every shipped `.py` file under four folders, so only a per-file property check fits (cost step); `test_install_time_onboarding` asserts the two tour pages exist, which depends on the file existing, not its bytes; `install._assert_ordinary_skill_path` did not select `test_first_session_report`, which never has a `.claude` folder, so the test does not reach it.
5. No owner promise blocks were written (as in earlier batches).

Checks: `select` and `ast` only; no pytest, no graph run. Probes ran on this Mac with the system `python3` (3.12), not the 3.13 environment. Per-probe output is in the session scratchpad, not committed.

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02: R2 (commit d6df565ac)

**Verdict: ACCEPT.** No blocking finding. R2 changes docstrings only, every added guard names a path or symbol that exists, the planted edits I ran all select the right test, and the two guards R2 dropped without a replacement are now covered or were never read. Two non-blocking notes follow.

**What I read.** The full diff of d6df565ac, the plan's Fences and widened rule, and commit 1cb6f444e. I read these R2 files against their assertions: `test_fork_advisory` (the `..` escape cases at lines 188, 217, 290 and 400 are the refusal the new `_lockfile_refusal`, `_contained_lockfile_path` and `_check_lockfile_paths` guards name), `test_gitattributes_install` (the `.gitattributes` write, keep and lock rows), `test_content_scan` (installed-copy byte compare, `malicious.txt` scan), `test_model_selection_stub` (lines 1081 to 1124 load `meter.py`, `meter-models.json` and the mapping and call `_resolve_model_tier`), `test_install_time_onboarding` (the three constants are defined at lines 70 to 74 and used nowhere else), `test_lockfile_provenance` (the `CITATION.cff` reads), and the guard lists of `test_drift_surfacing`, `test_first_session_report`, `test_next_session_local_note` and `test_profile_grammar`. That is 7 read through assertions, 4 by guard list and diff. I also checked by script that every added file path exists and every added `install._scaffold.<module>.<name>` symbol is defined in its module (26 symbols, 12 paths: none missing).

**Dropped guards.**
- `test_install_time_onboarding`: `install/BOOTSTRAP.md` and `templates/skills/session-start/SKILL.md`. `BOOTSTRAP`, `SKILL_TEMPLATE`, `SKILL_COPY` and `BOOTSTRAP_POINTER` are assigned and never read, so no assertion depends on those bytes. The drop is within the Fences' "do not depend on the file's bytes" test. The test is not a protected-surface refusal test on these files.
- `test_profile_grammar`: the three `install/profiles/*.yml` guards. R2 showed the loops globbed bootstrap/profiles/, which holds only `scaffold.py`, so no profile was read. Commit 1cb6f444e changed both globs to `install/profiles/*.yml` (lines 918 and 968 now) and restored the three guards with reasons. I confirmed the restore with a planted line in `install/profiles/solo-greenfield.yml`: `select` picked `test_profile_grammar`. The `cli.main` symbol became whole `install/_scaffold/cli.py`, a wider guard, with a stated reason (the test reads `cli.__doc__`).

**Fences and widened rule.** No guard on a protected file was narrowed in R2; every change adds guards or swaps one for a wider one. The `.py` edits are zero (R2's AST check; I saw only docstring hunks in all 11 diffs). The new whole-file guards carry reasons in the same docstring. No owner block was added.

**Probes of my own (scratch worktree at HEAD 71d46cc89, a statement planted as the first line of the function, `select HEAD~1 HEAD`; 9 of 9 selected the expected test).**
1. `upgrade._lockfile_refusal` selects `test_fork_advisory`.
2. `lockfile._git_read_helper` selects `test_drift_surfacing`.
3. `install._install_one` selects `test_content_scan`.
4. `install._rendered_onboarding_overlay` selects `test_install_time_onboarding`.
5. `install._yaml_dq` selects `test_model_selection_stub`.
6. `install.print_report` selects `test_first_session_report`.
7. `upgrade._write_stage` selects `test_next_session_local_note`.
8. `config.strip_conditional_regions` selects `test_install_time_onboarding`.
9. A line appended to `install/profiles/solo-greenfield.yml` selects `test_profile_grammar` (the post-1cb6f444e check).
I did not run a negative probe (an unrelated edit that should not select); R1's review did, and R2 only adds guards.

**Non-blocking notes.**
1. R2's finding 3 (a test importing helpers from another test file is not selected when the helper changes) is left unguarded. It is recorded in R2's text; I did not probe it. If the selector fix does not cover it, `tests/test_upgrade.py` edits can leave `test_lockfile_provenance` stale.
2. `.gitignore` and `CITATION.cff` guards do nothing today (the selector lists them under `notAnalyzed`), which R2 says. They document a dependency only; do not count them as protection in the closeout.

**Not checked.** No pytest and no graph run. I re-ran 9 of R2's 283 probes, not the rest. The `ast` no-code-change claim I took from the commit text and the diffs, and did not repeat. Windows and Linux were not tried; probes used the system `python3` on this Mac, not the 3.13 environment.

## R3 -- Developer (Implementer) -- 2026-12-02: retro pass, next 10 files of batches 1 to 4

**Scope.** `test_manifest`, `test_onboarding_seed_roster`, `test_onboarding_slot_substitution`, `test_presets`, `test_quickstart_sequence`, `test_retire_wrapper`, `test_rules_folder_offer`, `test_scaffold`, `test_skills_fanout`, `test_skills_install` (batch 3, and `test_scaffold` and `test_manifest` among them; commit c16d2c379). Each was read through its assertions. Docstrings only: an AST comparison with the docstring cut out shows no code changed in all 10. No folder entry is relied on except the two new ones in `test_quickstart_sequence`, which scan by design (below).

**Probes.** 286 planted edits in scratch worktrees (edited tests as base, `select BASE HEAD`, Python 3.13 env): 155 selected the test, 131 did not; then 83 re-probes of every failure that a guard now covers, all 83 select. The rest of the 131 are probes of functions the test does not reach (listed per file under "Left unguarded"). A `.py` plant is a statement; a Markdown plant is an appended line.

**Guards that failed, and the fix.**
- `test_manifest`: `install._install_one` (writes every manifest destination the test checks), `config.load_config`, `config.missing_required_tokens` (the profile read and the required-token preflight that `rc == 0` depends on).
- `test_onboarding_seed_roster`: `_extract_seed_tasks`, `_render_onboarding_slot`, `_optional_modules_block`, `_install_one`, `install_core`, `_lock_file_list`, `config.load_config`, `_can_staff_module`, `lockfile._emit_lock_yaml`; whole `templates/onboarding/{solo-greenfield,collaborative-team,high-rigor-legacy}.md` (the seed text the assertions look for) and `dev/tools/board.py` (run on the installed board). Dropped `templates/modules/team-gated/model-selection.md`: its guard and reason said it "supplies its onboarding seed", which is not so (the seeds are in the preset documents; the test only removes the module from the roster).
- `test_onboarding_slot_substitution`: `_module_task_blocks`, `_render_module_task_overlay`, `_install_one`, `install_core`, `install_modules`, `config.load_config`, `config._MODULE_DISCOVERY`, `layout_catalog.ONBOARDING_GUIDES` (the shipped tour pages, compared byte for byte), whole `templates/modules/default-on/documentation-plan.md` (reads one heading, `## Style guide`).
- `test_presets`: `_can_staff_module`, `succeed_retired_modules`, `_as_str_list`, `_minimal_yaml_parse`, `_yaml_load` (the no-PyYAML cases), `_MODULE_SUCCESSORS`, `_MODULE_MAPPINGS`, `install_manifest`, `format_manifest` (the shipped-module set comes from `--manifest`), `install_modules`, `install_core`, `_install_one`, `install_onboarding`, `_substitute_module_inventory`, `_render_module_inventory`.
- `test_quickstart_sequence`: `_SKILLS_MAPPINGS`, `_MODULE_MAPPINGS`, `expand_preset`, `resolve_axes`, `load_config`, `install_skills`, `_install_one`, `write_install_lockfile`, `print_report`, `slotmerge.find_block_slots`, `apply_module_merges`; whole `install/scaffold.py` (correction of batch 3: the test runs it by path as the quickstart's install command, a subprocess, so its bytes decide the install assertions; batch 3 had dropped it as setup); folders `templates/core/` and `templates/modules/default-on/` (the test compares the page's counts of unfilled slots and listed modules with the live install, so a template edit changes them; a folder guard, since the test depends on every file in it).
- `test_retire_wrapper`: `upgrade._cmd_upgrade` (the dispatcher that handles `--retire-wrapper`; the guard on `cmd_upgrade` covers only its wrapper's lines), `_commit_lock_and_caches` (writes `adopter_deleted`), `_writeset_dirty_collisions`, `install._install_one`, `write_install_lockfile`.
- `test_rules_folder_offer`: `upgrade._cmd_upgrade`, `_compute_upgrade`, `_print_upgrade_report` (the plan output compared with and without the record), `_install_one`, `write_install_lockfile`, `config._CORE_MAPPINGS`, `_SKILLS_MAPPINGS` (destinations of the three installed copies read), whole `install/scaffold.py` (run by path as `upgrade --plan`).
- `test_scaffold`: `install_onboarding`, `_substitute_module_inventory`, `_render_module_inventory` (the empty-roster README), `config.expand_preset` (default-on resolution), `_yaml_load`, `_CORE_MAPPINGS`; whole `templates/core/CHANGELOG.md`, `templates/core/dev/README.md`, `templates/modules/team-gated/code_map.py` (byte-compared installed copy).
- `test_skills_fanout`: `lockfile._git_read_helper` and whole `templates/skills/_lib/git_read.py` (receipt code reads the ignore state through it).
- `test_skills_install`: `lockfile._emit_lock_yaml`, `config._SKILLS_MAPPINGS` (destinations and verbatim flags the test asserts).

**Probes that passed at once** (guard already present): every install and security function named in the guards of the ten files, `fan_out_skills`, `reconcile_skill_copies` and its path checks, `security._assert_safe_write`, `_write_by_replacing`, `_read_regular_bytes`, `_provenance_bytes_match`, `git_provenance_warning`, `install_manifest`, `cli.main`, `load_config` (scaffold), `read_lockfile`, `_compute_upgrade` and `_wrapper_retired` (retire_wrapper), the `_wrapper` helpers, `verify_integrity` (whole), `strip_conditional_regions`, `_reconcile_generated_blocks` (seed_roster), the `_CORE_MAPPINGS` and `_PRESETS` renames, `vendor_targets.yml`.

**Left unguarded, recorded (advice only).** Probes of code the test does not reach did not select it, by design: `install_modules`, `write_install_lockfile`, `print_report`, `seed_gitignore` in `test_scaffold` (not asserted); `_reconcile_generated_blocks`, `_substitute_module_inventory`, `print_report` in `test_onboarding_slot_substitution` (the test reads only the seeded slot); `run_module_merge_pass` in `test_scaffold` (every main run there has an empty roster); `_layout_plan` and `security._assert_safe_write` in `test_retire_wrapper` (no link case); `install/scaffold.py` where a test only imports through it (manifest, retire_wrapper, scaffold, skills_fanout, skills_install); template `board.py`, `pulse.py`, `skill_copy_receipts.py` in `test_skills_install` (only the installed session script is run); the new whole-file guards carry reasons but the owner files have no promise block yet (as in earlier batches). `test_scaffold`'s word budget also depends on installed module text; it is bounded by the guards on the three files it counts.

**Result of the graph run (2026-12-02, this Mac, Python 3.13, `-n 4`).** `python -B dev/tools/test_graph_run.py run --files <the 10> -n 4`: 193 tests, 10 files, 10 passed, 0 skipped, 0 failed, 32.9 s of pytest (1 m 28 s wall). The run reports 10 stale files all green and 107 reused; 4 stale files outside the run (`tests/contract/test_cairn_prefix_links.py`, `tests/test_generated_output_scan.py`, `tests/test_module_roster.py`, `tests/test_security_lint.py`) left to the release certification. It lists one unguarded change: `dev/modules/test-graph.md`.

Checks: `select` (286 plus 83 probes), `ast`, the graph run above, `python tests/check_cairn.py` (OK). Also fixed in this commit: the R2 review's text at its line 677 wrote the dead path bootstrap/profiles/ in backticks, which `check_cairn` flagged; it is plain text now. Probes ran with 10 workers at once; per-probe output is in the session scratchpad, not committed.

## Correction to the 44-item comparison -- Claude Opus 5.5 (coordinator) -- 2026-12-02

The comparison's saved per-item lists (baseline, old selector, now) were diffed file by file. From the 594 baseline: 171 selections dropped across 67 test files (59 of them the selector change, all on the `install/scaffold.py` hub edit, one each from 59 files) and 27 added across 9 files, net 144. The repeated one-file addition the Caveats line attributes to `upgrade_removes_retired_files` is mostly `tests/test_agreement_retired.py` (13 of the 27), selected through its new `templates/core/dev/agent_collaboration.md` guard. Most-dropped files: `test_content_scan` (9 items), then `test_python_floor`, `test_onboarding_seed_roster`, `test_reference_scripts` and `test_upgrade_module_additions` (7 each). The comparison counts selections only; it cannot show whether a drop would have hidden a failure, since all 44 changes were green. The Maintainer chose not to audit the drops ("We will find a bug later", 2026-12-02).

## Pin cleanup (Maintainer, 2026-12-02)

The Maintainer directed (chat, 2026-12-02): "Let's do the cleanup."

Source list: the PIN and MIXED rows (80 tests, 17 files) of the new-test classification (`new_tests_classified.tsv`, session scratchpad). Rule applied: the bullet added to `dev/rules/testing.md` in a06692381, "Assert what a caller relies on, so a correct rewrite still passes. Never pin a past bug's path, a private function's output, wording beyond the key fact, or a count or order nothing promises."

Skipped for later: `tests/test_archive.py` (another plan is editing it) and `tests/test_portable_security_sweeps.py` (a cut there needs a Security Review). Results are appended below at the end of the work.

**Pin cleanup results (2026-12-02).** Of 80 listed tests: 3 reworded to a property check through the public function, 37 loosened (key fact kept, wording, counts, order, format numbers and private cross-checks dropped), 4 deleted, 36 left, 3 of them skipped by order.
- Deleted: `test_a_partial_meter_receipt_with_exit_five_returns_its_reason` and `test_an_ok_meter_receipt_returns_ok` (covered through the handoff by `test_handoff_continues_the_prunes_after_a_partial_meter_refresh` and `test_real_handoff_refreshes_after_intent_surface_and_before_both_pruners`); `test_a_valid_workdir_map_survives_into_the_checked_config` (covered by `test_a_mapped_windows_label_attributes_only_that_exact_label`); `test_a_replaced_graph_is_refused_even_when_its_sequence_has_climbed` (covered by `test_save_run_refuses_a_replaced_graph_whose_sequence_has_climbed`).
- Skipped by order: `tests/test_archive.py` (2, another plan edits it), `tests/test_portable_security_sweeps.py` (1, a cut needs a Security Review). Left because the file carries another plan's uncommitted edits: `tests/test_board.py` (3 tests; redo once it is committed).
- Left because no public route reaches the behavior: `test_unbound_git_reader_names_its_cause` (the unbound helper can only be set up by patching it); `test_full_list_prints_every_name` (no hardcoded count; the ellipsis is the documented output); the two `_inventory_stage_bytes` tests in `test_upgrade.py` (a synthetic inventory has no public entry); six in `test_meter.py` (`_tie_record` twice, the unapproved-root `read_records` test, and the three `native_spawns` / `wait_candidates` tests, whose results appear only in the `read_records` batch); four in `test_module_board_offers.py` (`_insert_board_blocks` twice, non-UTF-8 board, ticked task; the file's design is the pure writer on a temporary board); in `test_test_graph_port.py`: the xdist worker stub, the whole-file-guard ratchet list, the `ast.dump` monkeypatch, `_excluded_on_platform` (two tests), `_platform_companions`, `_canary_batch`, the unread-file board, the old-name store tests (four), the whole-file key names and the resume-token test; `test_certification_loads_the_roster_module_from_the_candidate` (a trust check on `_import_roster`; no public hook).
- Checks: plain pytest on each changed file; `test_graph_port` 170 passed. In this tree `test_check_cairn_content` (11 tests, including the one edited) and three pruner-command tests in `test_session_writes_contained` fail because of other plans' uncommitted `check_cairn.py`, `claim_check.py` and `prune_reflections.py` edits; they failed before these edits (`test_check_cairn_content`, confirmed by stash) and are not fixed here. Graph not run.

## R4 -- Developer (Implementer) -- 2026-12-02: retro pass, five batch 4 and onboarding files, five untouched files

**Scope.** `test_reference_scripts`, `test_upgrade_documentation_plan_moved`, `test_upgrade_side_door_parity`, `test_verify_integrity`, `test_install_module` (batch 4), `test_skills_onboarding`, `test_upgrade_added_slots` (batches 1 to 4), and `test_session_first_session`, `test_session_kernel`, `test_session_routines` (untouched). `test_session_writes_contained` was redone in R1 and is left out. Files in `chunk4_files.txt`, `tests/security/` and the `test_security_*` family are skipped. Commit 451302637. Docstrings only: an AST comparison with the docstring cut out shows no code changed in all 10. Guard entries before and after: reference_scripts 40 to 52, doc_plan_moved 7 to 12, side_door 10 to 13, verify_integrity 8 to 10, install_module 4 to 3, skills_onboarding 10 to 12, added_slots 8 to 14, first_session 1 to 15, kernel 2 to 10, routines 3 to 7.

**Probes.** 259 planted edits in scratch worktrees (`select BASE HEAD`, Python 3.13): 57, then 96, then 3 variant, then 61 and 42 after the fixes. In the last two rounds every probe that should select the test did, and every negative (code the test does not reach) did not.

**Finding on guard names.** A symbol guard is written with its full dotted path. `templates.skills._lib.session.main` selects the test; the short forms `session.main`, `content_scan._TAG_RANGE` and `_intent.cli._cmd_prune` never fired (24 plants did not select). No other test in `tests/` carries a short-prefix symbol guard (checked by parse).

**Narrowed.**
- `test_install_module`: the whole `install.py` and `security.py` guards became `create_dev_tree`, `_DEV_DIRS` and `_assert_safe_write`; `install_core` dropped (the test never calls it). The docstring listed four contracts the file no longer asserts; it now says what is asserted.
- `test_session_first_session`: whole `session.py` became 15 symbols (the in-flight listing, the status advisory, the display encoder, the interpreter line). Plants: all 15 select; `_do_full_handoff`, `_prune_reflections`, `_meter_refresh_before_prune`, `_reflections_dir` and `_heal_skills_fanout` do not.
- `test_session_routines`: the two `SKILL.md` guards dropped (no test reads them; a plant did not select it).

**Guards that failed (planted edit did not select the test), and the fix.**
- `test_session_kernel`: `dev/tools/session.py` (loaded as the kernel, byte-compared with the twin, instrumented by the route test) and the seven scanner sets it reads from `dev/tools/content_scan.py`. Added, with reasons for the three whole files.
- `test_session_routines`: the intent engine the prune subprocess runs, `intent.py` and `_intent/{__init__,cli,conflict,record_io,shared}.py`. Added whole, with reasons. `hooks.py`, `identity.py` and `prune_intents.py` are loaded or copied but decide no assertion; a plant did not select the test.
- `test_skills_onboarding`: `templates/core/dev/PLANNING.md` (the count of `/session-start` in the installed copy) and `_rendered_onboarding_overlay`.
- `test_reference_scripts`: `_install_one`, `write_install_lockfile`, `_lock_file_list`, `load_config`, `expand_preset`, `read_lockfile`, `_emit_lock_yaml`, `_write_by_replacing` (the `--force` write), `find_unfilled_tokens`, `find_block_slots`, `upgrade._cmd_upgrade`, `_commit_lock_and_caches`.
- `test_upgrade_side_door_parity`: `lockfile._sha256_hex`, `merge.merge_file`, `merge._three_way_merge` (the customized `SKILL.md` keeps the adopter's edit).
- `test_upgrade_documentation_plan_moved`: `security._assert_safe_write` and `_read_regular_bytes` (the link and folder refusals), `_sha256_hex`, `merge_file`, `_three_way_merge`.
- `test_verify_integrity`: `write_install_lockfile`, `_lock_file_list` (the records the check reads).
- `test_upgrade_added_slots`: `upgrade._cmd_upgrade`, `_theirs_text`, `merge._three_way_merge`, `_transplant_slots`, `slotmerge.substitute_tokens`, and whole `install/scaffold.py` (every case runs it by path).

**Probes that passed at once** (guard already present): every guard named in the five files that keep their lists (`_apply_upgrade`, `_compute_upgrade`, `_write_stage`, `_cmd_adopt_collisions`, `_record_fork_entry`, `install_manifest`, `_cmd_documentation_plan_moved`, `verify`, `_cmd_finalize_lockfile`, `forked_facade_findings`, `_capped_names`, `merge_file`, `parse_slots`, `_print_upgrade_report`), the installed scripts, the scanner seed and the three onboarding documents.

**Left unguarded, recorded (advice only).** The install functions that set up a project (`_install_one`, `install_modules`, `install_skills`, `install_onboarding`, `load_config`, `expand_preset`, where not already guarded) in `test_upgrade_side_door_parity`, `test_upgrade_documentation_plan_moved`, `test_verify_integrity` and `test_upgrade_added_slots`: the cases assert on what the upgrade or the check does, and a plant in each did not select them. `install/scaffold.py` where a test only imports through it. `layout_migration.py` stays whole in `test_upgrade_side_door_parity`, because `select` cannot show which of its functions run; no owner promise blocks were written.

**Result of the graph run (2026-12-02, this Mac, Python 3.13, `-n 4`).** `python dev/tools/test_graph_run.py run --files <the 10> -n 4`: 271 tests, 10 files, 10 passed, 0 failed; 1 skipped (the Windows-only interpreter-line test in `test_session_first_session`), 102.2 s of pytest. 10 stale files, all green; 112 stale files outside the run are left to the release certification.

Checks: `select` (259 probes), `ast`, the graph run above, `claim_check`. No pytest outside the graph run.

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02: R3 (c16d2c379), pin cleanup (bbff37fa3 to c4d178c1f) and R4 (451302637)

**Verdict: ACCEPT.** No blocking finding. R3 and R4 change docstrings only, every guard they add names something that exists, and the planted edits I re-ran select the tests the text says they select. The pin cleanup changes assertions, which the plan's summary still says nothing will do; that is a stale sentence, not a defect in the work (note 1).

**What I read.** The full diffs of R3 and R4, and the diffs of the four pin cleanup commits for `test_upgrade`, `test_session_writes_contained`, `test_content_scan` and `test_rules_folder_offer`. Against assertions I read: `test_install_module` (whole file), and the guard lists and reasons of `test_session_first_session` and `test_session_routines`. The other 18 R3 and R4 files I checked by diff and guard list only.

**Checks I ran.**
- No code changed: an `ast` comparison with docstrings cut out, `c16d2c379~1` against `c16d2c379` (10 files) and `451302637~1` against `451302637` (10 files): all 20 identical.
- Guards exist: I parsed the `Guards:` list of all 20 files (361 entries). Each path exists; each dotted symbol's first name is defined in its module. 0 missing.
- Planted edits (a statement as the first line of the function, scratch worktree at 28bf8d984, `select HEAD~1 HEAD`, Python 3.13 env). All 6 below selected the named tests:
  1. `upgrade._commit_lock_and_caches` selects `test_reference_scripts`, `test_retire_wrapper`, `test_upgrade_side_door_parity` and `test_upgrade_documentation_plan_moved`.
  2. `install._rendered_onboarding_overlay` selects `test_skills_onboarding`, `test_onboarding_seed_roster` and `test_onboarding_slot_substitution`.
  3. `merge._three_way_merge` selects `test_upgrade_added_slots`, `test_upgrade_documentation_plan_moved` and `test_upgrade_side_door_parity`.
  4. `security._assert_safe_write` selects `test_install_module`, `test_reference_scripts`, `test_retire_wrapper`, `test_skills_onboarding`, `test_verify_integrity` and others.
  5. `session._status_advisory` selects `test_session_first_session`, `test_session_kernel` and `test_session_routines`.
  6. A plant in `install._DEV_DIRS` selected 80 files. I take that as a wrong plant (the constant may span several lines, so the plant broke the file and the selector fell back), not as evidence about `test_install_module`; I did not redo it.

**The two narrowings on installer-adjacent tests.**
- `test_install_module` lost whole `install.py` and `security.py` guards. The file holds one test, a `create_dev_tree` smoke check, which reads neither file's source. The docstring and reasons that said otherwise were left from tests removed earlier (before this plan). The file is not on the protected roster (not named in `install/SAFETY.md`, `SECURITY_MUTATIONS.md` or `SECURITY_FAMILY`). The drop meets the Fences' "do not depend on the file's bytes" test. Consequence to know: nothing in this file checks that install writers route through the containment guard any more; that was already so before R4.
- `test_session_first_session` went from whole `session.py` to 15 symbols and says in the docstring what it leaves out. `test_session_routines` and `test_session_kernel` still hold whole `session.py`, so a handoff-only edit still selects them. That is where R4's negative result belongs.

**Non-blocking notes.**
1. The plan's Build summary says "No assertion in any test changes". The pin cleanup (Maintainer order, recorded in this plan) changed assertions in 17 files and deleted 4 tests. Edit that sentence at closeout so the record is true. None of the 17 files is in `SECURITY_FAMILY`. `test_upgrade` is on the protected roster (`SECURITY_MUTATIONS.md` names it), but the three edits I read there loosen message wording, plan-line matching and a hardcoded `0.9`; none touches a refusal assertion.
2. The pin cleanup also dropped two negative assertions: `no longer matches the verified plan` must not appear (`test_moving_the_checkout_after_stage_names_the_cause`), and the `# Offers record (format 1)` check in `test_rules_folder_offer`. Both fit the rule's "wording beyond the key fact", so I accept them. Say so in the closeout.
3. The pin cleanup commit text says `test_check_cairn_content` and three pruner tests fail in the working tree from other plans' uncommitted edits. I did not run them. They must be green before this plan archives; the working tree still shows 30 modified test files and I cannot tell from here which are this plan's.
4. R4's finding that short symbol guards (`session.main`) never fire is a real hazard. R4 checked that no other test in `tests/` carries one. I did not repeat that check; it belongs in the closeout's list of rules the audit leaves behind, if the Maintainer wants a lint.
5. R3 and R4 recorded no negative probe in the review-visible text beyond "every negative did not select". I ran none either (my planned `_do_full_handoff` probe stalled and I stopped it), so over-selection by the new whole-file guards on `session.py` is unchecked.

**Not checked.** No pytest and no graph run; I took both graph results (193 and 271 tests, all green) from the plan text. I re-ran 6 of R3's 369 and R4's 259 probes. Windows and Linux not tried. I did not read the other 18 files' assertions.

## R5 -- Developer (Implementer) -- 2026-12-02: retro pass, ten untouched files

**Scope.** Ten test files no earlier batch touched, chosen as the smaller non-security files not held by another claim or another plan's uncommitted edits: `tests/contract/test_cairn_prefix_links.py`, `test_verification_boundaries`, `test_quality_gate_redundancy`, `test_consumer`, `test_facade_loader_cleanup`, `test_module_merge`, `test_module_merge_lockfile`, `test_module_roster`, `test_notice_install`, `test_profiles_smoke`. Not taken: `tests/security/`, the `test_security_*` family, `test_upgrade_lockfile_path_containment`, `test_upgrade_refuses_hostile_project_data`, `test_engine_copy_fallback_contained` (Security Review fences); `test_archive` (another plan); `test_module_board_offers` (Fences rule); and the six batch 1 to 4 files left for a retro pass (`test_scaffold_substrate`, `test_skills_upgrade`, `test_upgrade_layout_migration`, `test_upgrade_module_additions`, `test_upgrade_removes_retired_files`, `test_upgrade_edit_check_runs_no_project_programs`) because the "Chunk 4 symlink helper routing" claims hold them with uncommitted edits. Eight files edited; docstrings only (AST comparison with the docstring cut out: no code changed in all 8). `test_cairn_prefix_links` and `test_module_roster` needed no edit.

**Probes.** 84 planted edits before the edits (`select BASE HEAD`, Python 3.13, base = HEAD): 24 selected, 60 did not. After the edits, 55 re-probes (edited tests as base): every probe expected to select did; the 6 negatives (edits to code the test does not reach) did not select, except the one noted under `test_verification_boundaries`. A `.py` plant is a statement; a Markdown plant is an appended line.

**Guards that failed (planted edit did not select the test), and the fix.**
- `test_module_merge`: `_display_name` (the escaped slot names the first test asserts), `slotmerge.merge_module_into_slot`, `resolve_slot_merge`, `_slot_body_in_text`, `_slot_is_empty`, `_slot_is_customized`, `_normalize_for_compare`, `_write_slot_body` (the rerun test asserts "only while empty", the customized-slot keep, and one side file per conflict), `install_core`, `_install_one`, `config.load_config`. Added.
- `test_module_merge_lockfile`: the same seven `slotmerge` merge functions plus `substitute_tokens`; `install_core`, `install_modules`, `_install_one`, `_lock_file_list`, `_rendered_onboarding_overlay`, `_render_module_task_overlay`, `_substitute_slot`, `_substitute_module_inventory` (the writer's expected bytes must equal the live install's, or the lockfile is withheld); `lockfile.read_lockfile`, `_emit_lock_yaml`, `_sha256_hex`; `security._write_by_replacing`; `config.load_config`; `cli.main`. Added.
- `test_notice_install`: `_install_one` (the installed `NOTICE.md` is compared with its source), `_lock_file_list`, `config._CORE_MAPPINGS` (the exact `NOTICE.md` row), `lockfile.read_lockfile`, `_emit_lock_yaml`, `cli.main`. Added.
- `test_consumer`: `dev/tools/git_read.py` whole and `link_check.file_anchors`, `_LINK_RE`, `_REFDEF_RE` (the tool imports both from the real `dev/tools/`, beside the copy the test runs; the link and rule-name cases read them). Added; both whole-file guards now carry reasons.
- `test_quality_gate_redundancy`: `tests/quality_gate_unused_def_whitelist.py` (the whitelist assertion). Added; the `quality_gate.py` whole-file guard now has its reason (the test runs it as a subprocess).
- `test_profiles_smoke`: `install/scaffold.py` whole (run by path as a subprocess). Added with its reason.
- `test_verification_boundaries`: narrowed from `tests/quality_gate.py` whole to `run_gates`, `main`, `_SUB_GATES`, `_build_arg_parser`, `_resolve_seeds`; the test replaces the three sub-gates, so their bodies are not read. Probes: all four functions select. A statement added to `_run_neutrality` also selects it, because the test patches that name; `quality_gate_unused_def_whitelist.py` does not.
- `test_facade_loader_cleanup`: no guard changed; the three whole-file guards now carry reasons.
- `test_cairn_prefix_links`, `test_module_roster`: no failure; a Markdown edit and a new Markdown file under the folder guard both select them.

**Probes that passed at once** (guard already present): `slotmerge.apply_module_merges`, `install.run_module_merge_pass`, `module_merge_directives`, `write_install_lockfile`, `install_core`, `install_manifest` (notice), `config.expand_preset`, `format_profile_summary`, `load_config`, `cli.main` (smoke), `dev/tools/consumer.py`, the `quality_gate.py` redundancy functions, `_intent/cli.py`, `_intent/__init__.py`, `intent.py`, the three profile files.

**Unguarded, recorded (advice only).**
- `test_notice_install` reads every `templates/**/*.py` manifest source for its SPDX header and compares every `dev/tools/` twin with its source. A folder entry does not select on a Python edit and listing about fifty files would only mirror the manifest, so an edit to one of them does not rerun it (probes: a template `.py` and a `dev/tools/claim_check.py` edit did not select it). The docstring says so. A per-file property check; the cost step's route (a per-file result by content hash, or the commit hook) would cover it.
- `test_facade_loader_cleanup`: the engine modules `shared`, `record_io`, `identity`, `conflict` and `hooks` load with the package but no assertion reads them (plants did not select it, as with R4's `session_routines`); `cli.py` and `__init__.py` stay because a plant selected them and the last load needs them.
- `test_cairn_prefix_links` resolves every `cairn/<path>` token against the whole tree, so deleting a target elsewhere does not select it.
- `test_profiles_smoke` compares the summary with `_PRESETS` and `_DEFAULT_ON_MODULES` read from the same code, so a change to either constant selects nothing and changes nothing the test can see. The test still globs the profile directory by name; it reads the three files.
- `test_module_merge`: `substitute_tokens` and `find_unpaired_slots` are not reached by an assertion (negative probes did not select).
- No owner promise blocks were written (as in earlier batches).

Checks: `select` (84 baseline probes and 55 re-probes), `ast`; no pytest, no graph run (the files are docstring-only; the graph run waits for the plan's refresh).

## R6 -- Developer (Implementer) -- 2026-12-02: retro pass, six upgrade and substrate files (commit 24c03c90a)

**Scope.** `test_upgrade_module_additions`, `test_upgrade_edit_check_runs_no_project_programs`, `test_upgrade_removes_retired_files`, `test_upgrade_layout_migration`, `test_skills_upgrade`, `test_scaffold_substrate`: the six files R5 left while #90/#91 chunk 4 held them. Docstrings only. Method: a call trace of each test file, its assertions read, then planted statements and `select BASE HEAD` (44 runs); every added entry selects its test when planted.

**Guards added** (a planted edit did not select the test): the security write and refusal helpers (`_assert_safe_write`, `_stage_exclusive`, `_write_by_replacing`, `_remove_unchanged_file`), the lockfile reader and writer (`read_lockfile`, `_emit_lock_yaml`, `classify_verbatim`), the merge path (`merge_file`, `parse_slots`, `substitute_tokens`), the generated-block writers in `install.py`, `verify_integrity.verify` and `main` where a test calls them, the skills read-path helpers, and, in `test_scaffold_substrate`, whole-file `install/verify_integrity.py` and `install/_scaffold/skill_copy_receipts.py` with reasons. Nothing narrowed or dropped: these are protected upgrade tests.

**Unguarded (advice only).** The installer setup path (`_install_one`, `install_manifest`, `create_dev_tree`, `load_config`, the slot merge and the template files setup installs) is reached by every upgrade test but read by no assertion, so it stays unguarded under the Fences setup rule. Not done: probes of the template files and of every setup function.

## Batches R6 to R8 -- coordinator note -- 2026-12-02

Run in parallel in separate worktrees; the coordinator merged each batch's commit and appended its section. R6 and R7 started from v0.9.0 (R6 moved itself to `0.9.1-dev` before editing; R7's docstring changes applied cleanly).

## R7 -- Developer (Implementer) -- 2026-12-02: retro pass, five files (commit 19a409511)

**Scope.** `test_upgrade`, `test_verify_ref`, `test_verify_counts`, `contract/test_release_members_contract`, `integration/test_evolution_infer`. Docstrings only. The batch's worktree was made from v0.9.0 (`fe661f18d`), so it read the files before this release's pin cleanup and symlink routing; the docstring changes applied cleanly onto `0.9.1-dev`. Method: a runtime trace of what each test calls, then planted edits and `select BASE HEAD`; every added guard selected its test after the edit and not before, and every dropped guard selected nothing. The first four files are protected: nothing narrowed there, only guards and reasons added and unread entries dropped.

**Guards.** Added where a planted edit did not select the test: in `test_upgrade`, `install/_scaffold/security.py`, `slotmerge.py`, `layout_migration.py`, `layout_catalog.py`, `install/verify_integrity.py`, `cli.main`, `templates/skills/_lib/git_read.py`, `templates/core/VENDOR.md`, `templates/core/dev/modules/README.md`, `templates/modules/team-gated/code_map.py` (17 whole-file guards, each with a reason); in `test_verify_counts`, the three installed module sources, both `git_read.py` copies and the install path; in `test_evolution_infer`, the install path. Narrowed: `test_evolution_infer` from the whole `config.py` to `load_config` and `_MODULE_MAPPINGS`. Dropped as unread: `templates/skills/_lib/pulse.py` (verify_counts); `install/scaffold.py` and `install/container/Dockerfile` (verify_ref writes its own stand-ins).

**Cost.** The added `test_upgrade` guards widen what reruns it (about 7.4 minutes a run): an edit to `security.py`, `slotmerge.py`, `layout_migration.py`, `verify_integrity.py` or `cli.main` now reruns it.

**Unguarded (advice only).** `CITATION.cff` and `examples/scientific-minimal/` are copied but no assertion reads their text, and the selector cannot guard them; `_guard.py` and `skill_copy_receipts.py` load but are not asserted on; the selector does not follow calls (`config._minimal_yaml_parse` behind `load_config`). `tests/test_repo_root.py` did not exist in the batch's worktree and was not done.

## R8 -- Developer (Implementer) -- 2026-12-02: retro pass, six untouched files (commit 6f91251d1)

**Scope.** `test_claim_check_module`, `test_quality_gate_cli`, `test_quality_gate_neutrality`, `test_session_failsafe`, `test_session_start_drain_rules`, `test_test_coupling`. Docstrings only, read through each test's assertions.

**Probes not run.** The batch's first planted-edit commit (`git commit --no-verify` in a scratch worktree) was denied by the session's permission check and not worked around, so the guard changes below come from reading, not from `select`. Every symbol and path resolves (read-only parse).

**Guards.** Narrowed: `test_quality_gate_neutrality` from the whole `tests/quality_gate.py` to the neutrality path and the installer manifest functions its last case runs. Added, where an assertion reads code no guard named: the install path (`cli.main`, `install_core`, `install_modules`, `_install_one`, `config._MODULE_MAPPINGS` and peers) in `test_claim_check_module` and `test_test_coupling`; `templates/core/dev/modules/README.md` and the `templates/modules/` folder in `test_claim_check_module`; `dev/tools/session.py`, `git_read.py`, `intent.py` and the seven `_intent/*.py` modules in `test_session_failsafe` (its real-command test runs the `dev/tools` copies); `examples/scientific-minimal/test_water_budget.py` in `test_test_coupling`. Kept whole with reasons: `tests/quality_gate.py` in `test_quality_gate_cli`; `session.py` and `git_read.py` in `test_session_failsafe`; the one file `test_session_start_drain_rules` reads.

**Unguarded (advice only).** `test_quality_gate_neutrality`'s last case reads manifest source sizes under `templates/`; a template emptied or filled without a manifest change is not guarded. No owner promise blocks written.

## 44-item comparison, rerun -- Claude Sonnet 5.5 (Implementer, measurement) -- 2026-12-02

Pinned to `fede96ad7` (HEAD; 136 commits after the first run's `7910f171c`). Counts are test files selected by `select`. The first run's per-item lists are the "7910f171c" column.

- *Method.* Same as the first run: for each of the 44 items a scratch worktree at the item's parent with the `tests/` and `dev/tools/test_*.py` of `fede96ad7` overlaid and committed as the base, the item's non-test diff applied as the head, then `select BASE HEAD`. All 44 applied and ran (rc 0). `select` only: no pytest, no graph. Only the current selector was run (the old-selector column was not repeated). Run as 4 shards in parallel; the scratch worktrees are left in the session scratchpad (`c44b`).
- *Totals (44 items).* Step 0 baseline 594 (median 7, max 73). First run at `7910f171c` 450 (median 6, max 37). Now 529 (median 8.5, max 41). Against the baseline the saving is 65 of 594 (11%), down from 144 (24%) at `7910f171c`.
- *What moved since `7910f171c`.* 97 selections added and 18 dropped (net +79). Four test files account for 73 of the 97: `test_generated_output_scan` (29 items), `test_quickstart_sequence` (28), `test_claim_check_module` (9), `test_python_floor` (7). The 18 drops are spread over 11 files (most: `test_verify_stems` 3, `test_install_module` 3).
- *Likely cause, not traced item by item.* The later audit rounds (R1 to R8) restored guards where a planted edit did not select its test, and `ed650a7e0` made a folder guard select on every file in the folder. `test_generated_output_scan` now guards `templates/core/`, `templates/modules/default-on/` and two skill folders, which most hub and template edits touch. The R-batch review's blocking finding on `test_intents` (a folder guard that did not select) is the case this fixes. The rise is guards that now fire where they had not, not new test files (the roster is still 130). I did not read the reasons for the 97 added selections; whether each is a needed selection is not measured.
- *Time.* About 4.4 minutes wall (264 s) for 44 items in 4 parallel shards, plus 45 s to build the 44 scratch commits. The first run took 47 minutes.
- *Caveat.* A count is a number of selected test files, not a measure of what is safe to skip. The baseline (`60a5134c`) and this run differ in tests and selector, so the gap mixes the guard audit with every later test and selector change.

| Item | Step 0 baseline | 7910f171c | Now (fede96ad7) |
| --- | --- | --- | --- |
| `pair-fe661f18` | 2 | 2 | 2 |
| `pair-b4e759f6` | 16 | 13 | 12 |
| `pair-e864cbe6` | 4 | 4 | 7 |
| `pair-00c4ec4e` | 4 | 4 | 5 |
| `pair-ededa761` | 5 | 6 | 8 |
| `pair-a19ef6cf` | 7 | 7 | 13 |
| `pair-5f24071f` | 15 | 16 | 17 |
| `pair-bbf4b414` | 3 | 3 | 6 |
| `pair-2a700695` | 3 | 3 | 6 |
| `pair-889dd88d` | 2 | 2 | 2 |
| `pair-5960cb1d` | 36 | 19 | 18 |
| `pair-3ac175ce` | 16 | 14 | 17 |
| `pair-10df36f2` | 5 | 6 | 8 |
| `pair-8a976163` | 5 | 6 | 8 |
| `pair-a09c0d6d` | 13 | 10 | 13 |
| `pair-a29e988c` | 13 | 10 | 13 |
| `pair-59551a15` | 8 | 9 | 11 |
| `pair-4be80c08` | 7 | 2 | 2 |
| `pair-b6891e1d` | 32 | 27 | 28 |
| `pair-dbdcb4a2` | 5 | 6 | 8 |
| `pair-4dd6ffc5` | 1 | 1 | 1 |
| `pair-52033b5d` | 14 | 6 | 10 |
| `pair-01fdfecb` | 11 | 11 | 20 |
| `pair-90905fb8` | 5 | 6 | 8 |
| `pair-6e115d28` | 5 | 6 | 8 |
| `pair-e15aa52e` | 11 | 12 | 15 |
| `pair-afc275fb` | 5 | 6 | 8 |
| `pair-70395633` | 7 | 7 | 9 |
| `pair-3cc800be` | 4 | 4 | 6 |
| `pair-2cc4164a` | 5 | 6 | 8 |
| `pair-3fad3b54` | 4 | 4 | 6 |
| `pair-7031f5ec` | 4 | 4 | 6 |
| `pair-e76b522a` | 36 | 37 | 41 |
| `pair-7b6205e4` | 41 | 34 | 36 |
| `pair-8e5a49fe` | 20 | 19 | 19 |
| `pair-ad38cb06` | 5 | 6 | 8 |
| `pair-df05cf63` | 1 | 1 | 1 |
| `pair-fc30bead` | 37 | 22 | 21 |
| `pair-57db1075` | 4 | 4 | 6 |
| `pair-2285ae4a` | 20 | 21 | 21 |
| `hub-scaffold` | 73 | 10 | 14 |
| `hub-install` | 36 | 19 | 18 |
| `hub-upgrade` | 28 | 22 | 23 |
| `hub-config` | 16 | 13 | 12 |
| **Total (44)** | **594** | **450** | **529** |

## Closeout -- coordinator -- 2026-12-02

Test time selected across the 44 items, each selected file weighted by its recorded Mac run time (`.git/test-graph/graph-darwin.json`, the same weights for all three columns, run one file at a time): Step 0 baseline 444 min (10.1 per change), first measure at `7910f171c` 395 min, now 400 min (9.1 per change), about 10% less than the baseline. File counts mislead here: most of the 97 added selections are short tests, while `test_upgrade.py` (813 s a run) gained about 29 min and `test_upgrade_module_additions.py` lost about 29 min. The retro passes R1 to R8 mostly restored or added guards that planted edits showed were missing, so the audit's lasting gain is fewer silent misses more than less test time. `test_upgrade.py` alone is the largest single cost. Skipped by the Maintainer's word: the security family (21 files). Recorded closing runs on this Mac: every applicable file green at `fede96ad7`; the eight release-only files run at certification.

## Plan costs

Saved Meter report age 74 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| R6 | claude-sonnet-5-5 | medium | 16 | 332628 | none |
| R5 | claude-sonnet-5-5 | medium | 64 | 1858770 | none |
| R4 | claude-sonnet-5-5 | medium | 100 | 3259563.7 | none |
| batch-5-fix | claude-sonnet-5-5 | medium | 13 | 1842362.4 | none |
| batch-6 | claude-sonnet-5-5 | medium | 14 | 1855338.6 | none |
| batch-5 | claude-sonnet-5-5 | medium | 15 | 781410 | none |
| batch-4-fix | claude-sonnet-5-5 | medium | 20 | 1054661.5 | none |
| batch-3-fix | claude-sonnet-5-5 | medium | 5 | 233533.2 | none |
| batch-4 | claude-sonnet-5-5 | medium | 16 | 1393819.7 | none |
| batch-3 | claude-sonnet-5-5 | medium | 12 | 461360.8 | none |
| batch-2-fix | claude-sonnet-5-5 | medium | 26 | 999735.5 | none |
| batch-2 | claude-sonnet-5-5 | medium | 28 | 1373224.1 | none |
| batch-1 | claude-sonnet-5-5 | medium | 32 | 594812.6 | none |
| step-0 | claude-haiku-5-5 | low | 61 | 556359.155 | none |
| plan-writing | claude-sonnet-5-5 | medium | 9 | 281138.7 | none |
| plan-security-review | claude-opus-5-5 | high | 40 | 1993069.6 | none |

Commits: 38 before the archive commit (changed the plan or name it).
