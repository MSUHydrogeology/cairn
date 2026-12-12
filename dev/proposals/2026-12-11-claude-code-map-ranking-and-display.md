# Code Map: rank reuse leads by rare words, and escape every mode's output

**Author**: Claude Opus 5.5 (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md) (shipped Python templates), [Conventions](../rules/conventions.md)

## Decision summary

Two repairs to Code Map, the architecture module's `code_map.py`, for the two v0.11.1 rows at board step 13.

1. **Ranking.** `--recommend` would weight each shared word by how rare it is, add the words a function's code uses, and skip leads in the function's own file. The shape lead would then compare only the top 20 word candidates. In my probe on the replay revision, the known helper reached the top five for **5 of 7** replay jobs. The v0.11 result is 1 of 7. On 12 further copies not used for tuning, it reached **8 of 12**; the v0.11 word lead, run without sampling, reached 4 of 12. These figures come from a scratch copy of the ranking, not from the tool.
2. **Display.** The existing display escape would run on every mode's output. Today it runs only for `--outline`, `--planned` and `--recommend`.

I propose the standard tier with one plan, because the code is a shipped Python template and the ranking needs a timed run on the whole tree before its limits are fixed.

Proposed paths: `dev/plans/2026-12-11-code-map-ranking-and-display.md`.

## Context

**Ranking.** The v0.11 replay asked whether `--recommend`, run on an archive of `35abd704e`, puts the known shared helper in a top-five lead for seven copied helpers. Those are the seven jobs of the [shared-helpers proposal](archive/2026-12-08-claude-one-set-of-shared-helpers.md). It did so for 1 of 7, only the interpreter job ([replay record](../plans/archive/2026-12-09-architecture-outline-and-comparison.md#maintainer-decision-on-the-replay--2026-12-09)). On 2026-12-10 the Maintainer kept the feature and wrote: "I'd VERY much rather have the documentation say it doesn't work very well yet and have it as an improvement item on v0.12. I also don't want to throw it away." On 2026-12-11 the row moved to v0.11.1 as a repair of an existing capability.

Today `_recommendations` ranks each private function against the targets in two ways. A target is a public outline entry or a private name another file uses. The **word lead** counts the words that the function's name and docstring share with the target's name and summary line. Every word counts the same. The **shape lead** compares counts of syntax-node types, plus identifier words, on a sample of targets chosen to fit 1,000,000 comparisons.

Common words decide the count. The saved replay leads are in `replay_debug` in `/private/tmp/cairn-bounded-repair.Lay6Gz/replay.json`; the word counts below are from my probe (see the evidence section). The graph's `select._safe` escapes text for a terminal. Its docstring words include "terminal" and "show", but its top five plain-count leads were five functions in its own file. Each shared only "path", "return" and "that". On that archive, "return" appears in 171 of 875 target lines. The home, `encode_display`, ranked 186th. For `store._read_json`, the top leads shared "it", "its", "none" and "return"; the home, `contained._read_regular_bytes`, ranked 10th.

**Display.** The Code Map plan left one Security Review residual, R3: the older modes' `summary` field is not escaped ([Shown working](../plans/archive/2026-12-09-architecture-outline-and-comparison.md#shown-working)). In `scan_worker` in `dev/tools/code_map.py`, the result passes through `_escape_field` only under `if outline_mode:`. The plain map, `--changed` and `--release` emit docstring summaries of up to 240 characters as ASCII JSON alone. A reader that decodes that JSON gets bidirectional controls and invisible tag characters back. The plan gave exactly this reason for escaping the new modes.

## Proposal

### 1. Ranking in `--recommend`

Change `_recommendations` in `code_map.py` and its template twin `templates/modules/team-gated/code_map.py`:

- **Weight words by rarity.** Score a shared word by its inverse document frequency (IDF), `log((N + 1) / (df + 1))`. Here N is the number of targets and df is the number of target lines that contain the word. On the replay archive, "git" appears in few target lines and counts for much more than "file" or "path".
- **Add the code's own words at half weight.** Each symbol already carries `names`, the identifier words from its body. A copy and its home tend to call the same primitives. For example, the graph's `store._read_json` and its home both call `fstat`, and `store._write_recipe` and its home both call `os.replace`. These words are added at half the weight of docstring words. Targets found by a non-Python reader have no body words and are scored on their text alone.
- **Skip the copy's own file.** A target in the same file, or in a byte-identical twin of it, is not a reuse lead for that function.
- **Score every target, then compare shapes on the best 20.** An index from each word to its targets lets the word score reach every target without sampling. The shape lead then runs on the top 20 word candidates. For the replay's 4,082 private functions, that is about 82,000 shape comparisons, within the existing 1,000,000 limit.

The output keeps its form. Leads stay grouped by folder with their `word` and `shape` counts. Private functions are still counted and never listed. The `sampling` text names the new method. `--planned` keeps today's plain count: in the same probe, weighting the seven blind planned-symbol rows lowered it from 3 of 7 to 2 of 7.

The plan fixes two settings from a timed run on the Cairn tip: the body-word weight and whether body words found in more than 5% of targets are dropped. The command must stay within its 60-second limit and finish `complete`.

### 2. Escape every mode

Remove the `if outline_mode:` condition, so the existing escape walk runs on every result. No new code is needed. Three effects follow:

- Summaries in the older modes are cut at 200 characters, not 240, and then escaped.
- Any string over 200 characters, such as a deep root path, is cut, as the outline modes already do. The longest fixed text the tool writes into a result, a diagnostic remedy, is 172 characters.
- One existing check, `test_real_cli_does_not_execute_inspected_python_and_escapes_controls` in `tests/security/test_code_map.py`, expects the JSON form `\u007f`. It would expect the encoder's visible form instead. It still refuses a raw control byte in the output. The guard keeps its strength; only the expected form changes.

### Shared work

Update the replay sentence in `docs/code-map.md` and in `templates/modules/team-gated/architecture-review.md` with the measured result. Refresh the Code Map lock row and add a changelog line. No CLI option, limit, input path or reader boundary changes.

## Rationale

The replay's misses came from common words outweighing rare ones, and from leads in the copy's own file. In the probe, rarity weighting alone moved the replay from 1 to 2 of 7. The code's own words carried most of the gain, to 4 of 7, because they reach copies whose docstrings describe the job in other words. Keeping the own-file leads would cost one of those four. The release-cut sweep reads one lead per folder, so that reading repays only if the leads are good.

## Alternatives considered

- **Do nothing.** The documentation already says the ranking misses. But every release-cut sweep reads these leads, so each miss repeats.
- **Tune the shape lead.** In the replay, the shape lead found 0 of 7. In my probe, comparing shapes inside the top 20 word candidates added one job, Git.
- **Make private functions targets.** This would reach the package-loader job, whose home was private and used by no other file. It conflicts with the 2026-12-09 reading that private functions are never listed. Since then, `repo_root.load_package` has become the public home, so the case has moved on.
- **A language model or an embedding index.** Code Map uses only the standard library and runs offline. This would add a dependency and a vendor.

## Documentation / doctrine surface

Descriptive layer: `docs/code-map.md`. Shipped module prose: `templates/modules/team-gated/architecture-review.md`. Deliberation: this proposal and its plan. No change to `AGENTS.md`, `docs/methodology/` or the install table.

## Evidence / verification plan

**What I measured.** I wrote a scratch probe, `/private/tmp/claude-501/s/527265470736/scratchpad/rank_probe.py`. The scratch folder can be cleared. It parses a `git archive` of `35abd704e` with `ast` and builds the targets the way `_outline_entries` does. It then ranks each copy against them. I ran it on macOS with Python 3.12.9 (miniforge), not Cairn's 3.13.13. The probe reads top-level functions only, 3,250 private ones. The tool also reads methods and nested functions, 4,082 in the replay. The probe's plain count gives 1 of 7, the same as the tool's replay.

| Ranking (copy's own file skipped unless noted) | 7 replay jobs | 12 held-out copies |
|---|---:|---:|
| v0.11 word count, no sampling, own file kept | 1 | 4 |
| IDF on docstring words | 2 | 4 |
| IDF plus body words at half weight | 4 | 8 |
| Same, body words in over 5% of targets dropped | 4 | 7 |
| IDF plus half body, then shapes on the top 20 | 5 | 8 |

The held-out copies are the other copies in the shared-helpers proposal's tables: three reads, two writes, the Meter lock, `prose_diff._escape`, one Git read, two interpreter choosers and two package loaders. Two of them, the package loaders, cannot be reached, because their home is not a target. **Uncertainty:** I chose the method while looking at the seven jobs, so 5 of 7 may overstate it. The held-out set is the check on that, but it comes from the same source list. I have no measure of how the method does on other projects.

**Cost.** The word index visited 6.2 million entries for 3,250 functions, in 4.7 seconds. Dropping body words found in over 5% of targets cut that to 0.54 million. I did not time the tool. The `--recommend` run on `fa435ab67` took 46 seconds, 27 of them parsing. I expect the new ranking to take less time than today's 998,580 shape comparisons, but I have not measured it.

**Shown working (for the plan).**

- Before and after on the replay. Run the v0.11 tool and the new tool on the `35abd704e` archive, with an uncommitted harness that records each copy's top five, as the 2026-12-09 replay did. Report both sets.
- On the Cairn tip, time `--recommend` and record the lead count per folder.
- In `tests/test_code_map_outline.py`, add one public-command case where a plain count would pick a decoy and the weighted rank picks the home.
- Run the existing escape case for `--changed` as well as `--outline`, with a bidirectional control and a tag character.
- Run the two Code Map test files through the graph.

## Signals the change is wrong

- Fewer than 4 of 7 replay jobs reach the top five. That is the threshold from the 2026-12-09 proposal. The plan then stops and goes to the Maintainer.
- The held-out count falls below the v0.11 tool's own count.
- `--recommend` on the Cairn tip exceeds 60 seconds or ends `incomplete`.
- A reader of the older modes' JSON breaks on the escaped form. I found no tool in this repository that parses that output.
