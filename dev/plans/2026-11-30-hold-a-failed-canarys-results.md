# Plan: Hold a failed canary's results until its failed files pass

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-hold-a-failed-canarys-results.md)
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Build summary

When the graph's environment check fails, the run's results will be saved as held results that count for nothing; the next run reruns only the check files still owed, and once they pass the environment is accepted and the held results that still apply become ordinary results, while a release refuses a receipt whose environment never passed the check.

**Terms.** The *graph* is `dev/tools/test_graph_run.py` and its sibling files; the *board* is one platform's store file. The *fingerprint* is the measured environment; its *binding* is `_binding(fingerprint)`, the SHA-256 of its sorted JSON, which is the same hash `Candidate.origin` stores as a receipt's `environment` (both call `json.dumps(value, sort_keys=True)`). The *canary* runs in *parts*: part G (the general `-m` text over the canary folders) and *marked parts* (one program marker's `-m` text each). A part's *required files* are the files `_canary_batch` puts in `RunBatch.wanted` today (roster and host filters; never narrowed by `--files`, except today's fallback file when part G is empty); in `run_command`'s part loop, `wantedPart` after today's tracked, canary-host and release-only filters, with today's one-file fallback. *Held* results live in the new board key `held` and count nowhere. A result *applies* when the ordinary rule then in force says so on the current tree: the stored-hash plan's key comparison for a record with a key, the snapshot comparison for one without. A record's *cutoff* is the board sequence read when its file was launched. *Promotion* turns held results that still apply into ordinary records. The *receipt list* is the new board key `certification_environments`.

**Format step: 11, after the stored-hash plan (recommended).** That plan (`dev/plans/2026-11-30-results-store-promise-block-hashes.md`, ready to implement, earlier in the queue) creates format 10 in its C2. Landing both changes in that one commit would reopen a reviewed plan and put the riskiest edits of two plans in one commit; taking step 11 changes nothing there, and its Verification already says this plan takes 11. Here, C1 sets `FORMAT = 11` and validates both new board keys in the same commit, so no format number gains a key after a commit that writes it.

**From the uncommitted draft** (failed-canary-draft-2026-11-30.md, ignored dev/scratch): the `held` field names and caps, the `none` outcome, the messages and preview line, the `--files` and run-limit rules, the documentation sentences and the test names. Where it differs, the accepted proposal and its reviews win (format 11; Security Review findings 1, 2 and 4).

**Line numbers** are at `22d02abe`; the runner and its test file are unchanged at `59769a12`. The roster and stored-hash plans will move them, so functions are named.

## Source proposal

Accepted 2026-11-30, heavy, one plan: hold a failed canary's results; rerun only the failed canary files, whole; accept once they pass and count the held results that still apply; refuse receipts from environments that never passed.

## Scope

Surfaces: `dev/tools/test_graph_run.py`, `dev/tools/graph_release.py` (`gap_reason` only), `tests/test_test_graph_port.py`, `dev/rules/certifying-runs.md`, `tests/README.md`, `CHANGELOG.md`. Unchanged: `dev/tools/test_graph.py`, `dev/tools/test_graph_certify.py`, the plugin, the recipe file, `board_report`, `find_misses`, the receipt shape.

Useful result: a failed canary costs a rerun of the failed files, not of the whole run (25 minutes for one 6-second file on the modflow_tools Windows host, measured there), and a release can no longer count a receipt from an environment that never passed.

**Reuse.** Held records are judged by `board_report` on a held view (below), so there is no second staleness rule; they are written by `_certify_core().merge_outcomes`; newer failures use `_positive_block_reason`; the plan of parts comes from `_canary_plan`, `_canary_batch` and `run_command`'s part loop; the receipt-list hash is `_binding`. Search (`git grep -F` for `held` and the list's names in `dev/tools`): only the unrelated `held_failure`.

### The held record (C1)

Board key `held`, valid at format 11 and later (checked as `board['format'] >= 11`, never `== 11`):

| Field | Content | Cap |
|---|---|---|
| `environment` | binding of the fingerprint the held runs measured | one environment |
| `seq` | board sequence of the last held save | at most board `seq` |
| `snapshots` | `{name: {used, paths}}`, the board's snapshot shape and name rule | 1 to 2 |
| `keys` | `{key id: {entry: value}}`, checked as the board's `keys` table is (stored-hash C2) | ids some held record names |
| `files` | general results (part G, spread, selection): `{path: {pass, fail, skip: [record]}}` | one record per kind per held snapshot |
| `parts` | `{marked -m text: {path: {pass, fail, skip, none: [record]}}}`; `none`: the marker selected no test in that file | 16 texts of 1 to 200 printable characters |
| `canaryFailures` | `{-m text: {path: seq}}`: each canary file whose run in that part failed, with its newest failure's `seq`; part G's key is the general `-m` text (empty when the skip marker is off) | 17 texts; `_MAX_PATHS` each |

A held record has the board record's keys (`_RECORD_KEYS`, plus `key` once stored keys exist) and `cutoff`, a count below its `seq`. So a held result carries the same shape as an ordinary one, key included; its key is the one computed before its run (`plan.keys[path]`, or `run_command`'s pre-launch keys). Paths follow the board's rules: a path under no root, or a `files`, `parts` or `canaryFailures` path that is no test file of this table, is deleted in place.

**Dropped alone.** `_valid_board` checks `held` last, with a new `_valid_held(held, board, config)`. A malformed `held`, or `held` on a board below format 11, is deleted and the rest of the board is kept: `read_board` never returns an empty board because of it. A holding save checks its own `held` with `_valid_held` before writing and records nothing if it fails.

**Size.** After `_valid_board`, `write_board` serializes; above 16 MiB it deletes `held`, prints "held results not kept: the board would exceed 16 MiB", and serializes again, before the stored-hash plan's key-stripping rule.

**Pruning.** `_store_blob_references` also counts the ids in this board's `held.snapshots` and in each other board's. Another board whose `held` is present but is not a dict whose `snapshots` is a dict of at most two snapshots of 40-hex ids (after the `md-` prefixes are stripped) declines pruning, as a malformed snapshot does today.

### The receipt list (C1; checked from C3)

Board key `certification_environments`, format 11 and later (`>= 11`; deleted alone below 11): unique 64-hex bindings, at most 64, oldest first. A malformed list is replaced by `[]`, so every receipt becomes a gap. `_receipt_environments(board)` returns the stored list; when the key is absent it derives one: `_binding` of each accepted fingerprint (the entry without `seq`), kept only if some receipt's `origin.environment` names it. `write_board`, right after its read and before `change`, stores the derived list when the key is absent, so the derivation happens once. In `run_command`'s `record`, a save that stamps the environment (a passed canary, the first `--full` build, or a run in an accepted environment, which today's `stamp` covers) adds `origin['environment']`, moving it to the end, then keeps only bindings some receipt names and drops the oldest above 64. `register` (`--collect-roster`), `reserve` and a holding save add nothing.

`gap_reason(..., environments)`, a required keyword with no default, so a caller that omits it fails with `TypeError`: right after the origin shape check, a receipt whose `environment` is not in `environments` returns "the receipt's environment did not pass the graph canary". `_release_gap` passes `_receipt_environments(board)` for the board it is given. The rest of the release verdict stays on the snapshot comparison, as the stored-hash proposal's Security Review requires.

### Which parts are owed (C2)

- **What counts.** Only `held` whose `environment` equals this run's binding, and this run's results. Board `files` never count toward the canary.
- **Required parts.** Today's plan, plus, for each text in `held.canaryFailures`, that part with at least those files, whatever the plan: a planned part gains them; an unplanned one is added holding just them. A held text that is neither the general text nor `_mark_expr(config, marker)` for a configured program is never launched; the run prints "environment not accepted: a held canary part is not in this configuration" and exits 4. The table's hash is in the fingerprint, so only a forged store reaches this.
- **Applies.** A held view is a board-shaped dict: the board's `format`, `pytestIni` and `seq`; `held.snapshots` and `held.keys`; no fingerprints; and `files` set to `held.files` (part G) or `held.parts[text]` with `none` records shown as `skip` (the helper remembers which). `board_report` runs on it with the comparison mode `_prepare_run` uses after the stored-hash plan. A held record applies when that report's file `state` (green, skipped or failed) comes from it.
- **Covered.** File X of part p is covered when (1) its newest counted result in p (this run's, else the newest held record that applies) is a pass, a skip, or in a marked part `none`; (2) no applicable counted failure of X in p has a `seq` above that result's cutoff; and (3) if X is in `canaryFailures[p]`, that result is a pass whose cutoff is at or above the stored `seq` (it was launched after the failure was saved). An edit to X makes its held failure stale, but X stays required until a pass. A `canaryFailures` path no longer in the tree stays owed: the run exits 4 naming it ("canary still owed: <path> (not in the tree)"); only a holding save under another binding, or a `--full` run (which deletes `held` without promoting, below), clears it.
- **Part covered.** Every required file is covered and at least one required file's newest counted result is a pass. A marked part whose files' newest results are all `none` collected nothing: part G (`_general_files`, filtered as today) joins the required parts and needs its own general results. A general pass never covers a marked part, and the reverse: they are separate maps.
- **Owed.** A part's required files not covered; when none are owed but the part has no pass, all of them. Batches launch only owed files: `RunBatch.wanted` holds the owed files and `RunBatch.paths` those of them the run may launch, so `incompleteCanaries` refuses a named run that leaves an owed file out, and the run limit counts only launches. Naming the failed canary files therefore launches only them, but acceptance still needs every required file covered by this run's or held results. A part with nothing owed starts nothing. General files whose held record applies join `whole`, so the refresh skips them.

### Holding and acceptance (C2)

Today a failing part ends the run: `_run_ordinary` prints "nothing recorded", and `run_command` saves results and receipts with `record({}, False)`. Both now call a holding save. Marked-part outcomes (pass, skip, fail, and `none` for each launched file absent from the fold) go only to a per-text map; `results` keeps general results, so marked failures no longer reach ordinary records.

Every save decides under the writer lock, after today's binding checks: it accepts when the fresh board already admits this environment, when it is today's `--full` or first-build acceptance, or when every required part, recomputed from the fresh board and fresh `held`, is covered (*accepts by the coverage rule*). Otherwise it holds. Only a save that accepts by the coverage rule promotes (C3); any other accepting save with `held` for its binding deletes that `held` without promoting. A holding save:

- increments board `seq`; replaces `held` when absent or for another binding;
- adds this run's snapshot to `held.snapshots`, evicting the least recently used above two with the records naming it (never `canaryFailures`);
- writes general results to `held.files` and marked outcomes to `held.parts[text]` with `merge_outcomes` on the held view, then sets `cutoff` (the board `seq` read at the launch that produced that result) and `key` on each new record; a later save never rewrites an existing held record's `cutoff`; sets `canaryFailures[text][path]` to this `seq` for each canary file that failed in that part; drops keys no record names; writes the snapshot's blobs as `_save_run`'s `prepare` does;
- writes nothing to `files`, `misses`, `fingerprints`, `certification`, `certification_base` or the receipt list, and leaves the recipe file alone. A save that would pass 16 marks replaces `held` with this run's results only.

**Lost failures.** When a held failure leaves `held` without becoming an ordinary record (a replacing hold, an accepting save that discards or deletes held results, eviction with its snapshot, the 16-mark replacement, the 16 MiB drop, `_valid_board` dropping `held` or a held path, or promotion steps 1 and 4), each `certification` receipt for that path with a lower `seq` gets `failure_evicted: true`, as `merge_run` does for an evicted failure. A new helper `_mark_lost_failures(board, held, kept)` does it; in `_save_run` and `record` it runs after the evidence-preserving check. `gap_reason` then reports "a newer failure could no longer be checked against this receipt". The helper and its calls in `_valid_board` and the size rule land in C1; the hold and acceptance calls in C2a and C2b; the promotion calls in C3.

After a hold the run exits 4 and prints to `err`: "environment not accepted: <label> did not pass; <n> result(s) held for this environment, not counted", then "  canary still owed: <path>" for up to ten owed files, and "next: run --files <owed files>" when they fit the run limit. A recheck that fails says "the canary is still owed after the board changed" in place of "<label> did not pass". The release path also prints "release receipts not kept: the environment did not pass its canary" and discards `evidence`.

**Never green.** `held` is read only by `_valid_board`, `write_board` (size rule), `_store_blob_references`, the coverage, holding and promotion helpers called from `_prepare_run`, `_run_ordinary`, `_save_run` and `run_command`, `_print_preview`, and a new `_print_held` called only by `status` (in `main`) and `certify_command`. It prints to `out`: "held, not counted: <p> passed, <s> skipped, <f> failed; canary still owed: <up to five paths>[ and <k> more]", counting each `held.files` path once by its newest record and naming the `canaryFailures` paths (that clause is left out when there are none). `status` prints it after the board or after "the board is empty"; `certify` after its `environment:` line, or before its empty-board refusal. Exit codes are unchanged. `--preview` adds "held for this environment: <n> result(s); <k> canary file(s) covered, not launched".

### Promotion (C3)

An accepting save that is not `--resume` and accepts by the coverage rule, with `held` for this binding:

1. For each `held.files` path not in this run's results, takes the newest held record that applies.
2. Drops a pass or skip when an applicable held failure of that path, or the fresh board's applicable ordinary failure (`_positive_block_reason`, which also reads `held_failure`), has a `seq` above its cutoff.
3. Adds survivors to `results` as `{outcome, skipped, seconds}`, with `cutoffs[path]` set to the held cutoff and, for `merge_run`'s keys, the held record's key (none if it had none). They then pass the existing late-pass check, are recorded by `merge_run` at the current snapshot with this save's `seq` (as a carried record moves today), go through the evidence-preserving check (`protected` leaves out paths in `results`), and go through `find_misses(plan.report, ..., promoted, ...)` inside `change`.
4. Drops marked records and held results that do not apply (marking lost failures), then deletes `held`.

A save that finds its binding already admitted, or accepts by `--full` or the first release build, deletes that `held` without promoting, marking lost failures.

An accepting save under another binding leaves `held` alone; only a holding save replaces it. A `--resume` save leaves `held` byte-identical. `run_command`'s `record` does the same steps; promoted results become ordinary records, never receipts, and with a candidate a held result for a path in `expected` is never promoted.

### Edges

- **Fingerprint change.** No run reads another binding's `held`.
- **Ordinary and release in Cairn.** Read at HEAD: `_ordinary_fingerprint` adds the measured pytest, so the two bindings differ and each holding save replaces the other's `held`: a rerun, never a green. Expected, not run: after promise-blocks plan 1's C2 (`watched_distributions = []`) they are equal.
- **Two worktrees** with one binding share `held`, each judging it on its own tree; the lock orders saves and the recheck decides.
- **`--files`** needs only owed canary files, so `run --files <failed canary files>` can finish acceptance, even on a board with no snapshots (a plain run there still returns 3).
- **`--resume`.** A recipe exists only in an admitted environment; resume neither reads nor writes `held`.
- **Run limit.** It counts only this invocation's launches and a resumed recipe's.
- **Residual (proposal S5).** The derived receipt list still counts receipts that a failed release canary wrote before C2b, if that binding later passed.

### Documentation / doctrine surface

Descriptive and development layers only (C4). No change under `docs/methodology/`.

## Sequence

**Start condition.** C1 begins after the stored-hash plan's C5 commit (its implementation complete), which follows the roster plan. Check `git log` and claims on `dev/tools/test_graph_run.py` and `dev/tools/graph_release.py` first. At that point `FORMAT` must be 10, `board_report` must take the comparison mode and `RunPreparation` must carry `keys`; if not, stop and ask the Maintainer. Any other stored-hash name this plan uses that has landed under a different name or meaning: stop and report to the Maintainer; do not adapt the design. Each chunk is one commit by explicit paths. Interpreter: the `cairn` environment's Python 3.13. Code review follows C5.

**Step 2 signing.** This plan lands before the step 2 signing is prepared. The Maintainer, in chat on 2026-11-30 (scribed by the coordinating session, Claude Fable 5.2):

> "I'd prefer the step 2 signing to reflect our "complete" promise-graph implementation."

Promise-blocks plan 1 does not touch the runner, so the two can land in either order.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Format 11: `held` and receipt-list shapes, derivation, size rule, pruning, list upkeep. Sonnet. | start condition | store format 11 |
| C2 | Two commits. C2a: coverage, owed launches and holding in the ordinary path; printing. C2b: the release path. Accepting saves delete `held`. Sonnet. | C1 | held results |
| C3 | Promotion in both paths; `gap_reason` list check. Sonnet. | C2 | promotion, release check |
| C4 | Rule text by exact replacement, then closing runs. Sonnet. | C3 | rule text; recorded results |
| C5 | Security Review of C1 to C4. A fresh agent on a larger model; plants cases in a scratch copy; commits only its review. | C4 | appended review |

**Stop points, and a `held` crossing each boundary.** Promotion needs a save that accepts by the coverage rule, so a `held` left behind by earlier code is never promoted.
- After C1: nothing writes `held`; failed canaries behave as today. C2a code finds none.
- After C2a: ordinary runs hold; the release path still saves a failed canary as today and, if it accepts that binding, leaves its `held` in place. C2b code that finds such a binding admitted deletes the `held` without promoting and marks lost failures.
- After C2b: both paths hold; every accepting save deletes `held` without promoting (fewer results kept, never more) and marks lost failures. C3 code reads a `held` only for a binding not yet admitted, so it is promoted only after its failed canary files pass.
- After C3: complete.

**C1.** In `dev/tools/test_graph_run.py`: `FORMAT = 11`; `_READ_FORMATS` gains 11; the comment above `FORMAT` names formats 4 to 11; the two keys join the optional set in `_valid_board`; the stored-hash plan's `keys` and `key` checks become `board['format'] >= 10` (it states them as "format 10 only", which would make every format 11 board with keys read as empty and be erased at the next write); `_valid_held`; `_mark_lost_failures` and its calls from `_valid_board` and the size rule; `_receipt_environments`; the derivation in `write_board`; the size rule; pruning; the list upkeep in `record`. Docstrings: `_valid_board`, `write_board`, `_store_blob_references` (its Promises). Tests (fixture `graph_root`):
- `test_a_malformed_held_entry_is_dropped_and_the_board_kept`, parametrized: wrong `environment`; three snapshots; a record naming a missing snapshot; an unknown record key; `cutoff` not below `seq`; 17 marks; a 201-character mark; `held` on a board rewritten as format 10; a malformed receipt list. Each asserts that `read_board` keeps `files`, `snapshots` and `fingerprints` and has no `held` (the list reads as `[]`). Case `failure-marked`: a dropped `held` with a TARGET failure above TARGET's receipt `seq` sets `failure_evicted` on that receipt. Mutations: `_valid_board` returning False for a bad `held`; dropping without marking.
- `test_an_older_format_board_reads_without_held_and_derives_receipt_environments`: a hand-written format 10 board with two accepted fingerprints and three receipts, two naming accepted bindings and one `"1" * 64`. It asserts the derived list holds exactly the two, that `_binding(entry)` equals `Candidate.origin(entry)['environment']`, and that one no-op `write_board` stores format 11 with that list. Case `keyed-11`: a format 11 board with a `keys` table and a keyed record, which `read_board` returns whole. Mutations: dropping the "some receipt names it" filter; not storing at write; `== 10` for the key checks.
- `test_pruning_keeps_the_blobs_held_results_name`: a planted `held` naming a blob found nowhere else, and a `board-other_platform.json` whose `held` names another; a no-op write keeps both; a 41-character id in the other board's `held` prints "test graph blobs not pruned". Mutation: counting only `snapshots`.
- A `held-first` case in the stored-hash plan's size test (patched `_BOARD_LIMIT`): the board saves without `held` and with its keys, and prints the line. Mutation: stripping keys first.
- Changed: `test_named_resume_validates_recipe_without_changing_the_board_format` asserts `board["format"] == 11`.

**C2a** (first commit). Helpers `_held_for`, `_held_view`, `_canary_coverage` and `_hold` as specified; `RunPreparation` gains `held`. `_prepare_run` builds owed batches and adds held-covered files to `whole`. `_run_ordinary` replaces the "nothing recorded" branch with a holding save. `_save_run` gains the accept-or-hold decision, deletes `held` without promoting on every acceptance, calls `_mark_lost_failures` for replaced, evicted and deleted held failures, and returns whether it held. `_print_held` and the preview line. Docstrings: `_run_ordinary`, `certify_command`, `main`, and the module docstring's canary line. Stop point: the release path still saves a failed canary as today.

**C2b** (second commit), `run_command`:
- Its part loop computes required and owed parts with the C2a helpers; marked outcomes go to the per-text map; `cutoffs` is read for every start, not only for a candidate.
- A held-covered file is not added to `ran`, so the normal batch still launches it and it gets its receipt.
- `record(moves, stamp)` gains a `hold` mode that skips the `candidate` block, `_certify_core().merge`, `_stamp_environment` and the receipt list, and writes only `held` as C2a's holding save does; a failing part calls it, and so does an accepting `record` whose recheck fails.
- `canaryPassed` is true only by the coverage rule.
- `record`'s holding and accepting saves call `_mark_lost_failures` as `_save_run` does.
- Docstring: `run_command`.

Tests (C2a unless marked C2b):
- Changed: `test_invalid_named_paths_and_unaccepted_canary_do_not_start_targets`. It must still assert: the first two refusals and the untracked-canary case create no store and start nothing; after the failed canary, status 4, `canary-ran` exists, `target-ran` and `neighbor-ran` do not, and the board holds empty `files`, `snapshots` and `fingerprints`, no `certification`, no recipe, and a `held` for the current fingerprint holding only CANARY's failure; a plain `run` then still returns 3; the canary that untracks TARGET leaves `held` byte-identical and `target-ran` absent.
- `test_held_results_are_never_green_before_acceptance`. Accept E0 with `run --files CANARY TARGET`. Add a dependency line to `[project]` in `pyproject.toml` and commit (E1); edit TARGET; fail CANARY; the run holds. Plant a TARGET pass in `held.files` at the held snapshot. It asserts that `status` shows TARGET stale and prints "held, not counted: 1 passed, 0 skipped, 1 failed; canary still owed:" with CANARY's path, and that `certify` exits 1 with TARGET not green. Then E2 (a second dependency line): fix CANARY and run it: accepted; TARGET still stale; `held` unchanged. Mutation: `board_report` reading `held`.
- `test_a_fingerprint_change_replaces_held_results_and_ignores_ordinary_passes`, with a second passing file CANARY2 under the fixture's canary folder. Accept E0 with both. In E1 with CANARY failing, `run --preview --files CANARY CANARY2` lists both as owed; the run holds; after the fix, the preview lists only CANARY. In E2, before any hold, `run --files CANARY` exits 4 naming CANARY2 as a required canary file; the preview lists both; a failing run leaves `held` with E2's binding and no E1 record. Mutations: counting board `files`; reading another binding's `held`; narrowing the required files by `--files`.
- `test_a_general_pass_does_not_cover_a_marked_canary_part`, with the program marker setup of the release test (`programs` in `pyproject.toml`, the probe on `PATH`) and a file MARKED with one marked and one plain test. Case `general-pass`: the marked test fails and the run holds; after the fix, with a general MARKED pass planted in `held.files`, the preview still lists MARKED under "marked canary" and the run accepts. Case `all-none`: MARKED names the marker only in a comment and CANARY fails; `held.parts` has MARKED `none`; after the fix `run --files CANARY` accepts. Mutations: crediting a marked part from `held.files`; treating `none` as owed.
- `test_the_run_limit_counts_only_launches_after_a_held_canary`: eleven canary files, one failing, run with `--allow-whole-graph`; after the fix `run --files CANARY` without approval launches one file (only its marker reappears) and accepts. Mutation: counting held-covered files in `initial`.
- `test_a_plan_without_part_g_still_requires_a_held_g_failure` (Security Review finding 1): with the marker setup, CANARY fails in E1 and is held in part G. Plant in `fingerprints` an accepted entry equal to E1's fingerprint except the probe's `programs` digest. As the known positive, assert first that `_canary_plan` for E1 now has no general part. Then `run --files MARKED` exits 4 naming CANARY as required, and `run --files CANARY MARKED` with CANARY still failing exits 4 with no fingerprint stamped. Mutation: leaving `canaryFailures` out of the required parts.
- `test_an_all_skip_canary_part_still_needs_a_pass`: CANARY, the only canary file, skips its test; `run --files CANARY` holds (exit 4); a second identical run launches CANARY again (no file owed but no pass, so all are owed) and holds again; once CANARY passes, the run accepts. Mutation: dropping the one-pass rule (the first run accepts).
- C2b. Changed: `test_documented_release_verdict_keeps_only_complete_named_receipts`. At its environment-change step it first fails CANARY's probe test. The fill run exits 4 and prints "release receipts not kept"; the board's `certification`, `files` and `certification_environments` equal the ones before, byte for byte as JSON; `held` holds CANARY's marked failure. Then the test restores CANARY and goes on as today. After that, one added `run --certification --collect-roster --files TARGET` leaves `certification_environments` byte-identical. Case `lost-failure`: a held TARGET failure planted under the release binding, with `seq` above TARGET's receipt, is replaced by an ordinary-binding hold (`run --files CANARY` with CANARY failing; the fixture's two bindings differ); `certify --release` then shows TARGET as a gap, "a newer failure could no longer be checked against this receipt". Mutations: keeping `record({}, False)`; adding to the list in `register` or a hold; replacing `held` without marking.

**C3.** Promotion in `_save_run`'s `change` and `record`'s `change`; `gap_reason` and `_release_gap`; `gap_reason`'s docstring. Tests:
- `test_a_failed_canary_holds_results_and_rerunning_only_the_failed_file_accepts`. On an empty store, `run --files CANARY CANARY2` with CANARY failing exits 4; `files` is empty; `held` has both. After the fix, with CANARY2's marker deleted, `run --files CANARY` exits 0 and prints "environment accepted". CANARY2's marker stays absent; `files` has passes for both; there is no `held`, one fingerprint, and `status` shows both green. Mutations: not promoting; launching covered files.
- `test_a_guarded_helper_edit_makes_a_held_pass_stale_at_promotion`: a held CANARY failure and a planted held TARGET pass. Case `edited`: a `Promises:` docstring is added to `result` in the fixture's dev/component.py and committed; this is a promise change, so both comparison rules select its guards. Case `unchanged`: no edit. After the fix, `run --files CANARY` accepts; TARGET is green only in `unchanged`. Mutation: promoting without the applies test.
- `test_promotion_keeps_a_newer_failure_from_another_worktree`, with a held CANARY failure and a planted held TARGET pass (cutoff c, `seq` s). Case `ordinary`: a TARGET failure with `seq` above c, saved to `files` through `write_board` and `merge_run` (as `_lock_fixture` users do). Case `held`: a held TARGET failure with `seq` between c and s at a second held snapshot that differs only in a file TARGET does not guard. After the fix, `run --files CANARY` accepts; TARGET is never green, and the `ordinary` case prints "kept newer applicable failure". Mutation: skipping either cutoff check.
- `test_a_held_result_on_an_admitted_binding_is_deleted_not_promoted`: accept E0 with `run --files CANARY`; plant a `held` for E0's binding with a TARGET pass that applies and a CANARY failure; `run --files NEIGHBOR` exits 0; TARGET is not green and `held` is gone. Mutation: promoting on any acceptance.
- Changed release test: after its canary passes, the receipt list holds the new binding. With one retained receipt's `origin.environment` set to `"1" * 64`, `certify --release` names that file with "the receipt's environment did not pass the graph canary"; the test then restores it. Mutation: dropping the list check.

**C4.** First the rule text by exact replacement (`dev/tools/exact_replace.py`), as C4's one commit (prose gates only):
- `dev/rules/certifying-runs.md`: after the sentence ending "keeps eligible green results." (wrapped over lines 49 and 50 at `22d02abe`), insert: "A failed canary holds that run's results without counting them. A later run reruns only the canary files still owed, then counts the held results that still apply. A failed release canary keeps no receipt. A receipt counts only if its environment passed the canary."
- `tests/README.md`: after "include every applicable check file shown in the preview.", insert: "If that check fails, rerun only the files it names; the run's other results wait, not counted."
- `CHANGELOG.md`, last **Changed** entry of Unreleased > Minor changes: "**Changed** — When the test graph's environment check fails, the run's results are kept but not counted. Rerunning only the failed check files accepts the environment and counts the results that still apply. A release receipt counts only if its environment passed that check." with a plan link in the house form.

Gates: `claim_check` per file (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`. Then, from a clean detached worktree outside the repo at that commit: plain `pytest` on `tests/test_test_graph_port.py` (record the command and result); `coverage BASE HEAD`, and `run --cross-platform --files` for the files it names (over ten needs the Maintainer's approval of host and list). Last, the smoke check in a fresh clone in a scratch folder, which has its own store. Fail Cairn's canary file on purpose and commit; `run --files` it (exit 4, `held`). Fix it and `run --files` it again: one launch, "environment accepted", and `certify` shows the environment accepted and no held line.

**C5.** In a scratch copy: plants Security Review finding 1's shrinking plan and finding 2's newer held failure. Runs a format 10 runner against a format 11 board (nothing is written). Tries a forged mark text in `held`, a 16 MiB board, held blobs on another board during pruning, a pass launched before a concurrent held failure was saved (coverage rule 3), a `canaryFailures` path deleted from the tree, and each lost-failure route. Checks that `held` reaches no reader in the never-green list. It appends one record with `**Obligation**: Internal Security Review`: ACCEPT, or findings fixed with exact words. If C5 changes code, rerun C4's runs.

## Acceptance criteria

- **C1.** A format 10 board reads with no `held` and the derived list, and its first write stores format 11 with that list. A malformed `held` or list is dropped alone, the board's records survive, and a dropped held failure marks the older receipt. Held blobs survive pruning on this and other boards. An oversized board loses `held` before keys. A format 11 board with keys reads whole. The resume test expects 11.
- **C2a.** The changed refusal test passes with every assertion listed. A failing part holds and exits 4 with the owed files named. Only owed files launch, and the limit counts only them. Board `files` and other bindings' `held` never count. A general pass never covers a marked part, an all-`none` part needs part G, and an all-skip part needs a pass. A held G failure stays required when the plan drops G. `status` and `certify` print the held line and never count it. `--files` never narrows the required files.
- **C2b.** A failed release canary leaves `certification`, `files` and the receipt list unchanged; a collect-roster save leaves the list unchanged; a held failure that leaves `held` unrecorded turns an older receipt into a gap.
- **C3.** Rerunning only the failed file accepts and promotes the held passes. A held pass whose inputs changed is not promoted. A newer held or ordinary failure blocks promotion. A `held` on an already admitted binding is deleted, not promoted. A receipt from an unlisted binding is a gap.
- **C4.** The three replacements are present and the four gates exit 0. Plain `pytest`, the coverage runs and the Mac smoke are recorded. Linux and Windows are named as waiting.

## Scope delta

**Scope delta**: preserved

## Verification

**Changed promises.** What `run` does after a failed canary (the `run_command`, `_run_ordinary` and `main` docstrings, and the module docstring); what `status` and `certify` print (`certify_command`); store format 11 (`_valid_board`, `write_board`, `_store_blob_references`); what the release verdict accepts (`gap_reason`); the two rule documents.

**Older code.** A format 9 or 10 runner refuses to write a format 11 board (exit 4); its `status` reads it as empty (exit 0), `certify` exits 3, `certify --release` shows only gaps, and its pruning declines. Nothing goes green or is overwritten. Format 11 code reads formats 4 to 10. Every worktree sharing a store should update at C1.

**Signing list.** The next signing's glob pins every `dev/tools/*.py`; this plan adds `test_graph_run.py` and `graph_release.py` to the step 2 signing. It edits no manifest. Not pinned: the test file and the documents.

**Board waits (owner: the Maintainer-side Cairn Developer session).** Linux and Windows: plain `pytest` on the runner's test file, the smoke check, and changed-file runs; the release receipt gaps on those boards after the first format 11 write (none expected on the Mac: the Security Review read 141 of 141 receipts naming an accepted environment); the step 2 signing.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`, and wrote no code. I read the code at `22d02abe` and checked that it is unchanged at `59769a12`. The stored-hash plan's names (`keys`, `plan.keys`, the comparison mode, the size test) come from its text, not code. The 141-receipt count is the Security Review's; Linux and Windows boards were not read; modflow_tools was not read. The new tests' running time is unmeasured. That the two Cairn bindings match after promise-blocks plan 1 is read from `_ordinary_fingerprint`, not run.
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
