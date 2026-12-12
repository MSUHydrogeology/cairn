# Code Map: rank reuse leads by rare words, and escape every mode's output

**Author**: Claude Opus 5.5 (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md) (shipped Python templates), [Conventions](../rules/conventions.md)

## Decision summary

Two repairs to Code Map, the architecture module's `code_map.py`, for the two v0.11.1 rows at board step 13.

1. **Ranking.** `--recommend` would weight shared words by rarity, add the words a function's code uses, skip leads in the function's own file, and compare shapes only on the top 20 word candidates. In a scratch probe, not the tool, the known helper reached the top five for **5 of 7** replay jobs (v0.11: 1 of 7) and **8 of 12** held-out copies (v0.11 word count: 4 of 12).
2. **Display.** The existing display escape would run on every mode's output, not only the outline modes.

Standard tier with one plan: the code is a shipped Python template, and the ranking needs a timed whole-tree run before its settings are fixed.

Proposed paths: `dev/plans/2026-12-11-code-map-ranking-and-display.md`.

## Context

**Ranking.** On an archive of `35abd704e`, `--recommend` put the known home in a top-five lead for 1 of the 7 jobs of the [shared-helpers proposal](archive/2026-12-08-claude-one-set-of-shared-helpers.md) ([replay record](../plans/archive/2026-12-09-architecture-outline-and-comparison.md#maintainer-decision-on-the-replay--2026-12-09)). The Maintainer kept the feature on 2026-12-10: "I also don't want to throw it away."

`_recommendations` compares each private function with the targets: public outline entries and private names another file uses. The **word lead** counts the words the function's name and docstring share with a target's name and summary line, every word equal. The **shape lead** compares syntax-node counts on a sample sized to 1,000,000 comparisons.

Common words decide the count. In my probe, the graph's `select._safe` (escape text for a terminal) got five leads from its own file, each sharing only "path", "return" and "that". "return" is in 171 of 875 target lines. The home, `encode_display`, ranked 186th.

**Display.** Security Review residual R3 of the Code Map plan ([Shown working](../plans/archive/2026-12-09-architecture-outline-and-comparison.md#shown-working)): `scan_worker` escapes the result only under `if outline_mode:`. The plain map, `--changed` and `--release` emit docstring summaries as ASCII JSON alone, which a decoding reader turns back into bidirectional controls and invisible tag characters.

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
