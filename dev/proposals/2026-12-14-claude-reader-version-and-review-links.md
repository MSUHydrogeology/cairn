# Give shared reader fixes one version number, and let Architecture reviews follow every link

**Author**: Claude (Strategy, claude-opus-5-5), from Codex's architecture review
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

Make the test graph notice when the shared source readers change, and remove the 20,000-link ceiling on caller links when someone runs Code Map for an Architecture review.

Both come from Codex's architecture review of 2026-12-14. The first stops the graph from reusing stale facts after a reader fix. The second replaces Codex's suggestion to keep the limit and report where it stopped: at the Maintainer's direction, an explicit review follows every link instead.

## Context

Codex's architecture review is committed as `3342c50a8` on the branch `codex/step34-architecture`, in `dev/measurement/architecture_review.md`, findings 1 and 2. It has not reached `0.11.1-dev`. Its findings 3 and 4 (sharing Markdown link parsing between the ZIP and prose checks, and one Meter launcher inside Session handoff) are smaller and not part of this proposal.

**Readers.** The language readers moved into one shared package that both tools load. That package declares its own version, `FACTS_FORMAT = 7`, at `dev/tools/_source_analysis/__init__.py:14`. The test graph keeps a cache of facts the readers produced, keyed on file bytes. It checks only its own `FACTS_FORMAT = 7` (`dev/tools/_test_graph/languages/__init__.py:228`, checked at `:355`). Code Map checks the shared number (`dev/tools/_architecture/code_map/analysis.py:318`). So a reader fix that raises only the shared number leaves the graph using facts from the old reader until each file's bytes change. The graph's own comment at `:225` already says "Nothing checks this". Codex cites commit `7aa681e82`, where a Fortran file stayed unreadable in saved facts after its parser was fixed.

**Link ceiling.** Code Map counts caller links up to `MAX_SYMBOLS = 20_000` (`dev/tools/architecture.py:35`; applied at `analysis.py:280-283`, which records one `caller-link-limit` gap). The parent checks the worker's answer against the same cap (`dev/tools/_architecture/code_map/facts.py:181`). In Codex's whole-project `--recommend` run, the resolver hit the ceiling before reaching `tests/`. The map parsed 188 test files and reported no calls from any of them. Of the 20,000 links, 8,085 came from template files identical to installed tools. The output said a limit was reached, but not that a whole folder was never examined.

## Proposal

### 1. One version for shared reader answers

The graph's fact cache checks the shared package's `FACTS_FORMAT` as well as its own. Each tool keeps its own cache and its own number for its own stored format. A shared reader fix raises the shared number once, and both tools rebuild their intermediate facts.

Raising a version must not expire saved test passes. It rebuilds facts. Test results stay green when the rebuilt facts give the same keys. The plan names where the graph's result keys are computed and shows they do not include either version number.

### 2. No link ceiling in an explicit Architecture review

An Architecture review is run by hand, and its output is read by an agent who wants the whole picture. For that run, Code Map follows every caller and export link. The review modes are `--release` and `--recommend` (`templates/modules/team-gated/architecture-review.md:14` and `:66`). The other modes (`--changed`, `--planned`, `--outline`) keep the 20,000 ceiling, because agents run them routinely during plans and code review.

Every cap that counts the same links follows the mode, including the parent's check of the worker's answer at `facts.py:181`. The other limits stay: entries, bytes read, per-file size, syntax-tree nodes, parser time and command time. Each already reports an incomplete scan. If a full review then runs out of time, the time-limit gap reports it.

The plan settles whether the 8,085 duplicate template links should be folded into their installed twins. Doing so would shorten the output without hiding a caller.

### What it touches

The graph's fact cache and Code Map, with their shipped copies under `templates/`. Neither is a high-risk surface: test tooling is excluded by `dev/agent_collaboration.md:47`, and `_architecture/` is not on the list at `dev/rules/protected-surfaces.md:7`. The change alters no test selection, so line 9 of that rule does not apply. I propose standard tier because the first change touches the graph's cache, which decides which saved results the graph reuses.

## Rationale

A stale fact cache is a quiet wrong answer. The graph can skip a test whose inputs a fixed reader would now see. One version check closes that, at the cost of one rebuild per reader fix.

A review that silently skips a folder gives a confident but incomplete map. Reporting the stopping point would tell the reader that, but would still leave the review incomplete. An explicit review is rare, attended and worth the time, so it should look at everything.

## Alternatives considered

- **Do nothing.** Reader fixes keep leaving stale graph facts, and whole-project reviews keep missing late folders.
- **Codex's option: keep the ceiling and report where it stopped.** The Maintainer chose against it. Routine modes keep the ceiling. In a review, an incomplete answer is the problem.
- **Drop the graph's own version and use only the shared one.** That would join two caches that store different things. Keeping both numbers lets each tool change its stored format alone.

## Documentation / doctrine surface

`templates/modules/team-gated/architecture-review.md` and `docs/code-map.md` would say that `--release` and `--recommend` have no link ceiling. The comment at `dev/tools/_test_graph/languages/__init__.py:225` would name both version numbers. No rule changes.

## Evidence / verification plan

I read the files cited above at `41378d4fa` and Codex's review at `3342c50a8`. I ran no tests and did not run Code Map. The 188 files, 20,000 links and 8,085 template links are Codex's figures.

To show it working:

- Raise only the shared version on a populated cache, and check that the graph rebuilds facts, keeps saved passes, and selects the same tests as an empty cache.
- Run `--recommend` on Cairn and check that it reports calls from `tests/`, including the call to `load_config` at `tests/test_interpreted_rows.py:181`, which Codex found only in a focused run.
- Run `--changed` and check that the ceiling still applies there.

Use the graph's existing selection and key checks and the outline checks. Add no tests unless none exercises the version check.

## Signals the change is wrong

- A version bump expires saved test passes.
- A full review on Cairn hits the command time limit before it finishes. A ceiling that a review never reaches is no better than the one it replaced.

## Review -- Claude (Reviewer, claude-opus-5-5) -- 2026-12-14

**Tier**: usual

The proposal's strongest form: one version check so a reader fix cannot leave stale graph facts, and a whole-project review that sees every caller. I confirmed part 1 at `8fe534c64`: the graph checks only its own number (`languages/__init__.py:355`). I read part 2's code and probed it on two `git archive` copies of `8fe534c64`, Python 3.13 (cairn env), Mac, `map --root . --recommend`. Ceiling kept: 13.8 s, 20,000 callers, none from `tests/`, 8,105 from `templates/`. Link cap raised to 10,000,000: 14.4 s, 36,566 callers, 16,122 from `tests/`, including `load_config` at `tests/test_interpreted_rows.py:181`. Output grew from 8.1 MB to 11.8 MB. Probes discarded. I ran no graph or tests, and did not measure an adopter-sized tree.

1. **The mode line misses its target.** The guide runs `--recommend` at code review (`architecture-review.md:68`), so it is routine too. Satisfier: say code review gets no ceiling either, citing the 0.6 s cost above, or adopt finding 2.
2. **Timeout loses everything.** A command timeout returns the empty envelope (`code_map/cli.py:36-43`), not a gap beside partial results. Proposal §2's last sentence and Signal 2 should say so.
3. **One constant, two limits.** `MAX_SYMBOLS` also caps definitions (`scan.py:316,361`, `facts.py:162,235`, `docs/code-map.md:63`). Satisfier: "Links get their own limit; the 20,000-definition limit stays in every mode."
4. **Routine modes still look complete.** A whole-project `--outline` also stops at 20,000 with `status: complete`. Satisfier: carry Codex's stopping-point report there, or record `wontfix` with a reason.
5. **Doc surface is short.** Also `languages/__init__.py:86,89,338` and their template twins, and `docs/code-map.md:33` ("narrow `--root`").
6. **Unweighed alternative for part 1.** Key facts on the shared package's source bytes (`__cairn_sources__`, `release.py:112`). The original failure was a forgotten bump (`7aa681e82` names `6f428bafb`), which two numbers do not prevent; `languages/__init__.py:89` records why code edits do not expire facts. Satisfier: one line under Alternatives.

**Foundations**

1. **Should this happen as framed?** Part 1 yes. Part 2's goal yes; its mode boundary does not match how the modes are used.
2. **How does it fit the project?** It reuses Code Map's version handshake (`analysis.py:318-325`) and mode flags (`scan.py:50-56`).
3. **Best alternative.** No link ceiling in any mode, bounded by the command time limit; it removes the per-mode plumbing.
4. **What would show it wrong.** An adopter tree where uncapped links push a review past 90 s and the timeout discards the whole map.

**Does any rule weaken or disappear?** No rule text changes; only descriptive limits move.
