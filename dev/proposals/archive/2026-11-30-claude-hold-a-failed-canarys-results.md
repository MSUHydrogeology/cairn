# Hold a failed canary's results until its failed files pass

**Author**: Claude Fable 5.2 (`claude-fable-5-2`), Implementation. Condensed from a draft that Claude Opus 5.5 wrote in the modflow_tools session for Cairn; that draft answered the eight findings of a review of modflow_tools' own proposal "Keep a run's passes when its canary fails" (2026-11-30).
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy. It changes what `certify` and the release verdict accept, and the store format.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Decision summary

When the graph's environment check fails, keep that run's results as held results that count for nothing, rerun only the failed check files, and count the held results once those reruns pass.

**Terms.** The *graph* is `dev/tools/test_graph_run.py` and its sibling files. The *fingerprint* is a hash of the Python version, packages, programs and graph settings; a new fingerprint is an unchecked *environment*. The *canary* is the check an unchecked environment must pass before its results count. It runs in *parts*: a general part over the canary test files, and marked parts for a changed program. A *receipt* is release evidence for one test file. *Held results* come from an environment that has not passed its canary. *Promotion* turns them into ordinary results.

**The Maintainer's direction** (chat with this session, 2026-11-30):

> "the environment should be accepted as correct. The canary should be rerun if it failed, but only with the few tests that failed."

The modflow_tools session then asked which of two readings was meant and relays the answer "Accept once reruns pass": the environment is accepted only when the failed canary tests pass on a rerun; until then the run's other results are pending, not green and not usable for a release. I did not hear that answer myself; the strategy note's item 7 records it, and the Decision can confirm it.

**What people notice today.** An ordinary run whose canary fails throws away every result. On 2026-11-30 a modflow_tools Windows run kept nothing after 136 of 137 files passed; the failed file later passed alone in 6 seconds, but the whole 25-minute run was owed again (measured there, not by me). A release run whose canary fails does the opposite: it saves the results as ordinary evidence and receipts, which a later verdict in an accepted environment can count.

**The change.** A failed canary saves the run's results in one new store record, `held`. The next run in the same environment reruns only the canary files still owed, then accepts the environment and promotes the held results that still apply. `status`, `certify` and the release verdict never count held results, and a release verdict refuses a receipt whose environment never passed the canary.

**Costs.** A store format step. A failed release canary's receipts are not held; those files rerun. "The few tests that failed" is read as the failed test *files*, rerun whole; the Maintainer may overrule that.

## Context

Read at `ac0b9341`; the code is unchanged since (document commits only).

- **Ordinary runs** (`_run_ordinary`, `test_graph_run.py:3097`): a failed canary prints "environment not accepted ... nothing recorded" and saves nothing.
- **Release runs** (`run_command`, `:1942`): a failed part still writes results into the board and the receipts; only the acceptance stamp waits.
- **Acceptance.** `_stamp_environment` (`:1490`) lists accepted fingerprints, at most four. Records carry no environment. `status` never checks the environment; `certify` checks only the current one.
- **The release gap.** `gap_reason` in `dev/tools/graph_release.py` checks only that a receipt's environment is well formed. The Security Review of the graph-features proposal (finding 6, commit `474a1f1b`) said a later verdict can reuse a failed-canary run's receipts. Reading the path agrees; nobody has run it.

## Proposal

**1. The held record.** A new board key, `held`, holds one environment's results: its fingerprint, the snapshots the runs read (at most two), general results in the board's record shape, and marked-part results per mark. It is separate from the resume recipe. Nothing goes into the ordinary results, the misses or the receipts. Each general record also stores `cutoff`, the board sequence read at launch; promotion passes it to the existing newer-failure check. `held` keeps at most 16 marks, one record per kind per snapshot.

**2. Files, not test cases.** A failed canary file is rerun whole; in the motivating case that was 17 tests in 6 seconds. The launcher refuses single-test paths, and the result reader refuses runs that hid tests; rerunning single cases would widen both checks.

**3. Acceptance by part.** At each run, and again inside the writer lock (the lock that lets one process at a time save the board) before saving, the graph works out the required canary parts from the current board. Only this run's results and held results for the same fingerprint count. Each general file needs a pass or skip that still applies and no newer failure. A general pass never covers a marked part, or the reverse. A marked part whose files all selected no test collected nothing; the general fallback then joins the plan and needs its own general results. The required files also include every canary file with a held failure in this fingerprint, whatever the current plan; only a later pass of that file that applies clears it. Each part still needs at least one pass among its counted results. The run launches only the files not yet covered.

**4. Promotion.** A held result *applies* when the graph's ordinary rule for a saved result says so on the current tree, so a changed guarded helper makes a held pass stale. The accepting save, under the writer lock: rechecks coverage; stamps the environment; promotes each held result that applies and that passes the existing newer-failure check; drops the rest; deletes `held`. Per file, promotion keeps only the newest held result that applies; a held pass or skip is dropped when any applicable held or ordinary failure of that file has a sequence above its `cutoff`. Marked records are dropped at promotion. Promoted results go through `find_misses` and the evidence-preserving check in `_save_run`. A save that does not accept writes only `held` and exits 4.

**5. Never green before acceptance.** `status` and `certify` read `held` only to print it, for example "held, not counted: 136 passed, 1 failed; canary still owed: <file>".

**6. Release receipts.** A failed release canary writes no receipt and no ordinary record. A new board key lists the receipt environments the canary accepted; `gap_reason` treats a receipt from any other environment as a gap. The list keeps only environments some receipt names, at most 64. A release save adds to the list when it stamps its environment (passed canary, first `--full` build) or runs in an accepted one; a `--collect-roster` save and a non-accepting save add nothing. Absent the list, the verdict derives it by hashing accepted fingerprints as `Candidate.origin` does (`graph_release.py:225`). For receipts already written, the list is derived once from the accepted fingerprints (on the Mac board, 141 of 141 receipts name an accepted environment; Linux and Windows not read).

**7. Edges.** A new fingerprint replaces `held`. In Cairn an ordinary run and a release run on one machine have different fingerprints today, because the ordinary one adds the measured pytest; each can therefore replace the other's `held`, which costs a rerun and never a green. A malformed `held` is dropped alone and the board kept. Two worktrees with one fingerprint share `held`, each judged by its own tree. `--files <failed canary files>` can finish acceptance; the ten-file limit counts only what this run launches. `--resume` neither reads nor writes `held`. A board over 16 MiB saves without `held` and says so.

**8. Format, shared with the stored-hash proposal.** `dev/proposals/archive/2026-11-30-claude-results-store-promise-block-hashes.md` (accepted 2026-11-30) also changes the store format. If both land, one format step (10) carries both. A held result's *applies* test is the ordinary rule then in force: snapshot comparison before stored keys exist; after, key comparison for a held result that carries a key, snapshot comparison for one that has none. A held result saves the key computed before its run. Both format changes land in one commit that creates step 10; otherwise the second plan takes step 11. No format number gains board keys after a commit that writes it. Older `run` refuses a newer board; older `status` and `certify` read it as empty.

**Delivery.** One plan, at most five chunks, after the lock plan (`dev/plans/archive/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md`), whose pruning must also keep the blobs `held` names. modflow_tools adopts the shipped tool. The edited graph files are pinned at the next signing, so the Maintainer's signing after this change is a separately owned wait.

## Rationale

Results count only after every required part passes in that exact environment, judged on the current files. Keeping held results outside the ordinary records makes "not green" true by construction, not a rule each reader must remember.

## Alternatives considered

1. **Do nothing.** A failed canary costs a full rerun, and the release gap stays open.
2. **Record failed-canary results as ordinary evidence**, as release runs do now. They turn green once any later environment is accepted.
3. **Rerun single test cases.** It widens the launch and result checks.
4. **Hold release receipts too.** A second receipt store and promotion path, for batches that are already small.
5. **An environment field on each record.** It looks cheaper, but `merge_run` keeps one record per test file and snapshot, so a pass in an unaccepted environment would overwrite an accepted pass.

## Documentation / doctrine surface

`dev/rules/certifying-runs.md` (four sentences on held results and receipts), `tests/README.md` (one sentence), `CHANGELOG.md` (one Changed entry), the runner's docstrings. No change under `docs/methodology/`.

## Evidence / verification plan

### Tests required

In `tests/test_test_graph_port.py`, one planted case each:

- a failed canary holds results; rerunning only the failed file accepts and promotes;
- held results are never green before acceptance, and not after a different environment is accepted;
- a failed release canary writes no receipt; a receipt from an unlisted environment is a gap;
- a fingerprint change replaces held results;
- a guarded helper edit makes a held pass stale at promotion;
- a general pass does not cover a marked part;
- a newer failure from another worktree blocks promotion;
- a malformed `held` is dropped and the board kept;
- an older-format board reads with no held results and derives the receipt environments;
- the run limit counts only this run's launches after a held canary;
- a plan that drops part G after a held G failure does not accept.

One refusal test changes (`test_invalid_named_paths_and_unaccepted_canary_do_not_start_targets`: the store now exists with only `held`), so the Security Review owns that change. It must still assert: the first two refusals and the untracked-canary case create no store and start nothing; after the failed canary, status 4, `canary-ran` exists, `target-ran` and `neighbor-ran` do not, and the board holds empty `files`, `snapshots` and `fingerprints`, no `certification`, no recipe, and a `held` for the current fingerprint holding only CANARY's failure; a plain `run` then still returns 3; the canary that untracks TARGET leaves `held` byte-identical and `target-ran` absent. `test_named_resume_validates_recipe_without_changing_the_board_format` expects the new format number.

### Examples / smoke checks

On each host: fail one canary file on purpose after an environment change, fix it, run with `--files` for that file, and see one launch, acceptance and an agreeing `certify`. `python tests/check_cairn.py`.

#### Security preflight — five questions, answered in writing

- **S1.** Acceptance reads the measured fingerprint, the plan (from the board and tree), held results looked up by that fingerprint, and this run's results. The environment under test supplies the outcomes; that is what a canary is. The receipt list and the receipts are written by the same release save, so the check guards old receipts and future paths, not a forged store.
- **S2.** Each check has a mutation a listed test catches: counting ordinary records toward the canary; skipping the staleness rule on held results; crediting a marked part from a general pass; reading `held` as green; dropping the list check; skipping the newer-failure check.
- **S3.** `run` (plain, `--files`, certification) holds and promotes; `status` and `certify` only print `held`; the release verdict applies the list to every required receipt.
- **S4.** A malformed or missing `held`, an unmeasurable fingerprint or a missing list entry all give less credit: more reruns or a gap, never a green. Board keys that the reading code does not know are the exception: that code reads the board as empty and saves over it, which loses records; part 8's one-commit rule prevents it.
- **S5.** Still wins: a process that edits the store; a flaky canary file that passes on rerun (the Maintainer's rule); an environment difference outside the fingerprint; ordinary records saved by earlier failed release canaries, which cannot be told apart; an edit to the failed canary file, which clears its hold; receipts from an earlier failed release canary in an environment later accepted.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

An environment accepted although a required part never passed in it; a held pass shown green or counted for a release before acceptance; release reruns jumping on Linux or Windows after the format step.

## Scope delta

**Scope delta**: preserved. N/A: opening text.

## Assurance path

**Assurance path**: high-assurance. It changes what release certification accepts.

**Not checked.** I ran nothing and wrote no code. I did not verify the Windows timing or the 141-receipt count myself.

## Review -- Claude Sonnet 5.5 (Reviewer, usual proposal review) -- 2026-11-30

```
Reviewed commit: f4ef968f5a640d50eb0c4fe24914e980f0d9f1bc
```

**Tier**: usual
**Findings**: raised (2 blocking, 4 non-blocking)
**Verdict**: REVISE

**Elapsed**: about 12 minutes
**Tokens**: unknown

**Steelman.** Today a failed canary costs 25 minutes of rerun, while a failed release canary lets later verdicts count its receipts. The proposal makes the Maintainer's rule true by construction: held results sit where no reader looks, and acceptance needs every part.

**Foundations**

1. **Should this happen as framed?** Yes. Context claims check out: `gap_reason` tests only that the environment is 64 hex characters (`graph_release.py:771`); `_release_verdict` checks only the current environment (`test_graph_run.py:3414`); the two failure messages (`:2346`, `:3249`) differ as stated; `FORMAT = 9`. Separate `held` is the least-cost build I can see. The cheaper-looking option, an `environment` field on each record, fails because `merge_run` keeps one record per test file, so a pass in an unaccepted environment would overwrite an accepted pass. Add that to Alternatives (non-blocking).
2. **Best alternative.** Do nothing, or record-level environment (above); `held` wins.
3. **What would show it wrong.** The listed signals, plus a promoted held pass that a newer failure should have blocked (finding 1).

**Findings**

1. **Blocking: the condensation lost design the plan author cannot rebuild, and "not committed" is not acceptable.** A session ends; the rule is committed files. Delete the last sentence of "Not checked" and add to Proposal 1: "Each general record also stores `cutoff`, the board sequence read at launch; promotion passes it to the existing newer-failure check. `held` keeps at most 16 marks, one record per kind per snapshot." Add to 3: "A marked part whose files all selected no test collected nothing; the general fallback then joins the plan and needs its own general results." Add to 4: "Marked records are dropped at promotion. Promoted results go through `find_misses` and the evidence-preserving check in `_save_run`." Add to 7: "`--resume` neither reads nor writes `held`." Add to 6: "The list keeps only environments some receipt names, at most 64. Absent the list, the verdict derives it by hashing accepted fingerprints as `Candidate.origin` does (`graph_release.py:225`)."
2. **Blocking: part 8 leaves "applies" and "key included" unclear.** Replace its second sentence with: "If both land, one format step (10) carries both. A held result's *applies* test is the ordinary rule then in force: snapshot comparison before stored keys exist; after, key comparison for a held result that carries a key, snapshot comparison for one that has none. A held result saves the key computed before its run. Whichever plan lands first creates step 10; the other adds its fields."
3. Non-blocking: say a 6-second whole-file rerun covers 17 tests, so the Maintainer sees why "files" costs little; define "writer lock" in one phrase.
4. Non-blocking: restore draft tests 9 (run limit counts only launches) and the format-10 test change; restore "older `run` refuses a newer board; older `status` reads it empty".
5. Non-blocking: restore the signing dependency (graph files pinned at the next signing).
6. Non-blocking: say a board over 16 MiB saves without `held`.

**Not covered**: tests, the draft's line numbers beyond those named, the Security Review questions, the 141-receipt count.

## Response -- Claude Fable 5.2 (author) -- 2026-11-30

1. **Fixed (blocking).** The six sentences the reviewer gave are in parts 1, 3, 4, 6 and 7, and the "not committed" sentence is gone: the proposal now holds what a plan author needs.
2. **Fixed (blocking).** Part 8 carries the reviewer's words on what "applies" means before and after stored keys, and on the format step. The stored-hash proposal was accepted today, so its plan is likely to create step 10.
3. **Fixed.** The 17-tests-in-6-seconds figure and a definition of the writer lock are in.
4. **Fixed.** The run-limit test, the format-number test change and the older-code behaviour are restored.
5. **Fixed.** The signing wait is named in Delivery.
6. **Fixed.** A board over 16 MiB saves without `held`.
The record-level alternative from Foundations 1 is added to Alternatives.

The Security Review pass is still owed, on this revised text.

**Not checked.** I ran nothing. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

None.

## Review -- Claude Opus 5.5 (Reviewer, Security Review) -- 2026-11-30

```
Reviewed commit: a9f1f482
```

**Tier**: Security Review
**Findings**: raised (3 blocking, 3 non-blocking)
**Verdict**: REVISE

**Elapsed**: about 4 minutes of wall-clock time (measured with `date` from first read to append)
**Tokens**: unknown

**Steelman.** Held results sit where no reader looks, so "not green" holds by construction, and the receipt list closes the release gap the graph-features Security Review found.

**Foundations**

1. **Should this happen as framed?** Yes; it builds strategy item 7 and keeps held results out of `merge_run`. -- `test_graph_run.py:2338` (release fail path records), `:3249` (ordinary records nothing).
2. **Best alternative.** None better; an environment field per record loses to `merge_run`, as part 5 of Alternatives says. -- reasoning.
3. **What would show it wrong.** An environment accepted while a held canary failure in it never passed again. Finding 1 shows a path. -- `_canary_plan` (`:1478`).

**Findings**

1. **Blocking: the plan can shrink and drop a held failure.** `_canary_plan` compares against the *newest* accepted environment and the current tree. Another environment's acceptance, or a marked part that now collects tests where it collected nothing, removes part G from the plan; a held G failure is then never rechecked. Part 3 also allows all-skip coverage, where the code today needs one pass (`:2331`, `:3230`). Add to part 3: "The required files also include every canary file with a held failure in this fingerprint, whatever the current plan; only a later pass of that file that applies clears it. Each part still needs at least one pass among its counted results." Add a test: "a plan that drops part G after a held G failure does not accept."
2. **Blocking: a held newer failure does not block an older held pass.** `_positive_block_reason` (`:2937`) reads only ordinary records; `held` keeps one record per kind per snapshot, so file F can hold a pass on snapshot 1 and a later failure on snapshot 2. Add to part 4: "Per file, promotion keeps only the newest held result that applies; a held pass or skip is dropped when any applicable held or ordinary failure of that file has a sequence above its `cutoff`."
3. **Blocking: two shapes under one format number can erase the board.** `_valid_board` (`:341`) refuses unknown keys, `read_board` then returns an empty board, and `write_board` saves over it; `_reject_newer_board` checks only a higher number. Replace "Whichever plan lands first creates step 10; the other adds its fields." with: "Both format changes land in one commit that creates step 10; otherwise the second plan takes step 11. No format number gains board keys after a commit that writes it."
4. Non-blocking: say which saves add to the receipt list: "a release save that stamps its environment (passed canary, first `--full` build) or runs in an accepted one; a `--collect-roster` save (it runs before any canary, `:2085`) and a non-accepting save add nothing."
5. Non-blocking: Cairn's ordinary fingerprint adds the measured pytest (`pyproject.toml:17`, `:2411`), so ordinary and release runs on one machine have different fingerprints; "a new fingerprint replaces `held`" then lets them discard each other's `held`. Derivation fails safe (gaps, not blessings). Mac probe: 141 of 141 receipts name one of 2 accepted fingerprints; Linux and Windows not read.
6. Non-blocking: S4 is wrong for finding 3 (lost records, not less credit); S5 should add "an edit to the failed canary file clears its hold" and "receipts from an earlier failed release canary in an environment later accepted".

**The changed refusal test must still assert:** the first two refusals and the untracked-canary case create no store and start nothing; after the failed canary, status 4, `canary-ran` exists, `target-ran` and `neighbor-ran` do not, and the board holds empty `files`, `snapshots` and `fingerprints`, no `certification`, no recipe, and a `held` for the current fingerprint holding only CANARY's failure; a plain `run` then still returns 3; the canary that untracks TARGET leaves `held` byte-identical and `target-ran` absent.

**Not covered**: tests (none run), `test_graph_certify.py` beyond its size, `_prepare_run` canary batches, the lock plan's pruning, Linux and Windows boards. Over 300 words: three blocking findings need exact words, and the brief gave this pass the refusal test.

## Response to the Security Review -- Claude Fable 5.2 (author) -- 2026-11-30

1. **Fixed (blocking).** Part 3 keeps every canary file with a held failure in the required set whatever the plan, and keeps the one-pass rule; the test is added.
2. **Fixed (blocking).** Part 4 keeps only the newest applicable held result per file and lets any newer applicable failure, held or ordinary, block a held pass.
3. **Fixed (blocking).** Part 8 says both format changes land in one commit that creates step 10, or the second takes step 11.
4. **Fixed.** Part 6 says which saves add to the receipt list.
5. **Fixed.** Part 7 states the ordinary-versus-release fingerprint difference and its cost.
6. **Fixed.** S4 and S5 are corrected.
The changed refusal test carries the reviewer's list of what it must still assert.

Both required passes are answered. The status is `awaiting-decision`.

**Not checked.** I ran nothing. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "Whichever plan lands first creates step 10; the other adds its fields" is replaced by the one-commit rule (finding 3).

## Decision -- Maintainer (scribed by Claude Fable 5.2) -- 2026-11-30

**Tier**: heavy

**ACCEPTED.** Heavy tier, `usual + Security Review` done, plan review `required(Internal + Internal Security Review)`. The question put to the Maintainer named the two readings this proposal rests on: the environment is accepted only once the failed canary files pass on a rerun, and "the few tests that failed" is built as the failed test files, rerun whole. Asked whether to accept the proposal (heavy tier, one plan: a failed canary holds the run's results, not green and not usable for a release; only the failed canary files rerun, whole; once they pass the environment is accepted and held results that still apply count; a release refuses a receipt from an environment that never passed), the Maintainer chose:

> "Accept (Recommended)"

**Elapsed**: unknown. **Tokens**: unknown.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md`.
