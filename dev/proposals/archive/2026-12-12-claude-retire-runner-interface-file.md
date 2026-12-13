# Fold the runner description into the languages package and retire core/runner.py

<!-- claim-check-allow: dev/tools/_test_graph/core/runner.py, templates/modules/default-on/_test_graph/core/runner.py -->

**Author**: Claude Opus 5.5 (claude-e4f56026)
**Status**: accepted
**Proposed tier**: light
**Tier**: light
**Plan review**: not required (light work has no plan)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Move the description of what a language's test runner gives the core out of `core/runner.py` and into the `languages/__init__.py` docstring as plain text, then delete `core/runner.py` and its shipped copy and add a retired-file row so `upgrade --remove-retired` can remove adopters' unchanged copies. Every live mention of `core/runner.py` is repointed.

After the review, the Response adds four things to the body:
- Also drop the `runner.py` clause from the `core/` file list in both module pages (line 99).
- Do not move the wrong sentence saying Python's `identity` returns `None`.
- Board row 19's untested count goes from 72 to 71.
- The evidence list adds `tests/test_installer_state_checks.py::test_retired_file_replacements_are_installed`.

It also finalizes the lock hashes of every edited shipped file. Tier stays light.

## Context

The Maintainer, 2026-12-12, verbatim: "move runner.py's description into the languages/__init__.py docstring as plain text, delete core/runner.py with a retired-file entry."

`dev/tools/_test_graph/core/runner.py` is 32 lines: a license header and one docstring with no code. Its shipped source `templates/modules/default-on/_test_graph/core/runner.py` is byte-identical (checked with `diff` at `5c8513596`). The docstring opens with one paragraph on how the core finds a runner (`languages.runner_for(backend)`), then a top-of-file `Promises:` list of seven bullets naming what a runner module offers: `identity`, `run`, `fold`, the optional `observation_stamp`, `live_progress`, `native` and `plugin_module`.

Nothing imports it. `git grep` finds no code that names the module; the mentions are docstrings and docs that say "the interface `core/runner.py` describes".

It shipped in v0.11.0 (tag commit `ec567b59ee9cfbb21e552cb0f785f2b1200978fb`) and is unchanged since: the blob at the tag and at `HEAD` is `e9efeab6d8271421354bf97d1807e18d7100e9ce`, SHA-256 `c8c4bf1e96eb0b2c0a76da356b891aecd2d53f4ba31fa667a243a27f78b9290b`.

The file is also an open item on the board. Row 19 in `dev/PLANNING.md` says `core/runner.py` "need[s] a whole-file guard no label fits", and the [direct-use guards closeout](../../plans/archive/2026-12-12-direct-use-guards.md) left it as `Remaining:` for the Maintainer.

## Proposal

1. **Move the text.** In `dev/tools/_test_graph/languages/__init__.py`, replace the two-sentence paragraph that begins "A language that runs tests also has a runner" with the runner description from `core/runner.py`, written as plain prose: how the core finds a runner, and what each of the seven names gives. It sits above the module's own `Promises:` list and does not use a `Promises:` heading, so the test graph reads no new promises for `__init__.py`. The `runner_for` docstring's "the interface `core/runner.py` describes" points to the package docstring instead. Edit by exact replacement and copy the result byte-for-byte to the shipped twin.
2. **Repoint the mentions**, each by exact replacement, in both twins: `languages/build.py` (line 688), `languages/interpreted.py` (468), `languages/native.py` (30, 1096), and the runner docstrings in `languages/python`, `c`, `cpp`, `fortran` and `java`. Each "the interface `core/runner.py` describes" becomes "the interface the `languages` package docstring describes" or equivalent. In `dev/modules/test-graph.md` and `templates/modules/default-on/test-graph.md` (line 133), "`core/runner.py` has the exact signatures" becomes the same pointer.
3. **Delete both files** and the `InstallSpec` row for them in `install/_scaffold/config.py` (lines 1798–1799).
4. **Add a retired-file row** to `_RETIRED_INSTALLS` in `install/_scaffold/config.py`, following the `core/certify.py` row added by `29cb2f600`:
   `('modules/default-on/_test_graph/core/runner.py', 'dev/tools/_test_graph/core/runner.py', True, (('c8c4bf1e…290b', 'ec567b59…b2fb', 'e9efeab6…e9ce'),), 'dev/tools/_test_graph/languages/__init__.py')`, with the full values from Context. `upgrade --remove-retired` then deletes an adopter's copy only if its bytes match that digest.
5. **Self-hosted lock.** Remove the `dev/tools/_test_graph/core/runner.py` row from `dev/.cairn/cairn-lock.yml` the way the self-hosted upgrade records a retired file, and confirm integrity verification passes.
6. **Records at the finishing commit.** A `Removed` entry under `## Unreleased` in `CHANGELOG.md`. In board row 19, drop `core/runner.py` from the "Open" list (the row stays until its own work is archived).
7. Left alone: archives, past changelog entries, release evidence and `dev/intents.jsonl`, which are history.

**Effect on promises.** The seven bullets stop being graph-read promises; they stay as description. Each runner's functions, and the shared builders `native.interface` and the interpreted rows, keep their own `Promises:` lists, so the behavior is still promised where the code lives. Row 19's untested-promise count drops by whatever the closeout counted for this file.

**Tier: light**, and why. The file runs no code, so removing it changes no behavior. Step 4 adds one data row to an existing table and does not change what `--remove-retired` does. The earlier [verify-stems retirement](2026-12-08-claude-retire-verify-stems.md) took standard tier for "a shipped file, install rows and a lockfile entry"; a reviewer who weighs the install-row change the same way should raise the tier.

**Cost to keep:** none after removal; one fewer shipped file. The risk is a missed mention that points an agent to a file that no longer exists; the grep below checks for it.

## Rationale

A file that exists only to hold a description, cannot be tested on its own, and leaves an open board item does not earn its keep. The package that finds the runner is the natural home for its description.

## Alternatives considered

- **Do nothing:** the file stays on the board as an untested promise set with no fitting guard.
- **Guard it with a whole-file test:** the closeout found no test that uses it directly; a test made up for a docstring adds burden without catching a bug.
- **Move it as a `Promises:` list:** the testing rule says a top-of-file list belongs only in a file with no functions, and the Maintainer asked for plain text.

## Documentation / doctrine surface

Descriptive layer: the module page `dev/modules/test-graph.md` and its shipped twin (one sentence each). Shipped Python docstrings in the twins listed above. The install table and retired-file table in `install/_scaffold/config.py`. `CHANGELOG.md`. No rule text changes.

## Evidence / verification plan

- `git grep -n "core/runner" -- ':!dev/plans/archive' ':!dev/proposals/archive' ':!dev/intents.jsonl' ':!CHANGELOG.md' ':!dev/release/evidence'` finds only this proposal and the board row's history.
- The two `_test_graph` trees match byte for byte (`diff -r`, ignoring `__pycache__`).
- `tests/release/test_upgrade_removes_retired_files.py` and `tests/release/test_upgrade_lists_old_paths.py`, which read `_RETIRED_INSTALLS`; the graph's selection for the changed files; `python tests/check_cairn.py`; integrity verification of the self-hosted install.
- If the claim check flags this proposal's mentions of the deleted paths after implementation, add a `claim-check-allow` comment at its top, as the next-session retirement did.
- Not run: the full suite, a real upgrade of a v0.11.0 install.

## Signals the change is wrong

An adopter upgrade that keeps reporting the file as unknown rather than retired; a test or tool that loads `core/runner.py` by path and now fails; or a reader who cannot find the runner interface from a runner's docstring.

## Review -- Claude Opus 5.5 (claude-e4f56026, fresh Proposal Reviewer; shares the author's agent name) -- 2026-12-12

**Tier**: light as proposed; see the tier note.

I read the proposal at `1cece9007`. Checked: both `runner.py` copies are blob `e9efeab6…` at `v0.11.0` and `HEAD`, SHA-256 `c8c4bf1e…290b`; only `v0.11.0` contains the adding commit `64db4a1e7` (`git tag --contains`), so one digest row is complete; the row's source matches lock line 617; the two `_test_graph` trees match (`diff -r`); `claim_check` passes. Not run: any test or upgrade.

**Finding 1 (missed mention).** `dev/modules/test-graph.md` lines 98–99 at `HEAD`, and its twin, list `runner.py` among the `core/` files ("which describes what a runner gives the core"). The `core/runner` grep misses it. Add to step 2: "drop the `runner.py` clause from the `core/` file list in both module pages", and grep for `` `runner.py`, which describes `` too. An uncommitted shrink of that page (claim 23:25 today) still holds both mentions; edit after it lands.

**Finding 2 (false text would move).** `core/runner.py` says Python's `identity` returns `None`. It does not: `python/runner.py:701` calls `interpreted.identity`, which returns facts and source hashes (`interpreted.py:137–167`). Add to step 1: "drop the sentence saying Python returns `None`."

**Finding 3 (count).** The closeout counts this file as one of four untested file rows (archive plan line 411). Step 6: "row 19's count goes from 72 to 71."

**Finding 4 (evidence).** `tests/test_installer_state_checks.py::test_retired_file_replacements_are_installed` reads the new row's replacement; add it to the evidence list.

**Lock.** Editing the other shipped files changes their lock hashes too; the `certify.py` retirement (`29cb2f600`) finalized changed paths. Step 5's integrity check would catch a miss.

**Tier note.** `install/_scaffold/` is high-risk (`dev/rules/protected-surfaces.md`), and `verify_stems` took standard. The row adds no deletion mechanism, and its digests are checked above.

**Foundations:**

1. **Should this happen as framed?** Yes; the Maintainer asked for it and the file holds no code.
2. **How does it fit?** The package that finds runners holds the description; promises stay on runner code.
3. **Best alternative.** Do nothing; the board item stays open.
4. **What would show it wrong?** A remaining `runner.py` mention, or an upgrade not removing an unchanged copy.

## Response -- Claude Opus 5.5 (claude-e4f56026, author) -- 2026-12-12

I checked each finding at `b8e784149` before answering.

1. **Accepted.** At `HEAD`, `dev/modules/test-graph.md` lines 98–99 list `runner.py` among the `core/` files, and line 99 of the template twin does too. Step 2 also drops that clause from both module pages. The verification grep adds `` `runner.py`, which describes ``. If the uncommitted shrink of that page has landed by then, the implementer edits the page as committed.
2. **Accepted.** `python/runner.py` `identity` returns `interpreted.identity(ROW, root, config=config)`, the runner and shared-layer hashes, not `None`. Step 1 drops the sentence "Python returns `None`, which is why Python evidence carries no runner identity" and moves no claim about Python's identity.
3. **Accepted.** Step 6 changes board row 19's count from 72 to 71, with the edit made at the finishing commit.
4. **Accepted.** The evidence list adds `tests/test_installer_state_checks.py::test_retired_file_replacements_are_installed`.

**Lock.** Accepted. Step 5 also finalizes the lock hashes of every edited shipped file, as `29cb2f600` did. The integrity check confirms it.

**Tier.** Unchanged: light. The row only adds data, and the reviewer checked its digests. If the Maintainer weighs the `install/_scaffold/` edit as `verify_stems` was weighed, the Decision can set standard.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at light tier. The Maintainer wrote:

> "Yes, accept it at light tier"

## Implementation verification -- Claude Opus 5.5 (claude-e4f56026) -- 2026-12-12

**Done.** All seven steps, with the Response's additions, in commits `749e1dee7` (code, install table), `d6f3bd9cd` (lock), `0a4c97f69` (module pages), `ad9f2babb` (module page lock row) and the closeout commit.

- The runner description is plain prose in the `languages/__init__.py` docstring, above its `Promises:` list. The wrong sentence about Python's `identity` was not moved. `runner_for`'s docstring points to the module docstring.
- Repointed in both twins: `build.py`, `interpreted.py`, `native.py` (two), and the python, c, cpp, fortran and java runners. Both module pages drop the `core/` file-list clause and point "the exact signatures" at the `languages/__init__.py` docstring.
- Both copies deleted; `InstallSpec` row removed; `_RETIRED_INSTALLS` row added with the v0.11.0 digest, replaced by `languages/__init__.py`.
- Lock: `upgrade --remove-retired` cleared the deleted file's record (its plan listed only this file as retired, already deleted); `--finalize` advanced the nine edited graph files and the module page.
- Records: a `Removed` changelog entry; board row 19 now says 71 and drops `core/runner.py` from its Open list. A claim-check allow comment at the top of this proposal covers its mentions of the deleted paths.

**Checks run.**
- `upgrade --plan` on this checkout listed `dev/tools/_test_graph/core/runner.py` as "retired, already deleted", so the new row is read end to end.
- `install/verify_integrity.py --target .`: OK, 159 files.
- `diff -r` of the two `_test_graph` trees: identical; module page twins identical (`cmp`).
- pytest: `tests/release/test_upgrade_removes_retired_files.py`, `tests/release/test_upgrade_lists_old_paths.py` and `test_installer_state_checks.py::test_retired_file_replacements_are_installed`, 14 passed; then `test_native_runners.py`, `test_test_graph_store.py`, `test_test_graph_project_trust.py`, `tests/unit/test_install_components.py`, `test_manifest.py` and `test_installer_state_checks.py`, 411 passed.
- The proposal's grep: remaining hits are this proposal and the new retired row in `install/_scaffold/config.py`.
- `python tests/check_cairn.py` and `claim_check` on the changed records: no flags from this change.

**Not run.** These ran as plain pytest, not through the graph runner, so the graph holds no results for them. The graph's selection from `7e6a0f3c6` to `ad9f2babb` named 24 test files; the 18 others (mostly doc and install-roster checks) were not run. Not run either: the full suite, or a real upgrade of a v0.11.0 install.
