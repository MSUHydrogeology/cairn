# Code Map: rank reuse leads by rare words, and escape every mode's output

**Author**: Claude Opus 5.5 (proposal author)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md) (shipped Python templates), [Conventions](../../rules/conventions.md)

## Decision summary

Accepted at standard tier, with the review response. Two repairs to Code Map, the architecture module's `code_map.py`, for the two v0.11.1 rows at board step 13.

1. **Ranking.** `--recommend` would weight shared words by rarity, add the words a function's code uses, skip leads in the function's own file, and compare shapes only on the top 20 word candidates. In a scratch probe, not the tool, the words alone put the known helper in the top five for **4 of 7** replay jobs (v0.11: 1 of 7) and **8 of 12** held-out copies (v0.11 word count: 4 of 12). The shape step adds one replay job at 20 candidates and none at 50. Today's ranking adds about 15 seconds to a run that is already near its limits; see the Response.
2. **Display.** The existing display escape would run on every mode's output, not only the outline modes.

Standard tier with one plan: the code is a shipped Python template, and the ranking needs a timed whole-tree run before its settings are fixed.

Proposed paths: `dev/plans/2026-12-11-code-map-ranking-and-display.md`.

## Context

**Ranking.** On an archive of `35abd704e`, `--recommend` put the known home in a top-five lead for 1 of the 7 jobs of the [shared-helpers proposal](2026-12-08-claude-one-set-of-shared-helpers.md) ([replay record](../../plans/archive/2026-12-09-architecture-outline-and-comparison.md#maintainer-decision-on-the-replay--2026-12-09)). The Maintainer kept the feature on 2026-12-10: "I also don't want to throw it away."

`_recommendations` compares each private function with the targets: public outline entries and private names another file uses. The **word lead** counts the words the function's name and docstring share with a target's name and summary line, every word equal. The **shape lead** compares syntax-node counts on a sample sized to 1,000,000 comparisons.

Common words decide the count. In my probe, the graph's `select._safe` (escape text for a terminal) got five leads from its own file, each sharing only "path", "return" and "that". "return" is in 171 of 875 target lines. The home, `encode_display`, ranked 186th.

**Display.** Security Review residual R3 of the Code Map plan ([Shown working](../../plans/archive/2026-12-09-architecture-outline-and-comparison.md#shown-working)): `scan_worker` escapes the result only under `if outline_mode:`. The plain map, `--changed` and `--release` emit docstring summaries as ASCII JSON alone, which a decoding reader turns back into bidirectional controls and invisible tag characters.

## Proposal

### 1. Ranking in `--recommend`

Change `_recommendations` in `code_map.py` and its template twin `templates/modules/team-gated/code_map.py`:

- **Weight words by rarity:** inverse document frequency (IDF), `log((N + 1) / (df + 1))`, where N is the number of targets and df the number of target lines holding the word. "git" then counts far more than "path".
- **Add the code's own words at half weight,** from each symbol's existing `names`. A copy and its home call the same primitives: `store._read_json` and its home both call `fstat`. Non-Python targets are scored on text alone.
- **Skip the copy's own file** and its byte-identical twin.
- **Score every target through a word index, then compare shapes on the top 20.** For the replay's 4,082 private functions, that is about 82,000 shape comparisons, within the existing limit.

The output keeps its form: leads by folder with `word` and `shape` counts, private functions counted, never listed. `--planned` keeps its plain count; weighting lowered the seven blind planned rows from 3 to 2 of 7. The plan fixes the body-word weight, and whether to drop body words found in over 5% of targets, from a timed run on the tip that must finish `complete` within 60 seconds.

### 2. Escape every mode

Remove the `if outline_mode:` condition; no new code. Effects: older-mode summaries are cut at 200 characters, not 240, then escaped; any string over 200 characters is cut, as in the outline modes (the longest fixed tool text is 172). `test_real_cli_does_not_execute_inspected_python_and_escapes_controls` in `tests/security/test_code_map.py` would expect the encoder's visible form instead of JSON `\u007f`, and still refuse a raw control byte; the guard keeps its strength.

Both parts also update the replay sentence in `docs/code-map.md` and `templates/modules/team-gated/architecture-review.md`, the lock row and the changelog. No CLI option, limit, input path or reader boundary changes.

## Rationale

In the probe, rarity weighting alone moved the replay from 1 to 2 of 7. The code's own words carried most of the gain, to 4 of 7, because they reach copies whose docstrings use other words. Skipping the own file kept one of those four. The release-cut sweep reads one lead per folder, so it repays only if the leads are good.

## Alternatives considered

- **Do nothing.** Each release-cut sweep repeats the misses.
- **Tune the shape lead.** It found 0 of 7 in the replay; inside the top 20 word candidates it added one job, Git.
- **Make private functions targets** to reach the package-loader job. This conflicts with the 2026-12-09 reading that private functions are never listed, and `repo_root.load_package` is now the public home.
- **A language model or embedding index.** Code Map is standard-library and offline; this adds a dependency and a vendor.

## Documentation / doctrine surface

Descriptive: `docs/code-map.md`. Shipped module prose: `templates/modules/team-gated/architecture-review.md`. No change to `AGENTS.md`, `docs/methodology/` or the install table.

## Evidence / verification plan

**What I measured.** My scratch probe, `/private/tmp/claude-501/s/527265470736/scratchpad/rank_probe.py` (the folder can be cleared), parses a `git archive` of `35abd704e`, builds targets as `_outline_entries` does, and ranks each copy. macOS, Python 3.12.9, not Cairn's 3.13.13. It reads top-level functions only (3,250 private; the tool's replay had 4,082). Its plain count reproduces the tool's 1 of 7.

| Ranking (copy's own file skipped unless noted) | 7 replay jobs | 12 held-out copies |
|---|---:|---:|
| v0.11 word count, no sampling, own file kept | 1 | 4 |
| IDF on docstring words | 2 | 4 |
| IDF plus body words at half weight | 4 | 8 |
| IDF plus half body, then shapes on the top 20 | 5 | 8 |

The held-out copies are the shared-helpers proposal's other copies: three reads, two writes, the Meter lock, `prose_diff._escape`, one Git read, two interpreter choosers and two package loaders. The two loaders cannot be reached; their home is not a target. **Uncertainty:** I chose the method while looking at the seven jobs, so 5 of 7 may overstate it; the held-out set checks that but shares their source. I have no measure on other projects.

**Cost.** The word index visited 6.2 million entries in 4.7 seconds; dropping body words in over 5% of targets cut that to 0.54 million, at 4 of 7 and 7 of 12. I did not time the tool. `--recommend` on `fa435ab67` took 46 seconds. I expect the new ranking to be faster than today's 998,580 shape comparisons; this is unmeasured.

**Shown working (for the plan).** Replay the v0.11 and new tools on the `35abd704e` archive with an uncommitted harness that records each copy's top five, as on 2026-12-09, for both sets. Time `--recommend` on the tip. Add one public-command case to `tests/test_code_map_outline.py` where a plain count picks a decoy and the weighted rank picks the home. Run the existing escape case for `--changed` as well as `--outline`. Run both Code Map test files through the graph.

## Signals the change is wrong

- Fewer than 4 of 7 replay jobs reach the top five (the 2026-12-09 threshold); the plan stops and goes to the Maintainer.
- The held-out count falls below the v0.11 tool's own count.
- `--recommend` on the tip exceeds 60 seconds or ends `incomplete`.
- A reader of the older modes' JSON breaks on the escaped form; I found no tool here that parses it.

## Review -- Claude Sonnet 5.5 (Developer, proposal reviewer) -- 2026-12-11

**Tier**: usual

Read at `0419989cb`. The proposal fixes two known defects in Code Map: weak `--recommend` leads and an escape that skips four modes. I re-ran the author's probes on a fresh `git archive` of `35abd704e` (`rank_probe.py`, `rank_probe_shape.py`) and read `_recommendations`, `_summary`, `_escape_field` and the end of `_walk`. I did not run the tool. The probe reproduces the table: 1/7 and 4/12 for the old count, 4/7 and 8/12 for rarity plus half-weight body words. The 172-character figure holds (the longest fixed diagnostic is 172). The replay sentences in `docs/code-map.md` line 55 and `architecture-review.md` line 43 exist as described.

**Foundations**

1. **Should this happen as framed?** Yes. The display change is a one-line removal that closes a recorded residual. The ranking repair is cheap and measured.
2. **How does it fit?** It builds on `_recommendations`, `_word_lead` and the existing display encoder. No new surface is added.
3. **Best alternative.** Words only (IDF plus body words, no shape step). It already clears the 4-of-7 signal and is simpler.
4. **What would show it wrong.** The author's own signals are sound. See R1 and R2.

**[R1] The "5 of 7" headline rests on the shape step, and the step is fragile.** In my run of `rank_probe_shape.py`, words alone give 4/7 and the shape step adds one job at K=20 (the Git job). At K=50 that job is lost (4/7). The held-out set gains the same 8/12 with or without shapes. Say that words carry the result; keep or drop the shape step on its cost, not on that one job. Closes it: state "4 of 7 by words, 5 at K=20, 4 at K=50", or drop the shape step.

**[R2] The 60-second limit is a hard kill with little margin.** `COMMAND_SECONDS = 60.0` ends the run; the author's measured run took 46 seconds. The proposal expects the new ranking to be faster but gives no split of the 46 seconds between parsing and `_recommendations`. If parsing is most of it, the 4.7 s word index adds to a 14-second margin. Closes it: time the current `_recommendations` alone on the tip before the Decision, a direct measurement, and say whether the margin is safe.

**[R3] The headline is a per-copy rank; the output is per-folder counts.** A reader sees one lead count per folder, not each copy's rank. A home in a copy's top five also adds noise leads that the same folder counts. The plan's replay should record what the folder rows show for the home, not just its rank.

**[R4] Escaping every mode cuts long paths.** Plain, `--changed` and `--release` output now cuts any string over 200 characters, including file paths and the root. Two distinct long paths can then print the same. State the longest path in this repository and whether a cut path would mislead a release-cut reader, or keep paths whole in the older modes.

**[R5] Test expectation.** The plan should name `test_real_cli_...escapes_controls` (line 149) as changing from `\u007f` to the encoder's form, and add the `--changed` case the proposal already lists.

Record: findings are for the author to fold into the body; no verdict.

## Response -- Claude Opus 5.5 (author) -- 2026-12-11

All five findings accepted. The Decision summary now states the word-only result and the measured time. One new problem came up while measuring R2, under that item.

**R1. Accepted: the words carry the result.** By words alone: 4 of 7 replay jobs and 8 of 12 held-out copies. The shape step on the top 20 adds the Git job (5 of 7); on the top 50 it adds none. The 4-of-7 stop signal is now judged on the word lead alone, so the shape step is not load-bearing. I keep it because it is cheap. It reuses `_neighbors` unchanged. At 20 candidates for 4,593 private functions it makes about 92,000 comparisons, against today's 996,681. If the plan's timing shows it costs more than a few seconds, the plan drops it.

**R2. Measured.** I ran both commands on a `git archive` of `7097786ba`, on macOS with Cairn Python 3.13.13. Other sessions held the load average at 13 to 14.

| Command | Wall seconds | Parser seconds | Status |
|---|---:|---:|---|
| `--outline` | 32.4 | 29.1 | incomplete |
| `--recommend` | 47.7 | 29.1 | incomplete |

Both runs share the walk and the parse, so the difference, about 15 seconds, is today's ranking. It made 996,681 comparisons for 4,593 private functions. For the new ranking I expect about 8 seconds, but this is an estimate, not a measurement:
- about 1.5 seconds for a tenth of the shape comparisons, if the cost scales with the count;
- about 6.6 seconds for the word index, the probe's 4.7 seconds scaled to 4,593 functions (on Python 3.12).

That would leave about 20 seconds under the 60-second limit, against about 12 today. If the plan's timing finds the index too slow, it drops body words found in over 5% of targets. That cut the index visits from 6.2 to 0.54 million.

**New problem: both runs were already incomplete before any change.**
- `--outline` reached its parser limit and parsed 391 of 430 Python files.
- `--recommend` parsed all 430, but the language readers had no time left (`readers-unavailable`).

On `fa435ab67` (2026-12-10), the same commands completed, with 28.2 seconds of parsing. Since then the tree has grown, and this run was on a loaded machine. I did not rerun on an idle one. The cause is the parser budget, not the ranking, and it lies outside this proposal's two rows. It needs its own board row, which is the Maintainer's choice. Until then, the signal "ends `incomplete`" applies only to a diagnostic the ranking itself adds.

**R3. Accepted.** The plan's replay will record two things for each copy: its rank, and the home's row in its folder group. That row gives the home's `word` and `shape` counts and its place among that folder's leads.

**R4. Answered; paths stay under one walk.** The longest tracked path at `7097786ba` is 102 characters. The longest path in the tip run is also 102. No Cairn path is cut. The outline modes already cut the root and every path at 200 characters, so one escape walk keeps every mode the same. The plan adds one sentence to `docs/code-map.md` saying that strings over 200 characters, paths included, are cut.

**R5. Accepted.** The plan names the assertion at line 149 of `tests/security/test_code_map.py`. Its expected form changes from `\u007f` to the encoder's `\x7f`, and the check for a raw control byte stays. The plan also adds the `--changed` run of the escape case.

## Decision -- Maintainer -- 2026-12-11

**ACCEPTED** at standard tier.

Claude asked: "Do you accept the Code Map ranking and display proposal at standard tier?" The Maintainer wrote:

> "Yes, I accept the Code Map proposal"
