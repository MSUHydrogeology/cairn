# Code map scans only the root tree unless told otherwise

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/working-agreements.md`; the walker's no-follow traversal and every limit stay as they are

## Decision summary

By default the code map scans only the tree of the root it is given. It skips any subfolder that is its own tree, meaning a folder holding a `.git` entry (a nested repository or a git worktree) or a `pyvenv.cfg` (a Python virtual environment). It lists each skipped folder under `omissions`. To scan one, the user names it as `--root`, as the docs already say for the excluded metadata folders.

## Context

Maintainer direction, 2026-12-08: "The code map should only run on the root unless otherwise specified." Finding 8 of `dev/strategy/2026-12-08-claude-dev-tools-deeper-pass.md` measured the fault. In Cairn's checkout the map entered `.claude/worktrees/` (13 agent worktrees, 646 MB) first, hit the 2,000,000-node limit after 23 s and reported `incomplete`, so it never reached Cairn's own source. An adopter with a virtual environment in the project folder would hit the same limit (not tested). Today the walker skips only `.git`, `__pycache__` and `.pytest_cache` by name (`dev/tools/code_map.py`, `excluded_directory_names`).

## Proposal

I read "the root" as the project's own tree, not "the top-level files only". A top-level-only default would hide `src/` and `dev/`, which is where the map is useful. **Reviewer and Maintainer: say if you meant the narrower reading.**

1. **Nested trees are skipped.** When the walker lists a subfolder (never the scan root itself), it checks for an entry named `.git` or `pyvenv.cfg`. If one is there, the folder is not opened. It is added to `omissions` with the reason `separate tree (nested repository, worktree or virtual environment); name it as --root to scan it`.
2. **Naming it is the override.** `--root <that folder>` scans it, because the scan root is exempt. No new flag. This matches the existing sentence in `docs/code-map.md` for metadata folders.
3. **Same cost as before.** The check reads names already listed for the folder, so entry counts and every fixed limit stay unchanged. The skipped folder still counts as one entry.
4. **`scope` declares it.** `scope` gains `"separate_trees": "skipped"` so a reader of the JSON sees the rule, as it does the excluded names. `complete` still describes only the declared scope.

Changes: `dev/tools/code_map.py`, its shipped copy `templates/modules/team-gated/code_map.py`, the "By default, directories named..." paragraph in `docs/code-map.md`, one `CHANGELOG.md` entry, and tests in the existing code-map test file (find it by name before editing). It does not touch the traversal safety, the limits or the parser. A plain subfolder that merely contains a `.git` file for other reasons is skipped too; that is the stated rule and the user can name it.

Cost to keep: one name check per folder and one sentence of docs.

## Rationale

The strategy pass showed the default scan failing on Cairn's own checkout, and the cause is any tree inside the project that is not the project. A rule about what a folder is (its own repository or environment) covers worktrees and virtual environments under any name, where a list of names such as `.venv` or `.claude` would miss `env/` or `conda_envs/`.

## Alternatives considered

- **Docs paragraph only** (the strategy note's recommendation). Leaves the default failing on Cairn's own checkout; the Maintainer has since given the direction above.
- **Exclude by name** (`.venv`, `venv`, `node_modules`, `.claude`). Misses renamed environments and still scans a nested repository.
- **Only top-level files by default.** Hides the source folders; rejected above unless the Maintainer meant it.
- **Raise the 10,000-entry or 2,000,000-node limits.** Makes a wrong scan slower and does not reach the cause.

## Documentation / doctrine surface

`docs/code-map.md` (descriptive layer) and `CHANGELOG.md`. The `code_map.py` promise block is unchanged in meaning; its "supervises" line needs no edit. No `AGENTS.md`, rule or methodology change.

## Evidence / verification plan

Measured so far: the failure in finding 8 (23 s, 2,000,000 nodes, 13 worktrees, 646 MB). Not yet measured: the scan time after the change. Check after implementing: one run on Cairn's checkout through the graph runner, expecting `complete` with `.claude/worktrees` in `omissions`, and the file count of the run reported before it starts if it is over ten files. Tests: a temp tree with a nested `.git` file, one with a `pyvenv.cfg`, and a plain folder, showing the first two are omitted and the third scanned; and `--root` on the nested one scans it. A missed skip would show as `incomplete` again, which the run above catches.

## Signals the change is wrong

A real source folder is skipped without the user noticing (the `omissions` entry should prevent this), or a Cairn checkout still reports `incomplete` after the change.

## Scope delta

**Scope delta**: preserved. The strategy note's docs-only remedy for finding 8 is replaced by this change; its docs paragraph is kept in a shorter form inside the same edit.
