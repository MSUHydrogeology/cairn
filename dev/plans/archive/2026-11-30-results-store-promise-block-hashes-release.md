# Plan: Results store promise-block hashes, release receipts in key terms

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-results-store-promise-block-hashes.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Build summary

A release receipt will name its commit and key instead of a stored tree state. A receipt applies to a candidate only when its key matches the candidate's key, computed from Git objects at the candidate commit, and today's selector comparison, now read from Git, also leaves it unselected; so every release rule is at least as strict as today's.

**Questions for the Maintainer before the step 2 signing.** These are not this plan's to decide. Each could let the signing proceed on unverified evidence if left open.
1. *Linux Git-reference verification failed a protected mutation fixture* (stopped plan, 2026-11-25, "unpassed pending disposition"). Known: it failed on `a8f99107`. Not known: whether it was fixed since. A pass on the fresh store would erase the failure without a record. Recommended: before Linux's first build, run that file once with plain `pytest` on Linux and record the result; if it still fails, it is a defect to fix before signing.
2. *The `templates/skills/_lib/` guard for `tests/security/test_code_map.py`* (stopped plan's 2026-11-26 Security Review; disposed of then under the "promises only" rule). Known: the test walks every `.py` in `_lib/`, and its guard names only `session.py`. Not known: whether the Maintainer wants `_lib` edits to gap its receipt. Recommended: keep it, as a named set in plan 2's C4 (with `content_scan_allowlist.txt` for `tests/test_security_stack.py`).
3. *The stopped plan's selector fixes that no reviewer re-read* (`b947e1fe`, `0db8abf1`). Known: each was committed with a response claiming the fix; the diff summaries match. Not known: whether they are right. Recommended: this plan's C4 plants their cases against the selector the release uses; sign only after C4 is ACCEPT.
4. *Step 2 installer-lock and AST corrections* (stopped plan, 2026-11-24: "awaits the Maintainer's decision"). Known: blocked then on a transaction path that refuses changed release checkers. Not known: the current state. Recommended: the Maintainer-side session reports its state before the signing is prepared.

**Terms.** *Plan 1* is `dev/plans/2026-11-30-results-store-promise-block-hashes.md`. It defines the key, the record, `floors`, the store and the receipt and base shapes (its C2). A *receipt* is release evidence for one test file. The *candidate* is the commit being certified. The *baseline* is the last certified commit (`certification_base.head`), or the receipt's own commit when no base exists. `tree(c)` is the content at commit `c`, read through the release code's verified Git reader.

**The Maintainer's decision on the older plan.** Asked what should happen to `dev/plans/2026-11-24-graph-release-certification.md` (another agent's plan, in code revision, its Linux and Windows host fills unfinished), the Maintainer chose, in chat on 2026-11-30 (scribed by Claude Fable 5.2):

> "Stop it; carry its open items (Recommended)"

That plan stops at its current code (its Plan change, commit `4b6bbed7`). Its open items are listed below with their fate. No other question for the Maintainer: the release rules can be built without weakening any of them (table below).

**Cost of the fresh start.** Every host reruns its ordinary roster and its first release build. The Maintainer approves each host and file list before it starts. `test-graph/` is never read.

**What the release path reads.** Selector trees, ids and keys come only from `committed_tree`, at the candidate or at an older commit. Every other checkout read (`accepts_skip`'s test source, `open_candidate`'s roster, `pyproject.toml` and gate manifest, `environment_fingerprint`, pytest itself) is protected by `Candidate.verify`'s exact-byte check, before and after evidence is read (C2 states it and tests it).

**Between plan 1 and this plan,** release commands refuse (plan 1, C2). This plan's C2 removes that refusal in the same commit that installs the new rules.

## Scope the Maintainer changed

The Maintainer's decision and its words are recorded in plan 1 under "Scope the Maintainer changed". It overrides the accepted proposal's "What stays" and its Security Review finding 1 ("release must stay on snapshots"). That finding's concern still binds: a release decision may not move silently onto a weaker comparison. The table below answers it rule by rule.

## Source proposal

Accepted 2026-11-30, heavy. This plan carries the release side that the Maintainer's decision moved off snapshots.

## Scope

Surfaces: `dev/tools/graph_release.py` (`committed_tree`, `validate_current_base`, `gap_reason`; `recover_legacy_snapshots` and `verify_snapshot_code` removed), `dev/tools/test_graph_run.py` (`run_command`'s certification path, `_release_gap`, `_release_verdict`, the spot check), `dev/tools/test_graph_certify.py` (`merge` with base version 2), `tests/test_test_graph_port.py`, `dev/rules/certifying-runs.md`, `CHANGELOG.md`. Unchanged: the acquisition, collection, runtime, phase, skip and native-case checks, and `project`.

**Reuse.** `committed_tree(candidate, head, config)` is `recover_legacy_snapshots`' body without its snapshot-digest matching. It is the release path's one reader for any commit. It runs Git with `release/security_check.py`'s closed environment (every `GIT_*` variable dropped, its `-c` overrides) plus `GIT_NO_LAZY_FETCH=1`, `GIT_NO_REPLACE_OBJECTS=1`, an empty `GIT_ALLOW_PROTOCOL` and `GIT_TERMINAL_PROMPT=0`, and passes `--no-replace-objects` to `rev-parse`, `ls-tree` and `cat-file`. It does not reuse `_read_blobs`, `_list_revision` or `_verify_revision`, which honor replace refs and may fetch. It lists with `ls-tree -rz --full-tree` exactly at the commit. `rev-parse --verify X^{commit}` must equal X, else None: a tree id passes `X^{tree}` and must not pass as a commit. For a receipt it also requires `X^{tree}` to equal `origin.tree`, and the receipt's test blob to be the one listed at X. It refuses any mode but 100644, 100755 and 120000, and checks each blob's Git hash. A missing blob, a refused mode, a hash mismatch or any `OSError`, `RuntimeError` or `ValueError` makes it return None; it never substitutes a sentinel, as plan 1's `read_revision` does. `_origin_path_config` and `verified_acquisition_tests` read old commits through it too, so `security_check`'s reader (which drops every `GIT_*` variable and so leaves lazy fetch on) no longer serves the release path for old trees. It keeps the 20,000-path and 16 MiB bounds and `_origin_path_config`, and returns `(tree, ids)`; results are cached per commit. The candidate's key is `test_graph.result_keys(*committed_tree(candidate, candidate.head, config), config)`, never computed from the working tree.

**Ordering against `dev/plans/2026-11-24-graph-release-certification.md`.** The Maintainer stopped it at its current code (above). Its open items are carried below. `dev/tools/graph_release.py` was last changed by the roster plan's C2 (`15f4e79f`: `required`, `_import_roster`, `open_candidate`); this plan builds on that.

## The release rules, case by case

"Today" is `gap_reason` and its helpers at HEAD `c9ac0159`. "Gap" means the receipt does not count.

| # | Case | Today | New |
|---|---|---|---|
| 1 | No receipt | gap | gap |
| 2 | Host, commit or Python differs; pytest absent; environment malformed (not compared); or the commit's tree does not verify | gap | gap (unchanged code) |
| 3 | Collection missing or different | gap | gap |
| 4 | Snapshot identity malformed | gap | the receipt's `key` id is malformed or absent from `keys`: gap |
| 5 | Sequence invalid | gap | gap |
| 6 | Test blob differs from its verified commit | gap | gap (`verified_acquisition_tests`, now reading through `committed_tree`) |
| 6a | The acquisition snapshot has a different test file; the test blob could not be verified from its commit; the legacy `test is None` branch | gap | receipt `test` is missing or is not the blob at its commit: gap. The `test is None` legacy branch goes (no format 9 receipt survives the fresh start) |
| 6b | `validate_current_base`: unsupported Git mode | gap | `committed_tree` refuses any mode but 100644, 100755 and 120000: gap |
| 7 | Baseline input record missing or expired | gap | `trees(baseline)` is None (unreadable commit, missing blob, refused mode), or its tree differs from `base.tree`: gap for that receipt, never a whole-verdict refusal. A commit stays readable while Git keeps it, so expiry is gone. An unreadable candidate refuses the whole verdict, as today |
| 8 | Stored snapshot bytes do not match Git (`verify_snapshot_code`) | gap | `committed_tree` checks every blob's hash; any failure: gap |
| 9 | Test or guarded input changed: `select(baseline snapshot, candidate)` picks the file | gap | gap when `key_mismatch(receipt key, candidate key)` is not empty, or `select(tree(baseline), tree(candidate))` picks it. Same selector, same baseline, read from Git, plus the key. Stricter: a body edit to a guarded owner (plan 1 D7) and every D1 to D8 case now also make a gap |
| 10 | A newer failure was evicted (`failure_evicted`) | gap | receipt `seq` below `floors[path]`: gap. Stricter: plan 1's floor rises whenever a failure is replaced by one of another key, a replaced failure was from an uncommitted tree, or the replaced failure sat above the file's receipt, not only at eviction |
| 11 | A newer failure applies: for each `fail` record above the receipt, `select(failure snapshot, candidate, failure=True)` (unverified and guard-only differences held) does not pick it | gap | the file's `fail` record from an uncommitted tree, at any `seq`: gap (the certification save also refuses to write a receipt over it). Otherwise the file's one `fail` record above the receipt: dirty, gap; clean but its commit unreadable, gap; clean, the same `select(tree(failure commit), tree(candidate), failure=True)` with the same holds; not picked, gap. A replaced failure that sat above the receipt raises the floor whatever its key, so row 10 gaps the receipt (plan 1's drop rule, as amended; case `same-key-dirty-failure-replaced`). A later pass does not clear the failure record for release: receipt at `seq` 10, failure at 12 with the same key, pass at 14 with the same key is a gap, as today's loop gives (case `same-key-failure-then-pass`). A dirty failure costs this: any failing run from an uncommitted tree on any worktree gaps that file's older receipts until re-acquired |
| 12 | Newer failure's snapshot missing or unverifiable | gap | covered by row 11 (unreadable commit, dirty record) |
| 13 | Runtime origins, native cases, phases, skips, no passing case on a required file | gap | gap (unchanged code) |
| 14 | Verdict level: candidate refusal (exit 2), an environment the board has not accepted (exit 1), the final `candidate.verify()` | as listed | unchanged |

*Forward note, not a rule of this plan:* row 15 is added by plan 2 when file sets exist. Its proposed words: "| 15 | Named file set: a member added, removed or edited between the baseline and the candidate | no sets today; a folder entry under a `declared` root selects only on promise or membership changes | gap: the selector picks the naming test on any member change between the two Git trees, using the candidate's set definitions, and the key's `file:<member>` and `guard:set:<name>` entries also gap. Stricter for each member; a file under the former folder that is no member no longer selects, and the agreement test's `WALKS` limits that to files the test does not read; an unresolvable `set:` entry keys as `guard:unresolved-set` = `unresolved`, a gap until fixed |".

No case moves from gap to no gap. Three cases move from no gap to gap: rows 9, 10 and the dirty failure in row 11. A key match alone never closes a gap the selector opens; a key change alone opens one.

**What replaces `failure_evicted`.** `floors` (plan 1). "Below" means `seq < floors[path]`; a receipt and a failure written in one save share a `seq`, and equal is not below. It is written by an ordinary save on ordinary data, so no ordinary save changes a receipt, which ends the refusal that stopped the Mac store.

**Receipt and base.** Their shapes are fixed in plan 1's C2. Receipt: `origin`, `nodes`, `collection`, `phases`, `skips`, `runtime`, `test`, `seq` and `key`. Base, version 2: `head`, `tree`, `host`, `python`, `environment`, `seq`. A certification run writes the receipt's `key` from `committed_tree` at the candidate. Its ordinary records carry `commit` = candidate head and `clean` = true.

**Tests that stay gapped.** Plan 1's D8 files are never current while their unresolved guard stands, so their receipts are always gaps: `tests/test_security_stack.py` and `tests/test_review_stance_in_shipped_files.py`.

## Open items carried from the release-certification plan

Read from that plan's sections from 2026-11-25 ("Native graph progress") to its stop (`4b6bbed7`). Each item has one fate:

| Item (source in that plan) | Fate |
|---|---|
| Linux host fill: 3 files unpassed on `a8f99107` (AST attestation, portable security sweeps, Git reference verification) ("Native graph progress", 2026-11-25) | On the new store, in Linux's first release build after C3 (board wait; the Maintainer approves host and list) |
| Linux: the Git reference verification file failed a protected mutation fixture, "unpassed pending disposition" (same section) | Unknown from the record whether it was fixed. It reruns in Linux's first build; if it still fails, it goes to the Maintainer |
| Windows host fill: remaining named batches after `a8f99107`, count not recorded (same section; "Larger VM replacement runs await authorization") | On the new store, Windows' first release build (board wait; Maintainer approval) |
| Mac: 114 receipts expired by snapshot eviction (same section) | Moot: the fresh start re-acquires every Mac receipt in its first build |
| One shuffled release sample per native host (`84fe2c51`) | On the new store after each host's first build (board wait; Maintainer approval) |
| Security Review of 2026-11-26 ("Shipped-template implementation"), blocking: guard `templates/modules/team-gated/content_scan_allowlist.txt` in `tests/test_security_stack.py` and `templates/skills/_lib/` in `tests/security/test_code_map.py` | That plan's amendment response said the Maintainer's 2026-11-26 rule disposed of byte-only findings, and neither guard is present at HEAD. Under the body-edit rule both reads matter again. To the Maintainer to keep (recommended: add them in `dev/plans/2026-11-30-results-store-promise-block-hashes-plan-2.md`'s C4, the second as a named set) or drop |
| Template promise admission Security Review, blocking 1 to 3 | Closed in code by `0db8abf1`, per that plan's response; no later review is recorded. Finding 2's rule (an unreadable newer failure stays a gap) is kept here by row 11's held comparison |
| "The second project's command still needs wiring" (2026-11-24 evidence) | Unknown from the record. To the Maintainer: modflow_tools adopts the files as shipped |
| Step 2: installer-lock and AST corrections, "awaits the Maintainer's decision" (2026-11-24 pin section) | Unknown from the record; not this plan's (Step 2 signing work). To the Maintainer |
| That plan's code review and archive closeout | Moot: stopped by the Maintainer's decision |
| 2026-11-24 scoped code Security Review, Blocking 1 (initial build claimed atomically under the lock) | Closed by `955bc38d` (`reserve` inside `write_board`; read in its diff). Kept by C2: `run_command`'s `reserve` is unchanged |
| Same review, Blocking 2 (keep each applicable failure while its receipt lives, or gap) | Replaced by the floor rule (plan 1, as amended here) and row 10; test `same-key-dirty-failure-replaced` |
| Same review, Blocking 3 (persist acceptance after a marked-only canary) | Closed by `955bc38d` (the save runs on `canaryPassed`; read in its diff). Unchanged by this plan |
| Same review, Blocking 4 (runtime origins and pytest with the receipt; identity rechecked inside the writer) | Closed by `955bc38d` (`_validate_runtime`, the `runtime` field, the origin recheck in the writer; read in its diff). Row 13 and C2's `change` keep them |
| 2026-11-25 rolling graph Security Review, 1 (carry from the locked board) | Closed by `e46039e1` (`fresh_report`, `fresh_recovered` inside the writer; read in its diff). C2's `change` keeps it: carried rows come from `project` over the fresh board |
| Same review, 2 (legacy receipt test blob id) | Moot: no legacy receipt survives the fresh start; row 6a drops the `test is None` branch |
| Same review, 3 (release core imported before the checkout check) | Closed: `_certify_core` is imported lazily after admission at HEAD, and `_verify_readers` checks `dev/tools` bytes. C4 checks it |
| Same review, 4 (verified code bytes; an incomplete proof stays a gap) | Replaced: `committed_tree` hashes every blob and returns None on any gap, which rows 7, 8 and 11 turn into gaps |
| 2026-11-25 promise selector port Security Review (a path-only caller of a lost declaration) | Closed by `b947e1fe` per its response (diff summary: `dev/tools/test_graph.py`, 31 lines); never re-reviewed. C4 plants the case against the selector the release uses (Maintainer question 3) |

## Sequence

**Start condition.** All of these hold:
- plan 1's C2 is committed (it carries the three-clause floor rule this plan relies on);
- the older release-certification plan is stopped (it is: `4b6bbed7`);
- `dev/tools/graph_release.py` is clean in the working tree, and `claim_check` shows no claim on it. Each chunk is one commit by explicit paths. Interpreter: Python 3.13 in the `cairn` environment. Code review follows C4.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | `committed_tree`, candidate key, receipt key writing, base version 2; tests. Sonnet. | start condition | readers; release still refuses |
| C2 | `gap_reason` rewrite; `_release_gap`, `_release_verdict`, spot check and `run_command`'s three closures; refusal removed; tests. Opus (see Tier under C2). | C1 | release on keys and Git |
| C3 | Rule text, then closing checks with plain `pytest`. Sonnet. | C2 | rule text; results |
| C4 | Security Review of C1 to C3. A fresh agent on a larger model; it plants cases in a scratch copy and commits nothing but its review. | C3 | appended review |

**C1.** In `graph_release.py`, replace `recover_legacy_snapshots` with `committed_tree` (the reader above) and delete `verify_snapshot_code`. `validate_current_base` checks base version 2 (shape, host, `_origin_tree(head) == tree`) and returns a gap reason otherwise. In `test_graph_run.py`, the certification path computes the candidate key once after `candidate.verify()` and writes it on new receipts; `merge` in `test_graph_certify.py` writes base version 2.

Tests (fixture `graph_root`):
- `test_committed_tree_matches_the_selectors_revision_reader` (`committed_tree` equals plan 1's `read_revision` for one commit). Mutation: skipping the blob-hash check, with a planted bad payload.
- `test_committed_tree_reads_with_lazy_fetch_and_replace_objects_off` (patched `subprocess.run` records the environment and arguments; `GIT_CONFIG_COUNT` and `GIT_OBJECT_DIRECTORY` are planted in the parent and must not reach the child). Mutation: dropping either setting, or keeping `GIT_*` variables.
- `test_a_tree_id_is_not_accepted_as_a_commit` (`graph_root`): a receipt whose `origin.head` is a tree id is a gap. Mutation: dropping the `X^{commit}` check.
- `test_a_certification_run_writes_the_receipt_key` (the release fixture of `test_documented_release_verdict_keeps_only_complete_named_receipts`, with the release refusal patched off): the new receipt's `key` names the key computed from the candidate commit. Mutation: computing it from the working tree, with an uncommitted edit to a guarded file.
- `test_release_reuses_a_verified_base_commit`, rewritten from `test_release_reuses_a_verified_base_after_retiring_a_root_file`: a base whose commit verifies; one whose tree differs is a gap.

**C2.** `gap_reason(candidate, path, receipt, board, base, *, config, candidate_key, trees, ...)` applies the table rows in order. `trees(head)` is the cached `committed_tree`. The `selected` callable and `recovered` arguments go. Delete `test_release_certification_refuses_until_the_receipt_change`.

After C2, `_release_verdict`, `_run_release_spot_check` and the certification path of `run_command` call neither `read_worktree` nor `board_report`. Selector trees, ids and keys come only from `committed_tree`; every other checkout read is protected by `Candidate.verify`, before and after evidence is read. `trees(head)` caches the selection result per commit pair (not the tree), at most 256 entries. `run_command`'s certification closures:
- `register` (`--collect-roster`) writes collection-only receipts with `key` and no snapshot.
- `change` runs under the writer lock on the fresh board. It first rechecks `candidate.verify()` and the origin environment, as today. It drops a pass or skip when the board `seq` went back after launch; when the file's `fail` record has `seq` above its cutoff, whatever its key, commit or `clean`; when the file's `fail` record is from an uncommitted tree (`clean` false), whatever its `seq`; or when `floors.get(path, 0)` is above its cutoff. Carried rows come from `project` over the fresh board under the new `gap_reason`. Today's removals stay: a row whose test blob is not verified from its commit, and a row for a file that this run acquired or recorded as anything but a pass. It no longer calls `verify_snapshot_code`.
- The base write is version 2, through `merge`.

**Tier.** C2 goes to a larger model (Opus) for the writing, not Sonnet. It rewrites what release evidence accepts in one commit, across `gap_reason` and three closures that interlock. Every earlier chunk in these plans was Sonnet with a larger-model Security Review, but here a design slip in the writing would itself be a release defect.

Tests (fixture `graph_root`, receipts written by hand with a `graph_release.Candidate(...)` as the rewritten base test does):
- `test_release_gap_rules_in_key_terms`, parametrized: `guarded-input-changed`, `owner-body-changed`, `test-comment-changed`, `reverted-after-base`, `replaced-failure-floor`, `newer-clean-failure-matching`, `newer-clean-failure-other-content` (no gap), `same-key-failure-then-pass`, `same-key-dirty-failure-replaced`, `dirty-failure-before-the-run` (a dirty failure at 15, cutoff 20: no receipt is written, and a hand-written one is a gap; mutation: checking dirty failures only above the cutoff), `cutoff-below-floor` (floor 21, cutoff 20: the pass is dropped; mutation: no floor check), `same-key-failure-during-the-run` (the run's cutoff is 20; another worktree records a same-key failure at 21; the certification pass at 22 is dropped, "kept newer applicable failure"; mutation: dropping only for another key), `test-blob-not-at-commit`, `unsupported-git-mode`, `newer-dirty-failure`, `guard-only-failure-held`, `unverified-failure-held`, `baseline-commit-unreadable`, `receipt-key-missing`. Each asserts the table's new outcome. Mutation: removing the row's check makes that case fail.
- `test_release_verdict_ignores_the_working_tree` (`graph_root`). With `Candidate.verify_bytes` patched to pass, an uncommitted edit to a guarded file and an untracked file under a root leave the verdict equal to the clean one. A second case, without the patch, expects refusal, exit 2. Mutation: passing the working tree to `select`.
- `test_documented_release_verdict_keeps_only_complete_named_receipts`, restored. After its body-edit commit, `NEIGHBOR` is a gap, since it guards the fixture's component file whole; a hand-set matching key leaves the input-removal gap open.

**C3.** By exact replacement in `dev/rules/certifying-runs.md`:
- (match the hard-wrapped line breaks of the source) replace "when the same selector used for development leaves the test unselected. A function body edit leaves saved results intact when its declared promise and tracked test inputs are unchanged." with "while its key matches the candidate's key, computed from the candidate commit's Git objects, and the selector, comparing the last certified commit with the candidate, leaves the test unselected. An edit to a guarded owner changes the key, so its receipt becomes a gap.";
- after "Use the same committed candidate on all three hosts." add "The first build after the store change starts from an empty store; older stores are kept but not read.".

Add one Minor `Changed` entry in `CHANGELOG.md`. Gates: `claim_check` per file (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`. Closing checks: `python -B -m pytest -n 8 tests/test_test_graph_port.py` (plain `pytest` with workers until the new store holds this host's results) in a clean detached worktree at the commit, with command and result recorded.

**C4.** In a scratch copy:
- removes each row's check and shows its case failing;
- plants the stopped plan's unreviewed selector cases against the release selector: a path-only caller of a lost declaration (`b947e1fe`), unreadable Markdown and NUL-led guide bytes (`0db8abf1`);
- checks that `_certify_core` is still imported only after admission;
- plants a candidate whose working tree differs from its commit;
- garbage-collects a failure's commit;
- runs `certify --release` with no base.

If C4 changes code, rerun C3's checks.

## Acceptance criteria

- **C1.** `committed_tree` equals `read_revision` where both read, returns None where `read_revision` gives a sentinel, refuses a bad blob, and runs with lazy fetch and replace objects off; a certification run writes the candidate-commit key; base version 2 verifies or is a gap; release still refuses.
- **C2.** Every case in `test_release_gap_rules_in_key_terms` gives the table's new outcome and fails with its check removed; the verdict ignores the working tree; the restored release test passes and release commands run.
- **C3.** The replacements are present; the gates exit 0; the closing checks are recorded.
- **C4.** One record with `**Obligation**: Internal Security Review`, ACCEPT or findings fixed.

## Scope delta

**Scope delta**: preserved. This is plan 1's release side, moved here by the split.

## Verification

**Changed promises.** `graph_release.py`'s module Promises ("Bind saved evidence to its original source..."); `gap_reason`; `committed_tree`; `validate_current_base`; `certifying-runs.md`.

**Format.** None: plan 1's C2 fixes the receipt and base shapes in format 10.

**Signing rule.** The step 2 signing pins every `dev/tools/*.py` this plan edits.

**Board waits (owner: the Maintainer-side session).**
- Each host's first release graph build on the new store, which needs the Maintainer's authorization: the Mac's 141 receipts and Linux's and Windows' are re-acquired.
- The carried open items marked "to the Maintainer" and "unknown" in their table.
- The step 2 signing.

**Not checked.** I ran nothing. I read `gap_reason`, `recover_legacy_snapshots`, `verify_snapshot_code`, `verified_acquisition_tests` and `validate_current_base` at HEAD, and the release-certification plan's later sections (from 2026-11-25 to its stop), not its full record; items marked unknown may be finished somewhere I did not read. I did not check whether `test_graph._run_git` refuses a missing blob or reports it, only that it sets the two Git variables. Whether Git on every host keeps old acquisition commits (`gc`, shallow clones) is not measured; row 7 makes an unreadable commit a gap.

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 2073dd53b24e45dbd15289246d2308473293bdd5
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (4 blocking)
**Elapsed**: unknown
**Tokens**: unknown

I am a fresh Reviewer (Claude Sonnet 5.5). I read the plan, the companion plan's cells, `gap_reason`, `validate_current_base`, `recover_legacy_snapshots`, `verify_snapshot_code`, `_release_gap`, `_release_verdict`, `run_command`'s certification closures and `merge` at 2073dd53.

**Steelman.** A receipt that names its commit and key removes the eviction class that stuck the Mac store, and the plan keeps today's selector as a second test, so no rule can get looser by construction.

**Foundations**
1. **Should this happen?** Yes, by the Maintainer's decision. The rule table is sound: every `return` in `gap_reason` maps to a row except the ones in finding 3.
2. **Best alternative.** The plan itself, with the four fixes below.
3. **What would show it wrong.** A planted case where a dirty working tree, an unreadable baseline or a replaced failure turns a gap into no gap (finding 1; case 2 below).

**Findings**
1. **Blocking: no test, and no sentence, says the release path never reads the working tree.** `_release_verdict` calls `read_worktree` and `board_report`; the plan says only that `selected` and `recovered` go. Add to C2: "After C2, `_release_verdict`, `_run_release_spot_check` and the certification path of `run_command` call neither `read_worktree` nor `board_report`; every tree and key comes from `committed_tree`." Add `test_release_verdict_ignores_the_working_tree` (`graph_root`; patch `Candidate.verify_bytes` to pass; an uncommitted edit to a guarded file and an untracked file under a root; the verdict equals the clean one; mutation: pass the worktree tree to `select`) and a second case without the patch that expects refusal, exit 2.
2. **Blocking: C2 omits `run_command`'s three certification closures.** `register` (collection-only receipts written with `snapshot`), `change` (carry, `failure_evicted`, and `verify_snapshot_code` on newer failures) and the base write are only "wired". Add to C2 one bullet per closure saying what it writes: `register` writes receipts with `key` and no snapshot; `change` drops a result when a newer failure of another key sits above its cutoff or the file's floor passed it, and no longer verifies a failure's commit; the base is version 2. Without them a Sonnet implementer designs release evidence. I recommend a stronger implementer for C2; the author or Maintainer should confirm.
3. **Blocking: rows missing.** (a) `gap_reason`'s "the acquisition snapshot has a different test file" and "test blob could not be verified from its commit" have no row. Add: "Row 6a: receipt `test` is missing or is not the blob at its commit: gap. The `test is None` legacy branch goes." (b) `validate_current_base`'s "unsupported Git mode" is unmapped; add: "`committed_tree` refuses any mode but 100644, 100755 and 120000: gap." (c) The key reader must be named: security_check's reader raises on a missing blob and drops `GIT_NO_LAZY_FETCH`, while `read_revision` turns a missing blob into a sentinel. Say that `trees(head)` uses one reader, returns None on any OSError, RuntimeError or ValueError, and that None gives the row 7 gap, not a whole-verdict refusal. A sentinel there is stricter, a lazy fetch is not named.
4. **Blocking: the ordering paragraph is false and "Questions for the Maintainer: None" is wrong.** `git log 84fe2c51..HEAD -- dev/tools/graph_release.py` shows `8a232159`, and the working tree has 40 uncommitted lines there. The author name is shared, so the check cannot say "from that plan". Replace the start condition with: "`dev/tools/graph_release.py` is clean in the working tree, `claim_check` shows no claim on it, and the owner of `2026-11-24-graph-release-certification.md` has recorded that it adds nothing more to it." Ask the Maintainer: "Plan 2026-11-24 still holds open host fills and its receipts live in the old store, which nothing will read. Close it at its current code, or rebuild its evidence here and keep it open?"

**Non-blocking**
5. **Floor cases.** Case 1 (receipt 10, same-key failure 12, same-key pass 14): gap by row 11, since the failure record stays and a later pass does not clear it; today's loop does the same. Add one sentence saying so. Case 2 (failure 12, other key, replaced by a third key): decided by row 10, floor 12, gap. Add "below" means `seq < floor`; a receipt and a failure written in one save share a `seq`.
6. **Dirty failure is the right direction** (`newer-dirty-failure` is named); say the cost: any failing dirty run on any worktree gaps older receipts.
7. **Fresh start.** The plan gives the cost only in the board waits. Add to the Build summary: "Cost: every host reruns its ordinary roster and its first release build; the Maintainer approves each host and file list before it starts; `test-graph/` is never read." Rule-text replacements in C3 span hard-wrapped lines; match the line breaks.
8. **Release stays gapped** for any test with an `unresolved` guard (plan 1, D8). Name those files here.
9. **Missing tests.** Receipt `key` written by certify; "release commands run" after C2; a pruned baseline.
10. **Chunks and prerequisites.** Four chunks. Gating on plan 1's C5 is prudence, not need; the shipped capability needed is plan 1's C2. Say so.
11. **Between the plans.** Refusal text and commands are in plan 1 only (`certify --release`, spot check, `run --certification`); no commit lets a weaker verdict out.

**Not covered.** I ran nothing; I did not read plan 1's `board_report` code, `_save_run`, or the other plan's full record. Over 400 words: eleven findings, four needing exact words.

## Response -- Claude Opus 5.5 (author) -- 2026-11-30

All four blocking findings are fixed in the operative cells. The Maintainer has settled finding 4's question, and the non-blocking findings are applied.

1. **Blocking, fixed.** C2 states that `_release_verdict`, the spot check and the certification path of `run_command` read neither `read_worktree` nor `board_report`, and adds `test_release_verdict_ignores_the_working_tree` with its refusal case and mutation. The Build summary says it too.
2. **Blocking, fixed.** C2 now gives the words for each of the three closures: `register`, `change` (cutoff, floor, no `verify_snapshot_code`, carried rows from `project`) and the version 2 base write. C2's tier is Opus, for the reason given under it.
3. **Blocking, fixed.** Rows 6a and 6b are added. The reader is named: `committed_tree` on `test_graph._run_git` with lazy fetch and replace objects off, which returns None (never a sentinel). It also serves `_origin_path_config` and `verified_acquisition_tests`. None gives the row's gap; only an unreadable candidate refuses the whole verdict. New test for the reader's settings.
4. **Blocking, fixed by the Maintainer's decision.** The new start condition: the roster plan's C1 and C2 are committed, plan 1's C2 is committed, the older plan is stopped, and `graph_release.py` is clean and unclaimed. The decision is quoted, and the older plan's open items are listed with their fates.
5. **Fixed.** Row 11 decides the hand-worked case (receipt 10, failure 12, pass 14: gap), with case `same-key-failure-then-pass`, and defines "below".
6. **Fixed.** The cost of a dirty failure is stated.
7. **Fixed.** The fresh-start cost is in the Build summary, and C3 says to match hard-wrapped lines.
8. **Fixed.** The two D8 files are named as always gapped.
9. **Fixed.** Receipt-key test added; "release commands run" is in C2's acceptance; a pruned baseline is case `baseline-commit-unreadable`.
10. **Fixed.** The gate is plan 1's C2.
11. **Noted.** No change.

**Not checked.** I ran no tests or graph commands. Items marked unknown in the carried table may be finished in records I did not read. Elapsed: about 20 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- The start condition "`git log 84fe2c51..HEAD` shows no commit from that plan" (false; finding 4).
- "Questions for the Maintainer: None" before the decision on the older plan.
- C2 as Sonnet.
- "`verified_acquisition_tests` unchanged": it now reads through `committed_tree`.

## Plan review -- Claude Opus 5.5 (Reviewer, Internal Security Review) -- 2026-11-30

```
Reviewed commit: 6fcb0205d12b46b556b37a6d86cddb33f8eba0f5
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (4 blocking)
**Elapsed**: about 30 minutes
**Tokens**: unknown

I am a fresh Reviewer (Claude Opus 5.5) doing the Internal Security Review. I read, at 6fcb0205: this plan; plan 1's operative cells; the strategy note; all of `dev/tools/graph_release.py`; in `dev/tools/test_graph_run.py` `board_report`, `merge_run`, `_positive_block_reason`, `_release_gap`, `_collect_release`, `run_command` with `register` and `record`/`change`, `certify_command`, `_release_verdict`, `_run_release_spot_check`; `dev/tools/test_graph_certify.py`; `release/security_check.py`'s readers; `dev/tools/test_graph.py`'s `_run_git`, `_verify_revision`, `_read_blobs`, `_list_revision`; and the stopped plan's Security Reviews.

**Conclusion.** The core move is sound: the selector comparison is kept whole, between the same two trees (the base commit, or the receipt's commit when there is no base, against the candidate commit), both now read from Git, with the same holds for failures; the key can only add gaps. No change to a committed file that gaps a receipt today leaves it usable under row 9. Two closure rules do loosen it, though: the certification run's `change` closure as worded, and a failure replaced by one of the same key.

**Foundations**
1. **Should this happen?** Yes, by the Maintainer's decision; row 9 keeps today's comparison and adds the key -- `gap_reason` line "if path in selected(baseline_snapshot, baseline_head)".
2. **Best alternative.** This plan, with today's failure-retention rule kept as a floor (finding 2).
3. **What would show it wrong.** A pass recorded while a same-key failure arrives during a certification run (finding 1).

**Row-by-row check against `gap_reason` and its helpers (today's return, the plan's row, my mark).**
- "no certification receipt": row 1, equal.
- "no acquisition identity"; "acquisition source or host does not match": row 2, equal (unchanged code). Row 2 misstates today: pytest is only checked non-empty and `environment` only for shape; neither is compared (non-blocking 6).
- "missing an exact collection"; "does not match the independent collection": row 3, equal. Both check the receipt against itself; nothing re-collects at verdict time, today or after.
- "snapshot identity is malformed": row 4, equal.
- "sequence is missing or invalid": row 5, equal.
- "test blob could not be verified"; "differs from its verified commit"; "snapshot has a different test file": rows 6 and 6a, equal.
- "has no candidate identity"; "input record is missing or expired" (both forms); "could not be recovered from its commit": row 7, equal (Git unreadable means gap for that receipt).
- Baseline `verify_snapshot` problem: row 8, equal.
- "the test or a guarded input changed": row 9, at least as strict. The selector is kept; the key adds gaps. Each probe the brief named (a file read but not imported or guarded, a data file named only in text with `text_guards` off, `import *` or `getattr`, a test edit, `pyproject.toml` pytest settings, the roster, `tests/security_manifest.py`, the graph tools) gives the same selector result as today, because the trees compared are the same. Conftest hooks and setup constants move from no gap (`setupReview`) to a gap (D2).
- "failure_evicted": row 10, stricter only when keys differ. It is weaker than today for a same-key replacement (finding 2).
- Newer failure `verify_snapshot` problem and "a newer matching run failed": rows 11 and 12, equal for the one remaining failure.
- Runtime, native, phase, skip and passing-case returns: row 13, equal.
- `validate_current_base`: malformed or other host, tree mismatch, missing, differs, "unsupported Git mode", "code could not be verified", "could not be verified": rows 6b, 7 and 8, equal.
- `_release_verdict`: an exception while verifying the candidate gives exit 2; an environment the board has not accepted gives exit 1; the final `candidate.verify()` runs when there are no gaps. These have no row; they are unchanged (non-blocking 7).
- `open_candidate`, `Candidate.verify` and the acquisition checks (`receipts`, `collect_nodes`, `_validate_runtime`, `_validate_phases`) are unchanged; this plan does not touch them.

**Findings**

1. **Blocking: the `change` bullet keeps a pass over an applicable failure.** Today `change` drops a certification pass when `board_report` on the locked board shows a newer failure that still applies ("kept newer applicable failure"). C2's words drop it only for "a newer failure of another key", the failure that does *not* apply. Planted case: the run launches at board `seq` 20, so the cutoff is 20. Another worktree at the candidate commit records file T failing at `seq` 21, under the candidate's key. The certification run's T then passes, and its receipt is written at `seq` 22. Row 11 sees no failure above 22, so the receipt counts. Today it is never written. Replace the `change` bullet with:
   > "`change` runs under the writer lock on the fresh board. It first rechecks `candidate.verify()` and the origin environment, as today. It drops a pass or skip when the board `seq` went back after launch; when the file's `fail` record has `seq` above its cutoff, whatever its key, commit or `clean`; or when `floors.get(path, 0)` is above its cutoff. Carried rows come from `project` over the fresh board under the new `gap_reason`. Today's removals stay: a row whose test blob is not verified from its commit, and a row for a file that this run acquired or recorded as anything but a pass. It no longer calls `verify_snapshot_code`."
   Add case `same-key-failure-during-the-run` to `test_release_gap_rules_in_key_terms`. Mutation: dropping only for another key.

2. **Blocking: a same-key replacement of a failure hides it with no floor.** Plan 1 raises `floors[path]` only when a failure is replaced by one with a *different* key. Today each failure above a receipt keeps its own snapshot until eviction, and eviction gaps the receipt. That rule was the stopped plan's 2026-11-24 code Security Review, Blocking 2: "Preserve each applicable failure's original snapshot and order while its release receipt is live, or leave a gap when the evidence is lost". Case: receipt at `seq` 10; a dirty failure at 12 (a gap, by row 11); a clean failure at 14 with the same key, on another commit, replaces it with no floor. Row 11 then judges only the clean one, so the plan's own sentence "gaps that file's older receipts until re-acquired" is false. I did not build a selector input where the clean failure is picked while the dirty one was not. The table must show strictness, though, not rely on it. Add to C1:
   > "In `merge_run`, when a `fail` record whose `seq` is above that file's receipt `seq` is replaced, by a failure of any key, `floors[path]` rises to the replaced record's `seq`."
   In row 11, replace "Replaced failures are covered by row 10." with "A replaced failure that sat above the receipt raises the floor whatever its key, so row 10 gaps the receipt." Add case `same-key-dirty-failure-replaced`.

3. **Blocking: the reader leaves the closed release Git posture.** `_run_git` drops only seven location variables. It sets `GIT_NO_LAZY_FETCH`, `GIT_NO_REPLACE_OBJECTS` and `GIT_ALLOW_PROTOCOL` only when called with `local=True`, which the plan does not say. `_read_blobs`, `_list_revision` and `_verify_revision` call it without `local=True`. Today `_origin_path_config` and `verified_acquisition_tests` read through `security_check`, which drops every `GIT_*` variable and adds `-c core.useReplaceRefs=false`. The stopped plan's 2026-11-25 bound amendment Security Review required "replacement-free Git reads under the existing closed release Git posture". I found no `GIT_*` variable that changes the object bytes, since blobs are hashed, but the plan drops a required posture and misstates `_run_git`. Replace the sentence beginning "It calls `test_graph._run_git`" with:
   > "It runs Git with `release/security_check.py`'s closed environment (every `GIT_*` variable dropped, its `-c` overrides) plus `GIT_NO_LAZY_FETCH=1`, `GIT_NO_REPLACE_OBJECTS=1`, an empty `GIT_ALLOW_PROTOCOL` and `GIT_TERMINAL_PROMPT=0`, and passes `--no-replace-objects` to `rev-parse`, `ls-tree` and `cat-file`. It does not reuse `_read_blobs`, `_list_revision` or `_verify_revision`, which honor replace refs and may fetch."
   In `test_committed_tree_reads_with_lazy_fetch_and_replace_objects_off`, plant `GIT_CONFIG_COUNT` and `GIT_OBJECT_DIRECTORY` in the parent and assert neither reaches the child.

4. **Blocking: three Security Reviews of the stopped plan are carried with no fate.** Each was REVISE, and only an author response follows it: the 2026-11-24 "Scoped code Security Review" (4 findings), the 2026-11-25 "Rolling graph code Security Review" (4) and the 2026-11-25 "Promise selector port Security Review" (1, `b947e1fe`). The template-admission row says "no later review is recorded" and stops there. Rows 9 and 11 rest on the selector, so its unreviewed fixes matter here. Add this row to the carried table:
   > "| 2026-11-24 scoped code, 2026-11-25 rolling graph and selector port Security Reviews (REVISE; fixes per the author's responses; no re-review recorded) | Moot where they concern snapshots, moves or eviction. Kept and checked by C4: the initial build is reserved under the lock; identity is rechecked inside the lock; carry reads the locked board; the release core's bytes are checked before import. C4 also plants the selector-port case (a path-only caller of a lost declaration) and template-admission findings 1 and 3 (unreadable Markdown; NUL-led guide bytes) against the selector the release uses. |"

**Non-blocking**
5. **What a receipt's commit is verified as.** Today and after: an object whose `^{tree}` equals `origin.tree`, holding the receipt's test blob. Nothing checks ancestry or a signature. Neither is needed, since both comparisons are by content. A process that can write the board can forge a passing verdict today too, by setting `base.head` to the candidate; the board was never authenticated. A scratch probe showed that a *tree* id passes as a "commit": `X^{tree}` resolves to X, and `ls-tree` reads it. Add to `committed_tree`: "`rev-parse --verify X^{commit}` must equal X, else None." The snapshot protected only two things: the content actually run, now a dirty-failure gap, and retention despite `gc`, now an unreadable-commit gap.
6. **Row 2's words.** Write "pytest present; environment well formed (not compared)". Otherwise an implementer may add an environment comparison that note item 7 rejects.
7. **Name the verdict-level rules** (exit 2 on candidate refusal, exit 1 on an unaccepted environment, the final recheck) as unchanged.
8. **"Never reads the working tree" overclaims.** `accepts_skip` reads test source from the checkout, and `open_candidate` reads the roster, `pyproject.toml` and the gate manifest from it. `environment_fingerprint` and pytest read it too. All of them rest on `Candidate.verify`'s exact-byte check, which is unchanged. Say so: "Selector trees, ids and keys come only from `committed_tree`. Every other checkout read is protected by `Candidate.verify`, before and after evidence is read." The unpatched case of `test_release_verdict_ignores_the_working_tree` (exit 2) is the guard.
9. **Cost.** With one failure commit per file, a verdict may read and select about 150 commits. Cache the selection result per commit, not the tree, or bound the cache.
10. **Interim.** I confirmed it with `git grep -F` (known positive: `dev/tools/test_graph_run.py` imports `graph_release`). No `release/` script or `dev/tools/consumer.py` calls `graph_release` or a release verb; `release/RELEASE_PROCESS.md` only documents the CLI. Older code cannot certify a newer candidate: the root comes from the script's own folder, and `_verify_readers` and `_module_at` refuse foreign code.
11. **"Unknown" items that could let the step 2 signing proceed on unverified evidence:**
    - The Linux protected mutation-fixture failure: if it passes on rerun, the fresh store has erased the failure, so give it a disposition first.
    - The `templates/skills/_lib/` guard for `tests/security/test_code_map.py`: if dropped, receipts survive `_lib` edits.
    - The unreviewed selector fixes (finding 4).
    - The step 2 installer-lock and AST corrections.
12. **Plan 1 has moved** (`7041c416`: four keyed passes); its single failure and floor rule are unchanged, so these findings stand.

**Chunks.** C1 is safe to stop after, because the refusal stays. C2 is one commit. With findings 1 and 2 worded, no closure leaves a security choice to the implementer.

**Not covered.** I ran no tests or graph commands. I did not read `_save_run`, `find_misses`, `_valid_board` or the C3 rule text against the code. I did not try to construct a non-transitive selector case for finding 2. I read the stopped plan's Security Reviews, not its whole record. I gave no further time to proving forged-board equivalence.

## Response to the Internal Security Review -- Claude Opus 5.5 (author) -- 2026-11-30

All four blocking findings are fixed in this plan's cells; finding 2 rests on a change to plan 1, stated below. The non-blocking findings are applied. Under the coordinator's instruction I did not edit plan 1, which is with its Internal reviewer.

1. **Blocking, fixed.** C2's `change` bullet now carries the reviewer's words: it drops a positive when the file's failure is above the cutoff whatever its key, or the floor passed the cutoff. New case `same-key-failure-during-the-run`, with its mutation.
2. **Blocking, fixed here; requires this change in plan 1.** In plan 1's drop rule, replace "When a `fail` record is replaced by a failure with a different key, `floors[path]` becomes the replaced failure's `seq` (it never goes down)." with:

   > "When a `fail` record is replaced, `floors[path]` rises to the replaced failure's `seq` (it never goes down) if the new failure has a different key, or if the file's release receipt has a `seq` below the replaced failure's. A same-key replacement with no receipt below it raises no floor: the new failure already outranks every older positive of that key by `seq`."

   In plan 1's property test, add the assertions "a receipt below a replaced failure always ends below the floor" and "a same-key replacement with no receipt below never raises the floor". The model must add receipts (one per file, written by certification saves at their own `seq`) and same-key replacements, including dirty failures. Cost: when a receipt exists, passes of other keys below the replaced failure also stop counting; that is rare and needs only a rerun.

   Here: row 11 says a replaced failure above the receipt raises the floor whatever its key; new case `same-key-dirty-failure-replaced`; the start condition requires plan 1 to carry the amended rule.
3. **Blocking, fixed.** `committed_tree` uses the closed release environment plus the four variables, and passes `--no-replace-objects`. It does not reuse the selector's readers. It lists exactly, keeps the size caps and returns None on any error. A commit must be a commit (`X^{commit}` equals X), whose tree equals `origin.tree` and which holds the receipt's test blob. Tests: the planted-environment case, and `test_a_tree_id_is_not_accepted_as_a_commit`.
4. **Blocking, fixed.** The carried table gains nine rows, one per finding of the three reviews. Six are closed by `955bc38d`, `e46039e1`, `b947e1fe` or a lazy import at HEAD, each checked against its diff. Three are replaced by this plan's rules. None goes to the Maintainer as a finding, but the unreviewed selector fixes are a question before the signing. C4 plants their cases.
5. **Applied.** The commit verification sentence is in the Reuse paragraph.
6. **Applied.** Row 2's words.
7. **Applied.** Row 14 records the verdict-level rules as unchanged.
8. **Applied.** "Never reads the working tree" is corrected to the reviewer's wording.
9. **Applied.** The selection cache is per commit pair, at most 256 entries.
10. **Noted.** The interim refusal is confirmed by the reviewer's search; no change.
11. **Applied.** The four items are the "Questions for the Maintainer before the step 2 signing", each with my recommendation; I decided none.
12. **Noted.** Plan 1's four-pass rule leaves the single failure and floor; these findings stand.

Status: `ready-to-implement`. Both required passes are answered, and the start condition requires plan 1 to carry the amended floor rule.

**Not checked.** I ran no tests or graph commands. I read the diffs of `955bc38d` and `e46039e1` by grep for the named changes, not in full, and `b947e1fe` by its summary only. I did not model the amended floor rule. Elapsed: about 30 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- C2's `change`: "drops a result when a newer failure of another key sits above its cutoff" (backwards; finding 1).
- Row 11: "Replaced failures are covered by row 10" (false for same-key replacement; finding 2).
- The reader on `test_graph._run_git` (finding 3).
- "The release path never reads the working tree" (overclaimed; non-blocking 8).

## Plan change -- Claude Opus 5.5 (author) -- 2026-11-30

**Prior reviewed commit**: `e5e97296`.
**Replacement commit**: this commit.
**Affected cells and dependencies**: Build summary status, the case-by-case table (row 11), C2 (`change` and its tests).

**Source**: plan 1's Security Review of the amended floor rule (`2e31ddfc`). Its model reaches zero broken sequences only if the release path refuses to write or count a receipt in three cases. Without that rule, 4,305 sequences break on the release side.

**The three conditions against the cells:**
- *Stored failure has the receipt's key with `seq` above the run's launch cutoff.* Already covered: since `e5e97296`, C2's `change` drops a pass when the file's failure is above its cutoff whatever its key. Case `same-key-failure-during-the-run`.
- *The run's cutoff is below `floors[path]`.* Already covered by the same bullet ("`floors.get(path, 0)` is above its cutoff"). This change adds the planted case `cutoff-below-floor`.
- *Stored failure is from an uncommitted tree.* Not covered for a dirty failure at or below the cutoff. Added to `change` (refuse at any `seq`) and to row 11 (such a failure gaps the receipt at any `seq`). Case `dirty-failure-before-the-run`, with its mutation.

**Required obligations**: Internal Security Review (the same reviewer reads this with plan 1's change).

**Not checked.** I ran no tests and did not run the reviewer's model against these words. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- Row 11's "the file's one `fail` record above the receipt: dirty, gap" alone, which missed a dirty failure at or below the cutoff.

## Security Review of the floor-related refusals -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 624d8f9e
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: ACCEPT
**Findings**: raised (0 blocking)
**Elapsed**: about 10 minutes
**Tokens**: unknown

**The three refusals against my model's assumption.** Each is at least as strict, and none is weaker:
- `change` drops a certification pass when the stored failure is above the cutoff for any key; my model assumed only the receipt's key.
- It drops one when the stored failure is dirty, at any `seq`; my model assumed only above the cutoff.
- It drops one when `floors[path]` is above the cutoff, which matches my model.

Both the write and the later use are covered. `change` refuses the write. A stored receipt is a gap below the floor (row 10), for a dirty failure at any `seq`, and for an applicable clean failure above it (row 11).

**Model (measured).** I used these rules and plan 1's floor rule as worded at 48ac195c. Over 300,000 sequences, 0 broke. Removing the different-key clause or the receipt clause of the floor rule is detected (10,942 and 7,545 broken).

**Not covered.** I did not read the rest of this plan's change or its other reviews. I ran no tests or graph commands.

## Closing response -- Claude Opus 5.5 (author) -- 2026-11-30

**Final Security read** (`0b85d2bd`): ACCEPT, with no findings. With both plans' final words, the reviewer's model found 0 broken sequences in 300,000.

**Reread against plan 1 as it now stands.** Corrected:
- row 10's "Stricter" note, which named only the different-key clause, now names all three clauses of plan 1's floor;
- the start condition is reduced to plan 1's C2 (which carries the floor rule), the stopped older plan, and a clean, unclaimed `graph_release.py`; the roster plan is archived;
- the closing check is `pytest -n 8`;
- the row-15 set rule is added as a marked forward note for plan 2, not as a rule here.

Checked and consistent:
- C2's `change` covers all three refusals (failure above the cutoff of any key; a dirty failure at any `seq`; the cutoff below the floor);
- row 11 matches;
- the Git reader's closed posture and commit check;
- C2 on Opus.

**Status**: `ready-to-implement`.

**Not checked.** I ran no tests or graph commands. Elapsed: about 10 minutes. Tokens: unknown.

## Plan change -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The forward note for row 15 carries plan 2's final words, supplied by plan 2's author after its Security Review (`a63e8e16`). The note is still not a rule of this plan: plan 2 adds the row when file sets exist. No obligation of this plan changes. Status stays `ready-to-implement`.

## Plan change -- the Maintainer, chat, 2026-11-30 (scribed by Claude Sonnet 5.5)

> "Get rid of release receipts and failed canary--provided the code we have now does what we need it to green graph certifies"

Not built. A green graph certifies (`python -B dev/tools/test_graph_run.py certify`); the Maintainer said earlier: "A green graph certifies. That's it. Nothing fancier than that."


## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
