# One way to prune each scratch area

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md` (the module mappings and install manifest change)

## Decision summary

Cairn keeps one pruning path for the intent log and one for reflections, and retires or turns the other tool into a thin wrapper. Today two tools with different rules prune each area; the session handoff uses one and the shipped module pages tell adopters to use the other.

## Context

From the [tools assessment](../strategy/2026-12-07-claude-dev-tools-assessment.md) (measured 2026-12-07, `--help` only; no prune was run):

- **Intents.** `session-end --handoff` prunes through `intent.py prune`, which refuses while an unreleased claim is newer than the adopter's claim time-to-live and takes a window in days. `dev/modules/work-intents.md` tells adopters to run `prune_intents.py` (427 lines), which uses a 24-hour window, keeps old unreleased claims and has no liveness refusal.
- **Reflections.** The handoff prunes by date cutoff in `session.py` (`_prune_reflections`). `dev/modules/reflections.md` points to `prune_reflections.py` (235 lines), which keeps the newest distinct dates and carries a strict filename grammar and a refusal on linked folders.

Both shipped helpers are listed in `install/_scaffold/layout_catalog.py` and `config.py` and are tested in `tests/integration/test_prune_tools.py` and others; both are copied into adopter trees.

## Proposal

1. **Intents: `intent.py prune` is the one path**, since the tool that owns the log should rewrite it and it has the liveness refusal. `prune_intents.py` is retired; the module page names `intent.py prune`.
2. **Reflections: one path, chosen by the plan between** the handoff's cutoff (in `session.py`) and `prune_reflections.py` (the strict filename grammar and link refusal, the more careful of the two). Recommendation: keep `prune_reflections.py` as the one tool and have `session.py` call it, so the careful delete filter exists once. The plan must first compare the two deletion rules line by line, because the session code is the path that runs today.
3. Retiring a shipped file needs an upgrade note: adopters who call `prune_intents.py` by hand get a stated replacement, and the upgrade removes the file only where it is unmodified.

**What could go wrong.** A pruning rule that differs in window or in what it keeps would silently change how much history an adopter loses; the plan states the surviving rule and its numbers. The reflections files are git-ignored, so a wrong delete is unrecoverable; the dry run must stay.

**Cost to keep.** Less: one prune rule per area, one test set.

## Rationale

Two tools that prune the same area with different rules give different results depending on who runs them. The rule should live where the data lives.

## Alternatives considered

- **Do nothing.** The divergence stays; the module page and the handoff can disagree.
- **Keep both, document the difference.** Costs two tests and two surfaces permanently.
- **Wrap the old tools around the new path.** Smoother for adopters who have it in scripts, but keeps both files; the plan can choose a one-release wrapper.

## Documentation / doctrine surface

`dev/modules/work-intents.md`, `dev/modules/reflections.md`, their template twins, install mappings and the CHANGELOG. No rule file. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured so far: sizes and behaviors read from docstrings and `--help`, not run. The plan compares each deletion rule against the same synthetic fixture and records which files each would remove; the check against an expected result is a fixture whose correct surviving set is written by hand, which would catch a window off by one or a unit slip between hours and days. Tests go through the graph runner; no whole-suite run.

## Signals the change is wrong

- An adopter reports history lost that the old tool would have kept.
- The handoff and the retained tool disagree on the same fixture.

## Decisions the Maintainer must make

1. **Intents:** retire `prune_intents.py` outright, or keep a wrapper for one release?
2. **Reflections:** keep `prune_reflections.py` as the one path (recommended), or keep the session code's cutoff?
3. **Window:** which surviving rule for intents (days under the claim time-to-live, or the old 24 hours)?
