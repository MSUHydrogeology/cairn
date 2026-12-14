# Plan: Meter reads Antigravity cache reads by default and repairs held unknown counts

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-meter-antigravity-cache-reads.md](../../proposals/archive/2026-12-11-claude-meter-antigravity-cache-reads.md), accepted at standard tier as written (Maintainer, 2026-12-11)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the Meter is a shipped Python template, copied byte-for-byte to `dev/tools/_meter/`); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Plans", "Working tree and commits", "Verification" and "Cairn Plain Language"

## Build summary

Default the Antigravity cache-read field to `cache_read_tokens`, and let every refresh fill in a held reply's unknown cache-read count from an exact match in its own transcript, at most once per field setting.

Two commits: the default first, then the repair. Every accepted outcome is kept. Wording of messages, docstrings and README sentences is the implementer's, within the proposal.

Terms used below:
- A **held reply** is one the ledger still keeps one by one (not yet folded into a daily total).
- A **target** is a held Antigravity reply whose cache-read count is unknown, whose fresh input and output are known, and which carries no tried marker for the current field.
- The **tried marker** is the event reason `cache_read_reread_<h>`, where `<h>` is the first 8 hex digits of the SHA-256 of the field name.
- The **saved position** is the cursor's `offset` and `line`: the end of the complete lines the Meter has read.

## What exists

Read at `8591465f4`. Paths are under `templates/skills/_lib/_meter/`; each has a byte-identical twin under `dev/tools/_meter/`, and both are in `dev/.cairn/cairn-lock.yml`.

- `config.py` `_validate_reader_settings` (line 208) sets `"cache_read_field": None` at line 212.
- `readers.py` `read_records`, Antigravity branch (lines 783-880): `_antigravity_usage` fills `cache_read` only when the field is named and present. The reply key is `_digest(tool, conversation, instant, fresh_input, output)` (line 840). `session_key` is `_digest("antigravity", conversation)` (`_event_record`, line 364). A reply is read only when `attribution` holds a `(alias, None)` or `(None, reason)` pair for its conversation (`_antigravity_attribution`, line 310).
- `scan.py` `_scan_approved_sources` (line 638): the `replay` admission (lines 703-710) needs `--recover-recent`, a held anchor and an unchanged file. The Antigravity read (lines 822-880) reads one piece, from the saved position or, for a replay, from byte zero to the end. A replay batch is checked against the old cursor (lines 898-906) and never counted (`incoming`, line 984).
- `ledger.py` `_recover_retained` (line 1652) reconciles replay batches for attribution only; `_merge_retained_event` (line 813) turns any count difference into `conflicting_usage`.
- Event reasons are read only by name (`conflicting_binding`, the `_recover_retained` blocking set); the report's warnings come from ledger coverage reasons (`ledger.py` line 1425), not event reasons.
- Tests: `tests/test_meter.py` has `Setup`, `antigravity_transcript`, `antigravity_log` and `run_meter` (from `tests/meter_support.py`), and Antigravity refresh tests from line 818. `tests/test_meter_config.py` line 31 asserts the `None` default.

**Measured** (metadata and counts only, 2026-12-12 03:01 UTC): the Maintainer's Antigravity source holds 77 transcripts, 67 MB in all, the largest 27 MB. Seven changed in the last 4 days (29 MB in all). A full repair read fits well under the 1 GiB run read limit (`MAX_RUN_READ_BYTES`).

**`input_tokens` does not include cache reads** (measured 2026-12-12, counts only, over the same 77 transcripts). Of 9,017 token records carrying both fields, 8,529 have `cache_read_tokens` greater than `input_tokens`; the median ratio is 45. A count that included cache reads could never be smaller than them. So `fresh_input` = `input_tokens` plus `cache_read` = `cache_read_tokens` counts nothing twice. No record carries a total or another cache field from a fixed list of candidate names.

### Planned symbols

No new public symbol.

| Symbol | Job |
|---|---|
| `config.py::_cache_read_marker` | New: the tried-marker reason for a field name; used by the reader and by scan. |
| `config.py::_validate_reader_settings` | Modify: default `cache_read_tokens`; explicit `null` still `None`. |
| `readers.py::read_records` | Modify (Antigravity branch): when a field is named and absent on the record, add the tried marker to the reply. |
| `scan.py::_read_antigravity_piece` | New: one Antigravity read (stream, attribution, `read_records`), extracted from the branch so the repair read and the ordinary read share it. |
| `scan.py::_cache_read_targets` | New: the session keys of conversations that hold targets. |
| `scan.py::_scan_approved_sources` | Modify: count-repair admission and the bounded re-read; fills a `repair` dict passed in, as it fills `recovery`, so its return tuple does not change. |
| `scan.py::_refresh_ledger` | Modify: compute targets before the scan; run the fill after the scan and before `_recover_retained` and `_new_ledger`. |
| `ledger.py::_fill_unknown_cache_reads` | New, beside `_recover_retained`: fill targets from exact matches and mark the rest tried. |

## The work

### Commit 1: the default

- **`config.py`.** Default `cache_read_field` to `cache_read_tokens`. Add `_cache_read_marker(field)`.
- **`readers.py`.** In the Antigravity branch, a reply read with a named field that its record lacks gets the tried marker. This stops a growing conversation whose records lack the field from being re-read at every refresh.
- **`tests/test_meter_config.py`.** The default assertion becomes `cache_read_tokens`; add that an explicit `null` gives `None`.
- **Docs.** `dev/measurement/README.md` line 211 and `templates/core/dev/measurement/README.md` line 132: the field is `cache_read_tokens` unless the consent file names another or `null`.

### Commit 2: the repair

- **Admission (`scan.py`).** `_refresh_ledger` computes the targets from the prior ledger when the settings name a field, and passes their session keys to the scan. An Antigravity file is admitted for repair when the session key of its conversation (from its path, `brain/<id>/.system_generated/logs/<log_filename>`) is in that set and its saved position is past byte zero. The `--recover-recent` admission is unchanged.
- **The re-read (`scan.py`).** An admitted file is read from byte zero up to its saved position, never past it, by `_read_antigravity_piece`. The stream is the existing checked re-read: `_iter_approved_lines(..., piece=True, reread=True, resume=<the cursor's dev, ino, offset, digest>, max_lines=MAX_REREAD_LINES)` with a byte budget of the saved offset. The read is complete when `resume_failure` is `None` and `checkpoint_line is not None` (`_start_bookmark` stores `line: 0` at `offset > 0`, so `saved line` counts only post-bookmark lines rather than physical lines from byte zero, while `budget` caps the read at the saved offset). `limit_stop` alone does not mean incomplete: the stream sets it whenever the file is longer than where it stopped (`linereader.py` lines 516-517), which is every grown file. A saved offset over `MAX_REREAD_BYTES` (512 MiB) or a saved line over `MAX_REREAD_LINES` (1,000,000) cannot be re-read; its targets are marked tried. For a file admitted for repair alone, the attribution passed is `(None, "cache_read_repair")`, so no folder search runs; a file also admitted by `--recover-recent` uses the searched attribution as today. The repair batch never enters `incoming`, never changes a cursor, and counts against the run read limit. It goes into a `repair` dict, not `recovery["events"]`: `recovery` exists only under `--recover-recent`, and its batches feed `_recover_retained`, where a repair batch's placeholder attribution would read as a failed match and report `retained_recovery_partial`. Then the ordinary path runs as today: an unchanged file keeps its cursor; a grown file is read on from its saved position.
- **Budget.** A repair read that does not fit the run's remaining bytes adds `catching_up` and is retried next refresh; its targets are not marked.
- **The fill (`ledger.py` `_fill_unknown_cache_reads`).** `_refresh_ledger` runs it after the scan and before `_recover_retained` and `_new_ledger`, so a `--recover-recent` replay in the same refresh compares a filled count with a known one instead of reporting a count difference. For each target whose conversation had a complete re-read:
  - a re-read reply with the same key, time, fresh input and output, a known cache-read count and no `conflicting_usage` fills that one count;
  - otherwise the target gets the tried marker and stays unknown.
  A re-read that was not complete (identity or digest differs) marks its targets tried and fills nothing. Nothing else on a held reply changes. The fill never adds a reply, never passes through `_merge_retained_event`, and leaves folded days alone.
- **Module promise (`scan.py` docstring).** Add: "Fill a held reply's unknown cache-read count only from an exact match in its own re-read transcript, at most once per field setting; never change a known count or add a reply."
- **Docs.** Both measurement READMEs: one sentence that a refresh fills in a held Antigravity reply's unknown cache-read count once per field setting, before the day folds. In `dev/measurement/README.md` line 108, keep "`rebuild` does not back-fill" and add that exception.

**Both commits.** `cmp` the twins, run the scoped `install/scaffold.py upgrade --target . --finalize` on the changed installed files after checking `intent.py list` for a claim on the lockfile, and commit by path. Changelog and board change at archive. Doctrine surface: none. Unchanged: the ledger schema (`cairn-meter-ledger/9`), `READER_VERSION`, `pricing.py`, `report.py`, `stages.py`, `docs/`.

## Scope check

As the proposal accepted it. Two corrections: the transcript path is `brain/<id>/.system_generated/logs/<log_filename>` (`linereader.py` line 86), not `brain/<id>/transcript.jsonl`; and the reader marks a reply whose record lacks the field at its first read as well as at a re-read, so a growing conversation is not re-read every refresh (the proposal's third "signal" names that case).

## Shown working

Permanent tests in `tests/test_meter.py`, through `meter.py refresh` on a synthetic home:
- One test: a transcript with one reply before the start bookmark and one after; first refresh with `cache_read_field: null` leaves the counted reply unknown. The consent file then drops the setting (default applies) and one reply is appended. The next refresh fills the held reply, counts the appended one once with its count, keeps the pre-bookmark reply out, and gives known weighted tokens; no reply gains `conflicting_usage`. Each held reply the repair filled from a record without the field, or could not fill, carries `cache_read_reread_<h>` in its saved reasons, with `<h>` computed in the test from the field name. A further refresh leaves the ledger's events unchanged.
- One parameterized refusal test, one case per promised refusal: a held known count stays when the re-read shows another value under a newly named field; two replies sharing a key with different cache-read counts fill nothing and are marked; a transcript replaced by a different file of the same length fills nothing.

In `tests/test_meter_config.py`: the default and the `null` case.

One direct check, recorded at closeout: refresh Cairn's own ledger with `python dev/tools/meter.py refresh --report --json`, then count held Antigravity replies by state (filled, tried and still unknown, untried). Count separately the untried targets whose transcript is not listed this refresh or whose conversation waited for budget (`scan.py` line 695 and the `decided == "wait"` branch); those stay untried by design. Expect 0 untried among the rest. Before then the count was 582 unknown (2026-12-12 01:06 UTC). The 2026-12-09 day folds no later than about 2026-12-23, sooner past 50,000 held replies (44,948 at 02:53 UTC), so this plan should run early in v0.11.1.

Also: `cmp` silent for twins, `python install/verify_integrity.py --target .` passes, and `test_graph.py run -n 2 --files` on what `select HEAD` picks after each commit.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on the plan, docs and board, and `test_graph.py run -n 2 --files ...` on committed code and test changes.
<!-- cairn:end verification-commands -->

## Plan review -- Reviewer (Claude Sonnet 5.5) -- 2026-12-11

I read the plan at `aa9864207` against `config.py`, `readers.py`, `scan.py`, `ledger.py` and `linereader.py` under `templates/skills/_lib/_meter/`, and the two measurement READMEs. The cited lines, the reader key and the doc line numbers match. I ran no code and no tests.

**Foundations**

1. **What already exists?** The plan reuses the reader and `_iter_approved_lines`, but names no way to bound the re-read; finding 1. It adds a second channel for replay-like batches beside `recovery["events"]`; finding 3.
2. **Is the arc complete?** Mostly. The order of the fill against `_recover_retained` is missing; finding 2.
3. **Is there a simpler set of changes?** The two-commit split and the two tests are about right. No cut proposed.

**Findings**

1. **The bounded re-read has no named mechanism.** "Read from byte zero up to its saved position, never past it" and "complete when it ends at the saved offset and line with the saved digest" are promises with no stated means. `ApprovedLineStream` already has them: `reread=True` with `resume` reads from zero and sets `checkpoint_line` or `digest_mismatch` at the saved offset (`linereader.py` 440-520). The default line cap is `MAX_BATCH_LINES` (100,000), so a long transcript stops with `limit_stop`. Satisfier: add one line saying the repair read uses `reread=True`, `resume` from the cursor and `max_lines` set to the saved line count, and that `limit_stop` or any `resume_failure` counts as not complete (targets marked tried, nothing filled).
2. **The fill's order against recovery is unstated.** `_recover_retained` treats any difference in `kinds` as a block (`ledger.py` 1683, `counts`). After the default flips, a `--recover-recent` replay of a file reads a known cache-read count against a held unknown one and reports `retained_recovery_partial`. Satisfier: state in `_refresh_ledger` that the fill runs after the scan and before `_recover_retained` and `_new_ledger`.
3. **A parallel channel for replay batches.** `_scan_approved_sources` already routes full-file replay batches to `recovery["events"]` (`scan.py` 984-990). The plan instead changes the function's return tuple (one caller, `scan.py` 1037). That may be right, since repair batches must not feed attribution recovery. Satisfier: one sentence in the plan saying why reuse fits worse.
4. **The closeout expectation of "0 untried" is too strong.** A source file that is not enumerated, or an Antigravity conversation left as `wait` (`scan.py` 695 and the `decided == "wait"` branch), leaves its targets untried by design. Satisfier: say the closeout counts untried targets whose source is missing or waiting separately, and expects 0 for the rest.
5. **No check catches a broken tried marker.** The test's third refresh ("ledger events unchanged") passes even if the marker is misspelled and the file is re-read every refresh. Satisfier: assert in the first test that each unfilled or filled-from-absent reply carries `cache_read_reread_<h>` in its saved reasons, or that the third refresh reads no repair bytes.

Not run by me: any check on the Maintainer's real ledger, the 582 and 44,948 figures, and the byte figures in "Measured".

### Plan review disposition -- Claude (plan author) -- 2026-12-11

All five findings answered; the plan is revised in place and marked `ready-to-implement`. I read `linereader.py` lines 225-525 and `config.py` for findings 1 and 3, and ran one count-only read of the Maintainer's transcripts for the coordinator's question. I ran no tests.

1. **Accepted, with one correction.** "The re-read" now names `_iter_approved_lines(..., piece=True, reread=True, resume=..., max_lines=<saved line>)` with a byte budget of the saved offset. Complete means `resume_failure` is `None` and `checkpoint_line` equals the saved line. I did not take "`limit_stop` counts as not complete": the stream sets `limit_stop` whenever the file is longer than where it stopped (`linereader.py` lines 516-517), so every grown transcript would fail and the conversation in use would never be repaired. Files past `MAX_REREAD_BYTES` or `MAX_REREAD_LINES` are marked tried.
2. **Accepted.** The fill runs after the scan and before `_recover_retained` and `_new_ledger`; stated in the fill bullet and the symbol table.
3. **Accepted.** Reuse of `recovery["events"]` fits worse: `recovery` exists only under `--recover-recent`, and `_recover_retained` would read a repair batch's placeholder attribution as a failed match. The plan now follows the `recovery` pattern instead: the scan fills a `repair` dict passed in, so its return tuple and its one caller's unpacking stay as they are.
4. **Accepted.** The closeout counts untried targets whose transcript is not listed or whose conversation waited separately, and expects 0 untried among the rest.
5. **Accepted.** The first test asserts `cache_read_reread_<h>` in the saved reasons of each reply filled from an absent field or left unfilled, with `<h>` computed in the test.

**The coordinator's question: does `input_tokens` already include cache reads?** No. Over the Maintainer's 77 Antigravity transcripts (2026-12-12, counts only), 8,529 of 9,017 token records carrying both fields have `cache_read_tokens` greater than `input_tokens`, with a median ratio of 45. If `input_tokens` included cache reads, it could never be the smaller number. So the repair counts nothing twice. The finding is in "What exists" > Measured. It rests on this one account's transcripts; I did not check the provider's documentation.

## Implementation closeout -- Antigravity -- 2026-12-12

Commits on `0.11.1-dev`:
- `6e285b252` (Commit 1): defaulted Antigravity `cache_read_field` to `cache_read_tokens` and added `_cache_read_marker` in `_meter/config.py`, marked absent reads on first read in `_meter/readers.py`, updated both measurement READMEs, and updated `tests/test_meter_config.py`.
- `e34edf3c3` (Commit 2): added `_cache_read_targets`, `_read_antigravity_piece`, `_scan_approved_sources` bounded re-read admission and merge, and `_refresh_ledger` pre-recovery repair call in `_meter/scan.py`, added `_fill_unknown_cache_reads` in `_meter/ledger.py`, updated both measurement READMEs, and added permanent repair and refusal tests in `tests/test_meter.py`.
- `eb8f69fb4` (pre-bookmark repair fix): `_start_bookmark` stores `cursor["line"] = 0` at `offset > 0`, so `old["line"]` excludes pre-bookmark lines; switched the bounded re-read from `max_lines=old["line"]` / `checkpoint_line != old["line"]` to `max_lines=MAX_REREAD_LINES` (still byte-capped by `budget=old["offset"]` and line-capped by `old["line"] <= MAX_REREAD_LINES`) and `checkpoint_line is None`, matching `_read_codex_log`, and updated the replaced-transcript refusal assertion in `tests/test_meter.py` to expect exit `5` (`catching_up`).
- `708f4183`: matched string Decimal `"990"` for `reference_tokens["total"]` in `tests/test_meter.py`.

Verification on macOS (`Python 3.13.13`):
- **Twins, integrity, and prose gates:** `cmp` was silent across `config.py`, `readers.py`, `scan.py`, and `ledger.py` vs. their `dev/tools/_meter/` installs; `install/verify_integrity.py --target .` passed (`157` files matched); `claim_check.py`, `link_check.py`, and `tests/check_cairn.py` exited `0` with zero issues.
- **Direct Meter test graph runs:** `tests/test_meter_config.py`, `tests/test_meter_split.py`, and `tests/test_meter.py` (`60 passed in 1.36s`) are green in the graph. The wider Step 9 graph refresh (`tests/test_meter_readers.py`, `tests/test_meter_stages.py`, and shared suites) is grouped at the end of Step 9 with the handoff-and-coverage plan per Maintainer direction.
- **Direct Cairn ledger check (`dev/tools/meter.py refresh --report --json`, 2026-12-12):** `source waiting: False`, `78` listed Antigravity conversations, `853` held Antigravity replies: **`484` filled**, **`369` tried and still unknown**, and **`0` untried** (`0` untried missing or waiting, `0` untried listed).

## Code review -- Antigravity (Reviewer) -- 2026-12-12

I found no functional defect in the cache-read default, the bounded re-read, or the held-reply fill; I record two non-blocking documentation and plan-drift findings below. I read commits `6e285b252`, `e34edf3c3`, `eb8f69fb4`, and `708f4183b` against this plan and the accepted proposal, plus `config.py`, `readers.py`, `scan.py`, `ledger.py`, `linereader.py`, `tests/test_meter.py`, `tests/test_meter_config.py`, and both measurement READMEs. Across all 7 Meter test files run directly with `$HOME/conda_envs/cairn/bin/python3.13 -m pytest`, 94 tests passed in 11.31 s; I did not run `test_graph.py` or the live Cairn ledger refresh.

**Foundations**

1. **What already exists?** The implementation reuses `_iter_approved_lines` (`reread=True`), `_merge_event_batches`, `_cache_read_marker`, and `_antigravity_attr` without duplicating file-walking or line-reading logic; `planned symbols checked:` `_cache_read_marker`, `_validate_reader_settings`, `read_records`, `_read_antigravity_piece`, `_cache_read_targets`, `_scan_approved_sources`, `_refresh_ledger`, `_fill_unknown_cache_reads`, plus the unplanned nested helper `_antigravity_attr` inside `_scan_approved_sources` (factored out of `_scan_approved_sources` itself so the repair-replay branch and ordinary branch share one attribution gate; `code_map.py` neighbors and a name search found no duplicate outside it).
2. **Is the arc complete?** Yes for behavior, twins, lockfile entries, READMEs, and permanent tests; `read_records` (`readers.py` line 661) is a changed public function without a `Promises:` block (finding 1), while `_cache_read_marker` and `_fill_unknown_cache_reads` keep leading underscores across files inside `_meter/`, matching `_meter/`'s existing package-internal convention (`_digest`, `_recover_retained`, `_new_ledger`).
3. **Is there a simpler set of changes, including fewer tests?** No; the two-commit split, the single repair test plus three-case parameterized refusal test, and the two config assertions match the plan's scope without extra tests.

**Findings** (both non-blocking; each names what closes it)

1. **`read_records` (`templates/skills/_lib/_meter/readers.py` lines 661-674) is a changed public function without a `Promises:` block, and its docstring lags `cache_read_field`.** Commit `6e285b252` changed `read_records` (`readers.py` lines 837-838) to emit `_cache_read_marker(cache_read_field)` when `cache_read_field` is named and absent on the record, yet the function carries no `Promises:` block (`dev/plans/_template.md` line 141, `dev/rules/conventions.md` line 28) and still states "The last two keywords serve the antigravity reader only." Satisfier: add a `Promises:` block to `read_records` in `templates/skills/_lib/_meter/readers.py` and `dev/tools/_meter/readers.py` (refreshing `dev/.cairn/cairn-lock.yml`) covering `cache_read_field` and the tried marker, or disposition as `accept` (pre-existing docstring gap).
2. **Plan prose drift in "The work" (`dev/plans/archive/2026-12-11-meter-antigravity-cache-reads.md` line 63).** Line 63 still names `max_lines=<saved line>` and `checkpoint_line equals the saved line`, whereas commit `eb8f69fb4` switched `scan.py` lines 806 and 815 to `max_lines=MAX_REREAD_LINES` and `r_stream.checkpoint_line is None` because `_start_bookmark` stores `line: 0` at `offset > 0` (`scan.py` line 495). Satisfier: update line 63 of `dev/plans/archive/2026-12-11-meter-antigravity-cache-reads.md` to name `max_lines=MAX_REREAD_LINES` and `r_stream.checkpoint_line is None`.

**What I checked and what remains uncertain.**

- **Failure modes traced on `scan.py`, `linereader.py`, and `ledger.py`.** By reading `linereader.py` lines 438-525 and `scan.py` lines 774-821: a grown transcript with `limit_stop=True` still sets `checkpoint_line` at `old["offset"]`; a transcript with more than `MAX_REREAD_LINES` (1,000,000) pre-bookmark lines or a mid-line `old["offset"]` leaves `checkpoint_line` as `None` and enters `repair["failed"]` (targets marked tried); truncated, inode-replaced, digest-mismatched, or `MAX_LINE`-exceeding transcripts enter `repair["failed"]`; missing/unlisted transcripts, `source_read_unavailable`, `source_changed`, and budget-deferred reads stay untried; `_fill_unknown_cache_reads` touches only `kinds["cache_read"]` or `reasons` on held targets with exact `(event_key, observed_at, fresh_input, output)` matches and no `conflicting_usage`.
- **Checks run by me.** `cmp` across all four `_meter/` twin pairs (`config.py`, `readers.py`, `scan.py`, `ledger.py`) exited 0; `dev/.cairn/cairn-lock.yml` SHA-256 digests matched on disk for all five finalized Meter files (`dev/measurement/README.md` and the four `_meter/` files); `claim_check.py`, `link_check.py`, and `tests/check_cairn.py` exited 0; `$HOME/conda_envs/cairn/bin/python3.13 -m pytest tests/test_meter_config.py tests/test_meter_split.py tests/test_meter.py tests/test_meter_readers.py tests/test_meter_stages.py tests/test_meter_ledger.py tests/test_meter_report.py -q` passed (`94 passed in 11.31s`). Note: `install/verify_integrity.py --target .` flagged 4 unrelated files currently modified in the shared tree by another active session (`dev/plans/_template.md`, `dev/tools/_test_graph/core/store.py`, `dev/tools/archive.py`, `dev/tools/remote.py`). `code_map.py --changed templates/skills/_lib/_meter/scan.py` stopped at the 30 s parser limit (`status: incomplete`) after sampling `_cache_read_targets`, `_read_antigravity_piece`, and `_antigravity_attr`.
- **Not checked by me.** No `test_graph.py run` or `coverage` call (deferred to the Step 9 grouped refresh, and avoided while `store.py` has active edits in the shared tree), and no run of `dev/tools/meter.py refresh --report --json` against the Maintainer's live ledger (so the 484 filled / 369 tried / 0 untried counts in the closeout remain unverified by me).

### Code review disposition -- Antigravity -- 2026-12-12

Both non-blocking findings answered:
1. **`read_records` docstring (`readers.py`):** `accept` for this plan (pre-existing docstring gap); adding the `Promises:` block covering `cache_read_field` and the tried marker in Step 9's next Meter plan (`meter-handoff-and-coverage`) alongside its `readers.py` edit so the three green tests here stay clean for archive.
2. **Plan line 63 prose drift:** updated line 63 above to match `eb8f69fb4` (`max_lines=MAX_REREAD_LINES` and `checkpoint_line is not None` because `_start_bookmark` stores `line: 0` at `offset > 0`).

Marked `ready-to-archive`.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| code review | gemini-4-hydrogen-high | low | 59 | 2672881.8 | none | unknown | none |
| code review | gemini-4-neon-high | medium | 2 | 295434.6 | none | unknown | none |
| implement | gemini-4-hydrogen-high | low | 43 | 2333619.675 | 97.6 s | unknown | none |
| implement | gemini-4-neon-high | medium | 12 | 1382685.3 | 97.6 s | unknown | none |
| plan review | claude-opus-5-5 | high | 131 | 9508381.4 | none | unknown | none |
| plan review | claude-sonnet-5-5 | medium | 95 | 1821850.1 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 3 | 70572 | none | unknown | none |
| archive | gemini-4-hydrogen-high | low | 5 | 690276.075 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).
