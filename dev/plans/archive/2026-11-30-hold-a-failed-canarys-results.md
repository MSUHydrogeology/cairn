# Plan: Hold a failed canary's results until its failed files pass

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-hold-a-failed-canarys-results.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Build summary

When the graph's environment check fails, the run's results will be saved as held results that count for nothing; the next run reruns only the check files still owed, and once they pass the environment is accepted and the held passes and skips that still apply become ordinary records (held failures are never promoted: each raises its file's floor), while a release refuses a receipt whose environment never passed the check.

**Questions for the Maintainer.** None. The held-results design builds on the redesigned store without tree states; I found no rule that needs one.

**What this builds on.** Plan 1 (`dev/plans/2026-11-30-results-store-promise-block-hashes.md`): one master store in `graph-store/`, format 10, records with commit, clean flag, key id, environment binding and sequence, `floors`, "applies" as a key comparison, no snapshots, blobs or eviction. The release plan (`dev/plans/2026-11-30-results-store-promise-block-hashes-release.md`): receipts with a key and a commit, `gap_reason` rewritten row by row, `committed_tree`, and a release path that reads neither the working tree nor `board_report`.

**Terms.** The *fingerprint* is the measured environment; its *binding* is `_binding(fingerprint)`, the same hash `Candidate.origin` stores as a receipt's `environment`. The *canary* runs in *parts*: part G (the general `-m` text over the canary folders) and *marked parts* (one program marker's `-m` text each). A part's *required files* are the files `_canary_batch` puts in `RunBatch.wanted` today (roster and host filters; never narrowed by `--files`, except today's fallback file when part G is empty); in `run_command`'s part loop, `wantedPart` after today's tracked, canary-host and release-only filters, with today's one-file fallback. *Held* results live in the board key `held` and count nowhere. A record *applies* when plan 1's key comparison says so: its key equals the current key (plan 1's D9 holds for failures), and a pass or skip is at or above `floors[path]`. A record's *cutoff* is the board sequence read when its file was launched. *Promotion* turns held passes and skips that apply into ordinary records; a held failure is never promoted. The *receipt list* is the board key `certification_environments`.

**Late checks.** Every check on a late pass, skip or receipt also reads the held failures of any binding, so nothing launched before a held failure counts once that failure is saved.

**Format step: 11.** Plan 1 creates format 10; the release plan adds no board key ("Format. None"). This plan's C1 sets `FORMAT = 11` and validates both new keys in the same commit, so no format number gains a key after a commit that writes it.

**From the uncommitted draft** (failed-canary-draft-2026-11-30.md, ignored dev/scratch): the `held` field names, the `none` outcome, the messages and preview line, the `--files` and run-limit rules, the documentation sentences and the test names. Where it differs, the accepted proposal and its reviews win.

**Line numbers** are avoided: the code this plan edits is written by plan 1 and the release plan, so functions are named.

## Scope the Maintainer changed

On 2026-11-30 a Maintainer-approved ordinary run on the Mac (59 test files, 3,010 tests, all passed) recorded nothing: saving would have evicted a stored tree state holding failures newer than five release receipts, and an ordinary save may not change receipts. The Maintainer, in chat on 2026-11-30 (scribed by the coordinating session, Claude Fable 5.2):

> "This \"oldest tree state\" is not something that should exist. A master tree is what we want"
>
> "Green test: commit ID, hashed promise, etc. Doesn't have a \"tree state\""
>
> "I don't care about the exact number, I just want a single master that is current, not some stack of partial graph trees"

The design note carries it (`dev/strategy/2026-11-30-claude-the-promise-graph.md`, item 4). For this plan it removes held snapshots and every snapshot fallback, replaces `failure_evicted` with `floors`, removes blob pruning, and moves the release rules onto the release plan's `gap_reason`.

## Source proposal

Accepted 2026-11-30, heavy, one plan: hold a failed canary's results; rerun only the failed canary files, whole; accept once they pass and count the held results that still apply; refuse receipts from environments that never passed.

## Scope

Surfaces: `dev/tools/test_graph_run.py`, `dev/tools/graph_release.py` (`gap_reason` only), `tests/test_test_graph_port.py`, `dev/rules/certifying-runs.md`, `tests/README.md`, `CHANGELOG.md`. Unchanged: `dev/tools/test_graph.py`, `dev/tools/test_graph_certify.py`, `dev/tools/test_graph_roster.py`, the plugin, the recipe file, the receipt and base shapes.

Useful result: a failed canary costs a rerun of the failed files, not of the whole run (25 minutes for one 6-second file on the modflow_tools Windows host, measured there), and a release can no longer count a receipt from an environment that never passed.

**Reuse.** "Applies" is plan 1's per-record rule from `board_report`'s callback, extracted once as `_record_applies(record, kind, path, keysTable, currentKey, floors)` and called by `board_report` and by this plan's helpers; there is no second staleness rule. Held records follow plan 1's record shape and per-key list rules (`merge_outcomes`). Newer failures use `_positive_block_reason`. Parts come from `_canary_plan`, `_canary_batch` and `run_command`'s part loop; the receipt list hash is `_binding`. Search (`git grep -F` for `held` and the list's names in `dev/tools`): only the unrelated `held_failure`.

### The held record (C1)

Board key `held`, valid at format 11 and later (checked as `board['format'] >= 11`, never `== 11`):

| Field | Content | Cap |
|---|---|---|
| `environment` | binding of the fingerprint the held runs measured | one environment |
| `seq` | board sequence of the last holding save | at most board `seq` |
| `keys` | `{key id: {entry: value}}`, checked as plan 1 checks the board's `keys`; its own table, so plan 1's key pruning never touches it | ids some held record names |
| `files` | general results (part G, spread, selection): `{path: {pass: [..], skip: [..], fail: [..]}}` | plan 1's caps: 4 passes and 4 skips with distinct keys, one positive per key, 1 failure |
| `parts` | `{marked -m text: {path: {pass, skip, none: [..], fail: [..]}}}`; `none`: the marker selected no test in that file; `none` is a positive under the same caps (at most 4, distinct keys), and a `none` removes a same-key pass or skip and the reverse | 16 texts of 1 to 200 printable characters |
| `canaryFailures` | `{-m text: {path: seq}}`: each canary file whose run in that part failed, with its newest failure's `seq`; part G's key is the general `-m` text | 17 texts; `_MAX_PATHS` each |

A held record is plan 1's record (`commit`, `clean`, `key`, `environment`, `seq`, `seconds`, `skipped`, `worktree`) plus `cutoff`, a count below its `seq` read at the launch that produced that result; a later save never rewrites an existing record's `cutoff`. Its `key` is the one computed before its run (`plan.keys[path]`, or the release path's candidate key) and names an id in `held.keys`. Its `environment` equals `held.environment`. A well-shaped path that is no test file of this table is kept unchanged, as plan 1 keeps board records.

**Dropped alone.** `_valid_board` checks `held` last, with a new `_valid_held(held, board, config)`. A malformed `held`, or `held` below format 11, is deleted and the rest of the board is kept; it never makes the board read as empty, so plan 1's write refusal is never triggered by `held`. A holding save checks its own `held` with `_valid_held` before writing and records nothing if it fails.

**Size.** Plan 1 records nothing above 16 MiB. Before that refusal, `write_board` deletes `held` (raising floors, below), prints "held results not kept: the board would exceed 16 MiB", and serializes again.

**Pruning.** Plan 1 deletes the blob store, `_store_blob_references` and pruning, so this plan has nothing to keep from pruning. Of the lock plan, the writer lock and `write_board`'s `prepare` and `published` hooks remain, and every `held` write happens under the lock.

### Lost failures raise the floor (C1 to C3)

When a held failure leaves `held` without becoming an ordinary failure record, `floors[path]` rises to that failure's `seq` (never down). A helper `_raise_lost_floors(board, records)` does it. The routes:

| Route | Where | Test |
|---|---|---|
| a holding save under another binding replaces `held` | `_hold` (C2a; release C2b) | `test_every_way_a_held_failure_leaves_raises_its_floor` case `replacing-hold`; `test_a_fingerprint_change_...` |
| a held failure is replaced by a newer held failure | `_hold` (C2a) | case `held-failure-replaced` |
| the 16-mark replacement | `_hold` (C2a) | case `sixteen-marks` |
| the 16 MiB drop | `write_board` (C1) | case `size-limit` |
| `_valid_board` drops a malformed `held` | `_valid_board` (C1): each path it can read under `files`, `parts` or `canaryFailures` gets the board `seq` | cases `malformed-held`, `malformed-unreadable` |
| an accepting save deletes `held` without promoting (admitted binding, `--full`, first release build, and every acceptance before C3) | `_save_run`, `record` (C2a, C2b) | `test_the_run_limit_...`; `test_a_full_run_deletes_held_and_raises_its_floors`; release test cases `release-accept-deletes-held` and `first-build-deletes-held`; `test_a_held_result_on_an_admitted_binding_...` |
| promotion: every held failure is dropped at step 4, applying or not | C3 | `test_promotion_keeps_a_newer_failure_...` case `held`; `test_a_guarded_helper_edit_...` case `edited` (key-stale failure) |

A `held` so malformed that no path can be read (not a dict, or none of its three maps a dict) raises no floor, and dropping it lets receipts that row 2b had gapped count again. Accepted limit (proposal S5): the store is local data that any local process can already rewrite, and only such a process makes this `held`; no runner write produces one, since a holding save checks its own `held` first. Floors are ordinary data, so no save changes a receipt; a floor only makes results staler. Paths whose floor a save raises are left out of `_save_run`'s verdict-protection set, as paths in `results` are, so a floor raise never trips "this run would change evidence it must preserve". A receipt below a raised floor is a gap (release plan row 10).

### The receipt list (C1; checked from C2b)

Board key `certification_environments`, format 11 and later (deleted alone below 11): unique 64-hex bindings, at most 64, oldest first. A malformed list is replaced by `[]`, so every receipt becomes a gap. `_receipt_environments(board)` returns the stored list; when the key is absent (a format 10 board) it derives one: `_binding` of each accepted fingerprint (the entry without `seq`), kept only if some receipt's `origin.environment` names it. `write_board`, right after its read and before `change`, stores the derived list when the key is absent, so the derivation happens once.

In the release plan's `run_command` closures: `change`, when it stamps the environment (a passed canary, the first build, or a run in an accepted environment), adds `origin['environment']` after the base write through `merge`, moving it to the end, then keeps only bindings some receipt names and drops the oldest above 64. `register` (`--collect-roster`) and a holding `change` add nothing.

**In `gap_reason`** (the release plan's signature gains `environments` and `held`, both required keywords; `_release_gap` passes `_receipt_environments(board)` and `board.get('held')`), two rows after row 2:
- *2a*: the receipt's `origin.environment` is not in `environments`: gap, "the receipt's environment did not pass the graph canary".
- *2b*: `held` has a failure for this path (in `files` or any `parts` text) with `seq` above the receipt's: gap, "a held failure is newer than this receipt". This keeps today's protection: a failed release canary's failures sit in `files` and gap older receipts (row 11); held, they would otherwise be invisible until they leave `held`.

Both rows can only add gaps, and read only the board: the release path still reads neither the working tree nor `board_report`.

### Which parts are owed (C2a)

- **What counts.** Only `held` whose `environment` equals this run's binding, and this run's results. Board `files` never count toward the canary.
- **Required parts.** Today's plan, plus, for each text in `held.canaryFailures`, that part with at least those files, whatever the plan. A held text that is neither the general text nor `_mark_expr(config, marker)` for a configured program is never launched; the run prints "environment not accepted: a held canary part is not in this configuration" and exits 4.
- **Applies.** `_record_applies` with the current key: `plan.keys` on the ordinary path, the candidate key from `committed_tree` on the release path. No `board_report` call reads `held`.
- **Covered.** File X of part p is covered when (1) its newest counted result in p (this run's, else the newest held record that applies) is a pass, a skip, or in a marked part `none`; (2) no applicable counted failure of X in p has a `seq` above that result's cutoff; and (3) if X is in `canaryFailures[p]`, that result is a pass whose cutoff is at or above the stored `seq`. An edit to X makes its held failure stale, but X stays required until a pass. A `canaryFailures` path no longer in the tree stays owed: the run exits 4 naming it ("canary still owed: <path> (not in the tree)"); a holding save under another binding or a `--full` run clears it.
- **Part covered.** Every required file is covered and at least one required file's newest counted result is a pass. A marked part whose files' newest results are all `none` collected nothing: part G joins the required parts and needs its own general results. A general pass never covers a marked part, and the reverse.
- **Owed.** A part's required files not covered; when none are owed but the part has no pass, all of them. `RunBatch.wanted` holds the owed files and `RunBatch.paths` those the run may launch, so `incompleteCanaries` refuses a named run that leaves an owed file out and the run limit counts only launches. Naming the failed canary files launches only them; acceptance still needs every required file covered by this run's or held results. General files whose held record applies join `whole` (ordinary path only; see C2b for the release path).

### Holding and acceptance (C2a, C2b)

Today a failing part ends the run: `_run_ordinary` prints "nothing recorded", and `run_command` saves results and receipts. Both now call a holding save. Marked-part outcomes (pass, skip, fail, and `none` for each launched file absent from the fold) go only to a per-text map; `results` keeps general results.

Every save decides under the writer lock, after today's binding checks: it accepts when the fresh board already admits this environment, when it is today's `--full` or first-build acceptance, or when every required part, recomputed from the fresh board and fresh `held`, is covered (*accepts by the coverage rule*). Otherwise it holds. Only a save that accepts by the coverage rule promotes (C3); any other accepting save with `held` for its binding deletes it without promoting, raising floors for its failures. A holding save:

- increments board `seq`; replaces `held` when absent or for another binding (raising floors);
- writes general results to `held.files` and marked outcomes to `held.parts[text]` with plan 1's per-key list rules, records carrying `commit`, `clean`, `key`, `environment`, `cutoff`; a replaced held failure raises its floor; sets `canaryFailures[text][path]` to this `seq` for each canary file that failed in that part; drops `held.keys` ids no record names;
- writes nothing to `files`, `misses`, `fingerprints`, `certification`, `certification_base` or the receipt list (only `floors`, for lost failures), and leaves the recipe file alone. A save that would pass 16 marks replaces `held` with this run's results only (raising floors).

**Late checks read held failures.** Every late-pass check (`_positive_block_reason` in `_save_run`, promotion, and the release `change`) also drops a pass, skip or receipt whose cutoff is below the `seq` of any failure in the fresh `held`, under any binding. It prints "kept newer applicable failure". This is what keeps a raised floor above every positive launched before the failure: without it a pass launched before a held failure and saved after it would sit above the floor that failure later raises. It lands in C2a (ordinary) and C2b (release), and C3's step 2 calls the same check.

After a hold the run exits 4 and prints to `err`: "environment not accepted: <label> did not pass; <n> result(s) held for this environment, not counted", then "  canary still owed: <path>" for up to ten owed files, and "next: run --files <owed files>" when they fit the run limit. A recheck that fails says "the canary is still owed after the board changed". The release path also prints "release receipts not kept: the environment did not pass its canary" and discards `evidence`.

**Never green.** `held` is read only by `_valid_board`, `write_board` (size rule), the coverage, holding and promotion helpers called from `_prepare_run`, `_run_ordinary`, `_save_run` and `run_command`, `_print_preview`, `gap_reason` (rows 2a and 2b, gaps only), and a new `_print_held` called only by `status` and `certify_command`. It prints to `out`: "held, not counted: <p> passed, <s> skipped, <f> failed; canary still owed: <up to five paths>[ and <k> more]", counting each `held.files` path once by its newest record and naming the `canaryFailures` paths. `status` prints it after the board or after "the board is empty"; `certify` after its `environment:` line, or before its empty-board refusal. Exit codes are unchanged. `--preview` adds "held for this environment: <n> result(s); <k> canary file(s) covered, not launched".

### Promotion (C3)

An accepting save that is not `--resume` and accepts by the coverage rule, with `held` for this binding:

1. For each `held.files` path not in this run's results, takes the newest held record that applies. If it is a failure, nothing is promoted for that path.
2. Drops a pass or skip when any held failure of that path (in `files` or any `parts` text, any key), or the fresh board's applicable ordinary failure, has a `seq` above its cutoff (`_positive_block_reason`, which also reads `held_failure` and plan 1's floor).
3. Adds survivors to `results` with `cutoffs[path]` set to the held cutoff. `merge_run` gains an optional `overrides={path: {commit, clean, environment, worktree, key}}`, so a promoted record keeps its held commit, clean flag, environment, worktree and key, and takes this save's `seq`; promotion copies each promoted record's `held.keys` entry into the board's `keys` (its id recomputed by `_valid_board`). Under plan 1's rules a promoted pass enters `pass`: the same key replaces, a fifth key drops the lowest `seq`, a same-key skip is removed. Held failures are never promoted: each is dropped at step 4 and raises its floor; the file reads stale until rerun. Survivors then pass the existing late-pass check and the verdict-protection check (`protected` leaves out paths in `results`), and go through `find_misses(plan.report, ..., promoted, ...)` inside `change`.
4. Drops marked records, held results that do not apply and every held failure, raising floors for every dropped failure, then deletes `held`.

An accepting save under another binding leaves `held` alone; only a holding save replaces it. A `--resume` save leaves `held` byte-identical. The release `change` closure does the same steps; promoted results become ordinary records, never receipts, and a held result for a path in `expected` is never promoted.

### Edges

- **Fingerprint change.** No run reads another binding's `held`.
- **Ordinary and release in Cairn.** Read at HEAD: `watched_distributions = ["pytest"]`, so `_ordinary_fingerprint` adds the measured pytest and the two bindings differ; each holding save replaces the other's `held` (a rerun and a raised floor, never a green). Expected, not run: after promise-blocks plan 1's C2 (`watched_distributions = []`) they are equal.
- **Two worktrees** with one binding share `held`, each judging it with its own keys; the lock orders saves and the recheck decides.
- **`--files`** needs only owed canary files, so `run --files <failed canary files>` can finish acceptance, even on a board with no records (a plain run there still returns 3).
- **`--resume`.** A recipe exists only in an admitted environment; resume neither reads nor writes `held`.
- **Run limit.** It counts only this invocation's launches and a resumed recipe's.
- **Residual (proposal S5).** Receipts written before C2b by a failed release canary in a binding that later passed still count: none exist on the fresh store unless written between the release plan and C2b.

### Documentation / doctrine surface

Descriptive and development layers only (C4). No change under `docs/methodology/`.

## Sequence

**Start condition.** C1 begins after plan 1's C5 and the release plan's C4 are committed (both implemented). The roster plan is implemented (`67a9e17c`, `15f4e79f`, `872ee68c`, `98c5aaf4`). Check `git log` and claims on `dev/tools/test_graph_run.py` and `dev/tools/graph_release.py` first. At that point `FORMAT` must be 10, the store must be `graph-store/`, records must carry no `snapshot`, `floors` must exist, and `gap_reason` must have the release plan's rows; if not, stop and ask the Maintainer. Any other plan 1 or release-plan name this plan uses that has landed under a different name or meaning: stop and report to the Maintainer; do not adapt the design. Each chunk is one commit (C2 is two) by explicit paths. Interpreter: the `cairn` environment's Python 3.13. Code review follows C5.

**Step 2 signing.** This plan lands before the step 2 signing is prepared. The Maintainer, in chat on 2026-11-30 (scribed by the coordinating session, Claude Fable 5.2):

> "I'd prefer the step 2 signing to reflect our "complete" promise-graph implementation."

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Format 11: `held` and receipt-list shapes, `_record_applies` extracted, floors for `_valid_board` and size drops, derivation, list upkeep. Sonnet. | start condition | store format 11 |
| C2 | Two commits. C2a (Sonnet): coverage, owed launches, holding and floors in the ordinary path; printing. C2b (Opus): the release path and `gap_reason` rows 2a and 2b. Accepting saves delete `held`. | C1 | held results; release checks |
| C3 | Promotion of held passes and skips in both paths. Sonnet. | C2 | promotion |
| C4 | Rule text by exact replacement, then closing checks. Sonnet. | C3 | rule text; recorded results |
| C5 | Security Review of C1 to C4. A fresh agent on a larger model; plants cases in a scratch copy; commits only its review. | C4 | appended review |

**C2b tier: Opus.** It edits the release plan's `change`, `register` and base-write closures, which interlock with the rewritten `gap_reason`, as the release plan's own C2 does. A slip in the writing (a hold that still merges receipts, a held-covered file kept out of the receipt batch) would itself be a release defect.

**Stop points, and a `held` crossing each boundary.** Promotion needs a save that accepts by the coverage rule, so a `held` left by earlier code is never promoted.
- After C1: nothing writes `held`; failed canaries behave as on the release plan's code. C2a code finds none.
- After C2a: ordinary runs hold; the release path still saves a failed canary as the release plan left it and, if it accepts that binding, leaves its `held` in place. C2b code that finds the binding admitted deletes it without promoting and raises floors.
- After C2b: both paths hold; every accepting save deletes `held` without promoting (fewer results kept, never more) and raises floors. C3 code reads a `held` only for a binding not yet admitted.
- After C3: complete.

**C1.** In `dev/tools/test_graph_run.py`: `FORMAT = 11`; `_READ_FORMATS = (10, 11)`; any check plan 1 wrote as `== 10` becomes `>= 10`; the two keys join the optional set in `_valid_board`; `_valid_held`; `_raise_lost_floors` and its calls from `_valid_board` and the size rule; `_record_applies` extracted from `board_report`'s callback (`board_report` output unchanged: plan 1's `test_records_never_let_a_pass_count_over_a_newer_failure_of_its_key`, which judges with that callback, and `test_a_replaced_failure_never_revives_an_older_pass`, which reads `status`, pass unchanged); `_receipt_environments`; the derivation in `write_board`; the list upkeep in the release `change`. Docstrings: `_valid_board`, `write_board`. Tests (fixture `graph_root`):
- `test_a_malformed_held_entry_is_dropped_and_the_board_kept`, parametrized: wrong `environment`; five passes for one path; two passes with one key; a record naming an id absent from `held.keys`; an unknown record field; `cutoff` not below `seq`; 17 marks; a 201-character mark; `held` on a format 10 board; a malformed receipt list. Each asserts that `read_board` keeps `files`, `floors` and `fingerprints` and has no `held` (the list reads as `[]`). Mutation: `_valid_board` returning False for a bad `held`.
- `test_every_way_a_held_failure_leaves_raises_its_floor`, in-memory boards, cases `malformed-held` (a held TARGET failure in an otherwise bad `held`: `floors[TARGET]` becomes the board `seq`), `malformed-unreadable` (`held` is a list: no floor; the board is kept), `size-limit` (patched `_BOARD_LIMIT`: the board saves without `held`, prints the line, `floors[TARGET]` is the failure's `seq`). C2a adds cases `replacing-hold`, `held-failure-replaced` and `sixteen-marks`, calling `_hold`. Mutation per case: that route without the floor raise.
- `test_an_older_format_board_reads_without_held_and_derives_receipt_environments`: a hand-written format 10 board with two accepted fingerprints and three receipts, two naming accepted bindings and one `"1" * 64`. It asserts the derived list holds exactly the two, that `_binding(entry)` equals `Candidate.origin(entry)['environment']`, and that one no-op `write_board` stores format 11 with that list. Case `keyed-11`: a format 11 board with keys, floors and receipts reads whole. Mutations: dropping the "some receipt names it" filter; not storing at write; `== 10` for a check.

**C2a** (first commit). Helpers `_held_for`, `_canary_coverage` and `_hold` as specified; `RunPreparation` gains `held`. `_prepare_run` builds owed batches and adds held-covered files to `whole`. `_run_ordinary` replaces the "nothing recorded" branch with a holding save. `_save_run`'s late check reads the fresh `held` (Late checks read held failures). `_save_run` gains the accept-or-hold decision, deletes `held` without promoting on every acceptance, raises floors for lost failures, leaves raised-floor paths out of `protected`, and returns whether it held. `_print_held` and the preview line. Docstrings: `_run_ordinary`, `certify_command`, `main`, and the module docstring's canary line. Stop point: the release path still saves a failed canary as the release plan left it.

**C2b** (second commit), `run_command`'s certification path:
- Its part loop computes required and owed parts with the C2a helpers and the candidate key; marked outcomes go to the per-text map; `cutoffs` is read for every start.
- A held-covered file is not added to `ran`, so the normal batch still launches it and it gets its receipt.
- `record` gains a `hold` mode: its `change` closure skips the candidate block, `_certify_core().merge`, `_stamp_environment` and the receipt list, and writes only `held` and lost-failure floors, as C2a's holding save does; a failing part calls it, and so does an accepting `change` whose recheck fails. `register` and the base write never touch `held`.
- `canaryPassed` is true only by the coverage rule.
- The release `change` drops a pass, skip or receipt whose cutoff is below the `seq` of any failure in the fresh `held`, under any binding (Late checks read held failures).
- `gap_reason` rows 2a and 2b, its new required arguments, `_release_gap` and `gap_reason`'s docstring, so a failed release canary's held failures gap older receipts from the first commit that holds them.
- Docstring: `run_command`.

Tests (C2a unless marked C2b), fixture `graph_root`:
- Changed: `test_invalid_named_paths_and_unaccepted_canary_do_not_start_targets`. It must still assert: the first two refusals and the untracked-canary case create no store and start nothing; after the failed canary, status 4, `canary-ran` exists, `target-ran` and `neighbor-ran` do not, and the board holds empty `files` and `fingerprints`, no `certification`, no recipe, and a `held` for the current fingerprint holding only CANARY's failure; a plain `run` then still returns 3; the canary that untracks TARGET leaves `held` byte-identical and `target-ran` absent.
- `test_held_results_are_never_green_before_acceptance`. Accept E0 with `run --files CANARY TARGET`. Add a dependency line to `[project]` in `pyproject.toml` and commit (E1); edit TARGET; fail CANARY; the run holds. Plant a TARGET pass in `held.files` with TARGET's current key. It asserts that `status` shows TARGET stale and prints "held, not counted: 1 passed, 0 skipped, 1 failed; canary still owed:" with CANARY's path, and that `certify` exits 1 with TARGET not green. Then E2 (a second dependency line): fix CANARY and run it: accepted; TARGET still stale; `held` unchanged. Mutation: `board_report` reading `held`.
- `test_a_fingerprint_change_replaces_held_results_and_ignores_ordinary_passes`, with a second passing file CANARY2 under the fixture's canary folder. Accept E0 with both. In E1 with CANARY failing, the preview lists both as owed; the run holds; after the fix, the preview lists only CANARY. In E2, before any hold, `run --files CANARY` exits 4 naming CANARY2; a failing run leaves `held` with E2's binding, no E1 record, and `floors[CANARY]` at E1's failure `seq`. Mutations: counting board `files`; reading another binding's `held`; narrowing the required files by `--files`; replacing without a floor.
- `test_a_general_pass_does_not_cover_a_marked_canary_part`, with the program marker setup of the release test (`programs` in `pyproject.toml`, the probe on `PATH`) and a file MARKED with one marked and one plain test. Case `general-pass`: the marked test fails and the run holds; after the fix, with a general MARKED pass planted in `held.files`, the preview still lists MARKED under "marked canary" and the run accepts. Case `all-none`: MARKED names the marker only in a comment and CANARY fails; `held.parts` has MARKED `none`; after the fix `run --files CANARY` accepts. Mutations: crediting a marked part from `held.files`; treating `none` as owed.
- `test_a_late_pass_never_lands_above_a_held_failure`, case `launched-before-held-failure`: a held TARGET failure at `seq` s for another binding; a pass of TARGET launched before s and saved after it is dropped ("kept newer applicable failure"); a replacing hold then leaves TARGET stale. Mutation: ignoring `held` in the check.
- `test_a_full_run_deletes_held_and_raises_its_floors`: plant a `held` for the current binding with a TARGET failure; `run --full --allow-whole-graph` accepts; `held` is gone and `floors[TARGET]` is that failure's `seq`; TARGET's new pass is green. Mutation: deleting without a floor.
- `test_the_run_limit_counts_only_launches_after_a_held_canary`: eleven canary files, one failing, run with `--allow-whole-graph`; after the fix `run --files CANARY` without approval launches one file and accepts; `floors[CANARY]` equals the held failure's `seq` and CANARY is green. Mutations: counting held-covered files in `initial`; deleting `held` without a floor.
- `test_a_plan_without_part_g_still_requires_a_held_g_failure`: with the marker setup, CANARY fails in E1 and is held in part G. Plant in `fingerprints` an accepted entry equal to E1's fingerprint except the probe's `programs` digest; assert first, as the known positive, that `_canary_plan` for E1 has no general part. Then `run --files MARKED` exits 4 naming CANARY, and `run --files CANARY MARKED` with CANARY still failing exits 4 with no fingerprint stamped. Mutation: leaving `canaryFailures` out of the required parts.
- `test_an_all_skip_canary_part_still_needs_a_pass`: CANARY, the only canary file, skips its test; `run --files CANARY` holds; a second identical run launches CANARY again and holds; once CANARY passes, the run accepts. Mutation: dropping the one-pass rule.
- C2b. Changed: `test_documented_release_verdict_keeps_only_complete_named_receipts`, as the release plan restores it. At its environment-change step it first fails CANARY's probe test. The fill run exits 4 and prints "release receipts not kept"; the board's `certification`, `certification_base`, `files` and `certification_environments` equal the ones before, byte for byte as JSON; `held` holds CANARY's marked failure. Then the test restores CANARY and goes on. One added `run --certification --collect-roster --files TARGET` leaves the list byte-identical. Case `held-file-gets-its-receipt`: a file covered by `held` and named in the fill gets a receipt. Case `release-accept-deletes-held`: a held TARGET failure planted for the release binding, then a passing fill run accepts: `held` is gone and `floors[TARGET]` is that failure's `seq`. Case `first-build-deletes-held`: the same planted `held` before the first `--full` build: gone after it, same floor. After the canary passes, the receipt list holds the new binding. Case `launched-before-held-failure`: the same as C2a's case for a certification receipt: a TARGET fill launched before a held TARGET failure and saved after it writes no receipt, and TARGET's older receipt stays a gap. Case `unlisted`: one receipt's `origin.environment` set to `"1" * 64` gives "the receipt's environment did not pass the graph canary". Case `held-failure`: a held TARGET failure above TARGET's receipt gives "a held failure is newer than this receipt". Mutations: keeping today's failed-part save; adding to the list in `register` or a hold; adding held-covered files to `ran`; deleting `held` without a floor; dropping either row; ignoring `held` in the release `change`.

**C3.** Promotion in `_save_run`'s `change` and the release `change`; `merge_run`'s `overrides`. Tests:
- `test_a_failed_canary_holds_results_and_rerunning_only_the_failed_file_accepts`. On an empty store, `run --files CANARY CANARY2` with CANARY failing exits 4; `files` is empty; `held` has both. After the fix, with CANARY2's marker deleted, `run --files CANARY` exits 0 and prints "environment accepted". CANARY2's marker stays absent; `files` has passes for both, CANARY2's with its held `commit`; there is no `held`, one fingerprint, and `status` shows both green. Mutations: not promoting; launching covered files; recording the promoting save's commit.
- `test_a_guarded_helper_edit_makes_a_held_pass_stale_at_promotion`: a held CANARY failure and a planted held TARGET pass. Case `edited`: a `Promises:` docstring is added to `result` in the fixture's dev/component.py and committed, which changes TARGET's key. Case `unchanged`: no edit. A held NEIGHBOR failure with NEIGHBOR's key is planted in both; NEIGHBOR also guards that file, so `edited` makes the failure key-stale. After the fix, `run --files CANARY` accepts; TARGET is green only in `unchanged`; in both, NEIGHBOR has no ordinary failure and `floors[NEIGHBOR]` is the held failure's `seq`. Mutations: promoting without `_record_applies`; dropping a key-stale held failure without a floor; promoting a held failure.
- `test_promotion_keeps_a_newer_failure_from_another_worktree`, with a held CANARY failure and a planted held TARGET pass (cutoff c, `seq` s). Case `ordinary`: a TARGET failure with `seq` above c in `files`, saved through `write_board` and `merge_run`. Case `held`: a held TARGET failure with TARGET's current key and `seq` between c and s. After the fix, `run --files CANARY` accepts; TARGET is never green; the `ordinary` case prints "kept newer applicable failure"; the `held` case leaves `floors[TARGET]` at that failure's `seq`. Mutations: skipping either cutoff check; dropping the held failure without a floor.
- `test_a_promoted_pass_follows_the_four_pass_rule`: TARGET has four ordinary passes with four keys; a held TARGET pass with a fifth key that applies is promoted; the lowest-`seq` ordinary pass is gone and a same-key ordinary skip is removed. Mutation: appending a fifth pass.
- `test_a_held_result_on_an_admitted_binding_is_deleted_not_promoted`: accept E0 with `run --files CANARY`; plant a `held` for E0's binding with a TARGET pass that applies and a CANARY failure; `run --files NEIGHBOR` exits 0; TARGET is not green, `held` is gone and `floors[CANARY]` is the held failure's `seq`. Mutation: promoting on any acceptance.

**C4.** First the rule text by exact replacement (`dev/tools/exact_replace.py`), as C4's one commit (prose gates only):
- `dev/rules/certifying-runs.md`: after the sentence ending "keeps eligible green results.", insert: "A failed canary holds that run's results without counting them. A later run reruns only the canary files still owed, then counts the held results that still apply. A failed release canary keeps no receipt. A receipt counts only if its environment passed the canary."
- `tests/README.md`: after "include every applicable check file shown in the preview.", insert: "If that check fails, rerun only the files it names; the run's other results wait, not counted."
- `CHANGELOG.md`, last **Changed** entry of Unreleased > Minor changes: "**Changed** — When the test graph's environment check fails, the run's results are kept but not counted. Rerunning only the failed check files accepts the environment and counts the results that still apply. A release receipt counts only if its environment passed that check." with a plan link in the house form.

Gates: `claim_check` per file (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`. Closing checks, from a clean detached worktree outside the repo at that commit:
1. Plain `pytest -n 4 tests/test_test_graph_port.py`, recording the command and result. This needs no store.
2. The smoke check in a fresh clone in a scratch folder, which has its own `graph-store/`: fail Cairn's canary file on purpose and commit; `run --files` it (exit 4, `held`); fix it and `run --files` it again: one launch, "environment accepted", and `certify` shows the environment accepted and no held line. This needs the new store, which the start condition guarantees.
3. On the Mac, `coverage BASE HEAD` and `run --cross-platform --files` for the files it names (over ten needs the Maintainer's approval of host and list), only if the Mac's `graph-store/` records (plan 1's C4 shows whether it does); otherwise a board wait.

**C5.** In a scratch copy: plants Security Review finding 1's shrinking plan and finding 2's newer held failure; runs a format 10 runner against a format 11 board (nothing written); tries a forged mark text in `held`, a 16 MiB board, a pass launched before a concurrent held failure was saved, a `canaryFailures` path deleted from the tree, and each lost-failure route; checks that `held` reaches no reader outside the never-green list and that no ordinary or holding save changes a receipt. It appends one record with `**Obligation**: Internal Security Review`: ACCEPT, or findings fixed with exact words. If C5 changes code, rerun C4's checks.

## Acceptance criteria

- **C1.** A format 10 board reads with no `held` and the derived list, and its first write stores format 11 with that list. A malformed `held` or list is dropped alone and the board's records survive. A dropped held failure raises its floor (malformed, size). A format 11 board with keys reads whole. `board_report` output is unchanged by the extraction.
- **C2a.** The changed refusal test passes with every assertion listed. A failing part holds and exits 4 with the owed files named. Only owed files launch, and the limit counts only them. Board `files` and other bindings' `held` never count. A general pass never covers a marked part, an all-`none` part needs part G, and an all-skip part needs a pass. A held G failure stays required when the plan drops G. `--files` never narrows the required files. A replacing hold, a replaced held failure, the 16-mark replacement and an acceptance each raise the floor. A pass launched before a held failure is dropped, whatever the binding. `status` and `certify` print the held line and never count it.
- **C2b.** A failed release canary leaves `certification`, `certification_base`, `files` and the receipt list unchanged; a collect-roster save leaves the list unchanged; a held-covered file still gets its receipt; a release acceptance or first build deletes `held` and raises its floors; a receipt launched before a held failure is not written; a receipt from an unlisted binding, or older than a held failure, is a gap.
- **C3.** Rerunning only the failed file accepts and promotes the held passes with their own commits. A held pass whose key changed is not promoted. A held failure of any key or part, or a newer applicable ordinary failure, above a pass's cutoff blocks promotion. No held failure is promoted; each, key-stale or not, raises its floor. A promoted pass follows the four-pass rule and its key enters the board's `keys`. A `held` on an already admitted binding is deleted, not promoted.
- **C4.** The three replacements are present and the four gates exit 0. Plain `pytest` and the smoke check are recorded; the Mac named run is recorded or named as waiting; Linux and Windows are named as waiting.

## Scope delta

**Scope delta**: preserved

## Verification

**Changed promises.** What `run` does after a failed canary (the `run_command`, `_run_ordinary` and `main` docstrings, and the module docstring); what `status` and `certify` print (`certify_command`); store format 11 (`_valid_board`, `write_board`); what the release verdict accepts (`gap_reason`); the two rule documents.

**Formats meeting each other.** Format 11 code reads formats 10 and 11; a format 10 board gets no `held` and the derived list. A format 10 runner (plan 1 and the release plan) meeting a format 11 board: `run` refuses (`_reject_newer_board`, exit 4); `write_board` refuses to write over a board it cannot read; `status` reads it as empty (exit 0); `certify` exits 3; `certify --release` shows only gaps. A format 9 runner looks only in `test-graph/` and never sees `graph-store/`. Nothing goes green and nothing is overwritten. Every worktree sharing a store should update at C1.

**Signing list.** The step 2 signing pins every `dev/tools/*.py`; this plan adds `test_graph_run.py` and `graph_release.py` to it. It edits no manifest. Not pinned: the test file and the documents.

**Which checks need the new store.** Plain `pytest` (C4 step 1) needs none. The smoke check needs a fresh clone's `graph-store/`. The Mac, Linux and Windows named graph runs need each host's `graph-store/` to record.

**Board waits (owner: the Maintainer-side Cairn Developer session).** Linux and Windows: plain `pytest` on the runner's test file, the smoke check, and changed-file runs; the Mac named run if its store does not yet record; the step 2 signing.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`, and wrote no code. Plan 1's and the release plan's names (`floors`, `merge_run`'s signature, `board_report`'s callback, `committed_tree`, `gap_reason`'s rows and arguments, the closures) come from their texts at HEAD `d30f7cbf`, not code; neither plan is implemented. modflow_tools was not read. The new tests' running time is unmeasured. That the two Cairn bindings match after promise-blocks plan 1 is read from `_ordinary_fingerprint`, not run.

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 9634e9e17fc08849ddd91f15744313d2e8e6ec7c
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (2 blocking, 5 non-blocking)
**Elapsed**: about 25 minutes (estimate)
**Tokens**: unknown

**Steelman.** The plan puts held results where no reader looks, so "not green" is true by construction. It carries all eight proposal parts and the three Security Review rules, and its stop points leave every commit safe. After C1 nothing writes `held`; after C2 acceptance discards held results (fewer results, never more).

**Foundations**

1. **Should this happen as framed?** Yes. Strategy item 7 is built. Older code is safe: format 9 and 10 code reject a format 11 board (`_READ_FORMATS`, `_valid_board`), `run` refuses it (`refuse_newer` at five read sites), `status` and `certify` read it as empty, and pruning declines (`_store_blob_references` requires a read format). Checked in code, not run.
2. **Best alternative.** Keep the plan; split C2 (finding 2).
3. **What would show it wrong.** A format 11 board that reads as empty (finding 1), or a release canary file accepted with no receipt (finding 2).

**Findings**

1. **Blocking: format 11 code can erase every board with keys.** The stored-hash plan checks `keys` and `key` as "format 10 only", and its test treats `keys` on format 9 as malformed. Unchanged, a format 11 board with keys reads as empty and the next write erases it. Add to C1 after "the two keys join the optional set": "the stored-hash plan's `keys` and `key` checks become `board['format'] >= 10`." Add to `test_an_older_format_board_reads_...`: "and a format 11 board with a `keys` table and a keyed record, which `read_board` returns whole (mutation: `== 10`)."
2. **Blocking: C2 is too large and leaves the release path to the implementer.** "`run_command` works the same way" hides three decisions. Replace C2's first sentence with: "C2 is two commits. C2a: the ordinary path (`_prepare_run`, `_run_ordinary`, `_save_run`, the helpers, `_print_held`, the preview) and its tests; stop point: the release path still saves a failed canary as today. C2b: `run_command`. A held-covered file is not added to `ran`, so the normal batch still launches it and it gets its receipt; with a candidate, a held result for a path in `expected` is never promoted. `record(moves, stamp)` gains a `hold` mode that skips the `candidate` block, `_certify_core().merge`, `_stamp_environment` and the receipt list. `canaryPassed` is true only by the coverage rule. Then the changed release test."
3. Non-blocking: `gap_reason(..., environments=None)` fails open if a caller omits it. Make it required.
4. Non-blocking: no test for "each part needs one pass" with an all-skip part, and none that a collect-roster save or a hold leaves `certification_environments` unchanged. Add both cases; add the list to the byte-for-byte check.
5. Non-blocking: `cutoffs` is one map per path, overwritten at each launch. Say each held record keeps the cutoff read at its own launch.
6. Non-blocking: only three stored-hash names are checked at the start. Add: "For any other name that differs, use the landed name and say so in the commit body; if its meaning differs, stop and ask."
7. Non-blocking, cuts (about 500 words): "Detail taken from the uncommitted draft", "Source proposal", "No question for the Maintainer", the Search sentence, the "Length" sentence in Not checked, the "Older code" repeat of the format paragraph, and Acceptance C5.

**Start condition.** A prerequisite on shipped capability, not a wait on another plan's review (the gate is a commit; this plan can finish alone). The board row for step 2 already says it waits for all four plans (Maintainer, 2026-11-30). Agreeing means about twenty chunks before step 2 (roster 5, stored-hash 5, this 5, promise-blocks plan 1 five), plus second plans and the three-host fill, and two forced worktree updates (formats 10 and 11).

**Not covered.** No test or graph command run; `_prepare_run` owed-batch logic read, not traced; Linux and Windows not read. Over 350 words because findings 1 and 2 need exact words.

## Response -- Claude Opus 5.5 (author) -- 2026-11-30

Both blocking findings are fixed in the operative cells, the five non-blocking ones are applied, and the Maintainer's timing decision replaces my recommendation.

1. **Blocking, fixed.** C1 now changes the stored-hash plan's `keys` and `key` checks to `board['format'] >= 10`, and the older-format test gains case `keyed-11` (a format 11 board with keys reads whole; mutation `== 10`). I searched this plan, the stored-hash plan, the roster plan, promise-blocks plan 1 and the code for format-pinned validity:
   - Stored-hash plan C2: "Board key `keys` (format 10 only)" and "`key` (format 10 only)". This is the fault. C1 fixes it in code here, whatever that plan's text says.
   - This plan: "`held`, valid only at format 11" and the receipt list "format 11 only". Both now say "format 11 and later (`>= 11`, never `== 11`)".
   - Downward rules (`keys` on format 9 is malformed; `held` and the list below 11 are dropped alone) are safe and stay.
   - Code at `22d02abe`: every format test in `_valid_board` and `_is_admitted` is already `<` or `>=`; the two `== _OLD_FORMAT` tests concern the format 3 import only.
2. **Blocking, fixed.** C2 is one Sequence row with two commits, C2a (the ordinary path) and C2b (`run_command`), with a named stop point between them. The three release rules are in C2b in the reviewer's words. Five rows are kept.
3. **Applied.** `gap_reason`'s `environments` is a required keyword.
4. **Applied.** I added `test_an_all_skip_canary_part_still_needs_a_pass` (C2a). The changed release test now byte-checks the receipt list after a hold and after one added `--collect-roster` save.
5. **Applied.** Each held record keeps the `cutoff` of its own launch, and a later save never rewrites it.
6. **Applied, with the coordinator's correction.** If any other stored-hash name differs, the implementer stops and reports; it does not adapt the design.
7. **Applied in part.** Cut: the Search sentence (shortened), "No question", the Length sentence, the Older-code repeat (shortened) and Acceptance C5 (its record moves into the C5 cell). Shortened rather than cut: the draft list (the brief requires naming what came from an uncommitted draft) and Source proposal (the template requires the section).

**Timing.** The Maintainer's quoted preference is in Sequence. The signing list is now a plain list.

**Not checked.** I ran no tests or graph commands and edited only this plan. The stored-hash plan's own text still says "format 10 only". Elapsed: about 20 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "Land before the step 2 signing (recommendation)" and its "if the Maintainer signs first" alternative are replaced by the Maintainer's decision.
- "`run_command`'s part loop and `record` work the same way" is replaced by C2b's three rules.
- `gap_reason(..., environments=None)` is replaced by a required argument.

## Internal Security Review -- Claude Opus 5.5 (Reviewer, Security Review) -- 2026-11-30

```
Reviewed commit: 7e11f6e9
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (3 blocking, 3 non-blocking)
**Elapsed**: about 5 minutes (measured with `date`)
**Tokens**: unknown

**Steelman.** Held results reach no green reader, the three proposal Security Review rules are in the cells, and the refusal-test list is carried word for word.

**Findings**

1. **Blocking: a release failure can be lost where today it blocks a receipt.** Today a failed release canary records its failures in `files` (`record({}, False)`), and `gap_reason` reads them under the snapshot comparison. Under the plan a held failure is discarded by a replacing hold (in Cairn the ordinary and release bindings differ), by acceptance after C2b, or at promotion step 4 when key-stale but snapshot-live. Add after the holding-save bullets: "**Lost failures.** When a held failure leaves `held` without becoming an ordinary record (a replacing hold, an accepting save that discards held results, eviction with its snapshot, or promotion step 4), each `certification` receipt for that path with a lower `seq` gets `failure_evicted: true`, as `merge_run` does for an evicted failure, after `_save_run`'s evidence-preserving check. It lands in C2b." Test: in the C2b release test, a planted held TARGET failure replaced by an ordinary-binding hold leaves TARGET's receipt a gap ("a newer failure could no longer be checked"). Mutation: replacing without marking.
2. **Blocking: stale `held` can be promoted without its failed canary passing.** C1 and C2a code (and the release path before C2b) can accept a binding through today's shrinkable plan and keep its `held`; C3 then promotes it because "the fresh board already admits this environment". Replace "An accepting save that is not `--resume`, with `held` for this binding:" with "An accepting save that is not `--resume` and accepts by the coverage rule, with `held` for this binding:", and add: "A save that finds its binding already admitted, or accepts by `--full`, deletes that `held` without promoting." Test: a planted `held` on a board that already admits the binding; TARGET not green; `held` gone.
3. **Blocking: "required files ... after `--files`" lets a subset accept.** Read literally, `run --files CANARY` with no `held` requires only CANARY. Replace "the files today's code would launch for it, after the roster, `--files` and host filters" with "the files `_canary_batch` puts in `RunBatch.wanted` today (roster and host filters; never narrowed by `--files`, except today's fallback file when part G is empty)". Test: in E2 before any hold, `run --files CANARY` exits 4 naming CANARY2.
4. Non-blocking: coverage (3) compares the pass's `seq`; compare its `cutoff` (at or above the stored `seq`), as (2) does.
5. Non-blocking: a `canaryFailures` path no longer in the tree is an open choice; say it stays owed and the run exits 4 naming it.
6. Non-blocking: derivation blesses receipts that a failed release canary wrote before C2b, if that binding later passed.

**Checked.** `gap_reason` has one caller (`_release_gap`, `test_graph_run.py:2014`; known positive the `def`). Format pairings 9/10/11: older code refuses writes (`_reject_newer_board` in `write_board` and `_prepare_run`), reads empty, declines pruning; the worst pairing is proved by case `keyed-11`. Pruning and every `held` write are under the lock.

**Not covered.** No tests, probes or graph commands; `test_graph_certify.py` not read; Linux and Windows boards. Over 350 words: three blocking findings need exact words.

## Response to the Internal Security Review -- Claude Opus 5.5 (author) -- 2026-11-30

All three blocking findings are fixed in the operative cells. The three non-blocking findings are applied or disposed of. Both required passes are answered, so the status is `ready-to-implement`; the start condition (after the stored-hash plan's C5) stands.

1. **Blocking, fixed.** A new "Lost failures" paragraph in Holding and acceptance carries the reviewer's rule, widened to every route by which a held failure can leave `held` unrecorded. In each case `_mark_lost_failures` sets `failure_evicted` on older receipts. The three named routes are closed as follows:
   - *Replacing hold* (ordinary versus release binding): the holding-save bullets with Lost failures, in C2a and C2b. Test: case `lost-failure` in the C2b release test.
   - *Acceptance after C2b*: "Every save decides" (accepting saves delete `held`) together with Lost failures, in C2a and C2b.
   - *Promotion steps 1 and 4* (key-stale but snapshot-live, or an older held record not chosen): Promotion step 4 and Lost failures, in C3.

   The same rule covers eviction, the 16-mark replacement, the 16 MiB drop and `_valid_board` dropping `held` or a path (C1; case `failure-marked`). I found no route left where a held failure disappears unmarked. A process that edits the store still wins (proposal S5).
2. **Blocking, fixed.** Only a save that accepts by the coverage rule promotes. A save that finds its binding already admitted, or accepts by `--full` or the first release build, deletes `held` without promoting. Stop points now say what happens to a `held` at each boundary: after C1 none exists; after C2a a release-path acceptance can leave one, and C2b deletes it unpromoted; after C2b every acceptance deletes it; after C3 promotion needs coverage. Test: `test_a_held_result_on_an_admitted_binding_is_deleted_not_promoted` (C3).
3. **Blocking, fixed.** The required files are `_canary_batch`'s `wanted`, never narrowed by `--files`. In the release loop they are `wantedPart` after today's filters. `RunBatch.wanted` holds the owed files, so naming the failed files launches only them, but acceptance still needs every required file covered. Test: in E2, `run --files CANARY` exits 4 naming CANARY2.
4. **Applied.** Coverage rule 3 now compares the pass's cutoff with the stored `seq`; C5 plants the concurrent case.
5. **Applied.** A missing `canaryFailures` path stays owed, and the run exits 4 naming it. A holding save under another binding or a `--full` run clears it. C5 plants this case.
6. **Disposed: accepted residual.** This was already proposal S5; it is now stated in Edges.

**Not checked.** I ran no tests, probes or graph commands. `test_graph_certify.py` was read before but not reread. Elapsed: about 15 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "Required files ... after the roster, `--files` and host filters" is replaced by `_canary_batch`'s `wanted`, never narrowed by `--files` (finding 3).
- "An accepting save that is not `--resume`, with `held` for this binding" is replaced by "... and accepts by the coverage rule" (finding 2).
- "`RunBatch.paths` and `wanted` hold owed files" is replaced by "`wanted` holds the owed files, `paths` those the run may launch" (finding 3).

## Plan change -- Claude Opus 5.5 (author) -- 2026-11-30

**Prior reviewed commit**: 9634e9e17fc08849ddd91f15744313d2e8e6ec7c
**Replacement commit**: this commit
**Affected cells and dependencies**: Build summary, Scope the Maintainer changed, Scope, Sequence, Acceptance criteria, Verification, C1, C2, C3, C4, C5
**Change**: The plan is rebuilt on plan 1's store with no tree states and on the release plan's `gap_reason`:
- `held` has no `snapshots`. Its records are plan 1's records plus `cutoff`, under plan 1's per-key caps (4 passes, 4 skips, 1 failure per file), with its own `keys` table.
- "Applies" is plan 1's key rule only, extracted as `_record_applies`. No `board_report` call reads `held`, and the release path judges held results with the candidate key.
- `failure_evicted` is replaced by floors. Every route by which a held failure leaves `held` unrecorded raises `floors[path]`; the routes and their tests are tabled under "Lost failures raise the floor". Raised-floor paths leave `_save_run`'s protected set.
- Blob pruning is deleted (plan 1 removes blobs).
- `gap_reason` gains row 2a (unlisted environment) and row 2b (a held failure newer than the receipt). Both add gaps only and read only the board.
- Promotion keeps each held record's commit, clean flag and key through `merge_run` overrides, under plan 1's four-pass rule.
- Format 11 after the release plan, which adds no board key. The formats-meeting paragraph is restated.
- The start condition is now after plan 1's C5 and the release plan's C4. C2b becomes Opus. The closing checks say which need the new store.

**Reason**: The Maintainer's decision quoted in "Scope the Maintainer changed": the store keeps no tree states.
**Required obligations**: Internal + Internal Security Review

**Superseded by the redesign:**
- The C1 blob-pruning test and the `held.snapshots` cap (plan review response and the original Scope).
- `failure_evicted` marking from my response to the Internal Security Review, finding 1. Its concern still binds and is met by floors.
- The `held-first` case in the old size test. Plan 1 now records nothing above 16 MiB; this plan drops `held` first.
- Plan review finding 1: plan 1's text now says keys are valid at format 10 or later. C1 still turns any `== 10` into `>= 10`.

**Still binding:**
- Required canary files are never narrowed by `--files` (Internal Security Review, finding 3).
- Only a save that accepts by the coverage rule promotes, and other acceptances delete `held` (finding 2).
- A canary file with a held failure stays required until a pass launched after it (the proposal's Security Review, finding 1, and non-blocking finding 4).
- Each part needs a pass, and an all-`none` part needs part G.
- A newer held or ordinary failure blocks promotion (the proposal's Security Review, finding 2).
- The C2a/C2b split and C2b's three rules (plan review, finding 2).
- `gap_reason`'s new arguments are required (plan review, finding 3).
- Each held record keeps its own cutoff (plan review, finding 5).
- A differing name means stop and report.
- The refusal test's list, minus `snapshots`, which no longer exists.
- The Maintainer's step 2 timing.

**Added beyond the earlier text:**
- Row 2b. Without it, a failed release canary's failures would not gap older receipts while held; today they do.
- The protected-set exemption for raised floors.
- `test_every_way_a_held_failure_leaves_raises_its_floor`, `test_a_promoted_pass_follows_the_four_pass_rule`, and the C2b case `held-file-gets-its-receipt`.

**Not checked.** I ran no tests or graph commands. Plan 1 and the release plan are unimplemented, and their own statuses read awaiting-plan-review at `d30f7cbf`. Elapsed: about 40 minutes. Tokens: unknown.

## Plan amendment review -- Claude Sonnet 5.5 (Reviewer, Internal) -- 2026-11-30

```
Reviewed commit: 5d9a9d11a4efb21051ddc9521f8a0924a0c9d9b8
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (1 blocking, 4 non-blocking)
**Elapsed**: about 30 minutes (estimate)
**Tokens**: unknown

**Steelman.** The amendment replaces snapshots, blobs and `failure_evicted` with one rule (a lost held failure raises `floors[path]`), builds "applies" on plan 1's key rule, and ties each of the seven loss routes to a test.

**Answers**

1. **Obligations survive.** All six are in the cells: `--files` never narrows `wanted` (test names that mutation); only a coverage-rule save promotes (admitted-binding test); a held-failure file stays required (coverage rule 3, no-part-G test); a part needs a pass (all-skip test); C2a/C2b with the three rules; `environments` and `held` required. Nothing superseded is still needed. The `held-first` size case is gone because plan 1 keeps no key-stripping.
2. **Names.** Checked against both plans: `floors`, `merge_run`, `_positive_block_reason`, `committed_tree`, `plan.keys`, `gap_reason`, and the record fields all match.
3. **Lost failures.** Routes 1 to 5 have cases; route 6 has the run-limit and admitted-binding tests, ordinary path only. Row 2b is consistent with the release table (rows 1 to 14; 15 is a forward note), and C3 adds it.
4. **Chunks.** Each is one or two sessions. Between C2b and C3 nothing is counted, but see finding 2.
5. **Verification is honest.** `graph_root` makes its own store, and the smoke check uses a fresh clone.

**Findings**

1. **Blocking: promotion of held failures is stated both ways.** Step 3 says "a promoted failure replaces the ordinary failure", but the `held` test expects the failure dropped with `floors[TARGET]` raised, and step 4 drops failures. Add to step 3: "Held failures are never promoted: each is dropped at step 4 and raises its floor; the file reads stale until rerun." Delete the clause "a promoted failure replaces the ordinary failure under plan 1's floor rule".
2. Non-blocking: after C2b and before C3 a failed release canary's failures no longer gap older receipts (they left `files`; row 2b arrives in C3). Move rows 2a and 2b into C2b.
3. Non-blocking: no test for floors on a release-path acceptance, `--full` or first build, or for step 4 dropping a key-stale held failure. Add one case each.
4. Non-blocking: say promotion copies each promoted record's `held.keys` entry into the board's `keys`; say a `none` list holds at most 4 distinct keys and a `none` removes a same-key pass or skip.
5. Non-blocking: name the plan 1 test that proves `board_report` is unchanged by the `_record_applies` extraction.

**Not covered.** No code, tests or graph commands; plan 1 and release plan read at HEAD, not code; Linux and Windows. Over 350 words because of answers and exact words.

## Author response to the plan amendment review -- Claude Opus 5.5 (author) -- 2026-11-30

All five findings are applied in the operative cells.

1. **Blocking, fixed with the reviewer's words.** Held failures are never promoted. Step 1 promotes nothing for a path whose newest applicable held record is a failure. Step 3 now says "Held failures are never promoted: each is dropped at step 4 and raises its floor; the file reads stale until rerun", and its contrary clause is deleted. Step 4 drops every held failure. The Build summary, the Terms, the lost-failure route table and C3's criteria all say the same.
2. **Applied as required.** Rows 2a and 2b, their required arguments and `_release_gap` move into C2b, together with their release-test cases. A failed release canary's held failures therefore gap older receipts from the first commit that holds them. C3 is now promotion only.
3. **Applied.**
   - Release-path acceptance and first build: cases `release-accept-deletes-held` and `first-build-deletes-held` in the C2b release test.
   - `--full`: `test_a_full_run_deletes_held_and_raises_its_floors` (C2a).
   - Step 4 with a key-stale held failure: a planted NEIGHBOR failure in `test_a_guarded_helper_edit_makes_a_held_pass_stale_at_promotion` (C3).
   Each case names the mutation that must make it fail.
4. **Applied.** Promotion copies each promoted record's `held.keys` entry into the board's `keys`. A `none` list holds at most 4 distinct keys, and a `none` removes a same-key pass or skip, and the reverse.
5. **Applied.** Plan 1 has no direct before-and-after test of `board_report`. C1 names two plan 1 tests as the check that the extraction changes nothing: `test_records_never_let_a_pass_count_over_a_newer_failure_of_its_key` (it judges with the extracted callback) and `test_a_replaced_failure_never_revives_an_older_pass` (it reads `status`).

**Moved names, checked at HEAD.** Plan 1 at `1a00a5f8` and the release plan at `e3652f99` keep every name and row I cite: `floors`, `merge_run`, `_positive_block_reason`'s floor, `gap_reason`'s keyword arguments, and rows 2, 10, 11 and 14. Row 15 is the release plan's forward note for plan 2; rows 2a and 2b do not collide with it.

**Not checked.** I ran no tests or graph commands, and neither plan is implemented, so I read their names from text only. Elapsed: about 15 minutes. Tokens: unknown.

## Security Review of the amendment -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: be2b3dcf
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (1 blocking, 2 non-blocking)
**Elapsed**: about 4 minutes (measured with `date`)
**Tokens**: unknown

**Steelman.** Floors replace `failure_evicted` cleanly. Every route by which a held failure leaves `held` raises the floor and has a test with a named mutation. Row 2b keeps today's release protection while a failure is held.

**My first review's findings.** 1 (lost release failures) is superseded by floors plus row 2b, and is met except for finding 1 below. 2 (promote only by coverage) is met: Promotion, the stop points, and the admitted-binding test. 3 (`--files`) is met: Terms and the E2 case. Non-blocking 4 to 6 are applied. Nothing was dropped.

**Model (measured).** One file with three keys, plan 1's four positives, one failure and its floor, `_positive_block_reason`, and a `held` with general and marked failures, replacement and promotion. I ran 300,000 random sequences of up to 14 events. The property: once a failure has left `held` or been replaced, a green verdict at its key needs a pass launched after it. As written: 5,802 breaks. Shortest: held failure of A at `seq` 1; an ordinary pass of A launched at 0 and saved at 2; a replacing hold sets floor 1; the pass at 2 counts. With the fix below: 0 breaks, and it is also 0 with promotion left as written, because step 2 calls the same check.

**Findings**

1. **Blocking: late checks ignore held failures, so a raised floor lands below a positive launched before the failure.** The floor rises to the failure's `seq`, but a positive saved after that and launched before it sits above the floor. This is case (b) via a concurrent run, and case (d) for a receipt written after the held failure: row 2b compares the receipt's `seq`, not its launch. Promotion step 2 also says only "applicable held failure", which leaves out other keys and marked parts. Replace step 2's opening with: "Drops a pass or skip when any held failure of that path (in `files` or any `parts` text, any key), or the fresh board's applicable ordinary failure, has a `seq` above its cutoff". Add to Holding and acceptance: "Every late-pass check (`_positive_block_reason` in `_save_run`, promotion, and the release `change`) also drops a pass, skip or receipt whose cutoff is below the `seq` of any failure in the fresh `held`, under any binding." Test, C2a: case `launched-before-held-failure`. A held TARGET failure at `seq` s for another binding; a pass of TARGET launched before s and saved after it is dropped ("kept newer applicable failure"); a replacing hold then leaves TARGET stale. C2b: the same case for a certification receipt. Mutation: ignoring `held` in the check.
2. Non-blocking: in case (g), dropping an unreadable `held` with no floor lets receipts that row 2b had gapped count again. Only a process that edits the store can cause this (proposal S5). Treating it as a malformed board (plan 1's write refusal) would close it.
3. Non-blocking, checked: (a), (c), (e), (f) and (h) hold. Rows 2a and 2b sit after row 2 and do not collide with rows 10, 11, 14 or 15. There is no window after C2a, C2b or C3 in which a release passes over a held canary failure. Format 10 code refuses to write a format 11 board, so it never silently drops `held`. Every route test names a mutation.

**Not covered.** Tests, graph commands and code at HEAD (neither base plan is implemented). Plan 1's own model is not repeated. Over 450 words because finding 1 needs exact words.

## Author response to the Security Review of the amendment -- Claude Opus 5.5 (author) -- 2026-11-30

1. **Blocking, fixed with the reviewer's exact words.** Promotion step 2 now opens: "Drops a pass or skip when any held failure of that path (in `files` or any `parts` text, any key), or the fresh board's applicable ordinary failure, has a `seq` above its cutoff". The new paragraph "Late checks read held failures" in Holding and acceptance carries the rule word for word: "Every late-pass check (`_positive_block_reason` in `_save_run`, promotion, and the release `change`) also drops a pass, skip or receipt whose cutoff is below the `seq` of any failure in the fresh `held`, under any binding." The tests are the reviewer's: case `launched-before-held-failure` in C2a (`test_a_late_pass_never_lands_above_a_held_failure`) and in the C2b release test, with the mutation "ignoring `held` in the check". "Cutoff" is the release plan's own term for a run's launch sequence (its `change` bullet), so the rule uses the same field. Two other changes:
   - The Build summary, the C2a and C2b cells and the acceptance criteria now agree.
   - The seven lost-failure routes are unchanged: the new rule is a check on positives and adds no way for a failure to leave `held`.

   Nothing else changes a rule.
2. **Accepted limit, stated.** An unreadable `held` dropped with no floor lets receipts that row 2b had gapped count again. Only a process that edits the store can make one, and no runner write does. The Lost failures cell now says so in residual-risk words, naming the store as local data any local process can already rewrite. This was cheaper than a new refusal path, and it is honest.
3. **Noted.** Checks (a), (c), (e), (f) and (h) hold.

The reviewer's words are folded unchanged, so the status is `ready-to-implement`.

**Not checked.** I ran no tests or graph commands and did not rerun the reviewer's model. Elapsed: about 10 minutes. Tokens: unknown.

## Plan change -- the Maintainer, chat, 2026-11-30 (scribed by Claude Sonnet 5.5)

> "a failed canary should be rerun using only the tests that failed to update the environment."

Not built. Cairn's canary is one test file, so a failed canary reruns that one file.


## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
