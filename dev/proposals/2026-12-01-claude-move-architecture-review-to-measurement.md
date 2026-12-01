# Move the architecture review into `dev/measurement/`

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (the installer is a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle"

Proposed paths: `dev/measurement/architecture_review.md`

## Decision summary

Install the `architecture-review` module's rubric at `dev/measurement/architecture_review.md` instead of `dev/architecture_review.md`, and give existing installs an upgrade step for the move, copying the one the documentation plan used in 0.8.1.

## Context

The Maintainer (chat, 2026-12-01): "dev/architecture_review.md feels like it should be in measurements too", then "Go ahead with the short move proposal for architecture_review.md". The filled review is a dated record of a project's architecture, like the other files in `dev/measurement/`. The Consumer now treats it as a record, so the move is about where it belongs, not about the plan search.

## Proposal

1. **New installs.** The module's two destination entries in `install/_scaffold/config.py` and its row in `install/_scaffold/layout_catalog.py` name `dev/measurement/architecture_review.md`.
2. **Existing installs.** Reuse the documentation plan's pattern (`upgrade --documentation-plan-moved`): the upgrade report tells the owner to `git mv` the file, because it holds their own review, and a recording step moves the lock record. The upgrade never moves or overwrites the file itself, and never installs a second copy while the old one is present.
3. **Readers.** The module page, its template's own path cite, the release process's lens G link, and the tests that expect the old path (`tests/test_scaffold.py`, `tests/test_upgrade.py`, `tests/security/test_code_map.py`) follow the new path.
4. **Cairn's own tree.** Cairn moves its copy with the same step, as its first user.

## Rationale

One folder for dated records. The step copies a tested pattern instead of inventing one.

## Alternatives considered

- **Leave the file where it is.** The Consumer already treats it as a record, so nothing breaks either way.
- **Move only Cairn's copy.** That would leave Cairn's lock and the module disagreeing, and the next upgrade would reinstall the old path.

## Evidence / verification plan

A fresh install puts the rubric in `dev/measurement/`. An upgrade of an install with an edited old copy reports the move and installs no second copy; after the owner's `git mv` and the recording step, `verify_integrity.py` is clean. The Security Review asks whether the new step can be made to move, overwrite or follow a link to a file it should not.

## Scope delta

None. Tier: heavy, because this changes what the installer does for existing installs. Only the Maintainer may lower it.
