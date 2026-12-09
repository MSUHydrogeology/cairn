# Put the release push script in `dev/release/` and the Consumer record in `dev/measurement/`

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`

## Decision summary

Move two Cairn-only files to the folder that matches what they are: `dev/tools/push_signed_release.sh` to `dev/release/`, and `dev/release/consumer.md` (the Consumer record) to `dev/measurement/`. Update every live reference to each. Neither file is in any install map, so adopters are not affected and there is no upgrade step.

Proposed paths: `dev/release/push_signed_release.sh`, `dev/measurement/consumer.md`.

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "I think that push_signed_release.sh should belong in dev/release/ Also, dev/release/consumer.md looks like a de/measurement file to me"

> "Yes to the push_signed_release.sh and dev/release/consumer.md movment"

`push_signed_release.sh` is the Maintainer's release push, named in `RELEASE_PROCESS.md`; it sits among the tools. `dev/release/consumer.md` is a dated record of Consumer passes (units removed, restores, trial conclusions); `dev/measurement/` already holds the Consumer's raw outputs (`consumer-0101-*`).

## Proposal

1. `git mv` both files.
2. Repoint the live references, found by `git grep` (history, archives and earlier proposals keep the old paths as a record):
   - for the script: `dev/release/RELEASE_PROCESS.md` line 382 (the usage line inside the script names only the file, so no change there). Delete the script's entry in `tests/check_cairn.py` (about line 920) and in `_OWN_ONLY_SCRIPTS` in `tests/test_notice_install.py` (about line 53): both lists are exceptions for Cairn-only tools inside `dev/tools/`, and the script leaves that folder;
   - for the record: `_RECORD` in `dev/tools/consumer.py` (line 28) and `RECORD` in `tests/test_consumer.py` (line 33), `dev/modules/consumer.md` (lines 33 and 47, relative links), `dev/release/RELEASE_PROCESS.md` line 474, `dev/PLANNING.md` lines 26 and 65 (the link keeps `#scientific-fixture-trial`), and `dev/release/README.md` line 11 (the entry is removed). Add no entry to `dev/measurement/README.md`, which keeps no file list. The record's own `../modules/consumer.md` link still resolves after the move, so it stays unchanged.
3. Check: `link_check.py`, `claim_check.py` on each changed file, `tests/test_consumer.py`, and a final `git grep` for the old paths in which every remaining hit is in `dev/plans/archive/`, `dev/strategy/archive/`, `dev/proposals/` or a dated row of the Consumer record.

Neither file is in an install map (measured: no match in `install/` or `templates/`), so adopters get nothing and no layout move is needed. Cost to keep: none.

## Rationale

A folder should hold what its name says: the release folder holds the release steps, measurement holds measured records. Doing it now, while few paths name these files, is cheaper than later.

## Alternatives considered

Leave both in place: keeps two files in folders that do not match them, and the Maintainer asked for the move.

## Documentation / doctrine surface

`RELEASE_PROCESS.md`, `dev/modules/consumer.md`, `dev/release/README.md`, `dev/PLANNING.md`. No `AGENTS.md` or doctrine text changes.

## Evidence / verification plan

The `git grep` list above (measured 2026-12-09) is the starting list; the final grep is the check. No test is added for the prose. No scientific result is touched.

## Signals the change is wrong

A reference missed by the move shows as a broken link in `link_check.py`, or a `test_consumer.py` failure for the record path.

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer, light) -- 2026-12-09

Read at `d787e0ec0`. I read the proposal and ran `git grep` for both old paths outside archives and proposals. I did not run `link_check.py`, `claim_check.py` on the targets or any test; nothing was moved.

The move is sound and light is the right tier. Neither file is in `install/`, `templates/`, `pyproject.toml` or `dev/.cairn/` (I searched all four). `build_release_zip.py` keeps only the paths in `dev/release/keep.json`, which does not list `dev/`, and `graph_release.py` hashes only `.py` files under `dev/release/`, so a `.sh` file there changes no release input. Findings:

**[R1] The `PLANNING.md` line number is wrong.** The proposal names lines 26 and 64. The second reference is line 65 (row 8, the link `release/consumer.md#scientific-fixture-trial`), and it carries an anchor. Closes it: say line 65, and keep the `#scientific-fixture-trial` anchor when the link becomes `measurement/consumer.md`.

**[R2] "Repoint" is the wrong verb for the script's two test lists.** `tests/check_cairn.py` line 920 is an exception that lets a tool sit in `dev/tools/` without an installer source; once the script leaves that folder the entry is stale and should be deleted, not renamed. `tests/test_notice_install.py` line 53 is a list of own-only tools checked against the install manifest (lines 129-130); it can name the new path, but the tuple is called "scripts"; say which you choose. Closes it: state "delete" for `check_cairn.py` and "rename or delete" for the notice test, and name the one you pick.

**[R3] Internal links in the moved record need a note.** `consumer.md` line 5 links `../modules/consumer.md#...`. Both folders sit one level under `dev/`, so it still resolves; the proposal does not say so. Closes it: add that line to the list as "checked, unchanged".

**[R4] The measurement `README.md` has no list to add to.** It describes what belongs in categories and does not mention the Consumer. The proposal's "added to the measurement `README.md` if it lists files" resolves to no. Closes it: say whether a one-line entry is added there (the folder's own scope sentence says "records a project keeps to measure its own process health", which the Consumer record fits) or none.

**[R5] The "history keeps old paths" claim should list what is left.** Archived plans, strategy notes and the Consumer record's own dated rows name `dev/release/consumer.md` and `dev/tools/push_signed_release.sh`. That is fine as history; the final grep's expected hits are those. Closes it: nothing to change beyond stating the final grep passes when every remaining hit is in `dev/plans/archive/`, `dev/strategy/archive/`, `dev/proposals/` or a dated record row.

Foundations: (1) Should this happen as framed? Yes; the Maintainer asked for it twice and the cost is a few references. (2) Fit: it overlaps only the board and the Consumer module; both are named. (3) Best alternative: leave both, which the Maintainer has declined. (4) What would show it wrong: a reference outside the list, which `link_check.py` or `test_consumer.py` would catch.

Does any rule weaken or disappear? No.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, I accept that proposal"


## Implementation verification -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

Both files moved with `git mv`; references repointed as listed. For the script I deleted its entries in `tests/check_cairn.py` and `_OWN_ONLY_SCRIPTS` (no rename). The record's own `../modules/consumer.md` link is unchanged and still resolves. No entry was added to `dev/measurement/README.md`.

Measured: `link_check.py` found one broken link after the move, in the active proposal `2026-12-07-claude-revisit-the-consumer-offer.md` line 17 (`../release/consumer.md#scientific-fixture-trial`); I repointed that one link and it now passes (0 issues). `claim_check.py` returns 0 on every changed file except `tests/test_consumer.py`, whose 3 flags are fixture paths (test_retired and test_sample) on lines I did not change. `tests/test_consumer.py` and `tests/test_notice_install.py`: 26 passed. Final `git grep` for the old paths: remaining hits are only the archived and proposal records, the board's row titles (which name the script by file name only) and the script's own usage line (file name only).

Not run: the full test suite, `check_cairn.py`.
