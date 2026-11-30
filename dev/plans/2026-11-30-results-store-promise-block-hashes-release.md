# Plan: Results store promise-block hashes, release receipts in key terms

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-results-store-promise-block-hashes.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Build summary

A release receipt will name its commit and key instead of a stored tree state. A receipt applies to a candidate only when its key matches the candidate's key, computed from Git objects at the candidate commit, and today's selector comparison, now read from Git, also leaves it unselected; so every release rule is at least as strict as today's.

**Terms.** *Plan 1* is `dev/plans/2026-11-30-results-store-promise-block-hashes.md`. It defines the key, the record, `floors`, the store and the receipt and base shapes (its C2). A *receipt* is release evidence for one test file. The *candidate* is the commit being certified. The *baseline* is the last certified commit (`certification_base.head`), or the receipt's own commit when no base exists. `tree(c)` is the content at commit `c`, read through the release code's verified Git reader.

**Questions for the Maintainer.** None. The decision can be built without weakening any release rule (table below).

**Between plan 1 and this plan,** release commands refuse (plan 1, C2). This plan's C2 removes that refusal in the same commit that installs the new rules.

## Scope the Maintainer changed

The Maintainer's decision and its words are recorded in plan 1 under "Scope the Maintainer changed". It overrides the accepted proposal's "What stays" and its Security Review finding 1 ("release must stay on snapshots"). That finding's concern still binds: a release decision may not move silently onto a weaker comparison. The table below answers it rule by rule.

## Source proposal

Accepted 2026-11-30, heavy. This plan carries the release side that the Maintainer's decision moved off snapshots.

## Scope

Surfaces: `dev/tools/graph_release.py` (`committed_tree`, `validate_current_base`, `gap_reason`; `recover_legacy_snapshots` and `verify_snapshot_code` removed), `dev/tools/test_graph_run.py` (`run_command`'s certification path, `_release_gap`, `_release_verdict`, the spot check), `dev/tools/test_graph_certify.py` (`merge` with base version 2), `tests/test_test_graph_port.py`, `dev/rules/certifying-runs.md`, `CHANGELOG.md`. Unchanged: the acquisition, collection, runtime, phase, skip and native-case checks, and `project`.

**Reuse.** `committed_tree(candidate, head, config)` is `recover_legacy_snapshots`' body without its snapshot-digest matching. It reads `security_check._committed_blobs` and `_read_committed_payloads`, checks each blob's Git hash, keeps the 20,000-path and 16 MiB bounds and `_origin_path_config`, and returns `(tree, ids)`; results are cached per commit. The candidate's key is `test_graph.result_keys(*committed_tree(candidate, candidate.head, config), config)`, never computed from the working tree.

**Ordering against `dev/plans/2026-11-24-graph-release-certification.md`** (another agent's plan, `revising-code`). Its code last changed `dev/tools/graph_release.py` at `84fe2c51`; what remains open there is host evidence. Start condition: `git log 84fe2c51..HEAD -- dev/tools/graph_release.py` shows no commit from that plan. If one appears, stop and reconcile with its owner before editing. Its remaining host fills cannot run between plan 1's C2 and this plan's C2, and afterwards they are redone on the new store. Its owner is told at plan 1's C2 (board wait below).

## The release rules, case by case

"Today" is `gap_reason` and its helpers at HEAD `c9ac0159`. "Gap" means the receipt does not count.

| # | Case | Today | New |
|---|---|---|---|
| 1 | No receipt | gap | gap |
| 2 | Host, commit, Python, pytest or environment differs, or the commit's tree does not verify | gap | gap (unchanged code) |
| 3 | Collection missing or different | gap | gap |
| 4 | Snapshot identity malformed | gap | the receipt's `key` id is malformed or absent from `keys`: gap |
| 5 | Sequence invalid | gap | gap |
| 6 | Test blob differs from its verified commit | gap | gap (`verified_acquisition_tests` unchanged) |
| 7 | Baseline input record missing or expired | gap | the baseline commit cannot be read from Git, or its tree differs from `base.tree`: gap. A commit stays readable while Git keeps it, so expiry is gone |
| 8 | Stored snapshot bytes do not match Git (`verify_snapshot_code`) | gap | `committed_tree` checks every blob's hash; any failure: gap |
| 9 | Test or guarded input changed: `select(baseline snapshot, candidate)` picks the file | gap | gap when `key_mismatch(receipt key, candidate key)` is not empty, or `select(tree(baseline), tree(candidate))` picks it. Same selector, same baseline, read from Git, plus the key. Stricter: a body edit to a guarded owner (plan 1 D7) and every D1 to D8 case now also make a gap |
| 10 | A newer failure was evicted (`failure_evicted`) | gap | receipt `seq` below `floors[path]`: gap. Stricter: fires whenever a failure is replaced by one of another key, not only at eviction |
| 11 | A newer failure applies: for each `fail` record above the receipt, `select(failure snapshot, candidate, failure=True)` (unverified and guard-only differences held) does not pick it | gap | the file's one `fail` record above the receipt: dirty, gap; clean but its commit unreadable, gap; clean, the same `select(tree(failure commit), tree(candidate), failure=True)` with the same holds; not picked, gap. Replaced failures are covered by row 10 |
| 12 | Newer failure's snapshot missing or unverifiable | gap | covered by row 11 (unreadable commit, dirty record) |
| 13 | Runtime origins, native cases, phases, skips, no passing case on a required file | gap | gap (unchanged code) |

No case moves from gap to no gap. Three cases move from no gap to gap: rows 9, 10 and the dirty failure in row 11. A key match alone never closes a gap the selector opens; a key change alone opens one.

**What replaces `failure_evicted`.** `floors` (plan 1). It is written by an ordinary save on ordinary data, so no ordinary save changes a receipt, which ends the refusal that stopped the Mac store.

**Receipt and base.** Their shapes are fixed in plan 1's C2. Receipt: `origin`, `nodes`, `collection`, `phases`, `skips`, `runtime`, `test`, `seq` and `key`. Base, version 2: `head`, `tree`, `host`, `python`, `environment`, `seq`. A certification run writes the receipt's `key` from `committed_tree` at the candidate. Its ordinary records carry `commit` = candidate head and `clean` = true.

## Sequence

**Start condition.** Plan 1's C5 commit exists, and the ordering check above passes. Each chunk is one commit by explicit paths. Interpreter: Python 3.13 in the `cairn` environment. Code review follows C4.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | `committed_tree`, candidate key, receipt key writing, base version 2; tests. Sonnet. | start condition | readers; release still refuses |
| C2 | `gap_reason` rewrite; `_release_gap`, `_release_verdict`, spot check and `run_command` wired; refusal removed; tests. Sonnet. | C1 | release on keys and Git |
| C3 | Rule text, then closing checks with plain `pytest`. Sonnet. | C2 | rule text; results |
| C4 | Security Review of C1 to C3. A fresh agent on a larger model; it plants cases in a scratch copy and commits nothing but its review. | C3 | appended review |

**C1.** In `graph_release.py`, replace `recover_legacy_snapshots` with `committed_tree` and delete `verify_snapshot_code`. `validate_current_base` checks base version 2 (shape, host, `_origin_tree(head) == tree`) and returns a gap reason otherwise. In `test_graph_run.py`, the certification path computes the candidate key once after `candidate.verify()` and writes it on new receipts; `merge` in `test_graph_certify.py` writes base version 2.

Tests (fixture `graph_root`):
- `test_committed_tree_matches_the_selectors_revision_reader` (`committed_tree` equals plan 1's `read_revision` for one commit). Mutation: skipping the blob-hash check, with a planted bad payload.
- `test_release_reuses_a_verified_base_commit`, rewritten from `test_release_reuses_a_verified_base_after_retiring_a_root_file`: a base whose commit verifies; one whose tree differs is a gap.

**C2.** `gap_reason(candidate, path, receipt, board, base, *, config, candidate_key, trees, ...)` applies the table rows in order. `trees(head)` is the cached `committed_tree`. The `selected` callable and `recovered` arguments go. Delete `test_release_certification_refuses_until_the_receipt_change`.

Tests (fixture `graph_root`, receipts written by hand with a `graph_release.Candidate(...)` as the rewritten base test does):
- `test_release_gap_rules_in_key_terms`, parametrized: `guarded-input-changed`, `owner-body-changed`, `test-comment-changed`, `reverted-after-base`, `replaced-failure-floor`, `newer-clean-failure-matching`, `newer-clean-failure-other-content` (no gap), `newer-dirty-failure`, `guard-only-failure-held`, `unverified-failure-held`, `baseline-commit-unreadable`, `receipt-key-missing`. Each asserts the table's new outcome. Mutation: removing the row's check makes that case fail.
- `test_documented_release_verdict_keeps_only_complete_named_receipts`, restored. After its body-edit commit, `NEIGHBOR` is a gap, since it guards the fixture's component file whole; a hand-set matching key leaves the input-removal gap open.

**C3.** By exact replacement in `dev/rules/certifying-runs.md`:
- replace "when the same selector used for development leaves the test unselected. A function body edit leaves saved results intact when its declared promise and tracked test inputs are unchanged." with "while its key matches the candidate's key, computed from the candidate commit's Git objects, and the selector, comparing the last certified commit with the candidate, leaves the test unselected. An edit to a guarded owner changes the key, so its receipt becomes a gap.";
- after "Use the same committed candidate on all three hosts." add "The first build after the store change starts from an empty store; older stores are kept but not read.".

Add one Minor `Changed` entry in `CHANGELOG.md`. Gates: `claim_check` per file (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`. Closing checks: plain `pytest` on `tests/test_test_graph_port.py` in a clean detached worktree at the commit, with command and result recorded.

**C4.** In a scratch copy:
- removes each row's check and shows its case failing;
- plants a candidate whose working tree differs from its commit;
- garbage-collects a failure's commit;
- runs `certify --release` with no base.

If C4 changes code, rerun C3's checks.

## Acceptance criteria

- **C1.** `committed_tree` equals `read_revision` and refuses a bad blob; base version 2 verifies or is a gap; release still refuses.
- **C2.** Every case in `test_release_gap_rules_in_key_terms` gives the table's new outcome and fails with its check removed; the restored release test passes; release commands run.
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
- Telling the owner of `dev/plans/2026-11-24-graph-release-certification.md` at plan 1's C2.
- The step 2 signing.

**Not checked.** I ran nothing. I read `gap_reason`, `recover_legacy_snapshots`, `verify_snapshot_code`, `verified_acquisition_tests` and `validate_current_base` at HEAD, and the release-certification plan's status and last code commit only, not its full record. Whether Git on every host keeps old acquisition commits (`gc`, shallow clones) is not measured; row 7 makes an unreadable commit a gap.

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
