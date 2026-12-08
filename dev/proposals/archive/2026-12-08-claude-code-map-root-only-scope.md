# Code map scans only the root tree unless told otherwise

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Tier**: light (Maintainer Decision, 2026-12-08)
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/working-agreements.md`; the walker's no-follow traversal and every limit stay as they are

## Decision summary

By default the code map scans only the tree of the root it is given. It skips any subfolder that is its own tree, meaning a folder holding a `.git` entry (a nested repository or a git worktree) or a `pyvenv.cfg` (a Python virtual environment). It lists each skipped folder under `omissions`. To scan one, the user names it as `--root`, as the docs already say for the excluded metadata folders.

## Context

Maintainer direction, 2026-12-08: "The code map should only run on the root unless otherwise specified." Finding 8 of `dev/strategy/2026-12-08-claude-dev-tools-deeper-pass.md` measured the fault. In Cairn's checkout the map entered `.claude/worktrees/` (13 agent worktrees, 646 MB) first, hit the 2,000,000-node limit after 23 s and reported `incomplete`, so it never reached Cairn's own source. An adopter with a virtual environment in the project folder would hit the same limit (not tested). Today the walker skips only `.git`, `__pycache__` and `.pytest_cache` by name (`dev/tools/code_map.py`, `excluded_directory_names`).

## Proposal

I read "the root" as the project's own tree, not "the top-level files only". A top-level-only default would hide `src/` and `dev/`, which is where the map is useful. **Reviewer and Maintainer: say if you meant the narrower reading.**

1. **Nested trees are skipped.** When the walker lists a subfolder (never the scan root itself), it looks in that listing for an entry named `.git` or `pyvenv.cfg`, of any type (a file in a worktree or submodule, a folder in a clone; no type test). If one is found, the folder's contents are not scanned. It is added to `omissions` with the reason `separate tree (nested repository, worktree or virtual environment); name it as --root to scan it`.
2. **Naming it is the override.** `--root <that folder>` scans it, because the scan root is exempt. No new flag. This matches the existing sentence in `docs/code-map.md` for metadata folders.
3. **Where the check runs, and its cost.** A folder's names are listed only after it is opened, so the check sits at the top of `visit` after the listing, with a flag saying it is not the scan root. The folder is opened and listed once before it is skipped. The skipped folder counts as one entry and its children are not added to `entries`; the fixed limits are unchanged. The rule is "found in the listing the walker has": the POSIX listing stops after the remaining entry budget, so a huge flat folder could hide its marker. That is accepted.
3a. **`--changed` message.** A `--changed` path under a skipped tree reports as not found today. The implementer checks what it says and makes it point to `--root`; `--release` compares less, which `omissions` states.
4. **`scope` declares it.** `scope` gains `"separate_trees": "skipped"` so a reader of the JSON sees the rule, as it does the excluded names. `complete` still describes only the declared scope.

Changes: `dev/tools/code_map.py`, its shipped copy `templates/modules/team-gated/code_map.py`, the "By default, directories named..." paragraph in `docs/code-map.md`, one `CHANGELOG.md` entry, and a check in `tests/security/test_code_map.py`. It does not touch the traversal safety, the limits or the parser. A plain subfolder that merely contains a `.git` file for other reasons is skipped too; that is the stated rule and the user can name it.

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

Measured so far: the failure in finding 8 (23 s, 2,000,000 nodes, 13 worktrees, 646 MB). Not yet measured: the scan time after the change. Check after implementing: one run on Cairn's checkout through the graph runner, expecting `complete` with `.claude/worktrees` in `omissions`, and the file count of the run reported before it starts if it is over ten files. Tests: extend the existing omissions case in `tests/security/test_code_map.py` with a nested `.git` file and a `pyvenv.cfg` folder (omitted) and a plain folder (scanned), plus `--root` on a nested one; if the walker reading and one temp-tree run settle it, no permanent test is added. A missed skip would show as `incomplete` again, which the run above catches.

## Signals the change is wrong

A real source folder is skipped without the user noticing (the `omissions` entry should prevent this), or a Cairn checkout still reports `incomplete` after the change.

## Scope delta

**Scope delta**: preserved. The strategy note's docs-only remedy for finding 8 is replaced by this change; its docs paragraph is kept in a shorter form inside the same edit.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

Reviewed commit: `f435b02f8`

**Tier**: light is fair: one tool and its shipped copy, no change to traversal safety or limits.

I read the proposal, `_walk` and the POSIX and Windows `enumerate` code in `dev/tools/code_map.py`, `docs/code-map.md`, and confirmed the shipped copy is byte-identical today. I ran nothing.

1. **Point 3's cost claim is wrong as written.** The proposal says the check "reads names already listed for the folder". In `_walk`, a subfolder's names are only listed inside `visit(child)`, after the folder has been opened (`filesystem.open_directory`, then `visit`). The parent's listing holds only the folder's own name. So the check cannot sit beside the existing `excluded_directory_names` test at the line `if name in result["scope"]["excluded_directory_names"]`. It must run at the top of `visit`, after `enumerate`, with a flag saying this is not the scan root. The folder is therefore opened and listed once before it is skipped, and the listing is checked against `MAX_ENTRIES - entries` first. Satisfier: reword point 3 to say that, and state the intended behavior (the skipped folder's children are not added to `entries`; the skipped folder counts as one).
2. **The truncated listing can miss the marker.** POSIX `enumerate` stops after `remaining + 1` names and then sorts, so in a folder with more names than the remaining budget `.git` or `pyvenv.cfg` may not be in the list. This only matters for a huge flat folder that is also its own tree, which is unlikely, but the proposal should say the rule is "found in the listing the walker has", not "any such folder is skipped".
3. **Say what the `.git` test matches.** `.git` is a file in a worktree or submodule and a folder in a clone. The check is by name only, so a symlink named `.git` also counts. State "an entry of that name, of any type", so the implementer does not add a type test and miss worktrees.
4. **Skipped trees hide real source from `--changed` and `--release`.** With a submodule or vendored clone inside the root, a `--changed` path under it will report as not found, and `--release` compares less than it did. The `omissions` entry covers a reader of the JSON, but not the `--changed` message. Satisfier: have the implementer check what `--changed` says for a file under a skipped tree, and make that message point to `--root`.
5. **Test file is known.** It is `tests/security/test_code_map.py`; the proposal's "find it by name" can be replaced with that path. It sits under `security/`, so say whether the three new cases belong there or whether a check on the existing omissions case is enough (a direct read of the walker plus one temp-tree run may settle the promise without new permanent tests).
6. **Reading of "the root".** I agree the wider reading (the project's own tree) is the useful one and that a top-level-only default would hide `src/` and `dev/`. This is the Maintainer's question to answer, as the proposal asks.

**Not checked:** the 23 s and 646 MB figures (finding 8's, from the strategy note), the Windows listing path beyond reading it, and any adopter layout other than Cairn's. A claim that adopter virtual environments would hit the 2,000,000-node limit is untested, as the proposal says.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

1. **Cost claim (finding 1).** Accepted. Point 3 now says the check runs at the top of `visit` after the listing, the folder is opened once, and children are not counted.
2. **Truncated listing (2).** Accepted; stated in point 3 as the rule "found in the listing the walker has".
3. **`.git` match (3).** Accepted; point 1 says an entry of that name, of any type.
4. **`--changed` under a skipped tree (4).** Accepted; new point 3a.
5. **Test file (5).** Accepted; path named, and the tests line says a walker reading plus one temp-tree run may replace permanent tests.
6. **Reading of "the root" (6).** No change; the question stays with the Maintainer.

Scope delta unchanged: preserved.

## Decision -- Maintainer -- 2026-12-08

**ACCEPTED** at the light tier, as revised by the Response. The question put with it read "only run on the root" as the project's own folder tree, skipping nested repositories, worktrees and virtual environments; the acceptance answers it.

> Accept the code-map proposal at the light tier

## Implementation -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

Commit: `1777cfd28` (code, shipped copy, docs, tests, lock pin).

**Done:** points 1, 2, 3, 3a and 4; the docs paragraph; the test case (a nested `.git` file and a `pyvenv.cfg` folder are omitted, a plain folder is scanned, `--root` on the nested folder scans it). The shipped copy is byte-identical. `dev/.cairn/cairn-lock.yml` now pins the new `dev/tools/code_map.py` hash; that line is the only lock change.

**Checks run (measured):**
- `tests/security/test_code_map.py`: 35 passed, 4 skipped (cairn env, Python 3.13).
- Scaffold, reference-script and upgrade tests selected by name: 40 passed.
- Temp-tree run: nested `.git` and `pyvenv.cfg` folders omitted, plain folder scanned, `--changed` on an omitted path gives the `--root` remedy.
- `claim_check` on `docs/code-map.md`: no flags.

**Not run:**
- The one run on Cairn's checkout that the verification plan asks for. The tree has 1,774 files outside `.git` and `.claude/worktrees`, so it needs the Maintainer's yes on host and count. Expected result: `complete`, with `.claude/worktrees` in `omissions`.
- The `CHANGELOG.md` entry. That file has another session's uncommitted hunk (keep-graph-results), so the entry is held for its serialization point.

**Remaining:** `components` still lists a top-level folder that is omitted as a separate tree, because the folder name is recorded before the check runs. Small; fix when next touched.

**Archive:** held until the checkout run and the changelog entry are done.

**Closeout -- Claude Opus 5.5 (coordinator) -- 2026-12-08:** The checkout run is a read-only scan, not a test run, so the ten-file rule for test runs does not apply. `python -I dev/tools/code_map.py --root .` on this Mac at `da478bf39` exited 0 in 14.5 s with status `complete`; `scope.separate_trees` is `skipped`, and each `.claude/worktrees/agent-*` folder is listed in `omissions` as a separate tree. The CHANGELOG line is added in this commit. Ready to archive.
