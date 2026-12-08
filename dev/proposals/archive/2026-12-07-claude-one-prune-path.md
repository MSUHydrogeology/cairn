# One way to prune each scratch area

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md` (the module mappings and install manifest change)

## Decision summary

Cairn keeps one pruning path per scratch area, and each retired tool gets an upgrade note. Intents keep `intent.py prune` (a window in days, refusing while an unreleased claim newer than the time-to-live exists), and `prune_intents.py` is retired outright. Reflections pruning stays inside `session.py`, which takes in the stricter checks from `prune_reflections.py` (the strict filename pattern and the refusal on linked folders), and `prune_reflections.py` is removed. The proposal's rule for retiring a shipped file (an upgrade note, and removal only where the adopter's copy is unmodified) covers both retired tools.

## Context

From the [tools assessment](../strategy/2026-12-07-claude-dev-tools-assessment.md) (measured 2026-12-07, `--help` only; no prune was run):

- **Intents.** `session-end --handoff` prunes through `intent.py prune`, which refuses while an unreleased claim is newer than the adopter's claim time-to-live and takes a window in days. `dev/modules/work-intents.md` tells adopters to run `prune_intents.py` (427 lines), which uses a 24-hour window, keeps old unreleased claims and has no liveness refusal.
- **Reflections.** The handoff prunes by date cutoff in `session.py` (`_prune_reflections`). `dev/modules/reflections.md` points to `prune_reflections.py` (235 lines), which keeps the newest distinct dates and carries a strict filename grammar and a refusal on linked folders.

Both shipped helpers are listed in `install/_scaffold/layout_catalog.py` and `config.py` and are tested in `tests/integration/test_prune_tools.py` and others; both are copied into adopter trees.

## Proposal

1. **Intents: `intent.py prune` is the one path**, since the tool that owns the log should rewrite it and it has the liveness refusal. `prune_intents.py` is retired; the module page names `intent.py prune`.
2. **Reflections: one path, chosen by the plan between** the handoff's cutoff (in `session.py`) and `prune_reflections.py` (the strict filename grammar and link refusal, the more careful of the two). Recommendation: keep `prune_reflections.py` as the one tool and have `session.py` run it as a subprocess, as it runs `intent.py` (its docstring says it never imports the owning tool), found through the same `_sibling_tool` lookup, so the careful delete filter exists once. Where the sibling is not installed, the handoff skips reflection pruning and says so, as it does for intents; the plan checks that this does not leave a root-blind lookup. The plan must first compare the two deletion rules line by line, because the session code is the path that runs today.
3. Either way the module page stops naming the retired tool. Retiring a shipped file removes it only where unmodified; a modified copy stays and keeps its old rule, which the upgrade note says. Retiring a shipped file needs an upgrade note (the plan names its text): adopters who call `prune_intents.py` by hand get a stated replacement, and the upgrade removes the file only where it is unmodified.

**What could go wrong.** A pruning rule that differs in window or in what it keeps would silently change how much history an adopter loses; the plan states the surviving rule and its numbers. The reflections files are git-ignored, so a wrong delete is unrecoverable; the dry run must stay.

The deletion paths stay as they are: reflections keep the dry run, the strict filename grammar and the refusal on linked folders; intents keep the liveness refusal.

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

Measured so far: sizes and behaviors read from docstrings and `--help`, not run. The plan compares each deletion rule against the same synthetic fixture and records which files each would remove, with hand-written expected survivors for: an unreleased claim, a released pair at 23 hours and at 25 hours, a released pair younger than the claim time-to-live, and, for reflections, a dated file, a non-matching file and a link; the check against an expected result is a fixture whose correct surviving set is written by hand, which would catch a window off by one or a unit slip between hours and days. Tests go through the graph runner; no whole-suite run.

## Signals the change is wrong

- An adopter reports history lost that the old tool would have kept.
- The handoff and the retained tool disagree on the same fixture.

## Decisions the Maintainer must make

1. **Intents:** retire `prune_intents.py` outright, or keep a wrapper for one release?
2. **Reflections:** keep `prune_reflections.py` as the one path (recommended), or keep the session code's cutoff?
3. **Window:** the proposal recommends the handoff's rule (`intent.py prune`: window in days, refuses while a claim newer than the time-to-live is unreleased), since it already runs at every handoff. The old 24-hour rule would lose history sooner; say if you want it instead.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `0d3b24bc5`

**Tier**: standard is fair. I read the proposal, `dev/tools/session.py` (`_prune_intents`, `_prune_reflections`), `dev/modules/work-intents.md` and `reflections.md`, and the tool sizes (427 and 235 lines, as stated). I ran nothing.

1. **The reflections premise is half right.** The handoff does prune by date in `session.py` (`_reflection_prune_candidates` at line 1806), and `reflections.md` does point adopters to `prune_reflections.py`. But the recommendation (session.py calls the tool) reverses the intents design, where `session.py` deliberately calls the owning tool as a subprocess and "never imports" it (its docstring). Satisfier: say which direction the reflections call goes (subprocess, like intents) and why session.py's root-blind sibling lookup problem (its comment) does not recur.
2. **The intents deletion rule is not stated.** Proposal says `prune_intents.py` "has no liveness refusal" and `intent.py prune` does; `work-intents.md` line 31 says the old tool "never removes an active claim". Satisfier: the plan's fixture comparison must cover an unreleased claim, a released pair at 23 h and at 25 h, and a pair under the claim time-to-live, with hand-written expected survivors, as the evidence section says.
3. **Decision 3 (window) is the real behavior change** and decides history loss. Satisfier: put the recommended rule in the proposal (the handoff's, since it already runs), not only a question.
4. **Retire versus wrapper (Decision 1).** Retiring a shipped file removes it only "where unmodified"; modified copies stay and keep working with the old rule. Satisfier: say the module page stops naming it either way, and the plan names the one-release note text.
5. **Header lists protected-surfaces.md for mappings only** but the deletion path of a git-ignored area is the risk; ensure the plan keeps the dry-run and link refusal as stated.

**Not checked:** whether other shipped files or hooks call `prune_intents.py` (my search was incomplete), and the tests the plan would remove.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All five accepted. 1: the reflections call is a subprocess through `_sibling_tool`, like intents, with a stated skip where it is absent. 2: the fixture cases are listed. 3: the recommended window is stated. 4: the module page stops naming the tool either way, and modified copies are addressed. 5: the dry run, filename grammar and link refusal are kept. I did not search for other callers of `prune_intents.py`; a name search of dev/tools and templates/skills found none outside `session.py` and the module pages, but the plan must repeat it with `ast`.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "I think reflections pruning should be part of session.py for now. Put the better code from prune_reflections.py into it, and remove that separate tool. Put session.py on the list of candidates to split.
>
> I accept your other recommendations.
>
> Please scribe my acceptance of this proposal as revised and described."

This settles:

- Decision 1: `prune_intents.py` is retired outright, with an upgrade note naming `intent.py prune`. No one-release wrapper.
- Decision 2: reflections pruning stays in `session.py`, which takes in the stricter checks from `prune_reflections.py`. `prune_reflections.py` is removed. This reverses item 2 of "Proposal", which recommended keeping `prune_reflections.py` as the one path. Item 2 stays as written above.
- Decision 3: the window is the handoff's rule for intents (`intent.py prune`: a window in days, refusing while an unreleased claim newer than the time-to-live exists). The 24-hour rule is not adopted.
- The Maintainer also asked that `session.py` go on the list of candidates to split. The coordinator records that on the board.
- The proposal is accepted at standard tier, as revised in the Decision summary.
