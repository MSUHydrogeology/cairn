# Plan: Code Map ranking and display escaping

**Source proposal**: dev/proposals/archive/2026-12-11-claude-code-map-ranking-and-display.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md) (shipped Python templates), [Conventions](../../rules/conventions.md)

## Build summary

Code Map's `--recommend` ranks reuse leads by rare shared words and the code's own words. Every scan mode escapes completed walk results for display.

Standard tier, as the Decision fixed it (the Maintainer, 2026-12-11: "Yes, I accept the Code Map proposal"). This one plan carries the proposal's costs.

## What exists

Read at `e10e1e66a`; nothing was run for this plan beyond the proposal's measurements.

- `dev/tools/code_map.py` and its byte-identical twin `templates/modules/team-gated/code_map.py`, installed by the lock row for `modules/team-gated/code_map.py`.
- `_recommendations` builds targets from the outline and `shared_but_private`. It counts shared words through `_lead_words`, samples targets to fit `MAX_COMPARISONS`, and calls `_neighbors` for the shape lead. Each symbol row already carries `names`, the identifier words from its body.
- `_word_lead` also serves `--planned`; it stays as it is.
- `scan_worker` passes the result through `_escape_field` (which calls `encode_display` after a 200-character cut) only under `if outline_mode:`.
- Tests: `tests/test_code_map_outline.py` (`test_outline_planned_and_recommend`, `test_outline_escapes_controls_after_cut`) and `tests/security/test_code_map.py` (line 149 asserts the JSON form `\u007f`).
- `test_outline_planned_and_recommend` puts the copy `_read_copy` in the same file as its expected lead `read_data`, and makes `twin.py` a byte-identical twin. Once the copy's own file is skipped, that lead disappears. The fixture must move the copy to another file; that is the intended behavior, not a weakened check.
- Before measurements are in the proposal's Response: at `7097786ba` under load average 13 to 14, `--outline` took 32.4 s and `--recommend` 47.7 s, and both ended `incomplete` at the parser budget.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_rarity_index` | Index each target's text words and code words, each with its rarity weight. |
| `_rarity_leads` | Rank the targets for one private function by rarity-weighted shared words, skipping its own file and its twins. |

Both are new private helpers in `code_map.py`, called only from `_recommendations`. Reuse: `_lead_words` supplies text words, the symbols' `names` supply code words, `_neighbors` supplies the shape lead unchanged, and the scan's per-file `digest` identifies twins. `_word_lead` scores a plain count over one list and has no index, so it is not extended. I ran `code_map.py --planned` on this table, on an archive of `7097786ba` with Cairn Python 3.13.13 (28.6 s, `complete`). Its leads, such as `coupling.scan` and `exact_replace.atomic_replace`, share only words like "each" and "file"; none indexes or weights words.

## The work

One commit per step, by exact replacement. Each code step refreshes the twin by copy and the lock row with `python install/scaffold.py upgrade --target . --finalize dev/tools/code_map.py`, after checking `intent.py list` for a claim on the lockfile. Doctrine surface: `docs/code-map.md` (descriptive) and `templates/modules/team-gated/architecture-review.md` (shipped module prose); none in `AGENTS.md`, `docs/methodology/` or the install table.

1. **Before.** On a `git archive` of `35abd704e`, run the current tool's `--recommend` through an uncommitted scratch copy that also writes each copy's top five word and shape leads, as the 2026-12-09 `replay_debug` patch did. Record, for the 7 replay jobs and the 12 held-out copies named in the proposal, each home's rank and its row in its folder group (`word` and `shape` counts and position). On a `git archive` of the step's commit, run `--outline` then `--recommend` back to back with `/usr/bin/time -p` and Cairn Python 3.13.13, and record the load average. The difference is the ranking's time. Save outputs to the scratchpad. No shipped file changes.
2. **Escape every mode.** In `scan_worker`, remove the `if outline_mode:` condition so the existing escape walk runs on every result. Update the line 149 assertion in `tests/security/test_code_map.py` to the encoder's visible form; keep its check that no raw control byte appears. Run `test_outline_escapes_controls_after_cut` for `--changed api.py` as well as `--outline`, reading the summary from `files[].public[]` in the older mode.
3. **Rank by rarity.** Add `_rarity_index` and `_rarity_leads` and rewrite the scoring in `_recommendations`:
   - Weight each word by `log((N + 1) / (df + 1))` over the N targets. Text words come from the name and summary through `_lead_words`, as today. Code words are the symbol's `names` as they stand (from `_tokens`: underscore and camel split, lowercase, digits dropped, the function's own name included). Non-Python targets have text words only.
   - Leave out of the index every code word found in more than 5% of targets, always. This bounds each code word's list of targets. In the probe, with code words normalised as `names`, it gave 4 of 7 and 7 of 12, and about 1.3 million index visits for 3,250 functions (0.71 million text, 0.59 million code).
   - Score a private function's text words at full weight and its code words at half weight. Reach every target through the index; no sampling.
   - Check the time between private functions. If the run reaches its start plus `COMMAND_SECONDS` less 5 seconds, stop ranking, keep the leads so far, and add a `recommend-time-limit` diagnostic naming how many private functions were ranked. The result is `incomplete` but not lost, and no new limit is added.
   - Skip targets whose path is the function's own path or has the same `digest`. `scan_worker` passes a path-to-digest map from its sources.
   - The top five by word score are the word leads. `_neighbors` runs on the top 20 word candidates for the shape leads.
   - `comparisons` counts the shape comparisons made. `sampling` describes the method in one line. The output keeps its folder groups, its `word` and `shape` counts, and its private-function count.
   In `tests/test_code_map_outline.py`, move `_read_copy` out of `api.py`, and add one public-command case with filler functions whose docstrings make "return" and "path" common. Only names and docstrings feed the text words, and "return" as a keyword never enters `names`. A plain count must pick a decoy and the weighted rank must pick the home.
4. **After and settings.** Repeat step 1 with the new tool. Then:
   - Record both timing runs' load averages. If they differ by more than a factor of two, repeat the pair once.
   - Tell the parser's diagnostics (`parser-file-time-limit`, `analysis-stopped`, `readers-unavailable`) from the ranking's own (`recommend-time-limit`) by `code`. Both runs may already end `incomplete` at the parser budget, before and after; only the ranking's own code counts against this plan.
   - Measure the shape step alone by running once with it removed. Keep it only if it adds 3 s or less.
   - Record the figures in this plan.
5. **Prose and record.** Update the replay sentences in `docs/code-map.md` (line 55) and `templates/modules/team-gated/architecture-review.md` (line 43) with the measured result. In `docs/code-map.md`, add one sentence saying that strings over 200 characters, paths included, are cut, and one describing the ranking. Add a `Fixed` line under `## Unreleased` in `CHANGELOG.md`.

## Baseline measurement -- 2026-12-12

I measured on macOS with Cairn Python 3.13.13. The unmodified tool at `ed7858d1d` completed both tip scans with exit 0 and no diagnostics. One-minute load average is recorded at the start and end of each command.

| Mode | Wall time in seconds | One-minute load before / after |
|---|---:|---|
| Outline | 27.50 | 7.27 / 6.54 |
| Recommend | 42.94 | 6.54 / 7.40 |

The two-command difference was 15.44 seconds. The old parser-budget failure did not occur on this run.

The instrumented baseline tool scanned an archive of `35abd704e` in 36.87 seconds, with exit 0 and no diagnostics. It found all 19 queries. Word leads reached 1 of 7 replay homes and 4 of 12 held-out homes. Shape leads reached 0 of 7 and 2 of 12, respectively. Three package-loader homes were absent from the target list. The copy paths below are relative to the historical `dev/tools/` directory.

| Set | Copy | Word rank | Shape rank | Home folder row (position / word / shape) | Home target |
|---|---|---:|---:|---|---|
| replay | `_graph/core/select.py:_run_git` | outside top five | outside top five | absent | present |
| replay | `_graph/core/select.py:_safe` | outside top five | outside top five | 330 / 1, 1 | present |
| replay | `_graph/core/store.py:_read_json` | outside top five | outside top five | 101 / 1, 6 | present |
| replay | `_graph/core/store.py:_writer_lock` | outside top five | outside top five | absent | present |
| replay | `_graph/core/store.py:_write_recipe` | outside top five | outside top five | 238 / 3, 0 | present |
| replay | `meter.py:_load_package` | outside top five | outside top five | absent | absent |
| replay | `test_graph.py:_bound_interpreter` | 2 | outside top five | 129 / 9, 1 | present |
| held-out | `_graph/core/store.py:_read_capped` | outside top five | outside top five | 101 / 1, 6 | present |
| held-out | `_meter/config.py:_read_limited` | 2 | outside top five | 9 / 9, 5 | present |
| held-out | `_meter/config.py:_read_account_json` | 5 | 1 | 9 / 9, 5 | present |
| held-out | `_meter/ledger.py:_write_beside_and_rename` | 1 | 2 | 198 / 2, 1 | present |
| held-out | `exact_replace.py:_atomic_replace` | outside top five | outside top five | 179 / 2, 6 | present |
| held-out | `_meter/ledger.py:_take_lock` | outside top five | outside top five | absent | present |
| held-out | `prose_diff.py:_escape` | outside top five | outside top five | 180 / 1, 7 | present |
| held-out | `_graph/core/select.py:_read_local_blob` | outside top five | outside top five | absent | present |
| held-out | `_intent/hooks.py:_resolve_hook_interpreter` | 1 | outside top five | 149 / 1, 1 | present |
| held-out | `vm.py:_configured_pytest` | outside top five | outside top five | 129 / 9, 1 | present |
| held-out | `intent.py:_load_engine` | outside top five | outside top five | absent | absent |
| held-out | `board.py:_trusted_intent_engine` | outside top five | outside top five | absent | absent |

## Implementation measurements -- 2026-12-12

At the corrected commit `8bf918455`, the new ranking found 4 of 7 replay homes and 6 of 12 held-out homes in its top five word leads. The baseline found 1 of 7 and 4 of 12. The shape leads found 1 of 7 and 3 of 12 after the change. All 19 queries were present. The replay of `35abd704e` completed in 25.84 seconds with exit 0 and no diagnostics.

On the Mac with Cairn Python 3.13.13, the outline and recommendation pair completed without diagnostics. The wall-time difference was 2.62 seconds, down from 15.44 seconds. The measured load averages stayed within a factor of two across the pairs.

| Mode | Wall time in seconds | One-minute load before / after |
|---|---:|---|
| Outline | 29.11 | 8.40 / 7.01 |
| Recommend with shape | 31.73 | 7.01 / 6.23 |
| Recommend with shape disabled in a scratch copy | 30.51 | 6.23 / 8.44 |

The shape step cost 1.22 seconds and made 89,258 comparisons. I kept it under the plan's 3-second limit. The new tip recommendation command completed within 60 seconds without a ranking or parser time-limit diagnostic. The old busy-Mac parser interruption did not occur at the measured loads. The replay paths below are relative to the historical `dev/tools/` directory.

| Set | Copy | Word rank | Shape rank | Home folder row (position / word / shape) | Home target |
|---|---|---:|---:|---|---|
| replay | `_graph/core/select.py:_run_git` | outside top five | outside top five | 469 / 1 / 0 | present |
| replay | `_graph/core/select.py:_safe` | 1 | outside top five | 214 / 2 / 2 | present |
| replay | `_graph/core/store.py:_read_json` | 1 | outside top five | 26 / 12 / 7 | present |
| replay | `_graph/core/store.py:_writer_lock` | outside top five | outside top five | absent | present |
| replay | `_graph/core/store.py:_write_recipe` | 4 | 2 | 47 / 5 / 7 | present |
| replay | `meter.py:_load_package` | outside top five | outside top five | absent | absent |
| replay | `test_graph.py:_bound_interpreter` | 1 | outside top five | 36 / 19 / 3 | present |
| held-out | `_graph/core/store.py:_read_capped` | 2 | outside top five | 26 / 12 / 7 | present |
| held-out | `_meter/config.py:_read_limited` | 1 | outside top five | 28 / 8 / 4 | present |
| held-out | `_meter/config.py:_read_account_json` | 2 | 2 | 28 / 8 / 4 | present |
| held-out | `_meter/ledger.py:_write_beside_and_rename` | 1 | 1 | 47 / 3 / 6 | present |
| held-out | `exact_replace.py:_atomic_replace` | 2 | outside top five | 20 / 11 / 19 | present |
| held-out | `_meter/ledger.py:_take_lock` | outside top five | outside top five | absent | present |
| held-out | `prose_diff.py:_escape` | outside top five | 3 | 223 / 1 / 6 | present |
| held-out | `_graph/core/select.py:_read_local_blob` | outside top five | outside top five | 469 / 1 / 0 | present |
| held-out | `_intent/hooks.py:_resolve_hook_interpreter` | 1 | outside top five | 50 / 4 / 1 | present |
| held-out | `vm.py:_configured_pytest` | outside top five | outside top five | 36 / 19 / 3 | present |
| held-out | `intent.py:_load_engine` | outside top five | outside top five | absent | absent |
| held-out | `board.py:_trusted_intent_engine` | outside top five | outside top five | absent | absent |

The display change applies the existing encoder after the filesystem walk in every scan mode. Direct CLI errors produced before a walk or by its supervisor still use the existing JSON output path.

## Named Mac verification -- 2026-12-12

I ran `tests/test_code_map_outline.py`, `tests/security/test_code_map.py`, `tests/test_reference_scripts.py` and `tests/unit/test_install_components.py` through the graph with Cairn Python 3.13.13.

The first group at `96d475a8` passed 152 cases, skipped four and failed one. In the existing small fixture, every word shared by the query and desired match had zero rarity. The implementation dropped that match. Commit `8bf918455` retains candidates that share words and score zero. It preserves the accepted formula and restores the original fixture after a temporary attempt to change its inputs. The corrected replay produced the same 19 measured rows as the first implementation.

The corrected group at `737acfc50` recorded all four files green, with 153 cases passed and four skipped in 108.01 seconds. The two intervening commits touched the board and unrelated proposal prose. The implementation and test files matched the corrected commit.

The shipped tool and Cairn's copy match byte for byte. Installer integrity verified 160 files. The final graph coverage comparison from `ed7858d1d` to `8bf918455` exited 0. Claim, link, snippet and prose checks passed. The separate neutrality check reported eight findings outside the files changed by this plan.

## Scope check

The same as the proposal. `--planned`, the CLI options, the limits, the reader boundary and the private-functions-never-listed rule do not change. The parser budget that already ends tip runs `incomplete` is outside this plan. It is recorded at closeout as a `Remaining:` line unless the board has a row for it by then.

**Stop rules from the proposal.**
- Fewer than 4 of 7 replay jobs with the home in the word lead's top five.
- A held-out count below the step 1 count.
- A `recommend-time-limit` diagnostic on the Cairn tip, or a ranking time that pushes `--recommend` past 60 s.
Any of these stops the plan and goes to the Maintainer. The proposal's "ends `incomplete`" signal is narrowed to the ranking's own diagnostic, because the tip already ends `incomplete` at the parser budget (proposal Response, R2).

## Shown working

- Steps 1 and 4: the replay figures for both sets, each home's folder row, and the before and after timings with commit, interpreter and load average.
- `tests/test_code_map_outline.py`: the new rarity case, the moved `_read_copy` fixture and the escape case for both modes.
- `tests/security/test_code_map.py`: the changed escape assertion. The other cases run unchanged.
- Run four files through the test graph on the Mac: `python dev/tools/test_graph.py run --files tests/test_code_map_outline.py tests/security/test_code_map.py tests/test_reference_scripts.py tests/unit/test_install_components.py`. Both check the installed twin byte for byte. The reference-script check also verifies the lock row. The twins must match (`cmp`).
- Prose gates: `python tests/check_cairn.py`, `python dev/tools/link_check.py` and `python dev/tools/claim_check.py` on the changed Markdown.

Not run by this plan's author: anything; Windows and Linux are not run. The change is not host-specific: it adds no file access, and the escape walk already runs on Windows in the outline modes.

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-11

I read the plan at `bbcbfb9f4` against `dev/tools/code_map.py` (the twin matches by `cmp`), the proposal's measurements and `encode_display`. I ran `--changed api.py` on a scratch tree. I did not run `--recommend` or any test.

**Checked and holds.** `files[].public[]` exists in `--changed` output. `_outline_entries` already keeps one file per digest, so skipping same-digest targets is needed for a private function in the dropped twin. Existing helpers match the plan, and I found no IDF code elsewhere in `dev/tools`, `install` or `templates`.

**Findings**

1. **The new scoring loop has no work cap.** The old loop is bounded by `quota` under `MAX_COMPARISONS`; "reach every target through the index; no sampling" is not. Cost is private functions times posting-list length, and the words that cost most (in half the targets) carry almost no weight. The proposal's probe measured 6.2M index visits at 4.7 s, or 0.54M with the 5% drop, on one tree. A larger tree could hit the 60 s command kill (`COMMAND_SECONDS`), which loses the whole result, not only the leads. The plan applies the 5% drop only if the tip runs slow. Closes it: make the drop unconditional (text and code words), or count index visits against `MAX_COMPARISONS` and add a diagnostic when it is reached. Say which in step 3.
2. **Word extraction is underspecified.** `names` come from `_tokens` (underscore and camel split, digits dropped, no stopword list); text words come from `_lead_words` (stopwords removed, digits kept). The probe's body words were not shown to equal `names`. Step 3 should say which normalisation code words get (for example, drop `_lead_words` stopwords and `self`), so step 4 measures what ships. The stop rules catch a bad gap, but only after the work.
3. **Stop rules differ from the proposal.** The proposal stops on "`--recommend` ends `incomplete`". The plan stops on a "ranking diagnostic of its own", because the baseline already ends `incomplete` at the parser budget. Say how step 4 tells the two apart (diagnostic `code`), and record that the plan relies on a run that is `incomplete` before and after.
4. **The decoy test names "return".** `return` is a keyword and never enters `names`; only docstring summaries and function names reach the score. State that the filler functions use docstring words, or the case will not make the word common.
5. **Timing noise.** The 15 s trigger in step 4 compares two runs at load 13 to 14. Record both runs' load average and repeat once if they differ by more than a factor of two.

**Foundations**

> 1. **What already exists?** Reuse is weighed correctly; `_word_lead` is rightly left alone.
> 2. **Is the arc complete?** Twin, lock row, both prose surfaces and the changelog are named. Add `tests/test_reference_scripts.py` and `tests/test_scaffold.py` to the run, since they compare the twin and lock row byte for byte.
> 3. **Simpler set?** No. The conditional second pass in step 4 is already the lean path.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-11

All five findings and the added test files are taken, and the plan is revised in place. Status: ready to implement.

1. **Work cap.** Step 3 now always leaves out code words found in more than 5% of targets. I re-ran the probe on the `35abd704e` archive with code words built as `names` builds them. It made about 1.3 million index visits for 3,250 functions (0.71 million text, 0.59 million code) and reached 4 of 7 and 7 of 12. That is still over 1,000,000, so counting visits against `MAX_COMPARISONS` would trip on Cairn itself. Instead, the ranking stops 5 seconds before the existing command limit. It keeps the leads it has and reports `recommend-time-limit` with the number of functions ranked. The result is then `incomplete` but not lost. `comparisons` keeps counting shape comparisons only.
2. **Word normalisation.** Code words are `names` unchanged, as in the re-run under item 1. The 5% rule removes the most common words, such as `self`.
3. **Stop rules.** Step 4 separates the parser's diagnostic codes from `recommend-time-limit`. The Scope check records the narrowing of the proposal's signal and the reason: the tip run is `incomplete` before and after.
4. **Decoy test.** The filler functions make "return" and "path" common through their docstrings.
5. **Timing noise.** Step 4 records both load averages and repeats the pair once if they differ by more than a factor of two.

> **Foundation 2.** `tests/test_reference_scripts.py` and `tests/test_scaffold.py` join the graph run. Both compare the installed Code Map twin byte for byte.

## Code review -- GPT-6.1 Terra (Reviewer) -- 2026-12-12

**No remaining findings.** I reviewed the committed implementation from `ed7858d1d` through `8bf918455` and the measurement and verification record at `e203bd95`. The first ranking discarded a shared-word match when every shared word had zero rarity. The existing small public-command fixture failed. The correction retains those matches without changing their weights; the implementer reports that the fixture and the named four-file group then passed.

**Planned symbols checked:** `_rarity_index` indexes target text and code words with the specified weights; `_rarity_leads` scores those postings and excludes the same file and byte-identical twins. I read their callers, the unchanged `_word_lead` and `_neighbors`, and the modified tests. A search for rarity indexing and logarithmic weights under `dev/tools`, `install` and `templates` found the two Code Map copies, including the new index as a known positive. The copies at `8bf918455` have the same SHA-256 digest as the lock row.

The accepted display change applies the existing encoder to completed walk results in every scan mode. Early CLI errors and supervisor failures bypass that walk and retain the earlier JSON-only output path. For example, an invalid `--changed` path containing a directional control is not display-encoded after JSON decoding. This is a pre-existing boundary outside the accepted removal of the `outline_mode` condition; the plan records it. The security test retains its no-execution and no-raw-control assertions, and the changed assertion checks the encoder's visible form.

The implementer reports 4 of 7 replay and 6 of 12 held-out word matches, versus 1 of 7 and 4 of 12 before. On the Mac, Cairn Python 3.13.13 completed `--recommend` in 31.73 seconds; disabling shape took 30.51 seconds. The four named graph files passed 153 cases with four skips. Installer integrity checked 160 files, coverage exited 0, and the prose checks passed; neutrality reported eight findings outside the changed files. I ran no tests or timing probes, and did not check Linux or Windows. These measurements do not establish ranking quality on other projects or timing at other loads.

**Foundations**

1. **What already exists?** The change reuses the existing text tokenizer, shape comparison and display encoder. The input walk and reader boundary are unchanged.
2. **Is the arc complete?** The recorded replay, timings, installed-copy checks and documentation cover the plan. The early-error display boundary remains as stated above.
3. **Is there a simpler set of changes?** The two private helpers isolate the posting index and one-query scoring. The measured shape step remains within the plan's three-second limit.

## Implementation closeout -- Codex (Implementation) -- 2026-12-12

The independent review found no remaining issue in the accepted changes. The corrected replay met both ranking thresholds, and the graph saved all four named Mac test files green. The installer check verified the shipped copy and lock row. The user guide and changelog record the measured ranking and the display bounds on processed scan results.

Remaining: The prior busy-Mac parser-budget interruption did not recur in the measured comparisons. The separate parser report stays on the board. Home: [Step 14 parser-budget row](../../PLANNING.md#v0111).

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 2 | 203688.2 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 6 | 571107.2 | none | unknown | none |
| verification | gpt-6.2-sol | high | 2 | 191016.6 | none | unknown | none |
| 4 | gpt-6.2-sol | high | 35 | 4797122.2 | 126.4 s | unknown | 4 |
| 3 | gpt-6.2-sol | high | 18 | 1620020 | none | unknown | none |
| 5 | gpt-6.2-sol | high | 14 | 1257685.2 | 132.3 s | unknown | 4 |
| 2 | gpt-6.2-sol | high | 5 | 448498.4 | none | unknown | none |
| 1 | gpt-6.2-sol | high | 18 | 1519909.6 | none | unknown | none |
| archive | gpt-6.2-sol | high | 2 | 186073.2 | none | unknown | none |
| 1 | gpt-6.1-terra | medium | 70 | 329780.2 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 11 | 830128.6 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 2 | 42067.2 | none | unknown | none |
| plan | claude-sonnet-5-5 | medium | 10 | 257035.7 | none | unknown | none |
| plan | claude-opus-5-5 | high | 1 | 78020.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-code-map-ranking-and-display.md&#58; proposal review | claude-sonnet-5-5 | medium | 16 | 294221 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-code-map-ranking-and-display.md&#58; proposal review | claude-opus-5-5 | high | 9 | 609393.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-code-map-ranking-and-display.md&#58; review | claude-sonnet-5-5 | medium | 1 | 21397 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-code-map-ranking-and-display.md&#58; draft | claude-sonnet-5-5 | medium | 14 | 334174.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-code-map-ranking-and-display.md&#58; draft | claude-opus-5-5 | high | 3 | 209579.4 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).
