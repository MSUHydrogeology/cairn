# Record skill-compatibility as dated, attended trials

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: bright lines only

## Decision summary

Replace the fixture-only compatibility levels with recorded trials: each target in `templates/skills/_data/vendor_targets.yml` (and its `.agents/skills/_data/` copy) says either "tried" (date, Cairn commit, who ran it) or "not yet tried". The `native-claimed-unverified` and `native-tested` levels and the "only a fixture proves it" rule go. The generator renders the date, and the matrix test checks the new words.

## Context

Today a target reaches `native-tested` only when an automated fixture proves it. The Maintainer does not expect automated tests for the other tools ("I don't think we'll ever have automated tests for the other types. I think that's not a good design"), so every target stays "claimed, unverified" even though session start was run by hand: "Oh yeah, session start works great on all three." The rule sits in the generator header of `docs/skills-compatibility.md` and in `tests/fixtures/skills/README.md`.

## Proposal

* **Levels.** Each target records `tried` with the date, the Cairn commit and who ran it, or `not yet tried`. The two old levels and the fixture-only rule are removed from the data, the generator header and the fixture README.
* **What a trial is.** An attended session-start run in that tool, reported by the Maintainer or someone they name. Nothing else counts.
* **Generator and test.** `install/_scaffold/install.py` renders the date; `tests/test_skills_matrix.py` checks the new vocabulary (it lists the old levels today). No test is added for the prose.
* **First records.** Claude Code, Antigravity and Codex: tried 2026-12-09. The commit is the one the Maintainer's run used, filled in at implementation. Other targets: not yet tried.

Cost to keep: a row edit when someone runs a trial. A trial says the tool worked on that date, not that it still does.

## Rationale

The levels should say what was seen. A hand run the Maintainer attended is real evidence; a level that can never be reached is not.

## Alternatives considered

Keep the fixture rule (levels stay unreachable). Build fixtures per tool (rejected by the Maintainer).

## Documentation / doctrine surface

`templates/skills/_data/vendor_targets.yml` and its `.agents/skills/_data/` copy; the generator header of `docs/skills-compatibility.md` and its generator in `install/_scaffold/install.py`; `tests/fixtures/skills/README.md`; `tests/test_skills_matrix.py`. Descriptive layer per `dev/DOCUMENTATION_PLAN.md`; no methodology change.

## Evidence / verification plan

Run `tests/test_skills_matrix.py` and regenerate `docs/skills-compatibility.md`; confirm the three trial rows show the date and no old level name remains (`git grep`). Not run here: a new trial in any tool.

## Signals the change is wrong

A tool breaks after its recorded date and nobody notices, so a stale "tried" misleads readers.

## Scope delta

**Scope delta**: preserved
