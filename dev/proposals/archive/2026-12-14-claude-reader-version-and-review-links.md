# Notice shared reader changes by their bytes, and let Architecture reviews follow every link

**Author**: Claude (Strategy, claude-opus-5-5), from Codex's architecture review
**Status**: accepted
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: proposal usual dd7491eaf (Claude (independent Proposal Reviewer, claude-opus-5-5), 2026-12-14)
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

Make both tools rebuild their saved reader facts whenever the shared readers' code changes, and give Code Map an option with no link ceiling for explicit Architecture reviews.

Both come from Codex's architecture review of 2026-12-14. The first stops the graph from reusing stale facts after a reader fix, without anyone having to remember to raise a number. The second replaces Codex's suggestion to keep the limit and report where it stopped: at the Maintainer's direction, an explicit review follows every link instead. Routine runs keep the ceiling.

## Context

Codex's architecture review is committed as `3342c50a8` on the branch `codex/step34-architecture`, in `dev/measurement/architecture_review.md`, findings 1 and 2. It has not reached `0.11.1-dev`. Its findings 3 and 4 (sharing Markdown link parsing between the ZIP and prose checks, and one Meter launcher inside Session handoff) are smaller and not part of this proposal.

**Readers.** The language readers moved into one shared package that both tools load. That package declares its own version, `FACTS_FORMAT = 7`, at `dev/tools/_source_analysis/__init__.py:14`. The test graph keeps a cache of facts the readers produced, keyed on file bytes. It checks only its own `FACTS_FORMAT = 7` (`dev/tools/_test_graph/languages/__init__.py:228`, checked at `:355`). Code Map checks the shared number (`dev/tools/_architecture/code_map/analysis.py:318`). So a reader fix that raises only the shared number leaves the graph using facts from the old reader until each file's bytes change. The graph's own comment at `:225` already says "Nothing checks this". Codex cites commit `7aa681e82`, where a Fortran file stayed unreadable in saved facts after its parser was fixed; that commit names `6f428bafb` as the fix whose version raise was forgotten.

**Link ceiling.** Code Map counts caller links up to `MAX_SYMBOLS = 20_000` (`dev/tools/architecture.py:35`; applied at `analysis.py:280-283`, which records one `caller-link-limit` gap). The parent checks the worker's answer against the same cap (`dev/tools/_architecture/code_map/facts.py:181`). In Codex's whole-project `--recommend` run, the resolver hit the ceiling before reaching `tests/`. The map parsed 188 test files and reported no calls from any of them. Of the 20,000 links, 8,085 came from template files identical to installed tools. The output said a limit was reached, but not that a whole folder was never examined.

## Proposal

### 1. Key saved reader facts on the shared readers' own bytes

Both tools key their saved reader facts on a digest of the shared package's source files, the files listed in `PACKAGE_FILES` (`dev/tools/_source_analysis/__init__.py:8`). Any change to a shared reader then rebuilds the facts, and nobody has to remember to raise a number. The shared `FACTS_FORMAT` retires. Each tool keeps its own `FACTS_FORMAT` for the format of what it stores. The graph's loader already holds the bytes it loaded and compares them at release (`dev/tools/_test_graph/core/release.py:112`). The plan confirms that the shared package exposes its loaded bytes the same way, and computes the digest once per command.

A rebuild costs parse time, not test results. Saved test passes stay green when the rebuilt facts give the same keys. The plan names where the graph's result keys are computed and shows that the digest is not among them. A comment-only edit to a reader also rebuilds; that is the price of never forgetting. Edits to graph or Code Map code still discard nothing, as `languages/__init__.py:337` promises.

### 2. No link ceiling in an explicit Architecture review

An explicit Architecture review, the one the guide schedules under "When to review the project", is run by hand, and an agent reads its output for the whole picture. Code Map gains one option, `--all-links`, which follows every caller and export link, and the review procedure runs `map --root . --recommend --all-links`. The modes are not a usable boundary: the guide also runs `--recommend` at code review (`templates/modules/team-gated/architecture-review.md:68`). Every other run keeps the 20,000 ceiling.

`MAX_SYMBOLS` sets two limits today: links, and function and class definitions (`code_map/scan.py:316,361`, `facts.py:162,235`, `docs/code-map.md:63`). Links get their own limit. The option lifts only that one, including the parent's check of the worker's answer at `facts.py:181`. The definition limit and the other limits stay in every run: entries, bytes read, per-file size, syntax-tree nodes, parser time and command time.

A run that exceeds the command time limit returns no map at all, only a `command-time-limit` diagnostic (`code_map/cli.py:36-43`). On Cairn that is far off: the reviewer measured 14.4 seconds against the 90-second limit (Evidence below). On a larger project, the reviewer narrows `--root` and runs each part.

The plan settles whether the 8,085 duplicate template links should be folded into their installed twins. Doing so would shorten the output without hiding a caller.

### What it touches

The graph's fact cache and Code Map, with their shipped copies under `templates/`. Neither is a high-risk surface: test tooling is excluded by `dev/agent_collaboration.md:47`, and `_architecture/` is not on the list at `dev/rules/protected-surfaces.md:7`. The change alters no test selection, so line 9 of that rule does not apply. I propose standard tier because the first change touches the graph's cache, which decides which saved results the graph reuses.

## Rationale

A stale fact cache is a quiet wrong answer. The graph can skip a test whose inputs a fixed reader would now see. A second hand-raised number would not have prevented the original failure, which was a forgotten raise. Keying on the readers' bytes closes it, at the cost of one rebuild per reader edit.

A review that silently skips a folder gives a confident but incomplete map. Reporting the stopping point would tell the reader that, but would still leave the review incomplete. An explicit review is rare, attended and worth the time, so it should look at everything.

## Alternatives considered

- **Do nothing.** Reader fixes keep leaving stale graph facts, and whole-project reviews keep missing late folders.
- **Codex's option: keep the ceiling and report where it stopped.** The Maintainer chose against it. In a review, an incomplete answer is the problem.
- **No link ceiling in any run, bounded by the command time limit** (the reviewer's best alternative). It needs no option, and on Cairn it costs 0.6 seconds and 3.7 MB more output. But a timeout returns no map, so on a project too large for the time limit, a routine run that now returns a partial map would return nothing. The Maintainer's direction named explicit reviews. The Decision can choose this instead.
- **Check the shared version number as well as the graph's own** (the first version of this proposal). A second hand-raised number repeats the forgotten-raise failure.
- **Drop the graph's own version and use only the shared one.** That would join two caches that store different things.

## Documentation / doctrine surface

- `templates/modules/team-gated/architecture-review.md`: the scheduled review runs `--all-links`.
- `docs/code-map.md`: the option, the separate link and definition limits (`:63`), and the advice at `:33` to narrow `--root` when `caller-link-limit` appears, which becomes "or rerun with `--all-links`".
- `dev/tools/_test_graph/languages/__init__.py:86`, `:89`, `:225` and `:338`, and their copies under `templates/modules/default-on/_test_graph/`: the cache key names the readers' digest instead of a number to raise.

No rule changes.

## Evidence / verification plan

I read the files cited above at `41378d4fa` and Codex's review at `3342c50a8`. The 188 files and 8,085 template links are Codex's figures. I ran no tests and did not run Code Map.

The reviewer ran `map --root . --recommend` on two `git archive` copies of `8fe534c64` (Mac, Cairn Python 3.13), with the ceiling at 20,000 and raised to 10,000,000, then discarded both copies:

| | Ceiling kept | Ceiling raised |
|---|---:|---:|
| Time | 13.8 s | 14.4 s |
| Caller links | 20,000 | 36,566 |
| Links from `tests/` | 0 | 16,122 |
| Links from `templates/` | 8,105 | 8,549 |
| Output | 8.1 MB | 11.8 MB |

The raised run found the `load_config` call at `tests/test_interpreted_rows.py:181`. Nobody measured a project larger than Cairn.

To show it working:

- Edit one shared reader on a populated cache, and check that the graph rebuilds facts, keeps saved passes, and selects the same tests as an empty cache.
- Run `--recommend --all-links` on Cairn and check that it reports calls from `tests/`, including `tests/test_interpreted_rows.py:181`.
- Run `--recommend` without the option and check that the link ceiling still applies, and that the definition limit applies with it.

Use the graph's existing selection and key checks and the outline checks. Add no tests unless none exercises the version check.

## Signals the change is wrong

- A reader edit expires saved test passes.
- Reader edits are frequent enough that rebuilding facts each time costs more than the stale answers it prevents.
- A full review on a project the size of an adopter's hits the command time limit and returns no map, so the review has to be split anyway.

## Review outcomes

1. Taken: the explicit review gets its own option, `--all-links`, instead of a mode boundary, because the guide also runs `--recommend` at code review (Proposal 2, first paragraph).
2. Taken: a timeout returns no map; Proposal 2 says so and how a reviewer splits a large project, and the Signals name it.
3. Taken: links get their own limit; the definition limit stays in every run (Proposal 2, second paragraph).
4. Not taken: routine runs that stop at the link ceiling keep reporting as they do now. The Maintainer chose not to act on Codex's stopping-point report ("I don't think we should do anything about #2"); `--all-links` is the remedy, and `docs/code-map.md:33` will point to it.
5. Taken: the Documentation section lists the docstring lines, their template copies and `docs/code-map.md:33` and `:63`.
6. Taken, beyond the one line asked: part 1 now keys facts on the shared readers' bytes instead of a second hand-raised number, and the number option moves to Alternatives.

## Decision -- Maintainer -- 2026-12-14

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the proposal at standard tier. Drop the restriction altogether."
